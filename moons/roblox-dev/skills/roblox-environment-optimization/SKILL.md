---
name: roblox-environment-optimization
description: Audit and optimize Roblox environments for mobile and PC covering art budgets (triangles, draw calls, instancing, shadows, instance counts), Parts vs Unions vs MeshParts and GeometryService CSG, MaterialVariants/SurfaceAppearance/texture memory, collision flags and WorldRoot collision groups, and RenderFidelity/SLIM/ModelStreaming/scripted LOD. Use for map performance, draw-call batching, collision setup, MaterialVariants, texture memory, SLIM, or StreamingEnabled optimization.
---

# Roblox Environment Optimization

Keep Roblox maps fast on mid-range phones and PCs by enforcing draw-call instancing, triangle/texture/shadow budgets, clean collision separation, and layered LOD + streaming.

## When to use

- Auditing a map's instance count, draw calls, shadow casters, semi-transparent overdraw, or texture memory.
- Choosing between `Part`, `UnionOperation` (`GeometryService`), `MeshPart`, and `Terrain`, or fixing instancing/CSG/vertex-colour traps.
- Configuring `MaterialVariant`, `SurfaceAppearance`, stud overlays, scrolling textures, or preloading critical images.
- Splitting visual meshes from primitive colliders, registering `WorldRoot` collision groups, or running collision regression ray-grids.
- Configuring `StreamingEnabled`, `ModelStreamingMode`, `Model.LevelOfDetail` (`SLIM` / `StreamingMesh`), or scripted LOD with hysteresis.

## Rules

- **Optimize draw calls before chasing raw triangle counts.** Identical `MeshPart`s only instance when `MeshContent`, `SurfaceAppearance` (or `TextureContent`), and `Material` match—always clone in Studio rather than re-importing, and avoid stacking `Decal`/`Texture` instances (`30` decals = `30` draws).
- **Stay inside mobile-first budgets with `20–30%` headroom.** Target `300k–600k` visible tris on phones (`1M+` PC), `<= 20,000` tris per mesh, `3k–10k` instances per dressed zone, `<= 512x512` textures (`<= 256` minor; `1024` only for shared trim sheets), `CastShadow = false` on small/distant/Neon parts, and minimal shadowed local lights (shadows turn off below graphics level `4`).
- **Use `WorldRoot` collision groups and `GeometryService` CSG.** Never use deprecated `PhysicsService` collision group methods, `BasePart:SetPartCollisionGroup`, or `BasePart:UnionAsync`. Call `workspace:RegisterCollisionGroup` / `CollisionGroupSetCollidable`, assign `BasePart.CollisionGroup` directly, and use `GeometryService:SubtractAsync` / `UnionAsync`.
- **Separate visuals from collision and remember `CanQuery`.** `Transparency = 1` does not disable collision, touch, or query, and `CanQuery` can only be `false` when `CanCollide = false`. Use invisible primitive `Part`/`WedgePart` colliders for complex meshes and stairs; never use `PreciseConvexDecomposition` on non-walkable decor.
- **Configure streaming and SLIM deliberately.** Use `StreamOutBehavior = Opportunistic`, `ModelStreamingBehavior = Improved`, `StreamingIntegrityMode = PauseOutsideLoadedArea`, `Atomic` for whole props/buildings, `Persistent` sparingly, and `SLIM` only on static non-Union models (offset coplanar faces `>= 0.01` studs). Always call `Player:RequestStreamAroundAsync` before teleporting.
- **Keep `TextureID` and `EditableMesh` gotchas in mind.** A `MeshPart` with `TextureID` ignores `Material` changes until `TextureID` is cleared; `EditableMesh`/`EditableImage` fail in published games without explicit permissions.

## Workflow

1. **Run baseline art and material audits.** Use `execute_luau` to run the art audit (instances, unique meshes, shadow casters, transparent parts, decals, lights) and material audit (missing `MaterialVariant`s, base material counts), plus `screen_capture` in busy views.
2. **Fix geometry, materials, and texture memory.** Replace unnecessary unions or high-cost meshes (`insert_asset`, `generate_mesh`), clone shared meshes/looks, consolidate `MaterialVariant`s and trim sheets (`upload_image`, `generate_texture`, `generate_material`), and disable shadows/collision/query/touch on decor via `execute_luau`.
3. **Wire collision, streaming, and LOD.** Use `script_read` and `multi_edit` to register `WorldRoot` collision groups, tag `EnemyFloor` surfaces, pre-stream teleports (`RequestStreamAroundAsync`), batch-assign `SLIM`/`Disabled` with reversible `PreLOD` attributes, and add hysteresis scripted LOD for heavy landmarks/VFX.
4. **Verify regressions in Play mode.** Run the ray-grid collision diff script via `execute_luau`, test teleport streaming and low-graphics fallback in `start_stop_play`, and confirm visual/perf targets via `screen_capture` and `video_capture`.

## References

- Cost drivers, instancing rules, mobile/PC budgets, and art audit script: notes title="Roblox Environment Optimization reference" section="Art Budgets Triangles Draw Calls and Audit Script"
- Part/Union/MeshPart decision rules, GeometryService CSG, pivots, and reversible bulk passes: notes title="Roblox Environment Optimization reference" section="Parts Unions MeshParts and Runtime CSG"
- MaterialVariant overrides, SurfaceAppearance AlphaModes, texture memory math, and audit/preload scripts: notes title="Roblox Environment Optimization reference" section="Materials MaterialVariants SurfaceAppearance and Textures"
- Part flags, CollisionFidelity, visual/collider split, WorldRoot collision groups, and ray-grid diff: notes title="Roblox Environment Optimization reference" section="Collision Physics Geometry and WorldRoot Groups"
- RenderFidelity, StreamingEnabled settings, SLIM gotchas, and scripted LOD with hysteresis: notes title="Roblox Environment Optimization reference" section="Level of Detail SLIM and Model Streaming"
