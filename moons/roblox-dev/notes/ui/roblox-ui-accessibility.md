---
title: Roblox UI Accessibility reference
---

<!-- tldr:start -->
Production Roblox accessibility reference: live `GuiService` preferences (`PreferredTextSize`, `PreferredTransparency`, `ReducedMotionEnabled`), WCAG AA contrast math, fit-clamped device/player `UIScale` and automated `TextAudit`, colour-blind safe semantic palettes with Machado 2009 + Oklab `PaletteAudit`, subtitles and directional sound captions with `HapticEffect` waveforms, camera comfort and rolling `FlashGate` photosensitivity caps, server-validated difficulty assists and cognitive-load budgets, and input remapping, one-handed presets, movable touch controls, and tokenised cross-device onboarding prompts.
<!-- tldr:end -->

## GuiService Preferences Text Scale and Readability Audits

### Live `GuiService` Preferences

Subscribe via `GetPropertyChangedSignal`—players toggle preferences mid-session and defaults must pass without opening Settings:

- **`GuiService.PreferredTextSize`** (`Enum.PreferredTextSize`: `Medium` default, `Large`, `Larger`, `Largest`): scales fixed `TextSize`, clamped by `UITextSizeConstraint` (`MinTextSize`/`MaxTextSize`). **`TextScaled = true` ignores this preference** (caps at size `100`). `AutomaticSize` grows bounds; `TextWrapped = true` wraps more lines; `TextService:GetTextBoundsAsync` returns enlarged bounds; `TextService:GetTextSizeOffsetAsync()` returns additive offset (call in `pcall`).
- **`GuiService.PreferredTransparency`** (`0..1`, `1` = default, `0` = opaque): multiply authored plate transparency by `PreferredTransparency` across translucent frames tagged via `CollectionService`.
- **`GuiService.ReducedMotionEnabled`** (bool): replace slides, pops, springs, hover lifts, idle loops, camera shake, FOV punches, parallax, and typewriters with instant snaps or `<= 0.15 s` `CanvasGroup.GroupTransparency` fades. Never treat reduced motion as "shorter tweens".

### Contrast, Typography, and Rendered Size Floors

| Target | Minimum | Notes |
| --- | --- | --- |
| Body text contrast (WCAG AA) | `>= 4.5:1` | Compute luminance `0.2126R + 0.7152G + 0.0722B` in linear sRGB; `(max+0.05)/(min+0.05)`. |
| Large text (`~24 px` / `19 px` bold) & icons | `>= 3:1` | No pastel on white or grey on grey. |
| Phone (`Small`) drawn text | Body `14 px`, Small `12 px`, Title `>= 20 px` | Roblox docs `MinTextSize = 9` is a technical floor, not a reading target. |
| Tablet (`Medium`) / Desktop | Body `15 / 14 px`, Small `12 / 11 px` | `LineHeight` `1.15–1.3` for >2 lines; `40–60` chars/line phone, `<= 75` desktop. |
| TV (`ViewportDisplaySize.Large` + `Gamepad`) | Body `24 px`, Small `18 px`, Title `>= 32 px` | `GuiService:IsTenFootInterface()` is deprecated; check `ViewportDisplaySize == Large`. |
| World-space / damage numbers | Billboard `>= 14 px` clamp; damage `>= 20 px` phone | Mirror essential `SurfaceGui` text to HUD when standing close. |
| Tap targets & spacing | `>= 44 px` drawn (`48 px` HUD), `>= 8 px` gap | Never rely on hover-only tooltips; no timed clicks or rapid taps. |

Use `UIStroke` at `8–12%` of rendered text size (`<= 2 px` below `16 px`, `<= 7%` on heavy rounded fonts so glyph counters stay open). Prefer `TextLabel.OpenTypeFeatures = "tnum"` (check `OpenTypeFeaturesError`) for ticking numbers. Avoid long ALL-CAPS, long italics, or thin hairlines. Allow `20–35%` expansion for German/French/Portuguese via `AutomaticSize = Y` + `TextWrapped = true` inside `ScrollingFrame` (`AutomaticCanvasSize = Y`); use `TextTruncate = AtEnd` only as last resort (never on prices or counts).

### Fit-Clamped Scale and Automated `TextAudit`

Three scales multiply: `PreferredTextSize` × device `UIScale` × player scale (`0.8..1.3` or `1.4`). Place `UIScale` at top of `ScreenGui` and clamp against panel fit so close buttons never push off-screen. Test `8` combos per screen (`Medium`/`Largest` × min/max UI scale × longest language):

```lua
--!strict
-- UiScaleController core: final = min(deviceBase * playerPref, fit)
local REF_PANEL = Vector2.new(720, 520)
local MARGIN = 0.92

local function deviceBase(viewport: Vector2): number
	local size = GuiService.ViewportDisplaySize
	local onTv = UserInputService.PreferredInput == Enum.PreferredInput.Gamepad
		and size == Enum.DisplaySize.Large
	if size == Enum.DisplaySize.Small then return 0.85
	elseif onTv then return 1.5 end
	return math.clamp(viewport.Y / 900, 0.9, 1.25)
end

local function computeScale(playerPref: number): number
	local cam = workspace.CurrentCamera
	if not cam then return 1 end
	local vp, inset = cam.ViewportSize, GuiService:GetGuiInset()
	local usable = Vector2.new(vp.X, vp.Y - inset.Y)
	local fit = math.min(usable.X * MARGIN / REF_PANEL.X, usable.Y * MARGIN / REF_PANEL.Y)
	return math.min(deviceBase(vp) * playerPref, fit)
end

-- TextAudit check core (run across visible TextLabel/TextButton/TextBox)
local function auditText(obj: TextLabel | TextButton | TextBox, issues: { string })
	if obj.Text == "" then return end
	local path = obj:GetFullName()
	if obj.TextScaled then table.insert(issues, path .. ": TextScaled ignores PreferredTextSize") end
	if not obj.TextFits then table.insert(issues, path .. ": Clipped") end
	local lines = math.max(1, select(2, obj.ContentText:gsub("\n", "\n")) + 1)
	local approxPx = obj.TextBounds.Y / lines
	if not obj.TextScaled and approxPx > 0 and approxPx < 12 then
		table.insert(issues, `{path}: Small (~{math.floor(approxPx)} px)`)
	end
	local c = obj:FindFirstChildOfClass("UITextSizeConstraint")
	if c and c.MaxTextSize < 18 and lines > 1 then
		table.insert(issues, `{path}: TightMax ({c.MaxTextSize}) on body`)
	end
end
```

## Colour-Blind Safe Palettes and Oklab Auditing

### CVD Failure Modes and Redundant Channels

Over `5%` of players experience colour vision deficiency (`~8%` of men, `~0.5%` of women for red-green): **Deuteranopia** (M-cone: red/green/orange/brown/olive), **Protanopia** (L-cone: red-green plus darkened reds), **Tritanopia** (S-cone: blue/green, yellow/pink-violet), and **Achromatopsia** (lightness only). Small targets (`6 px` pips, `1 px` strokes, thin `Highlight` outlines), wide screen separation, pastels, and brief `0.2 s` flashes amplify confusion.

- **Avoid these pairs without redundant cues:** red/green, red/brown, green/brown, green/orange, blue/purple, blue/green, yellow/light pink, or any two pastels.
- **Pair every hue with a non-colour channel:** lightness separation, distinct shape/silhouette, icon/glyph, label text, hatch/chevron pattern, screen position, or size. Keep rarity tiers separated (`Delta E >= 45` or Oklab thresholds below) plus text/pip count.
- **Best binary opposition:** **Blue vs Orange** (or Blue vs Yellow) **with deliberate lightness separation** plus emblems. Pure `(60,170,255)` vs `(255,120,40)` passes protan/deutan/tritan (`0.275–0.328`) but has `|dL| = 0.006` (identical grey in achromatopsia)—lift lightness on one side before shipping.

### Why `ColorCorrectionEffect` Fails and Semantic Token Modes

`ColorCorrectionEffect` exposes only `Brightness`, `Contrast`, `Saturation`, and multiplicative `TintColor`—it **cannot** perform matrix daltonisation or rotate red into blue-yellow. Use `Saturation = -1` only as a Studio 3D greyscale check (it does **not** affect 2D `ScreenGui`; desaturate UI screenshots externally).

Ship semantic `Theme` modes that swap **colour only** (keeping lightness ordering, shapes, icons, and hue-family meanings stable):

| Mode | Ally / Safe | Enemy / Danger | Heal / Damage |
| --- | --- | --- | --- |
| `Default` | `(60,170,255)` / `(70,210,110)` | `(255,120,40)` / `(230,50,50)` | `(110,235,140)` / `(255,70,70)` |
| `RedGreenSafe` | `(40,140,255)` / `(40,120,255)` | `(255,170,0)` / `(255,150,0)` | `(120,200,255)` / `(255,190,40)` |
| `BlueYellowSafe` | `(0,170,170)` / `(0,170,170)` | `(230,40,90)` / `(230,40,90)` | `(90,220,220)` / `(240,70,110)` |
| `HighContrast` | `(255,255,255)` | `(255,220,0)` | `(255,255,255)` / `(255,220,0)` |

For 3D world signals: verify colours inside every `Lighting.Ambient` / `Atmosphere` zone (Neon and high `LightEmission` wash to white); pair `Highlight` `FillColor` + thick `OutlineColor` + icon; give ground telegraphs high-lightness rims, hatched/chevron textures, and radial fill; prefix damage numbers with `+`/`-` and distinct motion; pair `Team.TeamColor` with nameplate icons and minimap shapes.

### Oklab Distance Thresholds and `PaletteAudit`

Euclidean Oklab distance thresholds (JND `~0.02`): large adjacent patches `>= 0.08`, small/separated pips & outlines `>= 0.15`, critical gameplay reads (ally/enemy, safe/hazard) `>= 0.20` plus non-colour channel, and lightness-only `|dL| >= 0.15` for greyscale safety.

```lua
--!strict
-- Machado et al. (2009) severity 1.0 in linear RGB + Oklab (Ottosson 2020)
type Mat3 = { number }
type Lab = { L: number, a: number, b: number }

local SIMS: { [string]: Mat3 } = {
	protan = { 0.152286, 1.052583, -0.204868, 0.114503, 0.786281, 0.099216, -0.003882, -0.048116, 1.051998 },
	deutan = { 0.367322, 0.860646, -0.227968, 0.280085, 0.672501, 0.047413, -0.011820, 0.042940, 0.968881 },
	tritan = { 1.255528, -0.076749, -0.178779, -0.078411, 0.930809, 0.147602, 0.004733, 0.691367, 0.303900 },
}

local function toLinear(c: number): number
	return if c <= 0.04045 then c / 12.92 else ((c + 0.055) / 1.055) ^ 2.4
end
local function cbrt(x: number): number
	return if x < 0 then -((-x) ^ (1 / 3)) else x ^ (1 / 3)
end

local function viewOklab(color: Color3, sim: Mat3?): Lab
	local r, g, b = toLinear(color.R), toLinear(color.G), toLinear(color.B)
	if sim then
		r, g, b = math.clamp(sim[1]*r + sim[2]*g + sim[3]*b, 0, 1),
			math.clamp(sim[4]*r + sim[5]*g + sim[6]*b, 0, 1),
			math.clamp(sim[7]*r + sim[8]*g + sim[9]*b, 0, 1)
	end
	local l_ = cbrt(0.4122214708*r + 0.5363325363*g + 0.0514459929*b)
	local m_ = cbrt(0.2119034982*r + 0.6806995451*g + 0.1073969566*b)
	local s_ = cbrt(0.0883024619*r + 0.2817188376*g + 0.6299787005*b)
	return {
		L = 0.2104542553*l_ + 0.7936177850*m_ - 0.0040720468*s_,
		a = 1.9779984951*l_ - 2.4285922050*m_ + 0.4505937099*s_,
		b = 0.0259040371*l_ + 0.7827717662*m_ - 0.8086757660*s_,
	}
end
```

## Captions Audio Accessibility and HapticEffect

### Subtitles and Directional Sound Captions

Roblox has no built-in in-experience caption system and no confirmed engine mono-downmix toggle, so build captions and directional visual cues on the client:

- **Subtitles (`**Speaker:** text`):** Always show speaker name (never colour alone); subtitles may default on. Escape player-written strings whenever `RichText = true`.
- **Sound captions (`[Description, dir]`):** Opt-in toggle. Caption only information-bearing cues (threats, attack wind-ups, story beats, audible state or music shifts)—skip ambient loops and routine UI clicks.
- **Sizing, timing, and queueing:** Cap at `2` visible lines (hard cap `3`), `~40` chars/line on phones and `~60` on desktop (`UISizeConstraint.MaxSize.X = 640`). Minimum display `1.5 s`; compute duration via `math.max(math.clamp(0.5 + #text * 0.06, 1.5, 7), audioLength)`. Place bottom-centre clear of hotbar and mobile thumb zones, multiply plate transparency by `GuiService.PreferredTransparency`, and allow player caption size `14..40` (default `>=` body text). Cap waiting queue at `MAX_LINES * 2` with priorities (`0` ambient, `5` normal, `10` critical), merge repeated sound cues (`x{count}`), and poll expiry at `0.1 s`.
- **Directional sound indicator:** Display a radial arc/arrow around screen centre encoding distance with opacity and size (never colour alone) plus an up/down chevron for vertical height. Enforce competitive fairness: reveal no more than a hearing player hears (same distance falloff and occlusion checks). Sound-only stealth or rhythm puzzles still require visual design alternatives.

```lua
--!strict
local function readTime(text: string): number
	return math.clamp(0.5 + #text * 0.06, 1.5, 7)
end

local function directionWord(worldPos: Vector3): string?
	local camera = workspace.CurrentCamera
	if not camera then return nil end
	local rel = camera.CFrame:PointToObjectSpace(worldPos)
	if Vector3.new(rel.X, 0, rel.Z).Magnitude < 4 then return nil end
	local angle = math.deg(math.atan2(rel.X, -rel.Z)) -- 0 = ahead, +90 = right
	if math.abs(angle) <= 35 then return "ahead"
	elseif math.abs(angle) >= 145 then return "behind" end
	return if angle > 0 then "right" else "left"
end
```

### Volume Categories, Ducking, and Other Audio APIs

- **Max `5` sliders:** `Music`, `Effects`, `Speech`, `UI`, `Ambient` (mapped to `SoundGroup.Volume` for classic `Sound` or bus faders for the Audio API). Never route dialogue through `Music`.
- **Ducking & clarity preset:** Duck music and ambient harder during speech than during effects. Provide a "Speech clarity" preset (`Music 30%`, `Ambient 40%`, `Speech 100%`).
- **`AudioAnalyzer` & `AudioTextToSpeech`:** Use `AudioAnalyzer` (`RmsLevel`, `PeakLevel`, `GetSpectrum()`) for reactive decoration only—author rhythm/gameplay beats as data. `AudioTextToSpeech` (`Text`, `VoiceId`, `Speed`, `Pitch`, `Volume`, yielding `LoadAsync`, `Play`) has unverified rate/length/filtering limits—test and guard with `pcall`.

### `HapticEffect` (Supersedes `HapticService`)

`HapticService` is superseded by `HapticEffect`. `Enum.HapticEffectType` offers `Custom`, `UIHover`, `UIClick`, `UINotification`, `GameplayExplosion`, and `GameplayCollision`. Configure `Type`, `Looped`, `Position`, `Radius`, and `SetWaveformKeys` with `FloatCurveKey.new(ms, intensity0to1, Enum.KeyInterpolationMode.Linear)` (times in **milliseconds**). Always gate behind a haptics on/off + intensity setting, pool instances, and verify parent/device support on a real phone and controller:

```lua
--!strict
local hapticFolder = Instance.new("Folder")
hapticFolder.Name = "Haptics"
hapticFolder.Parent = game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui")

local windUp = Instance.new("HapticEffect")
windUp.Type = Enum.HapticEffectType.Custom
windUp:SetWaveformKeys({
	FloatCurveKey.new(0, 0, Enum.KeyInterpolationMode.Linear),
	FloatCurveKey.new(250, 0.6, Enum.KeyInterpolationMode.Linear),
	FloatCurveKey.new(400, 0, Enum.KeyInterpolationMode.Linear),
})
windUp.Parent = hapticFolder
```

## Motion Sensitivity Camera Comfort and FlashGate

### Engine APIs and Comfort Settings

- **Platform hooks:** Read `GuiService.ReducedMotionEnabled` (runtime-changing), `Camera.FieldOfView` (`1..120`, default `70`), `Camera.FieldOfViewMode` (keep default vertical so ultrawide widens naturally), and `UserSettings():GetService("UserGameSettings")` (`MouseSensitivity`, `GamepadCameraSensitivity`, `:GetCameraYInvertValue()`—honour in custom cameras without double-multiplying).
- **Save overrides only:** Persist only settings the player explicitly changed so toggling Roblox's `ReducedMotionEnabled` later still updates untouched keys. Clamp loaded values (`fov 60..100`, `shakeScale` / `fovKickScale` `0..1`) and emit `Changed` when `ReducedMotionEnabled` flips so idle loops stop mid-session.

| Setting | Default | Under `ReducedMotionEnabled` | Notes |
| --- | --- | --- | --- |
| `shakeScale` | `1.0` | `0.0` | Replace explosion shake with subtle UI pulse when `0`. |
| `fovKickScale` | `1.0` | `0.5` | Cap gameplay FOV delta at `+12°`; clamp ultimates `35..105°`. |
| `headBob` | `true` | `false` | Vertical-only or off by default; never roll. |
| `flashes` | `true` | `false` | Routes through `FlashGate`; fallback = soft vignette/low-alpha tint. |
| `speedVignette` | `false` | `true` | Narrows peripheral optic flow at high speed; must be toggleable. |
| `fov` | `70` | `70` | Slider `60..100` (`>100` vertical distorts edges); single FOV owner. |
| `horizonLock` | `false` | `true` | Zero camera roll in vehicles/flight. |

### Camera Motion Budget, Speed Vignette, and Horizon Lock

- **Camera budget:** Light hit shake `< 0.15` studs translational, `< 0.2 s`; explosions translational + slight pitch decaying over `0.4 s`, **never roll**; landing dip `0.15 s` (`30%` or off); player zooms `< 0.15 s` or instant (slow zooms cause vection); cutscenes constant velocity or cuts and always skippable; disable parallax/scrolling backgrounds, fast skyboxes, and chromatic aberration under reduced motion.
- **Speed vignette:** Measure camera speed in `RunService.PreRender` (`START_SPEED = 40`, `FULL_SPEED = 120` studs/s, `MAX_STRENGTH = 0.55`, `RESPONSE = 6`), zero strength on teleports (`speed > 2000`), smooth via `1 - math.exp(-RESPONSE * dt)`.
- **Horizon-locked vehicle camera:** Set `Camera.CameraType = Enum.CameraType.Scriptable`, `OFFSET_BACK = 18`, `OFFSET_UP = 6`, `YAW_RESPONSE = 5`, `PITCH_FOLLOW = 0.3`, roll `0`, shortest-path yaw `(targetYaw - yaw + math.pi) % (2 * math.pi) - math.pi`. **Gotcha:** always restore `previousType` on exit, death, and respawn or the camera locks permanently in `Scriptable`.

### Photosensitivity and Rolling `FlashGate`

WCAG 2.x SC 2.3.1 caps large flashes at `<= 3` per rolling `1 s` window and bans saturated red full-screen flashes (`4 Hz` red is unsafe; `1 Hz` slow border is safe). Route **all** client flashes—including other players' ultimates—through a global `FlashGate` capped at `MAX_PER_SECOND = 2` for safety margin:

```lua
--!strict
local Comfort = require(script.Parent.Comfort)
local FlashGate = {}
local MAX_PER_SECOND, WINDOW = 2, 1.0
local recent: { number } = {}

function FlashGate.request(): boolean
	if not Comfort.get().flashes then return false end
	local now = os.clock()
	local i = 1
	while i <= #recent do
		if now - recent[i] > WINDOW then table.remove(recent, i) else i += 1 end
	end
	if #recent >= MAX_PER_SECOND then return false end
	table.insert(recent, now)
	return true
end

return FlashGate
```

## Difficulty Assists Cognitive Load and Server Authority

### Independent Assist Dials and Multiplayer Splits

Treat Easy/Normal/Hard as presets over independent dials named neutrally by effect (never "Kids mode" or mocking badges): `damageTaken` (`0.5..1.0`, default `1`), `timingWindow` (`1.0..2.0`, default `1`), `aimAssist` (`0..1`, default `0.3`), `hints` (bool, default `true`), `fallProtection` (bool, default `false`), `skipAfterFails` (bool, default `true`), checkpoint density, and solo/instanced game speed (Roblox has no per-player physics speed—scale animations, cooldowns, and projectiles in code).

Split multiplayer assists into three tiers: (1) personal with no fairness impact (hints, HUD clarity), (2) personal affecting fairness (damage taken, aim assist, fall protection—flag scores), and (3) world-level (private/reserved/instanced servers or explicit party rules).

### Server Authority and Leaderboard Fairness

- **Validate every change on the server:** check type, reject `NaN` (`raw ~= raw`), snap to `0.05` (`math.round(raw * 20) / 20`), clamp min/max, rate-limit (`MIN_INTERVAL = 0.5 s`), and enforce `lockedInCombat` server-side so players cannot toggle damage reduction mid-fight. Replicate via `player:SetAttribute("Assist_" .. key, clean)` and `player:SetAttribute("Assisted", assisted)`, re-sanitize on DataStore load, and clean up on `PlayerRemoving`.
- **Leaderboard fairness:** Store the `Assisted` flag **on the score record at earn time**, never read live from current settings. Use separate boards, a PvE badge, or exclude fairness-affecting assists from ranked PvP only. Never lock core progression or top drops behind assist-free runs, and avoid economy-breaking damage-dealt multipliers.

```lua
--!strict
-- ServerScriptService/Assists.lua core sanitization and fairness flag
local SPECS = {
	damageTaken = { kind = "number", min = 0.5, max = 1, default = 1, affectsFairness = true, lockedInCombat = true },
	timingWindow = { kind = "number", min = 1, max = 2, default = 1, affectsFairness = false, lockedInCombat = true },
	aimAssist = { kind = "number", min = 0, max = 1, default = 0.3, affectsFairness = true, lockedInCombat = false },
	hints = { kind = "boolean", default = true, affectsFairness = false, lockedInCombat = false },
	fallProtection = { kind = "boolean", default = false, affectsFairness = true, lockedInCombat = false },
	skipAfterFails = { kind = "boolean", default = true, affectsFairness = true, lockedInCombat = false },
}

local function sanitize(key: string, raw: unknown): any
	local spec = SPECS[key]
	if not spec then return nil end
	if spec.kind == "boolean" then return if type(raw) == "boolean" then raw else nil end
	if type(raw) ~= "number" or raw ~= raw then return nil end -- reject NaN
	return math.clamp(math.round(raw * 20) / 20, spec.min, spec.max)
end
```

### Adaptive Help and Cognitive-Load Guardrails

- **Offer help, never force it:** Offer a hint or free skip after `3` consecutive failures (never `1`, and never paid-only skip); pulse the objective waypoint after `90 s` idle; show a brief "Last time..." recap after multi-day absence; keep any dynamic difficulty per-player and toggleable.
- **Working-memory budget (`<= 4` simultaneous chunks):** More than `4` HUD demands in the first `10 min` is overload. Disclose HUD progressively (first `2 min`: main currency + primary action only), show `1` active objective, put numbers on cooldown rings, bind `1` key per verb, keep the close button in one fixed corner, remove countdown timers from critical menu choices, explain stats in plain words before acronyms, queue non-critical toasts during combat, and offer a "Simple HUD / Focus Mode" toggle.
- **Unpausable multiplayer safety:** Provide safe zones, an untargetable AFK/rest state inside safe zones, menu-paused personal timers, and checkpoint autosave on disconnect.

## Input Remapping One-Handed Play and Cross-Device Prompts

### Remap Architecture: CAS, Input Action System, and Non-QWERTY Labels

- **CAS vs Input Action System:** `ContextActionService` runs in stack order (latest first, default priority `2000`; return `Enum.ContextActionResult.Pass` to fall through, anything else including `nil` or yielding sinks; auto touch buttons cap at `7` and `SetPosition`/`SetTitle` silently no-op if unbound). The Input Action System (`InputContext`, `InputAction`, `InputBinding`) exposes `Pressed`/`Released`/`StateChanged`/`GetState()`/`PreferredBinding`; **verify runtime `InputBinding.KeyCode` writability in a live client** before relying on it for remapping (CAS works reliably).
- **Positional `KeyCode` gotcha:** `Enum.KeyCode` is physical position (`KeyCode.Q` prints `"A"` on AZERTY). Always display keyboard prompts with `UserInputService:GetStringForKeyCode(keyCode)` (falling back to `keyCode.Name` if empty).
- **Schema, conflict swap, and server persistence:** Key actions by stable IDs, keep defaults in code, and save diffs only (`v`, `kb = { p, a }`, `gp`, `hold`) as `KeyCode.Name` strings (`<= 32` chars). Block reserved keys (`Escape`, `ButtonStart`, `ButtonSelect`, `Unknown`, and settings-menu key). Pause/sink gameplay while capturing (`Escape` cancels). Detect conflicts per context (`Gameplay` vs `Menu`) and **swap** on collision—run a post-load conflict pass to catch edge cases where moving a key into an alternate slot exposes another action's default primary. Store input kind separately if binding mouse buttons (they arrive with `KeyCode.Unknown`). On the server, rate-limit saves (`MIN_INTERVAL = 2 s`), cap JSON at `4000` bytes, validate via shared `InputSchema.sanitize`, send once on remap close, and re-sanitize on load.

```lua
--!strict
-- Hold/Toggle wrapper (MUST reset on Cancel to prevent stuck sprint) + layout-aware label
local function wrapHoldOrToggle(action: string, isToggle: () -> boolean, toggled: { [string]: boolean }, inner: any)
	return function(name: string, state: Enum.UserInputState, input: InputObject)
		if not isToggle() then return inner(name, state, input) end
		if state == Enum.UserInputState.Begin then
			toggled[action] = not toggled[action]
			local syn = if toggled[action] then Enum.UserInputState.Begin else Enum.UserInputState.End
			return inner(name, syn, input)
		elseif state == Enum.UserInputState.Cancel then
			toggled[action] = false
			return inner(name, Enum.UserInputState.Cancel, input)
		end
		return Enum.ContextActionResult.Sink
	end
end

local function keyLabel(key: Enum.KeyCode): string
	local text = game:GetService("UserInputService"):GetStringForKeyCode(key)
	return if text ~= "" then text else key.Name
end
```

### One-Handed Presets, Motor Assists, and Movable Touch Controls

- **Presets:** Left-hand (`WASD` + `Q,E,R,F,Z,X,C,Shift,Space,Tab,1-5` + auto/arrow camera), Right-hand (arrows/`IJKL` + numpad), Mouse-only (click/hold move + mouse buttons/wheel + radial wheel), One-sided gamepad (avoid `ButtonL3`/`ButtonR3` clicks while steering).
- **Motor assists:** Hold/toggle switches, hold-to-repeat (`~5/s`), replace button mashing with hold/timer, convert `2 s` holds to tap (+ confirm if destructive), `300–400 ms` combo buffers, single-key alternatives for double-taps and 2-key chords—all enforcing identical server rate limits.
- **Custom touch layout editor:** Build custom `GuiButton`s (not CAS auto-buttons) with `70%..160%` size, opacity slider, normalized coords per device class (phone vs tablet), safe-area clamping, reset, and left-handed mirror preset.

### Accessible Cross-Device Onboarding Prompts

- **Live input detection:** Watch both `UserInputService:GetPropertyChangedSignal("PreferredInput")` (`KeyboardAndMouse`, `Touch`, `Gamepad`, `MicroGamepad`) and `LastInputTypeChanged`.
- **Tokenised strings:** Author `"{INTERACT} to sell"` and resolve client-side (`"Press E"`, `"Tap"`, `"Press X"`), reading remapped keys via `InputBinding` + `GetStringForKeyCode`. Keep tokens outside localized strings and write separate touch verbs ("Drag the stick", "Tap Jump"). `ProximityPrompt` already switches glyphs automatically.
- **Inclusive tutorial UI:** Keep objectives in `CoreUISafeInsets` top-centre (hints below, clear of thumb zones), targets `>= 44 px` (including Skip), no auto-vanishing timers (stay until completed; tap-to-advance dialogue + fast-text option), auto-select target HUD buttons on gamepad step start, disable pulsing highlights/beam motion/camera nudges under `ReducedMotionEnabled`, and keep a replayable tips page.
