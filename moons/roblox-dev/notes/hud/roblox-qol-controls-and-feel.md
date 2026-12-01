---
title: Roblox QoL Controls and Feel reference
---

<!-- tldr:start -->
> [!tldr] TL;DR
> - Use the Input Action System (`InputContext` per mode, stable `InputAction` save keys, `InputBinding` per family): disable Gameplay during capture, reject reserved keys (`Escape`/`ButtonStart`/`F9`), offer same-context conflict swaps, save diffs only, apply before enabling, and render live glyphs.
> - Build custom mobile `GuiButton`s bound via `InputBinding.UIButton`, drag inside a safe-area container, save `{ x, y, size }` scale per device bucket, run overlap checks on load, and include opacity (`0.3–1`) and left-handed mirror (`1 - x`).
> - Fix controller UX (`SelectedObject` on open, B closes, `SelectionGroup = true`, `PreferredInput` live glyphs, `0.15–0.2` deadzone, token-guarded haptics stopped on menu/death) and wrap sustained inputs in `holdOrToggle` with force-off paths plus server-validated auto-sprint, deferred `AutoEquip`, and type-bound quick slots.
> - Drive cooldowns from `workspace:GetServerTimeNow()` (`0.1 s` grace, client-predicted), buffer inputs (`0.15 s`, 1 slot), add `0.12 s` coyote time, scale aim assist by live `PreferredInput` with line-of-sight raycasts, and keep outgoing hit checks generous (`BASE_REACH + TOLERANCE`) while incoming hurtboxes stay accurate.
> - Control respawns on the server (`CharacterAutoLoads = false`, `LoadCharacterAsync`, death token, dead check), end spawn protection on attack/leaving spawn, and enforce AFK kicks/rewards from a server `Activity` model (warn at `12 min`, kick at `15 min`, exempt private/reserved servers, cap offline earnings).
<!-- tldr:end -->

## Rebinding Controls with the Input Action System

Organize controls in Studio so bindings are runtime data:
- One `InputContext` per mode (`Gameplay`, `Vehicle`, `Menu`) with `Priority` and `Sink` configured.
- One `InputAction` per mechanic with a **never-renamed** save key (`Sprint`, `Dash`, `UseQuickSlot1`).
- One `InputBinding` per device family (`KBM`, `Gamepad`, `Touch`; secondary key `KBM2`).

**Capture flow:** Disable the `Gameplay` `InputContext` (`Enabled = false`) so the pressed key does not fire the action, listen to `UserInputService.InputBegan` with a timeout, cancel on `Escape` or `ButtonB`, reject `RESERVED` keys (`Escape`, `ButtonStart`, `F9`), validate device family (`Keyboard` vs `Gamepad*`), apply to `InputBinding.KeyCode`, and re-enable `Gameplay`. (If supporting mouse buttons, store `UserInputType` since `KeyCode` is `Unknown`.)

**Conflict handling (swap, never silently duplicate or hard-block):** Scan other `InputAction`s in the **same** `InputContext` for a matching family binding with the same `KeyCode` (different contexts like Vehicle vs Gameplay do not conflict). Prompt `"Q is used by Dash. Swap?"` and swap `KeyCode`s.

```lua
--!strict
local function findConflict(context: InputContext, family: string, key: Enum.KeyCode, except: InputAction): InputBinding?
	for _, action in context:GetChildren() do
		if action:IsA("InputAction") and action ~= except then
			for _, b in action:GetChildren() do
				if b:IsA("InputBinding") and b.Name:sub(1, #family) == family and b.KeyCode == key then
					return b
				end
			end
		end
	end
	return nil
end
```

**Persistence & glyphs:** Save diffs only as `{ [actionName .. "/" .. bindingName] = keyCode.Name }` under `settings.input`. On the server, validate action names against an allow list, verify `Enum.KeyCode[name]` exists, and reject reserved keys. Apply saved binds **before** enabling `Gameplay` on spawn. Render every tutorial, tooltip, and hotbar prompt from the live binding via `UserInputService:GetStringForKeyCode` and `GetImageForKeyCode`. Offer per-family reset, presets (`Default`, `Left-handed`, `One-handed`), and show the default key in grey next to changed binds.

## Mobile Button Layout Editor and Touch Ergonomics

Build your own `GuiButton`s in a `TouchControls` `ScreenGui` with stable action names (`Attack`, `Dash`, `Skill1`) instead of relying on `ContextActionService`'s auto-generated buttons. Bind them via `InputBinding.UIButton` (IAS) or shared `InputBegan`/`InputEnded` handlers so moving/resizing frames never breaks bindings. Gate the editor behind `UserInputService.TouchEnabled` (keep mouse support inside `makeDraggable` for Studio testing).

**Edit mode flow:** Disable gameplay `InputContext`, show a grid overlay + translucent HUD preview, pin `Save` / `Cancel` / `Reset to default` at top centre, expose a drag handle and size slider per selected button, and prevent overlap with other buttons or the joystick zone.

```lua
--!strict
local UserInputService = game:GetService("UserInputService")

local function makeDraggable(button: GuiObject, container: GuiObject, onMoved: (GuiObject) -> ()): () -> ()
	local dragging: InputObject? = nil
	local startPos, startAbs = Vector2.zero, Vector2.zero
	local c1 = button.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
			dragging = input
			startPos = Vector2.new(input.Position.X, input.Position.Y)
			startAbs = button.AbsolutePosition - container.AbsolutePosition
		end
	end)
	local c2 = UserInputService.InputChanged:Connect(function(input)
		if dragging == nil then return end
		if input ~= dragging and input.UserInputType ~= Enum.UserInputType.MouseMovement then return end
		local delta = Vector2.new(input.Position.X, input.Position.Y) - startPos
		local size, half = container.AbsoluteSize, button.AbsoluteSize / 2
		local centre = startAbs + half + delta
		centre = Vector2.new(math.clamp(centre.X, half.X, size.X - half.X), math.clamp(centre.Y, half.Y, size.Y - half.Y))
		button.AnchorPoint = Vector2.new(0.5, 0.5)
		button.Position = UDim2.fromScale(centre.X / size.X, centre.Y / size.Y)
	end)
	local c3 = UserInputService.InputEnded:Connect(function(input)
		if input == dragging or input.UserInputType == Enum.UserInputType.MouseButton1 then
			if dragging then onMoved(button) end
			dragging = nil
		end
	end)
	return function() c1:Disconnect(); c2:Disconnect(); c3:Disconnect() end
end
```

**Storage & ergonomics:**
- Clamp inside a safe-area container (`ScreenInsets` / `TopbarInset` aware) and save `{ x, y, size }` as **scale** (`0..1`) and size multiplier (`0.75–1.5`) per device bucket (`touchLayout`). Validate known button names, finite clamped numbers, and entry count on the server.
- Enforce a minimum touch target of `44–48` logical pixels, leave Roblox's Jump button unobstructed, add an opacity slider (`0.3–1.0`), and provide a left-handed mirror (`x = 1 - x`).
- After loading on a different aspect ratio (e.g. `19.5:9` phone -> `4:3` tablet), run the overlap check and nudge/reset overlapping buttons with a one-time notice. Set `Active` and trigger actions only for touches that **began** on the button so camera drags do not misfire.

## Controller Support QoL and Sustained Input Options

### Controller QoL

1. **Menu focus & containment:** Set `GuiService.SelectedObject` to the primary button whenever a menu opens, bind `ButtonB` to close the top panel, and set `SelectionGroup = true` on menu frames (never deprecated `AddSelectionParent`). Ensure every HUD action has a bumper/D-pad shortcut or radial menu.
2. **Sofa readability & console traps:** Scale minimum text up on large TV viewports (`GuiService.ViewportDisplaySize == Enum.ViewportDisplaySize.Large`, replacing deprecated `IsTenFootInterface`), respect TV overscan safe zones, keep `TextBox`es focusable for on-screen keyboards (never require chat typing), and treat `StarterGui.VirtualCursorMode` as a fallback only.
3. **Live device glyphs:** Listen to `UserInputService:GetPropertyChangedSignal("PreferredInput")` and render gamepad icons with `UserInputService:GetImageForKeyCode(keyCode)` so PlayStation and Xbox players automatically get native glyphs.
4. **Haptics:** Expose **Vibration: Off / Low (`0.4`) / High (`1.0`)**. Prefer `HapticEffect` for authored waveforms or wrap `HapticService:SetMotor` with a per-motor token so overlapping `task.delay` stops do not cut newer pulses short. Always zero motors on menu open, death, or focus loss.
5. **Stick feel:** Apply a `0.15–0.2` radial deadzone and mild response curve (`InputBinding.Deadzone` / `ResponseCurve` in IAS) and respect `UserGameSettings.GamepadCameraSensitivity`.

### Hold vs toggle, auto-sprint, auto-equip, and quick slots

Wrap every sustained `InputAction` (sprint, aim, block, crouch, charge) in one helper returning a **force-off** callback invoked on death, stun, menu open, and `UserInputService.WindowFocusReleased`:

```lua
--!strict
local function holdOrToggle(action: InputAction, getMode: () -> string, onActive: (boolean) -> ())
	local active = false
	local function set(v: boolean)
		if v == active then return end
		active = v
		onActive(v)
	end
	action.Pressed:Connect(function()
		if getMode() == "toggle" then set(not active) else set(true) end
	end)
	action.Released:Connect(function()
		if getMode() == "hold" then set(false) end
	end)
	return function() set(false) end
end
```

- **Auto-sprint:** Offer `Off / Hold-Toggle / Always` (default `Always` on touch). On the server, rate-limit (`0.1 s`) sprint toggles and compute `humanoid.WalkSpeed` from server state (`Health > 0`, not `Stunned`, `Stamina > 0`); client may predict locally with server authority winning.
- **Auto-equip:** Track `lastEquipped[player]` by `ItemId` attribute on `character.ChildAdded`. On `CharacterAdded`, if `AutoEquip` is true (and not in a safe zone or cutscene), `task.defer` to wait for `Backpack` population and call `humanoid:EquipTool(tool)`.
- **Quick-use slots:** Bind slots by **item type** (not instance) so stack refills preserve bindings. Validate ownership, usability, and cooldown on the server; show radial cooldown sweep; keep empty slots visible and greyed at `"0"` for muscle memory; map D-pad on gamepad; save slot assignments as settings.

## Cooldowns Input Buffering Coyote Time and Aim Assist

### Server-authoritative cooldowns, buffering, and coyote time

Show a radial sweep + seconds remaining (`< 10 s`, one decimal `< 3 s`) on every ability button, play a comfort-respecting ready cue, shake/click on unavailable press, and separate global cooldowns from ability cooldowns.

Use `workspace:GetServerTimeNow()` with a small `LATENCY_GRACE = 0.1 s` on the server and replicate `CD_<Ability>` timestamps as player attributes. The client predicts the sweep immediately and reconciles to the attribute (rolling back on rejection):

```lua
--!strict
-- Server ability cooldown gate
local COOLDOWNS: { [string]: number } = { Dash = 4, Fireball = 8 }
local readyAt: { [Player]: { [string]: number } } = {}
local LATENCY_GRACE = 0.1

local function tryUse(player: Player, ability: string): (boolean, number?)
	local cd = COOLDOWNS[ability]
	if cd == nil then return false, nil end
	local now = workspace:GetServerTimeNow()
	local t = readyAt[player] or {}
	readyAt[player] = t
	if now + LATENCY_GRACE < (t[ability] or 0) then return false, t[ability] end
	t[ability] = now + cd
	player:SetAttribute("CD_" .. ability, t[ability])
	return true, t[ability]
end
```

- **Input buffer:** Keep **one** slot (newest wins) with `BUFFER_WINDOW = 0.15 s` (`0.1–0.2 s`). Execute on recovery/landing; clear on death, menu open, and stun; never buffer expensive/destructive actions; buffered actions still pass server validation.
- **Coyote time (`0.12 s`):** Track `leftGroundAt` when `Humanoid.StateChanged` enters `Freefall` without jumping; on `UserInputService.JumpRequest`, if within `0.12 s` and `not jumpedSinceGround`, call `humanoid:ChangeState(Enum.HumanoidStateType.Jumping)`. Rebind on `CharacterAdded` and tolerate this small window in movement anti-cheat.
- **Kind numbers:** Display integer damage, never stall progress bars at `99%`, show resulting cooldowns (`"8 s -> 6.4 s"`), and use pseudo-random variance for low-chance crits (disclosing odds where required).

### Input-scaled aim assist and generous hitboxes

Start with the weakest forms (**generous hit volume -> friction -> magnetism -> bullet bend -> lock-on**) and scale by live `UserInputService.PreferredInput`:
- **Keyboard & mouse:** Friction/magnetism/bend all **Off**.
- **Gamepad:** Medium friction, Low magnetism, Off/tiny bend.
- **Touch:** Medium friction, Medium magnetism, small bend cone (a few degrees).

Expose **Aim assist: Off / Low / Standard** and disclose it. On the client, throttle target search (`~20 Hz`) over `CollectionService:GetTagged("Targetable")` (excluding teammates) within `MAX_RANGE = 150`, `CONE_DEG = 6`, scoring `angle + dist * 0.02`, with a **mandatory line-of-sight `workspace:Raycast`** so assist never locks through walls. Apply friction (`1 - 0.4 * strength`) after Roblox sensitivity.

On the server, validate hits with explicit bounded tolerances (`(a.Position - t.Position).Magnitude <= BASE_REACH + TOLERANCE`, e.g. `7 + 2.5` studs for melee + latency). Follow the **asymmetry rule**: keep outgoing hit checks generous, especially in PvE, but keep incoming player hurtboxes accurate to visuals.

## Quick Respawn Spawn Protection and AFK Rules

### Quick respawn and abuse-proof spawn protection

Match respawn delay to genre: **Obby/Simulator** `0–1 s`, **Casual combat** `2–4 s`, **Team shooter** `4–8 s` (or waves), **Round/permadeath** spectate until round end. Disable `Players.CharacterAutoLoads = false` and spawn via `pcall(player.LoadCharacterAsync, player)`:
- Track a per-death `diedAt[player]` token so a manual `"Respawn now"` button (unlocked after `MIN_DELAY = 1 s`) and the auto-timer (`RESPAWN_DELAY = 3 s`) can never double-spawn.
- On `RequestRespawn`, verify on the server that the player's `Humanoid.Health <= 0` so the remote cannot be abused to teleport-reset mid-fight.
- While dead, show a death recap (killer, damage taken, killer HP), countdown + touch/gamepad `"Respawn now"`, and optional spawn choice—never a frustrating ad or shop popup.
- Set `ResetOnSpawn = false` on persistent HUD `ScreenGui`s; clear status effects, toggles, and camera shake on death.

**Spawn protection:** `SpawnLocation.Duration` grants a `ForceField` that `Humanoid:TakeDamage` respects, but custom damage code setting `Health` directly ignores it. Check both `ForceField` and a server `SpawnProtectedUntil` (`GetServerTimeNow() + 3`) attribute, show a visible shimmer/timer, and **end protection immediately** on the first attack or leaving spawn:

```lua
--!strict
local function canDamage(target: Model): boolean
	if target:FindFirstChildOfClass("ForceField") then return false end
	local untilT = target:GetAttribute("SpawnProtectedUntil") :: number?
	return untilT == nil or workspace:GetServerTimeNow() >= untilT
end

local function onAttack(attackerCharacter: Model)
	attackerCharacter:SetAttribute("SpawnProtectedUntil", nil)
	local ff = attackerCharacter:FindFirstChildOfClass("ForceField")
	if ff then ff:Destroy() end
end
```

### Server-side AFK detection and reward rules

`Player.Idled` fires **client-side** after ~`2 min` of no input, and Roblox disconnects idle players at ~`20 min` (verify in live servers, not Studio). Never rely on `Idled` or a client heartbeat for rewards, and **never fake input** to bypass Roblox's idle disconnect.

Maintain a server `Activity` module: update `lastActive[player] = os.clock()` from accepted gameplay remotes, rate-limited menu interaction (extending kick timer only, never granting rewards), and a `2 s` `Heartbeat` checking `> 4` studs of `HumanoidRootPart` movement (combine signals so conveyors/auto-walk don't fool it).
- **Idle kicks:** Warn with a sticky critical toast + sound at `12 min`, then `player:Kick("Disconnected for inactivity. Rejoin any time!")` at `15 min`. **Exempt private and reserved servers** by default unless the owner opts in.
- **AFK & offline rewards:** Keep AFK income strictly lower than active play, cap per session/day, label caps clearly, require some activity per playtime-gift interval, and compute offline earnings server-side from saved `os.time()`: `math.min(math.max(0, os.time() - lastSeen), CAP) * rate`, showing a "While you were away" summary.
