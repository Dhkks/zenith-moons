---
title: Roblox Team Workflows reference
---

<!-- tldr:start -->
Operational workflows for Roblox teams: role/ownership maps, Team Create stage permissions, separate contractor sandbox experiences, Live Scripting vs Drafts protocols, machine-checkable expiring area claims, 7-step risk-ordered Luau code review and smells, four-document knowledge bases, <5-day developer onboarding, generated remote/header indexes, multi-place PackageLink drift and owner migration, pre-release gates, LiveFlags kill switches, SEV1-SEV4 incident response, DataStore version restores, blameless post-mortems, and disaster recovery runbooks.
<!-- tldr:end -->

## Team Roles Ownership Claims and Team Create Protocols

### Roles, Ownership Maps, and Workstream Contracts
- Name every role even when one person holds several: **Owner/Creative Director** (taste, account, prices), **Lead/Integrator** (plan, ownership map, shared modules, cleanup), **Systems Scripter**, **Content Builder**, **UI Builder**, **Tester** (scheduled role, not an afterthought), and **Release Owner**.
- **Ownership by instance path, not vague feature names:** Map e.g. `ServerScriptService.EnemyServer` rather than "Combat". Enforce with an ancestor `Owner` attribute checked by write tools, and treat undocumented folders as owned by someone else.
- **10-line workstream contract:** Before splitting a feature, write paths, attribute names/types, remote names/payloads, and owners (e.g., `Stage_<n>` with `Stage`, `Boss`, `RecommendedPower`, children `Floor/Arena/Spawns/Wall.Gate/Sign.StageSign`).
- **Friction-cutting conventions:** Prefix test objects `<prefix>_<workstream>_*` at reserved test pads; keep admin `UserId`s in **one** server module; maintain a **forbidden child-name list** (a clip named `Origin` shadowed a sibling `Origin` RemoteEvent and broke all kit damage — ban `Attack`, `Origin`, `FX`, `LocalCast`, `Moves`, `ItemRig`); keep a banned-asset list; keep Play mode out of shared Edit sessions.

### User vs Group Access and Staged Permissions (Oct 2026)
- Move beyond 2 friends or any contractor into a **Group** immediately: user-owned games only grant Edit to Roblox friends, do not separate Publish from Edit, lack group payouts, and leave with the owner.
- **Age checks:** Team Create requires ID verification or facial age estimation (owners included); incompatible age groups are blocked unless lifted by trusted friends or parent consent. **Important:** age-blocked collaborators still keep Edit for Save As, Open Cloud, and Creator Hub metadata — remove the role when offboarding.
- **Staged access:** Prototype (1–2 friends, user-owned OK) -> Pre-production (Group; Core = `Edit experiences` + `Playtest`; 2 Leads = `Publish experiences`; Contractor = per-game Edit on a **separate sandbox experience**) -> Production (Tester = Playtest on test experience; `Manage secrets` + `Edit Data Stores` restricted to data lead) -> Live (live edits by leads only; quarterly access audit).
- **Contractor sandbox trap:** Permissions attach to an **experience (universe)**, not a single place. Never put a contractor sandbox place inside the live universe. Create a separate group-owned sandbox experience with stripped secrets/monetization and **placeholder assets only** (Asset Privacy grants to experiences are **permanent and non-revocable**).

### Live Scripting vs Drafts and Expiring Area Claims
- **Enable Drafts Mode** is per experience and requires every collaborator to leave before applying. Use **Live Scripting** for 1–2 scripters or Rojo/Git teams (auto-saves every 4–5 min; `Ctrl+S` immediately; one editor per script; undo via View Script History). Use **Drafts** for 3+ Studio-only scripters touching shared scripts: commit at end of task/day, never build on stale drafts, always `Merge From Server` carefully, announce contract commits, and re-parent any collaborator-deleted script recovered via `Restore Script` (it restores under `Workspace`).
- **Rojo / Script Sync split:** Put `ServerScriptService`/`ReplicatedStorage.Shared`/client code in Git (Rojo/Script Sync, **one syncer per tree**), `Workspace.Map`/lighting/terrain in Team Create + claims, and Packages outside Rojo.
- **Machine-checkable expiring claims (`ServerStorage.DevTools.Claims`, run via `execute_luau`):**
```lua
--!strict
local Claims = {}
local function claimRoot(inst: Instance): Instance?
	local cur: Instance? = inst
	while cur and cur ~= game do
		if cur:GetAttribute("ClaimedBy") ~= nil then return cur end
		cur = cur.Parent
	end
	return nil
end
function Claims.claim(inst: Instance, who: string, note: string, hours: number?)
	local h = hours or 8
	assert(h > 0 and h <= 72, "keep claims under 72h")
	local existing = claimRoot(inst)
	if existing and existing ~= inst then error(`inside claim by {existing:GetAttribute("ClaimedBy")}`) end
	inst:SetAttribute("ClaimedBy", who); inst:SetAttribute("ClaimNote", note)
	inst:SetAttribute("ClaimUntil", os.time() + math.floor(h * 3600))
end
function Claims.assertFree(inst: Instance, me: string)
	local root = claimRoot(inst)
	if not root or root:GetAttribute("ClaimedBy") == me then return end
	if os.time() > ((root:GetAttribute("ClaimUntil") :: number?) or 0) then
		warn(`expired claim by {root:GetAttribute("ClaimedBy")} on {root:GetFullName()}; ask first`)
	else
		error(`{root:GetFullName()} claimed by {root:GetAttribute("ClaimedBy")}: {root:GetAttribute("ClaimNote")}`)
	end
end
return Claims
```
- **Revert safety:** Disable Team Create (`Live Collaborators > ... > Disable Team Create`) **before** any Version History restore so an idle laptop reconnecting after sleep cannot overwrite the revert. Run a quarterly 20-minute access audit reviewing Activity History, roles, Place Copying (`OFF`), and rotating secrets.

## Luau Code Review and Documentation Onboarding

### Seven-Step Risk-Ordered Luau Review
Read diffs in consequence order (not top-to-bottom): (1) **Trust boundaries** (`OnServerEvent`/`OnServerInvoke`/`ProcessReceipt`), (2) **Persistence** (DataStore retries, session locks, idempotency), (3) **Yields & ordering** (`WaitForChild`, web/DataStore calls inside shutdown/leave callbacks), (4) **Lifecycle** (`:Connect`/thread/instance cleanup), (5) **Types & nil** (`::` casts, `FindFirstChild`), (6) **Contracts** (remote/attribute/module shapes), (7) **Readability**.
- **Eight Luau smells to flag immediately:**
  1. **Concrete remote arg types:** Type every remote arg as `unknown`, narrow at runtime (`typeof`, `quantity == quantity` for `NaN`, `math.floor`, range check, rate limit, server-side price lookup).
  2. **Yield before save in `PlayerRemoving`:** Never `WaitForChild("leaderstats")` before saving; read from in-memory profile and ensure `BindToClose` waits for in-flight saves.
  3. **Leaked `:Connect`:** Every round/player connection needs matching `:Disconnect()` (or destroyed instance).
  4. **Unjustified `::` casts:** Question every `::` on `FindFirstChild`, `GetAttribute`, or remote inputs; prefer `FindFirstChildOfClass` + nil guard.
  5. **Name lookup collision:** Avoid `FindFirstChild` in mixed content/remote folders; isolate remotes or check `IsA`.
  6. **Ignored `pcall` result:** Always inspect `ok, err`, log context, and retry safely.
  7. **Non-idempotent grants:** Ask *"what happens if this runs twice?"* on every currency/item/quest/`ProcessReceipt` grant.
  8. **Require-time side effects:** Return a table with explicit `start()` called by the bootstrapper.
- **Process & AI-code lens:** Cap PRs at `~400` lines, `< 1` working day turnaround, automate formatting/linting/types (`StyLua`, `Selene`, `luau-lsp analyze`, TestEZ/Jest-Lua — never review failing checks), require `--!strict`, label comments `blocking / should / question / nit`. For AI-generated Luau check invented APIs, deprecated `wait/spawn/delay`, client trust, and untested edge cases; the human author owns every line. Studio-only teams review via Drafts `Compare With Server`, `View Script History`, Live Collaborators `Join`, and changelog lines.

### Four-Document Knowledge Base and <5-Day Onboarding
Keep four distinct documents so nothing rots into a 300 KB swamp:
1. **Project Map** (short, canonical, edited in place: names -> paths, zone coords, ownership, rules).
2. **Running Changelog** (append-only, later wins, mark old entries `[SUPERSEDED: ...]`; few lines per entry: `TAG-NAME`, date, verbatim owner quote, paths, **honest verification label** `"Edit-verified, NOT play-tested"` vs `"play-tested"`, exact revert line).
3. **Decisions Log + Pending Decisions** (date + verbatim owner quote so scope/force survive).
4. **Systems Notes** (dated, generate data tables from Studio; player-facing patch notes stay 1–3 headline lines in a small data module).

Track **days from first access to first merged change** (target `< 5` working days) and turn every day-1 question into a doc fix:
- **Start access 1 week early:** Age-check compatibility, group role, 2SV, sandbox experience, Git/Discord, toolchain (`rokit install && wally install && rojo sourcemap ... && stylua --check src && selene src`), signed agreement + guardian approval if minor.
- **Two-screen Day-1 Doc:** 1-paragraph game vision, 1-picture place map, non-negotiable shared-place rules on page 1, setup/test/ship steps, ownership table, 2-week plan + buddy (not the lead) + pre-picked starter tasks (1 system, crosses client-server once, ships week 1, off critical path). Give builders/artists role specs plus an in-place **reference scene** with visible budget counts.
- **Code-adjacent docs:** Require a 4-line module header (purpose, callers, never-do invariants, design/ADR link) and numbered immutable **ADRs** (`Status / Context / Decision / Consequences`).
- **Generated Remote + Header Index (run via `execute_luau`):**
```lua
--!strict
local RS, SSS = game:GetService("ReplicatedStorage"), game:GetService("ServerScriptService")
local rows = { "| Remote | Class | Doc |", "|---|---|---|" }
for _, inst in RS:GetDescendants() do
	if inst:IsA("RemoteEvent") or inst:IsA("UnreliableRemoteEvent") or inst:IsA("RemoteFunction") then
		local doc = inst:GetAttribute("Doc")
		table.insert(rows, `| {inst:GetFullName()} | {inst.ClassName} | {if typeof(doc) == "string" and doc ~= "" then doc else "**missing**"} |`)
	end
end
print(table.concat(rows, "\n"))
for _, root in { RS, SSS } do
	for _, inst in root:GetDescendants() do
		if inst:IsA("ModuleScript") then
			local ok, src = pcall(function() return (inst :: any).Source :: string end)
			if ok and src and not string.match(string.gsub(src, "^%s*%-%-![^\n]*\n", ""), "^%s*%-%-") then
				print("MISSING HEADER: " .. inst:GetFullName())
			end
		end
	end
end
```

## Packages and Shared Assets Across Multi-Place Games

### Three Sharing Layers and Asset Privacy (Oct 2026)
- **Asset IDs** (meshes, images, decals, audio, animations, videos): A re-upload creates a new ID; nothing updates in-place. **Asset Privacy** applies to newly created **images, decals, and meshes** when enabled (not audio/models/MeshParts/animations/packages). **Experience grants are permanent and non-revocable**; Open Use is irreversible; inserting a restricted asset into a collaborator's game grants that owner permission. Within one universe, restricted assets move freely across places; across universes, grant only to permanently owned experiences.
- **Packages** (`PackageLink`): Controlled by `Use & View` / `Edit`. **Gotcha:** A package containing restricted meshes/images inserts into another game that has `Use & View` on the package, but the inner meshes render **invisible** unless that game also has permission to those restricted assets.
- **Code:** Shared via Rojo + Git or Wally (prefer over packages for daily-changing code).

### How a Package Update Reaches Players
1. Edit copy (marks modified, disables AutoUpdate on that copy).
2. `Publish to Package` (new version created; **players see nothing**).
3. Studio `AutoUpdate` on open or `Update All` (**saves** target places, skips modified copies; close other Studio windows on target places first so unsaved sessions do not overwrite Update All; **players still see nothing**).
4. Lead **publishes every target place** (new servers only).
5. Lead **restarts/migrates outdated servers** (everyone updated).

### Multi-Place Discipline, Drift Check, and Owner Migration
- **Dev & Stable package pairs:** Edit `Kit_Lamp_Dev` freely in the test place; promote approved changes into stable `Kit_Lamp` used by live places. Write commit-style Package Version notes; treat configuration attribute names as breaking contracts; roll out test place -> canary live place -> `Update All`.
- **Where shared things belong:** Code -> Rojo/Git; shared HUD/menus -> Package or Rojo; Lighting -> config module + applier; props/kits -> Packages with AutoUpdate; large map regions -> never packages; bulk uploaded meshes placed by code -> ship as package transport, unpack into plain instances; live constants -> config modules / LiveConfig.
- **Cross-place drift manifest (run via `execute_luau` per place, compare JSON lines):**
```lua
--!strict
local HttpService = game:GetService("HttpService")
local byId: { [string]: { id: string, versions: { [string]: number }, manual: number } } = {}
for _, root in { workspace, game:GetService("ReplicatedStorage"), game:GetService("ServerStorage"), game:GetService("StarterGui"), game:GetService("Lighting") } do
	for _, inst in root:GetDescendants() do
		if inst:IsA("PackageLink") then
			local id = tostring(inst.PackageId)
			local e = byId[id] or { id = id, versions = {}, manual = 0 }
			byId[id] = e
			local v = tostring(inst.VersionNumber)
			e.versions[v] = (e.versions[v] or 0) + 1
			if not inst.AutoUpdate then e.manual += 1 end
		end
	end
end
print(HttpService:JSONEncode({ place = game.PlaceId, packages = byId }))
```
- **When a personal package owner leaves:** Package ownership **cannot be transferred**. Snapshot places -> unlink one copy (remove `PackageLink`) in a scratch place -> republish under the **Group** -> replace copies via `execute_luau` (`new:PivotTo(old:GetPivot())`, copy per-copy override attributes, check external `WeldConstraint` refs before destroying old copies) -> publish all places.

## Releases Live Incidents Rollbacks and Disaster Recovery

### Releases, Pre-Release Gates, Kill Switches, and Versioned Stores
- **States:** Edited (nothing live) -> Saved to Roblox (version history only) -> Published (new servers only) -> **Restart Servers** (Creator Hub: prefer **Restart only outdated versions** with `1–60` min bleed-off delay when schemas or remotes change; listen to `game.ServerRestartScheduled` to warn players and flush saves early).
- **Pre-release gate (audit via `execute_luau`):** Zero `RegisterKeyframeSequence` in gameplay code (works in Studio only, silent fail live); all animations published to experience owner/group; real non-zero product/pass IDs; script lengths `< 200,000`; admin allowlist in one module; no live runtime `EditableMesh`/`EditableImage` assumptions; phone UI checked; strip Studio `TEST_FLAGS` on live server start (`if not RunService:IsStudio() then ... ServerStorage:SetAttribute(name, nil) end`).
- **Kill switches:** Build before release for every risky or replacing system (keep the old path alive behind the switch until it survives a release). Poll live flags (`LiveFlags`, 30s refresh or MessagingService push), **keep last-known values on read error** (never flip to defaults on DataStore hiccups), default risky new features to `false`, and test the OFF path (e.g., safely closing open trades).
- **Versioned DataStores:** Suffix game progression stores (`PlayerData_v6`), keeping **`PurchaseReceipts` and `PlayerSettings` unversioned** so resets never wipe paid history. Pass `DataStoreGetOptions` with `UseCache = false` when verifying writes.

### Live Incident Response (SEV1–SEV4) and Blameless Post-Mortems
Follow exact order: `Detect -> Assess -> Contain -> Diagnose -> Fix -> Recover players -> Communicate -> Post-mortem`.
- **Severity (assign in first 5 minutes):**
  - **SEV1:** Lasting harm to player data or Robux, or spreading exploit -> contain in minutes, all hands. **Anything touching saves or Robux starts at SEV1.**
  - **SEV2:** Core loop broken for many players, no lasting harm -> contain within 1 hour.
  - **SEV3:** Degraded subset -> next update. **SEV4:** Cosmetic -> backlog.
- **Containment (fastest first):** Live flag OFF (seconds) -> disable purchase prompts (seconds) -> **read-only saves flag** (seconds; stops bad writes overwriting good saves) -> publish previous place version (minutes) -> restart outdated/all servers (minutes). Always check Roblox Status Page before blaming your code; prefer rollback over rushed hotfix.
- **DataStore recovery (Oct 2026):** DataStores snapshot the **first write per key per UTC hour**, kept **30 days** after being superseded (`ListVersionsAsync`, `GetVersionAsync`, `GetVersionAtTimeAsync(key, unixMs)`). Inspect before restoring; never overwrite a live session-locked profile while the player is online. Grant compensation idempotently (once per player, recorded in save, with expiry).
- **Communication & Post-Mortem:** Acknowledge early ("saves paused, progress before 14:00 is safe"), tell players what to avoid, update every `30–60` min during SEV1, close out transparently. Within days of every SEV1/SEV2, write a **blameless** post-mortem (Summary, single-timezone Timeline, Impact, Root Cause, What went well/badly/lucky) with owned, dated action items across **prevent**, **detect**, and **mitigate** (never "be more careful").

### Disaster Recovery Inventory and Runbooks (A–F)
Maintain off-Roblox copies for every asset class: weekly `.rbxl` exports (keep 1 month) + named Version History saves before risky/agent sessions; Git remote + secondary remote/`git bundle`; asset source files (`.blend`, `.png`, `.wav`, clips) + manifest (`id | name | source | owner | licence | date`) uploaded to the **group**; DataStore restore scripts + migration/audit logs; product IDs in config; secret regeneration list (values never in Git); 2SV + succession plan (>= 2 publishers, scoped/IP-restricted Open Cloud keys).
- **Runbooks (Stop bleeding -> Preserve evidence -> Restore):** (A) Bad publish -> restore Version History + publish + restart servers; (B) Compromised account -> recover account, strip group roles from second account, rotate all keys/secrets, audit versions/prices/payouts; (C) Corrupted data -> flag off writer, scope via logs, pure paid-value-safe repair within 30 days off-lock; (D) Moderated asset -> `search_game_tree` usages, fix & re-upload from source, update manifest; (E) Lost person -> execute succession, revoke roles/keys, re-upload personal assets to group; (F) AI agent damage -> stop agent, never shared-undo, restore pre-session named save or Git, review transcript. **Drill quarterly** on a scratch place.
