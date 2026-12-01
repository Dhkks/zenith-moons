---
title: Roblox Project Planning reference
---

<!-- tldr:start -->
End-to-end Roblox planning, scoping, roadmapping, reskinning, and production case studies: 6-question scope specs, countable content units, phase gates, player-minute pacing, focus-factor capacity, PERT three-point estimation, Now/Next/Later roadmaps, scope ledgers, solo 30-day launch plan, blast-radius template reskin checklist, strangler-fig migrations, weekly place-size audits, ReplicatedFirst join telemetry, ServerStorage deferred loading, and W x 430 phone UI overhauls.
<!-- tldr:end -->

## Scoping Content Units Phase Gates and Place Architecture

### Six Questions Before Building
Answer in order so each constrains the next:
1. **30-second loop:** Core verb and immediate feedback (e.g., roll weapon, fight enemies, collect currency).
2. **5–10 minute loop:** Spend currency on upgrades until power clears the next gate.
3. **Session goal:** Unlock one new zone or defeat one boss.
4. **Long-term hook:** Rarer tiers, new realms, rebirths.
5. **Content unit:** Make scope countable (e.g., `1 zone = map strip + 2 enemy types + 1 elite + 1 gate`).
6. **Budget per unit:** Instances, triangles, emitters, and lights checked automatically at every gate.

### Count Content and Reuse Rigs
- Convert prose scope into exact numbers early: `16 zones x (2 regulars + 1 mini-boss) + 2 bosses = 48 designs`.
- Share base skeletons by body type (biped, quadruped, flyer, crawler, floater, swimmer) so `48` designs require `6` rigs instead of `48`.
- Estimate the **first unit** separately from volume production: a mature weapon pipeline took `1–1.5 hours` per finished weapon, but only after weeks building the pipeline.
- Track every content unit across columns: `Design | Model | Rig | Clips | Data | In game | Edit-verified | Play-tested`. Never conflate "Edit-verified" with "Play-tested".

### Phase Gates That Can Fail
- **Phase 0 (Style Kit):** Palette, painted atlas, 1 rock/tree/prop kit, 1 test enemy -> *Gate:* owner approves style before volume (prevents throwing away 300+ assets).
- **Phase 1 (Skeleton):** Places, teleport round-trip, config modules, quality scaling -> *Gate:* teleport preserves saves.
- **Phase 2 (Combat/Feel):** One enemy per role in a test arena -> *Gate:* owner playtests feel with 5 enemies instead of 50.
- **Phase 3 (Vertical Slice):** One complete zone (art, enemies, mini-boss, rewards, lighting) -> *Gate:* actual slice duration multiplied by zone count sets the real schedule.
- **Phases 4+ (Scale & Polish):** Build alongside live content in staging, swap on approval, **delete the old version last**.
- **Build map-independent systems first:** Keeping enemy data, models, and clips independent of terrain allowed an entire roster to move onto an older map in one evening when a staging map was deleted.

### Pacing Targets, Contracts, and Budgets
- **Pacing in player minutes:** Write targets like "zone 1 takes 2–3 minutes; ring-1 upgrade costs 1–2 minutes of zone income; capstones cost 1–2 hours" and derive studs, HP, and prices from them.
- **Contracts by name:** Name required folder paths, hook names, attributes, and remotes up front so hub/map replacements swap cleanly and revert without code edits.
- **Zone budget probe (run via `execute_luau`):**
```lua
--!strict
local ZONE_ROOT = workspace:FindFirstChild("Zones")
local BUDGET = { instances = 6000, emitters = 40, lights = 12 }
if ZONE_ROOT then
	for _, zone in ZONE_ROOT:GetChildren() do
		local insts, emits, lights, shadows = 0, 0, 0, 0
		for _, d in zone:GetDescendants() do
			insts += 1
			if d:IsA("ParticleEmitter") then emits += 1
			elseif d:IsA("Light") then -- covers PointLight, SpotLight, SurfaceLight
				lights += 1
				if d.Shadows then shadows += 1 end
			end
		end
		local flags = {}
		if insts > BUDGET.instances then table.insert(flags, "INSTANCES") end
		if emits > BUDGET.emitters then table.insert(flags, "EMITTERS") end
		if lights > BUDGET.lights then table.insert(flags, "LIGHTS") end
		print(string.format("%-24s inst %6d emit %3d lights %2d (%d sh) %s",
			zone.Name, insts, emits, lights, shadows, table.concat(flags, " ")))
	end
end
```
- **Place architecture:** Decide early among (a) one place (simple saves, join cost grows with content), (b) hub + per-world places (hard performance boundary, teleport/publishing overhead), or (c) one place + `StreamingEnabled` + `ServerStorage` deferred loading.
- **Post-mortem lessons:** Speed of building is rarely the bottleneck; deciding, playtesting, and releasing are. Split core modules around `100k` chars (hard `Source` limit is `200,000`; `200` locals/function limit), never leave backups in-place, schedule owner playtests twice weekly, and log owner decisions verbatim in a Pending Decisions list asked in batches.

## Capacity Roadmaps Milestones and Scope Control

### Capacity Math and Team Shapes
- `weekly capacity = sum(hours_available x focus_factor)`:
  - Solo full-time, pre-launch: `0.6–0.7`
  - Team of 3–5, pre-launch: `0.5–0.6`
  - Any team with a live game: `0.3–0.5` (live ops absorbs the rest)
  - Part-time evening hours: `0.4–0.5`
- Add `30–50%` on top of raw feature estimates for integration, UI wiring, data safety, analytics, and testing.
- **Team shapes:** Solo (assign fixed role days: systems / content / QA); 2 people (Systems vs Content + explicit design/release owner); 3–4 people (name an **Integrator** owning merges and releases); 5–6 people (2 parallel workstreams with written briefs and path ownership; coordination drops focus factor).
- **Decision rights table:** Name Decides / Asked / Told for game direction, prices/odds, data schema, art/UI, publish/restart, and emergency kill switches (**anyone on the incident list may flip a kill switch immediately without waiting for approval**). Schedule review time if one owner approves all taste calls.

### Four-Layer Roadmap and Checkable Milestones
1. **Vision (1 page):** Player fantasy, core loop, target device, explicit non-goals.
2. **Roadmap (3–9 months, `Now / Next / Later`):** Only `Now` carries dates; `Next` and `Later` list player outcomes, never 200-row task lists.
3. **Milestone plan (4–8 weeks):** Deliverables with external exit criteria and owners.
4. **Week plan:** Daily tasks.

Milestone exit criteria must be verifiable by someone other than the builder:
- **Prototype:** 3 of 5 outside playtesters want to keep playing after 10 minutes.
- **Vertical Slice:** 1 zone/mode at final art/UI/sound/save/phone quality; multiply its real time by total content count.
- **Alpha:** All launch features playable end-to-end; no placeholder art in first 10 minutes.
- **Closed Beta:** 1+ week with testers on a separate test experience; zero data loss; phone FPS in budget.
- **Soft Launch:** Public, low/no ads; baseline retention and funnel analytics verified.
- **Launch -> Live:** Queued week-2 update, incident rota, fixed update cadence with explicit capacity split: `60–70%` new content/features, `20–30%` bugs/tech debt, `~10%` experiments.

### Three-Point Estimates, Buffers, and Scope Control
- **PERT three-point estimate:** `expected = (O + 4M + P) / 6`, `spread = (P - O) / 6`. Combine deliverable spreads via `sqrt(sum(spread^2))` and plan to the upper end. Log estimate vs actual to learn your team multiplier (typically `1.5–2.5x`).
- **Visible buffers:** Leave `20–30%` milestone buffer unassigned at milestone end plus dedicated integration and platform buffers. If half the buffer is gone at midpoint, cut scope immediately.
- **Burn-up reality check:** Track weekly cumulative `done_days` and `scope_days`. Net progress rate is `weekly_done_rate - weekly_scope_growth`; if `net <= 0`, the milestone never finishes regardless of crunch.
- **Scope control tools:**
  - **Change budget (`~10%` of capacity):** New requests debit the budget; once empty, every addition must swap out an equal-sized item in a visible **Scope Ledger** (`Date | Request | Asked by | Size | Decision | Paid for by`).
  - **Cut by layer, not whole feature:** Ship core rule first; trim asset volume (12 pets not 40), secondary UI (no trade history), and non-essential animations.
  - **Kill list & freeze dates:** Rank cut candidates calmly on Day 0; agree feature freeze (~1 week before milestone end) and content freeze (a few days before release) with the owner up front.
  - **Sunk-cost check:** At every review ask, "If we had not started this, would we start it now?"
- **Roblox platform readiness milestone (parallel to Alpha):** Content Maturity questionnaire, age/safety checks, asset upload & moderation lead time, Game Passes/Dev Products + `ProcessReceipt`, paid random item odds + `PolicyService`, localization, store icon/thumbnails, analytics events, low-end phone pass, ad campaign review.

## Solo 30-Day Launch Plan and Template Reskins

### Solo 30-Day Launch Plan
Fit scope to **one core verb, one progression axis, and one return hook** (simulator, obby, small TD — avoid open-world RP, battle royale, or custom vehicle games). Write a 1-page spec on Day 0: 1-sentence loop, shot-by-shot first 60s, max `3` monetization items (1 pass, 1 consumable, 1 cosmetic/convenience), launch checklist, and cut list.
- **Week 1 (Days 1–7, Ugly Loop):** Day 1 repo/bootstrap/versioning; Days 2–4 core verb + immediate sound/pop juice; Days 5–6 progression axis; **Gate 1 (Day 7):** 3 strangers play 10 minutes — pivot now if nobody wants session two.
- **Week 2 (Days 8–14, Unbreakable Systems):** Session-locked saves with retry, single idempotent `ProcessReceipt`, server validation on all remotes, server-side onboarding/economy analytics; **Gate 2 (Day 14):** kill live test server mid-session, rejoin, verify saves and Studio test purchases for every product.
- **Week 3 (Days 15–21, Content + Store Prep):** 30–60 min content with visible horizon goal, consistent lighting/palette, kitbashed art, phone-tested HUD/shop/settings, **Day 15 store page start** (icon + 3 thumbnails + description), complete Content Maturity questionnaire; **Gate 3 (Day 21):** timed stranger phone playtest — join to first reward `< 60s`, zero blockers in 15 min.
- **Week 4 (Days 22–30, QA + Soft Launch):** Days 22–24 bug bash + 30-min low-end phone memory soak; Days 25–26 tune first 10 minutes from funnel data; Day 27 public soft launch (no ads); Days 28–29 fix top 3 issues only (no new features); Day 30 launch push when online for 48 hours.
- **Day-0 Cut Order:** (1) Second mode, (2) trading/gifting, (3) extra custom animations, (4) extra leaderboards, (5) daily rewards/quests/codes, (6) monetization items beyond 3. **Never cut:** data safety, `ProcessReceipt`, server validation, phone layout, maturity questionnaire.
- **Daily rhythm:** Riskiest task first hour; commit/publish to test place daily; phone playtest every 2nd day; stop and cut/simplify any task overrunning `2x`.

### Template Reskin Checklist (Ordered by Blast Radius)
Only reskin when the core loop fits the new theme's implied verbs (never reskin a pet clicker as "cars" if players expect driving) and you own/license the template cleanly.
1. **Identity & Isolation (First):** Create a **new universe** (never a temporary place in the old universe), rename all DataStores with a fresh suffix (`PlayerData_v1`), grep scripts via `script_read` / `execute_luau` for leftover IDs (`\b\d{8,}\b`), update teleport/reserved-server place IDs, re-issue Open Cloud keys/webhooks, confirm owning group.
2. **Money (Second):** Recreate every Game Pass, Developer Product, and Subscription in the new universe (IDs are per-universe); delete old IDs from the single product config module; ensure unknown `ProductId` in `ProcessReceipt` logs and returns `NotProcessedYet`; re-check prices and `PolicyService` + odds disclosure; run Studio test purchases for every product.
3. **Assets & Content:** Inventory every `rbxassetid://` across `Image`, `Texture`, `SoundId`, `MeshId`, `AnimationId`; **re-upload animations and private audio to the new owning group** (wrong group causes silent T-poses live); recreate badges; replace all text/lore/localization tables; **delete** old theme assets rather than hiding them.
4. **Economy Re-Tune:** Perceived value shifts with theme ("seeds" vs "diamonds"); re-simulate progression, re-time first session, adjust rarity ladder, replace template promo codes.
5. **Compliance & Store:** Redo Content Maturity questionnaire (including AI disclosures), create fresh icon/thumbnails/description (template screenshots risk misleading-content moderation).
6. **Mandatory Re-Test:** New player save/rejoin/shutdown, every purchase + cancel, every teleport, all animations/sounds live, remote item-ID validation, low-end phone memory, analytics events in the new universe.

## Production Case Studies - Strangler Migrations and Place Size

### Strangler-Fig Migration (Enemy Roster Rebuild)
When an existing combat script hit `199,600 / 200,000` characters, a big-bang rewrite was too risky. Instead, the new enemy service took ownership zone-by-zone:
```lua
--!strict
-- New service claims a zone only if init succeeds; clear the attribute to roll back instantly.
local function claimZone(zoneIndex: number, init: () -> ()): boolean
	local ok, err = pcall(init)
	if ok then
		workspace:SetAttribute("NewEnemiesZone" .. zoneIndex, true)
	else
		warn(`zone {zoneIndex} stays on old system: {err}`)
	end
	return ok
end
-- Old script loop: if workspace:GetAttribute("NewEnemiesZone" .. zoneIndex) == true then continue end
```
- **Emit legacy reward payloads** so cash, XP, quests, and boss unlocks keep working unchanged during migration.
- **Inventory every side effect before migrating:** The first cut dropped blood splats, hit SFX (fired via an old client remote), and an aggro engage guard because only primary logic was ported.
- **Separate identity from appearance:** Keeping slot ID, base rig/bones, clips, AI role, and attacks independent of meshes allowed ~50 enemy visuals to be replaced in one day with `0.000` rig fit error. Always re-run triangle/instance budgets after a look rebuild (redesigns drifted `3–7x` over planned `3k–6k` regular budgets).

### Combat Tuning Formulas That Stopped Churn
- **Size by target height with clamps:** A single multiplier broke varied silhouettes. Target a fixed height (e.g., `13` studs vs `9`-stud scaled player) and clamp per-model scale (`1.15–3.2`), scaling hitboxes with bodies.
- **Keep entry gates clear with a spawn probability ramp:**
```lua
--!strict
local GATE_CLEAR, FAR_MIN = 120, 0.25
local function acceptSpawn(distFromEntry: number, zoneLen: number, rng: Random): boolean
	if distFromEntry < GATE_CLEAR then return false end
	local t = math.clamp((distFromEntry - GATE_CLEAR) / (zoneLen - GATE_CLEAR), 0, 1)
	return rng:NextNumber() < FAR_MIN + (1 - FAR_MIN) * t
end
```
- **HP-floor damage when player health scales with gear:** Fixed table damage left geared players taking `40–100+` hits to die. Apply `math.max(tableDamage, targetMaxHp * floorFrac) * attackMult` (`regular=0.05, elite=0.08, mega=0.10, boss=0.12`, exempting tutorials).
- **Tune tempo, not telegraphs:** Keep `0.4–0.8s` telegraphs (red normal, gold unblockable, blue push/pull, violet summon) intact; tighten cooldowns (`0.6x`), think gaps (`0.4x`), and first swing (`0.4–0.7s`) behind one toggle flag, reporting measured APM delta.
- **Client enemy cost:** Add off-screen animation freeze (advance time/markers without writing joint CFrames) and distance checks on every per-enemy loop/IK pass.

### Place Size, Deletion Policy, and Weekly Routine
Instances hurt clients (`ReplicatedStorage`, `ReplicatedFirst`, non-streamed `Workspace`), servers (`ServerStorage`), and Studio itself (`1.07M` instances dropped Studio to `15 fps` / `18 GB` RAM and caused cloud-save timeouts).
- **Representation beats deletion:** Baking dense keyframe instances into binary buffers cut `ReplicatedStorage` from `392k -> 107k -> ~70k` and `ServerStorage` from `1.96M -> 712k -> 420k`. Deleting a retired area dropped terrain from `32M -> 11M` voxel cells.
- **Deletion policy:** Keep **zero** backup folders inside the place (use `Pre*` attributes, disk `.rbxm` exports, and Version History). Prove items are unreferenced before deleting via `execute_luau` using plain substring `string.find(src, name, 1, true)` (never leading `[^\n]*` patterns, which hang Studio quadratically on long single-line modules), plus dynamic name stems (`"Kit_" .. id`), `ObjectValue` references, registries, and script comments.
- **Script size limit (`200,000` chars):** Flag scripts over `150,000` chars; split into child `ModuleScript`s and verify by clone-requiring old and new and deep-comparing outputs (`0` diffs).
- **10-minute weekly routine:** Record service + terrain cell counts; list top 10 folders with owners; flag undocumented large folders and `Backup`/`Old`/`WIP` names; check script sizes; confirm cloud save duration succeeds cleanly.

## Production Case Studies - Fast Join Deferred Loading and Phone UI

### Join Path and ReplicatedFirst Telemetry
Every instance in `ReplicatedStorage` downloads and deserializes before `game.Loaded` fires (there is no streaming for `ReplicatedStorage`). A loading screen only hides the wait — shrink and defer content first.
- Time joins from line 1 of a small, self-contained `ReplicatedFirst` `LocalScript` (never `require` `ReplicatedStorage` modules before load): record `loadedAt` (`game.Loaded`), `readyAt` (menu ready), and `playAt`, send once to the server, validate (`typeof(x) == "number" and x == x and x >= 0 and x < 600`), and log via `AnalyticsService:LogCustomEvent` split by device type and graphics preset.
- Set `Workspace` streaming properties deliberately in Studio (they cannot be set by script): e.g., `StreamingMinRadius = 256`, `StreamingTargetRadius = 1024`, `StreamOutBehavior = Opportunistic`, `ModelStreamingBehavior = Improved`, pause integrity mode, and `Player:RequestStreamAroundAsync` before server teleports.

### Deferred Loading from ServerStorage
Keep non-first-minute assets (armor kits, pets, loot drops, heavy showcase kits) in `ServerStorage` and **move** (do not clone — avoids doubling server RAM) to a replicated shelf on first demand, prefetching early (e.g., open backpack -> prefetch armor):
```lua
--!strict
-- Server: publish deferred kit once on allowlisted request or gameplay trigger
local ReplicatedStorage, ServerStorage = game:GetService("ReplicatedStorage"), game:GetService("ServerStorage")
local source = ServerStorage:WaitForChild("Deferred") :: Folder
local shelf = Instance.new("Folder"); shelf.Name = "DeferredShelf"; shelf.Parent = ReplicatedStorage
local req = Instance.new("RemoteFunction"); req.Name = "RequestKit"; req.Parent = ReplicatedStorage
local ALLOWED = { ArmorKit = true, PetKit = true, DropModels = true }

local function publish(name: string): boolean
	if shelf:FindFirstChild(name) then return true end
	local kit = source:FindFirstChild(name)
	if not kit then return false end
	kit:SetAttribute("DescendantCount", #kit:GetDescendants())
	kit.Parent = shelf
	return true
end
req.OnServerInvoke = function(_, name: unknown): boolean
	return typeof(name) == "string" and ALLOWED[name] == true and publish(name)
end
```
- **Client completeness check:** `WaitForChild(name)` returns as soon as the folder root arrives while descendants are still streaming in. Wait until `#kit:GetDescendants() >= kit:GetAttribute("DescendantCount")` (with a timeout), then call `ContentProvider:PreloadAsync` if immediate visuals matter.
- **Lazy-require kit code:** Requiring 100+ ability-kit modules (`40–190 KB` each) at startup burns join time and mobile RAM; require each kit module on first equip.

### Phone UI Overhaul and Automated Checker
Scaling a `1920x1080` desktop UI down with `UIScale` shrinks `14px` text to `~5px` and `40px` buttons to `~15px`; zoom-and-pan is only a temporary stopgap.
- **One phone rule & fixed panel height:** `TouchEnabled and math.min(vp.X, vp.Y) < 520`. Author every phone panel at `W x 430` design units with scale `s = 0.97 * vp.Y / 430` (`s = 0.880, W = 930` at `844x390`; `s = 0.846, W = 764` at `667x375`), `MIN_TAP = 54` (`>= 44px` gate), `GAP = 10` (`>= 8px` gate).
- **Desktop-to-phone arrangement patterns:** Side-by-side list+detail -> full-width list + detail page with Back button; tab/chip rows -> horizontal scroll strips; wide grids -> fewer, larger cards; preview+info -> paged flow.
- **Exact desktop round-trip:** Before applying phone layout, store `DeskPos`, `DeskSize`, `DeskVisible` (and `Parent` if reparented) once in attributes so resize/emulator switching restores desktop with zero diff.
- **Off-screen Edit checker (run via `execute_luau` at `844x390` and `667x375`, `x = -20000`):** Measure `AbsolutePosition`/`AbsoluteSize` (includes ancestor `UIScale`), `drawnTextSize` (`t.TextBounds.Y / lineCount` when `TextScaled`), taps `>= 44px`, gaps `>= 8px`, `0` overlaps, `0` out-of-bounds, `0` round-trip diffs, and HUD overlaps across 5 viewports. Respect top-bar safe insets (`y > 0`).
- **Critical Luau pitfall (`ipairs` stops at `nil`):** Building `{ root:FindFirstChild("A"), root:FindFirstChild("B") }` and iterating with `ipairs` silently skips `"B"` if `"A"` was removed — iterate a name array `{ "A", "B" }` instead.
- **Touch input is part of phone UI:** Enable sprint-on-move for touch (remove separate sprint hold button) and scale touch ability bars (`~1.9x` -> `44.6px` taps at `667x375`) with device-appropriate key glyphs (none on touch).
