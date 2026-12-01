---
title: Roblox Vehicles and Rides reference
---

<!-- tldr:start -->
Complete Roblox vehicles and rides reference: raycast vs constraint car chassis, spring suspension math calibrated to 196.2 studs/s^2 gravity, centre of mass, anti-roll bars, self-righting, Ackermann steering, slip-angle tyres, arcade drifting, engine/gearbox curves, boats and wave buoyancy, three-tier aircraft flight, coasters/elevators/ziplines, multi-seat roles, Input Action System controls, damage/wreck states, garage spawners, anti-exploit driving, StreamingEnabled, and spline racing AI.
<!-- tldr:end -->

## Chassis Selection Constraints and Suspension

### Picking a Chassis

1. **Legacy `VehicleSeat` hinge-surface drive (`MaxSpeed`/`Torque`/`TurnSpeed`):** Legacy; avoid for new games.
2. **Constraint car (`PrismaticConstraint` + `SpringConstraint` + `HingeConstraint` or `CylindricalConstraint`):** Wheels physically collide with terrain, ramps, and trailers. Best for off-road, crawling, crashes, and towing; becomes unstable above `120–150 studs/s`.
3. **Raycast suspension car:** Single rigid box `Root` (friction `0`, high `FrictionWeight`, rounded collider) plus 4 wheel `Attachment`s (`FL/FR/RL/RR`) applying `VectorForce`s, with massless visual wheels. Stable at any speed and mobile-friendly; ideal for racing and open-world arcade driving.
4. **Community kits (e.g., A-Chassis):** Fast RP start, but audit Creator Store provenance; grep for numeric `require(`, `loadstring`, `getfenv`, and HTTP calls; check all `RemoteEvent`s; replace deprecated `BodyVelocity`/`BodyGyro`/`BodyThrust` with `LinearVelocity`/`AlignOrientation`/`VectorForce`; replace desktop-only `UserInputService` keyboard checks; test 20 cars on mobile with `StreamingEnabled` and deferred signals.

### Constraint Car Layout and Suspension Math

Put real mass on an invisible low box `Root`; weld all body panels with `Massless = true`. Rear corners use `PrismaticConstraint` + `SpringConstraint` (`LimitsEnabled = true`, zero stop restitution) + `HingeConstraint` motor; front corners add a servo knuckle `HingeConstraint`. Give hubs/knuckles small non-zero mass to avoid solver mass-mismatch vibration. Add `NoCollisionConstraint` between wheels and chassis. Use smooth cylinder or sphere wheel colliders (`Friction = 1.5–2`, high `FrictionWeight`, `Elasticity ~0`) and weld mesh tyres as non-colliding massless visuals (Hull meshes tick at speed). Add a per-wheel `Sign` (`+1`/`-1`) attribute for mirrored axle motors.

Calibrate `SpringConstraint` to `Workspace.Gravity` (`196.2 studs/s^2`):

```lua
--!strict
local m = root.AssemblyMass / 4 -- or axle share
local freqHz = 1.8              -- 1-1.5 road, 1.5-2.5 sport, 2.5-4 kart
local zeta = 0.5                -- damping ratio 0.4-0.6
local omega = 2 * math.pi * freqHz
local stiffness = m * omega * omega
local damping = 2 * zeta * math.sqrt(stiffness * m)
local sag = (m * workspace.Gravity) / stiffness
spring.Stiffness = stiffness
spring.Damping = damping
spring.FreeLength = rideLength + sag
```

Minimal raycast corner per `PreSimulation` step (`REST = 1.6`, `RADIUS = 1.2`, `FREQ = 1.8`, `ZETA = 0.45`): cast `-up * (rest + radius)`; `comp = rest - (hit.Distance - radius)`; `springForce = math.max(0, k * comp - c * vel:Dot(up))` (`math.max(0, ...)` prevents sticking to overhangs). Apply lateral force `-right * sideSlip * grip * springForce` plus forward drive.

### Centre of Mass, Anti-Roll and Self-Righting

Cars flip when lateral force times CoM height exceeds weight times half-track, or when heavy welded accessories raise `AssemblyCenterOfMass` (inspect it visually; place ballast low between axles to stop ramp nose-dives).

- **Anti-roll bar (per axle, every physics step):** `f = (compL - compR) * antiRollStiffness` (~`0.5x` corner spring rate); apply `+up * f` at left wheel attachment and `-up * f` at right wheel attachment via `VectorForce` (`World`). Read `SpringConstraint.CurrentLength` on constraint cars.
- **In-air stabilization:** Enable a gentle `AlignOrientation` (`PrimaryAxisParallel` to world up, ~`0.5 s` level) only when `0` wheels are grounded; disable the frame `>= 2` wheels touch down.
- **Flipped detection:** Require all three: `UpVector:Dot(Vector3.yAxis) < 0.3` (`>72 deg`), speed `< 4 studs/s`, sustained `1.5–2 s`.
- **Server-validated self-right:** Client fires `FlipRequest(car)`. Server checks `Owner == player.UserId`, cooldown (`5 s`), speed `<= 6`, `UpVector.Y <= 0.3`, raycasts ground at car's own XZ (`+10Y`, `-60Y`), preserves flat yaw, takes temporary ownership (`SetNetworkOwner(nil)`), zeroes linear and angular velocity, calls `car:PivotTo(hit + Vector3.new(0, 4, 0))`, then restores `SetNetworkOwner(driver)` after `0.25 s`.

## Steering Drifting Engine and Gearbox

### Ackermann Steering and Slip-Angle Tyres

For constraint cars, compute Ackermann inner/outer angles from wheelbase `L` and track width `T` (blend `amount = 0.6–1.0` for constraint cars; `0` is fine for raycast/drift cars):

```lua
--!strict
local function ackermann(delta: number, L: number, T: number, amount: number): (number, number)
	if math.abs(delta) < 1e-4 then return 0, 0 end
	local r = L / math.tan(math.abs(delta))
	local inner = math.atan(L / math.max(r - T * 0.5, 0.5))
	local outer = math.atan(L / (r + T * 0.5))
	local s = math.sign(delta)
	local l = if delta < 0 then inner else outer
	local ri = if delta < 0 then outer else inner
	return s * (math.abs(delta) * (1 - amount) + l * amount),
		s * (math.abs(delta) * (1 - amount) + ri * amount)
end
```

- **Speed-sensitive lock and rate limiting:** `lock = maxLock / (1 + speed / speedForHalfLock)` (`speedForHalfLock = 50–80 studs/s`, `maxLock ~ rad(32)`). Rate-limit steer angle (faster returning to centre) so digital keyboard and touch taps stay smooth.
- **3-segment slip-angle tyre:** `alpha = math.atan2(lateralVel, math.max(math.abs(forwardVel), 3))` (`minSpeed = 3` prevents parked spikes/NaNs). Ramp `mu` linearly from `0` to `peakMu` at `peakAlpha` (road: `rad(8)`, `peakMu = 1.0`; kart: `1.4`), then drop to `slideMu` (`0.75` road, `1.2` kart) by `slideAlpha` (`rad(20)`). Force `= -math.sign(alpha) * mu * load`. Higher front `peakMu` causes oversteer; higher rear causes understeer. Multiply `peakMu`/`slideMu` by raycast hit `Material` for ice, mud, or rain.
- **Friction circle (combined slip):** If `math.sqrt(Fx*Fx + Fy*Fy) > mu * load`, scale both `Fx` and `Fy` down proportionally.
- **Arcade drift loop:** (1) Handbrake drops rear `peakMu`/`slideMu` to `50–60%`; (2) above `~15 deg` slip, raise rear `slideMu` toward `85%` to hold the slide; (3) add counter-steer assist blending toward travel direction; (4) cap spin with yaw damping torque; (5) below `~8 deg` with centered steer, blend grip back over `0.2–0.3 s`.
- **Single tyre source:** Never mix raycast friction forces with chassis collider friction (`Friction = 0`, high `FrictionWeight` on raycast root).

### Engine, Torque Curve and Gearbox

Run the engine model on the driver's client during `PreSimulation`. Do not write `Rpm`/`Gear` as client attributes (they never replicate); remote clients derive RPM locally from replicated chassis velocity using the shared `EngineSpec` ModuleScript, while the server validates top speed against `EngineSpec`.

Derive RPM from road speed to avoid flywheel/clutch solver oscillation:

```lua
--!strict
local forwardSpeed = chassis.AssemblyLinearVelocity:Dot(chassis.CFrame.LookVector)
local wheelOmega = forwardSpeed / spec.WheelRadius
local rpm = math.clamp(wheelOmega * gearRatio * spec.FinalDrive * 60 / (2 * math.pi), spec.IdleRpm, spec.RedlineRpm)
local wheelTorque = spec.PeakTorque * sampleCurve(spec.Curve, rpm) * gearRatio * spec.FinalDrive * throttle
```

- **Torque curve:** 4–6 `{ rpm, factor }` points dropping to `~0.6` at redline.
- **Gear spacing and hysteresis:** Space ratios geometrically (`0.7–0.75x`). `topSpeed(g) = redlineRpm * (2*math.pi/60) * wheelRadius / (ratio * finalDrive)`. Upshift near `0.9` normalized RPM when `throttle > 0.1`; downshift near `0.45` (verify downshift lands below upshift in the lower gear). Cut torque to `0–0.3x` (`0.2`) during `ShiftTime = 0.1–0.2 s` and `0.3x` at redline limiter. Enter reverse (`gear 0`) only below `~2 studs/s` with brake held.
- **Feeding wheels:** Constraint cars set `HingeConstraint.AngularVelocity = gearTopWheelAv * sign` and `MotorMaxTorque = wheelTorque / drivenCount` (braking when `forwardSpeed * throttle < -2` sets target `0` with high brake torque; coasting uses small torque ~`200`). Raycast cars apply `wheelTorque / wheelRadius` capped by `mu * load`.
- **Engine audio:** Scale `Sound.PlaybackSpeed = baseSpeed * rpm / sampleRpm` clamped within `0.5–2.0`, crossfading low and high RPM loops.

## Boats Aircraft and Theme Park Rides

### Boats, Buoyancy and Waves

- **Engine terrain water buoyancy:** Parts with density `< 1` float, `= 1` hover, `> 1` sink. Terrain water wave visuals do not alter physical buoyancy height. Detect water with `BuoyancySensor` (`FullySubmerged`/`TouchingSurface`, AABB approx), `Terrain:ReadVoxels`, or `Workspace:Raycast` (`IgnoreWater = false`, `Enum.Material.Water`).
- **Float-point buoyancy (custom water/waves):** Place `4–8` wide waterline `Attachment`s with `VectorForce` (`World`, `ApplyAtCenterOfMass = false`). Calibrate `k = mass * g / (N * draft)`. At `g = 196.2` and `1`-stud draft, natural bob frequency `sqrt(g/draft)/(2*pi) = 2.2 Hz` feels corky—soften with deeper draft, partial anti-gravity `VectorForce` at CoM, and damping ratio `zeta = 0.5–0.7` (`c = zeta * 2 * math.sqrt(k * mass / N)`). Clamp submersion depth at `draft * 2.5` to prevent nose-dive launches, and clamp `math.max(lift, 0)` so damping never pulls the hull under.
- **Deterministic waves:** Share `Waves.heightAt(x, z, workspace:GetServerTimeNow())` (never `os.clock()`) across physics and visual mesh vertices.
- **Keel and thrust:** Apply anisotropic drag (`sideDrag = 10–20x forwardDrag`; `5:1` jet ski, `3:1` hovercraft). Apply stern `VectorForce` (`Attachment0`) only while propeller is submerged; apply rudder `Torque` scaled by clamped forward speed times `VehicleSeat.SteerFloat` (use `ThrottleFloat`/`SteerFloat`, not deprecated integer `Throttle`/`Steer`).
- **Walkable ship decks:** Use `Seat`s, or client-side relative carry in `PreSimulation` (`delta = shipRoot.CFrame * lastShipCf:Inverse(); root.CFrame = delta * root.CFrame`), or anchored `PivotTo` for huge ships; subtract ship velocity in server movement anti-cheat.

### Aircraft and Flight Models

Pick one tier:
1. **Arcade flight (mounts/jetpacks):** `LinearVelocity` (`Vector`, `World`, `MaxForce = mass * g * 4`) + `AlignOrientation` (`OneAttachment`, `Responsiveness = 25`, `MaxTorque = math.huge`). Bank `-yawInput * rad(50)`, auto-level roll (`4 * dt`), trade pitch for speed (`accel = throttle * 40 - nose.Y * 60`), orient via `CFrame.fromEulerAnglesYXZ(pitch, yaw, roll)`.
2. **Simple aerodynamic model:** Calibrate `K = mass * g / (vCruise^2 * CL(4 deg))` and `vStall = sqrt(mass * g / (K * CLmax))`. Compute angle of attack `alpha = atan2(-flowDir:Dot(up), flowDir:Dot(fwd))`; ramp `CL = 2*pi*alpha` up to `STALL = rad(15)` then drop to floor `0.4`. Dynamic pressure `q = K * speed^2`, `liftDir = right:Cross(flowDir)` (verify sign with debug arrow so pull-up lifts instead of diving), `drag = -flowDir * q * (cd0 + induced * CL^2)`. Add tail `VectorForce` (`ApplyAtCenterOfMass = false`) and angular damping scaled by `q`.
3. **Engine fluid forces (beta):** `Workspace.FluidForces = Experimental`, `BasePart.EnableFluidForces` (disable on non-aero parts), `Workspace.AirDensity`, `Workspace.GlobalWind`, `FluidForceSensor`.

Helicopters combine upward `VectorForce = mass * g * collective`, vertical speed PD damping, `AlignOrientation` tilt, and horizontal drag. Bind `>= 3` axes via `ContextActionService` (invert-Y toggle, auto-throttle on touch, analog `Position.Z` triggers), roll camera only `30–50%` of bank, reclaim server ownership on mid-air pilot exit, and use `Trail` instead of `ParticleEmitter`.

### Rides and Attractions

- **Roller coasters / closed gondolas (shared clock):** Server writes `DepartAt = workspace:GetServerTimeNow()`. Clients move local train clones in `PreRender` along an arc-length-parameterized spline using energy speed `v = math.sqrt(v0^2 + 2 * g * drop)`. Riders pin locally to seats; server teleports riders to exit when ride duration ends. Late joiners sync automatically.
- **Standing elevators / open gondolas (server physics):** Unanchored cab on `PrismaticConstraint` (`ActuatorType = Servo`, `ServoMaxForce = 2–3x` loaded crowd mass, `LimitsEnabled = true`, `SetNetworkOwner(nil)`) or `AlignPosition` (`Responsiveness = 20–40`) + `AlignOrientation`. Open doors only when `math.abs(CurrentPosition - target) <= 0.05` and speed is near zero.
- **Ziplines / grind rails (rider client):** Server validates `ProximityPrompt` and sets `ZipActive` + start time; client drives `HumanoidRootPart` with `AlignPosition`+`AlignOrientation` or `LinearVelocity` and preserves exit momentum; server audits arrival time (`length / speed`).

## Multi-Seat Controls Damage and Garage

### Multi-Seat Roles and Turrets

Use exactly one `VehicleSeat` (`Role = "Driver"`) and plain `Seat` instances (`Role = "Passenger" | "Gunner"`), each with an `ExitAttachment` and optional `Locked` attribute.

- **Ownership:** Only the driver `VehicleSeat.Occupant` changes network ownership (`root:SetNetworkOwner(driver)`; on leave, zero `ThrottleFloat`/`SteerFloat`, apply parking brake, call `SetNetworkOwner(nil)`). Passengers never own the vehicle.
- **Entry, switching and exit:** Set seat `CanTouch = false` and enter via server-validated `ProximityPrompt` (free, not `Locked`, alive, `<= 12 studs`, not `Wrecked`) calling `seat:Sit(hum)`. Reject hijack via `task.defer` `hum.Sit = false`. Switch seats by `hum.Sit = false` then `task.defer` `targetSeat:Sit(hum)`. On exit, validate `ExitAttachment` clearance via `GetPartBoundsInBox` + downward ground ray (fallback: opposite side, then roof).
- **Gunner turrets:** Rotate local massless non-colliding turret visuals on gunner client (`Motor6D`/CFrame), send aim at `10–20 Hz` over `UnreliableRemoteEvent`; server clamps arc, replicates angle attribute for other clients, and raycasts hits from server muzzle using the clamped aim.

### Mobile and Gamepad Controls (Input Action System)

- **Simple default:** `VehicleSeat.ThrottleFloat`/`SteerFloat` (`-1..1`) work cross-device with zero code, but lack analog triggers, drift/boost verbs, and split touch pedals. Avoid modifying `PlayerModule` internals (IAS player scripts shipped June 2026).
- **Input Action System (recommended):** Create an `InputContext` (`Name = "Driving"`, `Priority = 100`, `Enabled = false`) parented under `Player` (server-created under Server Authority); toggle on `Humanoid:GetPropertyChangedSignal("SeatPart")` and disable on exit/death.
  - `Throttle` (`Direction1D`: `W`, `ButtonR2`, touch Gas `UIButton`), `Brake` (`Direction1D`: `S`, `ButtonL2`, touch Brake `UIButton`), `Steer` (`Direction2D` X: `Thumbstick1`, composite `A`/`D`), `Handbrake` (`Bool`: `Space`, `ButtonX`, Drift), `Boost`, `Exit` (hold).
  - Poll `action:GetState()` every frame (`StateChanged` fires only on transitions). Rate-limit digital touch steer buttons.
- **Touch and gamepad UX:** Left thumb steer, right thumb pedals (gas `>= 9–10 mm` inside safe areas), hide default touch pad (`GuiService.TouchControlsEnabled = false`, always restore on exit), offer auto-accelerate and optional `UserInputService:GetDeviceGravity()` tilt. Apply radial deadzone `0.1–0.15` (`InputBinding.Deadzone`), expo curve `sign(x) * |x|^1.5`, `HapticService:SetMotor` (reset off on exit/death), and `InputAction.PreferredBinding` glyphs.

### Vehicle Damage, Repair and Wreck States

Drive server state via attributes (`Health`, `MaxHealth`, `State`) and 4 impact zones: `Healthy` (`>60%`), `Damaged` (`25–60%`: smoke, mild power cut), `Critical` (`0–25%`: fire, `~50%` power, steer wobble), `Wrecked` (`0`: eject, disable seats, `SetNetworkOwner(nil)`, `20 s` timer), `Despawned`. Scale both client engine power and server speed validation by `State`.

- **Server collision damage:** Never trust client `Touched`. Sample `AssemblyLinearVelocity` at `10 Hz`; `dv = (prev - v).Magnitude`; if `dv > 25` (`MIN_DELTA_V`), apply `(dv - 25)^2 * 0.02`. Transform `prev - v` into `root.CFrame:VectorToObjectSpace` for impact zone. Set `DamageImmuneUntil` (server time) across spawn, self-right, and teleports.
- **Panel detachment and repair:** Destroy panel `WeldConstraint`, set `Massless = false`, `CanCollide = true`, `CollisionGroup = "Debris"` (non-colliding with characters), `Debris:AddItem(part, 10)` (cap `2–3` loose panels/car + global cap). Repair stations validate owner, distance, stopped, not `Wrecked`, payment, restore health, and re-clone missing panels from `ServerStorage` template.
- **Wreck order:** Always eject (`hum.Sit = false` + exit placement) BEFORE setting `seat.Disabled = true` (prevents permanently stuck riders). Free garage slot only on `car:Destroy()`.

### Spawner and Garage

Client sends `carId` string (`<= 32` chars; never CFrame or Instance). Server enforces `3–5 s` cooldown, verifies profile ownership, despawns player's active car (cap `1`/player, global cap `~1.2 * maxPlayers`), checks pad clearance via `Workspace:GetPartBoundsInBox` (`IncludeInstances = { workspace.Vehicles, Characters }`), clones from `ServerStorage.VehicleTemplates` (never `ReplicatedStorage`), sets `OwnerUserId`/`EmptySince`, `PivotTo(pad.CFrame + Vector3.new(0, size.Y/2 + 0.5, 0))`, parents to `workspace.Vehicles`, unanchors, THEN calls `root:SetNetworkOwner(nil)`. Sweep every `5 s` to despawn cars empty for `120 s` with owner `>300 studs` away, and despawn on `PlayerRemoving` (ejecting occupants first). Store garage as plain data (`owned[carId] = { paint, rims, plate }`); render showroom previews with stripped local clones in `ViewportFrame`.

## Vehicle Authority Streaming and Racing AI

### Ownership Policy and Server Driving Anti-Cheat

- **Ownership rules:** Never leave parked cars on `SetNetworkOwnershipAuto()` (allows grab-and-fling exploits); anchor or `SetNetworkOwner(nil)`. Unanchoring resets to auto ownership—immediately call `SetNetworkOwner` afterward. Use non-colliding `Vehicles`/`Characters` collision groups (`workspace:RegisterCollisionGroup`, `workspace:CollisionGroupSetCollidable`) in lobbies to stop car-as-weapon griefing.
- **Per-vehicle server validator (`0.25 s` sample):**
  - Track `lastPos`, `lastGood`, `strikes`, and `allowanceUntil` (grant window before boosts, pads, self-right, or teleports).
  - Check horizontal speed (`flatSpeed > maxSpeed * 1.35`, subtracting moving-platform velocity on ferries), hover (downward `-40`-stud ray misses AND `vel.Y > -5`), and angular fling (`AssemblyAngularVelocity.Magnitude` spike).
  - Decay `strikes = math.max(0, strikes - 1)` on clean samples. At `3` strikes: `SetNetworkOwner(nil)`, zero linear and angular velocities, `car:PivotTo(lastGood)`, log telemetry (never kick on one spike).
- **Server Authority (July 2026 release):** `Workspace.AuthorityMode = Server` runs deterministic `RunService:BindToSimulation` using `time()` and `InputAction` under `Player`; forces `StreamingEnabled`, deferred signals, and fixed-step simulation. Best for competitive racing/PvP; client ownership + validator suits casual open worlds.

### Vehicles and `StreamingEnabled`

- **Model modes:** Set all vehicle templates to `ModelStreamingMode = Atomic` so wheels and seats arrive together. For active driven vehicles, use `PersistentPerPlayer` and call `car:AddPersistentPlayer(driver)` on sit and `car:RemovePersistentPlayer(prev)` on exit (never global `Persistent` on every car).
- **Streaming ahead of fast drivers:** Lead time is `StreamingMinRadius / topSpeed` (`256 / 200 = 1.3 s` is too thin on mobile). Mitigate with: (1) higher `StreamingMinRadius`; (2) coarse invisible `Persistent` road collider mesh for primary roads; (3) look-ahead focus via `player:AddReplicationFocus(marker)` moved on `Heartbeat` to `pos + flatVel * 2.5` (costs ~1 extra player of server streaming; remove and destroy on exit); (4) call `player:RequestStreamAroundAsync(pos, timeout)` plus validator allowance before any server teleport.
- **Integrity and remote cars:** Keep `StreamingIntegrityMode = PauseOutsideLoadedArea` and log pauses to tune radii; enable `PredictiveStreamingMode` for checkpoint respawns; test `Player.FrustumStreaming` while reversing before enabling. Publish race standings/minimap from the server (distant cars stream out) and bind car client VFX/audio via `CollectionService` `GetInstanceAddedSignal`/`RemovedSignal` so they rebuild on stream-in.

### Racing AI: Spline Following and Rubber-Banding

- **Spline baking:** Sample a Catmull-Rom spline through ordered control points at load time every `2–4 studs` into `{ pos, dist, curvature, halfWidth }`. Smooth curvature and project tangent vectors flat on hills so crests do not read as corners.
- **Tracking and pure pursuit:** Search a sliding window (`lastIdx ± window`) around the previous sample to avoid jumping across figure-8 overpasses (global search only on respawn). Lookahead `L = math.max(12, speed * 0.6)`:

```lua
--!strict
local loc = root.CFrame:PointToObjectSpace(targetPos)
local angle = math.atan2(loc.X, -loc.Z)
local steer = math.clamp(angle / maxSteerRad, -1, 1)
```

Feed AI throttle, brake, and steer into the exact same vehicle input layer as human drivers.

- **Corner braking and overtaking:** Target corner speed `vCorner = math.sqrt(mu * g / math.max(curvature, 1e-4))`; brake when `v > math.sqrt(vCorner^2 + 2 * aBrake * distToCorner)` over the braking horizon. Overtake with a smoothly blended lateral offset (`1–2 s`, clamped to `halfWidth`, zeroed in heavy braking zones).
- **Fair rubber-banding:** Measure track-distance gap `lap * lapLen + sample.dist`. Scale grip/engine asymmetrically and narrowly: behind up to `+6%` (`1 + math.min(0.06, -gap / 4000)`), ahead down to `-4%` (`1 - math.min(0.04, gap / 6000)`), fading to `1.0` on the final lap. Never teleport visible AI cars.
- **Execution:** Keep AI cars server-owned (`SetNetworkOwner(nil)`), run AI decisions at `10–20 Hz` while applying forces every physics step, switch far off-camera AI to kinematic `PivotTo`, and respawn stuck AI only while unseen.
