---
title: Roblox DataStores reference
---

<!-- tldr:start -->
Production Roblox DataStoreService and save-architecture reference: pcall-guarded load/save lifecycle, non-yielding UpdateAsync, parallel BindToClose, exponential retry, JobId session locking, 2026 shared experience/Open Cloud rate budgets and storage limits (500 MB + 1 MB/lifetime user), DataStoreSetOptions metadata, schema version migration chains, and OrderedDataStore pagination.
<!-- tldr:end -->

## DataStore Lifecycle and Safe Writes

All DataStore methods make network requests and can fail. Wrap every call in `pcall` with bounded exponential backoff, track whether the initial load succeeded, and flush all active players in parallel on `game:BindToClose`:

```lua
--!strict
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local store = DataStoreService:GetDataStore("PlayerProfiles_v1")
local CURRENT_VERSION = 1

export type Profile = {
	version: number,
	coins: number,
	level: number,
	flags: { [string]: boolean },
}

local loadedProfiles: { [Player]: Profile } = {}

local function withRetry<T>(fn: () -> T, maxAttempts: number?): (boolean, T?)
	local attempts = maxAttempts or 3
	for i = 1, attempts do
		local ok, res = pcall(fn)
		if ok then
			return true, res
		end
		if i < attempts then
			task.wait(2 ^ i) -- 2s, 4s backoff
		end
	end
	return false, nil
end

local function makeDefault(): Profile
	return { version = CURRENT_VERSION, coins = 0, level = 1, flags = {} }
end

local function saveProfile(player: Player)
	local profile = loadedProfiles[player]
	if not profile then return end -- load failed or already cleaned; never overwrite with defaults

	local key = "Player_" .. tostring(player.UserId)
	local ok = withRetry(function()
		return store:UpdateAsync(key, function(_old)
			-- Callback MUST NOT yield (no task.wait or Async calls)
			return profile
		end)
	end)
	if not ok then
		warn(`Failed to save profile for {player.Name} ({player.UserId})`)
	end
end

Players.PlayerAdded:Connect(function(player: Player)
	local key = "Player_" .. tostring(player.UserId)
	local ok, raw = withRetry(function()
		return store:GetAsync(key)
	end)
	if not ok then
		warn(`Load failed for {player.Name}; session marked read-only`)
		player:SetAttribute("DataLoaded", false)
		return
	end
	loadedProfiles[player] = if type(raw) == "table" then raw :: Profile else makeDefault()
	player:SetAttribute("DataLoaded", true)
end)

Players.PlayerRemoving:Connect(function(player: Player)
	saveProfile(player)
	loadedProfiles[player] = nil
end)

game:BindToClose(function()
	local active = Players:GetPlayers()
	local pending = #active
	if pending == 0 then return end
	for _, player in active do
		task.spawn(function()
			saveProfile(player)
			pending -= 1
		end)
	end
	while pending > 0 do
		task.wait()
	end
end)
```

Use `IncrementAsync` (also `pcall`-wrapped) for atomic integer counters. Coalesce frequent state changes and save on a 60–120 s autosave loop plus leave/shutdown rather than on every currency change.

## Session Locking Budgets and Compliance

### Cross-Server Session Locking

During teleports or fast rejoins, two servers can briefly overlap for the same `UserId`. Prevent clobbered saves by stamping an ownership lock atomically inside `UpdateAsync`:

1. **Acquire on load:** In `UpdateAsync`, check `old.lock`. If unlocked—or if `os.time() - old.lock.time > LOCK_EXPIRY` (longer than the `BindToClose` window, e.g. `60`–`120 s`)—write `{ jobId = game.JobId, time = os.time() }` and return the data.
2. **Contention handling:** If another live server holds the lock, retry with backoff a few times, then either kick the player with a clean retry message or run read-only without saving.
3. **Release on leave:** Clear `lock = nil` inside the final `UpdateAsync` save. (For production projects, proven libraries like ProfileStore implement full session locking and edge-case recovery.)

### Metadata, Versioning, and Rollback

Regular `DataStore`s support `DataStoreSetOptions` metadata, `UserIds` tagging, and automatic version history (`OrderedDataStore` does not—its `DataStoreKeyInfo` is always `nil`):

```lua
local options = Instance.new("DataStoreSetOptions")
options:SetMetadata({ schema = 2 })
store:SetAsync(key, payload, { player.UserId }, options)

local value, keyInfo = store:GetAsync(key)
-- keyInfo.Version, keyInfo.CreatedTime, keyInfo.UpdatedTime, keyInfo:GetMetadata()
```

Re-supply `UserIds` and `DataStoreSetOptions` on **every** write or they are cleared. Recover bad writes with `ListVersionsAsync` and `GetVersionAsync`.

### Request Budgets, Storage Limits, and Compliance

- **Two-tier rate limits:** Roblox enforces both an **experience-level** per-minute budget (baseline `300/min` + per-CCU scaling; shared between game servers and Open Cloud APIs as of July 2026) and a **per-server** budget scaling with server player count. `UpdateAsync` consumes from **both** read and write budgets. Excess calls queue (~30 slots) then fail with error codes `301`–`306`. Tune or inspect budgets with `SetRateLimitForRequestType` and `GetRequestBudgetForRequestType`.
- **Caching:** `GetAsync` caches results briefly; immediate re-reads can return stale values unless caching is bypassed (which costs extra budget).
- **Game-level storage cap:** `500 MB + 1 MB × lifetime unique users`, counted on compressed latest key versions (old versions and deleted keys do not count).
- **Right to be Forgotten (RTBF):** Maintain a list of every DataStore and OrderedDataStore storing player data; delete via `RemoveAsync` (in-game or via Open Cloud with a secret external API key—never embed Open Cloud keys in places).

## Schema Versioning and Save Migration

Saves outlive the code that wrote them. Design schemas for forward evolution from day one:

- **Store authoritative plain data only:** Save JSON-serializable primitives (numbers, strings, booleans, plain arrays/maps)—never `Instance`s, functions, `Vector3`, or `CFrame` (encode vectors as `{ x, y, z }`). Store RNG seeds and base attributes rather than derived stats or generated worlds to prevent patch desync.
- **Stamp a monotonic integer `version`:** Refuse saves with `version > CURRENT_VERSION` (from a newer server build) rather than corrupting unknown fields.
- **Pure sequential migrations (`vN -> vN+1`):** Never remove old migration steps; chain them in order and validate the resulting table before applying it to gameplay:

```lua
--!strict
local CURRENT_VERSION = 3

local MIGRATIONS: { [number]: ({ [string]: any }) -> { [string]: any } } = {
	[1] = function(d)
		-- Convert array of completed quests to lookup set
		local map: { [string]: boolean } = {}
		if type(d.completedQuests) == "table" then
			for _, id in d.completedQuests do
				if type(id) == "string" then map[id] = true end
			end
		end
		d.completedQuests = nil
		d.questFlags = map
		return d
	end,
	[2] = function(d)
		d.settings = d.settings or { musicVol = 0.7, reducedShake = false }
		return d
	end,
}

local function migrateAndValidate(raw: { [string]: any }): (boolean, { [string]: any }?)
	local v = if type(raw.version) == "number" then raw.version else 1
	if v > CURRENT_VERSION then
		return false, nil -- newer schema than this server understands
	end
	while v < CURRENT_VERSION do
		local step = MIGRATIONS[v]
		if not step then return false, nil end
		raw = step(raw)
		v += 1
		raw.version = v
	end
	-- Validate required types, finite ranges (x == x), and valid item/quest IDs
	if type(raw.coins) ~= "number" or raw.coins ~= raw.coins or raw.coins < 0 then
		raw.coins = 0
	end
	return true, raw
end
```

Keep test fixtures of real profiles from every shipped schema version and run them through `migrateAndValidate` before releasing updates. For games with multiple save slots or autosaves, keep autosave in a separate sub-key so it never overwrites a manual slot.

## OrderedDataStore Leaderboards

Use `GetOrderedDataStore` for globally sorted integer rankings (coins, wins, best times):

```lua
--!strict
local DataStoreService = game:GetService("DataStoreService")
local coinBoard = DataStoreService:GetOrderedDataStore("GlobalCoins_v1")

local function recordScore(userId: number, score: number)
	local intScore = math.max(0, math.floor(score))
	pcall(function()
		coinBoard:SetAsync("Player_" .. tostring(userId), intScore)
	end)
end

local function fetchTopEntries(pageSize: number, maxPages: number)
	local ok, pages = pcall(function()
		return coinBoard:GetSortedAsync(false, pageSize) -- ascending = false -> highest first
	end)
	if not ok or not pages then return {} end

	local results = {}
	local pageNum = 0
	while true do
		pageNum += 1
		for _, entry in pages:GetCurrentPage() do
			table.insert(results, { key = entry.key, value = entry.value })
		end
		if pages.IsFinished or pageNum >= maxPages then break end
		local advOk = pcall(function()
			pages:AdvanceToNextPageAsync()
		end)
		if not advOk then break end
	end
	return results
end
```

Write leaderboard scores periodically or on leave (never per frame) and cache fetched pages across all players in the server (refreshing every 60–120 s) to conserve request budgets.

## DataStore Quotas 4s Cache Error Codes and UpdateAsync

### Exact Limits, Throughput, and Budgets (Oct 2026)

- **Sizes & storage:** Store name `<= 50` chars, scope `<= 50` chars (legacy—prefer key prefixes like `User_123/Profile` + `ListKeysAsync(prefix)`), key `<= 50` chars, value `<= 4,194,304` UTF-8 serialized chars (`4 MB`; raw non-UTF-8 binary fails). Metadata: key `<= 50`, value `<= 250`, total `<= 300` chars. Storage cap: **`500 MB + 1 MB * lifetime users`** (compressed latest versions only; do not pre-compress). Extended Services overage: `$0.12/GB-month`, `$0.08/1M` get, `$0.80/1M` set.
- **Per-key rolling 60 s throughput (all servers + Open Cloud):** Read **`25 MB/min`**, Write **`4 MB/min`**, each request rounded **up to the next KB** (`800 B + 1.2 KB = 3 KB`). The old "1 write / 6 s" rule is obsolete—throughput governs, though debouncing writes (`>= 2 s`, typical `8 s`) prevents hot-key throttling.
- **Experience-wide budgets (shared with Open Cloud, req/min):** Standard & Ordered identical: Read `300 + 40*CCU`, Write `300 + 20*CCU`, List `300 + 2*CCU`, Remove `300 + 40*CCU`.
- **Per-server defaults (req/min):** Standard Read/Write/Remove `60 + 40*players`, List `5 + 2*players`. Ordered Read `60 + 40*players`, Write/Remove **`30 + 5*players`**, List `5 + 2*players`. New `Enum.DataStoreRequestType`: `StandardRead/Write/List/Remove`, `OrderedRead/Write/List/Remove` (lower defaults at boot via `SetRateLimitForRequestType`). Four throttle queues (`30` slots each); overflow throws `301–306`.
- **4-second local `GetAsync` cache:** Cached per `DataStore` object for `4 s` (hits cost 0 budget; `SetAsync`/`UpdateAsync` refresh cache). Two objects with different scope flags (e.g. `AllScopes`) have separate caches. Bypass with `DataStoreGetOptions.UseCache = false` (mandatory for post-save verification and post-teleport reads).
- **Versioning & `OrderedDataStore` deltas:** First write per key per UTC hour creates a 30-day backup; `RemoveAsync` tombstones purge after 30 days. `GetVersionAtTimeAsync(key, ms)` caps `10 min` in future. `RemoveVersionAsync` and `OnUpdate` are **deprecated**. `OrderedDataStore` has no versions/metadata and is the **only** store supporting `BatchGetAsync(keys)` (max `100` keys; 1 read/key). For big-number boards, encode integers via `math.floor(math.log10(x) * 1e6)` (`decode = 10 ^ (score / 1e6)`); on outage fall back to ranking the current server.

### `UpdateAsync` Contract and Error Classification

- Transform receives `(currentValue, keyInfo)` (`keyInfo == nil` if new) and returns `(newValue, userIds, metadata)`—a bare `return newValue` clears `userIds` and `metadata`! Return `nil` to cancel cleanly. Transform **cannot yield** and **may re-run on conflict** (reset outer flags at top; never mutate live profile tables inside it). Failed write error != unapplied (backend may still have committed).
- **Permanent errors (never retry):** `101`/`102` (bad key), `103`/`104` (bad value/UTF-8/mixed table), `105` (`> 4 MB`), `106`/`107` (ordered args), `403` (Studio API off), `509` (personal RCC blocked), `511`/`512`/`513` (bad metadata/userIds).
- **Transient errors (retry w/ backoff + `0.5–1.5x` jitter):** `301–306` (`*Throttle`), `502`, other `5xx`. Shutdown late calls: `401`/`402`.

## Fencing-Token Session Locking BindToClose and Libraries

### Fencing Tokens vs Version-Only Guards

Version-only checks fail when two servers both load v7 or when an unknown-outcome write commits v8 on the backend, making the server reject its own write.

- Store `{ Token = HttpService:GenerateGUID(false), JobId, PlaceId, ExpiresAt = os.time() + LEASE_SECONDS, Studio = IS_STUDIO or nil }` in `record.Session` and verify+write atomically inside the **same `UpdateAsync`**. Never use `os.clock()` across servers; keep `LEASE_SECONDS >= 30` to absorb clock skew.
- **Expired-but-still-ours rule:** On save, if `old.Session.Token == profile.Token`, allow the write even past `ExpiresAt` (outage recovery) and set `writtenVersion = math.max(old.SaveVersion, profile.SaveVersion) + 1`. On token mismatch, set `profile.State = "lost"` (terminal—block purchases, never silently reclaim).
- **Autosave, `saveSoon`, and serialization:** Clamp autosave `<= math.floor(LeaseSeconds / 3)` (e.g. `30 s` for `90 s` lease), staggered per player (`math.random() * interval` + `0–5 s` jitter). Debounce high-value saves (`saveSoon`) to `math.max(2, 8 - sinceLastSave)` s. Serialize concurrent saves (`while profile.Saving do task.wait(0.1) end`), **`deepCopy(profile.Data)` before yielding**, and call `releaseUnsaved(key, token)` if schema migration fails after acquiring the lease.
- **`ServerEmpty` `BindToClose` race:** When the last player leaves, `PlayerRemoving` starts saving before `BindToClose` fires with `#Players:GetPlayers() == 0`. Share an `inFlight` counter: `BindToClose(function(reason: Enum.CloseReason))` spawns parallel saves for remaining players, waits `0.5 s` for `PlayerRemoving` to register, then waits until `inFlight == 0` or `25 s` (of `30 s` cap; `<= 1 s` in Studio). Skip non-critical stores on shutdown.

### 90-Second Studio Trap, Single-Owner Bridge, and Profile Libraries

- Stopping Studio Play skips/cuts `BindToClose`, leaving an unexpired lease. Fix by: (1) stamping `Studio = true` on Studio leases and allowing `IS_STUDIO and held.Studio == true` takeover (live servers never honor it); (2) reading a Studio-only `ServerStorage` attribute `TestProfileKey` (`TEST_<name>_<uid>`) or isolating via `"PlayerData_v1_STUDIO"` store so Studio API access never corrupts live saves.
- **Single-owner `Profiles` bridge:** Expose only `canMutate(player)`, synchronous `mutate(player, fn)`, `waitReady(player, timeout?)`, and `saveSoon(player)`; reconcile missing template fields recursively only when `typeof(default) == "table" and next(default) ~= nil` (protects empty player inventories).
- **Libraries (Oct 2026):** **ProfileStore** (loleris, supersedes ProfileService: `StartSessionAsync`, `Reconcile`, `AddUserId`, `EndSession`, `IsActive`, `OnSessionEnd`, `MessageAsync`, `.Mock`, `SetConstant`); Roblox `SessionLockedDataStoreWrapper` (reference sample only); **DataStore2** (legacy—avoid for new projects).

## Data Loss Prevention Snapshots and Recovery Runbook

- **Strict load states:** Return explicit `"new" | "loaded" | "failed" | "locked"`. Treat a player as `"new"` ONLY when `pcall` succeeded and returned `nil`. Block all saves and purchase prompts while `DataLoadFailed` or `SaveBlocked = "stale"`.
- **Pre-write corruption validator:** Run on the deep-copied snapshot before `UpdateAsync`: reject `NaN`/`±inf`/negative currencies, missing required tables, or sudden catastrophic inventory drops (e.g. `#before >= 20 and #after < before * 0.2`, allowlisting explicit "sell all"). On failure, skip write, keep last good stored version intact, and alert telemetry.
- **Lease-aware per-key restore (`GetVersionAtTimeAsync`):** Perform restores via `UpdateAsync`: abort if `current.Session.ExpiresAt > os.time()` (kick online player first), clear `restored.Session = nil`, bump `SaveVersion = math.max(restored.SaveVersion, current.SaveVersion) + 1`, stamp `RestoredFrom = { at, versionTime }`, and preserve `keyInfo:GetUserIds()` / `GetMetadata()`. Browse versions with `ListVersionsAsync(key, Descending, minMs, maxMs, pageSize)` + `GetVersionAsync`. Note: reverting in Creator Hub Data Stores Manager writes a new version with the old `Session` table—only use while player is offline. Rebuild `OrderedDataStore`s from profiles (no version history).
- **Pre-release snapshots & bulk restore:** Call Open Cloud `SnapshotDataStores` (**1/day**) right before publishing any data-logic release so the release hour's UTC-hourly backup cannot be overwritten by corrupt writes. For bulk restores, use Open Cloud / Roblox's **Data Stores Batch Processor** (rate-limited against shared experience budget, skipping live leases).
- **Observability & 8-step incident runbook:** Creator Hub Data Stores monitor has 30-day history (`~3 min` lag). Track custom counters for load (`new`/`loaded`/`failed`/`locked`) and save (`saved`/`error`/`lost`/`invalid`). Runbook: (1) confirm via telemetry/dashboard -> (2) disable saves or rollback + migrate servers -> (3) snapshot if not taken today -> (4) scope time window & keys -> (5) dry-run restore on copied key -> (6) restore offline first, kick online then restore -> (7) verify with `UseCache = false` -> (8) post-mortem.

## Schema Serialization MinReader and Worked Migrations

### JSON Serialization Traps and Profile Size Discipline

- **Traps:** `inf`/`nan` emit invalid JSON (Open Cloud returns tagged objects `{"m":null,"t":"numeric","v":"inf"}`); sparse arrays truncate or stringify indices; **mixed array + string keys drop string keys silently**; non-`1..n` numeric keys stringify (`t[5]` -> `t["5"]`); `{}` encodes as `[]`; `buffer` base64-encodes up to `50 MiB`. Engine types (`Vector3`, `CFrame`, `Color3`, `EnumItem`, `UDim2`, `Instance`) throw `103`/`104`—encode explicitly (`Vector3` -> `{X,Y,Z}`, `CFrame` -> 12 `GetComponents()` exact, `Color3:ToHex()`, `EnumItem.Name`).
- **Size & identity:** Store facts (`Id`), not derived stats; give every unique item a persistent `Uid = HttpService:GenerateGUID(false)` (never index equips/trades by array position). Keep profiles **`< 100 KB`** (at `4 MB/min` per-key write cap, a `1 MB` profile caps at ~4 saves/min). When wiping via store rename (`Game_v5` -> `Game_v6`), **never rename** Receipts, GiftIntent, or Settings stores, and include old stores in RTBF templates.

### Rollback-Safe `Schema` + `MinReader` (Expand / Switch / Contract)

A single `Schema` check locks players out after a rollback. Split `Schema` (writer version) and `MinReader` (oldest compatible server), mutate loaded tables **in place** (preserving unknown fields), and never lower `Schema`/`MinReader` when older servers save compatible newer saves:

```lua
--!strict
local CURRENT_SCHEMA, MIN_READER_FOR_CURRENT = 10, 9
local function canRead(d: { [string]: any }): (boolean, string?)
	local written = tonumber(d.Schema) or 1
	if written <= CURRENT_SCHEMA then return true end
	local minReader = tonumber(d.MinReader) or written
	if minReader <= CURRENT_SCHEMA then return true end
	return false, `needs reader >= {minReader}, server is {CURRENT_SCHEMA}`
end
```

For destructive schema changes use 3 releases: **N+1 (expand)** writes new + keeps old synced, reads new-or-old (`MinReader` unchanged) -> **N+2 (switch)** reads new only, still writes old -> **N+3 (contract)** stops writing old, deletes it (`MinReader` raised to `N+2`).

### Seven Worked Migration Patterns

Keep every migration pure, non-yielding, total, and recorded in a bounded `MigrationLog`:
1. **Currency revaluation:** Gate on `Schema`, **never `os.time()`** (late returners still need it); refund in-flight escrow in old units first; never shrink paid currency.
2. **Key split (e.g. Settings out of Profile):** Copy first, delete in a later release; fall back to legacy field ONLY when new-key `GetAsync` succeeded with `nil` (never on `pcall` error); register new RTBF template first.
3. **Inventory stacking:** Collapse only **pristine** items (no level/stars/mutation/lock/favorite AND unequipped) so equip `Uid`s stay intact; pay out or mailbox cap overflows.
4. **ID remaps & removals:** Validate `IdRemap` at boot asserting every target exists and **no target is also a source** (no chains -> guaranteed idempotent); merge stacks by summing; compensate removed (`false`) items.
5. **Per-load sanitizers (post-bug/exploit):** Run idempotently on every load after `Schema.migrate`—clamp `NaN`/`<0`/`inf`, and for duplicate `Uid`s inside one profile **flag (`it.DupOf = it.Uid`) + mint a fresh GUID rather than deleting** so support handles clawbacks.
6. **Non-profile stores:** Lazy profile migrations miss `OrderedDataStore`s (new board + backfill), cross-player mailboxes (remap on read), and Open Cloud analytics.
7. **Automated proof:** Assert `migrate(migrate(x)) == migrate(x)` and reject `Schema = Current + 1` on anonymized historical fixtures.

## ProcessReceipt Gift Ledgers and Serial-Numbered Limiteds

### Exact `ProcessReceipt` Contract and Handler Pipeline (Oct 2026)

- One server callback handles all Developer Products (if unset, receipts auto-acknowledge and are lost). Fires on purchase, prompt, and **player join** for unresolved purchases. **No time-based retry** (`NotProcessedYet` retries only on rejoin or next purchase), **no timeout** (safe to wait for profile load), **can run concurrently on 2 servers** if player hops, lost acks re-deliver the same `PurchaseId`, pending receipts arrive in non-deterministic order, and unresolved purchases are **not** auto-refunded on escrow expiry.
- `receiptInfo` includes `PurchaseId`, `PlayerId`, `ProductId`, `PlaceIdWherePurchased`, `CurrencySpent`, `CurrencyType`, `ProductPurchaseChannel` (`InExperience`, `ExperienceDetailsPage`, `AdReward`, `CommerceProduct`).
- **Safe handler flow:** (1) Verify `ProductId` in `GRANTS` -> (2) `Profiles.waitReady(player, 60)`; return `NotProcessedYet` if `not canMutate` -> (3) inside one non-yielding `Profiles.mutate`, skip grant if `hasReceipt(data, purchaseId)` (handles recorded-in-memory/unsaved retry), else grant + append `purchaseId` (cap newest `100`) -> (4) force synchronous `saveNow(player)` (up to 3 retries; stop on `"lost"`) -> (5) only after save succeeds, run one-off side effects (analytics, spend leaderboard `CurrencySpent`) gated by `applied == true`, and return `PurchaseGranted`.
- **Refused grants, Passes, Refunds:** Use overflow/mailbox so valid purchases never get stuck in `NotProcessedYet`; guard once-only packs before prompting. For Game Passes, treat `UserOwnsGamePassAsync` failure as unknown (never unowned). Handle **Transaction Refunded** webhooks (Dev Products, Passes, Private Servers, Paid Access; not subscriptions) via lease-aware support clawbacks.

### Two-Layer Cross-Profile Gift Ledger

Single-profile locks cannot cover buyer + recipient. Use a `PurchaseId`-keyed ledger + buyer `GiftIntent` store (survives cross-server receipt delivery):
1. `UpdateAsync(purchaseId)` claims `{ R = recipientUserId, product, at }` (or reads existing so retries pay the same recipient); if `Done`, return `PurchaseGranted`.
2. If recipient is online here, grant + record `purchaseId` in recipient's profile and save.
3. If recipient left, fresh-read recipient's saved profile (`UseCache = false`) for `purchaseId` -> if present, mark `Done` and ack; else after a grace period, atomically **re-point** the ledger to the buyer (precondition: still points to recipient and not `Done`) before granting the buyer.
4. Mark ledger `Done` best-effort. Never rename Receipts or GiftIntent stores across wipes.

### Serial-Numbered Limited Items (Atomic Counters)

`IncrementAsync` cannot enforce supply caps and `MemoryStore` is volatile (use it only to mirror remaining counts). Use 3 key tiers:
- `Limited/counter:<id>` = `{ issued, supply, mints = { [mintId] = serial } }` (prune lowest serials past `MINT_WINDOW = 200`).
- `Limited/serial:<id>:<n>` = `{ owner, mintId, mintedAt, history, burned? }` (**ownership source of truth**).
- Player profile `inventory.limiteds` (cache).

**4-step idempotent mint:** (1) `claimSerial` `UpdateAsync` on counter (returns existing serial if `mints[mintId]` found, `nil` if `issued >= supply`, else increments, prunes `> 200`, preserves `userIds`/`metadata`) -> (2) `UpdateAsync("serial:<id>:<n>")` creates if absent, accepts same `mintId`, alerts & aborts on different `mintId` -> (3) add `{ item, serial }` to session-locked profile & save -> (4) return `PurchaseGranted`. Shard supply slices (`counter:<id>:<shard>`) for hot drops. Transfers update the serial record asserting `old.owner == fromUserId`; burns set `burned = true` (never reissue). Audit `1..issued` offline via Open Cloud.

## Dupe-Proof Same-Server Trading Systems

### Scope, State Machine, and Anti-Scam Locks

- Avoid trading premium currency (RMT magnet + regional price arbitrage). Safest viable scope: same-server, both online, item-for-item (+ optional soft currency). Cross-server trading requires async escrow/mailbox.
- **Server-owned state machine:** `Invited -> Open -> (both Ready) -> Countdown (3–5 s) -> (both Confirm) -> Committing -> Done` (any edit/error/leave/timeout before `Committing` -> `Cancelled`). Clients send intents only (`add/remove Uid`, `ready`, `confirm` with `Version`). Every offer edit bumps `trade.Version`, clears both `Ready`/`Confirmed`, and cancels `Countdown` (eliminates last-frame swap scams).
- **Trade lock:** Stamp `item.TradeBusy = trade.Id` (not bare `true`, so stale locks clear cleanly on load when the trade is inactive) and route ALL item consumers (sell, fuse, salvage, equip-consume) through one inventory helper rejecting `TradeBusy`.
- **Non-yielding commit:** Re-validate every `Uid` from live profiles, verify post-swap inventory capacity (`count - #give + #get <= cap`), and swap synchronously **preserving each item's original `Uid`** across owners.

### Four-Step Write-Ahead Commit and Roll-Forward Recovery

1. **Hint:** Append `tradeId` to `PendingTrades` in both profiles and save both; if either fails, cancel (nothing moved).
2. **Decide (single atomic commit point):** Single-key `UpdateAsync` on `TradeLog/<tradeId>` writing `{ S = "C", A, B, fromA = fullItems, fromB = fullItems, t }`.
3. **Apply:** Swap in memory and save both profiles immediately (block `PlayerRemoving` lease release while commit holds profile; `BindToClose` cancels open trades and lets committing trades finish).
4. **Close:** Remove `tradeId` from `PendingTrades` and mark `TradeLog` `S = "D"` (best-effort; batch into autosave at high load).
- **Load-time roll-forward (`recoverTrades`):** For each `tradeId` in `PendingTrades` not in bounded `Recent.Trades` (`50`): read `TradeLog` (use `UpdateAsync` returning `nil` on immediate retry to bypass 4 s cache). On read failure -> keep hint and lock. If `nil` -> never decided, clear `TradeBusy`. If committed -> idempotently remove `give` `Uid`s, insert missing `get` items, and record `tradeId`. Never roll back a committed trade. Expire done `TradeLog` records after weeks (cross-player personal data).

### Three Fail-Closed Compliance Gates and Dupe Detection

1. **Paid-item trading:** Check `PolicyService:GetPolicyInfoForPlayerAsync(player).IsPaidItemTradingAllowed` (error/missing -> block). Stamp `Paid = true` at grant time (treat unknown legacy items as paid).
2. **Regional price levels:** Call `MarketplaceService:GetUsersPriceLevelsAsync`—allow paid-item trades only on equal levels and gifts only when `sender >= recipient`.
3. **Alt-account friction:** Gate trading by progression/account age/playtime and daily receive caps from young accounts.
- Run offline Open Cloud scans mapping `Uid -> owners` (admin re-grants must always mint fresh `Uid`s), alert on rare-item supply spikes vs `rolls * odds`, flash changed tiles in UI, disable confirm during countdown, and keep a 20-entry trade receipt history.

## Player Privacy RTBF Templates and Deletion Webhooks

### Scope, Three Channels, and Deletion Templates (Oct 2026)

Any key or record holding a `UserId` (profiles, leaderboards, gift/trade ledgers, bug reports, external analytics/DBs) is personal data. Roblox sends Right-to-be-Forgotten (RTBF) notices via 3 channels: (1) daily Creator inbox message (confirm within **30 days**), (2) **Automated Data Store Deletion Templates** (preferred for DataStores), and (3) **Right to Erasure Webhook** (for custom/shared/external stores). For group games, **only the group owner** receives requests and configures webhooks.

- **Deletion templates:** Up to **`100` templates/game**; token is **case-sensitive `{UserId}`** (`{userId}` rejected). Supports Standard Data Store (whole store), Standard Key, and Ordered Key templates (`scope_pattern` defaults `"global"`).
- **Template-friendly key rule:** Use static patterns (`User_{UserId}`, `u_{UserId}`). Variable keys (`TEST_{name}_{UserId}`), period-per-store names (`LB_Week_{N}` unless templated or deleted), `PurchaseId`-keyed records, and multi-user shared keys (guilds, trade logs) cannot match templates—erase those via webhook or expire/delete old stores. Include legacy `_vN` stores after wipes.
- Programmable via Open Cloud Configs API (`https://apis.roblox.com/creator-configs-public-api/v1/configs/universes/$UNIVERSE_ID/repositories/DataStoresConfig`, key `user_data_templates`): `PUT /draft:overwrite` -> `GET /draft` -> `POST /publish {"deploymentStrategy":"Immediate"}` -> `GET /full`. Test end-to-end with a dummy account on a test game.

### Webhook Verification and Per-Store Deletion Semantics

- **Webhook:** Payload `{ NotificationId, EventType: "RightToErasureRequest", EventTime, EventPayload: { UserId, GameIds } }`, retried **5 times**. Verify `roblox-signature` (`t=...,v1=...`) via HMAC-SHA256 over `${t}.${rawBody}` (base64 digest) using timing-safe comparison and a replay window (`Math.abs(Date.now()/1000 - Number(t)) <= maxAgeSeconds`), and only touch universes matching `GameIds`.
- **What "delete" actually leaves:**
  - *Standard DataStore key (`RemoveAsync` / Delete Entry):* Writes a tombstone; older versions remain readable until expiry, permanently purged after **30 days**.
  - *OrderedDataStore key (`RemoveAsync`):* Deleted permanently immediately (no versions).
  - *Whole standard DataStore:* Inaccessible immediately; restorable for **30 days**, then permanently purged.
  - *MemoryStore:* Removed immediately or expires at TTL (max **45 days**).
  - *Shared records (guilds, trade logs, gift ledgers):* Rewrite record stripping the erased `UserId`—minimize long-term cross-user ID storage and always pass `userIds` metadata when writing standard keys.

## Sharded Atomic Counters and Supply Cap Limits

### Sharded Global Counters with `IncrementAsync`

`IncrementAsync` (on `GlobalDataStore` and `MemoryStoreDistributedCounter`) is atomic per key on **integer** values only. Like `SetAsync` and `UpdateAsync`, the first `IncrementAsync` write to a key in each UTC hour creates a versioned backup.

When tracking high-volume global metrics across many servers (such as total eggs hatched), writing one hot key hits per-key throughput ceilings. Shard the counter across `N` keys chosen by a hash of `game.JobId` and flush accumulated local deltas on a jittered interval:

```lua
--!strict
local DataStoreService = game:GetService("DataStoreService")
local SHARD_COUNT = 8
local store = DataStoreService:GetDataStore("GlobalStats_v1")

local function pickShardKey(prefix: string): string
	local hash = 0
	for i = 1, #game.JobId do
		hash = (hash * 31 + string.byte(game.JobId, i)) % SHARD_COUNT
	end
	return `{prefix}_{hash}`
end

local pendingDelta = 0
local shardKey = pickShardKey("Hatched")

local function flushCounter()
	if pendingDelta == 0 then return end
	local delta = pendingDelta
	pendingDelta = 0
	local ok = pcall(function()
		store:IncrementAsync(shardKey, delta)
	end)
	if not ok then
		pendingDelta += delta -- restore on transient failure
	end
end
```

Flush roughly every `60 s` (with random jitter) and sum `Hatched_0..Hatched_7` on read.

### When Not to Use `IncrementAsync`

- **Supply caps and serial-numbered limiteds:** `IncrementAsync` is atomic, but it **cannot enforce a maximum supply cap** or attach buyer metadata in the same transaction. Use `UpdateAsync` whenever you must check `count < maxSupply`, increment, and record ownership atomically in one step.

## DataStore Safety Audit Checklist and Disputed Quotas

Audit or build every persistence layer against three non-negotiable guarantees: (1) at most one server owns a player's profile at a time, (2) a failed load can never save over real data, and (3) every purchase or grant commits at most once.

### Audit Procedure via Studio MCP

1. **Enforce a single writer.** Run `script_grep` across the project for `GetDataStore`, `SetAsync`, `UpdateAsync`, `IncrementAsync`, and `RemoveAsync`. Exactly one server module may write player profiles. Flag any admin tool, support tool, trading handler, or gift handler that writes player keys directly instead of routing through the locked profile module. Ban `SetAsync` on player profile keys.
2. **Wrap every call with bounded retry.** Confirm every DataStore call runs inside `pcall` with bounded exponential backoff plus jitter, skips retries on permanent errors, never retries throttled calls in a tight loop, and checks `GetRequestBudgetForRequestType` before non-urgent bursts.
3. **Inspect `UpdateAsync` lease and fencing.** Never use `GetAsync` followed by `SetAsync`. Inside a single non-yielding `UpdateAsync` transform:
   - Read the lease (`ownerJobId`, `sessionToken`, `ExpiresAt` from `os.time()`).
   - Refuse the write if another live session holds an unexpired lease.
   - Write the updated profile and renew the lease in the same transform.
   - Fence every subsequent save with the per-session token so a server that loses its lease stops writing immediately.
   - Avoid leases shorter than ~`30 s` due to clock skew. Reference configuration: **`90 s` lease**, renewed every **`30 s`**, with **`6` claim attempts over `7.5 s`** before aborting.
   - Always pass `keyInfo:GetUserIds()` and `keyInfo:GetMetadata()` back from the `UpdateAsync` transform; omitting them wipes existing user IDs and metadata on save.
4. **Verify three distinct load outcomes.** Load must return `ready`, `locked`, or `failed`. Treat a player as new **only** when the read succeeds and returns `nil`—never when `pcall` errors. Profiles that did not reach `ready` must have **no save path at all** (kick with a clear message or allow read-only defaults that never persist).
5. **Audit autosave, leave, and `BindToClose`.**
   - Clamp the autosave interval strictly shorter than the lease—at most **`lease / 3`** (e.g., `120 s` clamped to `lease / 3`).
   - Stagger autosave timers per player and gate writes behind a dirty flag (never save on every coin pickup).
   - Save immediately with lease release on `PlayerRemoving` with no yield before the write.
   - In `BindToClose`, save all active players in parallel with a deadline and wait for in-flight leave-saves (Roblox allows at most **`30 s`** on shutdown). Do not hold `BindToClose` open in Studio (`RunService:IsStudio()`), or every Stop takes ~`25 s` and Studio Stop is not a valid shutdown-save test.
6. **Verify schema versioning and serialization hygiene.**
   - Store a `Schema` integer on every profile against `CURRENT_SCHEMA` in code.
   - Keep migration steps ordered, deterministic, non-yielding, and immutable after release; refuse to load a profile with `Schema > CURRENT_SCHEMA` so rolling updates or rollbacks never strip new fields.
   - Reconcile additive defaults by deep-copying a per-player template (never share one `DEFAULT` table across players).
   - Convert `Vector3`/`CFrame` at the boundary, store enums by name, keep arrays dense, reject `NaN`/infinity, identify items by stable unique IDs (never equip by array index), cap growing lists, and monitor serialized size with `#HttpService:JSONEncode(profile)` against the **`4,194,304`-character** per-key cap.
7. **Audit `ProcessReceipt` idempotency.** Confirm exactly one `ProcessReceipt` callback exists in the codebase. Wait for the profile to load (return `NotProcessedYet` if it cannot save), commit the grant and `PurchaseId` together in the same key and same write, return `PurchaseGranted` only after the save confirms, keep a bounded receipt list that survives player resets, fire announcements/analytics once after the durable save, and route cross-profile gifts through a ledger claimed with `UpdateAsync`.
8. **Isolate Studio and plan recovery.** Either keep Studio API access disabled on the live experience or route Studio to test keys/stores so fuzzers and migration tests never touch live player data. Take a DataStore snapshot before any release touching persistence code. Remember superseded key versions expire after **30 days**. Never restore via `SetAsync` while a player is online—restores must respect leases—and verify saves with an uncached read (`DataStoreGetOptions.UseCache = false`).

### Disputed Quota Figures (Design Under Both)

Two Roblox documentation details conflict across pages as of October 2026: (1) experience-wide write budget base (`300` vs `250` plus a per-CCU increment; per-server budget is `60 + 40 * players` per minute), and (2) the older "one write per key every `6 s`" rule versus the newer ~`4 MB/min` per-key write throughput cap. Design autosave intervals and burst caps with headroom beneath both limits.

## Idempotent Ledgers and Rolling-Update Safety

### Idempotency for `ProcessReceipt` and Claims

`MarketplaceService.ProcessReceipt` retries across crashes and rejoins until your handler returns `Enum.ProductPurchaseDecision.PurchaseGranted`. Guarantee every grant executes at most once using `receiptInfo.PurchaseId` (and synthesize stable keys for non-IAP claims such as `"daily:" .. day`, `"code:" .. code`, `"quest:" .. id`):
- **Store the dedup ledger inside the same player profile save** — never in a separate DataStore key (which can split-brain if one write fails).
- **Check and mark in one non-yielding block** before any async work so concurrent callbacks cannot double-grant.
- **Return `PurchaseGranted` only after durable save** (or commit into a verified session-locked profile that flushes on leave/`BindToClose`).
- **Bound and prune the ledger** (e.g., cap to recent N receipt IDs or expire old daily keys) so the profile never drifts toward the `4 MB` DataStore key ceiling or slows loads.

### Rolling-Update Forward-Version Guard

Because DataStores have no batch migration, migrations run on load forever and rolling updates briefly mix old and new servers. Never edit a shipped migration step (append a `v + 1` repair instead), keep structural migrations separate from default-field reconciliation, and **refuse to overwrite saves from a newer schema**:

```lua
--!strict
if data.Version > CURRENT_VERSION then
	-- Older server loaded a profile written by a newer release: stay read-only or kick cleanly
	error(("Unsupported future save version %d > %d"):format(data.Version, CURRENT_VERSION))
end
```

## Profile Guarantees Safe Player Reset and Weekly Leaderboards

### Profile Record Guarantees and Serialization Safety

Structure every player record so permanent purchase proof survives data resets and migrations:

```lua
{
	Schema = 3,
	Data = { ... }, -- gameplay slices (resettable/migratable)
	Meta = { Created = t, Receipts = {}, ReceiptOrder = {}, PurchaseLog = {} }, -- NEVER wiped on reset
	Session = { Token = guid, JobId = game.JobId, PlaceId = game.PlaceId, ExpiresAt = t + 90 },
}
```

- **Session lock & retry discipline:** `90 s` lease, `30 s` staggered dirty-gated autosave (`<= lease / 3`; leases `< 30 s` risk clock-skew collisions), `6` locked retries x `1.5 s` (`~7.5 s`). Same-server rejoin waits for its own release save. Retry throttle/server errors (`3xx`/`5xx`); never retry permanent errors (`1xx`/`4xx`).
- **Durability guards:** Deep-copy the snapshot BEFORE yielding; run `findUnsavable` rejecting `NaN`, `±inf`, `Instance`, `Vector3`, non-string/number keys, mixed array/dict tables, and holed arrays. Warn at **`> 75%`** of the `4,194,304`-byte DataStore entry cap. Attach `UserId` and preserve `keyInfo:GetMetadata()` for GDPR tooling. Fire a synchronous `Releasing` hook before the final save. Parallel `BindToClose` deadline: `26 s` live, `3 s` in Studio. Always isolate Studio keys (`<storeName>_STUDIO`).

### Resetting One Player's Data Safely

Never wipe a player's save by overwriting with `{}` or while they are online (the live server's autosave/leave write immediately resurrects old data):

1. **Audit every store & legacy read path:** Run `script_grep` for `GetDataStore(`, `GetOrderedDataStore(`, key formats, AND legacy migration read paths (otherwise a fresh join reads the old store and resurrects wiped progress). Remember Studio with API Services hits **live** DataStores unless suffixed.
2. **Evict from live servers:** Broadcast via `MessagingService` -> `Player:Kick`, then wait for session lock release/expiry.
3. **Backup first:** `GetAsync` and archive a JSON dump to disk.
4. **Delete with `RemoveAsync` (recoverable):** Call `pcall(store.RemoveAsync, store, key)` per store with `task.wait(0.5)` throttle—`RemoveAsync` creates a tombstone while retaining prior versions for `~30 days` (`ListVersionsAsync`/`GetVersionAsync`). Explicitly clear `OrderedDataStore` entries (not versioned).
5. **Preserve purchase receipts:** Never delete receipt or purchase log records; re-grant Game Passes and permanent purchases from platform ownership checks on fresh join. Verify on a fresh join and log date, UserId, stores, and requester.

### Scalable Global and Weekly `OrderedDataStore` Leaderboards

Treat the player profile as truth and `OrderedDataStore` strictly as a derived index:

- **Budgets (stay `< 50%`):** Per-server/min: Ordered writes `30 + 5 * players`, List pages `5 + 2 * players`; experience-wide list budget `300 + 2 * CCU`. `GetSortedAsync(false, TopN)` returns `1–100` entries/page; resolve display names in batches of `100` via `UserService:GetUserInfosByUserIdsAsync` into a `nameCache`.
- **Write & read pacing:** Sample profile values every `10 s` in memory (so `PlayerRemoving` final writes never race `PlayerData` release). Write dirty floored integers (`<= 2^53`; use log/mantissa-exponent encoding above `1e15`) every `120 s` staggered across the interval (`gap = 120 / math.max(#players, 1)`). Refresh boards every `120 s` with random startup jitter (`math.random() * 20`), publishing `Rank_<Board>` (`-1` outside TopN). Disable Studio writes by default (`LeaderboardWritesInStudio` opt-in).
- **Zero-race weekly resets:** Create a new store per week (`LB_WeeklyCoins_v1_W<weekIndex>`) using one shared `WeekIndex` function (`math.floor((t - 345600) / 604800)` for Monday UTC)—zero deletes, zero reset races, old weeks stay readable.
- **Integrity & GDPR:** Monotonic boards use `UpdateAsync` returning `nil` when `old >= score` (blocks stale-server regressions). Skip writes and warn if `score - prev > MAX_SANE_GAIN_PER_MINUTE * mins`. Filter `isFlagged(userId)` on BOTH write and read, and expose `ForgetUserAsync(userId, weeksBack)` calling `RemoveAsync` for GDPR requests.
