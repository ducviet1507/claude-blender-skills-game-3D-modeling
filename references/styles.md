# Style recipes

Blender materials export to Unity only as: base color (+ image texture), metallic/roughness values or textures, normal map, emission, alpha. Node tricks (noise, gradients, color ramps, AO nodes) do not export — **bake them** to images or the model arrives grey.

Principled BSDF input names (Blender 4.x/5.x): `Base Color`, `Metallic`, `Roughness`, `Normal`, `Emission Color`, `Emission Strength`, `Alpha`.

## 1. Low-poly flat color

Look: faceted shapes, solid color per face group, no texture detail.

- Model with few faces; flat shading (`for p in mesh.polygons: p.use_smooth = False`).
- Assign colors as separate simple materials (`M_Tmp_Red`, ...) while modeling — fast to iterate.
- Finish with `scripts/palette_atlas.py`: collapses all those materials into one `M_<Asset>` with a small palette PNG; each face's UVs are squeezed into its color's cell. All low-poly assets can share one palette image so Unity can batch them.
- Unity shader: URP/Simple Lit or Unlit + baked lighting; or a custom flat-shaded shader.
- Palette advice: 3–5 values per hue (light, mid, shadow), saturated mids, avoid pure black/white.

## 2. Stylized / cartoon

Look: chunky rounded shapes, exaggerated proportions, smooth shading, clean color areas, sometimes toon shading + outline.

- Model low (subdivide once max, then apply), bevel edges with 2 segments on hero shapes, Smooth by Angle ~40°.
- Color: palette atlas (as above) works great; or a 256–512 gradient-ramp texture for soft color transitions (bake it).
- Optional soft AO baked into base color gives depth cheaply on mobile (see baking below; bake type `AO`, multiply over color).
- Toon look in Unity: a toon/cel shader + inverted-hull outline. If the user wants outlines *in the mesh* (no shader), duplicate the mesh, Solidify modifier with flipped normals, black backface-culled material — but this doubles tris, so mention the cost.
- Characters: big head (1:2–1:3 head-to-body), big eyes, simple hands (mitten or 3 fingers).

## 3. Hand-painted

Look: low-poly mesh, detail and lighting painted into one diffuse texture (WoW / mobile RPG look). Usually unlit or minimal lighting.

- Clean UVs matter most: mark seams on hidden edges, unwrap, straighten big flat islands, pack with 4–8 px margin at target res. Mirror UVs for symmetric parts to double texel density.
- Texture: 512–1024 base color only, no normal/roughness.
- Generating the paint procedurally in Blender: build a node material with gradient top-light (Geometry/Normal Z → color ramp), edge highlights (Bevel/Pointiness via `Geometry > Pointiness` in Cycles, or curvature from AO), color variation noise; then **bake Diffuse (color only) or Emit** to the image. Then optionally offer the user to texture-paint over it in Blender's Texture Paint mode.
- Bake top-down "fake light" into the texture; in Unity use Unlit or a very soft lit shader.

## 4. Semi-realistic mobile PBR

Look: realistic materials, but budget-limited.

- Textures: `T_<Name>_BaseColor` (sRGB), `T_<Name>_Normal` (non-color, OpenGL Y+ — Unity's convention), and one packed mask. For URP Lit, metallic in R and smoothness in A of the "Metallic" map is the native layout; for a custom shader, ORM (R=AO, G=Roughness, B=Metallic) is common. Ask which the project uses, default URP Lit layout.
- 1024 for hero, 512 for props. Share material across a set.
- Detail from a high-poly (AI-generated or sculpted) → bake normal map onto the low-poly ("selected to active", cage extrusion ~0.02–0.05 m).
- Polyhaven textures (if library on) are a good source; downscale to 512–1024 before export.

## Baking (Cycles) — reusable snippet

```python
import bpy
def bake(obj_name, img_name, size=1024, bake_type='DIFFUSE', pass_filter={'COLOR'},
         high_poly=None, extrusion=0.03, non_color=False, margin=8):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = 16  # enough for color/normal; use 64+ for AO
    try: scn.cycles.device = 'GPU'
    except Exception: pass
    obj = bpy.data.objects[obj_name]
    img = bpy.data.images.get(img_name) or bpy.data.images.new(img_name, size, size, alpha=False)
    if non_color: img.colorspace_settings.name = 'Non-Color'
    # every material on the target needs an active, selected image node pointing at img
    for slot in obj.material_slots:
        mat = slot.material; mat.use_nodes = True
        nt = mat.node_tree
        n = nt.nodes.get('BAKE_TARGET') or nt.nodes.new('ShaderNodeTexImage')
        n.name = 'BAKE_TARGET'; n.image = img
        for x in nt.nodes: x.select = False
        n.select = True; nt.nodes.active = n
    bpy.ops.object.select_all(action='DESELECT')
    if high_poly:
        bpy.data.objects[high_poly].select_set(True)
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    kw = dict(type=bake_type, margin=margin, use_selected_to_active=bool(high_poly))
    if high_poly: kw['cage_extrusion'] = extrusion
    if bake_type == 'DIFFUSE': kw['pass_filter'] = pass_filter
    bpy.ops.object.bake(**kw)
    return img
```

After baking: save the image to disk (`img.filepath_raw = '//textures/T_X_BaseColor.png'; img.file_format='PNG'; img.save()`), then **replace** the procedural material with a clean one: Image Texture → Principled Base Color (and Normal Map node for normals). Delete the `BAKE_TARGET` nodes. Baking on the user's machine can take a while for 2048 + high samples — prefer 1024 and low samples.

Bake types: `DIFFUSE` (pass_filter `{'COLOR'}` = albedo only), `EMIT` (bake any node graph by routing it into an Emission shader — the most reliable way to flatten procedural color), `NORMAL` (non_color=True, with high_poly), `AO` (non_color=False fine, 64+ samples), `ROUGHNESS`.
