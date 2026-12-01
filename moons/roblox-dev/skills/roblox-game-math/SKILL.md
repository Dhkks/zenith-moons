---
name: roblox-game-math
description: Implement Luau game math in Roblox Studio including dot and cross product combat/steering/wall-slides, CFrame rotations and quaternion swing-twist, easing curves and AHR envelopes, Catmull-Rom/Bezier paths, RMF frames, Beam and Path2D motion, ray/capsule/swept-sphere collision and spatial hashing, big-number precision/formatting/OrderedDataStore encoding, and designer probability/PRD/statistics. Use when writing Luau math modules, directional hit checks, smooth turning, custom curves, projectiles, spatial hashes, simulator big numbers, or RNG verification.
---

# Roblox Game Math

Build numerically stable, `--!strict` Luau math for Roblox's right-handed, Y-up, `-Z` forward coordinate system (`LookVector = -Z`, radians in code, degrees only at config/UI boundaries).

## When to use

- Computing directional hits (backstabs, blocks, flanking), rate-limited steering, closing speed, lap progress, wall-slides, or aim-assist scoring.
- Rotating objects with CFrames, quaternions, swing-twist constraints, angular velocity, or compact `buffer` network replication.
- Authoring easing envelopes, Bezier/Catmull-Rom paths, rotation-minimising frames (RMF), `Beam` cables/arcs, or `Path2D` UI motion.
- Writing custom pure-Luau collision checks (zones, rays, capsules, swept spheres, intercept lead, 2D spatial hashes) for server lag-comp or parallel Luau.
- Handling simulator big numbers, float32 far-from-origin precision, integer currency, `OrderedDataStore` log encoding, or RNG/PRD/Wilson-CI verification.

## Rules

- **Keep units and spaces explicit.** Use radians internally, flatten Y (`Vector3.new(v.X, 0, v.Z)`) for ground combat, and normalize vectors before `Dot`/`Cross`.
- **Guard numeric edge cases.** Clamp `Dot` to `[-1, 1]` before `math.acos`, use a `1e-3` fallback threshold on near-parallel cross products, add explicit parallel branches in ray-box slabs, and reject `NaN`/`inf` from client remotes with `math.isfinite`.
- **Avoid float32 traps.** `Vector3`, `CFrame`, `Color3`, `UDim2`, and `NumberSequence` are float32 (~7 significant digits); never store Unix timestamps in them and keep active worlds near origin (`< 10,000` studs).
- **Use server clock, not `dt` accumulation.** Drive deterministic curves, envelopes, and timers from `workspace:GetServerTimeNow() - startTime`.
- **Never use PRD for paid random items.** Pseudo-random distribution and hidden shuffle bags violate disclosed fixed-odds rules on paid items.

## Workflow

1. **Locate existing math utilities.** Call `script_search` or `script_grep` to check for shared math/curve/big-number `ModuleScript`s in `ReplicatedStorage` before creating new helpers.
2. **Author pure `--!strict` modules.** Use `multi_edit` to write stateless math functions under `ReplicatedStorage` (shared by client prediction and server validation).
3. **Wire world geometry or beams in Studio.** Use `execute_luau` to inspect part axes, attach `Beam` endpoints (`Attachment.WorldCFrame` with `+X` along tangent), or verify `Path2D` containers.
4. **Verify numerically and visually.** Run deterministic edge-case checks (`0`, `180°`, parallel vectors, far origin, `NaN` inputs, Monte Carlo drop checks) via `execute_luau` or `start_stop_play` with `get_console_output`, and inspect curved motion/beams via `screen_capture` or `video_capture`.

## References

- Dot/cross combat, steering, projections, gates, and aim assist: notes title="Roblox Game Math reference" section="Dot Cross and Gameplay Vectors"
- Euler/CFrame conventions, quaternions, swing-twist, and buffer compression: notes title="Roblox Game Math reference" section="Rotations Angles and Quaternions"
- Remap, easing derivatives, AHR envelopes, Hermite, and non-scalar lerps: notes title="Roblox Game Math reference" section="Interpolation Easing and Envelopes"
- Centripetal Catmull-Rom, RMF frames, Beam cables, and Path2D: notes title="Roblox Game Math reference" section="Curves RMF Beams and Path2D"
- Zones, rays, capsules, swept spheres, intercept lead, and spatial hash: notes title="Roblox Game Math reference" section="Intersection Collision and Spatial Hash"
- Float32/float64 limits, Big `{m, e}`, integer currency, and formatting: notes title="Roblox Game Math reference" section="Big Numbers Precision and Formatting"
- Stacking models, hit breakpoints, PRD, shuffle bags, and Wilson CI: notes title="Roblox Game Math reference" section="Designer Probability PRD and Statistics"
- Native Vector CFrame Utilities and Spatial Recipes: notes title="Roblox Game Math reference" section="Native Vector CFrame Utilities and Spatial Recipes"
