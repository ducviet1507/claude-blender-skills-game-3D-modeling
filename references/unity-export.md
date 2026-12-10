# Export to Unity

## FBX (default for Unity)

`scripts/export_for_unity.py` does this. The settings that matter:

```python
bpy.ops.export_scene.fbx(
    filepath=path, use_selection=True,           # or use_active_collection=True
    object_types={'MESH', 'ARMATURE', 'EMPTY'},
    apply_scale_options='FBX_SCALE_UNITS',        # 1 m in Blender -> scale 1 in Unity
    axis_forward='-Z', axis_up='Y',
    bake_space_transform=True,                    # Unity gets rotation (0,0,0), not -90 on X
    use_mesh_modifiers=True, mesh_smooth_type='FACE',
    use_tspace=False,
    add_leaf_bones=False,                          # no extra "_end" bones
    primary_bone_axis='Y', secondary_bone_axis='X',
    use_armature_deform_only=True,
    bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
    bake_anim_simplify_factor=0.5,
    path_mode='COPY', embed_textures=False,        # textures saved alongside
)
```

Model facing −Y in Blender ⇒ faces +Z (forward) in Unity with these settings.

Before export: apply transforms (rotation & scale) on meshes, check the origin, remove unused materials/vertex groups, name everything per SKILL.md conventions.

## GLB / glTF

Use when the user asks, or for glTFast / web previews: `bpy.ops.export_scene.gltf(filepath=..., export_format='GLB', use_selection=True, export_apply=True, export_yup=True)`. Embeds textures; materials map to PBR nicely. Unity needs the glTFast package to import.

## LODs

`scripts/make_lods.py` duplicates the mesh as `<Name>_LOD1/_LOD2` with Decimate. Export them in the same FBX, parented under an empty `<Name>` — Unity auto-builds an LOD Group from the `_LOD0/_LOD1/_LOD2` suffixes.

## Colliders

Simple collision mesh named `UCX_<Name>` (convex, ≤ 50 tris) if the object needs a custom shape; usually a Box/Capsule/Sphere collider added in Unity is better and cheaper — mention it rather than modeling one.

## Unity import settings to recommend (or set via unityMCP)

- Model tab: Scale Factor 1, Convert Units on, Read/Write off, Optimize Mesh on, Mesh Compression Low/Medium for props, Generate Lightmap UVs only for static environment pieces, Import Blend Shapes off unless used.
- Rig tab: None for static, Generic for creatures/props, Humanoid for human rigs; Optimize Game Objects on.
- Animation tab: set loop time on looping clips.
- Materials: Extract materials, use URP/Lit (PBR) or URP/Simple Lit / Unlit (flat, hand-painted).
- Textures: max size per budget, ASTC 6x6 (Android & iOS), mipmaps on for 3D, sRGB off for normal/mask maps, Texture Type = Normal map for normals.

## With unityMCP connected

1. Export the FBX + textures straight into the project, e.g. `<Project>/Assets/Art/Models/<Name>/`.
2. `refresh_unity` so it imports.
3. Use `manage_asset` / `manage_material` to set the shader and assign textures; `manage_prefabs` to create `<Name>.prefab`; optionally `manage_gameobject` to drop it in the open scene for the user to see.
4. `read_console` to catch import warnings.

Without unityMCP: tell the user the exact output path and the import settings above in 3–5 bullets.
