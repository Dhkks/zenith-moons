---
title: Gameplay Input and Movement reference
---

<!-- tldr:start -->
Roblox input architecture and platformer movement-feel reference: Input Action System (InputContext/InputAction/InputBinding), conflict-checked rebinding, radial stick deadzone math, seconds-based input buffering (0.10-0.15 s) and coyote time (0.08-0.12 s), last-device glyph swapping, accessibility checklist, jump kinematics solved from height + time-to-apex, asymmetric fall gravity (1.5-2.0x), variable jump cut, apex hang, ceiling corner nudging, one-way platforms, and moving-platform carry deltas.
<!-- tldr:end -->

## Action Mapping and Analog Filtering

### Named Action Layer on Roblox

Gameplay should ask *"did `Dash` fire?"*, never *"is `Enum.KeyCode.LeftShift` down?"*.
- **Preferred modern layer:** Author `InputContext`, `InputAction`, and `InputBinding` objects (with `Workspace.PlayerScriptsUseInputActionSystem` enabled when overriding default player controls). Enable/disable whole contexts (e.g., `Gameplay` vs `Menu` vs `Vehicle`) using `Priority` and `Sink` so menus cleanly preempt movement without duplicating listeners.
- **Rebinding with conflict protection:** Capture the next `InputObject.KeyCode` via `UserInputService.InputBegan`, reject or swap if another action in the same context already owns that binding, never allow unbinding the menu/escape key without an alternate path, always provide **Reset to Defaults**, and persist custom bindings in the player's profile (`roblox-datastores`).

### Radial Analog Deadzone and Response Curve

Raw gamepad thumbsticks drift near zero. Apply a **radial** deadzone on vector magnitude and remap `[deadzone, 1]` back to `[0, 1]` so movement starts smoothly instead of jumping:

```lua
--!strict
local function filterStick(raw: Vector2, deadzone: number, exponent: number): Vector2
	local mag = raw.Magnitude
	if mag < deadzone then
		return Vector2.zero
	end
	local norm = math.clamp((mag - deadzone) / (1 - deadzone), 0, 1)
	-- exponent > 1 (e.g. 1.5..2.0) gives finer aim precision near center
	return raw.Unit * (norm ^ exponent)
end
```

## Buffering Coyote Time and Accessibility

### Forgiving Timing Windows (Seconds-Based)

- **Input buffer (`0.10–0.15 s`, ~6–9 frames at 60 Hz):** Latch a jump/attack press pressed slightly before landing or recovery end; fire the instant the precondition becomes true.
- **Coyote time (`0.08–0.12 s`):** Allow a ground jump briefly after walking off a ledge.
- **Critical rule:** Zero **both** timers the instant the jump fires so one press never triggers a double jump. Capture discrete presses as events (`InputBegan`) and consume them inside the simulation step (`PreSimulation`/`Heartbeat`) so presses between ticks are never dropped.

### Device Hot-Swapping and Touch Controls

- Listen to `UserInputService.LastInputTypeChanged` to detect active device (`KeyboardMouse`, `Gamepad`, `Touch`) and live-swap button prompts without restarting.
- Use `UserInputService:GetStringForKeyCode(keyCode)` or `GetImageForKeyCode(keyCode)` so PlayStation/Xbox/PC glyphs match the connected hardware automatically.
- Route on-screen touch buttons and floating-origin virtual thumbsticks through the exact same named action callbacks as keyboard/gamepad; avoid requiring simultaneous multi-touch chords.

### Accessibility Checklist

- Full per-device remapping with conflict detection + Reset to Defaults.
- **Toggle vs Hold** options for sustained actions (sprint, crouch, aim-down-sights).
- Single-input alternatives for simultaneous chords and "hold instead of mash" for QTEs.
- Independent sensitivity, deadzone, and X/Y axis inversion sliders.
- Optional extended timing windows for coyote/buffer where competitive fairness allows.

## Jump Kinematics and Asymmetric Gravity

Tune jumps by **designer outcomes**—peak height `h` (studs) and time to apex `t` (seconds)—not trial-and-error gravity guesses. In Roblox (`+Y` is up):

```lua
--!strict
local JUMP_HEIGHT = 12 -- studs
local TIME_TO_APEX = 0.35 -- seconds
local FALL_GRAVITY_MULT = 1.8 -- 1.5..2.0 kills floatiness
local APEX_VY_THRESHOLD = 4.0 -- studs/s band for hang time
local APEX_GRAVITY_MULT = 0.5
local VAR_JUMP_CUT = 0.45 -- multiply upward vy on early release
local MAX_FALL_SPEED = 110 -- clamp terminal velocity to avoid tunneling

local riseGravity = (2 * JUMP_HEIGHT) / (TIME_TO_APEX * TIME_TO_APEX)
local jumpVelocity = (2 * JUMP_HEIGHT) / TIME_TO_APEX
```

### Core Feel Loop (Custom Character / Controller)

```lua
--!strict
local COYOTE_TIME = 0.10
local BUFFER_TIME = 0.12

local coyoteTimer = 0
local bufferTimer = 0

local function stepVerticalJump(
	dt: number,
	vy: number,
	isGrounded: boolean,
	jumpPressed: boolean,
	jumpReleased: boolean,
	holdingDown: boolean
): (number, boolean)
	if isGrounded then
		coyoteTimer = COYOTE_TIME
	else
		coyoteTimer = math.max(0, coyoteTimer - dt)
	end
	if jumpPressed then
		bufferTimer = BUFFER_TIME
	else
		bufferTimer = math.max(0, bufferTimer - dt)
	end

	local jumped = false
	if bufferTimer > 0 and coyoteTimer > 0 then
		vy = jumpVelocity
		bufferTimer = 0
		coyoteTimer = 0 -- consume both to prevent double jumps
		jumped = true
	end

	if jumpReleased and vy > 0 then
		vy *= VAR_JUMP_CUT -- short hop on tap
	end

	local g = riseGravity
	if not isGrounded and math.abs(vy) < APEX_VY_THRESHOLD then
		g *= APEX_GRAVITY_MULT -- brief apex hang for air control
	elseif vy < 0 then
		g *= FALL_GRAVITY_MULT
		if holdingDown then g *= 1.35 end -- optional fast-fall
	end

	vy = math.max(-MAX_FALL_SPEED, vy - g * dt)
	return vy, jumped
end
```

### Tuning Starting Points

| Parameter | Typical Range | Purpose |
|---|---|---|
| Time to apex | `0.25–0.45 s` | Lower = snappier, tighter control |
| Fall gravity mult | `1.3–2.2×` | Primary lever for weighty, non-floaty landings |
| Ground accel time | `0.03–0.12 s` | Time to reach top speed (short = arcadey) |
| Air control mult | `0.5–1.0×` ground | `< 1` gives committed arcs; `1` gives precision |

For standard Roblox `Humanoid` games, set `Humanoid.UseJumpPower = false` and tune `Humanoid.JumpHeight` directly, then apply downward extra force via `VectorForce` while `Humanoid:GetState() == Enum.HumanoidStateType.Freefall` and `root.AssemblyLinearVelocity.Y < 0` to achieve asymmetric fall gravity.

## Corner Correction and Platform Mechanics

- **Ceiling & ledge corner nudging:** When a rising jump barely clips the outer edge of an overhead ledge (`0.5–1.2` studs), raycast both upper corners of the character; if only one corner is blocked and the opposite side is clear, nudge the character laterally around the lip while preserving upward velocity so jumps feel generous instead of sticky.
- **One-way jump-through platforms:** Set the platform `CanCollide = false` locally when the character's feet are below the platform top surface (or when holding Down + Jump for `0.15 s`), and re-enable `CanCollide = true` once feet clear above the surface while falling.
- **Moving platforms:** Characters riding CFrame-moved anchored parts slide off unless carried. Raycast straight down each frame (`PreSimulation`/`Heartbeat`): if standing on a tagged `MovingPlatform`, add `(platform.CFrame * prevPlatformCFrame:Inverse())` delta to the character's `HumanoidRootPart.CFrame`. On jump-off, optionally inherit clamped horizontal platform velocity so leaps feel physical without flinging players off-map.

## RequiresLineOfSight Stamina UserInputService and VehicleSeat

### `ProximityPrompt.RequiresLineOfSight` and Defaults

- Documented `ProximityPrompt` defaults: `ActionText = "Interact"`, `ObjectText = ""`, `KeyboardKeyCode = E`, `GamepadKeyCode = ButtonX`, `RequiresLineOfSight = true`, `MaxIndicatorDistance = 0` (distant indicator off).
- Because `RequiresLineOfSight` casts from the camera to the prompt's parent, decorative trim or glass in front of a kiosk/chest silently hides the prompt. Fix by: (1) parenting the prompt to an `Attachment` positioned in front of the decoration, (2) setting `CanQuery = false` on non-blocking decorative parts, or (3) disabling `RequiresLineOfSight` for that prompt.

### `Stamina` Mechanics and Mobile Readability

- Stamina is one of the easiest systems to make feel bad—always pair drain with a clear **regen delay**, an **exhausted lockout** (so players cannot spam 1-frame sprint/attack flickers), and an always-readable bar so players immediately understand why an action failed or why they died.
- **Hold-to-attack parity:** If holding attack fires faster than clicking, the hold loop is bypassing pace or stamina gates—route both single clicks and held loops through the exact same `tryAttack` gate.
- **Phone HUD sizing:** Draw HP and stamina bars **`1.85x` larger** on phones (e.g., `15 px` labels on `30 px`-tall bars) so combat resources stay legible under thumb grip.

### `UserInputService` Rules and Deprecations

- **Mobile controls toggle:** `UserInputService.ModalEnabled` is superseded by **`GuiService.TouchControlsEnabled`**.
- **`gameProcessedEvent` discipline:** Check `gameProcessedEvent` in every gameplay `UserInputService` handler. Full-screen touch events (`TouchPinch`, `TouchPan`, `TouchSwipe`, etc.) also fire for touches being consumed by Roblox's default camera and thumbstick—check both `gameProcessedEvent` and your own active UI state before acting.
- **Localized key labels:** Use `UserInputService:GetStringForKeyCode(keyCode)` to display the actual character printed on the player's keyboard layout when showing prompts or rebind menus.
- **Server Authority (`BindToSimulation`) restriction:** Shared simulation `ModuleScript`s running under `BindToSimulation` execute on both client and server; use `time()` and **never** call `UserInputService`, `Instance:Destroy()`, or reparent instances inside simulation callbacks.

### `VehicleSeat` Setup

- Read **`ThrottleFloat`** and **`SteerFloat`** (alongside `MaxSpeed`, `Torque`, and `TurnSpeed`)—the older integer `Throttle` and `Steer` properties are **deprecated**. Decide upfront whether vehicles read `VehicleSeat` floats or a dedicated Driving `InputContext` (Input Action System).
- **One `VehicleSeat` per vehicle:** Never place two `VehicleSeat`s on the same chassis. Make the driver seat the sole `VehicleSeat` and build all passenger/gunner positions as regular `Seat`s annotated with `Role`, `ExitAttachment`, and optional `Locked` attributes.

## Custom Controllers Parkour and Player Grabs

### Custom Character Controllers and Movement Anti-Cheat

Simulate player movement on the owning client for zero latency (or use `Workspace.AuthorityMode = Server` + deterministic `RunService:BindToSimulation`); server observes and rejects exploits. Do not fork `PlayerModule`—layer on top of `Humanoid.MoveDirection` (binding after `ControlModule`, which overwrites `Humanoid:Move()` each frame), or set `DevComputerMovementMode`/`DevTouchMovementMode = Scriptable`.

- **State machine (`Ground`, `Air`, `Dash`, `Slide`, `Slam`, `Locked`):** Avoid piles of booleans. Drive `Locked` from character attributes (`CutsceneLock`, `FrozenUntil`, `KitControl`; suffix client-only untrusted flags `*Local`).
- **Stamina & speed stack:** Max `100`, drain `15–25/s`, dash cost `20–35`, regen delay `0.6–1.2 s`, regen `25–40/s`, exhausted lockout until `25%`; auto-sprint on touch. Track speed via a named dictionary `mults[key] = val?` recomputing `WalkSpeed = BASE * product` (eliminates sticky buffs).
- **Jumps & abilities:** Coyote `~0.1 s`, jump buffer `0.1–0.15 s`; refill double jump ONLY on `5`-ray verified floor (`Normal.Y >= 0.55`, stops steep-wall jump exploits). Dash with `LinearVelocity` (`Plane` mode, `0.15–0.3 s`) + `Humanoid:Move(dir)` (stops standstill braking) + server `0.40 s` i-frame timestamp. Slide casts a ceiling check before standing.
- **Server speed validator (`0.5 s` sample, horizontal only):** `budget = allowedSpeed * dt * 1.5 + 8`; `3` strikes rubber-band to `lastPos` (never kick on 1 spike), decay strikes on clean samples, skip sample when `ServerTeleported` attribute is set.

### Parkour Moves (Vault, Ledge Grab, Mantle, Wall-Run)

Cast a compact client probe set at `30–60 Hz` along flattened move direction `f` (excluding character; respect `NoParkour` part attribute): Knee (`-1.5Y, 2.5f`), Chest (`+0.5Y, 2.5f`), Head (`+2.5Y, 2.5f`), Ledge-down (`hit + 0.6f + 4Y, -5Y`), Side L/R (`±right * 2`), plus landing `Blockcast`/`GetPartBoundsInBox` clearance.

- **Classification:** Vault (knee hit, chest clear, top `1–3.5 studs`, depth `< 3`, landing ok); Mantle (chest hit, top `3.5–7 studs`, clearance ok); Ledge grab (falling, chest hit, top near head); Wall-run (side hit `|Normal.Y| < 0.2`, angle `< 60 deg`, speed above threshold).
- **Execution:** Set `AutoRotate = false` + `ChangeState(Physics)` (or `PlatformStand`), step a quadratic Bezier over `0.35–0.6 s` in `PreSimulation` with `AssemblyLinearVelocity = Vector3.zero`, restore state and apply exit velocity on completion/interrupt. Wall-run holds near-zero decaying Y velocity (`0.8–1.5 s` max) and jumps off along `normal + up`.
- **Server audit:** Client fires a `RemoteEvent` (client-set attributes do not replicate); server re-runs probes with latency tolerance, grants displacement budget, caps vaults (`1 / 0.3 s`), and limits wall-run chains before ground touch.

### Grabs, Carries and Throws (Moving Players Safely)

Rigidly welding two client-owned characters merges them into one assembly with one network owner—an uncontrolled victim causes flings. Pick: rigid `WeldConstraint`/`RigidConstraint` (`< 2–3 s` throws), `AlignPosition`+`AlignOrientation` (carries), or anchored puppet copy (NPC cinematics).

**Server rigid-weld recipe:**
1. Validate range (`~7 studs`), alive, states, safe zones, immunity (`1–3 s` post-release), and teams.
2. Neutralize victim: `PlatformStand = true`, `AutoRotate = false`, disable victim client input, set victim parts `Massless = true` and `CollisionGroup = "Grabbed"` (registered via `workspace:RegisterCollisionGroup` / `workspace:CollisionGroupSetCollidable`, replacing deprecated `PhysicsService` methods; non-colliding with grabber).
3. Set `gRoot.RootPriority = 10`, `vRoot.RootPriority = 0`; weld `gRoot <-> vRoot`; call `gRoot:SetNetworkOwner(grabber)`.
4. **Single idempotent release** hooked to end, escape (rate-cap mash `~15/s`), death, leave, stun, hazards, safe zones, and hard max duration (`2 s` throw / `8 s` carry): destroy weld, restore `Massless`/group/`RootPriority`/`PlatformStand = false`/`AutoRotate = true`, `vRoot:SetNetworkOwner(victim)`, clear `Grabbed`, tell victim client to re-enable input and apply server-computed throw velocity after leaving `PlatformStand`. Block seat entry while grabbing/grabbed.

## Interactive Parts Zones and Gameplay Weather

### `ProximityPrompt`, `ClickDetector` and `Touched`

- **`ProximityPrompt` (default player-chosen action):** Parents to `BasePart`, `Attachment`, or `Model` (`PrimaryPart`). Defaults: `KeyboardKeyCode = E`, `GamepadKeyCode = ButtonX`, `RequiresLineOfSight = true` (checks from **camera** to parent—put on an `Attachment` at the front handle or disable inside enclosures), `HoldDuration = 0.5–1.5 s` for destructive confirms. Always re-validate server distance (`MaxActivationDistance + 4` margin), alive/state, and per-player/object cooldowns on `Triggered`.
- **`ClickDetector`:** Panel buttons/hover (console needs a centre dot + `ButtonR2` with no prompt). Input precedence: `UIS.InputBegan` > `CAS` > deepest `ClickDetector`. `LocalScript`s inside Workspace parts do not run.
- **`Touched`:** Physics contacts only (never fires on `CFrame` sets), requires `>= 1` unanchored part + `CanTouch = true`. Deduplicate limbs via `Players:GetPlayerFromCharacter(part.Parent)`. **Critical trap:** setting `CanTouch = false` after connecting disconnects `Touched` and destroys `TouchTransmitter`—toggling `CanTouch = true` later will NOT restore the listener; use a `taken` boolean + `Transparency` instead. Never build zone exit state on `TouchEnded` (misses death/teleport/destroy). Tween doors via anchored `Hinge.CFrame` with welded unanchored panels.

### Point-in-Volume Zone Detection

Store zone definitions as data outside Workspace (`ReplicatedStorage.Zones` or startup table) so `StreamingEnabled` never unloads them; scale `> 50` zones with a `128`-stud 2D spatial hash. Test `zone.cframe:PointToObjectSpace(pos)` against half-size/radius.

- **Priority & hysteresis:** Give nested zones distinct `Priority` (shop `20` > town `10` > biome `1`), and expand the active zone by a hysteresis margin (`3–6 studs` walking, larger for vehicles) to eliminate border flicker.
- **Authority & presentation:** Client resolves music/lighting/ambience at `5–10 Hz` (`0.15 s`); server resolves safe/PvP/quest zones at `2–5 Hz` and mirrors via `player:SetAttribute("Zone", id)`. Own `Lighting` in one priority stack, crossfading `1.5–3 s` (cancelling prior tweens), snapping instantly with zero fade on `CharacterAdded`/teleport.

### Gameplay-Affecting Weather

Drive gameplay from server-replicated `Workspace` attributes (`WeatherFrom`, `WeatherState`, `WeatherStart`, `WeatherBlend`; `a = math.clamp((workspace:GetServerTimeNow() - start) / blend, 0, 1)`), never client particles/fog. Share the same shelter volumes for client rain occlusion and server shelter math.

- **Grip:** Multiply raycast car lateral grip (`0.75–0.85` rain, `0.55–0.7` snow/ice; never `< 0.5`), reducing steer lock less than grip. Constraint cars write wheel `CustomPhysicalProperties` once per weather shift. On-foot Humanoids ignore floor friction meaningfully—adjust `WalkSpeed` or custom controller accel/decel.
- **Visibility & hearing:** Scale NPC sight with a `~15`-stud close-range floor; scale server NPC hearing radius (`0.6` storm, `0.3` for `1–2 s` post-thunder). Never rely on fog alone for PvP stealth (exploiters strip fog, and low graphics tiers must keep identical `Atmosphere` density)—control nametags, minimap, and interest management on the server. Lock weather during competitive rounds.

## Input Clashes Shift-Lock Prompts and Stuck Watchdog

### Fixing Default Roblox Input Clashes

- **Shift-Lock vs Sprint:** `StarterPlayer.EnableMouseLockOption` binds Shift to mouse-lock. Either rebind sprint/use auto-sprint, OR disable `EnableMouseLockOption = false` and implement a custom camera lock toggle (`UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter` + camera offset; always release while menus are open).
- **Gamepad `ButtonB` for Menus (never eats dash/dodge):** Maintain an `openPanels: { GuiObject }` stack (not a counter, which drifts; exclude HUD). Only while `#openPanels > 0`, call `ContextActionService:BindActionAtPriority("CloseTopPanel", onClose, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.ButtonB)` and unbind when empty. **Return `Sink` on ALL `UserInputState`s (`Begin` AND `End`)** so releasing `ButtonB` never triggers dash, and gate combat actions while a modal is open.
- **`ProximityPrompt` Gamepad `ButtonX` clash:** Default `ButtonX` fires alongside `ContextActionService` abilities. Remap prompts on the client (`StarterPlayerScripts`) to an unused key (e.g. `ButtonY`/D-pad) across `Workspace:GetDescendants()`, `Workspace.DescendantAdded` (streaming), AND `ProximityPromptService.PromptShown` (catches late server key writes), respecting a `KeepGamepadKey` opt-out attribute. Use `HoldDuration = 0.3–0.5 s` on shop prompts near combat zones.
- **Hidden `PlayerList` kills `Tab`:** Calling `StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, false)` disables the built-in `Tab` toggle—manually bind `Enum.KeyCode.Tab` with `ContextActionService` to toggle `PlayerList` or your custom scoreboard.

### Self-Healing Stuck-Player Watchdog

Client monitors `MoveDirection.Magnitude > 0.5` AND `AssemblyLinearVelocity.Magnitude <= 1` sustained for `3 s`, excluding a shared `IntendedHolds` check (dead, `KnockedOut`, `FrozenUntil > GetServerTimeNow()`, `InCutscene`, seated). When triggered, fire `StuckReport` (client cooldown `20 s`, server rate limit `15 s`).

Server inspects its own authoritative view and repairs in order:
1. `root.Anchored == true` -> unanchor.
2. `WalkSpeed < 1` vs `SpeedSystem.expectedWalkSpeed(char)` (never compare to a constant—preserves legit slows) -> restore.
3. `PlatformStand == true` -> clear.
4. `MoveLocked` attribute older than `15 s` -> clear.
5. No server cause found -> log `"Unknown"` and send `EnableControls` to client.

Batch cause counts in memory and flush every `60 s` to a daily `DataStore:UpdateAsync` key (`os.date("!%Y-%m-%d")`) so you can fix the top root cause rather than leaving the watchdog as a band-aid.

## Input Buffering Cancel Windows and Humanoid Coyote Time

### Three-Tier Responsiveness Budget and First-Frame Rule
- **Latency budget:** first visible/audible reaction within `1–2` frames (`< 35 ms` at 60 fps); action underway `< 100 ms`; outcome may arrive later (e.g., light melee hit at `0.20–0.217 s`).
- **First-frame rule:** **never** yield on `RemoteFunction:InvokeServer` before local presentation (`150 ms` RTT feels like dead controls). Even cooldown-denied inputs must play a tiny denied SFX + grey flash on frame 1.

### Combat Input Buffer Semantics, Priority, and Hit-Stop Freeze
- **Per-action buffer windows:** Jump `0.10–0.15 s`; Light attack `0.15–0.30 s`; Dodge/roll `0.10–0.20 s`; Ability `0.10–0.20 s`; Interact none or `0.10 s`; Menu toggles **none**.
- **Rules:** buffer on **press** (not release—tap release adds `50–150 ms`), consume once, rank **defensive above offensive** (`Dodge = 4 > Ability = 3 > Attack = 2 > Jump = 1`), let the latest press within a class overwrite direction, and **clear the buffer** on state transitions (stun, death, knock-up, menu, cutscene).
- **Hit-stop freeze compensation:** an `89 ms` hit-stop consumes more than half of a `0.15 s` buffer window. Pause buffer ageing during hit-stop by subtracting accumulated freeze time from the buffer clock (`setFrozen(true/false)`):
```lua
--!strict
local frozen, frozenSince, frozenTotal = false, 0, 0
local function bufferClock(): number
	local now = os.clock()
	return now - frozenTotal - (if frozen then now - frozenSince else 0)
end
local function setFrozen(on: boolean)
	if on == frozen then return end
	if on then frozen, frozenSince = true, os.clock()
	else frozen, frozenTotal = false, frozenTotal + (os.clock() - frozenSince) end
end
```
- **Attack cancel windows:** Startup `20–30%` (dodge-cancellable in forgiving combat), Active `10–20%` (uncancellable), Recovery `50–70%` (combo link point; allow dodge cancel after `0.10–0.15 s` lock with `0.05–0.10 s` animation blend).

### Default `Humanoid` Coyote Time and Jump Buffer (`CoyoteJump`)
- **`Humanoid.Jump = true` does nothing in `Freefall`**—force a coyote jump via `Humanoid:ChangeState(Enum.HumanoidStateType.Jumping)`.
- **`UserInputService.JumpRequest` can fire multiple times per press**—track `jumpedSinceGrounded` as a debounce.
- Start the coyote timer (`0.08–0.12 s`) **only** when entering `Freefall` from a non-`Jumping` state while `not jumpedSinceGrounded`, and gate against `Stunned`/`Launched`/`Dashing`/`Health <= 0`.
- Fire buffered jumps on `Landed`/`Running` via `task.defer(forceJump)`. Never let a coyote jump consume a double-jump charge, and give server movement anti-cheat slight Y-height grace since coyote jumps start just below the ledge:
```lua
--!strict
-- StarterCharacterScripts: coyote + jump buffer on default Humanoid
local COYOTE, BUFFER = 0.11, 0.12
local grounded, jumpedSinceGrounded = true, false
local coyoteUntil, bufferUntil = 0, 0
local function forceJump(hum: Humanoid)
	jumpedSinceGrounded, coyoteUntil, bufferUntil = true, 0, 0
	hum:ChangeState(Enum.HumanoidStateType.Jumping)
end
-- On StateChanged(old, new):
--   if new == Landed or new == Running then grounded, jumpedSinceGrounded = true, false; if os.clock() <= bufferUntil then task.defer(forceJump, hum) end
--   elseif new == Freefall then grounded = false; if old ~= Jumping and not jumpedSinceGrounded then coyoteUntil = os.clock() + COYOTE end
-- On JumpRequest:
--   if (grounded or os.clock() <= coyoteUntil) and not jumpedSinceGrounded then forceJump(hum)
--   else bufferUntil = os.clock() + BUFFER end
```

### Forgiveness Boundaries, Touch/Gamepad Details, and Server Grace
- **PvE vs PvP boundary:** corner correction `0.3–0.6` studs, ledge magnetism `0.3–0.5` studs, input-anchored parry (starts on press, not pose). Generous player hitboxes (`+10–20%`) and strict enemy hitboxes (`-10–20%`) belong in **PvE only**—in PvP they act as a hidden range buff; also scale down aim assist vs players in mixed-input PvP and document forgiveness changes in obby/speedrun patch notes.
- **Touch & Gamepad:** fire gameplay touch actions on `InputBegan` / `ContextActionService` `Begin` (reserve release for menu buttons so slide-off cancels), use a `10–15` logical px tap-vs-drag threshold, track multi-touch per `InputObject`, apply `0.15–0.20` radial stick deadzone, use analog trigger hysteresis (`fire >= 0.5`, `release <= 0.3`), and detect input mode via `UserInputService.PreferredInput`.
- **Server cooldown jitter grace:** accept buffered action requests at `85–90%` cooldown elapsed (or `50–100 ms` fixed grace), validate rolling request rate over `~10` casts, never trust client timestamps, and reject quietly without a post-hoc fail animation. Diagnose sluggish feel by filming externally at `>= 60 fps` (`> 3` frames finger-to-pixel = bug) and logging swallowed inputs + buffered delay tails (`> 0.25 s`).
