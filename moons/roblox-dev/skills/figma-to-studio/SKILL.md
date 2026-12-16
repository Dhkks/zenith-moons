---
name: figma-to-studio
description: Import a Figma frame (HUD, menu, shop, button) into Roblox Studio so it looks the same as in Figma. Use for "import this Figma", Figma to Roblox, Figma MCP, Figma JSON handoff, turning a Figma design into a ScreenGui, building a HUD or UI already designed in Figma, exporting Figma layers as images, 9-slice panels, layer-name tags (buttons, panels, tabs, scroll, list, grid, textbox, bound text), or adding juice effects (hover, press, gleam, burst, ripple, pop, pulse, glow, spin, flow, stroke, fall and more) from layer names, importing Framewisp-tagged kits without Framewisp, or importing a button kit sheet.
---

# Figma to Roblox Studio

Read a Figma frame, bake its static art into PNGs rendered by Figma, upload them, and build a `ScreenGui` where only the moving or changing parts are live instances.

## When to use

- A UI or HUD exists in Figma and must appear in Studio. This is the only Figma import path in this moon.
- Adding ui-juice effects to a Figma-built UI through layer-name suffixes.

## Rules

- **Bake by default.** Every static element is one PNG rendered by Figma, shown in an `ImageLabel`. Never rebuild static art with `Frame`, `UIGradient`, `UIStroke`, `UICorner` or shadow frames: Roblox has no blur, blend modes, multi-fill, inner shadow or layer effects, so a hand rebuild never matches the design. Exception: a shape with one solid fill and an optional corner radius, and nothing else, is a native `Frame` with `UICorner`.
- **Live only what changes.** Native instances only for: text (below), fill of bars and meters, hit areas (`ImageButton` over the baked art), and parts with an effect suffix. Their background art is still baked.
- **Text is live** when Roblox has the font, even static labels: `TextLabel`, `TextScaled` + `UITextSizeConstraint` (`MaxTextSize` = the Figma size), child `UIStroke` (never `TextStroke`). Hide text layers before the render. Bake text only when it is stylized (gradient, texture, warp) or the font is missing, after the user's yes. A substitute font also needs a yes.
- **Glows** are their own PNG, rendered white (duplicate the layer, fills white) and tinted with `ImageColor3`, placed as a sibling under their piece. One white glow serves every colour.
- **Resizable panels.** Panels that stretch use a 9-slice PNG (`ScaleType.Slice`), not a rebuilt frame.
- **Token.** With zenith's `roblox_upload_from_figma` tool you never handle a token. Otherwise, for PNG renders, ask the user for their Figma personal token once per session. Send it only in the `X-Figma-Token` header. Never write it to any file, log or script.
- **Dedupe.** Hash the PNG bytes. Upload identical images once. `roblox_upload_from_figma` does this for you.
- **Layer tags.** Read tags at the end of layer names: bake control (`_keep`, `_txt`, `_frame`, `_ignore`), structure (`_button`, `_panel`, `_open:Name`, `_close`, `_toggle:Name`, `_tab:Name`, `_hover`, `_clicked`, `_disabled`, `_textbox`), layout (`_scroll`, `_list`, `_grid`) and live data (`_bind:leaderstats.X`, `{Coins}`, `{PlayerName}`). Unknown tags: list them to the user, never guess.
- **Effects.** Layer-name suffixes (`_smooth`, `_squish`, `_ripple`, `_burst`, `_magnet`, `_up`, `_turn`, `_lean`, `_color`, `_gleam`, `_pop`, `_cascade`, `_pulse`, `_jelly`, `_wiggle`, `_rays`, `_shake`, `_glow`, `_spin`, `_flow`, `_stroke`, `_fall`) become `ui-juice` attributes run by one `Juice` `LocalScript`; they stack. They match Framewisp tags, so Framewisp kits import without the plugin; other Framewisp tags are unknown tags. `_jump`, `_drop`, `_reveal`, `_swing`, `_pixels`, `_spring` are ui-juice hand recipes. `_gleam` on an image also exports a white `Sheen` silhouette.
- **Masks and outlines.** A mask group with an animated child (`_spin`, `_fall`, `_flow`) is a `CanvasGroup` with the mask's `UICorner`, since `ClipsDescendants` ignores corners; check it clips in Play, else inset a `ClipsDescendants` frame by 0.3 x the radius. A `_stroke` layer is a native `Frame` + `UICorner` + `UIStroke`, never baked.
- **Kit sheets.** A frame of loose buttons is a kit, not a screen: build templates, rename generic layers from their text, ask whether data-looking text (`0/3`, `30K`) is bound, add a disabled layer to switchable buttons, and run the phone size check.
- **Upload limits.** Say up front: uploads go to the chosen destination (the user's account or a group, `creator` argument) or else to the signed-in user's inventory, moderation can hold art, and rate limits apply. Upload in small batches.
- **Studio build.** Anchors before positions (`AnchorPoint = (0.5, 0.5)` on containers and anything that animates). ZIndex bands: glow -1, background 0, content 1, header 2, text 3, close button 4, `Reference` 50, with `ZIndexBehavior = Sibling`. One `UIAspectRatioConstraint` per container: the planes already have one, never add one to every child. Images use `ScaleType.Fit` (never `Stretch`) and `ResampleMode.Default`. No Offset survives: run the Ultra Scale pass after building.
- **Layout.** Position and size as `UDim2` scale of the parent, from `absoluteRenderBounds` for baked images (the render includes shadows) and `absoluteBoundingBox` for everything else. Top-level blocks go into screen planes: fullscreen (edge-anchored, default for a HUD) or centered (default for a modal).
- **Done means it matches** at 1920 x 1080 and holds on phone, tablet and VGA emulation. Never report done while a capture visibly differs from the Figma render.

## Workflow

1. Get the file key and frame node id. Read the tree with the Figma MCP (`get_metadata`, `get_screenshot` as the target) when it is connected, else with `GET /v1/files/:key/nodes?ids=…`.
2. Sort every element: baked, live, native outline, `CanvasGroup` mask, or 9-slice. Say whether the frame is a screen or a kit sheet. List text, fonts, tags, suffixes and renames with each one's planned result, the number of images to upload, and the screen mode (fullscreen or centered). Show the list to the user before building.
3. Render the baked elements. With `roblox_upload_from_figma`, steps 3 and 5 are one call: skip to step 4, then call it. Otherwise: `GET /v1/images/:key?ids=…&format=png&scale=2` (the Figma MCP does not export renders). Hide live children before the render so they are not baked twice. Download, dedupe by hash.
4. Check each live font with `execute_luau`. Ask before any substitute.
5. Upload with the path order below. Verify each id loads before building.
6. Build the `ScreenGui` under `StarterGui` with `execute_luau`: add the Figma render as a `Reference` `ImageLabel` (`ImageTransparency = 0.5`, ZIndex 50) to align against, then baked `ImageLabel`s, glows, then live parts on top. Apply the layer tags, with one `UIController` `LocalScript` for panels, tabs, button states and bound text. Add the `Juice` `LocalScript` once, set `DesignH` on the `ScreenGui` and planes, and set the attribute for each suffix.
7. Run the Ultra Scale code on the root and read its printed count. Delete `Reference`.
8. Check loop: `start_stop_play`, `screen_capture`, compare with the Figma render, then repeat on phone, tablet and VGA emulation. Fix and repeat, max 3 rounds. If it still differs, tell the user what differs.

Upload path order:
0. `roblox_upload_from_figma` (zenith gateway tool, listed when the user saved a Roblox destination in zenith settings): pass `file_key`, `frame_id` (the frame being imported, never the page) and only that frame's baked `node_ids` in one call. Nodes outside the frame are refused. Never send other frames or the whole page; optional `creator` (`user:<id>`, `group:<id>` or the saved name) and `name`. It renders, dedupes and uploads as `Image`, with no files, and returns node id -> `rbxassetid://<id>`. An `error: ...` value means that node failed: report it, never invent an id. Hide live children before the call, as for a render.
1. `upload_image` (Studio MCP): serve PNGs from a local `http://127.0.0.1:<port>/` server, send all URLs in one batched call, map each URL to its returned id.
2. Fallback: Open Cloud `POST /assets/v1/assets` through `open_cloud_invoke`, only if the user approved the export directory in Studio Assistant Settings > MCP Permissions.
3. Last fallback: the user uploads the PNGs in Asset Manager and the agent maps the ids.

PNGs the user exported by hand (no token) go through `roblox_upload_files` with their paths inside the project, before path 1.

Verify each id before reporting success: `ContentProvider:PreloadAsync` then `IsLoaded`, and `screen_capture`.

## References

- Figma REST calls, baking and dedupe: notes title="Figma-to-studio reference" section="Read and render"
- Baked vs live parts, bars and 9-slice: notes title="Figma-to-studio reference" section="Bake or live"
- Fullscreen and centered screen planes: notes title="Figma-to-studio reference" section="Screen layout"
- Text, fonts and layout math: notes title="Figma-to-studio reference" section="Text, fonts and layout"
- Layer-name suffixes to Juice attributes: notes title="Figma-to-studio reference" section="Effect suffixes"
- Layer tags (bake control, structure, layout, live data): notes title="Figma-to-studio reference" section="Layer tags"
- Kit sheets, generic names, sample data text, disabled layer, phone size: notes title="Figma-to-studio reference" section="Kit sheets, names and states"
- Upload paths, limits and id checks: notes title="Figma-to-studio reference" section="Upload"
- Play check loop: notes title="Figma-to-studio reference" section="Check loop"
- ZIndex bands, glows, clipping: notes title="UI import reference" section="ZIndex layers"
- Reference image, anchors, naming: notes title="UI import reference" section="Studio build order"
- Offset to Scale pass (Luau): notes title="UI import reference" section="Ultra Scale code"
- Device check: notes title="UI import reference" section="Check on devices"
- Hand export from Figma, Photoshop, Affinity: notes title="UI import reference" section="Export per tool"
- Test result: notes title="Figma-to-studio reference" section="Tested"
- Juice runtime setup: notes title="Ui-juice reference" section="Juice runtime"; code in sections "Juice code 1" to "Juice code 5", pasted in order
- Effect attributes and defaults: notes title="Ui-juice reference" section="Effect attributes"
- Hand recipes (jump, drop, reveal, swing, pixels, spring): notes title="Ui-juice reference" section="Entrance and item effects"
- Live-part mapping (text styles, font table, safe areas, button states): notes title="Roblox Figma to UI reference" section="Fills Gradients Strokes Effects and Text Mapping"
- 9-slice math and button variant states: notes title="Roblox Figma to UI reference" section="Figma Handoff Pipeline Variants and Studio Verification"
