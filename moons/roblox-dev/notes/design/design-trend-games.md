---
title: Design Trend Games reference
---

<!-- tldr:start -->
Complete 2026 trend-game reference: platform rules (RFY 28-day windows, first-play bounce, Kids/Select 250-play gate, May 2026 Paid Random Items odds/PolicyService, meme IP/clone risk), trend cycle and 7-day Studio MCP production playbook, live ops, and 15 viral/classic Roblox game teardowns with server-authoritative Luau snippets.
<!-- tldr:end -->

## 2026 Platform Rules Compliance and Discovery

Trust labels: **Roblox docs** (Creator Hub/DevForum/newsroom/filings), **Measured** (Roblox API snapshot 2026-10-29 08:06 UTC or named tracker), **Reported** (press/analysts/trackers), **Expert practice**, **Derived**, **Rule of thumb**, **Unverified**. Never present third-party revenue or retention ranges as official Roblox facts.

### Discovery (Recommended For You) and Platform Shifts

Over `90%` of traffic begins on Home; traffic peaks Saturdays; signals update within `~24 h` and impressions react a few days later [Roblox docs]. Since `2026-06-15`, RFY evaluates organic RFY joiners per-user over `D1`, `D2–7`, and `D8–28` windows [Roblox docs]:
- **Most important:** Play-through rate (PTR), **first-play bounce rate** (negative; `<60 s` and `61–180 s`), play days per user, playtime per user (capped at **`60 min/user/game/day`**).
- **Important:** Intentional co-play days (invites, joins, private/reserved servers — not matchmaking), qualified play sessions, **spend days per user**, Robux spent per user.
- Since `2026-08-20`, Home rewards games strong in **both** retention and fair progression-tied monetization [Roblox docs].
- **Ineligible / deprioritized:** No custom thumbnail; titles leading with giveaways/Robux; misleading thumbnails; metadata or place files closely resembling existing games. Known bot engagement is excluded and kicked (Aug 2026 enforcement wave) [Roblox docs].
- **Thumbnails & ads:** `2–5` active `1920x1080` (`16:9`, `<3 MB`) thumbnails for multi-armed-bandit personalization (`+8.5%` avg qPTR lift; needs `>= ~1,000 DAU` for signal) + `>=512x512` icon legible at `~150 px` [Roblox docs]. Ads Manager benchmarks: CPP `$0.007–$0.011`; Recent targeting needs `10k+` players, Lapsed `20k+`; use paid ads to seed organic samples, not rescue weak D1 [Reported (Naavik) / Roblox docs].

### Under-16 Reach Gate (Kids 5–8 / Select 9–15)

Since June 2026, new games launch in a **`16+`-only trial** until passing evaluation [Roblox docs]:
- Owner account age-checked, ID/facial verified, 2-Step Verification, good standing, and mandatory Maturity & Compliance questionnaire (unrated games are unplayable; crude humor beyond Mild locks out Kids 5–8).
- Refundable `1,000` Robux fee (refunded `90 d` after eligibility/payment) or `2` consecutive months of Plus/Premium (`50,000` Robux refundable for expedited review) [Roblox docs].
- **Threshold:** `250` unique plays by "highly engaged" age-checked users within `60` days (older May 2026 grandfathering used `500`, loss below `100`) [Roblox docs]. Seed day-one launch with `16+`-targeted ads and community creators.
- Global chat age checks (Jan 2026) restrict cross-age chat: design trading, gifting, and co-op to work chat-free (emotes, quick presets, trade UI) [Roblox docs / Derived].

### Paid Random Items (May 2026) and Policy Rules

Applies to any random item bought directly or indirectly with Robux — capsules, eggs, crates, spins, **probability modifiers** (luck passes/boosts, pity, rate-ups), and bundles containing any random item [Roblox docs, 2026-05-26]:
- Show **all outcomes and exact numerical odds summing to `100%`** before purchase (a Details/Info popup is OK; standalone `(i)` icon is not).
- Update displayed odds **dynamically** while luck/pity modifiers are active; every outcome must give value (no "nothing"). Treat paid server-luck events and paid roll speed-ups conservatively as in scope [Derived].
- Check `PolicyService:GetPolicyInfoForPlayerAsync` server-side, **fail closed**, cache per session, never hardcode countries, and gate paid-item trading separately via `IsPaidItemTradingAllowed`:

```lua
local PolicyService = game:GetService("PolicyService")

local function getPolicy(player)
	local ok, info = pcall(PolicyService.GetPolicyInfoForPlayerAsync, PolicyService, player)
	if not ok or type(info) ~= "table" then
		-- Fail closed: treat as restricted until we know otherwise
		return { randomRestricted = true, tradeAllowed = false }
	end
	return {
		randomRestricted = info.ArePaidRandomItemsRestricted == true,
		tradeAllowed = info.IsPaidItemTradingAllowed == true,
	}
end
```

- **Prohibited:** Simulated/actual gambling (no player wagers/coin-flips on units); off-platform trading; **removing purchased functionality without proper notice** (Fraud); rewarding under-13s for ads; ripping meme characters/UI/art (mechanics are generally not copyrightable, but UI layout, trade dress, and contested meme IP trigger lawsuits and takedowns) [Roblox docs / Reported (Bloomberg)].

### Revenue Math and Benchmarks

- **DevEx:** `$0.0038/Robux` (Sep 2025); `$0.005396/Robux` for `18+` spend in qualifying novel R15 games (trend clones unlikely to qualify); developers net `~$0.21–$0.27` per player dollar [Reported].
- **Creator Rewards:** `+5 Robux`/day per qualifying Active Spender (`>=10 min`, top 3 games that day); `35%` of first `$100` spend over `60 d` for new/reactivated users brought via share/direct/search links (`100+` avg DAU required) [Roblox docs].
- **Sanity ranges (no official cutoffs):** Platform median D7 `3.4–3.9%` (top quartile `7–8%`) [Reported]; simulator averages cited around D1 `25–32%` / D7 `11–14%` [Unverified]; if D1 `<20%` or bounce dominates, fix onboarding before adding content [Expert practice].

## Trend Anatomy Cycle and 7-Day Production Playbook

### Common Skeleton and One-Twist Rule

2025–2026 megahits (Grow a Garden `22.3M`, Steal a Brainrot `25.4–25.8M`, Steal An Egg `14.3M`, Plants vs Brainrots `8.65M`, Escape Tsunami `~5.0M` [Measured/Reported]) share one skeleton:
- **Core verb** legible in `<10 s` (grow, steal, run, hatch, fish, roll, tap) + **one-sentence twist** visible in the thumbnail.
- **Economy & scarcity:** Passive `$/s` units on a visible shared-server plot, `6–9` rarity tiers + multiplicative mutations/traits (Gold, Diamond, Rainbow), global restock clocks (`~5 min`), rebirth multipliers/slots, and offline earnings.
- **Session shape:** Trend hits average `15–16 min` (`~9 min` Keyboard Escape) vs `25–31 min` for deeper sims (Fisch, Bee Swarm) [Reported/Unverified]. Because RFY caps playtime at `60 min/day`, design for **several short daily returns** (restocks, offline income, daily claims).
- **Tension trade-off:** Theft creates strongest clips and highest exploit/frustration pressure; world hazards feel fairer; skill courses polarize approval (`73.6%` Tower of Hell) without hurting visits; no-loss loops score highest approval (`91–96%`). Pair every loss with counterplay (base lock, newcomer grace, steal-back, short round).

### Trend Cycle, Spotting Signals, and Clone Defense

- Originals reached multi-million peaks in `5–8` weeks, then decayed `90%+` to a floor while clones arrived within weeks (`~2,000` new games/day; `~1 in 50,000` hit Top 10 spend) [Reported]. Fast-follow only in the first `2–6` weeks with a clear twist; after peak, compete with a **new verb** [Derived].
- **Spotting signals:** Hourly CCU spikes (`>=3σ` above peers, `>=15%` own growth on rblxdb/RoMonitor/Rolimons/RoWatcher), weekend visit surges (`40M+`), YouTube/TikTok creator videos, Google Trends meme velocity, and `>=90%` approval + `25–30 min` sessions (longevity signal) [Reported / Expert practice].
- **Dead-trend check:** Original's 30-day peak `<10%` of ATH, each entrant peaks lower, plain clones stall under a few thousand CCU — yet the underlying **loop** normalizes and can be reskinned with a fresh twist (`Steal a Brainrot -> Steal An Egg`).
- **Title formulas:** `Verb + Noun` (`Steal An Egg`, `Ride A Pet`, `Fish It`), `Verb + X + for Brainrots` (crowded), `+1 [stat] [object] [verb]`, `Brand + REBORN`, seasonal bracket tags `[Halloween]`/`[UPD]`. Put `"$X/s"` or `"1 in N"` on thumbnails; write descriptions as numbered verb lists or update billboards.
- **Clone-wave defense:** Ship a new **mechanic** (not just bigger numbers) before clones copy the last one; own original art/characters; run weekly Saturday live ops + admin events; protect trust (no dupes/data loss).

### 7-Day Studio MCP Production Plan

Keep 11 core modules templated once (session-locked DataStore/receipts, data-driven economy config, one-table weighted RNG + live odds UI, `workspace:GetServerTimeNow()` restock/event clock, plot/slots, steal/trade state machine, rebirth, `PolicyService` monetization, UI kit, analytics, admin audit) and author **theme/characters/map/VFX/audio/thumbnails fresh every game** (never copy Toolbox kits — backdoor `require(assetId)` and duplicate-place deprioritization risk) [Roblox docs / Reported]:
- **Day 0:** Complete owner verification, 2SV, Kids/Select fee/plan; verify template DataStore in Studio via `execute_luau`.
- **Day 1 (Pick & Twist):** Audit 7–14 days of chart/video data; write 1-page brief, economy spreadsheet (first upgrade `<30 s`, first rebirth `~20–40 min` target), and one-sentence twist visible in the thumbnail.
- **Day 2 (Core Loop):** Build plot, spawner, buy-place-earn, offline earnings, and server-validated rate-limited remotes via `multi_edit`; verify rejoin save safety with `start_stop_play`.
- **Day 3 (Social, Rarity, Rebirth):** Wire steal/lock/carry or trade tickets, rarity/mutations, rebirth, and fail-closed `PolicyService`; record 2-player clip-able loop with `video_capture`.
- **Day 4 (Art, Juice, UI):** Generate original meshes/textures (`generate_mesh`, `generate_texture`, `generate_material`), reskin mobile-first UI (`~80%` mobile DAU [Reported]), apply **juice checklist** (rarity-colored number pops, `0.15–0.25 s` UI tweens, purchase burst, mutation shimmer, steal alarm/siren, rebirth moment, restock bell, rare-drop server announcement, mobile haptics); inspect phone screenshots via `screen_capture` to kill AI slop (gray baseplates, corner text, default buttons).
- **Day 5 (Monetization, Compliance, Live Ops):** Wire `2–4` passes (`2x`, VIP, slots), `3–6` products (starter pack, restock, luck boost with live odds), idempotent `ProcessReceipt`, restricted-user alternatives, server-time weekly event + owner-only `MessagingService` admin triggers, and `AnalyticsService` funnels.
- **Day 6 (Perf, QA, Metadata):** Low-end phone perf/streaming pass, local-server stress test, exploit audit, Maturity questionnaire, `5` distinct `1920x1080` thumbnails + `512x512` icon (`upload_image`), Experience Event listing.
- **Day 7+ (Launch & Live Ops):** Publish Saturday; run small Ads Manager `Maximize Plays` test (`16+` audience) + creator/friend seeding; read `24–72 h` PTR/bounce/D1 and fix the biggest funnel drop first. Ship weekly Saturday updates + visible countdowns; decide at D7/D28 to double down, pivot, or partner.

## Teardowns Steal Brainrot and Hazard Loops

All "now" stats measured 2026-10-29 08:06 UTC (off-peak Americas) via Roblox public API; peaks from named trackers.

### Steal An Egg (Steal-a-X + Speed-Gated Chase)
- **Snapshot [Measured]:** Created 2026-07-25; `7`-player servers; `950,103` CCU (#1), `9.78B` visits, `91.6%` rating; ATH `14.31M` (2026-09-19, RoStats, `~8 wk` from launch); `~16 min` avg session [Unverified]; passes `X2 MONEY 399`, `X2 GROWTH SPEED 467`.
- **Loop & twist:** Train permanent Speed on treadmill -> clear speed-gated biome -> grab egg & outrun guardian to safe line -> place in pen to hatch pet (`rarity x size x mutation` `$/s`) -> defend pen from other players' thefts. Splitting permanent personal Speed from stealable money keeps robbed players from feeling wiped.
- **Craft & tech:** Universal pet theme avoids meme IP disputes; `7`-player servers keep pens close and mobile pet animation budgets low. Validate biome speed gates, carry state, steal distance/cooldown, and guardian catch **server-side**; add newcomer theft grace and safe trade tickets (`IsPaidItemTradingAllowed`).

```lua
--!strict
-- Rejects an egg grab if the player's stored speed is below the biome gate.
local function canGrab(player: Player, biomeGate: number): boolean
	local speed = player:GetAttribute("Speed")
	if typeof(speed) ~= "number" then
		return false
	end
	return speed >= biomeGate
end
return { canGrab = canGrab }
```

### Plants vs Brainrots (Renamed Plants & Brainrots — Planting + TD Conversion)
- **Snapshot [Measured]:** Created 2025-08-01 (Splitting Point - PVB); `5`-player servers; `2,485` CCU, `4.72B` visits, `94.8%` rating; ATH `8.65M` (2025-10-11, Rolimons); passes `VIP 249`, `Extra Inventory Space 149`.
- **Loop & twist:** Buy seeds from shared rotating shop -> plant in lanes -> plants knock out walking brainrots -> **every defeated enemy joins your collection and earns `$/s`** -> boss every `500` knockouts [Unverified] -> rebirth resets cash/brainrots while **keeping plants/gear** for `+50%` luck/money + card slot [Unverified].
- **Craft & tech:** Keeping defense across rebirth prevents reset abandonment (show a keep/reset confirm panel). Avoid parody titles (renamed Apr 2026 away from a famous brand [Unverified]). Move lane enemies as server data paths, render client-side; format big numbers early; disclose odds on paid card/seed packs and paid random shop restocks.

### Escape Tsunami for Brainrots (Brainrot Collection + World Hazard Clock)
- **Snapshot [Measured]:** Created 2025-12-15; `8`-player servers; `3,653` CCU, `5.74B` visits, `83.1%` rating; ATH `~5.0M` (2026-01-24, Rolimons, `~6 wk` from launch); passes `129–888` Robux (VIP/VIP+, shields, double-jump coil, speed, anti-wave, harpoon/shockwave).
- **Loop & twist:** Sprint down rarity-zoned track -> grab up to carry cap -> race back to base or pit stops before tsunami sweeps carried units (placed units stay safe) -> buy speed/carry/slots -> rebirth. Swapping PvP theft for a world hazard keeps clip-ready tension with far less griefing.
- **Craft & tech:** Keep paid tools acting on the hazard/buyer (avoid player-griefing knockback); disclose Lucky Blocks/Spawn Machines if paid; enable `StreamingEnabled` on long tracks; resolve wave hits server-side from a deterministic clock:

```lua
--!strict
-- Shared wave schedule: every server and client derives the same wave phase.
local WAVE_PERIOD = 45 -- seconds between waves, rule of thumb
local function wavePhase(): (number, number)
	local now = workspace:GetServerTimeNow()
	local index = math.floor(now / WAVE_PERIOD)
	local secondsLeft = WAVE_PERIOD - (now % WAVE_PERIOD)
	return index, secondsLeft
end
return { wavePhase = wavePhase }
```

### Ride A Pet (Pet Collection = Vehicle Speed)
- **Snapshot [Measured]:** Created 2026-04-14; `6`-player servers; `17,786` CCU, `435.9M` visits, `96.2%` rating; peak `1.42–1.6M` (Sep–Oct 2026, `5 mo` slow build before `+1,753%` breakout week); `~15 min` avg session [Unverified]; only `Infinite Radar 399` on sale (auto-collect/instant-hatch/backpack off sale).
- **Loop & twist:** Your hatched/mutated pet **is** your mount — faster pets unlock further zones with rarer eggs, so progression is felt in movement, not menus.
- **Craft & tech:** Seat/weld to light pet rigs with client-owned mount physics + server-known max speed checks; lock egg claims server-side so two players cannot dupe one egg; stream wide maps; design ramps/shortcuts per zone and two-seat mounts for co-play days.

## Teardowns Incrementals Clickers Fishing and RNG

### +1 Speed Keyboard Escape (+1 Incremental + Skill Obby + Cosmetic Ladder)
- **Snapshot [Measured]:** Created 2026-01-18; `22`-player servers; `24,955` CCU, `6.61B` visits, `96.7%` rating; ATH `7.26M` (2026-07-18, Rolimons; `6.36M` concert [Unverified]); `~9 min` session; `64` fixed-price passes (`19–2,999` trails/auras, treadmills `79–1,199`, `Wins x2 95`, `Trade Booth 159`, `Soundpacks 85`).
- **Craft & tech:** Every step adds `+1` speed, making the giant keyboard course **harder to steer** so failure still builds power. Key-click audio + concrete object-as-world read at `150 px`. Wide fixed-price cosmetic ladder (`19–2,999`) drives spend days with zero PRI load (gate paid-cosmetic booths via `IsPaidItemTradingAllowed`). Use thicker collision to prevent tunneling; add hide-others' trails; check exploit caps against server-known speed:

```lua
--!strict
-- Server-side +1 per step: grant speed by distance travelled, capped per tick.
local MAX_STEP_PER_TICK = 40
local function speedGain(lastPos: Vector3, newPos: Vector3, mult: number): number
	local credited = math.min((newPos - lastPos).Magnitude, MAX_STEP_PER_TICK)
	return math.floor(credited / 4) * mult -- 1 step per 4 studs
end
return { speedGain = speedGain }
```

### Tap Simulator REBORN (Pure Clicker Relaunch)
- **Snapshot [Measured]:** Created 2026-08-04; `10`-player servers; `35,435` CCU (#25), `26.7M` visits, `94.4%` rating; peak `~73.8k` (Rotrends); `~1,330` CCU/M visits implies long idle runs; luck/egg passes (`Lucky 249`, `Super Luck 799`, `Secret Hunter 1,999`, `Magic Eggs 1,799`, `x8 Hatch 995`, storage/equip `79–749`).
- **Craft & compliance:** Luck passes are probability modifiers requiring numerical effects and live-updating egg odds; indirect Robux paths make eggs PRI (`100%` odds + fail-closed `PolicyService`). Keep auto-clicker earnable, format big numbers day one, and batch/cap taps server-side (clear `lastBatch[player]` on `PlayerRemoving`):

```lua
--!strict
local MAX_TAPS_PER_SECOND = 15
local lastBatch: { [Player]: number } = {}
local function acceptTaps(player: Player, claimed: number, now: number): number
	local last = lastBatch[player] or now
	lastBatch[player] = now
	local allowed = math.floor(math.clamp(now - last, 0, 2) * MAX_TAPS_PER_SECOND)
	return math.clamp(math.floor(claimed), 0, allowed)
end
return { acceptTaps = acceptTaps }
```

### Fish It (Frictionless Fishing + "1 in X" Odds)
- **Snapshot [Measured]:** Created 2024-10-21; `20`-player servers; `58,603` CCU (#13), `4.81B` visits, `82.8%` rating; ATH `2.72M` (2025-12-07, Rolimons; `50k->1M+` Aug–Dec 2025); `~30 min` session [Unverified]; passes `Luck 50/245/545`, `More Mutations 295`, `Sell Anywhere 315`, `VIP 445`, `Hoverboat 225`.
- **Craft & tech:** Auto-equip rod, 2-step click cast/reel, close islands, quest arrows, and `"1 in 4,000,000"` [Unverified] rarity display turn denominators into shareable stories. Roll catches/mutations server-side; sanity-check reel timing; keep boats light and fish in UI; diminish AFK auto-fish; show live boosted odds on all luck passes, gacha, and crates.

### Sol's RNG (One-Button Aura Roller + Biomes)
- **Snapshot [Measured]:** Created 2023-12-03; `20`-player servers; `32,339` CCU (#27), `2.26B` visits, `91.4%` rating; tracker peak `156k` (2026-04-25); `400+` auras (`1 in 180M` -> `1 in 30M` in biome [Unverified]); passes `VIP 249`, `VIP+ 350`, `Quick roll 100`, `Season VIII 499`, `Starter 49`, `Merchant TP 40`, `Invisible Gear 80`.
- **Craft & tech:** Free rolling is earned randomness, but disclose odds + `PolicyService` conservatively for `Quick roll`, paid luck, or random season rewards. Crafting sinks duplicates into gear; biomes run on server time; free private servers boost co-play. Add hide-others/LOD for 20-player aura VFX and drive rolls + `"1 in N"` UI from one integer-weight table:

```lua
--!strict
type Entry = { id: string, weight: number }
local function roll(entries: { Entry }, rng: Random): string
	local total = 0
	for _, e in entries do total += e.weight end
	local pick = rng:NextInteger(1, total)
	for _, e in entries do
		pick -= e.weight
		if pick <= 0 then return e.id end
	end
	return entries[#entries].id
end
local function oneIn(entries: { Entry }, id: string): number
	local total, w = 0, 0
	for _, e in entries do
		total += e.weight
		if e.id == id then w = e.weight end
	end
	return if w > 0 then total / w else math.huge
end
return { roll = roll, oneIn = oneIn }
```

### Bee Swarm Simulator (Evergreen Collect-and-Convert Classic)
- **Snapshot [Measured]:** Created 2018-03-21 (solo dev Onett); `6`-player servers; `30,338` CCU (#32), `4.63B` visits, `95.6%` rating; Beesmas winter peaks `~200–265k` [Unverified]; `25–31 min` session [Unverified].
- **Craft & tech:** Slow updates + deep bear quest chains + yearly ritual outlast spike-and-fade clones. Bee count gates fields; track hive outputs server-side and animate bees client-side; batch pollen number pop-ups; disclose `x2 ticket chance` / paid egg odds in-game, not only on wikis.

## Teardowns Obbies Sandboxes Rounds and Social

### Tower of Hell (No-Checkpoint Procedural Tower Obby)
- **Snapshot [Measured]:** Created 2018-06-18; `20`-player servers; `29,815` CCU (#33), **`29.29B` visits** (highest in batch), `73.6%` rating (deliberate difficulty polarizes votes without hurting replay); tracker peak `45k` (Aug 2025, RoWatcher); passes `Haunted Bundle 480`, `Double Coins 195`, `Coils Bundle 90`.
- **Craft & tech:** Short timed rounds reset frustration; private-server shop-lock enables pure runs. Build fixed-height modular sections with entry/exit attachments; validate finishes server-side (height + time); keep consistent colorblind-safe kill-part colors; assemble distinct sections without replacement:

```lua
--!strict
-- Pick N distinct tower sections by weight for this round.
type Section = { name: string, weight: number }
local function pickSections(pool: { Section }, count: number, rng: Random): { string }
	local picked: { string } = {}
	local remaining = table.clone(pool)
	for _ = 1, math.min(count, #remaining) do
		local total = 0
		for _, s in remaining do total += s.weight end
		local r = rng:NextNumber() * total
		for i, s in remaining do
			r -= s.weight
			if r <= 0 then
				table.insert(picked, s.name)
				table.remove(remaining, i)
				break
			end
		end
	end
	return picked
end
return { pickSections = pickSections }
```

### Ink Game (100-Player Event Elimination Show)
- **Snapshot [Measured]:** Created 2024-12-31; `100`-player servers; `9,435` CCU, `3.37B` visits, **`22.53M` favorites** (`~1:150` fav/visit ratio — event bookmarking), `79.2%` rating; ATH `810,470` (2025-08-31, Rolimons); passes `Permanent Guard 799`, `VIP 649`, `Glass Vision 649`, `Private Server+ 499`, `2x Vote 249`, `Tag/Emotes 199`.
- **Craft & tech:** Group vote chooses among `3` endings; playable Guard role doubles content without new maps; Private Servers boost RFY co-play. Keep 100-player arenas simple with unreliable cosmetic remotes, strong spectator camera, and latency-tolerant server elimination checks. Prefer cosmetic passes over in-round info/vote weight to protect approval; keep visual identity original and answer Maturity honestly for deadly framing.

### Natural Disaster Survival (Evergreen Round Survival Classic)
- **Snapshot [Measured]:** Created 2008-03-28 (Stickmasterluke); `30`-player servers; `4,389` CCU, `4.53B` visits, `90.8%` rating; only `3` passes (`60`, `80`, `95` Robux). (2026 descendant *What If Disasters* hit `10,568` CCU.)
- **Craft & tech:** Random map x random disaster pairing teaches itself in one round. Keep 30-player destruction cheap via pre-broken models, batched unanchoring, debris caps, and destroying the entire round folder every reset (flat memory across `50+` rounds); add disaster telegraphs + shake/flash comfort toggles.

### Build A Boat For Treasure (Goal-Driven Building Sandbox)
- **Snapshot [Measured]:** Created 2016-11-02; `7`-player servers; `10,563` CCU, `5.24B` visits, `93.4%` rating; ATH `89,627` (2021-04-02, RoWatcher); passes `Gold Multiplier 500`, `3` characters `250` each (save slots off sale); tiered group perks.
- **Craft & tech:** Giving a creative sandbox a clear destination ("reach the treasure") solves blank-canvas paralysis and makes failure hilarious. Validate grid placement server-side with per-player part budgets; weld into assemblies on launch and set network ownership deliberately; serialize builds as compact block lists (type, grid pos, rot), never instances; add mobile undo/symmetry/test-float helpers.

### Fling Things and People (Zero-Progression Physics Toy)
- **Snapshot [Measured]:** Created 2021-06-16; `25`-player servers; `31,720` CCU (#28) **one full year after its last update stamp**, `3.68B` visits, `80.4%` rating; tracker peak `71k` (2026-09-06, RoWatcher); passes `Farther Reach 460`, `Toys Limit 400`, `Coins 400`, `Escape Faster 240`, `House Saves 120`, `Infinite House Time 100`, `Line Color 95`.
- **Craft & tech:** Proves an emergent toy where other players are the props outlives content treadmills. Validate grab distance/rate server-side, clamp extreme fling velocities, cap/clean up props per player, pair ragdolls with an escape mechanic, safe zones/houses, and a personal no-grab consent toggle.

### PLS DONATE (Social Generosity Stage)
- **Snapshot [Measured]:** Created 2022-02-05; `28`-player servers; `2,343` CCU, `5.26B` visits, `93.0%` rating; passes `49–699` (signs, boombox, cart, painter) + `100,000` prestige sign (`Spinning Wheel` off sale). Store notes Roblox Plus requirement, `500/day` & `1,000/mo` caps (`10x` with 2SV), and parental approval for under-18s [Measured as stated on store page].
- **Craft & tech:** Server-authoritative one-booth-per-player ownership with leave cleanup; filter **every** sign text per viewer via `TextService`; record platform donation events idempotently keyed by event ID so leaderboards never double-count; never add wagering/undisclosed wheels; show anti-scam and gift-not-trade warnings.
