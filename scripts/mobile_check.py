# mobile_check.py — run inside Blender via execute_blender_code.
# Reports mobile-readiness of the given objects and compares to a budget.
# Edit the CONFIG block, then send the whole file as `code`.

# ---- CONFIG ----
OBJECTS = []            # object names; [] = all mesh/armature objects in COLLECTION (or selection)
COLLECTION = ""         # e.g. "Asset_Coin"; "" = use OBJECTS or current selection
MAX_TRIS = 1500         # from references/mobile-budgets.md
MAX_MATERIALS = 1
MAX_TEXTURE = 1024
MAX_BONES = 40
MAX_INFLUENCES = 4
TILE_SIZE = None        # e.g. 2.0 for a 2x2 m modular tile: checks footprint and that opposite edges match
# ----------------
globals().update(globals().get("CFG", {}))  # overrides when run via exec with CFG={...}

import bpy, json

def gather():
    if OBJECTS:
        return [bpy.data.objects[n] for n in OBJECTS if n in bpy.data.objects]
    if COLLECTION and COLLECTION in bpy.data.collections:
        return list(bpy.data.collections[COLLECTION].all_objects)
    return list(bpy.context.selected_objects)

objs = [o for o in gather() if o.type in {'MESH', 'ARMATURE'}]
dg = bpy.context.evaluated_depsgraph_get()
report = {"objects": [], "fails": [], "warns": []}
total_tris = 0
all_mats = set()
images = {}

for o in objs:
    info = {"name": o.name, "type": o.type}
    if o.type == 'ARMATURE':
        deform = [b for b in o.data.bones if b.use_deform]
        info["bones"] = len(o.data.bones); info["deform_bones"] = len(deform)
        if len(deform) > MAX_BONES:
            report["fails"].append(f"{o.name}: {len(deform)} deform bones > {MAX_BONES}")
        report["objects"].append(info); continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    ngons = sum(1 for p in me.polygons if len(p.vertices) > 4)
    info.update(tris=tris, verts=len(me.vertices), ngons=ngons,
                uv_maps=len(me.uv_layers),
                modifiers=[m.type for m in o.modifiers])
    # non-manifold / boundary edges
    edge_faces = {}
    for p in me.polygons:
        for ek in p.edge_keys:
            edge_faces[ek] = edge_faces.get(ek, 0) + 1
    info["boundary_edges"] = sum(1 for c in edge_faces.values() if c == 1)
    info["nonmanifold_edges"] = sum(1 for c in edge_faces.values() if c > 2)
    ev.to_mesh_clear()
    total_tris += tris
    mats = [s.material.name for s in o.material_slots if s.material]
    info["materials"] = mats
    all_mats.update(mats)
    # transforms
    if any(abs(s - 1) > 1e-4 for s in o.scale):
        report["warns"].append(f"{o.name}: scale not applied {tuple(round(s,3) for s in o.scale)}")
    if o.parent is None and any(abs(r) > 1e-4 for r in o.rotation_euler):
        report["warns"].append(f"{o.name}: rotation not applied")
    if not info["uv_maps"]:
        report["fails"].append(f"{o.name}: no UV map")
    if info["nonmanifold_edges"]:
        report["warns"].append(f"{o.name}: {info['nonmanifold_edges']} non-manifold edges")
    if len(mats) > MAX_MATERIALS:
        report["fails"].append(f"{o.name}: {len(mats)} materials > {MAX_MATERIALS}")
    if not mats:
        report["warns"].append(f"{o.name}: no material")
    # skin influences
    arm_mod = [m for m in o.modifiers if m.type == 'ARMATURE']
    if arm_mod and o.vertex_groups:
        deform_names = set()
        if arm_mod[0].object:
            deform_names = {b.name for b in arm_mod[0].object.data.bones if b.use_deform}
        idx = {g.index for g in o.vertex_groups if g.name in deform_names}
        maxinf = 0
        for v in o.data.vertices:
            n = sum(1 for g in v.groups if g.group in idx and g.weight > 1e-4)
            maxinf = max(maxinf, n)
        info["max_influences"] = maxinf
        unweighted = sum(1 for v in o.data.vertices
                         if not any(g.group in idx and g.weight > 1e-4 for g in v.groups))
        info["unweighted_verts"] = unweighted
        if unweighted:
            report["fails"].append(f"{o.name}: {unweighted} verts have no bone weight (they won't move) — "
                                   "assign to nearest bone, see references/characters.md")
        if maxinf > MAX_INFLUENCES:
            report["fails"].append(f"{o.name}: up to {maxinf} bone influences > {MAX_INFLUENCES}")
    # textures + non-exportable nodes
    for s in o.material_slots:
        m = s.material
        if not (m and m.use_nodes): continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                w, h = n.image.size
                images[n.image.name] = (w, h)
            elif n.type in {'TEX_NOISE', 'TEX_VORONOI', 'TEX_WAVE', 'VALTORGB', 'AMBIENT_OCCLUSION',
                            'BEVEL', 'TEX_GRADIENT', 'TEX_MUSGRAVE', 'NEW_GEOMETRY', 'LAYER_WEIGHT', 'FRESNEL'}:
                msg = f"{m.name}: procedural node '{n.type}' will not export — bake it"
                if msg not in report["warns"]: report["warns"].append(msg)
    report["objects"].append(info)

for name, (w, h) in images.items():
    pot = lambda x: x > 0 and (x & (x - 1)) == 0
    if not (pot(w) and pot(h)):
        report["warns"].append(f"texture {name} {w}x{h} not power-of-two")
    if max(w, h) > MAX_TEXTURE:
        report["fails"].append(f"texture {name} {w}x{h} > {MAX_TEXTURE}")

if TILE_SIZE:
    h = TILE_SIZE / 2
    for o in objs:
        if o.type != 'MESH': continue
        co = [o.matrix_world @ v.co - o.matrix_world.translation for v in o.data.vertices]
        xr = (min(c.x for c in co), max(c.x for c in co)); yr = (min(c.y for c in co), max(c.y for c in co))
        if abs(xr[0] + h) > 1e-3 or abs(xr[1] - h) > 1e-3 or abs(yr[0] + h) > 1e-3 or abs(yr[1] - h) > 1e-3:
            report["fails"].append(f"{o.name}: footprint x{tuple(round(a,3) for a in xr)} y{tuple(round(a,3) for a in yr)} != ±{h} (origin must be tile centre)")
        r = lambda a: round(a, 4)
        L = sorted((r(c.y), r(c.z)) for c in co if abs(c.x + h) < 1e-4); R = sorted((r(c.y), r(c.z)) for c in co if abs(c.x - h) < 1e-4)
        F = sorted((r(c.x), r(c.z)) for c in co if abs(c.y + h) < 1e-4); B = sorted((r(c.x), r(c.z)) for c in co if abs(c.y - h) < 1e-4)
        info = {"left_right_match": L == R, "front_back_match": F == B}
        report["tile_seams"] = info
        if L != R:
            report["fails"].append(f"{o.name}: left/right edge vertices differ -> visible seam when tiled along X")
        if F != B:
            report["warns"].append(f"{o.name}: front/back edge vertices differ — fine if the tile only repeats along X")

report["total_tris"] = total_tris
report["total_materials"] = sorted(all_mats)
report["textures"] = images
report["budget"] = dict(tris=MAX_TRIS, materials=MAX_MATERIALS, texture=MAX_TEXTURE)
if total_tris > MAX_TRIS:
    report["fails"].append(f"total tris {total_tris} > budget {MAX_TRIS}")
elif total_tris < MAX_TRIS * 0.1 and MAX_TRIS > 300:
    report["warns"].append(f"total tris {total_tris} far under budget {MAX_TRIS} — fine if it reads well, else add silhouette detail")
report["verdict"] = "FAIL" if report["fails"] else ("WARN" if report["warns"] else "PASS")
print(json.dumps(report, indent=1))
result = report
