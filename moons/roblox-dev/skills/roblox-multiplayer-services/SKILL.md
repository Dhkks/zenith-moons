---
name: roblox-multiplayer-services
description: Architect multi-server Roblox experiences using MemoryStoreService matchmaking queues, SocialService parties and group teleports, TeleportOptions.ReservedServerId and private servers, sharded server browsers, ServerRestartScheduled soft updates and schema migration, and atomic cross-place session handoffs. Use when building matchmaking, lobbies, parties, reserved/VIP rooms, server lists, zero-downtime updates, or cross-place teleports.
---

# Roblox Multiplayer Services

Coordinate players, rooms, and state reliably across Roblox servers and sub-places without split-brain matches, lost inventory, version-skew data corruption, or client-forged teleports.

## When to use

- Building skill-based matchmaking queues with `MatchmakingService` or `MemoryStoreService` leader-lease workers.
- Gathering `SocialService` parties across lobby servers into a single match instance.
- Creating persistent private servers, one-shot reserved instances, or room-code lobbies (`TeleportOptions.ReservedServerId`, `VipServerId`).
- Implementing public server browsers with sharded snapshots and friend presence.
- Handling `DataModel.ServerRestartScheduled`, `BindToClose` saves, schema versioning, and expand-then-contract live migrations.
- Passing durable and transit session state across sub-places with atomic MemoryStore handoffs.

## Rules

- **Store is truth; `MessagingService` is a hint only.** Never rely solely on `MessagingService` delivery—pair fast-path broadcasts with periodic store polling.
- **Use compare-and-set (`UpdateAsync`) for claims and locks.** Compute timestamps outside pure transform callbacks and return `nil` to abort writes cleanly.
- **Clients carry opaque pointers, never authority.** Never send `ReservedServerId` to clients, never trust `TeleportData` for currency/grants, and never let clients choose arbitrary `placeId` or `JobId` targets.
- **Use modern teleport APIs.** `ReserveServerAsync`, `ReservedServerAccessCode`, `ShouldReserveServer`, and `TeleportPartyAsync` are deprecated—generate `HttpService:GenerateGUID(false)` server-side and set `TeleportOptions.ReservedServerId` with `TeleportService:TeleportAsync` (mutually exclusive with `VipServerId` and `ServerInstanceId`).
- **Protect data across updates.** Stamp every persisted record with `schema` and every cross-place payload with `v`; old servers must never save records with `schema > KNOWN_SCHEMA`.
- **Keep failure states clean.** On cross-place teleports, write the transit envelope before releasing the session lock, and reclaim the lock (or kick) if `TeleportAsync` fails.

## Workflow

1. **Audit existing transport and save layers.** Use `script_search` and `script_grep` to locate `TeleportService`, `MemoryStoreService`, `MessagingService`, `BindToClose`, and profile-locking modules.
2. **Author server-only coordination modules.** Use `multi_edit` to place matchmaking, party gather, room directory, server registry, update coordinator, and session handoff modules under `ServerScriptService` (shared contract types only in `ReplicatedStorage`).
3. **Wire place configuration and attributes.** Use `execute_luau` to expose read-only server metadata via `Workspace` attributes (`ServerKind`) since `PrivateServerId` and `PrivateServerOwnerId` are `NotReplicated`.
4. **Test in Studio and a published private test universe.** Validate CAS transforms, retry paths, and `ServerRestartScheduled` logic locally with `start_stop_play` and `get_console_output` (using Studio Party Simulator for party tests); verify real `TeleportAsync` hops in a published test universe, because teleports do not run in Studio playtests.

## References

- MemoryStore queues, leader leases, and CAS ticket claims: notes title="Roblox Multiplayer Services reference" section="Matchmaking Queues with MemoryStore"
- SocialService parties, cross-server gathers, and arrival barriers: notes title="Roblox Multiplayer Services reference" section="Parties and Group Teleports"
- Server kind detection, RunGuard, RoomDirectory, and VIP rules: notes title="Roblox Multiplayer Services reference" section="Reserved and Private Servers"
- Sharded server browser snapshots, friend presence, and join validation: notes title="Roblox Multiplayer Services reference" section="Server Browsers and Presence"
- ServerRestartScheduled, BindToClose, schema guards, and rollouts: notes title="Roblox Multiplayer Services reference" section="Soft Updates Shutdowns and Migration"
- Three-tier state, atomic MemoryStore handoff, and lock reclaim: notes title="Roblox Multiplayer Services reference" section="Cross-Place Session Handoff"
- MemoryStoreService Structures Quotas Sharding and Errors: notes title="Roblox Multiplayer Services reference" section="MemoryStoreService Structures Quotas Sharding and Errors"
- Server Lifecycle Shutdown Races and Teleport Deltas: notes title="Roblox Multiplayer Services reference" section="Server Lifecycle Shutdown Races and Teleport Deltas"
- ServerRestartScheduled TeleportAsync TeleportService and Teams: notes title="Roblox Multiplayer Services reference" section="ServerRestartScheduled TeleportAsync TeleportService and Teams"
