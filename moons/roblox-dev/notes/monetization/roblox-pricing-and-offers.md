---
title: Roblox Pricing and Offers reference
---

<!-- tldr:start -->
> [!tldr] TL;DR
> - Fetch per-player prices on the client via `GetProductInfoAsync` (`PriceCache`), fall back to `"BUY"`, and gate paid gifts/trades with `GetUsersPriceLevelsAsync`.
> - Structure 3–5 rung value ladders with boot-asserted monotone value; route all unprompted offers through one server `OfferEngine` with an 8 s global gap.
> - Store LTO end times on the server (personal timers fixed on first view, never re-armed), use `workspace:GetServerTimeNow()`, and honor receipts past expiry.
> - Wrap `AnalyticsService` in one server-only `pcall` module (5 currencies, 3 low-cardinality custom fields, batched custom events) and evaluate ad payback using cohort LTV and new-player share.
<!-- tldr:end -->

## Managed Pricing PriceCache and Price-Level Gates

Four mechanisms make a player's live price differ from config (Roblox docs, Oct 2026):
1. **Regional pricing:** Lowers price by up to 70% below default (never above). On by default for passes, opt-in for developer products (requires `GetUsersPriceLevelsAsync` gift/trade gates), always on for Robux subscriptions.
2. **Price optimization:** Eligible at ~60,000+ transactions/30 days (passes & dev products; not subscriptions). 98% tested vs 2% control, ~3 weeks to run, auto-reruns every 90+ days. Do not edit prices mid-test. Use `receiptInfo.CurrencySpent` for revenue analytics.
3. **Roblox Plus discount:** 10% (months 1–2) or 20% (month 3+) off; Roblox subsidizes creator share.
4. **Dashboard sales.** Test live price binding with Roblox's **Dynamic Price Check** tool (up to 5 accounts with pinned price/region).

### Client `PriceCache` (Concurrent-Safe)
```lua
--!strict
-- ReplicatedStorage/PriceCache (client-only; GetProductInfo is deprecated)
local MarketplaceService = game:GetService("MarketplaceService")
export type Price = { Robux: number?, ForSale: boolean }
local cache: { [string]: Price } = {}
local pending: { [string]: { thread } } = {}
local PriceCache = {}

function PriceCache.Get(id: number, infoType: Enum.InfoType): Price
	local key = `{infoType.Name}:{id}`
	if cache[key] then return cache[key] end
	if pending[key] then
		table.insert(pending[key], coroutine.running())
		return coroutine.yield()
	end
	pending[key] = {}
	local ok, info = pcall(MarketplaceService.GetProductInfoAsync, MarketplaceService, id, infoType)
	local price: Price = if ok then { Robux = info.PriceInRobux, ForSale = info.IsForSale ~= false }
		else { Robux = nil, ForSale = true }
	if ok then cache[key] = price end -- never cache failures
	local waiters = pending[key]; pending[key] = nil
	for _, co in waiters do task.spawn(co, price) end
	return price
end

function PriceCache.Label(p: Price): string
	return if p.Robux then `R$ {p.Robux}` else "BUY"
end
return PriceCache
```

### Regional Arbitrage Gate (`GetUsersPriceLevelsAsync`)
`PriceLevel` ranges `1–1000` (`1000` = full global price). Call on join, never persist past session, and fail closed if unknown:
- **Paid gift:** allow only if `senderLevel >= recipientLevel`.
- **Paid trade:** allow only if `aLevel == bLevel` (combine with `IsPaidItemTradingAllowed`).

## Price Ladders Store Layout and Server Offer Engine

### Value Ladders & Net Revenue
- Net Robux per sale: `0.70 * listedPrice * regionalFactor` (`regionalFactor` in `0.3–1.0`).
- **Rungs:** Impulse (`< 100` R$, catches bundle leftovers), Core (`150–600` R$, passes & main bundles), Premium (`700–1,500` R$, exclusives/gifts), Whale (`2,000+` R$, repeatable currency/consumables only—not one-time passes).
- **Ladder rules:** 3–5 rungs per category; strictly rising `v_i = Amount_i / Price_i`; diminishing marginal bonus jump; compute bonus labels from grant tables. Under regional pricing, prefer unit bonuses (`"+500 gems free"`) over `%` ratios that can shift per product.

```lua
--!strict
-- ReplicatedStorage/Offers/Ladder: assert monotone value at boot
export type Rung = { Key: string, Amount: number, Price: number }
local function computeBonuses(rungs: { Rung }): { [string]: number }
	assert(#rungs > 0, "empty ladder")
	local base, prev, out = rungs[1].Amount / rungs[1].Price, 0, {}
	for i, r in rungs do
		local v = r.Amount / r.Price
		assert(i == 1 or v > prev, `rung {r.Key} has worse value than rung below`)
		prev = v
		out[r.Key] = math.floor((v / base - 1) * 100 + 0.5)
	end
	return out
end
```

### Store Layout & Timing
- **Starter shop view:** Show non-payers a short page (starter pack, 1 cheap pass, 1 gem pack) instead of 40 cards. Use `MarketplaceService:RankProductsAsync` once at join for featured ordering (`RecommendTopProductsAsync` needs >= 1 purchase in 28 days).
- **Card states:** `BUY`, `OWNED`, `ACTIVE mm:ss`, `COMING SOON` (id `0`), `UNAVAILABLE`. Minimum `54 px` tap targets on phones.
- **Timing:** Show permanent offers (starter pack) after a **win** (tutorial/first boss), never on join or death. After failure, only small dismissible consumables (revive). Give free premium currency via welcome codes/dailies so players learn its sinks before buying packs.

### Server `OfferEngine` & Cohort Bucketing
Centralize all unprompted offers behind one server gate (`GLOBAL_GAP_SEC = 8`, `MAX_UNPROMPTED_NONPAYER = 1` in first session, blocked during onboarding/combat/rolls/cutscenes/death/open panels):

```lua
--!strict
-- ServerScriptService/Offers/OfferEngine
export type Ctx = { profile: any, moment: string, now: number, sessionOffers: number, lastOfferAt: number }
export type Offer = { Key: string, Moments: { [string]: boolean }, Priority: number, MaxPerPlayer: number?, CooldownSec: number, Eligible: (Ctx) -> boolean }

local function pickOffer(offers: { Offer }, c: Ctx): Offer?
	if c.now - c.lastOfferAt < 8 then return nil end
	if (c.profile.Spent or 0) == 0 and c.sessionOffers >= 1 then return nil end
	local seen, bought, best = c.profile.OfferSeen or {}, c.profile.Bought or {}, nil :: Offer?
	for _, o in offers do
		if not o.Moments[c.moment] then continue end
		if o.MaxPerPlayer and (bought[o.Key] or 0) >= o.MaxPerPlayer then continue end
		if seen[o.Key] and c.now - seen[o.Key].t < o.CooldownSec then continue end
		if not o.Eligible(c) then continue end
		if not best or o.Priority > best.Priority then best = o end
	end
	return best
end
```

- Test offer timing/content (not duplicate-product prices) using deterministic user-ID buckets (`h = (h * 31 + byte) % 2147483647`), run `>= 7` days, and monitor D1/bounce/cannibalization (total revenue per user, not single-product revenue).

## Limited-Time Offers Honest Timers and Quantity Limits

### Roblox Guidance & Honesty Floor (Oct 2026)
- Never claim false scarcity or show countdowns that restart for the same item.
- No very-short-window flash discounts pressuring fast purchases (rule of thumb: `>= 24 h`, never triggered by a loss/frustration).
- A `"was X, now Y"` discount is only genuine if `X` was the real live price for `>= 30` days prior and the item is not perpetually "on sale". Avoid hard-coded `"was"` prices on regionally priced products (can display negative or fake discounts).
- Label rotating items `"this week's item"` (not `"exclusive"`). Only promise `"never returns"` if you will keep it forever. Never use push notifications for `"50% off expires in 1 hour!"` (violates personalized/no-dark-pattern rules).
- Keep LTOs out of PvP stat power and first sessions; if an LTO includes random items, disclose odds, gate with `PolicyService`, and use long windows.

### Server-Authoritative `OfferService`
```lua
--!strict
-- ServerScriptService/Shop/OfferService: timers fixed once on first view, never re-armed
local MarketplaceService = game:GetService("MarketplaceService")
export type OfferDef = { id: string, productId: number, scope: "global" | "personal", startsAt: number?, endsAt: number?, durationSeconds: number?, referencePrice: number? }

local OfferService = {}
function OfferService.view(data: any, def: OfferDef, now: number)
	if def.scope == "global" then
		if not def.startsAt or not def.endsAt or now < def.startsAt or now >= def.endsAt then return nil end
		return { id = def.id, productId = def.productId, endsAt = def.endsAt, referencePrice = def.referencePrice }
	end
	if not def.durationSeconds then return nil end
	data.Offers = data.Offers or {}
	local r = data.Offers[def.id]
	if not r then
		r = { firstSeenAt = now, endsAt = now + def.durationSeconds, bought = false }
		data.Offers[def.id] = r -- call view ONLY when actually shown, not on join
	end
	if r.bought or now >= r.endsAt then return nil end
	return { id = def.id, productId = def.productId, endsAt = r.endsAt, referencePrice = def.referencePrice }
end

function OfferService.markBought(data: any, def: OfferDef, now: number)
	-- Always honor ProcessReceipt even if window closed mid-prompt
	if def.scope == "personal" then
		data.Offers = data.Offers or {}
		local r = data.Offers[def.id] or { firstSeenAt = now, endsAt = now, bought = true }
		r.bought = true; data.Offers[def.id] = r
	end
end
return OfferService
```
- Client countdowns compare server `endsAt` against `workspace:GetServerTimeNow()`. At `0`, hide the card and re-query the server.
- **Quantity limits ("only 500"):** Requires atomic global stock in DataStore + short-TTL reservation in MemoryStore before prompting, released on cancel/expiry, converted on receipt (must still honor late receipts). Prefer time limits unless you build full reservation handling.
- **Measure pull-forward:** Evaluate LTO revenue over the sale **plus the 2 following weeks** against baseline, plus refund rate and D7 retention.

## AnalyticsService Funnels and Onboarding Measurement

### Platform Limits (Oct 2026)
- **Server-only, published games only** (Studio and client calls emit nothing).
- **Economy:** up to **5 currencies**; amounts always positive (flow type sets Source/Sink); built-in transaction types: `IAP`, `TimedReward`, `Onboarding`, `Shop`, `Gameplay`, `ContextualPurchase`.
- **Custom events:** up to **100 event names** per game; daily aggregation (up to 24 h lag).
- **Custom fields:** up to **3 fields** (`Enum.AnalyticsCustomFieldKeys.CustomField01.Name`..`03`), string values, max **8,000 unique combinations**. Never put user IDs, timestamps, or free text in fields.
- **Funnels:** up to **10 funnel tabs**; recurring funnels use a GUID session ID (tracks 10 most recent per user; steps expire after 180 days). Benchmark scorecards require **100+ DAU**.
- **Deprecated:** `FireEvent`, `FireCustomEvent`, `FireInGameEconomyEvent`, `FireLogEvent`, `FirePlayerProgressionEvent`, `ApiKey`.

### Typed Server Wrapper
```lua
--!strict
-- ServerScriptService/Services/Analytics
local AnalyticsService = game:GetService("AnalyticsService")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
assert(RunService:IsServer(), "Analytics is server-only")

local KEYS = { Enum.AnalyticsCustomFieldKeys.CustomField01.Name, Enum.AnalyticsCustomFieldKeys.CustomField02.Name, Enum.AnalyticsCustomFieldKeys.CustomField03.Name }
local function toFields(vals: { string }?): { [string]: string }?
	if not vals then return nil end
	local out = {}
	for i = 1, math.min(#vals, 3) do out[KEYS[i]] = tostring(vals[i]) end
	return out
end

local Analytics, onboardingMax, pending = {}, {} :: { [Player]: number }, {} :: { [Player]: { [string]: any } }
function Analytics.Onboarding(player: Player, step: number, name: string)
	if step <= (onboardingMax[player] or 0) then return end -- forward-only guard
	onboardingMax[player] = step
	pcall(AnalyticsService.LogOnboardingFunnelStepEvent, AnalyticsService, player, step, name)
end
function Analytics.Count(player: Player, name: string, amount: number?, fields: { string }?)
	local byKey = pending[player] or {}; pending[player] = byKey
	local k = name .. "|" .. table.concat(fields or {}, "|")
	if byKey[k] then byKey[k].v += amount or 1 else byKey[k] = { n = name, v = amount or 1, f = fields } end
end
local function flush(player: Player)
	local byKey = pending[player]; pending[player] = nil
	if not byKey then return end
	for _, e in byKey do pcall(AnalyticsService.LogCustomEvent, AnalyticsService, player, e.n, e.v, toFields(e.f)) end
end
task.spawn(function() while true do task.wait(60); for p in pending do flush(p) end end end)
Players.PlayerRemoving:Connect(function(p) flush(p); onboardingMax[p] = nil end)
return Analytics
```

### Onboarding & Shop Funnels
- **Onboarding steps:** `1 Joined` -> `2 Loaded` (validated) -> `3 FirstAction` -> `4 FirstReward` (`< 60 s` median) -> `5 TutorialDone` (`>= 70%` completion) -> `6 FirstGoal` -> `7 Minute10` (Creator Rewards bar). Aim for `>= 90%` per early step; log `TutorialSkipped` and `TutorialHintShown` with `stepId` in `CustomField01`. Use a new versioned funnel name (`Tutorial_v3`) whenever reordering steps.
- **Shop funnel (recurring, GUID per open):** `1 ShopOpened` -> `2 ItemViewed` -> `3 PromptShown` -> `4 PurchaseGranted` (from `ProcessReceipt`). Track starter-shop view separately.
- **Drop-off diagnosis:** Fix from the earliest weak step forward, segmented by platform (phone vs PC) and cohort date.

## Unit Economics Cohort LTV and Ad Payback

### Core Dashboard Definitions (Oct 2026)
```
ARPDAU     = revenue_day / DAU
conversion = payers_day / DAU
ARPPU      = revenue_day / payers_day
ARPDAU     = conversion * ARPPU
```
High ARPPU with low ARPDAU means revenue depends on a tiny whale subset; lifting conversion usually produces healthier long-term growth.

### Revenue Sources & Cohort LTV
Include in LTV:
1. Passes, developer products, subscriptions, and commissions (at your net share).
2. **Creator Rewards:** Daily Engagement (`5 R$/day` per Active Spender playing 10+ min in first 3 games of day) and Audience Expansion (`35%` of first `$100` qualifying spend in 60 days for attributed New/Reactivated users—counts platform-wide spend, not just your game).
3. Rewarded video ad revenue (if eligible).

Store `profile.firstSeen` (day) and `profile.source` (whitelisted tag or `"organic"`) on first join. On every purchase grant, log with bucketed `cohortDay = tostring(math.min(daysSinceFirst, 60))` and `source` in custom fields so cardinality stays low. Compute per acquisition cohort (`n >=` hundreds):
```
LTV_d = (total Robux spent by cohort up to day d) / (cohort size)
```
Track `LTV_7`, `LTV_30`, and `LTV_60`.

### Payback Arithmetic
Convert Robux to USD at your real DevEx rate (or compare Robux-to-Robux if buying ad credits with Robux). Never equate `CPP` with cost per new player—ads also attract returning players:
```
CPP                  = ad_spend / plays
cost_per_new_player  = CPP / new_player_share
value_per_new_player = LTV_d (in same units) + expected Creator Rewards per player
payback_d            = value_per_new_player / cost_per_new_player
```
- **Worked example (illustrative):** Spend 100 for 2,000 plays (`CPP = 0.05`), 80% new (`cost_per_new = 0.0625`). `LTV_30 = 0.04` + Creator Rewards `0.01` = `0.05` -> `payback_30 = 0.05 / 0.0625 = 0.80` (not paid back yet; check `LTV_60` or improve onboarding/store before scaling).
- Scale paid acquisition only when `payback > 1.0` at your target horizon (or when intentionally buying measurement/eligibility data).
