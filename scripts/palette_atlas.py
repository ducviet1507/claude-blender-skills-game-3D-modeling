# palette_atlas.py — run inside Blender via execute_blender_code.
# Collapses each object's flat-colored materials into ONE material that samples a
# shared palette texture. Each face's UVs are moved to the centre of its color's cell.
# Many assets can share the same palette image (same PALETTE_NAME) -> Unity batches them.
#
# Use for low-poly / flat / simple stylized assets. Edit CONFIG, send as `code`.

# ---- CONFIG ----
OBJECTS = []                 # mesh names; [] = meshes in COLLECTION or selection
COLLECTION = ""
PALETTE_NAME = "T_Palette"   # shared image name (also the PNG file name)
MATERIAL_NAME = "M_Palette"  # shared material name
GRID = 16                    # 16x16 = 256 colour cells; keep fixed once assets use it
SIZE = 256                   # image px (power of two); cell = SIZE/GRID px
UV_NAME = "UVMap"
ROUGHNESS = 0.8
SAVE_DIR = "//textures"      # relative to .blend; ignored (image packed) if file unsaved
# ----------------
globals().update(globals().get("CFG", {}))  # overrides when run via exec with CFG={...}

import bpy, os, json

def lin2srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055

def base_color(mat):
    if mat is None:
        return (0.8, 0.8, 0.8)
    if mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                inp = n.inputs['Base Color']
                if not inp.is_linked:
                    return tuple(inp.default_value[:3])
            if n.type in {'EMISSION', 'BSDF_DIFFUSE'}:
                inp = n.inputs['Color']
                if not inp.is_linked:
                    return tuple(inp.default_value[:3])
    return tuple(mat.diffuse_color[:3])

def gather():
    if OBJECTS:
        return [bpy.data.objects[n] for n in OBJECTS if n in bpy.data.objects]
    if COLLECTION and COLLECTION in bpy.data.collections:
        return list(bpy.data.collections[COLLECTION].all_objects)
    return list(bpy.context.selected_objects)

objs = [o for o in gather() if o.type == 'MESH']

img = bpy.data.images.get(PALETTE_NAME)
if img is None:
    img = bpy.data.images.new(PALETTE_NAME, SIZE, SIZE, alpha=False)
    img["palette_colors"] = []
colors = [tuple(c) for c in img.get("palette_colors", [])]

def key(c):  # quantise so near-identical colours share a cell
    return tuple(round(x, 3) for x in c)

def cell_of(c):
    k = key(c)
    for i, e in enumerate(colors):
        if key(e) == k:
            return i
    if len(colors) >= GRID * GRID:
        raise RuntimeError("palette full")
    colors.append(k)
    return len(colors) - 1

for o in objs:
    me = o.data
    slot_cells = [cell_of(base_color(s.material)) for s in o.material_slots] or [cell_of((0.8, 0.8, 0.8))]
    uv = me.uv_layers.get(UV_NAME) or (me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name=UV_NAME))
    me.uv_layers.active = uv
    for p in me.polygons:
        ci = slot_cells[min(p.material_index, len(slot_cells) - 1)]
        cx, cy = ci % GRID, ci // GRID
        u = (cx + 0.5) / GRID
        v = (cy + 0.5) / GRID
        for li in p.loop_indices:
            uv.data[li].uv = (u, v)
        p.material_index = 0

# paint image
px = [0.0] * (SIZE * SIZE * 4)
cell = SIZE // GRID
for i, c in enumerate(colors):
    cx, cy = i % GRID, i // GRID
    s = [lin2srgb(max(0.0, min(1.0, x))) for x in c]
    for y in range(cy * cell, (cy + 1) * cell):
        for x in range(cx * cell, (cx + 1) * cell):
            j = (y * SIZE + x) * 4
            px[j:j + 4] = [s[0], s[1], s[2], 1.0]
img.pixels[:] = px
img["palette_colors"] = [list(c) for c in colors]

# shared material
mat = bpy.data.materials.get(MATERIAL_NAME) or bpy.data.materials.new(MATERIAL_NAME)
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (400, 0)
bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); bsdf.location = (100, 0)
bsdf.inputs['Roughness'].default_value = ROUGHNESS
bsdf.inputs['Metallic'].default_value = 0.0
tex = nt.nodes.new('ShaderNodeTexImage'); tex.location = (-250, 0)
tex.image = img; tex.interpolation = 'Closest'
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

old_mats = set()
for o in objs:
    for s in o.material_slots:
        if s.material and s.material != mat:
            old_mats.add(s.material.name)
    o.data.materials.clear()
    o.data.materials.append(mat)

# remove temp materials no longer used anywhere
for n in old_mats:
    m = bpy.data.materials.get(n)
    if m and m.users == 0:
        bpy.data.materials.remove(m)

# save or pack
saved = None
if bpy.data.filepath:
    d = bpy.path.abspath(SAVE_DIR); os.makedirs(d, exist_ok=True)
    path = os.path.join(d, PALETTE_NAME + ".png")
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    saved = path
else:
    img.pack()

result = {"objects": [o.name for o in objs], "palette_cells_used": len(colors),
          "image": img.name, "saved_to": saved or "packed in .blend (file unsaved)",
          "material": mat.name}
print(json.dumps(result, indent=1))
