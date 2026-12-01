---
title: Roblox UI Motion Text and L10n reference
---

<!-- tldr:start -->
Reference for Roblox UI motion, typography, and localization: centralized `Motion` tokens, five motion verbs, perception bands, `sqrt(px)` distance scaling, interruption/retargeting math, `TweenService:SmoothDamp`, stagger caps, `FontFace` and removed `Gotham*` migration, `MaxVisibleGraphemes` typewriters, `GetTextBoundsAsync`, RichText escaping and `UIStroke` `7%` glyph-counter rules, 3-sig-fig number formatting, and `LocalizationService` `AutoLocalize` discipline, `FormatByKey` parameters, `+35%` expansion, and live `LocaleId` updates.
<!-- tldr:end -->

## UI Motion Language Timing and Interruption Math

### Five Motion Verbs, Perception Bands, and Distance Scaling

Centralize every UI `TweenInfo` inside one `Motion` module—no panel creates ad-hoc tweens. Motion serves four jobs: **Orientation**, **Causality**, **Hierarchy**, and **State**.

| Verb | Easing | Duration | Rule |
| --- | --- | --- | --- |
| `feedback` (press) | `Quad Out` | `0.06–0.12 s` (`0.08 s`) | Below `~0.08 s` vanishes on `30 fps` phones (2–3 frames). |
| `release` | `Back Out` | `0.16–0.30 s` | Springy return after press. |
| `enter` / `enterLarge` | `Back Out` / `Quint Out` | `0.18–0.30 s` (`~1.3x` large) | Accept clicks & set `SelectedObject` on **first visible frame**, never on `Completed`. |
| `exit` | `Quad` / `Quint In` | `0.10–0.18 s` (`0.6–0.75x` enter) | **Never `Back In` on exits**—overshooting outward reads hesitant. |
| `move` | `Quad` / `Sine InOut` | `0.20–0.40 s` | Scale with screen-space pixel distance, not UDim. |
| `emphasis` | `Back Out` / spring | `0.25–0.45 s` | Use `Elastic`/`Bounce` for single reward icons only; `Linear` for timers/bars only. |

- **Distance scaling (screen-space px via `AbsolutePosition`):** `duration = clamp(0.12 + 0.012 * sqrt(px), 0.15, 0.45)` (`40 px -> 0.19 s`, `200 px -> 0.29 s`, `600 px -> 0.41 s`, `1200 px -> 0.45 s`).
- **`TweenService:SmoothDamp(current, target, velocity, smoothTime, maxSpeed?, dt?)`:** Critically damped continuous follower with zero overshoot—ideal for cursor followers, smooth gauges, and retargeting trackers.

### Interruption Safety, Choreography, Property Cost, and Reduced Motion

- **Interruption laws:** (1) Drive open/close from one `wantOpen` boolean; (2) Hide only inside `Completed` when `state == Enum.PlaybackState.Completed and not wantOpen`; (3) Scale retargeting duration by remaining progress `math.max(math.clamp((to - cur) / (to - from), 0, 1), 0.3)` so rapid `10 taps/s` toggling always lands cleanly.
- **Choreography:** Stagger `2–5` items `0.05–0.07 s`, `6–12` items `0.03–0.04 s`, `>12` stagger first row/8 then reveal rest together—always cap total stagger `<= 0.4 s` (`math.min(step, cap / (n - 1))`). Overlap lead-and-follow stages at `~60%` via `task.delay` instead of chaining `Completed:Wait()`.
- **Property cost & reduced motion:** Animate a dedicated child `UIScale` for pops (never `Size`, which steps `TextScaled` and reflows layouts); store designed base transparency before fades; pause `RepeatCount = -1` loops when hidden; run springs in one shared `RenderStepped` disconnected when idle. Under `GuiService.ReducedMotionEnabled` (or in-game `forceReduced`), snap spatial properties (`Position`, `Size`, `Rotation`, `Scale`), keep short `<= 0.15 s` `Linear` fades and colour shifts, and zero all staggers.

```lua
--!strict
local TweenService = game:GetService("TweenService")
local GuiService = game:GetService("GuiService")

local TOKENS = {
	feedback = TweenInfo.new(0.08, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
	release = TweenInfo.new(0.30, Enum.EasingStyle.Back, Enum.EasingDirection.Out),
	enter = TweenInfo.new(0.24, Enum.EasingStyle.Back, Enum.EasingDirection.Out),
	enterLarge = TweenInfo.new(0.30, Enum.EasingStyle.Quint, Enum.EasingDirection.Out),
	exit = TweenInfo.new(0.14, Enum.EasingStyle.Quad, Enum.EasingDirection.In),
	move = TweenInfo.new(0.28, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut),
	emphasis = TweenInfo.new(0.36, Enum.EasingStyle.Back, Enum.EasingDirection.Out),
}
local SPATIAL = { Position = true, Size = true, Rotation = true, Scale = true }
local Motion = { forceReduced = false }

function Motion.reduced(): boolean return Motion.forceReduced or GuiService.ReducedMotionEnabled end

function Motion.to(inst: Instance, token: string, goals: { [string]: any }, frac: number?): Tween?
	local info = TOKENS[token]
	if frac then info = TweenInfo.new(info.Time * math.clamp(frac, 0, 1), info.EasingStyle, info.EasingDirection) end
	if Motion.reduced() then
		local fades, anyFade = {}, false
		for k, v in goals do
			if SPATIAL[k] then (inst :: any)[k] = v else fades[k] = v; anyFade = true end
		end
		if not anyFade then return nil end
		goals, info = fades, TweenInfo.new(math.min(info.Time, 0.15), Enum.EasingStyle.Linear)
	end
	local t = TweenService:Create(inst, info, goals); t:Play(); return t
end

function Motion.stagger(items: { GuiObject }, step: number, cap: number, fn: (GuiObject, number) -> ())
	local n = #items
	local s = if Motion.reduced() or n <= 1 then 0 else math.min(step, cap / (n - 1))
	for i, item in items do
		if s == 0 then fn(item, i) else task.delay((i - 1) * s, function() if item.Parent then fn(item, i) end end) end
	end
end
return Motion
```

## Typography RichText Escaping and Text Strokes

### `FontFace`, Removed `Gotham*`, and Sizing Rules

- **Deprecated/removed APIs:** `Enum.Font.Gotham`, `GothamMedium`, `GothamBold`, and `GothamBlack` are **removed** and silently substitute `Montserrat`—use `Font.fromName("Montserrat", Enum.FontWeight.Heavy)` or `BuilderSans` via `FontFace` (replaces legacy `Enum.Font`). Replace `TextService:GetTextSize` with yielding `TextService:GetTextBoundsAsync(GetTextBoundsParams)` inside `pcall` (honours `PreferredTextSize`). Replace 1 px `TextStrokeTransparency`/`TextStrokeColor3` with `UIStroke`.
- **Type palette (`<= 2` families at 1080p):** Display `38–54 px`, Section `24 px`, Button `~50%` height (`20–36 px`), Body/stats `15–18 px`, Small `13–14 px` desktop / `>= 12 px` phone. `TextSize` is line height in offset pixels, not points. Preload fonts with `ContentProvider:PreloadAsync`.
- **Sizing laws:** Never combine `TextScaled` + `AutomaticSize`. Avoid `TextScaled` everywhere (it ignores `PreferredTextSize` and produces uneven sizes across sibling buttons); where used, always pair with `UITextSizeConstraint`.

### `UIStroke` Glyph-Counter Ratio, RichText, and Number Formatting

- **`UIStroke` on text:** **NEVER tween `UIStroke.Thickness` on text**—Roblox re-rasterises and caches glyph sizes every frame, causing flicker and hitches (pulse a child `UIScale` instead). Keep thickness at `8–12%` of text size, and **`<= ~7%`** on heavy rounded fonts (`FredokaOne`) so enclosed glyph counters (`0, 6, 8, 9, a, e`) do not fill solid (e.g. `3 px` rather than `5 px` on prices).
- **RichText tags & safety:** Supports `<font color size face family weight transparency>`, `<stroke color thickness transparency joins th tr sizing="fixed"|"scaled">`, `<b>`, `<i>`, `<u>`, `<s>`, `<br/>`, `<uc>`, `<sc>`, `<mark>`. Always escape `& < > " '` on dynamic/untrusted text (and filter user text server-side with `TextService:FilterStringAsync`). Never animate per-letter colour by rebuilding RichText strings every frame—animate `UIGradient.Offset`. Note that Roblox localization strips RichText tags unless re-applied in translation tables.
- **Typewriter (`MaxVisibleGraphemes`):** Animate `MaxVisibleGraphemes` from `0` to `utf8.len(label.ContentText)` (ignores RichText markup) and finish at `-1` (show all); under `ReducedMotionEnabled`, snap straight to `-1`.
- **3-sig-fig number formatting:** Strip trailing zeros **only after a decimal point** (a naive `gsub("0+$", "")` turns `"160M"` into `"16M"`!), add `+ 1e-9` for float rounding (`1.15M`), and bump the suffix tier if rounding hits `1000` (`999,950 -> 1M`). When running automated font/case sweeps, skip labels updating `>5x/s` and Title-Case only ALL-CAPS words `>= 4` chars (preserves `HP`, `XP`, `VIP`).

```lua
--!strict
local TextService = game:GetService("TextService")
local ESC = { ["&"] = "&amp;", ["<"] = "&lt;", [">"] = "&gt;", ['"'] = "&quot;", ["'"] = "&apos;" }
local SUFFIX = { "", "K", "M", "B", "T", "Qa", "Qi" }
local boundsParams = Instance.new("GetTextBoundsParams")

local function escapeRichText(s: string): string return (string.gsub(s, "[&<>\"']", ESC)) end

local function measureWidth(text: string, font: Font, size: number): number?
	boundsParams.Text, boundsParams.Font, boundsParams.Size, boundsParams.Width, boundsParams.RichText = text, font, size, math.huge, false
	local ok, b = pcall(TextService.GetTextBoundsAsync, TextService, boundsParams)
	return if ok then math.ceil(b.X) else nil
end

local function shortNumber(n: number): string
	if n < 1000 then return tostring(math.floor(n)) end
	local tier = math.min(#SUFFIX, math.floor(math.log10(n) / 3) + 1)
	local scaled = n / 10 ^ ((tier - 1) * 3)
	if scaled >= 999.5 and tier < #SUFFIX then tier += 1; scaled /= 1000 end
	local dec = if scaled >= 100 then 0 elseif scaled >= 10 then 1 else 2
	local s = string.format("%." .. dec .. "f", scaled + 1e-9)
	if string.find(s, "%.") then s = string.gsub(string.gsub(s, "0+$", ""), "%.$", "") end
	return s .. SUFFIX[tier]
end
```

## Localization AutoLocalize and Dynamic Formatting

### Automatic Text Capture (ATC) and `AutoLocalize` Discipline

Player accounts have **Automatic Translations** that translate game names, descriptions, and visible UI even if you never enabled localization.
- **ATC rules:** Captures only descendants with `GuiBase2d.AutoLocalize = true` (inherited). On `TextBox`, ATC captures `PlaceholderText` only (never user `Text`). Cloud capture takes up to several days; Studio Localization Tools ATC captures in `1–2 min` (re-enable per session). Skips default chat/leaderboard, player tools, badges/passes, and text baked into images.
- **Set `AutoLocalize = false` on dynamic/non-translatable UI:** Numbers, currencies, player names, proper nouns, promo codes, and script-formatted labels must set `AutoLocalize = false`—otherwise strings like `"Gems: 1,240"` pollute the table and burn monthly translation quota (billed **per character per language**: 5 chars × 10 languages = 50 chars).
- **Locking risk:** Automatic translation fills blank entries only. Locking an entry marks it manual, halting Roblox's automatic safety/quality refreshes and shifting policy liability onto the developer.

### Parameters, Expansion Layouts, and Live `LocaleId` Updates

- **Never concatenate translated fragments:** Send localization keys + parameter tables from the server and format on the client with `{Param}` placeholders and built-in format specifiers (`int`, `fixed`, `num`, `HEX`/`hex`, `datetime`, `iso8601`, `shorttime`, `shortdatetime`). Filter and translate user-generated text via `TextService:FilterAndTranslateStringAsync`.
- **Layout resilience:** German/French expand `20–35%` (short labels up to `3x`); CJK needs extra vertical room; Arabic RTL uses `TextLabel.TextDirection`. Pseudo-localize with `+40%` padded strings (`[Ŝĥöp ẋẋẋẋ]`) and use `AutomaticSize`, `TextWrapped`, flex layouts, `TextTruncate.AtEnd`, and broad-coverage fonts (`Builder Sans`). Avoid post-translation `string.upper`/`lower` (breaks German nouns and CJK). Remember **localization strips RichText tags**; for text-in-images, look up localized asset IDs via `"rbxassetid://" .. translator:FormatByKey("Key_BannerImg")`.
- **Live language switches:** Scripted text does **not** auto-refresh when a player changes language—subscribe to `translator:GetPropertyChangedSignal("LocaleId")` and re-render. Wrap `GetTranslatorForPlayerAsync`, `GetTranslatorForLocaleAsync`, and `FormatByKey` in `pcall` with an `"en-us"` + raw-template fallback.

```lua
--!strict
local LocalizationService = game:GetService("LocalizationService")
local Players = game:GetService("Players")

local Loc = { changed = Instance.new("BindableEvent") }
local translator: Translator?, fallback: Translator? = nil, nil

task.spawn(function()
	local ok, t = pcall(LocalizationService.GetTranslatorForPlayerAsync, LocalizationService, Players.LocalPlayer)
	if ok then
		translator = t
		t:GetPropertyChangedSignal("LocaleId"):Connect(function() Loc.changed:Fire() end)
	end
	local okF, f = pcall(LocalizationService.GetTranslatorForLocaleAsync, LocalizationService, "en-us")
	if okF then fallback = f end
end)

function Loc.format(key: string, args: { [string]: any }?, default: string): string
	for _, t in { translator, fallback } do
		if t then
			local ok, res = pcall(t.FormatByKey, t, key, args or {})
			if ok and type(res) == "string" then return res end
		end
	end
	local text = default
	if args then
		for k, v in args do text = string.gsub(text, "{" .. k .. "[^}]*}", tostring(v)) end
	end
	return text
end
return Loc
```
