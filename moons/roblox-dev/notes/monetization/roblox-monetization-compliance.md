---
title: Roblox Monetization Compliance reference
---

<!-- tldr:start -->
> [!tldr] TL;DR
> - One server `ProcessReceipt` (or non-overlapping `BindReceiptHandler`); save grant + `PurchaseId` in the same session-locked profile before returning `PurchaseGranted`.
> - Cache Game Pass and Subscription status on the server, retry errors, reapply character perks on spawn, and replace deprecated `MembershipType`/`PromptPremiumPurchase` with `HasRobloxSubscription`/`PromptRobloxSubscriptionPurchase`.
> - Disclose flattened 100% final-outcome odds from the server's roll table on every paid/indirect/modifier random surface; fail closed on `PolicyService`.
> - Route all player text through `TextChatService`, filter UGC text with `TextService`, and keep a per-player purchase log for refund webhooks and idempotent support grants.
<!-- tldr:end -->

## Money Map Developer Products and ProcessReceipt

All policy and payout figures are as of October 2026; verify against official Creator Hub docs before shipping.

### Revenue Channels and Share
- **In-experience passes & developer products:** Creator earns **70% of listed price** (a 100 R$ item pays 70 R$ even when a Roblox Plus member pays 90 or 80 R$, as Roblox subsidizes the discount). Regional pricing can reduce price up to 70% below default (never above). ~5-day hold.
- **Experience subscriptions:** 70% in Robux (Robux-priced, ~5-day hold); 70% month 1 then 100% after (local currency, 30-day hold).
- **Roblox Plus & Creator Rewards:** Replaced Engagement-Based Payouts ("Premium Payouts", deprecated July 24, 2025) and Premium sign-ups (closed April 30, 2026; 10% Robux bonus ended May 30, 2026). 60-day hold.
- **Cross-game pass/product sales:** Disabled May 30, 2026 (use Robux transfers instead: Plus sender, 10–500 R$, 10% creator share, DevEx-eligible).
- **Build order:** Core loop + D1 retention -> 2–3 anchor passes -> one-time starter pack -> 3–5 currency pack rungs + boosts -> rewarded video -> subscription -> live-ops LTOs.

### Developer Products & Receipt Contract
- Price range: `1` to `1,000,000,000` Robux; icon `<= 512x512` (keep focal detail inside circle). Listed products appear on Home/Search only while `ProcessReceipt` handling stays healthy.
- Roblox keeps **no per-user purchase history**; always log `PurchaseId`, product key, `receiptInfo.CurrencySpent`, grant contents, and timestamp in the player's profile.
- **Three invariants:** (1) Idempotent per `PurchaseId`, (2) Durable before returning `PurchaseGranted`, (3) Atomic—grant and `PurchaseId` marker saved in the **same** profile document (a separate receipts DataStore loses grants on crash or breaks after data wipes).
- **Refuse at prompt time, never in `ProcessReceipt`.** Check one-per-player flags, off-week rotations, and policy gates before `PromptProductPurchase`. Keep retired product grant code forever.

```lua
--!strict
-- ServerScriptService/Services/ReceiptService (ONLY ProcessReceipt owner)
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local AnalyticsService = game:GetService("AnalyticsService")
local PlayerData = require(script.Parent.PlayerData)
local Products = require(script.Parent.Parent.Config.Products)

local MAX_RECEIPTS, PROFILE_WAIT = 200, 15
local GRANTS: { [string]: (data: any, player: Player) -> boolean } = {
	GemsSmall = function(data) data.Gems += 500; return true end,
	StarterPack = function(data)
		if data.Flags.StarterPack then return true end
		data.Flags.StarterPack = true; data.Gems += 1000; data.Cash += 25000
		return true
	end,
}

local keyById: { [number]: string } = {}
for key, spec in Products do
	if spec.Id ~= 0 then
		assert(GRANTS[key], `[Receipts] product {key} has no grant function`)
		keyById[spec.Id] = key
	end
end

local inFlight: { [string]: boolean } = {}
MarketplaceService.ProcessReceipt = function(receiptInfo): Enum.ProductPurchaseDecision
	local purchaseId = tostring(receiptInfo.PurchaseId)
	local key = keyById[receiptInfo.ProductId]
	local player = Players:GetPlayerByUserId(receiptInfo.PlayerId)
	if not key or not player or inFlight[purchaseId] then
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	inFlight[purchaseId] = true
	local decision = Enum.ProductPurchaseDecision.NotProcessedYet
	local ok, err = pcall(function()
		local profile = PlayerData.GetProfileAsync(player, PROFILE_WAIT)
		if not profile then return end
		local data = profile.Data
		if data.Receipts[purchaseId] then
			if PlayerData.SaveNowAsync(player) then decision = Enum.ProductPurchaseDecision.PurchaseGranted end
			return
		end
		if not GRANTS[key](data, player) then return end -- pure, no yield
		data.Receipts[purchaseId] = os.time()
		table.insert(data.ReceiptOrder, purchaseId)
		table.insert(data.PurchaseLog, { Key = key, Robux = receiptInfo.CurrencySpent or 0, At = os.time() })
		while #data.ReceiptOrder > MAX_RECEIPTS do
			local old = table.remove(data.ReceiptOrder, 1)
			if old then data.Receipts[old] = nil end
		end
		if PlayerData.SaveNowAsync(player) then decision = Enum.ProductPurchaseDecision.PurchaseGranted end
	end)
	inFlight[purchaseId] = nil
	if not ok then warn(`[Receipts] {purchaseId}: {err}`) end
	return decision
end
```

### `BindReceiptHandler` Alternative
- `MarketplaceService:BindReceiptHandler(Enum.ReceiptType.DeveloperProduct, handler, { id1, id2 })` lets modular scripts own disjoint product IDs (plus `RobuxTransferSender`/`RobuxTransferReceiver`).
- Return `Enum.ReceiptDecision.Processed` only after saving; else `NotProcessedYet`. At most one handler per product ID and one catch-all; bound handlers take precedence over `ProcessReceipt`.

## Game Passes Subscriptions Plus and Creator Rewards

### Game Passes
- Permanent one-time perks; ownership is stored by Roblox (no `ProcessReceipt`). Regional pricing is on by default for passes. Promoted bonus-pool passes must be `50–800` Robux and cannot grant paid random items.
- **Server ownership cache:** Populate on `PlayerAdded` with `UserOwnsGamePassAsync` (concurrently spawned, 3 retries with `1s, 2s` backoff; on failure schedule a 30s recheck—never store `false` on error). Update on `PromptGamePassPurchaseFinished` (`wasPurchased == true`). Replicate `Pass_<Key>` attributes for UI. Clear table on `PlayerRemoving`.
- For persisted/high-value pass grants, re-poll `UserOwnsGamePassAsync` with backoff rather than trusting the event alone. Reapply physical perks (tools, coils) on every `CharacterAdded` and clone tools into `StarterGear`.
- **Gifting passes:** Implement as a developer product storing a pass-equivalent flag in the recipient's profile; gate gifts with `GetUsersPriceLevelsAsync` (`sender >= recipient`).

```lua
--!strict
-- Client pass card: live price via GetProductInfoAsync (GetProductInfo is deprecated)
local MarketplaceService = game:GetService("MarketplaceService")
local function fillPassCard(priceLabel: TextLabel, buy: TextButton, passId: number)
	if passId == 0 then priceLabel.Text = "Coming soon"; buy.Active = false; return end
	local ok, info = pcall(MarketplaceService.GetProductInfoAsync, MarketplaceService, passId, Enum.InfoType.GamePass)
	if not ok or not info.IsForSale then priceLabel.Text = "Unavailable"; buy.Active = false; return end
	priceLabel.Text = `R$ {info.PriceInRobux}`
end
```

### Experience Subscriptions
- Up to **50 subscriptions per game**. Players can own multiple simultaneously—**mutually exclusive Bronze/Silver/Gold tiers are not supported**.
- **Robux-priced:** min 49 R$, 70% share, ~5-day hold, non-refundable, regional pricing always on, price editable every 60 days (30 days' notice for increases).
- **Local-currency priced:** ID/phone-verified creators; tiers `$2.99, $4.99, $7.99, $9.99, $14.99`; 70% month 1 then 100% after; 30-day hold; Web/App Store/Google Play only (unavailable in several countries); cannot edit price (delete & recreate).
- **Never delete an active subscription** (refunds all active subscribers in full, zero payout). Take off sale, cancel renewals, wait out the term, then delete. Benefits must be identical on all platforms.
- **APIs:** `GetUserSubscriptionStatusAsync(player, subId)` (string ID, server-only), `Players.UserSubscriptionStatusChanged`, `PromptSubscriptionPurchase`. Never revoke perks on API error; make daily stipends idempotent per UTC day (`os.time() // 86400`).

### Roblox Plus & Creator Rewards
- **Roblox Plus (launched April 30, 2026, $4.99/mo):**
  - Discounts: 10% off months 1–2, 20% off month 3+ (Roblox subsidizes creator share; excludes items > 1,000,000 R$).
  - Sign-up bonus: 250 R$/mo for first 3 consecutive months (up to 750 R$) via `PromptRobloxSubscriptionPurchase(player)` (trials excluded, 60-day hold).
  - Paid private servers: Plus members get them free; creator earns 70% up to 100 R$/mo if owner spends 60+ min over 30 days and it is in their top 5 paid servers.
  - **Grant rule:** Never grant on `PromptRobloxSubscriptionPurchaseFinished` (`didTryPurchasing` only means attempted). Grant once when server observes `player.HasRobloxSubscription == true` via `GetPropertyChangedSignal("HasRobloxSubscription")`.
  - **Deprecated:** `Player.MembershipType` and `MarketplaceService:PromptPremiumPurchase`.
- **Creator Rewards (replaced Premium Payouts July 24, 2025; 60-day hold):**
  - **Daily Engagement:** 5 R$/day per Active Spender ($9.99+ qualifying spend in past 60 days) who plays 10+ min and launches your game among their first 3 experiences that day.
  - **Audience Expansion:** 35% of first $100 qualifying spend over 60 days for New/Reactivated users attributed via share link, direct link, or name search who play 10+ min on join day (requires ID-verified owner/revenue role and 100+ avg DAU over 60 days).

## Rewarded Video and Immersive Ads

### Rewarded Video Eligibility (Oct 2026)
- **Creator:** 13+, good standing, 2SV enabled, verified ID.
- **Experience:** Public, unrestricted, **no free-form user creation**, approved Maturity & Compliance Questionnaire (resubmitting temporarily pauses ads eligibility during review), and **2,000+ monthly unique visitors**.
- Full-screen click-to-play 6–30s video; paid by `EPM * impressions / 1000`.

### Integration Flow (`AdService`)
1. Configure a deterministic developer product as the reward under `Monetization -> Ads -> Settings -> Rewarded Video`.
2. **Client:** Call `AdService:GetAdAvailabilityNowAsync(Enum.AdFormat.RewardedVideo)` right before showing the button (e.g. on shop open—availability goes stale). One `Enum.AdAvailabilityResult.IsAvailable` result covers **one** play.
3. **Server:** Validate placement, pacing (`MIN_GAP`), daily cap (e.g. 5–10/day), and safe zone. Set `player:SetAttribute("WatchingAd", true)` to pause combat damage, AFK kick, and round timers. Call `AdService:CreateAdRewardFromDevProductId(productId)` and `AdService:ShowRewardedVideoAdAsync(player, reward, placementId)`.
4. **Grant:** Delivered strictly via `MarketplaceService.ProcessReceipt` after a completed view—**never grant after `ShowRewardedVideoAdAsync` returns** (causes double grants).
5. **Deprecated:** `ShowVideoAd`, `VideoAdClosed`, `UnregisterAdOpportunity`.

```lua
--!strict
-- Server: safe-zone guarded rewarded video trigger (grant happens in ProcessReceipt)
local AdService = game:GetService("AdService")
local busy: { [Player]: boolean } = {}
local function playRewardedAd(player: Player, productId: number, placementId: number?)
	if busy[player] or not SafeZone.IsSafe(player) then return end
	busy[player] = true
	player:SetAttribute("WatchingAd", true)
	local ok, res = pcall(function()
		local reward = AdService:CreateAdRewardFromDevProductId(productId)
		return AdService:ShowRewardedVideoAdAsync(player, reward, placementId)
	end)
	player:SetAttribute("WatchingAd", false)
	busy[player] = nil
	if not ok then warn("[Ads]", res) end
end
```

### Reward Rules & Sizing
- Rewards must be existing shop developer products worth ~**3–10 Robux**, issued immediately, and **never Robux, randomized items, or inflationary currency**. In RNG games, offer a deterministic boost ("2x roll speed for 15 min") instead of a free roll.
- Check daily ad max against free income (keep `< 10–20%` of daily free income) and enable dashboard **"Exclude likely purchasers"** if the reward cannibalizes a small pack.
- Never force ads as progress gates, obscure avatar motion, or stack ad offers with Robux prompts. Disclose clearly that it is an ad and what the player receives.
- **Immersive ads:** Place 3D units in natural hubs via `RegisterAdOpportunityAsync(instance, placementId?)` and `RegisterDisclosureButton(button, placementId)`; budget draw calls and texture memory.

## Paid Random Items Odds Disclosure and PolicyService

### Audit Every Money Path
Any random outcome reachable by Robux **directly** (Robux egg/roll), **indirectly** (currency buyable with Robux, even if earned free by that player), or via **probability modifiers** (paid luck pass, server luck boost bought by another player, pity) is covered. Covers capsules, enhancements, combinations, and modifiers. Exempt: purely free systems with zero Robux/paid-currency/modifier paths. Best posture: disclose odds on every random system.

### Single Source of Truth: Flatten & Pick
Show **final-outcome percentages summing to 100%** before purchase, flattened from the exact tables, luck function, realm cap, and owned-unique filter the server rolls from.

```lua
--!strict
-- ReplicatedStorage/Odds/Flatten: shared by server roll and client UI
export type Tier = { name: string, weight: number, items: { { id: string, weight: number } } }
export type Final = { id: string, tier: string, p: number }

local Flatten = {}
function Flatten.Compute(tiers: { Tier }, luck: ((Tier, number) -> number)?, capRank: number?): { Final }
	local tierW, total = table.create(#tiers, 0), 0
	for i, t in tiers do
		local w = if capRank and i > capRank then 0 else (if luck then luck(t, i) else t.weight)
		tierW[i] = w; total += w
	end
	assert(total > 0, "no reachable tier")
	local out: { Final } = {}
	for i, t in tiers do
		local pTier, itemTotal = tierW[i] / total, 0
		for _, it in t.items do itemTotal += it.weight end
		for _, it in t.items do
			table.insert(out, { id = it.id, tier = t.name, p = if itemTotal > 0 then pTier * it.weight / itemTotal else 0 })
		end
	end
	return out
end

function Flatten.Pick(finals: { Final }, rng: Random): string
	local r, acc = rng:NextNumber(), 0
	for _, f in finals do acc += f.p; if r < acc then return f.id end end
	for i = #finals, 1, -1 do if finals[i].p > 0 then return finals[i].id end end
	error("no reachable outcome")
end
return Flatten
```

- **Rounding:** Round to `>= 4` decimal places past the first non-zero digit with a disclaimer ("Displayed probabilities are rounded and may not total 100%"). Never display a non-zero probability as `0%`.
- **UI control:** Put long lists behind a button labelled with a word (`"Odds"`, `"Details"`, `"Info"`), never a bare `(i)` icon, on **every** purchase surface (shop cards, contextual pop-ups, in-world prompts, paid-currency confirmations).
- **Modifiers & pity:** State numeric before/after before purchase (respecting luck caps; disable button at cap). Replicate `EffectiveLuck` attribute so all odds UIs update live. For hard pity (`p`, cap `K`), expected rolls `E = (1 - (1 - p)^K) / p`, effective rate `= 1 / E`; persist pity counters in profile. For once-per-user uniques, strip owned items and zero empty tiers before flattening.
- **CI verification:** Run a chi-square test (`n = 1,000,000`, pooling buckets with `expected < 5`; `chi / dof > 2` signals divergence) across base, boosted, capped, and pity states.

### Fail-Closed `PolicyService` & Maturity Questionnaire
- Fetch `PolicyService:GetPolicyInfoForPlayerAsync(player)` on the server with retries; on error default to `{ RandomItemsRestricted = true, PaidTradingAllowed = false }`. Replicate as attributes for UI, but **enforce in the server prompt/trade remote**.
- When `ArePaidRandomItemsRestricted` is true: offer a free earnable path, disclosed predetermined order, direct sale at expected value (`price / p_i`, practical under ~2,000 R$), hide/remove, or block with a clear message (block luck boosts).
- **Maturity Questionnaire:** Mandatory—no label restricts playability for all users. Labels: `Minimal`/`Mild` (Kids 5–8, Select 9–15, 16+), `Moderate` (Select 9–15, 16+), `Content May Vary` (16+ only), `Restricted` (age-verified 18+ only; no 17+ tier). Resubmit after content changes. **Simulated gambling** (coin flips, double-or-nothing, slots) is prohibited even for free currency.

## Age Checks Chat Safety and Mixed-Age Design

### 2026 Age-Check & Link Rules (Oct 2026)
- **Age checks** (facial estimation or ID) gate chat (global Jan 2026), Studio Team Create (Mar 2026), publishing, and Kids (5–8) / Select (9–15) / Roblox (16+) audiences (June 16, 2026).
- **Chat groups:** Under 9, 9–12, 13–15, 16–17, 18–20, 21+ (no API exposes age group). Each group chats with adjacent groups only; under-9s need parental consent (Kids 5–8 chat disabled by default). Messages between incompatible users silently do not appear.
- **External links:** Banned inside game text since Jan 2026 (`PolicyService` external link reference sunset/returns empty). Social links on game/group pages are visible only to age-checked **16+** users (since June 30, 2026).

### Compliant Chat, Party Channels & Text Filtering
- Route **all** player-to-player text through `TextChatService` (never custom `RemoteEvent` chat). Use `TextChannel:DisplaySystemMessage` for universal announcements.
- For chat-compatible matchmaking/queues, enable **Chat & Voice Groups APIs** and call `TextChatService:GetChatGroupsAsync(players)` (or `VoiceChatService:GetChatGroupsAsync`) once—do not run pairwise `CanUsersChatAsync` over a lobby, and never store group IDs after players leave.
- For private party/whisper channels, filter members with `TextChatService:CanUsersDirectChatAsync(leader.UserId, ids)` and call `channel:SetDirectChatRequester(leader)` on the `TextChannel`.

```lua
--!strict
-- Server: filter non-chat user text (pet names, signs) before display
local TextService = game:GetService("TextService")
local function filterForBroadcast(author: Player, text: string): string?
	if #text == 0 or #text > 50 then return nil end
	local ok, res = pcall(TextService.FilterStringAsync, TextService, text, author.UserId, Enum.TextFilterContext.PublicChat)
	if not ok then return nil end
	local ok2, filtered = pcall(function() return res:GetNonChatStringForBroadcastAsync() end)
	return if ok2 then filtered else nil -- fail closed: never show unfiltered text
end
```

### Mixed-Age & Safety UX
- Core gameplay must never require chat or voice. Provide world pings, server-composed fixed quick-phrase wheels (client sends index only), item-slot trade windows with confirm countdown (no free-text notes), and party invite cards.
- Respect block/mute lists in trades and parties; note that adding "private rooms" raises a social hangout to 18+ Restricted.

## Refunds Webhooks Clawbacks and Purchase Support

### Ownership & Refund Webhooks
- Roblox automatically revokes refunded Game Passes and avatar items (cached pass state updates on rejoin). **Developer products and extra profile rewards granted with passes live in your save data—Roblox does not remove them.**
- Configure Creator Dashboard webhooks for **Transaction Refunded**, **Subscription Refunded**, and **Commerce Product Order Refunded** with a secret.
- **Caveats:** Webhook `Robux` amount is the original list price, not `CurrencySpent` (use your purchase log for real revenue lost). Roblox retries only **5 times** before disabling the URL—verify, queue, and return `2xx` immediately.
- **Signature check (Node.js):** Header `roblox-signature` (`t=<ts>,v1=<b64>`). Split on the **first** `=` only (Base64 padding ends in `=`), reject timestamps older than `300s`, compute HMAC-SHA256 over `${t}.${rawBody}` (raw bytes, not re-serialized JSON), and compare with `crypto.timingSafeEqual`.

### Bridging Refunds & Clawback Policy
1. Webhook receiver appends `{ id, product, t }` to a dedicated Open Cloud DataStore `Clawbacks_v1` under key `u_<userId>` (never mutate the live profile directly from Open Cloud). Optionally publish via MessagingService.
2. On profile load (inside the session lock), match against `profile.PurchaseLog` (exact `Pid` first, fallback to most recent unrefunded matching `ProductId` before `refundTime`) and deduplicate via a bounded `RefundsApplied` list (cap 200).
3. **Policy:** Remove unspent currency; convert already-spent currency into visible `profile.Debt` repaid by future income (show plainly in UI); remove untraded items; **write off traded items and used consumables** (never punish good-faith trade recipients); block prompts after 2–3 repeat refunds on one account.

```lua
--!strict
-- Server: idempotent ticket-keyed support re-grant inside session-locked profile
local function supportGrant(profile: any, ticketId: string, grant: { [string]: number }, staffId: number): boolean
	profile.SupportGrants = profile.SupportGrants or {}
	local key = `support:{ticketId}`
	for _, g in profile.SupportGrants do
		if g.k == key then return false end
	end
	for field, amount in grant do profile[field] = (profile[field] or 0) + amount end
	table.insert(profile.SupportGrants, { k = key, by = staffId, g = grant, t = os.time() })
	while #profile.SupportGrants > 100 do table.remove(profile.SupportGrants, 1) end
	return true
end
```

### Purchase Support Rules
- Developers **cannot refund Robux**; direct refund requests politely to Roblox Support.
- Ask players only for **date, time, and product name** from their Roblox transaction history—never passwords, payment screenshots, or personal info.
- Restrict support tools by server-checked user ID/group rank, queue offline grants to a mailbox key, and monitor refunds per 1,000 sales per product, daily `NotProcessedYet` counts, and webhook silence.
