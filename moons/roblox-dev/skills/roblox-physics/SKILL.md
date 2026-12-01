---
name: roblox-physics
description: Implement and tune Roblox physical simulation and spatial queries with assemblies, modern constraints (LinearVelocity, VectorForce, AlignPosition), ApplyImpulse, PhysicsService collision groups, CanCollide/CanTouch/CanQuery, Raycast/Blockcast/Spherecast/OverlapParams, network ownership, and anti-tunneling stability. Use for Roblox collisions, hitboxes, projectiles, vehicles, knockback, deprecated BodyMovers, jitter, or tunneling.
---

# Roblox Physics, Queries, and Stability

Choose the right physical mechanism for the job—modern constraints for sustained motion, impulses for instant kicks, filtered spatial queries for hit detection, and explicit ownership for multiplayer fairness.

## When to use

- Designing `BasePart` assemblies, vehicles, moving platforms, knockback, or migrating deprecated `BodyVelocity`/`BodyPosition`/`BodyGyro` movers.
- Building reliable hit detection with `Workspace:Raycast`, `Blockcast`/`Spherecast`/`Shapecast`, or `GetPartBoundsInBox`/`GetPartBoundsInRadius`.
- Configuring `PhysicsService` collision groups and separating `CanCollide`, `CanTouch`, and `CanQuery`.
- Fixing tunneling fast projectiles, jittering stacks, mass-ratio explosions, or client-owned physics exploits.

## Rules

- **Do not use `.Touched` for critical hit detection.** `.Touched` misses fast movers and can be spoofed by client network owners. Use server-validated raycasts, swept casts (`Blockcast`/`Spherecast`/`Shapecast`), or overlap queries with explicit `RaycastParams`/`OverlapParams`.
- **Separate `CanCollide`, `CanTouch`, and `CanQuery`.** Sensor volumes should be `CanCollide = false` with deliberate `CanTouch`/`CanQuery`; purely cosmetic parts should set all three `false`. Explicitly set `OverlapParams.RespectCanCollide` so queries honor your intended flag.
- **Use modern constraints, not deprecated BodyMovers.** Use `LinearVelocity`, `AngularVelocity`, `VectorForce`, `Torque`, `AlignPosition`, and `AlignOrientation` with `Attachment`s instead of `BodyVelocity`, `BodyPosition`, `BodyGyro`, or `BodyForce`.
- **Operate at the assembly level.** Welded parts form one rigid assembly; inspect `AssemblyMass` and `AssemblyRootPart` when tuning forces, and never accidentally anchor a child part inside a moving assembly.
- **Set network ownership deliberately.** Use `BasePart:SetNetworkOwner(nil)` conservatively for security-critical loose assemblies and re-check ownership after anchor transitions; client ownership improves responsiveness but never grants gameplay authority.
- **Prevent tunneling and instability.** Cap projectile speeds or use swept queries, keep resting stack mass ratios modest (<= ~1:10), clamp large `dt` spikes in custom steppers, and destroy temporary constraints/attachments on cleanup.

## Workflow

1. **Inspect assemblies and collision policy.** Use `search_game_tree`, `inspect_instance`, and `execute_luau` to check `Anchored`, `Massless`, `AssemblyRootPart`, `AssemblyMass`, constraints, and `PhysicsService` groups.
2. **Configure collision groups and query filters.** Register named groups via `PhysicsService` and reuse pre-configured `RaycastParams`/`OverlapParams` with `MaxParts` caps and target deduplication.
3. **Author modern motion or swept hit detection.** Use `multi_edit` and `execute_luau` to wire constraints, `ApplyImpulse`, or swept `Blockcast`/`Spherecast` projectiles with explicit cleanup.
4. **Verify stability and multiplayer ownership.** Run `start_stop_play` and test fast projectiles against thin walls, anchored/unanchored flips, mass extremes, and multi-client ownership handoffs via `get_console_output` and `video_capture`.

## References

- Assemblies, modern constraints, impulses, and BodyMover migration: notes title="Roblox Physics reference" section="Assemblies Constraints and Motion"
- Raycasts, shapecasts, overlap deduplication, collision groups, and ownership: notes title="Roblox Physics reference" section="Spatial Queries Collision and Ownership"
- Timestep stability, anti-tunneling, mass ratios, drag, and sleeping: notes title="Roblox Physics reference" section="Timestep Stability CCD and Tuning"
- RigidConstraint RopeConstraint Raycast Spatial Queries and Touch Events: notes title="Roblox Physics reference" section="RigidConstraint RopeConstraint Raycast Spatial Queries and Touch Events"
- Mover Constraints ControllerManager and Spatial Patterns: notes title="Roblox Physics reference" section="Mover Constraints ControllerManager and Spatial Patterns"
- Destruction Fracture Ropes and Moving Platforms: notes title="Roblox Physics reference" section="Destruction Fracture Ropes and Moving Platforms"
