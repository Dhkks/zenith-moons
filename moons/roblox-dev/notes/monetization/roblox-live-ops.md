---
title: Roblox Live Ops reference
---

<!-- tldr:start -->
> [!tldr] TL;DR
> - Plan for 2026 publishing gates (age check, 2SV, Kids/Select trial starting 16+ only), preserve unknown save fields against version skew, and use bleed-off restarts for outdated servers.
> - Keep event calendars, feature flags, and patch notes as validated JSON in `ConfigService` (UTC timestamps, code defaults, reject bad updates without wiping live state).
> - Build battle passes with 15–20% XP slack, retroactive mid-season upgrades, idempotent claims, lazy finalization, and guaranteed boundary receipt resolution.
> - Split profiles into `Permanent` and `Season`, roll over lazily by `seasonId`, never wipe paid value/receipts/settings, and make the in-game What's New panel your canonical patch note.
<!-- tldr:end -->

## Publishing Audiences Version Skew and Server Restarts

Platform requirements as of October 2026 (verify live thresholds on Creator Hub Audience Reach):
- **Limits:** `100 MB` per place; max `5` never-before-released games/day per creator; up to `10` early testers.
- **Base release (Roblox 16+ & Trusted Friends):** Creator account `>= 2` days old, good standing, age check (facial estimation or ID), answer age-restricted question ("No" -> `Content May Vary`, 16+ only; "Yes" -> full Maturity Questionnaire).
- **All ages (adds Roblox Select 9–15 & Roblox Kids 5–8):** Age verification (facial `< 18`, government ID `18+`), **2SV on**, full questionnaire (`Minimal`/`Mild` for Kids; up to `Moderate 9+` for Select), **2 consecutive months of Plus/Premium OR refundable per-game fee** (1,000 R$; expedited 48 h review 50,000 R$), and passing the **Kids and Select evaluation** (starts 16+ only; requires highly engaged age-checked players over 60 days; 25 highly engaged players/60 days to retain eligibility).
- **Soft launch:** Set Public + enable "Exclude from Recommended For You" under `Audience -> Advanced` to test with controlled cohorts before opening discovery.
- **Group ownership:** Use a group from day one for multi-dev projects; moving ownership later breaks animation/audio permissions and product IDs.

### Version Skew & Release Routine
Publishing starts new servers on the new build while old servers keep running:
- **Save schema changes:** Old code must preserve unknown fields, or restart outdated servers (`Server Management -> Restart Servers`, outdated only, `1–60 min` bleed-off; `5–15 min` typical).
- **New dev products:** Old servers return `NotProcessedYet` for unknown product IDs; receipts wait for a new server.
- **Cross-server messages / live config:** Version message payloads and keep live config backward-compatible.
- **Release checklist:** Clear QA test-profile switches; publish at low-traffic weekday hour; monitor error & economy dashboards for 1 hour; keep previous Version History ready for rollback.

## Event Calendars UTC Schedules Notifications and Codes

### Platform Tools & Limits (Oct 2026)
- **Experience Events:** Up to **10** ongoing/upcoming events at once; unique thumbnail recommended; `Notify Me` sends inbox/push alerts; `player:GetJoinData().GameJoinContext.EventId` attributes joins. **Trending Events** requires started `< 7` days ago, `1,000+` RSVPs, public. **Off-platform featuring** requires submission `>= 7` days ahead (do not edit after submitting).
- **Update announcements:** Max **60 characters**, at most **1 every 3 days**; be specific (not "bug fixes").
- **Experience notifications:** Recipients **13+** and opted in (`100+` visits). Call `ExperienceNotificationService:CanPromptOptInAsync()` (in `pcall`) + `PromptOptIn()` at a value moment (e.g. starting an offline timer; 30-day cooldown per user). Templates `<= 99` chars, `launchData <= 200` bytes, **1/user/day**, personalized to player activity, **no dark patterns** (no generic promos or false urgency).

### Throughput, Reuse & Validated JSON Calendar
- Split planning into **Roadmap** (quarter), **Event Calendar** (month/season, machine-readable), and **Work Plan** (week). Budget **30–40%** of live team capacity for maintenance + **1 buffer week/month**.
- Mostly run config-only multipliers, deterministic rotations, and reskins; cap at 1 mechanic/content event per month. Space multipliers so players do not stop playing weekdays. Enforce overlap rules: max 1 headline event at once, capped combined multipliers, no major publish in first 48 h of a headline event.
- Store calendar as JSON in `ConfigService` with UTC seconds and permanent IDs. Validate on load (reject duplicate IDs, `endsAt <= startsAt`, overlapping headlines—keep previous valid calendar on error):

```lua
--!strict
-- ServerScriptService/Live/Calendar: deterministic UTC queries + capped multipliers
local MAX_COMBINED = { xp = 3, luck = 3, coins = 3 }
local function combinedMultiplier(events: { any }, stat: string, now: number): number
	local m = 1
	for _, e in events do
		if now >= e.startsAt and now < e.endsAt and e.multipliers and type(e.multipliers[stat]) == "number" then
			m *= e.multipliers[stat]
		end
	end
	return if MAX_COMBINED[stat] then math.min(m, MAX_COMBINED[stat]) else m
end
```

### Redemption Codes
Validate server-side (normalize case/whitespace), record redeemed code IDs once per player in profile, enforce UTC expiry windows (answer `"expired"` vs `"invalid"`), and post codes on-platform (Community, events, update notes—never external handles in-game).

## Battle Pass and Season Pass Architecture

### Roblox Guidance & XP Budget Math (Oct 2026)
- Start with **~1-month seasons**, **>= 1 week rest** between seasons, **~10 tiers**, auto-enrolled free track, daily missions across `>= 3` categories (never requiring hard currency), retroactive mid-season premium upgrades, auto-grant of unclaimed reached rewards at season end, and final-week double XP catch-up.
- **XP budget:** Define target player (`D = 30` days, `p = 5/7` play days, `m` XP/play day). Set total free XP `T = 0.80–0.85 * D * p * m` (15–20% slack for missed days). Avoid making premium solely a speed-up on a shared ladder—add premium-only bonus tiers (`11–15`) to soak extra mission XP.
- **Rewards:** Instant tier-1 free claim + free capstone; keep premium mostly cosmetic (no PvP stat power); avoid paid random items inside premium tiers (otherwise the whole pass requires odds disclosure and `PolicyService` gating). Only call final rewards `"exclusive"` if truly retired forever.

### Developer Product vs Pass & Boundary Receipts
Prefer **one developer product** recording `premium[seasonId] = true` + `premiumReceipt` inside the profile. Never return `NotProcessedYet` forever if a receipt lands after `endsAt`—either disable the buy button 10 minutes before season end, or grant to the ended season and auto-claim immediately.

```lua
--!strict
-- ServerScriptService/Season/SeasonService (keyed by permanent seasonId; string keys avoid sparse arrays)
local SeasonService = {}
function SeasonService.tierFor(def: any, xp: number): number
	local reached = 0
	for i, t in def.tiers do if xp >= t.xp then reached = i else break end end
	return reached
end
function SeasonService.addXp(data: any, def: any, amount: number, now: number)
	if now < def.startsAt or now >= def.endsAt or amount <= 0 then return end
	local mult = if def.catchUpFrom and now >= def.catchUpFrom then 2 else 1
	local s = data.Seasons[def.id]
	s.xp += math.floor(amount * mult)
end
function SeasonService.claim(data: any, def: any, idx: number, isPrem: boolean): boolean
	local s, t = data.Seasons[def.id], def.tiers[idx]
	if not t or SeasonService.tierFor(def, s.xp) < idx then return false end
	local k = tostring(idx)
	local bag, reward = if isPrem then s.claimedPremium else s.claimedFree, if isPrem then t.premium else t.free
	if (isPrem and not s.premium) or not reward or bag[k] then return false end
	bag[k] = true -- mark first, then grant, no yield
	Rewards.apply(data, reward)
	return true
end
function SeasonService.finalize(data: any, def: any)
	-- Lazy on profile load after endsAt; safe to call repeatedly
	local s = data.Seasons[def.id]
	for i = 1, SeasonService.tierFor(def, s.xp) do
		SeasonService.claim(data, def, i, false)
		if s.premium then SeasonService.claim(data, def, i, true) end
	end
	s.finalized = true
end
return SeasonService
```

## Feature Flags Staged Rollouts and Kill Switches

### Four Flag Kinds & Safe Defaults
| Kind | Default on config failure | Lifetime |
|---|---|---|
| **Release flag** | **Off** (hides unfinished work) | Weeks; delete after 100% |
| **Ops / Kill switch** | **On** (keeps live system running) | Permanent; test quarterly |
| **Experiment flag** | Control variant | 14–60 days |
| **Permission flag** | **Off** (testers/admins) | Long-lived |

Use positive names (`tradingEnabled`, not `disableTrading`). Keep incident kill switches as individual boolean keys in `ConfigService` (clear dashboard history); pack release flags into one JSON key with `percent`, `allow`, `minBuild`, `owner`, `removeBy`.

### Sticky Bucketing + `minBuild`
Never use `math.random` (players flicker between sessions) or one global salt (same 10% test every feature). Hash `flagName:userId` with 32-bit djb2:

```lua
--!strict
-- ServerScriptService/Live/Flags (evaluate once per session for UI; kill switches apply immediately)
local BUILD = 415 -- bump every publish
local function hash32(s: string): number
	local h = 5381
	for i = 1, #s do h = (h * 33 + string.byte(s, i)) % 4294967296 end
	return h
end
local function isFlagOn(defs: any, name: string, player: Player): boolean
	local d = defs[name]
	if not d or BUILD < (d.minBuild or 0) then return false end -- release flags default OFF
	if table.find(d.allow or {}, player.UserId) then return true end
	return (hash32(`{name}:{player.UserId}`) % 10000) < (d.percent or 0) * 100
end
```
- **Server decides, client renders:** Replicate only evaluated booleans, never the raw flag JSON (leaks unreleased features).
- **Staged rollout:** `0% Dark launch -> Internal allowlist (1–3 d) -> Canary 1–5% (1–2 d, catch crashes/breakage—not lift at small DAU) -> Wide 25–50% (2–4 d) -> Full 100% -> Cleanup`. For server-wide features, bucket by `game.JobId`.
- **What flags cannot roll back:** Data written in a new schema (use **expand-and-contract**: read both -> write new -> drop old), over-granted currency, completed purchases, or sent notifications.
- **Flag debt:** Cap active release flags at `~10`, remove flags + old code paths the release after 100%, test both on/off paths in Studio (`SetTestingValue`), and write publish messages on every config change.

## Economy Resets Seasonal Wipes and Lazy Rollover

### Reset Ladder & Non-Negotiables
Prefer low-trust-cost resets: `Leaderboard season -> Ranked soft reset -> Opt-in seasonal realm -> Currency reset -> Progress wipe -> Full wipe (beta->launch only)`.
- **Non-negotiables:** (1) Never strip Robux purchases without equal/better compensation; (2) Never wipe receipts/purchase logs; (3) Preserve user settings; (4) Announce 3–4 weeks ahead with a "what stays / what goes" table; (5) Award a permanent veteran badge/title/frame.

### Permanent vs Seasonal Split & Lazy Rollover
Split profiles into `data.Permanent` (`Cosmetics`, `Purchases`, `Badges`, `Settings`, `SeasonHistory`) and `data.Season` (`Id`, `Coins`, `Level`, `Zones`, `Items`) from day one. Never run a mass batch job—roll over lazily inside the session lock on next load:

```lua
--!strict
-- ServerScriptService/Season/SeasonRollover (idempotent on seasonId; never rolls early)
local function applyRollover(data: any, current: { id: string, startsAt: number }, now: number): boolean
	local s = data.Season
	if (s and s.Id == current.id) or now < current.startsAt then return false end
	if s then
		data.Permanent.SeasonHistory[s.Id] = { level = s.Level, zones = #s.Zones, endedAt = now }
		if (s.Level or 1) >= 50 then data.Permanent.Badges[`title_{s.Id}_veteran`] = true end
	end
	data.Season = { Id = current.id, Coins = 0, Level = 1, Zones = {}, Items = {} }
	return true
end
```
- **Leaderboards:** Create a new `OrderedDataStore` per season (`Coins_S2`, `PvP_W<week>`)—never clear old stores.
- **Ranked soft reset:** `new = anchor + (old - anchor) * k` (`k` in `0.5–0.75`), paired with placement matches and peak-rank permanent rewards.
- **Currency conversion:** Stop selling resettable currency packs `~1 week` ahead (via kill switch), exempt recent packs, simulate conversion on real profile samples (tier/cap to prevent hoarder windfalls), and show a **personal welcome screen** with the player's exact trade ("Your 1.2M coins became Gold Vault frame + 3-day 2x XP").

## Patch Notes What's New Panel and Incident Comms

### Channel Strategy & Writing Rules
- Make the **in-game What's New panel** your canonical patch note (reaches under-13s and avoids 2026 external-link bans). Derive the 60-character update announcement, event description, and description `"NEW:"` line from it.
- **Structure:** Headline -> New (3–6 bullets with locations) -> Changes (exact numbers) -> Fixes (player-reported) -> Known Issues. Never write vague `"bug fixes and improvements"`.
- **Hard messages:**
  - **Nerfs:** Exact numbers + 1-sentence reason + compensation (mandatory if Robux-bought; respec/material refund if earned) + follow-up window.
  - **Removals:** Announce before removing, name replacement, preserve/convert paid items.
  - **Mistakes:** What happened, who is affected, what you are doing + realistic timeframe, compensation (state process fix, not "never again").
  - Never silently lower drop rates or stats (dataminers find it; paid odds changes without disclosure violate policy).

### Config-Driven `WhatsNew` & Incident Banners
Store versioned notes JSON in `ConfigService` (integer `version` only increments so typo fixes do not re-trigger the popup). On profile load:
```lua
--!strict
-- Server: show once per version, skip brand-new players, mark before firing to never nag
local function showWhatsNew(player: Player, data: any, latest: any, isNewPlayer: boolean, remote: RemoteEvent)
	if not latest or (tonumber(data.NotesSeen) or 0) >= latest.version then return end
	data.NotesSeen = latest.version
	if not isNewPlayer then remote:FireClient(player, latest) end
end
```
- Show the integer **build number** in Settings for support tickets.
- **Live incident banner:** Driven by a `ConfigService` string (reaches servers in ~1 min), `< 120` chars for phones: what is affected, what is safe, what to do, when you will update. Always pair kill switches with a visible reason.
- **Maintenance restart:** Show a 30–60 s countdown with update headline, save profiles, then teleport players to updated servers.
