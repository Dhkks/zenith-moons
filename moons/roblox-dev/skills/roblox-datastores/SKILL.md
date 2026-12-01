---
name: roblox-datastores
description: Persist player data reliably in Roblox with DataStoreService, UpdateAsync, pcall retries, BindToClose parallel saves, session locking, schema versioning and forward migrations, OrderedDataStore leaderboards, request budgets, and RTBF deletion. Use for DataStore, saving/loading player progress, data loss, throttling, leaderboards, or migrating old save schemas.
---

# Roblox DataStores and Save Migration

Build crash-safe, multi-server-safe Roblox player persistence with `DataStoreService`, versioned plain-data schemas, sequential migrations, and `OrderedDataStore` leaderboards.

## When to use

- Saving and loading persistent player profiles (currency, inventory, quests, settings, world flags).
- Fixing data loss on shutdown, cross-server overwrites, DataStore throttling (`301`–`306`), or corrupted saves.
- Evolving save schemas safely across live game updates via versioned migrations.
- Building paginated global leaderboards with `OrderedDataStore`.

## Rules

- **Server-only.** `DataStoreService` works only in server `Script`s (and requires *Enable Studio Access to API Services* in Game Settings when testing in Studio—use a test place so Studio edits do not touch live player data).
- **Guard every Async call with `pcall` and bounded retry.** Never overwrite real data with defaults after a failed load—flag `DataLoaded = false` and abort saves for that session.
- **Prefer `UpdateAsync` over `SetAsync`.** `UpdateAsync` performs atomic read-modify-write across servers; its callback must **never yield** (`task.wait` or Async calls inside it break updates).
- **Save on leave, `BindToClose`, and periodic timers.** Never write on every coin pickup; coalesce changes and flush every 60–120 s, on `PlayerRemoving`, and in parallel during `game:BindToClose`.
- **Store plain serializable data with a `version` integer.** Serialize `Vector3`/`CFrame` to number arrays and items to IDs + counts—never store live `Instance` references or derived stats.
- **Track keys for Right-to-be-Forgotten (RTBF).** Maintain a manifest of every DataStore and OrderedDataStore keyed by `UserId` so player deletion requests clear all stores cleanly.

## Workflow

1. **Inspect existing persistence.** Use `script_search` and `script_grep` for `DataStoreService`, `BindToClose`, and profile modules to avoid duplicate save systems.
2. **Design versioned schema and migrations.** Define a plain-table profile with an integer `version` field and pure `vN -> vN+1` migration functions plus load-time validation.
3. **Implement server persistence module.** Use `multi_edit` in `ServerScriptService` to wire `pcall` + exponential backoff retries, load-failure guards, `UpdateAsync` session locking, periodic autosave, `PlayerRemoving`, and parallel `BindToClose`.
4. **Add OrderedDataStore leaderboards if needed.** Store integer scores in `GetOrderedDataStore` on throttled intervals and paginate with `GetSortedAsync` / `AdvanceToNextPageAsync`.
5. **Verify persistence lifecycle.** Run `start_stop_play`, mutate profile state, simulate leave/shutdown, rejoin, and verify saved state and zero DataStore errors via `get_console_output`.

## References

- Core load/save lifecycle, UpdateAsync, retries, and BindToClose: notes title="Roblox DataStores reference" section="DataStore Lifecycle and Safe Writes"
- Session locking, 2026 rate budgets, metadata versioning, and RTBF: notes title="Roblox DataStores reference" section="Session Locking Budgets and Compliance"
- Plain-data serialization, migration chains, and load validation: notes title="Roblox DataStores reference" section="Schema Versioning and Save Migration"
- OrderedDataStore ranked boards and pagination: notes title="Roblox DataStores reference" section="OrderedDataStore Leaderboards"
- DataStore Quotas 4s Cache Error Codes and UpdateAsync: notes title="Roblox DataStores reference" section="DataStore Quotas 4s Cache Error Codes and UpdateAsync"
- Fencing-Token Session Locking BindToClose and Libraries: notes title="Roblox DataStores reference" section="Fencing-Token Session Locking BindToClose and Libraries"
- Data Loss Prevention Snapshots and Recovery Runbook: notes title="Roblox DataStores reference" section="Data Loss Prevention Snapshots and Recovery Runbook"
- Schema Serialization MinReader and Worked Migrations: notes title="Roblox DataStores reference" section="Schema Serialization MinReader and Worked Migrations"
- ProcessReceipt Gift Ledgers and Serial-Numbered Limiteds: notes title="Roblox DataStores reference" section="ProcessReceipt Gift Ledgers and Serial-Numbered Limiteds"
- Dupe-Proof Same-Server Trading Systems: notes title="Roblox DataStores reference" section="Dupe-Proof Same-Server Trading Systems"
- Player Privacy RTBF Templates and Deletion Webhooks: notes title="Roblox DataStores reference" section="Player Privacy RTBF Templates and Deletion Webhooks"
- Sharded Atomic Counters and Supply Cap Limits: notes title="Roblox DataStores reference" section="Sharded Atomic Counters and Supply Cap Limits"
- DataStore Safety Audit Checklist and Disputed Quotas: notes title="Roblox DataStores reference" section="DataStore Safety Audit Checklist and Disputed Quotas"
- Idempotent Ledgers and Rolling-Update Safety: notes title="Roblox DataStores reference" section="Idempotent Ledgers and Rolling-Update Safety"
- Profile Guarantees Safe Player Reset and Weekly Leaderboards: notes title="Roblox DataStores reference" section="Profile Guarantees Safe Player Reset and Weekly Leaderboards"
