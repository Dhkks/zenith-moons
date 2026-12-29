---
name: roblox-character-animation
description: Create, polish, audit, export, and verify stylized Roblox R6 and R15 character animations in Blender through Blender MCP and validate playback in Roblox Studio. Covers authentic R6 IK/FK V2.22 and Studio-exported R15 rigs, Motor6D .rbxanim vs skinned FBX export, Bezier curve polish, stud-calibrated foot-slide limits, GIF preview encoding, and Luau animation data hygiene (Euler wrap, joint holes, easing spikes). Use for character animations, walks, runs, idles, attacks, Blender rigs, .rbxanim, FBX export, or animation glitches.
---

# Roblox Character Animation

Author clean, readable Roblox R6 and R15 animations on authentic Studio-derived rigs, export through the exact pipeline matching the rig type, prevent Luau keyframe interpolation bugs, and verify playback inside Roblox Studio.

## When to use

- Creating or polishing Roblox R6/R15 walks, runs, idles, jumps, attacks, or emotes in Blender via Blender MCP.
- Transferring authentic Roblox rigs between Studio and Blender, exporting `.rbxanim` (Motor6D rigs) or FBX (skinned rigs), and generating looping preview GIFs.
- Auditing and fixing robotic motion, foot sliding, loop hitches, 340-degree Euler angle flips, missing-joint rest snaps, or cubic ease-in pops in custom Luau animation players.

## Rules

- **Animate authentic Studio-derived rigs only.** Never animate block proxies or generated rigs. For R6 use Aeresei's pinned R6 IK+FK V2.22 rig (`__PrimaryArmature`, faces Blender `+Y`); for R15 use an actual Studio R15 transferred via Cautioned's plugin (`__*Meta` empty with `RigMeta` in `RIG:`) or a verified Studio skinned R15.
- **Key `pose.bones` in Pose Mode only and eliminate linear final curves.** Discover exact bone names before posing, block in `CONSTANT` interpolation, polish with `BEZIER` in the Graph Editor (`0` final `LINEAR` keys, `0` mesh-object curves), and work in small pose batches verified with front and side renders.
- **Enforce numeric quality and security gates.** Calibrate `scene_units_per_stud` from real measurements (`<= 0.02 studs` planted-foot drift; loop seams `<= 0.0001` loc/scale, `<= 0.1 deg` rot, `<= 0.001` tangent slope). Open untrusted `.blend` files with auto-execution off, keep Cautioned OAuth/live-sync off except during transfer, and use one persistent interactive Blender GUI session.
- **Match export format to rig architecture.** Export Motor6D part rigs to `.rbxanim` via `object.rbxanims_bake_file` (never generic FBX); export skinned R15 rigs to FBX (`Z Forward`, `Y Up`, deform bones only, no leaf bones, 1 active action, 1 sample/frame, no simplification).
- **Validate custom Luau animation data at load time.** Convert poses to `CFrame:Lerp` (or wrap Euler deltas to `[-pi, pi]`), fill sparse joint holes by interpolating nearest neighbors, and flag any 30 fps frame exceeding `40%` of a `>90 deg` swing.

## Workflow

1. **Verify rig and toolchain safely.** Connect to the persistent interactive Blender GUI via Blender MCP, audit rig bone hierarchy and `RigMeta` metadata, save an incremented working copy, and inspect the target Roblox rig with `inspect_instance`.
2. **Block, polish, and audit motion.** Plan timing (default R15, 30 FPS, 24–32 frames, frame 25 seam duplicate for 1–24 loops), pose in small batches with front/side critique, polish Graph Editor Bezier curves, and verify zero mesh curves, zero linear keys, and `<= 0.02 stud` foot drift.
3. **Export and render preview.** Export `.rbxanim` or skinned FBX (excluding `Review` cameras/lights), then render 1–24 PNG frames (excluding seam frame) into a shared-palette looping GIF with exact centisecond pacing.
4. **Validate playback in Roblox Studio.** Use `execute_luau` to load and play the animation on the rig's `Animator` (and run any load-time keyframe hygiene validator), inspect visually with `screen_capture` / `video_capture` at `1x` and `0.25x` via `start_stop_play`, and check `get_console_output`.

## References

- Authentic R6/R15 rig requirements, toolchain versions, and security boundaries: notes title="Roblox Character Animation reference" section="Authentic Rigs Toolchain and Security Boundaries"
- Blender MCP posing protocol, Bezier curve polish, and .rbxanim vs FBX export: notes title="Roblox Character Animation reference" section="Blender MCP Posing Curves and Export"
- Looping GIF preview camera, centisecond timing, and Studio playback checks: notes title="Roblox Character Animation reference" section="Preview Media and Studio Verification"
- Custom Luau keyframe hygiene: Euler 180-degree wrap, joint holes, and easing spikes: notes title="Roblox Character Animation reference" section="Animation Data Hygiene and Load Validation"
- Authoring vs Export Contract and Blender 5 Slotted Actions: notes title="Roblox Character Animation reference" section="Authoring vs Export Contract and Blender 5 Slotted Actions"
- R15 Rig Calibration Two-Bone Orientation and Native Studio Pitfalls: notes title="Roblox Character Animation reference" section="R15 Rig Calibration Two-Bone Orientation and Native Studio Pitfalls"
- R6 Motor6D Matrices V2.22 Controls Multi-Easing and Phantom Bends: notes title="Roblox Character Animation reference" section="R6 Motor6D Matrices V2.22 Controls Multi-Easing and Phantom Bends"
- Animator Limits Bones and FACS Gotchas: notes title="Roblox Character Animation reference" section="Animator Limits Bones and FACS Gotchas"
- IKControl Quaternions Pose Binding and Animation LOD: notes title="Roblox Character Animation reference" section="IKControl Quaternions Pose Binding and Animation LOD"
- ScaleTo StepAnimations Slerp TimePosition WeightCurrent and SmoothTime: notes title="Roblox Character Animation reference" section="ScaleTo StepAnimations Slerp TimePosition WeightCurrent and SmoothTime"
- Detect twitches, broken joints, sliding feet, and bake R6 from a finished R15 clip: notes title="Roblox Motion Repair reference" section="Repair Loop and Order"
