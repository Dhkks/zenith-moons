---
name: gameplay-procgen-and-roguelike
description: Build deterministic procedural generation and roguelike systems in Roblox with seeded Random.new instances, fractal fBm math.noise terrain and two-axis biomes, Poisson/jittered scatter, rooms-and-corridors/BSP/cellular dungeon generators with flood-fill connectivity checks, weighted loot tables and pity bags, energy turn schedulers, symmetric shadowcasting FOV, and separated run-vs-profile permadeath saves. Use for procgen, dungeons, terrain noise, loot tables, or roguelikes.
---

# Gameplay Procedural Generation and Roguelikes

Generate deterministic, replayable Roblox maps, terrain, dungeons, and loot from explicit seeds, and wire turn-based or run-based roguelike/roguelite loops without softlocks or streak frustration.

## When to use

- Generating deterministic terrain heightmaps, islands, biomes, or object scatter with `math.noise` and `Random.new(seed)`.
- Building procedural dungeons (rooms + corridors, BSP, drunkard's walk, cellular automata caves) rendered as Roblox parts/rooms.
- Implementing weighted loot/enemy spawn tables, bag/shuffle fairness, or pity timers.
- Building turn-based or run-based roguelikes/roguelites with energy schedulers, FOV/fog-of-war, and permadeath vs meta-progression.

## Rules

- **Never use global `math.random` in generation code.** Pass an explicit `Random.new(seed)` instance through every generator step so the same seed + depth always produces the identical world for debugging, daily runs, and saving.
- **Generate into plain data grids first, build 3D parts second.** Carve into a 2D/3D Luau table (`0 = wall`, `1 = floor`), run validation, and only then spawn or pool Roblox `Model`s/`Part`s (time-slicing instantiation across frames to prevent hitches).
- **Always validate connectivity before spawning players.** Flood-fill from spawn and reconnect or discard isolated rooms/pockets; confirm a valid path exists from spawn to exit and that no key sits behind its own lock.
- **Decorrelate multi-field noise.** Offset or re-seed elevation and moisture noise separately so biomes do not collapse into diagonal bands, and normalize fBm octaves by total summed amplitude.
- **Separate run state from meta-profile state.** For roguelites/permadeath, keep per-run inventory/seed/floor distinct from persistent profile unlocks so wiping a dead run never wipes player progression.

## Workflow

1. **Inspect existing world templates and RNG usage.** Use `search_game_tree` and `script_grep` to check room prefab models, `math.random` calls, and DataStore schemas.
2. **Implement seeded pure-data generators.** Use `multi_edit` to build a seeded `Random` pipeline, fBm noise / dungeon carver, flood-fill connectivity validator, and weighted/pity loot tables in shared or server `ModuleScript`s.
3. **Wire 3D instantiation and roguelike loop.** Convert validated grids into Roblox rooms/terrain (`execute_luau` / server builder) amortized across frames; add energy turn scheduling or FOV if turn-based.
4. **Sweep multiple seeds in Studio.** Run `start_stop_play` or `execute_luau` across 50+ seeds to assert 100% reachability, zero infinite placement loops, and smooth generation frame times via `get_console_output` and `screen_capture`.

## References

- Seeded Random, fBm math.noise, island shaping, biomes, and scatter: notes title="Gameplay Procgen and Roguelike reference" section="Seeded RNG and Fractal Noise Biomes"
- Rooms+corridors, BSP, drunkard's walk, cellular caves, and flood-fill validation: notes title="Gameplay Procgen and Roguelike reference" section="Dungeon Algorithms and Connectivity"
- Weighted drop tables, depth scaling, shuffle bags, and pity timers: notes title="Gameplay Procgen and Roguelike reference" section="Weighted Loot Tables and Pity Bags"
- Energy turn scheduler, symmetric shadowcasting FOV, and permadeath persistence: notes title="Gameplay Procgen and Roguelike reference" section="Turn Schedulers FOV and Permadeath"
- Random Seeds and Wave Function Collapse: notes title="Gameplay Procgen and Roguelike reference" section="Random Seeds and Wave Function Collapse"
