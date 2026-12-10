# Cleaning up AI-generated or downloaded meshes for mobile

`generate_3d` (Tripo, Hunyuan3D, Hyper3D, Meshy), Sketchfab and scans give dense triangle soup with one big texture. Turn them into a mobile asset:

## Prompting generate_3d

- One object per call, short concrete English: "stylized cartoon orange cat, chunky proportions, sitting" — add the style words that match the game ("low poly", "hand-painted", "cartoon", "PBR realistic").
- Characters you'll rig: ask for "T-pose" / "A-pose" (Meshy: `pose_mode`), arms away from body, mouth closed, no loose accessories.
- If the user has concept art, pass its file path as `image` — far more on-style than text.
- Costs money/credits: generate once, then duplicate. If it's still pending, resume with `job=`.

## Cleanup steps

1. **Inspect**: `get_scene_info(fields=['size','details','topology','materials'])` and `look(mode='angles')`.
2. **Scale & orient**: rotate so the front faces −Y, scale to gameplay size, put base at Z=0, apply transforms.
3. **Fix junk**: merge by distance (0.0001–0.001), delete loose parts/floaters, recalc normals outside, fill obvious holes.
4. **Keep the original** as `<Name>_High` (hidden) — it's the bake source.
5. **Make the low-poly**:
   - Props/hard-surface: Decimate (COLLAPSE) to budget, or Planar for flat-sided objects; triangulated output is fine for static props.
   - Characters that deform: Decimate gives bad deformation. Use Remesh (Quad/Voxel) → Decimate to budget, or (better, if time allows) retopologize a clean low-poly by hand/procedurally around the high-poly with Shrinkwrap. Tell the user that auto-reduced characters deform less nicely than hand-topology.
   - Decimate in steps (e.g. ratio to hit 2× budget, check, then final) and `look` after each — watch eyes, fingers, ears.
6. **UV the low-poly**: Smart UV Project (angle ~66°, island margin 0.02) or seams + unwrap.
7. **Bake** from `<Name>_High` to the low-poly: base color (Diffuse COLOR, selected-to-active) and, for PBR, normal. 512–1024. Recipe in `styles.md`.
8. **Replace materials** with one clean image-texture material. Delete the original 2048–4096 textures from the export.
9. Run `mobile_check.py`, then delete or exclude the `_High` object from the export collection.

## Library assets

polypizza models are usually already low-poly — often only need scale, pivot, material merge (palette_atlas.py if they use flat colors) and naming. Sketchfab varies wildly; check face count in search results before importing. Note any CC-BY credit the user must give.
