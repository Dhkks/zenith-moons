---
name: roblox-motion-repair
description: Find and repair broken motion in Blender clips for Roblox with a tested toolkit that detects twitches, impossible joints, sliding or sunken feet, and bad loops, and convert a finished R15 clip into R6 that keeps elbows, knees, and planted feet. Use when an animation jitters, pops, looks robotic, breaks an arm or wrist, slides on the floor, came from mocap or AI video, needs an R6 version, or needs creature gait timing.
---

# Roblox Motion Repair

Measure a finished clip, repair it in the right order, and convert R15 to R6 without losing the pose.

## When to use

- A clip jitters, pops for one frame, slides, or has an arm, wrist, or knee that looks broken.
- Motion came from mocap, video, or generated keys and needs cleaning before export.
- An R15 clip must also play on R6 characters.
- A creature needs a walk, trot, gallop, or insect gait with correct leg phases.

## Rules

- **Measure before you repair.** Run the four checks on whole and half frames. Scrubbing in the viewport hides one-frame faults.
- **Use the toolkit code from the notes as written.** Copy Parts 1-3 into `motionkit.py`; do not write new detectors.
- **Repair from the body outwards.** Body and hips, chest, planted feet, poles, hands, held object, head. Never clamp the reported joint alone.
- **Keep fast blows fast.** A strike that accelerates and stops hard is not a twitch.
- **Re-run every check on the whole clip after each repair.**
- **Convert to R6 from the finished clip, not from keys.** Copied upper-arm rotations lose the elbow. Limb tops may leave the joint; export position as well as rotation.
- **Numbers do not prove appeal.** After an empty report, judge weight, rhythm, and silhouette at game speed.

## Workflow

1. **Prepare.** Apply transforms, confirm that the character faces `-Y`, the floor is `z = 0`, and the rest pose has arms hanging. Save a copy of the action.
2. **Check timing** against the budgets, and the gait table for creatures.
3. **Run the checks** and sort findings by size.
4. **Repair one cause at a time**, blended over several frames, with contacts pinned.
5. **Run the checks again**, then review at full and quarter speed from the gameplay camera.
6. **Bake R6 if needed**, check it for twitches, and compare the key poses side by side.
7. **Export and test in Studio** on the real rig, with weapon and hitbox following the R6 arm.

## References

- Repair order and what each finding means: notes title="Roblox Motion Repair reference" section="Repair Loop and Order"
- Joint ranges, repair of one pose, poses that break often: notes title="Roblox Motion Repair reference" section="Human Joint Limits"
- Frame budgets, beats of a big move, gait phases: notes title="Roblox Motion Repair reference" section="Timing Budgets and Gaits"
- How R6 blocks follow an R15 limb: notes title="Roblox Motion Repair reference" section="R6 From a Finished R15 Clip"
- How to load and run the toolkit, rig assumptions: notes title="Roblox Motion Repair reference" section="Toolkit How to Run"
- Twitch and curve checks: notes title="Roblox Motion Repair reference" section="Toolkit Part 1 Twitches and Curves"
- Joint, foot, and held-weapon grip checks: notes title="Roblox Motion Repair reference" section="Toolkit Part 2 Human Limits and Feet"
- R6 bake: notes title="Roblox Motion Repair reference" section="Toolkit Part 3 R6 Follow"
- Lower-limb anatomy checks (`knees_reversed`, `ankle_twist`, `lower_limbs_near`): notes title="Roblox Animation Polish and Combat Toolkit reference" section="Anatomy Check Toolkit Part 1"
- Foot planting (`plant_feet`) and adaptive weapon smoothing (`adaptive_smooth`): notes title="Roblox Animation Polish and Combat Toolkit reference" section="Foot Planting and Adaptive Smoothing Part 1"
- Read-only action auditor (seams, flips, overlap, twinning, slide): notes title="Roblox Keyframe Coach reference" section="Audit Toolkit Part 1"

- Weapon self-stab, shake, edge-lead, and saved action readback: notes title="Roblox Animation Polish and Combat Toolkit reference" section="Weapon Self-Stab Shake Edge-Lead and Action Readback"
- Full companion repair, prone R6 rescue, OBB prop clash, and pop-check scripts: notes title="Roblox Motion Repair reference" section="Full Companion Repair and Collision Scripts"
