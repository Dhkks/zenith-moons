---
name: roblox-procedural-worlds
description: Build deterministic procedural Roblox worlds, terrain, dungeons, Wave Function Collapse layouts, infinite chunked streamed worlds, and balanced procedural loot. Covers counter-based 32-bit hashing, fBm/ridged/warped/Voronoi/3D-cave math.noise terrain, MST+loop dungeon graphs with lock-and-key validation and greedy rect merging, strict Luau bitmask WFC, Parallel Luau server chunk managers, and power-budget loot generators. Use for procedural generation, deterministic seeds, noise terrain, procedural dungeons, WFC, infinite chunked worlds, or procedural loot.
---

# Roblox Procedural Worlds

Generate deterministic, validated Roblox terrains, dungeons, tile cities, infinite chunked worlds, and balanced item loot using pure-data Luau pipelines, counter-based hashing, and frame-budgeted builders.

## When to use

- Designing deterministic seed/hash pipelines (`Hash`, `Stream`, golden-hash tests) that survive chunk visit order and cross-server sharing.
- Shaping `math.noise` heightfields, Voronoi biome borders, POI flattening masks, 3D caves, and fractional-occupancy `WriteVoxels` chunks.
- Generating graph-based dungeons (MST + loops, BFS pacing, guaranteed-solvable locks/keys) and greedy-merging tiles into minimal Roblox Parts.
- Running a strict Luau bitmask Wave Function Collapse (WFC) solver for modular kits, or building an infinite chunked world with `Actor` Parallel Luau workers.
- Implementing affix-based or power-budget procedural loot with compact DataStore persistence and server anti-duplication.

## Rules

- **Describe first, build second; edit-time unless runtime is required.** Generate pure Luau data tables (heights, room graphs, tile grids, item stats), validate them, and pass them to a separate Instance builder. Prefer edit-time generation (tagged `Generated = "<gen>@<seed>"`) unless worlds must vary per run/server or exceed place limits.
- **Ban `math.random` and naive linear chunk seeds.** Linear formulas (`seed + cx * P1 + cz * P2`) collide across shifted seeds and correlate noise offsets. Use counter-based 32-bit `Hash` (`mul32` + `fmix`) or forked `Random.new(int32)` streams, sort dictionary keys before iterating, never rely on `GetChildren()` order, and quantise floats before branching.
- **Keep loot and secrets separate from world seeds.** Never derive drops, crits, or gacha from replicated world/daily seeds—use unseeded `Random.new()` on the server. Never store seeds for persistent items (balance edits corrupt them); store rolled values + data version `v` with append-only integer affix IDs.
- **Guarantee solvability and frame budgets.** Validate dungeon connectivity/locks with BFS and retry with derived seeds (if average retries `> 2–3`, fix conflicting rules); greedy-merge dungeon floors (`10x–30x` fewer parts) and build under an unparented anchored `Model` before parenting once. Keep runtime chunk builds inside a `2–4 ms` mobile frame budget (`16x16` terrain cells or Parallel Luau `Actor`s + `task.synchronize()` for `WriteVoxels`).
- **Coordinate chunk unloading with `StreamingEnabled` and origin precision.** Use rings with hysteresis (`Unload >= Visual + 2` and `>= StreamingTargetRadius`), cap player speed `<= N/2` chunks/s, pre-build destination collision rings before `RequestStreamAroundAsync`, and avoid building past `~15,000` studs from origin.

## Workflow

1. **Choose generation mode and lock determinism.** Decide edit-time vs server/client/hybrid runtime, wire `Hash` / `Stream` modules with `multi_edit`, and add a golden-hash `digest` test for order-independence and seams.
2. **Build pure-data generators.** Implement `math.noise` + Voronoi/POI/3D-cave heightfields, MST+loop dungeon + lock/key solver, bitmask WFC (`<= 32` rotated tiles), or power-budget loot tables via `script_read` and `multi_edit`.
3. **Wire Roblox builders and streaming.** Add greedy-merged `Part`/prefab builders, chunked `WriteVoxels` (`ExpandToGrid(4)`, `< 4,194,304` voxels/call), or `Actor` Parallel Luau workers with `2–4 ms` `Heartbeat` queues.
4. **Stress-test seeds and frame times in Studio.** Run 50+ seed sweeps and golden-hash checks via `execute_luau`, profile chunk builds in `start_stop_play`, and inspect terrain seams, dungeons, or WFC kits via `screen_capture` and `video_capture`.

## References

- Edit vs runtime modes, counter-based Hash/Stream modules, determinism traps, and golden-hash tests: notes title="Roblox Procedural Worlds reference" section="Seeds Determinism Counter-Based Hashing and Edit vs Runtime"
- Percentile noise calibration, domain warping, POI masks, Voronoi biomes, 3D caves, and smooth WriteVoxels: notes title="Roblox Procedural Worlds reference" section="Noise Functions Shaping Voronoi Biomes and 3D Caves"
- Grid scatter + Prim MST + loops, BFS lock-and-key placement, retries, and greedy rectangle merging: notes title="Roblox Procedural Worlds reference" section="Dungeon Graphs Lock-and-Key Validation and Greedy Merging"
- Strict Luau 32-bit bitmask WFC solver, contradiction handling, fixed constraints, and prefab builder: notes title="Roblox Procedural Worlds reference" section="Wave Function Collapse Bitmask Solver and Prefab Building"
- Chunk coordinates, hysteresis rings, priority server chunk manager, Parallel Luau Actors, and deltas: notes title="Roblox Procedural Worlds reference" section="Infinite Streamed Worlds Chunk Manager and Parallel Luau"
- Affix & power-budget loot generators, perfect-roll odds math, compact storage, and anti-duplication: notes title="Roblox Procedural Worlds reference" section="Procedural Loot Power Budgets Odds and Storage"
