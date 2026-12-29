---
name: roblox-asset-import-and-optimization
description: Export, validate, import, configure, and optimize Roblox 3D assets (GLB/FBX) for Studio and mobile devices. Covers Roblox mesh/texture hard limits, Blender 5.2 GLB/FBX export overrides, 3D Importer presets, PivotOffset and PrimaryPart.PivotOffset traps, CollisionFidelity and CreateMeshPartAsync, automated QA gates A1-A18 (symmetry, seating, self-intersections, planar caps), visual rubric V1-V9, and mobile draw-call/instancing/memory optimization. Use when importing 3D models, fixing 100x scale or broken pivots, auditing collisions, or optimizing meshes for mobile.
---

# Roblox Asset Import and Optimization

Export clean GLB/FBX assets from Blender without scale, normal, or vertex-color traps; pass deterministic geometry QA gates; configure Studio pivots and colliders idempotently; and stay within mid-range mobile draw-call, texture, and triangle budgets.

## When to use

- Exporting static props, kits, weapons, or characters from Blender to Roblox via GLB or FBX.
- Running pre-export QA gates (`A1–A18` geometry/symmetry/seating/cap checks and `V1–V9` visual scoring) on authored or generated meshes.
- Fixing 3D Importer issues (`Scene` naming, 100x FBX scale, missing vertex colors, rotated Open Cloud `PivotOffset`, ignored `WorldPivot` writes).
- Rebuilding `CollisionFidelity` via `AssetService:CreateMeshPartAsync`, setting up invisible box colliders, or auditing mobile instancing, overdraw, and skinned mesh performance.

## Rules

- **Enforce hard limits before touching Studio.** Every mesh must be **`<= 20,000` tris** (`<= 4,000` rigid/layered accessories; `<= 10,742` across 15 R15 body parts), watertight, zero n-gons, `1` UV set in `[0, 1]`, `1` material, `<= 4` bone influences/vertex, scale `(1,1,1)` and rotation `(0,0,0)` applied.
- **Override Blender's broken export defaults.** Prefer **GLB** with **`export_apply=True`** (default `False` drops bevels/weighted normals!), **`export_vertex_color='ACTIVE'`** (default `'MATERIAL'` drops color attributes!), `export_yup=True`, and `export_draco_mesh_compression_enable=False`. For **FBX**, set **`apply_scale_options='FBX_SCALE_UNITS'`** (default `FBX_SCALE_NONE` causes 100x scale bugs!), `add_leaf_bones=False`, `bake_anim=False`.
- **Reset `PivotOffset` and target `PrimaryPart.PivotOffset`.** Upload plugins can leave rotated `PivotOffset` on imported `MeshPart`s; always reset `part.PivotOffset = CFrame.new()`. When a `Model` has a `PrimaryPart`, writes to `Model.WorldPivot` are ignored—edit `PrimaryPart.PivotOffset` instead.
- **Never script `CollisionFidelity` directly on existing parts.** `CollisionFidelity` is read-only after creation; set it in Studio Properties or rebuild via `AssetService:CreateMeshPartAsync(Content.fromUri(id), opts)` + `old:ApplyMesh(fresh)`. Disable `CanCollide`/`CanTouch`/`CanQuery` on decor and use invisible primitive `Part` colliders for walkable geometry.
- **Optimize draw calls and texture RAM before triangles.** On mobile, cost order is draw calls -> texture memory (`1024` = `4x` memory of `512`) -> transparency overdraw -> GPU vertices -> triangles. Upload once and clone (re-importing breaks instancing), avoid `DoubleSided` and `0 < Transparency < 1`, and disable `CastShadow` on props `< 2` studs.
- **Pass numeric gates before visual review.** Any failure in gates `A1–A18` (tri cap, watertight, normals, symmetry `<= 1%`, seating `<= 2%`, zero self-intersections, ear-clipped planar caps) blocks shipping and caps review score at `5.0`.

## Workflow

1. **Validate and export offline.** Run `A1–A18` geometry gates and mobile GPU-vertex estimates in Blender (in the user's open Blender through the Blender MCP `execute_blender_code` when the Orbit has it), verify `<= 20,000` tris and budget tier, and export GLB (`export_apply=True`, `export_vertex_color='ACTIVE'`) or FBX (`FBX_SCALE_UNITS`).
2. **Import or insert into Studio cleanly.** Import via Studio 3D Importer (`Scale Unit = Studs`, `Upload to Roblox = Off` while iterating, `Creator = group` for group games, `Merge Meshes = Off` for kits, explicit Name) or bring in published assets with `search_asset` / `insert_asset` (or prototype meshes/textures with `generate_mesh` / `generate_texture` / `upload_image`).
3. **Normalize pivots, collisions, and flags via `execute_luau`.** Reset `PivotOffset`, set bottom-center `PrimaryPart.PivotOffset`, force `MeshPart.Color = Color3.new(1, 1, 1)` on vertex-colored/baked meshes, disable decor collisions and small shadows, and rebuild `CollisionFidelity` with `CreateMeshPartAsync` + `ApplyMesh` where needed.
4. **Run Studio mobile audits and visual verification.** Execute read-only import and instancing audits with `execute_luau` (flagging `Scene` models, scale ratios outside `[0.02, 50]`, transparent colliders, `AlphaMode.Transparency` + `Transparency == 0`, unique draw groups, and `Precise` fidelity), inspect `512 px` close-ups and gameplay views with `screen_capture`, and walk-test doorways/colliders with `start_stop_play` and `video_capture`.
5. **Measure the asset's frame cost in play.** Run the play-mode sampler before and after placing the asset at its real count (`start_stop_play`, `execute_luau` `Client`, `get_console_output`) and report frame ms, render CPU/GPU, draw calls, triangles, and texture memory deltas; never claim an asset is light without them.

## References

- Roblox hard limits, Blender 5.2 measured GLB/FBX overrides, and 3D Importer settings: notes title="Roblox Asset Import and Optimization reference" section="Hard Limits Blender Export Settings and 3D Importer"
- PivotOffset traps, CollisionFidelity rebuilds, and Studio post-import audit scripts: notes title="Roblox Asset Import and Optimization reference" section="Pivots Collisions and Studio Post-Import Audits"
- Automated mesh QA gates A1-A18 (symmetry, seating, self-intersections, caps) and visual rubric V1-V9: notes title="Roblox Asset Import and Optimization reference" section="Automated Mesh Gates A1-A18 and Visual Rubric"
- Mobile GPU/RAM cost hierarchy, budgets, instancing, skinned clusters, and audit scripts: notes title="Roblox Asset Import and Optimization reference" section="Mobile Mesh Optimization Instancing and Budgets"
- Baseline vs with-asset play-mode sampler and how to read its deltas: notes title="Roblox Asset Import and Optimization reference" section="Play-Mode Asset Cost Check"

- Executable asset gates (70-deg rig bend, normal-map UV audit, flat-map detector), GLB validator, roundtrip verifier, safe QuadriFlow, and meshopt simplifier: notes title="Roblox Asset Import and Optimization reference" section="Executable Asset Gates Roundtrip and GLB Intake Scripts"
