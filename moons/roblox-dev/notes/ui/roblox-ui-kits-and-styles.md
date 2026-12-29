---
title: Roblox UI Kits and Styles reference
---

<!-- tldr:start -->
Reference for building themed, zero-upload Roblox UI kits via Studio MCP: verified Studio 0.744 rendering capabilities (`UIShadow`, `Path2D`, gradient triangles, `UIBlur` caveat), procedural decorators, six genre themes (Stud Simulator, Battlegrounds, Kinetic Comic, Cyber Holo, Manga Ink, Dark Fantasy) plus a 25-style vocabulary, pure component contract architecture (35-piece catalog, pixel-cell grid fix, stroke scaling, carry-safe abbreviation), attribute-driven `Motion` runtime and UX rules, and the MCP bake-capture-playtest-phone-asset workflow.
<!-- tldr:end -->

## Studio UI Rendering Capabilities and Procedural Decor

### Verified Studio 0.744 Capabilities

Confirm newer GUI features in both Edit and Play (edit-only rendering fails on live clients). Measured on Studio 0.744:

| Feature | Edit | Play | Rule |
| --- | --- | --- | --- |
| `UIShadow` (hard offset + soft glow) | Yes | Yes | Safe for shadows (`BlurRadius = 0`) and halos; gate with a fallback flag (`USE_UISHADOW`) for older clients. |
| `UIBlur` over GUI | **No** | **No** | Does not blur content behind frames. Set `USE_UIBLUR = false`; fake frosted/holo panels via translucency, scanlines, and camera `BlurEffect`. |
| `rbxasset://textures/whiteCircle.png` tile | Yes | Yes | Tiles cleanly as touching dots for zero-upload studs and screentone; client-bundled `rbxasset://` paths are not guaranteed forever. |
| Closed 8-point `Path2D` chamfer rim | Yes | Yes | Draws octagonal outlines on cut-corner frames (`Path2D` is stroke-only). |
| `UIGradient` 45°/135°/225°/-45° triangles | Yes | Yes | Step `NumberSequence` (`0→1, 0.499→1, 0.501→0, 1→0`) hides one diagonal half. |
| Aspect-locked slant caps | Yes | Yes | Square `UIAspectRatioConstraint` (`DominantAxis.Height`) caps form crisp 45° parallelograms. |
| Color emoji in `FredokaOne` `TextLabel` | Yes | Yes | Zero-upload placeholder icons; replace with real art before shipping. |
| `ModuleScript.Source` write + clone `require` | Yes | — | `execute_luau` can write source; always `require(mod:Clone())` in Edit mode to bypass module cache. |

### Procedural Zero-Upload Decorators

Build every style signature with primitives so themes look finished at `assets = {}`:

- **Diagonal triangle:** Square `Frame` + step-alpha `UIGradient`. Rotation picks visible half: `45` (BR), `135` (BL), `225` (TL), `-45` (TR).
- **Chamfered frame:** `UICorner` only rounds and `ClipsDescendants` ignores custom shapes. Set root `BackgroundTransparency = 1`, strip `UICorner`/`UIStroke`, compose fill from 3 solid rectangles (`Middle`, `Left`, `Right`) + 4 `cut x cut` corner triangles, and add a closed 8-point `Path2D` rim with `BaseThickness`.
- **Slanted 45° parallelogram:** Flat `BackgroundColor3` body + `CapL` (`AnchorX=1, PosX=0, rot=45`) and `CapR` (`AnchorX=0, PosX=1, rot=225`) with `UIAspectRatioConstraint` (`AspectRatio=1, DominantAxis=Height`). Flat colors only—caps cannot share a color gradient.
- **Hard offset shadow fallback:** Children always draw above their parent's own background. Without `UIShadow`, move fill/corner/gradient to a child `Face` (`ZIndex=0`), make parent transparent, and add a shifted `Drop` child (`ZIndex=-1`).
- **Gloss streaks + top shine:** Full-size white `Frame` (`ZIndex=2`) with `-60°` `UIGradient` bands (`0.26–0.34`, `0.50`) plus a half-height `90°` fading top highlight.
- **Radial rays, starbursts, speed lines:** `GuiObject.Rotation` pivots around center, not `AnchorPoint`. Put each ray in a centered full-size transparent `Arm` rotated by `(360 / count) * (i - 1)`. Build starbursts from `max(2, floor(spikes / 4))` squares across `90°`; build speed lines with irregular ray widths leaving an empty center (`PosY = 0.32`).
- **Overlay details:** *Scanlines:* `ClipsDescendants` plain `Frame` (`ZIndex=8`, clicks pass through) + `UIListLayout` of `1 px` lines. *Brackets:* 4 outset corner L-pairs. *Ink ghost:* secondary stroked frame offset `(+dx, -dx/2)`. *Ornate fantasy:* inset inner stroke (`0.45` alpha) + four `45°` corner diamonds + `1 px` `1→0→1` fading divider with center diamond. *Vignette & embers:* top (`-90°`) and bottom (`90°`) `45%`-height gradient bands + modulo-positioned circular specks.

```lua
local HALF_MASK = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.499, 1),
	NumberSequenceKeypoint.new(0.501, 0), NumberSequenceKeypoint.new(1, 0),
})

local function addChamferRim(parent: GuiObject, cut: number, color: Color3, thickness: number): Path2D
	local rim = Instance.new("Path2D")
	rim.Name, rim.Closed, rim.Color3, rim.Thickness, rim.ZIndex = "Rim", true, color, thickness, 6
	rim:SetAttribute("BaseThickness", thickness)
	rim:SetControlPoints({
		Path2DControlPoint.new(UDim2.fromOffset(cut, 0)), Path2DControlPoint.new(UDim2.new(1, -cut, 0, 0)),
		Path2DControlPoint.new(UDim2.new(1, 0, 0, cut)), Path2DControlPoint.new(UDim2.new(1, 0, 1, -cut)),
		Path2DControlPoint.new(UDim2.new(1, -cut, 1, 0)), Path2DControlPoint.new(UDim2.new(0, cut, 1, 0)),
		Path2DControlPoint.new(UDim2.new(0, 0, 1, -cut)), Path2DControlPoint.new(UDim2.fromOffset(0, cut)),
	})
	rim.Parent = parent
	return rim
end

local function requireFresh(mod: ModuleScript): any
	local copy = mod:Clone()
	local ok, res = pcall(require, copy)
	copy:Destroy()
	assert(ok, tostring(res))
	return res
end
```

## Six Roblox Genre UI Themes and Visual Vocabulary

### Six Proven Kit Themes

All six themes share one token contract: `color` (`backdrop`, `base`, `surface`, `rim`, `text`, `textMuted`, `textStroke`, `track`, `header`, 5 `variants`, 4 `bars`), `font` (`display`, `body`, `number`), `textStroke`, `stroke`, `radius`, `shape` (`chamfer`, `slantButtons`, `tilt`, `header`, `barStyle`), `motion`, `assets`, and `decorate` hooks (`panel`, `header`, `button`, `slot`, `bar`, `screen`).

| Theme | Palette | Fonts & Stroke | Shape & Decorators | Motion |
| --- | --- | --- | --- | --- |
| **Stud Simulator** (simulators, tycoons, obbies, pets) | Base `#2B1D45` (or `#2890FF`/`#1760C9`), gold `#E8B818`/`#FFD23F`, ink `#14101F`, 3-stop candy gradients (purple/blue/green/red) | `FredokaOne` ×3; `3.5/2.5 px` | Rounded (`0.045`/`0.3`), `5/4/3 px` rim, stud tile (`0.75–0.90` dot alpha), gloss, overhanging tab/close | `pop` `Back/Out` `0.15/0.20/0.40s`, press `0.90`, open `0.85`, blur `14` |
| **Battlegrounds** (PvP fighting, anime arenas) | Charcoal `#121419` (`0.12`), surface `#3A3D45` (`0.35`), red `#FF4B55→#C3121D`, muted `#A9ADB8` | `BuilderSansExtraBold` / `BuilderSansBold` / `GothamBlack`; `1.5/1 px` | `12 px` chamfer, red strip header, `1–1.5 px` rim, 4 move tiles w/ accent bar, split HP/Energy + diamond seam + ticks, round mobile btns | `slide` `Quad/Out` `0.08/0.12/0.25s`, press `0.95`, open `0.97`, blur `6` |
| **Kinetic Comic** (action, heists, rhythm) | Strict red `#E5001A`, black `#0A0A0A`, white `#FFFFFF` (yellow `#FFE600` success only) | `Bangers` / `GothamBlack` / `Bangers`; `3/0 px` | `0` radius, no gradients, 45° slanted btns/bars, `-2°` non-scroll tilt, `-6°` black title over 12-spike white burst, `12 px` hard shadow, halftone dots | `slam` `Back/Out` `0.07/0.16/0.30s`, press `0.92`, open `1.10`, blur `0` |
| **Cyber Holo** (sci-fi shooters, hacking, space) | Near-black `#071019` (`0.12`), cyan `#2EF2FF`, magenta `#FF2E88`, text `#D8FDFF` | `Michroma` / `Sarpanch Bold` / `RobotoMono Bold`; `0 px` | `0` radius, `16 px` chamfer + cyan rim, outset cyan brackets, `0.94–0.95` scanlines, tick ruler, segmented bars, cyan glow | `flicker` `Quad/Out` `0.06/0.14/0.30s`, `0.035s` blinks, press `0.96`, blur `8` |
| **Manga Ink** (anime story, sword fighters) | Paper `#FFFFFF`, ink `#111111`, red `#E8212B` spot, backdrop `#F4F1EA` | `Bangers` / `Kalam Bold` / `Bangers`; `2 px` white over 3D | `2 px` radius, `4/3 px` ink rim + double ink, corner screentone, `4–8 px` hard shadows, `+1.5°` non-scroll tilt, speed lines | `stamp` `Linear` `0.05/0.10/0.25s`, press `0.90`, open `1.15`, blur `0` |
| **Dark Fantasy** (horror, souls-like, vampire) | `#120E10`, crimson `#9E2430→#5A0E14`, gold `#B8954A`, parchment `#EDE3CF`, ember `#FF7A2E` | `GrenzeGotisch` / `Merriweather` / `Merriweather Bold`; `1.5/1 px` | `0` radius, `1.5/1 px` gold rim + inner line + corner gems, borderless centered title over jewelled divider, muted bars, vignette + embers | `fade` `Sine/Out` `0.12/0.35/0.60s`, press `0.97`, open `0.96`, blur `10` |

### Style Critique Guardrails

- **Stud Simulator:** Keep dot fallback faint (`0.75–0.90` alpha); use bright purple→cyan gradient + white rays on menu/loading backdrops; keep currency compact.
- **Battlegrounds:** Stay flat (`<= 1.5 px` text stroke); keep round mobile buttons clear of bottom-center move tiles.
- **Kinetic Comic:** Enforce red/black/white (+ yellow success), zero gradients/rounding, and `Tilt = false` on scrolling menus.
- **Cyber Holo:** If `UIShadow` boxes out on transparent chamfered panels, keep glow on bars only; verify scanlines pass clicks.
- **Manga Ink:** Limit red to health/danger/accents; keep white outlines on ink text over the 3D world.
- **Dark Fantasy:** Avoid neon saturation; float titles above the jewelled divider with no box.

### 25-Style Visual Vocabulary (Custom Briefs)

Shorthand visual cues outside the 6 core themes (Kenney contact sheets in source library are CC0 1.0):

- **Bright/Casual:** *Studs* (chunky outlines, round studs, yellow/red on blue), *Cartoon* (rounded glossy candy), *Simulator* (sky-blue HUD, currency pills, bold shop cards), *Candy* (hot pink/orange/mint, fat strokes), *Kawaii* (pastel pink/mint, pill corners, bubbles), *Winter* (icy blue, snowflakes, white panels, red accents).
- **Action/Strategy:** *Sports* (scoreboard, slanted ribbons, team colors), *Speed* (neon cyan/orange, speed lines, speedometer arc), *Anime* (magenta/gold on deep purple, burst rays, sharp corners), *Tycoon* (green, hex grid, yellow/blue), *Tower Defense* (olive/moss, hex grid, amber).
- **Narrative/Atmospheric:** *Fantasy* (ornate borders, map symbols), *Medieval* (parchment, wax-red headers, gold trim), *Pirate* (parchment on sea-teal, waves, brick-red), *Western* (tan paper, rust red, cactus green), *Horror* (dark desaturated, fog, vignette, grain), *Survival* (forest greens, ochre, fog).
- **Tech/Minimal/Retro:** *Cyberpunk* (magenta/cyan on near-black, faint grid), *Sci-Fi* (angular tech), *Space* (starfield, violet strokes, gold), *Glass* (violet gradient, frosted light panels, white strokes), *Dark Pro* (flat dark dashboard, blue/green, thin strokes), *Pixel/Retro Pixel* (0-radius, white pixel borders, red/yellow on navy), *Input Prompts* (unified KB/mouse/gamepad glyphs).

## Pure Component Kit Architecture and Contract Naming

### Module Layout and Pure Builders

Structure a reusable kit under `ReplicatedStorage.UIKit` with a thin client launcher:

- `ReplicatedStorage.UIKit` — entry re-exporting all builders plus `theme(name)` and `themeNames()`.
- `Util` & `Decor` — pure instance factory, shading, gradients, strokes, text/icon helpers, pixel-grid fix, compact formatter, procedural decorators.
- `Containers`, `Controls`, `Readouts`, `Feedback`, `Screens` — pure functions `(theme, props) -> GuiObject` with zero yields and no `LocalPlayer` lookups, running identically in edit-time `execute_luau` and runtime.
- `Themes/` — one ModuleScript per theme implementing the shared token/decorator contract.
- `Motion` + `StarterPlayerScripts.UIRuntime` — single client runtime binding behavior by tags and attributes.

### Contract Names, Tags, and 35-Piece Catalog

Predictable child names let game code and `Motion` wire UI without brittle paths:

- **Rebuild safety:** Tag baked `ScreenGui` instances with `UIKitBuilt = true` and `UIKitTheme`. Re-baking deletes only `UIKitBuilt == true` GUIs, never hand-made UI.
- **Hierarchy contracts:** Panels use `ScreenGui > Main` (`TitleTab`, `Close` tagged `UIKit.Close`, and `List`/`Grid`/`Body`). Lists/grids hold a hidden `Template` (`Visible = false`). Buttons keep `Text = ""` and put captions in child `Label` so `UIGradient` never tints button text (tagged `UIKit.Button`). Bars expose `Fill` (or `Left.Fill`/`Right.Fill`), currency exposes `Amount`, slots expose `Cooldown` (`1→0` overlay).
- **35-piece catalog (uniform across all themes):**
  - *Buttons (12):* `PrimaryButton`, `SecondaryButton`, `SuccessButton`, `DangerButton`, `GhostButton`, `CloseButton`, `IconTile`, `RoundButton`, `Toggle`, `Tabs`, `Slider`, `TextBox`.
  - *Shop/Offers (6):* `OfferBanner`, `OfferTile`, `ItemCard`, `PriceTag`, `GamepassCard`, `ShopPanel`.
  - *HUD Readouts (8):* `Currency`, `HealthBar`, `XPBar`, `LevelBar`, `Hotbar`, `Slot`, `Timer`, `StatLine`.
  - *Popups/Screens (9):* `Toast`, `RewardPopup`, `ConfirmDialog`, `DailyRewards`, `CodesBox`, `Settings`, `Inventory`, `LoadingScreen`, `MainMenu`.

### Essential Layout, Scaling, and Number Fixes

1. **`ScrollingFrame` + `UIGridLayout` pixel-cell fix:** Scale `CellSize` inside an `AutomaticCanvasSize` `ScrollingFrame` creates a sizing feedback loop that stops scrolling early. Store design scale in attributes (`DesignCell`, `DesignGap`, `CellAspect`) and recompute pixel `CellSize`/`CellPadding` from `scroller.AbsoluteSize.X - ScrollBarThickness - padding` on resize.
2. **Viewport stroke scaling (`BaseThickness`):** Store `600 px`-viewport thickness in `BaseThickness` on every `UIStroke` and `Path2D`, then rescale by `math.clamp(viewportY / 600, 0.75, 1.75)` (min `1 px`) so strokes stay proportional on phones.
3. **Text overflow cap:** Enable `TextScaled = true` + `UITextSizeConstraint` (`MinTextSize = 6`, `MaxTextSize = 72`) on every `TextLabel`.
4. **Carry-safe number formatting:** Advance suffix at `999.95` (`999.6→"1K"`, `999999→"1M"`, `-2500→"-2.5K"`, `NaN→"0"`) so values never display `"1000K"`.

```lua
local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi" }

local function bindPixelGrid(layout: UIGridLayout): RBXScriptConnection?
	local scroller = layout.Parent
	local cell, gap = layout:GetAttribute("DesignCell"), layout:GetAttribute("DesignGap")
	if not (scroller and scroller:IsA("ScrollingFrame") and typeof(cell) == "UDim2" and typeof(gap) == "UDim2") then return nil end
	local aspect = layout:GetAttribute("CellAspect")
	local ratio = if type(aspect) == "number" and aspect > 0 then aspect else 1
	local function update()
		local pad = scroller:FindFirstChildOfClass("UIPadding")
		local inset = if pad then pad.PaddingLeft.Offset + pad.PaddingRight.Offset else 0
		local w = math.max(0, scroller.AbsoluteSize.X - scroller.ScrollBarThickness - inset)
		local cw = math.floor(cell.X.Scale * w + cell.X.Offset)
		layout.CellSize = UDim2.fromOffset(cw, math.floor(cw / ratio))
		layout.CellPadding = UDim2.fromOffset(math.floor(gap.X.Scale * w + gap.X.Offset), math.floor(gap.Y.Scale * w + gap.Y.Offset))
	end
	update()
	return scroller:GetPropertyChangedSignal("AbsoluteSize"):Connect(update)
end

local function rescaleStrokes(root: Instance, viewportY: number)
	local factor = math.clamp(viewportY / 600, 0.75, 1.75)
	for _, item in root:GetDescendants() do
		if item:IsA("UIStroke") or item:IsA("Path2D") then
			local base = item:GetAttribute("BaseThickness")
			if type(base) == "number" then (item :: any).Thickness = math.max(1, base * factor) end
		end
	end
end

local function formatCompact(n: number): string
	if n ~= n then return "0" end
	local sign, v = if n < 0 then "-" else "", math.abs(n)
	if v < 999.5 then return sign .. tostring(math.floor(v + 0.5)) end
	local i = 1
	repeat v /= 1000; i += 1 until v < 999.95 or i == #SUFFIXES
	return sign .. (string.gsub(string.format("%.1f", v), "%.0$", "")) .. SUFFIXES[i]
end
```

## Attribute-Driven Motion Runtime and UX Rules

### Single Runtime Module and Zero-Code Wiring

Start `Motion.start()` once from a client `LocalScript` (idempotent; safe if called twice). It tracks bound instances in a weak-keyed table, connects `PlayerGui` additions, rescales strokes on viewport resize, binds `pixelGrid` layouts, and drives interactive wiring purely from tags and attributes editable in Studio Properties:

- **Panel navigation:** Any button with attribute `Opens = "<ScreenGuiName>"` toggles that `ScreenGui`. Any button tagged `UIKit.Close` closes its ancestor `ScreenGui`.
- **Single-modal stack + focus:** Opening a panel automatically closes any other open kit panel, tweens a camera `BlurEffect` to `theme.motion.worldBlur`, and hides HUD clutter tagged `UIKit.HideWithPanel`. **Gotcha:** Always tween `BlurEffect.Size` with `Enum.EasingStyle.Quad`—using `Back` easing overshoots below `0`.
- **Theme-aware entrances without drift:** Cache `HomePosition` and `HomeRotation` attributes on first entrance so repeated opens never accumulate offset drift. Dispatch by `theme.motion.style`: `pop` (scale `0.85→1` `Back`), `stamp` (scale `1.15→1` `Linear`), `slam` (slide from `-0.6` X + `-8°` tilt `Back`), `flicker` (4 visibility toggles at `0.035 s` + scale settle), `slide` (`+0.04` Y `Quad`), or `fade` (`Sine`).
- **Hover and press safety:** Use separate `UIScale` children (`PressScale`, `HoverScale`, `OpenScale`) so animations never fight over one `Scale` property. Attach hover scaling only when `UserInputService.MouseEnabled` is true, because touch devices fire `MouseEnter` without a matching `MouseLeave`.
- **Commerce & promo wiring:** Store `ProductId` or `GamePassId` as attributes on offer cards (`0` = demo mode logging + toast; non-zero calls `MarketplaceService:PromptProductPurchase` / `PromptGamePassPurchase`). Pair with thin server stubs (`ProcessReceipt` with a `grant(player, productId)` hook, and a `RemoteFunction` validating promo codes).
- **Feedback helpers:**
  - `toast(stack, text, kind?, seconds?)` — falls back to `theme.color.bars.accent` if `kind` is not a valid bar color key (prevents nil crashes on custom kinds like `"success"`).
  - `countTo(label, from, to, seconds?, formatter?)` — smoothly interpolates currency/XP readouts through `formatCompact`.
  - `damage(layer, pos, amount, crit?)` — always uses a dark text outline (floats over 3D world), pops to `1.3x` (hit) or `1.8x` (crit), holds `0.25 s`, rises `6%` Y, and fades out over `0.7 s`.
  - `cooldown(slot, seconds)` — shrinks the `Cooldown` overlay height from `1` to `0` linearly.
  - `loading(gui, seconds, onDone?)` — drives loading progress; in production, launch from a `ReplicatedFirst` `LocalScript`, call `ReplicatedFirst:RemoveDefaultLoadingScreen()`, update progress from `ContentProvider:PreloadAsync(assets, callback)`, and offer a Skip button after a few seconds.

### Screen Zones, Touch, and Accessibility Rules

- **Screen zone discipline:**
  - *Top strip:* Leave clear for Roblox top bar (`ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets` on HUDs; `IgnoreGuiInset = true` + `ScreenInsets.None` only on full-screen loading/main-menu backdrops).
  - *Top-left / Top-center / Top-right:* Avatar/level/vitals on left, active objective center, currency & offers right.
  - *Left rail:* Compact `2x2` menu icon grid (tagged `UIKit.HideWithPanel`).
  - *Bottom-left (`35% W x 45% H`):* Keep completely empty of tappable controls on mobile (virtual thumbstick zone).
  - *Bottom-center / Bottom-right:* Vitals + ultimate banner + hotbar/move tiles bottom-center; round thumb-reach action buttons bottom-right.
  - *Top-right world area:* Non-blocking toast stack.
- **Touch targets and spacing:** Attach a `UISizeConstraint` with `MinSize = Vector2.new(44 * math.max(1, aspect), 44)` on icon buttons, toggles, and close buttons; keep at least `8 px` between adjacent tap targets.
- **Visual hierarchy and legibility:** One primary CTA per screen; reserve `danger` for close/destructive actions; put prices directly on the buy button; keep body text `>= 14 px` effective height on phones; maintain `>= 4.5:1` text contrast; never encode rarity or state by color alone (pair color with text/icon); outline text placed directly over the 3D world.
- **Rotation and clipping:** Any non-zero `Rotation` on a frame or its ancestor disables `ClipsDescendants`. Only apply stylistic tilt to non-scrolling popups and headers, never to `ScrollingFrame` containers.
- **Player accessibility APIs:** Bypass slams, flickers, and bounces when `GuiService.ReducedMotionEnabled` is true (snap directly to `Scale = 1, Visible = true`). Respect `GuiService.PreferredTransparency` (scale panel background transparency toward opaque) and `GuiService.PreferredTextSize`.

## Studio MCP Build Verify and Asset Pipeline

### MCP Build and Verification Loop

1. **Confirm place and install:** Identify the target place via `list_roblox_studios` / `get_studio_state`. Create parent folders (`ReplicatedStorage.UIKit.Themes`, `ServerStorage.UIKitDev`) with `execute_luau`, then write `ModuleScript` / `LocalScript` files via `multi_edit` (install `ReplicatedStorage.UIKit` before children; on updates, read with `script_read` and replace full source).
2. **Edit-time structural test (`KitCheck`):** Run via `execute_luau` (`Edit`) requiring `ReplicatedStorage.UIKit:Clone()` to bypass edit-time module caching. Verify every theme loads with no nil tokens, all builders create contract children, every `UIStroke` has `BaseThickness`, every `TextLabel` has `TextScaled` + `UITextSizeConstraint`, touch controls have `MinSize >= 44`, and `formatCompact` passes edge cases (`0`, `999.6→1K`, `999999→1M`, `-2500→-2.5K`).
3. **Chunked baking:** Build **one `ScreenGui` per `execute_luau` call** with `task.wait()` between batch screens so Studio stays responsive. Remove only prior `UIKitBuilt == true` GUIs, apply `rescaleStrokes`, and keep modal panels `Enabled = false` except during capture.
4. **Visual critique loop:** Compare 2–3 reference images beforehand for layout, stroke weight, and palette, then capture via `screen_capture` with a fixed camera, critique side-by-side, fix, and re-capture.
   - **Capture gotchas:** `screen_capture` times out if Studio is minimized or in the background—keep the window restored and focused. If the viewport paints solid white while `execute_luau` responds, Studio's renderer hung; save and restart Studio.
5. **Playtest verification (`MotionCheck`):** Call `start_stop_play`, wait for Client, and assert via `execute_luau`: panel open blurs world & hides `UIKit.HideWithPanel`, second panel closes first, 60-slot grid scrolls to `Slot60`, toggle/slider/tabs/toast/`countTo`/press/strokes pass with clean console output.
6. **Phone audit (`844x390` landscape):** Emulate phone viewport, rebuild strokes/grids, run the scan below via `execute_luau` + `screen_capture`, enlarge cramped targets or shorten overflowing text (never lower `MinTextSize` below `6`), then restore desktop.

```lua
-- Visible phone-viewport audit for StarterGui (run via execute_luau)
local issues = {}
local function isVisible(inst: Instance): boolean
	local cur: Instance? = inst
	while cur and not cur:IsA("ScreenGui") do
		if cur:IsA("GuiObject") and not cur.Visible then return false end
		cur = cur.Parent
	end
	return true
end
for _, gui in game:GetService("StarterGui"):GetChildren() do
	if gui:IsA("ScreenGui") and gui.Enabled then
		for _, d in gui:GetDescendants() do
			if d:IsA("GuiButton") and isVisible(d) and (d.AbsoluteSize.X < 44 or d.AbsoluteSize.Y < 44) then
				table.insert(issues, string.format("small %s (%dx%d)", d:GetFullName(), d.AbsoluteSize.X, d.AbsoluteSize.Y))
			elseif d:IsA("TextLabel") and isVisible(d) and not d.TextFits then
				table.insert(issues, "overflow " .. d:GetFullName())
			end
		end
	end
end
return if #issues == 0 then "0 problems" else table.concat(issues, "\n")
```

### Optional Textures, Icons, Packs, and Licensing

- **Tileable stud texture:** Generate a `128x128` RGBA white/grey raised stud on alpha (via `generate_texture` or local art) so `ImageColor3` tints it dynamically. Upload via `upload_image` and assign `theme.assets.studTile = "rbxassetid://<id>"`.
- **Style-matched 30-icon set:** Standardize 30 core icons (`coin`, `gem`, `cash`, `star`, `heart`, `bolt`, `shield`, `sword`, `skull`, `trophy`, `crown`, `gift`, `shop`, `backpack`, `gear`, `lock`, `unlock`, `key`, `potion`, `egg`, `rebirth`, `clover`, `dumbbell`, `scroll`, `book`, `clock`, `friends`, `ticket`, `codes`, `upgrade`) via `Icons.get(name, style)` with emoji fallback. Match look per theme: Stud Simulator (thick navy `#000034` ~14 px@256 cel outline, flat toon, 3/4 view), Battlegrounds (flat white silhouette + red accent), Kinetic Comic (red/black/white halftone cel), Cyber Holo (cyan/magenta emissive wire glow), Manga Ink (black ink + screentone + spot accent), Dark Fantasy (dark metal/bone + gold rim).
- **Distributable `.rbxm` packs:** Export a theme's catalog board (`UIKit_<Style>` folders) + runtime via `SerializationService:SerializeInstancesAsync` for drag-and-drop reuse.
- **Upload & licensing rules:** New uploads render blank until moderation finishes; group games need group-uploaded assets; uploads are public (never upload private art). Reference screenshots, mockups, and third-party icon packs belong to their creators (only Kenney contact sheets are CC0 1.0)—match layout/palette from scratch and verify licenses before shipping any third-party art.

## StyleSheet Design Systems and Visual Audits

### Nine-Layer System and Native Roblox `StyleSheet` API

Structure a maintainable UI design system into nine tokenised layers: **Colour roles** (`primary`, `secondary`, `premium`, `danger`, `gift`, `disabled`, `tab`), **Type scale** (`title 38`, `section 24`, `button 26`, `body 15–16`, `small 14`), **Spacing** (`4, 8, 12, 16, 24, 32`), **Radii** (`4` card, `10–12` button, `18` soft, `0.5` scale pill), **Strokes** (`3–3.5 px` panels; text `8–15%`, `<= 7%` heavy rounded), **Components**, **States**, **Motion**, and **Sound**.

Beyond Luau theme tables, Roblox ships native `StyleSheet`, `StyleRule` (tag/class selectors like `".PrimaryButton"` with `"$Token"` bindings), `StyleDerive` (token sheet inheritance), `StyleLink` (one sheet per tree), and `StyleQuery` (`"MaxSize"`, `"PreferredInput"`, intrinsic queries `@ViewportDisplaySizeSmall` and `@PreferredInputTouch`). Replace any legacy `Enum.Font.GothamBlack` references with `Font.fromName("Montserrat", Enum.FontWeight.Heavy)`.

```lua
--!strict
-- Native Roblox StyleSheet token derivation + CollectionService tag selector
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local tokens = Instance.new("StyleSheet")
tokens.Name = "Tokens"
tokens:SetAttribute("Primary", Color3.fromRGB(105, 225, 0))
tokens:SetAttribute("Outline", Color3.fromRGB(24, 30, 34))
tokens.Parent = ReplicatedStorage

local sheet = Instance.new("StyleSheet")
sheet.Name = "GameStyle"
local derive = Instance.new("StyleDerive")
derive.StyleSheet = tokens
derive.Parent = sheet
sheet.Parent = ReplicatedStorage

local rule = Instance.new("StyleRule")
rule.Selector = ".PrimaryButton"
rule:SetProperties({ BackgroundColor3 = "$Primary" })
rule.Parent = sheet
```

### Automated 6-Defect Audit and 5-Pressure-Screen Stress Test

Prevent style drift by using role painters with explicit opt-out attributes (`ThemeClaimOff`), storing `Pre*` backup attributes before sweeps, and running an automated layout/visual audit across `1920x1080`, `844x390`, and `667x375` that flags six recurring defects:
1. **`pocket`:** child clipped square inside a `UICorner` parent (`ClipsDescendants` ignores corner radius).
2. **`stroke2`:** stacked double `UIStroke` seams at touching child/parent edges.
3. **`radius`:** nested inner corner radius violating `innerRadius = outerRadius - insetGap`.
4. **`bleed`:** text or icons overhanging padded borders or safe margins.
5. **`uneven`:** asymmetric padding or sibling heights breaking the `4 px` spacing grid.
6. **`centre`:** visual content `> 1 px` off-centre (allow an explicit `OpticalOffset` attribute for deliberate `1 px` descender lifts).

When writing a visual brief for a custom style, name **one** primary direction (if mixing two, declare which owns palette and which owns geometry), collect `3–5` references with Take/Leave notes, and stress-test the palette on **five pressure screens at phone size**: (1) **Density** (`30+`-item inventory/leaderboard), (2) **Reading** (settings/dialogue), (3) **Action** (shop card/claim CTA), (4) **Overlay** (HUD over bright/busy 3D scenes), and (5) **Moment** (reward popup/loading). Density and Reading decide shippability; remember Roblox has no GUI background blur, so fake frosted styles with near-opaque light surfaces (`BackgroundTransparency <= 0.15`) + soft gradients, and set `ImageLabel.ResampleMode = Enum.ResamplerMode.Pixelated` with integer scaling for pixel-art UI.

## Ink-and-Candy Kit Tokens and Glossy Icon Craft

### Ink-and-Candy Cartoon/Simulator Architecture

For bright toy-like simulator menus, anchor every screen on a single calm dark violet panel canvas (`#2D2852`) so white (`#FFFFFF`, `13.7:1`), body (`#D6D0F5`, `9.2:1`), and caption (`#B0A9DD`, `6.2:1`) text retain high contrast everywhere, while pushing each menu's signature colour into an inset header slab and subtle diagonal backdrop bands (a single `Rotation = 32` `UIGradient` alternating `1.0` and `0.9` transparency across `13` keypoints—zero uploaded textures needed).

- **Tactile bevel-slab rule:** Every interactive control is built as a dark-outlined (`#160F2B`) bottom lip supporting a 3-stop vertical gradient face (`top`, `55%` midpoint at `45%` height, `bottom`); pressing sinks the face by `lip - 2 px` (`6 px` lip on `56`-unit buttons) and scales a centre-anchored `Fx` `UIScale` to `0.96` (`0.05 s Quad Out`, releasing `0.16 s Back Out`). Flat shapes are never pressable.
- **Strict focal hierarchy and CVD safety:** Permit **one** green primary CTA (`#7BF5A6 -> #25C773`, lip `#12804A`) per screen, and keep `#160F2B` text `UIStroke` (`~9–10%` of size, `Round` joins) on bright green/gold faces where bare white drops to `~2.2:1` while dark ink holds `8.3–10.2:1`. Separate button states by Oklab lightness plus text/icon—not hue alone (`done`: pale `#ECE9FA -> #C4BEE0` with dark `#2D2852` text `7.7:1` and tick; `locked`: dark `#4F4980 -> #3A3466` with muted `#B3ACDB` text `5.3:1` and lock glyph, Oklab `L = 0.36` vs `0.73` for active).
- **Menu header accents:** Differentiate menus by header slab hue while keeping the canvas constant: Shop (Tangerine `#FFB54D -> #FF7B22`), Codes (Lagoon `#5DEBDB -> #18B5C6`), Rebirth (Orchid `#CF9BFF -> #9257F2`), Settings (Denim `#86AEFF -> #4F7BEA`), Daily Rewards (Bubblegum `#FF9ACD -> #F25AA2`), Neutral (Lilac `#9C94DB -> #6E66B3`).
- **Nested radii & touch-floor math:** Follow `innerRadius = outerRadius - gap` (e.g. `22 px` panel radius minus `8 px` header inset = `14 px` header radius; cards `14`, buttons `12`, inputs `10`). Author in design units (`>= 15` minimum text size, `>= 52` minimum hit box with invisible hit pads extending smaller art, `>= 8` gap) inside a `CoreUISafeInsets` layer (`DisplayOrder 41`) above a `ScreenInsets.None` dimmer (`DisplayOrder 40`). Clamp touch scale with a `44 / 52 = 0.846` floor (`15 * 0.846 = 12.7 px` drawn text); when the floor exceeds viewport fit, shrink the window slot to `available / scale` and let the body `ScrollingFrame` scroll. Keep `Fit` `UIScale` on the outer slot and `Motion` `UIScale` (`0.86 -> 1` in `0.22 s Back Out`) on the inner panel so scaling and animation never collide.
- **Empty-by-default icon registry:** Ship an icon registry with drawn geometric fallbacks (circle, `0.28`-corner rounded square, or `45°`-rotated `68%` diamond with `2.5 px` ink outline and glyph) so menus work cleanly before art is uploaded; pause looping sunburst (`16 s` linear turn), claim-glow (`0.8 s Sine`), and arrow-nudge (`±3 px`, `0.6 s`) tweens whenever a window closes or `ReducedMotionEnabled` is active.

### Hard-Candy Glossy Icon Recipe and Icon Pack Licensing

When generating (`generate_texture`) or commissioning chunky cartoon UI icons, enforce a consistent carved-solid look readable down to `32 px`:
- **Silhouette & outline:** One bold rounded shape tilted `15–25°`, filling `~75%` of the tile, enclosed by a uniform dark-navy ink outline (`~#1C2440`, `6–8%` of icon width—never thin, never pure black).
- **Crisp two-tone split & specular shine:** Consistent **top-left** light across the entire set. Split body cleanly along the main ridge into a bright lit facet and a cool shaded facet (no blurry generic gradients). Add a pure-white tapering specular band just inside the lit outline fading out halfway (hard inner edge + soft tail = gloss; all-soft reads matte, all-hard reads flat cel), a tiny white tip glint, a faint lighter bounce rim on the shade edge, and at most a subtle low-opacity ink drop shadow (no outer glow).
- **Icon hygiene & licensing:** Pick **one** icon finish per screen (never mix flat and glossy icons). Upload your own verified assets via `upload_image` rather than pasting random IDs found online. Ship only original or clearly licensed packs (for example CC0 rank/key icon sets); treat unlicensed reference folders strictly as visual study material.


## Additional Art-Direction Archetypes and Look-Motion Split

In addition to the 6 core genre themes, three cross-genre GUI aesthetics keep silhouettes distinct from default glossy panels:

- **Paper pixel:** smooth warm watercolor paper + deep indigo ink/glass, with tiny stepped pixel nicks **strictly on icon silhouettes** while keeping typography and interiors crisp and smooth.
- **Minimal fantasy:** light ivory silk + deep jade enamel + engraved thin brass orbital arcs leading the eye toward the active selection (clean, luminous alternative to heavy gothic dark fantasy).
- **Futuristic ticket-cut:** prismatic translucent glass + fine diamond lattice scaled to `1/5` of the panel's short edge + chamfered ticket-cut silhouettes.
- **Keep Look and Motion orthogonal:** never hard-code one motion style inside a skin preset. Test combinations in `$ZENITH_MOON_ROBLOX_DEV/assets/gui_lab.html` before wiring Studio `ScreenGui`s.
