---
title: Roblox Community and Moderation reference
---

<!-- tldr:start -->
2026/2027 Roblox community and moderation reference: TextChatService architecture and PlatformIntegratedChat (Feb/May 2027) migration, proximity ShouldDeliverCallback, TextSource.CanSend mutes, TextChatCommand, VoiceChatService 100-player cap and AudioDeviceInput team/radio routing, non-voice parity, Safety Dashboard, category-only ReportPlayer flow, UGC filtering, GroupService:GetRolesInGroupAsync StaffRanks and studio role ladder, compliant 16+ Discord operations, and content creator filmability, deals, and surge attribution.
<!-- tldr:end -->

## TextChatService Customization and 2027 Platform-Integrated Chat

### Safety Rules and Platform-Integrated Chat Timeline (Oct 2026)
- **Hard rules:** All player-to-player text goes through `TextChatService` (never a `RemoteEvent`). Your code may only **narrow** delivery (proximity, team, party), never widen across Roblox age groups. Never log/store raw player chat. Gameplay must remain playable with chat off (pings, emotes, quick-phrase wheels).
- **Platform-Integrated Chat rollout:** Opt-in now (`TextChatService.PlatformIntegratedChat = Enabled`, Studio-only property) -> **Default ON Feb 2027** (opt-out) -> **Required May 2027** (some docs cite opt-out ending before Mar 2027; treat May 2027 as hard line).
- **What breaks when enabled:** Roblox renders all chat natively or inside `TextChannelWindow` (`Target = TextChannel`) in your `ScreenGui`. `TextChatMessage.Text` and `.Translation` return `""` with a warning; `PrefixText` is unsupported; `TextChannel:SendAsync` for preset wheels is replaced by Quick Words; `OnIncomingMessage` and `Player.Chatted` no longer expose message text. **What survives:** `TextChatCommand`, `BubbleChatConfiguration`, `DisplaySystemMessage`, `DisplayBubble`, and native role badges (planned early 2027). Do not build new text-reading minigames, keyword triggers, or chat loggers; isolate temporary `PrefixText` chat tags in one removable client module and give paid VIP tags a non-chat perk too.

### Object Model, Delivery Rules, Mutes, and Commands
- Single-slot non-yielding callbacks: `TextChannel.ShouldDeliverCallback` (Server -> `boolean`), `OnIncomingMessage` / `OnBubbleAdded` / `OnChatWindowAdded` (Client). Own each callback in **exactly one module** (two assignments silently overwrite the first) and never yield inside them. Do not name custom channels `RBXGeneral` or `RBXSystem`.
- **Proximity delivery (Server):**
```lua
--!strict
local TextChatService, Players = game:GetService("TextChatService"), game:GetService("Players")
local RANGE = 80
local general = TextChatService:WaitForChild("TextChannels"):WaitForChild("RBXGeneral") :: TextChannel
local function rootOf(uid: number): BasePart?
	local p = Players:GetPlayerByUserId(uid)
	return if p and p.Character then p.Character:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end
general.ShouldDeliverCallback = function(msg: TextChatMessage, target: TextSource): boolean
	local src = msg.TextSource
	if not src or src.UserId == target.UserId then return true end
	local a, b = rootOf(src.UserId), rootOf(target.UserId)
	return a ~= nil and b ~= nil and (a.Position - b.Position).Magnitude <= RANGE
end
```
- **Game mute (`TextSource.CanSend = false`):** Iterate `TextChannel` children and match `inst:IsA("TextSource") and inst.UserId == uid` (do not rely solely on `TextSource.Name`), set `CanSend = false`, re-apply on `TextChatService.DescendantAdded` for rejoins/new channels, and restore after duration.
- **Commands (`TextChatCommand` — survives 2027):** Parent under `TextChatService`, set `PrimaryAlias = "/modkick"`, `AutocompleteVisible = false` for staff commands (do not shadow `/mute`, `/whisper`, `/team`). In `command.Triggered(source, unfilteredText)`, check server rank via `GroupService:GetRolesInGroupAsync`, parse target name safely, and **never broadcast or store `unfilteredText`**.
- **System/NPC/Party channels:** `TextChannel:DisplaySystemMessage` and `TextChatService:DisplayBubble` run client-side (filter any player-authored substring with `TextService` for broadcast first). Party/guild channels require `CanUsersDirectChatAsync` before `AddUserAsync`, must be destroyed when the party ends (avoids `TextSource` leaks), and must never build cross-server custom chat transports.

## Voice Chat Audio API Routing and Non-Voice Design

### Platform Facts and Safety Rules (Oct 2026)
- **Eligibility & hard cap:** Users 13+ who are age-verified (ID in some countries) opt in via account settings. Voice is ON by default for eligible users in places with **`MaxPlayers <= 100`** — places over 100 players silently have **no voice**.
- **Controls:** Studio `Experience Settings > Communication > Enable Voice Chat` (and optional `Enable Camera` for local face animation; keep OFF unless social). Disable per place with `VoiceChatService.EnableDefaultVoice = false` (publish + restart servers). Enable routing with `VoiceChatService.UseAudioApi = Enum.UseAudioApi.Enabled`. Client check: `pcall(VoiceChatService.IsVoiceEnabledForUserIdAsync, VoiceChatService, uid)`. Group check: `VoiceChatService:GetChatGroupsAsync(players)`.
- **Safety:** Routing may only restrict eligible users (never create secluded private voice booths in under-18 games or hide Roblox mute/report UI). Never record voice (`AudioAnalyzer` spectrum is empty when fed by `AudioDeviceInput` and levels are always `0` on the server — client-only, spoofable, never use for competitive/reward mechanics). Never reward talking ("speak to earn").
- **Decision guide:** Use proximity voice for co-op horror/heists, team-only for competitive shooters, optional for 16+ social/RP; leave OFF for simulators, tycoons, Kids/Select audiences, or >100-player servers to avoid unnecessary moderation surface.

### Team Access Lists, Radio Chains, and Non-Voice Parity
- **Team-only voice (`AudioDeviceInput` access list, Server):**
```lua
--!strict
local Players = game:GetService("Players")
local function refreshAll()
	for _, p in Players:GetPlayers() do
		local input = p:FindFirstChildWhichIsA("AudioDeviceInput")
		if input then
			local ids = {}
			for _, other in Players:GetPlayers() do
				if other ~= p and other.Team ~= nil and other.Team == p.Team then
					table.insert(ids, other.UserId)
				end
			end
			input.AccessType = Enum.AccessModifierType.Allow
			input:SetUserIdAccessList(ids)
		end
	end
end
local function watch(p: Player)
	p:GetPropertyChangedSignal("Team"):Connect(refreshAll)
	p.ChildAdded:Connect(function(c) if c:IsA("AudioDeviceInput") then refreshAll() end end)
	refreshAll()
end
Players.PlayerAdded:Connect(watch)
Players.PlayerRemoving:Connect(function() task.defer(refreshAll) end)
for _, p in Players:GetPlayers() do watch(p) end
```
Refresh on every join, leave, and `Team` change (stale lists let switched players eavesdrop); give spectators an empty allow list so they hear without being heard.
- **Radio & non-spatial voice:** Route through shared `AudioEqualizer` (band-pass) or `AudioReverb` chains; keep walkie-talkies team-scoped. For small tabletop lobbies, disable default voice, wire `AudioDeviceInput` -> shared `AudioFader` -> `AudioDeviceOutput`, and delete local player's own wire on the client to avoid echo. Offer local-only per-player volume sliders, never a player-accessible "mute for everyone" button.
- **Non-voice parity:** Pair every voice need with non-voice tools: ping wheel for callouts, ready checks/role pickers for coordination, overhead emotes, game-generated horror audio cues, and equal typing/emote indicators. Track win rate by team voice fraction in analytics; close any large gap with better non-voice UI.

## Player Reports UGC Filtering and In-Game Moderation

### Responsibility Split and Safety Dashboard
- **Platform vs Game Rules:** Roblox handles Community Standards violations (child endangerment, grooming, harassment, hate, Robux/account scams) via Report Abuse; creators handle custom game rules (griefing, exploiting, teaming, trade abuse) and UGC safety. Never have volunteer moderators privately investigate child safety — script: *"Please use Roblox's Report button now; I am removing them from this server."*
- **Safety Dashboard (`Creator Dashboard > Safety > Overview`):** Shows abuse report submitters per 1,000 playtime hours (visible at `1,000+` daily playtime hours over the past week), totals by category, filtered across `Avatar`, `Chat`, `Voice`, `Experience`, `Audio`, with automated insights above the **90th percentile**. Watch week-over-week spikes after feature launches; act the same week on Avatar/Chat/Romance-or-sexual spikes. Keep the Maturity & Compliance Questionnaire truthful.

### Category-Only In-Game Report Flow (Server)
Never include a free-text box (collects PII, enables harassment, requires filtering). Accept only `(targetUserId, categoryIndex)`, attach server-side context (positions, recent damage, trade/build ID), rate-limit per reporter (`60s`), cap per target per server (`5`), pair with immediate Block/Hide, store user IDs only in `RuleReports_v1` (keyed `YYYYMMDD_GUID`), retain `30–90` days (honoring RTBF deletion), and weight by distinct reporters across distinct servers before acting.
```lua
--!strict
local Players, DS, HS = game:GetService("Players"), game:GetService("DataStoreService"), game:GetService("HttpService")
local ReportRemote = game:GetService("ReplicatedStorage"):WaitForChild("Remotes"):WaitForChild("ReportPlayer") :: RemoteEvent
local store = DS:GetDataStore("RuleReports_v1")
local CATS = { "Griefing", "Exploiting", "Teaming", "TradeScam", "OffensiveBuild", "OtherRule" }
local lastRep: { [number]: number }, perTarget: { [number]: number } = {}, {}

ReportRemote.OnServerEvent:Connect(function(rep: Player, targetId: unknown, catIdx: unknown)
	if typeof(targetId) ~= "number" or typeof(catIdx) ~= "number" then return end
	local cat, target = CATS[catIdx], Players:GetPlayerByUserId(targetId)
	local now = os.time()
	if not cat or not target or target == rep or now - (lastRep[rep.UserId] or 0) < 60 or (perTarget[targetId] or 0) >= 5 then return end
	lastRep[rep.UserId] = now; perTarget[targetId] = (perTarget[targetId] or 0) + 1
	local key = `{os.date("!%Y%m%d", now)}_{HS:GenerateGUID(false)}`
	task.spawn(function() pcall(store.SetAsync, store, key, { v = 1, t = now, job = game.JobId, rep = rep.UserId, target = targetId, cat = cat }) end)
end)
Players.PlayerRemoving:Connect(function(p) lastRep[p.UserId] = nil end)
```

### UGC Moderation, Escalation Ladder, and Moderator Teams
- **Player text:** Filter every displayed string server-side with `TextService:FilterStringAsync` (`GetNonChatStringForBroadcastAsync` / `GetNonChatStringForUserAsync`). Filter the **final concatenated string**, avoid adjacent short fields (phone numbers/handles), ban free letter-block signs, and fail closed (placeholder/empty) on filter error.
- **Builds & avatars:** Use presets, friends-only until reviewed, trusted-builder gating (`Player:IsVerified()`), human queues for featured slots, per-viewer "Hide build", and bounding-box/non-private limits on avatar editors.
- **Escalation (mildest effective):** Client Hide + Platform Block -> Game Mute (`TextSource.CanSend = false`) -> Privilege Restrict (no build/trade) -> `Player:Kick` -> `Players:BanAsync` -> Economy rollback.
- **Staffing & logged panel:** Start around `1` vetted adult per peak hour per `1,000` CCU for social games (`Moderate experiences` requires **18+**). Enforce rank server-side on every action (`ModAction` checks `rankOf(mod) >= RANKS[action]` and `rankOf(target) < rankOf(mod)`), append every action `{mod, target, action, reason, job, t}` to an audit log reviewed weekly, require a two-person rule for permanent bans/data edits, and pair cached rank checks with a live-config deny list so demoted staff lose power immediately without waiting for rejoin.

## Studio Groups Roles Permissions and Security

### Group Ownership and Risk-Grouped Permissions (Oct 2026)
Create a Group (`100` Robux) before adding a second editor or paying anyone so experiences, assets (animations/packages), and revenue survive departures. Members can hold **multiple roles** ordered by hierarchy (ranks `0–255`), managed in Creator Hub or via Open Cloud Groups API.
- **Critical (2SV required for most):** `Manage roles`, `Assign or remove roles`, `Manage access to this group's resources` (legacy), `Manage and spend group revenue`, `Delete Data Stores for experiences`, `Manage API keys`, `Manage secrets for experiences`.
- **High:** `Publish experiences`, `Edit experiences`, `Edit Data Stores for experiences`, `Manage monetization for experiences`, `Moderate experiences` (**18+**, grants read-only view of all in-game chat + cross-game bans), `Ban members`, `Manage webhooks`.
- **Medium:** Avatar items, development items/permissions, ad campaigns, experience events, share links, alerts, support tickets.
- **Low / Community:** `Playtest experiences`, `View analytics`, `View Data Stores` (privacy-sensitive player data!), `View group revenue`, `View audit logs`, announcements/posts/kicks.

### Studio Role Ladder, `StaffRanks`, and Security Ops
- **Recommended ladder:** `Owner (255)` = dedicated owner account (NOT a founder's daily account; unique password + authenticator 2SV + offline backup codes) -> `Director (250)` (founders' daily accounts, no Manage roles / Delete Data Stores) -> `Lead Developer (230)` (Edit, Publish, Edit Data Stores, Monetization, Secrets, Webhooks) -> `Developer (200)` (Edit, Playtest, Analytics, Dev Items) -> `Contractor (180)` (**per-experience** Edit/Playtest on sandbox only) -> `Community Lead (170)` -> `Moderator (150)` (18+ vetted adults only) -> `Helper (120)` -> `Tester (100)` (Playtest on test place only) -> `Member (1)`. Require 2SV on every role above Low; grant `Delete Data Stores` only temporarily.
- **Server `StaffRanks` module (replaces deprecated `GetRankInGroup`):**
```lua
--!strict
local Players, GroupService = game:GetService("Players"), game:GetService("GroupService")
local GROUP_ID = 0
local cache: { [number]: number }, denied: { [number]: boolean } = {}, {}
local StaffRanks = {}
function StaffRanks.refresh(p: Player): number
	local ok, rank = pcall(function()
		local info = GroupService:GetRolesInGroupAsync(p.UserId, GROUP_ID)
		return if info.IsMember and info.Roles[1] then info.Roles[1].Rank else 0
	end)
	local v = if ok and not denied[p.UserId] then rank else 0
	cache[p.UserId] = v; p:SetAttribute("StaffRank", v) -- UI hint only
	return v
end
function StaffRanks.atLeast(p: Player, minRank: number): boolean
	return (cache[p.UserId] or StaffRanks.refresh(p)) >= minRank
end
Players.PlayerAdded:Connect(StaffRanks.refresh)
Players.PlayerRemoving:Connect(function(p) cache[p.UserId] = nil end)
return StaffRanks
```
- **Weekly audit & offboarding:** Review Activity History weekly for role changes, payouts, publishes, DataStore deletes, and confirm **Place Copying is OFF** on games with private assets. On offboarding: strip group + per-experience roles, rotate API keys/secrets, update live-config deny list, remove Team Create/Discord/Git access. Note Roblox does not arbitrate internal group disputes — document ownership in writing.

## Discord Servers and Content Creator Partnerships

### Compliant Discord Servers for Roblox Games (Oct 2026)
- **Hard 2026 rules:** **Zero** Discord links, invite codes, handles, or join incentives inside game UI/text/images (`PolicyService` external link list returns empty). Social links on game and community pages (up to 3) are shown only to **age-checked 16+** viewers. Mirror every code, patch note, and announcement on-platform so under-16 players are not excluded.
- **Child safety & staffing:** Discord minimum age is 13+ and Discord uses teen-by-default settings (Feb 2026). Staff with ban/voice powers must be **adults**. **Zero staff DMs with players** (public channels or shared staff tickets only). Close voice channels when unstaffed; keep a **separate private staff server** for dev notes, contracts, and moderation logs. Skip a public server altogether for small solo or under-13 games (or keep announcement-only).
- **Structure & security:** Channels: Start (`rules/roles/faq`), News (`announcements/patch-notes/codes`), Community (`general/media/suggestions` forum), Game Help (`help/bug-reports` forum with device/repro template), Trading (strict in-game-only rule), Staff. Enable email/age verification level, rules screening, AutoMod (block `"free robux"`, `"free nitro"`, `"beta tester"`, unknown links, mass mentions), explicit filter, 5–30s slow mode, **2FA required for moderators**, no `Administrator` on bots/mods, official sign-in verification bots only (Bloxlink/RoVer), pinned warning *"Staff never DM first or ask for passwords, cookies, items, or Robux"*. Keep Discord bans separate from game bans by default; **never post player PII/reports to Discord webhooks** (keep webhooks non-personal, secret-stored, rate-limited).

### Content Creator Partnerships and Surge Prep
- **Roblox Creator Rewards (replaced deprecated Creator Affiliate in July 2025):** **Audience Expansion** pays `35%` of a new/reactivated user's first `$100` qualifying spend over `60` days when they join via your share link, play `10+` min that day, in an experience averaging `100+` DAU (ID-verified revenue manager required). Video Stars earn Daily Engagement & Audience Expansion themselves. Never accept botted/manipulated traffic (risks reward forfeiture or termination).
- **Make the game filmable first:** Fast start (`< 60s`), readable boss/rare-drop moments, private servers, predictable events, creator promo codes, and a HUD-hide toggle (`CollectionService:GetTagged("HUD")` bound to `H` / `ButtonSelect` via `ContextActionService`, plus a touch recovery button).
- **Vetting & agreements:** Genre fit beats subscriber count; check last 20 videos for misleading thumbnails/conduct. Written agreement (guardian consent if minor, no private DMs) must mandate **platform paid-promotion disclosure**, honest unscripted opinion, zero false odds/"free Robux" claims, payment/currency terms, and controversy pause clause. **Never grant creators admin powers or rigged luck.**
- **Surviving a 10–50x surge & measuring:** Freeze risky updates 48h before a scheduled video, verify DataStore join budgets, fast join, code rate limits, kill switches, and extra moderators. Measure via share-link analytics, per-creator code redemptions (`AnalyticsService:LogCustomEvent(player, "CreatorCodeRedeemed", 1, { [Enum.AnalyticsCustomFieldKeys.CustomField01.Name] = tag })` once per player), and cohort D1/D7 retention vs baseline (collapsed retention means the video oversold the game).
