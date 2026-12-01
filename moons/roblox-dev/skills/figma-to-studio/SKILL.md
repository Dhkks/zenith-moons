---
name: figma-to-studio
description: Import a Figma frame (HUD, menu, shop, button) into Roblox Studio so it looks the same as in Figma. Use for "import this Figma", Figma to Roblox, Figma MCP, Figma JSON handoff, turning a Figma design into a ScreenGui, building a HUD or UI already designed in Figma, exporting Figma layers as images, 9-slice panels, layer-name tags (buttons, panels, tabs, scroll, list, grid, textbox, bound text), or adding juice effects (hover, press, gleam, burst, ripple, pop, pulse, glow and more) from layer names without Framewisp.
---

# Figma to Roblox Studio

Read a Figma frame, bake its static art into PNGs rendered by Figma, upload them, and build a `ScreenGui` where only the moving or changing parts are live instances.

## When to use

- A UI or HUD exists in Figma and must appear in Studio. This is the only Figma import path in this moon.
- Adding ui-juice effects to a Figma-built UI through layer-name suffixes.

## Rules

- **Bake by default.** Every static element is one PNG rendered by Figma, shown in an `ImageLabel`. Never rebuild static art with `Frame`, `UIGradient`, `UIStroke`, `UICorner` or shadow frames: Roblox has no blur, blend modes, multi-fill, inner shadow or layer effects, so a hand rebuild never matches the design. Exception: a shape with one solid fill and an optional corner radius, and nothing else, is a native `Frame` with `UICorner`.
- **Live only what changes.** Native instances only for: text whose value changes at runtime, fill of bars and meters, hit areas (`ImageButton` over the baked art), and parts with an effect suffix. Their background art is still baked.
- **Fonts.** Live text keeps the Figma font only if it exists in Roblox. A substitute font needs the user's yes first. Static text is part of the baked PNG.
- **Resizable panels.** Panels that stretch use a 9-slice PNG (`ScaleType.Slice`), not a rebuilt frame.
- **Token.** For PNG renders, ask the user for their Figma personal token once per session. Send it only in the `X-Figma-Token` header. Never write it to any file, log or script.
- **Dedupe.** Hash the PNG bytes. Upload identical images once.
- **Layer tags.** Read tags at the end of layer names: bake control (`_keep`, `_txt`, `_frame`, `_ignore`), structure (`_button`, `_panel`, `_open:Name`, `_close`, `_toggle:Name`, `_tab:Name`, `_hover`, `_clicked`, `_disabled`, `_textbox`), layout (`_scroll`, `_list`, `_grid`) and live data (`_bind:leaderstats.X`, `{Coins}`, `{PlayerName}`). Unknown tags: list them to the user, never guess.
- **Effects.** Layer-name suffixes (`_smooth`, `_squish`, `_ripple`, `_burst`, `_magnet`, `_up`, `_turn`, `_lean`, `_color`, `_gleam`, `_pop`, `_cascade`, `_pulse`, `_jelly`, `_wiggle`, `_rays`, `_shake`, `_glow`) become `ui-juice` attributes run by one `Juice` `LocalScript`; they stack. `_jump`, `_drop`, `_reveal`, `_swing`, `_pixels`, `_spin`, `_spring`, `_fall` are ui-juice hand recipes. `_gleam` on an image also exports a white `Sheen` silhouette.
- **Upload limits.** Say up front: uploads go to the signed-in user's inventory, moderation can hold art, and rate limits apply. Upload in small batches.
- **Layout.** Position and size as `UDim2` scale of the parent, from `absoluteRenderBounds` for baked images (the render includes shadows) and `absoluteBoundingBox` for everything else. Top-level blocks go into screen planes: fullscreen (edge-anchored, default for a HUD) or centered (default for a modal).
- **Done means it matches.** Never report done while the Studio capture visibly differs from the Figma render.

## Workflow

1. Get the file key and frame node id. Read the tree with the Figma MCP (`get_metadata`, `get_screenshot` as the target) when it is connected, else with `GET /v1/files/:key/nodes?ids=…`.
2. Sort every element: baked, live, or 9-slice. List text, fonts, tags and suffixes with each one's planned result, the number of images to upload, and the screen mode (fullscreen or centered). Show the list to the user before building.
3. Render the baked elements: `GET /v1/images/:key?ids=…&format=png&scale=2` (the Figma MCP does not export renders). Hide live children before the render so they are not baked twice. Download, dedupe by hash.
4. Check each live font with `execute_luau`. Ask before any substitute.
5. Upload with the path order below. Verify each id loads before building.
6. Build the `ScreenGui` under `StarterGui` with `execute_luau`: baked `ImageLabel`s, then live parts on top. Apply the layer tags, with one `UIController` `LocalScript` for panels, tabs, button states and bound text. Add the `Juice` `LocalScript` once, set `DesignH` on the `ScreenGui` and planes, and set the attribute for each suffix.
7. Check loop: `start_stop_play`, `screen_capture`, compare with the Figma render. Fix and repeat, max 3 rounds. If it still differs, tell the user what differs.

Upload path order (from the upload spike):
1. `upload_image` (Studio MCP): serve PNGs from a local `http://127.0.0.1:<port>/` server, send all URLs in one batched call, map each URL to its returned id.
2. Fallback: Open Cloud `POST /assets/v1/assets` through `open_cloud_invoke`, only if the user approved the export directory in Studio Assistant Settings > MCP Permissions.
3. Last fallback: the user uploads the PNGs in Asset Manager and the agent maps the ids.

Verify each id before reporting success: `ContentProvider:PreloadAsync` then `IsLoaded`, and `screen_capture`.

## References

- Figma REST calls, baking and dedupe: notes title="Figma-to-studio reference" section="Read and render"
- Baked vs live parts, bars and 9-slice: notes title="Figma-to-studio reference" section="Bake or live"
- Fullscreen and centered screen planes: notes title="Figma-to-studio reference" section="Screen layout"
- Text, fonts and layout math: notes title="Figma-to-studio reference" section="Text, fonts and layout"
- Layer-name suffixes to Juice attributes: notes title="Figma-to-studio reference" section="Effect suffixes"
- Layer tags (bake control, structure, layout, live data): notes title="Figma-to-studio reference" section="Layer tags"
- Upload paths, limits and id checks: notes title="Figma-to-studio reference" section="Upload"
- Play check loop: notes title="Figma-to-studio reference" section="Check loop"
- Test result: notes title="Figma-to-studio reference" section="Tested"
- Juice runtime setup: notes title="Ui-juice reference" section="Juice runtime"; code in sections "Juice code 1" to "Juice code 5", pasted in order
- Effect attributes and defaults: notes title="Ui-juice reference" section="Effect attributes"
- Hand recipes (jump, drop, reveal, swing, pixels, spin, spring, fall): notes title="Ui-juice reference" section="Entrance and item effects"
- Live-part mapping (text styles, font table, safe areas, button states): notes title="Roblox Figma to UI reference" section="Fills Gradients Strokes Effects and Text Mapping"
- 9-slice math and button variant states: notes title="Roblox Figma to UI reference" section="Figma Handoff Pipeline Variants and Studio Verification"
