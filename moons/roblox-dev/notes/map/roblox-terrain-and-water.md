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

## Terrain Painting Craft TerrainDetail Colormaps and Slope Repaint

### Ground Palette Roles and `TerrainDetail` Slope Overrides
Treat terrain paint as navigation UI first:
- **Roles:** Main path = lighter/smoother (`Ground`, `Sand`, `Pavement`, `Cobblestone`); open play space = calm mid-value (`Grass`, `LeafyGrass`, `Snow`); edges/slopes = darker/busier (`Rock`, `Slate`, `Basalt`); hazards = high-contrast consistent semantics (`CrackedLava`, `Mud`, `Ice` — never decorative); landmarks = one accent (`Salt`, `Glacier`, custom variant).
- **Discipline:** Cap at **`3–5` materials/view** and verify in grayscale (`screen_capture`) that paths read lighter than surroundings.
- **`TerrainDetail` auto-slopes:** A terrain-override `MaterialVariant` holds up to three `TerrainDetail` children (top `+Y`, side horizontal, bottom `-Y`; one active per face). Pairing top `forest_ground_04` (`StudsPerTile 8–12`) with side `mossy_rock` (`StudsPerTile 12–16`, `Organic`) turns flats to grass and cliffs to rock automatically.
- **Size & scope:** Size terrain maps to **`512x512`** (`256` distant sides)—terrain renders `512` per `8x8` studs (`2048` wastes `16x` memory). Overrides are global (affecting same-base Parts) unless using **Expanded Terrain** (`62` custom slots). Check `15°`/`30°`/`45°`/`60°` slopes on a test hill since exact blend angles are undocumented.

### Hand Painting, Colormap Import, and `SetMaterialColor`
- **Hand painting:** Brush `1–64` studs (Alt/Option picks material; Fill -> Replace swaps in a region). Block in big zones, wobble edges with a `1/3` brush (no straight edge `> 20` studs), then interleave tiny dabs. Paint wear in doorways/hollows/shorelines, paint `Ground`/`Rock` **under** props, keep blocky materials (`Brick`, `WoodPlanks`, `Concrete`, `Pavement`) off slopes (use meshes), and `CopyRegion`-snapshot before big solo passes (avoid concurrent Team Create edits).
- **Colormap import:** `1 px = 4` studs, max `4096x4096`. Paint **hard, aliased** exact Roblox RGB index colors (Grass `[106,127,63]`, Water `[12,84,92]`, Snow `[195,199,218]`) as **PNG**—antialiasing/JPEG snap borders to wrong materials; touch up narrow paths after import.
- **Colour grading:** `Terrain:SetMaterialColor(mat, color)` tints globally (`MaterialColors` isn't scriptable; `GetMaterialColor` errors on `Air`/`Water`). Keep luminance `> ~0.06` or textures crush flat. Lerp via `RunService.Heartbeat` (verify client-only isolation before local zone tints): `t = math.min(t + dt / secs, 1); terrain:SetMaterialColor(mat, from:Lerp(target, t))`.

### Procedural Surface Repainting (`SolidMaterial` Channel Only)
For large maps, repaint surface voxels via `execute_luau` by occupancy-gradient slope, world `Y`, and world-space `math.noise`. Writing **only `SolidMaterial`** through `WriteVoxelChannels` leaves shape and Shorelines water untouched (`RES = 4`, `CHUNK = 64` -> `262,144` voxels << `4,194,304` limit; test on a copy if Shorelines isn't upgraded). Protect hand-painted paths/hazards with a `REPAINTABLE` allow-list, yield `task.wait()` between chunks, and keep `RULES` in source control for deterministic re-runs (pad reads by 1 voxel if cliffs run along chunk edges).

```lua
--!strict
-- Repaint surface SolidMaterial by slope, height, and world-space noise (shape & water untouched).
local terrain = workspace.Terrain
local RES, CHUNK = 4, 64
local RULES = { cliff = 50, steep = 32, snowY = 220, beachY = 6, scale = 48, mix = 0.35 }
local REPAINTABLE: { [Enum.Material]: boolean } = {
	[Enum.Material.Grass] = true, [Enum.Material.LeafyGrass] = true, [Enum.Material.Ground] = true,
	[Enum.Material.Rock] = true, [Enum.Material.Slate] = true, [Enum.Material.Sand] = true, [Enum.Material.Snow] = true,
}

local function pick(deg: number, y: number, n: number): Enum.Material
	local s = n * RULES.mix * 15
	if deg >= RULES.cliff + s then return Enum.Material.Slate
	elseif deg >= RULES.steep + s then return Enum.Material.Rock
	elseif y > RULES.snowY + s * 4 then return Enum.Material.Snow
	elseif y < RULES.beachY + s * 0.5 then return Enum.Material.Sand
	elseif n > 0.25 then return Enum.Material.LeafyGrass end
	return Enum.Material.Grass
end

local function occAt(o: { { { number } } }, sz: Vector3, x: number, y: number, z: number): number
	return if x < 1 or y < 1 or z < 1 or x > sz.X or y > sz.Y or z > sz.Z then 0 else o[x][y][z]
end

local function paintChunk(minCorner: Vector3): number
	local r = Region3.new(minCorner, minCorner + Vector3.one * (CHUNK * RES)):ExpandToGrid(RES)
	local ch = terrain:ReadVoxelChannels(r, RES, { "SolidMaterial", "SolidOccupancy" })
	local mats, occ, sz, orig, nChg = ch.SolidMaterial, ch.SolidOccupancy, ch.Size, r.CFrame.Position - r.Size / 2, 0
	for x = 1, sz.X do for y = 1, sz.Y do for z = 1, sz.Z do
		if occ[x][y][z] > 0 and occAt(occ, sz, x, y + 1, z) < 1 and REPAINTABLE[mats[x][y][z]] then
			local g = Vector3.new(occAt(occ, sz, x - 1, y, z) - occAt(occ, sz, x + 1, y, z),
				occAt(occ, sz, x, y - 1, z) - occAt(occ, sz, x, y + 1, z), occAt(occ, sz, x, y, z - 1) - occAt(occ, sz, x, y, z + 1))
			if g.Magnitude > 1e-3 then
				local w = orig + Vector3.new(x - 0.5, y - 0.5, z - 0.5) * RES
				local m = pick(math.deg(math.acos(math.clamp(g.Unit.Y, -1, 1))), w.Y, math.noise(w.X / RULES.scale, w.Z / RULES.scale, 7.31))
				if m ~= mats[x][y][z] then mats[x][y][z] = m; nChg += 1 end
			end
		end
	end end end
	if nChg > 0 then terrain:WriteVoxelChannels(r, RES, { SolidMaterial = mats }) end
	return nChg
end
```
