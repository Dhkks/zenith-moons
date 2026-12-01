---
title: Roblox Terrain and Water reference
---

<!-- tldr:start -->
- `Terrain` uses `4x4x4` stud voxels (`±32,000` cells = `±128,000` studs), `22` materials + `Air`, and a `4,194,304`-voxel per-call API cap (`CHUNK = 64` cells = `256` studs).
- Snapshot with `CopyRegion`/`PasteRegion` (stored in `ServerStorage`) before edits; paint surface materials `16` studs (`4` cells) deep; keep `Brick`/`WoodPlanks` off slopes.
- On Shorelines-upgraded places, use `ReadVoxelChannels`/`WriteVoxelChannels` (`SolidMaterial`, `SolidOccupancy`, `LiquidOccupancy`) so solid writes don't erase water.
- Carve rivers before roads before foliage using evenly resampled Catmull-Rom splines (`2–4` stud step, `1.5x` block length, flat XZ `lookAt` + pitch).
- Limit transparent fake-water layers to `<= 2`, sleep waterfalls `> 650` studs, use `512px` skybox faces, and snapshot/restore `Lighting`/`Atmosphere` in preview scripts.
<!-- tldr:end -->

## Terrain Voxel Model Tools and API Recipes

- **Grid & limits:** `4x4x4` stud cells (`CellCenterToWorld = CellCornerToWorld + (2,2,2)`), occupancy `0..1`, `22` materials + `Air`, world extents `±32,000` cells (`±128,000` studs). Studio heightmaps: `1 px = 4` studs, max `4096x4096`. Brushes: `1–64` studs (`Ctrl` subtracts, `Shift` smooths). `Terrain.Decoration` and `GrassLength` (`0.1–1`) are Studio-only.
- **Measured quirks:**
  - **Surface offset:** A full voxel below `Air` renders `~2` studs above the cell top (`renderedTop ≈ cellBottom + 2 + 4 * occ`); calibrate by raycasting sample points (production filled `1.65` studs lower to hit target `H`).
  - **Blocky materials:** `Brick` and `WoodPlanks` render as solid `4`-stud cubes (any occupancy `> 0` fills the cell); `Concrete` snaps to `2`-stud steps; `Pavement` snaps to `1`-stud steps. Paint surface materials `16` studs (`4` cells) deep so smoothed slopes don't expose underlayers.
  - **API caps & safety:** Max `4,194,304` voxels per `ReadVoxels`/`WriteVoxels` call (resolution must be `4`, arrays 1-based `[x][y][z]`). Chunk writes at `64` cells (`256` studs/side) with `task.wait()` and verify with a readback. Never use Studio Undo for terrain recovery (shared history rolls back teammates' edits).
- **Fill methods:** `FillBlock(cf, size, mat)` (rotated `CFrame` produces smooth slopes), `FillBall(center, r, mat)`, `FillCylinder(cf, h, r, mat)`, `FillWedge(cf, size, mat)`, `FillRegion(region:ExpandToGrid(4), 4, mat)`, `ReplaceMaterial(region, 4, from, to)`.

```lua
--!strict
-- Snapshot & Restore TerrainRegion (does NOT replicate; parent copy to ServerStorage)
local terrain = workspace.Terrain
local function cellRegion(minW: Vector3, maxW: Vector3): Region3int16
	local a, b = terrain:WorldToCell(minW), terrain:WorldToCell(maxW)
	return Region3int16.new(
		Vector3int16.new(math.min(a.X, b.X), math.min(a.Y, b.Y), math.min(a.Z, b.Z)),
		Vector3int16.new(math.max(a.X, b.X), math.max(a.Y, b.Y), math.max(a.Z, b.Z))
	)
end
-- Copy: local copy = terrain:CopyRegion(r); copy:SetAttribute("CornerCell", Vector3.new(r.Min.X, r.Min.Y, r.Min.Z))
-- Restore: terrain:PasteRegion(copy, Vector3int16.new(c.X, c.Y, c.Z), true) -- true clears added terrain

-- Terrain-only prop grounding (use GetPartsInPart, not GetPartBoundsInBox, for overlap checks)
local terrainOnly = RaycastParams.new()
terrainOnly.FilterType = Enum.RaycastFilterType.Include
terrainOnly.FilterDescendantsInstances = { terrain }
-- bottomOffset = (boxCf.Position.Y - size.Y / 2) - pivot.Position.Y; targetPivotY = hit.Position.Y - sink - bottomOffset
```

## Terrain Materials Shorelines Water and Runtime Performance

- **Global vs Expanded Terrain:** `Terrain:SetMaterialColor(mat, color)` and `MaterialService` overrides are global (an override affects both Terrain and Parts). Enabling **Expanded Terrain** (`Workspace` property; restarts Studio—in Team Create exit and wait `~15 s`) allows up to `62` custom paintable terrain slots with per-slot colour and optional `MaterialVariant` (including `TerrainDetail` top/side/bottom textures). Deleting an in-use custom material turns terrain bright purple—use Replace first. Custom `MaterialVariant` physical properties are not yet respected by custom terrain slots.
- **Streaming thickness:** Keep streamed terrain at least `16` voxels (`64` studs) thick or thin shells vanish on small streaming radii; hollowing below `16` voxels saves negligible memory. Client terrain raycasts miss unloaded chunks—run world queries on server or call `RequestStreamAroundAsync`.
- **Shorelines & Voxel Channels:** Upgrading Shorelines (Terrain Editor -> Create -> Upgrade Shorelines) is **irreversible after saving** and lets water and partial solid share a voxel. Legacy `WriteVoxels` treats `Water` as one material and **erases water** when writing solids beneath it—use `ReadVoxelChannels`/`WriteVoxelChannels` (`ReadVoxels`/`ReadVoxelChannels` are Parallel-Luau safe; writes must be serial):

```lua
--!strict
local terrain = workspace.Terrain
local region = Region3.new(regionMin, regionMax):ExpandToGrid(4)
local ch = terrain:ReadVoxelChannels(region, 4, { "SolidMaterial", "SolidOccupancy", "LiquidOccupancy" })
local minY = region.CFrame.Position.Y - region.Size.Y / 2
for x = 1, ch.Size.X do
	for y = 1, ch.Size.Y do
		if minY + y * 4 <= waterLevel then
			for z = 1, ch.Size.Z do
				if ch.SolidOccupancy[x][y][z] < 1 then ch.LiquidOccupancy[x][y][z] = 1 end
			end
		end
	end
end
terrain:WriteVoxelChannels(region, 4, {
	SolidMaterial = ch.SolidMaterial, SolidOccupancy = ch.SolidOccupancy, LiquidOccupancy = ch.LiquidOccupancy,
})
```

- **Water properties & underwater checks:** `WaterColor`, `WaterReflectance` (`0..1`), `WaterTransparency` (`0..1`), `WaterWaveSize` (`0..1`, visual only), `WaterWaveSpeed` (`0..100`) are global; tween them client-side per zone only when two water bodies aren't simultaneously visible. Detect underwater camera at `10 Hz` (`0.1 s`) via `ReadVoxelChannels(Region3.new(p - Vector3.new(2,2,2), p + Vector3.new(2,2,2)):ExpandToGrid(4), 4, {"LiquidOccupancy"}).LiquidOccupancy[1][1][1] > 0.5` (or compare `cam.Position.Y <= waterLevel` for flat lakes).
- **Runtime edits & footsteps:** Every server terrain write replicates and remeshes clients. Rate-limit craters (`MAX_RADIUS = 12` studs, `<= 4` writes/s, queue cap `20`, merge nearby hits within `(r1 + r2) * 0.5`) and reset arenas with `PasteRegion`. Drive footsteps from `Humanoid:GetPropertyChangedSignal("FloorMaterial")` (`Air` when airborne).

## Roads Rivers and Paths Carved Along Curves

Build in strict order: **rivers first -> roads (bridges over rivers) -> foliage scatter**. Store control points and attributes (`Index`, width, depth, material) in a folder so you can restore the `CopyRegion` snapshot and regenerate rather than hand-patching.

- **Resampling & grade smoothing:** Pre-sample Catmull-Rom splines at `20` sub-steps per segment, then resample by arc length every `2–4` studs for terrain carving (matches 4-stud voxels) or `8–16` studs for road mesh segments. Smooth `Y` with a moving average and clamp grade for vehicles.
- **Tangent-aligned carving:** Use flat XZ `CFrame.lookAt` plus pitch `CFrame.Angles(math.atan2(dy, flatMag), 0, 0)` so roads never bank unintentionally, and overlap block lengths by `1.5x` step to prevent bend gaps. Chunk a few hundred samples per call with `task.wait()`, and wrap plugin tools in `ChangeHistoryService:TryBeginRecording` / `FinishRecording`.

```lua
--!strict
local Terrain = workspace.Terrain
local function catmullRom(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, t: number): Vector3
	local t2, t3 = t * t, t * t * t
	return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
end

local function sampleEven(pts: { Vector3 }, step: number): { Vector3 }
	local dense: { Vector3 } = {}
	for i = 1, #pts - 1 do
		local p0, p1, p2, p3 = pts[math.max(i - 1, 1)], pts[i], pts[i + 1], pts[math.min(i + 2, #pts)]
		for s = 0, 19 do table.insert(dense, catmullRom(p0, p1, p2, p3, s / 20)) end
	end
	table.insert(dense, pts[#pts])
	local out, carry = { dense[1] }, 0
	for i = 2, #dense do
		local a, b = dense[i - 1], dense[i]
		local seg = (b - a).Magnitude
		local d = step - carry
		while d <= seg do table.insert(out, a:Lerp(b, d / seg)); d += step end
		carry = seg - (d - step)
	end
	return out
end

local function carveRoad(pts: { Vector3 }, width: number)
	for i = 1, #pts - 1 do
		local a, b = pts[i], pts[i + 1]
		local flat = Vector3.new(b.X - a.X, 0, b.Z - a.Z)
		if flat.Magnitude < 1e-3 then continue end
		local cf = CFrame.lookAt((a + b) / 2, (a + b) / 2 + flat) * CFrame.Angles(math.atan2(b.Y - a.Y, flat.Magnitude), 0, 0)
		local len = (b - a).Magnitude * 1.5
		Terrain:FillBlock(cf * CFrame.new(0, 12, 0), Vector3.new(width + 8, 24, len), Enum.Material.Air)
		Terrain:FillBlock(cf * CFrame.new(0, -6, 0), Vector3.new(width + 8, 12, len), Enum.Material.Ground)
		Terrain:FillBlock(cf * CFrame.new(0, -0.5, 0), Vector3.new(width, 1, len), Enum.Material.Asphalt)
	end
end
```

- **Road meshes over terrain:** Lift segments `0.05–0.2` studs above terrain to avoid z-fighting, set `CanCollide = true` (vehicles drive smoother on flat parts than voxels), tile markings via `StudsPerTileV`, and merge segments per chunk in Blender if instance counts grow large.
- **Rivers:** Carve rounded bed with `FillBall`/`FillCylinder` `Air`, line with `Mud`/`Sand`/`Rock`, fill `Enum.Material.Water` **flat per segment** (step down only at deliberate rapids/waterfalls so seams don't appear), and fake flow direction with scrolling `Texture`/`Beam`, particles, and sound.

## Water Sky Atmosphere Clouds and Preset Snapshots

- **Fake-water ponds (stylised / mobile):** Use `Anchored = true`, `CanCollide/CanTouch/CanQuery/CastShadow = false`, `SmoothPlastic`, `Reflectance = 0.15`, thickness `0.2` studs: shallow plane (`y = 0`, `RGB(86, 196, 214)`, `Transparency = 0.25`), deep plane (`0.6x` size, `y = -0.15`, `RGB(28, 102, 150)`, `Transparency = 0`), plus a top `Texture` (`StudsPerTileU/V = 16`, `Transparency = 0.6`, tagged `"ScrollTexture"`, `Speed = 1.5`). **Cap transparent layers at `<= 2`** over large screen areas to protect mobile fill rate. Bury edges under banks, add shoreline foam strips, and add explicit swim/kill volumes because fake water has no built-in buoyancy. Anchor decorative floating debris and bob it client-side (unanchored physics debris overloads physics).
- **Waterfalls:** Build a stepped sheet mesh (rock lip + sheet + side stacks—never a single flat card), add `2` scrolling streak `Beam`s per drop (`TextureSpeed` verified in Play) + lip foam + base mist `ParticleEmitter`s, spawn from invisible marker parts, and sleep effects beyond `650` studs on the client. Clear terrain grass `>= 2` studs above stream beds so grass tufts don't poke through water.
- **Sky, `Atmosphere`, and `Clouds`:**
  - `Sky` (`Lighting` child): 6 cubemap faces (`90°` camera renders; use `512px` per face instead of `1024px` for soft painted skies—`6` faces stay in memory; don't bake a second sun if using engine sun), `StarCount`, `CelestialBodiesShown`, `SkyboxOrientation`. Parallax sky props: non-colliding, `CanQuery = false`, `CastShadow = false`, `Persistent` if needed.
  - `Atmosphere` (`Lighting` child): `Density`, `Offset`, `Color`, `Decay`, `Glare`, `Haze`—hides streaming horizon pop-in and separates depth. `Clouds` (`Terrain` child): `Cover`, `Density`, `Color`. Blend zone skies over `1–2 s` (water and skies must still read at low graphics when reflections/clouds drop). Parent rain/snow emitters to a camera-tracking part.
- **Lighting preset snapshot/restore trap:** Weather controllers often sample `Atmosphere` at Play start as baseline air—leaving an Edit-mode preview active silently corrupts the baseline. Always snapshot, apply, capture, and restore in one script (park swapped `Sky` objects instead of setting them to `nil`):

```lua
--!strict
local Lighting = game:GetService("Lighting")
local L_KEYS = { "Ambient", "OutdoorAmbient", "Brightness", "ExposureCompensation", "ClockTime", "EnvironmentDiffuseScale", "EnvironmentSpecularScale" }
local A_KEYS = { "Density", "Offset", "Color", "Decay", "Glare", "Haze" }
local function snapshot(): ({ [string]: any }, { [string]: any })
	local l, a = {}, {}
	for _, k in L_KEYS do l[k] = (Lighting :: any)[k] end
	local atmo = Lighting:FindFirstChildOfClass("Atmosphere")
	if atmo then for _, k in A_KEYS do a[k] = (atmo :: any)[k] end end
	return l, a
end
-- Restore loops L_KEYS / A_KEYS back onto Lighting and Atmosphere after preview/capture.
```
