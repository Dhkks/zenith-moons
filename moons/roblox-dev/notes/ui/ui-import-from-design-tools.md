---
title: UI import reference
---

<!-- tldr:start -->
Any UI mockup (Photoshop, Photopea, Affinity, Figma by hand) to a Roblox ScreenGui that matches it on every screen. Export differs per tool, import is the same: name layers before export, export each static piece as its own PNG (glows apart, in white), leave text, simple shapes and changing parts out and rebuild them live. Upload with `upload_image` (Studio MCP). In Studio: a centred transparent container, anchors set before positions, a 50% transparent reference image of the full mockup on top to align against, fixed ZIndex bands, `UIAspectRatioConstraint` only on main containers, then the Ultra Scale pass (every Offset to Scale, including `UIPadding`, layouts and `UICorner`), stroke scaling by `BaseThickness`, and a check on phone, tablet and VGA emulation.
<!-- tldr:end -->

## Export per tool

Exporting is different in every tool. Importing into Studio is the same for all of them. Before any export, ask the user for the source file or the folder of PNGs, and for the mockup's full render (one PNG of the whole screen) to use as the reference image.

Name every layer first (`header_bg`, `cross_button`, `cross_button_glow`, `card_bg`). The PNG takes the layer name, and the Studio instance takes the same name, so the hierarchy reads like the mockup.

- **Photoshop:** right click the layer or group > Quick Export as PNG. A layer with layer effects (outer glow, drop shadow): convert it to a Smart Object, double click it, then File > Export > Export As PNG, so the effect is in the pixels. Many layers at once: File > Export > Layers to Files, PNG-24, transparency on, trim on. Turn off Auto-Select on the Move tool to pick a single effect layer.
- **Photopea:** same menus as Photoshop. Right click > Export as > PNG, or File > Export Layers. Smart Object > Edit Contents works the same way for effects.
- **Affinity (Designer, Photo):** it exports one layer at a time. Use the Export persona: make a slice per layer, set PNG, then Export Slices. Or select a layer, File > Export, Selection only, PNG.
- **Figma by hand (no token, no zenith tool):** select the layer > Export > PNG 2x. For a glow: duplicate the frame, put it under everything, add a drop shadow with X 0 and Y 0 and a big blur (or a Layer blur), hide the fill and the stroke of the duplicate, group it, name it `<name>_glow`, export the group.
- **Export at 2x** of the design size. Roblox downsamples well, upsampling blurs.
- Put all PNGs in one folder inside the game project (for example `ui-export/`), so one local server can serve them all to `upload_image`.

## What to export and what to rebuild

| Piece | Do |
|---|---|
| Panels, card backs, icons, ornaments, anything with effects | One PNG each, in an `ImageLabel` |
| Glow behind a piece | Its own PNG, exported **white** (or grayscale), recoloured in Studio with `ImageColor3`. A white glow can change colour on hover or by rarity; a coloured one cannot |
| Text | Hide text layers before export. Rebuild as `TextLabel` in the same font when Roblox has it (crisper, localizable, editable). Bake only text with gradients, textures or a font Roblox lacks, after asking the user |
| One solid fill with round corners | Native `Frame` + `UICorner`, no PNG |
| Circle with an outline | Square `Frame`, `UICorner` `CornerRadius = UDim.new(1, 0)`, `UIStroke` |
| Panel that stretches | 9-slice PNG (`ScaleType.Slice`, `SliceCenter`) |
| Bar fill | Full-size fill PNG with `ScaleType.Fit` and a `UIGradient` transparency cut, never a resized `Size` (recipe in "Figma-to-studio reference" section "Bake or live") |
| Repeating pattern | `ScaleType.Tile` with `TileSize` in scale |

Image settings: `ScaleType.Fit` for icons and art (never `Stretch`, it distorts on other screens), `ResampleMode.Default` (never `Pixelated` for UI art), `BackgroundTransparency = 1`. Buttons: `ImageButton` with `AutoButtonColor = false`, so Roblox adds no dark hover overlay.

Text settings: `TextScaled = true` with a `UITextSizeConstraint`, `Size` in scale, the label fitted to its parent and sized down. Use a child `UIStroke` for outlines, never `TextStrokeTransparency`. Two colours in one line: `RichText = true` with `<font color="#rrggbb">`.

## Studio build order

1. `ScreenGui` under `StarterGui`: `IgnoreGuiInset = true`, `ZIndexBehavior = Sibling`, `ResetOnSpawn = false` for menus and HUDs.
2. Container `Frame` named after the screen (`Inventory`): `AnchorPoint = (0.5, 0.5)`, `Position = UDim2.fromScale(0.5, 0.5)`, `BackgroundTransparency = 1`, `Size` in scale from the mockup. Split big screens into named sub-containers (`MainInventory`, `InventoryDetails`), each also anchored at its centre.
3. **Reference image.** Add an `ImageLabel` named `Reference` with the full mockup render, same size as the container, `ImageTransparency = 0.5`, `ZIndex = 50`, `Active = false`. Align every piece against it. Set its ZIndex to -50 when it gets in the way of selection. Delete it before Play tests and before saving.
4. Set `AnchorPoint` **before** placing each piece: (0.5, 0.5) for anything that scales or animates (pops, `UIScale` tweens grow from the anchor). Edge pieces anchor to their edge.
5. Place images and live parts, matching the reference. Duplicate finished cards or buttons instead of rebuilding them, and put repeated items in a `UIListLayout` or `UIGridLayout` from the start.
6. Run the Ultra Scale pass (section "Ultra Scale code") on the container.
7. Add strokes and stroke scaling, then the device check.

Name every instance like its layer. Turn image buttons into `ImageButton` (not a `Frame` with a click script) so they are selectable by gamepad.

## ZIndex layers

With `ZIndexBehavior = Sibling`, ZIndex only orders siblings. Use fixed bands so pieces never fight:

| ZIndex | What |
|---|---|
| -1 | Glows and shadows (below their piece) |
| 0 | Backgrounds, panel art, card backs, textures |
| 1 | Content: icons, cards, side frames, text plates |
| 2 | Headers and top bars that overlap content |
| 3 | Text and badges over art |
| 4 | Close buttons and anything that must sit over a stroke |
| 50 | `Reference` image while aligning (temporary) |

- A glow is a sibling **under** its piece, same centre, about 1.1x the size, `ImageTransparency` 0.4 to 0.5.
- A close button that overlaps the panel `UIStroke` needs a higher ZIndex than the panel, or the stroke draws over it.
- `UIStroke` has its own `ZIndex` among strokes on the same object. Stack two strokes (inner and outer) by giving them different `ZIndex` values.
- `ClipsDescendants = true` on frames whose children must not spill (scroll lists, card rows). `ClipsDescendants` clips glows too: give the `ScrollingFrame` a `UIPadding` as big as the glow overflow, so glows stay inside the clip area.

## Constraints and screens

- **`UIAspectRatioConstraint` only on main containers** (the screen container, a modal, a square icon slot). Never on every child: children already scale with their parent, and constraints on them leave empty borders and break layouts. Aspect ratio = width / height of the piece in the mockup (1920 x 993 frame: 1.935).
- Add one to the main container even if the design looks fine, so a screen opened on its own keeps its shape.
- `ScrollingFrame`: `AutomaticCanvasSize` on the scroll axis with a `UIListLayout` or `UIGridLayout`, `ScrollBarThickness` is pixels only and looks different per device. Keep it thin, or hide it (`ScrollBarImageTransparency = 1`) and draw a custom bar.
- A `UIGridLayout` with scale `CellSize` inside an `AutomaticCanvasSize` `ScrollingFrame` loops and stops scrolling early. Use the pixel grid fix in "Roblox UI Kits and Styles reference".
- `UIScale` for pops and zoom, never tween `Size`.

## Ultra Scale code

Offset values do not scale with the screen. Converting by hand is slow and imprecise. This pass converts every Offset to Scale under a root, keeping each piece exactly where it is. Run it in Edit with `execute_luau` after placing, and again after any edit made in pixels. Set `ROOT` to the container path.

```lua
local ROOT = game:GetService("StarterGui").InventoryGui.Inventory -- the container
local SCALE_TEXT = true -- also turn fixed TextSize into TextScaled + UITextSizeConstraint
local n, skipped = 0, {}

-- Children scale against the parent's box minus its UIPadding (the canvas for a ScrollingFrame).
local function area(p: Instance): Vector2?
	local s
	if p:IsA("ScrollingFrame") then s = p.AbsoluteCanvasSize
	elseif p:IsA("GuiBase2d") then s = p.AbsoluteSize
	else return nil end
	local pad = p:FindFirstChildOfClass("UIPadding")
	if pad then
		local function px(u: UDim, len: number) return u.Scale * len + u.Offset end
		s -= Vector2.new(px(pad.PaddingLeft, s.X) + px(pad.PaddingRight, s.X), px(pad.PaddingTop, s.Y) + px(pad.PaddingBottom, s.Y))
	end
	return s
end
local function udim(u: UDim, len: number): UDim
	if u.Offset == 0 or len <= 0 then return u end
	n += 1
	return UDim.new(u.Scale + u.Offset / len, 0)
end
local function udim2(u: UDim2, s: Vector2): UDim2
	return UDim2.new(udim(u.X, s.X), udim(u.Y, s.Y))
end

for _, o in { ROOT, table.unpack(ROOT:GetDescendants()) } do
	local parent = o.Parent
	if o:IsA("GuiObject") then
		local s = area(parent)
		if s then
			o.Position = udim2(o.Position, s)
			o.Size = udim2(o.Size, s)
		end
		local isText = o:IsA("TextLabel") or o:IsA("TextButton") or o:IsA("TextBox")
		if SCALE_TEXT and isText and not o.TextScaled then
			local c = o:FindFirstChildOfClass("UITextSizeConstraint") or Instance.new("UITextSizeConstraint")
			c.MaxTextSize = math.max(o.TextSize, 1)
			c.Parent = o
			o.TextScaled = true
			n += 1
		end
	elseif o:IsA("UIPadding") and parent:IsA("GuiObject") then
		-- every conversion keeps the same pixels, so the order of the loop does not matter
		local s = parent.AbsoluteSize
		o.PaddingLeft, o.PaddingRight = udim(o.PaddingLeft, s.X), udim(o.PaddingRight, s.X)
		o.PaddingTop, o.PaddingBottom = udim(o.PaddingTop, s.Y), udim(o.PaddingBottom, s.Y)
	elseif o:IsA("UICorner") and parent:IsA("GuiObject") then
		local s = parent.AbsoluteSize
		o.CornerRadius = udim(o.CornerRadius, math.min(s.X, s.Y))
	elseif o:IsA("UIGridLayout") and parent:IsA("GuiObject") then
		if parent:IsA("ScrollingFrame") and parent.AutomaticCanvasSize ~= Enum.AutomaticSize.None then
			table.insert(skipped, o:GetFullName() .. " (grid in auto-canvas scroll: use the pixel grid fix)")
		else
			local s = parent.AbsoluteSize
			o.CellSize, o.CellPadding = udim2(o.CellSize, s), udim2(o.CellPadding, s)
		end
	elseif o:IsA("UIListLayout") and parent:IsA("GuiObject") then
		local s = parent.AbsoluteSize
		o.Padding = udim(o.Padding, o.FillDirection == Enum.FillDirection.Horizontal and s.X or s.Y)
	elseif o:IsA("UIStroke") then
		if o:GetAttribute("BaseThickness") == nil then o:SetAttribute("BaseThickness", o.Thickness) end
	end
end
print(("Ultra Scale: %d values converted"):format(n))
for _, s in skipped do warn("skipped " .. s) end
```

- `UICorner` scale is relative to the shorter side, so 0.5 or more is a full pill.
- `UIStroke.Thickness` has no scale. The pass stores `BaseThickness`; scale it at runtime with the viewport stroke script in "Roblox UI Kits and Styles reference" section "Pure Component Kit Architecture and Contract Naming".
- `ScrollBarThickness` stays pixels. Run the pass with the Studio viewport at the mockup's aspect (1920 x 1080 device emulation) so `AbsoluteSize` matches the design.

## Check on devices

1. Delete or hide `Reference`.
2. Compare with the reference render first at 1920 x 1080, with `screen_capture`.
3. Switch Studio device emulation to a phone (landscape), a tablet and VGA (4:3). Look for stretched art (missing container aspect or a `Stretch` image), text overflow, clipped glows, buttons under the touch controls, and strokes too thick or thin.
4. Fix what was missed by the Ultra Scale pass (any piece still with Offset), then repeat. Max 3 rounds; then tell the user what still differs.
5. `start_stop_play` for effects and scripts, then stop Play before editing again.


## AI Concept to Layered GUI Decomposition and Pivot Math

When starting from an AI-generated GUI concept instead of a pre-sliced Figma/PSD file, decouple **Look**, **Motion**, and **Still Art** independently:

1. **Generate an offline brief (`$ZENITH_MOON_ROBLOX_DEV/scripts/gui/brief.mjs`):** zero-dependency Node 20+ script producing `concept.txt`, `layers.txt` (5-layer decomposition prompt), and `design.json` (palette tokens, typography, millisecond motion keyframes, 17-node layer hierarchy with parent/role/fit/z/pivot/interactive flags).
2. **Generate and decompose (`$ZENITH_MOON_ROBLOX_DEV/scripts/gui/google.mjs`):** zero-dependency Node 20+ helper supporting `concept`, `alpha` (`background: 'transparent'`), and `layers` (splits 1 concept PNG into 3–6 full-canvas aligned RGBA PNGs back-to-front). Dry-runs by default; pass `--run` with `GEMINI_API_KEY`. Validates PNG signature, `IHDR`, `IDAT`, `IEND`, alpha presence on layers `> 0`, matching dimensions, and aspect ratio drift `< 1.5%` (writes `check.json`).
3. **Audition offline (`$ZENITH_MOON_ROBLOX_DEV/assets/gui_lab.html`):** single-file interactive HTML lab testing all 3x4 Look x Motion combinations, toggling World vs Grid (`B`) mid-transition, replaying (`R`), and hiding individual layer groups before importing anything to Studio.
4. **Trimmed-sprite pivot preservation:** when re-aligning trimmed transparent PNG exports onto a scaled canvas, compute the pivot with `anchor = (x + u*w, y + v*h)` so elements never jump or drift across aspect ratios.
5. **Mid-transition scenery-toggle proof:** toggle the 3D world/baseplate off *while* a menu open/close animation is running (without hiding the UI) to prove interactive layers, frames, and patterns are genuinely separated from baked background art.
6. **24fps logo/title entrance beat sheet:** author titles from a settled resting pose back to frame 0 (`48` frames at 24fps = `2s`), keeping logo marks and text on separate editable layers.
