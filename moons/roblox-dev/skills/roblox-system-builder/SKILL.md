---
name: roblox-system-builder
description: Architect, build, wire, and audit end-to-end Roblox gameplay systems with one server Main entry point, deterministic boot order, single Net remote registry, session-locked PlayerData slices, fail-closed PolicyService, single ProcessReceipt, pure testable math modules, and a structured exploit and Studio MCP verification checklist. Use when designing a new Roblox system from scratch, wiring shared server services, or auditing an existing system for races and exploits.
---

# Roblox System Builder

Build complete, production-ready Roblox gameplay systems with strict server authority, clean folder boundaries, deterministic startup order, and verifiable persistence and exploit guarantees.

## When to use

- Designing and implementing a new custom Roblox gameplay system end to end (inventory, shop, quests, pets, codes, leaderboards, combat, minigames).
- Consolidating scattered server scripts, remotes, DataStores, or `ProcessReceipt` handlers into one deterministic architecture.
- Auditing an existing Roblox game system for DataStore races, purchase duplication, remote fuzzing, or policy compliance gaps.

## Rules

- **Enforce singletons for critical boundaries.** Use one server `Main` `Script` booting modules in deterministic order, one `Net` remote registry (never `InvokeClient`), one session-locked `PlayerData` writer, and one `MarketplaceService.ProcessReceipt` callback.
- **Separate display config from secrets.** Put display-safe configs, catalogs, pure math/odds/streak modules, and `Net` under `ReplicatedStorage/Shared`; keep Tools, map/pet templates, and promo code tables in `ServerStorage`.
- **Keep service mutations synchronous and all-or-nothing.** Validate rate limits, argument count, types, NaN/ranges, and state before entering a service; never yield between a check and a profile write.
- **Lock decisions before coding.** Document day-reset boundaries (`00:00 UTC + offset`), full-bag behavior (refuse free claims; force paid receipts past cap), stackable vs GUID-unique items, and `PolicyService` fail-closed rules up front.
- **Never claim tested without running.** Mark unrun code explicitly as reviewed-not-run until verified in Studio Play mode with tests and remote fuzzing.

## Workflow

1. **Survey existing wiring and contracts.** Use `search_game_tree`, `script_grep` (search `ProcessReceipt`, `GetDataStore`, `UpdateAsync`, `SetAsync`, `RemoteEvent`, `RemoteFunction`), and `script_read` to map current scripts before editing.
2. **Scaffold shared config and deterministic server boot.** Use `multi_edit` to wire `Main` in exact order: `PlayerData.Configure` -> `Policy.Init` -> service `Init` (`RegisterSlice` + remote declaration) -> cross-module hooks -> `Receipts.Start` -> `PlayerData.Start`.
3. **Implement pure math, synchronous services, and thin client controllers.** Use `multi_edit` with `--!strict`, startup config assertions, and attribute/snapshot-driven clients that show server error codes.
4. **Run the verification and exploit checklist.** Use `start_stop_play`, `execute_luau` (server grants, unit test runner, remote fuzzing, Studio test attributes like `TestProfileKey`, `SimulateLoadFailure`, `ForceRestrictedPolicy`), and `get_console_output` to confirm every invariant.

## References

- Folder layout, singletons, design decisions, and deterministic Main boot order: notes title="Roblox System Builder reference" section="System Architecture and Deterministic Boot Order"
- Core module contracts (Net, PlayerData, Receipts, Shop, Policy, Odds, Inventory, Leaderboard): notes title="Roblox System Builder reference" section="Reusable Module Contracts and Invariants"
- Studio MCP test sequence, unit test hooks, and exploit review matrix: notes title="Roblox System Builder reference" section="Verification Matrix and Exploit Audit"
