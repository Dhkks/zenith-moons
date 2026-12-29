---
title: Roblox Worldbuilding reference
---

<!-- tldr:start -->
- Build worlds in 4 folders (`01_Layout`, `02_Primary`, `03_Medium`, `04_Detail`) from a 1-page brief; verify spawn-to-goal readability before dressing.
- Enforce 1 hero landmark (`>= 1.5x` height), `2–4` framing masses, odd-numbered story groups, `46`-stud station clear zones, and greyscale + no-shadow checks.
- Drive per-zone lighting/atmosphere on the client (`4 Hz` poll, `2.5 s` Sine tween); never let the server overwrite `Lighting`.
- Use seeded Bridson Poisson-disk scatter with `Include`-list terrain/floor raycasts, `GetPartsInPart` overlap checks, and client `PreRender` canopy sway (`<= 180` studs).
- Keep modular houses on a shared bottom-centre origin with `groundHouse` corner raycasts; greedy-merge voxel Parts by colour; validate player grid building synchronously on the server.
<!-- tldr:end -->

## World Brief Composition and Macro-to-Micro Workflow

Write a 10–15 line **World Brief** before placing geometry:
- **Fantasy & Play pattern:** one-sentence mood + ordered loop (`spawn -> goal 1 -> goal 2`), session length, concurrent player count.
- **Target & Scale:** mobile-first vs PC, `StreamingEnabled`, R15 (`~5` studs, `WalkSpeed = 16`, `JumpHeight = 7.2`) or custom rig height.
- **Style & Mood:** one style family + one lighting preset + `3–5` base RGB colours (ground, structure, foliage, sky/fog, trim) + `1–2` accents reserved for hero, interactables, and one game-wide pickup colour.
- **Hero, Districts, Paths & "Not this":** hero landmark (`>= 1.5x` taller than anything else, `>= 3–5°` angular size, visible from spawn/gates, within `~1000` studs or `Persistent`), single-purpose districts, path widths, `2–3` story moments, `3–5` explicit anti-patterns, and per-folder budgets.

### Macro-to-Micro Passes (`01_Layout` -> `04_Detail`)
1. **Layout / blockout:** Main paths `20–34` studs wide (measured; lighter/smoother than play space), spawn area `12–20` studs per simultaneous spawn facing the hero, hub plaza radius `40–70` studs (`< 15 s` to first station, `< 10 s` between stations at `16` studs/s), compression spaces `< 5 s` with ceiling `>= 3` avatar heights, arena clear height `>= 30` studs. Tag ground `LF_Ground` and keep-out paths/plazas/door fronts `LF_NoScatter`.
2. **Primary forms:** Buildings on flat pads (never tilted), cliffs, major trees, hero landmark.
3. **Composition check:** Inspect from player camera at close (`~10` studs), mid (`~50`), and far (spawn + max zoom) in `16:9` and phone landscape/portrait. Check focal hierarchy (`1` hero, `2–4` framing masses), leading lines, stepped heights, containment edges, negative space on paths/doorways (`46`-stud keep-clear around hub stations), and three reads: silhouette, blurred colour, and light (props hidden).
4. **Medium props:** Odd-numbered story groups (`1` large, `2` mid, `2–3` small) with `5–15%` variation; made objects align to walls/paths in `90°` steps (`+` a few degrees); never place bright lights in dead ends.
5. **Small detail:** Clumped scatter denser at edges/seams, never uniform sprinkle. Keep a dressed zone within `3k–10k` instances (`20–30%` headroom for VFX/UI).

### Starter Lighting Presets (`LightingStyle` + `PrioritizeLightingQuality`, `Atmosphere` replaces legacy `Fog*`)

| Mood | ClockTime | Brightness | Ambient / OutdoorAmbient | Atmosphere Density / Offset / Haze | Grade |
| --- | --- | --- | --- | --- | --- |
| Bright cartoon | 13.5 | 2.5 | 110,110,125 / 150,150,160 | 0.25 / 0.1 / 0.5 | Contrast 0.08, Sat 0.15, Bloom 0.5 |
| Golden hour | 17.6 | 2.2 | 90,70,70 / 130,100,90 | 0.35 / 0.2 / 1.5 | Contrast 0.1, Sat 0.1, SunRays 0.06 |
| Readable night | 0 | 0.6 | 60,70,110 / 80,95,140 | 0.3 / 0 / 0.5 | Contrast 0.1, Sat -0.1, Exposure 0.2 |
| Fog horror | 20.5 | 0.5 | 35,35,40 / 55,55,60 | 0.55 / 0 / 2.5 | Contrast 0.05, Sat -0.45 |
| Neon city | 22 | 0.4 | 40,30,60 / 60,45,90 | 0.4 / 0 / 2 | Contrast 0.15, Sat 0.2, Bloom 1.2 |

Keep `Ambient <= OutdoorAmbient` per channel; night is tinted, never black. Verify readability in greyscale (`ColorCorrectionEffect.Saturation = -1`), with shadows off (phones below quality `4` disable shadows), and with `>= 3:1` contrast on gameplay objects.

## Environment Art Styles and Zone Art Direction

Pick **one style family** per world (flat stylised, low-poly faceted, voxel/studs, hand-painted, PBR semi-real, or neon sci-fi); mixing styles only works across clean asset-class boundaries (e.g., stylised map + voxel enemies).
- **Measured style rules:** Two-tone cliffs use `SmoothPlastic` with top `55%` lighter, bottom `45%` darker + grass lip (vertex-colour cliff strata read patchy). Keep `Neon` glow to a few `%` on clean pieces and `<= ~1/6` (`16.7%`) max before bloom dissolves silhouettes. Never drop textured surfaces below `~0.06` luminance (textures vanish). Silhouettes must read as solid black at `30–40 px` tall and `30` studs against the sky.
- **Colour sampling & tier ladder:** Colours shift under lighting/tone mapping—always sample `SmoothPlastic` swatches in-engine (reference lighting baseline: `EnvironmentSpecularScale = 0.75`, `EnvironmentDiffuseScale = 0.85`, `OutdoorAmbient = RGB(124, 130, 142)`, `Atmosphere.Haze = 0.7`). Use a 5-rank detail ladder: hero centrepieces up to rank 5; repeated items cap at rank 2–3.

```lua
--!strict
export type Palette = { sky: Color3, body: Color3, trim: Color3, glow: Color3, glow2: Color3 }
local function derivePalette(hue: number, gold: boolean?): Palette
	local function hsv(h: number, s: number, v: number): Color3
		return Color3.fromHSV(h % 1, math.clamp(s, 0, 1), math.clamp(v, 0, 1))
	end
	return {
		sky = hsv(hue, 0.6, 0.4),
		body = hsv(hue, 0.4, 0.15),
		trim = if gold then Color3.fromRGB(224, 165, 48) else hsv(hue, 0.08, 0.7),
		glow = hsv(hue, 0.85, 0.9),
		glow2 = hsv(hue + 0.04, 0.75, 0.97),
	}
end
```

### Multi-Zone Reuse & Client Lighting Controller
- **Reuse budget per zone:** shared rock kit + `1–2` hero rocks; `1` trunk kit + `2–4` canopy meshes; `1` unique hero landmark (`>= 1.5x` height); `50%` shared props + `6–12` unique; `2–3` shared skies; `3` fixed QA review cameras per zone (gate, landmark, reverse).
- **Blended borders (`50–150` studs):** blend ground wide, intermix props in the middle third, shift lighting near the far edge. Gap-fill beside gates to block floor/enemy leaks while exposing the next landmark's skyline.
- **Client-only `Lighting`:** The server must never write `Lighting` or it overwrites client blends. Poll `HumanoidRootPart.Position` at `4 Hz` (`0.25 s`) against `ZoneVolume`-tagged parts (overlapped slightly for hysteresis; ignore `nil` so gaps don't flash), tween `Lighting`, `Atmosphere`, and `ColorCorrectionEffect` over `2.5 s` (`Sine`, `InOut`), and apply instant (`0 s`) swaps under teleport fades. Because `Sky` cannot tween, swap it only inside tunnels, gate arches, or dense haze. Use one camera-following `ParticleEmitter` box for ambient motes/weather.

```lua
--!strict
local CollectionService = game:GetService("CollectionService")
local function zoneAt(pos: Vector3): string?
	for _, vol in CollectionService:GetTagged("ZoneVolume") do
		if vol:IsA("BasePart") then
			local lp = vol.CFrame:PointToObjectSpace(pos)
			local h = vol.Size / 2
			if math.abs(lp.X) <= h.X and math.abs(lp.Y) <= h.Y and math.abs(lp.Z) <= h.Z then
				return vol:GetAttribute("ZoneId") :: string?
			end
		end
	end
	return nil
end
```

## Foliage Props Scatter and Wind Sway

### Ecological Scatter & Production Numbers
- **Kit sizing:** A `50–90` model kit covers a full realm (measured: `617` placements from `87` models / `439` meshes). Mix species unevenly (measured forest: `40/54/18/11/5` across 5 species) and use a **long-tail scale curve** `0.7 + 2.3 * rng:NextNumber() ^ 3` so most trees are small-to-mid with a few giants (`crown yaw 14–22°`, `tilt <= 4°`).
- **Keep-outs & alpha cards:** Clear `46` studs around hub stations and `>= 45 + canopyRadius` from gates. For leaf alpha cards (`SurfaceAppearance.AlphaMode = Transparency`), set `MeshPart.Transparency = 0` (`0.01` may render opaque; `>= 0.02` causes soft-blend sorting bugs) and `DoubleSided = true` on leaf cards only.
- **Grounding & overlap gotchas:** Never use exclude-self raycasts for grounding (they hit neighbouring props)—use `RaycastFilterType.Include` with `{ workspace.Terrain, floorFolder }` and a 5-point footprint check (`centre + 4 corners`). Sink grass/flowers `0.15` studs (`0.1–0.3` for rocks/plants). Use `workspace:GetPartsInPart` for overlap checks (`GetPartBoundsInBox` over-reports on large mesh AABBs).
- **Physics & streaming:** Canopies `CanCollide = false` (simple cylinder/box collider on trunks only); small litter `CastShadow = false`, `CanTouch = false`, `CanQuery = false`, `RenderFidelity = Automatic`; group scatter into non-persistent per-area Models so streaming unloads them cleanly. Store manual designer overrides separately so re-seeding never wipes them.

### Seeded Bridson Poisson-Disk Scatter & Client Canopy Sway
- Bridson constants: `attempts = 30`, grid `cell = spacing / math.sqrt(2)`, check neighbours `-2..2`, footprint radius `spacing * 0.25`, yield every `200` iterations.
- `Workspace.GlobalWind` drives Terrain `Decoration` grass and `ParticleEmitter` (`WindAffectsDrag`), **not** tree meshes. Animate tagged `"SwayTree"` canopies client-side on `RunService.PreRender` within `180` studs (note: client `CFrame` sway is visual-only; server raycasts see the static CFrame):

```lua
--!strict
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local RADIUS, AMP = 180, math.rad(2.5)
type Entry = { part: BasePart, pivot: CFrame, rel: CFrame, freq: number, phase: number }
local entries: { Entry } = {}
for _, tree in CollectionService:GetTagged("SwayTree") do
	if tree:IsA("Model") then
		local pivot = tree:GetPivot()
		for _, p in tree:GetDescendants() do
			if p:IsA("BasePart") and p.Anchored and p:GetAttribute("Foliage") == true then
				table.insert(entries, {
					part = p, pivot = pivot, rel = pivot:ToObjectSpace(p.CFrame),
					freq = 0.25 + math.random() * 0.15, phase = math.random() * 6.283,
				})
			end
		end
	end
end
RunService.PreRender:Connect(function()
	local cam, t = workspace.CurrentCamera.CFrame.Position, os.clock()
	for _, e in entries do
		if (e.pivot.Position - cam).Magnitude <= RADIUS then
			local a = math.sin(t * e.freq * 6.283 + e.phase) * AMP
			e.part.CFrame = e.pivot * CFrame.Angles(a * 0.6, 0, a) * e.rel
		end
	end
end)
```

## Modular House Kits and Blockout-to-Mesh Swaps

### Modular House Metrics & Roof Math
Author against R15 proxies (`5` studs classic, `6.5` tall) on a `2`-stud modular grid (`8 x 2 x 12` wall pieces):
- **Dimensions:** Door `3.6–4 x 7.5–8`; storey `10–12` (interiors `2–3` avatar heights so the camera doesn't clip); wall thickness `1–1.4`; windows `1.8–2.8 w x 3–3.8 h` (sill `3–4` up, glass recessed `t/2`, gap between openings `>= 0.6`); plinth `0.5–0.9` (must exceed terrain height delta under footprint); step rise `0.3–0.5`.
- **Roof:** Pitch `40–60°` (`45–50°` typical), eave overhang `1.4–1.9`, gable `1.2–1.65`, edge thickness `0.9`, roof `40–50%` of side silhouette. Underside formula: `under(x) = eave_z + (hx - |x|) * tan(pitch)`. For thick block walls, pass outer face `hx + t/2` so the outer wall corner doesn't poke `(t/2) * tan(pitch)` above the roof underside.
- **Budgets & geometry gotchas:** A 1-segment bevel turns a 12-tri box into `~44` tris (`blocks_per_course * courses * 44`); keep bevel width `<= 1/3` thinnest piece and triangulate (`min_vertices = 5`, keep custom normals) right after bevel. Split house into modules (`Walls`, `Roof`, `Chimney`, `Trim`, `Glow`, `Door`) sharing bottom-centre `(0, 0, 0)` origin (measured totals: `~13.4k–13.8k` tris across 7–8 modules, building wall ceiling `6k–10k`). Run a whole-house floating-shell check (gap `0.02`). Disable wall mesh collision and use invisible anchored box `Part`s per wall run so `Box`/`Hull` collision doesn't seal doorways; roof = `Hull`; trim/glow = non-colliding. Add `SurfaceLight`/`PointLight` at windows because `Neon` casts no world light.

```lua
--!strict
-- Ground a house so all 4 corners + centre sit on terrain; returns slope delta (must be < plinth height)
local function groundHouse(house: Model, sink: number): number?
	local pivot, size = house:GetPivot(), house:GetExtentsSize()
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { house }
	local lo: number?, hi: number? = nil, nil
	for _, f in { Vector2.new(-0.5,-0.5), Vector2.new(0.5,-0.5), Vector2.new(-0.5,0.5), Vector2.new(0.5,0.5), Vector2.zero } do
		local hit = workspace:Raycast(pivot:PointToWorldSpace(Vector3.new(f.X * size.X, 200, f.Y * size.Z)), Vector3.new(0, -400, 0), params)
		if hit then
			lo = if lo then math.min(lo, hit.Position.Y) else hit.Position.Y
			hi = if hi then math.max(hi, hit.Position.Y) else hit.Position.Y
		end
	end
	if not lo or not hi then return nil end
	house:PivotTo(pivot + Vector3.new(0, lo - sink - pivot.Position.Y, 0))
	return hi - lo
end
```

### Blender-to-Studio Kit Rules & Blockout Swap
- **Limits:** `1 Blender unit = 1 stud = 0.28 m`; `<= 20,000` tris/mesh; `1` material slot and `1` UV set in `0..1`; OpenGL normals `(127, 127, 255)`; `1024x1024` practical texture ceiling (`~50 px/stud`, `32 px/stud` min for stone). GLB rotates `180°` around Y (`-Y` -> Roblox `-Z`); FBX needs `Apply Scalings = "FBX Unit Scale"`.
- **Traps:** `MeshPart` with `TextureID` ignores `Material` changes (export 1 mesh per colour with no texture to use Roblox `Material` + `Color`); vertex colours multiply with `MeshPart.Color` (set `Color` to white when using vertex colours); fresh uploads take `20–60 s` before `PreloadAsync` succeeds.
- **Blockout swap:** Name greybox models `Blockout_<Module>` (or set `Module` attribute), compute `bottomCentre = frame * CFrame.new(0, -size.Y / 2, 0)` from `GetBoundingBox()`, scale if `FitMode == "height"`, `PivotTo(bottomCentre)`, and turn original blockout parts invisible (`Transparency = 1`, `CastShadow = false`) as colliders.

## Voxel Style Kits Greedy Part Merging and Studs

- **Grain & scale:** Set voxel grain to `1/40–1/60` of the longest axis (`0.3–0.5` studs for a 20-stud prop; stay `>= 0.3` studs). A 20-stud showpiece holds `~300–3,000` cells; keep merged Studio voxel builds `< 1,000` Parts (measured: X-merging cut a `1,216`-cell pedestal to `459` Parts). For Blender voxel meshes, export **one mesh per colour** (instances cleanly) and keep each part `<= 6.5k` tris.
- **Studs & shading:** Real stud geometry costs `~20` extra tris/stud face—use texture overlays instead (`4x4`-stud transparent image tiled at `StudsPerTileU/V = 8` on top-facing `Texture` for `Part`s, or `SurfaceAppearance` on `MeshPart`s; keep `Neon`, `Glass`, and metal smooth). Painted stud ratios: `44%` cell width, top/left rim `x1.32`, bottom/right `x0.62`, cap `x1.07`. Use **three-tone shading** (shadow `~45%` dark mixed toward body, lit top `~40%` toward light—5-step ramps turn yellow olive).
- **Outlines & `Highlight`:** Near-black `#060808–#0a0b17`; inverted hull (`0.16` studs on `0.5` grain) doubles triangles. `Highlight` has a hard client cap (`255` max simultaneous in Oct 2026 docs; older limits `~31`; extras silently drop). Cap voxel particles at `~40` alive/object (`0.05–0.3` studs), pause `> 150` studs, and halve on low graphics.
- **Gotchas:** Quantise near-identical colours to a palette before greedy merging or runs won't merge; set `CastShadow = false` on all `Neon` parts; re-test hitboxes after resizing voxel enemies.

```lua
--!strict
-- 2D Greedy Part Merger per Y layer (quantised grid[y][z][x] = { color: Color3, neon: boolean })
local function buildVoxelLayer(layer: { { { color: Color3, neon: boolean }? } }, y: number, w: number, d: number, size: number, origin: CFrame, parent: Instance)
	local used: { [number]: boolean } = {}
	local function same(a, b) return a and b and a.color == b.color and a.neon == b.neon end
	for z = 1, d do
		for x = 1, w do
			local cell = layer[z] and layer[z][x]
			if cell and not used[z * 10000 + x] then
				local lx = 1
				while x + lx <= w and not used[z * 10000 + x + lx] and same(cell, layer[z][x + lx]) do lx += 1 end
				local lz = 1
				while z + lz <= d do
					local ok = true
					for i = 0, lx - 1 do
						if used[(z + lz) * 10000 + x + i] or not same(cell, layer[z + lz] and layer[z + lz][x + i]) then ok = false break end
					end
					if not ok then break end
					lz += 1
				end
				for dz = 0, lz - 1 do for dx = 0, lx - 1 do used[(z + dz) * 10000 + x + dx] = true end end
				local p = Instance.new("Part")
				p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
				p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
				p.Color, p.Material, p.CastShadow = cell.color, if cell.neon then Enum.Material.Neon else Enum.Material.SmoothPlastic, not cell.neon
				p.Size = Vector3.new(size * lx, size, size * lz)
				p.CFrame = origin * CFrame.new((x - 1 + lx / 2) * size, (y - 0.5) * size, (z - 1 + lz / 2) * size)
				p.Parent = parent
			end
		end
	end
end
```

## Grid Placement and Player Building Systems

### Grid Math & Studio Kit Audit
Use a shared `GridMath` module (`CELL = 4`, `LAYER = 4`). Keep walls/fences on an **edge grid** `(x, y, z, side)` (`side 0 = -X`, `1 = -Z`) separate from the cell occupancy grid so walls don't block adjacent furniture. Pack integer cell keys (`0..1023`/axis) as `x + z * 1024 + y * 1048576`. Audit Studio kits by flagging any top-level `Model` whose pivot is `> 0.01` studs off the `4`-stud grid or `> 0.001` quarter-turns off `90°` (`PrimaryPart.PivotOffset` overrides `WorldPivot` when `PrimaryPart` is set).

```lua
--!strict
local CELL, LAYER = 4, 4
export type Footprint = { w: number, d: number, h: number }
local function rotatedSize(fp: Footprint, r: number): (number, number)
	return if r % 2 == 1 then fp.d else fp.w, if r % 2 == 1 then fp.w else fp.d
end
local function localPivot(x: number, y: number, z: number, fp: Footprint, r: number): CFrame
	local w, d = rotatedSize(fp, r)
	return CFrame.new((x + w / 2) * CELL, y * LAYER, (z + d / 2) * CELL) * CFrame.Angles(0, r * math.pi / 2, 0)
end
local function anchorNear(localPt: Vector3, fp: Footprint, r: number): (number, number)
	local w, d = rotatedSize(fp, r)
	return math.floor(localPt.X / CELL - w / 2 + 0.5), math.floor(localPt.Z / CELL - d / 2 + 0.5)
end
```

### Client Ghost, Server Validation & Persistence
- **Client ghost:** Clone preview at `0.4–0.5` transparency, `CanCollide/CanQuery/CanTouch = false`, add a `Highlight` (`OutlineTransparency = 1`, `FillTransparency = 0.5`, valid `RGB(80,255,120)`, invalid `RGB(255,70,70)`), lerp visuals over `0.05–0.08 s`. Raycast `500` studs using **`UserInputService:GetMouseLocation()` + `Camera:ViewportPointToRay()`** (never `ScreenPointToRay()`, which breaks on top-bar inset) with an `Include` list of plot floors. On touch, drag then confirm via `ContextActionService` (never place on finger-release).
- **Server validation:** Check plot ownership, `ItemDefs[itemId]`, integer guard (`typeof(v) == "number" and v == v and math.floor(v) == v and math.abs(v) < 1e6`—`v == v` blocks `NaN`), `0 <= r <= 3`, rate limit (`>= 0.08 s`), plot cap (`MAX_ITEMS_PER_PLOT = 400`), inventory, bounds (`x + w <= sizeX`), and full `cx, cz, cy` occupancy loop. **Never yield** (`DataStore`, `task.wait`) between occupancy check and commit. For free/sub-grid decor (`1`-stud grid, `15°`/`45°` yaw), shrink `GetPartBoundsInBox` by `0.05–0.1` studs/side.
- **Saving & streaming:** Store compact `{ itemId, x, y, z, r }` records (`~25–35` chars JSON each -> `~12 KB` for `400` items vs `4 MB` DataStore limit). On load, spawn in batches of `20–50` per `task.wait()`, revalidate against current bounds/rules, and refund invalid items with a notice (never silently delete). Set placed models to `ModelStreamingMode.Atomic` and call `RequestStreamAroundAsync` on the player's plot when entering build mode. Watch worst-case totals (`20 players * 400 items * 12 parts = 96,000` parts).


## Urban Building and Japanese Street Anatomy

Use real-world architectural rhythm and the `$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/proportions_lib.py` (`unit="studs"`) calculator when blocking urban hubs, cities, and anime streets (remember to widen doors/aisles `~20%` for 5-stud R15 + `PathfindingService` clearance):

- **Urban building taxonomy:**
  - **Residential:** `20–30%` window-to-wall ratio (WWR), `2.7–3.0 m` (`~9.6–10.7` stud) storey height, **balcony cheek walls** for real shadow depth, louvered AC units, `0.9–1.2 m` parapet with coping. Watch thin sky-tinted glass railings disappearing against the sky.
  - **Office / tower:** `30–40%` WWR, `3.6–4.3 m` (`~12.9–15.4` stud) storey height, explicit **spandrel panels** between floor glazing, no residential balconies, podium+tower setback, MEP mechanical floors every `15–20` storeys, interior floor-slab blockout behind glass facades, and lightning rod + obstruction beacons on tall roofs.
  - **European:** even structural bay grid, piers/pilasters, pitched or mansard roof mandatory.
  - **Japanese house:** modern *ikkodate* (flat roof, corrugated panels, compact laundry balcony) vs traditional *minka* (deep eaves, *engawa* veranda, *shoji* lattice).
  - **Flagship HQ:** pick **one** clear differentiation axis (material contrast, massing taper, monumental canopy, or sculptural curve)—never pile all four together.
- **5 Japanese street typologies:** *Akihabara* (vertical stacked signboards), *Harajuku* (boutique facades + awnings), *Covered Arcade* (overhead glass/truss vault), *Under-viaduct (`gādo-shita`)* (heavy concrete piers + recessed stalls), and *Station Plaza* (wide paving + taxi/bus loop + clock landmark).
- **Japanese street dressing grammar:** utility poles with sagging overhead wires and small stickers, vending machines, narrow **`roji` alleys** (`0.3–1.5 m` wide every 3–5 buildings), closed **roller shutters (`shattā`)** to plausibly avoid modeling every shop interior, coin parking lots, konbini storefronts (use parody brand names), authentic road markings (white/yellow/blue lines, vertical stop markings, painted diamond warnings `~30 m` before crosswalks), and 6 signboard types (*tate-kanban*, *tsukidashi* projecting signs, A-frame chalkboards, *noren* curtains, *nobori* flags, neon strips).
- **Interior space checklist:** always include a dedicated **Circulation/Aisle MUST** (`>= 0.75–0.9 m` real / `>= 5` studs Roblox playability) separate from desk/prop spacing.
