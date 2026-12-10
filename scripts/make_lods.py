# make_lods.py — run inside Blender via execute_blender_code.
# Creates <Base>_LOD1, _LOD2 ... copies of a static mesh with Decimate, renames the
# source to <Base>_LOD0 and parents all under an empty <Base> (Unity builds an LOD Group).
# Not for skinned meshes (decimate those by hand and re-check weights).

# ---- CONFIG ----
SOURCE = "SM_Rock"       # mesh object name
RATIOS = [0.5, 0.22]     # LOD1, LOD2 ... as fraction of LOD0 tris
PLANAR = False           # True for hard-surface/flat-sided objects (planar decimate first)
# ----------------
globals().update(globals().get("CFG", {}))  # overrides when run via exec with CFG={...}

import bpy, json
src = bpy.data.objects[SOURCE]
base = SOURCE[:-5] if SOURCE.endswith("_LOD0") else SOURCE
coll = src.users_collection[0]

root = bpy.data.objects.get(base) if bpy.data.objects.get(base) and bpy.data.objects[base].type == 'EMPTY' else None
if root is None:
    root = bpy.data.objects.new(base if base != src.name else base + "_Root", None)
    coll.objects.link(root)
    root.location = src.location.copy()
src.name = base + "_LOD0"
if root.name != base and bpy.data.objects.get(base) is None:
    root.name = base
src.parent = root
src.matrix_parent_inverse = root.matrix_world.inverted()

def tris(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
    t = sum(len(p.vertices) - 2 for p in m.polygons); e.to_mesh_clear(); return t

out = {"LOD0": tris(src)}
for i, r in enumerate(RATIOS, start=1):
    name = f"{base}_LOD{i}"
    old = bpy.data.objects.get(name)
    if old: bpy.data.objects.remove(old, do_unlink=True)
    o = src.copy(); o.data = src.data.copy(); o.name = name
    coll.objects.link(o); o.parent = root
    if PLANAR:
        mp = o.modifiers.new("Planar", 'DECIMATE'); mp.decimate_type = 'DISSOLVE'; mp.angle_limit = 0.0873
    md = o.modifiers.new("LOD", 'DECIMATE'); md.ratio = r; md.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    o.hide_set(True)
    out[f"LOD{i}"] = tris(o)

result = {"root": root.name, "tris": out}
print(json.dumps(result, indent=1))
