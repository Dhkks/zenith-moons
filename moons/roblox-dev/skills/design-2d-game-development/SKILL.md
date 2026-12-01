---
name: design-2d-game-development
description: Build 2D and locked-camera 2.5D games in Roblox using ScreenGui fixed-timestep engines, pixel-stepping platformer physics, PlaneConstraint 3D side-scrollers, crisp Aseprite pixel art with ResamplerMode.Pixelated and ImageRectOffset animation, chunked tilemaps and parallax, EditableImage pixel buffers, and server-authoritative 2D multiplayer over buffer-packed UnreliableRemoteEvent snapshots. Use for 2D Roblox games, pixel art sprites, side-scrollers, tilemaps, EditableImage, or 2D netcode.
---

# Design 2D and Locked-Camera 2.5D Games in Roblox

Choose cleanly between a `ScreenGui` 2D engine and a locked-plane 2.5D side-scroller, keep pixel art razor-sharp across screen sizes, and replicate real-time 2D worlds cleanly with deterministic simulation and binary `buffer` snapshots.

## When to use

- Deciding between pure `ScreenGui` 2D (`1–3 weeks` prototype) vs locked-camera 2.5D (`2–5 days` prototype, native multiplayer/3D VFX).
- Building a `RunService.PreRender` fixed-timestep 2D engine, pooled `ImageLabel` renderer, or integer pixel-stepping platformer controller.
- Exporting Aseprite sprite sheets without blur, animating via `ImageRectOffset`/`ImageRectSize`, chunking Tiled maps, or driving `EditableImage` pixel buffers.
- Implementing server-authoritative 2D multiplayer using `buffer`-packed `UnreliableRemoteEvent` snapshots, interpolation, and client reconciliation.

## Rules

- **Use modern Roblox APIs only.** Drive client 2D loops with `RunService.PreRender` (not deprecated `RenderStepped`), lock 2.5D planes with `PlaneConstraint` (not deprecated `Plane`), place `AudioListener` on the 2.5D character (not legacy `SoundService:SetListener`), time snapshots with `workspace:GetServerTimeNow()` (not `tick()`), and create pixel buffers with `AssetService:CreateEditableImage` + `Content.fromObject` + `WritePixelsBuffer`.
- **Keep gameplay data out of GuiObjects.** Store entity coordinates and physics in plain Luau tables, run a clamped fixed timestep (`60 Hz`, `maxStepsPerFrame = 5`), never read `AbsolutePosition` in gameplay, and set `ScreenGui.ResetOnSpawn = false`.
- **Prevent pixel blur at every stage.** Keep sprite sheets `<= 1024 x 1024` with `--shape-padding 2 --extrude` and hard alpha, set `ResamplerMode.Pixelated` + `ScaleType.Stretch`, use integer scales only, snap camera **before** entities (`math.round(ix) - camX`), and keep HUD in a separate `ScreenGui` from playfield scaling.
- **Respect `EditableImage` and networking hard caps.** Enable **Allow Mesh / Image APIs**, stay within `1024 x 1024` and the **1 `EditableImage` display update per frame** cap, always `pcall` creation with a fallback, and keep `UnreliableRemoteEvent` packets `<= 900 bytes` (`13 B` header + `9 B`/entity + `12 B` tail = max `97` entities).
- **Lock all three axes for 2.5D side-scrollers.** Combine `CameraType.Scriptable` at `RenderPriority.Camera`, world-X-only input (plan migration from `PlayerModule:GetControls():Disable()` to Input Action System), and a `PlaneConstraint` attached to `workspace.Terrain` plus a server Z-drift watchdog.

## Workflow

1. **Choose architecture and scaffold containers.** Use `search_game_tree` and `multi_edit` to set up either a `ScreenGui` letterboxed playfield (`ZIndexBehavior.Sibling`, `ResetOnSpawn = false`) or a `PlaneConstraint` 2.5D rig and `SideScrollConfig`.
2. **Import and verify pixel assets.** Upload extruded `<= 1024 x 1024` sheets via `upload_image`, author typed `Atlas` / `Sprites` / `TileChunks` modules with `multi_edit`, and validate frame tags (`+1` 1-based conversion) and Tiled `0xF0000000` GID masks via `execute_luau`.
3. **Implement deterministic simulation and rendering.** Put shared `Sim.step` in `ReplicatedStorage` (`Random.new`, numeric array loops only), wire pooled dirty-checked `ImageLabel`s or `EditableImage` framebuffers, and pack `buffer` snapshots for multiplayer.
4. **Playtest visual sharpness and latency.** Run `start_stop_play` and inspect integer scaling, tile seams, Z-drift, and reconciliation smoothness with `screen_capture`, `video_capture`, and `get_console_output`.

## References

- GUI 2D vs 2.5D tradeoffs, integer letterbox viewport, and 3-lock 2.5D side-scroller: notes title="Design 2D Game Development reference" section="Choosing 2D vs 2.5D and Locked-Plane Side-Scrollers"
- PreRender fixed-step engine, pooled renderer, and pixel-stepping platformer collision: notes title="Design 2D Game Development reference" section="ScreenGui 2D Engine and Platformer Collision Physics"
- Aseprite export without blur, pixel sprite mirroring, and ImageRectOffset animation: notes title="Design 2D Game Development reference" section="Pixel Art Pipeline and ImageRectOffset Animation"
- Tiled GID decoding, 16x16 chunks, Camera2D/parallax, and EditableImage framebuffers: notes title="Design 2D Game Development reference" section="Tilemaps Parallax and EditableImage Pixel Buffers"
- Server-authoritative 2D netcode, 900B buffer snapshots, interpolation, and reconciliation: notes title="Design 2D Game Development reference" section="2D Multiplayer Server Authority and Buffer Snapshots"
