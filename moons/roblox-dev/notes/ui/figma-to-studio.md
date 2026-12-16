---
title: Figma-to-studio reference
---

<!-- tldr:start -->
Figma frame to Roblox UI that matches the design: bake all static art into Figma-rendered PNGs, never rebuild it with Frame/UIGradient/UIStroke; live instances only for text (when Roblox has the font), bar fills, hit areas and suffix effects. Read nodes and render PNGs with the Figma REST API (`X-Figma-Token`, asked once, never stored), bake static layers per element, dedupe by hash, keep text live (`TextScaled` + `UITextSizeConstraint` + `UIStroke`) when the font exists in Roblox, glows as white PNGs tinted by `ImageColor3`, ZIndex bands, map layer-name suffixes (the Framewisp tag set, `_spin`, `_flow`, `_stroke`, `_fall` included) to stackable `ui-juice` attributes run by one `Juice` LocalScript (with `DesignH` set), mask groups with an animated child as a `CanvasGroup`, `_stroke` layers as native outlined `Frame`s, apply layer tags (bake control, buttons, panels, tabs, scroll, list, grid, textbox, live data), upload with zenith's `roblox_upload_from_figma` (else `upload_image` from a local server), place with `UDim2` scale (baked images by `absoluteRenderBounds`), build simple solid shapes as native `Frame` + `UICorner`, put blocks in edge-anchored screen planes (fullscreen) or one centred plane, treat a kit sheet as templates (renamed from their text, data-looking text bound, a disabled layer added, phone size checked), align against a 50% `Reference` render, run the Ultra Scale pass, then the Play check loop on desktop, phone, tablet and VGA (3 rounds).
<!-- tldr:end -->

## Read and render

- Read: `GET /v1/files/:key/nodes?ids=<frame ids>` with header `X-Figma-Token`. The token is the user's personal token. Ask once per session. Never write it to a file, log or script.
- Render: `GET /v1/images/:key?ids=<ids>&format=png&scale=2`. The response maps each id to a temporary image URL. Download the PNGs right away.
- Per element, bake every static layer (fills, strokes, blur, blend, shadow) into one PNG. Figma renders the effects Roblox UI cannot (no Overlay blend, no layer blur).
- A render includes drop shadows, outside strokes and blur, so the PNG is larger than the node box. Place each baked `ImageLabel` by the node's `absoluteRenderBounds`, not its `absoluteBoundingBox`, or the art is squashed into the smaller box. Live parts and containers still use `absoluteBoundingBox`.
- Animated parts stay live instances. A layer with an effect suffix is exported without the animated child.
- Dedupe: hash the PNG bytes and upload identical images once. Reuse the id for every copy.

## Bake or live

Why bake: Roblox UI has no blur, blend modes, multi-fill, inner shadow, layer effects or per-side strokes, and `UIStroke` and `UIGradient` render differently from Figma. A hand rebuild of static art always drifts from the design. A Figma render cannot drift.

| Element | Build as |
|---|---|
| Static art: panels, icons, frames, backgrounds, decorations | Baked PNG in `ImageLabel` |
| Static text in a Roblox font | Live `TextLabel` (`TextScaled`, `UITextSizeConstraint`, `UIStroke`), hidden for the render |
| Stylized text (gradient, texture, warp) or a missing font | Baked PNG, after the user's yes |
| Glow | White PNG (duplicate, fills white) tinted with `ImageColor3`, sibling under its piece, ZIndex -1 |
| Simple shape: one solid fill, optional corner radius, no stroke, gradient, image, shadow or blend | Native `Frame`: `BackgroundColor3` and `BackgroundTransparency` from the fill, `UICorner` with `CornerRadius = UDim.new(radius / min(w, h), 0)`. Matches exactly and saves an upload |
| Panel that must stretch | 9-slice PNG: `ScaleType.Slice`, `SliceCenter` from the corner inset (math in "Roblox Figma to UI reference") |
| Button | Baked PNG in `ImageButton` (`AutoButtonColor = false`), press feel from ui-juice |
| Text that changes (coins, HP, timer, level) | `TextLabel` on top of the baked plate |
| Bar or meter fill | Baked fill PNG at full track size with a `UIGradient`: `Transparency = NumberSequence.new({NumberSequenceKeypoint.new(0,0), NumberSequenceKeypoint.new(0.5,0), NumberSequenceKeypoint.new(0.501,1), NumberSequenceKeypoint.new(1,1)})`, then `Offset = Vector2.new(value - 0.5, 0)` for value 0..1 (tweenable). Track and frame are separate baked PNGs. |
| Layer with an effect suffix | Its own baked PNG with the Juice attribute set |
| Mask group with an animated child (a `_spin`, `_fall` or `_flow` layer inside) | `CanvasGroup` sized to the mask shape with a `UICorner` of the mask radius, holding the baked static layers and the live animated child. The mask shape itself is not exported. Check the clip in Play: the Edit view drew the `CanvasGroup` unclipped. If it does not clip, use a `ClipsDescendants` `Frame` inset by 0.3 x the corner radius on every side (it clips rotated children, to a square-cornered box) |
| `_stroke` layer | Native `Frame` + `UICorner` + `UIStroke` from the Figma stroke (colour, thickness, `ApplyStrokeMode.Border`), fill gradient as a `UIGradient`. Never baked: the effect needs a live outline |

Before the render, hide the live children (text, bar fill, suffix layers) in a duplicate of the frame, or render the parent and the children by separate node ids, so nothing appears twice. If the user cannot give a token, ask them to export each element from Figma (Export, PNG, 2x) into one folder named by layer.

## Text, fonts and layout

- Text in a Roblox font is a `TextLabel`, static or not: `TextScaled = true` with a `UITextSizeConstraint` (`MaxTextSize` = Figma size) so it shrinks on small screens. Only stylized text or a missing font is baked, after the user's yes.
- Live text stays in the Figma font only if it exists in Roblox. Check with `execute_luau`: try `Font.new("rbxasset://fonts/families/<Family>.json")` or look the name up in `Enum.Font`.
- Font missing: ask the user before using a substitute (table in "Roblox Figma to UI reference"). For digits only, a baked digit sheet (0-9) is an option.
- Text always gets a black `UIStroke` (thickness 3) when it sits on art, as in ui-juice.
- Position and size: take the element's box (`absoluteRenderBounds` for a baked image, else `absoluteBoundingBox`) minus its parent's `absoluteBoundingBox` (the frame for top-level elements). Convert to `UDim2` scale against the parent size: (x - parentX) / parentWidth, (y - parentY) / parentHeight, w / parentWidth, h / parentHeight (offset 0).
- Top-level blocks go into screen planes (section "Screen layout"), never straight into the `ScreenGui`.
- Nest children under their Figma parent, so the scale is always relative to that parent, never to the frame.

## Screen layout

Two modes. Ask which one in step 2 of the skill:
- **Fullscreen** (default for a HUD): blocks stick to the nearest screen edge or corner and all share one proportional scale, so nothing stretches and wide screens get no empty side bars.
- **Centered** (default for a single modal or menu): the whole frame stays one box in the middle of the screen.

Build:
1. `ScreenGui` with `IgnoreGuiInset = true` and `ScreenInsets = DeviceSafeInsets`.
2. Root `Frame`: `Size = UDim2.fromScale(1, 1)`, `BackgroundTransparency = 1`.
3. Pick each top-level block's anchor from its centre in the Figma frame: x is 0 in the left third, 0.5 in the middle third, 1 in the right third. y works the same way with top, middle and bottom. Centered mode uses (0.5, 0.5) for every block.
4. One plane per anchor in use: transparent `Frame` named `Plane_<x>_<y>`, `Size = UDim2.fromScale(1, 1)`, `AnchorPoint = Vector2.new(x, y)`, `Position = UDim2.fromScale(x, y)`, with a `UIAspectRatioConstraint` of `AspectRatio = frameWidth / frameHeight`. The plane shrinks to a frame-shaped box and hugs its edge or corner.
5. Put each block in its plane with the normal scale math against the Figma frame. All planes have the same size, so every block keeps one shared scale.

A block that spans the full width (a top bar) gets anchor x 0.5. If the user wants it to stretch, it needs a 9-slice background and its own `Size` with scale x 1.

## Effect suffixes

A layer-name suffix becomes a `ui-juice` attribute of the same name (`_smooth` sets `Smooth = true`). Defaults and tunables live in the ui-juice notes, not here. Add the `Juice` `LocalScript` (ui-juice note, section "Juice runtime") once to the `ScreenGui` and set `DesignH` = Figma frame height on the `ScreenGui` and on each screen plane.

| Suffix | Juice attribute | Typical layer |
|---|---|---|
| `_smooth` | `Smooth` | button |
| `_squish` | `Squish` | button |
| `_ripple` | `Ripple` | button |
| `_burst` | `Burst` | button (a hidden child named `BurstImg` is the particle art) |
| `_magnet` | `Magnet` | button |
| `_up` | `Up` | card, button |
| `_turn` | `Turn` | card, button |
| `_lean` | `Lean` | icon inside a card button |
| `_color` | `Color` (`HoverColor` from the `_hover` variant fill, else ask) | text, icon |
| `_gleam` | `Gleam` | text, title, image (needs a `Sheen`, below) |
| `_pop` | `Pop` | panel, reward |
| `_cascade` | `Cascade` | parent of a list or grid |
| `_pulse` | `Pulse` | reward, badge |
| `_jelly` | `Jelly` | item |
| `_wiggle` | `Wiggle` | gift, daily reward |
| `_rays` | `Rays` | rays behind an item |
| `_shake` | `Shake` | alert, notification |
| `_glow` | `Glow` | premium card, selected item |
| `_spin` | `Spin` | sunburst, rays or gear inside a mask |
| `_flow` | `Flow` | texture, fill or text with moving colour bands |
| `_stroke` | `Stroke` | outlined face of a button (built native, table above) |
| `_fall` | `Fall` | card or button face with falling copies |
| `_jump`, `_drop`, `_reveal`, `_swing`, `_pixels`, `_spring` | none: hand recipe from "Entrance and item effects" | |

- Strip the suffixes from the instance name and set the attributes.
- The suffixes match the Framewisp plugin's tags, so kits made for Framewisp import without it. Framewisp tags not in this table (`_drift`, `_shiny`, `_glint`, `_float`, `_sparkle`, `_blink`, `_type`, `_3d`, `_tilt`, `_select`, `_card`, `_pointer`, `_fadein`, `_beam`, `_shadow`, `_hold`, `_focus`) are unknown here: list them to the user with what each would need.
- A layer can carry several suffixes (`Buy_button_smooth_gleam_burst`): they stack. Only one of `_up`, `_magnet`, `_shake` per layer (all three move `Position`); if two are present, ask which to keep.
- Lift rule: if every child of a group carries the same effect suffix, put the effect on the group's baked PNG instead of on each child.
- `_gleam` on a baked image: also export a white silhouette (duplicate the layer, set every fill and stroke to white, render it) and add it as a hidden `ImageLabel` child named `Sheen` with the same box. Roblox has no additive blend, so the sheen cannot be made from the coloured PNG.
- Tunables: a suffix value in Figma's layer description or a Figma plugin field is not readable. Ask the user for non-default values and set them as attributes (names in the ui-juice note).

## Layer tags

Tags are written at the end of a Figma layer name, each starting with `_`, for example `Shop_panel` or `Buy_button_smooth`. A tag with `:` takes an argument (`_open:Shop`). One layer can carry one structure tag, one layout tag and any number of effect suffixes. Strip all tags from the instance name. A tagged layer is never baked into its parent: hide it for the parent render and handle it on its own. Warning: a tagged layer loses any blend mode it had against the layers under it (Overlay, Multiply, Screen), because it is rendered alone. If the look depends on the blend, keep the blended layer untagged and baked with its group, and tag the group.

Bake control:

| Tag | Result |
|---|---|
| `_keep` | Own PNG and own instance, so the game can reach it by name |
| `_txt` | Live `TextLabel`, even if the text never changes (font rule still applies) |
| `_frame` | Native `Frame`. Tell the user what will not match (effects, blends, multi-fill) |
| `_ignore` | Not imported |

Structure (all wired by one `LocalScript` named `UIController` in the `ScreenGui`, reading instance attributes):

| Tag | Result |
|---|---|
| `_button` | Baked art in `ImageButton` (`AutoButtonColor = false`) |
| `_panel` | Container `Frame` named without the tag, `Visible = false` unless it is the root. Attribute `Panel = <name>` |
| `_open:Name`, `_close`, `_toggle:Name` | Button that shows, hides or flips the panel `Name`. `_close` hides its nearest panel ancestor. Attributes `Open`, `Close`, `Toggle` |
| `_tab:Name` | Button that shows panel `Name` and hides the other panels with the same parent |
| `_hover`, `_clicked`, `_disabled` | State variant layer inside a `_button`, baked as its own PNG, shown only in that state. The resting layer has no tag or `_default`. A state layer next to the button instead of inside it is ignored: tell the user to move it into the button in Figma |
| `_textbox` | `TextBox`: the drawn text becomes `PlaceholderText`, `Text = ""` |

Layout:

| Tag | Result |
|---|---|
| `_scroll` | `ScrollingFrame` sized to the drawn frame, `CanvasSize` from the content bounds, `ScrollingDirection` from the overflow axis, `ScrollBarThickness` 6 |
| `_list` | `UIListLayout` with `Padding` = the gap between items. Only if all gaps are equal (within 2 px); else keep positions and tell the user |
| `_grid` | `UIGridLayout`: `CellSize` from one card, `CellPadding` from the gaps. Only if all cards are the same size |

Each item in a list or grid is one baked PNG (dedupe makes repeated cards one upload). With a layout, item positions come from the layout: drop their `Position`, keep `Size`, set `LayoutOrder` from the Figma order.

Live data:

| Tag or text | Result |
|---|---|
| `_bind:leaderstats.Coins` | Live `TextLabel` showing that value, updated on `.Changed` |
| `{Coins}` inside text | Same, for `leaderstats.Coins`, keeping the text around it (`Coins: {Coins}`) |
| `{PlayerName}`, `{DisplayName}` | The local player's `Name` or `DisplayName` |

Bound text is always live, so the font rule applies. Show the tag list from step 2 of the skill with each tag's planned result.

## Kit sheets, names and states

A kit sheet is a frame of loose buttons or widgets, not a screen: no 16:9 or phone shape, no HUD zones. Button packs ship this way.
- Ask where the pieces go. If a Figma screen frame uses them, import that frame instead. Otherwise build each top-level piece as its own template under `ReplicatedStorage.UIKit`: `AnchorPoint` (0.5, 0.5), `SizeConstraint = RelativeYY`, `Size = UDim2.fromScale(w / 1080, h / 1080)` (Figma px against a 1080 px tall screen), and `DesignH` = h on the template root so Juice tunables keep their design-px meaning. Never use the sheet height as `DesignH` and never build screen planes from a sheet.
- Generic names (`Group 1`, `Frame 12`, `Rectangle 3`, the same name on two siblings) make `UIController` bindings and `[Juice]` warnings ambiguous. Rename each top-level piece from its first text layer (`ROLL` -> `Roll`), else its icon layer, else ask. Show old -> new names in the step 2 list. Inner art layers keep their names: they are baked.
- Text that looks like data (digits with `/`, `K`, `M`, `%` or `:`, such as `0/3`, `30K`, `1:30`) is a sample. Ask whether it becomes `_bind` or `{Value}`. Never ship a sample count as static text.
- Buttons the game can switch off (buy, rebirth, claim, upgrade) need a disabled look. Without a `_disabled` layer, add one: an `ImageLabel` with the button's baked image, `ImageColor3` (110, 110, 110), attribute `State = "disabled"`, same box, ZIndex above the art and below the text. Juice shows it while `Interactable` or `Active` is false.
- Phone check: with the sizing above, a 375 px tall phone draws everything at Figma size x 375 / 1080 (a 100 px button is 35 px tall, 20 px text is 7 px). Under the phone floors (body 14 px, small 12 px, titles 20 px, "Roblox UI Accessibility reference"), offer an icon-only phone variant (kits often ship one, such as `ShopIcon`), a larger phone size through `UIScale` or compact mode ("Roblox QoL Settings and HUD reference"), or a shorter label. Tap targets stay 48 px drawn or more on a HUD.

## Upload

State up front: uploads go to the chosen destination (the user's account or a group, `creator` argument of the zenith tools) or else to the signed-in Studio user's inventory, moderation can hold or reject art, and Roblox rate limits apply. Upload in small batches.

Path order:
0. `roblox_upload_from_figma` (zenith gateway, listed when the user saved a Roblox destination): `file_key`, `frame_id` (the imported frame, never the page) and only that frame's baked `node_ids`, in one call. Nodes outside the frame come back as `error: fora do frame`. It renders, dedupes by hash and uploads, with no token or files in the chat, and returns node id -> `rbxassetid://<id>`. Hand-exported PNGs inside the project go through `roblox_upload_files` (`paths`). An `error: ...` value is a failed item: report it, never invent an id.
1. `upload_image` (Studio MCP). Input must be an http(s) URL. Serve the PNGs from a local `http://127.0.0.1:<port>/` server (a one-line Node `http` server). Send all URLs in one batched call. It returns a URL to asset id map (`rbxassetid://...`). No API key needed.
2. Open Cloud `POST /assets/v1/assets` through `open_cloud_invoke`. Only if the user approved the export directory in Studio Assistant Settings > MCP Permissions. Do not copy files elsewhere to get around the check. The result is an operation: poll `GET /assets/v1/operations/{id}` until `done`.
3. Last fallback: the user uploads the PNGs in Asset Manager and tells the agent the ids. Map them by file name.

Verify each id before reporting success:
- Set `ImageLabel.Image` in a temporary `ScreenGui`, call `ContentProvider:PreloadAsync`, check `IsLoaded`.
- `screen_capture` to see the image.
- Remove the temporary `ScreenGui`. Never call `save_place` on a test.

## Check loop

1. Build the `ScreenGui` under `StarterGui`.
2. `start_stop_play`. Effects run only in Play.
3. `screen_capture` and compare with the Figma render (same frame, `scale=2`). Then phone, tablet and VGA emulation ("UI import reference", section "Check on devices").
4. Fix position, size, text or missing images. Repeat. Stop after 3 rounds.
5. Stop Play before editing. Destroy the temporary `ScreenGui` when done.

## Tested

Read through the Figma MCP (`get_metadata`, `get_screenshot`, `get_design_context`) on a 12-button Framewisp kit sheet: suffixes `_smooth`, `_burst`, `_lean`, `_gleam`, `_spin`, `_flow`, `_stroke`, `_fall`, generic names (`Group 1_smooth` six times), mask groups with spinning children, sample data text (`0/3`, `30K`) and no `_disabled` layers, which led to the kit-sheet rules. Import into Studio and upload were not run: nothing here was checked against a full import.
