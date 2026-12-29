---
name: roblox-prompt-to-animation
description: Make a game animation from a text prompt for Roblox R15 or R6 with no mocap and no footage to trace: human-proportion joint-dot reference renders, 4x3 12-pose key sheet drawn by an image model, pure-NumPy dot extraction, 3D lift, planted-foot IK solver, uneven 60fps combat timing polish with cascade overlap, and weapon grip verification. Use for sword combos, martial arts, punches, kicks, dodges, or any combat move from a description.
---

# Roblox Prompt to Animation

One move description in, an editable Blender Action out on a Roblox R15 (or R6) rig. Uses only Blender 5.x bundled `numpy` and stdlib (zero `cv2` or `scipy` dependencies).

## Rules

- **Use human proportions for key-pose generation**, even when targeting blocky R15 or R6. On blocky rigs, most AI-drawn poses misread depth or sink arms into the chest.
- **Keep the marker palette fixed**: aqua/blue = left limbs, orange/amber = right limbs, pearl/white = spine (`head`, `neck`, `chest`, `waist`, `hips`), pink = weapon (`pommel`, `guard`, `tip`). Never call it a skeleton in the prompt.
- **One 4×3 sheet of 12 key poses only.** Never ask the image model for in-betweens.
- **Feet first.** Keep every standing foot on one fixed floor coordinate for as long as it is planted; never measure a step from drawn cell size differences.
- **Charge, strike fast, overlap.** At 60 fps: wind-up `8–14` frames, sword cut/punch `4–6` frames (finisher `8`), hold with gentle drift `12–27+` frames, and cascade bones `1–4` frames apart (`hips -> chest -> shoulder -> elbow -> hand -> weapon tip`).
- **Repair from the hips outward** using `roblox-motion-repair` (`human_limits`, `twitches`, `grip_check`, `r6_follow`). Never clamp only the flagged bone.
- **Verify visually at full speed** after saving and reopening the scene.

## Workflow

1. **Build the reference body**: `make_person()` and attach the weapon with `hold_weapon()` (or use your own mesh).
2. **Render three reference views**: `render_first_pictures()` writes `front.png`, `three.png`, `side.png`, `joints.json`, and `figure.json`.
3. **Plan uneven timing** and generate one **4×3 12-pose key sheet** with the image model using `side.png` and `three.png` as references (prompt in `Workflow Timing and Sheet Prompt`). Inspect the sheet at full resolution before continuing.
4. **Read and lift points**: run `read_key_sheet()` (pure NumPy, inspect `.read.png` and fix any missed/swapped dots in `.fix.json`), then `lift_sheet()` to produce 3D joint positions.
5. **Pose onto the target rig**: build the R15 armature via `build_r15_armature()` (or load your existing R15 rig), attach the weapon to `RightHand`, and call `pose_from_points()`.
6. **Polish combat feel**: call `polish_combat_action()` with uneven `frame_map` and hierarchical `cascade_frames` overlap plus subtle breathing drift on holds.
7. **Check and deliver**: run `human_limits`, `twitches`, and `grip_check` (from `roblox-motion-repair`), render a 4×3 key sheet and full-speed combat MP4, and inspect both. For R6, derive last from finished R15 via `r6_follow`.

## References

- Timing table, 4×3 sheet prompt, and combat polish rules: notes title="Roblox Prompt to Animation reference" section="Workflow Timing and Sheet Prompt"
- Rig role detection and helper functions: notes title="Roblox Prompt to Animation reference" section="Toolkit Part 1 Body Points"
- `Body` rest/live joint calculator: notes title="Roblox Prompt to Animation reference" section="Toolkit Part 1b Body Class"
- Human-proportion person builder (`make_person`): notes title="Roblox Prompt to Animation reference" section="Toolkit Part 2 Make Person"
- Weapon stand-in and hand attacher (`hold_weapon`): notes title="Roblox Prompt to Animation reference" section="Toolkit Part 2b Hold Weapon"
- Joint-dot colors, weapon marks, and side painting: notes title="Roblox Prompt to Animation reference" section="Toolkit Part 3 First Pictures Drawing"
- Ortho reference renderer and PNG helpers: notes title="Roblox Prompt to Animation reference" section="Toolkit Part 3b First Pictures Render"
- Pure-NumPy image, Lab, FFT convolution, and morphology helpers: notes title="Roblox Prompt to Animation reference" section="Toolkit Part 4 Read Key Sheet Core"
- Pure-NumPy ring-dot detector and chain matcher: notes title="Roblox Prompt to Animation reference" section="Toolkit Part 4b Key Sheet Detectors"
- Cell reader and key-sheet runner (`read_key_sheet`): notes title="Roblox Prompt to Animation reference" section="Toolkit Part 4c Key Sheet Runner"
- 2D-to-3D limb-length depth lift: notes title="Roblox Prompt to Animation reference" section="Toolkit Part 5 Lift Points"
- Pose plan helpers and foot direction estimator: notes title="Roblox Prompt to Animation reference" section="Toolkit Part 6 Pose Helpers and Plan"
- Limb aim and planted-foot IK solver (`_pf_solve_pose`): notes title="Roblox Prompt to Animation reference" section="Toolkit Part 6b Pose Solver Core"
- Pose solver runner and Blender 5.x keying (`pose_from_points`): notes title="Roblox Prompt to Animation reference" section="Toolkit Part 6c Pose Solver Runner"
- R15 armature builder and combat timing/cascade polish: notes title="Roblox Prompt to Animation reference" section="Toolkit Part 7 R15 Rig and Combat Polish"
- Key-sheet extreme poses, wide block-body arms, and one-curve steps: notes title="Roblox Animation Polish and Combat Toolkit reference" section="Source Pictures and Key Sheet Rules"
- Swept cutting edge and combat arc rules: notes title="Roblox Animation Polish and Combat Toolkit reference" section="Combat Arcs and Cut Rules"
- Rigid weapon grip and left-hand scabbard choreography: notes title="Roblox Animation Polish and Combat Toolkit reference" section="Weapon Grip and Scabbard Choreography"
- Exact Roblox R15/R6 rig builder (`rig_spec.json`): notes title="Roblox Animation Polish and Combat Toolkit reference" section="Plain R15 and R6 Builder"
- Combat easing engine (`SNAP`, `HIT`, `SLOWIN`, `SMOOTH`), lag, and synced hits: notes title="Roblox Animation Polish and Combat Toolkit reference" section="Combat Easing and Pose Engine"
- Foot planting (`plant_feet`) and adaptive weapon smoothing (`adaptive_smooth`): notes title="Roblox Animation Polish and Combat Toolkit reference" section="Foot Planting and Adaptive Smoothing Part 1"
- R15 pelvis weight shift, delayed chest spiral, and overlap: notes title="Roblox Animation Polish and Combat Toolkit reference" section="R15 Weight Spiral and Overlap"
- Lower-limb anatomy checker (`check_anatomy`) and BVH/grip checks: notes title="Roblox Animation Polish and Combat Toolkit reference" section="Anatomy Check Toolkit Part 1"
- Action auditor (`audit`), timing principles, and export rules: notes title="Roblox Keyframe Coach reference" section="Audit Toolkit Part 1"
- Joint limits, twitch detector, grip check, and R15-to-R6 follower: notes title="Roblox Motion Repair reference" section="Toolkit How to Run"

- Extra key-sheet extreme-pose refs, 2-character hits, Decimate re-check, and Studio parity rules: notes title="Roblox Prompt to Animation reference" section="Extra Key-Sheet Polish and Studio Parity Rules"
