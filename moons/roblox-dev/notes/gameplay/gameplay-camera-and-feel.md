---
title: Gameplay Camera and Feel reference
---

<!-- tldr:start -->
Roblox camera engineering and game-feel reference: frame-rate-independent exponential smoothing (1 - exp(-rate*dt)), deadzones, eased look-ahead, viewport bounds clamping, 3D orbit pitch clamps and occlusion raycasts, first-person look, multi-target framing, trauma^2 noise screen shake, local AnimationTrack hit-stop, TweenService easing table, small/medium/large feedback tiers, and motion accessibility toggles.
<!-- tldr:end -->

## Smooth Follow Deadzones and Bounds

### Frame-Rate-Independent Smoothing

Never write `camPos = camPos:Lerp(targetPos, 0.1)`—it converges nearly 5× faster at 144 FPS than at 30 FPS. Use exponential damping (`rate` ~ `5` floaty to `12` snappy):

```lua
--!strict
local function dampAlpha(rate: number, dt: number): number
	return 1 - math.exp(-rate * dt)
end

-- Usage inside BindToRenderStep (Camera + 1):
-- currentPos = currentPos:Lerp(goalPos, dampAlpha(8, dt))
```

### Deadzone, Eased Look-Ahead, and Bounds Order

For top-down, isometric, or side-scrolling Roblox games, evaluate camera framing in this exact order after the target moves:

1. **Deadzone overflow:** Only shift the internal focus point by the distance the target exceeds `deadzoneHalf` (prevents micro-jitter nausea).
2. **Eased look-ahead:** Compute `desiredLead = moveDir * lookAheadStuds` and exponentially damp `currentLead` toward `desiredLead` over `~0.2–0.4 s` so direction flips never whip the view.
3. **Smooth follow:** Exponentially damp camera position toward `focus + currentLead`.
4. **Clamp the visible frustum (not just the center):** Clamp camera X/Z to `[levelMin + halfView, levelMax - halfView]`; if the room is smaller than the view on an axis, lock to the room center.
5. **Hard-cut reset:** On respawn or teleport, snap `focus` and `currentPos` immediately so the camera does not slingshot across the map.

## Third-Person Orbit First-Person and Framing

### 3D Third-Person Orbit with Wall Occlusion

Compute yaw and pitch from `UserInputService:GetMouseDelta()` or gamepad thumbstick delta, clamp pitch (`[-80°, +45°]` or `[-1.2, 0.6]` rad) so the camera cannot flip overhead or clip under the floor, and cast an occlusion ray from the shoulder/head pivot to the desired camera position:

```lua
--!strict
local Workspace = game:GetService("Workspace")

local function computeOrbitCFrame(
	pivotPos: Vector3,
	yaw: number,
	pitch: number,
	armLength: number,
	shoulderOffset: Vector3,
	ignoreList: { Instance }
): CFrame
	local rot = CFrame.fromOrientation(pitch, yaw, 0)
	local desiredPivot = CFrame.new(pivotPos) * rot * CFrame.new(shoulderOffset)
	local idealCamPos = (desiredPivot * CFrame.new(0, 0, armLength)).Position

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignoreList
	params.IgnoreWater = true

	local offset = idealCamPos - desiredPivot.Position
	local hit = Workspace:Raycast(desiredPivot.Position, offset, params)
	local finalPos = if hit then hit.Position - offset.Unit * 0.4 else idealCamPos
	return CFrame.lookAt(finalPos, desiredPivot.Position + rot.LookVector * 50)
end
```

- **First-person look:** Rotate the character/body on yaw so movement aligns with facing, apply pitch strictly to the camera/head, clamp pitch (`~±80°`), prevent roll drift, lock mouse with `UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter`, and expose both sensitivity and invert-Y settings.
- **Multi-target framing:** Compute the bounding box of all tracked models, aim at its center, and dolly distance back proportional to the bounding radius (clamped to min/max distance).
- **Cutscene blends:** Smoothly interpolate `CFrame` and `FieldOfView` with `Sine` `InOut` between gameplay and cutscene anchors; restore `CameraType` and reset smoothing state on return.

## Trauma Shake Hit-Stop and Easing

### Quadratic Trauma Screen Shake

Maintain a scalar `trauma` in `[0, 1]`. Hits **add** trauma; it decays linearly each frame (`decay = 1.0–1.5/s`). Compute `shake = trauma * trauma` so small impacts gently nudge while heavy blows punch, and drive offsets from continuous `math.noise` (never raw `math.random()` per frame, which buzzes):

```lua
--!strict
local trauma = 0
local clockT = 0
local DECAY = 1.3
local MAX_STUDS = Vector3.new(0.8, 0.6, 0)
local MAX_ROLL_RAD = 0.08

local function addTrauma(amount: number, shakeScale: number)
	trauma = math.clamp(trauma + amount * shakeScale, 0, 1)
end

local function stepShakeOffset(dt: number): CFrame
	if trauma <= 0 then return CFrame.identity end
	trauma = math.max(0, trauma - DECAY * dt)
	local s = trauma * trauma
	clockT += dt * 22
	local ox = MAX_STUDS.X * s * math.noise(clockT, 1.3, 0) * 2
	local oy = MAX_STUDS.Y * s * math.noise(clockT, 7.9, 0) * 2
	local roll = MAX_ROLL_RAD * s * math.noise(clockT, 15.1, 0) * 2
	return CFrame.new(ox, oy, 0) * CFrame.Angles(0, 0, roll)
end
-- Compose last: camera.CFrame = baseCameraCFrame * stepShakeOffset(dt)
```

### Local Hit-Stop and Easing Cheat Sheet

- **Multiplayer-safe hit-stop:** Freeze only the attacker and victim `AnimationTrack`s (`track:AdjustSpeed(0)`) for `0.04–0.12 s` on impact, then restore via `task.delay` (real wall-clock time). Never freeze audio, never stall server logic, and never fire hit-stop every frame of a continuous beam.
- **TweenService curves (avoid `Linear` for juice):**

| Feel Goal | `EasingStyle` | `EasingDirection` | Typical Use |
|---|---|---|---|
| Pop-in / squash rebound | `Back` | `Out` | Button press, pickup pop, damage number spawn |
| Cartoonish bounce | `Elastic` / `Bounce` | `Out` | Playful landing, reward chest (use sparingly) |
| Snappy settle | `Quad` / `Cubic` | `Out` | Knockback ease, recoil recovery, HUD bar settle |
| Wind-up / anticipation | `Cubic` | `In` | Charge telegraph before release |
| Smooth A-to-B transition | `Sine` | `InOut` | Cutscene camera pans, panel slides |

## Impact Tiers and Accessibility Toggles

One punchy hit stacks 4–6 brief channels within `~100 ms` that all return cleanly to rest. Assign every event to a consistent tier so small actions never drown out finishers:

| Tier | Trauma | Local Hit-Stop | Burst Particles | Extra Channels | Example Events |
|---|---|---|---|---|---|
| `Small` | `0.10–0.20` | None | `0–4` | Crisp tick SFX | Footstep, UI hover, coin |
| `Medium` | `0.30–0.50` | `0.04–0.06 s` | `6–12` | `0.06 s` Highlight white flash, knockback | Normal melee hit, jump land |
| `Large` | `0.70–1.00` | `0.10–0.15 s` | `20–40` | Flash + brief FOV punch (`+4–8°`) + rising damage number | Crit, parry, boss kill, explosion |

**Additional feedback details:**
- **Hit flash:** Briefly enable a white `Highlight` (`FillTransparency = 0.2`) for `1–3` frames (`0.04–0.08 s`) and tween out.
- **Damage numbers:** Spawn from a pooled `BillboardGui` with randomized horizontal drift so stacked multi-hits fan out legibly.
- **Mandatory accessibility toggles:**
  - **Screen shake scale (`0–100%`):** Multiply `addTrauma` and cut camera roll when reduced.
  - **Reduce flashing:** Replace white strobe flashes with a steady muted tint.
  - **Reduce camera motion:** Disable FOV punches and roll shake (sync with `GuiService.ReducedMotionEnabled`).

## CurrentCamera FieldOfView and RenderStep Layering

- **Never cache `Workspace.CurrentCamera` at module load:** `CurrentCamera` is client-local (`NotReplicated`) and can be replaced on respawn or teleport. Read `Workspace.CurrentCamera` dynamically and listen to `Workspace:GetPropertyChangedSignal("CurrentCamera")` to re-parent attached objects such as an `AudioListener`.
- **`ViewportFrame` camera gotcha:** Non-`CurrentCamera` cameras (such as `ViewportFrame.CurrentCamera`) initialize with `ViewportSize == Vector2.new(1, 1)`—do not rely on their `ViewportSize` for aspect math before layout.
- **`Scriptable` respawn & indoor ceiling scale:** Re-assert `CameraType = Enum.CameraType.Scriptable` and update `Camera.Focus` after character respawn so streaming stays centered on the view. Size indoor ceilings to `2–3` avatar heights to reduce third-person camera clipping.
- **Additive `BindToRenderStep` offset layering:** Never write camera shake or recoil permanently into `Camera.CFrame` (causes drift), and never bind at or before `Enum.RenderPriority.Camera.Value` (overwritten by Roblox's default camera). Remove the previous frame's additive offset at `Camera.Value - 1` and apply the current frame's offset at `Camera.Value + 1`.
- **Single-owner `FieldOfView`:** `Camera.FieldOfView` is **vertical FOV in degrees**, engine-clamped to **`1–120`** (default **`70`**). Never allow sprint, aim, and hit-FX scripts to execute `Camera.FieldOfView += delta` directly—route named kicks/offsets through one FOV owner and clamp your bookkeeping to `1–120` so deltas match engine state.

## Haptics Juice Budgets and Distance Culling

### `HapticEffect` Timing and Rate Limits

- **API and controls:** Drive controller and phone vibration through `HapticEffect`, expose an in-game on/off toggle, and test on real physical devices (desktop emulators do not reveal motor spin-up feel).
- **Rate limit (`<= 8–10` starts/sec):** Cap haptic triggers at roughly **8 to 10 starts per second**. Higher trigger rates smear pulses into a dull continuous buzz and drain phone/controller batteries.
- **Audio sync:** Touch is slower than hearing and motors need spin-up time, so fire the haptic cue at or slightly before the sound—a vibration noticeably trailing the audio feels like a sluggish echo. Reserve `HapticEffect` for dramatic impacts and tactile UI confirmations (such as mobile drag-and-drop pick-up and drop alongside a short sound), never constant buzzing.

### `Juice` Discipline, Culling, and Mobile Budgets

- **Fire on hit, not on click:** Never schedule impact juice (hit-stop, camera punch, flash) at input/click time—it triggers on whiffs. Fire combat juice strictly on the hit confirmation or animation hit marker, and guard against double-triggering hit-stop/flashes from overlapping ability modules.
- **Distance culling (`~220` studs):** Scale feedback with camera distance—render other players' minor combat/pickup juice only within roughly **`220` studs** of the local camera.
- **Cost buckets and `info` vs `decor` tags:** Classify every juice effect by performance cost bucket and tag it as either **`info`** (gameplay-readable feedback that stays on under load) or **`decor`** (cosmetic flourish dropped first on low tiers).
- **Profiling gate:** Label juice work in the MicroProfiler and stress-test the worst-case combat burst on your weakest target phone after **`15` minutes** of continuous play (thermal throttling exposes frame drops that cold launches hide).

## Critically Damped Springs Anticipation and Mobile Hit-Stop

### Closed-Form Critically Damped Spring vs Tweens

Use `TweenService` for fixed-duration one-shot transitions (opening a panel, scripted fades) and **springs** for moving or interruptible targets (camera follow, hover scale, weapon sway). Always run cosmetic tweens client-side (server tweens replicate every frame). Naive Euler springs explode at `30 fps` or during hitches; use an unconditionally stable closed-form critically damped step instead:

```lua
--!strict
local function stepCritSpring(x: number, v: number, target: number, freqHz: number, dt: number): (number, number)
	local w = freqHz * 2 * math.pi
	local e = math.exp(-w * dt)
	local d = x - target
	local newX = target + (d + (v + w * d) * dt) * e
	local newV = (v - (v + w * d) * w * dt) * e
	return newX, newV
end
```

- **Easing rules:** Use `Enum.EasingDirection.Out` for arrivals and `In` for exits; keep exit durations **`70–80%`** of entrances (e.g., `0.25 s` Quad Out open, `0.18 s` Quad In close). Avoid `0.5 s` `Exponential`/`Quint` Out (last `~40%` is an invisible tail). Watch `Back`/`Elastic` overshoot clipping inside `CanvasGroup` or `ScrollingFrame`. Use `TweenService:GetValue(alpha, style, direction)` to sample curves without allocating `Tween` instances, and ease audio volume/FOV/color (linear volume fades sound abrupt).

### Mobile-Safe Anticipation and Latency Hiding

- **Timing thresholds:** Keep player light-attack wind-up **`< ~100 ms`** and UI press-dip to `0.95` scale for **`60 ms`** (longer reads as input lag). Because human reaction (`200–300 ms`) plus mobile ping (`~150 ms`) totals `350–450 ms`, make dodgeable boss/enemy telegraphs **`>= 500 ms`** (`300 ms` is unfair on phones) paired with sound, flash, and ground decals.
- **Latency hiding:** Start the client wind-up (`windupTrack:Play(0.05)`) and fire `AttackRemote:FireServer(aimDir)` on the exact same frame so server confirmation lands before the active hit window opens.

### Mobile Hit-Stop Quantization and Flurry Caps

Hit-stop is strictly client-local (`30–120 ms` typical). On `30 fps` phones, a `50 ms` freeze quantizes to `1–2` frames and flickers — use **`>= ~66 ms`** if the hit-stop must be felt reliably. Cap cumulative hit-stop during multi-hit flurries (`5 x 50 ms = 250 ms` feels sticky), save and restore `track.Speed` via `AdjustSpeed(0)` + `task.delay` (checking `track.IsPlaying`), drive hit-stop/shake/SFX/VFX from one impact strength scalar, and freeze the defender's pose without locking movement inputs.

## Roblox Camera RenderStep Cutscenes and Layering

### Core Roblox `Camera` API and Render Priorities

`workspace.CurrentCamera` is client-only. Always update **`Camera.Focus`** in `Scriptable` cameras (Roblox prioritizes lighting and streaming detail around `Focus`), and never set `CameraSubject = nil` (it reverts). Use `TweenService` for camera transitions (replaces deprecated `Camera:Interpolate`).

Coordinate RenderStep priorities strictly (`Enum.RenderPriority.Camera.Value`):
- Input reads: `< Camera`
- Additive offset undo (prevents pitch/yaw feedback into default `CameraModule`): `Camera - 1` (`camera.CFrame *= appliedOffset:Inverse()`)
- Full `Scriptable` camera override: `= Camera`
- Additive feedback layer (shake, roll, FOV punch): `Camera + 1` (never raw `RenderStepped`/`PreRender`, whose order relative to `CameraModule` is undefined)
- Viewmodels: `> Camera` (`Enum.RenderPriority.Character.Value`)

Use `WorldToScreenPoint` / `ScreenPointToRay` for GUI/mouse coordinates (includes GUI inset) and `WorldToViewportPoint` / `ViewportPointToRay` for screen-centre aiming (no inset; `Z < 0` means behind camera). Always fire weapons from the character toward the aim hit point and re-validate LOS from the character on the server.

### Layering Additive Feedback Without FOV Runaway

Default `CameraModule` does **not** rewrite `FieldOfView` every frame, so naive `camera.FieldOfView += punch` hits `120 deg` in seconds. Always read `workspace.CurrentCamera` fresh each frame and track both `fovAdded` and the read-back `fovWritten` (Roblox stores `FieldOfView` as a 32-bit float, so comparing against a Luau double fails unless read back):

```lua
--!strict
local fovAdded, fovWritten = 0, 70

local function applyFovPunch(camera: Camera, punch: number)
	local cur = camera.FieldOfView
	local base = if cur == fovWritten then cur - fovAdded else cur
	local nextFov = math.clamp(base + punch, 1, 120)
	camera.FieldOfView = nextFov
	fovWritten = camera.FieldOfView -- read back 32-bit float
	fovAdded = fovWritten - base
end
```

- **Axes safety:** Pure roll (`CFrame.Angles(0, 0, rad)`) leaves `LookVector` unchanged (no undo needed; cap at `2–4 deg` and drop under reduced motion). Pitch/yaw offsets feed back into `CameraModule` and MUST be undone at `Camera.Value - 1`.
- **Single FOV owner & stand-down:** Keep one owner writing `base + sum(effects)` (dash punch `+6–10 deg`, cap total `+12 deg`; hit shake `0.1–0.3 s` decaying to `0`). When `CameraType ~= Enum.CameraType.Custom` or `InCutscene` is set, remove `fovAdded` and stand down while letting springs keep stepping to rest.

### Cutscene Takeovers

Save and restore `CameraType`, `CameraSubject`, and `FieldOfView`; hide HUD; set `CutsceneLock` attribute; blend back smoothly (`~0.55 s`). Wrap cutscenes in `pcall` plus a `task.delay` watchdog so runtime errors can never soft-lock a player in `Scriptable`. For letterbox bars, set `ScreenGui.ScreenInsets = None`, `SafeAreaCompatibility = None`, `ClipToDeviceSafeArea = false`.

## Camera Obstruction Occlusion and Custom Collision

### Built-In Modes and Map-Side Fixes

`StarterPlayer.DevCameraOcclusionMode` / `Player.DevCameraOcclusionMode` offers two modes:
- **`Zoom` (Popper):** Pulls camera forward when blocked by mostly opaque, `CanCollide = true` parts outside the subject assembly (ignores `TrussPart`). Non-collidable decorative shells let the camera clip into the void.
- **`Invisicam`:** Sets client-only `BasePart.LocalTransparencyModifier` on obstructing parts. Gotchas: overwrites `LocalTransparencyModifier` (clashes with ghost/first-person body hiding), fades entire 200-stud walls at once (split walls to room width), and exposes hidden secrets/monsters.

Map geometry fixes beat code: keep ceilings `>= 12–14 studs` and corridors `>= 8 studs`, and use zones to lower `CameraMaxZoomDistance` or toggle `Invisicam` indoors.

### Custom Tag Fade and `Spherecast` Collision

- **Custom fade (`BindToRenderStep` at `Camera.Value + 2`):** Call `camera:GetPartsObscuringTarget({ root.Position, root.Position + Vector3.new(0, 2.5, 0) }, { character })` (two target points eliminate border flicker). Fade ONLY parts tagged `"CameraFade"` (`CollectionService:HasTag`) toward `LocalTransparencyModifier = 0.7`, restoring on exit with a simple per-frame lerp (never create `TweenService` tweens per part per frame).
- **Custom collision:** Always use **`Workspace:Spherecast`** (never a thin raycast, which lets the near clip plane slice wall corners) cast from a pivot inside the excluded character capsule (head/shoulder, not root; `Spherecast` ignores initial intersections):
  - Radius `0.5–1.0` (default `0.75`), hit pullback `hit.Distance - 0.2`, minimum distance `0.5`.
  - **Asymmetric smoothing:** Snap inward instantly (`if target < current then current = target`) and ease outward slowly (`1 - math.exp(-dt * 3)`, half-life `0.2–0.4 s`). Below `~1.5 studs`, fade the character or transition to first-person.

## Vehicle Chase Cameras Speed Effects and Safe Springs

### Vehicle 3-Spring Chase Camera

Run client-only for the active driver (read local client-owned physics directly): bind `Scriptable` at `Camera.Value + 1` on `Humanoid.Seated` (`VehicleSeat`), unbind on unseat/character removal/vehicle destroy, and keep a watchdog back to `Custom`.

Follow **yaw only** (ignore chassis pitch/roll so hills and bumps do not cause nausea) using `damp(hl, dt) = 1 - math.exp(-math.min(dt, 0.1) * 0.693 / hl)`:
1. **Yaw heading** (`hl = 0.15–0.3 s`): blend toward flat velocity when `speed > 8` (`heading:Lerp(flatVel.Unit, 0.35)`). Never auto-flip in reverse.
2. **Position** (`hl = 0.08–0.15 s`): `BACK = 14, UP = 4.5`; raise half-life while airborne; snap `pos = desired` on teleport/reset.
3. **Look-ahead:** `LOOK_AHEAD + speed * 0.05`; freeze look-ahead for `0.2 s` plus impulse shake on large sudden speed drops (impacts). Add a `Spherecast` from vehicle roof to `desired` for obstruction.

Drive speed effects from normalized `s` (`0..1`, e.g. `40..160 studs/s`): FOV `70 -> 85–90` via `s * s` (cap `+20 deg`, or `+6 deg` when `GuiService.ReducedMotionEnabled`), pull-back `1–3 studs`, subtle `8–15 Hz` shake, boost FOV (`0.1 s` attack / `0.6 s` release), and cheap radial `ScreenGui` speed lines (`10–20` frames above `s = 0.6`).

### Hitch-Safe Semi-Implicit Springs and Write Guards

Explicit Euler springs explode when `dt > 2 / omega` (a `4 Hz, zeta = 0.5` spring blows up at `dt = 0.040 s` = `25 FPS` on mobile), producing `inf` -> silent `NaN` written to `Camera.CFrame` -> permanent black screen.

Use **4 guards** with semi-implicit Euler sub-stepping:

```lua
--!strict
local MAX_DT, MAX_STEP = 0.1, 1 / 120
local function broken(n: number): boolean return n ~= n or math.abs(n) > 1e4 end

function Spring:step(dt: number): number
	if dt ~= dt or dt <= 0 then return self.x end
	dt = math.min(dt, MAX_DT)
	if math.abs(self.x - self.target) < 1e-4 and math.abs(self.v) < 1e-4 then
		self.x, self.v = self.target, 0
		return self.x
	end
	local n = math.ceil(dt / MAX_STEP)
	local h = dt / n
	local w, z = self.omega, self.zeta
	for _ = 1, n do
		local a = -w * w * (self.x - self.target) - 2 * z * w * self.v
		self.v += a * h
		self.x += self.v * h
	end
	if broken(self.x) or broken(self.v) then self.x, self.v = self.target, 0 end
	return self.x
end
```

Also validate `setTarget`/`impulse` inputs and guard every per-frame `Camera.CFrame`/`Motor6D`/Part write by verifying all 12 `cf:GetComponents()` are finite (`c == c and math.abs(c) < math.huge`). Test with an artificial `0.3 s` busy-wait hitch.

## Screen Damage Effects and Content Maturity Hit FX

### Camera-Parented `ScreenFX` Architecture (Single Owner)
- Parent `ColorCorrectionEffect` (`ScreenFX_CC`) and `BlurEffect` (`ScreenFX_Blur`) to `Workspace.CurrentCamera` so lighting zones never overwrite them; re-parent on `Workspace:GetPropertyChangedSignal("CurrentCamera")` and reset channels on character removal/respawn.
- **No `VignetteEffect` exists in Roblox** (and post-processing does not affect `ScreenGui`): build low-health/hit vignettes as a radial-gradient `ImageLabel` in a `ScreenGui` with `IgnoreGuiInset = true`.
- **Server-confirmed only:** never predict incoming damage flashes (phantom flashes destroy trust). Server sends one remote with `(amount, sourcePosition, kind)`.
- **Four effects & safety gates:**
  1. **Hit flash:** instant attack, `0.15–0.3 s` quadratic decay; sum active pulses and **cap at `0.6`** so rapid hits merge into one sustained tint rather than strobing (`<= 3` full-screen flashes/s WCAG cap).
  2. **Directional arc:** screen-edge pointer toward `sourcePosition`, fading over `1–1.5 s`.
  3. **Low-health vignette (`< 30%` HP):** red edge + `Saturation = -0.5 * lowHealth` + `Blur.Size = 6 * lowHealth` + slow heartbeat; fade out over `1 s` on heal. Pair red with pulse/heartbeat/icon for colour-blind players and verify mobile HUD contrast.
  4. **Heavy-hit blur:** `< 0.3 s` spike on stuns/explosions—never during aiming or precision platforming.
- Expose a `0–100%` `intensityScale` slider (`0` disables tint, blur, and vignette) and honor `GuiService.ReducedMotionEnabled` for blur and shake:
```lua
--!strict
-- Inside RenderStepped: compose active pulses (weight = strength * (1 - t)^2) + lowHealth
-- flash = math.min(flashSum, 0.6) * ScreenFX.intensityScale
-- local total = flash + lowHealth * 0.35 * ScreenFX.intensityScale
-- cc.TintColor = Color3.new(1, 1, 1):Lerp(avgTint, math.min(total, 1))
-- cc.Saturation = -0.5 * lowHealth * ScreenFX.intensityScale
-- blur.Size = 6 * lowHealth * ScreenFX.intensityScale
```

### Roblox Content Maturity Labels and Kid-Friendly Hit Feedback
Maturity labels gate **Roblox Kids** and **Roblox Select** eligibility, and store art (icons, thumbnails, videos) must match in-game content:
- **`Minimal`:** occasional mild violence; light unrealistic blood. **`Mild`:** repeated mild violence; unrealistic blood (can be heavy). **`Moderate`:** non-graphic realistic violence; light realistic blood. **`Restricted` (18+ ID-verified):** graphic realistic violence; heavy realistic blood; dismemberment/organs. Extreme realistic gore is banned at all labels.
- **Critical compliance rules:** answer the questionnaire for **maximum reachable content** (an optional blood toggle does **not** lower your label); unanswered questionnaires restrict playability; fear descriptors are separate (visible organs/blood vessels = `Moderate` fear even with zero blood).
- **Unrealistic vs realistic boundary:** keep Minimal/Mild hits to non-blood colours (white, yellow, element/team—avoid default red), stylised shapes (stars, shards, cartoon puffs vanishing `< 0.5 s`), and zero persistent pooling decals or wound textures.
- **Seven-layer kid-friendly hit stack:** (1) `40–90 ms` hit-stop, (2) pooled `Highlight` flash (`FillTransparency 0.3 -> 1`), (3) white-core star/shard burst along attack direction (frontal arc for slashes), (4) knockback/stagger, (5) damage number (distinct crit), (6) layered crack + thump SFX, (7) light heavy-only shake. Gate optional blood via a server-side ceiling (`HitFXConfig.MaxStyle = "Stylised" | "Blood"`) so zero blood assets load under `"Stylised"`.

## Feedback Timing Audio Haptic Sync and Hit-Stop Math

### Perceptual Sync Thresholds and Single-Clock `FeedbackSync`
- **Asymmetry (ITU-R BT.1359):** sound arriving **early** is caught ~3x faster (`~45 ms` detectable) than sound arriving **late** (`~125 ms`). Game targets vs visual: `>= 20 ms early` feels broken; **`0–30 ms late`** fuses cleanly; `80–150 ms late` reads as input lag. **Rule: never early; err slightly late.**
- **Hidden latencies:** visual `1–2` frames (apply in input handler or `PreRender`, never `Heartbeat`; Deferred `SignalBehavior` chains add a frame); audio lead-in (`20–80 ms`), unloaded `Sound` stalls, and **Bluetooth headphones (`+100–300 ms`)**; ERM rumble motors lose pulses `< 30–40 ms` to spin-up.
- **Modern haptics (`HapticEffect`):** `HapticService` (`SetMotor`, `IsVibrationSupported`) is **deprecated**. Use `HapticEffect` presets (`UIHover`, `UIClick`, `UINotification`, `GameplayExplosion`, `GameplayCollision`) or `SetWaveformKeys`, kept to `3–5` patterns (`20–40 ms` UI, `50–80 ms` hit, `150–300 ms` heavy, `250–400 ms` warning ramp, double-pulse hurt), never on idle loops.
- **Onset/peak scheduler:** measure `onset` (first sample `> -40 dBFS`) and `peak` (loudest transient). Anchor visual at beat `T`, audio at `T - (peak - onset) - bluetoothOffset` (clamp user wireless offset `0–0.25 s`, or `0.15 s` toggle), haptic at `T - 20..40 ms`, shake at `T + hitStopLength`. If reactive/late, seek `TimePosition = math.clamp(onset + lateBy, 0, peak)`. Pool `4` voices/cue + `PreloadAsync` in `task.spawn(pcall)`. Stamp onlooker `UnreliableRemoteEvent`s with `GetServerTimeNow()`, skipping wind-ups if late and dropping events `> 0.5 s` stale. Verify externally by filming screen + speaker at `60–240 fps` with a `1 Hz` flash+click debug beat.

### Frame-Quantized Hit-Stop and Nyquist-Safe FOV-Invariant Shake
- **Frame quantization & flash counting:** stops `< 66 ms` alternate `1–2` frames at 30 fps. Count impact white flashes by `RunService.PreRender` callbacks (`1–2` frames), **never** `task.wait(1/30)` (which strobes `8` frames at 240 fps).
- **Catch-up hit-stop:** slow `AnimationTrack` to `0.12x`, then play `1.88x` for equal duration so animation catches up to clock-timed VFX.
- **Unified strength ladder (`stop = 0.03 + 0.045 * s` for `s >= 0.45`):** Light `0.30` (`0` stop, `0` trauma); Medium `0.45` (`50 ms`, `0.12` trauma, `0.25%` H kick); Heavy `0.80` (`66 ms`, `0.25`, `0.5%`); Finisher `1.00` (`75 ms`, `0.35`, `0.8%`); Ultimate `1.30` (`89 ms`, `0.60`, `1.2%`).
- **Multi-target & flurry budgets:** max **1 hit-stop per `swingId`**; scale trauma by `1 + 0.35 * math.log(count, 2)`; use max strength across targets. Enforce a rolling `0.6 s` budget of **`140 ms` max hit-stop** with **`60 ms` reserved for finishers** (`80 ms` for ordinary hits), hit-stop `< 15%` of move length, trauma cap `0.6/s` per source, and visible shake (`trauma^2 > 0.05`) `< 10%` of combat seconds. Skip hit-stop on rapid-fire ranged and victim-side multiplayer hits.
- **FOV scaling & 30 fps Nyquist aliasing fix:** fixed `16–22 Hz` shake noise exceeds Nyquist (`15 Hz`) at 30 fps and aliases into random teleport jitter. Cap noise frequency at **`0.4 * smoothedFps`** (`12 Hz` at 30 fps, `24 Hz` at 60 fps), and scale rotation angles by `tan(FOV / 2) / tan(35°)` so `1°` feels identical across ADS/zoom:
```lua
--!strict
local function fractionToDegrees(screenFraction: number, fovDeg: number): number
	return math.deg(math.atan(screenFraction * 2 * math.tan(math.rad(fovDeg) * 0.5)))
end
-- Kick fires on hit frame (1-frame set, 0.10-0.18 s ease-out); noise starts when hit-stop releases.
-- Onlookers: 0.3x trauma with smoothstep falloff 30..150 studs (never hit-stop or kick).
-- Reduced motion: 0.25x kick only (no hit-stop, no noise).
```

## Squash Stretch Anticipation and UI Juice

### UI Feedback Stack, Timings, and Safe Snippets
- **100 ms rule:** answer *registered*, *what happened*, and *how much* within `100 ms`. Every input gets pop + sound; every reward gets motion + number; only major moments get shake. Keep important feedback `>= 0.12–0.15 s` (`0.08 s` is 2 frames at 25 fps). Always respond locally on frame 1, but show confirmed damage/rewards only on server reply.
- **Reference UI motion:** Hover `UIScale 1.06`, lift `3 px`, soft white wash; Press `0.9` in `0.08 s`; Release `Back` `0.3 s`; Panel open `0.82 -> 1` `Back Out` `0.26 s`; Panel close `-> 0.9` `Back In` `0.14 s`; Reduced motion = wash/fade only. Use one idle-disconnecting loop and a weak-key table of wired controls so UI rebuilds stay idempotent.
- **Popups & bursts:** `ClickBurst` (`ScreenGui` with `IgnoreGuiInset = true`, `DisplayOrder = 1000`, ring `10 -> 56 px`, `UIStroke 3 -> 1`, `0.35 s` + 8 spokes skipped under reduced motion; use `input.Position + GuiService:GetGuiInset()` for multi-touch). `FloatGain` rises `30 px` (`0.18 s` Quad Out), flies to counter (`0.45 s` Quad In), bumps counter `UIScale 1.15 -> 1` (`0.25 s` Back Out); merge same-kind gains within `0.55 s`, cap `12` live (`6` on low-end), and use tabular/fixed-width digits.
- **Combat reference timings:** glint `size 2.5 + 3s`, `life 0.18 + 0.08s`; Highlight damage flash throttled `1 / 0.12 s`, stronger `>= 12%` max HP.

### Volume-Preserving Squash-and-Stretch (`Squash` & `PropSquash`)
- **Conservation math:** 2D `width = 1 / height` (`0.8` H -> `1.25` W); 3D `sxz = 1 / sqrt(sy)` (`0.8` H -> `1.118` X, Z). Damping `zeta`: `0.4–0.6` elastic, `1.0` cushion, `< 0.3` jelly. Max squash `<= 50%`, extreme held `< 0.1 s`. Context depths: minimal UI `3–5%`, cartoon UI `8–15%`, collectible props `15–30%`, mascots `30–50%`, player characters pose-only.
- **UI isolation traps:** `UIScale` is uniform (cannot squash). Never resize an outer slot inside `UIListLayout`/`UIGridLayout` (siblings twitch) and never squash text (glyphs distort/re-wrap)—squash an inner `Art` frame while keeping sibling `Label` steady. Set extreme deformation **instantly on frame 1** and spring back (tweening in feels mushy). Anchor `(0.5, 0.5)` for press, `(0.5, 1)` for landing. Sub-step Euler springs at **`120 Hz`** so `4–8 Hz` springs never blow up at 30 fps:
```lua
--!strict
-- 120 Hz sub-stepped spring step (state: { v, vel, freq, zeta })
local function stepSpring(s: { v: number, vel: number, freq: number, zeta: number }, dt: number)
	local steps = math.max(1, math.ceil(dt * 120))
	local h = dt / steps
	local w = 2 * math.pi * s.freq
	for _ = 1, steps do
		local acc = -w * w * (s.v - 1) - 2 * s.zeta * w * s.vel
		s.vel += acc * h
		s.v = math.clamp(s.v + s.vel * h, 0.5, 1.6)
	end
end
```
- **2D velocity stretch:** `1 + k * speed` (`k = 0.08–0.15`, cap `1.4`), derive velocity from `AbsolutePosition` deltas, keep flying `+250` text upright, and note `ClipsDescendants` does not rotate with `Rotation`.
- **3D props (`PropSquash`):** R15 `Motor6D`/`Bone.Transform` carry no scale and `Model:ScaleTo` is uniform + physics-heavy. On client-only visual props (culled `> 60` studs), scale `MeshPart.Size` by `(sxz, sy, sxz)` and shift CFrame Y by `(base.Y * sy - base.Y) / 2` to stay grounded (weld to an invisible collider if standable; `SurfaceAppearance` stretches past `40%`).

### Latency-Masking Anticipation (`LatencyMask`)
- Hide `80–250+ ms` server RTT honestly: start anticipation on press -> wait `minSeconds` (`0.3–0.6 s` cheap actions, up to `1.5 s` rare reveals) -> hold loop if reply still pending until response or timeout -> `reveal(result)` or `fail()` (wrap request in `pcall`).
- **Combat split:** player light attacks keep body wind-up to `2–6` frames @ 30 fps while anticipating in glint/trail/SFX on frame 1. Enemy wind-ups are a dodge contract: `0.5–0.8 s` with a `10–15%` vertical silhouette crouch readable at `60` studs on phones. Never add anticipation to navigation menus, locomotion starts, or rapid auto-clicks (rate-limit kicks `>= 80 ms`).

## Reward Celebrations and Mobile Juice Governor

### Tiered Reward Celebrations, Honest Suspense, and `RewardQueue`
- **Session cap:** total celebration time **`< 10%`** of play time. Scale tiers by adding layers (reserve world dim + HUD hide strictly for top `1–2` tiers): Common `0.3–0.5 s` (pop + SFX + count-up); Uncommon `0.6–0.8 s` (+ colour wash); Rare `1.0–1.5 s` (+ burst + riser); Epic `2 s` (+ edge glow, banner, FOV punch); Legendary `3–4 s` (+ WCAG-safe flash, shake, music sting); Top tiers `5–6 s` (+ dim world, hide HUD, server banner).
- **Legendary 4-beat (`3.5 s`):** Anticipation `0–1.2 s` -> Reveal `1.2–1.5 s` (1-frame flash, `1.15x` spring, riser peaks here) -> Payoff `1.5–3.0 s` -> Settle `3.0–3.5 s`. Lock primary confirm/dismiss buttons for **`~0.3 s`** after reveal to prevent accidental mash-through; allow tap-to-skip to payoff after `~0.5 s` on repeats (never skip item view).
- **Honest suspense (anti-dark-pattern):** server rolls BEFORE animation; reels show only items reachable in the player's current world/pool; escalating tells derive strictly from the real result (no fakeouts); draw near-miss neighbours from real odds; **never celebrate losses disguised as wins** (scale by net value) or celebrate paid drops louder than earned ones.
- **Safe-moment `RewardQueue`:** server grants rewards immediately on earn (never on animation end). Queue merges same kind+tier within `0.6 s`, compresses to `0.5x` length at backlog `>= 3`, downgrades to toast after `20 s` max wait, sorts by `tier desc, queuedAt asc`, and polls `isSafe()` every `0.25 s` (alive, no cutscene/blocking panel, `>= 3 s` out of combat). Auto-roll mode uses a compact overhead reel leaving movement free, interrupting only above the player's chosen tier.
- **Log-scaled count-ups & WCAG:** `duration = math.clamp(0.35 + 0.22 * math.log10(gain), 0.35, 1.8)`, Quad/Exp Out, `<= 30 Hz` text updates, `12–20/s` tick SFX climbing `4–7` semitones. Enforce WCAG 2.3.1 (`<= 3` flashes/s, no saturated red) and `ReducedMotionEnabled`.

### Adaptive Mobile `JuiceGovernor` and Bounded Pools
- **Fill-rate law:** GPU pixel area hurts phones more than particle count (1 soft glow covering 1/3 screen costs more than 20 small sparks). **Never animate `TextScaled`** (re-shapes text every frame—use fixed `TextSize` + `UIScale`), restrict `CanvasGroup` to active fades (off on Tier 1), stop looping shines on hidden panels, and don't assume Roblox disables post-FX on low quality.
- **Three-tier governor with thermal hysteresis:** read ceiling from `pcall` on `UserSettings():GetService("UserGameSettings").SavedQualityLevel` (`1–3 -> T1`, `4–7 -> T2`, `8–10 -> T3`, `Automatic -> cap T3, start T2`; never exceed manual choice). EMA-smooth `dt` (`dt * 2`, ignore spikes `> 0.25 s`): drop 1 tier if avg `> 1.15x` frame target for `2 s`; raise 1 tier if `< 0.8x` for `10 s`; drop target to `30 fps` if T1 stays over budget (guards `15–20 min` thermal throttling):

| Tier | Spawns / Frame | Particles / Sec | Live Highlights | Post-FX | Particle Scale |
|---|---|---|---|---|---|
| **Tier 1 (Low)** | `3` | `120` | `2` | `false` | `0.4` |
| **Tier 2 (Mid)** | `8` | `400` | `5` | `false` | `0.7` |
| **Tier 3 (High)** | `20` | `1200` | `8` | `true` | `1.0` |

- **Bounded `Pool<T>`:** cap pool size (e.g., `24` labels) and destroy overflow past `max`; hide (`Visible = false`) instead of reparenting; reset mutated properties; pre-warm a few/frame during loading.
- **Info vs Decor & cheap substitutes:** tag every effect `info` (telegraphs, hit confirms, status, rarity labels—**never degraded**) or `decor` (cut onlookers first). Low-tier swaps: `BlurEffect` -> 2-frame `0.85`-alpha `Frame`; `BloomEffect` -> brighter spark `Color3`; big glows -> smaller opaque sparks; Highlights on all hits -> bosses/target only; trails every swing -> heavy beats; `30 Hz` count-up -> `10 Hz`; confetti -> `UIGradient` sweep; **keep camera shake and SFX** (nearly free). Wrap work in `debug.profilebegin("Juice:...")` and verify flat instance count + Lua heap after stress.
