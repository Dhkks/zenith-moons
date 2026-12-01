---
title: Roblox Platform Services reference
---

<!-- tldr:start -->
Server-authoritative 2026 Roblox platform service patterns: TextChatService GetChatGroupsAsync and OnIncomingMessage ownership, GroupService:GetRolesInGroupAsync, BadgeService:GetUserBadgesAsync bulk quotas, Player:IsVerified and Kick rules, MarketplaceService GetProductInfoAsync/GetUserSubscriptionStatusAsync/ProcessReceipt/PromptPurchaseFinished, PolicyService fail-closed compliance and maturity labels, HttpService/Open Cloud shared quotas and GetSecret, MessagingService pub/sub, reserved/private servers, and live-ops kill switches.
<!-- tldr:end -->

## Chat Groups Badges and Verification

### `TextChatService:GetChatGroupsAsync` and `OnIncomingMessage`

- **Batch lobby chat eligibility:** Call `TextChatService:GetChatGroupsAsync(players)` once instead of `O(N^2)` pairwise `CanUsersChatAsync` loops when forming teams or lobbies. Chat group IDs are scoped per universe, can change over time, and must never be persisted after a player leaves.
- **Single `OnIncomingMessage` owner:** Assign `OnIncomingMessage`, `OnChatWindowAdded`, and `OnBubbleAdded` in **one** client module only—multiple scripts overwrite callbacks silently.
- **Double invocation on sender:** `OnIncomingMessage` fires **twice** on the sending client: once locally on send, and again when the filtered message returns from the server.
- **No legacy chat or callback moderation:** Never use `Chat:Chat`, `ChatServiceRunner`, `SayMessageRequest`, `Player.Chatted`, custom chat UIs reading `TextChatMessage.Text`, or moderation logic inside `OnIncomingMessage`.

### `GroupService:GetRolesInGroupAsync`

- Replaces deprecated `Player:IsInGroup`, `Player:GetRankInGroup`, and `GetRankInGroupAsync` (use `IsInGroupAsync` for simple membership checks).
- `GetRolesInGroupAsync` is a yielding web call: wrap in `pcall`, cache per session, and read the **highest role's `Rank`** on the server on every privileged action (admin panels and tester commands must treat UI visibility as cosmetic only and allowlist by stable `UserId` or server-checked group rank).

```lua
--!strict
local GroupService = game:GetService("GroupService")

local function getHighestRank(userId: number, groupId: number): number
	local ok, roles = pcall(function()
		return GroupService:GetRolesInGroupAsync(userId, groupId)
	end)
	if not ok or type(roles) ~= "table" then
		return 0
	end
	local highest = 0
	for _, role in roles do
		if type(role.Rank) == "number" and role.Rank > highest then
			highest = role.Rank
		end
	end
	return highest
end
```

### `BadgeService:GetUserBadgesAsync`

- Checks up to **100 badge IDs** in a single call and returns award dates so you can backfill earned timestamps (`#ids <= 100` per batch).
- **Rate limit:** `CheckUserBadgesAsync` (max **10** IDs/call) and `GetUserBadgesAsync` (max **100** IDs/call) share **`10 + 5 * players` requests per minute** per server. Always award badges from the server, never a `LocalScript`.

### `Player:IsVerified()` and `Player:Kick`

- **Identity gating:** `Player:IsVerified()` can gate high-risk creative, trading, or UGC privileges as an anti-cheat/anti-scam deterrent; explain clearly to players why verification unlocks the feature.
- **Player-keyed state and privacy:** Key cooldowns and rate limiters by `Player` or `UserId` (never `Player.Name`) and clear on leave. Never expose player names in public server lists—show counts and friends-only presence.
- **Safe `Kick` discipline:**
  - Use friendly messages that tell the player how to return (e.g., 15-minute inactivity kick).
  - Exempt private and reserved servers from global idle kicks by default.
  - Before resetting or deleting a player's saved data, kick them from all servers, wait for the session lock to release, then remove data (otherwise their session save overwrites the wipe).
  - On DataStore load failure or unresolvable session lock, kicking is the conservative choice to prevent overwriting real progress. When banning online players, call `player:Kick(reason)` explicitly for deterministic timing.

## Monetization Policy and Compliance

### `MarketplaceService:GetProductInfoAsync`

- Current 2026 method (`GetProductInfo` is deprecated). Wrap in `pcall` and cache briefly.
- **Dynamic pricing:** Every Robux price shown in UI must come from `GetProductInfoAsync` so regional pricing and subscription discounts pass Dynamic Price Check.
- **Allowlists and asset auditing:** Use `GetProductInfoAsync` to validate `AssetTypeId` in avatar/UGC editors and audit audio IDs by role key so misnamed sound assets do not ship.
- **No yield between check and consume:** Never yield (`task.wait`, DataStore call, or `GetProductInfoAsync`) between checking that a player owns an item and removing/consuming it—an exploiter can trigger a parallel request during the yield and duplicate the item.

### `ProcessReceipt` and `PromptPurchaseFinished`

- **Developer Products (`ProcessReceipt`):**
  - Register **exactly one** `MarketplaceService.ProcessReceipt` callback in the entire server codebase (a second assignment silently steals receipts from the first).
  - Never grant in `PromptProductPurchaseFinished` or any client signal (spoofable and missed on disconnect).
  - Wrap handling in `pcall`, deduplicate and persist `receiptInfo.PurchaseId` inside the player's save before returning `Enum.ProductPurchaseDecision.PurchaseGranted`, and return `NotProcessedYet` on any doubt or failure.
- **Asset Purchases (`PromptPurchaseFinished`):**
  - `PromptPurchaseFinished` fires only for **catalog asset** prompts—never for Developer Products or Game Passes.
  - It is not a receipt: always re-verify ownership on the server before granting any in-game entitlement.

### `GetUserSubscriptionStatusAsync`

- Server-only `MarketplaceService:GetUserSubscriptionStatusAsync(player, subscriptionId)` returns a table with two booleans: `IsSubscribed` and `IsRenewing`.
- As long as `IsSubscribed == true` (including active billing periods where `IsRenewing` is `true` or `false` until expiry), honor the player's subscription perks.

### `PolicyService`, Paid Random Items, and Maturity Labels

- **`PolicyService:GetPolicyInfoForPlayerAsync(player)`** yields and returns regional compliance flags (paid random items, paid item trading, and `IsEligibleToPurchaseCommerceProduct` for physical/commerce goods). Always wrap in `pcall` and **fail closed** (hide or block restricted offers) if the call errors.
- **Paid Random Items:** Applies to any random outcome bought directly with Robux **or** with in-game currency that can be bought with Robux, including luck modifiers and paid restocks. Display every outcome and its numeric probability summing to **100%** behind a clearly labelled odds button **before** purchase, gated by `PolicyService`.
- **Maturity Labels:** Fill in the Content Maturity questionnaire for **every** place you publish—including shared test places—because places without maturity metadata are **unplayable for all players**. Maturity labels also govern Home/Charts age discovery and Commerce eligibility.

## HttpService Open Cloud Messaging and Live Ops

### `HttpService` Limits and Patterns

- **Server-only:** Calling `HttpService` from a client errors; route telemetry or requests through a validated server remote.
- **Separate request budgets:** **`500` external requests/min per server**; Open Cloud endpoints have a separate **`2,500` requests/min** pool. Batch events into one `POST` per interval rather than sending one request per player action.
- **Secrets and helpers:** Read Open Cloud `x-api-key` headers via `HttpService:GetSecret(name)`. Use `HttpService:GenerateGUID(false)` for reserved server IDs, and measure DataStore payload size with `#HttpService:JSONEncode(value)` (keep keys, names, and scopes `<= 50` chars).
- **No client streaming:** `HttpService` does not stream tokens to clients, so design NPC/LLM waits with short replies, thinking animations, or bark lines.

### Open Cloud and Shared Experience Quotas

- Open Cloud exposes DataStores, MemoryStores, MessagingService, configs, bans, products, Assets API uploads, and Place Publishing over HTTPS using API keys or OAuth.
- **Shared budgets (since July 29, 2026):** DataStore and MessagingService budgets are **per experience** and shared between live game servers and Open Cloud tools. Always throttle external web panels calling `publishMessage` or DataStore updates.
- Scope external recovery/admin Open Cloud keys strictly to one experience, the exact required store permissions (`entry list/read/update`), and IP restrictions where possible.

### `MessagingService`

- Cross-server pub/sub on named topics with typical delivery in **1–2 seconds**.
- **Notify, never store:** Never use `MessagingService` as a database or rely on it alone—servers that boot after a publish or miss a message stay stale forever. Persist authoritative state in DataStore/MemoryStore/Config and use `MessagingService` only to trigger an immediate refresh.
- Limits are **global per experience** (not per server) and shared with Open Cloud.

### Reserved and Private Servers

- Create reserved servers with a server-generated `ReservedServerId = HttpService:GenerateGUID(false)` on `TeleportOptions` and one `pcall`-wrapped `TeleportService:TeleportAsync` call per party with retry (replaces deprecated `ReserveServer`/`ReserveServerAsync`/`TeleportPartyAsync`).
- Matchmaking never fills a reserved server—use them for soft-shutdown holding pens, party lobbies, and grief-free solo tutorials.
- Price permanent private servers carefully (consider free private servers for social/RP growth), provide real host admin tools, and exempt private/reserved servers from global AFK kicks.

### Live Ops and Kill Switches

- Key daily missions, rotating shops, and timed events by **UTC day number** (`os.time() // 86400`) so all servers roll over simultaneously.
- Every live-ops write tool must display a **diff and require explicit confirmation** before publishing changes.
- **Kill switches:** Release flags default **off**; kill switches default **on** and take effect **immediately** without a full rollback. Put a tested kill switch on every risky system (trading, new purchases, drop tables, or features replacing legacy behavior).

## ConfigService Live Config and Global State

### Experience Configs (`ConfigService`, Oct 2026 — Server-Only)

- **Limits:** Up to **`1,000` active configs** (`string`, `number` exact int to `±2^53`, `boolean`, JSON object); string/JSON `<= 100,000` chars.
- **Rollout workflow:** Edit in Creator Hub or Studio (**File > Open Configs**) -> **Staged** (team in Studio only) -> **Publish now** (`~15 s–1 min`, worst-case `5 min`) or **Publish over 15 min**. Full revision history with one-click Restore (stages old value); Studio **Publish As** promotes configs across experiences.
- **Targeting:** Country, language, new/returning, acquisition source, first-played window, payer/activity/engagement/platform spender status. Caps: **`100` conditions/game**, **`20`/key**, globally ordered first-match-wins.
- **API:** `ConfigService:GetConfigAsync()` (global) and `GetConfigForPlayerAsync(player)` (targeted) return a **frozen `ConfigSnapshot`**. Listen to `snap.UpdateAvailable` -> call `snap:Refresh()` -> `snap:GetValueChangedSignal(key)` fires with the new value. On connection drop post-load, snapshots keep serving latest known values and reconnect automatically.
- **Live single-server testing:** `ConfigService:SetTestingValue(key, value)` / `ClearTestingValue(key)` works in Studio and live server Developer Console (fires `UpdateAvailable`).
- **Wrapper discipline:** Hardcode safe `DEFAULTS` in Luau (risky new features default `false`, core gameplay `true`), type-check `type(value) == type(fallback)` + range-check before applying so a typo never crashes live servers, never replicate the full snapshot to clients (leaks unreleased flags), and gate breaking config shapes with `minVersion`. Refresh kill switches immediately; refresh combat/economy tuning at round/respawn boundaries (log config version on analytics); freeze per-player targeted values at join for session fairness.

### Game-Written Global State Pattern

For dynamic state written by game servers (e.g. player-triggered global luck boosts):
1. Commit durably via `DataStore:UpdateAsync` (`base = math.max(old.endsAt, now); endsAt = base + seconds`), storing absolute timestamps rather than durations.
2. Apply locally (e.g. `workspace:SetAttribute`) and publish a lightweight nudge via `MessagingService:PublishAsync`.
3. Run a jittered `60–90 s` `GetAsync` backstop poll on every server (since `MessagingService` is best-effort). For hot global reads at huge fleet scale, shard copies (`Weather_1..3`), route readers by `JobId` hash, and update all copies on write.

## HttpService Secrets Store and Open Cloud APIs

### `HttpService` Contract, Quotas, and Secrets Store (Oct 2026)

- **Scope:** Server and plugins only (`JSONEncode`/`JSONDecode`/`GenerateGUID` work with `HttpEnabled = false`). `CreateWebStreamClient()` is **Studio-only** (max `4` clients—never ship live). Plugins can call `localhost`/`127.0.0.1` with domain permission.
- **Prefer `RequestAsync` over `GetAsync`/`PostAsync`:** `GetAsync`/`PostAsync` throw on non-2xx. `RequestAsync({ Url, Method, Headers, Body, Compress, Timeout })` **throws** on transport/DNS/timeout/rate-limit errors (`pcall` it) and **returns** `{ Success (200–299), StatusCode, StatusMessage, Headers, Body }` on HTTP errors.
- **Headers & ports:** `Content-Length` auto-computed; `User-Agent` and `Roblox-Id` locked; set `Content-Type` explicitly; HTTP/2 requires lowercase header names. Blocked ports: `1194` and `< 1024` except `80`/`443`. `..` is disallowed in Open Cloud URL paths.
- **Rate limits & resilience:** External `500` req/min/server; Open Cloud `2,500` req/min/server (exceeding stalls calls `~30 s`; docs conflict on whether Open Cloud shares the `500/min` cap—budget conservatively). Retry ONLY `[408, 425, 429, 500, 502, 503, 504]` honoring `retry-after` + jitter; add a per-server token bucket (`360/min`, burst `60`), batch telemetry every `10–30 s`, add circuit breakers, and never block `BindToClose` saves on HTTP.
- **JSON traps:** Mixed string+number keys drop string keys on encode and ignore them on decode; `inf`/`nan` emit invalid JSON; integers `> 2^53` (snowflakes) lose precision (request strings from external APIs). Validate external payloads like untrusted client input.
- **Secrets Store:** Up to **`500` secrets/game**, `<= 1,024` chars each, bound to a domain (`exact` or `*.example.com`, avoid `*`). `HttpService:GetSecret(name)` returns an unprintable `Secret` supporting `:AddPrefix()`/`:AddSuffix()`. Configure **Local Secrets** in Studio Experience Settings > Security for solo Play. Roblox servers have **no fixed IP allowlist** (never IP-restrict keys used inside Roblox); authenticate own backends with a shared secret or HMAC(timestamp + body) rejecting stale timestamps.

### In-Game vs External Open Cloud v2 (`https://apis.roblox.com/cloud/v2/`)

- **In-game Open Cloud:** HTTPS only; allows ONLY `x-api-key` (must be a `Secret`) and `content-type` headers. Supports DataStores/OrderedDataStores, MemoryStores (+ flush), Configs, User Restrictions, Dev Products/Passes, Groups, Inventory, `PublishUniverseMessage`, `RestartUniverseServers`, Users/Thumbnails, Notifications, Assets, and Luau execution sessions. Use engine APIs within the same experience; use Open Cloud for cross-experience calls or missing engine APIs.
- **External key hygiene:** Minimal scopes (`:read`/`:list` separate from `:update`), **Restrict by Experience** ON, CIDR IP restrictions for fixed servers, and for group games create keys on a **dedicated minimal-role alt account**.
- **Engine vs Open Cloud differences & throttling:** Create and Update are separate permissions; non-finite numbers return tagged JSON objects; **no `UpdateAsync` transform**—never edit keys with live session leases (kick first, apply minimal diff, log `Support = { at, ticket, change }`). Open Cloud shares experience-wide DataStore and MessagingService budgets with live servers—use a client leaky bucket (list `1/s` burst `5`, get `2/s` burst `10`, update `1/s` burst `5`), honor `x-ratelimit-*`/`retry-after`, and use Roblox's **Data Stores Batch Processor** for bulk jobs.

## Cross-Server MessagingService Architecture and Quotas

### Exact Quotas and Delivery Semantics (Oct 2026)

- **Delivery:** Best-effort, unordered, typically `1–2 s` latency; Studio multi-server behavior is undocumented (always test live). Callback receives `{ Data, Sent }` (Unix seconds); `SubscribeAsync` returns an `RBXScriptConnection`.
- **Hard limits (shared with Open Cloud `PublishUniverseMessage`):**
  - Topic name: **`1–80` chars**.
  - Payload: **`<= 1 KB` (`1,024` chars)**—enforce `#HttpService:JSONEncode(env) <= 900`.
  - Sends/server/min: **`600 + 240 * players`**.
  - Received/topic/min: **`40 + 80 * servers`** (primary bottleneck at fleet scale!).
  - Received/experience/min: **`400 + 200 * servers`**.
  - Subscriptions/server: **`20 + 8 * players`** (1-player server = `28` -> **use 1 shared topic and route by payload kind**, never 1 topic per player).
  - Subscribe calls/server: **`240/min`**.

### Architecture Rules and `CrossServer` Wrapper

- **Notify, never store:** Keep authoritative state in DataStore/MemoryStore with startup load + `60 s` fallback poll + absolute `startsAt`/`endsAt` timestamps. Use fan-in (`MemoryStoreSortedMap` refreshed every `30–60 s`) instead of `O(N²)` MessagingService fan-out for presence/server lists. Server clocks differ by seconds—order updates by store version numbers, never sender timestamps.
- **`CrossServer` wrapper pattern:** Single topic `"global_v1"`, envelope `{ k, id = GenerateGUID(false), from = game.JobId, v = 1, d }`:
  1. Reject `#JSONEncode(env) > 900`.
  2. Ignore stale messages (`os.time() - message.Sent > 20`).
  3. Deduplicate via `seen[id]` with a `120 s` TTL sweep.
  4. Ignore own `game.JobId` (the publishing server receives its own broadcast; dispatch `alsoLocal` immediately instead).
  5. Wrap publish and subscribe in `pcall` + bounded backoff retries, and never block gameplay threads on `PublishAsync`.
- **Cross-server user text:** Filter server-side via `TextService:FilterStringAsync` -> `GetNonChatStringForBroadcastAsync()` BEFORE publishing, failing closed on error.

## RequestAsync SetCore SocialService Subscriptions and TextChatService

### `HttpService:RequestAsync`

- `GetAsync`, `PostAsync`, and `RequestAsync` are disabled by default until HTTP Requests are enabled in Experience Settings.
- `RequestAsync` does **not** auto-detect request body MIME types—always pass `Headers = { ["Content-Type"] = "application/json" }` explicitly when sending JSON.
- Wrap every `RequestAsync` call in `pcall` with bounded exponential backoff, and always inspect the returned `response.Success` and `response.StatusCode` (HTTP 4xx/5xx responses do not throw a Luau error).

### `StarterGui:SetCore` and `GetCore`

- `SetCore` and `GetCore` can throw errors if called very early in a session before Roblox's CoreScripts finish registering the target callback (no registration-ready event is documented). Always wrap `SetCore`/`GetCore` in `pcall` with a bounded retry loop.
- Use Roblox's built-in client-only moderation prompts—`StarterGui:SetCore("PromptBlockPlayer", targetPlayer)` and `StarterGui:SetCore("PromptUnblockPlayer", targetPlayer)`—instead of re-implementing custom block dialogs.

### `SocialService`

- `SocialService` exposes Roblox's native experience invite prompt; `SocialService.ShareSheetClosed` fires on the **server** when the share sheet closes.
- `SocialService:GetPlayersByPartyId(partyId)` returns the connected `Player` instances in the current server matching that `PartyId`.
- Before depending on platform party APIs (`SocialService:GetPartyAsync`, `Player.PartyId`), verify current rollout status and permissions in live docs for your target universe.

### `Subscriptions` and Recurring Revenue

- Keep subscription benefits clearly distinct from one-time Game Passes and identical across all platforms.
- Use the current APIs: check Roblox Plus / subscription perks with `HasRobloxSubscription` and upsell via `PromptRobloxSubscriptionPurchase`.
- Configure secret-verified **`Transaction Refunded`** and **`Subscription Refunded`** webhooks so revoked grants are handled cleanly.
- Economy & licensing notes: treat any recurring currency stipend as a permanent economy faucet that must be balanced with sinks; for third-party AI audio tools, never assume a later paid subscription retroactively licenses audio generated on an earlier free tier. (For `MessagingService:SubscribeAsync`, wrap every publish and subscribe in `pcall` and retry subscriptions at server boot.)

### `TextChatService`

- Legacy `Chat` / `LegacyChatService` forks were retired April 30, 2025 and auto-migrated; route **all** player-to-player text exclusively through `TextChatService` channels—never forward player chat text over custom `RemoteEvent`s.
- **Avoid N^2 lobby checks:** Never loop pairwise `CanUsersChatAsync` across a lobby to form teams or channels—call `TextChatService:GetChatGroupsAsync(players)` once for the lobby instead.
