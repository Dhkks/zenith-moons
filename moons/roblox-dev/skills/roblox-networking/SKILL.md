---
name: roblox-networking
description: Design and harden Roblox client/server networking with RemoteEvent, UnreliableRemoteEvent, and RemoteFunction, layered server validation, token-bucket rate limits, targeted replication, Instance Streaming resilience, client prediction, and multi-client abuse testing. Use for Roblox remotes, anti-exploit hardening, request spam, replication bugs, or client/server desync.
---

# Roblox Networking and Remote Security

Build explicit, server-authoritative Roblox remote protocols that validate untrusted client input cheaply, enforce per-player rate budgets, handle streaming and respawns, and verify under multi-client abuse testing.

## When to use

- Designing new `RemoteEvent`, `UnreliableRemoteEvent`, or `RemoteFunction` contracts.
- Fixing exploitable remotes (client-supplied damage/price, arbitrary Instance mutation, request spam).
- Debugging missing streamed instances, remote throttling (~500 calls/sec), or client/server desync.
- Implementing latency-hiding cosmetic prediction with server reconciliation.

## Rules

- **Server owns all truth.** Clients send compact intent and stable IDs only—never prices, damage, hit outcomes, ownership claims, or arbitrary DataModel paths.
- **Never invoke a client synchronously.** Do not call `RemoteFunction:InvokeClient()`; a stalled or disconnected client can hang the server indefinitely. Use `RemoteEvent:FireClient()` plus a separate reply event if needed.
- **Validate cheapest first.** Run rate-limit and type/finiteness checks (`x == x` for NaN, `math.abs(x) < math.huge`) before Instance ancestry, geometry raycasts, DataStore calls, or replication.
- **Respect transport limits.** `UnreliableRemoteEvent` silently drops payloads over **1000 bytes** and offers no delivery or ordering guarantee. Both reliable and unreliable remotes share a per-client throttle of roughly **500 calls/second** across all remotes of that type.
- **Replicate narrowly.** Use `FireClient` for private or player-local data; broadcast via `FireAllClients` only for shared world facts. Do not mirror properties the engine already replicates.
- **Handle lifecycle and streaming.** Resolve the player's current character inside the handler, reject stale/dead states, clean up per-player rate-limit tables on `PlayerRemoving`, and tolerate missing streamed instances on clients.

## Workflow

1. **Audit existing remotes.** Use `search_game_tree` and `script_grep` to find all remotes and their client/server endpoints; reuse the canonical remote folder instead of creating duplicates.
2. **Classify transport and contract.** Assign each message to `RemoteEvent` (reliable commands/transitions), `UnreliableRemoteEvent` (self-contained high-rate cosmetics), or client-to-server `RemoteFunction` (bounded query only). Document payload schema, frequency, and failure rules.
3. **Implement layered validation and rate limits.** Use `script_read` and `multi_edit` to add token-bucket limiting, strict type/finiteness/allowlist/ancestry checks, server-derived state/geometry verification, and `PlayerRemoving` cleanup.
4. **Wire targeted replication or prediction.** Send minimal updates to only affected recipients; if predicting cosmetic visuals, tag requests with a sequence ID and reconcile smoothly on server ack.
5. **Test with multi-client abuse cases.** Run `start_stop_play` and exercise valid, malformed, NaN/huge, wrong-ancestry, spam, dead/respawning, and simultaneous-player calls, checking both server and client logs with `get_console_output`.

## References

- Transport primitives, server authority, and rate/payload limits: notes title="Roblox Networking reference" section="Transport Selection and Authority"
- Layered validation order, token-bucket limiter, and remote handler pattern: notes title="Roblox Networking reference" section="Validation Pipeline and Rate Limiting"
- Streaming resilience, cosmetic prediction, and multi-client test matrix: notes title="Roblox Networking reference" section="Streaming Prediction and Testing Matrix"
- Client-Server Model Replication Rules and Attributes: notes title="Roblox Networking reference" section="Client-Server Model Replication Rules and Attributes"
- Project Structure Two-Phase Bootstrapping and Frameworks: notes title="Roblox Networking reference" section="Project Structure Two-Phase Bootstrapping and Frameworks"
- Remote Transport Guarantees and Middleware Registry: notes title="Roblox Networking reference" section="Remote Transport Guarantees and Middleware Registry"
- Remote Abuse Defense Rate Limiting and Unified Guards: notes title="Roblox Networking reference" section="Remote Abuse Defense Rate Limiting and Unified Guards"
- Network Ownership Rules and Production Patterns: notes title="Roblox Networking reference" section="Network Ownership Rules and Production Patterns"
- Client Prediction Reconciliation and Server Authority: notes title="Roblox Networking reference" section="Client Prediction Reconciliation and Server Authority"
- Instance Streaming and Interest Management: notes title="Roblox Networking reference" section="Instance Streaming and Interest Management"
- Entity Component Systems and Snapshot Interpolation: notes title="Roblox Networking reference" section="Entity Component Systems and Snapshot Interpolation"
- Anti-Exploit Honeypots Noclip and Dupe Prevention: notes title="Roblox Networking reference" section="Anti-Exploit Honeypots Noclip and Dupe Prevention"
- Secure Remotes Review Checklist and Handler Order: notes title="Roblox Networking reference" section="Secure Remotes Review Checklist and Handler Order"
- Container Boundaries RemoteFunction ReplicatedStorage ServerStorage and Workspace: notes title="Roblox Networking reference" section="Container Boundaries RemoteFunction ReplicatedStorage ServerStorage and Workspace"
- Streaming Joins Loading Screen Watchdog and Play Exports: notes title="Roblox Networking reference" section="Streaming Joins Loading Screen Watchdog and Play Exports"
