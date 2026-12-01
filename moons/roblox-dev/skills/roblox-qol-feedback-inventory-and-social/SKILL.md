---
name: roblox-qol-feedback-inventory-and-social
description: Build Roblox player-trust QoL systems covering skippable ReplicatedFirst loading screens with hard timeouts and first-session goals, per-step skippable tutorials with idempotent server grants and replayable tips, channelled notification queues with merge/caps, server-reported autosave indicators, rolling ping displays, typed plain-text error toasts, inventory sort/filter/search/stack/lock QoL, tiered confirmations with anti-dupe server undo windows, ProcessReceipt purchase receipt and history UI, friends panels, party teleports, MemoryStore server lists/rejoin, and platform block/mute enforcement. Use when building loading skips, tutorials, notifications, autosave/ping/error feedback, inventory locks/bulk sell/undo, purchase receipts, server browsers, or block enforcement.
---

# Roblox QoL Feedback, Inventory, and Social

Build transparent, abuse-proof player-facing systems that earn trust across onboarding, notifications, saves, inventory management, Robux purchases, server navigation, and social safety.

## When to use

- Creating a `ReplicatedFirst` loading screen with a real ready signal, skip button, `20 s` timeout, scoped `PreloadAsync`, 3–5 first-session goals, and skippable per-step tutorials with replayable tips.
- Implementing a single `Notifier` queue with channel caps, priority/age eviction, merge-by-key counters, server broadcast throttles, honest autosave status, rolling ping readouts, and typed server error codes.
- Adding inventory sort (stable tiebreak), filter, plain-text debounced search, stacking, server-enforced locks, tiered confirmation dialogs, bulk-sell rules, and a non-dupable server undo window.
- Wiring `Processing` / `Granted` / `Delayed` purchase receipt UI and capped purchase history backed by idempotent, save-before-acknowledge `ProcessReceipt`.
- Building an in-game friends panel, single-call party teleports, private-server owner QoL, Rejoin / MemoryStore server lists with honest ping, and mutual server-side platform block enforcement.

## Rules

- **Never trap players behind loading screens, arrival modals, or mandatory tutorials.** Preload only first-screen assets, reveal Skip after `3 s` (immediately for returning players), enforce a `20 s` timeout, show at most `1` arrival modal in the first minute (`0` for new players before goal 1), and execute tutorial skips on the server with idempotent step grants (`"tutorial:" .. stepId`).
- **Route all alerts and feedback through honest server signals.** Enforce one `Notifier` (`MAX_QUEUED = 8`, merge by key, sticky unmutable `critical` channel, guaranteed `done` callback). Drive the autosave indicator from real server save results and freeze trading/premium spending after `>= 3` save failures. Return typed error codes from the server and format plain actionable text on the client.
- **Protect inventory and currency on the server.** Enforce `isProtected(item)` (`locked` or `equipped`) in every destructive server path (sell, trade, fuse, delete), auto-lock high rarities, keep a unique `id` sort tiebreak and plain `string.find(..., 1, true)`, cap bulk sell at `200`, never double-confirm Roblox's Robux prompt, and refuse latest-only `UndoSell` (`8 s` window) whenever `data.coins < p.coins`.
- **Save before `PurchaseGranted` and never grant from client prompt events.** Show `Processing` after `PromptProductPurchaseFinished`, grant + save + fire receipt only inside `ProcessReceipt`, show a reassuring `Delayed` message at `15 s`, keep `HISTORY_MAX = 50` with PurchaseIds, and omit immediate upsells from receipts.
- **Respect platform social boundaries and teleport atomically.** Use `GetFriendsOnlineAsync` (not `GetFriendsOnline`), teleport whole parties in one `TeleportAsync` with `ReservedServerId = HttpService:GenerateGUID(false)` (not `ShouldReserveServer`), never trust teleport data for coins/loadout, exclude private/reserved servers from MemoryStore registries, never invent cross-server ping, use `PromptBlockPlayer`, and enforce mutual `canInteract(a, b)` on the server without revealing `"X blocked you"`.

## Workflow

1. **Inspect existing onboarding, economy, and social remotes.** Use `script_read` and `execute_luau` to audit `ReplicatedFirst` scripts, `ProcessReceipt`, destructive inventory remotes, `TeleportService` calls, and custom trade/invite/chat channels.
2. **Implement onboarding, feedback, and inventory safety.** Use `multi_edit` to add `LoadingScreen` + `TutorialService`, `Notifier` + `saveWithStatus` + typed `Result` formatter, stable inventory view + `SetItemLocked` + `SellService` / `UndoSell`, and `Purchases` receipt/history flow.
3. **Wire friends, server list, rejoin, and platform blocks.** Use `multi_edit` to implement `JoinFriend`, `Rejoin`, `ServerRegistry` (`MemoryStoreService:GetSortedMap` with `60 s` TTL and `BindToClose`), and `GetBlockedUserIds` / `ReportBlockList` / `canInteract`.
4. **Verify failure and edge paths.** Run `start_stop_play` (and a published test place for teleports/MemoryStore) to test skip-tutorial starter grants, 10x notification bursts, sell-spend-undo anti-dupe rejection, simulated save failures freezing purchases, and `screen_capture` checks on phone/gamepad layouts.

## References

- ReplicatedFirst loading screen skip, scoped preload, first-session goals, per-step skippable tutorials, and replayable tips: notes title="Roblox QoL Feedback Inventory and Social reference" section="Loading Screen Skip First-Session Goals and Tutorials"
- Channelled notification queue, merge/caps, server throttles, server-reported autosave indicator, rolling ping, and typed error toasts: notes title="Roblox QoL Feedback Inventory and Social reference" section="Notification Queues Autosave Ping and Error Toasts"
- Inventory stable sort, plain search, stacking, server locks, tiered confirms, bulk sell rules, and anti-dupe 8 s undo window: notes title="Roblox QoL Feedback Inventory and Social reference" section="Inventory QoL Confirmation Tiers and Anti-Dupe Undo"
- Processing/Granted/Delayed purchase states, save-before-acknowledge ProcessReceipt, receipt panel, and capped purchase history: notes title="Roblox QoL Feedback Inventory and Social reference" section="Purchase Receipts and Purchase History UI"
- Friends panel, single-call party teleports, private-server QoL, Rejoin, MemoryStore server lists, honest ping, and mutual platform blocks: notes title="Roblox QoL Feedback Inventory and Social reference" section="Friends Parties Server Lists Rejoin and Platform Blocks"
