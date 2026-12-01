---
title: Design Economy and Balance reference
---

<!-- tldr:start -->
Roblox economy, progression, RNG math, weapon TTK, and boss balance reference: cost/income pacing T(n)=C(n)/I(n), buy-max closed form, anchor solving, rebirth scaling, 2^53 precision and floor-based formatNumber, 7-tab balance spreadsheets, faucets/sinks, simulator/RNG growth ratio (1.05-1.20) and Robux map, geometric/pity/coupon/negative-binomial drop math with Monte Carlo Luau simulator, luck-collapse formulas, weapon STK/TTK breakpoints across range bands, and mobile-safe boss telegraphs, pattern bags, phase clamping, and group HP scaling.
<!-- tldr:end -->

## Progression Curves Rebirth and Big Numbers

Pacing is **time per step**: `T(n) = C(n) / I(n)`. Equal growth rates create a flat treadmill; design a **sawtooth** `T(n)` (steadily rising within a region, dropping sharply at each new income tier, rebirth, or region).

### Curve Families, Buy-Max, and Compounding

- **Families:** Linear `a + b*n`; Polynomial `a * n^k` (`k = 1.5–3`, RPGs); Exponential `a * r^n` (`r = 1.1–1.5`, simulators); Stepped exponential; Logistic/capped.
- **Buy-`k` geometric sum from index `n`:** `S = a * r^n * (r^k - 1) / (r - 1)`.
- **Buy-Max count for currency `M` (compute server-side):** `k = floor(log(M * (r - 1) / (a * r^n) + 1) / log(r))`.
- **Solve base from anchors:** `r = (P_end / P_start)^(1 / (n_end - n_start))`. Tiny base tweaks compound dramatically: `(r1/r2)^n` means `1.17` vs `1.16` is `+52%` at `n = 50` and `2.3x` at `n = 100`.
- **Worked zone ladder:** Region 1 `$2.5K * 3^(z-1)` to `$49.2M` (`z10`); Region 2 free boss portal (`z11`) then `$2.5B * 2.2^(z-12)` to `$1.37T` (`z20`). Target `8–12 min/zone`, enemy HP `+55%/zone`, cash `x1.6/zone`, starter kills `z1` regular in `3` hits, mini-boss `25x` HP, world boss `150x` HP.

### Rebirth Scaling and IEEE 754 Big Numbers

- For rebirth cost `R(k) = R0 * g^k` and multiplier `m(k)`, keep `m(k)` **geometric slightly below `g`** (e.g., `g = 2`, `m = 1.5^k` -> time grows gently by `1.33^k`; linear `m` causes `2^k` collapse; `m > g` causes runaway). Idle prestige root option: `currency = floor(sqrt(lifetimeCash / C0))`.
- **Keep on rebirth:** rebirth count/multiplier, index/collections/weapons/cosmetics, quests, fast-travel to furthest region. **Reset:** soft currency and gates. Show a clear now-vs-after diff with `RESETS` tags.
- **Precision:** Luau doubles are exact integers up to `2^53` (`~9.007e15`) and overflow at `~1.8e308`. Above `1e15`, compare with tolerance or log-space; never use large floats as table/DataStore keys.
- **Floor-based number formatter** (flooring prevents displaying `"1.00K"` when a player holds `999` and cannot buy a `1,000` item):

```lua
--!strict
local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc" }

local function formatNumber(n: number): string
	if n ~= n then return "NaN" end
	if n == math.huge or n == -math.huge then return if n > 0 then "inf" else "-inf" end
	local sign = if n < 0 then "-" else ""
	n = math.abs(n)
	if n < 1000 then return sign .. tostring(math.floor(n)) end
	local tier = math.min(math.floor(math.log10(n) / 3), #SUFFIXES - 1)
	local scaled = n / 10 ^ (tier * 3)
	local text = if scaled >= 100 then string.format("%d", math.floor(scaled))
		elseif scaled >= 10 then string.format("%.1f", math.floor(scaled * 10) / 10)
		else string.format("%.2f", math.floor(scaled * 100) / 100)
	return sign .. text .. SUFFIXES[tier + 1]
end

local function maxAffordable(money: number, a: number, r: number, n: number): number
	local first = a * r ^ n
	if money < first then return 0 end
	return math.floor(math.log(money * (r - 1) / first + 1) / math.log(r))
end
```

## Spreadsheets Faucets Sinks and Simulator Teardown

### 7-Tab Balance Sheet and Assertions

Organize balance sheets into 7 tabs (`Inputs`, `Ladder`, `Items`, `Rarity`, `Sources and sinks`, `Monetisation` measured in minutes saved, `Scenarios` for casual/average/grinder/payer). Never hand-type derived numbers; export directly to one config `ModuleScript`, and freeze hand-tuned passes against re-export.
- **Ladder columns:** `Gate = Gate0 * g^(z-1)`, `HP = HP0 * h^(z-1)`, `STK_sec = HP / DPS`, `KillsPerMin = 60 / (STK_sec + TravelSec)`, `IncomePerMin = KillsPerMin * Cash * Mult`, `MinToGate = NextGate / IncomePerMin`.
- **Sanity flags:** Flag `MinToGate > 3 * PrevMinToGate` (`"SPIKE"`), `STK_sec < 0.5` (`"ONE-SHOT"`), and cumulative hours exceeding target.
- **Power-law stat fit:** `Power = a * N^b` (`b = SLOPE(LN(Power), LN(Odds))`). At `b = 0.25`, a `10,000x` rarer item is `10x` stronger.
- **Pre-publish Studio assertions:** Run a check script asserting monotonic zone gates, anchor ceilings (e.g., stage 50 power <= target), and drop probability sum == `1.0`.

### Faucets, Sinks, and Expected Value

- Measure faucets (drops, quests, dailies, codes, Robux packs) vs sinks (shops, upgrades, consumables, fusion, trade tax, rebirth) per active player-hour. Keep non-play income (quests/gifts/offline) under **`~1/3`** of total income.
- **Inflation traps:** Codes, 2x weekends, and Robux currency sales are permanent faucets unless paired with sinks or isolated event currencies. Items also inflate without item sinks (fusing, salvaging, auto-delete). Good sinks feel like rewards, not taxes.
- **Expected Value (`EV = sum(value_i * weight_i / totalWeight)`):** EV is what the economy feels; variance is what the player feels. Model event **activity surges** too (a `+7%` EV event fish can flood an economy if players cast 3x more often). Normalize EV to coins or minutes saved; paid crate EV above price invites arbitrage, far below breaks trust.

### Simulator and RNG Genre Teardown Benchmarks

Test on phone first across `0–15 min`, `1 hour`, and next-day return:
- **Healthy clocks:** Inner loop `1–5 s` (`>10 s` silence early feels dead); upgrade `1–5 min` early (`5–15 min` late); zone `10–30 min` early; first rebirth `1–3 h`.
- **First 15-min beats:** `0:00–0:20` verb + reward -> `0:20–2:00` first upgrade -> `2:00–4:00` first RNG reveal -> `8:00–12:00` first gate -> `12:00–15:00` return hook + first soft offer. Red flags: purchase prompt before first upgrade, `>1` join pop-up, `>2` taps to core verb.
- **Growth ratio (`g / i` = price growth / income growth per zone):** `< 1.0` runs out fast; **`1.05–1.20`** healthy tension; `> 1.4` stall wall. Stack multipliers additively inside categories and multiplicatively across; active play should earn **`1.5x–3x`** AFK rate.
- **Reference Robux ladder:** Lucky Rolls `75`, More Cash `79`, Server Luck Boost `99`, Super Potions `199`, Fast Roll `299`, VIP `399`, Jackpot Roll `499`, Double Roll `599`, Direct Exclusive `799–999`, Anchor Bundle `1,499`.

## Rarity Ladders Pity Variance and Drop Math

### Geometric Waits, Variance, and Pity

For independent probability `p = 1 / N`, the chance of still missing after `n` rolls is `(1 - p)^n ≈ e^(-n / N)`:
- **Percentiles:** Median `p50 = 0.69 N`, Mean `= N` (at `n = N`, `63.2%` succeed and `36.8%` miss), `p90 = 2.30 N`, `p99 = 4.61 N` (`p99` is always `6.6x` median regardless of `N`; at `1%` odds, `13%` of players are still dry after `200` rolls).
- **Hard pity at `K`:** Reduces mean attempts to `N * (1 - (1 - p)^K)` (e.g., `N = 625`, `K = 1000` lowers mean to `499`). Always **persist pity counters** in the player profile (RAM-only counters reset on rejoin), define tier reset scope (separate Epic@10 vs Legendary@90 counters), and reflect pity in Roblox paid-random-item odds disclosures.
- **Use low variance** for core plannable income and **high variance + pity** for social-broadcast jackpots.

### Geometric Ladders, Luck Collapse, and Completion

- **Ladder ratios:** Use `r = 3–5` in early tiers (median wait `1–2` sessions to next unreached tier) and `r = 5–10` in top tiers. Pace on "tier or better": `p_T * r / (r - 1)`. Keep power scaling to **`1.25x–1.5x` per tier** (`2x^8 = 256x` breaks balance); differentiate top tiers with animations, abilities, and auras.
- **Lifecycle pacing:** Cumulative luck-weighted rolls `W(h) = sum(minutes * rollsPerMin * luck)`, with `P(>=1 by hour h) ≈ 1 - e^(-W(h) / N_T)`.
- **Luck inflation collapse:** Stacked luck `L` collapses `log_r(L)` tiers (`132x` luck on an `r = 5` ladder collapses `3.03` tiers, saturating top items and starving common crafting fodder). Fix via additive stacking inside categories, hard luck caps per progress band, or disclosed diminishing returns `1 + k * ln(L)`.
- **Coupon collector (`n` equal items):** `E[draws] = n * H_n` (`n = 5 -> 11.4`, `n = 10 -> 29.3` with `19.3` dupes, `n = 20 -> 72.0`, `n = 40 -> 171.1`). Reward milestones at `50% / 75% / 100%` and size duplicate sinks accordingly.
- **Fragment crafting (Negative Binomial):** Collecting `k` fragments at chance `p` has `mean = k / p` and relative spread `sd / mean ≈ 1 / sqrt(k)` (`k = 1 -> 100%`, `k = 5 -> 45%`, `k = 20 -> 22%`). Splitting one `1-in-1000` drop into `20` `1-in-50` fragments keeps the same mean while slashing bad-luck spread `5x`.

### Luau Pacing and Monte Carlo Simulator

```lua
--!strict
local Pacing = {}

function Pacing.atLeastOne(weightedRolls: number, oneIn: number): number
	return 1 - math.exp(-weightedRolls / oneIn)
end

function Pacing.percentile(oneIn: number, q: number): number
	return math.log(1 - q) / math.log(1 - 1 / oneIn)
end

function Pacing.simulate(oneIn: number, trials: number, pity: number?, seed: number?): { number }
	local rng = Random.new(seed or 1)
	local p = 1 / oneIn
	local samples = table.create(trials)
	for i = 1, trials do
		local n = 0
		repeat n += 1 until rng:NextNumber() < p or (pity ~= nil and n >= pity)
		samples[i] = n
	end
	table.sort(samples)
	return samples
end

return Pacing
```

## Time-to-Kill Math and Boss Fight Patterns

### Weapon STK, TTK, and Breakpoints

Never balance by paper DPS alone (`34` vs `33` damage on `100` HP jumps from `3` to `4` shots = `+33%` TTK for `-3%` damage):
- `STK = ceil(targetHP / damagePerShot)`
- `TTK = (STK - 1) / fireRate + ceil(STK / magSize - 1) * reloadTime` (`-1` because shot 1 fires at `t = 0`; reload term applies only when `STK > magSize`).
- `DPS_sustained = dmg * magSize / (magSize / fireRate + reloadTime)`.
- **Range bands:** Evaluate falloff (`lerp(maxDmg, minDmg, (r - start)/(end - start))`) at `5 / 15 / 30 / 50 / 80` studs for **body-only**, **mixed (e.g., 25% head)**, and **all-head** separately. Accuracy-adjusted TTK: `TTK_real ≈ (STK / accuracy - 1) / fireRate + ADS_time`.
- **Roblox TTK targets:** `< 0.3 s` body TTK feels unfair on mobile/high ping ("died behind cover"); **`0.4–0.8 s`** fits arena/casual Roblox shooters; **`1–2 s+`** fits hero shooters, battlegrounds, and RPG PvP. For PvE, fodder dies in `1–3` hits, elites in `5–15 s`, bosses in `1–4 min`; also track **time to die** (tension ratio). Change one variable per weapon per patch and export the sheet directly to the weapon data module.

### Boss Fight Design Patterns

Every boss should answer three questions: what it **tests**, what it **teaches**, and what it **gates** (gate bosses must be solo-viable). Test **one** skill per phase so mobile and no-VC stranger groups can read it.
- **Timing for mobile RTT (`100–250 ms`):** Single-target tell **`>= 0.5 s`**, room-wide tell **`1–3 s`**, tracking aim-lock **`>= 0.45 s`** before impact, punish window **`0.6–1.5 s`**. Use `6–11` total moves with clear color coding (red ground = melee, gold = unblockable, screen-edge + roar + safe circles = room-wide; raise indicators so boss body/thumbs don't obscure them).
- **Group scaling:** Target TTK first (`60–120 s` pop-up event, `2–4 min` region boss):
  `bossHP = sum(participantBladeDmg) * 2.2 * 95 * size_bonus` (`size_bonus = 1.00 / 1.12 / 1.24 / 1.36` for `1–4` players). Deal boss outgoing damage as a **percentage of each player's own max HP** so wide gear gaps stay fair. On late join, rescale `maxHealth` preserving current HP fraction; never lower HP on leave.
- **Anti-exploit, CC, and rewards:** Knocked-out players spectate teammates as ghosts; open-world mini-bosses reset after `20 s` empty and ignore out-of-arena damage; scale freeze CC down (`2 s` mob -> `0.5 s` boss) and convert pull ultimates to recoil. Pay partial rewards on timeout/loss (`6%` next gate win, `1.5%` loss, `60%` win if KO'd, `25 min` cooldown; per-player drops).
- **Pattern Bag + Untouchable Phase Gate:** Never repeat the same move twice, clamp HP at phase thresholds (`100–66%`, `66–33%`, `<33%` or `50%/20%`), ignore damage during transition, and start hazards only after transition ends:

```lua
--!strict
local rng = Random.new()
export type Bag = { items: { string }, pool: { string }, last: string? }
export type Phase = { at: number, name: string }

local function drawMove(b: Bag, valid: (string) -> boolean): string?
	if #b.items == 0 then
		b.items = table.clone(b.pool)
		rng:Shuffle(b.items)
		if #b.items > 1 and b.items[#b.items] == b.last then
			local j = rng:NextInteger(1, #b.items - 1)
			b.items[#b.items], b.items[j] = b.items[j], b.items[#b.items]
		end
	end
	for i = #b.items, 1, -1 do
		local id = b.items[i]
		if valid(id) then table.remove(b.items, i) b.last = id return id end
	end
	return nil
end

local function applyBossDamage(
	boss: { health: number, maxHealth: number, phaseIndex: number, transitioning: boolean },
	phases: { Phase }, amount: number, startTransition: (Phase) -> ()
)
	if boss.transitioning then return end
	local nextPhase = phases[boss.phaseIndex + 1]
	local floor = if nextPhase then nextPhase.at * boss.maxHealth else 0
	boss.health = math.max(boss.health - amount, floor)
	if nextPhase and boss.health <= floor then
		boss.phaseIndex += 1
		boss.transitioning = true
		startTransition(nextPhase)
	end
end
```
