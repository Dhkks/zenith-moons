---
title: Roblox Game Math reference
---

<!-- tldr:start -->
Production Luau game math reference for Roblox (right-handed, Y-up, LookVector = -Z): dot/cross combat and steering, CFrame and quaternion swing-twist/compression, easing envelopes and Hermite/Bezier/Catmull-Rom/RMF/Beam/Path2D motion, ray/capsule/swept-sphere/spatial-hash intersection, float32/float64/Big-number precision and formatting, and designer probability/PRD/Wilson statistics.
<!-- tldr:end -->

## Dot Cross and Gameplay Vectors

In Roblox's right-handed Y-up space (`LookVector = -Z`), `a:Dot(b) = |a||b|cos(theta)` gives signed projection along a unit axis, and `a:Cross(b)` gives a perpendicular vector of length `|a||b|sin(theta)`. Always normalize before taking cosines, clamp `Dot` to `[-1, 1]` before `math.acos` (`1.0000001` returns `NaN`), and compare squared distances `offset:Dot(offset) < r * r` in hot loops.

### Backstabs, Flanks, and Blocks

Test direction in the **victim's** frame with flattened XZ vectors and precomputed cosine thresholds (`FRONT_COS = math.cos(math.rad(60))`, `BACK_COS = math.cos(math.rad(130))` ≈ `-0.643`; melee backstab half-angle rule of thumb `40–60°`). Because `Humanoid.AutoRotate` turns `HumanoidRootPart` toward movement, check blocks against replicated aim direction rather than `LookVector`, and apply server history rewind or `150 ms` front hysteresis for latency.

```lua
--!strict
local FRONT_COS = math.cos(math.rad(60))
local BACK_COS = math.cos(math.rad(130))

local function flatUnit(v: Vector3): Vector3?
	local f = Vector3.new(v.X, 0, v.Z)
	return if f.Magnitude > 1e-4 then f.Unit else nil
end

local function classifyHit(victimCF: CFrame, attackerPos: Vector3): "Front" | "Side" | "Back"
	local fwd = flatUnit(victimCF.LookVector)
	local toAtk = flatUnit(attackerPos - victimCF.Position)
	if not fwd or not toAtk then return "Front" end
	local d = fwd:Dot(toAtk)
	if d >= FRONT_COS then return "Front" elseif d <= BACK_COS then return "Back" end
	return "Side"
end
```

### Jitter-Free Steering, Closing Speed, and Gates

- **Turn toward target:** `forward:Cross(toTarget).Y > 0` means the target is to the left (`(-Z):Cross(-X) = +Y`). Compute signed angle with `math.atan2(f:Cross(d).Y, f:Dot(d))`, clamp to `[-maxRad, maxRad]`, and use a per-NPC tiebreaker sign when directly `180°` behind.
- **Closing speed (`rangeRate`):** `(velB - velA):Dot((posB - posA).Unit)`. Negative means approaching; positive means separating. Stop homing-missile steering once `rangeRate > 0` (turning radius `r = speed / turnRate`). Impact damage along contact normal: `(velA - velB):Dot(normal)`.
- **Lap progress & swept gates:** Clamp segment parameter `t = math.clamp((p - a):Dot(ab) / ab:Dot(ab), 0, 1)`, searching only the current and next `2` segments to prevent hairpin skips; score as `lap * segCount + segIndex + t`. For high-speed checkpoints, test signed plane distance `d0 < 0 and d1 >= 0`, compute `t = d0 / (d0 - d1)`, and verify `gateCF:PointToObjectSpace(hit)` lies within `halfWidth`/`halfHeight`.

### Projections, Wall Runs, Bounces, and Aim Assist

- **Projections:** `into = n * v:Dot(n)` and `along = v - into`. Keep `along` unscaled for wall slides; clamp `v:Dot(groundNormal) > 0` to `0` over ramp crests; for a 2-plane corner crease use `crease = nFloor:Cross(nWall).Unit` and `v = crease * v:Dot(crease)`.
- **Wall run & orthonormal frames:** `along = wallNormal:Cross(Vector3.yAxis)` — return `nil` if `along.Magnitude < 1e-3` (near-parallel cross products amplify noise before hitting `NaN`; use `1e-3`, not `1e-9`). Build frames via `CFrame.fromMatrix(pos, right, up, -forward.Unit)` and ensure `right:Cross(up) == back` so the matrix is never mirrored.
- **Bounce & ricochet:** Only reflect when `v:Dot(n) < 0`: `vt * (1 - friction) - vn * restitution`. Bounce pads should set a fixed normal velocity `vt + n * launchSpeed` instead of reflecting. Ricochet grazing check: `math.abs(v.Unit:Dot(n)) < 0.3` (~`72°` from normal).
- **Aim assist:** Remap `Dot` from `[CONE_COS, 1]` to `[0, 1]` before blending (`alignScore * 0.7 + distScore * 0.3`), add `+0.15` stickiness for the active target, and run raycast LOS last on only the top 1–2 candidates.

## Rotations Angles and Quaternions

Roblox conventions: `+Y` turns left, `+X` pitches up/leans back. `CFrame.Angles(rx, ry, rz)` equals `CFrame.fromEulerAnglesXYZ` (`Rx * Ry * Rz`); `CFrame.fromOrientation(rx, ry, rz)` is `YXZ` (yaw-pitch-roll). Never tween `Part.Position` on a welded root (breaks/detaches welds—tween `CFrame`), and never read camera pitch back from `CFrame` near `±90°` (store scalar `yaw`/`pitch`, clamp pitch to `±80–89°`, rebuild with `CFrame.fromOrientation(pitch, yaw, 0)`).

### Scalar Angles, Rate-Limited Turning, and Angular Velocity

Wrap accumulated yaw on write (`((a + math.pi) % (2 * math.pi)) - math.pi`), and add hysteresis around `±180°` on turrets to prevent boundary flicker.

```lua
--!strict
local function rotateToward(cur: CFrame, target: CFrame, maxRad: number): CFrame
	local axis, angle = (target.Rotation * cur.Rotation:Inverse()):ToAxisAngle()
	if angle > math.pi then axis, angle = -axis, 2 * math.pi - angle end
	if angle <= maxRad or angle < 1e-6 then return CFrame.new(cur.Position) * target.Rotation end
	return CFrame.new(cur.Position) * CFrame.fromAxisAngle(axis, maxRad) * cur.Rotation
end

local function angularVelocity(a: CFrame, b: CFrame, dt: number): Vector3
	local axis, angle = (b.Rotation * a.Rotation:Inverse()):ToAxisAngle()
	if angle > math.pi then axis, angle = -axis, 2 * math.pi - angle end
	return axis * (angle / dt) -- world-space rad/s, matches AssemblyAngularVelocity
end
```

World-space deltas multiply on the **left** (`step * cur.Rotation`); local deltas multiply on the **right** (`cur * step`). For unanchored bodies, prefer `AlignOrientation` with `MaxAngularVelocity`.

### Quaternions, Swing-Twist, and Smallest-Three Compression

`CFrame.new(x, y, z, qx, qy, qz, qw)` builds from a quaternion, but `CFrame` has no built-in quaternion getter—extract via the 4-branch trace method from `cf:GetComponents()`. Because `q` and `-q` represent the same rotation, negate `b` when `dot(a, b) < 0` before `nlerp`, `slerp` (fall back to `nlerp` when `dot > 0.9995`), or averaging.

- **Swing-twist (`q = swing * twist` about unit axis `d`):** Project `q`'s vector part onto `d` (`proj = d * (qx*d.X + qy*d.Y + qz*d.Z)`), normalize `{proj.X, proj.Y, proj.Z, qw}` for `twist` (identity if degenerate at `180°` perpendicular swing), then `swing = mul(q, conj(twist))`. Solves tilted turret limits, head clamps, and removing roll from held items.
- **Smallest-three `buffer` codec (7 bytes, `< 0.01°` error):** Drop the component with largest `|c|`, store its `0..3` index in `u8`, flip sign if negative so dropped component is positive, encode remaining 3 components as `i16` scaled by `32767 * math.sqrt(2)`, and reconstruct `sqrt(max(0, 1 - a^2 - b^2 - c^2))`. (Yaw only = `u16` 2 B; Yaw+Pitch = 4 B; raw quat = 16 B.)
- **Gotchas:** Roblox `Animator` uses quaternion `nlerp` only when keyframes are evenly spaced and Linear; otherwise it blends rotation vectors (`axis * angle` from rest)—key large turns densely (`< 120°` per segment). `CFrame:Lerp` flips ambiguously near `180°` (split into two steps). `CFrame.lookAt` with world up corkscrews vertical chains (use minimal rotation from rest pose root-first). Studio's 3D importer rotates GLB `180°` about Y (`+X/+Z` to `-X/-Z`); fix at import, never in gameplay math.

## Interpolation Easing and Envelopes

Use `remap(x, inA, inB, outA, outB, shape?)` (`invLerp` -> `math.clamp(t, 0, 1)` -> optional shape -> `lerp`). **Gotcha:** Luau's `math.map` does **not** clamp, which causes negative falloff damage or UI overflow outside bounds.

### Easing Derivatives, `GetValue`, and Overshoot Budgets

- **Out** (high initial slope: Quad `2x`, Cubic `3x`) gives snappy player-triggered feedback. **In** (zero initial slope: `0.3 s` Quad In covers only `5%` in the first `70 ms`) fits wind-ups and exits. **InOut** fits unchained camera/cutscene moves only.
- Sample Roblox's exact built-in curves with `TweenService:GetValue(alpha, style, dir)` to drive 300+ movers in a single `Heartbeat` loop without creating `Tween` instances.
- **Overshoot:** `Back Out` (`c1 = 1.70158, c3 = 2.70158`) peaks at `~1.0999` (`+10%`) near `t = 0.58`. Check extremes against surrounding geometry.
- **Smoothstep:** `3t^2 - 2t^3` (C1) and `smootherstep = 6t^5 - 15t^4 + 10t^3` (C2) suit lighting/audio/locomotion blends, never direct player-triggered UI.

### AHR Envelopes and Non-Scalar Interpolation

Exponential decay never reaches exact `0` and drifts when impulses stack. Use an Attack-Hold-Release envelope (`40–80 ms` Quad Out attack, hold, `150–400 ms` Quad In release) and soft-limit summed channels with `cap * (1 - math.exp(-sum / cap))` (reference caps: FOV `+12`, offset `1.6` studs, roll `4°`; dash impulse: `+9` FOV, `0.06 s` in / `0.25 s` out, `2.5°` roll):

```lua
--!strict
local function envelope(t: number, attack: number, hold: number, release: number): number
	if t <= 0 then return 0 end
	if t < attack then local u = 1 - t / attack; return 1 - u * u end
	if t < attack + hold then return 1 end
	local r = (t - attack - hold) / release
	if r >= 1 then return 0 end
	return 1 - r * r
end

local function hermite(p0: Vector3, v0: Vector3, p1: Vector3, v1: Vector3, T: number, t: number): Vector3
	local u = math.clamp(t / T, 0, 1)
	local u2, u3 = u * u, u * u * u
	return p0 * (2*u3 - 3*u2 + 1) + v0 * (T * (u3 - 2*u2 + u)) + p1 * (-2*u3 + 3*u2) + v1 * (T * (u3 - u2))
end
```

- **Retargeting:** `hermite` preserves current velocity `v0` (scale `v0, v1` by duration `T`). Note: `TweenService:SmoothDamp` has an undocumented behavior spec in docs—verify in Studio before relying on it.
- **Angles:** `d = (b - a + math.pi) % (2 * math.pi) - math.pi; return a + d * t`.
- **Colors:** `Color3:Lerp` blends in gamma space (muddy red-to-green). Blend in HSV (shortest-arc hue wrap at `1`) or approximate linear RGB: `math.sqrt(x*x + (y*y - x*x)*t)`.
- **Counters / scale across orders of magnitude:** Log-space `math.exp(lerp(math.log(a), math.log(b), t))`.
- **Time:** Compute `t = (workspace:GetServerTimeNow() - startTime) / duration`; never accumulate `dt`, never test `t == 1` (edge-detect `t >= 1`).

## Curves RMF Beams and Path2D

Choose **centripetal Catmull-Rom (`alpha = 0.5`) converted to cubic Beziers** for designer spline paths (cusp- and loop-free on uneven spacing), **cubic Bezier** for shaped arcs, **uniform cubic B-spline** for C2 swoops, **Hermite** for velocity-continuous retargets, **`Path2D`** for UI curves, and **`Beam`** for world ribbons. Note: **`Path3D` members are `RobloxScriptSecurity`** and unavailable to game scripts.

### Centripetal Catmull-Rom, Arc-Length Sampling, and RMF

Even `t` changes speed along uneven segments—precompute a cumulative arc-length table (`20–50` samples/segment, `32` typical) at load and binary-search `uAtDistance`. Ease in **distance** (`TweenService:GetValue` -> arc-length lookup), never curve parameter `t`. For curved projectiles, use quadratic lob control point `c = (from + to) / 2 + Vector3.new(0, 2 * height, 0)`, step via `GetServerTimeNow()`, and raycast each `prev -> curr` segment.

```lua
--!strict
export type Seg = { p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3 }

local function knot(a: Vector3, b: Vector3): number return math.max((b - a).Magnitude, 1e-4) ^ 0.5 end
local function tanAt(a: Vector3, b: Vector3, c: Vector3, d0: number, d1: number): Vector3
	return (b - a) / d0 - (c - a) / (d0 + d1) + (c - b) / d1
end

local function catmullSegment(a: Vector3, b: Vector3, c: Vector3, d: Vector3): Seg
	local d0, d1, d2 = knot(a, b), knot(b, c), knot(c, d)
	local m1, m2 = tanAt(a, b, c, d0, d1) * d1, tanAt(b, c, d, d1, d2) * d1
	return { p0 = b, p1 = b + m1 / 3, p2 = c - m2 / 3, p3 = c }
end

local function rmfUps(pts: { Vector3 }, tans: { Vector3 }, up0: Vector3): { Vector3 }
	local r = (up0 - tans[1] * up0:Dot(tans[1])).Unit
	local ups = { r }
	for i = 1, #pts - 1 do
		local v1 = pts[i + 1] - pts[i]; local c1 = v1:Dot(v1)
		if c1 < 1e-12 then table.insert(ups, r); continue end
		local rL = r - v1 * (2 / c1 * v1:Dot(r))
		local tL = tans[i] - v1 * (2 / c1 * v1:Dot(tans[i]))
		local v2 = tans[i + 1] - tL; local c2 = v2:Dot(v2)
		r = if c2 < 1e-12 then rL else rL - v2 * (2 / c2 * v2:Dot(rL))
		table.insert(ups, r)
	end
	return ups
end
```

Mirror phantom endpoints (`2 * p[1] - p[2]`, `2 * p[n] - p[n - 1]`) for open tracks. Double-reflection RMF prevents `CFrame.lookAt` vertical spin and Frenet inflection flips; apply explicit banking with `CFrame.fromAxisAngle(tan, bank)` and distribute seam roll across closed loops. A cubic Bezier lies inside its control-point AABB (free frustum/range culling).

### `Beam` Cubic Beziers and `Path2D`

- **`Beam` geometry:** `P1` lies `CurveSize0` studs along `Attachment0`'s `+X` (Right) axis; `P2` lies `CurveSize1` studs **back** along `Attachment1`'s `+X` axis. Invisible if either attachment is missing, identical, or outside `Workspace`. Share one attachment per Catmull-Rom joint (`Attachment.WorldCFrame`) for smooth chains.
- **Hanging cable:** Midpoint drops `0.75 * h`, so lower both handles by `4 / 3 * sag` (matches catenary when `sag < span / 4`). Use dedicated attachments.
- **Self-drawing beam:** Apply de Casteljau left-split `splitLeft(seg, math.clamp(t, 0.001, 1))`; start tangent stays constant so only `CurveSize0`, tip `Attachment.WorldCFrame`, and `CurveSize1` change.
- **Ribbon visuals:** Set `FaceCamera = true` on cables, slash arcs, and beam chains to avoid width-orientation twists (taper recipe: wide `Width0`, `Width1 = 0`, `FaceCamera = true`, `LightEmission = 1`). Keep `Brightness` low on hairline beams so `BloomEffect` does not fatten them into bars.
- **`Path2D` UI:** Use `Path2DControlPoint.new(pos, leftTan, rightTan)` (`UDim2`) and `GetPositionOnCurveArcLength(t)` / `GetTangentOnCurveArcLength(t)`. Keep animated UI in the same parent container and clamp `t <= 0.999` to guard against the `t = 1` wrap-to-start bug.

## Intersection Collision and Spatial Hash

Use engine queries (`Raycast`, `Spherecast`, `Blockcast`, `GetPartBoundsInBox/Radius`) for arbitrary map geometry and terrain. Use pure-Luau math for lag-compensated historic hitboxes, designer zones (avoiding `Touched`, which misses stationary players), cursor-on-plane placement, bullet-hell, and `task.desynchronize()` parallel jobs. Combine them: cheap pure-Luau broad test first, engine raycast LOS last.

### Point Containment, Rays, and Slabs

- **Zones:** `inCylinder` checks XZ squared distance and Y bounds; `inBox` transforms via `boxCF:PointToObjectSpace(p)` vs `boxSize * 0.5` (poll at `5–10 Hz`); `inPolygonXZ` casts a `+X` crossing-number ray with strict `>` vs `<=` to avoid vertex double-counting (supports concave, not self-intersecting; precheck AABB).
- **Rays (require unit direction `d`):**
  - `rayPlane`: guard `math.abs(d:Dot(n)) < 1e-8` and cap `maxT` for grazing `Camera:ViewportPointToRay` cursors.
  - `raySphere`: returns `0` when origin is inside; use exit root `-b + math.sqrt(disc)` for shield bubbles.
  - `rayBox` (local-space slab): **explicit parallel branch** `math.abs(dA) < 1e-9` is mandatory—otherwise `0 * inf = NaN` breaks grid-aligned box hits.

```lua
--!strict
local function rayBox(origin: Vector3, dir: Vector3, cf: CFrame, half: Vector3): number?
	local o = cf:PointToObjectSpace(origin)
	local d = cf:VectorToObjectSpace(dir)
	local tMin, tMax = 0, math.huge
	local axes = { { o.X, d.X, half.X }, { o.Y, d.Y, half.Y }, { o.Z, d.Z, half.Z } }
	for _, a in axes do
		local p, v, h = a[1], a[2], a[3]
		if math.abs(v) < 1e-9 then
			if p < -h or p > h then return nil end
		else
			local t1, t2 = (-h - p) / v, (h - p) / v
			if t1 > t2 then t1, t2 = t2, t1 end
			tMin, tMax = math.max(tMin, t1), math.min(tMax, t2)
			if tMin > tMax then return nil end
		end
	end
	return tMin
end
```

### Capsules, Swept Spheres, Intercept Lead, and Spatial Hash

- **Capsules:** Compute closest segment-to-segment distance (Ericson algorithm, handling degenerate zero-length and parallel segments) and test `distSq <= (rA + rB)^2`. For lag-comp melee, store historic character capsules (`r ≈ 1.2` studs default, scaled with avatar size) and sub-step blade sweeps. Reject client `NaN`s at the boundary—a `NaN` capsule is unhittable.
- **Swept spheres:** Relative displacement `rv = (va - vb) * dt`, solve `|d + rv * t|^2 = (rA + rB)^2` for smallest `t in [0, 1]` (prevents `300` studs/s = `5` studs/frame tunneling and yields exact impact point for VFX).
- **Intercept lead:** Solve `(v:Dot(v) - s*s) * t^2 + 2 * d:Dot(v) * t + d:Dot(d) = 0` for smallest positive `t` (linear fallback when `|a| < 1e-9` for equal speeds). Smooth noisy `AssemblyLinearVelocity`, lead `70–90%` for fair AI, and iterate `2–3` times for gravity arcs.
- **2D XZ spatial hash:** Cell size `CELL = 16` (`~2x` entity size), floor-div `cx = pos.X // CELL`, integer key `(cx + 500000) * 1000000 + (cz + 500000)` (`|cx|, |cz| < 500k`), query `3x3` neighbors; keep oversized entities in a separate list or multi-cell insert.
- **Screen UI overlap:** Test `AbsolutePosition`/`AbsoluteSize` AABBs (ignores `Rotation` and parent clipping); break ties by largest overlap area or nearest center.

## Big Numbers Precision and Formatting

| Storage | Type | Exact Integer Ceiling | Range / Gotcha |
|---|---|---|---|
| Luau `number`, `NumberValue`, number Attribute | float64 | `2^53` (`9,007,199,254,740,992`, ~9 Qa) | Max `~1.8e308`; `1e17 + 1 == 1e17` |
| `IntValue` | int64 (`2^63-1`) | `2^53` once read in Luau | Loses low bits above `2^53` in Luau |
| `Vector3`, `CFrame`, `Color3`, `UDim2`, `NumberSequence` | float32 | `2^24` (`16,777,216`, ~7 digits) | Max `~3.4e38`; never store timestamps |
| `int` engine properties | int32 | `2^31 - 1` | Overflows at ~2.14 B |
| `DataStore` | JSON text | Store critical IDs/mantissas as strings or `{m, e}` | Rejects `inf`/`NaN`; double round-trip unverified |
| `OrderedDataStore` | integers only | Undocumented ceiling (reported `2^63`) | Use log-encoding for big scores |

### Float32 Origin, Timestamps, and Integer Currency

- **Far-from-origin float32 ULP:** At `1,000` studs ULP is `0.00006`; at `10,000` -> `0.001` (physics jitter); at `100,000` -> `0.008` (`0.005`/frame conveyors stall); at `1,000,000` -> `0.06` (camera snaps). Compute `start + velocity * t` and keep worlds near origin or split places.
- **Timestamps:** `os.time()` (`~1.7e9`) in float32 snaps in `128 s` jumps; `UnixTimestampMillis` (`~1.7e12`) snaps in `~131 s`. Keep timestamps in float64 or send relative `now - roundStart`. Never persist `tick()` or `os.clock()` (per-machine clocks break across servers).
- **Integer currency:** Store integer minor units, apply percentages in basis points (`price * 1500 // 10000`, exact while product `< 2^53`, i.e., price `< ~6e12`), floor rewards, ceil prices, carry fractional idle remainders in memory, and split remainders evenly (`base = total // parts`, add `+1` to first `total - base * parts`). Validate every saved/remote number with `math.isfinite(x)` (and `x == math.floor(x)` for ints), clamping below `1e300` so `inf - inf = NaN` never corrupts saves. Relative float compare: `math.abs(a - b) <= 1e-9 * math.max(math.abs(a), math.abs(b))`.

### Mantissa-Exponent `Big`, `OrderedDataStore` Log Codec, and Formatting

```lua
--!strict
export type Big = { m: number, e: number } -- m in [1, 10), e integer

local function normalise(m: number, e: number): Big
	if m == 0 then return { m = 0, e = 0 } end
	local shift = math.floor(math.log10(m))
	m /= 10 ^ shift; e += shift
	if m >= 10 then m /= 10; e += 1 elseif m < 1 then m *= 10; e -= 1 end
	return { m = m, e = e }
end

local SCALE = 1e12 -- ~12 sig digits, stays < 2^53 up to e ~ 9000
local function encodeScore(m: number, e: number): number
	return if m <= 0 then 0 else math.floor((e + math.log10(m) + 1) * SCALE)
end
local function decodeScore(key: number): (number, number)
	local log = key / SCALE - 1
	local e = math.floor(log)
	return 10 ^ (log - e), e
end
```

- **Big arithmetic:** For add/sub, swap so `a.e >= b.e`; if `a.e - b.e > 17` return `a`, else `normalise(a.m ± b.m / 10^gap, a.e)`. Multiply: `normalise(a.m * b.m, a.e + b.e)`.
- **Boundary-safe formatting:** Round `m` to significant digits (`math.round(m * 10^(digits - 1)) / 10^(digits - 1)`) **before** picking the suffix tier (`tier = e // 3`), re-normalizing if `m >= 10` so `999,999` renders `"1M"` instead of `"1000K"`. Suffixes: `"", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc"`, then engineering notation `"e" .. (tier * 3)`. Always compare true values for affordability, never formatted strings.

## Designer Probability PRD and Statistics

### Dry Streaks, Stacking Models, and Breakpoints

- **"At least once":** `P = 1 - (1 - p)^n`, inverse `n = math.log(1 - X) / math.log(1 - p)`. At `p = 1%`: `100` tries gives only `63.4%` (`36.6%` still empty), `p90 = 229`, `p99 = 460`, `p99.9 = 690`. Fix long tails with visible pity rather than raising base rate.
- **Stacking (example `10%, 15%, 20%`):**
  - Additive `sum(p_i) = 45%`: requires explicit cap shown in UI.
  - Independent `1 - prod(1 - p_i) = 38.8%`: smooth diminishing returns, never reaches `100%` (ideal for dodge/block/DR).
  - Relative multiplicative `base * prod(1 + b_i) = 13.8%`: display as `x1.2`, never `"+20%"`.
- **EV vs variance & breakpoints:** `E[dmg] = base * (1 + p * (m - 1))`, `Var = base^2 * p * (1 - p) * (m - 1)^2`. Against `300 HP` (`100` base), `50% x2` (`Var = 0.25`) kills in `0%/75%/25%` for 1/2/3 hits (avg `2.25`), while `25% x3` (`Var = 0.75`) one-shots `25%` of the time; raising HP to `301` removes the one-shot entirely. Verify breakpoints with `200,000`-trial Monte Carlo sims (`< 1 s`).
- **Population scale:** Five misses at `80%` (`1 in 3,125`) occur thousands of times daily at scale; a `1-in-1,000,000` event across `10M` daily rolls happens ~10 times per day.

### Controlled Randomness (PRD and Shuffle Bags)

- **PRD (Pseudo-Random Distribution):** Try `k` succeeds with `math.min(1, C * k)` and resets `k = 1` on success (max miss streak `math.ceil(1 / C) - 1`; `p = 0.25` -> `C ≈ 0.085`). Store `k` server-side per player/effect and reset on death/zone change. **Policy rule:** never use PRD or hidden bags for paid random items with disclosed fixed odds; use transparent pity instead.
- **Shuffle bags:** Draw without replacement using `Random:Shuffle(bag)`. Reshuffle if the new bag's first draw repeats the previous bag's last item to remove boundary streaks.

```lua
--!strict
local function prdRate(c: number): number
	local survive, expected = 1, 0
	for k = 1, math.ceil(1 / c) do
		local p = math.min(1, c * k)
		expected += k * survive * p
		survive *= (1 - p)
	end
	return 1 / expected
end

local function prdConstant(targetP: number): number
	local lo, hi = 0, targetP
	for _ = 1, 60 do
		local mid = (lo + hi) * 0.5
		if prdRate(mid) < targetP then lo = mid else hi = mid end
	end
	return (lo + hi) * 0.5
end

local function wilson95(k: number, n: number): (number, number)
	local z = 1.96
	local p, z2 = k / n, z * z
	local denom = 1 + z2 / n
	local center = (p + z2 / (2 * n)) / denom
	local margin = (z / denom) * math.sqrt((p * (1 - p) + z2 / (4 * n)) / n)
	return math.max(0, center - margin), math.min(1, center + margin)
end
```

### Verification and Analytics Traps

- **Drop-rate test sample size (95% CI, relative error `r`):** `n = 3.84 * (1 - p) / (p * r^2)` (`p = 0.001, r = 10%` needs `~384,000` rolls; `r = 25%` needs `~61,000`). Use `wilson95(k, n)` (valid even at `k = 0`) and the rule of three (`3 / n` 95% upper bound for zero hits). Seed `Random.new(seed)` for unit tests.
- **A/B sample size per variant (95% conf, 80% power):** `n = 7.85 * (p1*(1 - p1) + p2*(1 - p2)) / (p1 - p2)^2` (`4.1%` vs `4.5%` requires `~40,000`/variant). Fix duration/sample size up front (peeking inflates false positives), report medians/percentiles on skewed data, split cohorts to avoid Simpson's paradox, and avoid manipulative "near-miss" animations on paid rolls.

## Native Vector CFrame Utilities and Spatial Recipes

### `math` Edge Cases, 2026 Constants, and Native `vector` Library

- **`math` gotchas:** `math.round` rounds half **away from zero** (`0.5 -> 1`, `-0.5 -> -1`). `math.clamp(x, min, max)` **throws if `max < min`**. `math.lerp(a, b, t)` extrapolates outside `0..1`. `math.noise(x, y?, z?)` returns **`0` at all integer coordinates** and has **period `256`** per axis—scale and offset inputs. `math.fmod` takes sign of dividend vs `%` sign of divisor. 2026 constants (`math.tau`, `math.e`, `math.phi`, `math.sqrt2`, `math.nan`—verify Studio version).
- **Native `vector` library (zero GC allocation, same value type as `Vector3`):** `vector.create(x, y, z?)` (`z` defaults `0`), `vector.magnitude`, `normalize`, `dot`, `cross`, `angle(a, b, axis?)`, `floor`, `ceil`, `abs`, `sign`, `clamp`, `lerp`, `min`, `max`, `vector.zero`, `vector.one` (components readable as lowercase `x/y/z` or `X/Y/Z`).
- **`Vector3` methods:** `a:Angle(b, axis?)` (signed `-π..π` with axis), `a:FuzzyEq(b, eps)`, `a:Min`/`Max`/`Abs`/`Floor`/`Ceil`/`Sign`, component-wise `a * b` and `a // 2`. Always guard `.Unit` against zero vectors (`Magnitude < 1e-4` -> `NaN`).
- **`CFrame` utilities:** `CFrame.lookAlong(pos, dir)`, `CFrame.fromRotationBetweenVectors(v1, v2)` (shortest arc—ideal for `alignToNormal`), `CFrame.fromEulerAngles(rx, ry, rz, Enum.RotationOrder)`, `cf:AngleBetween(other)` (`0..π`), `cf:Orthonormalize()` (repairs drift after repeated multiplications), `CFrame * Vector3` (local->world point) vs `CFrame + Vector3` (world translation).
- **`Random` multi-server collision:** Seeding `Random.new(os.time())` in servers booted within the same second produces identical sequences—use unseeded `Random.new()` or mix `game.JobId`. Never trust cross-version RNG determinism for rewards; send outcomes, not seeds.

### Spatial, Smoothing, Random Geometry, Ballistics, and Grid-Snap Recipes

- **Facing & cones:**
  - `facingFlat(from, target)`: zero out `Y` difference, guard `flat.Magnitude < 1e-4` before `CFrame.lookAt(from, from + flat)` (for characters, disable `Humanoid.AutoRotate` or use `AlignOrientation`).
  - `inCone(originCF, targetPos, halfAngleDeg, range)`: check squared range first, return `true` if `dist < 1e-4`, else `originCF.LookVector:Dot(offset / dist) >= math.cos(math.rad(halfAngleDeg))` (follow with raycast LOS).
- **Framerate-independent smoothing & orbit:** `damp(sharpness, dt) = 1 - math.exp(-sharpness * dt)` (sharpness `8–20`; clamp `dt` on frame hitch so cameras don't snap). Evenly spaced client-only orbit followers: `center + Vector3.new(math.cos(a) * r, height, math.sin(a) * r)` with `a = t * speed + (i / n) * 2 * math.pi` (never server per-frame `PivotTo`).
- **Space conversions:** `cf:PointToObjectSpace(worldPt)` (`+X` right, `+Y` up, `-Z` forward), `cf:PointToWorldSpace(Vector3.new(0, 0, -studs))`, and `VectorToObjectSpace`/`VectorToWorldSpace` for directions without translation.
- **Uniform random geometry:**
  - Circle area: `r = radius * math.sqrt(rng:NextNumber())` (without `sqrt`, points clump at the center).
  - Sphere surface: `center + rng:NextUnitVector() * radius`.
  - Spherical-cap weapon spread: `z = rng:NextNumber(math.cos(math.rad(maxDeg)), 1)`, `r = math.sqrt(1 - z * z)`, `phi = rng:NextNumber(0, 2 * math.pi)`, transform `Vector3.new(r * math.cos(phi), r * math.sin(phi), -z)` via `CFrame.lookAlong(Vector3.zero, dir):VectorToWorldSpace(...)`.
- **Ballistics & grid snapping:**
  - Closed-form launch velocity over flight time `T` under `g = workspace.Gravity` (`196.2`): `vx = dx / T`, `vz = dz / T`, `vy = (dy + 0.5 * g * T * T) / T`; position at `t`: `origin + v0 * t + Vector3.new(0, -0.5 * g * t * t, 0)`.
  - `snap(v, step) = math.round(v / step) * step`; `snapYaw(rad)` rounds to `math.pi / 2` increments (offset odd-footprint pieces by half a grid cell and swap X/Z extents on `90°`/`270°` rotations).
