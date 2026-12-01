---
title: Gameplay Procgen and Roguelike reference
---

<!-- tldr:start -->
Roblox procedural generation and roguelike reference: deterministic Random.new(seed) plumbing, multi-octave fBm over Luau math.noise with elevation shaping/island masks/two-axis biomes and jittered scatter, rooms-and-corridors/BSP/drunkard/cellular-automata dungeon carvers with flood-fill connectivity checks, weighted depth-scaled loot tables with shuffle bags and pity timers, energy turn schedulers, symmetric shadowcasting FOV, and run-vs-profile permadeath separation.
<!-- tldr:end -->

## Seeded RNG and Fractal Noise Biomes

Create dedicated `Random.new(seed)` objects and pass them explicitly everywhere—never touch global `math.random`, and never let frame timing or table-key hash iteration order leak into generation.

### Fractal Brownian Motion (fBm) over Luau `math.noise`

Luau's built-in `math.noise(x, y, z)` returns roughly `[-0.5, 0.5]` (occasionally slightly wider); rescale into `[0, 1]` and normalize summed octaves by total amplitude (`lacunarity = 2.0`, `gain = 0.5`). Offset each octave so layers do not correlate near `(0, 0)`:

```lua
--!strict
local function fbm2D(x: number, y: number, seedOffset: number, octaves: number): number
	local total, amp, freq, norm = 0, 1, 1, 0
	for i = 1, octaves do
		local n = math.noise(x * freq + seedOffset + i * 31.7, y * freq - seedOffset + i * 17.3)
		local n01 = math.clamp(n + 0.5, 0, 1)
		total += amp * n01
		norm += amp
		amp *= 0.5
		freq *= 2.0
	end
	return total / norm
end
```

- **Elevation shaping:** Flat valleys/sharp peaks: `e ^ 2.2`; mountain ridges: `1 - math.abs(2 * n01 - 1)`; terraces: `math.round(e * levels) / levels`.
- **Island mask:** With normalized `nx, ny` in `[-1, 1]`, square-bump falloff `d = 1 - (1 - nx*nx) * (1 - ny*ny)` blended via `e = e + ((1 - d) - e) * mix` guarantees ocean borders.
- **Two-axis biomes:** Sample **elevation** (`seedA`) and **moisture** (`seedB`, distinct seed!) and look up biome (`e < 0.10 -> Ocean`, `e < 0.12 -> Beach`, `e > 0.80 -> Snow/Tundra`, `m < 0.16 -> Desert`, `m < 0.50 -> Grassland`, else `Forest`).
- **Natural prop scatter (trees/rocks):** Use a **jittered grid** or **Poisson disc sampling** rather than high-frequency noise thresholds so props maintain minimum spacing without unnatural clumping.
- **Seamless wraparound:** Sample 3D `math.noise(math.cos(angle) * r, math.sin(angle) * r, y)` on a cylinder to tile East-West seamlessly.

## Dungeon Algorithms and Connectivity

Carve into a plain 2D grid (`0 = wall`, `1 = floor`) first; cap placement attempts so small maps never spin infinitely.

- **Rooms + L-Corridors:** Attempt up to `N` random non-overlapping rectangles (padded by 1 tile for walls), carve each room, and link room `i` to room `i - 1` (or build a Minimum Spanning Tree + 1–2 extra edges for loops) with horizontal-then-vertical L-tunnels. Spawn in room 1; place exit in the farthest room.
- **BSP (Binary Space Partitioning):** Recursively split the rectangle along its longer axis until leaf width/height `< 2 * minSize`; place one room per leaf; connect left/right sibling rooms while unwinding recursion. Produces neat, building-like grids.
- **Drunkard's Walk / Cellular Automata Caves:** Either step a digger randomly carving floor until `45%` open, or randomly fill `45%` walls then run 4–5 smoothing passes (`>= 5` wall neighbors in 3×3 -> wall, else floor).

### Mandatory Flood-Fill Connectivity Check

```lua
--!strict
local function reachableFloor(grid: { { number } }, w: number, h: number, sx: number, sy: number): { [number]: boolean }
	local seen: { [number]: boolean } = {}
	local stack = { { sx, sy } }
	while #stack > 0 do
		local pt = table.remove(stack) :: { number }
		local x, y = pt[1], pt[2]
		local key = y * w + x
		if x >= 1 and x <= w and y >= 1 and y <= h and not seen[key] and grid[y][x] == 1 then
			seen[key] = true
			table.insert(stack, { x + 1, y })
			table.insert(stack, { x - 1, y })
			table.insert(stack, { x, y + 1 })
			table.insert(stack, { x, y - 1 })
		end
	end
	return seen
end
```

If any floor tile is unreachable, carve a tunnel to the nearest reached cell (or discard all regions except the largest for caves) and re-verify before building Roblox parts.

## Weighted Loot Tables and Pity Bags

```lua
--!strict
export type WeightedEntry<T> = { item: T, weight: number }

local function weightedPick<T>(rng: Random, entries: { WeightedEntry<T> }): T
	local total = 0
	for _, e in entries do total += e.weight end
	local roll = rng:NextNumber(0, total)
	local acc = 0
	for _, e in entries do
		acc += e.weight
		if roll < acc then return e.item end
	end
	return entries[#entries].item
end
```

- **Depth scaling:** Gate high-tier loot behind `minDepth` and scale rare weights up by depth factor so early floors cannot snowball.
- **Anti-streak fairness:** Pure weighted rolls produce frustrating dry streaks. Use either a **shuffle bag** (populate proportional copies, Fisher-Yates shuffle with `rng`, draw without replacement, refill when empty) or a **pity counter** (increment misses since last rare; boost or guarantee rare once `misses >= threshold`).

## Turn Schedulers FOV and Permadeath

- **Energy-based turn scheduler:** Instead of rigid "player then all enemies" turns, give each actor `energy` and `speed` (e.g., `100` normal, `150` hasted). Loop in stable actor order adding `actor.energy += actor.speed`; whenever `energy >= 100`, deduct `100` and execute exactly one discrete action. Lock input until the turn finishes resolving.
- **Symmetric Shadowcasting FOV:** Avoid naive raycast-per-tile visibility (flickers and creates asymmetric vision where monsters see players who cannot see them). Scan 8 octants outward to circular radius `dx*dx + dy*dy <= R*R`, narrowing slope intervals `[startSlope, endSlope]` behind wall tiles, and record `explored` tiles separately (visible = lit, explored-not-visible = dimmed, unseen = hidden).
- **Run vs Profile state:** Persist `runState` (seed, floor, HP, run inventory) separately from `profileState` (meta-unlocks, high scores, permanent currency). For strict permadeath, invalidate `runState` on death (or on load to prevent save-scumming) without ever touching `profileState`.

## Random Seeds and Wave Function Collapse

### `Random Seeds` and Deterministic Generation

- **A seed means nothing without identical code and data:** Changing generator code, asset weights, or table iteration order breaks reproducibility for old seeds.
- **Never use global `math.random` in generators:** Create a dedicated **`Random.new(seed)`** stream scoped to one purpose so unrelated systems cannot shift draw order.
- **Hash-combine coordinates for sub-seeds:** Avoid linear sub-seed formulas (such as `seed + x * 1000 + z`), which create visible diagonal patterns—hash-combine the master seed and chunk/cell coordinates before instantiating each local `Random` stream.
- **Noise coordinate offset:** Never sample Perlin/Simplex noise at raw integer coordinates (where gradient noise evaluates to `0`); scale coordinates by a non-integer frequency and offset by seed-derived shifts.
- **Replication & loot scope:** Determinism lets servers transmit a single seed plus player inputs instead of full dungeon geometry so every client rebuilds the same layout. Seed-only items are suitable for unsaved run-only roguelike drops or chest previews, not persisted economy items whose definitions may evolve across patches.

### `Wave Function Collapse` (WFC)

- Wave Function Collapse is a **seeded constraint solver** for modular tiles, rooms, or architecture pieces: each cell tracks allowed candidates, collapses the lowest-entropy cell using a seeded `Random` stream, and propagates adjacency constraints to neighbors.
- Use WFC as an alternative to continuous noise whenever discrete structural rules (doorways aligning, walls closing cleanly, corridor connectivity) matter more than smooth heightfields.
