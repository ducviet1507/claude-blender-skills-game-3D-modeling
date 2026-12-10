# Mobile budgets

Defaults for a mid-range phone (roughly 2021+ Android / iPhone 11+) running at 60 fps. Scale down ~40% for low-end targets, up ~50% for high-end-only games. If the user gives their own budget, theirs wins.

"Tris" = triangles after triangulation (what the GPU draws), not Blender's face count. `mobile_check.py` counts them.

## Per asset role

| Role | Tris | Materials | Texture | Bones | Notes |
|---|---|---|---|---|---|
| Hero / player character | 3,000–8,000 | 1 (2 max) | 1024 (512 on low-end) | ≤ 40 | Seen close, constantly. Spend on face & hands silhouette. |
| Enemy / NPC (several on screen) | 1,500–4,000 | 1 | 512 | ≤ 30 | Many instances → GPU skinning cost adds up. |
| Crowd / tiny character | 300–1,200 | 1 | 256 / shared palette | ≤ 15 | Often no fingers, no face geometry. |
| Pickup / coin / gem / power-up | 50–500 | 1 shared | palette or 128–256 | 0 | Usually dozens on screen — keep tiny, share material. |
| Obstacle / interactive prop | 200–1,500 | 1 | 256–512 | 0–5 | |
| Hero prop (vehicle, boss weapon) | 1,500–5,000 | 1–2 | 512–1024 | 0–15 | |
| Modular environment piece (tile, wall, platform) | 100–2,000 | shared atlas | atlas 1024–2048 shared by the set | 0 | Must tile exactly on a grid. |
| Background / skyline prop | 50–500 | shared | shared atlas | 0 | Seen far; silhouette only. |

## Whole-scene targets (what the assets add up to)

- Visible triangles per frame: ~100k–300k mid-range, ≤ 100k low-end.
- Draw calls (SetPass/batches): ≤ 100–150. One material per object and shared atlases are the main lever.
- Skinned meshes on screen: keep ≤ ~10–15 at once on mid-range.
- Texture memory: a whole level ideally ≤ 100–150 MB after ASTC compression.

## Rules of thumb

- Bone influences per vertex: ≤ 4 (Unity mobile default quality uses 2 or 4 — design for 2 on low-end).
- Textures power-of-two, square preferred. Use ASTC 6x6 (good) / 8x8 (smaller) in Unity.
- Prefer vertex color or a palette texture over unique textures for flat styles.
- No transparent/alpha-blended materials unless essential (overdraw is the #1 mobile GPU killer); prefer alpha-clip (cutout) for foliage/fences, and keep the cutout area small.
- Normal maps are fine on mid/high but often unnecessary for stylized; a bevel + smooth shading usually reads better at phone size.
- LODs: worth it for anything > ~1,500 tris that can be seen far away. LOD1 ≈ 50%, LOD2 ≈ 20–25% of LOD0. Pickups and tiles usually don't need LODs.
- Texel density: keep consistent across a set (e.g. ~256 px per metre for mid-range props) so nothing looks blurrier than its neighbours.
