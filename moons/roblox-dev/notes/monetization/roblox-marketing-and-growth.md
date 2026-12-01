---
title: Roblox Marketing and Growth reference
---

<!-- tldr:start -->
> [!tldr] TL;DR
> - Recommended for You ranks on organic per-user averages (qPTR, 0–180 s bounce, play days, 60-min capped playtime, co-play, spend days); soft-launch excluded from RFY to fix first-minute leaks before scaling.
> - Use 2–5 distinct custom 16:9 thumbnails, test icons at 150/100/64/48 px, write natural-language descriptions for semantic search + Creator Rewards attribution, and follow strict video thumbnail rules (3 uploads/mo, no voice/lyrics).
> - Measure Ads Manager on unique users via whitelisted `LaunchData` (`AcquisitionTag`), wait 48 h for attribution lag, and pause Engagement campaigns manually.
> - Separate your owning Group from your fan Community, use `IsInGroupAsync` / `GetRolesInGroupAsync`, enroll `ConfigService` A/B tests at exposure (not join), and run stopwatch competitor teardowns.
<!-- tldr:end -->

## Discovery Algorithm First-Play Bounce and Launch Plan

### Recommended for You (RFY) Signals (Oct 2026)
Two-stage model: **Retrieval** (candidate pool) -> **Ranking** (per-user ordering). Signals are **per-user averages** computed **only from organic RFY joins** (ads, search, friends, and social traffic do not count in ranking, though they can accelerate consideration). Benchmarks do not affect ranking.
1. **Play-through rate (qPTR):** Most important; driven by thumbnail, icon, and title.
2. **First-play bounce rate:** Negative signal at `0–60 s` and `61–180 s`.
3. **Play days per user:** D1, D2–7, D8–28.
4. **Playtime per user:** **Capped at 60 min/user/day**—design AFK vaults to trigger daily returns (e.g. 8 h cap), not multi-hour idling.
5. **Intentional co-play days** (friends, invites, private servers), **qualified sessions**, and **spend days / Robux spent per user**.

### Soft Launch & First Two Weeks
- **Soft launch:** Publish Public with **"Exclude from Recommended for You"** enabled (`Audience -> Advanced`), drive 300+ test players, and fix leaks until `>= 85%` hit first reward `< 60 s`, biggest 3-min drop `< 15%`, and median first session `>= 10 min`.
- **Day 0:** Launch on a weekday morning (never Friday night); bug fixes only.
- **Days 1–5:** Watch the onboarding funnel, not CCU. Hotfix crashes days 1–2, biggest funnel leak days 3–5. Hold new content until week 2.
- **Day 7 branch:** Healthy (ship content + event + modest ads) | Leaky start (fix onboarding only) | Weak promise (new thumbnail concepts) | No pull (competitor teardown / reposition).

### Rescuing a Weak Launch & Empty Servers
Diagnose stage by stage: Impressions -> qPTR -> First session -> D1/D7 -> Monetization (get a few hundred attributed sessions before tuning).
- **Empty-server fixes:** Lower max server size (`8–12` for social/co-op), set Roblox server fill to full, consolidate multi-place lobbies into one place, add bots/solo/2-player modes so `"1/8 players"` never stalls, and show cross-server global drop feeds.
- Never use bot visits, paid likes, misleading thumbnails, or `"Free Robux"` hooks (violates Community Standards and wrecks bounce/retention).

## Storefront Icons Thumbnails Descriptions and Search

### Specs & Thumbnail Personalisation (Oct 2026)
- **Icon:** Square `>= 512x512` (localizable per locale), shown down to `150x150`–`48x48`. One focal subject (`60–80%` frame), strong value contrast (passes greyscale test), distinct hue vs genre crowd, simple gradient background, keep corners clear, avoid `"UPDATE"`/`"FREE"` text.
- **Thumbnails:** Custom `16:9` (`1920x1080`, `< 3 MB` JPG/PNG) required for Home RFY. Activate **2–5 distinct concepts** (different promises, not recolors) to enable **Thumbnail Personalisation** (avg `+8.5%` to `+50%` qPTR); keep segment winners active. Keep critical detail out of the bottom `15%` and corners.
- **Video thumbnails:** Free, **3 uploads/month** (rejections count), unsupported on Xbox/PlayStation/VR.

```lua
--!strict
-- Studio IconSizeTest: judge candidate icons at real mobile sizes (150, 100, 64, 48 px)
local gui = Instance.new("ScreenGui"); gui.Name = "IconSizeTest"; gui.IgnoreGuiInset = true
local candidates = { "rbxassetid://ICON_A", "rbxassetid://ICON_B" }
for row, imgId in candidates do
	for col, px in { 150, 100, 64, 48 } do
		local img = Instance.new("ImageLabel")
		img.Image = imgId; img.Size = UDim2.fromOffset(px, px)
		img.Position = UDim2.fromOffset(20 + (col - 1) * 170, 20 + (row - 1) * 170)
		img.BackgroundTransparency = 1; img.Parent = gui
	end
end
gui.Parent = game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui")
```

### Semantic Search & Store Description
- Roblox search is **semantic and natural-language** in supported languages—never keyword-stuff or include competitor names.
- Collect 15–30 player queries (genre, fantasy, verb, theme). Put verb + subject + fantasy + social hook in **line 1** (`<= 150` chars) and `"NEW: <update>"` in **line 2** (remove stale event text within 24 h). Localize title, description, and icon for top non-English regions.
- **Creator Rewards attribution:** Name search resolves to **Audience Expansion** (35% of first $100 spend in 60 days); use your exact title in off-platform posts and verify search position on a fresh account.

## Trailers Freecam Short-Form Video and Youth Ad Rules

### Built-In Freecam & Video Thumbnail Rules (Oct 2026)
- Available in Studio and **live servers** for owners/editors: toggle **Left Shift + P** (auto-hides UI). Controls: `WASD` move, `E/Q` up/down, `RMB` look, scroll FOV, `Z/C` roll, `Shift` slow.
- **Config menu (`Up` arrow / D-pad Up, requires `Workspace.PlayerScriptsUseInputActionSystem = Enabled`):** stiffness easing, **Player Lock** tracking, and custom post-processing. GUI toggles (`Ctrl/Cmd + Left Shift +`): `G` CoreGui, `C` ScreenGuis, `B` BillboardGuis, `N` nameplates.
- **Video thumbnail compliance:** Authentic in-game footage only, graphics matching live play, **no real-life footage, no spoken narration/voice chat, no music with lyrics** (Roblox catalog music OK), no `"50% off"`/subjective claims. Structure: `0–3 s` hook -> `3–10 s` core verb -> `10–25 s` variety -> `25–35 s` update highlight. Cut store video last from validated footage.

### 9:16 Short-Form Video & Share Links
- Use a dedicated **capture place** (matching live lighting; never ship capture debug flags live), hide other players' names/voices, hook in `0–2 s`, keep text in the middle 70% height / left 85% width, and use music licensed for external social platforms.
- Toggle UI cleanly with a `CaptureMode` attribute (or `F8` key calling `StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.All, false)` + disabling `PlayerGui` `ScreenGui`s).
- Create **one Creator Dashboard Share Link per channel/clip** (`video_a`, `bio`) to track D1 per channel and earn Creator Rewards **Audience Expansion**.

### 2026 Youth Marketing & Paid-Promo Disclosure
- **April 30, 2026 ToU update:** Ads are permitted to all users (non-personalised for younger users). Write all ad creative as child-safe: real gameplay, no false scarcity, no `"Free Robux"`, no collecting email/phone, no real children's likenesses without guardian consent. Ads Manager requires `13+` (ad credits) or `18+` (card billing).
- **Paid creators (FTC / CARU):** Any payment, Robux, or exclusive item requires clear disclosure using `"paid"` / `"#ad"` **spoken early, on-screen, and via platform paid-promo toggle** (description hashtags alone fail). Keep payment/disclosure records and label in-game brand sponsorships as ads.

## Sponsored Ads Campaign Math and Attribution

### Ads Manager Mechanics (Oct 2026)
- Sponsored tiles on Home & Search (auto-bidding only, daily or lifetime budget; Robux-to-ad-credit conversion is irreversible; invalid-traffic refunds at 16 days post-campaign).
- **Objectives:** `Plays`, `Earnings` (limited, reports ROAS), `Engagement` (targets age-checked highly engaged players for Kids/Select threshold; higher CPP, **does not auto-pause**—set lifetime budget and pause manually).
- **Fixed after publish:** Goal, audience (`All`, `New`, `Recent` 10k+, `Lapsed` 20k+), and budget type cannot change. Up to 10 creatives (16:9).
- **Attribution lag:** Plays/earnings take up to **48 hours** to appear (up to 30-day window). Judge CPP after 2–3 days, D1 after 3–4 days, D7 ARPU after 9–10 days.

### Unique-User ROAS & Whitelisted `LaunchData`
Ads Manager counts **plays**, not unique users. Tag campaigns with JSON `LaunchData` (e.g. `{"src":"ads","v":"onb2"}`), compute `Value_N = ARPU_N_unique * 0.70 * DevExRate`, and `ROAS_N = Value_N / cost_per_unique_user`. Assume ad-acquired users do **not** earn Audience Expansion unless confirmed in dashboard.

```lua
--!strict
-- ServerScriptService/Services/AcquisitionTag: whitelist LaunchData to protect cardinality
local Players = game:GetService("Players")
local HttpService = game:GetService("HttpService")
local ALLOWED = { ads = true, share = true, event = true }
local tags: { [Player]: string } = {}

local function parse(player: Player): string
	local raw = player:GetJoinData().LaunchData
	if typeof(raw) ~= "string" or #raw == 0 or #raw > 200 then return "organic" end
	local ok, d = pcall(HttpService.JSONDecode, HttpService, raw)
	if not ok or typeof(d) ~= "table" or not ALLOWED[d.src] then return "organic" end
	if typeof(d.v) == "string" and #d.v <= 16 and d.v:match("^[%w_]+$") then return `{d.src}_{d.v}` end
	return d.src
end
Players.PlayerAdded:Connect(function(p) tags[p] = parse(p) end)
Players.PlayerRemoving:Connect(function(p) tags[p] = nil end)
return { Get = function(p: Player): string return tags[p] or "organic" end }
```
Never buy ads before measuring D1 or while first-minute leaks are open.

## Communities Invites Co-Play and Update Hype Cycles

### Owning Group vs Fan Community
- Player-facing Groups became **Communities** (with Ban/Kick User, Forums replacing 13+ Walls, Open Cloud role automation); creator-side remains **Groups**. **Separate them** once you have staff/revenue so a compromised community moderator cannot touch games or funds.
- **Non-deprecated APIs (Oct 2026):** Use `player:IsInGroupAsync(GROUP_ID)` (cache per session + offer a cooldown-gated "Recheck" button for mid-session joiners) and `GroupService:GetRolesInGroupAsync(userId, groupId)` (take highest `role.Rank`; `IsInGroup`, `GetRankInGroup`, and `GetRankInGroupAsync` are deprecated).
- **Join prompt:** `GroupService:PromptJoinAsync(groupId)` client-side (`pcall`), never on join/tutorial, max 1/session after a win; always re-verify on server before granting perks. Never reward likes, favorites, or social posts.
- **Invites (`SocialService`):** Check `CanSendGameInviteAsync(player)` (`pcall`) before showing the button; pass `ExperienceInviteOptions.LaunchData` and reward the inviter only after the friend plays (e.g. 10 min), never on click.

### Update Spike Anatomy & Honest Hype
- Every update follows `Tease (T-7..T0) -> Spike (T0..T+2) -> Decay (T+2..T+14) -> New Baseline`. Judge updates by the **new baseline**, not the spike.
- **Sustainable small-team cadence:** Auto weekly rotation + weekend event most weeks + content/onboarding update every 2–3 weeks + major system every 2–3 months. Publish early in week, gate content by UTC start time (Fri/Sat evening).
- **Tease timeline:** `T-10` freeze -> `T-7` public Experience Event + featuring submission -> `T-5..T-2` in-game countdown (`workspace:GetServerTimeNow()`) + clip -> `T-1` publish gated -> `T0` launch + 60-char announcement + code.
- Never tease unbuilt features, restart countdowns, or hide nerfs. If an update slips, move the date by `T-3`, update the event start time before it passes, and explain plainly.

## Competitor Teardowns and ConfigService A-B Testing

### 3-Tier Competitor Stopwatch Teardown
Study 5–8 games: **1–2 Leaders** (expectations/ceiling), **2–4 Peers** (similar size/age—most actionable), **1–2 Adjacent** (mechanics). Track up to 9 games on Creator Hub Watchlist (like ratio + CCU).
- Play each on a **fresh account** on **phone and PC** with a stopwatch during the session: load-to-control time, time to first action, time to first reward, pop-ups in first 3 min, first purchase prompt, core loop cycle, store ladder, and odds disclosure.
- Log weekly (15 min/wk) to map update cadence and avoid launching on the genre leader's release weekend. Output **3–5 concrete decisions** (table stakes, gaps, first-minute fixes, timing)—never copy assets, code, names, or misleadingly similar thumbnails.

### `ConfigService` Experiments & Sample Size Math (Oct 2026)
- `ConfigService` is **server-only** (`<= 1,000` configs, `100` conditions/game, `20`/key). `GetConfigAsync()` = global (no experiments); `GetConfigForPlayerAsync(player)` = targeted + experiments (up to 2 variants + control, `14–60` days, key locked while running).
- **Enroll at exposure, not join:** First `snap:GetValue(key)` enrolls the player. Enrolling at join dilutes results with unexposed players; enrolling after a variant-affected step causes **Sample Ratio Mismatch (SRM)** (stop & restart if flagged). Pass presentation values to clients via player attributes; keep code defaults equal to control.
- **Sample size per group** (95% conf, 80% power): `n ~ 16 * p * (1 - p) / d^2`. At `p = 20%` D1, detecting `+1 pt` needs `~25,600/group`; `+3 pt` needs `~2,850/group`. Games `< 1,000` DAU should only test bold changes and check dashboard MDE first. Run full duration (no peeking), freeze related code, and maintain odds disclosure in all variants.

```lua
--!strict
-- ReplicatedStorage/Shared/Bucket: custom deterministic 1..100 split (use unique salt per test)
local function bucketOf(userId: number, salt: number): number
	return Random.new(userId * 31 + salt):NextInteger(1, 100)
end
```
