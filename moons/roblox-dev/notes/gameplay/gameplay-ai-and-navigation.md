---
title: Gameplay AI and Navigation reference
---

<!-- tldr:start -->
Roblox NPC AI and pathfinding reference: picking FSM vs Behavior Tree vs Utility AI, explicit state-object FSMs, stateful Sequence/Selector BT composites with RUNNING status and Blackboard sharing, seek/arrive steering vectors, complete Luau A* with min-heap and admissible heuristics (Manhattan/Octile/Euclidean), flow fields for swarms, and throttled Roblox PathfindingService with PathfindingModifier and stuck detection.
<!-- tldr:end -->

## Decision Models and Steering

Pick the simplest decision model that fits the agent's complexity:

| Model | Best Fit | Avoid When |
|---|---|---|
| **FSM** | 2–5 distinct states with obvious transitions (`Idle`, `Patrol`, `Chase`, `Attack`) | Transition matrix grows into nested `if` spaghetti |
| **Behavior Tree (BT)** | Prioritized reactive behaviors, preemption, reusable enemy subtrees | Only 3 trivial states |
| **Utility AI** | Nuanced trade-offs across continuous factors (HP, ammo, distance, cover) | You need rigid, easily traceable deterministic priorities |

Many production games combine them: an outer FSM (`Idle` / `Combat` / `Dead`) running a Behavior Tree inside `Combat`.

### Explicit FSM Structure

Keep transition rules inside each state table (`enter`, `update`, `exit`) rather than scattered boolean flags:

```lua
--!strict
export type State<T> = {
	name: string,
	enter: ((agent: T) -> ())?,
	update: (agent: T, dt: number) -> State<T>?,
	exit: ((agent: T) -> ())?,
}

local function stepFsm<T>(current: State<T>, agent: T, dt: number): State<T>
	local nextState = current.update(agent, dt)
	if nextState and nextState ~= current then
		if current.exit then current.exit(agent) end
		if nextState.enter then nextState.enter(agent) end
		return nextState
	end
	return current
end
```

### Steering Forces (Seek and Arrive)

For custom movers or flying/boids NPCs, compute smooth steering acceleration (`desired - currentVelocity`) clamped to `maxForce` rather than teleporting positions:

```lua
--!strict
local function limitVec(v: Vector3, maxMag: number): Vector3
	local m = v.Magnitude
	return if m > maxMag then v * (maxMag / m) else v
end

local function steerArrive(
	pos: Vector3,
	vel: Vector3,
	target: Vector3,
	maxSpeed: number,
	maxForce: number,
	slowRadius: number
): Vector3
	local toTarget = target - pos
	local dist = toTarget.Magnitude
	if dist < 0.05 then
		return -vel -- stop cleanly without micro-orbiting
	end
	local speed = maxSpeed * math.min(dist / slowRadius, 1)
	local desired = (toTarget / dist) * speed
	return limitVec(desired - vel, maxForce)
end
```

Always steer toward the **next waypoint** along the path (advancing once within arrival radius), never directly at the final goal through walls.

## Behavior Trees Blackboards and Utility AI

Every Behavior Tree node returns one of three statuses: `SUCCESS`, `FAILURE`, or `RUNNING`.

| Category | Node | Semantics |
|---|---|---|
| Composite | `Sequence` | Runs children left-to-right; stops on first `FAILURE` or `RUNNING` (logical AND) |
| Composite | `Selector` | Runs children left-to-right; stops on first `SUCCESS` or `RUNNING` (logical OR / fallback) |
| Composite | `Parallel` | Ticks all children; succeeds/fails by policy (e.g., N must succeed) |
| Decorator | `Inverter` / `Cooldown` / `Timeout` / `Repeat` | Transforms or gates one child's status |
| Leaf | `Condition` / `Action` | Pure blackboard test (`SUCCESS`/`FAILURE`) vs world action (returns `RUNNING` while active) |

### Stateful Sequence and Blackboard in Luau

```lua
--!strict
export type Status = "SUCCESS" | "FAILURE" | "RUNNING"
export type Blackboard = { [string]: any }
export type BtNode = { tick: (self: BtNode, bb: Blackboard, dt: number) -> Status }

local function makeSequence(children: { BtNode }): BtNode
	local idx = 1
	return {
		tick = function(_self, bb, dt): Status
			while idx <= #children do
				local status = children[idx]:tick(bb, dt)
				if status == "RUNNING" then
					return "RUNNING" -- resume this exact child next tick
				elseif status == "FAILURE" then
					idx = 1
					return "FAILURE"
				end
				idx += 1
			end
			idx = 1
			return "SUCCESS"
		end,
	}
end
```

A `Selector` is the exact mirror: advance `idx` on `FAILURE`, return immediately on `RUNNING`, and reset `idx = 1` on `SUCCESS` or exhaustion.

- **Blackboard decoupling:** Store `target`, `lastKnownPos`, `homePos`, `waypoints`, and cooldown timestamps in a per-agent `Blackboard` table. Perception writes to the blackboard; leaves only read/write blackboard keys so one `MoveTo(key)` leaf serves patrol, chase, investigate, and flee.
- **Utility scoring:** For nuanced decisions (heal vs flank vs reload), score each action as a weighted sum of normalized `0..1` response curves and pick the max (or softmax-sample for organic variety).

## A-Star Pathfinding and Roblox Navigation

### When to Use `PathfindingService` vs Custom A*

- **3D Roblox worlds (`PathfindingService`):** Use `PathfindingService:CreatePath({ AgentRadius, AgentHeight, AgentCanJump, AgentCanClimb, WaypointSpacing, Costs })` for arbitrary 3D geometry, jump links, and dynamic `PathfindingModifier` cost zones (e.g., avoid mud/lava, pass through locked doors).
- **Grid / tile / room graphs (Custom A*):** Use A* directly for turn-based roguelikes, tower-defense grids, or custom weighted graphs where you control every edge cost.
- **Large crowds heading to one goal (Flow Field):** Run one breadth-first/Dijkstra sweep outward from the goal tile and let 100+ enemies follow the downhill gradient instead of running 100 separate A* calls.

### Admissible A* Heuristics

A* guarantees the shortest path **only** if `h(n)` never overestimates true remaining cost (scaled by minimum edge cost):
- **4-way grid:** Manhattan `dx + dy`
- **8-way grid:** Octile `(dx + dy) + (math.sqrt(2) - 2) * math.min(dx, dy)`
- **Free 2D/3D space:** Euclidean `math.sqrt(dx*dx + dy*dy)`

### Complete Graph A* Core (Test Goal on Pop)

```lua
--!strict
-- Min-heap push/pop omitted for brevity; pop lowest f = g + h each iteration.
local function aStar<N>(
	start: N,
	goal: N,
	neighbors: (N) -> { N },
	edgeCost: (N, N) -> number,
	heuristic: (N, N) -> number
): { N }?
	local open: { { f: number, node: N } } = { { f = 0, node = start } }
	local cameFrom: { [N]: N } = {}
	local gScore: { [N]: number } = { [start] = 0 }

	while #open > 0 do
		-- Extract node with minimum f (use a binary min-heap for grids > ~200 nodes)
		local bestIdx = 1
		for i = 2, #open do
			if open[i].f < open[bestIdx].f then bestIdx = i end
		end
		local current = table.remove(open, bestIdx) :: { f: number, node: N }
		if current.node == goal then
			local path: { N } = {}
			local cur: N? = goal
			while cur ~= nil do
				table.insert(path, 1, cur)
				cur = cameFrom[cur]
			end
			return path
		end
		for _, nxt in neighbors(current.node) do
			local tentative = gScore[current.node] + edgeCost(current.node, nxt)
			if gScore[nxt] == nil or tentative < gScore[nxt] then
				cameFrom[nxt] = current.node
				gScore[nxt] = tentative
				table.insert(open, { f = tentative + heuristic(nxt, goal), node = nxt })
			end
		end
	end
	return nil
end
```

### `PathfindingService` Production Rules

1. **Throttle & budget:** Never call `path:ComputeAsync()` every frame; enforce a `0.3–0.6 s` cooldown per NPC and cap total computations per server frame (queue overflow agents).
2. **Handle `Path.Blocked` and `Enum.PathWaypointAction.Jump`:** Connect `path.Blocked` to trigger repathing only when the blocked waypoint index is ahead of the NPC; set `Humanoid.Jump = true` on `Jump` waypoints.
3. **Stuck watchdog:** If `HumanoidRootPart.Position` advances `< 0.5` studs over `1.0 s` while moving, trigger a repath or fallback target.
4. **Server network ownership:** Call `root:SetNetworkOwner(nil)` on server-driven NPCs so client ownership handoffs do not cause sudden freezes or teleporting rubber-bands.

## Production NPC Brains and Luau BT Utility Runtime

### Four-Layer Architecture and Scheduling

Split NPCs cleanly into **Perception** (server) -> **Decision/Brain** (server) -> **Action** (server) -> **Presentation** (client; server sends compact state like `"Slam at t aimed at P"` using `workspace:GetServerTimeNow()`). Split large NPC scripts well before the `200,000`-char limit (`World/Fighters/Brain/Spawner/Attacks/Bosses/Rewards/Moves`).

- **Measured production numbers:** Tick brains at **`5–10 Hz`** with staggered phase (`b.nextThink = os.clock() + math.random() * 0.1`) or round-robin buckets (`_bucket = (_bucket + 1) % Buckets; think(dt * Buckets)`), gated within **`200 studs`** of any player (area wake/sleep hysteresis `160 / 210 studs`). Typical ranges (at `1.6x` char scale): Aggro `36` (`2x` notice `72`), Chase `114`, Leash `200`, Reach `15`; first attack `0.4–0.7 s`, base interval `2.4 s`, base recover `0.6–1.2 s` (boss `0.4 s`, boss warnings `>= 0.5 s`, tracking locks `>= 0.45 s` pre-hit). Use 1 `Highlight` adorned to an enemy folder (= 1 highlight slot total). Never play attack clips `< 1x` speed (except `0.5x` stagger).
- **Local steering without Pathfinding (`~0.007 ms/think`):** Precompute a `32`-stud obstacle trunk grid (radii from 16 rays) + `8`-stud flood-filled walkable mask per zone; push goals outside `r + bodyR + 1`; steer around the first trunk within `70 studs` at `1.35 * R`, remembering side for `1.5 s` (up to `3` nested reroutes).
- **Hard brain rules:** One transition per tick (check `*` global interrupts like death/stagger/leash first); `10–20%` distance hysteresis (enter `< 15`, exit `> 18`) and `0.2–0.5 s` min state duration; **zero `task.wait` or yielding `Async` calls inside ticks** (use `now - enteredAt > dur` and async queues); mandatory `exit`/`halt` cleanup on normal exit, abort, stagger, death, and despawn. Keep a `16`-entry transition trace ring buffer. Parallel Luau `Actor`s cannot mutate external instances without `task.synchronize()`—only parallelize read-only spatial/LOS batches when profiled.

### Luau Behavior Tree, Utility AI and Hybrid Runtime

Production hybrid: **HFSM** for top-level mode + **Utility** for graded attack/target choice + **BT/memory sequence** for committed combos + **shared squad service** for tokens. Use a typed struct-of-fields `AgentContext` (Blackboard) per NPC so nodes never reference each other and trees can be pooled/reused (`Reset()` on respawn).

- **BT core contracts:** Three statuses (`"Success" | "Failure" | "Running"`). `ReactiveSelector` re-evaluates top-down and calls `halt(child)` when preempting a `Running` lower child; `MemorySequence` resumes its running step for committed combos; `Parallel` takes `RequireOne`/`RequireAll` success & failure policies; standard decorators: `Inverter`, `ForceSuccess`, `Repeat`, `Cooldown` (starts on `Success`). Build a `UtilitySelectorNode` leaf to bridge BT structure into a Utility evaluator (halting the previous action on switch).
- **Utility response curves & Dave Mark compensation:** Map each normalized `0..1` fact through `Linear`, `Polynomial(t^p)`, `Quadratic(t^2)`, `InverseQuadratic(1-(1-t)^2)`, `Exponential((exp(k*t)-1)/(exp(k)-1))`, `Sigmoid(1/(1+exp(-k*(t-mid))))`, or `Smoothstep(t*t*(3-2*t))`. Move hard rules into early-out `gate(ctx) -> boolean` predicates and keep `2–3` considerations per action. Prevent multi-factor score collapse with the compensation factor plus hysteresis (`MOMENTUM = 1.15` or additive `+0.05`, top-10% weighted random or softmax `temp = 0.2`):

```lua
--!strict
local function scoreAction(weight: number, values: { number }): number
	local n = #values
	if n == 0 then return weight end
	local prod = 1
	for i = 1, n do
		local v = math.clamp(values[i], 0, 1)
		if v == 0 then return 0 end
		prod *= v
	end
	local modFactor = 1 - (1 / n)
	local makeUp = (1 - prod) * modFactor
	return weight * math.clamp(prod + makeUp * prod, 0, 1)
end
```

## PathfindingService Edge Cases and Stuck Fallbacks

### Roblox Engine Limits and Agent Configuration

Use `PathfindingService:CreatePath(params)` + `pcall(path.ComputeAsync, path, startPos, goalPos)` (do not use deprecated `PathfindingService:FindPathAsync`).

- **Engine hard limits:** Straight-line distance max **`3,000 studs`**; search limit **`20,000` nodes**; Y outside `[-65536, 65536]` ignored. Treat any `path.Status ~= Enum.PathStatus.Success` (including `ClosestNoPath`) as failure.
- **Agent defaults & sizing:** `AgentRadius = 2`, `AgentHeight = 5`, `AgentCanJump = true`, `AgentCanClimb = false` (TrussParts), `WaypointSpacing = 4` (`math.huge` = corners only), `Costs = {}` (`1` default, `math.huge` forbidden, `100–1000` last resort). Size `AgentRadius` to widest collidable part + `0.5–1 stud` margin (`1.6x` avatar: `Radius = 3, Height = 9`), one `Path` per size class. Pin server NPCs with `root:SetNetworkOwner(nil)`.
- **Modifiers, links and dynamic changes:** Place `PathfindingModifier` (`Label`, `PassThrough = true` in doors) inside anchored non-colliding parts; connect gaps/teleports with `PathfindingLink` between two `Attachment`s. Set `CanCollide = false` on decorative clutter so it does not carve navmesh holes. After spawning dynamic walls, delay nearby repaths by `~0.5 s` for navmesh rebuild. Under `StreamingEnabled`, run pathfinding on the server (client navmesh cuts off at stream edges).

### Endpoint Resolution, Stuck Ladder and Budget Queue

1. **Resolve endpoints before calling `ComputeAsync`:** Cast `-50` studs down from `pos + (0, 3, 0)` excluding characters/NPCs. If the target is `Jumping`/`Freefall` (or floor `> 6` studs below), use cached `lastGrounded[model]` (always clean up on leave/respawn). Fallback: `8`-direction ring probes at radii `{ 3, 6 }` projected down. If start projection fails, nudge `2` studs backward along last move direction.
2. **Robust follower:** Skip waypoint `1` (start), use flat XZ arrival radius `1.5–2.5 studs`, trigger `Jump` slightly before jump waypoints while moving forward, pause during `PlatformStand`/`Seated`/`Physics`/ragdoll, and re-issue `Humanoid:MoveTo` before its **`8 s` timeout**. Treat `Path.Blocked` as a hint only (ignore if `blockedIndex < currentIndex`; it often misses small/moving obstacles).
3. **Progress-based stuck detector:** Velocity checks fail when NPCs slide against walls or orbit waypoints. Require `>= 1.5 studs` net progress closer to the current waypoint per `1.2 s` window (reset on waypoint advance).
4. **6-step stuck escalation ladder:** (1) Jump -> (2) Skip waypoint -> (3) Recompute from `2`-stud nudged start -> (4) Direct move if clear LOS -> (5) Leash home -> (6) Unseen teleport (only when no player is looking or near).
5. **Load control & smoothing:** Recompute moving targets only when moved `> math.max(3, 0.2 * remainingDist)` or every `0.5–1 s`. Move directly within `~15 studs` when a chest-height `Spherecast` at agent radius is clear. Run a budgeted queue (`BUDGET_PER_SECOND = 20`, 1 pending slot per agent overwriting stale requests, single worker copying `GetWaypoints()` to avoid concurrent `Path` reuse). Smooth paths with lazy string-pulling (shapecast to waypoint `i + 2`; never skip `Jump`/`Custom` waypoints).

## Difficulty Tuning Archetypes and Tactical Cover

### Perception Lag, Converging Aim Error and Fair Misses

Instant aim at live player positions breaks strafing and feels like an aimbot. Build a three-stage perception pipeline: (1) **Detection delay** (`0.3–1.5 s` scaled by distance/light/crouch); (2) **Reaction delay** (**never `< 0.15 s`**); (3) **Tracking lag** reading a ring-buffered target position history `History:at(now - lag)` with `Vector3:Lerp` so strafing makes shots miss naturally.

Sample converging aim error uniformly across an angular disk (`r = rad(errorDeg) * sqrt(u)`, `theta = 2*pi*v`) and decay exponentially toward a floor (`floor + (cur - floor) * math.exp(-dt * 0.693 / halfLife)`). Spike error upward whenever the NPC is hit, moves, or the target dashes/lands. Move an entire difficulty row together in config:

| Knob | Easy | Normal | Hard |
| --- | --- | --- | --- |
| Reaction / Tracking lag | `0.7 s` / `0.35 s` | `0.4 s` / `0.20 s` | `0.25 s` / `0.12 s` |
| Init / Floor error / Half-life | `10°` / `4°` / `1.5 s` | `7°` / `2.5°` / `1.0 s` | `4°` / `1.2°` / `0.6 s` |
| Guaranteed visible first misses | `2` | `1` | `0` |
| Max hits/s per player (all NPCs) | `1` | `2` | `3` |
| Melee telegraph multiplier | `1.4x` | `1.0x` | `0.8x` |

Offset guaranteed first misses toward the camera side so the player sees the warning shot, and add subtle low-HP mercy (`< 25–30%` HP).

### Five Enemy Archetypes

Scale stats relative to zone Fodder (`hp = 1, dmg = 1`):
- **Fodder** (`cost 1, hp 1, dmg 1, speed 16, range 0–5, token 1`): Dies in `1–3` hits, lightweight brain.
- **Tank** (`cost 8, hp 10 [8–15x], dmg 2.5, speed 10, range 0–7, token 2`): Requires mechanic (frontal shield, poise break, weak point), not pure HP sponge.
- **Ranged** (`cost 3, hp 0.8, dmg 1.2, speed 14, range 30–60, token 0.5`): Kites/uses cover, dodgeable shots + glint tell, max `2` shooters/target.
- **Support** (`cost 6, hp 2, dmg 0.5, speed 12, range 25–45, token 0`): Visible link beam/aura + distinct silhouette, non-stacking buffs, max `1`/group early.
- **Exploder** (`cost 2, hp 0.6, dmg 4, speed 20, range 0–6, token 2`): Max `1–2` near target, loud fuse+glow+slowdown tell, early kill detonates on allies.

Combine `2–3` archetypes per encounter (Tank+Ranged; Exploder+Fodder, never Exploder+Tank), reserve `15–25%` director budget for anti-camp counters, keep silhouettes distinct at `60 studs`, and keep melee telegraphs `>= 0.4–0.6 s`.

### Ranged Cover Points and Lightweight Influence Map

Author cover as invisible anchored parts (`CollectionService` tag `"Cover"`, `CanCollide/CanQuery/CanTouch = false`, `LookVector` toward firing side, attributes `Height = "Low"|"High"`, `PeekSides = "L"|"R"|"LR"|"Over"`, `Capacity = 1`), indexed into a `32`-stud grid at startup.

Every `1–2 s`, score `6–10` candidate points against perceived threats only (`CROUCH = 2.5`, `STAND = 5`, peek offset `2.5 studs`): require a blocked ray from threat head to `base + (0, 2.5, 0)` AND a clear ray from at least one peek offset (`±RightVector * 2.5` or `+(0, 2.5, 0)`) to threat torso; score `2 * bestPeek + rangeScore - travel / 60 - dangerPenalty` with facing `dot > 0.3`. Pair with an `8–16`-stud influence grid updated at `2–4 Hz` (stamp danger at player pos, aim rays, and recent NPC hits/deaths; decay per second). Run Hide (`1–3 s`, reload here, extend on suppression) -> Peek (alternate L/R) -> Burst -> Return, relocating when flanked, pushed, hazed, or stale.

## Squad Tokens Spawn Director and Wildlife Boids

### Weighted Attack Tokens, Roles and Flanking

Coordinate squads with a per-target token budget (`2–3` base; reduce on low HP/downed/CC; global encounter cap `4–6` attackers):
- **Costs:** Light melee `1`, Heavy/Grab `2` (grabs exclusive: `1`/target), Ranged `0.5` (separate cap `2`/target), Special/AoE `2–3`.
- **Priority & stealing:** Score `proximity + visibility + roleBonus + waitTime` (prevents `> 4 s` starvation). Steal only from lowest-priority **uncommitted** holders (`not h.committed`), setting `TokenRevoked = true`. Call `Squad.commit()` on telegraph start—**never steal after telegraph**. Release tokens on end, interrupt, death, `Destroying`, `PlayerRemoving`, plus a periodic sweep.
- **Roles (`1–2 s` assign, `25%` hysteresis):** Pinner (`1–2` front), Flanker (`1` side/rear, requires audible bark for off-camera attacks; global bark cooldown `2–3 s` over `UnreliableRemoteEvent`), Suppressor (`1–2` ranged), Waiter (circle/taunt visibly; ring slots at `0.9 * reach`, separation `r1 + r2 + 4`).

### Credit-Based Spawn Director

- **Credits & pacing:** Costs: Fodder `1`, Ranged `3`, Tank `8`, Elite `20`, Mini-boss `60`. Earn `baseRate * playerScale * phaseMult * intensityMult`, capped at `2–3x` costliest enemy (`60`) so saving creates intentional peaks. Spend ONLY when `alive < maxAlive` and `trySpawn(def)` returns `true` (never burn credits on failed spawn; decrement `alive` on death and despawn).
- **Sub-linear scaling & rhythm:** Scale earn rate by `1 + k * (n - 1)` (`k = 0.5–0.7`) using active alive encounter participants smoothed over `10–20 s`; keep `maxAlive` flat for performance and scale composition/elite HP instead. Cycle Build -> Peak -> Relax (`15–40 s` sharp earn-rate drop for looting/healing).
- **Spawn validation (`2–5 Hz`):** Sample random `"SpawnPoint"` subset within `40–120 studs`, outside player view (`dot(look, dir) <= 0.5` or blocked head ray), navmesh-reachable, off per-point cooldown, outside safe zones. Drip spawns, pool models, and cull stuck/distant enemies with partial credit refund.

### Wildlife Authority Tiers and Client Boids

- **3 tiers:** *Ambient* (birds, fish, butterflies: client-only around camera, capped `~20` birds / `10` butterflies, scaled down on low graphics, zero replication); *Huntable* (deer, rabbits: server HP/loot/simple brain, local anims, region respawn); *Dangerous* (wolves, bears: server combat + territory leash + pack alpha). Use `AnimationController` + `Animator` instead of `Humanoid` for small animals.
- **Client boids (`10–20 Hz`):** Anchored `CanCollide/CanQuery/CanTouch = false` parts; separation (`< 3`), alignment/cohesion (`< 12`), threat avoid (`< 25`), home pull, clamped speed (`20`), applied in one `workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)` call (O(n^2) fine for `10–30` boids; spatial grid above). Herds use leader random-walk + contagious fear (`0.1–0.4 s` ripple).

## Visual AI Debugging Gizmos and Snapshots

### Zero-Cost Server Telemetry and Client Adornments

Never spawn server neon parts for AI debug visuals—they replicate to everyone and pollute raycasts.

1. **Zero production cost:** Gate all serialization behind `if not AIDebug.isWatched(id) then return end`. Enable in `RunService:IsStudio()` and admin-only in live servers; default to nearest + selected NPC only.
2. **Throttled unreliable transport:** Send state, target, active score, and waypoints (capped `~16` to stay under the `1,000`-byte `UnreliableRemoteEvent` ceiling) at `4–5 Hz`.
3. **Pooled client gizmos:** Pool `LineHandleAdornment`, `SphereHandleAdornment`, `ConeHandleAdornment`, `BoxHandleAdornment`, and `BillboardGui` (`AlwaysOnTop = true`) under a client folder with `Adornee = workspace.Terrain` for world-space CFrame rendering. Hide unused pool items each frame and auto-clear after `1 s` silence.
4. **Fixed state colour key:** Idle grey, Patrol blue, Alert yellow, Chase orange, Attack red, Flee purple, Return-home white.

### Text Snapshots for Studio MCP Debugging

Expose a one-line fixed-key server snapshot queryable via `execute_luau` that includes the **runner-up score ("why not")**, plus server `Freeze`/`Step` flags and a `10 s` client replay ring buffer:

```text
[AI] Brute#14 state=Chase target=Player1 dist=22.4 tokens=1/3 wp=3/7 lastDecision=Chase(0.82)>Circle(0.40)
```
