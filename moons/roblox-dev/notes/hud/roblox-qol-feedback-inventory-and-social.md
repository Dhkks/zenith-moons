---
title: Roblox QoL Feedback Inventory and Social reference
---

<!-- tldr:start -->
> [!tldr] TL;DR
> - Close `ReplicatedFirst` loading screens on `ClientReady` or a `20 s` timeout, preload only first-screen assets, show Skip after `3 s` (instant for returners), cap arrival modals at `1` (`0` before new players' first goal), and model tutorials as named server-saved steps with idempotent grants on skip.
> - Route all alerts through one `Notifier` (`MAX_QUEUED = 8`, merge by key, sticky unmutable `critical`), throttle server-wide broadcasts, drive autosave icons from real server results (freezing premium/trade at `>= 3` fails), smooth `GetNetworkPing() * 1000` over `5` samples, and map server error codes to plain actionable client text.
> - Keep inventory viewing client-side (unique `id` tiebreak, plain `string.find(..., 1, true)`, `0.15 s` debounce, preserved `CanvasPosition`) and enforce `locked`/`equipped` checks, Equip Best, bulk sell (cap `200`), and latest-only `8 s` `UndoSell` (refused if proceeds spent) on the server.
> - Show `Processing` on prompt close, grant + save + notify only inside `ProcessReceipt` (with capped `HISTORY_MAX = 50` and pruned `receipts` guard), show `Delayed` at `15 s`, and omit upsells from receipts.
> - Use `GetFriendsOnlineAsync` (cached `30–60 s`), teleport parties together with one `TeleportAsync` + `ReservedServerId = HttpService:GenerateGUID(false)`, register only public servers in MemoryStore (`60 s` TTL), show current + average-player ping only, and enforce mutual `canInteract` from platform blocks silently on the server.
<!-- tldr:end -->

## Loading Screen Skip First-Session Goals and Tutorials

### Loading screen with honest skip and first-session goals

In a `ReplicatedFirst` `LocalScript`, call `ReplicatedFirst:RemoveDefaultLoadingScreen()`, wait for `game:IsLoaded()`, `pcall(ContentProvider.PreloadAsync, ...)` **only** on a small `PreloadList` (HUD icons + first-area sounds—never all of `Workspace`), reveal a `Skip` button after `3 s`, and close on `player:GetAttribute("ClientReady") == true` or a hard `20 s` timeout. Returning players skip immediately on ready with no logo animation. Never fake progress bars (use real preload counts or a spinner), handle late-arriving data with `"Loading data..."` placeholders, and keep `TeleportService:SetTeleportGui` visually consistent. Test live joins rather than Studio.

Give new players **3–5 server-tracked first-session goals** walking through the core loop (core verb -> economy -> first upgrade -> new area -> optional social) in a compact corner tracker, rewarding each step and ending with a hook into daily/long-term goals. Queue arrival popups: show **at most 1 modal in the first minute**, and **0** for new players until goal 1 completes.

### Skippable tutorials and replayable tips

Model tutorials as an ordered list of named steps (`{ id = "equip", title = "...", grants = "StarterSword" }`), not a single `tutorialDone` boolean, so you can insert steps later and track funnel drop-off. Detect normal step completion on the server from real gameplay events.

```lua
--!strict
-- ServerScriptService/TutorialService (excerpt)
local function completeStep(player: Player, data: any, stepId: string)
	if data.tutorial[stepId] then return end
	data.tutorial[stepId] = true
	for _, step in Steps do
		if step.id == stepId and step.grants then
			Inventory.grant(player, step.grants, "tutorial:" .. stepId) -- idempotent by source key
		end
	end
end
```

When skipping, loop `completeStep` over all steps on the server so skippers receive every starter grant without double-granting. Offer Skip immediately for accounts with prior progress and after step 1 (with confirm) for brand-new accounts—never behind a timer. Keep controls unlocked during dialogue, show live bound device glyphs, reveal HUD buttons progressively, and add a **Tips / How to play** menu page, **Reset tips**, a `tips` frequency setting (`"all" | "important" | "off"`), and a `"What's new"` panel for returning players.

## Notification Queues Autosave Ping and Error Toasts

### Channelled notification queue

Route every system through one client `Notifier` with five channels:
- **critical**: max `1` visible, sticky until dismissed, never dropped, never muted (inventory full, save failing, kick warning).
- **personal**: max `3` visible, `3–4 s` lifetime (quest done, level up, item received).
- **social**: max `2` visible, `5 s`, mutable (friend joined, party invite).
- **server**: max `1` visible, `3 s`, mutable (rare drop shouts).
- **minor**: do not toast—merge into animated currency counters (`1.5 s`).

Sort the queue by `priority` desc then `born` asc, cap queued entries at `MAX_QUEUED = 8` (evicting lowest-priority non-critical entries so stale toasts never arrive `30 s` late), merge waiting entries with matching `key` (`"quest:collect_logs"`) by incrementing `count`, and ensure the UI `render` callback invokes `done()` in every exit path including destroy/respawn. Throttle server-wide broadcasts on the server (token bucket + rarity threshold). Offer settings for server announcements (`All / Rare only / Off`), social notifications, PC corner placement, and **Combat DND**. Keep phone toasts top-centre under `TopbarInset` and never put time-limited action buttons inside expiring toasts (use a persistent inbox for invites).

### Autosave indicator, ping display, and typed error toasts

- **Autosave indicator:** Driven strictly by server save callbacks (`saving` spinner, `saved` check for `2 s`, `retrying` amber, `failing` sticky red at `>= 3` consecutive failures). While `failing`, **freeze trading and premium spending** on the server and tell the player why. Show `"Saving before travel..."` before teleports.
- **Ping display:** Sample `player:GetNetworkPing() * 1000` every `1 s` into a 5-sample rolling average (green `< 120 ms`, amber `< 250 ms`, red `>= 250 ms`). Expose **Show ping: Off / When high (`> 250 ms`, default) / Always** plus a server-reported `"Server under load"` icon when server frame rate drops.
- **Error toasts:** Return typed `{ ok: boolean, code: string?, data: any? }` from server remotes and format plain-language templates client-side (`NOT_ENOUGH_COINS -> "Not enough coins. You need %d more."`, `INVENTORY_FULL -> "Inventory full (%d/%d)..."`). Never show raw errors or stack traces; disable buttons that cannot succeed.

## Inventory QoL Confirmation Tiers and Anti-Dupe Undo

### Inventory sort, filter, search, stack, and lock

Keep viewing client-side and state mutations server-side:
- **Stable sort:** Always end every comparator (`rarity`, `power`, `newest`) with a unique tiebreak (`return a.id < b.id`) so items never jump on refresh or error `table.sort`. Save the player's sort choice.
- **Plain search & scroll:** Use `string.find(string.lower(item.name), q, 1, true)` (plain mode prevents `[`/`%` pattern crashes), debounce by `0.15 s`, and preserve `ScrollingFrame.CanvasPosition` across refreshes and sells.
- **Stacking:** Store stackables as `{ [itemKey] = count }` and uniques with random rolls as `{ [uid] = itemRecord }` (grouped under collapsible headers in UI).
- **Server locks & Equip Best:** Persist `item.locked` on the server and call `isProtected(item)` (`item.locked == true or item.equipped == true`) in **every** destructive server path (sell, trade, fuse, delete). Auto-lock high rarities on acquisition (toggleable) and compute `"Equip best"` on the server. On phones use filter chips + large cells; on gamepad keep selection across re-sorts.

### Tiered confirmations, bulk sell, and server undo window

Match friction to damage: **Tier 0** (trivial: equip/sort) -> no confirm; **Tier 1** (cheap: sell common) -> no confirm, `8 s` undo toast; **Tier 2** (bulk/epic/50% currency) -> confirm dialog with exact counts, highest-value icon, verb button (`"Sell 37"`), shifted position, and `"Don't ask again this session"` after 3 repeats; **Tier 3** (irreversible: rebirth, delete save, mythic) -> confirm + deliberate gesture (hold `1.5 s` or type name) with default focus on **Cancel**; **Robux** -> never add a custom confirm before Roblox's purchase prompt.

**Bulk sell rules:** Exclude locked and equipped items, default rarity ceiling to Common/Uncommon, show a rarity-grouped preview, and cap each server request at `200` items.

```lua
--!strict
-- ServerScriptService/SellService anti-dupe undo (excerpt)
local UNDO_WINDOW = 8
type Pending = { items: { [string]: any }, coins: number, at: number, token: string }
local pending: { [Player]: Pending } = {}

-- Sell commits immediately, sets pending[player] (latest only), returns token.
-- Undo reverses only if token matches, within UNDO_WINDOW, AND proceeds were not spent:
undoRemote.OnServerInvoke = function(player: Player, token: any): boolean
	local p = pending[player]
	if p == nil or p.token ~= token or os.clock() - p.at > UNDO_WINDOW then return false end
	local data = PlayerData.get(player)
	if data == nil or data.coins < p.coins then return false end -- blocks sell-buy-undo dupe
	data.coins -= p.coins
	for uid, item in p.items do data.items[uid] = item end
	pending[player] = nil
	return true
end
```

Clear `pending[player]` on `PlayerRemoving`. Never offer undo for trades.

## Purchase Receipts and Purchase History UI

`PromptProductPurchaseFinished` only signals prompt closure—**never** grant items from it. Only `MarketplaceService.ProcessReceipt` grants, saves, and acknowledges:

| UI State | Trigger | Presentation |
|---|---|---|
| Processing | Client prompt closed with `purchased == true` | `"Processing your purchase..."` spinner; disable buy button |
| Granted | Server fires `PurchaseReceipt` after grant + save | Receipt panel (items, amounts, destination, `"Use"`/`"Equip"` button, **no upsell**) |
| Delayed | No server receipt after `~15 s` | `"Your purchase is being processed. It will arrive automatically, even if you rejoin."` |

```lua
--!strict
-- ServerScriptService/Purchases (excerpt)
local HISTORY_MAX = 50
MarketplaceService.ProcessReceipt = function(info)
	local player = Players:GetPlayerByUserId(info.PlayerId)
	local data = player and PlayerData.get(player)
	if player == nil or data == nil then return Enum.ProductPurchaseDecision.NotProcessedYet end
	if data.receipts[info.PurchaseId] == nil then
		local product = Products[info.ProductId]
		if product == nil then return Enum.ProductPurchaseDecision.NotProcessedYet end
		local summary = product.grant(player, data)
		data.receipts[info.PurchaseId] = true
		table.insert(data.history, 1, {
			id = info.PurchaseId, product = info.ProductId, name = product.name,
			summary = summary, robux = info.CurrencySpent, t = os.time(),
		})
		while #data.history > HISTORY_MAX do table.remove(data.history) end
		if not PlayerData.saveNow(player) then return Enum.ProductPurchaseDecision.NotProcessedYet end
		receiptRemote:FireClient(player, data.history[1])
	end
	return Enum.ProductPurchaseDecision.PurchaseGranted
end
```

**Gotchas & edge cases:**
- Keep `receipts` (pruned recent IDs + high-water timestamp for idempotency) separate from `history` (capped `50` player-readable entries). Always persist (`saveNow`) **before** returning `PurchaseGranted`.
- For Game Passes (which do not use `ProcessReceipt`), confirm ownership server-side via `UserOwnsGamePassAsync` after `PromptGamePassPurchaseFinished` and show the receipt once.
- Add a **Purchase history** page (date, item, grant summary, Robux spent, `PurchaseId`, timed-boost remaining time, and a `"Didn't receive something?"` help path). Never display other players' purchases or Robux balance.
- On join, announce any unseen `history` entries delivered while the player was offline (`"While you were away: purchase delivered"`). Validate gift recipients are present before prompting, and label Studio test receipts `"Test purchase"`.

## Friends Parties Server Lists Rejoin and Platform Blocks

### Friends panel, party teleports, and private servers

- **Friends panel:** Fetch via `pcall(player.GetFriendsOnlineAsync, player, maxFriends)` (not deprecated `GetFriendsOnline`), cache `30–60 s`, filter to `GameId == game.GameId`. On Join, server enforces a `10 s` cooldown, verifies `IsFriendsWithAsync`, resolves `TeleportService:GetPlayerPlaceInstanceAsync(friendId)` (`sameServer, err, placeId, jobId`), and teleports via `TeleportOptions.ServerInstanceId = jobId`. Handle full servers, reserved servers (show `"In a private match"` instead of Join), and `TeleportInitFailed`.
- **Invites:** Check `SocialService:CanSendGameInviteAsync` and trigger `SocialService:PromptGameInvite(player)` from lobbies/party screens (never unsolicited popups).
- **Party teleports:** Generate one `ReservedServerId = HttpService:GenerateGUID(false)` (replacing deprecated `ShouldReserveServer`) and call `TeleportAsync` **once** for the whole party in `pcall`, retrying on `TeleportInitFailed`, and teleporting the group back together after the match. Teleport data is client-editable hints only—always load coins and loadout from DataStores on arrival.
- **Private servers:** Detect via `game.PrivateServerId ~= ""` and `game.PrivateServerOwnerId`. Provide an owner panel (mode, kick, events, reset), disable idle kicks, show a `"Private server"` badge, and state the rewards policy clearly.

### Rejoin, MemoryStore server list, and honest ping

- **Rejoin / Hop:** Server remote (`"same" | "new"`, `15 s` cooldown) sets `options.ServerInstanceId = game.JobId` for `"same"` on public servers (fall back to `"new"` if full). Save and release session locks before teleporting, and retry on load in the destination server so rejoin never hits `"data locked"`.
- **Server registry:** Public servers only (`game.PrivateServerId == ""`) publish `{ job, place, n, max, started, build, users }` to `MemoryStoreService:GetSortedMap("Servers_v1")` every `20 s` with a `60 s` TTL and `RemoveAsync` in `game:BindToClose`. Cache `GetRangeAsync` on each server to avoid quota exhaustion. Show player count, friends present (matched client-side—hide arbitrary player names), uptime, build version (offer a soft-update migration banner on old builds), and active event.
- **Honest ping:** Show current server ping (`Player:GetNetworkPing()`) and optionally each listed server's average player ping. Never invent cross-server ping estimates before joining.

### Platform block and in-game ignore enforcement

Let Roblox handle `TextChatService` and voice blocks; expose `StarterGui:SetCore("PromptBlockPlayer", player)` / `"PromptUnblockPlayer"` and Report on player cards. On the client, cache `GetBlockedUserIds` with retry backoff (early `GetCore` can error before core scripts register), listen to `PlayerBlockedEvent`, and report IDs (capped at `500`) to the server. Enforce mutual `canInteract(a, b)` on the server across trades, duels, party invites, joins, and `TextChannel.ShouldDeliverCallback`. Layer game-scoped ignores on top (ignore trades/invites from non-friends, hide others' pets/effects, mute emotes). **Never** tell a player `"X blocked you"`—refuse silently.
