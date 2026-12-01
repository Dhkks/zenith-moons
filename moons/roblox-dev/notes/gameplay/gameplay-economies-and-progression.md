---
title: Gameplay Economies and Progression reference
---

<!-- tldr:start -->
Server-authoritative Roblox economy and progression reference: currency taxonomy, synchronous anti-dupe wallet transactions, AnalyticsService limits, XP and minutes-of-income curves, skill trees and upgrade loops, weighted RNG/luck/pity, client-rendered pet hatching and following, closed-form rebirth/prestige math with truncating formatters, UTC daily reward streaks, promo code redemption, and Game Pass/ProcessReceipt monetization.
<!-- tldr:end -->

## Currencies Faucets Sinks and Progression Curves

### Currency Design and Server Transactions

Keep currencies minimal and distinct: Soft (earned), Premium (purchased/rare), Materials (gate breadth while cash gates depth), Event, Meta points, and Prestige count. One-way conversions are safe; two-way conversions require a `50–70%` sell spread to prevent arbitrage. Route all income bonuses (VIP `2x`, potions, traits, rebirths) through one central server multiplier function, and mirror balances via attributes or owner-only UI (never read client values).

Validate and deduct in one **zero-yield** server step:

```lua
--!strict
local AnalyticsService = game:GetService("AnalyticsService")
local MAX_SAFE_INT = 2^53 - 1 -- exact Luau IEEE-754 integer ceiling (~9e15)

local function isValidAmount(n: number): boolean
	return typeof(n) == "number" and n == n and n >= 0 and n <= MAX_SAFE_INT
end

function Wallet.spend(p: Player, prof: Profile, cur: "Cash" | "Gems", amt: number, sku: string): boolean
	if not isValidAmount(amt) or prof[cur] < amt then return false end
	prof[cur] -= amt
	pcall(AnalyticsService.LogEconomyEvent, AnalyticsService, p,
		Enum.AnalyticsEconomyFlowType.Sink, cur, amt, prof[cur],
		Enum.AnalyticsEconomyTransactionType.Shop.Name, sku)
	return true
end
```

- **AnalyticsService caps:** Up to `5` currency types, `20` transaction types, `100` item SKUs; wrap `LogEconomyEvent` in `pcall`.
- **Anti-dupe and anti-farm:** Plan-then-apply with zero yields, mark claims/receipts BEFORE granting, commit RNG rolls before animating, use session locking, cap PvP kill payouts (e.g. `2`/victim/min), and throttle hub activities (`0.5 s` + range check). Never wipe purchase receipts on economy resets; bump DataStore name and keep old store for rollback.

### Progression Curves, Skill Trees and Upgrade Loops

- **XP curves:** Linear (`a * L`), Polynomial (`a * L^p`, `p = 1.5–2.5`), Exponential (`a * r^L`, `r = 1.05–1.2`). **Always save total XP, never level**, so retuning curves never corrupts existing saves.
- **Minutes-of-income pricing (2 sig figs):** Price gates in minutes of zone income (first-ring upgrades `1–2 min`, capstones `1–2 hr`), scaling quest rewards to the next gate and freezing deal-time rewards:

```lua
--!strict
local function priceForMinutes(incomePerMin: number, minutes: number): number
	local raw = incomePerMin * minutes
	local mag = 10 ^ math.max(0, math.floor(math.log10(math.max(raw, 1))) - 1)
	return math.floor(raw / mag + 0.5) * mag
end
```

- **Skill trees:** Model nodes as `{ id, cost, currency, requires, effects }`. Always **recompute total stats from the owned node set** on any change instead of incremental `+=` (prevents drift on refunds/migrations); grant a free respec after tree edits.
- **Item upgrades:** Forge (`+1/+2/+3` = `+15/30/50%` dmg, `+10/20/30%` HP), Fusion (`3` same-star copies -> `+1` star up to `5`, `+10%`/star; `3/9/27/81/243` base copies; keeps GUID and best forge), Craft-up (`5` unstarred -> `1` next tier weighted by `1/odds`, capped to realm), Salvage (protect equipped, favorited, locked, and last item).

## RNG Drop Tables Luck Pity and Pet Hatching

### Fair RNG, Luck Stacking and Pity

Use dedicated `Random.new(seed?)` instances (`NextNumber`, `NextInteger`, `Shuffle`), never shared `math.random`. Roll exclusively on the server before starting any client animation, and unit-test tables offline with 1M-roll simulations.

- **Roll strategies:**
  1. *Weighted table:* `weight = 1 / oneIn` normalized across entries.
  2. *Rarest-first cutoff:* Sort rarest to commonest; each succeeds if `rng:NextNumber() < math.min(1, luck / e.oneIn)`, with the last entry as guaranteed fallback (preserves exact rare odds).
  3. *Two-stage tiered:* Pick rarity tier first, then item within tier.
- **Luck stacking:** Multiplicative stacking explodes (`>100x`). Stack additively (`1 + sum`) or apply a hard cap, and display effective `TotalLuck`. Queue same-kind timed potions so only the strongest ticks down while weaker potions pause. Label server-wide luck boosts clearly as "this server".
- **Soft + hard pity (saved in profile):**

```lua
--!strict
local function pityChance(failures: number, base: number, softStart: number, hardPity: number): number
	if failures >= hardPity - 1 then return 1 end
	if failures < softStart then return base end
	return base + (1 - base) * (failures - softStart) / (hardPity - softStart)
end
```

Reset `failures` on hit. Do not rig a guaranteed Rare on the tutorial first roll (sets false expectations). Split enemy `DropTable` into `always` (guaranteed floor) and `rolls` (`chance * dropMult`) with per-player loot to prevent stealing.

- **Paid random compliance (`PolicyService`):** Disclose odds computed from the exact same `computeFinals` function the server rolls from (format small odds to 4 significant digits below the first non-zero digit so nothing reads `"0%"`). Check `PolicyService:GetPolicyInfoForPlayerAsync(player).ArePaidRandomItemsRestricted` and **fail closed** (restricted until confirmed `false`). Gate both paid egg purchases (`CanBuyPaidRandom`) and trading of `Paid`-provenance items (`CanTradePaid`).

### Pet Hatching and Client-Rendered Following

- **Data model:** Store pets as a string-keyed dictionary `Pets["p" .. NextPetId] = { Kind = "Dog", Paid = false }` (monotonic `NextPetId` avoids sparse numeric JSON array holes), `Equipped = { uid1, uid2, uid3 }` (cap `3`), `MaxInventory = 60`. Never delete unknown `Kind` on load (a config typo must not wipe bags); sanitize only broken `Equipped` UIDs.
- **Hatching security:** `ProximityPrompt.Triggered` re-validates server distance (`<= 14 studs`), cooldown (`0.6 s`), inventory cap, and coins with **zero yields** between checks and write; trigger `SaveNow` on Legendary hatches. Rate-limit `Equip`/`EquipBest`/`Delete` and validate string types/lengths (`<= 24`).
- **Client-rendered followers:** Server replicates one compact attribute `EquippedPets = "Dog,Cat"` + `PetPower` (automatic late-join sync). Clients clone local pet models (`Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, Massless = true`) and step ALL visible players' pets in **one `RunService.PreRender` loop** (never server `AlignPosition`, never per-pet `Heartbeat` connections):
  - Frame-rate-independent smoothing: `alpha = 1 - math.exp(-10 * dt)`.
  - Arc formation behind `+Z`: `angle = (i - (count + 1) / 2) * 0.8` at radius `6`; snap if `> 60 studs`; cull by parenting to `nil` (only on state flip) if `> 220 studs` from camera; downward raycast for ground pets, sine bob (`phase = i * 1.7`) for flyers; batch large counts with `workspace:BulkMoveTo`.

## Rebirth Prestige and Retention Loops

### Rebirth and Prestige Closed-Form Math

Put `RebirthMath` in `ReplicatedStorage` so client previews and server charges share one exact implementation:

```lua
--!strict
local RebirthMath = {}
local BASE, GROWTH = 1000, 1.25 -- 1.25 reaches r=25 in ~3.2h; 1.5 walls at r=15 (~130h)

function RebirthMath.costOf(r: number, n: number): number
	return BASE * (GROWTH ^ r) * ((GROWTH ^ n) - 1) / (GROWTH - 1)
end

function RebirthMath.maxAffordable(r: number, coins: number, cap: number): number
	local raw = math.log(1 + coins * (GROWTH - 1) / (BASE * (GROWTH ^ r))) / math.log(GROWTH)
	local n = math.clamp(math.floor(raw), 0, cap)
	while n < cap and RebirthMath.costOf(r, n + 1) <= coins do n += 1 end
	while n > 0 and RebirthMath.costOf(r, n) > coins do n -= 1 end
	return n
end

function RebirthMath.formatTrunc(n: number): string -- NEVER round 999,999 up to "1.00M"
	local units = { "", "K", "M", "B", "T" }
	local idx = 1
	while n >= 1000 and idx < #units do n /= 1000; idx += 1 end
	return string.format("%.2f%s", math.floor(n * 100) / 100, units[idx])
end
```

- **Multiplier & Prestige:** `mult = (1 + 0.5 * rebirths) * (1 + 1.0 * prestige)`. Unlock prestige at `25` rebirths awarding `1 + math.floor((rebirths - 25) / 10)` tokens; never reset Robux-purchased items, and move players to a valid unlocked zone on rebirth.
- **Validation & leaderstats:** Clamp coins at `1e300`, reject NaN/inf/fractions/`< 1`/`> MaxBulk (1000)` in `parseCount` (compute `"max"` server-side), rate-limit remotes (`click 15/12`, `rebirth 3/1`, `prestige 2/0.5`), execute with zero yields, and call `SaveNow`. Put numeric `Rebirths` (`IntValue`) FIRST in `leaderstats` and formatted `Coins` (`StringValue`) second so the player list sorts numerically instead of lexically.

### UTC Daily Rewards and Streaks

Never use rolling 24-hour timers or client clocks. Drive streaks from server `os.time()` UTC integer day indices:

```lua
--!strict
local function dayIndex(unixSec: number, offsetHours: number): number
	return math.floor((unixSec - offsetHours * 3600) / 86_400)
end

local function evaluateStreak(lastDay: number, streak: number, today: number, graceDays: number, trackLen: number)
	if lastDay >= today then return false, streak, 0 end -- also safe against minor clock skew
	local continues = lastDay >= 0 and (today - lastDay) <= (1 + graceDays)
	local nextStreak = if continues then streak + 1 else 1
	local slot = ((nextStreak - 1) % trackLen) + 1
	return true, nextStreak, slot
end
```

- **Zero-argument claim remote:** `DailyRewardClaim` takes no arguments (server computes slot), rate-limited `(3, 0.5)`. Grant rewards FIRST synchronously (if inventory is full, refuse claim leaving `LastClaimDay` unmarked), then write `LastClaimDay = today; Streak = nextStreak` in the same non-yielding block. Skip forced `SaveNowAsync` at reset rush (both live in the same profile). Cache web checks (`IsInGroupAsync`, Game Passes) on join so claiming never yields.
- **UX & testing:** Client countdown uses `nextResetUnix - workspace:GetServerTimeNow()`. Poll server rollover every `15 s` to push fresh state to online players. Support a Studio-only `ServerStorage:GetAttribute("DailyDayOffset")` to test forward/backward/gap rollovers.

## Promo Codes Redemption Systems

### Storage, Normalization and Anti-Bruteforce

- **Never put codes in `ReplicatedStorage`.** Store static codes in `ServerStorage/CodeList`. Store live codes in `DataStore("LiveCodes_v1")` key `"codes"`, refreshed every `300 s` (or nudged via `MessagingService`), and parse with strict schema bounds (e.g. coins-only `0..1_000_000` integer). Always edit live codes with `UpdateAsync`, never `GetAsync`+`SetAsync`. Keep Studio isolated (`StudioOnly = true` or suffixed store).
- **Input normalization (DoS-safe):** Check raw byte length `<= 64` BEFORE calling `string.gsub`; strip `%s`, uppercase, match `^%w+$`, length `3..24`. Avoid ambiguous `O`/`0` and `I`/`1` characters when authoring codes.
- **No existence oracle:** Return the exact same error (`"That code does not exist."`) for unknown codes, unreleased (`StartsAt` in future), `StudioOnly`, and `AllowedUserIds` misses.
- **Rate limit & lockout:** Combine a token bucket (`capacity = 5, refill = 5/60`) with a per-`UserId` failure lockout (`MAX_FAILURES = 8` within `300 s`).

### Concurrency, Global Limits and Atomic Grants

Compare code windows (`StartsAt`/`ExpiresAt` built via `DateTime.fromUniversalTime(...).UnixTimestamp`) against server `os.time()`.

1. **Per-player mutex (`redeeming[player]`):** Required whenever reserving a global use yields (`DataStore("CodeUses_v1")` `UpdateAsync`). For high-traffic launches, prefer unlimited time-bounded codes or `MemoryStoreService` over a hot single DataStore key.
2. **Post-yield re-check:** After any yielding global reservation, re-verify the player is still connected, profile is loaded, and `profile.Data.RedeemedCodes[code] == nil`.
3. **All-or-nothing grant:** Grant items first (with synchronous rollback if bag is full), add coins last, and set `profile.Data.RedeemedCodes[code] = now` in the same non-yielding block. On failure, release the global slot.

## Shops Game Passes and ProcessReceipt

### Game Passes (Query) vs Developer Products (Transaction)

- **Game Passes:** Query `MarketplaceService:UserOwnsGamePassAsync(userId, passId)` on join (`3` retries, plus `60 s` retry if uncertain). Cache on `Pass_<Key>` attributes so gameplay reads never yield. **A failed check is not unowned**—never strip perks on API timeout. Update cache live on `PromptGamePassPurchaseFinished` (`wasPurchased == true`). Never prompt `id == 0`.
- **Developer Products:** Assign **one global `MarketplaceService.ProcessReceipt`** callback in the entire game (a second assignment silently overwrites the first). **Never grant inside `PromptProductPurchaseFinished`** (not guaranteed, fires on client-cancellable flows).

### Idempotent `ProcessReceipt` Flow

```lua
--!strict
MarketplaceService.ProcessReceipt = function(receiptInfo)
	local ok, decision = pcall(function()
		local grant = ProductGrants[receiptInfo.ProductId]
		if not grant then warn("Unknown ProductId", receiptInfo.ProductId); return Enum.ProductPurchaseDecision.NotProcessedYet end
		local player = Players:GetPlayerByUserId(receiptInfo.PlayerId)
		if not player then return Enum.ProductPurchaseDecision.NotProcessedYet end
		local profile = PlayerData.WaitForProfile(player, 20)
		if not profile then return Enum.ProductPurchaseDecision.NotProcessedYet end

		local pid = receiptInfo.PurchaseId
		if inFlight[pid] then return Enum.ProductPurchaseDecision.NotProcessedYet end
		inFlight[pid] = true

		if not profile.Meta.Receipts[pid] then
			grant(player, profile) -- synchronous; paid grants FORCE past full inventory (or coin fallback)
			profile.Meta.Receipts[pid] = os.time() -- pruned ring (100-500 IDs), stored OUTSIDE resettable Data
		end
		local saved = PlayerData.SaveNowAsync(player) -- ALWAYS save, even if already recorded from prior failed save
		inFlight[pid] = nil
		return if saved then Enum.ProductPurchaseDecision.PurchaseGranted else Enum.ProductPurchaseDecision.NotProcessedYet
	end)
	return if ok then decision else Enum.ProductPurchaseDecision.NotProcessedYet
end
```

- **Delivery semantics:** Roblox does not retry `NotProcessedYet` on a timer—it redelivers when the player rejoins or initiates another product purchase. Enforce per-player purchase limits and `PolicyService` gates at prompt time (`Shop.PromptProduct`), never by refusing an already-paid receipt. Keep retired product entries registered so late redeliveries still grant.
- **Pricing and multipliers:** Never hardcode Robux prices (regional pricing varies); fetch client prices via `MarketplaceService:GetProductInfoAsync(id, Enum.InfoType.GamePass | Product)`, check `IsForSale`, and do not cache failures. Block purchase prompts until `DataReady == true`. Apply `CoinMultiplier` (VIP/rebirth) ONLY to earned coins, never to purchased or promo-code coins. Check Roblox Creator Docs for the current product prompt API if `PromptProductPurchase` is superseded in your Studio version.

## Live-Ops Monetization Rewarded Ads and Progression Ceilings

### Diagnosing Hard Progression Ceilings and Rebirth Pacing

A common simulator failure mode happens when fixed map capacity caps player progression before late rebirth milestones become reachable (for example, `plotCount * maxItemScore + maxDecorScore < rebirth4Requirement`). Even when reachable, a rebirth that only grants a flat income multiplier turns every cycle into identical content played faster until players exhaust the loop in a few hours.

- **Run a ceiling audit in shared code or tests:** Before shipping a new rebirth tier, compute the maximum achievable progression score under current plot limits and verify every unlockable tier sits comfortably below the theoretical ceiling (leaving room for suboptimal builds).
- **Target `5–10` initial rebirth tiers at `~70%` prior-cycle duration:** Keep early cycles brisk enough to feel rewarding without oversized multipliers that trivialize mid-game upgrades.
- **Unlock new space, ceilings, or mechanics per tier:** Differentiate a long-term simulator from a finite tycoon by pairing rebirth milestones with newly unlocked areas, higher-tier recipes, customizable placement space, or open-ended collection chases (such as rarity x weather mutation grids) rather than pure number inflation.

### Tourists vs. Locals and Minor-Safe Store Design

Align store architecture with official 2026 Roblox monetization guidance:

- **Segment offers by engagement depth:**
  - *Tourists* (new or casual visitors) respond best to immediate, easy-to-understand effects—such as a one-time starter bundle, instant convenience tools, or short timed boosts.
  - *Locals* (returning multi-week players) look for long-term value—such as a free-plus-premium season pass track, recurring monthly subscriptions with consistent perks, cosmetics, and gifting for friends.
- **Avoid dark patterns and timer fatigue:** Artificial countdowns ("daily deal" timers that reset endlessly) and appointment-style lockouts perform poorly with Roblox audiences. Use real scarcity tied to genuinely time-bounded seasonal events instead.
- **Minor-safe store copy:** Keep purchase button labels neutral and factual (`"View Item"` or `"Buy"` rather than urgent pressure copy like `"GET IT NOW!"`). Surface offers contextually after the onboarding loop finishes, throttle prompts with a cooldown (e.g., at most one contextual offer every few minutes), and never promote an already-owned pass.
- **Live-ops cadence:** Plan weekly content or event refreshes ideally (and at minimum monthly) so returning locals always have a fresh chase.

### Rewarded Video Ads Eligibility and Rules

Rewarded video ads let non-paying players earn small deterministic boosts while generating supplemental revenue (Roblox notes realistic early contributions up to roughly `~3%` of total earnings; treat much higher third-party claims with skepticism):

- **Reward constraints:** Configure the reward as a non-random **Developer Product** valued around **`3–10` Robux**, granted strictly **after** a completed ad view—never tie rewarded video ads to randomized rolls or loot boxes.
- **Eligibility gates:** The experience needs at least **`2,000` unique monthly visitors**, an approved Maturity & Compliance questionnaire, and no free-form creation features; the publishing account must be `13+` with 2-Step Verification and ID verification enabled.
- **Design fit:** Pair rewarded ads with short-duration convenience perks (such as `10` minutes of `2x` soft currency, capped per day) so non-payers can participate in server events without destabilizing the paid economy.

### Session-Length Retention and ARPPU Benchmarks

Industry benchmarks (GameAnalytics 2025 Roblox report; third-party reported data, not official Roblox thresholds) show retention and monetization scale sharply with median session duration:

| Median Session Band | Typical D1 Retention | Typical D7 Retention | Typical ARPPU |
| --- | --- | --- | --- |
| `< 6` minutes | `~4–6%` | Low | `< $1` |
| `19–24` minutes | `11.5%` median (`18.2%` P90, `32.3%` P98) | `1.6%` median (`5.2%` P90) | `$1.71` median (`$3.42` P90; `$27–$31` P95–P98) |

**Actionable takeaway:** Adding systems that naturally extend engaged sessions into the `15–25` minute range without annoying timers—periodic server-wide events, creative plot building, and multi-tier collection indices—raises both retention and ARPPU far more reliably than adding extra currency packs. Verify live purchase flows on an alternate test account (creators automatically own their own Game Passes, masking normal store and starter-pack UI).
