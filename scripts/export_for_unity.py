# export_for_unity.py — run inside Blender via execute_blender_code.
# Applies transforms, saves textures next to the export, exports FBX (or GLB) for Unity
# at 1:1 scale with +Z forward (model faces -Y in Blender).
# Edit CONFIG, send as `code`.

# ---- CONFIG ----
COLLECTION = "Asset_Coin"     # export everything in this collection ("" = current selection)
EXPORT_DIR = ""               # absolute folder, e.g. r"D:\MyGame\Assets\Art\Models\Coin"; "" = //export/<name>
NAME = "SM_Coin"              # file name without extension
FORMAT = "FBX"                # "FBX" or "GLB"
APPLY_TRANSFORMS = True       # apply rot+scale on meshes (skipped for skinned meshes' armature children)
EXCLUDE_SUFFIXES = ("_High", "PREVIEW_") # objects to leave out (bake sources, tiling previews)
VERIFY = True                 # re-import the FBX and report what Unity will get, then remove it
# ----------------
globals().update(globals().get("CFG", {}))  # overrides when run via exec with CFG={...}

import bpy, os, json

if COLLECTION:
    objs = [o for o in bpy.data.collections[COLLECTION].all_objects]
else:
    objs = list(bpy.context.selected_objects)
objs = [o for o in objs if not (o.name.endswith(EXCLUDE_SUFFIXES) or o.name.startswith(EXCLUDE_SUFFIXES)) and o.type in {'MESH', 'ARMATURE', 'EMPTY'}]

if EXPORT_DIR:
    out_dir = bpy.path.abspath(EXPORT_DIR)
elif bpy.data.filepath:
    out_dir = bpy.path.abspath("//export/" + NAME)
else:
    raise RuntimeError("Save the .blend first or set EXPORT_DIR to an absolute path")
os.makedirs(out_dir, exist_ok=True)
tex_dir = os.path.join(out_dir, "Textures"); os.makedirs(tex_dir, exist_ok=True)

if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

# make sure everything is visible & selectable for export
for o in objs:
    o.hide_set(False); o.hide_viewport = False; o.hide_select = False

if APPLY_TRANSFORMS:
    bpy.ops.object.select_all(action='DESELECT')
    meshes = [o for o in objs if o.type == 'MESH' and o.data.users == 1
              and not any(m.type == 'ARMATURE' for m in o.modifiers)]
    for o in meshes:
        o.select_set(True)
    if meshes:
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

# save every image used by the exported materials as PNG in Textures/
saved = []
for o in objs:
    if o.type != 'MESH': continue
    for s in o.material_slots:
        m = s.material
        if not (m and m.use_nodes): continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image and n.image.name not in saved:
                img = n.image
                p = os.path.join(tex_dir, bpy.path.clean_name(img.name) + ".png")
                try:
                    img.save(filepath=p)          # Blender 3.4+: writes a copy, raw pixels
                except TypeError:
                    img.filepath_raw = p; img.file_format = 'PNG'; img.save()
                img.filepath = p                  # so the FBX references the saved PNG
                saved.append(img.name)

bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]

if FORMAT.upper() == "GLB":
    path = os.path.join(out_dir, NAME + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True)
else:
    path = os.path.join(out_dir, NAME + ".fbx")
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True,
        object_types={'MESH', 'ARMATURE', 'EMPTY'},
        apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
        bake_space_transform=True, use_mesh_modifiers=True, mesh_smooth_type='FACE',
        add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X',
        use_armature_deform_only=True, bake_anim=True, bake_anim_use_all_actions=True,
        bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.5,
        path_mode='COPY', embed_textures=False)

result = {"exported": path, "size_kb": round(os.path.getsize(path) / 1024, 1),
          "objects": [o.name for o in objs], "textures": sorted(os.listdir(tex_dir))}

if VERIFY and path.endswith(".fbx"):
    before, acts_before = set(bpy.data.objects), set(bpy.data.actions)
    mats_before, imgs_before = set(bpy.data.materials), set(bpy.data.images)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    new_acts = [a for a in bpy.data.actions if a not in acts_before]
    result["reimport"] = {o.name: {"type": o.type,
                                   "bones": len(o.data.bones) if o.type == 'ARMATURE' else None,
                                   "dims": [round(d, 3) for d in o.dimensions]} for o in new}
    result["clips"] = [a.name.split("|")[-1] for a in new_acts]   # Unity shows them as "<Armature>|<Action>"
    for o in new:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d and d.users == 0:
            (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.armatures).remove(d)
    for a in new_acts: bpy.data.actions.remove(a)
    for m in [m for m in bpy.data.materials if m not in mats_before]: bpy.data.materials.remove(m)
    for i in [i for i in bpy.data.images if i not in imgs_before]: bpy.data.images.remove(i)
print(json.dumps(result, indent=1))
