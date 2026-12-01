---
name: roblox-procedural-animation
description: Build procedural Roblox animation systems using RunService PreSimulation Transform layering, IKControl, analytic two-bone IK math, elbow swivel and swing-twist wrist limits, FABRIK/CCD chains, ground/foot IK, procedural no-slide gait, damped springs, head look-at and turret leading, BallSocketConstraint ragdolls, procedural weapon spins/tosses, hit/death/caught reactions, TweenService/BulkMoveTo world props, cubic B-spline flight, and boids. Use for IK, foot placement, springs, ragdolls, look-at aiming, procedural weapons, or flight flocks.
---

# Roblox Procedural Animation

Layer stable, frame-rate-independent procedural animation, inverse kinematics, springs, ragdolls, procedural weapons, and flight paths on top of Roblox rigs without compounding, gimbal lock, foot sliding, or network stutter.

## When to use

- Implementing runtime `IKControl`, analytic 2-bone arm/leg IK, foot placement on slopes/stairs, procedural no-slide gait, or FABRIK/CCD tails and tentacles.
- Adding critically/underdamped springs, head/waist look-at tracking, turret target leading, `BallSocketConstraint` ragdolls with pop-free get-up, procedural weapon spins/tosses, or spring hit/caught reactions.
- Animating world props (`TweenService` / `BulkMoveTo`), walkable platforms, or cubic B-spline flight paths and boid flocks.

## Rules

- **Write `.Transform` in `RunService.PreSimulation` only and prevent compounding.** Save `animated = joint.Transform` in `PreSimulation` before applying overlays and restore it in `PreAnimation` (or guard with `EvaluationThrottled`). Compute forward kinematics from the root inside `PreSimulation` because `BasePart.CFrame` still holds last frame's pose until physics.
- **Support `AnimationConstraint`, `Motor6D`, and `Bone` and never replicate per-frame `Transform`s.** Replicate compact inputs/attributes (targets, clip + server timestamp) and compute procedural motion locally on every client. Always clamp `dt = math.min(dt, 1 / 20)` and use exact analytic springs or `1 - math.exp(-k * dt)` smoothing.
- **Use exact math for limbs, look-at, and chains.** Solve R15 arms/legs with pure-hinge closed-form 2-bone IK (never allow elbow sideways twist), decompose wrist limits via swing-twist with unwrapped twist, use `CFrame.fromEulerAnglesYXZ(pitch, yaw, 0)` (not `CFrame.Angles`) for look-at so diagonals never roll the head, and use parallel transport (not per-segment `CFrame.lookAt`) for FABRIK/CCD chains.
- **Disable `IKControl` with `Enabled = false` and use `HumanoidStateType.Physics` for ragdolls.** Setting `IKControl.Weight = 0` does not disable solving. On ragdolls, set `BreakJointsOnDeath = false` and `RequiresNeck = false` before toggling joints, use `Physics` (not deprecated `Ragdoll`), and keep `Root` enabled with `HumanoidRootPart.CanCollide = false`.
- **Match world physics and scale to characters.** Use avatar-scaled gravity (`47.6 studs/s^2` for an `8.74`-stud avatar, not `workspace.Gravity = 196.2`) for weapon tosses, scale all ground-IK ray constants by character scale, re-read leg geometry every `1 s`, and use `BulkMoveTo(..., Enum.BulkMoveMode.FireCFrameChanged)` for anchored props.

## Workflow

1. **Inspect rig joints and scale.** Use `execute_luau` to verify `AnimationConstraint`/`Motor6D`/`Bone` rest frames, `HipHeight`, `Model:GetScale()` vs `BodyHeightScale`, and attachment orientations on the target rig.
2. **Implement procedural modules.** Use `script_read` and `multi_edit` to wire a single ordered `PreSimulation` dispatcher (root/pelvis -> spine/look-at -> limbs/IK -> wrists/ankles -> write blended `Transform`s), exact/substepped springs, or `BulkMoveTo` prop loops.
3. **Add runtime visual probes and sanity checks.** Use `execute_luau` to verify FK round-trip error (`< 0.001` studs), pure-hinge elbow `Y/Z == 0`, zero `NaN`s at reach extremes, and smooth `dt` spikes (`1/20 s`).
4. **Verify live physics and slopes.** Run `start_stop_play` with `screen_capture` and `video_capture` to inspect foot planting on stairs/slopes, ragdoll get-up transitions, look-at behind-character hysteresis, and weapon spin/toss alignment.

## References

- PreSimulation Transform layering, anti-compounding, exact/symplectic springs, and exponential smoothing: notes title="Roblox Procedural Animation reference" section="Procedural Layering and Springs"
- IKControl API, closed-form slanted two-bone IK math, elbow swivel, and swing-twist wrist limits: notes title="Roblox Procedural Animation reference" section="IKControl Two-Bone Math and Swivel Limits"
- Multi-bone FABRIK, CCD, parallel transport, spring chains, travelling waves, and Verlet ropes: notes title="Roblox Procedural Animation reference" section="Multi-Bone IK FABRIK CCD and Chains"
- Foot placement, ground IK, 5x5 ground-fit corpse clamp, and procedural no-slide gait: notes title="Roblox Procedural Animation reference" section="Foot Placement Ground IK and Procedural Gait"
- Look-at aiming, BallSocketConstraint ragdolls, procedural weapon motion, and hit/caught reactions: notes title="Roblox Procedural Animation reference" section="Look-At Ragdolls Weapon Motion and Hit Reactions"
- World TweenService/BulkMoveTo props, walkable platforms, cubic B-spline flight, and boids: notes title="Roblox Procedural Animation reference" section="World Object Tweens Flight Paths and Flocks"
- Procedural Motion Additive Layer Springs and World Loops: notes title="Roblox Procedural Animation reference" section="Procedural Motion Additive Layer Springs and World Loops"
- IKControl Presets Analytic Two-Bone Solver and Foot IK Code: notes title="Roblox Procedural Animation reference" section="IKControl Presets Analytic Two-Bone Solver and Foot IK Code"
- Ragdoll Constraints Momentum Carry and Active Ragdoll Code: notes title="Roblox Procedural Animation reference" section="Ragdoll Constraints Momentum Carry and Active Ragdoll Code"
