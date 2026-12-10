# Characters for mobile

## Readability first

At phone size the player sees a silhouette and 2–3 color blocks. So:
- Exaggerate: big head (stylized 1:2–1:3 head:body), big hands/feet, thick limbs. Even "semi-realistic" mobile characters push proportions ~10–20%.
- A unique, high-contrast feature per character (hat, tail, scarf, color) — that's how players tell them apart.
- Faces: eyes as separate simple meshes or painted on texture. For blinking/expressions, a small eye texture atlas with UV offset (animated in Unity) is cheaper than blend shapes.
- Test with `look` at small `max_size` (e.g. 256) — if it doesn't read there, it won't read in game.

## Topology for deformation

- Quads in deforming areas; triangles fine on rigid parts.
- 3 edge loops at each bending joint (elbow, knee, wrist, neck, shoulder, hip); loops at the shoulder/hip follow the joint direction.
- Mirror modifier during modeling (X axis, clipping on), apply before rigging.
- In Blender, model the character **facing −Y** (the Front view looks at its face). The exporter's axis settings turn that into Unity's +Z forward.
- Stand on the origin: feet at Z=0, centred on X/Y. T-pose or A-pose for rigging (A-pose deforms shoulders better; Unity Humanoid accepts both).

## Rig choice

| Need | Rig |
|---|---|
| Static mascot, spins/bobs only | No rig — animate the transform in Unity |
| Simple creature (cat, slime, blob), few clips | Hand-built armature, 10–25 bones |
| Humanoid that should share Unity animations (Mixamo, asset store) | Humanoid-compatible armature (hips→spine→chest→neck→head, shoulder→upper arm→lower arm→hand, upper leg→lower leg→foot→toes), import as Unity **Humanoid** |
| Complex, many clips | Rigify for animating, then export only DEF bones (deform bones), ≤ 40 |

Hand-built armature via bpy: `bpy.data.armatures.new`, edit bones with head/tail positions; name bones clearly with `.L/.R` suffixes; then parent mesh with `bpy.ops.object.parent_set(type='ARMATURE_AUTO')` (automatic weights). Check weights afterward with `get_scene_info(fields=['weights'])`, and limit influences: `bpy.ops.object.vertex_group_limit_total(limit=4)` then `vertex_group_normalize_all()`.

Quadrupeds (cats/dogs): root → hips → spine1 → spine2 → chest → neck → head (+ ears, jaw optional); 4 legs × 3–4 bones; tail 3–5 bones. ~25–30 bones total. Use **Generic** rig type in Unity.

Stylized characters built from separate overlapping pieces (eyes, highlights, nose, belly patch) are normal and fine. Automatic weights often leave the small pieces with **no weights**, and those pieces then float in place while the body animates. `mobile_check.py` reports this as `unweighted_verts`. Fix it by giving each such vertex to the nearest deform bone:

```python
import bpy
from mathutils.geometry import intersect_point_line
mesh, rig = bpy.data.objects['SK_X'], bpy.data.objects['Rig_X']
bones = [b for b in rig.data.bones if b.use_deform]
def d(co, b):
    h, t = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
    p, f = intersect_point_line(co, h, t); f = max(0, min(1, f))
    return (co - (h + (t - h) * f)).length
for v in mesh.data.vertices:
    if not any(g.weight > 1e-4 for g in v.groups):
        co = mesh.matrix_world @ v.co
        b = min(bones, key=lambda b: d(co, b))
        mesh.vertex_groups.get(b.name, None) or mesh.vertex_groups.new(name=b.name)
        mesh.vertex_groups[b.name].add([v.index], 1.0, 'REPLACE')
```

If automatic weights fail ("Bone Heat Weighting failed"), usually the mesh has disconnected/overlapping parts or is tiny: merge by distance, ensure scale ~real size, apply transforms, or fall back to `ARMATURE_ENVELOPE` and fix.

## Animation clips

Typical mobile set: Idle, Walk/Run, Jump (or Jump_Start/Loop/Land), Hit, Die/Fail, Celebrate/Win. Short loops (Idle 1–2 s, Run 0.5–0.8 s at 30 fps). One Blender Action per clip, named `A_<Char>_<Clip>`; push each to the NLA (or mark fake user) so the FBX exporter writes all of them (`bake_anim_use_all_actions=True`). Loop clips: first and last key identical.

Keyframing bones from bpy: set `pose_bone.rotation_mode = 'XYZ'` first (the default is quaternion, so `rotation_euler` keys won't play). Bone-local axes: for a vertical bone, local Y points up, so a bounce is `location.y`. Squash a vertical bone with `scale = (1+k, 1-k·…, 1+k)`; it squashes the children too, which is usually what you want for a cartoon bounce. Check the clip with `look(mode="frames")`. In the FBX, clips arrive in Unity named `<Armature>|<Action>`.

For rhythm/music games, consider clips timed to a beat (e.g. a 120 BPM bounce = 0.5 s cycle) so they can sync to the song.

## Mobile skinning cost

- Bones ≤ 40 hero, ≤ 30 enemies; influences ≤ 4 (2 for crowds).
- No blend shapes unless needed (they cost memory and CPU on mobile). If used, keep few and only on the head mesh.
- Split rigid accessories (sword, hat) to separate objects parented to a bone instead of skinning them — cheaper and swappable.
