---
name: roblox-keyframe-coach
description: Animate game characters and props in Blender using the 12 principles of animation adapted for Roblox and game engines (responsiveness, loops, blending, root motion, overlap, arcs, export), and audit finished actions for loop seams, quaternion flips, linear leftovers, missing overlap, twinning, floor clipping, and foot sliding. Use when blocking, polishing, reviewing, or exporting a character, creature, or weapon animation in Blender, or when an animation looks stiff, floaty, slidey, or pops in-engine.
---

# Roblox Keyframe Coach

Block, spline, polish, audit, and export Roblox R15/R6 and humanoid game animations in Blender 5.x using the 12 principles adapted for responsive gameplay.

## Workflow

1. **Confirm target and style**: target engine (`roblox` default, or `unity`/`unreal`/`godot`), style (`Anime/snappy`, `Blocky/rigid-part`, `Stylized/cartoony`, or `Realistic`), loop vs. one-shot, root motion vs. in-place, and player-triggered vs. AI/cinematic.
2. **Inspect rig**: list armature bones, active action, fps, frame range, and each leg's lowest bone (passed to `audit(..., feet=[...])`).
3. **Plan timing**: write down every key pose and frame number before keying (startup, active, hit-stop, recovery). Use the budgets in `Style Dials and 12 Principles`.
4. **Block (pose-to-pose)**: key only main poses on shared frames with `CONSTANT` interpolation so timing and silhouette read first.
5. **Breakdowns and arcs**: add in-betweens that place hands, feet, head, and weapon tips on clean circular arcs (Motion Paths). Straight paths between keys mean a breakdown is missing.
6. **Spline and overlap**: convert to `BEZIER` (or combat easings from `Roblox Animation Polish and Combat Toolkit reference`), offset overlapping parts (chest, head, hands, hair, cloth) `1–3` frames after the hips, add overshoot and settle, keep quaternion signs continuous.
7. **Audit**: run `audit(arm_name, engine="roblox", loop=..., feet=[...])` on the active action. Treat warnings as concrete measurements to fix, never skip them.
8. **Inspect visually**: render one contact sheet per view (side and gameplay 3/4 camera) and watch full speed and slow motion.
9. **Export**: follow `Engine Export Rules` (no bone scale keys for Roblox; bake constraints before export).

Blender 5.x note: `action.fcurves` is replaced by `bpy_extras.anim_utils.action_get_channelbag_for_slot(action, obj.animation_data.action_slot).fcurves`.

## References

- Style dials, 12 principles, frame budgets, and game rules: notes title="Roblox Keyframe Coach reference" section="Style Dials and 12 Principles"
- Multi-leg creature gaits and phase tables: notes title="Roblox Keyframe Coach reference" section="Multi-Leg Gaits"
- Engine export settings (Roblox, Unreal, Unity, Godot): notes title="Roblox Keyframe Coach reference" section="Engine Export Rules"
- Read-only action auditor (seams, flips, overlap, twinning): notes title="Roblox Keyframe Coach reference" section="Audit Toolkit Part 1"
- Read-only action auditor (floor clipping and foot slide): notes title="Roblox Keyframe Coach reference" section="Audit Toolkit Part 2"
- Combat easing, foot planting, adaptive smoothing, weight/spiral overlap, and anatomy checks: notes title="Roblox Animation Polish and Combat Toolkit reference" section="Combat Easing and Pose Engine"

- Cheap `ffmpeg` contact sheets and slow wave gait rules: notes title="Roblox Keyframe Coach reference" section="Cheap Contact Sheets and Wave Gait"
