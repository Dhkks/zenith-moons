---
title: Roblox System Builder reference
---

<!-- tldr:start -->
End-to-end Roblox system architecture reference: canonical folder boundaries, singleton invariants (one Main Script, one Net registry, one PlayerData writer, one ProcessReceipt), deterministic boot order, strict module contracts (Net, PlayerData, Receipts, Shop, Policy, Currency, EggHatch, Inventory, Codes, DailyRewards, Quests, Rebirth, Leaderboard), and the Studio MCP test and exploit verification ladder.
<!-- tldr:end -->

## System Architecture and Deterministic Boot Order

### Canonical Folder Layout and Singletons

Keep client-visible config separated from server secrets and enforce four strict singletons across the entire experience:

- **`ReplicatedStorage/Shared` (display-safe only, zero secrets):** Configs, item catalogs, pure math/odds/streak modules, `Signal`, `Janitor`, `RateLimit`, `Net`, `Feedback`, shared types.
- **`ServerScriptService/Server`:** **One server `Main` `Script`** plus `ModuleScript`s (`PlayerData`, `DataTemplate`, `Policy`, `Currency`, `Inventory`, `Rewards`, `Receipts`, `Shop`, `Services/<Feature>Service`).
- **`ServerStorage`:** Server-only unclonable assets (`ItemTools`, vehicle/map/pet templates, secret `CodeList`).
- **`StarterPlayerScripts/Client`:** One controller per feature rendering server state and forwarding player intent.

**Four non-negotiable singletons:**
1. One server `Main` `Script` booting every service in explicit deterministic order.
2. One `Net` remote registry (zero `RemoteFunction:InvokeClient` calls anywhere).
3. One `PlayerData` DataStore writer owning every profile save and session lock.
4. One `MarketplaceService.ProcessReceipt` callback.

### Decisions to Lock Before Writing Code

Record these policy decisions before authoring any modules:
- **Day/week reset boundary:** `00:00 UTC + ResetOffsetHours` integer day/week indices (never rolling 24-hour timestamps or client clocks).
- **Missed streak and grace policy:** Explicit `GraceDays` (`0` or `1`) and reset-to-day-1 rule.
- **Full inventory behavior:** Free claims (codes, dailies, quests, free hatches) refuse all-or-nothing leaving the claim unmarked; paid `ProcessReceipt` grants force past bag caps (or grant guaranteed sell-value fallback) so a paying player is never left empty-handed.
- **Stackable vs GUID-unique items:** Stackables live in `Stacks[itemId] = count` (delete key at `0`); uniques live in `Uniques[guid]` (never array indices).
- **Code quality:** `--!strict` on every module, startup assertions verifying every reward ID exists, odds weights sum positively, and every Developer Product has a registered grant.

### Deterministic `Main` Boot Sequence

Booting services in fixed order prevents missed player joins, race conditions on slice registration, and unregistered receipts:

```lua
--!strict
-- ServerScriptService/Main.server.luau
PlayerData.Configure(Config.PlayerData)      -- 1. Store name, schema, Studio suffix
Policy.Init()                                -- 2. Fail-closed PolicyService cache
for _, service in ipairs(ORDERED_SERVICES) do
	service.Init(Config)                     -- 3. Each calls PlayerData.RegisterSlice + Net.Handle
end
WireCrossServiceHooks()                      -- 4. Quest signals, leaderboard release hooks
Receipts.Start(Config.Products)              -- 5. Assert every ProductId has a grant; bind ProcessReceipt
PlayerData.Start()                           -- 6. Connect PlayerAdded / existing players LAST
```

`PlayerData.RegisterSlice(name, makeDefault)` must assert that `makeDefault()` returns a fresh table each call (preventing shared-table mutation across players).

## Reusable Module Contracts and Invariants

### Core Infrastructure Contracts

- **`Net` (`Net.Handle(name, { rate = { burst, perSecond }, args, exclusive?, handler })`):** Runs strict pipeline in order: token-bucket rate limit -> exact argument count (reject extra args) -> per-arg validators (`T.integer`, `T.number` finite, `T.string(maxBytes, pattern)` with UTF-8 validation, `T.key`, `T.oneOf`, `T.guid`, `T.vector3`, `T.array`, `T.instance`, `T.optional`) -> handler. `exclusive = true` by default allows at most one in-flight call per player per remote. Score violations and log at most once per `30 s` per player (never kick on a single bad packet).
- **`PlayerData`:** Single DataStore writer with `90 s` session lease (`{ Token, JobId, ExpiresAt }`) checked inside `UpdateAsync`. Token-fenced writes reject lost leases (`"lost"` -> kick). Distinct load states: `ready`, `locked`, `failed`, `corrupt`, `newer`—**only `ready` may save**; kick on `failed`/`newer` so a failed load never overwrites a real profile. Dirty-gated staggered autosave/lease heartbeat every `30 s` (`<= lease / 3`). `OnRelease(hook)` runs synchronously before final save for services like leaderboards. Parallel `BindToClose` waits up to `26 s` live (`3 s` in Studio). `findUnsavable` rejects `NaN`, `±inf`, `Instance`, `Vector3`, non-string/number keys, mixed tables, and holed arrays. Auto-suffixes `<storeName>_STUDIO` in Studio and honors `ServerStorage` test attributes: `TestProfileKey`, `SimulateLoadFailure`, `ForceRestrictedPolicy`.
- **`Policy`:** Separate `CanBuyPaidRandom` and `CanTradePaid` queries that **fail closed** (restricted while fetching, on error, or on missing boolean) with background retry.

### Economy, Progression and Leaderboard Contracts

- **`Currency`:** Whole numbers `< 2^53`. Flag `paid = true` on any currency purchasable directly or indirectly with Robux so paid-random and paid-trade policy gates apply accurately.
- **`Receipts` & `Shop`:** `Receipts` owns the sole `ProcessReceipt`; unknown product, offline buyer, or unloaded profile returns `NotProcessedYet`. Store `PurchaseId`, grant, and purchase log in one profile document outside resettable `Data` (`Meta.Receipts`). Fire `Receipts.Granted` at most once post-save (not on redelivery). `Shop.Buy(key, qty)` runs synchronous spend+grant; Game Passes cache `UserOwnsGamePassAsync` without caching errors as `false` and update on `PromptGamePassPurchaseFinished`.
- **`EggHatch` & `Inventory`:** Single `computeFinals` drives both server rolls and client `GetOdds`. Exclude paid luck bonuses when `ArePaidRandomItemsRestricted ~= false`, refuse paid eggs server-side, document a free path (`restrictedNote`), and tag hatched uniques with `Paid` provenance. `Inventory` checks `CanAdd` before `Add`, uses stable GUIDs, and gates trades via `tradable and (not item.Paid or Policy.CanTradePaid(player))`.
- **`Codes` / `DailyRewards` / `Quests` / `Rebirth`:** Check `Rewards.CanGrant` before atomic mark+grant. `Codes` live in `ServerStorage` with `UserId` miss lockouts; `DailyRewards` use `00:00 UTC + offset`; `Quests` accept only server-side `Quests.Report` (zero client progress remotes); `Rebirth` uses closed-form geometric bulk math corrected to exact bounds.
- **`Leaderboard`:** Profile is truth, `OrderedDataStore` (`<storeName>_STUDIO` in Studio) is an index. Write every `120 s` only when dirty plus once on leave from the detached profile (never call `PlayerData.Get` inside `source`). Read 1 page/board/`120 s` staggered with budget checks; weekly boards roll onto a new Monday `00:00 UTC` store name; use `LogEncode` for values exceeding `2^53`; support `exclude` lists for bans/GDPR.

### Six Invariant Bugs to Eliminate on Sight

1. `GetAsync` followed by `SetAsync` race -> replace with session-locked `UpdateAsync`.
2. Failed DataStore load treated as a new player -> kick/read-only, never save defaults.
3. Receipt recorded in a different store/write from the grant -> combine in one profile write.
4. Separate hand-typed UI odds table -> compute UI display from the server roll function.
5. Client-only or fail-open `PolicyService` check -> enforce fail-closed on the server.
6. Raw `tonumber` on remote args -> reject `NaN`, `±inf`, fractions, negatives, and huge ints.

## Verification Matrix and Exploit Audit

### Studio MCP Survey and Test Sequence

Before modifying an existing place, run `script_grep` for `ProcessReceipt`, `GetDataStore`, `GetOrderedDataStore`, `UpdateAsync`, `SetAsync`, `RemoteEvent`, and `RemoteFunction` to verify singletons.

Run this 9-step verification ladder using Studio MCP tools (`start_stop_play`, `execute_luau`, `get_console_output`):

1. **Isolated Studio config:** Confirm API Services enabled and Studio uses `<storeName>_STUDIO` (never mutates live production keys).
2. **Server service smoke test:** In Play mode, use `execute_luau` (Server) to call service APIs (`Currency.Add`, `Inventory.Add`, `Quests.Report`) and confirm client UI updates via attributes/snapshots.
3. **Persistence round-trip:** Run `start_stop_play` (Stop -> Play) and verify balances, items, streaks, and receipts survive reload.
4. **Fresh profile check:** Set `ServerStorage` `TestProfileKey` attribute to a new key and verify clean first-join initialization and starter grants.
5. **Load failure safety:** Toggle `SimulateLoadFailure = true` and verify the player is rejected/locked out without saving empty defaults over existing data.
6. **Lock contention check:** Perform rapid Play -> Stop -> Play cycles to confirm lease release and retry behavior.
7. **Multi-client check:** Run a 2-client test verifying owner-only replication, trade/combat authority, and no cross-player table sharing.
8. **Unit test suite:** Run TestEZ/Jest-Lua specs via `execute_luau` (e.g., `require(game.ServerScriptService.FwjelaaTests.Runner)()`), covering pure math, streak boundaries, pity/odds, and `findUnsavable`.
9. **Remote fuzzing:** Fire malformed payloads from a client test harness via `execute_luau` and confirm zero server errors in `get_console_output`.

### Exploit Review Checklist

Every new or audited system must explicitly verify defense against:
- **Unowned / nonexistent IDs** (items, eggs, codes, towers, vehicles, passes).
- **`NaN`, `±inf`, negative, zero, fractional, and `> 2^53` numeric args** (`raw ~= raw` catches `NaN`).
- **Oversized or invalid UTF-8 strings** (check byte length BEFORE `string.gsub`).
- **Double-submit / race conditions** (re-entering before a yield completes -> `exclusive = true` + zero-yield mutations).
- **Server-hop exploits** (session lock + saving cooldowns/`LastSeen`/`RedeemedCodes` inside the profile).
- **Client-cloned Tools or edited `ReplicatedStorage` config** (server reads its own immutable catalog and treats Tools as views).
- **Remote flooding** (token-bucket rate limits on every remote).

Keep a clear **honesty rule**: label any path not executed in Play mode as `"reviewed, not run"` and document any unstopped gaps (e.g., client-owned movement speed awaiting server anti-cheat).
