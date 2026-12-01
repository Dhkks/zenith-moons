---
title: Roblox Environment Optimization reference
---

<!-- tldr:start -->
- Draw calls hurt FPS faster than raw triangles; clone identical `MeshPart` + `SurfaceAppearance`/`Material` combos to instance, and avoid stacked `Decal`/`Texture` overdraw.
- Target `300k–600k` visible tris on phones (`1M+` PC), `<= 20k` tris/mesh, `3k–10k` instances/zone, `<= 512px` textures (`1024` = `4x` memory), and minimal shadowed lights.
- Use `GeometryService` (not `BasePart:UnionAsync`) and `WorldRoot` collision group methods + `BasePart.CollisionGroup` (not deprecated `PhysicsService` methods).
- Disable `CanCollide`/`CanTouch`/`CanQuery`/`CastShadow` on decor (`CanQuery` requires `CanCollide = false`), use invisible primitive/wedge colliders, and verify art passes with a ray-grid floor diff.
- Pair `StreamingEnabled` (`Opportunistic` + `Improved` + `PauseOutsideLoadedArea`) with `SLIM` on static non-Union landmarks, `RequestStreamAroundAsync` on teleports, and hysteresis scripted LOD.
<!-- tldr:end -->

## Art Budgets Triangles Draw Calls and Audit Script

Check live draw calls in Studio `Render Stats > Timing` or client `Shift+F2`. Identical `MeshPart`s batch into **one draw call** only when they share `MeshContent`, identical `SurfaceAppearance` (or `TextureContent`), and identical `Material`—always **clone** in Studio (re-importing generates new IDs and breaks batching). `Decal`, `Texture`, and particles batch poorly (`30` decals = `30` extra draws).

### Mobile-First Rule-of-Thumb Budgets (leave `20–30%` headroom for VFX/UI/avatars)
- **Visible triangles:** `300k–600k` mid-range phone | `1M+` desktop | **Hard cap:** `20,000` tris/mesh (unions >`20k` simplify down to `20k`).
- **Per-asset tris:** Hero prop `5k–10k` | Repeated prop `200–2k` | Tree `1k–5k` | Gate/landmark `6k–12k` + LOD | Enemy `5k–20k`. Inverted-hull outlines double triangles.
- **Instances:** Hub `2k–10k` | Dressed zone `3k–10k` | Single prop `< 50` | Voxel build `< 1,000` merged parts | Whole place `<=` a few hundred thousand.
- **Shadows & overdraw:** Shadows turn off below graphics level `4`. Set `CastShadow = false` on small/distant/moving parts and all `Neon` parts; keep `Light.Shadows = false` by default (`8–12` local lights, `2–3` shadowed max on phones); keep `Neon` glow `<= ~1/6` of screen pixels; sleep distant station/waterfall FX `> 650` studs.

```lua
--!strict
-- Studio Command Bar / execute_luau Art Audit (SurfaceAppearance map reads need plugin security)
local function audit(root: Instance)
	local s = { inst = 0, parts = 0, meshes = 0, unions = 0, shadow = 0, transp = 0, decals = 0, lights = 0, sLights = 0 }
	local uniqMesh: { [string]: number } = {}
	local uniqImg: { [string]: boolean } = {}
	for _, d in root:GetDescendants() do
		s.inst += 1
		if d:IsA("BasePart") then
			s.parts += 1
			if d.CastShadow and d.Transparency < 1 then s.shadow += 1 end
			if d.Transparency > 0 and d.Transparency < 1 then s.transp += 1 end
			if d:IsA("MeshPart") then
				s.meshes += 1
				uniqMesh[d.MeshId] = (uniqMesh[d.MeshId] or 0) + 1
				if d.TextureID ~= "" then uniqImg[d.TextureID] = true end
			elseif d:IsA("PartOperation") then s.unions += 1 end
		elseif d:IsA("Decal") then s.decals += 1; uniqImg[d.Texture] = true
		elseif d:IsA("SurfaceAppearance") then
			if d.ColorMap ~= "" then uniqImg[d.ColorMap] = true end
			if d.NormalMap ~= "" then uniqImg[d.NormalMap] = true end
		elseif d:IsA("Light") then s.lights += 1; if d.Shadows then s.sLights += 1 end end
	end
	local uM, uI = 0, 0
	for _ in uniqMesh do uM += 1 end; for _ in uniqImg do uI += 1 end
	print(("[%s] inst %d | parts %d (meshes %d, uniq %d, unions %d) | shadow %d | transp %d | decals %d | imgs %d | lights %d (%d shadowed)"):format(
		root:GetFullName(), s.inst, s.parts, s.meshes, uM, s.unions, s.shadow, s.transp, s.decals, uI, s.lights, s.sLights))
end
audit(workspace)
```

## Parts Unions MeshParts and Runtime CSG

- **`Part`:** Analytic collision, instances well, `2,048`-stud max per axis. Best for blockouts, flat floors, colliders, voxel/stylised builds. Offset coplanar faces `0.01–0.05` studs against z-fighting; set `TopSurface`/`BottomSurface = Enum.SurfaceType.Smooth` on scripted parts.
- **`UnionOperation` (`PartOperation`):** Baked mesh (`<= 20k` tris), box-mapped UVs, `SmoothingAngle` `30–70°` (`90–180°` glitches). Duplicate finished unions to batch; avoid unions inside `SLIM` models. Use for `1–3` one-off cutouts—otherwise build a `MeshPart`.
- **`MeshPart`:** `<= 20k` tris, `1` material, `1` UV set in `0..1`. `MeshId` is read-only at runtime (clone template or `ApplyMesh`). `DoubleSided` costs fill rate (leaf/cloth cards only). Split multi-material pieces into `Piece`, `Piece_Glow` (`Neon`), `Piece_Glass`.
- **Gotchas:** Vertex colours multiply with `MeshPart.Color`; `MeshPart.TextureID` ignores `Material` changes until cleared; `EditableMesh`/`EditableImage` fail in published games without explicit permissions.
- **Reversible bulk passes:** Record `Pre*` attributes (`PreGround_Pivot`, `PreLOD`) before any bulk script transform so edits can be reverted cleanly.

### Runtime CSG (`GeometryService` replaces deprecated `BasePart:UnionAsync`)
Inputs need not be parented; returns an array of unparented Parts (`SplitApart = true` default); originals stay intact. Async and expensive—never run every frame. Client CSG only works on client-created parts and does not replicate.

```lua
--!strict
local GeometryService = game:GetService("GeometryService")
local function carve(wall: BasePart, cutter: BasePart): boolean
	local ok, results = pcall(function()
		return GeometryService:SubtractAsync(wall, { cutter }, {
			CollisionFidelity = Enum.CollisionFidelity.Default,
			RenderFidelity = Enum.RenderFidelity.Automatic,
			SplitApart = false,
		})
	end)
	if not ok or #results == 0 then return false end
	local res = results[1]
	if wall:IsA("PartOperation") and res:IsA("PartOperation") then
		wall:SubstituteGeometry(res); res:Destroy()
	elseif wall:IsA("MeshPart") and res:IsA("MeshPart") then
		wall:ApplyMesh(res); res:Destroy()
	else
		res.Name, res.Parent = wall.Name, wall.Parent; wall:Destroy()
	end
	return true
end
```

## Materials MaterialVariants SurfaceAppearance and Textures

- **Built-in & `MaterialVariant`:** Colours below `~0.06` luminance erase surface texture detail (lift darks to `>= 0.085`). `MaterialVariant`s live in `MaterialService`; `BaseMaterial` and texture maps are plugin-security, while `EmissiveStrength`, `EmissiveTint`, `StudsPerTile`, `MaterialPattern` (`Regular`/`Organic`), and `CustomPhysicalProperties` are scriptable. Call `MaterialService:SetBaseMaterialOverride(material, name)` to override globally (affects all Parts + Terrain using that base material; never override `Brick`/`WoodPlanks` for smooth terrain because they render as 4-stud cubes). Physical property precedence: Part > `MaterialVariant` > Override > Base default.
- **`SurfaceAppearance` (MeshPart only):** `NormalMap` must be **OpenGL** tangent space (`(127, 127, 255)` flat; DirectX inverts bumps). `AlphaMode`: `Overlay` (over `MeshPart.Color`), `Transparency` (`MeshPart.Transparency = 0` = hard cutout, `>= 0.02` = soft blend; `0.01` may act opaque), `TintMask` (straight alpha, not premultiplied). At runtime, tint via `SurfaceAppearance.Color`, adjust `EmissiveStrength`/`EmissiveTint`, clone templates from `ReplicatedStorage`, or call `AssetService:CreateSurfaceAppearanceAsync`.
- **`Decal` vs `Texture` & Memory:** GPU texture memory depends strictly on **pixel count**, never PNG file size (`1024x1024` = `4x` `512x512`; mipmaps add `+1/3`). Guidelines: `<= 512` props (`256` for 5-stud / minor / UI), `1024` only for shared trim sheets and hero surfaces. Full 4-map PBR quadruples memory—drop unneeded `MetalnessMap`/`RoughnessMap`. `Decal`/`Texture` on `MeshPart`s project from AABB faces (smear on curves). Fresh uploads need `20–60 s` before `ContentProvider:PreloadAsync` succeeds.
- **Stud overlay & scrolling textures:** Tile a `4x4`-stud transparent image at `StudsPerTileU/V = 8` on upward-facing `Part` faces (`worldNormal:Dot(Vector3.yAxis) > 0.9`). Drive `"ScrollTexture"` tags on client `RunService.PreRender` within `300` studs (`t.OffsetStudsV = (t.OffsetStudsV + speed * dt) % t.StudsPerTileV`).

```lua
--!strict
-- Material audit: find missing MaterialVariants and free base material override slots
local MaterialService = game:GetService("MaterialService")
local known: { [string]: boolean } = {}
for _, v in MaterialService:GetDescendants() do if v:IsA("MaterialVariant") then known[v.Name] = true end end
local missing: { [string]: number }, byMat: { [string]: number } = {}, {}
for _, p in workspace:GetDescendants() do
	if p:IsA("BasePart") then
		byMat[p.Material.Name] = (byMat[p.Material.Name] or 0) + 1
		if p.MaterialVariant ~= "" and not known[p.MaterialVariant] then
			missing[p.MaterialVariant] = (missing[p.MaterialVariant] or 0) + 1
		end
	end
end
for name, n in missing do print(("MISSING variant %q (%d parts)"):format(name, n)) end
```

## Collision Physics Geometry and WorldRoot Groups

### Part Flags & `CollisionFidelity`
- **`CanCollide`:** physical collision (`false` on decor, canopies, VFX, visuals with proxy colliders).
- **`CanTouch`:** `Touched` events (still fires when `CanCollide = false`! Set `false` unless scripted).
- **`CanQuery`:** raycasts/overlaps (**can only be `false` when `CanCollide = false`**).
- **`Anchored`:** `true` on all static world parts. `Transparency = 1` does NOT turn off any of these flags; colliders `< 1` stud thick allow fast-moving objects to tunnel.
- **`CollisionFidelity`:** `Box` (small anchored props, lowest memory), `Hull` (rocks/crates), `Default` (mild concavity), `PreciseConvexDecomposition` (walkable arches only—highest cost, still approximate). Cannot be mutated directly on loaded `MeshPart`s in live scripts—set in Studio or rebuild via `AssetService:CreateMeshPartAsync(Content.fromUri(part.MeshId), { CollisionFidelity = ... })` + `part:ApplyMesh(source)`.
- **Visual/Collider Split & AI Floors:** Put visuals at `CanCollide/CanQuery/CanTouch = false` and cover stairs with an invisible `WedgePart` ramp (`Transparency = 1`, `CastShadow = false`). Tag valid AI surfaces `"EnemyFloor"` via `CollectionService` and raycast with `RaycastFilterType.Include` (`{ workspace.Terrain, tagged... }`); cache a `2`-stud height grid for large enemy counts.

### `WorldRoot` Collision Groups (replaces deprecated `PhysicsService` methods & `SetPartCollisionGroup`)
Max `32` groups per `WorldRoot` (`workspace` and each `WorldModel` have separate budgets unless `WorldModel.UseWorkspaceCollisionGroups = true`). Assign `BasePart.CollisionGroup` on server in `CharacterAdded` AND `character.DescendantAdded` (for late-loading tools/accessories).

```lua
--!strict
for _, g in { "Players", "Enemies", "EnemyWalls" } do
	if not workspace:IsCollisionGroupRegistered(g) then workspace:RegisterCollisionGroup(g) end
end
workspace:CollisionGroupSetCollidable("Players", "Players", false)
workspace:CollisionGroupSetCollidable("Players", "EnemyWalls", false)
workspace:CollisionGroupSetCollidable("Enemies", "EnemyWalls", true)

-- Collision regression diff after art passes (respects CanCollide)
local function floorGrid(x0: number, x1: number, z0: number, z1: number, step: number, topY: number): { [string]: number }
	local params = RaycastParams.new()
	params.RespectCanCollide = true
	local out: { [string]: number } = {}
	for x = x0, x1, step do
		for z = z0, z1, step do
			local hit = workspace:Raycast(Vector3.new(x, topY, z), Vector3.new(0, -topY - 500, 0), params)
			out[x .. "," .. z] = if hit then math.floor(hit.Position.Y * 100 + 0.5) / 100 else -math.huge
		end
	end
	return out
end
```

## Level of Detail SLIM and Model Streaming

1. **Layer 1 (`MeshPart.RenderFidelity`):** `Automatic` = Highest `< 250` studs, Medium `250–500`, Lowest `> 500`. Avoid `Precise` everywhere. Note: when `Workspace.MeshStreamingAndImprovedLoDs` is `Enabled`, cloud LoDs replace `RenderFidelity`.
2. **Layer 2 (`Workspace.StreamingEnabled`):** Studio-only toggle; server always holds the full map. Recommended: `StreamingMinRadius` `64–256`, `StreamingTargetRadius` `1024`, `StreamOutBehavior = Opportunistic`, `ModelStreamingBehavior = Improved`, `StreamingIntegrityMode = PauseOutsideLoadedArea`. Set `Model.ModelStreamingMode` on server/Studio: `Atomic` for whole buildings/vehicles (split huge buildings so arrival doesn't hitch), `Persistent` sparingly (essential markers/skybox props only), `PersistentPerPlayer` for per-player targets. Always pre-stream teleports: `pcall(function() player:RequestStreamAroundAsync(target.Position, 10) end)` before `character:PivotTo(target + Vector3.new(0, 4, 0))`.
3. **Layer 3 (`Model.LevelOfDetail` & `SLIM`):** `Disabled` (nothing when streamed out—use for clutter/interiors), `StreamingMesh` (coarse untextured imposter), `SLIM` (cloud-composited mesh + LoDs + textures; requires Streaming + published Roblox place + Team Create; `1–2 min` first build). **SLIM rules:** static models only (no `Humanoid`/animations/runtime part edits), move Unions/negations out of SLIM models, offset coplanar faces `>= 0.01` studs, and use `SurfaceAppearance` on key surfaces. Batch-assign reversibly by saving `d:SetAttribute("PreLOD", d.LevelOfDetail.Name)`.
4. **Layer 4 (Scripted LOD):** Poll at `4 Hz` (`0.25 s`) with **hysteresis** (`NEAR = 140`, `FAR = 170`), cache child refs, swap `.Parent` (cheaper than `Transparency`), and keep collision on separate invisible colliders.

```lua
--!strict
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local NEAR, FAR = 140, 170
local state: { [Model]: boolean }, refs: { [Model]: { hi: Instance, lo: Instance } } = {}, {}
local acc = 0
CollectionService:GetInstanceRemovedSignal("ScriptedLOD"):Connect(function(m)
	state[m :: Model] = nil; refs[m :: Model] = nil
end)
RunService.Heartbeat:Connect(function(dt: number)
	acc += dt; if acc < 0.25 then return end; acc = 0
	local cam = workspace.CurrentCamera.CFrame.Position
	for _, m in CollectionService:GetTagged("ScriptedLOD") do
		if m:IsA("Model") then
			local r = refs[m]
			if not r then
				local hi, lo = m:FindFirstChild("High"), m:FindFirstChild("Low")
				if not hi or not lo then continue end
				r = { hi = hi, lo = lo }; refs[m] = r
			end
			local d = (m:GetPivot().Position - cam).Magnitude
			if state[m] ~= true and d < NEAR then state[m] = true; r.hi.Parent, r.lo.Parent = m, nil
			elseif state[m] ~= false and d > FAR then state[m] = false; r.hi.Parent, r.lo.Parent = nil, m end
		end
	end
end)
```
