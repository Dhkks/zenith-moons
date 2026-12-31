---
title: Roblox Studio Business reference
---

<!-- tldr:start -->
Roblox studio business, DevEx, contracting, revenue splits, commissions, portfolios, and IP/OSS licensing reference: Oct 2026 DevEx rates (0.0038 standard, 0.0054 US 18+ R15, 0.0035 legacy), 30k minimum and cash-flow timing, monthly studio budgets and 3-month runway, 8-step contractor SOW/change-order lifecycle, ServerStorage.Intake backdoor scanner, Roblox experience->group payout cascade, largest-remainder points pool allocator, commission pricing/contracts, discipline portfolios, Creator Store USD rules, License/Rights Manager, and Luau open-source SPDX table.
<!-- tldr:end -->

## DevEx Rates Eligibility Cash Flow and Studio Finance

*General information only — not legal, tax, or financial advice. Verify current DevEx Terms of Use on the Creator Hub; minors need a parent/guardian for contracts, bank accounts, portal setup, and taxes.*

### DevEx Rates and Eligibility (Oct 2026)
- **Standard rate:** **`0.0038 USD`** per Earned Robux (`30,000` Earned Robux = `$114 USD`; `~263` Earned Robux per `$1`). At 70% creator share, a 100-Robux product yields `70` Earned Robux (`$0.266 USD`; ~429 sales for `30k`).
- **U.S. 18+ rate (effective June 8, 2026):** **`0.0054 USD`** per qualifying Earned Robux (`~185` R$/USD, +42%) when ALL hold: purchase is pass/dev product/subscription/private server; buyer is U.S. 18+ verified (facial/ID); experience uses **100% R15 platform avatars** (no R6 mixing) or compliant articulated custom human/nonhuman rigs (`15+` parts/joints). Do not convert an existing R6 combat game solely for this bonus unless U.S. 18+ share justifies the rework.
- **Legacy rate:** **`0.0035 USD`** for balances earned before Sep 5, 2025 (10 am PT) — **legacy balances cash out first**, and spending Robux does not reduce them.
- **Rules & limits:** Only **Earned Robux** qualify (never purchased Robux); minimum `30,000` Earned Robux (keep a buffer — dashboard lags up to 24h); age `13+`; **1 request per calendar month** (cannot cancel once submitted); verified email + legal name only; **Tipalti** DevEx Portal registration must finish within **1 week** of invite or request declines; IRS **W-9** (U.S.) or **W-8** (non-U.S.); ~10 business days first time / ~5 returning + bank transfer.
- **Cash flow lag:** Sale -> holds (e.g., Creator Rewards 60-day hold) -> monthly DevEx window -> review -> bank = **4–8 weeks** from sale to bank. Never spend a launch spike before reversals clear; beware phishing tax emails.

### Studio Structure, Budgeting, Runway, and Risk Register
- **Two layers:** Start with a **Roblox Group** (dedicated secured owner account, never shared login, written succession). Add a **legal business entity** when paying cash outside Roblox, signing brand/IP deals, optimizing taxes, or formalizing partner equity.
- **Monthly budget (3-month average, separate Robux & USD):** Track `Earned Robux -> recurring team shares -> Robux contractors -> ads -> assets -> left in group`, then `DevEx USD -> software/tools -> cash contractors -> tax reserve`.
- **Runway:** `reserves / monthly fixed costs`. Hold **`>= 3` months** of fixed costs before adding fixed commitments.
- **Portfolio & governance:** Write prototype **kill criteria** before building (e.g., D1 retention after 2-week ad test). Draft a **Founders' Agreement** (equity, IP, decisions, exits, group control). Keep monthly records (`Revenue`, `Payouts`, `DevEx`, `Expenses`, `Agreements`, `Access`). Review a **Risk Register** quarterly (account takeover, moderation, data loss, economy dupe, key person exit, IP claim, platform change, team dispute, burnout) and assign one person to check Roblox announcements weekly.

## Hiring Contractors Statements of Work and Intake Security

### Hiring Decisions, Trials, and 8-Step Lifecycle
- **Hire when** work is clearly bounded, outside your skill set, and not the core loop's feel. Budget **`20–30%`** of contractor hours as your own briefing/review time. Run a **paid 2–4 hour trial** on representative non-critical work (never unpaid "tests").
- **8-step lifecycle:** (1) Written SOW with numbered checkable acceptance criteria + payment schedule -> (2) Written confirmation (parent/guardian if minor) -> (3) Least-privilege access (file delivery or **separate sandbox experience**, never live universe; keep private assets out of sandboxes; uploads to group) -> (4) Kick-off pack -> (5) **First small delivery integrated within 1 week** -> (6) Milestone acceptance + intake scan -> (7) Prompt payment -> (8) Same-day offboarding.
- **Checkable criteria & review window:** Replace vague asks with measurable checks (e.g., *"under 20,000 tris, textures <= 1024x1024, 30 fps on reference phone"* or *"passes StyLua/Selene, `--!strict`, 5 listed 2-player tests pass"*). Set a fixed review window (e.g., 5 working days, accepted by default if missed) and `2` included review rounds per milestone; bill every scope addition via a written **Change Order** (delta scope, price, date) mirrored in the scope ledger.

### Delivered Model Intake Backdoor Scanner (Run via `execute_luau` in Scratch Place)
Never press Play before reading delivered scripts. Place the delivered `.rbxm` under `ServerStorage.Intake` in a **scratch place** and scan:
```lua
--!strict
local intake = game:GetService("ServerStorage"):FindFirstChild("Intake")
assert(intake, "place delivered model under ServerStorage.Intake")
local HIGH = { "require(", "loadstring", "getfenv", "setfenv", "HttpService", "InsertService", "TeleportService", "MarketplaceService", "MessagingService", "DataStoreService" }
local MED = { "string.char", "string.reverse", "\\x", "\\u{", "Players:Ban", ":Kick(" }
local scripts, hits = 0, 0
for _, inst in intake:GetDescendants() do
	if inst:IsA("LuaSourceContainer") then
		scripts += 1; hits += 1
		print(`[HIGH] {inst:GetFullName()}: {inst.ClassName} present (art deliveries must have none)`)
		local ok, src = pcall(function() return (inst :: any).Source :: string end)
		if ok and src then
			for _, p in HIGH do if string.find(src, p, 1, true) then hits += 1; print(`[HIGH] {inst:GetFullName()}: "{p}"`) end end
			for _, p in MED do if string.find(src, p, 1, true) then hits += 1; print(`[MED] {inst:GetFullName()}: "{p}"`) end end
			if #src > 20000 and not string.find(src, "\n", 1, true) then hits += 1; print(`[HIGH] {inst:GetFullName()}: long single-line source`) end
		end
	elseif inst:IsA("RemoteEvent") or inst:IsA("RemoteFunction") or inst:IsA("BindableEvent") then
		hits += 1; print(`[MED] {inst:GetFullName()}: {inst.ClassName}`)
	elseif inst:IsA("IntValue") and inst.Value > 1000000 then
		hits += 1; print(`[LOW] {inst:GetFullName()}: large IntValue (possible loader id)`)
	end
end
print(`scan done: {scripts} scripts, {hits} findings`)
```
- **Same-day offboarding:** Strip group/per-game/sandbox/repo/Discord roles, inventory & re-upload personal-account assets to group, rotate API keys/secrets, apply exit payout rule with notice, write handover note, pay promptly.

## Revenue Splits Group Payout Cascades and Points Pools

### Revenue-Not-Profit Math and Vesting/Exit Rules
- **Pay contractors fixed; grant revenue shares only to vested core members** from a pre-set team pool (e.g., `30–40%`). Remember shares come off **gross Earned Robux**, not profit: if `100k` Earned Robux pays two `20%` shares (`-40k`), ads (`-30k`), and contractors (`-20k`), the owner who "kept 60%" nets only **`10%` (`10k`)**.
- **Mandatory clauses for every share:** Write shares in **Earned Robux** (no guaranteed USD rate), define **vesting** (e.g., `0%` month-1 trial -> linear to full share over 6 months), **active contribution bar** (hours/deliverables), **exit rule** (e.g., continues 3 months after stopping, drops to 3% for 12 months, then ends), **for-cause termination** (sabotage/leaks/abuse ends immediately), and **game sale/transfer** terms.

### Roblox Group Payout Mechanics and Cascade Trap (Oct 2026)
- `Manage and spend group revenue` requires 2SV. **One-time payouts** accept individual sends or CSV (`userId,payoutInRobux` — double-check every ID; no documented reversal). **Recurring payouts** run per experience or group-wide (paid-access local-currency games cannot split; private server subs lock the percentages active at purchase time).
- **The cascade trap:** Experience-level splits pay **first**; only the **remainder** flows into the group-level split; anything left stays in the group balance. Example on `1,000` Robux:
  - Experience split: A `40%` (`400`), B `30%` (`300`), C `10%` (`100`) -> remainder **`20%` (`200`)** flows to group split.
  - Group split (applied to `200`): D `20%` (`40` = **4% effective**), E `20%` (`40`), F `10%` (`20`) -> group keeps `100`.
  Always write the **effective percentage of game revenue** next to every split.

### Multi-Contributor Split Designs and Points-Pool Allocator
- **4 designs:** Fixed percentages (2–3 founders), Capped share (ends at fixed Robux total), Sunset share (fixed % for e.g. 12 months post-launch), or **Rolling Points Pool** (fixed pool e.g. `40%` recalculated monthly/quarterly over last 2 quarters from accepted-milestone points).
- **Deterministic largest-remainder allocator (run via `execute_luau`):**
```lua
--!strict
local function allocate(pool: number, points: { [number]: number }): { [number]: number }
	assert(pool >= 0 and pool <= 100 and pool == math.floor(pool), "pool must be integer %")
	local total = 0
	for _, p in points do assert(p >= 0); total += p end
	local res: { [number]: number } = {}
	if total == 0 then return res end
	local rows, assigned = {}, 0
	for id, p in points do
		local exact = pool * p / total
		local f = math.floor(exact)
		table.insert(rows, { id = id, f = f, rem = exact - f })
		assigned += f
	end
	table.sort(rows, function(a, b) return if a.rem ~= b.rem then a.rem > b.rem else a.id < b.id end)
	local left = pool - assigned
	for i, r in rows do res[r.id] = r.f + (if i <= left then 1 else 0) end
	return res
end
```

## Commissions Pricing Contracts and Developer Portfolios

### Pricing Commissions and Minimal Contracts (Seller Side)
- **Models:** Fixed price per clear deliverable (risk: vague scope), Hourly/daily with hard cap (best for bug fixing/unfamiliar code), Retainer (monthly cap, non-rollover).
- **Rate & quote math:** `min_hourly = target_yearly_income / (working_hours_per_year * 0.4..0.6)` (40–60% billable). `fixed_price = midpoint_hours * hourly_rate * risk_factor` (`1.2x` familiar, `1.5x` new work, `2.0x` unfamiliar codebase). Always convert Robux quotes to real USD at `0.0038` (e.g., `10,000 R$` = `$38 USD` — 20h work = `<$2/hr`) and confirm payout arrives as Earned Robux via group one-time payout.
- **Scope & 10-point agreement:** State `Includes`, **`Excludes`** (prevents scope creep), testing bar (e.g., 2-client Studio test), `2` revision rounds, out-of-scope hourly rate, parties (+ guardian if under 18), milestones (`100%` upfront small new client / `50-50` medium / `30-40-30` large — never send final files before final payment), deadlines tied to client asset delivery, two-way cancellation, confidentiality/NDA pricing, portfolio rights (default: after public release), delivery format (`.rbxm`, package, Git, or sandbox copy), and **asset upload handover** (deliver source files for client group upload so animations/meshes stay valid).
- **Ownership wording:** Distinguish assignment vs license, and **always reserve ownership of your pre-existing code/tools** (granting the client a permanent license to use them inside the deliverable). Remove debug prints/backdoors and include a handover note.
- **Minor & scam safety:** Never share home address/school/ID; keep chats in visible platforms; watch for unpaid "test tasks", "pay after live", overpayment refund scams, and fake payout screenshots (verify in your own Robux/bank history).

### Building a Roblox Developer Portfolio
Answer four hiring questions in `< 2` minutes: *Can they make work like mine? Is it shipped? What exactly did they do? Can they communicate?* **6 strong pieces beat 40 uneven ones.** Put best 3 on screen one of a single hub page.
- **Per-piece structure:** `Title | Context | My exact role (credit others, disclose AI assistance) | Problem | Approach | Measured results | Media | What I would change`.
- **Evidence by discipline:**
  - **Scripters:** Labeled videos of live behavior, architecture diagram, one clean `--!strict` tested module (no secrets/client code), MicroProfiler/cleanup before-after numbers.
  - **Builders / 3D:** Character-height gameplay views + wide shots, tri/part/texture phone budgets, wireframes/UVs + **in-Roblox** results (not Blender-only renders).
  - **Animators / VFX:** Looped clips at game camera distance on R15/custom rigs; game-speed + slow-mo VFX with particle/emitter budgets.
  - **UI / Designers:** Full multi-step flows across phone/tablet/PC + motion reel + design tokens; redacted specs, economy sheets, post-mortems.
- **Confidential work:** Ask written permission post-release -> rebuild mechanics from scratch in your own test place without client assets -> describe anonymously with numbers -> omit. Refresh every 3 months and verify showcase places stay clean and playable.

## IP Copyright Licensing Creator Store and Open-Source Luau

### Core IP Concepts, Creator Store Rules, and Official IP Tools (Oct 2026)
- **Four concepts:** **Copyright** protects concrete expression (code, meshes, art, music — not game genre ideas); **Trademark** protects brand names/logos (naming third-party anime, brands or game names is the operator's call); **License** sets usage rules; **Contract** assigns team/contractor ownership. *"Found online"* is never a license.
- **Creator Store dependencies & USD selling (Oct 2026):** You cannot distribute composite assets containing others' **Restricted** dependencies, nor resell edited bought assets with others' Restricted content (audio/video exception). Asset privacy controls loading, not legal rights. **USD selling rules:** Models (`$2.99–$49.99`) and Plugins (`$4.99–$249.99`) only; **Stripe** seller account; government ID verified; age `18+` (or `13–17` with guardian consent); seller keeps `100%` net proceeds minus taxes/processing; `30`-day escrow then monthly payout; **group-owned assets cannot be sold**.
- **License Manager & Rights Manager:** Rights holders register official IP in **License Manager** with maturity/DAU gates and typically `10–25%` auto-collected revenue share (immutable once created). For infringement against you, record source/version evidence and file accurately via **Rights Manager** — never brigade or harass.
- **Asset license log:** Log `Asset | Source & Date | License | Used in | Group Asset ID | Attribution needed`. Prefer `CC0` and `CC BY` (credit in-game); avoid `CC BY-NC` (monetized games are commercial), `CC BY-SA`, and unknown licenses.

### Open-Source Licenses for Luau Libraries (Checked Oct 2026)
Tools run locally/CI (**Rojo**, **Wally**, **Selene**, **StyLua**, **Lune** — MPL-2.0; **Rokit**, **luau-lsp** — MIT) do **not** infect your game code. For libraries shipped inside your game:
- **MIT / BSD:** Low risk — preserve copyright & license text (`roblox-lua-promise`, `Janitor`, `RbxUtil`/Trove/Signal/Comm, `GoodSignal`, `Fusion`, `React Lua`, `Jest-Lua`, `ZonePlus`, `jecs`, `Zap`, archived `Knit`).
- **Apache-2.0:** Low risk — keep LICENSE + NOTICE and mark modified files (`ProfileStore`, `ProfileService`, archived `Roact` & `TestEZ`).
- **MPL-2.0:** Low risk if library files stay unmodified (changes to MPL files must be shared if distributed).
- **GPL / LGPL / AGPL:** High uncertainty for Roblox distribution — most studios avoid without legal advice.
- **No license (common on DevForum/Creator Store/Discord):** All rights reserved — **do not use** without author permission. Also check AI-generated code that reproduces a known library verbatim.
- **10-minute compliance setup:** Keep `LICENSE`/`NOTICE` in `Packages/_licenses/` **and as comment headers in vendored ModuleScripts** (so they travel into Studio), mark Apache-2.0 edits, maintain a dependency log, and re-check licenses on Wally version bumps.
