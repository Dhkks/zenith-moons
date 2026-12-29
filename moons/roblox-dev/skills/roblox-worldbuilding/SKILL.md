---
name: roblox-worldbuilding
description: Plan, compose, art-direct, dress, and build Roblox worlds, zones, modular house kits, voxel style kits, foliage scatter, and grid-based player building systems. Covers world briefs, macro-to-micro layout passes, focal hierarchy, environment art styles, client zone lighting controllers, Poisson-disk scatter, modular house roofs/grounding, greedy voxel part merging, and server-validated grid placement. Use for worldbuilding, map composition, set dressing, biome art direction, foliage scatter, modular houses, voxel kits, or player building systems.
---

# Roblox Worldbuilding

Design and assemble cohesive Roblox worlds from macro layout to micro dressing using brief-driven art direction, seeded scatter, modular kits, and server-validated player building grids.

## When to use

- Writing a world or zone brief, auditing composition/sightlines, or fixing maps that feel empty, cluttered, or randomly sprinkled.
- Establishing environment art styles, HSV palettes, client-side zone lighting/sky transitions, or Poisson-disk foliage scatter with wind sway.
- Building modular house kits, swapping greybox blockouts for Blender meshes, or greedy-merging voxel style kits in Studio.
- Implementing grid-snapped Studio kits or player housing/tycoon building systems with client ghosts and server occupancy grids.

## Rules

- **Build macro to micro in pass folders (`01_Layout`, `02_Primary`, `03_Medium`, `04_Detail`).** Lock layout, paths, spawn sightline, and primary masses before placing props; dressing never fixes weak composition.
- **Enforce focal hierarchy and palette discipline.** Place one hero landmark per zone (`>= 1.5x` taller than surroundings), `2–4` framing masses, and odd-numbered story groups. Keep saturation on the hero, interactables, and rewards—never on the ground. Sample colours under live lighting (`LightingStyle` + `PrioritizeLightingQuality`, never deprecated `Lighting.Technology`).
- **Keep paths, hubs, and interactables clear.** Reserve a `46`-stud keep-clear radius around hub stations, keep `>= 45 + canopyRadius` studs clear of gates, tag no-scatter zones, and run greyscale (`ColorCorrectionEffect.Saturation = -1`) plus no-shadow checks for mobile readability.
- **Seed all scatter and ground against terrain/floors only.** Use Bridson Poisson-disk sampling with explicit seeds, `RaycastFilterType.Include` on Terrain + floor parts (never exclude-self), and `GetPartsInPart` (not `GetPartBoundsInBox`) for overlap checks.
- **Never let the server write `Lighting` in multi-zone worlds.** Drive per-zone lighting, `Atmosphere`, and `ColorCorrectionEffect` tweens (`2.5 s`) on the client; swap `Sky` only inside tunnels or dense haze.
- **Validate player building synchronously on the server.** Pair `UserInputService:GetMouseLocation()` with `Camera:ViewportPointToRay()`, keep ghosts `CanQuery = false`, reject `NaN`/non-integer coordinates, never yield between occupancy check and commit, and set placed models to `ModelStreamingMode.Atomic`.
- **Hero props come from `roblox-reference-modeling`.** A landmark or a prop that the player inspects needs a measured reference and a part list, then the painted base from `roblox-texturing-and-pbr`. Spend the detail there, and keep repeated scenery simple.

## Workflow

1. **Write the world brief and inspect the baseline.** Define fantasy, play pattern, target device, R15 scale, style family, lighting mood, 3–5 base colours + 1–2 accents, hero landmark, paths, and budgets. Inspect existing folders, lighting, and instance counts via `execute_luau` and `screen_capture` from spawn.
2. **Block out layout and primary forms.** Generate greybox paths, plazas, districts, and hero stand-ins via `execute_luau` (or quick stand-in meshes via `generate_mesh` / `search_asset` / `insert_asset`). Walk spawn-to-goal in `start_stop_play` to verify the route reads without UI.
3. **Swap in modular kits and dress by layer.** Replace `Blockout_*` models with modular house/environment meshes (`upload_image`, `generate_texture`, `generate_material`, `insert_asset`), run `groundHouse` / footprint grounding, place medium story groups aligned to walls (`90°` steps), and scatter foliage/litter last.
4. **Wire runtime systems and audit.** Implement client zone lighting, canopy sway, or server grid building with `script_read` and `multi_edit`. Capture close (`~10` studs), mid (`~50`), far, overview, and phone-aspect views with `screen_capture` and `video_capture`, and verify zero floating/buried props and mobile budgets.

## References

- World brief template, macro-to-micro passes, lighting moods, and world budgets: notes title="Roblox Worldbuilding reference" section="World Brief Composition and Macro-to-Micro Workflow"
- Style families, HSV palette derivation, and client zone lighting/sky controller: notes title="Roblox Worldbuilding reference" section="Environment Art Styles and Zone Art Direction"
- Seeded Poisson-disk foliage scatter, alpha-card rules, and client canopy wind sway: notes title="Roblox Worldbuilding reference" section="Foliage Props Scatter and Wind Sway"
- Modular house dimensions, roof math, grounding, Blender export limits, and blockout swaps: notes title="Roblox Worldbuilding reference" section="Modular House Kits and Blockout-to-Mesh Swaps"
- Voxel grain, 2D greedy Part merging, stud overlays, outlines, and Highlight limits: notes title="Roblox Worldbuilding reference" section="Voxel Style Kits Greedy Part Merging and Studs"
- Grid math, client ghost placement, server occupancy validation, and persistence: notes title="Roblox Worldbuilding reference" section="Grid Placement and Player Building Systems"

- Urban building taxonomy, Japanese street typologies/dressing, and stud proportion calculator: notes title="Roblox Worldbuilding reference" section="Urban Building and Japanese Street Anatomy"
