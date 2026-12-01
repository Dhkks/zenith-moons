---
title: Roblox Procedural Animation reference
---

<!-- tldr:start -->
Roblox procedural animation reference covering PreSimulation Transform layering and anti-compounding, exact and substepped springs, IKControl API and constraints, closed-form slanted R15 two-bone IK, elbow swivel and swing-twist wrist limits, FABRIK/CCD and spring/wave/Verlet chains, slope/stair ground IK and 5x5 corpse ground-fit, no-slide procedural gait, look-at/turret leading, BallSocketConstraint ragdolls and pop-free get-up, procedural weapon spins/tosses, spring hit/caught reactions, TweenService/BulkMoveTo world props, cubic B-spline flight, and spatial-hash boids.
<!-- tldr:end -->

## Procedural Layering and Springs

### `PreSimulation` Layering and Anti-Compounding
- Client pipeline: `PreRender` (camera/VFX) -> Render -> `PreAnimation` -> **Animator writes `Transform`** -> `PreSimulation` (write procedural `Transform`s here) -> Physics -> `PostSimulation` -> `Heartbeat` -> Replication. Replace legacy `RenderStepped`/`Stepped` with `PreRender`/`PreSimulation`.
- Composition (Animator value `A`, procedural `R`): `R * A` applies in parent joint frame outside animation (look-at, lean, recoil); `A * R` applies in child animated frame (bone roll); `R` overrides (leg IK, ragdoll); `A:Lerp(R, w)` blends.
- **Compounding trap:** Multiplying into `joint.Transform` compounds forever whenever no track keys that joint or `EvaluationThrottled` skips updating it. Save `animated = joint.Transform` in `PreSimulation` before overlaying and restore `animated` in `PreAnimation`.
- **1-frame FK lag:** In `PreSimulation`, `BasePart.CFrame` is still last frame's physics pose. Compute FK breadth-first from root (`frames[Part1] = frames[Part0] * c0 * j.Transform * c1:Inverse()`) before solving IK or look-at.
- Never replicate `Transform` writes from server (stutters) or client (does not replicate); replicate compact inputs/timestamps (`workspace:GetServerTimeNow()`) and compute locally on every client. Clamp `dt = math.min(dt, 1 / 20)`.

### Springs, Integrators, and Exponential Smoothing
- ODE: `x'' = omega^2 * (T - x) - 2 * zeta * omega * x'`, `omega = 2 * pi * f`. Underdamped overshoot (`zeta < 1`): `exp(-zeta * pi / sqrt(1 - zeta^2))` (`0.72 -> 3.8%`, `0.55 -> 12.6%`, `0.50 -> 16.3%`, `0.42 -> 23.4%`, `0.34 -> 32.1%`). Critical 2% settling time: `t = 0.93 / f`. Steady-state lag behind velocity `u`: `2 * zeta * u / omega`.
- **Exact analytic update (frame-rate independent, scalar or `Vector3`, `e0 = x - T`):**
```lua
local function stepSpring(x: number, v: number, target: number, freq: number, zeta: number, dt: number): (number, number)
	local w = 2 * math.pi * freq
	local e0 = x - target
	if math.abs(zeta - 1) < 1e-4 then
		local k = math.exp(-w * dt); local c = v + e0 * w
		return target + (e0 + c * dt) * k, (v - c * w * dt) * k
	elseif zeta < 1 then
		local a = zeta * w; local wd = w * math.sqrt(1 - zeta * zeta)
		local k = math.exp(-a * dt); local cs, sn = math.cos(wd * dt), math.sin(wd * dt)
		local e = (e0 * cs + (v + a * e0) * sn / wd) * k
		local nv = (v * cs - (a * v + w * w * e0) * sn / wd) * k
		return target + e, nv
	end
	local s = math.sqrt(zeta * zeta - 1)
	local r1, r2 = -w * (zeta - s), -w * (zeta + s)
	local c2 = (v - r1 * e0) / (r2 - r1); local c1 = e0 - c2
	local e1, e2 = math.exp(r1 * dt), math.exp(r2 * dt)
	return target + c1 * e1 + c2 * e2, c1 * r1 * e1 + c2 * r2 * e2
end
```
- Never use explicit Euler (explodes). Semi-implicit Euler (`v += a * h; x += v * h`) requires `omega * h < 0.5`—substep at `120 Hz` (`math.ceil(dt * 120)`). Replace frame-rate-dependent `lerp(x, T, 0.1)` with `alpha = 1 - math.exp(-k * dt)` (`k = math.log(2) / halfLife`). Add velocity impulses to `v` (never `x`); critical peak response `v0 * t * exp(-w * t)` peaks at `t = 1 / w` with `v0 / (w * e)`.
- Tuning baselines: head look-at `2–4 Hz / zeta 1.0`, FPS sway `4–8 Hz / 0.6–0.8`, camera follow `k = 8–15` or critical `3–6 Hz`.

## IKControl Two-Bone Math and Swivel Limits

### `IKControl` API and Constraints
- Parent `IKControl` under `Humanoid` or `AnimationController` with an `Animator`. Key properties: `Enabled` (actual disable switch—**`Weight = 0` does NOT disable solving**), `Type` (`Transform`, `Position`, `Rotation`, `LookAt` aiming `-Z`), `ChainRoot` (start at limb e.g. `LeftUpperArm`, never `HRP`), `EndEffector` (`BasePart`/`Motor6D`/`Bone`/`Attachment`), `Target`, `Offset`, `EndEffectorOffset`, `Pole`, `Priority` (higher resolves later: spine `0`, hand `1`), `SmoothTime` (default `0.05 s`; `0` for rigid handle contact, `0.1–0.2 s` for look-at), `Weight`.
- Methods: `GetChainCount()` (`0` = invalid), `GetChainLength()` (clamp targets to `~0.98x`), `GetNodeLocalCFrame(i)`, `GetNodeWorldCFrame(i)`, `GetRawFinalTarget()`, `GetSmoothedFinalTarget()`.
- Constrain `IKControl` limbs by placing `HingeConstraint` (elbow) and `BallSocketConstraint` (`LimitsEnabled`, `UpperAngle = 80`, wrist) in the same parent `Model` on matching `Part0`/`Part1` attachments. `LookAt` has no built-in angle cone—clamp the target yourself. Do not mix custom `Transform` writes on joints owned by an active `IKControl`.

### Closed-Form Two-Bone IK (Slanted R15 Pure Hinge)
- Standard triangle (`S` shoulder, `T` target, `a` upper, `b` lower, `d = clamp(|T-S|, |a-b|+1e-4, a+b-1e-4)`): `cos(alpha) = (a^2 + d^2 - b^2) / (2*a*d)`, `cos(theta) = (d^2 - a^2 - b^2) / (2*a*b)`. Soft IK near `L = a + b` (`ds = 0.05*L`, `da = L - ds`): `d' = da + ds * (1 - exp(-(d - da) / ds))`.
- **Exact slanted R15 pure-hinge solve** (eliminates forearm roll and sideways elbow bend; branch `s = +1` elbows, `-1` knees; clamp `theta` to `[0.06, 2.55]` rad):
  - Constants: `K = C1u:Inverse() * C0m`, `W = C1m:Inverse() * C0t`, `b1 = K.Position`, `M = K.Rotation`, `w = W.Position`, `c = M:VectorToObjectSpace(b1)`.
  - `Pc = b1:Dot(b1) + w:Dot(w) + 2*c.X*w.X`; `A = c.Y*w.Y + c.Z*w.Z`; `B = c.Z*w.Y - c.Y*w.Z`; `R = sqrt(A^2 + B^2)`; `phi = atan2(B, A)`.
  - `theta = s * clamp((phi + s * acos(clamp((D^2 - Pc) / (2*R), -1, 1))) * s, lo, hi)`.
  - Recompute `v = b1 + M * (CFrame.Angles(theta, 0, 0) * w)`, align triad `Ru = frameOf(uh, e) * frameOf(v, b1):Inverse()` using swivel `p(psi) = r*cos(psi) + uh:Cross(r)*sin(psi)`. Tip transform: `Tt = ((JS * Ru * K * Rx(theta) * W):Inverse() * endCF * C1t).Rotation`.
- Re-read bone lengths every `1 s` (body scales arrive after spawn); verify FK round-trip `< 0.001` studs and elbow `Y/Z == 0`.

### Elbow Swivel and Swing-Twist Wrist Limits
- Prefer swivel angle `psi` over fixed pole points (eliminates pole-flip singularities). Preferred chest-frame elbow vectors (right arm `+X` out): Default `(0.45, -1, 0.35)`, High `(0.8, -0.25, -0.25)`, Across `(0.15, -1, -0.55)`, Two-handed `(0.25, -1, 0.1)`.
- At runtime, search `k = -6..6` (`+-60 deg` in `10 deg` steps) around `prevPsi`, score wrist excess + preference + `0.5*k^2` + reach miss, and critically-damp `psi` before solving (smooth parameters, never raw `Transform`s).
- **Swing-twist wrist clamp** (forearm along hand `Y`, `q = swing * twist`): `tw = wrap(2 * atan2(qy, qw), -pi, pi)`; **unwrap `tw` relative to `prevTwist` BEFORE clamping** (`+-85 deg` bake) to avoid `+-180` flip pops; extract `swing = q * conj(Ry(tw))`, clamp flex `Z` (`70 deg`) and deviation `X` (`30 deg`), rebuild `swing * Ry(tw)`.

## Multi-Bone IK FABRIK CCD and Chains

### When to Use Chain IK vs Simpler Chains
Use FABRIK/CCD only when a multi-bone tip must *reach* a target. Use spring chains/Verlet for lag and follow-through, travelling waves for swimming/flying tails, and weighted aim distribution for spine look-at.

### FABRIK (Position-Based) and CCD (Rotation-Based)
- **FABRIK** (`3–10` iterations for `4–12` joints): if `|target - root| >= sum(len)`, lay straight toward target (clamped to `cone[1]`). Each iteration runs Forward (tip `p[n] = target` back to root pulling each `p[i]` to `len[i]`) then Backward (`p[1] = root` forward to tip with `clampCone(dir, prevDir, cone[i])`, `20–40 deg`/joint for tails—tight cones oscillate). Guard `.Unit` against zero vectors.
- **CCD** (trivial hinge limits, carries twist naturally): loop `i = n..1`, compute `q = fromTo((tip - pivot).Unit, (target - pivot).Unit)`, cap rotation per iteration to `10–20 deg` (prevents tip-only curling), convert to parent frame `parentRot:Inverse() * q * parentRot * rot[i]`, clamp axis-angle, and refresh FK.
- **Parallel transport to Roblox `Transform`s (no corkscrew twist flips):** Never use per-segment `CFrame.lookAt` (flips `180 deg` at vertical). Walk root-to-tip:
  `J = parentCF * c0`; `restDir = (c1:Inverse() * nextC0).Position` (from rest rig, never current pose); `newDir = J:VectorToObjectSpace(p[i+1] - J.Position)`; `T = fromTo(restDir.Unit, newDir.Unit)`; `parentCF = J * T * c1:Inverse()`.

### Non-IK Chains (Springs, Waves, and Verlet)
- **Spring chain baselines (Hz / damping ratio `zeta`):** `spine 7.0/0.72`, `head 6.0/0.55`, `jaw 8.0/0.60`, `arm(1..3) 5.6/4.6/3.9 & 0.55/0.50/0.46`, `leg(1..3) 6.0/5.0/4.2 & 0.62/0.55/0.50`, `wing 4.6/0.50`, `tail 3.4/0.42`, `dangle (capes/tentacles) 2.6/0.34`, `prop 6.0/0.60`. Dying/limp: `freq * 0.55`, `zeta = 0.3`.
- **Travelling wave:** `angle_i(t) = A_i * sin(omega * t - k * i + phase)` (e.g., 7-segment dragon tail: yaw `(1.4 + 0.45*i)` deg, `k = 0.62 rad/seg`, turn bias `-0.36 * turnRate`; necks `+0.3 * turnRate`).
- **Verlet rope:** `x_new = x + (x - x_prev)*damping + g*dt^2`, pin root, iterate distance + cone constraints using a **fixed `1/60 s` substep accumulator** (variable `dt` alters damping).

## Foot Placement Ground IK and Procedural Gait

### Per-Frame Slope and Stair Ground IK (`PreSimulation`)
1. Implied clip floor: `floorY = hrp.Position.Y - hrp.Size.Y / 2 - humanoid.HipHeight`. Compute animated sole from this frame's FK: `sole = footCF.Position - footCF.UpVector * (foot.Size.Y / 2)`; `hAnim = sole.Y - floorY`; contact weight `w = 1 - smoothstep(0.15 * scale, 0.6 * scale, hAnim)`.
2. Cast downward `RAY_UP = 2.5 * scale` to `RAY_DOWN = 2.5 * scale` (reuse one `RaycastParams` excluding character; use 2 rays heel+toe or `workspace:Spherecast` for stairs; ignore slopes `> 40 deg` as walls). Compute `delta = hit.Position.Y - floorY`.
3. **Pelvis drop (hips only move down):** `want = max(0, -deltaL * wL, -deltaR * wR)`. Smooth asymmetrically—fast drop (`rate = 12`), slow recovery (`rate = 5`) via `1 - exp(-rate * dt)`. Apply to Root `Transform`.
4. Foot target: `(CFrame.new(0, -drop, 0) * animFootCF) + up * (delta * w + drop)`; tilt `up -> hit.Normal` clamped to `25–35 deg` (`30 deg`) `* w`; solve each leg with pure-hinge 2-bone IK (`s = -1`, `0.02..2.6 rad`, swivel ref `hrp.CFrame.LookVector`) and blend by `w`.
5. Latch planted point when `w > 0.9` (in `part.CFrame:PointToObjectSpace(hit)` on moving platforms). Fade out over `0.1–0.2 s` during `Freefall`, `Jumping`, `Swimming`, `Climbing`, `Seated`, `Ragdoll`, `PlatformStanding`, leg-owning clips, or beyond `60–100` studs.

### Runtime Ground-Fit Clamp (Corpses and Deaths)
- Sample a `5x5` downward ray grid (`halfSize = 0.75 * maxDim + 1`, cast `400` studs, skip `Transparency >= 0.9` or `CanCollide == false` up to 6 retries; resample only when moved `> 0.45 * halfSize`). Fit least-squares plane (clamped flat if `> 40 deg`), tilt lying body by death progress `0..1`, test all visible OBB corners against bilinear grid, and apply lift `max(0, 0.06 - clearance)` **instantly** upward and `<= 6 studs/s` settling down. For skinned rigs use a `3x3` grid lifting the Root bone.

### Procedural No-Slide Gait and Foot-Plant Layer
- No-slide rule: `L = v / f`, `sweep = beta * L <= 2 * sqrt(Rr^2 - hy^2)` (`beta` duty factor: `> 0.5` walk, `< 0.5` flight/run). Lowering hips (`hy`) extends reach; capping cadence makes flight emerge naturally.
- Shipped 1.6x procedural gait (`~0` slide across `12–120 studs/s`): cadence `f(v) = clamp(1.45 + 0.0105*v, 1.55, 2.75)`, `mv = clamp(v/10, 0, 1)`, `drop = legLen*(0.12 + 0.06*clamp(v/60,0,1))*mv`, `Rr = 0.975*legLen`, `sweep = min(0.62*L, 2*sqrt(Rr^2 - hy^2))`, `beta = clamp(sweep/L, 0.02, 0.62)`, bob `-drop - bobAmp*cos(4*pi*(phase - beta/2))`, swing height `lift * sqrt(sin(pi*u))` (vertical lift-off prevents toe scuff), forward lean `4+3 deg` run (`5+4` sprint) with `4–5 deg` neck counter-tilt.
- **Legs-only Foot-Plant Layer** (fixes sliding on authored clips to `0.00–0.01` across `9.6–120 studs/s`): sample 64 pts/cycle of blended sole paths, detect stance within `0.12 * scale` of min Y (`beta <= 0.7`), latch toe sweep at touchdown with 10-step bisection for up to `40 deg` heel lift, time-stretch swing, cap cadence `min(v / authoredStride, 3)`.
- Dash braking fix: bind `RunService:BindToRenderStep` after control script calling `humanoid:Move(dir)` so Humanoid stops braking against `LinearVelocity`.

## Look-At Ragdolls Weapon Motion and Hit Reactions

### Head Look-At, Aim Split, and Turret Leading
- In parent joint frame `J = UpperTorso.CFrame * Neck.C0` (from this frame's FK, R15 `-Z` forward): `d = J:PointToObjectSpace(target)`, `yaw = math.atan2(-d.X, -d.Z)`, `pitch = math.atan2(d.Y, math.sqrt(d.X^2 + d.Z^2))`, **`R = CFrame.fromEulerAnglesYXZ(pitch, yaw, 0)`** (never `CFrame.Angles`, which rolls the head on diagonals).
- Elliptical clamp (`YAW_MAX = +-70 deg`, `PITCH_MAX = +-40 deg`): `e = sqrt((y/YAW)^2 + (p/PITCH)^2)`; if `e > 1` divide both by `e`. Fade `weight -> 0` when `|y| >= YAW_MAX + 30 deg` (hysteresis stops behind-back shoulder whip). Split `35%` yaw / `15%` pitch to waist, remainder to neck, critically damped at `2.5 Hz`.
- Turret target leading (relative `r = target - muzzle`, velocity `u`, projectile speed `s`): solve `(u:Dot(u) - s^2)*t^2 + 2*r:Dot(u)*t + r:Dot(r) = 0`, pick smallest positive `t`, aim at `target + u * t`. Throttle networked aim updates (`> 2–3 deg`, max every `0.1–0.2 s`).

### `BallSocketConstraint` Ragdolls and Pop-Free Get-Up
- Before ragdoll: set `Humanoid.BreakJointsOnDeath = false` and `RequiresNeck = false` (or disabling Neck kills a living player). Run `ChangeState(Enum.HumanoidStateType.Physics)` (replaces deprecated `Ragdoll`) on the **network owner** (player client or server-owned NPC via `part:SetNetworkOwner(nil)`). Leave Root joint enabled so camera follows and set `HumanoidRootPart.CanCollide = false`.
- Build dedicated `RagA0_*`/`RagA1_*` attachments once in rest pose with X along the child bone (R15 `*RigAttachment` axes follow parts, not bones). Limits (cone / twist deg, `MaxFrictionTorque = 5`): Neck `35/30`, Waist `25/20`, Shoulder `80/45`, Elbow/Knee hinge `0..135`, Wrist `40/20`, Hip `60/30`, Ankle `25/15`. Add `NoCollisionConstraint` between adjacent limbs.
- **Pop-free get-up:** Wait until pelvis speed `< 2 studs/s` for `0.3 s`; check face-down (`lowerTorso.CFrame.LookVector.Y < 0`); reposition root standing while capturing every lying joint via `Transform = (newPart0 * c0):Inverse() * part1 * c1`; re-enable kinematic joints, start get-up clip, and lerp `captured -> animated` in `PreSimulation` over `0.2–0.4 s`. Add a `4 s` respawn watchdog (`0.25 s` tick) to unanchor and rescue stuck `Physics`/`FallingDown` states.

### Procedural Weapon Motion and Spring Hit/Caught Reactions
- **Weapon spins (`RightGrip.C0` or `SwordMotor`):** Pivot sandwich `C0 = CFrame.new(P) * R * CFrame.new(-P) * B`. Cosine-ramped spins (`W = 2*pi*turns / (T - up/2 - down/2)`) give continuous speed/acceleration and exact whole turns; ride spin with hand roll (`22 deg` slow -> `11 deg` fast, split `45%` forearm / `55%` wrist, counter-rotated in grip) plus dead-stop give `18 deg * u * exp(1 - u)` (`u = t / 0.07`).
- **Weapon tosses:** Compute in root frame using **avatar-scaled gravity `TOSS_G = 47.6 studs/s^2`** (not `196.2`), apex `H = G * T^2 / 8`, `com(t) = lerp(from, to, u) + up * 4*H*u*(1-u)`, catch give `w0 * tau * exp(-tau / 0.11)` faded out over `0.42–0.60 s`. Quick regrips `0.08 s` smoothstep.
- **Hit & Caught reactions:** Directional flinch (`|yaw| <= 45` Front, `>= 135` Back, `> 0` Left, else Right) + spring velocity impulses (rad/s `* k`: head `5.5`, arms `4`, spine `3.2`, dangle `4`, tail `3`, legs `0.8`, root `55 deg/s @ 6 Hz, zeta 0.5`). Anchored death topple fallback: `0.55 s` cubic ease-out (`1 - (1-u)^3`) rolling `84 deg` and dropping `0.7 * (HipHeight + HRP.Y/2)`. Procedural "Caught" ultimate classifies rigs into `flyer`/`floater`/`crawler`/`biped` and drives Yank (`0..0.22 s`) -> Drag (`0.7 s` glide) -> Held -> Squeeze (`0.3 s`) -> Hit-stop (`0.07 s`) -> Survive/Die (`AI` locked until `climax + 1.65 s`).

## World Object Tweens Flight Paths and Flocks

### `TweenService`, Nested `BulkMoveTo` Props, and Platforms
- Choose `TweenService` for one-shot transitions, a shared time formula (`workspace:GetServerTimeNow()`, never `angle += speed * dt`) for periodic motion, and `workspace:BulkMoveTo(parts, cfs, Enum.BulkMoveMode.FireCFrameChanged)` for dozens/hundreds of anchored parts (`30 Hz` in `PreRender`).
- `TweenService` gotchas: check `state == Enum.PlaybackState.Completed` on `Completed` (cancelled tweens fire it too); `TweenService:GetValue(alpha, style, dir)` errors on `Bezier` and `Spring` (use it to pre-check `Back`/`Elastic` overshoot clearance); never tween `Position` on a welded `Model` root (breaks welds—tween `CFrame` or `NumberValue`/`CFrameValue` -> `:PivotTo()`).
- **Data-driven `Anim_` nested pivots:** Tag sub-models `Anim_<name>` with `AnimPivot` (`Attachment`/`BasePart`), local `Axis` (never world-space), `Speed`, `Amp`, `Phase`, `Range` (`280–900` studs). Evaluate parents before children: `D(t) = P * M(t) * P^-1`, `Dtotal(child) = Dtotal(parent) * D(child)`, `cf = Dtotal * rest[i]`.
- **Walkable platforms:** CFrame teleports have zero velocity so players slide off—drive via `AlignPosition`/`AlignOrientation`/`PrismaticConstraint`, or set matching `AssemblyLinearVelocity` on the anchored part.

### Cubic B-Spline Flight Paths and Spatial-Hash Boids
- Use a closed **uniform cubic B-spline** (not Catmull-Rom) for **C2 continuity** (smooth curvature/bank without knot snaps) and convex-hull building clearance (`P(u)`, `P'(u)`, `P''(u)` over `a, b, c, d`). Precompute an arc-length lookup table (`SUB = 24` samples/segment) for constant cruise speed (`50–60 studs/s`), walking a monotonic cursor in `O(1)`.
- Attitude & bank: unit tangent `T = P' / |P'|`, curvature `kN = (P'' - T * P'':Dot(T)) / |P'|^2`, `yawRate = v * (T.Z*kN.X - T.X*kN.Z) / max(T.X^2 + T.Z^2, 1e-4)`, coordinated bank `clamp(atan(v * yawRate / 15), -35 deg, 35 deg)` eased with `tau = 0.6 s`; speed eases toward `cruise * (1 - 0.5 * T.Y)` (`tau = 1.1 s`).
- Asymmetric flap bursts (`0.8 Hz`, `D = 0.42` downstroke / `0.58` upstroke using zero-slope cosines): `2–5` beats (`+2` climb, `-2` dive), glides `2.5–5.5 s`, body bob `1.3` studs, tip lag `12%` of beat, neck `+0.3 * turn`, 7-segment tail `-0.36 * turn` + travelling wave.
- **Flocks:** Use deterministic leader-offset + 2-sine noise for zero-network ambient flocks, or 27-cell spatial-hash boids (`CELL = 20`, packed key `(x+512) + (y+512)*1024 + (z+512)*1048576`, weights: sep `1.5*CELL`, align `1.0`, cohesion `0.8`, goal `0.6`, speed `0.7..1.3 * cruise`) at `10–20 Hz` + interpolation. Frustum-cull via `WorldToViewportPoint`, unparent `> 900` studs, and batch rigid birds with `BulkMoveTo`.

## Procedural Motion Additive Layer Springs and World Loops

Two universal rules for runtime joint code: (1) write `Transform` in **`RunService.PreSimulation`** (after `Animator`, before physics; `PreRender`/`Heartbeat` writes get overwritten), and (2) **never compound** `j.Transform = j.Transform * offset` (winds up on `Animator.EvaluationThrottled` or unkeyed frames). Clamp `dt` (e.g. `<= 1/20 s`) so alt-tab/mobile hitches never explode springs.

```lua
--!strict
-- Base-tracking additive layer (works for Motor6D and AnimationConstraint)
type Joint = Motor6D | AnimationConstraint
local lastWritten: { [Joint]: CFrame } = setmetatable({}, { __mode = "k" }) :: any
local lastBase: { [Joint]: CFrame } = setmetatable({}, { __mode = "k" }) :: any

local function animatedBase(j: Joint): CFrame
	local cur = (j :: any).Transform :: CFrame
	if lastWritten[j] and cur:FuzzyEq(lastWritten[j], 1e-4) then return lastBase[j] or CFrame.identity end
	lastBase[j] = cur; return cur
end
-- offset * base rotates in parent space (base * offset drifts in animated child space)
local function writeAdditive(j: Joint, offset: CFrame)
	local out = offset * animatedBase(j)
	;(j :: any).Transform = out; lastWritten[j] = out
end

-- Exact critically damped spring (settles to ~1% in 6.6 / w seconds; works on number or Vector3)
local function springCritical<T>(x: T, v: T, target: T, w: number, dt: number): (T, T)
	local d = (x :: any) - (target :: any)
	local c2 = (v :: any) + d * w
	local e = math.exp(-w * dt)
	return ((target :: any) + (d + c2 * dt) * e) :: T, (((v :: any) - c2 * (w * dt)) * e) :: T
end

-- Underdamped wobble spring (zeta < 1), substepped at <= 1/240 s
local function springWobble(x: number, v: number, target: number, w: number, zeta: number, dt: number): (number, number)
	local steps = math.max(1, math.ceil(dt / (1 / 240))); local h = dt / steps
	for _ = 1, steps do v += (-w * w * (x - target) - 2 * zeta * w * v) * h; x += v * h end
	return x, v
end
```

### Compact Procedural Recipes
- **Look-at (waist + neck):** Transform target into `waist.Part0.CFrame * waist.C0`, clamp yaw `±70°` / pitch `±40°`, smooth with `1 - math.exp(-10 * dt)`, split `35%` waist / `65%` neck, and compose with **`CFrame.fromEulerAnglesYXZ(pitch, yaw, 0)`** (`CFrame.Angles` rolls the head when looking up-and-sideways). Weld hoods/helmets to `Head`.
- **Recoil impulse:** Add rad/s impulse to `kick.vel`, step `springWobble(angle, vel, 0, 28, 0.55, dt)` (`~0.25 s` return with slight overshoot), write additively to `RightShoulder`.
- **Breathing:** `rate = 0.22 + 0.35 * exertion`, `amp = rad(1.2 + 2.5 * exertion)` (`exertion` decays `-0.15/s`); pitch chest `-0.5 * amp * sin(t)` and counter-pitch neck `+0.4 * amp * sin(t)` so eyes stay level.
- **Turn/accel lean:** Compute yaw `turnRate` and local `accel.Z`; drive `Root` joint (never `HumanoidRootPart` itself) with `springCritical` (`w = 12` roll, `w = 10` pitch, clamped `±9°`). Keep total added spine twist `< 20°` with layered clothing.
- **World props & weapon flourishes:** Batch floating/bobbing props (`RANGE = 250` studs, `30 Hz` in `PreRender`, maintained via `CollectionService` for streaming) into one `workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)` call. Sync spinning `Motor6D`s and server-triggered one-offs with `workspace:GetServerTimeNow()`. For character-scale weapon tosses on `Motor6D.C0`, use **`G = 47.6` studs/s²** (1.8 m = 8.7 studs), not `workspace.Gravity` (`196.2`). For hinged lids with `Back` easing, check negative overshoot (`-2°`) against the plinth. Avoid squash/stretch (`part.Size`) on jointed rigs.

## IKControl Presets Analytic Two-Bone Solver and Foot IK Code

### `IKControl` Runtime Presets & Pitfalls
- Must be parented to a `Humanoid` or `AnimationController` with an `Animator`; `ChainRoot` must not be the character's root. Setting `Weight = 0` can still influence poses via `SmoothTime`/`Pole`—tween `Weight` to `0` then set **`Enabled = false`**.
- **Two-handed off-hand grip:** `Type = Transform`, `SmoothTime = 0`, `Priority = 1`, `Pole = LeftElbowPole` behind/below elbow; fade `Weight` to `0` during cross-body swings so the forearm does not clip through the torso (prefer baking fixed weapon grips into clips).
- **Replication & LOD:** Create `IKControl`s on every client and replicate only the target/intent; disable foot IK beyond `30–50` studs or off-screen on mobile, and filter out all characters in `RaycastParams`.

### Analytic Two-Bone Solver, Frame-Accurate FK, and Swing-Twist Limits
Read parent CFrames in `PreSimulation` via FK from `hrp.CFrame + hrp.AssemblyLinearVelocity * dt` (`Part.CFrame` lags by 1 frame). Clamp reach strictly inside `[|a-b| + 1e-3, a + b - 1e-3]` and use `normal = poleDir:Cross(dir).Unit` (stays well-defined near straight limbs). R15 hinge axis: **`+X` for arms**, **`-X` for legs** (if elbow/knee inverts, flip hinge sign, never the pole).

```lua
--!strict
local function solveTwoBone(S: Vector3, T: Vector3, a: number, b: number, P: Vector3, fallback: Vector3)
	local d = T - S; local dist = d.Magnitude
	local dir = dist > 1e-6 and d / dist or -Vector3.yAxis
	dist = math.clamp(dist, math.abs(a - b) + 1e-3, a + b - 1e-3)
	local W = S + dir * dist
	local along = (a * a - b * b + dist * dist) / (2 * dist)
	local h = math.sqrt(math.max(a * a - along * along, 0))
	local perp = (P - S) - dir * (P - S):Dot(dir)
	if perp.Magnitude < 1e-4 then perp = fallback - dir * fallback:Dot(dir) end
	local poleDir = perp.Unit
	return S + dir * along + poleDir * h, W, poleDir:Cross(dir).Unit
end

-- Foot IK flow in PreSimulation:
-- 1) FK animated ankles -> raycast from ankle + (0, 2, 0) down 5 studs (exclude characters).
-- 2) Compute lowest drop, clamp to -MAX_DROP (~1/3 leg length, e.g. 1.2 studs), smooth via springCritical(w=18).
-- 3) Apply drop to Root.Transform (use base-tracking if legs can be unkeyed), recompute LowerTorso FK.
-- 4) Solve each leg (pole at lowerTorsoCF * CFrame.new(0, -1.5, -3)), tilt foot to hit.Normal (max 30 deg),
--    fade weight smoothly to 0 when FloorMaterial == Air (exp(-12*dt)) and on moving platforms store locks in floor-local space.

-- Post-solve swing-twist clamp (wrist bake limits: 70 deg flex / 30 deg dev / 85 deg twist; unwrap twist continuously)
local function clampJoint(rot: CFrame, axis: Vector3, maxSwing: number, minTwist: number, maxTwist: number): CFrame
	local ax, ang = rot:ToAxisAngle(); local s = math.sin(ang / 2)
	local qx, qy, qz, qw = ax.X * s, ax.Y * s, ax.Z * s, math.cos(ang / 2)
	local proj = axis * (qx * axis.X + qy * axis.Y + qz * axis.Z)
	local len = math.sqrt(proj.X^2 + proj.Y^2 + proj.Z^2 + qw^2)
	local twist = len < 1e-9 and CFrame.identity or CFrame.new(0, 0, 0, proj.X/len, proj.Y/len, proj.Z/len, qw/len)
	local swing = rot * twist:Inverse()
	local tAx, tAng = twist:ToAxisAngle()
	if tAx:Dot(axis) < 0 then tAng = -tAng end
	if tAng > math.pi then tAng -= 2 * math.pi end
	local sAx, sAng = swing:ToAxisAngle()
	return CFrame.fromAxisAngle(sAx, math.min(sAng, maxSwing)) * CFrame.fromAxisAngle(axis, math.clamp(tAng, minTwist, maxTwist))
end
```

## Ragdoll Constraints Momentum Carry and Active Ragdoll Code

### Ownership Split (Critical for Replication)
| Step | Player Character | Server-Owned NPC |
|---|---|---|
| Build sockets, disable joints, limb `CanCollide` | Server (replicates) | Server |
| `Humanoid:ChangeState(Physics)` / `GettingUp` | **Owning client** | Server |
| Stop/stand aside animation tracks (`Stop(0)`) | Owning client | Whoever plays them |
| `Animator:ApplyJointVelocities(motors)` | Owning client | Server |

Use **`Enum.HumanoidStateType.Physics`** (replaces deprecated `Enum.HumanoidStateType.Ragdoll`).

### Prebuilt Ball-Socket Setup & Limits
Prebuild on character spawn (`humanoid.BreakJointsOnDeath = false`, `humanoid.RequiresNeck = false`) and toggle `Enabled` on hit to avoid spawn hitches. **Never disable `Root`** (detaches `HumanoidRootPart`/camera) and **never edit R15 `RigAttachment`s** (create dedicated `RagdollA0_*`/`RagdollA1_*` attachments plus `NoCollisionConstraint` between adjacent `Part0`/`Part1`).

- **Tuned R15 cone / twist limits (degrees):** `Neck` `35 / ±45` (`+Y`), `Waist` `25 / ±25` (`+Y`), `Shoulders` `85 / ±60` (`-Y`), `Elbows` `70 / ±10` (`-Y`), `Wrists` `40 / ±20` (`-Y`), `Hips` `60 / ±30` (`-Y`), `Knees` `70 / ±5` (`-Y`), `Ankles` `30 / ±10` (`-Y`). Set accessory handles `Massless = true` and use non-self-colliding ragdoll collision groups.

```lua
--!strict
-- Owning client reaction to server Ragdoll attribute
character:GetAttributeChangedSignal("Ragdoll"):Connect(function()
	if character:GetAttribute("Ragdoll") == true then
		for _, t in animator:GetPlayingAnimationTracks() do t:Stop(0) end
		humanoid:ChangeState(Enum.HumanoidStateType.Physics)
		-- ApplyJointVelocities requires disabled Motor6Ds; on AnimationConstraint rigs, copy root velocity as fallback
		local motors = {}
		for _, d in character:GetDescendants() do
			if d:IsA("Motor6D") and not d.Enabled then table.insert(motors, d) end
		end
		if #motors > 0 then animator:ApplyJointVelocities(motors) end
	else
		humanoid:ChangeState(Enum.HumanoidStateType.GettingUp)
	end
end)
```

### Recovery, Active Ragdoll, and Server Budgets
- **Pop-free get-up:** Wait until root speed `< 1` stud/s, pick `GetUpFaceDown` vs `GetUpFaceUp` via `UpperTorso.CFrame.LookVector.Y < 0`, align root to body heading, re-enable joints, and play get-up with `fade = 0` (or blend from a captured pose snapshot over `0.2–0.4 s`). Validate get-up position on the server to prevent teleport-while-ragdolled exploits; clamp momentum-carry launch speed (`40–60` studs/s) on low FPS.
- **Active ragdoll (`AnimationConstraint`):** Set `IsKinematic = false`, `AngularStrength = 0.35` (values `> 1` can be unstable), `AngularDamping = 0.8` on upper-body joints (`Waist`, `Neck`, `Shoulders`) for `0.4 s` on heavy hits, then restore `IsKinematic = true`.
- **Physics budget:** Each R15 ragdoll adds `~15` parts and `14` constraints; cap simultaneous non-death ragdolls per server, prevent ragdoll-vs-ragdoll collisions, and anchor/despawn corpse ragdolls after `3–8 s`.
