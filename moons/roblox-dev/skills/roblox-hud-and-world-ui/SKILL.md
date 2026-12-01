---
name: roblox-hud-and-world-ui
description: Build zero-overlap Roblox HUDs, slot tables, popup arbitration gates, multi-channel notification and toast systems, race HUDs (speedometer, lap splits, circuit minimap), rotating minimaps and EditableImage fog of war, off-screen waypoint arrows, BillboardGui and SurfaceGui world-space UI, client-managed nametags and overhead HP bars, and FTUE tutorial world guidance. Use for HUD layout, toasts, alerts, race telemetry, minimaps, waypoints, nametags, BillboardGui, SurfaceGui, or tutorial markers.
---

# Roblox HUD, Notifications, Maps, and World-Space UI

Design readable, zero-overlap gameplay HUDs, throttled notification queues, accurate map projections, anti-wallhack nametags, and world-space indicators that scale cleanly from desktop to small landscape phones.

## When to use

- Laying out a full HUD with slot tables, automated multi-viewport overlap checks, and a centre-stage popup gate.
- Building a unified notification system (floating numbers, toasts, banners, inline status, modals, chat system messages, `ExperienceNotificationService`).
- Creating a race HUD (server-synced lap timer, splits, smoothed speedometer, fixed circuit minimap) or a rotating minimap / world map with fog of war.
- Authoring `BillboardGui` / `SurfaceGui` world UI, trailing-ghost HP bars, `ViewportFrame` previews, client-owned nametags, off-screen waypoint arrows, or FTUE world guidance (`Beam`, `Highlight`, `ProximityPrompt`).

## Rules

- **Figma designs are imported, not rebuilt.** If the HUD was designed in Figma, build it with the `figma-to-studio` skill (category `ui`): baked art, live values only. Never recreate it by hand with frames and gradients.
- **Drive HUD placement from one slot table and audit it.** Place stacked HUD lanes dynamically from `GuiService.TopbarInset` with `8 px` gaps and `SlotScale` clamping (`0.55..1`), and run the exact placement code through an overlap check across 5 viewports (`1920x1080` down to `667x375`). Keep `0` idle per-frame Lua loops.
- **Arbitrate popups and merge noisy notifications.** Queue celebrations one at a time behind a popup gate (blocked during tutorials, cutscenes, death, and open panels). Cap visible toasts (`2–3` phone, `4–5` PC), compute lifetime from word count (`1.6 + words * 0.3`, clamped `2.5..7 s`), cap merge extensions at `shownAt + 7 s`, and send localization keys + params from the server instead of English strings.
- **Project maps and waypoints from one source of truth.** Share one square `MapSpec` (`originX/Z`, `sizeX/Z`, map up = `-Z`); rotate a centred parent frame around `AnchorPoint (0.5, 0.5)` while panning the map image inside a `CanvasGroup` updated at `10–20 Hz`. For off-screen waypoints, flip `dir` when `p.Z < 0`, match `WorldToViewportPoint` to `IgnoreGuiInset = true` (or `WorldToScreenPoint` to `false`), rotate only the arrow child, and drive updates in `BindToRenderStep` at `Camera + 1`.
- **Prevent ESP leaks and world-UI bloat.** Create nametags on the client, disable built-in tags (`Humanoid.DisplayDistanceType = None`), never set `AlwaysOnTop = true` on enemies, filter hidden map markers and stealthed players on the server, cap full nametags (`MAX_FULL = 16`) on a `0.3 s` loop, and set explicit `MaxDistance` + `LightInfluence = 0` on `BillboardGui` and `SurfaceGui`.
- **Guide onboarding by doing with server-owned completion.** Keep objectives `<= 8 words`, show one target/pointer at a time, validate step completion and skip grants on the server, save step IDs (not indices), and rebuild `Beam`/`Highlight` guidance on `CharacterAdded`.

## Workflow

1. **Inspect HUD and world bindings.** Use `script_read` and `execute_luau` to audit existing `ScreenGui` `DisplayOrder` bands, `Humanoid.DisplayDistanceType`, remotes, and world adornees.
2. **Build HUD layout, notification, and map modules.** Use `multi_edit` to implement the slot-table HUD controller, popup gate, `NotificationController` (`byKey` merge/preemption), `MapProjection` / fog-of-war mask, and `BindToRenderStep` waypoint projector.
3. **Create world-space and client nametag builders.** Use `execute_luau` and `multi_edit` to author `CollectionService`-driven `BillboardGui` nameplates, trailing HP bars, explicit-`CanvasSize` `SurfaceGui`s, and tutorial guidance helpers.
4. **Stress-test and verify visually.** Run `start_stop_play`, fire a 10x notification burst, test behind-camera turns, check `50` dummy nametags, and inspect `1920x1080` and `667x375` layouts via `screen_capture` and `video_capture` (note: verify `AlwaysOnTop` billboards directly in playtest).

## References

- HUD zone map, dynamic slot tables, popup arbitration gates, phone HUD sizing, and idle perf budgets: notes title="Roblox HUD and World UI reference" section="HUD Zone Architecture Slot Tables and Popup Gates"
- Eight notification channels, reading-time lifetimes, merge/preemption queues, SetCore, and ExperienceNotificationService: notes title="Roblox HUD and World UI reference" section="Notification Toast and Platform Alert Systems"
- Server-synced race HUD timers/splits/speedo, square MapSpec UV projection, CanvasGroup rotation, and EditableImage fog of war: notes title="Roblox HUD and World UI reference" section="Race HUD Minimap Projection and Fog of War"
- BillboardGui Scale vs Offset, SurfaceGui PixelsPerStud/FixedSize, trailing HP bars, ViewportFrames, and client nametag visibility/cost: notes title="Roblox HUD and World UI reference" section="World-Space BillboardGui SurfaceGui and Nametags"
- Off-screen marker projection (p.Z < 0 flip), occlusion raycast budgets, FTUE metrics, and 9 tutorial step/guidance patterns: notes title="Roblox HUD and World UI reference" section="Off-Screen Waypoints and Tutorial UI Guidance"
