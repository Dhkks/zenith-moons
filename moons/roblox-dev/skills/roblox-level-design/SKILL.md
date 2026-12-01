---
name: roblox-level-design
description: Design, greybox, validate, and instrument Roblox levels covering scale metrics, flow/sightlines/landmarks, teaching through level design, lobbies and hubs, combat arenas, CTF/KotH/Control Point objective maps, obby jump math and stage validators, custom respawn pipelines, safe zones, kill planes/OOB recovery, pooled instanced interiors, and playtest heatmaps. Use for Roblox level design, hub layout, combat arenas, obbies, CTF/KotH maps, respawn flow, boundaries, instanced interiors, or playtest heatmaps.
---

# Roblox Level Design

Build readable, balanced, exploit-safe Roblox levels grounded in measured character metrics, verified sightlines, deterministic server respawn/boundary pipelines, and playtest heatmap telemetry.

## When to use

- Designing hubs/lobbies, linear zone chains, combat arenas, objective PvP maps (CTF, KotH, Control Points), or obby/platforming courses.
- Teaching mechanics through geometry, visual language, stuck-player hints, and `AnalyticsService` onboarding funnels.
- Implementing custom `CharacterAutoLoads = false` respawn services, safe zones, fall recovery, kill planes, or `WorldRoot` boundary collision groups.
- Pooling instanced player interiors above the map or logging/visualizing position and death playtest heatmaps in Studio.

## Rules

- **Lock scale, FOV, and timing metrics before building.** Default R15 is `~5` studs, `WalkSpeed = 16` studs/s (`100` studs = `6 s`), `JumpHeight = 7.2` (`~8.7`-stud flat reach), `FieldOfView = 70°` vertical (`~113°` horizontal on landscape phone, `~36°` portrait). Keep landmarks `>= 3–5°` angular height, hub first-station walks `< 15 s` (`240` studs), and compression ceilings `>= 3` avatar heights.
- **Teach with a consistent visual language and geometry gates.** One cue = one meaning (never reuse hazard neon decoratively); follow Show -> Try -> Test -> Combine, add escalating stuck-player hints, and log first-time exit triggers with `AnalyticsService:LogOnboardingFunnelStepEvent`.
- **Use current respawn, boundary, and query APIs.** Use `Player:LoadCharacterAsync()` (never deprecated `Player:LoadCharacter()`), `workspace:RegisterCollisionGroup` / `BasePart.CollisionGroup` (never deprecated `PhysicsService` methods), and `workspace:GetPartBoundsInBox` for queue pads/zones (never `Touched` alone). Remember `CanQuery = false` only works when `CanCollide = false`, so exclude boundary folders or groups from raycasts.
- **Keep respawn, fall recovery, and objective capture server-authoritative.** Pre-stream destinations with `Player:RequestStreamAroundAsync` at death or before door/portal pivots; back `FallenPartsDestroyHeight` (`-500`) and kill planes with a `0.25–0.5 s` server OOB sweep and a `10 s` respawn watchdog; centralize damage because `ForceField` only blocks `Humanoid:TakeDamage()`.
- **Place instanced interior slots high above the map, never below `-500`.** Space pooled shells `>= StreamingTargetRadius + interiorSize` (`~1500` studs), stay `< 10,000` studs from origin, set `ModelStreamingMode.Atomic`, and drive per-interior lighting/reverb on the client.
- **Animate obby hazards on the client with `workspace:GetServerTimeNow()`.** Server-moved kill bricks desync with client movement; validate obby gaps with `JumpReach` math and tag playtest heatmaps with a `MAP_VERSION` string aggregated via `DataStore:UpdateAsync`.

## Workflow

1. **Block out and measure traversal/sightlines.** Generate greybox paths, arenas, or modular obby stages (`Entry`/`Exit` attachments) via `execute_luau`, run `walkTimes`, sightline `leaks`, `landmarkPixels`, and obby `validate` checks, and inspect framing in `16:9` and mobile ratios with `screen_capture`.
2. **Wire level systems in Luau.** Use `script_read` and `multi_edit` to implement hub queue pads (`TeleportAsync`), arena seals, `4 Hz` objective capture, `CharacterAutoLoads = false` respawn + safe zones + OOB recovery, `InteriorPool`, or death/position heatmap logging.
3. **Playtest and audit interactions.** Run `start_stop_play` and `video_capture` to verify `ProximityPrompt` spacing (`>= 20` studs), camera occlusion behind cover, streaming on respawn/doors, and obby timing windows (`>= 0.4 s`).
4. **Iterate with playtest heatmaps.** Draw `DataStore` heatmaps back into Studio via `execute_luau` (normalised at 95th percentile), bump `MAP_VERSION` per layout change, and strip debug overlays before shipping.

## References

- R15 metrics, polar hubs, FOV/landmark pixel math, and sightline leak checks: notes title="Roblox Level Design reference" section="Scale Metrics Flow Sightlines and Landmarks"
- Visual language audit, 4 teaching beats, stuck-player hints, and onboarding funnels: notes title="Roblox Level Design reference" section="Teaching Through Level Design and Onboarding Funnels"
- Hub time budgets, ProximityPrompt spacing, queue pads, and TeleportAsync: notes title="Roblox Level Design reference" section="Lobby Hub Design Prompts and Queue Pads"
- Combat dodge math, cover heights, arena seals, and CTF/KotH/Control Point capture logic: notes title="Roblox Level Design reference" section="Combat Arenas Encounter Layout and Objective Maps"
- JumpHeight/JumpPower arc formulas, difficulty probability math, client sweepers, and stage validator: notes title="Roblox Level Design reference" section="Obby and Platforming Jump Math and Stage Validation"
- LoadCharacterAsync respawn service, safe zones, WorldRoot boundaries, and OOB/fall recovery: notes title="Roblox Level Design reference" section="Spawn Points Safe Zones Respawn and OOB Recovery"
- Pooled instanced interiors (slot math, atomic streaming, door fades) and playtest heatmaps: notes title="Roblox Level Design reference" section="Instanced Interiors and Playtest Heatmaps"
