---
title: Gameplay Rounds and Genres reference
---

<!-- tldr:start -->
End-to-end Roblox round and genre system reference: SpawnLocation, Teams, round state machines, map voting/rotation, minigame contracts, multi-arena Elo/spectating with RoundId guards, no-physics tycoon droppers, obby checkpoints/skips, data-driven tower defense waves and 8-step placement, swept segment-plane racing gates, horror monster chase/hiding AI, roleplay jobs/anti-AFK paychecks, and police wanted levels.
<!-- tldr:end -->

## Spawning Teams Round Loops and Map Voting

### Universal Rules for Round and Genre Systems

1. Keep client payloads minimal; the server decides outcomes.
2. Validate cheap-first: types -> NaN/size -> state -> ownership -> cost -> geometry.
3. Mutate `profile.Data` immediately (never copy back in `PlayerRemoving`, which races `PlayerData`; use a synchronous `BeforeRelease` hook for leave-time writes).
4. Guard every `task.delay` with a monotonic `RoundId` so stale timers cannot affect the next round.
5. Drive client visuals from replicated attributes and `workspace:GetServerTimeNow()`.
6. On suspicious movement, reset cleanly and log—never auto-ban on one spike.

### Spawning, Teams and Zone Gates

- **`SpawnLocation`:** `Duration` (default `10 s`) creates a `ForceField` respected only by `Humanoid:TakeDamage` or ForceField-aware damage code; end spawn protection early when the player attacks. For contextual spawns (checkpoints, PvP alcoves `>= 24 studs` from others, tutorial pads `>= 140 studs` from enemies), reposition inside `CharacterAdded` after `WaitForChild("HumanoidRootPart")` + `task.defer` -> `character:PivotTo(cf + Vector3.new(0, 4, 0))`.
- **`Teams`:** Every `Team` under `Teams` must have a unique `TeamColor`. `AutoAssignable` balances join only—rebalance manually at round end when team difference `>= 2`. Roblox has **no built-in friendly-fire block**; enforce in damage core (`attacker ~= victim and (attacker.Neutral or victim.Neutral or attacker.Team ~= victim.Team)`).
- **Zone gates and enemy wake hysteresis:** Never trust collision walls alone; run a `0.5 s` server check against `ZonesUnlocked`, set `ServerTeleported` (so anti-cheat skips the jump), and `PivotTo` back. Use wake/sleep hysteresis (`WAKE = 160`, `SLEEP = 210 studs`) on zone spawners.

### Round State Machine, Map Voting and Minigame Loop

- **State replication:** Publish `RoundState`, `RoundEndsAt = workspace:GetServerTimeNow() + duration`, and `RoundMessage` as attributes on `ReplicatedStorage` (zero per-second remotes). Poll `waitUntil(endTime, abortFn)` at `0.25 s`, timeout every waiting state, define late-join policy (lobby/spectate), and keep intermissions `< 30 s` for mobile app-switchers.
- **Map ballot (offer 3, not 20):** Filter by `minPlayers <= count <= maxPlayers` and exclude the last `2–3` played maps (relax recency before player count). Weight by staleness `math.min(roundIndex - (lastPlayed[id] or -10), 10) + boost`, draw without replacement (`Random.new()`). Store `votes[player] = mapId` (clear on `PlayerRemoving`), publish tallies at `2–4 Hz` (not per vote), and break ties/zero-votes by staleness-weighted random.
- **Loading, unloading and streaming:** Store maps in `ServerStorage.Maps` (never `ReplicatedStorage`—bloats mobile RAM). Anchor static parts before parenting during a `3–5 s` intermission. Keep map scripts in server modules and disconnect all connections BEFORE `map:Destroy()`. Under `StreamingEnabled`, call `player:RequestStreamAroundAsync(spawnCf.Position, 5)` in parallel `task.spawn` before `PivotTo` (both into the map and back to lobby before destroying the map). Verify flat memory over 20 rounds.
- **Minigame contract:** `{ Name, Description, Start(ctx), Stop(), Winners(ctx) }` wrapped in `pcall` with cleanup fallback. Track `alive` server-side across `Died`, `CharacterRemoving`, and `PlayerRemoving` (disconnect all at round end). Never use `Touched` for moving anchored CFrame hazards (misses standing players)—poll `root.Position.Y < lavaTop` and `y > ceilingY` (fly-hack check) at `0.2 s`. Count wins only when `startedWith >= 2` (and optionally non-private servers). Spawn `player:LoadCharacterAsync()` per survivor inside `task.spawn`.

## Arena Teams Elo and Spectating

### Per-Arena Runners and `RoundId` Safety

Run one state machine (`Idle | Countdown | Playing | Results`) per arena model in `Workspace.Arenas` (`TeamSize` attribute). Track `memberOf[player]` so each player belongs to at most one arena. Publish player state via `Arena`, `ArenaRole` (`"" | "Queued" | "Alive" | "Spectating"`), and `ArenaTeam` (`1 | 2`) attributes rather than server-global `Teams`.

Capture `local roundId = arena.RoundId` before every `task.delay` (countdown `8 s`, round limit `120 s`, results `5 s`) and abort if `arena.RoundId ~= roundId`. Store every `Died` and round connection in `arena.Connections` and disconnect all in `cleanup`.

### Team Balancing, Elo and Anti-Farm

Sort the queue by rating and snake-draft teams (`1, 2, 2, 1`). Compute team Elo from average team ratings (`StartRating = 1000`, `K = 24`):

```lua
--!strict
local expectedA = 1 / (1 + 10 ^ ((avgB - avgA) / 400))
local deltaA = math.round(24 * (scoreA - expectedA)) -- scoreA: 1 win, 0 loss
```

- Hide public rank until `>= 10` played rounds.
- Award zero Elo/rewards on draws or uncontested rounds (empty starting team or duration `< 20 s`) to block alt farming.
- Refuse `ArenaLeave` remote while `Alive`; leaving mid-round counts as eliminated and records an abandon penalty via `BeforeRelease` or persisted flag to prevent rating-dodge quits.

### Late Join, AFK Sweep and Streaming Spectating

- Allow join-in-progress only in the first `20 s` into a short-handed team; otherwise assign `Spectating` and auto-requeue after `Results`.
- Run a `5 s` server AFK sweep removing `Queued`/`Spectating` (never `Alive`) players who moved `<= 2 studs` over `90 s`.
- Client spectator sets `CurrentCamera.CameraSubject` to a sorted `aliveInMyArena()` humanoid, cycling via `Q`/`E`/`ButtonL1`/`ButtonR1` and re-evaluating whenever any player's `ArenaRole` changes. Under `StreamingEnabled`, set server `player.ReplicationFocus` to the spectated target's `HumanoidRootPart` while spectating and reset to `nil` afterward.

## Tycoon Plots Droppers and Obby Checkpoints

### Tycoon Plots and No-Physics Droppers

Avoid physical dropper parts (`8` plots x `15` droppers x `8 s` = `~960` physics parts). Simulate income purely on the server once per second with clamped `dt = math.min(now - last, 5)` (prevents server stalls from minting windfalls), mutating `profile.Data.Tycoon.Pending += plot.Income * dt` and `LastSeen = os.time()` directly (no `PlayerRemoving` copy-back race).

- **Client-only visual drops:** Clients pool anchored parts (`CanCollide/CanQuery/CanTouch/CastShadow = false`), capped at `40/plot` (`15` on low-end mobile), spawned only for plots within `160 studs` of camera and animated along dropper `DropPoint` + `Path` attachments in `PreRender`.
- **Template authoring & ownership:** Author all purchasable models on one template plot at `CFrame.identity` in `ServerStorage.TycoonModels`; place on any rotated plot via `clone:PivotTo(plot.Origin.CFrame * template:GetPivot())`. Assign a plot ONLY inside `PlayerData.OnLoaded` (never `PlayerAdded`, or failed loads leak plots). Keep `MaxPlayers <= plotCount + 2` (extras receive `TycoonStatus = "NoPlot"`). Disconnect every plot connection (including `CharacterAdded`) in `releasePlot`.
- **Offline earnings & purchases:** Grant `math.floor(baseIncome * mult(rebirths) * math.clamp(now - LastSeen, 0, 7200) * 0.5)` into `Pending` on load. Validate purchases via server pad `Touched` (`plotOf[player] == plot`, alive, `0.4 s` cooldown) or `TycoonBuy(id)` (`#id <= 40`, rate limit `6, 3`). Keep inflating `Tycoon.Cash` separate from meta `Coins`. Assert unique IDs and valid `Requires` at startup; use `ChainVersion` + `Renamed` map + refunds for post-launch catalog edits (append or branch; never insert mid-chain).

### Obby Checkpoints and Stage Saves

- **Data split:** Save `Current` (active respawn pad), `Furthest` (never decreases; gates stage travel), `SkipCredits` (persists across crash between purchase and use), `BestRunSeconds`, `Completions`, `MapVersion`. Keep active run timer and `Clean` flag in memory only (prevents pause-by-leaving).
- **Server checkpoint validation:** Tag pads `Checkpoint` (`Stage`, `MinSeconds`). On `Touched`: require alive (`Health > 0`), strictly sequential (`stage == Current + 1`), server spatial presence (`pad.CFrame:PointToObjectSpace(root.Position)` inside `pad.Size / 2 + 6` defeats forged `Touched`), and timing plausibility (`elapsed < MinSeconds` sets `Clean = false`, refuses and logs, never kicks).
- **Skips, travel and save pacing:** `ObbyTravel` validates integer `1..Furthest`, ends timed run, sets `Clean = (target == 1)`. `ObbySkip` requires `SkipCredits >= 1`, `Current == Furthest`, `Current < StageCount - 1`, sets `Clean = false`. `GrantSkipCredit` returns `false` if profile unloaded so `ProcessReceipt` returns `NotProcessedYet`. Pace saves every `5` new stages with `30 s` minimum gap (force save on skip/finish).
- **Streaming & kill bricks:** Put checkpoints in `Persistent` models and call `player:RequestStreamAroundAsync(target.Position, 3)` before `PivotTo`. Bind `Kill`-tagged bricks client-side via `CollectionService:GetInstanceAddedSignal`/`RemovedSignal` (one-time scans miss streamed parts). Use `MapVersion` + `StageRemap` dict when renumbering stages post-launch.

## Tower Defense Waves and Racing Laps

### Data-Driven Tower Defense Waves and Placement

Simulate enemies on the server purely as lightweight numeric tables `{ Id, Type, Health, Distance, Speed, SlowFactor, SlowUntil }` with zero server `Model`/`Humanoid` instances. On `Heartbeat`: (1) iterate backwards (`for i = #enemies, 1, -1`) using O(1) swap-remove on leak; (2) acquire targets at `10 Hz` (`First` = highest `Distance` within `Range^2`); (3) flush ONE reliable `TDEvents` batch (`S` spawn, `D` die, `L` leak) per tick. Send slow/speed corrections (`< 1000 B` + server timestamp) and muzzle VFX via `UnreliableRemoteEvent`. Clients pool `ReplicatedStorage.EnemyModels`, extrapolate `D + (GetServerTimeNow() - T) * V` in `PreRender`, and despawn ONLY on server `"L"`/`"D"`.

**8-step server placement validation (cheap-first):**
1. Types (`string`, `Vector3`, `number`).
2. NaN check (`x ~= x` on X, Y, Z, yaw).
3. Match state (`Wave` or `Between`).
4. Tower exists and is in saved `profile.Data.TD.Loadout`.
5. Cash and `MaxTowersPerPlayer (20)`.
6. Inside `Map.Bounds` (`PointToObjectSpace`).
7. Clear of path (`distanceToPath >= PathClearance + Footprint`) and towers (flat XZ `>= r1 + r2`).
8. **Server ground raycast** (`pos + (0,6,0)`, `(0,-12,0)` excluding `Towers`) hitting a `Placeable`-tagged part—replace client Y with `hit.Position.Y`.

Pay shared kill cash (no kill stealing), guard match payouts with a `rewarded[player]` set plus `PlayerData.BeforeRelease` for leave-time partial rewards, and store `Loadout` as a dictionary (or exclude from `reconcile`) so empty slots do not refill from defaults.

### Racing Laps and Swept Segment-Plane Gates

`Touched` volumes tunnel at `150–200 studs/s`, lack crossing direction, and have coarse timing. At `30 Hz`, test each racer's `(PrevPosition -> pos)` segment against gate object space (forward is `-Z`):

```lua
--!strict
local function segmentCrossesGate(gate: Gate, fromPos: Vector3, toPos: Vector3): number?
	local a = gate.CFrame:PointToObjectSpace(fromPos)
	local b = gate.CFrame:PointToObjectSpace(toPos)
	if not (a.Z > 0 and b.Z <= 0) then return nil end
	local t = a.Z / (a.Z - b.Z)
	local hit = a:Lerp(b, t)
	if math.abs(hit.X) > gate.Half.X or math.abs(hit.Y) > gate.Half.Y then return nil end
	return t -- crossedAt = prevTime + t * dt
end
```

Allow up to `2` gates per tick for tight chicanes; assert `>= 3` gates and `gate.LookVector:Dot(toNext) > 0` at startup. Register non-self-colliding `Cars` group via `workspace:RegisterCollisionGroup`/`CollisionGroupSetCollidable` (replaces deprecated `PhysicsService` methods). Anchor chassis during the `4 s` countdown, then unanchor and `SetNetworkOwner(player)` (reclaim `nil` on seat exit). Flag `moved > MaxSpeed * 1.25 * dt + 8` by setting `LapClean = false` and resetting to the prior gate (zero velocities + update `PrevPosition`/`PrevTime`); save `BestLaps[trackId]` only if `LapClean`. Rank at `4 Hz` via `Lap * 100000 + passed * 1000 - math.min(distToNext, 999)`, detect wrong-way (`vel > 10` and `dot < -0.5` for `> 2 s`), and start a `30 s` DNF timer on first finisher.

## Horror Chase AI Roleplay Jobs and Wanted Levels

### Horror Monster Chase AI and Hiding

- **5-state machine:** `Patrol (8) -> Investigate (11) -> Chase (15) -> Search (9, 8 s) -> Return (8)`. Keep Chase (`15`) between player Walk (`12`) and Sprint (`18`) so survival hinges on stamina and routing. Pin `root:SetNetworkOwner(nil)`.
- **Server senses (`5 Hz`):** Sight `70 studs`, `120 deg` cone (`dot >= cos(60 deg)`), `8`-stud 360-degree close sense, `Workspace:Raycast` excluding monster, target, and `CanQuery = false` glass/triggers; multiply current target distance by `0.6` for stickiness. Infer hearing purely from server horizontal velocity `>= 15 studs/s` within `45 studs` (zero client noise remotes).
- **Navigation & fair catch:** `PathfindingService:CreatePath({ AgentRadius = 2.5, AgentHeight = 6, AgentCanJump = false, Costs = { Door = 2 } })`; toggle locked door `PathfindingModifier` label to `math.huge` + repath. Direct `MoveTo` inside `20 studs` with LOS; otherwise cap `ComputeAsync` at `2 Hz`. Stuck `> 1.5 s` -> repath; `> 4 s` unseen outside Chase -> blink to nearest patrol point. Grant `SpawnGrace = 20 s`, `CatchRange = 4.5`, `CatchCooldown = 6 s`: fire `MonsterCatch` jumpscare `0.6 s` BEFORE setting `Health = 0`, then switch to `Return` (prevents group chain-kills).
- **Hiding (`HideSpot` tag):** Refuse hiding if seen within `2 s` during Chase; anchor inside and set `Occupied`. Always clear `Occupied` via `spotOf[player]` on `PlayerRemoving` (attribute signals do not fire on leave) and reset `Hiding = false` on `CharacterAdded`. Drive client heartbeat audio and reduced-motion-safe vignette in `PreRender`.

### Roleplay Town Jobs, Paychecks and Housing

- **Jobs & anti-AFK paychecks:** Define server `JOBS` caps (e.g. Police `6`, Medic `4`, Cashier `4`, Citizen `inf`), validate team cap, strip old job tools from Backpack and Character, grant new uniform/tools. Every `180 s`, pay ONLY if `now - activeSince[player] <= 180` where `markActive` is called exclusively by server-verified job actions (cuffing, patrol distance, healing injured players, register sales); notify `$0` paychecks explicitly.
- **Server-enforced house locks:** Track `HouseId`, `Owner`, `Locked`, and `guests[house][userId]`. Poll interior trigger volumes with `GetPartsInPart` every `0.5 s` on the server to eject noclippers, clear ownership/guests on `PlayerRemoving`, cap jail times, and filter all custom sign text via `TextService`.

### Police Chases and Wanted Levels

- **Server heat (`0–5`):** Store `Heat`, `LastSeenAt` (`GetServerTimeNow()`), `LastSeenPos`, `JailUntil`, and a short reason log. Increment heat only from server-detected crimes (never client remotes).
- **LOS decay (`4 Hz`):** Decay (`0.25/s`) ONLY after `8 s` unseen within `180 studs`. Check the `3–5` nearest officers per suspect, excluding both characters and the suspect's vehicle model (target vehicle root when seated so rays do not hit car panels).
- **Server arrest & anti-collusion:** Officer on Police team holding cuffs, `Heat >= 1`, root distance `<= 8 studs` verified at start AND after `0.75–1.5 s` hold, suspect speed `<= 6` or downed/disabled vehicle. Set `Humanoid.Sit = false`, teleport to jail (`JailUntil = 30 + 20 * stars`), zero heat. Persist heat `~10 min` on leave to block rage-quit escapes. Scale bounties by heat-minutes with pair diminishing returns (`100% -> 25% -> 0%` per `15 min`), zero payout if heat came only from attacking that officer, and cap Police to `~1:3–4` criminals.

## Tower Defense Balancing Targeting and Pacing

Pair the server-simulated enemy architecture in `Tower Defense Waves and Racing Laps` with tuned pathing, targeting, DPS math, and wave economy so matches stay tense from wave 1 to the boss.

### Path Representations and Maze Anti-Block Rules

Choose the simplest path model that fits the map:

- **Fixed waypoint lanes:** An ordered array of `Vector3` points authored per map. Lowest CPU cost and cleanest balance math; enemies advance along distance `d` and leak when `d >= totalLength`.
- **Grid + A* (maze TD):** Enemies path across walkable tiles so tower placement reshapes routes. **Critical invariant:** before committing any tower placement on the server, run a trial path check from every spawn tile to the goal with that tile blocked. Reject any placement that severs the path or traps an already-spawned enemy, then recompute affected paths once per accepted placement.
- **Flow field:** Precompute one unit direction vector per grid cell pointing toward the goal via reverse BFS/Dijkstra from the exit. One field serves hundreds of simultaneous enemies in O(1) lookup per step; recompute only when maze geometry changes.

### Per-Tower Targeting Priorities

Expose a selectable targeting mode per tower (`First`, `Last`, `Closest`, `Strongest`, `Weakest`); targeting changes optimal placement and role synergy more than raw damage tweaks. Evaluate targets on the server at `10 Hz` using squared XZ distance:

```lua
--!strict
export type TargetMode = "First" | "Last" | "Closest" | "Strongest" | "Weakest"
export type EnemyState = { id: number, pos: Vector3, progress: number, hp: number, flying: boolean }

local function acquireTarget(
	towerPos: Vector3,
	range: number,
	canHitAir: boolean,
	mode: TargetMode,
	enemies: { EnemyState }
): EnemyState?
	local rangeSq = range * range
	local best: EnemyState? = nil
	local bestScore = -math.huge

	for _, e in enemies do
		if e.flying and not canHitAir then continue end
		local dx = e.pos.X - towerPos.X
		local dz = e.pos.Z - towerPos.Z
		local distSq = dx * dx + dz * dz
		if distSq > rangeSq then continue end

		local score = if mode == "First" then e.progress
			elseif mode == "Last" then -e.progress
			elseif mode == "Closest" then -distSq
			elseif mode == "Strongest" then e.hp
			else -e.hp -- Weakest

		if score > bestScore then
			bestScore = score
			best = e
		end
	end
	return best
end
```

- **First:** default; prevents leaks.
- **Last:** applies slows/debuffs to newly entered enemies or feeds choke-point splash towers.
- **Closest:** maximizes projectile reliability for short-range or fast-moving threats.
- **Strongest / Weakest:** lets snipers burn down armored bosses while rapid-fire towers secure low-HP leaks.

### Lane-Hold DPS Math and Enemy Scaling

Sanity-check every wave offline (via `execute_luau` or Lune unit tests) before playtesting:

```lua
--!strict
local function towerDamagePerPass(damage: number, fireRate: number, armorReduction: number, pathLenInRange: number, enemySpeed: number): number
	local effectiveDps = damage * fireRate * (1 - math.clamp(armorReduction, 0, 0.95))
	local timeInRange = pathLenInRange / math.max(enemySpeed, 0.01)
	return effectiveDps * timeInRange
end

local function waveEnemyHp(baseHp: number, wave: number, growth: number?): number
	return math.floor(baseHp * ((growth or 1.15) ^ wave))
end
```

- A defense holds a wave only when the sum of `towerDamagePerPass` across covering towers meets or exceeds each enemy's HP **while accounting for overlap** (single-target towers divide DPS across concurrent enemies in range; splash/pierce towers multiply it).
- **Geometric HP vs. linear-ish income:** Scale enemy HP geometrically at roughly **`1.1x–1.2x` per wave** against a slower income curve so players must upgrade rather than spam tier-1 towers. If HP lags behind income, mid-game trivializes; if HP outruns income, players hit an unwinnable wall.
- **Counter-based enemy roster:** Mix archetypes so no single tower solves every wave—**Fast/low-HP** (rewards slows and high projectile speed), **Armored** (counters low-damage rapid fire via flat or percent mitigation), **Flying** (forces anti-air investment), **Swarm** (demands splash/chain damage), and **Boss** (single-target DPS check).

### Economy, Leaks, and Wave Pacing

- **Income vs. spend:** `waveIncome = killBounties + waveClearBonus (+ cappedInterest)`. Players should *almost* afford the next key upgrade each wave—never swimming in excess cash.
- **Double leak penalty:** Every leaked enemy must remove lives (1 for grunts, more for bosses; 0 lives = defeat) **and forfeit its kill bounty** so letting enemies leak is never economically optimal.
- **Tall vs. wide upgrades:** Apply diminishing DPS-per-gold returns on late upgrades so building a few tall towers competes with covering bends with wide cheap towers. Offer a partial **sell refund (~`70%`)** so repositioning is viable without free hot-swapping mid-wave.
- **Pacing and telegraphing:** Alternate **spike -> breather -> spike** instead of a flat monotonic ramp. Replicate the next wave's composition (`WavePreview` attribute) at least one wave ahead so armored, flying, or boss waves feel fair rather than random. Offer an **early-wave start button** with a small cash bonus to reward confident players and keep replay pacing snappy.
