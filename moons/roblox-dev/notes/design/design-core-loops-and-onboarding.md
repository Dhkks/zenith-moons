---
title: Design Core Loops and Onboarding reference
---

<!-- tldr:start -->
Roblox core loop, onboarding, retention, telemetry, social play, and ethical trust reference: 4 loop layers, Discovery ranking signals (PTR, 0–180 s bounce, 60 min/day cap, Creator Rewards 10-min rule), single pop-up gate, AnalyticsService wrappers, Onboarding state machine with device tokens, genre first-5-minute matrix, UTC daily/playtime/offline/feature-flag patterns, cached IsFriendsWithAsync boosts, shared damage ledgers, PolicyService checks, and server purchase-offer guards.
<!-- tldr:end -->

## Core Loops Discovery Signals and Telemetry

A Roblox core loop must fit in one sentence of concrete hand verbs where every output feeds an input. Structure play across four nested layers:

| Layer | Cadence | Target Behavior |
|---|---|---|
| Micro | `5–30 s` | Core verb + immediate reward (`<30 s` to first reward, `<100 ms` input response, `3+` anim/pitch variants) |
| Short | `5–10 min` | Spend visibly changes the verb or reach (new zone/tier/tool; avoid invisible `+3%` bumps) |
| Session | `15–45 min` | `2–4` secondary loops (quests, crafting, events) feeding back into core when short loop slows |
| Long | Days–weeks | Rebirth, realms, collection index, leaderboards — visible from minute 1–2 |

### Roblox Discovery Signals and Session Shape

Home "Recommended for You" ranks experiences by per-user averages:
- **Highest weight:** Play-through rate (PTR), **first-play bounce rate** (negative: `<60 s` and `61–180 s`), **play days per user** (`D1`, `D2–7`, `D8–28`), and **playtime per user** capped at **`60 min/user/game/day`** (AFK beyond 60 min gives zero ranking credit).
- **Secondary signals:** Intentional co-play days, qualified play sessions, spend days, Robux spent/user.
- **Creator Rewards** (replaced Premium Payouts July 24, 2025) pays for qualifying users spending `>= 10 min`. Still make 5-minute phone sessions complete a meaningful goal.
- **Retention cohorts:** Always compare by join-date cohort (`D1` = FTUE/loop/perf, `D7` = mid-game goals, `D30` = content cadence/social), never blended daily totals. Separate active time from AFK time in custom telemetry. Small cohorts (~80 users) swing by noise.
- **Single Pop-Up Gate:** Block automatic pop-ups during onboarding (default first `180 s`), over panels/reveals/cutscenes/death, in combat, or within `8 s` of another pop-up. Cap loading screens at `12 s` (skip at `5 s`, new players in at `8 s`); disable long intro cutscenes (a `27 s` intro wrecked bounce).

### Server Loop Telemetry (`AnalyticsService`)

Older `Fire*` analytics methods are deprecated. Log authoritative facts server-side using `AnalyticsService` (never per-frame; keep names immutable; pass post-change `balance` to `LogEconomyEvent`):

```lua
--!strict
local AnalyticsService = game:GetService("AnalyticsService")
local LoopTelemetry = {}

function LoopTelemetry.earn(player: Player, currency: string, amount: number, balance: number, how: string)
	AnalyticsService:LogEconomyEvent(
		player, Enum.AnalyticsEconomyFlowType.Source, currency, amount, balance,
		Enum.AnalyticsEconomyTransactionType.Gameplay.Name, how
	)
end

function LoopTelemetry.spend(player: Player, currency: string, amount: number, balance: number, sku: string)
	AnalyticsService:LogEconomyEvent(
		player, Enum.AnalyticsEconomyFlowType.Sink, currency, amount, balance,
		Enum.AnalyticsEconomyTransactionType.Shop.Name, sku
	)
end

function LoopTelemetry.reached(player: Player, path: string, level: number, levelName: string)
	AnalyticsService:LogProgressionCompleteEvent(player, path, level, levelName)
end

function LoopTelemetry.moment(player: Player, eventName: string, value: number?)
	AnalyticsService:LogCustomEvent(player, eventName, value or 1)
end

return LoopTelemetry
```

Keep onboarding funnels to `8–12` ordered "do" steps (starting pre-gameplay: `Loaded`, `FirstMove`, `FirstAction`, `FirstUpgrade`) guarded by `profile.TutorialDone` and `profile.OnboardStep >= step` so returning users are excluded. Rename the funnel (`Tutorial_v2`) via `LogFunnelStepEvent` whenever steps reorder.

## FTUE Onboarding and Genre First Five Minutes

### First 60 Seconds and First 5 Minutes

- `0–10 s` load into world facing the first target (cut empty walks; one project cut spawn-to-gate from `460` to `227` studs).
- `10–30 s` one prompt/arrow, first core verb, loud first reward (`40–60 s` second loop).
- `1–5 min` close core loop `3–5` times, spend and feel the verb change, make 1 choice, see long-term goal, finish with a celebration reward and immediate handoff to a persistent Next Goal chain.
- **Progressive HUD reveal:** Hide non-essential buttons at start; animate each in (`0.8 -> 1.0` back-out ease) driven by one replicated onboarding attribute. Top up materials/cash before tutorial craft steps so players never stall. Compute spotlight cut-outs in the exact same coordinate space as target `AbsolutePosition`.
- **Re-entry & safety:** Every tutorial step must survive rejoin; provide a confirmable Skip button granting the finale reward; spawn owned per-player tutorial enemies (e.g., `0.5x` HP, `0.3x` damage); avoid locked boss walls (one project lost `82%` of its funnel at a locked gate boss).

### Server Onboarding State Machine and Device Tokens

```lua
--!strict
local AnalyticsService = game:GetService("AnalyticsService")
local HttpService = game:GetService("HttpService")

export type Step = { id: string, text: string, goal: number, signal: string, reward: number? }
export type State = { step: number, progress: number, done: boolean }

local STEPS: { Step } = {
	{ id = "roll", text = "{ROLL} to get your first blade!", goal = 1, signal = "Rolled", reward = 100 },
	{ id = "equip", text = "Open your BACKPACK and equip it!", goal = 1, signal = "Equipped" },
	{ id = "upgrade", text = "Press FORGE to power up!", goal = 1, signal = "Forged", reward = 250 },
	{ id = "hunt", text = "{ATTACK} to defeat 3 enemies!", goal = 3, signal = "Kill" },
}
local RENAMED: { [string]: string } = { dash = "hunt", heal = "hunt", portal = "hunt" }

local Onboarding = {}

local function publish(player: Player, state: State)
	local s = STEPS[state.step]
	player:SetAttribute("OnboardingJson", HttpService:JSONEncode({
		done = state.done, index = state.step, total = #STEPS,
		id = s and s.id or "done", text = s and s.text or "",
		progress = state.progress, goal = s and s.goal or 0,
	}))
end

function Onboarding.load(player: Player, saved: { stepId: string?, progress: number?, done: boolean? }?): State
	local state: State = { step = 1, progress = 0, done = false }
	if saved then
		if saved.done then
			state.done = true
			state.step = #STEPS + 1
		elseif saved.stepId then
			local id = RENAMED[saved.stepId] or saved.stepId
			for i, s in STEPS do
				if s.id == id then state.step = i state.progress = saved.progress or 0 break end
			end
		end
	end
	publish(player, state)
	return state
end

function Onboarding.signal(player: Player, state: State, signal: string, pay: (Player, number) -> ())
	if state.done then return end
	local s = STEPS[state.step]
	if not s or s.signal ~= signal then return end
	state.progress += 1
	if state.progress >= s.goal then
		AnalyticsService:LogOnboardingFunnelStepEvent(player, state.step, s.id)
		if s.reward then pay(player, s.reward) end
		state.step += 1
		state.progress = 0
		state.done = state.step > #STEPS
	end
	publish(player, state)
end

return Onboarding
```

On the client, resolve `{ATTACK}`/`{ROLL}` tokens dynamically from `UserInputService:GetLastInputType()` (`Touch` -> `"Tap"`, `Gamepad*` -> `"Press R2"`, else `"Click"`) and update on `LastInputTypeChanged`.

### Onboarding by Genre (First 5 Minutes)

| Genre | First 30 s -> By 5 min | Defer Until Later | Primary Risk |
|---|---|---|---|
| Simulator / Idle | First collect -> 3+ loops, upgrade, first pet/egg | Rebirth, trading, later zones | Long walk to pad; shop prompt before first sale |
| Tycoon | Claim plot & free dropper -> first upgrade bought | Rebirth, automation | Empty plot with nothing affordable |
| Trend / Viral | Title verb live -> survive/learn first risk, stash | Defense upgrades, rares | Robbed by rich vet in minute 1 (add grace window) |
| Obby / Platformer | Move/jump, first checkpoint `~20 s` -> 1st mechanic | Skips, speedruns | Hard jump before first checkpoint |
| Combat / RPG | First hit -> kill weak owned mob, 1 ability, 1 upgrade | Combos, builds, PvP | Full-strength mobs; 5 abilities dumped at once |
| Horror / Story | Quiet scene -> first threat w/ long tell + 1-line death tip | Rare entities, lore | Unfair unexplained first death |
| Social / Roleplay | Free house/car/outfit (`~30 s`, zero gate) -> first scene | Jobs, premium items | Any tutorial wall before props or friends |
| Tower Defense | Place first tower -> guaranteed Wave 1 win + upgrade | Synergies, hard modes | Losing Wave 1; stat walls |
| Survival Co-op | First gather -> shelter/fire, survive night 1 via light cues | Crafting trees | Lonely dark start with no direction |

## Retention Hooks Offline Vaults and Feature Flags

Combine `3–4` of the seven hook families (Calendar, Timer, Goal, Accumulation, Social, Content, Collection) inside one unified rewards hub so every join has something ready without stacking pop-ups. Ship small updates every `2–4 weeks` and larger feature updates every `2–3 months`.

### UTC Daily Rewards with Weekly Grace Day

Always use server `os.time()` (`// 86400` UTC day). Invariant: **mark claim -> save immediately -> pay**, under session locking. Scale Days 1–6 to next gate price; make Day 7 a distinct texture (Epic+, gems, cosmetic):

```lua
--!strict
local DAY, CYCLE = 86400, 7
export type DailyData = { lastClaimDay: number?, streak: number, graceUsedDay: number? }
local DailyReward = {}

local function utcDay(t: number?): number return (t or os.time()) // DAY end

function DailyReward.preview(d: DailyData): (boolean, number)
	local today, last = utcDay(), d.lastClaimDay
	if last == nil then return true, 1 end
	if last == today then return false, d.streak end
	local gap = today - last
	if gap == 1 then return true, d.streak % CYCLE + 1 end
	if gap == 2 and (d.graceUsedDay == nil or today - d.graceUsedDay >= CYCLE) then
		return true, d.streak % CYCLE + 1
	end
	return true, 1
end

function DailyReward.claim(d: DailyData): number?
	local ok, day = DailyReward.preview(d)
	if not ok then return nil end
	local today = utcDay()
	if d.lastClaimDay and today - d.lastClaimDay == 2 and day ~= 1 then d.graceUsedDay = today end
	d.lastClaimDay = today
	d.streak = day
	return day
end

return DailyReward
```

### Playtime Gifts, Quests, and Offline Vaults

- **Playtime gifts:** Align tiers with the 60-min Discovery cap — e.g. Small (`5 min`, `9/day`), Medium (`15 min`, `4/day`), Large (`60 min`, `1/day`), banking at most 1 interval per tier and resetting at UTC midnight. Selling timer skips turns free gifts into paid random items (triggers `PolicyService` + odds disclosure).
- **Spin wheels:** Roll result on server first (`1 h` cooldown, `8` weighted slices); client replays result. Paid extra spins are paid random items.
- **Quests:** Deal `3` cards per period (Easy/Med/Hard) from distinct objective kinds and families, lock rewards at deal time (share of next gate + zone-tier mats), feed quest points (`Easy 1, Hard 2, Weekly 4`) into a weekly milestone chest track (`4, 10, 18, 28, 38`), and retire pure presence chores (login/claim gift).
- **Offline vault:** Keep well below active play — e.g., `15%` active cash/min at furthest zone, `8 h` cap (`12 h` VIP), `0` for absences `< 5 min`, disabled until tutorial completion, computed from server `lastSeen` on save.

### Runtime Feature Flags and Kill Switches

Poll flags server-side (live config, MemoryStore, or DataStore ~1 min) and mirror to `ReplicatedStorage` attributes — never client-decided. Default safe/off on load failure, keep kill switches on trading/purchases/drops, tolerate mixed state across servers, and delete flags after full rollout. Bucket percentages deterministically without losing IEEE 754 `2^53` precision:

```lua
--!strict
local function inRollout(flagName: string, userId: number, percent: number): boolean
	if percent <= 0 then return false end
	if percent >= 100 then return true end
	local h = 0
	for i = 1, #flagName do
		h = (h * 31 + string.byte(flagName, i)) % 1_000_003
	end
	local x = (h + (userId % 1_000_003)) % 1_000_003
	return ((x * 7919) % 100) < percent
end
```

## Social Design Multiplayer and Ethical Trust

Target at least `3` rungs of the 7-rung social ladder: Co-presence -> Display -> Parallel play -> Cooperation -> Exchange -> Competition -> Expression. Watch player density (`30` players across `20` zones = `1.5`/zone feels solo; anchor social hubs and cap overhead titles, e.g., `16` within `120` studs).

### Friend Boosts and Shared Cooperation

Never use deprecated `Player:IsFriendsWith`. Cache `Player:IsFriendsWithAsync` in `pcall`, cap friend bonuses so solo play stays viable (`+10%/friend`, max `3` = `+30%`), and use `SocialService:CanSendGameInviteAsync` before `PromptGameInvite` (never lock exclusive items behind invites):

```lua
--!strict
local Players = game:GetService("Players")
local PER_FRIEND, MAX_FRIENDS = 0.10, 3
local friendCache: { [Player]: { [number]: boolean } } = {}

local function isFriend(a: Player, b: Player): boolean
	local cache = friendCache[a]
	if not cache then cache = {} friendCache[a] = cache end
	if cache[b.UserId] ~= nil then return cache[b.UserId] end
	local ok, res = pcall(a.IsFriendsWithAsync, a, b.UserId)
	local val = ok and res == true
	cache[b.UserId] = val
	return val
end

local function refreshAll()
	for _, p in Players:GetPlayers() do
		task.spawn(function()
			local count = 0
			for _, other in Players:GetPlayers() do
				if other ~= p and isFriend(p, other) then count += 1 end
			end
			p:SetAttribute("FriendBoost", 1 + PER_FRIEND * math.min(count, MAX_FRIENDS))
		end)
	end
end

Players.PlayerAdded:Connect(refreshAll)
Players.PlayerRemoving:Connect(function(leaving)
	friendCache[leaving] = nil
	for _, cache in friendCache do cache[leaving.UserId] = nil end
	task.defer(refreshAll)
end)
```

For cooperative combat, pay **full** reward (not split) to every contributor dealing `>= 10%` of total damage, drop loot per-player, and use non-colliding player collision groups in hubs. For opt-in PvP, use a separate arena with normalized `% HP` damage, `3 s` KO + `2 s` respawn shield, and an anti-farm cap (`2` paid kills/victim/min).

### Trading Safety, Policy Compliance, and Ethical Guards

- **Paid random items & trading (`PolicyService`):** Call `PolicyService:GetPolicyInfoForPlayerAsync(player)` on join (`pcall`, fail closed). Respect `ArePaidRandomItemsRestricted` (provide free path, direct buy, or hide) and `IsPaidItemTradingAllowed` (block trading paid items/random outcomes). Any Robux or Robux-buyable-currency roll, luck boost, or pity must display exact code-computed percentages summing to `100%`, updated live while boosts are active.
- **Anti-scam trading:** Gate new/alt accounts (e.g., `500` rolls + `2` rebirths), show rarity and value, reset both Ready flags on any edit, run a short commit countdown, validate ownership atomically under session locks, and keep per-player trade logs.
- **Dark-pattern bans:** No fake scarcity timers, confirm-shaming, near-miss reels on Robux rolls, paid streak restores, public top-spender boards, or hidden auto-spend of paid items. Pass the "parent test" and keep features usable without chat (emotes, quick-chat, pings). Filter all custom player text via `TextService:FilterStringAsync` (`GetNonChatStringForBroadcastAsync` / `GetNonChatStringForUserAsync`, not deprecated `GetChatForUserAsync`).
- **Server Purchase-Offer Guard (for game-initiated offers only):**

```lua
--!strict
local MarketplaceService = game:GetService("MarketplaceService")
local lastPrompt: { [Player]: number } = {}
local MIN_GAP = 300

local function offerProduct(player: Player, productId: number)
	if player:GetAttribute("OnboardingDone") ~= true then return end
	if player:GetAttribute("InCombat") == true or player:GetAttribute("RecentlyDied") == true then return end
	local last = lastPrompt[player]
	if last and os.clock() - last < MIN_GAP then return end
	lastPrompt[player] = os.clock()
	MarketplaceService:PromptProductPurchase(player, productId)
end
```

## Tutorial Guidance Tools and Step Design Patterns

A tutorial has one job: get a brand-new player to **enjoy the core loop once, fully, and want the next goal** as fast as possible — never to explain every system. Start by naming the core loop in one line (e.g., `"collect, sell, upgrade, hatch"`); if you cannot, fix the game design before scripting the tutorial.

### Guidance Tools: When to Use Each

Keep **one goal and one pointer** active at a time (two pointers make players follow neither), and drop world guidance as soon as the player demonstrates competence.

| Tool | Use when | Avoid when |
|---|---|---|
| Beam from feet to target | Target is off-screen or across the map | Target is already in view (visual clutter) |
| `Highlight` (`Occluded`) | Interactable is in view among look-alikes | Multiple targets at once (one per step; Roblox caps active highlights) |
| `ProximityPrompt` hint | Verb is "walk up and interact" | Action is a HUD button |
| HUD button pulse / hand | Target is a GUI button | World targets (point in the world instead) |
| Camera nudge | Player must notice something behind them, once | Repeatedly, or when `GuiService.ReducedMotionEnabled` is true |
| NPC demo / ghost player | Verb is physical (jump timing, combo) | Text suffices; never block player input while it plays |
| Level design (show, try, test) | Obby, horror, platforming | Economy steps the physical space cannot show |

### Nine Server-Authoritative Tutorial Step Patterns

Store step definitions in one shared `ModuleScript` (e.g., `ReplicatedStorage/TutorialSteps`), drive progression from a server `Script`, and bind UI/beams/hints in a client `LocalScript` (edit with `multi_edit`). Key step fields: `id`, `objective` (`<= 8` words, verb + object + device token `{INTERACT}`), `signal`, `goal`, `clientSignal`, `requires`, `trigger`, `isComplete`, `optional`, `reward`, `target` (`instance`/`tag`/`path`/`position`, `highlight`, `beam`, `prompt`), `guide` (`"always"`/`"whenStuck"`/`"none"`), `hint` (per device — the missing *where/how*, never repeating the objective), `hintAfter`, and `reveal` (HUD keys).

1. **Do it once (new verb):** `signal`, `goal = 1`, `target`, `guide = "always"`. Default pattern; pay a visible reward on completion.
2. **Do it a few times (rhythm):** `goal = 3..10`, `highlight = false` when many targets exist (beam to nearest only). The banner progress counter provides micro-feedback.
3. **Try first, help later:** `guide = "whenStuck"`, `hintAfter = 6..10` seconds (progress resets the timer). Keeps competent players from feeling hand-held.
4. **Already done:** Server `isComplete = function(player) ... end` auto-completes steps already satisfied by returning players, trades, or gifts on activation or `:Refresh(player)`.
5. **Contextual (just-in-time):** Server `trigger = function(player) ... end` + `requires`; fires only when the situation occurs (first full backpack, first visit near a trader). Replaces spawn slideshows.
6. **HUD button step:** `guide = "none"` + `reveal = { "UpgradeButton" }`. Pulses the HUD control without a world beam; use `clientSignal = "OpenedShop"` only for pure client-open detection (never pay meaningful rewards from client signals).
7. **Social, never a gate:** `optional = true`, `clientSignal = "InviteOpened"`, no client reward; server completes it via `:Complete(player, "friends")` when a friend is present. Never lock social play behind tutorial progress.
8. **Server-decided moment:** No `signal`; server calls `:Complete(player, id)` when a short skippable scripted beat ends.
9. **Affordable purchase:** The preceding step sets `reward = "TopUp"` so the server tops currency up to the exact purchase price — players never stall on an economy step.

## Tutorial Server Invariants and FTUE Audit Checklist

### Graph Ordering, Post-Launch Changes, and Invariants

- **Server invariants:** Server owns all progress and rewards; save **step IDs** (never numeric indices); pay rewards once (including on skip, never twice on Settings replay); if DataStore load fails, **pause** the tutorial instead of resetting it; wrap `AnalyticsService` calls in `pcall` and log forward-only; clean up all beams/highlights on step change and respawn.
- **Ordering & migration:** List steps in teaching order and assert `requires` points only to earlier steps. Never reuse a retired step ID; map removals via `renamed = { old = "new" }`. Reordering steps changes funnel semantics — switch to `AnalyticsService:LogFunnelStepEvent` with a versioned name (`"Tutorial_v2"`) and compare join-date cohorts. Log skip and hint-shown custom events with the step ID in a custom field.
- **Targets (Rule of thumb — replace with your funnel data):** Early-step retention `>= 90%`; first meaningful action `< 20 s` (first verb `<= 30 s` max); first reward `< 60 s`; completion `>= 70%` of starters; total tutorial `< 3 min`. Fix the single largest funnel drop first.

### Stopwatch FTUE Verification Checklist (Studio MCP)

Run on a fresh test profile (`start_stop_play`), verify phone (`~375 px` wide), keyboard, and gamepad layouts (`screen_capture`, `video_capture`), and check rejoin/skip/death edge cases (`execute_luau`):
- **Before input:** Join-to-control `<= 10 s` (loading screen has hard timeout); spawn facing first target (`< 10 s` walk); no cutscene or skippable `< 5 s`; zero pop-ups until tutorial ends.
- **First 60 s:** Objective visible in `1–2 s` (`<= 8` words, current-device control name); first action `< 20 s`; first reward `< 60 s` with sound + number pop + celebration; center screen unobstructed; movement never locked.
- **First 5 min:** Core loop completed `1+` (`3+` ideal) times; player sees a number rise, makes 1 choice, spends to change their verb; required purchases guaranteed affordable; HUD buttons reveal per step (locked items show lock + price); completion hands off directly to a next goal (never a dead "Tutorial complete" screen).
- **Respect & accessibility:** Immediate skip for returning accounts, after step 1 for new accounts (with confirm, pays step rewards); mid-step rejoin resumes; mid-step death respawns cleanly; touch targets `>= 44 px` inside `ScreenGui.ScreenInsets`; device switch updates prompts live; color + shape/text on every cue; `GuiService.ReducedMotionEnabled` disables pulses/scrolling textures; captions on voiced lines; dated changelog entry saved for cohort comparison.
