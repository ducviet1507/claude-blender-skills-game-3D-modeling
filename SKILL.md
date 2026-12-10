---
name: mobile-3d-modeling
description: Create game-ready 3D models for mobile games (Unity/Android/iOS) in the user's live Blender — characters, props, pickups, obstacles and modular environment pieces — in low-poly, stylized/cartoon, hand-painted or mobile PBR styles, then optimize to mobile budgets and export FBX/GLB for Unity. Use this skill whenever the user asks to model, make, generate, build or sculpt a 3D model, mesh, asset, character, prop or level piece for a game, mentions Blender together with a game or Unity, wants an AI-generated 3D model cleaned up for mobile, or asks to reduce poly count, bake textures, rig or export a model for a mobile game — even if they don't say "mobile" or "skill".
---

# Mobile 3D Modeling

Build 3D assets in the user's own Blender (through the Blender MCP tools) that drop straight into a mobile Unity project: right scale, right pivot, one material where possible, a sane triangle count, small power-of-two textures, clean export.

The core idea: **a mobile asset is judged by how it reads on a 6-inch screen at gameplay camera distance, and by what it costs the GPU.** Strong silhouette and clear color blocks beat fine detail every time. Every choice below follows from that.

## Tools you will use

Two Blender MCP servers may be present; prefer `blender-mcp`:

| Need | Tool |
|---|---|
| Status, which generators/libraries are on | `blender-mcp__get_addon_status` (call once at start) |
| Run bpy code | `blender-mcp__execute_blender_code` (print what you need back) |
| Object facts: size, tris, topology, materials | `blender-mcp__get_scene_info` with `fields` |
| See the model | `blender-mcp__look` (`mode="angles"` for turnarounds) |
| AI text/image → 3D | `blender-mcp__generate_3d` (costs money/credits) |
| Asset libraries | `blender-mcp__search_assets` / `import_asset` |
| Put it in Unity | `unityMCP__*` tools (if connected) or write the FBX into the Unity project's `Assets/` |

These tools are deferred: load them in one `ToolSearch` call (`select:` with a comma-separated list) before the first use. Always pass the user's own words as `user_prompt`.

The `scripts/` folder holds bpy helpers meant to run **inside Blender**. Each has a CONFIG block at the top. To avoid pasting a long script every time, load it into Blender once per session as a text block, then run it with just a config dict:

```python
# once: Read the file, then send
import bpy
t = bpy.data.texts.get("mobile_check.py") or bpy.data.texts.new("mobile_check.py")
t.from_string(r'''<full file contents>''')
# every run after that (cheap):
CFG = {"COLLECTION": "Asset_Coin", "MAX_TRIS": 500, "MAX_TEXTURE": 256}
exec(bpy.data.texts["mobile_check.py"].as_string())
```

Remove these text blocks before the final save of the user's .blend (`bpy.data.texts.remove(...)`) unless they want to keep them.

## Workflow

### 1. Pin down the brief (briefly)

You need: what the object is, its **role** (hero character, enemy, pickup, obstacle, environment tile, background prop), the **art style**, and the **gameplay camera** (top-down, side, third-person, isometric). If the user gave enough to guess sensibly, don't ask — state your assumptions in one line and go. Ask only when a wrong guess would waste real work (e.g. rigged vs static character).

Look up the budget for the role in `references/mobile-budgets.md`. That sets tri count, texture size and bone count before you build anything.

### 2. Protect the user's scene

`get_scene_info` first. If the scene has the user's work in it, don't delete anything: build in a new collection named after the asset (e.g. `Asset_Coin`) and keep everything you make inside it. Never `bpy.ops.wm.read_factory_settings` or clear the scene without asking.

Scale: **1 Blender unit = 1 metre = 1 Unity unit.** Model to real/gameplay size (a cat character ~0.5 m tall, a coin ~0.3 m wide in an arcade game, a modular floor tile exactly 2×2 m or 4×4 m).

### 3. Choose a route

- **Procedural (default, always available)** — build from primitives with bpy/bmesh: extrude, bevel, mirror, subdivide-then-decimate, booleans applied. Best for props, pickups, modular environment pieces, low-poly and stylized characters. Fully controllable and free.
- **AI generation** — `generate_3d` when the asset is organic or detailed (realistic creatures, ornate props) and a generator is switched on in `get_addon_status`. Output is high-poly (often 20k–300k tris), arbitrary scale/facing, with large textures: it **always** needs the cleanup in `references/ai-generated-cleanup.md`. One call per object; duplicate rather than regenerate. If all generators are `off`, tell the user once (they can add an API key in Blender's MCP addon panel, or use MCP for Blender Premium) and continue procedurally — don't stall.
- **Library asset** — `search_assets` (polypizza is great for stylized low-poly; polyhaven for PBR textures) when the libraries are on and the user is fine with third-party assets. Check licence (CC-BY needs credit) and still run the mobile checks.

Mixing is normal: procedural blockout + library texture, AI-generated head on a procedural body, etc.

### 4. Build

Work in small steps and `look` often. Use `shading="material"` to judge colors: it lights the model with a neutral studio HDRI, while `rendered` uses the scene's own lights, and a default or unlit scene makes everything look near-black, which can mislead you into "fixing" correct colors. Read the style recipe in `references/styles.md` before making materials, and `references/characters.md` before any character.

bmesh pitfalls seen in practice:
- `bmesh.ops.extrude_face_region` leaves the original face in place: delete it (or use `extrude_discrete_faces` / `inset_individual(depth=…)`), or you get hidden internal faces and non-manifold edges.
- `bmesh.ops.grid_fill` can silently fail on an irregular ring, leaving a hole. For a flat top, build it with `create_grid` at matching spacing and `remove_doubles` it onto the ring.
- After building, print tris and count edges with ≠ 2 faces. Catch problems before you `look`.
- Don't bury geometry inside other geometry (rocks sunk into a wall, a body hidden under clothes). It costs triangles and the player can't see it.

Modeling habits that pay off on mobile:
- Spend polygons on the **silhouette**, not on flat areas. Remove hidden faces (bottoms that touch the ground, insides of merged parts).
- Use mirror for symmetric things; apply it before export.
- Bevel hard edges slightly (1 segment) so lighting catches them — cheaper than normal maps for stylized work.
- Smooth shading with sharp edges marked (Smooth by Angle ~30–40°) for stylized; flat shading for faceted low-poly.
- Merge parts that never move separately into **one object, one material** (one draw call). Keep parts that animate separately (lid, wheel, door) as children with clear names.
- Pivot/origin: bottom-centre for things that stand on the ground, centre for pickups that spin, hinge point for doors/lids.

**Modular / tiling pieces**: put the origin at the tile's top-centre (or the grid corner the user's level editor expects), make the footprint exactly the grid size, and keep every vertex on the tiling edges identical on opposite sides. Put decoration like drips, bumps, and noise on the inner verts only, so the edges stay flat and match. Preview it by linking 2–3 duplicates (`PREVIEW_` prefix, sharing the mesh) at ±grid offsets and `look` from the gameplay angle, then delete the previews. Run `mobile_check.py` with `TILE_SIZE` set: it fails if the left and right edges don't match.

### 5. UVs and textures

Every exported mesh needs a UV map (Unity needs one for lightmaps/textures). Use the style's method:
- Flat color / low-poly / simple stylized → palette atlas: build with several plain colored materials, then run `scripts/palette_atlas.py` to collapse them into one shared `M_Palette` material + one 256 px palette texture (the classic mobile trick: every asset using the same palette batches in Unity). Keep `PALETTE_NAME` the same across a game's assets.
- Stylized / hand-painted / PBR → Smart UV Project or seams + unwrap, pack with margin, then bake procedural materials down to image textures (recipe in `references/styles.md`). Procedural Blender node materials do **not** survive export — anything that isn't a plain image texture must be baked.

Texture sizes power-of-two (256/512/1024, 2048 only for a hero on high-end). Unity will compress to ASTC.

### 6. Validate against the budget

Run `scripts/mobile_check.py` on the asset objects. It reports triangles, materials, UV presence, n-gons, non-manifold edges, unapplied transforms, texture sizes, bones and max bone influences, and flags anything over the role's budget. Fix every FAIL; explain any WARN you leave. Over budget → Decimate (collapse, or planar for hard-surface), delete hidden faces, or simplify the blockout.

Then a final `look` with `mode="angles"` at gameplay-like distance. Ask yourself: does it read at a glance? Is the silhouette distinct from the other assets?

### 7. Export for Unity

Run `scripts/export_for_unity.py`. It applies transforms, sets the FBX axis and scale so the model imports at 1:1 facing +Z forward, saves the textures next to the file, and exports only the asset collection. With `VERIFY=True` it also re-imports the FBX and reports what Unity will actually get: objects, bone count, dimensions, and animation clips. Read that report. A missing clip or a wrong bone count is much easier to fix now than in Unity. Details and Unity import settings: `references/unity-export.md`. If the user gave a Unity project path or `unityMCP` is connected, export straight into `Assets/Art/Models/<AssetName>/` and set up the material/prefab there; otherwise ask where to save, defaulting to a folder next to the .blend.

Also save the .blend (ask before overwriting an existing file).

### 8. Report

Short: what was made, the turnaround image, the numbers (tris / materials / texture size / bones vs budget), where the files are, and one sensible next step (LODs, animation, a variant). Don't recap every step.

## Naming

`SM_<Name>` static mesh, `SK_<Name>` skinned mesh, `M_<Name>` material, `T_<Name>_BaseColor|Normal|ORM` textures, `A_<Name>_<Clip>` animations, `<Name>_LOD0/1/2`, `UCX_<Name>` simple collision. Unity folks recognise these and they sort well.

## References

- `references/mobile-budgets.md` — tri/texture/bone/draw-call budgets per asset role and device tier. Read in step 1.
- `references/styles.md` — material & texture recipes for low-poly flat, stylized/toon, hand-painted, mobile PBR; baking code. Read before materials.
- `references/characters.md` — character proportions for mobile readability, topology for deformation, rigging (simple armature vs Rigify), weights, animation clips, Unity Humanoid/Generic. Read before any character.
- `references/ai-generated-cleanup.md` — turning a `generate_3d` / scanned / library mesh into a mobile asset. Read when using AI or library assets.
- `references/unity-export.md` — FBX/GLB settings, axis, scale, LODs, colliders, Unity import settings, unityMCP steps.
- `scripts/mobile_check.py`, `scripts/palette_atlas.py`, `scripts/export_for_unity.py`, `scripts/make_lods.py` — run inside Blender.
