---
title: Roblox Networking reference
---

<!-- tldr:start -->
Production Roblox client/server networking reference: choosing between RemoteEvent, UnreliableRemoteEvent (1000-byte cap), and RemoteFunction (~500 calls/sec per-client throttle), 8-step cheapest-first validation order, token-bucket rate limiter and melee validation in Luau, Instance Streaming safety, cosmetic prediction, and an 11-case multi-client test matrix.
<!-- tldr:end -->

## Transport Selection and Authority

Every cross-boundary message must have an explicit contract recording its remote path, direction, payload schema, max frequency/size, authoritative owner, recipient scope, and disappearance behavior (if the player, character, or target instance vanishes).

| Primitive | Best For | Avoid For |
|---|---|---|
| `RemoteEvent` | Ordered, reliable one-way intents, purchases, combat requests, state transitions | High-frequency continuous streams where newer samples supersede older ones |
| `UnreliableRemoteEvent` | Ephemeral cosmetic/continuous updates (aim look, particle cues, vehicle telemetry) tolerant of drop/reorder | Purchases, damage grants, inventory mutations, multi-packet state transitions |
| `RemoteFunction` | Bounded client-to-server queries that genuinely require a direct return value | Server-to-client calls (never `InvokeClient`), fire-and-forget commands, slow/blocking work |

### Hard Platform Constraints

- **Unreliable payload ceiling:** Payloads exceeding **1000 bytes** on `UnreliableRemoteEvent` are dropped (Studio Output logs the overage). Keep each sample small and self-contained.
- **Per-client call throttle:** Both `RemoteEvent` and `UnreliableRemoteEvent` share an approximate **500 calls/second per client** cap across all remotes of that class. Per-frame reliable messaging hits legitimate players before exploiters; batch, lower tick rates, or rely on native instance/attribute replication.
- **No security through obscurity:** Renaming remotes, shuffling names, or keeping secrets on the client provides zero security—exploiters inspect memory and network hooks directly.
- **Network ownership is not authority:** Letting a client own a character or loose assembly improves feel, but that client can spoof positions and `.Touched` events. Always verify consequences server-side.

## Validation Pipeline and Rate Limiting

Reject invalid packets in cheapest-first order before executing raycasts, cloning, DataStore writes, or broadcasts:

1. **Rate-limit budget** (per-player token bucket or cooldown).
2. **Argument count and `type` / `typeof`** checks.
3. **Numeric finiteness and bounds** (`val == val` catches `NaN`; check `math.abs(val) < math.huge` and clamp/reject out-of-range numbers).
4. **String length / allowlist** and **table depth / key count / exact expected keys** (reject nested exploit tables).
5. **Instance verification:** check `typeof(inst) == "Instance"`, `:IsA(...)`, `:IsDescendantOf(allowedFolder)`, required tags/attributes, and ownership.
6. **Authoritative player state:** alive character, cooldowns, currency, team/permissions, phase eligibility.
7. **Server-side geometry:** distance, overlap, or line-of-sight using server-observed positions.
8. **Mutate authoritative state** and replicate narrowly.

### Token-Bucket Limiter and Hardened Server Handler

```lua
--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

type Bucket = { tokens: number, lastTime: number }

local BUCKET_CAP = 6
local REFILL_RATE = 3 -- tokens per second
local MAX_MELEE_STUDS = 12
local ATTACK_COOLDOWN = 0.25

local buckets: { [Player]: Bucket } = {}
local lastAttack: { [Player]: number } = {}

local function takeTokens(player: Player, cost: number): boolean
	local now = os.clock()
	local b = buckets[player]
	if not b then
		b = { tokens = BUCKET_CAP, lastTime = now }
		buckets[player] = b
	else
		b.tokens = math.min(BUCKET_CAP, b.tokens + (now - b.lastTime) * REFILL_RATE)
		b.lastTime = now
	end
	if b.tokens < cost then
		return false
	end
	b.tokens -= cost
	return true
end

local attackRemote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("MeleeRequest") :: RemoteEvent

attackRemote.OnServerEvent:Connect(function(player: Player, targetInst: unknown)
	if not takeTokens(player, 1) then return end

	local now = Workspace:GetServerTimeNow()
	if now - (lastAttack[player] or -math.huge) < ATTACK_COOLDOWN then return end

	if typeof(targetInst) ~= "Instance" or not targetInst:IsA("Model") then return end
	if not targetInst:IsDescendantOf(Workspace.CombatTargets) then return end

	local char = player.Character
	local myRoot = char and char:FindFirstChild("HumanoidRootPart")
	local myHum = char and char:FindFirstChildOfClass("Humanoid")
	local tgtRoot = targetInst:FindFirstChild("HumanoidRootPart")
	local tgtHum = targetInst:FindFirstChildOfClass("Humanoid")
	if not (myRoot and myRoot:IsA("BasePart") and myHum and tgtRoot and tgtRoot:IsA("BasePart") and tgtHum) then
		return
	end
	if myHum.Health <= 0 or tgtHum.Health <= 0 then return end
	if (myRoot.Position - tgtRoot.Position).Magnitude > MAX_MELEE_STUDS then return end

	lastAttack[player] = now
	-- Apply server-derived damage only (never accept client damage values)
	tgtHum:TakeDamage(20)
end)

Players.PlayerRemoving:Connect(function(player: Player)
	buckets[player] = nil
	lastAttack[player] = nil
end)
```

Log aggregate abuse counters rather than `warn()` per dropped packet so spam cannot flood server logs.

## Streaming Prediction and Testing Matrix

### Targeted Replication and Streaming

- **Private facts:** Send inventory deltas, quest updates, and personal prediction acks via `FireClient(player, ...)`.
- **Proximity filtering:** For local world VFX, select nearby recipients on the server and call `FireClient` for each rather than broadcasting to every player and filtering on clients.
- **Instance Streaming:** Under `StreamingEnabled`, a valid server `Instance` reference can arrive as `nil` on a client outside streaming radius. Pass stable string/number entity IDs alongside or instead of raw Instance refs, and never infinitely `WaitForChild` optional streamed objects.
- **Self-contained unreliable samples:** Attach a monotonic sequence number or timestamp so clients discard out-of-order older packets instead of snapping visuals backward.

### Cosmetic Prediction and Reconciliation

Predict only reversible, latency-sensitive presentation (local swing visuals, projectile tracer, movement feel). Attach an integer `seqId` to client requests; when the server responds with authoritative state + acknowledged `seqId`, smoothly correct any client discrepancy. Never allow client prediction to grant damage, loot, currency, or progression.

### Multi-Client Verification Matrix

Run Server & Clients with at least two clients and inspect server and each client's Output independently:

| Test Case | Required Evidence |
|---|---|
| Valid request | Single authoritative server mutation; only intended recipients update |
| Wrong type, `NaN`, `math.huge`, oversized table | Rejected silently with zero errors and no expensive work |
| Unknown or wrong-ancestry Instance | Rejected; unrelated instances untouched |
| Burst & sustained spam | Token bucket blocks excess; server stays responsive; logs bounded |
| Out of range / cooldown / missing permission | Authoritative state unchanged |
| Death or rapid respawn mid-request | Stale request dropped; fresh character works normally |
| Player leaves during pending async work | Zero errors; per-player limiter/state tables cleared |
| Two simultaneous players | Independent budgets and state; zero cross-player leakage |
| Targeted `FireClient` | Observed only by target client |
| Broadcast `FireAllClients` | Observed once by every connected client |
| Unreliable high-rate load | Dropped/reordered packets never corrupt authoritative gameplay |

## Client-Server Model Replication Rules and Attributes

### N+1 DataModels, Decompilation Scope, and Shared Clock

- **Container visibility:** Replicated to all = `Workspace` (streamed if enabled), `ReplicatedFirst` (loaded first; readable without `WaitForChild`), `ReplicatedStorage` (full at join, never streamed), `Lighting`/`SoundService`/`Teams`/`Starter*`. Owner-only replicated = `Players.<Player>.PlayerGui`, `.Backpack` (keep admin UI in `ServerStorage` and clone into allowlisted admins' `PlayerGui` on join). Server-only = `ServerScriptService`, `ServerStorage`.
- **Decompilation scope:** Every replicated `LocalScript`, client `Script`, and `ModuleScript` (even disabled/unrequired) can be read. Never branch server/client logic inside one `ReplicatedStorage` module; dual-required modules maintain two separate state copies.
- **Three "nows":** Owner ≈ `0 ms`, server ≈ `0.5 RTT` (`30–150 ms`), observers ≈ `1 RTT` interpolated. `Player:GetNetworkPing()` returns RTT in seconds excluding processing time. Never use `os.clock()`/`tick()` across machines—compute elapsed with `math.max(0, workspace:GetServerTimeNow() - serverStartTime)`.

### Six Client-to-Server Exceptions, Ordering, and Attributes

Only 6 client-to-server channels exist (all untrusted): (1) Remotes (only injected first `player` is trusted), (2) owned assembly physics, (3) `Touched` on client-owned parts, (4) `ProximityPrompt.Triggered` / `ClickDetector` (zero server checks) / `DragDetector`, (5) own `Animator` tracks, (6) own `Humanoid` movement/state.

- **Batching & ordering:** Same-frame write + revert (`Transparency = 1` -> `0`) may never replicate—use a remote or monotonic trigger. **No ordering guarantee** exists between instance/property replication and `RemoteEvent:FireAllClients()` (remote can arrive before child/property). `RemoteEvent`s are reliable and ordered per direction **even across different RemoteEvent instances**, whereas `RemoteFunction`s are NOT ordered relative to `RemoteEvent`s. Keep one channel per piece of state.
- **Attributes & privacy trap:** Limits: alphanumeric + `.-/_`, `<= 100` chars, no `RBX` prefix (Server Authority predicted instances cap at **`64` attributes**, `50`-char names/strings). **Trap:** Attributes on `Player` replicate to **ALL** clients—store private player state in `FireClient` deltas or a disabled `ScreenGui` inside `PlayerGui`.
- **Attribute-driven presentation:** Server writes compact facts (`Anim`, `AnimT`, `AnimSpeed`, `AnimLoop`, `Hurt`, `Phase`), clients start clips at `(GetServerTimeNow() - AnimT) * AnimSpeed` -> near-zero server anim CPU + automatic late-joiner sync. Because identical attribute writes don't re-fire `GetAttributeChangedSignal`, append a monotonic serial (`"%d:%d:%d"` + `SpinT`) and skip on clients when `GetServerTimeNow() - t0 >= DURATION`.

## Project Structure Two-Phase Bootstrapping and Frameworks

### Two-Phase Bootstrapper and Structural Guardrails

- **Single entry points:** One server `Main.server.luau`, one client `Main.client.luau` (+ optional `ReplicatedFirst/Boot.client.luau`); everything else is a `ModuleScript`. Require all `Systems/*.luau` via `pcall` (warn if `> 50 ms`), sorted by an explicit `ORDER` array then alphabetically.
  - **Phase 1 (`init`):** Synchronous, zero yields, zero runtime calls—create remotes, wire module refs, load config.
  - **`Net.publish()`:** Parent the `Remotes` folder to `ReplicatedStorage` **last** so clients see all remotes atomically.
  - **Phase 2 (`start`):** `task.spawn` each system inside `pcall` (connect `PlayerAdded` + iterate `Players:GetPlayers()`). Client waits once for `ReplicatedStorage:WaitForChild("Remotes", 30)`, loads HUD first, defers shop/codex panels, and binds streamed Workspace objects via `CollectionService`.
- **Production guardrails:** Respect the `200,000`-char `Script.Source` cap; keep remotes in a dedicated `Remotes` folder and check reserved names (`Attack`, `Origin`, `FX`, `LocalCast`, `Moves`, `ItemRig`) so clips/parts never shadow remotes; on `not RunService:IsStudio()`, scan `ServerStorage:GetAttributes()` for `Test*`/`Force*`/`Simulate*` prefixes and warn loudly so debug flags never ship live; never use `_G`/`shared` or duplicate modifier formulas across files.

### Framework and Library Landscape (Oct 2026)

- **Knit (ARCHIVED July 31, 2024):** Unmaintained, lacks `UnreliableRemoteEvent` and typed Luau—do not start new projects on it. Migrate mechanically: Service -> ModuleScript (`init`/`start`), `Knit.GetService` -> `require`, `Client` table -> explicit `Net.on`/`Net.handle` preserving remote names across rollout.
- **ECS:** **Matter** (archetype ECS + topological hooks `useEvent`/`useThrottle` + debugger) and **jecs** (archetype SoA ECS with entity pairs `ChildOf`, typed API, zero deps).
- **Flamework:** `roblox-ts` (TypeScript) only (DI + generated type guards).
- **Binary networking libs:** IDL compilers (**Zap**, **Blink**) and runtime packet libs (**ByteNet**). **Warning:** Buffer shape validation is NOT semantic validation (`u8` slot still needs ownership verification)—adopt only when Dev Console Network stats prove a bandwidth bottleneck.
- **Small Wally utilities (pinned, never Toolbox):** GoodSignal, `Trove`/`Janitor`, `t`/`Guard`, `ProfileStore`, `React-Lua`/`Fusion`/`Vide`, `Rodux`/`Reflex`/`Charm`, `TestEZ`/`Jest-Lua`. Always wrap third-party libraries behind a thin local adapter (`Net`/`Signal`/`Store`), avoid "magic networking" hiding trust boundaries (prefix `Client.Request*`), and never mix frameworks with ad-hoc scripts.

## Remote Transport Guarantees and Middleware Registry

### Delivery, Ordering, and Serialization Semantics

- **`RemoteEvent`:** Reliable and ordered per direction **including across different RemoteEvent instances**. Unconnected handlers queue (overflow drops + error). Over `~500` calls/s/client (shared across all `RemoteEvent`s), excess is **delayed** preserving order.
- **`UnreliableRemoteEvent`:** Best-effort, unordered; dropped on packet loss, payload **`> 1,000` bytes**, unconnected handler (never queued), or over `~500` calls/s/client (separate pool -> excess **dropped**). Move continuous streams (aim/look) here so they never stall reliable hits/purchases.
- **`RemoteFunction`:** Reliable, yields caller, **NOT ordered relative to `RemoteEvent`s**, 1 call in flight per thread, last `OnServerInvoke` assignment wins, yielding callbacks can finish out of order.
- **Handler interleaving:** Ordering guarantees handler **start**, not completion—yielding inside `OnServerEvent` lets the next message interleave (dupe source).
- **Serialization traps:** `NaN` and `±inf` pass through intact; unseen/streamed Instances arrive as `nil`; tables are copied (metatables/functions stripped, mixed array+dict tables undefined, `nil` holes drop elements); fake-Instance tables (`{ Name = "Sword", Price = { Value = 0 } }`) fool missing `typeof(x) == "Instance"` checks—prefer sending string IDs.

### Safe Patterns and Central `Net` Registry

- **Timeout-safe `InvokeClient` replacement (`Ask`/`Reply` pair):** Never call `InvokeClient` (stalls server threads forever if client drops/ignores). Generate `requestId = HttpService:GenerateGUID(false)`, store `{ player, thread = coroutine.running() }`, schedule `task.delay(timeout)` resuming `(false, "timeout")`, verify `entry.player == player` in `Reply.OnServerEvent` before resuming `(true, answer)`, and clean pending entries on `PlayerRemoving`.
- **16-bit sequenced `UnreliableRemoteEvent` stream (15 Hz aim):** Skip client send when `lastSent:Dot(look) > 0.9995`; wrap `seq = (seq + 1) % 65536`; server validates `seq` int `0..65535`, `look.Magnitude` in `0.9..1.1` (rejects `NaN`/huge), and wrap-around recency `(a - b) % 65536` in `1..32767`.
- **Server-validated VFX relay:** Caster plays locally, sends `(moveId)`; server checks rate limit (`1/s` flourish), held weapon in server `Loadout`, and alive state, then fires `(player, moveId, workspace:GetServerTimeNow())` to `other ~= player`.
- **`Net` registry:** Create unparented `Remotes` folder, assert unique names across `event`/`unreliable`/`func`, run `Net.use(middleware)` before handlers, wrap `OnServerEvent`/`OnServerInvoke` in `pcall` (returning `nil` on invoke error so traces never leak), and call `Net.publish()` once after all `init` phases finish.

## Remote Abuse Defense Rate Limiting and Unified Guards

### Guard Order, Five Algorithms, and Production Budgets

Engine deserialization runs before Luau (bounded only by the `~500/s` throttle). Handler order: **(1) Rate limit -> (2) Arg count & `typeof` -> (3) Bounds (`NaN`/`±inf`/range/int/byte-len/`utf8.len`/table size+depth) -> (4) Ownership & state -> (5) Re-entrancy lock -> (6) Act -> (7) Counted violation scoring** (never `warn()` per packet—log-flood DoS).

- **Cooldown vs rate limit:** Cooldown = gameplay rule (shown in UI); rate limit = transport guard (`1.5x–2x` fastest legit use, silent drop + score).
- **5 algorithms:** Fixed min interval (no burst); Token bucket (allows mobile reconnect bursts, caps sustained rate); Leaky bucket (continuous excess like speed/DPS); Sliding window (`N` per `T s`, e.g. 5 trades/min); Global server `Budget` queue (fixed `RATE`/s + `MAX_QUEUE = 200` protecting DataStore/HTTP/MessagingService from 50 compliant players).
- **Cost-weighted token bucket:** Single per-player work-unit bucket (`CAPACITY = 20, REFILL = 10`: `ping=1`, `equip=2`, `sortInventory=5`, `findPath=8`, `leaderboard=10`; reject unknown actions). Register `RateLimiter` instances in a weak-value table (`__mode = "v"`) for automatic `PlayerRemoving` cleanup. Coalesce frequent saves via `Debounce.soon` (`task.cancel` + `task.delay(5)`), flushing immediately on leave/`BindToClose`.
- **Measured limits:** Admin `1/0.08 s`, crafting `1/0.4 s`, hub activities `1/0.5 s`, flourish `1/s`, anim speed `>= 6%` or `1/0.25 s`, anim weight `4/s`, ability cooldown `0.95x`. Social abuse: limit invites per `(sender, recipient)` pair, cap reports per pair, filter text with `TextService`, and cap client-side VFX per area.

### Payload Defense, Unified `Guard`, and Race Elimination

- **Payload traps:** Validate `utf8.len(s) ~= nil`, never index tables with untrusted string keys without an allowlist, enforce `isSmallTable(t, maxKeys, maxDepth)`, and **never key rate limiters by client strings** (unbounded memory DoS).
- **5 race-elimination rules:** (1) Deduct/mark before yielding; (2) **plan-then-apply synchronously** (no yields); (3) `withPlayerLock(player, sharedKey, fn)` with `pcall` + guaranteed release + `PlayerRemoving` cleanup; (4) `Idempotency.run(player, token, work)` recording placeholder before work (`120 s` TTL); (5) cross-system exclusive locks (`"inventory"`/`TradeBusy` shared across sell/trade/craft/salvage).
- **Unified `Guard.bind` & `AbilityGuard`:** Combinators `Guard.string(maxLen)`, `int(min, max)`, `number(min, max)`, `unitVector()` (`0.95 < m < 1.05`), `position(maxAbs)`, `oneOf(set)`, `instanceIn(root, cls)`, `args(checks, ...)` (rejects extra args via `select("#", ...) > #checks`). `AbilityGuard` reads weapon from server `Loadout`, enforces `0.95x` cooldown and single active cast, and verifies melee hits (`target` in `Workspace.Enemies`, not in `swing.hitTargets`, within `[windowStart, windowEnd + 0.25]`, `dist <= 17` studs for `1.6x` chars, arc dot `>= 0.2` when `dist > 2`).
- **Batching & targeted sends:** Prefer `fireOthers` / `fireNear(remote, pos, radius, ...)` over `FireAllClients`, and batch per-frame damage/hit updates on `Heartbeat` (`table.clear(pending)` with capped batch length). Tune limits via 1-week **shadow mode** at `1.5x–2x` the `99.9th` percentile and alert if honest rejects `> 0.1%`.

## Network Ownership Rules and Production Patterns

### Engine Assembly and Ownership Semantics

- Network ownership applies per **assembly** (the whole mechanism if zero anchored parts). Anchored parts are always server-owned (`CanSetNetworkOwnership()` returns `false, reason`).
- Anchoring 1 assembly in a mechanism moves only that assembly to server ownership. **Unanchoring a lone assembly drops prior ownership and reverts to automatic**; `SetNetworkOwnershipAuto()` restores auto.
- Anything welded to a player character (carried crates, unanchored weapon hitboxes, welded pets) joins the character assembly and becomes **client-owned**. `Humanoid:ChangeState` works only on the owner, and `SetStateEnabled` does not replicate.

### Production Ownership Policy, Zone Gating, and Diagnostics

- **Critical NPCs / bosses:** Call `root:SetNetworkOwner(nil)` **after parenting into Workspace**, and re-assert after ragdoll, weld, or anchor changes.
- **Vehicles:** Assign to driver on `VehicleSeat:GetPropertyChangedSignal("Occupant")` (including loose cargo on the vehicle), and call `SetNetworkOwner(nil)` immediately when empty to prevent bystander flings.
- **Interactables & debris:** Keep prompt/pickup targets anchored or server-owned; keep purely cosmetic debris auto or client-only.
- **Server `Touched` & OBB zone guards:** Never trust `Touched` without verifying server `root.Position` within `MAX_TOUCH_DISTANCE` (`~12` studs) and a claimed guard (prefer server `GetPartBoundsInRadius`). For restricted areas, check `zone.cframe:PointToObjectSpace(root.Position)` against `zone.size / 2` every `2 s` and `RequestStreamAroundAsync` + `PivotTo(LOBBY)` unauthorized players.
- **Measured combat calibration:** Client-owned attackers need reach margin (`17` studs, `1.35x` ability range on `1.6x` chars); server-owned bosses need defender grace (`0.40 s` dodge immunity, `0.26 s` parry window, telegraphs `>= 0.45–0.5 s`).
- **Studio visualization & audit:** Viewport Visualization -> **Network owners**: Green = local owns & sims, Red = buffer zone (local sims, other owns), White/Grey = server or other client, Black = no owner/asleep. Audit all unanchored assembly roots via `d:IsA("BasePart") and not d.Anchored and d.AssemblyRootPart == d`.

## Client Prediction Reconciliation and Server Authority

### What to Predict vs Sequence-Number Reconciliation

- **Always predict locally:** Own swing/cast anim/SFX/trail, cooldown UI, cosmetic hit spark, own character dash.
- **Predict + reconcile:** Own mana/stamina/ammo spend, optional enemy "chip" health bar.
- **Wait / never predict:** Kills, deaths, loot, currency, XP, knockback on others (fights replication), and server-rolled crits (predicting crits via shared seed leaks future RNG in PvP).
- **Drift-free sequence reconciliation:** Client assigns monotonic `seq`, starts presentation returning `rollback()`, pushes `{ seq, abilityId, cost, sentAt, rollback }` to `pending`, and fires `(seq, abilityId)`. Recompute displayed resource on EVERY ack `(lastSeq, accepted, authMana)` as `authMana - sum(pending.cost)` -> **zero drift**. Drop all `p.seq <= lastSeq`; if `p.seq == lastSeq and not accepted`, run `p.rollback()`. Server rejects `seq <= lastSeq[player]` (blocks replays; clear on `PlayerRemoving`). Reset `pending` on respawn/reconnect.
- **Cooldowns, projectiles, and rollback UX:** Enforce server cooldowns at `0.95x` authored time; bank melee minimum intervals (`0/24` legit sequences rejected); replicate `readyAt` in `GetServerTimeNow()` (never relative durations). Keep costs/cooldowns/hitboxes in one shared `ReplicatedStorage` module. For projectiles, caster spawns locally, server validates from latency-adjusted cast time, observers fast-forward by `math.clamp(GetServerTimeNow() - serverStart, 0, 0.5)`, and impacts trigger from server hit only (zero server parts). Test at `0`, `150`, `300 ms` lag + mobile data; misprediction `> 1%` on honest casts means shared rules diverged.

### Engine Server Authority (`Workspace.AuthorityMode = Server`, Full Release July 9, 2026)

Moves character and physics authority to the server with automatic client prediction, rollback, and resimulation.

- **Required rules:** Run core simulation inside `RunService:BindToSimulation()` on both sides; read inputs via **Input Action System** (`InputAction`/`InputContext`, NOT `UserInputService.InputBegan`); store predicted custom state in **Attributes** written only inside simulation callbacks; use `time()` (rewinds during resimulation—`os.clock`/`os.time`/`tick` do NOT); keep visuals in `RenderStepped`; override per instance with `RunService:SetPredictionMode()`.
- **Auto-enabled properties:** `NextGenerationReplication`, `PlayerScriptsUseInputActionSystem`, `SignalBehavior = Deferred`, `UseFixedSimulation`, `StreamingEnabled`.
- **Hard limits (Oct 2026):** Max **`64` attributes/instance** (`<= 50`-char names/string values); max **`8` active animation tracks/Animator** (often rules out layered combat games); remotes run ~`40–50 ms` unsynchronized with simulation; default Animate lacks custom emotes/strafing; Tool weld misprediction edge cases; higher server CPU. Best for new competitive racers, sports, and shooters; always test conversion on a copy.

## Instance Streaming and Interest Management

### Instance Streaming Rules and Non-Scriptable Workspace Settings

- **Workspace descendants only** stream (`ReplicatedStorage`/`ReplicatedFirst` always load in full at join; `Atomic` there has zero effect). Stream-out sets `Parent = nil` (not destroyed; local edits can be lost). Non-anchored assemblies stream atomically—avoid giant unanchored assemblies.
- **Studio-only Workspace properties:**
  - `StreamingMinRadius` (default `64`, never streams out) < `StreamingTargetRadius` (default `1024`).
  - `StreamOutBehavior`: switch from default `LowMemory` to **`Opportunistic`** to free mobile RAM proactively.
  - `StreamingIntegrityMode`: recommended **`PauseOutsideLoadedArea`** (sets `Player.GameplayPaused`; replace popup via `GuiService:SetGameplayPausedNotificationEnabled(false)`).
  - `ModelStreamingBehavior = Improved` (streams Nonatomic shells instead of sending at join); `PredictiveStreamingMode = Enabled`.
- **`ModelStreamingMode`:** `Nonatomic` (scenery), `Atomic` (interactables—initial descendants arrive/leave together), `Persistent` (loads before `Workspace.PersistentLoaded`, never streams out—essentials only), `PersistentPerPlayer` (`AddPersistentPlayer`/`RemovePersistentPlayer`, Atomic for others—does **NOT** hide from others).
- **`ReplicationFocus` & `RequestStreamAroundAsync`:** Each extra moving `ReplicationFocus` multiplies server streaming load (`9` foci ≈ `10` players). Before far server teleports, call `pcall(player.RequestStreamAroundAsync, player, pos, 5)` (default timeout `0` is infinite!), re-verify `player.Parent` and `player.Character == char`, `PivotTo`, and exempt movement checks. Bind streamed Workspace objects via `CollectionService` `Added`/`Removed`. Debug overlay: `Shift+F3` (`Shift+Ctrl+F3` Studio) then `Shift+1` 4x.

### Interest Management and Per-Player Replication

- **No selective Workspace replication API (Oct 2026):** `PlayerGui` and `PlayerScripts` are the only owner-only replicated containers. Moving 5 large JSON attributes off `Player` (all-client broadcast) onto a disabled `ScreenGui` (`ResetOnSpawn = false`) inside `PlayerGui` eliminated server-wide lag.
- **Bandwidth math (target: low tens of kbps/player):** `60` entities @ `20 Hz` x `16 B` unbatched = `1,200` calls/s -> batched = `150 kbps` -> distance tiers (`<60` @ `20 Hz`, `60–160` @ `5 Hz`, `160–260` @ `1 Hz`/on-change) + send-on-change = **`2–4 KB/s`**.
- **Hysteresis relevance sets:** `ENTER_RADIUS = 220`, `LEAVE_RADIUS = 260` (stops boundary flicker), recomputed staggered every `0.25 s` (spatial hash past a few thousand entities). Send enter snapshot and leave over reliable `RemoteEvent`; stream state over `UnreliableRemoteEvent` (ignore unknown IDs).
- **Byte-budgeted priority accumulator:** Cap each tick at `BYTES_PER_TICK = 400` (`ENTRY_BYTES = 16`, safely below `1 KB` unreliable cap), weight `(1 / math.max(d / 20, 1)) * (changed ? 4 : 1)` with deterministic tie-break `a < b`, and reset sent priority to `0` so skipped entities never starve. Align relevance radius with `StreamingTargetRadius`, recompute immediately on teleport, and keep hidden roles/stealth/unrevealed loot server-only.

## Entity Component Systems and Snapshot Interpolation

### Entity Component Systems (ECS) on Roblox

- Use ECS for simulation subsystems with hundreds/thousands of homogeneous entities or combinatorial status effects (projectiles, enemies, crops, TD waves); do not force UI, saves, or `~10` unique managers into ECS.
- **Luau performance reality:** Luau tables are heap references (no C++ cache-line magic); the real win is composition, explicit phase order, and **avoiding `Instance`s** (`10,000` data-only entities are cheap; `10,000` `Model`s crush memory and replication).
- **Minimal `World` rules:** Integer `Entity` IDs, sparse component maps `components[name][id]`, drive `each(names, fn)` from the smallest store, **defer structural mutations** (spawn/despawn/add/remove) until after query loops, run one explicit ordered `SYSTEMS` array on `Heartbeat`, and **never yield inside systems** (spawn async work and feed results back via queue/component).
- **4 ECS replication modes:** (1) Spawn event + deterministic client sim (projectiles, zero server parts); (2) Attributes on proxy Models (`Anim`/`AnimT`/`AnimSpeed`/`Hurt`/`Phase`); (3) Batched `10–20 Hz` `buffer` snapshots; (4) Client-only cosmetic ECS. Always clean destroyed Instance refs via `Destroying`/`Parent` watchers.

### Snapshot Interpolation for Custom Replication

- Setting `CFrame` on packet arrival stutters; chase-lerping cuts corners and adds variable lag.
- **Render timeline:** Render entities in the past at `renderTime = workspace:GetServerTimeNow() - interpDelay`, where **`interpDelay = 2 to 3` send intervals** (`100–150 ms` at `20 Hz` / `50 ms`; `1` interval hitches on a single late packet).
- **Server packing (`buffer` + `UnreliableRemoteEvent`):** Fixed `10–20 Hz`, 1 packed `buffer` per client per tick (`< ~1 KB`; chunk larger sets) + reliable `RemoteEvent` for spawns/despawns/deaths. Layout: `f64` server timestamp (`8 B`) + `u16` count (`2 B`) + `N x 16 B` (`u16` id, `f32` x/y/z or quantized `i16` at `1/16` stud, `u16` yaw `(yaw % 2π) / 2π * 65535`).
- **Client ring buffer & capped extrapolation:** Keep a small per-entity ring sorted by `t` (handles out-of-order unreliable arrivals). Interpolate `a.t <= renderTime < b.t` with `alpha = (renderTime - a.t) / math.max(b.t - a.t, 1e-4)`, `a.pos:Lerp(b.pos, alpha)`, and shortest-angle yaw `(b.yaw - a.yaw + π) % 2π - π`. If `renderTime > last.t`, extrapolate from the last 2 snapshots capped at **`MAX_EXTRAP = 0.2 s`** (`100–250 ms`), then hold (never fly through walls!) and blend back over `100–200 ms` on recovery.
- **Rendering & teleports:** Apply positions in one `Workspace:BulkMoveTo` call; include a **discontinuity flag** for teleports (snap instead of lerping across the map); align hit-validation rewind to `interpDelay + latency`; debug by drawing raw snapshot dots next to interpolated meshes.

## Anti-Exploit Honeypots Noclip and Dupe Prevention

### Honeypot and Wrong-Direction Remotes

- **High-signal probing detection:** A single movement anomaly is noisy and prone to false positives under lag, whereas firing a **honeypot remote** (a decoy `RemoteEvent` that no honest client ever invokes) or firing a server-to-client-only remote from client to server is near-certain exploit probing.
- **Per-purpose remotes:** Splitting actions into distinct per-purpose remotes makes both token-bucket rate limiting and honeypot placement cleaner than multiplexing everything through one generic remote.

### Noclip and Movement Sanity Checks

- **Segment wall-crossing check:** Noclip occurs when the segment between two consecutive server-observed character positions intersects a collidable barrier. Check teleport, hover, and noclip with conservative thresholds so normal physics jitter and lag spikes do not rubber-band honest players.
- **Sanctioned moves and barriers:** Whitelist active server-authorized parkour moves (vault, mantle, wall-run), and enforce normal speed/fly/noclip limits outside them. Never treat a physical door's collision as security—clients can noclip locally, so verify room/zone permissions on the server.

### Item Duplication Prevention and Testing

- **Unique item IDs (`uid`):** Assign every non-fungible item a unique ID. Seeing the same `uid` in two different inventories is immediate, provable evidence of a duplication bug.
- **Undo / sell-buy races:** Refuse undo operations if the player has already spent the proceeds of the original sale (otherwise "sell -> buy -> undo" duplicates currency).
- **No yield between check and removal:** Never yield (`task.wait`, DataStore, `GetProductInfoAsync`) between verifying ownership and removing an item from inventory.
- **Failure-path testing and telemetry:** Duplication bugs live in failures, latency, trades, gifts, drops, and rapid rejoins—never test happy paths alone. Monitor currency and item faucets for sudden spikes in sources that should remain flat (trades, obscure quests). Remember: losing one item is recoverable from audit logs, whereas an unchecked dupe spreads across the economy.

### Verifying Server Prompt Range Checks (`MaxActivationDistance`)

`ProximityPrompt.MaxActivationDistance` and `ClickDetector.MaxActivationDistance` only control when the client displays or enables interaction—exploiters can trigger prompts from across the map. Verify your server range guard in Play mode by temporarily raising `MaxActivationDistance` to `200–500` on an egg or quest object and firing it from `50+` studs away: the server must reject the action with zero progress or reward.

## Secure Remotes Review Checklist and Handler Order

Treat every remote—and every client-triggerable engine event (`Touched`, `ProximityPrompt`, `ClickDetector`)—as a public API that a modified client can invoke with arbitrary arguments, rates, and ordering. Clients send intent only; servers compute every price, damage value, reward, duration, and multiplier, and always use the engine-injected `player` argument rather than a client-supplied `userId`.

### Creating a New Remote

1. **Confirm a remote is needed.** Put server-owned state in attributes or replicated values; reserve remotes for discrete moments, actions, or requests.
2. **Choose the transport:**
   - `RemoteEvent`: anything that must arrive (requests, state transitions, purchases).
   - `UnreliableRemoteEvent`: only small, sequenced, replaceable cosmetic/positional streams (e.g., `10–20 Hz`). Payloads over **`1,000` bytes** are silently dropped; never use it for stop signals or state changes.
   - `RemoteFunction`: client-to-server only. **Never call `InvokeClient`**—a stalled or hostile client can yield the server thread forever.
3. **Create all remotes server-side from one manifest/folder.** Clients only wait for them; never resolve remotes by names that gameplay content could collide with.
4. **Enforce the exact 6-step handler order (cheapest checks first):**
   1. **Rate limit** (first statement): key by `Player` (or `UserId`) and a fixed server action key, never a client string; tune to **`1.5x–2x`** the fastest legitimate cadence.
   2. **Shape and type:** check `typeof` on every parameter and reject missing or extra arguments.
   3. **Value checks:**
      - Numbers: reject `NaN` and infinity (`math.isfinite(x)` or `x == x and math.abs(x) < math.huge`—note vault open-question divergence between docs `math.isfinite` and `x ~= x`; either is valid if infinity is also rejected), check integer requirement (`x % 1 == 0`) for counts, and clamp/validate range.
      - Vectors: every component finite and magnitude capped.
      - Strings: byte length cap, valid UTF-8, and fixed allowlist membership for IDs/keys.
      - Tables: key-count and nesting-depth caps before iterating.
      - Instances: verify class, `IsDescendantOf(expectedFolder)`, ownership, and distance from character (prefer passing IDs and resolving server-side).
   4. **Context:** verify player alive, in range, owns item, off server-computed cooldown, and not busy.
   5. **Lock and act synchronously:** zero yields between check and mutation. Set state or a per-player busy flag first so concurrent calls cannot pass the same check and duplicate items.
   6. **Score silently:** drop invalid calls cleanly and increment a violation counter—never `warn()` per rejected call (log flooding) and never kick on a single bad packet. Errors are not validation; reject explicitly so thrown errors cannot leave half-written state.
5. **Relay safely and clean up.** Rebuild fresh server-side payloads before broadcasting—never `FireAllClients(...)` raw caller arguments—and apply distance interest filtering. Clear all per-player buckets, busy flags, and timestamps on `PlayerRemoving`. Respect the shared ~**`500 req/s`** per-client remote quota (a per-frame reliable remote consumes `60 req/s` and stalls purchase confirmations) and make value-granting handlers idempotent.

### Reviewing Existing Remotes via Studio MCP

1. Use `search_game_tree`, `script_grep`, and `script_read` to inventory every remote's type, direction, and handler against the central manifest; flag any remote created elsewhere.
2. Check all 6 handler steps in order on each endpoint.
3. Run `script_grep` for `InvokeClient`, `FireAllClients(` forwarding raw args, `task.wait` or DataStore calls between check and write, client-supplied prices/damage, and un-gated debug/admin/test remotes (must require `RunService:IsStudio()` plus a server allowlist, or be stripped from live builds).
4. Apply the same checks to `Touched`, `ProximityPrompt`, and `ClickDetector` handlers.
5. Report findings ranked by impact (**currency/items first, then combat, then cosmetics**), citing script path, line, attack vector, and fix.

## Container Boundaries RemoteFunction ReplicatedStorage ServerStorage and Workspace

- **`RemoteFunction` pitfalls:** Yielding `OnServerInvoke` callbacks can return responses out of order. Always wrap client `InvokeServer` calls with a client-side timeout plan so UI does not hang forever if the server errors or drops. Never return raw server error text to clients—an unhandled server error inside `OnServerInvoke` propagates to the invoking client.
- **`ReplicatedStorage` join cost & script rules:** `ReplicatedStorage` is downloaded by every client on join and is **not** streamed by `StreamingEnabled`. Audit its instance count by folder weekly; never park maps or every spawnable model template there. `LocalScript`s do not execute inside `ReplicatedStorage` or `Workspace` (use Starter containers or a `RunContext = Client` `Script` in `ReplicatedStorage`—never put a Client-context `Script` inside a Starter container or client code runs twice).
- **`ServerStorage` isolation:** `ServerStorage` never replicates to clients. Store dialogue trees (replicating only `DialogueShared`), server maps (keeping `ServerStorage.Maps` names matched to config), vehicle/prop templates (cloned on spawn), and all secrets/odds tables there. Conversely, move `KeyframeSequence` or `CurveAnimation` data to `ReplicatedStorage` if a client-side Lua keyframe player must read it.
- **`Workspace` streaming & boundary rules:** `Workspace` replicates to clients, and `ModelStreamingMode.Atomic` applies only in `Workspace` (never `ReplicatedStorage`). No `LocalScript` should index `Workspace` parts directly without a wait with timeout or a `CollectionService` tag. Keep secrets out of `Workspace`, `ReplicatedStorage`, `ReplicatedFirst`, `StarterGui`, and `StarterPlayer`. Avoid placing scripts inside `Workspace` models unless they are distributed assets with explicit `RunContext`. For `Beam`s, ensure both `Attachment`s are distinct instances parented inside `Workspace` or the beam will not render.

## Streaming Joins Loading Screen Watchdog and Play Exports

### `StreamingEnabled` Joins and Loading Screen Teardown

- **Frozen joining avatars are normal:** Because clients simulate their own character physics, other clients temporarily see a newly joining avatar frozen or in a fall pose until that client finishes loading and simulating. **Never "fix" this by server-anchoring `HumanoidRootPart`**—any missed unanchor permanently freezes players and disrupts network ownership. Instead: spawn on solid ground, set `ModelStreamingMode = Enum.ModelStreamingMode.Persistent` on the spawn area, call `player:RequestStreamAroundAsync` before teleports, and optionally fade newly spawned rigs locally on other clients.
- **Loading screen that always clears:** Stuck loading screens happen when a ready check calls `WaitForChild` without a timeout on a streamed instance, waits for a remote fired before listeners attached, or has racing teardown paths that re-enable the GUI.
  - Route every exit through **one idempotent `teardown(reason)`** guarded by `tornDown = true` (`gui.Enabled = false; gui:Destroy()`, never re-shown) after calling `ReplicatedFirst:RemoveDefaultLoadingScreen()`.
  - Put an explicit timeout on every ready-check `WaitForChild` (e.g. `WaitForChild("HumanoidRootPart", 10)`).
  - Attach a **`WATCHDOG_SECONDS = 25`** `task.delay` watchdog logging any non-`"ready"` reason. **Rule:** if the watchdog fires on **`> 1%`** of joins, your ready check is broken—fix the check instead of raising the timeout.

### Moving Data Out of a Play Session

Play mode runs **three isolated DataModels** (**Edit**, **Server**, **Client**). Runtime `PlayerGui` exists only in Client; `_G` is per-DataModel; stopping Play discards Server and Client immediately.

- **Preferred Studio MCP pattern (chunked `_G` export, no external server):** Call `execute_luau` targeting the `Client` or `Server` DataModel: serialize once with `HttpService:JSONEncode` (works on Client as well as Server!) into `_G.__export`, return `#_G.__export`, then fetch slices across subsequent `execute_luau` calls via `string.sub(_G.__export, i, i + 49999)` to avoid output truncation.
- **Fallback localhost HTTP bridge (large binaries/batch dumps):** Client chunks JSON (`tens of KB`) over a Studio-only `RemoteEvent` (`if not RunService:IsStudio() then return end`) -> Server calls `HttpService:PostAsync` (`Enum.HttpContentType.ApplicationJson`, requires `HttpEnabled`) to `127.0.0.1` -> local receiver validates the export label and reassembles.
- **Baking runtime-built GUIs into `StarterGui`:** Export the runtime GUI tree -> rebuild a baked copy in Edit `StarterGui` with initial property snapshot attributes -> keep the runtime builder script and add a **mirror script** that walks the baked copy by instance path (never child index) and applies *only* properties differing from the snapshot onto the live runtime GUI, logging any unmatched paths.
