---
title: Roblox QoL Settings and HUD reference
---

<!-- tldr:start -->
> [!tldr] TL;DR
> - Use one `ReplicatedStorage` `SettingsSchema` for client UI and server sanitization (reject `NaN`, cap `32` keys/patch, `40/min` rate limit); save only overrides on the profile autosave and bucket device-specific keys (`graphics_touch`, `graphics_desktop`, `graphics_console`).
> - Nest `SoundGroup`s under `SoundService.Master`, map volume sliders with `x * x`, duck music via a child `MusicDuck` group with ref-counted holds, and scale all decorative `ParticleEmitter:Emit` counts through one `GraphicsTweaks` helper while exempting `GameplayVFX`.
> - Route all `FieldOfView` changes through one `FovOwner` (`Camera + 1`), scale shake at the sum point, read `UserGameSettings` sensitivity/invert in custom cameras, and gate flashes (3/s rolling cap + vignette replacement), hit-stop (client-only), and damage numbers (All/Mine/Off, 0.15 s merge, cap 12) through one `Comfort` module.
> - Multiply player `UIScale` (`0.8–1.3`) onto responsive scale, keep `HudCritical` exempt from Hide HUD with a touch restore button, ship compact mode as a layout variant (`ViewportSize.Y < 500`), use runtime `ColorRole` palettes + `PreferredTextSize`, and support hover/gamepad/touch tooltips.
> - Prioritize S-effort wins first after building the settings/lock/receipt foundations, then audit across 4 devices with fresh and veteran accounts.
<!-- tldr:end -->

## Settings Schema Server Validation and Persistence

Expose six standard groups: **Audio** (Master `0.8`, Music `0.6`, SFX `0.8`, UI `0.7`, Mute Music), **Graphics** (Auto/Low/Medium/High, VFX density, shadows), **Camera** (FOV `70`, shake `100%`, custom sensitivity multiplier `1.0`), **Comfort** (flashes, damage numbers, hit-stop, reduced motion override), **Interface** (UI scale `1.0`, HUD visibility, compact mode, colour palette, text size, tooltips), and **Controls** (hold/toggle, auto-equip, rebinds, touch layout). Do not duplicate Roblox-owned settings (graphics quality slider, mouse sensitivity, invert Y, shift lock, master volume).

Keep QoL and accessibility in one schema rather than a siloed accessibility tab:
- Start from `GuiService.ReducedMotionEnabled` and `GuiService.PreferredTextSize` live; allow overrides in either direction.
- Make settings openable from the loading screen or first second of play, before the tutorial.
- Never let a toggle remove the only channel for critical info (pair colour with shape, sound with caption, flash with vignette).
- Name options by effect ("Reduce screen flashes", "Larger text"), not diagnosis.
- Ensure the settings menu itself passes gamepad navigation, largest text, and max UI scale.
- Where QoL and accessibility diverge: hide HUD never hides critical warnings; compact mode removes elements, not legibility; player-enabled auto-sprint/auto-equip counts as active play when the player is present; offer generous assists in casual modes or flag them in ranked.

```lua
--!strict
-- ReplicatedStorage/Shared/SettingsSchema
export type Spec = {
	kind: string, -- "number" | "bool" | "choice"
	default: any,
	min: number?, max: number?, step: number?,
	options: { string }?,
}

local Schema: { [string]: Spec } = {
	masterVolume = { kind = "number", default = 0.8, min = 0, max = 1, step = 0.05 },
	fov = { kind = "number", default = 70, min = 60, max = 100, step = 1 },
	flashes = { kind = "bool", default = true },
	graphics = { kind = "choice", default = "auto", options = { "auto", "low", "medium", "high" } },
}

local M = { Schema = Schema }

function M.sanitize(key: string, value: any): any
	local spec = Schema[key]
	if spec == nil then return nil end
	if spec.kind == "number" then
		if typeof(value) ~= "number" or value ~= value then return nil end -- rejects NaN
		local step = spec.step or 1
		local v = math.clamp(value, spec.min :: number, spec.max :: number)
		return math.round(v / step) * step
	elseif spec.kind == "bool" then
		return if typeof(value) == "boolean" then value else nil
	end
	if typeof(value) ~= "string" then return nil end
	return if table.find(spec.options :: { string }, value) then value else nil
end

function M.defaults(): { [string]: any }
	local out = {}
	for key, spec in Schema do out[key] = spec.default end
	return out
end

return M
```

**Server persistence (overrides-only):** Store only keys differing from `Schema.default` (`nil` reverts to default) so future default tuning reaches players who never changed a setting. Ride on the profile autosave—never call `SetAsync` per slider tick (DataStore per-key write throughput is 4 MB/min). Cap patches at `32` keys and rate-limit (`40` patches/min). Use a `RemoteFunction` (`GetSettings`) so the client fetches on boot before revealing HUD, avoiding race conditions and layout jumps.

**Client application:** Apply `ClientSettings.set(key, value)` immediately, fire a `Changed` `BindableEvent`, debounce `SetSettings:FireServer(pending)` by `1 s`, and call `flush()` when the settings menu closes. Offer per-section reset (mark defaults on sliders) plus confirmed reset-all.

**Per-device buckets:** Audio, comfort, and colour palette follow the account; graphics presets and touch layouts follow the device bucket (`graphics_touch`, `graphics_desktop`, `graphics_console` chosen via `UserInputService.PreferredInput`).

## Graphics Presets Audio Mixer and SoundGroups

### Graphics and performance toggles

Scripts **cannot** set `UserGameSettings.SavedQualityLevel` (read-only: `Automatic` or levels 1–10) or the FPS cap, and `StreamingTargetRadius` is place-wide. Scripts **can** control local `Lighting.GlobalShadows`, `BasePart.CastShadow` on tagged decorative parts, `ParticleEmitter.Rate` / `Emit` counts, and local `PostEffect`s (keep `ColorCorrectionEffect` on for readability).

Offer **Auto / Low / Medium / High** (hide per-lever sliders under an Advanced fold):
- **Low**: `vfx = 0.35`, global shadows off, deco shadows off, post effects off, ambient props static, other players' cosmetic trails off.
- **Medium** (and `Automatic`): `vfx = 0.7`, global shadows on, deco shadows off, bloom only, near ambient props, own/party trails.
- **High**: `vfx = 1.0`, all shadows, post effects, animated props, and trails on.
- **Auto mapping**: engine levels `1–3` -> Low, `4–7` or `Automatic` -> Medium, `8–10` -> High (verify `SavedQualityLevel.Value` in Studio).

```lua
--!strict
-- StarterPlayerScripts/GraphicsTweaks (excerpt)
local Lighting = game:GetService("Lighting")
local CollectionService = game:GetService("CollectionService")

local M = { vfxScale = 1 }

function M.emit(emitter: ParticleEmitter, count: number)
	local n = math.floor(count * M.vfxScale + 0.5)
	if n > 0 then emitter:Emit(n) end
end
```

**Gotchas:** Listen to `CollectionService:GetInstanceAddedSignal("DecoShadow")` so streamed-in parts receive the active preset. Tag boss telegraphs and hit indicators `GameplayVFX` and **never** disable them on Low. For low-end phones, sample `RenderStepped` for `30 s` after load; if median frame time is well above `33 ms`, show a one-time toast suggesting Low detail—never switch silently.

### Audio mixer with SoundGroups

Nest `SoundGroup`s under `SoundService.Master`: `Music` (with child `MusicDuck`), `SFX` (`Combat`, `Ambient`), `UI`, and `Voice`. Assign `Sound.SoundGroup` (keeping 3D sounds parented on world parts). Audit leaked sounds in Edit and Play mode:

```lua
for _, s in game:GetDescendants() do
	if s:IsA("Sound") and s.SoundGroup == nil then print(s:GetFullName()) end
end
```

Map linear slider values `0..1` with a squared perceptual curve `BASE[key] * (v * v)` so the lower half is audible. Add a separate `muteMusic` boolean so players can toggle music without losing slider position, and remember track position on unmute. Play a short preview click/SFX when a slider is released.

**Ducking:** Either place a `CompressorSoundEffect` in `Music` with `SideChain = Voice` (~`0.5 s` release to avoid pumping), or tween a child `MusicDuck` group (`0.35` volume over `0.25 s`) using reference-counted holds so overlapping voice lines do not un-duck early and the player's Music slider never fights the duck:

```lua
--!strict
local TweenService = game:GetService("TweenService")
local holders = 0
local function setDuck(duckGroup: SoundGroup, target: number)
	TweenService:Create(duckGroup, TweenInfo.new(0.25), { Volume = target }):Play()
end

local function holdDuck(duckGroup: SoundGroup): () -> ()
	holders += 1
	setDuck(duckGroup, 0.35)
	local released = false
	return function()
		if released then return end
		released = true
		holders -= 1
		if holders == 0 then setDuck(duckGroup, 1) end
	end
end
```

## Camera Settings Comfort Toggles and Flash Limiter

### Camera settings ownership and FovOwner

Roblox owns `UserGameSettings.MouseSensitivity`, `GamepadCameraSensitivity`, `GetCameraYInvertValue()`, and shift lock (`StarterPlayer.EnableMouseLockOption` / `Player.DevEnableMouseLock`). You own `Camera.FieldOfView` (expose `60–100`, default `70`), shake intensity (`0–100%`), optional first-person lock (`Player.CameraMode`), and zoom limits (allow `0.5` min zoom for first-person; explain restricted max zoom in tooltips). If you add a custom camera speed multiplier, label it "in addition to Roblox settings".

Keep **one** `FovOwner` bound after `Enum.RenderPriority.Camera.Value + 1` so sprint kicks and scopes never overwrite the player's base FOV:

```lua
--!strict
-- StarterPlayerScripts/FovOwner
local RunService = game:GetService("RunService")
local ClientSettings = require(script.Parent.ClientSettings)

local kicks: { [string]: number } = {}
local override: number? = nil
local M = {}

function M.setKick(name: string, degrees: number?) kicks[name] = degrees end
function M.setOverride(fov: number?) override = fov end

RunService:BindToRenderStep("FovOwner", Enum.RenderPriority.Camera.Value + 1, function(dt)
	local camera = workspace.CurrentCamera
	local target: number
	if override then
		target = override
	else
		local add = 0
		for _, d in kicks do add += d end
		target = (ClientSettings.get("fov") :: number) + add * (ClientSettings.get("shakeScale") :: number)
	end
	target = math.clamp(target, 1, 120)
	local alpha = 1 - math.exp(-12 * math.min(dt, 0.1))
	camera.FieldOfView += (target - camera.FieldOfView) * alpha
end)
return M
```

Apply shake intensity (`0–100%`) at the single offset sum point, and default it to `0` for new players when `GuiService.ReducedMotionEnabled` is true (still letting them raise it). In custom cameras, multiply mouse delta by `ugs.MouseSensitivity * cameraSpeed` and pitch by `ugs:GetCameraYInvertValue()`, and respect `GamepadCameraSensitivity` on sticks.

### Comfort gate, flash limiter, hit-stop, and damage numbers

Route every effect through one `Comfort` module and listen to `GuiService:GetPropertyChangedSignal("ReducedMotionEnabled")`:
- **Reduced motion**: `"follow" | "on" | "off"`.
- **Screen flashes**: off by default under reduced motion. Even when on, enforce a rolling WCAG 2.3.1 cap of **at most 3 full-screen flashes per 1-second window** (avoid saturated red full-screen flashes). When flashes are off, replace hit feedback with a low-opacity `0.3 s` edge vignette, a directional damage arc, and a local health-bar shake.
- **Hit-stop**: client-only animation-track slowdown (`hitStopScale()` returns `1` normal, `0.4` under reduced motion, `0` when off). Never pause server simulation; keep hit sound and sparks at `0`.
- **Damage numbers**: `"all" | "mine" | "off"` (default `"mine"` in busy multiplayer). Merge hits on the same target within `0.15 s`, cap visible numbers at `~12` (drop oldest), highlight crits by size/colour instead of flashing, abbreviate (`12.4K`), and pool `BillboardGui`s.

```lua
--!strict
local recent: { number } = {}
local function tryFlash(): boolean
	local now = os.clock()
	for i = #recent, 1, -1 do
		if now - recent[i] > 1 then table.remove(recent, i) end
	end
	if #recent >= 3 then return false end
	table.insert(recent, now)
	return true
end
```

## UI Scale Hide HUD Compact Mode Palettes and Tooltips

### UI scale, Hide HUD, and compact mode

- **UI scale (`0.8–1.3`, default `1.0`)**: Place one `UIScale` per `ScreenGui` root tagged `PlayerUIScale` **inside the template** (so `ResetOnSpawn` keeps the tag). Multiply `baseScale() * userScale` (`math.clamp(viewportY / 900, 0.6, 1.4) * user`) rather than nesting `UIScale`s. Anchor corner widgets at their hugging corner (`AnchorPoint (1, 1)` for bottom-right) so growth goes inward, preview live while dragging, and re-check safe areas.
- **Hide HUD**: Toggle `Enabled` on `ScreenGui`s tagged `HudLayer` (optionally hiding `Enum.CoreGuiType.PlayerList`). Exempt `HudCritical` (low-health warnings, attack telegraphs, modals). Keep a faded touch "Show HUD" button in a corner, bind a gamepad button, and keep Settings reachable.
- **Compact mode**: Implement as a layout variant via a root `Compact` attribute, **not** by shrinking scale—collapse 6–8 side buttons into 3–4 + a "More" drawer, merge currency into one row, shorten quest text, and shrink/toggle the minimap. Auto-suggest compact on first launch when `ViewportSize.Y < 500` with a one-time notice.
- **Imported button kits**: kit buttons sized for 1080 p draw at about a third on a phone (a 100 px button is 35 px, 20 px labels are 7 px). In compact mode swap labelled buttons for their icon-only versions, keep tap targets at 48 px or more, and give every button the game can switch off (buy, rebirth, claim) a disabled look. Import rules: "Figma-to-studio reference", section "Kit sheets, names and states".

### Colour-blind palettes, PreferredTextSize, and 3-device tooltips

Name UI and world-space colours (`Highlight.OutlineColor`, damage numbers, minimap dots) by semantic role (`team.ally`, `team.enemy`, `state.ok`, `state.danger`) via a `ColorRole` attribute and resolve through a runtime `Palette` module (`default`, `deutan` blue/orange, `tritan` teal/red, with magenta `Color3.new(1, 0, 1)` fallback for missing tokens). Always pair colour with shape, icon, or text.

Read `GuiService.PreferredTextSize` live (`Medium = 1.0`, `Large = 1.15`, `Larger = 1.3`, `Largest = 1.5`) as the `"follow"` default, with `"small" (0.9) | "normal" (1.0) | "large" (1.25)` overrides. Apply to fixed `TextSize` or `UITextSizeConstraint.MaxTextSize` and ensure containers use `AutomaticSize` or wrapping.

Build one high-`DisplayOrder` tooltip clamped inside the viewport, toggleable in Settings, with three triggers:

```lua
--!strict
local function attachTooltip(button: GuiObject, text: string, show: (GuiObject, string) -> (), hide: () -> ())
	local hoverToken = 0
	button.MouseEnter:Connect(function()
		hoverToken += 1
		local mine = hoverToken
		task.delay(0.4, function() if mine == hoverToken then show(button, text) end end)
	end)
	button.MouseLeave:Connect(function() hoverToken += 1; hide() end)
	button.SelectionGained:Connect(function() show(button, text) end)
	button.SelectionLost:Connect(hide)
	button.TouchLongPress:Connect(function(_, state)
		if state == Enum.UserInputState.Begin then show(button, text) end
	end)
end
```

## QoL Prioritization and Multi-Device Audit Checklist

### Effort-ranked QoL wins (S < 0.5 day, M = 1–3 days, L = 1+ week)

Build the three data foundations early (**#13** settings schema, **#15** server item locks, **#16** purchase receipt states), then ship small wins immediately and announce batches in patch notes / "What's new":
- **Small (S) — do first:** (1) Music slider + mute toggle with all sounds in `SoundGroup`s; (2) Every menu selects on open + B closes; (3) Plain actionable error messages on rejected actions; (4) Camera shake 0–100% slider; (5) Flash toggle + 3/s limiter; (6) Loading screen ready signal + timeout + skip; (7) Max 1 arrival modal in first minute; (8) Hold/Toggle sprint & aim cleared on death; (9) Same-server Rejoin button; (10) Cooldown sweep + seconds on buttons; (11) Stable sort tiebreak + preserved scroll; (12) Coyote time + jump buffer.
- **Medium (M):** (13) Settings schema + overrides-only save; (14) Graphics presets + VFX density scale; (15) Server-enforced item locks; (16) Purchase processing/receipt/delayed states + history; (17) Skippable tutorial with server grants; (18) UI scale + Hide HUD + compact mode; (19) Notification queue with channels/caps/merge; (20) Respawn-now + death recap + spawn protection; (21) Bulk sell preview + non-dupable undo; (22) Server-reported autosave indicator + failure freeze.
- **Large (L):** (23) Full IAS rebinding + presets + glyphs; (24) Touch button layout editor; (25) Friends panel, party teleports, and server list.

Adjust priority by audience (phones -> graphics/compact/touch editor; console -> controller nav/text size) and genre (combat -> cooldowns/buffering/aim assist/spawn protection; simulators -> locks/bulk sell/AFK/notification caps; social -> friends/parties/block).

### Multi-device QoL audit protocol

Run before launch or major updates on **4 devices** (small phone, tablet, PC, console/gamepad) using both a **fresh account** and a **veteran save**, plus a **second account** for social checks. Record sessions, stopwatch arrival timings, mark each line Pass/Fail/N/A, and re-run failed lines after fixes.

**11 audit areas:** (1) Arrival (< 60 s, timeout, skip, max 1 modal, settings reachable, first goals); (2) Onboarding (skippable with grants, live glyphs, replayable tips); (3) Settings (all 6 groups, persistence, device buckets, per-section reset, gamepad + max scale + largest text); (4) Controls (rebinds, touch editor, menu selection/B close, hold/toggle reset, auto-equip/quick slots); (5) Moment-to-moment feel (cooldowns, buffering, coyote, input-scaled aim assist, accurate incoming hurtboxes); (6) Death & idle (genre respawn, recap, spawn protection ending on attack, idle warning, private server exemption); (7) Inventory & economy (stable sort/plain search/scroll kept, server locks, bulk sell undo anti-dupe, no double Robux confirm); (8) Purchases (processing/granted/delayed, history + IDs, mid-purchase crash recovery); (9) Feedback (server autosave + freeze on fail, ping/load, plain errors, capped notifications); (10) Social (join friend, party teleport together, rejoin/hop without data lock, mutual server blocks); (11) Real-world perf (full server on low-end phone, capped damage numbers, 250 ms+ throttled play).

**Fix order:** Progress/money loss (7–9) -> Arrival (1) -> Primary-platform controls (4) -> Everything else.
