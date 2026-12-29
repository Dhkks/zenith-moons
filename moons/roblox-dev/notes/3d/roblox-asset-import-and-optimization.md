---
title: Roblox Asset Import and Optimization reference
---

<!-- tldr:start -->
Roblox 3D export, import, QA gating, and mobile optimization reference covering hard limits (20k tris, 4k accessories, 4 influences), measured Blender 5.2 GLB/FBX overrides, 3D Importer presets, Open Cloud PivotOffset and PrimaryPart.PivotOffset traps, CreateMeshPartAsync/ApplyMesh collision rebuilds, automated QA gates A1-A18 and rubric V1-V9, and mobile draw-call, instancing, skinned-cluster, and budget audits.
<!-- tldr:end -->

## Hard Limits Blender Export Settings and 3D Importer

### Roblox Hard Limits (Oct 2026)
- **Geometry:** **`20,000` tris/MeshPart** hard cap (`10k` is outdated); rigid & layered accessories **`<= 4,000` tris** (1 render mesh; layered max `8x8x8` studs + `_InnerCage`/`_OuterCage`); R15 avatar body **`<= 10,742` tris** across 15 meshes (`Head 4,000`, `Torso 1,750`, each limb `1,248`); watertight closed geometry, no zero-thickness faces, avoid n-gons; `<= 4` bone influences/vertex; frozen bones (scale `1`, rot `0`, root at `(0,0,0)`, zero root weight); `1` UV set in `[0, 1]`; `1` material/mesh; BasePart axis cap `~2,048` studs; formats `.fbx`, `.obj`, `.gltf`/`.glb`.
- **Textures:** `.png`/`.jpg`/`.tga`/`.bmp`; docs specify max `4096^2` (imports up to `8192` transcoded to 4K with Texture Streaming) alongside a `1024^2` UV spec note and `2048^2` Marketplace cap (`<= 256^2` non-albedo on rigid accessories)—treat **`1024^2`** as the practical default (`256` for `5x5` studs, `512` for `10x10`, `1024` for `20x20` = **`51.2 px/stud`**).
- **Primitive bevel expansion (measured Blender 5.2):** Cube `12t/8v` -> Bevel 1-seg `44t/24v` (`3.7x`), 2-seg `108t/56v` (`9x`), 3-seg `188t/96v`, 4-seg `300t/152v`. Never put `> 2` bevel segments on small props.

### Measured Blender 5.2 Export Overrides and 3D Importer Presets
- **GLB (preferred for static props, kits, multi-action assets):** `export_format='GLB'`, `use_selection=True`, **`export_apply=True`** (default `False` silently drops bevels and weighted normals!), `export_yup=True`, `export_normals=True`, `export_tangents=False`, **`export_vertex_color='ACTIVE'`** (default `'MATERIAL'` drops color attributes not wired into a shader!), `export_image_format='AUTO'` (avoid WEBP), `export_draco_mesh_compression_enable=False`.
- **FBX (required for Marketplace avatars, layered clothing, dynamic heads):** `use_selection=True`, **`apply_scale_options='FBX_SCALE_UNITS'`** (default `FBX_SCALE_NONE` writes `UnitScaleFactor=1` cm + node scale `100` -> 100x bug!), `add_leaf_bones=False` (default `True`), `bake_anim=False` (default `True`), `use_mesh_modifiers=True`, `axis_forward='Z'`, `axis_up='Y'`, `path_mode='COPY'`, `embed_textures=True`, `colors_type='SRGB'`.
- **Studio 3D Importer settings:** Set **Name** explicitly (GLBs default to `Scene`); **`Upload to Roblox = Off`** while iterating, `On` for final; **`Creator`** = owning user or **group** (group games fail to load user-owned assets); `Scale Unit = Studs`; `Use Imported Pivot = On`; `Set Pivot to Scene Origin = On` for origin-modeled kits; `Merge Meshes = Off` for kits/multi-layer assets; `Ignore Vertex Colors = On` if an external/AI generator left junk; match `Rig Type` (`No Rig`/`R15`/`Custom`). Reserved suffixes: `_Att` -> `Attachment`, `_OuterCage` -> `WrapTarget`, `_InnerCage` + `_OuterCage` -> `WrapLayer`. Note: Importer never deduplicates identical meshes.

## Pivots Collisions and Studio Post-Import Audits

### Pivot Traps and `CollisionFidelity` Rebuilds
- **Open Cloud `PivotOffset` trap:** Mesh upload plugins can leave a rotated `PivotOffset` on imported `MeshPart`s, corrupting `GetBoundingBox`, `ScaleTo`, and `PivotTo`. Reset every descendant part's `PivotOffset = CFrame.new()` first.
- **`PrimaryPart` trap:** When a `Model` has a `PrimaryPart`, writes to `Model.WorldPivot` are ignored—set `PrimaryPart.PivotOffset` in local space. Also, `Model:PivotTo` with a mirrored `CFrame` does **not** mirror geometry (mirror in Blender).
```lua
--!strict
local function resetAndBottomPivot(model: Model)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then d.PivotOffset = CFrame.new() end
	end
	local cf, size = model:GetBoundingBox()
	local bottom = cf * CFrame.new(0, -size.Y / 2, 0)
	if model.PrimaryPart then
		model.PrimaryPart.PivotOffset = model.PrimaryPart.CFrame:ToObjectSpace(bottom)
	else
		model.WorldPivot = bottom
	end
end
```
- **Collision rules:** Decor = `CanCollide`, `CanTouch`, `CanQuery` all `false`. Colliding props = `Box` (cheapest, also best when `CanCollide = false`), `Hull` (convex; preferred over `Box` on wall trim so jumping players don't catch), `PreciseConvexDecomposition` (only walkable doorways/arches; verify with "Show Decomposition Geometry"). Prefer non-colliding visual meshes + invisible primitive `Part` colliders in the same `Model`.
- **Rebuilding immutable `CollisionFidelity` (Luau):** `CollisionFidelity` cannot be written on an existing `MeshPart`; recreate via `AssetService:CreateMeshPartAsync` and swap with `ApplyMesh`:
```lua
--!strict
local AssetService = game:GetService("AssetService")
local function rebuildCollider(old: MeshPart, fidelity: Enum.CollisionFidelity)
	local ok, fresh = pcall(function()
		return AssetService:CreateMeshPartAsync(Content.fromUri(old.MeshId), {
			CollisionFidelity = fidelity, RenderFidelity = Enum.RenderFidelity.Automatic,
		})
	end)
	if ok and fresh then old:ApplyMesh(fresh :: MeshPart); (fresh :: Instance):Destroy() end
end
```
- **Post-import Studio audit flags (run via `execute_luau`):** `d.Size / d.MeshSize` outside `[0.02, 50]`; `d.Size.Magnitude > 2048`; rotated `d.PivotOffset.Rotation ~= CFrame.new().Rotation`; `CanCollide` + `PreciseConvexDecomposition` on small parts (`Size.Magnitude < 4`); `SurfaceAppearance.AlphaMode == Transparency` with `MeshPart.Transparency == 0` (forces hard cutout); transparent colliders; unanchored non-Tool parts; `Model.Name == "Scene"`; `MeshPart.Color` left at default grey `(163, 162, 165)` on vertex-colored meshes.

## Automated Mesh Gates A1-A18 and Visual Rubric

### Geometry Gates `A1–A14` (Zero Failures Allowed)
Run automatically in Blender after `finish()` and modifier collapse before visual review; any failure blocks shipping and caps score at `5.0`:
- `A1` Tris `<= 20,000` and within asset-class target/ceiling.
- `A2` Watertight: `boundary_edges == 0`, `non_manifold_edges == 0` (foliage cards exempt).
- `A3` Outward normals: `inconsistent_normal_edges == 0`, `signed_volume > 0`.
- `A4` Zero n-gons (`len(f.verts) <= 4`; triangulate after bevel so pole fans don't turn into n-gons).
- `A5` Zero loose vertices/edges or degenerate zero-area faces.
- `A6` Applied transforms: `scale == (1,1,1)`, `rotation == (0,0,0)`.
- `A7` Bounding-box sanity (`<= 2048` studs/axis, matches brief height/footprint).
- `A8` Single UV map in `[0, 1]` (zero overlaps for uniquely baked assets; `bpy.ops.uv.select_overlap()` works headless).
- `A9` Texel density within `+-25%` of `51.2 px/stud` (or project target).
- `A10` At most `1` material per exported mesh object.
- `A11` Power-of-two textures `<= 1024` (`4096` hard; `<= 256` non-albedo accessories), OpenGL normals.
- `A12` Pivot on ground bottom-center / kit corner / weapon grip as specified.
- `A13` Export flags verified (`export_apply=True`, `export_vertex_color='ACTIVE'`, or `FBX_SCALE_UNITS`).
- `A14` Clean ASCII naming (`^[A-Za-z0-9_]+$`, no `.001`, no accidental `_Att`/`_Cage` suffixes).

### Generated-Mesh Gates `A15–A18` and Visual Rubric `V1–V9`
- **`A15` Symmetry (`<= 1%` bbox error):** Per-vertex distance from mirror image to nearest vertex divided by bbox size. Build `+X` half and mirror. **Gotcha:** Blender's default icosphere is NOT X-mirror-symmetric (`0.7%` error); build centered blobs from rings with angles `(i + 0.5) / n` (`n` even) for `0.0` error.
- **`A16` Alignment & seating (`<= 2%` parent size):** Center by bbox or polygon **area centroid** (not bbox on tapered shields). Derive rim/bead accents directly from parent rim vertices (sweeping separately drifts via RMF) and nudge `0.02` studs so cleanup doesn't weld shells. Whole-building BVH shell-connectivity scan must report `0` floating shells.
- **`A17` Zero self-intersections inside a single shell:** Constrain sweep inner features (`fuller_w <= 0.6 * min(margin_L, margin_R)`), inset sharp 2D outlines **before** rounding corners, and offset coincident lathe poles by `0.03` studs so cleanup doesn't fuse shells.
- **`A18` Clean planar caps:** Use **ear clipping** (not bmesh `BEAUTY` n-gon fill, which spans outside concave stars/gears), triangulate after bevel, and inspect `512 px` close-ups on emblems/caps/pommels in studio + flat light.
- **Visual rubric `V1–V9` (`0–2` each, pass `>= 14/18`, zero `0`s):** Silhouette at `32–64 px`, B/M/S hierarchy, chunkiness, S/M/L bevels, clean shading, `2–3` dominant colors, geometry economy, kit consistency, Studio readiness. Review order: correctness -> artifacts -> style.

## Mobile Mesh Optimization Instancing and Budgets

### Mobile Cost Hierarchy, Budgets, and Engine Batching
- **Cost priority (highest -> lowest):** (1) **Draw calls** (unique `MeshId` + `SurfaceAppearance`/`Texture`/Material combos) -> (2) **Texture RAM** (`1024` = `4x` memory of `512`; shared OS/GPU memory on `2 GB` phones -> `< 1.3 GB` client RAM ceiling) -> (3) **Overdraw/fill rate** (`0 < Transparency < 1`, alpha leaf cards, `DoubleSided` = `2x` render cost) -> (4) **GPU vertices** (hard edges/flat shading split verts `~3/tri`; skinned meshes) -> (5) **Triangles** (`~500k` tris / `~500` draw calls scene rule of thumb) -> (6) **Collision/physics** -> (7) **Shadows** (off below Graphics Quality 4).
- **Mid-range phone asset budgets (target / ceiling):** Tiny prop `150 / 300`, Small repeated `100–800` (shared trim/palette), Medium `800–3,000` (shared atlas), Rock `400 / 1,000`, Tree `1k–5k` (opaque geometry clumps, no alpha cards), Held weapon `1k–5k` (`256–512`), Module `800 / 2k`, Hero landmark `5k–10k` (`<= 1024`), Pack enemy `3k–10k` (`512`), Boss `10k–30k` total (each mesh `< 20k`, `1024`). Avoid inverted-hull outlines (`2x` tris + draw call).
- **Instancing & merge-vs-split:** Upload once and clone (re-importing breaks instancing). Merge unique static parts always seen together sharing 1 texture (`< 20k` tris); split repeated props (preserve instancing), large worlds into `50–150` stud culling chunks, and moving/colliding parts. Note: Roblox's quadric-error **Mesh Streaming** (2026) supersedes `RenderFidelity` (`~63%` fewer tris)—do not author manual prop LODs.
- **Skinned mesh & animation perf:** Prune to `<= 4` bone influences/vertex. Skinned `MeshPart`s in a `Model` **without a `Humanoid`** live in spatial fast clusters—moving them triggers rebuilds (watch MicroProfiler `updateInvalidatedFastClusters > 4 ms`). Use Animation LOD by distance (`< 60` full, `60–150` 1/2 frame, `150–300` 1/4 frame, `> 300` time-advance only). Test on a real mid-range phone for `10–15 min` (thermal throttling) at lowest graphics quality.

### Blender GPU-Vertex Estimator and Studio Audit Script
- **Blender export cost check (Blender 4.1+/5.x `corner_normals`):**
```python
import bpy
def cost(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    try:
        me.calc_loop_triangles(); tris = len(me.loop_triangles)
        uv = me.uv_layers.active.data if me.uv_layers.active else None
        norms = [tuple(round(c, 4) for c in n.vector) for n in me.corner_normals]
        keys = {(l.vertex_index, tuple(round(c, 5) for c in uv[i].uv) if uv else (), norms[i]) for i, l in enumerate(me.loops)}
        mats = sum(1 for m in obj.material_slots if m.material)
        return {"tris": tris, "verts": len(me.vertices), "gpu_verts": len(keys), "mats": mats}
    finally: ev.to_mesh_clear()
```
- **Run it in the open Blender (Blender MCP):** paste `cost` into `execute_blender_code` and end with `result = {o.name: cost(o) for o in bpy.context.scene.objects if o.type == "MESH"}`. Flag any mesh over its budget tier or `20,000` tris, or with `mats > 1`. Compare `gpu_verts` with `verts`: on a smooth-shaded asset, more than `~2x` means stray hard edges or UV seams; flat-shaded low poly sits near `3x` by design, so judge it by its tier budget. Fix in Blender before exporting.
- **Studio mobile audit (`execute_luau`):** Group `MeshPart`s by `MeshId .. "|" .. (sa and "SA:"..sa.Name or "TX:"..TextureID.."|"..Material.Name)` to count total vs unique draw groups and singletons; flag `RenderFidelity == Precise`, `DoubleSided == true`, `0 < Transparency < 1`, `CastShadow == true` with `max(Size) < 2`, and `CanCollide == true` on `Decor`-attributed parts.

## Play-Mode Asset Cost Check

### Baseline vs With-Asset Measurement in Studio
- **Goal:** measure what an asset really costs in a running game, as a before/after delta. Studio on a PC is not a phone and the editor adds overhead, so trust the delta, not the absolute FPS.
- **Procedure (solo test place):** (1) `start_stop_play`, put the camera where the asset will be seen (`character_navigation`), run the sampler below with `execute_luau` (`Client`), read the `PERF` line with `get_console_output`, stop. (2) Place the asset at its real count (clone the uploaded mesh, never re-import). (3) Repeat at the same spot and report both lines.
- **Sampler (`Client`, 5 s warm-up, 10 s window):**
```lua
local RunService, Stats = game:GetService("RunService"), game:GetService("Stats")
local function read(f) local ok, v = pcall(f) return ok and v or -1 end
task.wait(5)
local dts, cpu, gpu, n = {}, 0, 0, 0
local conn = RunService.RenderStepped:Connect(function(dt) table.insert(dts, dt) end)
local t0 = os.clock()
while os.clock() - t0 < 10 do
	cpu += read(function() return Stats.RenderCPUFrameTime end)
	gpu += read(function() return Stats.RenderGPUFrameTime end)
	n += 1
	task.wait(0.25)
end
conn:Disconnect()
table.sort(dts)
local function ms(p) return (dts[math.max(1, math.ceil(#dts * p))] or 0) * 1000 end
print(("PERF p50_ms=%.2f p95_ms=%.2f fps=%.1f render_cpu=%.2f render_gpu=%.2f drawcalls=%d tris=%d instances=%d mem_mb=%.0f tex_mb=%.0f mesh_mb=%.0f"):format(
	ms(0.5), ms(0.95), #dts / 10, cpu / n, gpu / n,
	read(function() return Stats.SceneDrawcallCount end), read(function() return Stats.SceneTriangleCount end),
	read(function() return Stats.InstanceCount end), read(function() return Stats:GetTotalMemoryUsageMb() end),
	read(function() return Stats:GetMemoryUsageMbForTag(Enum.DeveloperMemoryTag.GraphicsTexture) end),
	read(function() return Stats:GetMemoryUsageMbForTag(Enum.DeveloperMemoryTag.GraphicsMeshParts) end)))
```
- **Reading the delta:** `p95_ms` over `16.67` (60 FPS) or `33.3` (30 FPS) means hitches. FPS sits at the Studio cap when there is headroom, so watch `render_cpu`/`render_gpu`: the larger one is the bottleneck (see the Roblox Performance reference triage). A `drawcalls` jump much larger than the asset's unique draw groups means instancing broke (re-import, unique `SurfaceAppearance`, or per-copy colors). Big `tex_mb` growth points to `1024` textures that should be `512`; `tris` growth far above `count x tris` means `RenderFidelity` or streaming is not reducing it. `-1` = stat not readable in this context.
- **Then the phone:** Studio deltas decide whether an asset is acceptable to try; the final check is still a real mid-range phone at lowest graphics for `10–15 min`.


## Executable Asset Gates Roundtrip and GLB Intake Scripts

Companion scripts under `$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/` turn prose `A1–A18` checks into executable gates:

- **`blender_asset_gates.py` (headless Blender):** runs real exit-code `0/1` audits across 4 stages:
  - `retopo`: quad share (`>= 90%` hero), tris, n-gons, `6+`-edge poles (`< 3%` deforming), non-manifold edges, loose geometry.
  - `texture`: walks Principled BSDF graphs, audits per-channel resolution, sRGB vs Non-Color space, and **`image_is_flat()`** (flags constant-color `1024px` maps wasting mobile RAM).
  - `bake`: measures outward/inward ray gaps, rasterizes UV island masks to flag **inward normal texels (`blue < 0.5`)** and non-unit-length vectors, and proves the bake improves shading `>= 5%` over flat output.
  - `rig`: unweighted verts, `> 4` influences, unnormalized weights, unused deform bones, and a **70° elbow/knee/spine pose bend test** catching collapsed faces (`area < 15%` rest) and stray-weight jumped verts (`> 1%` height far from the bent bone).
- **`validate_glb.py` & `check_character.py`:** standalone binary `.glb` parsers (no Blender required for `check_character.py`) checking tri budget, applied transforms, pivot/COM, UV `[0,1]`, POT textures, skin `WEIGHTS_0` normalization, and **UV-rasterized used-texel masks** (black gutter pixels never skew albedo/saturation stats).
- **`roundtrip.py`:** opens exported `.glb`/`.fbx` in a **factory-reset blank Blender** (`disable_bone_shape=True`) and verifies surviving meshes, tris, armatures, bones, clips, images, height (`1%` tol), and ground contact (`lo[2] >= -0.02`).
- **`blender_remesh_bake.py`:** surface-first QuadriFlow with `surface_kept()` validation (detects silent QuadriFlow tears via welded open edges + `p95 <= 1%` diagonal) and automatic voxel+shrinkwrap fallback.
- **`mesh_prep.py` + `mesh_geometry.py` + `blender_views.py`:** 6-view orthographic visual+geometry regression gate (symmetric Hausdorff with contact-crease clustering, Silhouette IoU, world-space normal angle, albedo SSIM, and diff `sheet.png`).
- **`mesh_simplify.mjs` + `mesh_deviation.mjs` + `mesh_gltf.mjs`:** attribute-weighted (UV + normal + vertex color) `meshopt` simplification ladder with per-connected-piece deviation budgeting (`pieces_broken`).
- **Mandatory Roblox overrides (`$ZENITH_MOON_ROBLOX_DEV/assets/roblox_mesh_spec.json`):** both `validate_glb.py` and `blender_asset_gates.py` now accept `--roblox` (and `--accessory` for the `4,000`-tri cap) to validate directly against `assets/roblox_mesh_spec.json` with no separate `brief.json` required: `<= 20,000` tris/MeshPart (`<= 4,000` accessories), `1` UV set in `[0,1]`, `1` material/mesh, `<= 1024px` PNG/JPG, OpenGL `+Y` normals, `FBX_SCALE_UNITS` + `axis_forward="Z"` + `axis_up="Y"`, `export_vertex_color="ACTIVE"`, `export_draco_mesh_compression_enable=False`. Strip KTX2, WebP, glTF ORM packing, and UV2 lightmaps (not supported by Roblox Importer).
