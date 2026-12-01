---
title: Roblox Multiplayer Services reference
---

<!-- tldr:start -->
Multi-server Roblox architecture reference: MemoryStore matchmaking queues with leader leases and CAS claims, SocialService parties and cross-server TeleportAsync gathers, ReservedServerId/private server guards and room codes, 3-tier sharded server browsers, ServerRestartScheduled soft updates with schema versioning, and atomic cross-place session handoffs.
<!-- tldr:end -->

## Matchmaking Queues with MemoryStore

Use Roblox's built-in Custom Matchmaking (`MatchmakingService:SetServerAttribute(name, value)`, Creator Dashboard) when **5 player attributes** (DataStore `{UserId}` key + JSON path), **5 server attributes**, and **2 custom signals** suffice (latency signal: `1 - math.min(100, deltaPingMs) / 100`). Build a custom `MemoryStoreService` queue when you need strict party preservation, explicit MMR widening, or custom match allocation.

### Quotas, Timings, and Crash Safety

- **MemoryStore quotas:** Request budget `1,000 + 120 * CCU` units/min experience-wide; memory `64 KB + 1.2 KB * users` (`TotalMemoryOverLimit` when full); single queue partition ~`30,000` RU/min ceiling.
- **`ReadAsync` traps:** Returns up to `100` items (1 RU/item). Waiting reads (`waitTimeout > 0`) poll every `2 s` at 1 RU/poll—always pass `waitTimeout = 0` and manage your own `task.wait(2)` cycle. Default invisibility timeout is `30 s` (set `20 s` for a `< 5 s` cycle). HashMap `UpdateAsync` costs at least `2` RU.
- **Recommended TTLs:** Leader lease renew `5 s` / TTL `15 s`; match cycle `2 s`; ticket state TTL `180 s`; queue item TTL `150 s`; match record TTL `600 s`; lobby fallback poll `5 s` (searching players only); match arrival timeout `30–45 s`; MMR widening `math.min(600, 100 + 15 * secondsWaited)`.
- **Cancellation & crash safety:** `MemoryStoreQueue:RemoveAsync(readId)` removes the whole read batch, not one item. Cancel by mutating `MM_Tickets[uid]` state and verifying on read. **Re-add unmatched leftovers BEFORE calling `RemoveAsync(readId)`** with priority `os.time() - ticket.at` (higher priority reads first; new tickets = `0`)—CAS claims reject duplicates.
- **Party & anti-abuse:** Keep a party as **1 ticket** (never split); compute party MMR as `max` or `0.7 * max + 0.3 * mean` to block smurfing. Never poll `GetSizeAsync` from every lobby (hits 30k/min cap)—let the leader broadcast counts via `MessagingService`. Sweep orphaned `matched` records `> 60 s` old whose match expired.

```lua
--!strict
-- Leader lease CAS (compute `now` outside pure transform)
local now = os.time()
leases:UpdateAsync("leader_" .. MODE, function(old)
	if old == nil or (type(old) == "table" and old.owner == game.JobId) then
		return { owner = game.JobId, at = now }
	end
	return nil
end, 15)

-- Claim ticket member CAS (prevents split-brain double assignment)
ticketStates:UpdateAsync(tostring(uid), function(old)
	if type(old) == "table" and old.state == "searching" and old.ticketId == ticket.id then
		return { ticketId = ticket.id, state = "claimed", at = old.at, matchId = matchId }
	end
	return nil
end, 180)

-- Reserve server without deprecated ReserveServerAsync; TeleportData is hint-only
local serverId = HttpService:GenerateGUID(false)
matches:SetAsync(matchId, { placeId = MATCH_PLACE_ID, serverId = serverId, members = members, createdAt = now }, 600)
local opts = Instance.new("TeleportOptions")
opts.ReservedServerId = serverId
opts:SetTeleportData({ matchId = matchId })
TeleportService:TeleportAsync(MATCH_PLACE_ID, localPlayers, opts)
```

Never send `ReservedServerId` to clients; the destination server re-reads `MM_Matches[matchId]` and default-denies unlisted users.

## Parties and Group Teleports

- **Party APIs:** `Player.PartyId` (`""` if none) is **`NotReplicated`** (server-only; listen via `GetPropertyChangedSignal("PartyId")`). `SocialService:GetPlayersByPartyId(partyId)` is non-yielding for **this server**; `SocialService:GetPartyAsync(partyId)` yields and returns all members in the experience ordered by join time (`[1]` = earliest; fields: `UserId`, `PlaceId`, `JobId`, `PrivateServerId`, legacy `ReservedServerAccessCode`). Test locally with Studio's **Party Simulator**.
- **Teleport constraints:** `TeleportService:TeleportAsync(placeId, players, options)` is server-only, **max 50 players/call**, within the same experience, and only teleports players in the **calling server**. Two servers calling `TeleportAsync` to a public place without shared options split the party across different servers.
- **Deprecated APIs (Oct 2026):** `ReserveServerAsync`, `ReservedServerAccessCode`, `ShouldReserveServer`, and `TeleportPartyAsync` are deprecated. Generate `HttpService:GenerateGUID(false)` into `TeleportOptions.ReservedServerId` and store it in your own MemoryStore gather record (`GetPartyAsync` still only reports legacy access codes).

### Cross-Server Gather and Arrival Barrier

1. Client sends mode name only (never `placeId`, `ReservedServerId`, or member list). Guard double-start races with per-server `busy[partyId]` plus a cross-server `UpdateAsync` lock key.
2. Write `GatherRecord` (`{ partyId, placeId, serverId = GUID, members, leader, createdAt }`) to MemoryStore (TTL `60–120 s`), teleport local members with `options.ReservedServerId = record.serverId` and `SetTeleportData({ gather = gatherId })`, and publish `gatherId` via `MessagingService` (`1 kB` max, ~`1–2 s` best-effort) so other lobby servers teleport their local party members.
3. Before teleporting on any lobby server, re-verify `p.PartyId == record.partyId` and `m.PlaceId == LOBBY_PLACE_ID` so players who left or are mid-match are not yanked.
4. Retry `TeleportInitFailed` up to `3` times per player **only** on `Failure` (`2 s` wait), `Flooded` (`10 s` wait), or `GameFull` (only to a different server). Never retry `Unauthorized`, `GameEnded`, `GameNotFound`, or `IsTeleporting`.
5. **Destination barrier:** `Player:GetJoinData().Members` lists only players from the same `TeleportAsync` call, not a cross-server gather. Fetch `GatherRecord` once on first valid arrival (verify `SourcePlaceId == LOBBY_PLACE_ID`, default-deny unknown users), start a `45 s` timeout, and launch once all expected members arrive or the timer fires.
6. **Edge cases:** Reserved server IDs never expire—the gather record TTL is the real expiry gate. Console players with cross-play disabled (`DataModel.MatchmakingType`: `XboxOnly`/`PlayStationOnly`) can land in a separate instance for the same `PrivateServerId`. For public-server group teleports, keep max party size `<= MaxPlayers / 2`.

## Reserved and Private Servers

`game.PrivateServerId`, `game.PrivateServerOwnerId`, `game.JobId`, and `game.MatchmakingType` are **`NotReplicated`** (server-only). Publish `workspace:SetAttribute("ServerKind", kind)` if client UI needs it:

| Kind | `PrivateServerId` | `PrivateServerOwnerId` | Stable State Key |
|---|---|---|---|
| Public | `""` | `0` | `game.JobId` (ephemeral) |
| Reserved | `~= ""` | `0` | `game.PrivateServerId` (matches `ReservedServerId`) |
| Private (VIP) | `~= ""` | `~= 0` (owner `UserId`) | `game.PrivateServerId` (survives restarts) |

- **Routing exclusivity:** `TeleportOptions.ReservedServerId`, `VipServerId`, and `ServerInstanceId` are mutually exclusive—setting more than one throws an error.
- **Lock instance places:** Set **Access Control for Places** to **Secure within universe only** on dungeon/match places so clients cannot join public instances of them.

### Production Patterns and Security

- **Pattern A (`RunGuard` for one-shot matches):** Reserved server IDs stay valid indefinitely; re-entering a finished match ID spawns a fresh empty instance. Write `{ state = "Open" | "Running" | "Finished", at = os.time() }` keyed by `game.PrivateServerId` in DataStore. At boot, if `PrivateServerId == ""`, `Finished`, or DataStore fails (default-refuse for reward runs), teleport back to lobby (fallback `Kick`).
- **Pattern B (`RoomDirectory` for persistent custom rooms):** Generate a GUID upfront (free if unused), commit atomically with `directory:UpdateAsync(roomId, ...)` returning `nil` if already set, then `GetAsync` the winning `serverId`.
- **Pattern C (Shareable room codes):** Never expose `ReservedServerId` as a room code. Map a 6-char human code from a 30-char unambiguous alphabet (no `0/O/1/I/L`, `30^6 ≈ 729M` codes) to `roomId -> serverId` server-side, rate-limit lookups (`5/min/player`), check `Player:IsFriendsWithAsync`, and filter custom room names with `TextService`.
- **Private server owner controls & rules:** Verify `player.UserId == game.PrivateServerOwnerId` (or co-owner list) server-side on every command, allow-list actions, rate-limit (`0.5 s`), reject `NaN` (`x == x`), and never allow kicking the real owner. Debounce room-settings saves (~1 write/`10 s` + `BindToClose`), and use versioned `UpdateAsync` because console non-crossplay instances can share a `PrivateServerId`.
- **Prevent solo farming:** Scale spawns by headcount (`base * math.max(1, players) / fullServer`), tie rewards to effort, and cap scarce hourly gains.
- **Private server billing facts (Oct 2026):** Experience must be public; cannot combine Paid Access + Private Servers; **changing the monthly price cancels all active subscriptions**; Roblox Plus members join paid private servers free and Roblox pays creators up to `100` Robux/subscriber/month based on time spent.

## Server Browsers and Presence

Roblox provides no engine API to list public servers, and `HttpService` blocks Roblox web domains—build a 3-tier self-announced MemoryStore pipeline. Keep **Quick Join** primary so server browsers do not fragment server fill.

### 3-Tier Sharded Architecture

1. **`RegistryWriter` (every public server):** Skip if `game.PrivateServerId ~= ""` or `RunService:IsStudio()`. Write `{ job, place, ver = game.PlaceVersion, n, max = Players.MaxPlayers, name, mode, lang, t = os.time() }` to `MemoryStoreHashMap("ServerRegistry")` every `30 s` (staggered, TTL `90 s`), plus a `3 s`-debounced early write when crossing `MaxPlayers - 1`, and `RemoveAsync` in `BindToClose`. Because no engine API exposes datacenter region, show majority `Player.LocaleId` (first 2 chars) instead of fake regions.
2. **`SnapshotBuilder` (single lease holder):** Every `15 s`, call `ListItemsAsync(200)` across `ServerRegistry`, drop entries older than `STALE_AFTER = 90 s`, drop older `PlaceVersion` rows when newer-version servers exist, hide servers within `1–2` slots of full (`n < max - 1` avoids `GameFull` races), sort by `n / max` descending, pack up to `MAX_LISTED = 150` compact array rows (`~70–90` bytes/row) under `MAX_BYTES = 30_000` (MemoryStore value limit `32 KB`), and write identical copies to `Snapshot_1..COPIES` (TTL `60 s`).
   - Why shard snapshots? Calling `ListItemsAsync` from 100 lobbies over 500 servers burns `~200,000` RU/min vs `~2,400` RU/min with 1 builder + single-key reads, and sharding avoids the ~`15,000` read RU/min hot-key cap (`shard = hash(game.JobId) % COPIES + 1`).
3. **`BrowserService` (lobby servers):** Cache the assigned snapshot shard every `15 s + math.random(0, 3)`. Rate-limit client list requests (`2 s`) and join requests (`3 s`). **Security:** only teleport via `TeleportOptions.ServerInstanceId = jobId` if `byJob[jobId]` exists in the cached snapshot (blocks arbitrary server targeting). Handle `TeleportInitFailed` (`GameFull`, `GameEnded`, `GameNotFound`).

### Privacy, Custom Names, and Friend Counts

- Never put player usernames or `UserId`s in public registry rows (stalking/privacy risk).
- Show **friend counts** only to actual friends via a separate `Presence_<userId>` HashMap (TTL `120 s`, refresh `60 s`): fetch first `200` friends via `Players:GetFriendsAsync(userId)` once per session, look up at most `50` friends per browser open (cached `60 s`), and rate-limit opens to once per `30 s`.
- Custom server names: cap at `24` chars, strip RichText tags first, filter server-side with `TextService:FilterStringAsync` -> `GetNonChatStringForBroadcastAsync()`, and fall back to a default name on error (never raw text).

## Soft Updates Shutdowns and Migration

Publishing a place does **not** evict old servers. During restart bleed-off (`1–60` minutes via Creator Dashboard > Restart Servers or Open Cloud restart API), Roblox stops matchmaking into old servers, **but friend joins, invites, and teleports still reach old servers**—so an old server can load data written by a new server and silently wipe new fields.

### Five Migration Safety Rules

1. **Version every saved profile (`schema` integer vs `KNOWN_SCHEMA`).**
2. **Old code never writes newer data (`schema > KNOWN_SCHEMA`):** mark player read-only, release the session lock **without saving**, and teleport the player to a fresh public server of `game.PlaceId`.
3. **Expand, then contract:** Release 1 reads old + new formats and writes new (plus legacy fields if needed); Release 2 deletes old fields only after zero old servers remain. Never rename a field in one release.
4. **Version cross-place contracts (`v`):** Accept `OLDEST_CONTRACT..CONTRACT_VERSION` and reject `v > CONTRACT_VERSION`. In multi-place games, publish and restart the **receiving** place first (accepting `v = 2 & 3`), then the **sending** place (writing `v = 3`), flip live config flags, and remove `v = 2` next release.
5. **Ship features dark behind live config flags** and pre-ship a `savesFrozen` emergency kill switch. Prefer forward fixes over rollbacks—a code rollback does not downgrade already-migrated `schema` numbers.

### `ServerRestartScheduled` and `BindToClose`

Listen to `game.ServerRestartScheduled(restartTime: DateTime, source: Enum.CloseReason, attributes: any)` (`DeveloperUpdate` or `RobloxMaintenance`) to drain cleanly instead of waiting for `BindToClose`:

```lua
--!strict
local deadline: number? = nil
local readOnly: { [number]: boolean } = {}

local function secondsLeft(): number
	return if deadline then math.max(0, deadline - os.time()) else math.huge
end

local function canStartMatch(durationSec: number): boolean
	return secondsLeft() > durationSec + 30 -- keep 30 s slack for payouts/saves
end

game.ServerRestartScheduled:Connect(function(restartTime: DateTime, _source: Enum.CloseReason, attrs: any)
	deadline = restartTime.UnixTimestamp
	-- Flush early saves now; honor attrs and attrs.urgent == true for immediate UI banner
end)
```

- **Bleed-off targets:** Match places `5–10 min`, lobby places `15–30 min`, urgent reverts `1–5 min`.
- **`BindToClose` rules:** Gives up to **`30 s`** on shutdown. Save all players **in parallel** with a deadline (never sequential loop), make saves idempotent with `PlayerRemoving`, and **save first, teleport second** (teleports are disabled during moderation shutdowns). Do not fight Roblox's automatic server migration—pick one migration owner. (Note: `PluginGui:BindToClose` is non-cancellable; the widget closes immediately.)

## Cross-Place Session Handoff

Split cross-place player state into **3 tiers** so you never duplicate currency or trust client-forged `TeleportData`:

1. **Durable (`DataStore`, session-locked):** currency, inventory, loot, paid timed boosts (`expiresAt`). Always commit rewards before leaving.
2. **Transit (`MemoryStoreHashMap("SessionHandoff")`, short TTL, server-only):** active dungeon params, carried HP/mana, loadout selection, party id, analytics `sessionId`, cosmetic return summary (`~300–500` bytes; `1` `SetAsync` + `>=2` `UpdateAsync` RU/hop).
3. **Hint (`TeleportData`, untrusted):** `{ h = nonce, v = CONTRACT }` plus harmless UI/spawn hints only. Although `GetJoinData().TeleportData` is verified as emitted by a Roblox server within `48 hours`, it is unencrypted, readable by the client, and replayable.

### Strict Source and Destination Ordering

**Source server:**
1. Validate request and set idempotency guard `travelling[uid] = true`.
2. Write transit envelope to `SessionHandoff[uid]` (`ENVELOPE_TTL = 120 s`) **first** while the DataStore lock is still held; if required and write fails, abort cleanly with no lock reclaim needed.
3. Call `markTravelling(player, true)` (stops `PlayerRemoving` from saving an already-released profile) and `saveAndRelease(player)`. If `saveAndRelease` returns `false` (contract: lock still held), cancel the envelope (`60 s` TTL) and abort.
4. Call `TeleportService:TeleportAsync` with `SetTeleportData({ h = nonce, v = CONTRACT })`. Retry `TeleportInitFailed` up to `2` times (`10 s` on `Flooded`, `2 s` on `Failure`).
5. **Reclaim on failure:** If `TeleportAsync` throws or retries exhaust, cancel the envelope, call `markTravelling(player, false)`, and reload the profile (3 retries); if reload fails, **`Kick`** so the player never plays unsaved.

**Destination server:**
1. Load durable profile first (`Kick` on failure).
2. Verify `join.SourcePlaceId` against `allowedSources`.
3. **Atomically consume** the envelope via `handoffs:UpdateAsync` (never `GetAsync` + `RemoveAsync`): verify `nonce` match, `consumedBy == nil`, `cancelled ~= true`, `toPlace == game.PlaceId`, and `now - issuedAt <= 90` (`MAX_AGE < ENVELOPE_TTL`), then stamp `consumedBy = game.JobId` with `CONSUMED_TTL = 600 s` (blocks replays).
4. Validate `env.v <= CONTRACT` and run strict per-purpose field validators (types, clamps, `hp == hp` NaN guard). Treat payload as **selection, not grant** (re-check owned abilities against the durable profile).
5. On missing/invalid envelope: hubs spawn at default; dungeons teleport back to lobby (never improvise a run).

## MemoryStoreService Structures Quotas Sharding and Errors

### Three Structures and Hard Limits (Oct 2026)

Global per experience, ephemeral, max TTL **`3,888,000 s` (`45` days)**. Studio MemoryStores are isolated from live automatically (unlike DataStores), but small user-scaled quotas throttle quickly.

- **`MemoryStoreQueue`** (`GetQueue(name, invisibilityTimeout?)`): Priority + FIFO; `1` partition; max **`1M` items / `100 MB`**; value `<= 32 KB`. `ReadAsync(count <= 100, allOrNothing, waitTimeout)` hides items (default `30 s`) until `RemoveAsync(readId)` (at-least-once delivery—consumers must be idempotent).
- **`MemoryStoreSortedMap`** (`GetSortedMap(name)`): Ordered by `sortKey` (number or string `<= 128` chars; sort precedence: numbers -> strings -> nil, tie-break by `key <= 128` chars); `1` partition; max **`1M` items / `100 MB`**; value `<= 32 KB`; `GetRangeAsync(dir, count <= 200, exclLower?, exclUpper?)` bounds `{ key, sortKey }`; atomic `UpdateAsync(key, fn, ttl)` returns `(val, sortKey)`.
- **`MemoryStoreHashMap`** (`GetHashMap(name)`): Unordered; **auto-partitioned** (no per-structure item/MB cap; best scaling for key lookups or scanning `> 1,000` keys); key `<= 128` chars, value `<= 32 KB`; `ListItemsAsync(count <= 200)`; `UpdateAsync(key, fn, ttl)`. Never stuff all data into 1 HashMap key (defeats partitioning).

### Quotas, RU Costs, Sharding, and Error Codes

- **Memory quota:** **`64 KB + 1.2 KB * users`** experience-wide (scales up immediately on join; shrinks only after an **8-day look-back**). At `1,000` CCU = `~1.2 MB` (never store player profiles in MemoryStore). On `TotalMemoryOverLimit`, growing writes fail while shrinks/deletes still succeed.
- **Request Units (RU):** **`1,000 + 120 * CCU` RU/min** experience-wide. Costs: most calls = `1` RU; `SortedMap:GetRangeAsync` = items returned (min `1`); `Queue:ReadAsync` = items returned + `1` per `2 s` waited; `HashMap:UpdateAsync` >= `2` RU; `HashMap:ListItemsAsync` = partitions scanned + items returned.
- **Hot safeguards (estimates):** `~30,000` RU/min per partition (ceiling for 1 Queue or SortedMap); HashMap hot key `~5,000` write / `~15,000` read RU/min; **`100,000` RU/min** per data structure (`DataStructureRequestsOverLimit`).
- **Extended Services (Oct 2026):** `$0.003` per `1M` requests, `$0.10` per GB-hour (ID-verified 18+ owner).
- **Sharding:** SortedMaps -> `Scores_0..N-1` by `userId % N` (merge top-N); Queues -> rotate add/read across N queues; HashMaps -> replicate hot read keys (`Weather_1..3`) routed by `JobId` hash.
- **Error statuses & emergency flush:** `TotalRequestsOverLimit`, `PartitionRequestsOverLimit`, `DataStructureRequestsOverLimit`, `TotalMemoryOverLimit`, `DataStructureMemoryOverLimit` (`100 MB`), `DataStructureItemsOverLimit` (`1M`), `ItemValueSizeTooLarge` (`> 32 KB`), `DataUpdateConflict`/`UpdateConflict` (backoff `2, 4, 8 s` + jitter; abort early in transform), `NoItemFound` (normal), `InvalidExpirationTime` (`0..3,888,000`), `UnpublishedPlace`, `InvalidClientAccess`. Emergency Open Cloud flush: `POST https://apis.roblox.com/cloud/v2/universes/{universeId}/memory-store:flush` (`scope=LIVE|TEST`, poll operation until `done`)—wipes ALL structures in scope.

## Server Lifecycle Shutdown Races and Teleport Deltas

### Server Identity, `CloseReason`, and Shutdown Races

- **Server identity:** `game.JobId` (empty in Studio), `game.PlaceVersion`, `game.PrivateServerId`.
- **All `Enum.CloseReason` values:** `Unknown`, `RobloxMaintenance`, `DeveloperShutdown`, `DeveloperUpdate`, `ServerEmpty`, `OutOfMemory`, `Moderation` (teleports are disabled during `Moderation` shutdowns).
- **`ServerEmpty` `BindToClose` race:** Multiple `BindToClose` callbacks run in parallel with a hard **`30 s`** ceiling. When the last player leaves, `PlayerRemoving` starts saving before `BindToClose` fires with `#Players:GetPlayers() == 0`. `BindToClose` MUST wait on **`remaining > 0 or PlayerData.inFlight() > 0`** up to `DEADLINE = 25 s` (`2 s` when `RunService:IsStudio()`).
- Expose `Lifecycle.closing = true` to reject new matches, trades, and purchase prompts; make saves serialized and idempotent between `PlayerRemoving` and `BindToClose`.
- **Custom soft-shutdown holding server** (only if custom routing/payouts are needed beyond Roblox automatic server migration): on `DeveloperUpdate`, teleport players with `TeleportOptions.ReservedServerId = HttpService:GenerateGUID(false)` and `{ softShutdown = true }`; holding server (`PrivateServerId ~= "" and PrivateServerOwnerId == 0`) waits `~8 s` then teleports back to public `game.PlaceId`.
- **Long-running server health:** Clear per-player tables on `PlayerRemoving`, attach lifetimes to spawned instances, TTL-sweep caches, schedule by absolute time (no wait drift), and log periodic uptime/RAM/player counts via `Stats`.

### TeleportService Deltas (Aug 2026)

- **Full deprecated list:** `Teleport`, `TeleportPartyAsync`, `TeleportToPlaceInstance`, `TeleportToPrivateServer`, `TeleportToSpawnByName` -> use server-only `TeleportAsync`. `TeleportService` does **not** work in Studio playtests.
- **Join & teleport data:** `TeleportService:GetLocalPlayerTeleportData()` is client-only with zero trust. Server reads `Player:GetJoinData()` fields: `TeleportData`, `Members`, `SourcePlaceId`, `SourceGameId`, `ReferredByPlayerId`, `LaunchData`, and `GameJoinContext`.
- **4-second `GetAsync` cache pitfall after hop:** Destination servers reading DataStores right after a teleport can hit cached reads unless using `DataStoreGetOptions.UseCache = false` and session locking.
- **Access Control settings:** Creator Dashboard `Access Control for Places` (`Fully open`, `Limited to same universe`, `Secure within universe only`), per-place `Direct Access Control` (only hides the website Join button—content still replicates before a server kick!), and Studio Security `Allow Third Party Teleports`. Keep test places in a separate private universe.
- **Teleport UX & scaling:** `TeleportService:SetTeleportGui(screenGui)` (scripts inside **do NOT run**; keep static/lightweight for phones) + `GetArrivingTeleportGui()` on arrival + `Player:RequestStreamAroundAsync`. Stay single-place until size/player count/server rules require splitting, and reuse reserved servers across rounds to amortize cold boot cost.

## ServerRestartScheduled TeleportAsync TeleportService and Teams

### `DataModel.ServerRestartScheduled`

- Use `ServerRestartScheduled` to enter a clean server drain state that other gameplay systems query, warn players, stop starting new long matches, and trigger early DataStore saves.
- **Do drain and migration work in `ServerRestartScheduled`, not `BindToClose`:** `ServerRestartScheduled` gives minutes of advance warning, whereas `BindToClose` enforces a hard **`30`-second** shutdown cap.

### `TeleportService` and `TeleportAsync`

- **Server-only:** `TeleportAsync` must run on the server—calling it from a `LocalScript` throws `"TeleportAsync called from Client"`. Clients only send a validated `RemoteEvent` request; never use legacy client-side `Teleport()`.
- **Studio limitation:** `TeleportService` does **not** work inside Studio playtests—publish to a live private experience to test teleports and shutdown migrations.
- **Retries and loading transitions:** Wrap `TeleportAsync` in `pcall` **and** connect `TeleportService.TeleportInitFailed` with bounded backoff retry. Call `TeleportService:SetTeleportGui` with a UI matching your place's loading screen for seamless transitions.
- **Keep parties together:** Passing players to `TeleportAsync` one by one splits friends across servers. Gather the party into one server first (remember a single `TeleportAsync` call only moves players currently connected to **this** server) and pass the entire group array in one call.
- **Modern reserved servers:** Avoid deprecated `ReserveServerAsync` + `ReservedServerAccessCode` / `ShouldReserveServer`; generate a unique `ReservedServerId = HttpService:GenerateGUID(false)` on `TeleportOptions` and teleport each party with `pcall` + retry.

### `Teams` Service vs Per-Match Attribute Teams

- `Teams` and `Player.Team` are **server-wide**—a player can belong to only one `Team` across the entire server.
  - Good fit: single-server roleplay jobs (`Team` with uniform, one job tool, and a `ProximityPrompt` job board) or whole-server team modes with unique colors.
  - Poor fit: multi-arena or overlapping round lobbies inside one server—store per-match team membership in **attributes** instead of the `Teams` service.
- Enforce friendly-fire rules centrally inside the shared server damage core rather than per-weapon scripts, and remember even player counts (`Team` balancing) are trivial while skill balancing requires rating data.
