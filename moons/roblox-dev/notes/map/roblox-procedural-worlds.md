---
title: Roblox Procedural Worlds reference
---

<!-- tldr:start -->
- Describe pure Luau data tables first, build Roblox Instances second; prefer edit-time generation (tagged `Generated = "<gen>@<seed>"`) unless runtime variety or scale is required.
- Use counter-based 32-bit `Hash` (`mul32` + `fmix`) instead of `math.random` or linear chunk seeds; sort dictionary keys, never trust `GetChildren()` order, and verify with golden-hash `digest` tests.
- Calibrate `math.noise` empirically (`20,000` samples), blend Voronoi biome borders smoothly, query POIs by distance (not chunk), prune 3D cave blobs, and write `4`-stud fractional-occupancy voxels.
- Generate dungeons with Prim's MST + `10–20%` loops + BFS lock/key placement + greedy rectangle merging (`10x–30x` fewer parts); run WFC with a 32-bit bitmask solver and `fixed` structural seeds.
- Drive infinite worlds with hysteresis chunk rings, `2–4 ms` frame budgets, `Actor` Parallel Luau workers (`task.synchronize()` before `WriteVoxels`), seed+delta saves, and `< 15,000`-stud origin bounds.
<!-- tldr:end -->

## Seeds Determinism Counter-Based Hashing and Edit vs Runtime

- **Modes:** **Edit-time** (default; command bar/plugin, saved & hand-edited; tag top-level roots `Generated = "<gen>@<seed>"` for safe `clearGenerated` + exclusion manifest). **Server runtime** (authoritative collision/pathfinding, replicates all—20k-part dungeon stalls join). **Client runtime** (shared seed, zero geometry replication, no server validation). **Hybrid** (server builds coarse colliders; clients scatter cosmetics from shared seed).
- **Determinism traps:** Ban `math.random` (shared VM state) and linear chunk seeds (`seed + cx * P1 + cz * P2` collides across shifted seeds and correlates noise). Always sort dictionary keys (`table.sort`), select prefabs from sorted arrays (never `GetChildren()`), pause fixed work lists on frame budgets (never skip work), quantise floats (`1/1024`) before branching, and save `{ seed, version }`.
- **Security & cross-server:** Never derive loot/crits from replicated world/daily seeds (use unseeded `Random.new()`). Share weekly seeds via UTC (`Hash.hash(Hash.string("weekly"), DateTime.now().UnixTimestamp // 604800)`) or DataStore/MemoryStore. Test determinism via a golden-hash `digest` across reversed chunk orders (`A,B,C` vs `C,B,A`) and chunk seams.

```lua
--!strict
-- Counter-based 32-bit Hash (exact in Luau doubles < 2^53)
local Hash = {}
local TWO32 = 4294967296
local function mul32(a: number, b: number): number
	local lo = b % 65536
	return (a * lo + ((a * ((b - lo) / 65536)) % 65536) * 65536) % TWO32
end
local function fmix(h: number): number
	h = mul32(bit32.bxor(h, bit32.rshift(h, 16)), 0x85EBCA6B)
	h = mul32(bit32.bxor(h, bit32.rshift(h, 13)), 0xC2B2AE35)
	return bit32.bxor(h, bit32.rshift(h, 16))
end
local function u32(n: number): number return math.floor(n) % TWO32 end
function Hash.hash(seed: number, a: number?, b: number?, c: number?, d: number?): number
	local h = fmix(u32(seed))
	if a then h = fmix(bit32.bxor(h, u32(a))) end
	if b then h = fmix(bit32.bxor(mul32(h, 31), u32(b))) end
	if c then h = fmix(bit32.bxor(mul32(h, 37), u32(c))) end
	if d then h = fmix(bit32.bxor(mul32(h, 41), u32(d))) end
	return h
end
function Hash.float(seed: number, a: number?, b: number?, c: number?, d: number?): number
	return Hash.hash(seed, a, b, c, d) / TWO32
end
function Hash.string(s: string): number
	local h = 2166136261
	for i = 1, #s do h = mul32(bit32.bxor(h, string.byte(s, i)), 16777619) end
	return h
end
function Hash.rng(seed: number, purpose: string, a: number?, b: number?, c: number?): Random
	return Random.new(Hash.hash(bit32.bxor(u32(seed), Hash.string(purpose)), a, b, c))
end
return Hash
```

## Noise Functions Shaping Voronoi Biomes and 3D Caves

- **`math.noise(x, y, z)` quirks:** Bell-shaped (mostly `-0.5..0.5`, can exceed `[-1, 1]`), returns `0` at integer lattice points—scale by non-integer frequencies, keep hashed offsets moderate (thousands, not billions, to protect float precision), and rotate coordinates per octave. Calibrate sea/snow thresholds empirically by sorting `20,000` random samples (`< 1%` error).
- **Shaping & POI masks:** Ridged `1 - |n|`; power `t^2.5` (lowlands + peaks) / `t^0.5` (plateaus); smoothstep `t*t*(3 - 2*t)`; terrace `lerp(t, floor(t*n)/n, k)`; domain warp (`strength = 0.3..1.0 / freq`, `+2` noise calls). Flatten POIs by querying POIs **by distance** (never chunk membership, which creates seams) with smoothstep fade from `radius` to `1.6 * radius`. Compute slope via finite difference `(h(x+4,z) - h(x-4,z)) / 8` and `dz`.
- **Voronoi biomes:** Jitter feature points in `[0.1, 0.9]` of each `cellSize` cell so a `3x3` search is exact; border distance = `d2 - d1`. Blend heights across `blendWidth` (or shared base + biome detail), but never average materials—pick dominant biome + hash dither at borders.
- **3D caves & smooth voxels:** Restrict 3D density (`(surface - y)/24 + noise(x/60, y/40, z/60)*0.8`, subtract `2` where worm `|noise| < 0.04` below `surface - 8`) to a narrow Y band, flood-fill from bottom to prune floating blobs, clamp tiny occupancies (`< 0.1`) to `0`, and write `Region3:ExpandToGrid(4)` with `occ = math.clamp((h - cellBottom) / 4, 0, 1)`. Optimize with `8`/`16`-stud bilinear base height, cached columns, `--!native`, and Parallel Luau.

```lua
--!strict
local function fbm(x: number, z: number, seed: number, oct: number, freq: number, lac: number, gain: number): number
	local sum, amp, norm, ox, oz = 0, 1, 0, (seed % 10000) * 0.6180339, (seed % 10000) * 0.3819660
	for _ = 1, oct do
		sum += math.noise(x * freq + ox, z * freq + oz, (seed % 1000) * 0.1) * amp
		norm += amp; amp *= gain; freq *= lac; ox += 17.31; oz += 41.73
	end
	return sum / norm
end
```

## Dungeon Graphs Lock-and-Key Validation and Greedy Merging

- **Graph structure:** Pick method by genre: prefab connector growth (`alignRoom` via `Attachment.WorldCFrame * CFrame.Angles(0, math.pi, 0)`), grid scatter + graph (roguelikes), BSP (dense interiors), cellular automata (caves), or WFC. Pure spanning trees feel repetitive—compute Prim's MST (`O(n^2)` Manhattan distance), then add **`10–20%`** of short non-tree edges back as loops (`d < 18`, `rng:NextNumber() < 0.15`).
- **BFS pacing & guaranteed-solvable locks/keys:** Find graph diameter via 2× BFS; place boss/exit, dead-end treasure, and difficulty scaling by **BFS depth** (target critical path `40–60%` of rooms). For locks: pick an edge on the second half of the critical path -> temporarily remove it -> BFS from start ("before" region) -> place key in a before-room (prefer dead end) -> restore & lock edge. Validate room count, zero unreachable rooms (`depth == -1`), critical-path length, and key reachability; retry with `Hash.hash(baseSeed, attempt)` (`> 2–3` avg retries means conflicting rules).
- **Roblox build rules:** Corridor width `> 2 * agentRadius`; use `PathfindingModifier` on dynamic doors; build the entire floor under an **unparented anchored `Model`** then parent once; send compact layout tables to clients for minimaps under streaming. Use **greedy rectangle merging** (`10x–30x` fewer parts):

```lua
--!strict
-- Greedy 2D rectangle merger on flat W*H tile array (10x-30x fewer floor Parts)
local function mergeRects(tiles: { number }, W: number, H: number, value: number): { { number } }
	local claimed = table.create(W * H, false)
	local out: { { number } } = {}
	for z = 1, H do
		for x = 1, W do
			local k = (z - 1) * W + x
			if tiles[k] == value and not claimed[k] then
				local w = 1
				while x + w <= W and tiles[k + w] == value and not claimed[k + w] do w += 1 end
				local h, grow = 1, true
				while grow and z + h <= H do
					for i = 0, w - 1 do
						local kk = (z + h - 1) * W + x + i
						if tiles[kk] ~= value or claimed[kk] then grow = false break end
					end
					if grow then h += 1 end
				end
				for dz = 0, h - 1 do for dx = 0, w - 1 do claimed[(z + dz - 1) * W + x + dx] = true end end
				table.insert(out, { x, z, w, h })
			end
		end
	end
	return out
end
```

## Wave Function Collapse Bitmask Solver and Prefab Building

- **Tile set rules:** Use the socket-based simple tiled model for 3D Roblox kits. Name sockets by what crosses the edge (`road`, `grass`); asymmetric edges require directed pairs (`cliff_a` <-> `cliff_b`). Every socket needs a filler/straight-through tile or contradictions spike. Deduplicate rotations (`withRotations`) so symmetric tiles don't inflate weight, and keep rotated tiles `<= 32` for a single 32-bit bitmask.
- **Global structure & performance:** Stamp main roads, borders, landmarks, or noise land/water masks into `fixed` before solving. Naive observe is `O(cells^2)` (fast up to `~40x40`; for larger grids or 3D, use option-count buckets or `16x16` chunks passing neighbour borders as `fixed`). Restart with derived seed if contradiction rate `< 10–20%`; otherwise add transition tiles. Solver is pure (Parallel Luau safe).
- **Kit rules:** Pivot at tile centre, floor `Y = 0`, exact `TILE` width (`16`), north = `-Z`, clockwise rotation = `-t.rotation * math.pi / 2`. Debug with flat coloured tiles + arrows before 3D prefabs.

```lua
--!strict
-- Core 32-bit bitmask WFC propagation & observe loop (1=N, 2=E, 3=S, 4=W)
export type Tile = { name: string, weight: number, sockets: { string }, rotation: number }
local DX, DZ = { 0, 1, 0, -1 }, { -1, 0, 1, 0 }
local function popcount(m: number): number
	local c = 0; while m ~= 0 do m = bit32.band(m, m - 1); c += 1 end; return c
end
local function propagate(domain: { number }, stack: { number }, compat: { { number } }, W: number, H: number): boolean
	while #stack > 0 do
		local c = table.remove(stack) :: number
		local cx, cz, dom = (c - 1) % W + 1, (c - 1) // W + 1, domain[c]
		for d = 1, 4 do
			local nx, nz = cx + DX[d], cz + DZ[d]
			if nx >= 1 and nx <= W and nz >= 1 and nz <= H then
				local allowed, m = 0, dom
				while m ~= 0 do
					local low = bit32.band(m, -m % 4294967296)
					allowed = bit32.bor(allowed, compat[d][bit32.countrz(low) + 1])
					m = bit32.bxor(m, low)
				end
				local ni = (nz - 1) * W + nx
				local nd = bit32.band(domain[ni], allowed)
				if nd ~= domain[ni] then
					if nd == 0 then return false end
					domain[ni] = nd; table.insert(stack, ni)
				end
			end
		end
	end
	return true
end
```

## Infinite Streamed Worlds Chunk Manager and Parallel Luau

- **Coordinates & rings:** Use chunk size multiple of `4` (`64` or `128` studs) and `math.floor` (never truncate negative coords). Pack integer keys `(cx + 1048576) * 2097152 + (cz + 1048576)` (`< 2^42`). Rings: Collision `1–2` chunks, Visual `4–8` chunks, Unload `Visual + 2` (hysteresis prevents border thrashing; keep server `Unload >= StreamingTargetRadius`). Priority score: `dist - ahead * 1.5` (velocity dot product); re-sort only when a player crosses a chunk border.
- **Frame budgets & Parallel Luau:** Budget `2–4 ms`/frame on `Heartbeat` (`table.move` to trim queue instead of `O(n)` `table.remove(q, 1)`). Dispatch heavy voxel/noise generation to `4–8` worker `Actor`s via `SendMessage`, compute arrays inside `BindToMessageParallel`, then call `task.synchronize()` before `workspace.Terrain:WriteVoxels(region, 4, mats, occs)`.
- **Streaming, unloading & persistence:** Set chunk prop models to `ModelStreamingMode.Atomic`, `StreamOutBehavior = Opportunistic`. Cap player travel speed `<= N/2` chunks/s (build rate `N`), pre-build destination collision ring before `Player:RequestStreamAroundAsync`, and pin chunks containing active bases/drops. Unload by writing `Enum.Material.Air` + `Destroy()` chunk folder + pruning registries. Save **seed + per-chunk delta lists** (compact binary `buffer` + generator version). Stay within `~15,000` studs of origin (teleport across regions with region offsets to avoid float jitter).

```lua
--!strict
-- Worker Actor script (4-8 Actors; parent under ServerScriptService)
local actor = script:GetActor()
assert(actor, "must run under an Actor")
local Gen = require(game:GetService("ServerScriptService").WorldGen.Generate)
actor:BindToMessageParallel("Build", function(cx: number, cz: number, seed: number)
	local region, materials, occupancy = Gen.chunkArrays(cx, cz, seed)
	task.synchronize()
	workspace.Terrain:WriteVoxels(region, 4, materials, occupancy)
end)
```

## Procedural Loot Power Budgets Odds and Storage

- **Anatomy & generation:** Consider fixed item + single quality `%` before full affixes. Each `AffixDef` (stored in an **ordered array**, never a dictionary) defines `id`, `group` (mutual exclusion), `tags`, `minIlvl`, `weight`, `stat`, `min`, `max`, `perIlvl`, quantisation `step`, and `slot` (`"prefix"|"suffix"`). Sort implicit stat keys before rolling; quantise with `math.floor(x / step + 0.5) * step`.
- **Power-budget self-balancing:** Assign each stat a point cost (`1 dmg = 1 pt`, `1% atkSpd = 1.5 pts`). Compute `budget = 20 * rarityMult * (1 + ilvl * 0.05) * rng:NextNumber(0.95, 1.05)`. Pick eligible affixes (same tag/group/slot caps), draw random shares (`0.6..1.4`) normalized to sum `1`, divide each share by its stat cost, quantise, and clamp to `[min, max + grow]`.
- **Odds & simulation:** A quantised range `10..20` step `1` has `11` discrete values -> 4 perfect rolls = `setProb * (1/11)^4` (`~1 in 14,600 * setProb`). Verify drop rates with a 1,000,000-item offline loop and convert to player-hours.
- **Storage, migrations & security:** **Never store seeds for persistent items**—store rolled values + schema version `v`. Full JSON (`~300 B`/item -> `500` items = `150 KB`, exceeding `< 100 KB` profile targets) should be compressed with short keys, **append-only integer affix IDs** (never reuse), integer-scaled values (`6` for `0.06`), or `buffer` + base64. Migrate balance changes via future-only, percentile rescaling on load, or a `legacy` flag. Generate **server-side only** with unseeded `Random.new()`, assign `uid = HttpService:GenerateGUID(false)`, reject duplicate `uid`s on load/trade, and disclose odds for Robux-paid rerolls.
