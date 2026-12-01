---
title: Roblox Physics reference
---

<!-- tldr:start -->
Roblox physics and stability reference: choosing constraints vs impulses vs spatial queries, migrating deprecated BodyMovers to LinearVelocity/VectorForce/AlignPosition, separating CanCollide/CanTouch/CanQuery and PhysicsService collision groups, filtered server Raycast/Shapecast/OverlapParams deduplication, deliberate SetNetworkOwner policy, and fixed-step anti-tunneling, mass-ratio, and drag tuning.
<!-- tldr:end -->

## Assemblies Constraints and Motion

Pick the mechanism that matches the actual gameplay goal:

| Goal | Correct Roblox Mechanism |
|---|---|
| Sustained physical propulsion/hover | Unanchored assembly + `LinearVelocity`, `VectorForce`, `AngularVelocity`, `Torque`, `AlignPosition`, `AlignOrientation` |
| One-shot knockback or launch | `BasePart:ApplyImpulse(vec)` / `ApplyAngularImpulse(vec)` scaled by `AssemblyMass` |
| Kinematic platform / scripted path | `PivotTo` or `AlignPosition`/`PrismaticConstraint` with explicit passenger carry logic |
| Standard avatar movement | `Humanoid:Move()` (see `roblox-characters`) |
| Authoritative hit detection | Server `Raycast`, `Blockcast`, `Spherecast`, `Shapecast`, or `GetPartBoundsInBox` |
| Visual recoil or cosmetic trails | Client-only CFrame/tween motion with zero gameplay authority |

### Assembly Rules and BodyMover Migration

- Rigid joints (`WeldConstraint`, `Motor6D`, `RigidConstraint`) merge parts into one assembly sharing `AssemblyRootPart`, `AssemblyMass`, and network owner. Anchoring even a single part inside a welded mechanism locks the entire assembly (effectively infinite mass).
- Scale impulses by `root.AssemblyMass` so small and heavy characters receive consistent launch velocities: `root:ApplyImpulse(dir.Unit * launchSpeed * root.AssemblyMass)`.
- **Migrating legacy BodyMovers:**
  - `BodyVelocity` -> `LinearVelocity` (with `Attachment0` and `MaxForce`)
  - `BodyForce` / `BodyThrust` -> `VectorForce`
  - `BodyPosition` -> `AlignPosition`
  - `BodyGyro` -> `AlignOrientation`
  - `BodyAngularVelocity` -> `AngularVelocity` / `Torque`
  Match the original coordinate frame (`RelativeTo`), force/torque caps, and `ApplyAtCenterOfMass` flag—never swap classes blindly without testing feel.
- Always own and destroy temporary constraints and `Attachment`s when an ability ends so parts do not leak idle constraints.

## Spatial Queries Collision and Ownership

### Three Independent Flags

Never conflate these three `BasePart` booleans:
- `CanCollide`: physical blocking response.
- `CanTouch`: fires `.Touched` / `.TouchEnded` events.
- `CanQuery`: eligible for `Raycast`, `Shapecast`, and `GetPartBounds*` queries (note: `OverlapParams.RespectCanCollide = true` switches overlap eligibility from `CanQuery` to `CanCollide`—set it intentionally).

Define named collision groups in `PhysicsService` (e.g., `Players`, `Projectiles`, `WeaponQuery`, `Debris`) and verify symmetric group pairs in Studio's Collision Groups editor.

### Filtered Server Raycast and Deduplicated Overlap

```lua
--!strict
local Workspace = game:GetService("Workspace")

local function castWeaponRay(shooterChar: Model, origin: Vector3, unitDir: Vector3, range: number): RaycastResult?
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { shooterChar }
	params.IgnoreWater = true
	params.CollisionGroup = "WeaponQuery"
	return Workspace:Raycast(origin, unitDir * range, params)
end

local function queryMeleeBox(attackerChar: Model, boxCFrame: CFrame, boxSize: Vector3): { Model }
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { attackerChar }
	params.CollisionGroup = "DamageQuery"
	params.RespectCanCollide = false
	params.MaxParts = 64

	local seen: { [Model]: boolean } = {}
	local hitModels: { Model } = {}
	for _, part in Workspace:GetPartBoundsInBox(boxCFrame, boxSize, params) do
		local model = part:FindFirstAncestorOfClass("Model")
		if model and not seen[model] then
			seen[model] = true
			table.insert(hitModels, model)
		end
	end
	return hitModels
end
```

- Reuse `RaycastParams`/`OverlapParams` when filters are static; refresh `FilterDescendantsInstances` when characters respawn or streamed folders update.
- `GetPartBoundsInBox`/`GetPartBoundsInRadius` use bounding volumes and return every limb part of a hit rig—always deduplicate by target `Model` and enforce per-attack hit sets. Reserve exact-mesh `GetPartsInPart` only where bounding boxes cause unacceptable false positives.
- For fast melee swings or projectiles that can tunnel past thin walls in a single frame, use swept queries: `Workspace:Blockcast`, `Spherecast`, or `Shapecast` from `prevPos` to `nextPos`.

### Network Ownership Policy

- Unanchored assemblies automatically transfer ownership to the nearest player for responsiveness. Any client owner can teleport or manipulate its own assemblies and forge `.Touched` events.
- Call `part:SetNetworkOwner(nil)` conservatively on gameplay-critical loose physics objects (e.g., a soccer ball or boss projectile) when server authority outweighs input latency, and re-apply ownership after any `Anchored` state change (anchoring resets ownership).
- For vehicles, assign ownership explicitly to the driver on seat occupation and reset on exit, death, or disconnect.

## Timestep Stability CCD and Tuning

Roblox runs adaptive/fixed internal physics steps (`PreSimulation` / `PostSimulation`), while rendering runs at variable display frame rates (`RenderStepped`). Follow these stability rules:

- **Put physics logic in simulation callbacks, visuals in render callbacks.** Update forces, constraints, and custom physics inside `RunService.PreSimulation` (or `Heartbeat` for post-step reads), never `RenderStepped`. Clamp incoming `dt` (`math.min(dt, 0.05)`) in custom integrators so frame hitches never cause a velocity explosion.
- **Stop projectile tunneling:** Discrete per-step checks miss walls whenever `speed * dt > wallThickness`. Fix by stepping projectiles with swept `Raycast`/`Spherecast` along `(nextPos - prevPos)` each step, capping max velocity, and thickening critical floor/wall colliders.
- **Tune mass, gravity, and material properly:**
  - Mass governs collision momentum transfer, **not** fall speed—gravity accelerates all masses equally. Shape airy or snappy drop feel with vertical counter-forces (`VectorForce` opposing or boosting `Workspace.Gravity`), linear damping, and `CustomPhysicalProperties` (`Density`, `Friction`, `Elasticity`, `FrictionWeight`, `ElasticityWeight`).
  - Keep stacked or jointed assembly mass ratios modest (ideally within `~1:10`); extreme light-under-heavy ratios make joints jitter or explode.
  - Let resting assemblies sleep—avoid applying tiny continuous forces (`0.001`) every frame that keep sleeping parts awake and burning CPU.
- **Verify under stress:** Test at both low and high frame rates, fast movers against thin parts, single vs welded assemblies, owner disconnect, and complete teardown of temporary constraints.

## RigidConstraint RopeConstraint Raycast Spatial Queries and Touch Events

### `RigidConstraint` and `RopeConstraint`

- **`RigidConstraint`:** Attachment-based constraint that joins parts into one rigid assembly alongside `WeldConstraint`, `Weld`, and `Motor6D`. It is the standard way to attach rigid props, armor, or weapon sockets onto a **`Bone`** in a skinned mesh rig. Note that while Roblox's API dump contains hidden properties `DestructionEnabled`, `DestructionForce`, and `DestructionTorque`, their runtime behavior was undocumented as of October 2026—verify current docs before relying on breakable `RigidConstraint` thresholds.
- **`RopeConstraint`:** Not a physical colliding rope—it enforces a maximum distance between two attachments and draws a visual line. It will **not** collide with or wrap around world geometry (accept pass-through or layer a visual Verlet solver with collision casts). When using `RopeConstraint`, set `Restitution` deliberately, set `WinchForce` above the lifted assembly's weight, and assign explicit network ownership. In 2.5D/3D locked-plane games, `HingeConstraint` and `RopeConstraint` work out of the box (unlike pure 2D `ScreenGui` games where each requires custom physics).

### `WorldRoot:Raycast` (Vehicles and Aim Assist)

- **Raycast car chassis:** Prefer a raycast suspension chassis over constraint wheels for high-speed racers (e.g., **`200 studs/s`**). Configure the chassis root with **friction `0`**, a rounded collider, explicit tuned mass, and `Massless = true` visual geometry.
- **Aim assist line-of-sight guard:** Always `Raycast` from shooter to target before engaging aim assist or magnetic lock-on so assist never locks onto enemies behind walls.

### `Spatial Queries`, `Touched`, and `TouchEnded`

- **Streaming & side locality:** Spatial queries (`GetPartsInPart`, `GetPartBoundsInBox`, `Raycast`) run on whichever machine calls them and only see instances currently loaded on that machine (a client with `StreamingEnabled` misses streamed-out parts).
- **Choosing the right trigger primitive:**
  - Deliberate player-chosen interaction -> `ProximityPrompt`.
  - Walk-into contact trigger -> `Touched` (always with a per-player debounce, especially for reward pickups).
  - Persistent areas/zones -> polled point-in-shape containment tests or spatial queries (`GetPartsInPart`) with hysteresis.
- **Why `Touched` and `TouchEnded` fail for zones and projectiles:**
  - `Touched` fires many times per second on moving contacts and depends on physics ownership and movement—a player standing still inside a newly spawned zone may never fire `Touched`.
  - Never build bullets from unanchored parts + `Touched` (tunnels and lags)—simulate a point with swept raycasts/shapecasts instead.
  - **`TouchEnded` is unreliable** for "player left the area" checks (limb swaps, animation jitter, and teleporting produce spurious exits or missed exits). Replace `Touched`/`TouchEnded` on large zone volumes with a periodic point-in-volume resolver using entry/exit hysteresis.

## Mover Constraints ControllerManager and Spatial Patterns

### Assemblies, Root Priority and Modern Collision Groups

Rigid joints (`WeldConstraint`, `Weld`, `RigidConstraint`, `Motor6D`) merge parts into one rigid assembly (`AssemblyMass`, `AssemblyCenterOfMass`, `AssemblyRootPart`); mechanical constraints (`Hinge`, `BallSocket`, `Prismatic`, `Cylindrical`, `Rope`, `Rod`, `Spring`, `Universal`) link separate assemblies.

- **Root selection order:** (1) Anchored, (2) Non-`Massless`, (3) Higher `RootPriority` (`-127..127`), (4) Largest face area (multipliers: `Seat`/`VehicleSeat` > `HumanoidRootPart` > `Torso`). Welding a large prop to a character steals the root unless `Massless = true` (only works when welded to a massed part). Move welded models with `PivotTo`, never child `Position`. Anchoring two parts in one welded group splits it.
- **Collision switches & groups:** `CanTouch` still fires when `CanCollide = false` (disable on decor); `CanQuery` ONLY takes effect when `CanCollide = false` (colliding parts are always queryable). Max `32` collision groups (`GetMaxCollisionGroups()`). Use **`workspace:RegisterCollisionGroup` / `IsCollisionGroupRegistered` / `CollisionGroupSetCollidable`** (moved to `WorldRoot` Sept 2026; `PhysicsService` collision group methods are deprecated). Never `UnregisterCollisionGroup` at runtime. `MeshPart.CollisionFidelity` cannot be changed after load.
- **Network ownership:** Anchored = server always; pin critical NPCs with `SetNetworkOwner(nil)`. Sleeping parts ignore property writes until woken by an impulse.

### The 7 Mover Constraints and `ControllerManager`

Replace all deprecated `Body*` movers: `LinearVelocity` (`BodyVelocity`), `AngularVelocity` (`BodyAngularVelocity`), `AlignPosition` (`BodyPosition`), `AlignOrientation` (`BodyGyro`), `VectorForce` (`BodyForce`/`BodyThrust`), `LineForce` (`RocketPropulsion`), and `Torque`.

- **Universal rules:** Every mover requires a parented `Attachment0` (silent no-op if missing). Always enable force limits (`MaxForce = AssemblyMass * accel`, e.g. `mass * 2000`; `RigidityEnabled = false` prevents wall-punching). Create player movers on the owning client and NPC movers on the server; always clean up on timer + death.
- **Key patterns:** `LinearVelocity` `Plane` mode (`X`/`Z`, Y free) + `Humanoid:Move(dir)` for dashes; `AlignPosition` (`OneAttachment`, `ApplyAtCenterOfMass = true`, `MaxVelocity` as walk speed, updated at `5–10 Hz`); `AlignOrientation` (`OneAttachment`, flatten `LookAt` Y to stop leaning; `PrimaryAxisParallel` keeps upright); cancel gravity fraction with `VectorForce` (`mass * workspace.Gravity * frac`, `ApplyAtCenterOfMass = true`). Before upward launches on a Humanoid, call `ChangeState(Freefall/Physics)` on the owning machine or `Running` eats upward velocity.
- **`ControllerManager`:** Set `Humanoid.EvaluateStateMachine = false` and wire `ControllerManager` (`RootPart`, `ActiveController`, `BaseMoveSpeed`, `MovingDirection`, `FacingDirection`) with `GroundController` (`GroundOffset = HipHeight`), `AirController` (`MaintainLinearMomentum`), `ClimbController`, `SwimController`, `ControllerPartSensor` (`Floor`/`Ladder`), and `BuoyancySensor`. Gotchas: must manually switch `GroundController <-> AirController`, and `EvaluateStateMachine = false` stops default `Animate` transitions (mirror states or drive animations manually).

### Modern Spatial Queries and Filtering

Use `WorldRoot` queries (replaces deprecated `FindPartOnRay*`, `FindPartsInRegion3*`, `IsRegion3Empty*`):
- `Raycast` (max `15,000 studs`), `Blockcast` (size `<= 512`, dist `<= 1,024`), `Spherecast` (radius `<= 256`, dist `<= 1,024`), `Shapecast` (dist `<= 1,024`, no Terrain, **not thread-safe**; others are parallel-safe). Overlaps: `GetPartBoundsInBox`/`GetPartBoundsInRadius` (AABB approx), `GetPartsInPart` (exact), `ArePartsTouchingOthers`.
- **Filters:** Prefer `ExcludeInstances`/`IncludeInstances` over legacy `FilterDescendantsInstances`/`FilterType`/`AddToFilter` (exclusion wins if in both; params copy the table on assignment, so reassign after mutating). Reuse params per purpose, update on `CollectionService` signals, and prefer `IncludeInstances` for narrow queries (e.g. terrain + `"Floor"` tag). Remember casts ignore parts they start inside (pair with an origin overlap check) and a unit direction vector only casts `1 stud` (`dir.Unit * dist`).

## Destruction Fracture Ropes and Moving Platforms

### Four-Tier Destruction and `GeometryService` Fracture

1. **Cosmetic swap-and-fake:** Server sets `Broken = true`; clients spawn pooled local debris (`CanTouch = false`, `CanQuery = false`, `CollisionGroup = "Debris"`, `ApplyImpulse`, `Debris:AddItem`).
2. **Pre-fractured structures (`10–40` chunks/wall):** Individually anchored chunks with a server adjacency graph; `breakAt` destroys welds in radius and runs DFS/flood-fill from `grounded` chunks, unanchoring unsupported pieces.
3. **Runtime `GeometryService` fracture:** `GenerateFragmentSites(part, { Origin, Radius, SiteSpacing })` -> `pcall(GeometryService.FragmentAsync, GeometryService, part, sites, { CollisionFidelity = Enum.CollisionFidelity.Hull })` (yields, not thread-safe; with Origin/Radius, `Index == 1` is the remaining intact wall). Also supports `SubtractAsync`/`UnionAsync`/`IntersectAsync` (`SplitApart = true`) and `CalculateConstraintsToPreserve`. Do not rely on undocumented `RigidConstraint` destruction properties—use scripted thresholds.
4. **Terrain craters:** `Terrain:FillBall`/`FillBlock`/`FillCylinder` with `Enum.Material.Air` (replicates; batch and rate-limit).

- **Mobile budgets & security:** Always server-authoritative with per-player and global queues (DoS vector). Phone ceilings: `50–150` falling server chunks (anchor/delete on settle), `100–300` pooled client debris, `< 100` fragments/structure, cap fracture depth + min piece size. Rebuild damaged structures from `ServerStorage` templates—never re-weld fragments.

### Ropes, Chains, Client Verlet Cloth and Grapples

Split by role: load-bearing = physics (`RopeConstraint`/chains); visual-only = client-only (`Beam`, Verlet, skinned `Bone`s).

- **`RopeConstraint`:** Max-distance tether only (does not collide, wrap, or sag). Set `Restitution = 0` for grapples. Winch gotcha: **`WinchSpeed` must be positive** (negative is treated as `0`; change `WinchTarget` to reel out), and `WinchForce >= mass * g * 2`. Set explicit network ownership on both ends.
- **Physical chains:** `8–15` thick links (`BallSocketConstraint` + limits), neighbor masses within `10x`, non-self-colliding group, safety `RopeConstraint` for heavy loads.
- **Client Verlet (`PreRender`, clamp `dt <= 1/30`):** `p_next = p + (p - prev) * 0.98 + g * dt^2`, `4–10` distance constraint iterations, render via `Beam` or skinned `MeshPart` `Bone.WorldCFrame`/`Transform` + `workspace.GlobalWind` + `math.noise`. Freeze distant sims; never replicate cloth points. For soft bodies, pair a rigid collider with spring-driven `Bone`s (avoid `SpringConstraint` lattices).
- **Grapple flow:** Client aims -> server validates range, LOS, cooldown, tag, anchored target -> attaches `RopeConstraint` (`Restitution = 0`, `WinchForce > mass * g * 2`) -> client swings (`Freefall` + small `VectorForce`) -> release preserves momentum -> server movement anti-cheat grants grapple allowance.

### Keeping Players Glued to Moving Vehicles and Platforms

Anchored parts moved via `CFrame`/`PivotTo`/`TweenService` have zero physical velocity, so floors slide out from under Humanoids. Never `WeldConstraint` walking players to platforms (merges assemblies, breaks Humanoid/ownership).

- **Elevators/lifts:** Unanchored `PrismaticConstraint` servo (`Speed = 12`, `ServoMaxForce = mass * g * 3`, `LimitsEnabled = true`, `SetNetworkOwner(nil)`, descent accel well below `g`).
- **Slow trams (`< 30 studs/s`):** Server-owned constraints/`LinearVelocity`.
- **Ship decks / kinematic platforms:** Physical hull (or anchored part with matching `AssemblyLinearVelocity`) plus client-side relative carry in `PreSimulation`: raycast `-6` studs down, compute `delta = platformRoot.CFrame * lastPlatformCf:Inverse()`, apply `root.CFrame = delta * root.CFrame`.
- **Fast trains/coasters:** `Seat`s.
- **Anti-cheat & replication note:** Subtract floor `AssemblyLinearVelocity` (raycast down `-6` for `"MovingPlatform"` tag) before horizontal speed checks. If riders jitter on moving platforms after the June 2026 physics replication update, test `Workspace.ImprovedPhysicsReplication = Disabled`.
