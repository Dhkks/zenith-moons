---
title: Roblox Figma to UI reference
---

<!-- tldr:start -->
Mapping tables for the live parts of a Figma import only. Static art is baked into PNGs by the figma-to-studio skill; do not rebuild it from these tables.

Complete Figma-to-Roblox UI conversion contract: 1920x1080 reference frames with 667x375 phone checks, safe-area guide layers, layer prefixes (`btn_`, `img_`, `9s_`, `scroll_`, `skip_`), Offset + `Fit` `UIScale` sizing math, node/constraint/Auto Layout/rotation mappings, pixel-space linear gradient rotation and stop remapping, strokes/corners/9-slice drop shadows/text/font substitutions, Figma MCP and REST JSON handoff into Studio MCP builders, variant state machines, and 1920x1080 side-by-side verification.
<!-- tldr:end -->

## Figma Frame Authoring Safe Areas and Tokens

### Reference Frames and Floor Numbers

Author one Figma frame per screen or panel at **`1920 x 1080`** and keep a **`667 x 375`** phone check frame alongside it (`667/1920 = 0.347` scale). Also test `844 x 390` (notched) and `1024 x 768` (tablet).

- **Design-space minimums (before `Fit` `UIScale`):** smallest text `>= 15 design px` (draws `>= 12 px` at a `0.8` scale floor), smallest tap target `>= 52 design px` (`>= 44 px` drawn at `0.85`), gap between tap targets `>= 10 design px`. If a panel only fits on phone below `12 / smallestTextSize`, design a dedicated phone arrangement rather than shrinking text unreadable.
- **Why Offset + one `Fit` `UIScale`:** Authoring sizes/positions in Offset pixels at `1920 x 1080` with one root `Fit` `UIScale` scales sizes, `UIStroke.Thickness`, and `UICorner.CornerRadius` proportionally without stretching square icons or distorting `1 px` strokes. Use Scale only where Figma specifies proportional stretch (`SCALE`, `LEFT_RIGHT`, `TOP_BOTTOM`, or full-screen HUD roots).

### Safe-Area Guide Layers

Keep a locked `skip_safe_area` annotation frame (ignored on build) marking exclusion zones:

| Zone | Figma Reservation | Runtime Rule |
| --- | --- | --- |
| Roblox top bar | `~60 px` top band (`58 px` desktop typical) | Read live from `GuiService.TopbarInset`; never hardcode. |
| Phone notch side | `~60 px` (`GetInsetArea` example reports `59 px`) | Interactive UI lives in `ScreenInsets.CoreUISafeInsets`. |
| Phone home indicator | `~20 px` bottom edge | Keep buttons above safe-area bottom. |
| Touch thumb zones | Bottom-left stick quarter; bottom-right jump quarter | Reserve clear of HUD controls on touch viewports. |
| TV overscan | `~5%` all four edges | Keep critical HUD/text inside inner `90%`. |

Place full-bleed dimmers, vignettes, and edge-to-edge backdrops in a separate `ScreenGui` with `ScreenInsets = Enum.ScreenInsets.None` and zero interactive controls.

### Naming Prefixes, Variables, Fonts, and Effects

- **Layer prefixes (name everything else semantically for `Instance.Name`, never `"Frame 427"`):**
  - `btn_` -> `TextButton` (or `ImageButton` when image-filled), `AutoButtonColor = false`, `Text = ""` on frame buttons.
  - `img_` -> flatten entire subtree into one exported PNG `ImageLabel`.
  - `9s_<name>__<N>` -> 9-slice `ImageLabel` (`ScaleType.Slice`) with `N` design px inset.
  - `scroll_` -> `ScrollingFrame` with `CanvasSize = UDim2.new()`, `AutomaticCanvasSize` on scroll axis, matching `ScrollingDirection`, `ScrollBarThickness = 6`.
  - `skip_` -> design notes/redlines, excluded from generated Instances.
- **Variables -> Luau `Theme` module:** Organize Figma Variables as `color/*`, `radius/*`, `space/*` (`4, 8, 12, 16, 24, 32`), `stroke/*`, `type/*` (plus `light`/`dark` modes). Read via Figma MCP `get_variable_defs` and emit a typed `Theme` ModuleScript—builders never hardcode hex values.
- **Auto layout discipline:** Use Auto Layout for every list/row/stack with Hug (`AutomaticSize`) and Fill (`UIFlexItem`). Avoid `GRID` auto layout (rebuild as `UIGridLayout`), baseline alignment, and absolute children inside auto layout frames.
- **Fonts & effects:** Stick to built-in Roblox families (`Builder Sans`, `Montserrat`, `Fredoka One`, `Nunito`, `Roboto`, `Source Sans Pro`, `Oswald`, `Luckiest Guy`, `Bangers`, `Titillium Web`, `Ubuntu`, `Press Start 2P`). Keep letter spacing `0` (unsupported on `TextLabel`) and line height `100%–300%`. Use at most one drop shadow per node; bake blurs, inner shadows, blend modes, masks, and noise into `img_` PNGs. Export PNGs at `<= 2x`, long side `<= 1024 px` (Roblox upload cap), trimmed with `2 px` anti-alias margin, white/greyscale for `ImageColor3` tinting.

## Node Geometry Constraints and Auto Layout Mapping

### Node Types and Z-Order

| Figma `type` | Roblox Class | Conversion Rule |
| --- | --- | --- |
| `FRAME`, `COMPONENT`, `COMPONENT_SET`, `SECTION` | `Frame` | `ScrollingFrame` if name starts `scroll_`. |
| `GROUP` | Transparent `Frame` | Children keep absolute placement inside group box. |
| `RECTANGLE` | `Frame` / `ImageLabel` | `ImageLabel` if it has an `IMAGE` fill. |
| `ELLIPSE` | `Frame` + `UICorner(0.5, 0)` | Exact circle only when `width == height`; export unequal ellipses/`arcData` arcs as PNGs. |
| `TEXT` | `TextLabel` (`TextButton` for `btn_`) | See text mapping below. |
| `VECTOR`, `BOOLEAN_OPERATION`, `STAR`, `LINE`, `REGULAR_POLYGON` | `ImageLabel` | Export PNG; emit `Image = ""` + `-- REPLACE_ME: upload <name>.png`. |
| `INSTANCE` | Matching container | Store `FigmaComponentId` and `Variant_<Prop>` attributes on root. |

Figma children run bottom-to-top: assign `ZIndex = index + 1` under `ZIndexBehavior.Sibling` (count down when `itemReverseZIndex` is true). In auto layout, assign `LayoutOrder = (index + 1) * 10`. Preserve `visible: false` as `Visible = false` so hidden states remain addressable.

### Geometry, Rotated Bounds, and Constraint Formulas

Compute child position from `child.absoluteBoundingBox - parent.absoluteBoundingBox` in Offset pixels.

- **Rotated nodes gotcha:** `absoluteBoundingBox` is the axis-aligned bounding box *around* the rotated node (inflated). Always fetch REST nodes with `geometry=paths` to get true `size` and `relativeTransform`, compute `figmaDeg = deg(atan2(-m10, m00))`, set `AnchorPoint = Vector2.new(0.5, 0.5)` at the visual centre, and set `GuiObject.Rotation = -figmaDeg` (Figma is CCW-positive; Roblox is CW-positive). If `relativeTransform` is absent, verify REST `rotation` units (undocumented; often radians).
- **Constraint mapping** (parent size `P`, child offset `x`, child size `w`; identical on Y):

| Figma Constraint | `AnchorPoint` | `Position` | `Size` |
| --- | --- | --- | --- |
| `LEFT` / `TOP` | `0` | `(0, x)` | `(0, w)` |
| `RIGHT` / `BOTTOM` | `1` | `(1, -(P - x - w))` | `(0, w)` |
| `CENTER` | `0.5` | `(0.5, x + w/2 - P/2)` | `(0, w)` |
| `LEFT_RIGHT` / `TOP_BOTTOM` | `0` | `(0, x)` | `(1, -(P - w))` |
| `SCALE` | `0` | `(x/P, 0)` | `(w/P, 0)` |

Centre every panel root at `AnchorPoint (0.5, 0.5)`, `Position (0.5, 0, 0.5, 0)`. For full-screen HUD frames, size the root to `UDim2.fromScale(1, 1)` and give each edge-anchored top-level branch its own `Fit` `UIScale` so scaling grows inward from each branch's `AnchorPoint`.

### Auto Layout to `UIListLayout` / `UIFlexItem`

| Figma Auto Layout Field | Roblox Mapping |
| --- | --- |
| `layoutMode` `HORIZONTAL` / `VERTICAL` | `UIListLayout.FillDirection` `Horizontal` / `Vertical`, `SortOrder = LayoutOrder` |
| `itemSpacing` / `padding*` | `UIListLayout.Padding = UDim.new(0, itemSpacing)` / `UIPadding` |
| `primaryAxisAlignItems` `MIN`/`CENTER`/`MAX` | Main-axis `HorizontalAlignment` / `VerticalAlignment` |
| `primaryAxisAlignItems` `SPACE_BETWEEN` | `HorizontalFlex` or `VerticalFlex = Enum.UIFlexAlignment.SpaceBetween`, `Padding = 0` |
| `counterAxisAlignItems` `MIN`/`CENTER`/`MAX`/`BASELINE` | Cross-axis alignment (`BASELINE` falls back to `Center`) |
| `layoutWrap = WRAP` | `UIListLayout.Wraps = true` (Roblox uses one `Padding` for both gaps) |
| Child sizing `HUG` | `AutomaticSize` on that axis with authored `Size = 0` so it can shrink and grow |
| Child sizing `FILL` (or legacy `layoutGrow = 1` / `STRETCH`) | Main axis: `UIFlexItem.FlexMode = Fill`; cross axis: `UIFlexItem.ItemLineAlignment = Stretch` |
| Child `layoutPositioning = ABSOLUTE` | Move flow siblings into an inner `Flow` frame; leave absolute child on parent with constraints |
| `layoutMode = GRID` | Rebuild manually with `UIGridLayout` |

## Fills Gradients Strokes Effects and Text Mapping

### Fills and Pixel-Space Linear Gradient Math

Only the top visible fill maps cleanly to one `Frame` (layer extra frames or bake `img_` for multi-fill stacks):

- **`SOLID`:** `BackgroundColor3` from `r, g, b`; `BackgroundTransparency = 1 - color.a * paint.opacity * node.opacity`.
- **`IMAGE`:** `ImageLabel` with `scaleMode`: `FILL` -> `Crop`, `FIT` -> `Fit`, `TILE` -> `Tile` (`TileSize = imgSize * scalingFactor`), `STRETCH` -> `Stretch` (crop custom `imageTransform` in PNG).
- **`GRADIENT_RADIAL` / `DIAMOND` / `ANGULAR`:** Set `UIGradient.Type` inside `pcall` (property is not browsable and falls back to `Linear`): `Radial`/`Diamond` -> `Enum.GradientType.Elliptical` (half-width/half-height radii, `Offset = (cx - 0.5, cy - 0.5)`), `Angular` -> `Enum.GradientType.Conical` (approximate). Note `Enum.GradientType.Radial` uses radius `(w+h)/4` and ignores `Rotation`.
- **`GRADIENT_LINEAR`:** Set white `BackgroundColor3` + `UIGradient`. **Critical:** multiply `gradientHandlePositions[0]` and `[1]` by `(boxWidth, boxHeight)` *before* computing angle, otherwise every diagonal is wrong on non-square boxes. Then project the four box corners onto the pixel axis to find `[tmin, tmax]` and remap each stop `t` to `(t - tmin) / (tmax - tmin)` clamped `0..1` (exact at `0/90/180/270°`; compare screenshots at odd angles). Resample `ColorSequence` to `2..20` keypoints (<= `6` recommended) and put stop alphas into `UIGradient.Transparency` (`1 - a`).

```lua
--!strict
local function figmaGradientRotation(start: Vector2, finish: Vector2, boxSize: Vector2): number
	local delta = (finish - start) * boxSize -- pixels first; non-square boxes skew normalized angles
	if delta.Magnitude < 1e-6 then return 0 end
	return math.deg(math.atan2(delta.Y, delta.X)) -- y-down pixel space makes CW positive
end
```

### Strokes, Corners, Effects, and Clipping

- **Strokes:** Top solid stroke -> `UIStroke` (`Color`, `Thickness`, `Transparency = 1 - a * opacity`). Map `strokeAlign` `INSIDE`/`CENTER`/`OUTSIDE` -> `BorderStrokePosition` `Inner`/`Center`/`Outer` (`ApplyStrokeMode = Border` on frames, `Contextual` on text); `strokeJoin` -> `LineJoinMode` (`Miter`/`Bevel`/`Round`). Uniform solid strokes only—use thin divider frames for single sides or bake dashed/gradient outlines.
- **Corners:** `CornerRadius = UDim.new(0, r)`, or `UDim.new(0.5, 0)` when `r >= min(w, h) / 2` (keeps pills round). Mixed `rectangleCornerRadii` use largest radius by default, a cover strip on square corners, or beta `UICorner.TopLeftRadius`/`TopRightRadius`/`BottomRightRadius`/`BottomLeftRadius` (writing `CornerRadius` overwrites all four).
- **Drop shadow:** Replace the node with a transparent slot `Frame` containing a 9-slice white soft-shadow `ImageLabel` (`ZIndex = 1`, offset by `offset`, grown by `radius + spread` per side, tinted with `ImageColor3` and `ImageTransparency = 1 - a`) under the node at `UDim2.fromScale(1, 1)` (`ZIndex = 2`).
- **Inner shadow / blur / masks / clipping:** Map `INNER_SHADOW` to translucent `Inner` `UIStroke` or gradient overlay; bake blurs, noise, and blend modes into `img_` (use `Lighting` `BlurEffect` for 3D modal backdrop blur). `ClipsDescendants` clips to a rectangle (ignoring `UICorner`)—use a `CanvasGroup` with matching `UICorner` when children touch rounded corners or when fading a whole group (`GroupTransparency`), keeping `CanvasGroup` counts low because each allocates a render texture.

### Text Style and Font Substitutions

| Figma Text Field | Roblox Mapping |
| --- | --- |
| `fontFamily` / `fontWeight` / `italic` | `Font.new("rbxasset://fonts/families/<Stem>.json", weight, style)` snapped to shipped weight |
| `fontSize` | Fixed `TextSize` at reference resolution (**never `TextScaled`**) |
| `textAlignHorizontal` / `Vertical` | `TextXAlignment` (`JUSTIFIED` -> `Left`) / `TextYAlignment` |
| `lineHeightPx` / `%` / auto | `LineHeight = px / fontSize` or `%/100`, clamped `1.0..3.0` (auto -> `1`) |
| `textCase` / `textDecoration` | Transform `UPPER`/`LOWER`/`TITLE`; RichText `<sc>`, `<u>`, `<s>` |
| `characterStyleOverrides` | `RichText = true` with escaped `<font>`, `<i>`, `<u>`, `<s>` runs |
| `textAutoResize` `WIDTH_AND_HEIGHT` / `HEIGHT` / `NONE` | `AutomaticSize.XY` / `TextWrapped + AutomaticSize.Y` / `TextWrapped` fixed |
| `textTruncation = ENDING` | `TextTruncate = Enum.TextTruncate.AtEnd` |

Built-in font substitutes when Figma uses non-shipped families: `Inter`/`SF Pro` -> `Builder Sans` (weights `100, 300–800`); `Poppins`/`Gotham` -> `Montserrat` (`100–900`, italic); `Lato` -> `Nunito`; `Helvetica`/`Arial` -> `Arimo`; `Fredoka`/`Baloo 2` -> `Fredoka One` (`400`).

## Figma Handoff Pipeline Variants and Studio Verification

### Two Ingestion Paths to Studio MCP

1. **Figma MCP (primary):** Read node ID (`12-34` in URL -> `12:34`), call `get_metadata` for the tree and reference size, `get_screenshot` as the visual target, `get_variable_defs` to generate `ReplicatedStorage.UI.Theme`, and `get_design_context` per major branch (translate structure via the property mapping—never paste web CSS/JSX).
2. **REST JSON export (deterministic):** User exports JSON locally via `GET https://api.figma.com/v1/files/<fileKey>/nodes?ids=12:34&geometry=paths` using their own `FIGMA_TOKEN` env var (never pasted into chat or code). Inspect the node tree and map it into the exact same `Theme` + `Builder` ModuleScripts via `multi_edit`.

### Asset Export and 9-Slice Formula

- Download `IMAGE` fills from original source URLs (`GET /v1/files/:key/images`) rather than rasterized frames; render vectors and `img_` nodes at transparent PNG `<= 2x` capped at `<= 1024 px` long edge with `2 px` trim padding.
- **9-slice (`9s_name__N`):** Export a compact source (`2N + 8 px` square) at scale `k`. Upload via `upload_image`, then set `ScaleType = Enum.ScaleType.Slice`, `SliceCenter = Rect.new(N * k, N * k, (size - N) * k, (size - N) * k)`, and `SliceScale = 1 / k` so corners draw at exact design size.

### Generated Builder + Separate Controller and Variant States

Keep `Builder.build(parent) -> (root, refs)` pure and regenerable (never hand-edit generated layout; regenerate on Figma changes). Map component sets (`Default`, `Hover`, `Pressed`, `Disabled`, `Selected`) into **one** Luau state machine per component reading `Variant_State` / `Variant_Role` attributes:
- `Hover`: `MouseEnter`/`MouseLeave` + `SelectionGained`/`SelectionLost` (scale `1.04` in `0.1 s` on separate `Motion` `UIScale`).
- `Pressed`: `InputBegan`/`InputEnded` (mouse, touch, `ButtonA`; scale `0.96`, sink face).
- `Disabled`: `Interactable = false` / `Active = false` + disabled swatch + word or icon.
- `Selected`: distinct gamepad focus ring assigned to `SelectionImageObject` (never rely on Hover alone).
- Panel open: `Motion` `UIScale` `0.86 -> 1` in `0.22 s` `Back Out`; close faster with `In` easing; pause idle loops while hidden; fall back to fades/colour under `GuiService.ReducedMotionEnabled`.

```lua
--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SettingsBuilder = require(ReplicatedStorage.UI.Generated.SettingsPanel)

local gui = Instance.new("ScreenGui")
gui.Name, gui.ResetOnSpawn = "Settings", false
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets
gui.SafeAreaCompatibility = Enum.SafeAreaCompatibility.None
gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

local root, refs = SettingsBuilder.build(gui)
local unbindFit = SettingsBuilder.bindFit(root, { maxScale = 1.4 }) -- clamp(min(w/1920,h/1080), 12/minText, 1.4)

local save = refs["btn_save"]
if save and save:IsA("GuiButton") then
	save.Activated:Connect(function()
		-- send intent to server; server validates and persists
	end)
end
gui.Destroying:Connect(unbindFit)
```

### Studio Verification Checklist

1. Capture Studio at `1920 x 1080` with `screen_capture` and compare side by side against Figma `get_screenshot`; fix any position/size delta `> 2 px` or weight mismatch `> 1` step.
2. Run `start_stop_play` and audit `1920x1080`, `1366x768`, `1024x600`, `844x390` (notched), `667x375`, and gamepad navigation: drawn text `>= 12 px`, taps `>= 44 px`, gaps `>= 8 px`, zero overlaps, zero invented `rbxassetid://` strings, and `Activated` on every button.
