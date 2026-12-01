---
name: roblox-weather-systems
description: Architect and build synchronized Roblox weather systems with server state machines, deterministic forecasts, smooth client transitions, camera-local rain, raycast splashes, roof occlusion, wet surfaces, snow, blizzards, sandstorms, ash fall, procedural lightning bolts, speed-of-sound thunder delay, and WCAG-safe flashes. Use for "weather system", "rain particles", "snow or blizzard", "sandstorm", "lightning and thunder", or "wet surfaces".
---

# Roblox Weather Systems

Build deterministic, bandwidth-light Roblox weather systems where the server owns weather state and gameplay modifiers while one client controller smoothly blends `Atmosphere`, `Clouds`, `GlobalWind`, camera-local precipitation, wet surfaces, procedural lightning, and distance-delayed thunder.

## When to use

- Designing a server-authoritative weather state machine (`Clear`, `Overcast`, `Rain`, `Storm`) synced across servers and late joiners.
- Implementing camera-local rain, roof/interior occlusion, pooled raycast splashes, and wet-surface darkening.
- Tuning snow, blizzard, sandstorm, or volcanic ash recipes that remain readable on low-end mobile devices.
- Generating procedural midpoint-displacement lightning bolts with thunder delay, hazard telegraphs, and photosensitivity limits.

## Rules

- **Server sets attributes; one client controller owns visuals.** Never tween `Lighting` on the server. Write `WeatherFrom`, `WeatherStart`, and `WeatherBlend` *before* `WeatherState` (commit attribute). Route day curve, zones, weather, and cutscenes through a single client controller.
- **Snap camera-local emitters, never lerp, and keep `LockedToPart = false`.** Lerping makes drops drift sideways on turns; `LockedToPart = true` makes rain slide like a screen overlay. Offset snow upwind and lead fast cameras.
- **Sell storms through air before particles.** Drive `Atmosphere`, `Clouds` (must parent under `Workspace.Terrain`), `GlobalWind`, `ColorCorrectionEffect`, and audio first so storms still read when mobile tiers cut particle rates. Never use runtime `Terrain:FillBlock` for snow cover.
- **Pool splashes and lightning segments.** Never create/destroy ~60 bolt parts per strike or spawn per-drop splash parts; pool `Attachment` emitters (stay under `~100` raycasts/sec) and Neon/Beam bolt segments.
- **Enforce WCAG 2.3.1 flash limits and hazard telegraphs.** Never exceed `3` flashes in any 1-second rolling window (prefer `<= 1` strong flash per `2–3 s`), never use full-screen saturated red flashes, provide a reduce-flashing toggle, and telegraph lethal strikes `1–2 s` ahead outside lobbies/safe zones.
- **Never rely on client fog for competitive hiding.** Exploiters can delete `Atmosphere`; enforce gameplay sight/grip/hearing modifiers on the server.

## Workflow

1. **Inspect existing lighting and weather scripts.** Use `script_read` and `execute_luau` to check `Lighting`, `Atmosphere`, `Workspace.Terrain.Clouds`, `Workspace.GlobalWind`, and any existing zone or day-night controllers so one client controller owns every lighting property.
2. **Create weather definitions and server director.** Use `multi_edit` to add `ReplicatedStorage/WeatherDefs` (allowed transitions, durations, `blendIn`, gameplay multipliers) and `ServerScriptService/WeatherDirector` publishing deterministic slot-aligned attributes (`WeatherFrom`, `WeatherStart`, `WeatherBlend`, `WeatherState`) plus dev-only `ForceWeather` override.
3. **Build the client weather renderer and precipitation rigs.** Use `multi_edit` and `execute_luau` to wire the `RenderStepped` smoothstep blender, camera-local precipitation hosts (two-layer rain, snow/blizzard/sandstorm/ash emitters), interior volume / `0.2 s` roof raycast occlusion, pooled splash emitters, and wetness/material overrides (`generate_material` / `generate_texture` if authoring wet `MaterialVariant` or flipbook rings).
4. **Add procedural lightning, thunder delay, and comfort settings.** Use `multi_edit` to implement seeded midpoint-displacement bolt pooling, `strikeAt`-based thunder delay with distance-banded clips, the rolling WCAG flash limiter, and `"weather effects: full / reduced / off"` + `"reduce flashing"` settings.
5. **Verify transitions, occlusion, and mobile performance.** Run `start_stop_play`, exercise `ForceWeather` and alpha sliders via `execute_luau`, and check indoor shelter transitions, readability under heavy haze, and flash safety with `screen_capture` and `video_capture`.

## References

- Server attribute contract, deterministic slot forecast, state transitions, and client `Looks` blender: notes title="Roblox Weather Systems reference" section="Weather State Machine and Replication"
- Camera-local rain emitters, roof/zone occlusion, pooled raycast splashes, wet surfaces, and rain audio: notes title="Roblox Weather Systems reference" section="Rain Splashes Roof Occlusion and Wet Surfaces"
- `Atmosphere`/`Clouds` preset table, snow, blizzard gusts, sandstorm overdraw limits, and ash/ember recipes: notes title="Roblox Weather Systems reference" section="Snow Blizzard Sandstorm and Ash Recipes"
- Seeded midpoint-displacement lightning, pooled segments, flicker timing, speed-of-sound thunder, WCAG 2.3.1, and hazard strikes: notes title="Roblox Weather Systems reference" section="Procedural Lightning Thunder Delay and Safety"
