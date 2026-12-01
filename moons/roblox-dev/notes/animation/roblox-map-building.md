---
title: Roblox Map Building reference
---

<!-- tldr:start -->
Comprehensive Roblox map-building reference covering scriptable vs locked Studio MCP APIs, measured rendering/capture/water/Asset-Privacy traps, LightingStyle and Atmosphere genre presets, PBR MaterialVariant and 512px skybox cubemap math, procedural WriteVoxels terrain and water/grass draw budgets, Blender alpha-foliage and scan decimation, architectural scale metrics, anti-uniform ecological scatter and directional decay, 5 genre style presets, and 4-gate visual/walkability/budget QA.
<!-- tldr:end -->

## Studio Map APIs Measured Gotchas and Asset Privacy

### Scriptable vs Locked Studio MCP APIs

In `execute_luau` (measured on Studio `0.744`), plan around what is writable vs engine-locked:

- **Writable:** `Lighting.LightingStyle` (`Soft`/`Realistic`), `PrioritizeLightingQuality`, `ShadowSoftness`, `EnvironmentDiffuseScale`/`EnvironmentSpecularScale`, `MaterialVariant` maps/pattern/`StudsPerTile`, `SurfaceAppearance` maps/`AlphaMode` (`MeshPart` only), `MaterialService:SetBaseMaterialOverride`, `Terrain:WriteVoxels` / `WriteVoxelChannels` / `SetMaterialColor`, `SoundService.AmbientReverb`, `ModuleScript.Source`, and `PathfindingService:ComputeAsync` (runs in **Edit mode**).
- **Blocked / non-scriptable:** `Lighting.Technology` (deprecated, `RobloxScriptSecurity`), `MaterialService.Use2022Materials`, `Terrain.Decoration`/`GrassLength`, `Workspace.ExpandedTerrain` custom `*Slot` APIs, `HeightmapImporterService`, `AssetImportService`, `MeshPart.MeshId`, `AssetService:CreateAssetAsync` (returns unavailable in MCP), and direct writes to `MeshPart.CollisionFidelity` (silently ignored—rebuild via `part:ApplyMesh(AssetService:CreateMeshPartAsync(Content.fromUri(part.MeshId), { CollisionFidelity = target }))`, which preserves `SurfaceAppearance` and size).
- **Idempotent phase folders:** `ChangeHistoryService:FinishRecording(Cancel)` does not undo partial geometry from a failed `execute_luau` call. Clear each named phase folder at the start of its build script. Also note `GetBaseMaterialOverride` may return a material's own name when unset—explicitly clear only materials you overrode via `SetBaseMaterialOverride(mat, "")`.

### Geometry, Capture, Water, and Loading Traps

- **Primitive and GLB axes:** `WedgePart` rises toward `+Z`. `Cylinder` parts lie along local `X` (rotate `CFrame.Angles(0, 0, math.pi / 2)` upright). `Ball` parts preserve non-uniform `Size` via script. Minimum part size is `0.001` (physics floor `0.05`); max `2048`. Blender `(x, y, z)` imports to Roblox MeshPart `(-x, z, y)`—author asset front along Blender `-Y` to face Roblox `-Z`, and always place inserted models with `PivotTo` (`insert_asset` rotates toward the camera; `InsertService:LoadAsset` keeps unrotated bottom-center origin).
- **`screen_capture` unlit-room bug:** Passing `camera_position`/`look_at_position` captures before local light clusters refresh, turning Point/Surface/Spot-lit interiors nearly black. Always move `workspace.CurrentCamera.CFrame` in `execute_luau` first, then call `screen_capture` with **no** camera arguments. Never run parallel `screen_capture` calls, keep Studio focused and display awake (textures stream back over a few seconds after wake), and note the wide `~2.8:1` viewport aspect stretches frame edges.
- **Stale Edit water and raycast blind spot:** After `~8` terrain rewrites, Edit mode can display phantom water sheets where `ReadVoxelChannels` shows none—always judge and photograph terrain maps in **Play mode** (Client camera pinned via `BindToRenderStep` + `RequestStreamAroundAsync`). Newly written `Terrain:FillBlock` water is also invisible to `workspace:Raycast(IgnoreWater = false)` for `1–2` frames, whereas `Terrain:ReadVoxels` sees `Water` immediately—check the voxel above ground hits during scatter.
- **Tinting and night glass:** `MaterialVariant.ColorMap` multiplies by `Part.Color` (default grey `(163,162,165)` darkens by `~36%`)—use white `(255,255,255)` or an explicit tint. `SurfaceAppearance` (`Overlay`) ignores `Part.Color` (use `SurfaceAppearance.Color`). `Enum.Material.Glass` turns milky grey in dark night interiors and draws seams on open doors—use `SmoothPlastic` at `Transparency = 0.9` for large night windows.
- **`PreloadAsync` and May 2026 Asset Privacy:** `PreloadAsync` can report `Failure` in callbacks for raw image IDs that render fine, and broken IDs can hang `execute_luau`—wrap in `task.spawn` with a timeout. New accounts/groups default to Asset Privacy ON: grant `assetPrivacy = "openUse"` (images/decals/meshes only) or `PATCH /asset-permissions-api/v1/assets/permissions` (`Universe` + `Use` + `grantToDependencies = true`). Models, Packages, and Audio are **always Restricted**; upload under the place's owner account/group (or via MCP `upload_image`).
- **Core Luau map-operation primitives:** Keep reusable helpers for two-wedge triangle fill, face alignment, linear/curve arrays, slope/height terrain painting, spline paths/rivers, and Poisson clustered scatter (native Roblox scatter/splines/SDF remain future roadmap features).

## Lighting Atmosphere PBR Materials Skyboxes and Audio

### `LightingStyle`, Local Light Costs, and Starter Presets

- **Modern modes & low-end fallback:** Use `LightingStyle = Realistic` + `PrioritizeLightingQuality = true` (modern Future), `Soft` + `true` (ShadowMap), or `Soft` + `false` (bright retro/simulator). Because `Realistic` falls back to `Soft` on low graphics (making local lights much brighter) and shadows turn off below quality level **`4`**, never use `Ambient = (0, 0, 0)` on horror maps, moderate light `Brightness`, and keep readable albedo contrast/AO.
- **Local light rules:** Hard range cap is **`120` studs** (one `120`-stud light beats four `60`-stud lights). Shadowed cost order: **`SpotLight` (`Angle < 120°`) < `SurfaceLight` < `PointLight`**. Keep **`1–3` shadowed lights/room** and **`<= ~8` shadowed visible at once**; mount lights in `Attachment`s, set `CastShadow = false` on lamp fixtures, avoid single floor slabs `> 128` studs (breaks local-light range evaluation), never flicker shadowed lights by toggling `Enabled` (tween `Brightness` + Neon color), and keep moving objects outside shadowed light radii (movement triggers shadow-map rebuilds even with `CastShadow = false`).
- **Tuned genre lighting presets (RGB `0–255`):**
  - **Simulator (`Soft`):** `PrioritizeLightingQuality = false`, `Brightness = 2.5`, `ClockTime = 13.5`, `GeoLat = 30`, `Ambient = (140,140,150)`, `OutdoorAmbient = (150,150,160)`, `EnvDiffuse = 1`, `EnvSpec = 0.2`, `ShadowSoftness = 0.3`, `Atmosphere(Density=0.25, Offset=0.1, Haze=0, Glare=0)`, `Bloom(0.5–1 / 24 / Threshold 1.8–2.0)`, `ColorCorrection(Sat +0.15..0.2, Contrast 0.05..0.1)`.
  - **Liminal / Backrooms (`Realistic`):** `Ambient = (135,127,95)`, `Exposure = +0.45`, per-cell unshadowed `SurfaceLight(Bottom, Range=20, Brightness=2, Angle=150)` (narrower angles create wall hotspots), `AmbientReverb = Hallway`.
  - **Night Horror (`Realistic`):** `PrioritizeLightingQuality = true`, `GlobalShadows = true`, moon `Brightness = 3`, `OutdoorAmbient = (110,120,150)`, `Exposure = +0.5`, `GeoLat = -40`, `ClockTime = 22.5` (places full moon behind north landmark), warm shadowed `PointLight(255,190,130, Range=12–16, Brightness=1–2)`. For night interiors with a distant skyline, keep `Atmosphere.Density ~0.12` (`0.34` swallows city lights), `Ambient = (30,32,40)`, `Exposure = +0.6`.
  - **Golden-Hour Nature (`Realistic`):** Match `ClockTime`/`GeoLat` to a `10–20°` HDRI sun (`14°` valley backlight), `OutdoorAmbient = (170,162,156)`, `Exposure = +0.35`, `Atmosphere(Density=0.30, Offset=0.25, Haze=1.5, Glare=1.5)` with warm-grey haze (avoids orange stripe reflection on water), `SunRays(0.12 / 0.6)`, `EnvDiffuse = 1`, `EnvSpec = 1`, `AmbientReverb = Forest`.

### PBR Maps, `512px` Skybox Math, and Audio

- **PBR pipeline:** Roblox requires **OpenGL `+Y` tangent-space normals** (`nor_gl` on Poly Haven, `*_NormalGL` on ambientCG). Split packed `arm` maps (`G -> RoughnessMap`, `B -> MetalnessMap`; lightly multiply AO into `ColorMap` if desired, and add `~+0.1` roughness if Fresnel looks overly wet). Author **`1K`** default (`~64 px/stud`, `StudsPerTile ≈ real_meters / 0.28`), **`2K`** hero, upload as `Image` (avoids legacy Decal downscale). Use `MaterialVariant` (`Organic` for rock/dirt/carpet/foliage, `Regular` for brick/planks/tile) on parts/terrain, `SurfaceAppearance` on unique `0..1` UV meshes, and PBR `Decal`/`Texture` sparingly (`+1` draw call each).
- **Skybox `512px` limit & face vectors:** `1024x1024` PNG faces load as Decals but **fail silently in `Sky`**. Slice HDRIs to **`512x512`** PNGs and bake azimuth rotation into the slice rather than relying on `SkyboxOrientation` (which `Atmosphere` does not re-render for). Exact face pixel `(u right 0..1, v down 0..1)` to direction vector:
  - `SkyboxFt` (`-Z`): `(2u-1, 1-2v, -1)` | `SkyboxBk` (`+Z`): `(1-2u, 1-2v, 1)`
  - `SkyboxRt` (`-X`): `(-1, 1-2v, 1-2u)` | `SkyboxLf` (`+X`): `(1, 1-2v, 2u-1)`
  - `SkyboxUp` (`+Y`): `(1-2v, 1, 1-2u)` | `SkyboxDn` (`-Y`): `(2v-1, -1, 1-2u)`
- **Audio stack & atlas trick:** Layer a 2D ambient bed (`SoundService`, `Volume 0.15–0.35`), 3D emitters (`InverseTapered`, `Min 3–10`, `Max 25–80`), random pitch-varied 3D one-shots (`0.9–1.1`), and zone `AmbientReverb`. To conserve upload quotas, pack many one-shots into a single audio atlas and play slices via **`Sound.PlaybackRegion`** (e.g., 26 SFX in 1 upload). Enable `SoundService.AcousticSimulationEnabled` with `AudioPlayer -> AudioEmitter -> AudioListener` and `BasePart.AudioCanCollide` for real door muffling and hall echo.

## Procedural Terrain Water Foliage and Scan Prep

### Heightfield Terrain, Water, and Grass Budgets

- **`WriteVoxels` / `WriteVoxelChannels` rules:** Resolution is strictly **`4`** studs; expand regions with `Region3:ExpandToGrid(4)` and keep each call under **`4,194,304` voxels** (a `300x300x128` stud volume is `184,832` voxels = 1 call). Compute smooth vertical occupancy via `math.clamp((height - y0) / 4, 0, 1)`.
- **Slope/height material painting:** Steep `> 36°` -> `Rock`; lake shore band -> `Mud`; stream bed -> `Sand` (pebble override); paths -> `Ground` (`< 10°`); forest floor/hills -> `LeafyGrass`; open walkable flats (`< 18°`) -> `Grass`. Expanded Terrain (`62` custom materials) needs manual Studio setup plus `>= 64`-stud thickness under small streaming radii; scriptable maps should override base materials via `SetBaseMaterialOverride` + `SetMaterialColor`.
- **Water draw-call and stream minimums:** Measured in Play mode, `5,816` opaque Parts cost `~11` draw calls while a `2000x2000`-stud terrain-water sea cost **`344–364` draw calls + `~230k` tris**. Cap terrain water at **`~700` studs** around playable shores and extend distant ocean with one flat Part. Carve streams **`>= 10` studs wide and `>= 2.8` studs deep** (shallower streams vanish in `4`-stud voxels), sinking smoothly into the lake mouth. Tune realistic water around `WaterColor (28–30, 48–58, 42–52)`, `WaterTransparency 0.25–0.65`, `WaveSize 0.05–0.1`, `WaveSpeed 4–8` (stylized sea `#0D69AC`, transparency `0.3`, reflectance `0.15`).
- **Grass-blade masking & sunk-mesh shadows:** Terrain grass decoration costs **`181k–312k` tris/view** (`~45%` of view triangles on rural exteriors). Always paint `Mud` or `Ground` underneath buildings and porches so grass blades do not clip through floorboards. On large rocks/cliffs sunk into terrain, set **`CollisionFidelity = Box`** on the visible `MeshPart` (with a separate invisible collider if walkable) to eliminate sun-mismatched dark patches from sunk collision hulls.

### Blender Scan Prep and Alpha Foliage Cards

- **GLB export contract:** Keep every mesh **`<= 20,000` triangles** and `1` material per `MeshPart`. Export GLB with `use_selection=True, use_active_scene=True, export_apply=True, export_yup=True`, Scene Units `None` (`1 BU = 1 stud`), bottom-center origin, front along `-Y` (avoid Open Cloud FBX scale/color drift; `use_active_scene=True` blocks stray scenes).
- **Photogrammetry scan prep:** Rescale metric scans by `1 / 0.28`, **weld UV-seam duplicate vertices first** (`remove_doubles` at `1e-4`) before Collapse Decimate (otherwise seam splits stall decimation above `20k` tris while Blender keeps per-corner UVs intact), and strip Blender `.001` suffixes when binding procedural material lookups. In Blender 5.x Cycles baking, wire Metallic through an Emission shader and bake `EMIT` (no native `METALLIC` pass), set Normal/Roughness/Metalness images to `Non-Color`, and use `scene.cycles.samples`.
- **White-blob scan deduplication bug:** If an uploaded GLB scan renders flat white (black in shade) despite Approved `SurfaceAppearance` maps, Roblox's byte-deduplication can reuse a broken 3D import—re-encode embedded JPEGs (e.g., quality `90`) to force fresh asset hashes, or swap to a sibling scan if it still fails.
- **Alpha leaf-card foliage:** Author clump cards with tight polygon cutouts around opaque leaves (`~33%` less overdraw, `~60%` fewer tris) and avoid deep overlapping stacks. Plain GLB alpha on `MeshPart.TextureID` renders cutouts **black** at `Transparency = 0`—apply **`SurfaceAppearance` with `AlphaMode = Transparency` and `MeshPart.Transparency = 0`** (crisp depth sorting, clean water/DOF, shaped shadows, normal maps; fallback `Transparency = 0.02` on `TextureID` only if untextured PBR). Tint warm CC0 grass/reeds cooler green (`#9DB47A`), set `RenderFidelity = Automatic`/`Performance`, disable `CastShadow` on undergrowth/distant foliage, and reuse `2–3` mesh seeds scaled `0.85–1.2` with `SurfaceAppearance.Color` tinting for instancing.

## Scale Metrics Level Layout Ecology and Decay

### Movement Ballistics, Sightlines, and Phone Readability

- **Scale & ballistics:** `1 stud = 0.28 m` (`1 m = 3.571 studs`). Classic avatar is `~5–5.12` studs tall (`WalkSpeed = 16`, `JumpHeight = 7.2`, `Gravity = 196.2`, `FOV = 70°`). Max flat running jump is `~8.7` studs (`8.2` at `JumpPower = 50`). Keep critical-path jumps **`<= 6` studs flat / `<= 4` climbing** for mobile accessibility, blocking walls `>= 10–12` studs, and decorative railings `<= 3`. On a `300x300` map (`18.75 s` edge-to-edge), space POIs every `80–130` studs (`5–8 s`).
- **Spawn framing & readability:** Compose the spawn vista inside **`±40°`** (safe from 4:3 iPad to 19.5:9 phones) and keep the first **`~60` studs** ahead of spawn completely clear of overhead beams or gates so the distant hero landmark ("weenie") reads unobstructed. Keep sign text `>= 3` studs tall at `40+` studs (`>= 1.5` up close), `>= 4.5:1` plate contrast, `<= 2` words; separate paths from ground by hue plus **`>= 1.5:1`** luminance; keep all part dimensions **`>= 0.3` studs** to avoid phone shimmer.

### Stylized vs Realistic Architecture Dimensions (Studs)

Real metric dimensions (`0.28 m/stud`) naturally feel `~20%` roomier to `5`-stud Roblox avatars:

- **Stylized Simulator (`4`-stud grid, whole studs for `TopSurface = Studs`):** Spawn plaza `40–60`, main path `12–16` (secondary `8–10`), doors `8 x 12`, ceilings `>= 14`, arch gates `12 tall x 18 wide`, interact pads `8x1x8` (min `6x6`), hero landmark `40–80` tall on a `16`-stud plateau.
- **Realistic Architecture (`0.28 m/stud`):** Interior doors `4 x 7.5` (`3.5 x 7` cramped horror; widen to `4.6` with leaves open `70–100°` or use `PathfindingService` `agent.radius = 1.25`), exterior/double doors `6–7 x 8`, ceilings `10–11` (`14–20` halls/poolrooms), hallways `5–8`, windows `3.2 x 4.6` at sill `3`, walls `0.8` exterior / `0.5` interior, stairs `0.7` rise / `0.9` tread / `4` wide / `>= 9` headroom / `>= 5.35` mid-landings (use an invisible `WedgePart` collider over non-colliding visual steps), office cubicles `5.5` tall (blocks `5`-stud avatar sightlines), desks `2.68`, parking stalls `9.8 x 19.6` with `26.1` two-way aisles.

### Natural Scatter Ecology, Decay, and Hollywood Darkness

- **Anti-uniform scatter recipe:** Place Poisson-disc cluster centers weighted by moisture/slope -> populate `3–12` members per cluster with Gaussian falloff -> make **`20–30%`** bare/dead trunks plus fallen logs and stumps -> ring trunk bases with ferns/shrubs (hides terrain-seam intersections) -> preserve **`15–25%`** open glades -> vary scale `±25%`, full yaw, `0–6°` tilt -> hand-place `3–5` hero vistas.
- **Ecotones:** Grade transitions instead of hard borders—forest edges step `herb fringe -> shrub belt -> low-crowned mantle -> canopy`; shorelines step `reeds (<= 3.6 studs water) -> mud/stones -> alder/willow`; high ridges get stunted wind-bent `krummholz`; steep slopes get size-sorted scree.
- **Directional decay (`10–15` yr abandonment) & storytelling:** Drive all damage from water intrusion—upper-floor holes align directly beneath roof holes, peeling paint/mould cluster around leaks and seams, and fallen debris piles under holes while keeping walkable routes clear. Dress each room with `1` defining anchor piece, `2–3` secondary props, and `1` self-contained story anomaly. Use **Hollywood darkness**: dim cool shadowless fill + selective dark corners + backlit rim silhouettes + warm light pools guiding the critical path (never muddy albedos to fake darkness).

## Genre Map Presets and Hybrid Style Specs

### Custom Style Checklist

Before building any new map family, lock 10 items in a concise spec: nearest base family, scale metrics, PBR/material list (`StudsPerTile` + tint), prop density/clusters, decay rules, lighting/atmosphere preset, audio layers/reverb, layout grammar, fixed QA shots, and genre-specific "fake tells" to avoid.

### Five Proven Roblox Map Presets

- **1. Blocky Simulator (zero-upload all-Part pipeline):** Pick one of 5 layout grammars—Linear route, Hub-and-spoke, Symmetric plots, Two-row lane, or Vertical ascent. Pair `TopSurface = Studs` ground (whole-stud sizing) with `SmoothPlastic` props and `Neon` strictly on interactables, using 1 dominant BrickColor hue per zone (Meadow, Desert, Snow, Volcano, Candy, Space). Build low-poly props from primitives: `3–5`-sphere canopies, jittered icosahedron rocks (far cleaner than stacked blocks/octahedra), `3–4` flattened-sphere bushes, multi-sphere clouds, and wide low-squash hills.
- **2. Backrooms / Liminal:** `16x16` cell grid, `10`-stud ceiling, `0.6`-stud partitions, doorless `4–7`-stud openings, `2.2x4.4` ceiling troffers in aligned rows. Generate a spanning-tree maze, then remove most interior walls to merge rooms plus `1` pillar hall, `1` overly long dead-end corridor, `1` unlit dark wing, and `1` uncanny anomaly (e.g., head-height wall outlet). Use mono-yellow chevron wallpaper, damp beige `Organic` carpet, `2x2` ceiling tiles, even unshadowed `SurfaceLight(Angle=150)`, `120 Hz` mains hum, and zero windows, furniture, or exits.
- **3. Abandoned Horror House:** Two-storey metric Foursquare/farmhouse (`44x32` studs) on an elevated yard with a bent driveway. Use weathered CC0 PBR materials everywhere including trim (never flat untextured colors), push period furniture against walls so central paths stay clear for pathfinding, align a roof hole to a floor hole for a moonlight storytelling shaft, and light the `porch -> hall -> stairs` path with warm shadowed lamp pools (`LivingRoom` reverb + wind bed).
- **4. Realistic Nature Valley:** Generate an fBm heightfield (`±300` studs) ringed by outer horizon hills and invisible boundary walls, carving a lake basin and `>= 10x2.8`-stud stream. Rule-paint `MaterialVariant` terrain overrides, scatter `2–3` Blender tree/clump seeds per species keeping trees `>= 20` studs off paths and `>= 30` studs from spawn, align a `512x512` golden-hour HDRI sky to the Roblox sun (`14°` rim/backlight), and layer wind + shore water loops (`Forest` reverb).
- **5. Modern Night-Horror Office (Hybrid Example):** Combines `horror-house` PBR night pools with `backrooms` `10`-stud drop-ceiling/troffer geometry across a `112x80` floor plate: `5.5`-stud cubicle maze with `6`-stud aisles (blocks sightlines without trapping pathfinding), perimeter curtain walls using `SmoothPlastic` (`Transparency = 0.9`) overlooking a low-haze (`Atmosphere.Density = 0.12`) rain-swept skyline, light localized decay (single ceiling leak + scattered paper), lightning/horror events, and a `26`-sound `PlaybackRegion` audio atlas. Avoid tight aisles and ajar doors that choke `PathfindingService`.

## Map QA Gates Walkability and Measured Budgets

### Four-Gate Map Verification Protocol

Expect **`2–5` QA rounds** per map, fixing the single highest-impact defect first each round:

1. **Fixed shot list:** Capture `spawn_view`, `hero` (`3/4` overview), `1` eye-level shot per zone/room (positioned cleanly past gates/doorways, never beside pillars), `top_down` (offset look X/Z by `1` stud to avoid gimbal lock), and the hero landmark from below. Always use the 2-step parked-camera `execute_luau` -> no-arg `screen_capture` sequence, and switch to **Play mode** for terrain maps.
2. **8-point visual rubric:** (1) Clear focal landmark visible from spawn; (2) Phone readability (path contrast, sign scale); (3) Clustered `3–5` groupings with open rest space—no uniform scatter; (4) `>= 2` sizes and tints per prop family with zero accidental grid alignment; (5) Clean ground contact (no floating or ugly clipping); (6) Palette discipline (`1` hue/zone, Neon/bright accents reserved for interactables); (7) `5`-stud avatar dummy scale check; (8) Lighting squint test (critical path and exits read brightest) plus `LightingStyle = Soft` fallback check.
3. **Automated validator & walkability:** Verify everything anchored, nothing below floor, zero untextured default-grey `Plastic` (excluding `SurfaceAppearance` meshes), and decor `CanCollide = CanTouch = CanQuery = false` (`CastShadow = false` under `4` studs except deliberate shadow-shaping debris). Run Edit-mode `PathfindingService:ComputeAsync` from spawn to every POI using `agent.radius = 1.25` for `4`-stud doors (if stairs return false `NoPath` in Edit, verify live traversal in Play via `Humanoid:MoveTo`), confirm critical jumps `<= 6` studs and headroom `>= 10`, spot-walk in Play, and test out-of-bounds containment.
4. **Play/Client performance budget (`SceneAnalysisService:GetTriangleCompositionAsync()`, excluding Shadows pass):** Target **`<= 800k` tris / `<= 600` draws** on PC, **`<= 500k` / `<= 500`** on Phone (`<= 300k` / `<= 300` stylized, `< 1.3 GB` client memory). Inspect `tri.Children` (`Opaque`, `Terrain`, `Transparent`) to isolate water, grass, overdraw, or scatter spikes.

### Measured Reference Budgets Across Five Maps (Play/Client, No Shadows)

| Map Archetype | Parts / Meshes | Eye-Level Tris (Peak View) | Eye-Level Draws (Peak) | Main Cost Driver |
| --- | --- | --- | --- | --- |
| Blocky Simulator (*Lift a Boulder*) | `5,364–5,816` parts | `101k–362k` (`567k` hero) | `136–229` (`363` top-down) | Terrain water (cut `2000 -> 700` st) |
| Backrooms (*Level 0*) | `873` parts, `216` unshadowed lights | `92k–182k` | `126–238` | Modular wall/ceiling tiles |
| Realistic Horror (*Farmhouse Night*) | `941` parts / `216` meshes, `6` shadowed | `239k–700k` | `74–176` | Terrain grass (`181k–312k` tris) |
| Realistic Nature (*Forest Lake*) | `486` parts / `480` meshes (`90` trees) | `329k–688k` (`779k` top-down) | `176–257` | `3.5–4.1k`-tri foliage + scans |
| Night Office (*Office Floor 14*) | `7,332` parts / `3,671` meshes (`11` shadowed) | `8k–551k` | `29–181` | Dense furniture/cubicle scans |
