---
name: roblox-map-building
description: Build, light, texture, populate, and QA Roblox maps and environments via Studio MCP and Blender across stylized simulator, backrooms/liminal, realistic horror interior, realistic nature, and hybrid genres. Covers scriptable Studio map APIs, lighting and atmosphere presets, MaterialVariant PBR terrain overrides, 512px skybox cubemaps, heightfield WriteVoxels terrain and water rules, Blender foliage and photogrammetry scan prep, architectural scale metrics, anti-uniform ecological scatter, directional decay, and 4-gate visual/walkability/budget QA. Use for building maps, environments, terrain, lighting presets, horror houses, backrooms, nature maps, simulator islands, or map QA.
---

# Roblox Map Building

Build readable, performant, walkable Roblox environments using phased Studio MCP scripts, PBR `MaterialVariant` overrides, Blender-prepped foliage/scans, and measured Play-mode QA gates.

## When to use

- Designing and building a full Roblox map (stylized simulator, backrooms/liminal maze, abandoned horror interior, realistic nature valley, or custom hybrid).
- Writing procedural terrain (`WriteVoxels`/`WriteVoxelChannels`), water, clustered scatter, architectural blockouts, or lighting/atmosphere/skybox setups via Studio MCP.
- Preparing Poly Haven/ambientCG PBR textures, alpha leaf-card trees, or photogrammetry scans in Blender for Roblox import.
- Auditing an environment for lighting degradation, walkability (`PathfindingService`), triangle/draw-call budgets, or capture/rendering bugs.

## Rules

- **Build in idempotent named layer folders and respect Studio MCP API limits.** `ChangeHistoryService` cancel does not roll back partial MCP edits—clear each phase folder before rebuilding. Use `LightingStyle` + `PrioritizeLightingQuality` (never deprecated `Lighting.Technology`), `Atmosphere` (never legacy `Fog*`), and `CreateMeshPartAsync` + `ApplyMesh` when changing `MeshPart.CollisionFidelity`.
- **Avoid measured Studio capture, lighting, and asset traps.** Never pass camera arguments to `screen_capture` (causes dark unlit rooms); park `CurrentCamera.CFrame` via `execute_luau` first, then call `screen_capture` with no args. Always judge terrain maps in Play mode (Edit mode draws stale phantom water). Use `512x512` PNG faces for `Sky` (`1024x1024` fails silently), set `Part.Color` to white under `MaterialVariant`, and use `SmoothPlastic` (`Transparency = 0.9`) instead of milky `Glass` for large night windows.
- **Design for phone readability, scale, and lighting fallback.** Frame spawn within `±40°` with the first `~60` studs free of overhead beams blocking the focal landmark; keep critical jumps `<= 6` studs flat (`<= 4` climbing) and paths `>= 1.5:1` luminance contrast from ground. Never set `Ambient = (0,0,0)`—verify readability under `LightingStyle = Soft` (low graphics turns shadows off below level `4`).
- **Keep assets and terrain inside measured budgets.** Target `<= 800k` tris / `<= 600` draws on PC (`<= 500k` / `<= 500` on Phone; `<= 300k` / `<= 300` stylized) measured in Play/Client via `SceneAnalysisService` excluding Shadows. Keep terrain water `<= ~700` studs around play areas (extend horizon with a flat Part), paint `Mud`/`Ground` under porches to suppress grass blades, weld scan UV seams before decimating `<= 20k` tris, and fix sunk-mesh dark patches with `CollisionFidelity = Box`.
- **Pass all 4 QA gates before finishing.** Run fixed parked-camera shots (Play mode for terrain), pass the 8-point visual rubric, verify walkability (`PathfindingService` with `agent.radius = 1.25` for `4`-stud doors plus Play `Humanoid:MoveTo` on stairs), and confirm Play/Client triangle and draw-call budgets.

## Workflow

1. **Define style spec and metrics.** Pick the nearest genre family (simulator, backrooms, horror house, nature, or hybrid), lock architectural dimensions (`1 stud = 0.28 m` for realistic; `4`-stud grid for stylized), palette, lighting preset, and fixed QA shot list.
2. **Prep textures, skybox, and 3D assets.** Split OpenGL `+Y` normals (`nor_gl`/`NormalGL`) and `arm` roughness/metalness maps, slice `512x512` skybox faces, prep Blender foliage cards (`AlphaMode = Transparency`) and decimated GLB scans (`-Y` front, bottom-center origin), and bring assets in via `upload_image`, `insert_asset`, `search_asset`, `generate_texture`, `generate_material`, or `generate_mesh`.
3. **Build in idempotent Studio phases via `execute_luau` / `multi_edit`.** Construct terrain/water (`WriteVoxels` + `SetBaseMaterialOverride`), shell/architecture with invisible `WedgePart` stair colliders, clustered scatter (checking terrain water voxels above hits), story props, lighting/atmosphere, and 4-layer audio.
4. **Verify visuals, walkability, and budgets.** Park camera via `execute_luau` and inspect with `screen_capture` (and `start_stop_play` + `video_capture` for terrain/playtests), run `PathfindingService` + `SceneAnalysisService` probes via `execute_luau`, check `Soft` lighting fallback, and iterate `2–5` rounds fixing the biggest defect first.

## References

- Scriptable vs locked Studio MCP APIs, geometry/capture/water traps, and Asset Privacy: notes title="Roblox Map Building reference" section="Studio Map APIs Measured Gotchas and Asset Privacy"
- LightingStyle presets, local light budgets, PBR MaterialVariant, 512px skybox math, and audio: notes title="Roblox Map Building reference" section="Lighting Atmosphere PBR Materials Skyboxes and Audio"
- Procedural WriteVoxels terrain, water/grass draw budgets, alpha foliage, and scan decimation: notes title="Roblox Map Building reference" section="Procedural Terrain Water Foliage and Scan Prep"
- Scale metrics, jump ballistics, phone readability, clustered scatter ecology, and decay rules: notes title="Roblox Map Building reference" section="Scale Metrics Level Layout Ecology and Decay"
- Simulator, Backrooms, Horror House, Nature, and Night-Horror Office hybrid style presets: notes title="Roblox Map Building reference" section="Genre Map Presets and Hybrid Style Specs"
- 4-gate map QA protocol, visual rubric, PathfindingService walkability, and measured budgets: notes title="Roblox Map Building reference" section="Map QA Gates Walkability and Measured Budgets"
