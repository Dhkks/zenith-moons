---
title: Roblox Economy Architecture reference
---

<!-- tldr:start -->
> [!tldr] TL;DR
> - Give each currency one job within the 5-currency analytics cap; store `GemsPaid`/`GemsFree` separately, align pack sizes to a common unit, key event tokens by `eventId`, and run a Floyd-Warshall arbitrage check.
> - Price gates and upgrade tracks from one income model (`T = P / I`), compute server buy-max with prefix sums (`UpgradeTrack`), and round curves to 2–3 significant figures with a monotonic pass.
> - Store drop tables as versioned data (`always`/`independent`/`pick`), diff expected item supply in tests, and compute exact soft-pity rates via survival sums.
> - Bind progression gear in trading games, use distinct-pair medians and 3–7 day cooldowns, back MemoryStore listings with profile escrow + DataStore decision records, and monitor cohort telemetry with sharded flushes and MAD `robustZ` alerts.
<!-- tldr:end -->

## Currency Architecture Wallet Buckets and Arbitrage Checks

### Currency Roles & Scale
- Keep to **1 soft currency, 1 premium currency, and 1 event currency** at a time (built-in economy analytics caps at **5 currencies**; phone HUD comfortably fits 2–3). Model crafting materials as counted inventory items.
- **Scale decision:** Flat (cosmetic/round games) vs Exponential (simulators; cap at `2^53`). **Never put fixed-price cosmetics in an exponential currency**—they become free mid-game; move them to a flat or premium currency.
- **Premium currency:** Fix an internal anchor (e.g. `1 gem ~ 1 R$`), make every pack size and shop price a multiple of a common unit (prevents stranded balances), track `free_share = free_gems / all_gems` (warn if `> 50%`), and store `GemsPaid` and `GemsFree` separately for refunds and item provenance (paid items bought with any paid gems count as paid).
- **Event currency lifecycle:** `Announce -> Earn (1–3 wks) -> Spend-only grace (3–7 d) -> Lazy convert (10–25% of event-shop value, capped at 1 zone gate in soft currency) -> Archive`. Key in profile as `Event[eventId]`, log under `"EventTokens"` with `eventId` in `CustomField01`. **Paid currency never expires.**

### Single Server `Wallet` (No Yields, Idempotent)
```lua
--!strict
-- ServerScriptService/Economy/Wallet (called inside session-locked profile)
local AnalyticsService = game:GetService("AnalyticsService")
export type WalletData = { Coins: number, GemsPaid: number, GemsFree: number, Event: { [string]: number }, Applied: { string } }
local MAX_APPLIED, MAX_COINS = 64, 2 ^ 53
local Wallet = {}

local function mark(w: WalletData, key: string): boolean
	if table.find(w.Applied, key) then return false end
	table.insert(w.Applied, key)
	if #w.Applied > MAX_APPLIED then table.remove(w.Applied, 1) end
	return true
end

function Wallet.spendGems(player: Player, w: WalletData, amount: number, txType: string, key: string, sku: string?): (boolean, number)
	assert(amount > 0 and amount == math.floor(amount), "integer amounts only")
	if (w.GemsPaid + w.GemsFree) < amount or not mark(w, key) then return false, 0 end
	local fromFree = math.min(w.GemsFree, amount) -- written spend-order rule: free first
	w.GemsFree -= fromFree
	local paidUsed = amount - fromFree
	w.GemsPaid -= paidUsed
	pcall(AnalyticsService.LogEconomyEvent, AnalyticsService, player, Enum.AnalyticsEconomyFlowType.Sink, "Gems", amount, w.GemsPaid + w.GemsFree, txType, sku)
	return true, paidUsed
end
return Wallet
```

### Arbitrage Loop Check
Allow conversions **one-way only** (scarcer -> commoner), floor player gains, ceil player costs, and run Floyd-Warshall over best-case rates (`best[i][j] = max(best[i][j], best[i][k] * best[k][j])`); any `best[a][a] > 1 + 1e-9` prints money.

## Inflation Math Pricing Curves and Buy-Max

### Time to Afford & Exponential Ratios
- Define `T = P / I` (minutes to afford). Typical targets: small upgrade `1–3 min`, meaningful upgrade `5–15 min`, zone gate `15–45 min`, rebirth `1–3 sessions`.
- With zone income `I_k = I_0 * g^k` and gate `P_k = P_0 * p^k`, `T_k = T_0 * (p / g)^k`. If `p < g` (e.g. `r = 0.9`), late zones collapse into a blur; target `p / g` around `1.05–1.15`. Scale quest rewards to a fraction of the next gate price so quests stay relevant.
- **Multiplier stacking:** Declare a max payer gap (e.g. `<= 3x`). Use additive stacking within categories (passes, potions, traits) and multiplicative across, computed in one shared function.
- **Rebirths:** Prefer additive rebirth multiplier `M(n) = 1 + 0.5n` with escalating cost `C(n) = C_0 * 1.25^n` plus a non-numeric perk (slot/ability/cosmetic).
- **Item supply:** `copies/day = rolls/day * p_i * L_i`. Balance with copy sinks (e.g. 3-to-1 fusion to 5 stars consumes `3^5 = 243` base copies) and luck caps rather than permanent luck inflation.

### Upgrade Curves, Payback & Competing Tracks
- Income payback: `payback(L) = cost(L) / extra_income_per_min(L+1)`. Players stop when payback exceeds expected time in the zone (`L*`).
- **Additive bonus + exponential cost** (`a * r^L`, `r` in `1.07–1.18`) creates a natural cap `L*`. **Multiplicative bonus** (`1.04^L`) has no cap unless `r` is well above the bonus multiplier—otherwise players buy it to infinity.
- **Power tracks** (damage) convert to income via kill speed; price all competing tracks in the same unit (minutes of income) and simulate the **greedy path** (`max benefit/cost`) so players interleave tracks instead of ignoring all but one.

### Server Buy-Max & Monotonic Rounding
Never trust client counts for buy-max, and do not use closed-form geometric sums on rounded prices (rounding errors accumulate). Precompute cumulative prefix sums and binary search `O(log L)`:

```lua
--!strict
-- ReplicatedStorage/Shared/UpgradeTrack (pure, shared by server and UI)
export type Track = { costs: { number }, cumulative: { number } }
local UpgradeTrack = {}
function UpgradeTrack.new(costs: { number }): Track
	local cum, sum = table.create(#costs, 0), 0
	for i, c in costs do assert(c > 0 and c == math.floor(c)); sum += c; cum[i] = sum end
	return { costs = costs, cumulative = cum }
end
function UpgradeTrack.costOf(t: Track, lvl: number, n: number): number
	if n <= 0 then return 0 end
	return t.cumulative[lvl + n] - (if lvl > 0 then t.cumulative[lvl] else 0)
end
function UpgradeTrack.buyMax(t: Track, lvl: number, money: number): (number, number)
	local lo, hi = 0, #t.costs - lvl
	while lo < hi do
		local mid = (lo + hi + 1) // 2
		if UpgradeTrack.costOf(t, lvl, mid) <= money then lo = mid else hi = mid - 1 end
	end
	return lo, UpgradeTrack.costOf(t, lvl, lo)
end
return UpgradeTrack
```

- **Rounding trap:** Coarse "nice" series (`1, 1.2, 1.5, 2...`) with forced increases can steepen `r = 1.15` to `1.26` (6x cost by level 20). Round to **2–3 significant figures** (`unit = 10 ^ math.max(math.floor(math.log10(x)) - (sig - 1), 0)`), run a monotonic bump (`if v <= prev then v = prev + unit end`), and store rounded arrays in config. Set speed/cooldown caps from physics/anti-cheat limits first.

## Drop Tables Alias Sampling and Pity Math

### Composable Data-Driven Drop Tables
Keep drop tables as versioned data (`ReplicatedStorage/Shared/DropTables`) with distinct fields so relative weights and absolute chances never mix:
- `always`: guaranteed entries (`min..max`).
- `independent`: each entry rolls `rng:NextNumber() < c.chance`.
- `pick` + `picks`: weighted pick from relative weights (supports `kind = "item" | "table" | "nothing"`). Guard sub-table recursion with `MAX_DEPTH = 4`.
- **Expected drops calculator:** Recursively accumulate `scale * p * (lo + hi) / 2` across `always`, `independent`, and `pick` without rolling; run in CI tests and diff supply per kill on every config change.
- Log `tableId@version` with notable drops for support audits, and keep all `Random` rolls strictly server-side.

### Constant-Time Sampling (Vose Alias Method)
Below ~100 entries or a few thousand rolls/sec per server, a linear walk or 2-stage tier->item pick is simpler and fast enough. For huge flat pools rolled at high frequency, precompute Vose's alias tables (`prob[1..n]`, `alias[1..n]` in `O(n)`) and sample in `O(1)`:
```lua
local function sampleAlias(a: { prob: { number }, alias: { number }, n: number }, rng: Random): number
	local i = rng:NextInteger(1, a.n)
	return if rng:NextNumber() < a.prob[i] then i else a.alias[i]
end
```

### Exact Soft-Pity, Multi-Counter, Featured & Duplicate Protection
For any pity ramp with roll-`k` chance `c(k)` and guarantee at `K`, survival `S(k) = prod_{j=1..k}(1 - c(j))`, expected rolls `E = sum_{k=0..K-1} S(k)`, effective rate `= 1 / E`:

```lua
--!strict
local function pityStats(chanceAt: (number) -> number, hardCap: number): (number, number, number)
	local survive, E, cum, med, p90 = 1, 0, 0, -1, -1
	for k = 1, hardCap do
		E += survive
		local c = if k >= hardCap then 1 else chanceAt(k)
		cum += survive * c
		if med < 0 and cum >= 0.5 then med = k end
		if p90 < 0 and cum >= 0.9 then p90 = k end
		survive *= 1 - c
	end
	return E, med, p90
end
```
- Example (`0.6%` base, `+6%`/roll from roll 74, hard 90): no pity `E = 167` (`0.60%`), hard-only `E = 69.7` (`1.43%`, median 90), soft+hard `E = 62.3` (`1.61%`, median 76, p90 80).
- **Multi-counter rules:** Higher tier resets lower counter; on simultaneous trigger award higher tier; forced lower-tier hits still advance higher-tier counter; **evaluate multi-roll packs roll by roll**, never in a batch.
- **Featured 50/50 guarantee:** Average `1.5` top-tier hits per featured item (`~93` rolls, worst case `180`); persist guarantee flag in profile and decide carry-over policy up front.
- **Duplicate protection:** Cuts `n`-item tier completion from `n * H(n)` to `n` (`3.6x` faster for 20 items; `4.5x` for 50). Starves fusion/salvage if applied to lower tiers; update disclosed odds per player when paid.

## Player-Driven Trading Economies and Listing Boards

### Binding, Cooldowns, Prices & Fees
- **Bind progression power** (account-bound or bound-on-use); leave cosmetics, collectibles, and limiteds tradeable. **Premium currency is never tradeable.**
- **Trade cooldowns (3–7 days on new acquisitions):** Minimal friction for honest players, huge brake on dupes, stolen-account sweeps, and RMT. Add unlock requirements (e.g. 500 rolls + 2 rebirths) and daily receive caps for young accounts.
- **Manipulation-resistant price display:** Never show last-trade price or raw mean (trivial to wash-trade with alts). Compute a **trimmed median over the last 20–50 trades**, counting **at most 1 trade per distinct account pair**, excluding low-playtime accounts, showing trade count (`"not enough data"` below 10). Add a **lopsided-trade warning** (`< 1/3` ratio) with second confirmation.
- **Fees & supply:** Keep market sales tax under `10–15%` (higher drives trades off-market); use flat fees or craftable trade tickets for barter. Every copy lives forever unless destroyed—pair trading with fusion/crafting copy sinks and model luck-event supply shocks before scheduling.
- **Policy gates (Oct 2026):** Check `PolicyService` `IsPaidItemTradingAllowed` (missing key = false) and `MarketplaceService:GetUsersPriceLevelsAsync` (paid trades equal level; paid gifts `sender >= recipient`), using item provenance recorded at grant time.

### Cross-Server Listing Board (`MemoryStore`)
MemoryStore limits (Oct 2026): `64 KB + 1.2 KB/user`, `1,000 + 120/CCU` request units/min, values `<= 32 KB`, TTL `<= 45 days`, partition throttle ~`30k RU/min`.
- **Architecture:** One `MemoryStoreSortedMap` per item type (`Listings_<itemId>`, sort key = asking price). **Escrow item in seller's session-locked profile first.** Claim atomically via `UpdateAsync`, then settle via a durable DataStore decision record + mailbox. MemoryStore is only an index, never truth.

```lua
--!strict
-- ServerScriptService/Market/Listings: atomic claim with seenPrice guard
local MemoryStoreService = game:GetService("MemoryStoreService")
local LISTING_TTL = 3 * 24 * 3600
local function claimListing(itemId: string, listingId: string, buyer: number, seenPrice: number)
	local ok, result = pcall(function()
		return MemoryStoreService:GetSortedMap("Listings_" .. itemId):UpdateAsync(listingId, function(cur: any, sortKey: any)
			if not cur or cur.claimedBy ~= nil or cur.seller == buyer or cur.price ~= seenPrice then
				return nil -- abort
			end
			cur.claimedBy = buyer
			return cur, sortKey
		end, LISTING_TTL)
	end)
	-- Trust ONLY the committed return value (never a closure variable set inside transform)
	return if ok and result and result.claimedBy == buyer then result else nil
end
```
- Never run side effects (charging coins/granting items) inside an `UpdateAsync` transform. Cap active listings per player (`5–20`) and add a short randomized listing delay (`~30 s`) to neutralize sniping bots.

## Live Economy Telemetry Sharded Aggregates and Balancing

### Cohort Metrics & Survivorship
- Never judge economy health from whole-population medians (**Simpson's paradox**: an influx of new players lowers overall median even if every cohort is inflating). Always segment by progress band (zone/rebirth) or join-week cohort.
- Track: **Net flow by source**, **Hours of income held (`balance / income_per_hour`)** p10/p50/p90 by zone (healthy mid-game `< 1–2 h`; endgame `20+ h` = missing sink), **Velocity (`spent/day / avg_held`)**, **Observed time-to-afford**, **Within-cohort Gini** (exploit/concentration signal), **Daily rare item supply**, and **Payer progress gap**.
- **Survivorship bias:** Players who hit a wall quit and stop generating time-to-afford data. Always pair observed time-to-afford with a **3-day gate conversion funnel**—flat time-to-afford + falling conversion = hidden wall.

### Sharded Custom Telemetry & Robust-Z Alerts
Standard DataStore write budget is `60 + 40 * players` per min/server; keep telemetry `< 5%`. Avoid hot-key contention by flushing every `300 s` into `SHARDS = 16` daily keys hashed by `game.JobId`, swapping the in-memory batch **before** `UpdateAsync` yields (re-merge on failure), keeping bounded samples (`MAX_SAMPLES_PER_ZONE = 200`), storing zero personal data, and never letting telemetry delay `BindToClose` player saves.

Alert against the **same weekday over the last 4 weeks**, normalized per DAU, using MAD-based robust Z (`|z| > 3` investigate, `|z| > 5` page on premium faucets/rare supply):
```lua
--!strict
local function median(xs: { number }): number
	local s = table.clone(xs); table.sort(s); local n = #s
	return if n % 2 == 1 then s[(n + 1) // 2] else (s[n // 2] + s[n // 2 + 1]) / 2
end
local function robustZ(today: number, baseline: { number }): number
	local m = median(baseline)
	local dev = table.create(#baseline, 0)
	for i, x in baseline do dev[i] = math.abs(x - m) end
	local mad = median(dev)
	return if mad == 0 then (if today == m then 0 else math.huge) else (today - m) / (1.4826 * mad)
end
```

### Live Balancing Loop
1. Write a numeric hypothesis -> 2. Test in simulation -> 3. Push via `ConfigService` (15 s–1 min publish, no build needed) -> 4. Staged rollout -> 5. Measure over `>= 7` days (day-1 windfalls look good before day-7 content exhaustion).
- **A/B caution:** Never A/B test supply or prices of **tradeable** goods or server-wide multipliers—variants contaminate each other through trading and shared servers.

## Agent-Based Economy Simulation and CI Regression

### Model Structure
Spreadsheets average away session-length skew, spending policy, join-date mix, and churn feedback. Build a lightweight minute-step agent simulation (Python stdlib or standalone Luau CLI reading the game's exported JSON config):
- **Archetypes:** Share, sessions/day, exponentially distributed session minutes, payer multiplier (e.g. casual 55% / 0.8x12m, regular 30% / 1.5x25m, grinder 12% / 2.5x55m, payer 3% / 2.0x35m @ 2x).
- **Explicit spending policy:** Gate first -> upgrade if `payback <= 60 min` -> rolls from a dedicated roll budget (letting agents roll with all spare coins reveals a real design trap: players stall in zone 0 rolling away progress).
- **Stuck-dependent churn:** Base daily churn (`8%`) + extra churn (`+10%`) when `minutes_to_next_goal > 60`.
- **Same-seed comparisons:** Run baseline vs candidate across 5 identical seeds (`0..4`) and average day-30 metrics (`dau`, `median_zone`, `hours_held_med`, `sink_faucet`, `stuck_pct`, `mythics`, `finisher_coin_share`).

### Key Structural Findings (Simulated 30-Day Runs)
- **Endgame coin sink gap:** In a 10-zone model (`g=2.6, p=3.0`), finishers in zone 9 hold **99.3% of all coins** (`5.4 h` held vs `0.24 h` for progressing players), dragging overall `S/F` to `0.29`.
- **Steeper gates (`p`: `3.0 -> 3.2`, `p/g`: `1.15 -> 1.23`):** Stuck share quadruples (`1.6% -> 6.8%`), causing `-4.7%` DAU loss within 30 days.
- **Second-order sink trap:** Raising endgame roll share to `90%` lifts `S/F` from `0.30` to `0.90`, **but explodes Mythic supply `+136%`**—crashing a trading market. Fix with sinks that do not mint the same tradeable pool (cosmetics, prestige resets, fusion).

### Calibration & CI Regression
- Post-launch, replace guessed archetypes/churn with analytics clusters and replay a known month; investigate if simulated time-to-afford or `S/F` diverges `> 25%` from live telemetry.
- Store golden day-30 metrics in CI and fail builds if a config change shifts `S/F` or `stuck_pct` by `> 10%` or top-item supply by `> 20%` without an explicit rationale.
