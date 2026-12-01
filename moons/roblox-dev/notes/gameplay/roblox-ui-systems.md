---
title: Roblox UI Systems reference
---

<!-- tldr:start -->
Production Roblox UI/UX reference: StarterGui/PlayerGui lifecycle and ResetOnSpawn policy, Explorer-first hierarchy and anti-bloat visual quality gates, UDim2/AnchorPoint/UIListLayout Flex/UIFlexItem/AutomaticCanvasSize responsive reflow, CoreUISafeInsets and GuiService:GetInsetArea, GuiButton.Activated, gamepad SelectedObject and SelectionGroup modal traps, screen state stacks, event-driven HUDs, ReducedMotionEnabled, and localization-safe layout.
<!-- tldr:end -->

## ScreenGui Lifecycle and Authoring

`StarterGui` holds authored templates cloned into each player's `PlayerGui`. Set `ScreenGui.ResetOnSpawn = false` for persistent HUDs, inventories, and menus so respawning does not wipe UI state or break controller references; if a screen resets on spawn, re-bind cleanly via `PlayerGui.ChildAdded` and disconnect old listeners.

### Recommended Hierarchy

```text
StarterGui
└── InventoryGui (ScreenGui; ResetOnSpawn = false; ScreenInsets = CoreUISafeInsets)
    ├── Root (CanvasGroup or Frame)
    │   ├── Header
    │   ├── Body
    │   │   ├── CategoryBar (Frame + UIListLayout)
    │   │   ├── ItemGrid (ScrollingFrame + UIPadding + UIGridLayout)
    │   │   └── DetailPane
    │   └── Footer
    └── InventoryClient (LocalScript)
ReplicatedStorage
└── UI
    ├── Theme (ModuleScript: palette, typography, spacing tokens)
    └── Components (reusable row/slot templates)
```

Name instances by functional role (`Header`, `DetailPane`, `PrimaryAction`), never by temporary color or pixel coordinates.

### Visual Quality Gates

- Drive visual hierarchy with size, weight, spacing, contrast, and grouping before adding effects.
- Define a small spacing scale (e.g. `4 / 8 / 12 / 16 / 24 px`) and text roles (`Title`, `Section`, `Body`, `Meta`) in a shared `Theme` module.
- Differentiate button tiers visually: primary, secondary, quiet, destructive, selected, hover, pressed, and disabled—never make every action look identical.
- Avoid nested card-inside-card frames, universal pill corners on every frame, random gradients/neon strokes, excessive blur/transparency, oversized headers, and decorative idle animations.

## Responsive UDim2 and Flex Layouts

Never place HUD or menu items with fixed desktop pixel coordinates. Anchor edge-owned groups to their edge (`AnchorPoint` matches `Position`, e.g., bottom-right uses `AnchorPoint = (1, 1)` and `Position = UDim2.new(1, -16, 1, -16)`) and let layout instances flow siblings.

| Requirement | Roblox Primitive | Key Settings |
|---|---|---|
| 1D row or column | `UIListLayout` | `FillDirection`, `Padding`, `HorizontalFlex`/`VerticalFlex`, `ItemLineAlignment` |
| Single item fills spare space | `UIFlexItem` (child of item) | `FlexMode = Enum.UIFlexMode.Fill` / `Grow` / `Shrink` |
| Uniform multi-column grid | `UIGridLayout` | `CellSize`, `CellPadding`, recomputed at breakpoints |
| Scrollable content | `ScrollingFrame` | `AutomaticCanvasSize = Enum.AutomaticSize.Y`, `CanvasSize = UDim2.fromOffset(0, 0)` |
| Inner margins | `UIPadding` | Consistent token offsets; subtract in manual column width math |
| Bounds & typography caps | `UISizeConstraint`, `UIAspectRatioConstraint`, `UITextSizeConstraint` | Guard ultrawide/mobile extremes rather than one global `UIScale` |

### Breakpoint Reflow by `AbsoluteSize`

Choose breakpoints where the composition stops being usable—never branch on device brand names. On narrow viewports, switch a sidebar + grid + detail split into a horizontal category strip, full-width grid, and separate detail view:

```lua
--!strict
local BREAKPOINT_PX = 700

local function updateLayout(root: GuiObject, catList: Frame, gridScroll: ScrollingFrame, details: GuiObject)
	local narrow = root.AbsoluteSize.X < BREAKPOINT_PX
	local list = catList:FindFirstChildOfClass("UIListLayout")
	if list then
		list.FillDirection = if narrow then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical
	end
	details.Visible = not narrow

	local grid = gridScroll:FindFirstChildOfClass("UIGridLayout")
	local pad = gridScroll:FindFirstChildOfClass("UIPadding")
	if grid then
		local w = gridScroll.AbsoluteSize.X
		local cols = if w < 520 then 2 elseif w < 820 then 3 else 4
		local gap = 12
		local padX = if pad then pad.PaddingLeft.Offset + pad.PaddingRight.Offset else 0
		local cellW = math.max(72, math.floor((w - padX - gap * (cols - 1)) / cols))
		grid.CellSize = UDim2.fromOffset(cellW, 112)
		grid.CellPadding = UDim2.fromOffset(gap, gap)
	end
end
```

For equal-width tab bars or flexible slider tracks, prefer `UIListLayout.HorizontalFlex = Enum.UIFlexAlignment.Fill` and child `UIFlexItem` over manual `AbsoluteSize` math.

## Safe Insets Input and Gamepad Focus

- **Safe areas:** Keep `ScreenGui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets` on interactive UI so topbars, camera notches, and TV overscan never clip buttons. Read exact bounds with `GuiService:GetInsetArea(Enum.ScreenInsets.CoreUISafeInsets)` or `GuiService.TopbarInset` when custom positioning is required. On touch devices, leave bottom-left (thumbstick) and bottom-right (jump) corners clear and hide keyboard/gamepad prompts.
- **Unified activation:** Connect `GuiButton.Activated` instead of separate mouse/touch events; it handles mouse click, touch tap, and gamepad confirm uniformly. Make touch hit targets comfortably large (`>= 44–48 px`) with non-overlapping bounds.
- **Gamepad selection & modal focus traps:** Wait one `RenderStepped` after showing a screen before setting `GuiService.SelectedObject` to the first safe (non-destructive) control, and avoid forcing selection on touch-first sessions. Assign explicit `NextSelectionUp/Down/Left/Right` wherever grids or sidebars are ambiguous.
- **Modal trap (modern API):** Set `modalRoot.SelectionGroup = true` and `SelectionBehaviorUp/Down/Left/Right = Enum.SelectionBehavior.Stop` on the modal container; store the previous `GuiService.SelectedObject` before opening and restore it on close. Do **not** use deprecated `GuiService:AddSelectionParent()`, `AddSelectionTuple()`, or `RemoveSelectionGroup()`.
- **Screen-level shortcuts:** Use `InputContext`/`InputAction`/`InputBinding` (enabled with higher `Priority` and `Sink` while the menu is open) or `ContextActionService:BindAction` / `UnbindAction` for Back/Close/Tab shortcuts.

## Screen Stacks Event HUDs and Accessibility

### Menu Screen Stack

Manage overlays (HUD -> Pause -> Settings -> Confirm Dialog) with a push/pop stack instead of tangled `isPaused`/`inSettings` booleans:

```lua
--!strict
type ScreenEntry = { root: GuiObject, defaultFocus: GuiObject?, prevFocus: GuiObject? }
local GuiService = game:GetService("GuiService")
local stack: { ScreenEntry } = {}

local function pushScreen(root: GuiObject, defaultFocus: GuiObject?)
	local prev = GuiService.SelectedObject
	if #stack > 0 then
		stack[#stack].root.Visible = false
	end
	table.insert(stack, { root = root, defaultFocus = defaultFocus, prevFocus = prev })
	root.Visible = true
	if defaultFocus then
		task.defer(function()
			if root.Visible then GuiService.SelectedObject = defaultFocus end
		end)
	end
end

local function popScreen()
	local top = table.remove(stack)
	if not top then return end
	top.root.Visible = false
	local nextTop = stack[#stack]
	if nextTop then
		nextTop.root.Visible = true
		GuiService.SelectedObject = top.prevFocus or nextTop.defaultFocus
	else
		GuiService.SelectedObject = nil
	end
end
```

### Event-Driven HUD, Reduced Motion, and Localization

- **Event-driven updates:** Connect to `Humanoid.HealthChanged`, `Instance:GetAttributeChangedSignal`, or `RemoteEvent.OnClientEvent`—never poll HUD bars inside `RenderStepped`.
- **Restrained, cancelable motion:** Animate state transitions on one parent `CanvasGroup` (`GroupTransparency`), cancel in-flight tweens before starting a new one, and check `GuiService.ReducedMotionEnabled` (snap opacity or skip spatial slide when enabled). Never gate authoritative logic on tween completion.
- **Accessibility & localization:** Never convey state with color alone (add icon/shape/text); size containers with `AutomaticSize` + `UITextSizeConstraint` so longer translations (e.g. German ~30% longer) never clip; test across desktop, narrow mobile portrait, mobile landscape, tablet, and console/gamepad with empty, full, and overflow data.

## UI and GUI Motion Patterns

### Toolbox and Core Motion Patterns
- Prefer engine **`TweenService:Create(obj, TweenInfo, goals)`** over per-frame Lua loops (looping tweens with `repeatCount = -1, reverses = true` cost zero Lua CPU). `TweenService` easing directions are intuitive (`In` = slow start; unlike legacy keyframe `Cubic`). Never create `Tween` objects per frame.
- **Pattern 1 — Center pop (`UIScale`, never `Size`):** Tweening `Size` inside `UIListLayout`/`UIGridLayout` forces sibling re-layout every frame and refits `TextScaled` text. Attach a `UIScale` and animate `0.6 -> 1.05 -> 1` (`Back Out`, `0.25–0.35 s`; pop-out `0.25 s` `Back In` to `0`). Scale about `AnchorPoint (0.5, 0.5)` (or a centered inner content frame inside layout slots) so elements do not slide from top-left. Multiply by a stored `BaseScale` attribute so pops do not erase global phone scaling.
- **Pattern 2 — Shine sweep (`UIGradient.Offset`):** Narrow bright band in `Transparency` sequence rotated `20–30 deg`, tweened `Offset (-1, 0) -> (1, 0)` with `Sine InOut`. Cadence scales with importance: toast every `1.6 s`, weapon card `3.4 s`, idle goal card `7 s`.
- **Pattern 3 — Idle life & cards:** Capture rest pose before animating and ease back (`0.2 s Quad`) on turn-off; stagger periods across sibling pieces so composites do not visibly repeat (e.g., front die `+-12 deg`, back die `+-9 deg` slower, status dot `22 -> 27 px` in `0.45 s`, glow ring `0.9 s`). For rich hero cards/menus, use **one loop per screen connected on open and disconnected on close**—never run loops while hidden.
- **Pattern 4 — Interruptible UI springs:** For rapid hover/leave, drag follow, or retargeted currency counters, use a substepped semi-implicit Euler spring (`120 Hz`, `w = 2*pi*freq`):
```lua
local function stepSpring(s: { x: number, v: number, target: number, freq: number, zeta: number }, dt: number)
	local w = 2 * math.pi * s.freq
	local steps = math.max(1, math.ceil(dt / (1 / 120)))
	local h = dt / steps
	for _ = 1, steps do
		s.v += (-w * w * (s.x - s.target) - 2 * s.zeta * w * s.v) * h
		s.x += s.v * h
	end
end
```
  Baselines: hovers `3–6 Hz / zeta 0.5–0.8`, number counters `2–3 Hz / zeta 1.0`. Retarget counters from current value instead of queueing tweens.
- **Pattern 5 — Flipbooks:** Step `ImageLabel.ImageRectOffset` with `ImageRectSize = cell` on `<= 1024 px` sheets (e.g. `4x4` = `256 px` frames). For world particles use `ParticleEmitter.FlipbookLayout`/`FlipbookMode`/`FlipbookFramerate`/`FlipbookBlendFrames` (`4x4` greyscale tinted per element).

### Production Gotchas, Budgets, and Accessibility
- **ViewportFrame & rounding traps:** A `UIGradient` placed on a `ViewportFrame` tints the 3D model inside it—place gradients on a backdrop frame behind it. `ClipsDescendants` ignores `UICorner`—use a `CanvasGroup` to clip rounded children or fade stacked transparencies cleanly (`CanvasGroup.GroupTransparency`), keeping only `1–2` visible at once and avoiding nested `CanvasGroup`s (each allocates a render target). Derive nested inner corner radius as `outerRadius - inset`.
- **Input, scale, and localization:** Never delay clickability until an open pop finishes, and stop eating input immediately when closing (cancel running tween on rapid toggle). Cap motion budget per screen: one hero panel pop + short `20–40 ms` child stagger (landing within `0.3 s`); animate only the container and first visible rows in `200+`-item inventories. Use `TextLabel.MaxVisibleGraphemes` (never `string.sub`) for text reveals so RTL and emoji clusters never split. Slide gamepad `GuiService.SelectedObject` highlights in `< 0.1 s` or snap.
- **Reduced motion (`GuiService.ReducedMotionEnabled`):** Remove decorative loops, scaling, bounces, slides, and per-letter toast animations, while keeping clear state/color changes and short fades. Also respect `GuiService.PreferredTransparency`.

## UI Debounce Animation List and Scaler Recipes

### Debounced Presses, Cancel-Safe Tweens, and Attribute Binding

- **Debounced `Activated` wrapper (`onPress`):** Wrap `GuiButton.Activated` with a `0.25 s` `os.clock()` guard (works cleanly across mouse, touch, and gamepad) to stop double-tap remote bursts.
- **Cancel-safe `UIScale` panel tween (`makePanel`):** Tween a child `UIScale.Scale` between `0.9 -> 1` on open and `1 -> 0.9` on close, cancelling any in-flight tween first. **Critical gotcha:** `Tween.Completed` fires with `Enum.PlaybackState.Cancelled` as well as `Completed`—only set `panel.Visible = false` when `state == Enum.PlaybackState.Completed` so a rapid reopen never gets hidden by the cancelled close tween.
- **Attribute-to-label binding (`bindAttribute`):** Connect `inst:GetAttributeChangedSignal(name)` AND immediately render current state. While the attribute is `nil` (loading), display a neutral placeholder (`"..."` or `"--"`) instead of `"0"` so players never think their currency was wiped.

### Dynamic Lists, Viewport Scaler, Press Feedback, and CoreGui

- **Template-cloned `ScrollingFrame` list (`renderList`):** Keep an invisible `Template` frame inside the list (outside layout or `Visible = false`), destroy only previously cloned rows (skipping `UIListLayout`/`UIGridLayout`/`UIPadding` and `Template`), set `LayoutOrder = i`, clone, populate, and parent.
- **Dynamic `ViewportSize` `UIScale` (`attachScaler`):** Attach a `UIScale` to the root `ScreenGui` container computing `math.clamp(math.min(vp.X / baseW, vp.Y / baseH), minScale, maxScale)` on `camera:GetPropertyChangedSignal("ViewportSize")` AND re-hook on `workspace:GetPropertyChangedSignal("CurrentCamera")` so camera replacements don't freeze UI scaling.
- **Cross-platform press feedback (`addPressFeedback`):** Tween child `UIScale` to `0.92` on `MouseButton1Down` (mouse/touch), restore to `1.0` on `MouseButton1Up`/`MouseLeave`, and bump to `1.05` on `SelectionGained` (restore on `SelectionLost`) for gamepad focus polish.
- **Disabling CoreGui safely:** Wrap `StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)` in `pcall` (note: disabling the default Backpack hides the hotbar AND disables default `1–9` tool equip keybinds—implement your own equip keys if you keep tools).

## AlwaysOnTop AutoLocalize BillboardGui and Color3

- **`AlwaysOnTop` rules:** Setting `AlwaysOnTop = true` on `BillboardGui`, `SurfaceGui`, or `HandleAdornment` draws through 3D walls—leaving it enabled on enemy nametags or `Highlight`s creates an unintended wallhack (use occluded defaults or explicit LOS checks). For stacked ground AoE telegraphs, keep `AlwaysOnTop = false` and separate layers vertically by `~0.012` studs to prevent z-fighting.
- **`AutoLocalize` inheritance:** `AutoLocalize` applies to `GuiBase2d`, `Decal`, `ProximityPrompt`, and `AudioTextToSpeech` and inherits downward (`false` on a container disables descendants unless overridden). Set `AutoLocalize = false` on dynamic labels (player names, timers, counters, `"Gems: 1,240"`) so runtime strings do not pollute localization tables.
- **`BillboardGui` defaults & damage numbers:** `BillboardGui.MaxDistance` defaults to `inf` (`0`), whereas `SurfaceGui.MaxDistance` defaults to `1000` studs. Always set explicit `MaxDistance` on world-space tags. For floating damage numbers, pool `BillboardGui` instances with `Offset` sizing and tween `StudsOffsetWorldSpace` upward while fading.
- **`Color3` & `CanvasGroup` details:** `Color3` stores float32 channels internally even though Properties displays `0–255` ints (`Color3.fromRGB` preserves exact equality for comparisons). Reference `StyleSheet` color tokens via `"$TokenName"`. For HSV hue sweeps, convert via `Color3:ToHSV()`, interpolate shortest-arc wrapping at `1`, and rebuild with `Color3.fromHSV`. For rotated UI clipping (e.g., rotating minimaps), clip inside a `CanvasGroup` window, rotate the inner frame, and counter-rotate upright icons (budget texture memory per `CanvasGroup`).

## GuiObject Input Signals and Viewport Preferences

### `GuiButton.Activated` vs `MouseButton1Click` and `InputBegan`

- **Use `Activated`, not `MouseButton1Click`:** `MouseButton1Click` is mouse-specific in intent and breaks clean cross-platform behavior; connect menu and store buttons to `GuiButton.Activated` so mouse, touch, and gamepad selection work uniformly.
- **Press-responsive gameplay buttons:** For latency-sensitive combat/movement buttons (attack, jump, ability), react on press rather than release:
  - Under the **Input Action System (IAS)**, bind the touch `InputBinding.UIButton` property directly to your `GuiButton` so pressing it drives the same `InputAction` as keyboard/gamepad.
  - On custom/`ContextActionService` buttons, connect `GuiObject.InputBegan` / `InputEnded` (checking `Enum.UserInputState.Begin`) to the same handler keyboard input uses.
- **Mouse wheel gotcha:** `InputBegan` does **not** capture mouse wheel scrolling—listen to `InputChanged` (`Enum.UserInputType.MouseWheel`) instead.

### `Frame` Modal Backdrops and Sprite Frame Data

- **Modal click-through bug:** A plain `Frame` used as a modal backdrop does **not** swallow pointer input—clicks pass straight through into the 3D world. Set `Active = true` (or use an auto-button-color-disabled `TextButton` blocker) on modal dimmers.
- **Clean layout and naming:** Use `UIListLayout`/`UIGridLayout` (auto layout) and semantic layer names instead of hand-placed rows and generic names (`"Frame 427"`).
- **Sprite-sheet frame tables:** When exporting sprite-sheet metadata from art tools into a committed Luau module, store per-frame durations in **seconds** and validate on load that no frame has zero width or height.

### `GuiService` Client Preferences and Display Size

`GuiService` is a strictly client-side service (not created by scripts, never replicated):
- **Honor all three `GuiService` accessibility preferences** and listen for live changes. In particular, when `GuiService.ReducedMotionEnabled` is `true`, snap typewriter dialogue lines and screen transitions immediately instead of animating them.
- **Physical screen tier:** Read `GuiService.ViewportDisplaySize` (`Small`, `Medium`, or `Large`) to gauge physical rendering size when scaling text and dense HUD layouts.

## ScrollingFrame SurfaceGui ViewportFrame and Display Sizing

### `ScrollingFrame`

- `ScrollingFrame` only renders under a client `ScreenGui`, `SurfaceGui`, or `BillboardGui`, always clips its descendants, and grows its scrollable canvas (not the frame itself) when `AutomaticCanvasSize` is enabled.
- **Fixed header + scrolling body:** Size the `ScrollingFrame` to `UDim2.new(1, 0, 1, -headerHeight)` below a non-scrolling header frame.
- **Input conflicts:** Built-in `ScrollingFrame` scrolling collides with `UIPageLayout` touch swipes and mouse-wheel paging—avoid nesting scrollable lists inside swipe-paged containers without explicit input routing.
- **Drag-and-drop auto-scroll:** When dragging inventory ghosts near the top or bottom edge of a long `ScrollingFrame`, auto-scroll by a few pixels per frame scaled by how deep the pointer sits inside the edge zone.

### `SurfaceGui`

- **Texture memory budget:** Every `SurfaceGui` allocates a render target sized by `face size (studs) * PixelsPerStud`—compute and cap total canvas pixel area before shipping.
- **Interactive and per-player screens:** Never place clickable buttons on a `SurfaceGui` parented directly in `Workspace`. For interactive terminals or per-player stats, parent the `SurfaceGui` inside `PlayerGui` (or create it locally) and set `SurfaceGui.Adornee` to the world `BasePart`.
- **In-world 2D pixel art:** A `SurfaceGui` hosting an `ImageLabel` with `ResampleMode = Pixelated` preserves sharp pixel art for diegetic arcade cabinets, lockpicking bars, fishing reels, or in-game phones.

### `ViewportFrame`, `ViewportDisplaySize`, and `ViewportSize`

- **`ViewportFrame` cost:** Never place a `ViewportFrame` inside every inventory slot (`60` slots = `60` extra 3D scene renders per frame). Pre-render static icons for grids and reserve `ViewportFrame` for one hero preview or a single full-screen first-person viewmodel (which can never clip through world walls).
- **Animating inside a `ViewportFrame`:** A rig only animates inside a `ViewportFrame` if it is parented under a **`WorldModel`** inside that `ViewportFrame` (which adds simulation cost).
- **`GuiService.ViewportDisplaySize`:** Replaces deprecated `GuiService:IsTenFootInterface()`. Listen with `GetPropertyChangedSignal("ViewportDisplaySize")` because it can change at runtime; treat `ViewportDisplaySize.Large` paired with gamepad input as ten-foot TV UI viewed from `2–3 m`.
- **`Camera.ViewportSize`:** Reported in safe-area UI offset units, **not** native physical pixels. Cameras other than `workspace.CurrentCamera` (such as a `ViewportFrame`'s camera) initialize with `ViewportSize = Vector2.new(1, 1)`. Under Server Authority, read `Player:GetCameraState()` for client-to-server synced `CFrame`, `FieldOfView`, and `ViewportSize`.

## TopbarInset UDim2 UIScale UIStroke ZIndex Reduced Motion and Tweens

### `TopbarInset`, `UDim2`, `UIScale`, `UIStroke`, and `ZIndex`

- **`GuiService.TopbarInset`:** Changes at runtime (health visibility, `SetCoreGuiEnabled`, Roblox control updates). Never cache it once at startup—subscribe with `GuiService:GetPropertyChangedSignal("TopbarInset")` or rely on `ScreenGui.ScreenInsets`.
- **`UDim2` conventions:** Prefer `UDim2.fromScale(x, y)` and `UDim2.fromOffset(x, y)` for readability. Inside a `BillboardGui`, Scale represents **world studs** (`UDim2.fromScale(4, 1)` is `4 x 1` studs and shrinks naturally with camera distance). For Studio plugin DockWidgets, use fixed pixel row heights (`24–28 px`) and scale widths (`UDim2.new(1, -padding, 0, height)`). Drop a temporary translucent `UDim2.fromScale(1, 1)` debug frame into a `ScreenGui` to visualize the exact safe area it owns.
- **`UIScale`:** Scales both Scale and Offset children together, but does **not** shift an edge-anchored element away from screen edges.
  - Never use a single unclamped global `UIScale` (phone text shrinks to unreadable pixels), and never attach **two `UIScale`s** to the same object (device scale and hover/pop animation fight). Combine device base scale and player UI scale preference inside one clamped `UIScale` controller.
  - Inside `UIListLayout`/`UIGridLayout`, animate button pops with a child `UIScale` rather than tweening `Size` so adjacent list items never jiggle.
- **`UIStroke`:** `ApplyStrokeMode` defaults to `Contextual` (outlines text glyphs; `Border` outlines the box centered on the border). Set `StrokeSizingMode = Enum.StrokeSizingMode.ScaledSize` so thickness scales proportionally with text size, pick the ratio once, and never animate `UIStroke.Thickness` on text. On heavy rounded fonts like Fredoka One, keep stroke ratio **`<= ~7%`** so inner counters in `0`, `a`, and `e` do not plug shut.
- **`ZIndex`:** Never crosses `ScreenGui` boundaries—a `ZIndex = 10000` frame inside a `DisplayOrder = 0` `ScreenGui` still draws underneath everything in a `DisplayOrder = 1` `ScreenGui`. Never raise a child's `ZIndex` when an ancestor's `ZIndex` is what sits behind. Use `ZIndexBehavior = Enum.ZIndexBehavior.Sibling` (children draw over parents, siblings sort by `ZIndex`) and leave numeric gaps in your documented layer table.

### `Reduced Motion`, `Tween`, and `TweenService`

- **Three-way Reduced Motion & separate flash toggle:** Because `GuiService.ReducedMotionEnabled` is binary while player sensitivity varies, expose a three-way option (**Follow Roblox setting / On / Off**), keep a **separate "Flashes" toggle**, and apply a `0–100%` screen-shake slider at the camera sum point (defaulting low when reduced motion is active). In UI motion wrappers (`Motion.to`), return `nil` when reduced motion leaves no non-motion properties to animate.
- **`Tween` & `TweenService`:** `Tween.PlaybackState` is `NotReplicated`, and a `Tween`'s `TweenInfo`/goal table is fixed once created—create tweens on events, never per frame. `Tween:Cancel()` halts the property where it currently stands (it does not snap back). For menu blur, tween `BlurEffect.Size` from `0` to `12–20` on open and pop it off on close. Because `TweenService` lacks spring easing and restarts awkwardly on rapid hover/un-hover interruptions, use critically damped springs for interruptible UI motion. Verify exact easing shapes with `TweenService:GetValue`, and rewrite legacy `Cubic` keys from third-party animation tools to **`CubicV2`** so In/Out/InOut directions match `TweenService`.

## WCAG Luminance Contrast and Dual-ScreenGui Safe Areas

### WCAG Contrast Verification for `Color3`

Meet WCAG 2.x contrast ratios (**`>= 4.5:1`** normal text, **`>= 3.0:1`** large text and essential icons; scale `1:1` to `21:1`). Busy 3D worlds behind HUD labels require a dark panel backing or `UIStroke`; remember `BackgroundTransparency` or `TextTransparency` blends into the background and drops real contrast (e.g., `0.3` white over mid-grey fails `4.5:1`). Disabled/locked labels still need legibility, and rarity/team/status must never rely on hue alone.

```lua
--!strict
local function channel(v: number): number
	return if v <= 0.03928 then v / 12.92 else ((v + 0.055) / 1.055) ^ 2.4
end

local function luminance(c: Color3): number
	return 0.2126 * channel(c.R) + 0.7152 * channel(c.G) + 0.0722 * channel(c.B)
end

local function contrastRatio(a: Color3, b: Color3): number
	local l1, l2 = luminance(a), luminance(b)
	return (math.max(l1, l2) + 0.05) / (math.min(l1, l2) + 0.05)
end
```

### Dual-`ScreenGui` Safe-Area Pattern

Use `ScreenGui.ScreenInsets` intentionally rather than manually padding around notches:
- `CoreUISafeInsets`: clears both Roblox's top bar and device notches/rounded corners/home bar (use for all interactive HUD/menus).
- `DeviceSafeInsets`: clears hardware cutouts only.
- `TopbarSafeInsets`: clears Roblox top bar only (`GuiService:GetGuiInset()` exposes top-bar offset).
- `None`: edge-to-edge full screen.

Split overlays into **two `ScreenGui`s**: one set to `ScreenInsets = Enum.ScreenInsets.None` for full-screen dimmers/backdrops, and one set to `CoreUISafeInsets` for buttons and text. Keep interactive controls inside mobile thumb reach while clearing default bottom-corner thumbstick/jump regions, and test **both** landscape orientations on a physical notched phone.

## Announcements Shared Close Headers and UIStroke Ratios

### Centre-Screen Announcements That Stay Centred

Never position centre banners with `UDim2.fromOffset(lane.AbsoluteSize.X / 2, y)`—measuring another container, measuring before layout/rotation, or leaving `AnchorPoint` at `(0, 0)` shifts text off-centre.

- **Geometry:** Parent to a full-screen frame in its own `ScreenGui`; set `AnchorPoint = Vector2.new(0.5, 0.5)` and `Position = UDim2.fromScale(0.5, 0.28)` (`0.25–0.30`, safely below `GuiService.TopbarInset`).
- **Single queue owner:** Route all major banners through one `Announcer` module (`MAX_QUEUE = 4`, drop lowest-priority tail). Deduplicate/merge identical `key` or `text`, fade in `0.15 s` / hold `2.0 s` / fade out `0.20 s`, and compress hold to `1.2 s` when `> 2` messages wait. Send minor reward pickups to a side toast lane, not the centre banner.

### Shared Close Buttons and Headers Across Many Screens

Standardize every modal panel's `X` button with one shared helper rather than hand-sizing per screen:

- **Relative square sizing & overhang:** Set `SizeConstraint = Enum.SizeConstraint.RelativeYY`, `Size = UDim2.fromScale(1.1, 1.1)` (`1.1x` header height), `AnchorPoint = Vector2.new(1, 1)` at the header's bottom-right. Apply a `12%` right overhang (`OVERHANG = 0.12`) via `UDim2.new(1, math.round(header.AbsoluteSize.Y * 1.1 * 0.12), 1, 0)`, recomputed on `header:GetPropertyChangedSignal("AbsoluteSize")`.
- **`ClipsDescendants` & `ZIndex` traps:** Setting `ClipsDescendants = true` on a header or outer panel both visually slices the overhanging `X` AND kills clicks/taps on the clipped strip. Move `ClipsDescendants = true` to the inner content frame only, never parent the close button inside a `ScrollingFrame` (always clips), and raise `ZIndex` above sibling header art (`ZIndexBehavior.Sibling`). Note that rotated descendants bypass `ClipsDescendants` (false positive during visual tests).
- **Undoable batch migration:** Before normalizing existing Studio UI via `execute_luau`, stamp `PreSize`, `PrePosition`, `PreAnchorPoint`, `PreParent` (attributes survive Studio restarts unlike Undo) plus a `CloseNormalised = true` idempotency guard.

### `UIStroke` on Text: Glyph Counters and Safe Ratios

`UIStroke` with `ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual` grows inward into closed glyph counters (`0, 6, 8, 9, a, e, o`), turning `"10"`/`"20"` into blobs and `"Fast"` into `"Fust"`. Fixed pixel `Thickness` breaks on `TextScaled` phones, **`UIScale` does NOT fix it** (scales stroke and glyph equally, leaving the ratio unchanged), and **never tween `UIStroke.Thickness`** on text (rebuilds glyph atlases every frame—pulse `UIScale` instead).

| Font Style | Safe `Thickness / RenderedSize` Ratio | 14 px | 20 px | 28 px | 48 px |
| --- | --- | --- | --- | --- | --- |
| Rounded / heavy (e.g., Fredoka) | `<= 7%` (`0.07`) | `1.0 px` | `1.4 px` | `2.0 px` | `3.4 px` |
| Geometric / open counter (e.g., Gotham) | `8–15%` (`~11%`) | `1.5 px` | `2.2 px` | `3.0 px` | `5.3 px` |

- **Responsive fix:** Use `UIStroke.StrokeSizingMode = Enum.StrokeSizingMode.ScaledSize`, or pair fixed `TextSize` with `UITextSizeConstraint`.
- **QA test & Studio MCP audit:** Inspect `"10 20 60 80 88 00"` and `"Fast Speed Rage"` at smallest 1x phone size on real backgrounds. Audit `StarterGui` via `execute_luau` flagging any `Contextual` `UIStroke` on a `TextLabel`/`TextButton` where `stroke.Thickness / renderedLinePx > 0.07` (divide `TextBounds.Y` by wrapped line count when multiline).

## ScreenGui Traps InputSink and Render Cache

### Lifecycle, `ResetOnSpawn` Folder Trap, and Render Cache

- **Pre-spawn & `WaitForChild`:** `StarterGui` clones only when the character first spawns. When `Players.CharacterAutoLoads = false`, pre-spawn menus must live in `ReplicatedFirst`. Always use `WaitForChild` on cloned `PlayerGui` trees, never `FindFirstChild`.
- **`ResetOnSpawn` Folder trap:** A `ScreenGui` nested inside a `Folder` in `StarterGui` (any indirect descendant) **always resets on respawn** even when `ResetOnSpawn = false`. Keep persistent screens as direct children of `StarterGui` with `ResetOnSpawn = false`.
- **Render cache invalidation:** Every `ScreenGui` caches its rendered geometry; **a single continuously animating descendant invalidates the entire `ScreenGui` every frame**. Move looping spinners/shimmers into their own small `ScreenGui` or `CanvasGroup`, and keep `0` idle `RenderStepped` loops on closed screens.
- **`DisplayOrder` band plan (`ZIndex` never crosses `ScreenGui`s):** World overlays `0–5`, HUD `5–20` (goal card `8`), Panels `20–100`, Popups/toasts `100–199`, Always-on primary `200`, Tutorial `201–205` (burst `201`, spotlight `204`, hand `205`), Loading/main menu `1000+`.

### Clipping, `InputSink`, Strokes, and Builder Drift

- **`InputSink` supersedes `Active`:** Set `InputSink` explicitly (`None`, `Activate`, `All`; `GuiButton` defaults `Activate`, `Frame` defaults `None`). A modal backdrop uses `InputSink = Enum.InputSink.All`—blocks clicks to world/underlying UI while still firing `InputBegan`/`Ended` on itself for tap-outside-to-close. Disable buttons via `button.Interactable = false` (enters `GuiState.NonInteractable`) and `AutoButtonColor = false` rather than hiding them so layouts never jump.
- **"Pocket" clipping bug & rotation:** `ClipsDescendants` clips to a rectangle, ignoring `UICorner`. Fix via (1) matching child `UICorner` (supports per-corner `TopLeftRadius`/`TopRightRadius`/`BottomRightRadius`/`BottomLeftRadius`), (2) insetting child by radius, or (3) `CanvasGroup` + `UICorner` (note: `CanvasGroup` flattens **only** under `ZIndexBehavior.Sibling`). Rotation disables `ClipsDescendants` unless `StarterGui.ClipsDescendantsSupportsRotation` is enabled.
- **Multiple `UIStroke`s:** Two `UIStroke`s on the same instance with equal `ZIndex` have undefined draw order—set explicit `UIStroke.ZIndex`.
- **Saved-copy drift:** Re-bake saved Studio `StarterGui` trees whenever builder code changes, save `Pre*` attributes before mass sweeps, and identify tutorial/UI targets by `CollectionService` tags or `TutHook` attributes rather than fragile `Name` strings.

```lua
--!strict
-- Modal dimmer using InputSink.All + clean disabled button state
local function makeModalBlocker(parent: ScreenGui): Frame
	local b = Instance.new("Frame")
	b.Name, b.Size, b.ZIndex = "ModalBlocker", UDim2.fromScale(1, 1), 0
	b.BackgroundColor3, b.BackgroundTransparency = Color3.new(0, 0, 0), 0.45
	b.InputSink = Enum.InputSink.All
	b.Parent = parent
	return b
end

local function setButtonEnabled(btn: GuiButton, on: boolean)
	btn.Interactable = on
	btn.AutoButtonColor = on
	btn.BackgroundTransparency = if on then 0 else 0.35
	btn:SetAttribute("Disabled", not on)
end
```

## Safe Insets TopbarInset and Two-Layer Architecture

### `ScreenInsets` Modes and Legacy Coupling Traps

- **Explicit `ScreenInsets`:** Set `ScreenGui.ScreenInsets` directly (`CoreUISafeInsets` default, `DeviceSafeInsets`, `TopbarSafeInsets`, or `None`) and set `SafeAreaCompatibility = Enum.SafeAreaCompatibility.None` on all new GUIs (the legacy default `FullscreenExtension` heuristically stretches background frames and causes letterbox edge gaps).
- **`IgnoreGuiInset` trap (`can_save: false`):** Setting `IgnoreGuiInset = true` from `CoreUISafeInsets` switches to **`DeviceSafeInsets`—NOT fullscreen** (it still respects phone notches and `ClipToDeviceSafeArea = true`). Only `ScreenInsets = Enum.ScreenInsets.None` spans true edge-to-edge display space (`ClipToDeviceSafeArea` is ignored when `None`).
- **`TopbarSafeInsets` & live `TopbarInset`:** `TopbarSafeInsets` flexes horizontally between Roblox top-bar controls and the right edge. `GuiService.TopbarInset` (`Rect`) changes at runtime (health updates, `SetCoreGuiEnabled`)—always subscribe to `GetPropertyChangedSignal("TopbarInset")` and never hardcode `36 px` or `58 px`. Prefer `TopbarInset` and `GuiService:GetInsetArea(screenInsets)` over legacy `GuiService:GetGuiInset()`.

### Two-Layer Architecture and Coordinate Conversion

Split every full-screen presentation into two `ScreenGui`s (both `ResetOnSpawn = false`, `SafeAreaCompatibility.None`, `ZIndexBehavior.Sibling`):
1. **Back layer (`DisplayOrder = N`, `ScreenInsets.None`, untouched by any `UIScale`):** edge-to-edge dimmers, letterboxes, vignettes, screen fades, loading backdrops—**zero interactive controls**.
2. **Front layer (`DisplayOrder = N + 1`, `ScreenInsets.CoreUISafeInsets`):** all interactive panels, buttons, and HUDs.

Convert coordinates from `CoreUISafeInsets` space to another inset space via `p - GuiService:GetInsetArea(toInsets).Min` (for `None`, `Min` is negative, e.g. `(-59, -58)` on a notched phone).

```lua
--!strict
local GuiService = game:GetService("GuiService")

local function convertPoint(p: Vector2, toInsets: Enum.ScreenInsets): Vector2
	return p - GuiService:GetInsetArea(toInsets).Min
end

local function alignToTopbar(row: GuiObject, buttonSize: number)
	local function apply()
		local inset = GuiService.TopbarInset
		if inset.Height <= 0 then
			row.Position = UDim2.fromOffset(12, 12); return
		end
		row.AnchorPoint = Vector2.new(0, 0.5)
		row.Position = UDim2.new(0, inset.Min.X, 0, inset.Min.Y + inset.Height / 2)
		row.Size = UDim2.new(0, math.max(0, inset.Width), 0, buttonSize)
	end
	GuiService:GetPropertyChangedSignal("TopbarInset"):Connect(apply)
	apply()
end
```

## Layout Engine Math Phone Reflow and Viewport Audits

### Engine Resolution Order, `UIScale` Floor Math, and Layout Gotchas

Roblox resolves GUI geometry in six strict steps: (1) `Size` + `SizeConstraint` (`RelativeXX`/`RelativeYY` is the cheapest way to keep an icon square without fighting layouts) -> (2) Layout (`UIListLayout`/`UIGridLayout`/`UITableLayout`) -> (3) `UISizeConstraint` (pre-`UIScale` pixels!) & `UIAspectRatioConstraint` (overrides layouts—never put on `UIGridLayout` cells) -> (4) `AutomaticSize` -> (5) ancestor × own `UIScale` (never two `UIScale`s on one instance; put device scale on root and pop scale on an inner child) -> (6) `Position` + `AnchorPoint`.

- **Stale-frame read trap:** Never read `AbsoluteSize`/`AbsolutePosition` in the same frame you assign `Size`—listen to `GetPropertyChangedSignal("AbsoluteSize")` or yield a frame.
- **`UIScale` floor math:** Shrinking a `1920x1080` panel down to `667x375` gives `0.347` (`18 px -> 6.2 px` unreadable). Solve `scaleMin = 12 / smallestAuthoredText` (`15 px -> 0.80`; `54`-unit taps at `0.82 -> 44 px`). Instead of global shrinking, reflow columns on phones.
- **Layout object rules:** Always set `SortOrder = LayoutOrder` with gapped unique integers (`10, 20, 30`—ties fall back to unstable insertion order). Avoid `UIListLayout` flex on per-frame mutating lists (kill feeds). Divide `AbsoluteSize` by ancestor `UIScale` before computing `UIGridLayout` columns or column count jumps mid-open pop (`0.92 -> 1`). On `UIPageLayout`, disable `TouchInputEnabled`/`ScrollWheelInputEnabled` when pages hold inner `ScrollingFrame`s and pause loops on `PageLeave`. Put `UIPadding` on inner body frames (padding a panel root shifts full-width headers), set `VerticalScrollBarInset = ScrollBar`, and watch `1 px` odd/even pixel-snapping (`OpticalOffset` attribute for deliberate descender lift).

### Device Classification (`520 px` Rule), Phone `W x 430` Reflow, and `findOverlaps`

Classify layout family (`phone`/`tablet`/`desktop`/`tv`) separately from `UserInputService.PreferredInput`—never treat `TouchEnabled` as "phone" (touch laptops!). Phone = `TouchEnabled and math.min(vp.X, vp.Y) < 520`; TV = `GuiService.ViewportDisplaySize == Enum.DisplaySize.Large` (`IsTenFootInterface()` is deprecated).

- **Store-set-restore phone reflow:** Author phone panels in `W x 430` design units with `s = 0.97 * screenHeight / 430` (`s=0.880, W=930` at `844x390`; `s=0.846, W=764` at `667x375`), `54`-unit taps (`~46 px`), `10`-unit gaps (`8.5 px`), side-by-side detail card only when `W >= 890` else full page + Back, horizontal scrolling nav strips, and larger cards (`1.37x` shop, `1.48x` pet) with fewer columns. Cap 4K growth at `~1.2x`; keep TV body text `1.25–1.5x` desktop inside a `5%` overscan margin.
- **7 mandatory test viewports:** `1920x1080`, `1366x768`, `1024x600`, `932x430`, `844x390` (plus notched both orientations), `667x375`, and TV `1920x1080` (`Large` + gamepad). Drawn pass bar: text `>= 12 px`, taps `>= 44 px` (`48 px` HUD), gaps `>= 8 px`, `0` overlaps, `0` out-of-bounds.

```lua
--!strict
-- Scroll selected child into view + automated rect overlap audit
local TweenService = game:GetService("TweenService")

local function scrollIntoView(scroller: ScrollingFrame, child: GuiObject, margin: number)
	local top = child.AbsolutePosition.Y - scroller.AbsolutePosition.Y + scroller.CanvasPosition.Y
	local bottom, vTop, vBot = top + child.AbsoluteSize.Y, scroller.CanvasPosition.Y, scroller.CanvasPosition.Y + scroller.AbsoluteWindowSize.Y
	local target = if top - margin < vTop then top - margin elseif bottom + margin > vBot then bottom + margin - scroller.AbsoluteWindowSize.Y else vTop
	if target ~= vTop then
		TweenService:Create(scroller, TweenInfo.new(0.15), { CanvasPosition = Vector2.new(scroller.CanvasPosition.X, math.max(0, target)) }):Play()
	end
end

local function findOverlaps(objects: { GuiObject }, tol: number): { string }
	local hits = {}
	for i = 1, #objects do
		local a = objects[i]
		if not a.Visible then continue end
		local ap, as = a.AbsolutePosition, a.AbsoluteSize
		for j = i + 1, #objects do
			local b = objects[j]
			if not b.Visible then continue end
			local bp, bs = b.AbsolutePosition, b.AbsoluteSize
			if ap.X + as.X - tol > bp.X and bp.X + bs.X - tol > ap.X and ap.Y + as.Y - tol > bp.Y and bp.Y + bs.Y - tol > ap.Y then
				table.insert(hits, a:GetFullName() .. " x " .. b:GetFullName())
			end
		end
	end
	return hits
end
```

## Gamepad Selection Traps Console Rules and UI Input

### Gamepad Focus Manager and Selection Pitfalls

- **Deprecated APIs:** Replace `GuiService:IsTenFootInterface()` with `GuiService.ViewportDisplaySize == Enum.DisplaySize.Large`; replace `GuiService:AddSelectionParent`/`AddSelectionTuple`/`RemoveSelectionGroup` with `panel.SelectionGroup = true` + `SelectionBehaviorUp/Down/Left/Right = Enum.SelectionBehavior.Stop`.
- **`GuiService:Select(panel)` & `SelectionOrder`:** `Select(panel)` picks the lowest `SelectionOrder` descendant (default `0`; set `-1` on the intended default button). Assign an unparented high-contrast `3–4 px` `ImageLabel` ring to `SelectionImageObject` plus hover scale (`1.06`)—and ensure `ClipsDescendants` on tight wrappers does not slice off the ring.
- **Invisible tap-pad trap:** Invisible `48 px` phone hit pads and click-outside catchers default to `Selectable = true` and silently steal controller focus—always set `Selectable = false` on helper/overlay buttons.
- **Console/TV & `UIPageLayout`:** Note `UIPageLayout.GamepadInputEnabled` defaults `true` and overrides `NextSelection*`. On sliders, bind and sink D-pad Left/Right on `SelectionGained`/`SelectionLost`. Bind `ButtonB` at `Enum.ContextActionPriority.High` returning `Sink` to close the top modal, restore previous `SelectedObject` (or `nil` so the stick returns to character movement), and listen to `UserInputService:GetPropertyChangedSignal("PreferredInput")` to select the open panel immediately if the player picks up a controller mid-menu.

### UI Input Generations, OSK, and Mobile Controls

- **Three input APIs:** Prefer **Input Action System** (`InputContext`, `InputAction`, `InputBinding`, `Workspace.PlayerScriptsUseInputActionSystem`, `InputActionLabel` beta) for cross-platform actions; use `ContextActionService:BindAction` / `BindActionAtPriority` (supersedes `BindActionToInputTypes`) for stack-ordered modal binds; use `UserInputService` (`InputBegan` with `if gameProcessedEvent then return end`) for low-level checks. Never double-bind the same key in both CAS and IAS.
- **Mandatory input rules:** Connect `GuiButton.Activated` (never `MouseButton1Click`) and `SecondaryActivated`; check `UserInputService.PreferredInput` instead of flickering `GetLastInputType()`; always handle `Enum.UserInputState.Cancel` in CAS handlers so held actions (sprint) release when a menu opens; poll `InputAction:GetState() * dt` for held `Direction2D` sticks (`StateChanged` does not fire while held steady); lift bottom `TextBox` panels using `UserInputService.OnScreenKeyboardVisible`/`Size`/`Position`; toggle default touch controls via **`GuiService.TouchControlsEnabled`** (supersedes `UserInputService.ModalEnabled`); check `UserInputService:GetFocusedTextBox()` when debugging swallowed keys.
