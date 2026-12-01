---
name: roblox-terrain-and-water
description: Sculpt, script, paint, and optimize Roblox Terrain, Shorelines water, carved spline roads and rivers, and water/sky/atmosphere art. Covers 4-stud voxel math, ReadVoxelChannels/WriteVoxelChannels, CopyRegion/PasteRegion snapshots, Expanded Terrain custom materials, crater rate limiting, Catmull-Rom road/river carving, fake water ponds, waterfalls, skyboxes, and lighting preset snapshot/restore. Use for Roblox Terrain API, WriteVoxels, Shorelines, carving roads or rivers, water, skybox, or Atmosphere art.
---

# Roblox Terrain and Water

Author, carve, paint, and optimize Roblox voxel `Terrain`, Shorelines water, spline roads/rivers, and sky/atmosphere art without silent voxel wipes, shoreline corruption, or mobile fill-rate drops.

## When to use

- Writing procedural or edit-time `Terrain` heightfields, snapshots (`CopyRegion`/`PasteRegion`), or terrain-only prop grounding.
- Working with Expanded Terrain custom materials, Shorelines (`ReadVoxelChannels`/`WriteVoxelChannels`), underwater camera checks, or rate-limited runtime craters.
- Carving smooth roads, paths, or stepped rivers along Catmull-Rom splines in `Terrain`, or laying road meshes over terrain.
- Building stylized fake-water ponds, stepped waterfalls, `512px` skyboxes, `Atmosphere`/`Clouds`, or safe lighting preset previews.

## Rules

- **Respect the 4-stud voxel grid and snapshot before edits.** Every `ReadVoxels`/`WriteVoxels`/`FillRegion` call must align to resolution `4` (`region:ExpandToGrid(4)`) and stay under `4,194,304` voxels/call. Chunk large writes (`64` cells = `256` studs/side) with `task.wait()`, verify with a readback, and snapshot via `CopyRegion` into `ServerStorage`—never rely on Studio Undo for terrain recovery.
- **Use Voxel Channels on Shorelines-upgraded places.** Legacy `ReadVoxels`/`WriteVoxels` treat `Enum.Material.Water` as a single solid material and **erase water** when writing solids beneath it after upgrading Shorelines. Use `ReadVoxelChannels` / `WriteVoxelChannels` (`SolidMaterial`, `SolidOccupancy`, `LiquidOccupancy`) instead.
- **Account for voxel quirks and global material scope.** `SetMaterialColor` and `MaterialService` overrides are global (enable Expanded Terrain for up to `62` custom slots; wait `~15 s` after toggling in Team Create). Keep `Brick`/`WoodPlanks` off slopes (they render as 4-stud cubes), paint surface materials `16` studs (`4` cells) deep, keep streamed terrain `>= 16` voxels (`64` studs) thick, and calibrate rendered surface offset (`~1.65–2.0` studs above cell top) by raycasting.
- **Carve rivers before roads, and roads before foliage.** Resample Catmull-Rom splines evenly (`2–4` studs for carving, `8–16` for road meshes) with `1.5x` block overlap and flat XZ `CFrame.lookAt` + pitch (no unintended banking). Keep river water flat per segment and step down only at waterfalls/rapids.
- **Guard fill-rate, physics, and lighting baselines.** Cap transparent fake-water layers at `<= 2` on mobile, sleep waterfall emitters beyond `650` studs, anchor decorative floating debris, use `512px` skybox faces for soft skies, and always snapshot + restore `Lighting`/`Atmosphere` in preview scripts so weather baselines aren't corrupted.

## Workflow

1. **Snapshot and plan materials.** Snapshot the target area with `CopyRegion` via `execute_luau`, decide terrain vs mesh per area, and reserve smooth base materials (or Expanded Terrain slots) and `MaterialVariant`s (`upload_image`, `generate_texture`, `generate_material`).
2. **Generate terrain, rivers, and roads.** Run chunked `WriteVoxels`/`WriteVoxelChannels` heightfields and `carveRoad`/river `FillBlock`/`FillBall` scripts via `execute_luau`, then lay road meshes (`0.05–0.2` studs above terrain) and ground props with `Include`-only terrain raycasts.
3. **Wire water, sky, and runtime systems.** Use `script_read` and `multi_edit` to implement client per-zone `WaterColor` tweens, `10 Hz` underwater checks, server-rate-limited craters (`<= 4` writes/s, `<= 12`-stud radius), waterfall distance sleep, and `Lighting`/`Atmosphere` preset snapshot/restore.
4. **Verify in Play mode.** Terrain water and reflections differ between Edit and Play—verify shorelines, road smoothness, and low-graphics fallback via `start_stop_play`, `screen_capture`, and `video_capture`.

## References

- Voxel grid, measured surface offset, blocky materials, CopyRegion/PasteRegion, and chunked WriteVoxels: notes title="Roblox Terrain and Water reference" section="Terrain Voxel Model Tools and API Recipes"
- Expanded Terrain, Shorelines Read/WriteVoxelChannels, underwater detection, and crater rate limits: notes title="Roblox Terrain and Water reference" section="Terrain Materials Shorelines Water and Runtime Performance"
- Catmull-Rom arc-length resampling, tangent-aligned road carving, road meshes, and river beds: notes title="Roblox Terrain and Water reference" section="Roads Rivers and Paths Carved Along Curves"
- Fake-water ponds, waterfalls, 512px skyboxes, Atmosphere/Clouds, and lighting preset snapshots: notes title="Roblox Terrain and Water reference" section="Water Sky Atmosphere Clouds and Preset Snapshots"
- Terrain Painting Craft TerrainDetail Colormaps and Slope Repaint: notes title="Roblox Terrain and Water reference" section="Terrain Painting Craft TerrainDetail Colormaps and Slope Repaint"
