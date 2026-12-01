---
title: Studio Workflow reference
---

<!-- tldr:start -->
Core Roblox Studio workflow reference: Explorer query syntax, Pre-attribute reversible edits, Command Bar clone-require and limits, Studio settings/shortcuts/custom tabs, Rojo/Wally/Selene/StyLua/luau-lsp/Git CI and Open Cloud Place Publish + Luau Execution APIs, Toolbox backdoor scanning, Packages, Version History backups, Team Create/Drafts, Places/Universes, and Testing/Network Simulator modes.
<!-- tldr:end -->

## Explorer Queries Command Bar and Studio Setup

**Explorer search language (`Ctrl Shift X`):**
- Operators: substring (`lantern`), equality (`ClassName = Decal`, `Locked = true`), partial enum (`Material == plas`), comparison (`Transparency ~= 0.5`), field (`Color.R > 120`), whole value (`Size > "20, 5, 20"`), exact class (`is:Part`), superclass (`is:BasePart`), tag (`tag:LightSource`), path (`Cart.*.Trim`), descendants (`CarModel.**`), boolean `and`/`or` + parens. `Ctrl A` selects matches only.
- High-value queries: `Map.** is:BasePart Anchored=false`, `is:BasePart CastShadow=true Size < "1, 1, 1"`, `is:MeshPart CollisionFidelity == precise`, `Workspace.** is:LuaSourceContainer`.
- **Paste gotchas:** `Ctrl V` always pastes into top-level `Workspace`; use `Ctrl Shift V` (Paste Into) or right-click **Paste Into At Original Location** (preserves CFrame). Turn **off** "Increment names for new instances" if code uses `FindFirstChild`. Avoid `FindFirstChild` class collisions (check `IsA`).

**Attributes and reversible `Pre*` edits:**
- Attributes support 15 types (`string`, `boolean`, `number`, `UDim`, `UDim2`, `BrickColor`, `Color3`, `Vector2`, `Vector3`, `CFrame`, `NumberSequence`, `ColorSequence`, `NumberRange`, `Rect`, `Font`), **NOT `EnumItem`** (store `"Enum:" .. old.Name`).
- Store original once (`if inst:GetAttribute(key) == nil`), restore and clear with `SetAttribute(key, nil)` on revert, and strip accepted backup attributes (they replicate to clients). Save reusable class defaults via `Edit > Save as Default [Class]` (`DefaultInstances.rbxm`).

**Command Bar (`Ctrl 9`) & Studio scripting rules:**
- Multi-line Command Bar: `Enter` newline, `Ctrl Enter` run, 10-item history (`Ctrl Up/Down`), `Ctrl B` saves per-machine. Always guard Edit tools: `if game:GetService("RunService"):IsRunning() then error("edit-only") end`.
- Hard limits: `Script.Source` **200,000 chars**, single function **200 locals**, `HttpService` **500 req/min**, synchronous call budget **< 1.5s**. Never leave Command Bar loops running (interferes with `ChangeHistoryService`).
- **Clone-require** (beats stale Edit `require` cache): clone `ModuleScript`, parent beside original, `pcall(require, clone)`, then `:Destroy()`.
- Headless Studio CLI: `RobloxStudioBeta.exe --task RunScript --localPlaceFile "game.rbxl" --runScriptFile "audit.luau" --outputFile out.log --quitAfterExecution`.

**Key Studio settings (`Alt S`, per-machine; read via `settings().Studio[name]`):**
- Turn **off**: `LoadUserPluginsInRunModes`, `Format On Type` / `Format On Paste` (when using StyLua), `Respect Studio shortcuts when game has focus` (if game binds keys Studio intercepts), and zero out Network Simulator after testing.
- Turn **on**: `Auto-Recovery Enabled` (`5` min; `%LOCALAPPDATA%\Roblox\RobloxStudio\AutoSaves`), `PluginDebuggingEnabled`, `Enable Http Sandboxing`, `ReloadLocalPluginsOnChange`, `Enable Script Analysis`, Output **Show Context** (blue = Client, green = Server) + **Show Source**.
- **Custom Ribbon Tabs JSON:** `%LOCALAPPDATA%\Roblox\<userID>\CustomRibbonTabs` (Win) / `~/Documents/Roblox/<userID>/CustomRibbonTabs` (Mac); `RibbonLayout.json` controls order. **Drafts** window must be added to a custom tab.
- **Viewport & shortcut traps:** `Alt`-click cycles selection; `Ctrl D` collides (Duplicate vs Next-match cursor); `Ctrl U` collides (Ungroup vs Remove cursor); save/restore `StarterGui.ShowDevelopmentGui` and reset stuck `CameraType.Scriptable` via `task.delay(0.6, ...)` after captures; wait a few seconds and move camera after big terrain writes to finish re-meshing.

## Rojo Wally Selene StyLua and Git CI

**Rojo vs built-in Script Sync:**
- **Script Sync:** Scripts/Folders only, max **10,000 scripts/root** and **128 roots**, drops attributes/tags on scripts, skips `PackageLink`.
- **Rojo (7.7+):** Full filesystem sync, `$attributes`, Team Create sync lock, `rojo syncback`, DNS rebinding `Host`/`Origin` check, default port **34872**. Guard live places with `servePlaceIds`/`blockedPlaceIds`, set `emitLegacyScripts: false`, and remember **`$ignoreUnknownInstances` defaults `false` when `$path` is set** (dangerous on `Workspace` if omitted).
- **Incompatible file suffixes:** `x.client.luau` emits a `Script` with `RunContext = Client` (runs anywhere, including `ReplicatedStorage`/`Workspace`) in Script Sync and Rojo `emitLegacyScripts: false`, vs a `LocalScript` (client containers only) in Rojo's legacy default. `x.plugin.luau` emits `RunContext = Plugin` (Rojo 7.5+).

**Toolchain pinned via Rokit (`rokit.toml`; also reads `aftman.toml`/`foreman.toml`):**
```toml
[tools]
rojo = "rojo-rbx/rojo@7.7.1"
wally = "UpliftGames/wally@0.3.2"
selene = "Kampfkarren/selene@0.32.0"
stylua = "JohnnyMorganz/StyLua@2.6.0"
luau-lsp = "JohnnyMorganz/luau-lsp@1.70.1"
lune = "lune-org/lune@0.11.1"
```
- **Wally (`wally.toml`):** `[dependencies]` -> `Packages/` (`ReplicatedStorage`), `[server-dependencies]` -> `ServerPackages/` (`ServerStorage`, never `ReplicatedStorage`), `[dev-dependencies]` -> `DevPackages/`. **Commit `wally.lock`**; `.gitignore` `Packages/`, `*.rbxl`, `*.rbxlx`, `sourcemap.json`, `globalTypes.d.luau`. Use `.gitattributes` (`* text=auto eol=lf`).
- **Selene (`selene.toml`):** `std = "roblox"` (auto-refreshes every 6h; pin via `roblox-std-source = "pinned"` for offline CI).
- **StyLua (`stylua.toml`):** Always set `syntax = "Luau"` (default `All` misparses Luau `::` casts vs Lua 5.2 labels).
- **CI check pipeline (`ci.yml`):** `wally install` -> `stylua --check src` -> `selene src` -> `rojo sourcemap default.project.json -o sourcemap.json` -> `luau-lsp analyze --platform=roblox --sourcemap=sourcemap.json --definitions=@roblox=globalTypes.d.luau --ignore="Packages/**" src` -> check every script `< 195,000` chars + Lune unit tests -> `rojo build -o build.rbxl`.

**Open Cloud Place Publishing v1 & Luau Execution v2 (Oct 2026):**
- **Publish place:** `POST https://apis.roblox.com/universes/v1/{universeId}/places/{placeId}/versions?versionType=Saved|Published` (`x-api-key`, `universe-places` Write, `application/octet-stream` `.rbxl`). **CRITICAL LIMITATION:** does **NOT** update `EditableImage`, `EditableMesh`, `PartOperation` (unions), `SurfaceAppearance`, or `BaseWrap` — publish from Studio after modifying those.
- **Headless server tests (Luau Execution v2):** `POST https://apis.roblox.com/cloud/v2/universes/{universeId}/places/{placeId}/versions/{versionId}/luau-execution-session-tasks` (`{"script": "..."}`, scope `universe.place.luau-execution-session:write`), poll `GET .../cloud/v2/{task_path}` every 3s until `COMPLETE|FAILED`, read logs at `.../logs`. Limits: script `<= 4 MB`, runtime `<= 5 min`, return `<= 4 MB`, logs `<= 450 KB`, **max 10 incomplete tasks/place**, rate limits **5 create/min**, **200 get/min**, **45 logs/min**, **no physics**, changes not saved.

## Toolbox Safety Packages and Version Backups

**Creator Store & Toolbox backdoor safety:**
- Forbidden Creator Store patterns (moderated post-hoc, not blocked by compiler): Lua VMs, `getfenv`/`setfenv`, `require(assetId)`, `loadstring`, `InsertService:LoadAsset`, `AssetService:LoadAssetAsync`, `ModuleScript.LinkedSource`, obfuscated/bloated scripts.
- Common disguises: scripts named `Weld`, `Light`, `ThumbnailCamera`, `Fire`, `Smoke`, `Sparkles`; 40+ spaces pushing code off-screen; `string.char(...)` or `\x` hex chains; delayed activation (`task.wait(math.random(300, 900))`); hardcoded userId admin hooks.
- **Quarantine procedure:** Named save -> insert into empty scratch baseplate -> right-click **Disable Scripts** -> Explorer query `ModelName.** is:LuaSourceContainer` -> run read-only `execute_luau` scanner below -> strip scripts / re-export meshes under your account.
```lua
local PATTERNS = {
	"require%s*%(%s*[%d%(]", "[gs]etfenv", "loadstring", "LoadAsset",
	"string%.char%s*%(%s*%d+%s*,%s*%d+%s*,%s*%d+", "\\x%x%x\\x%x%x\\x%x%x",
	string.rep("[ \t]", 40) .. "%S",
}
local SUS_NAMES = { Weld=true, ThumbnailCamera=true, Light=true, Fire=true, Smoke=true, Sparkles=true }
for _, inst in ipairs(game:GetDescendants()) do
	if inst:IsA("LuaSourceContainer") then
		local ok, src = pcall(function() return (inst :: any).Source end)
		if ok and type(src) == "string" then
			for _, pat in ipairs(PATTERNS) do
				if string.find(src, pat) then warn("SUS", pat, inst:GetFullName()) end
			end
			if SUS_NAMES[inst.Name] or #src > 100000 then warn("CHECK", inst:GetFullName(), #src) end
		end
	end
end
```
- **Asset Privacy & Distribution (Oct 2026):** Open Use is irreversible; Restricted loads only in granted games (grants are permanent); animations only play under the owning user/group. 30-day upload quotas (account `>= 2` days): verified Mesh/Image/Model **200**, Audio **100**, Plugins **10**; unverified **10** / **2** plugins. Fix broken Windows Toolbox WebView2 by deleting `%LOCALAPPDATA%\Roblox\RobloxStudio\WebView2` with Studio closed.

**Packages (`PackageLink`) rules:**
- Wrap single objects in a `Model` before converting; create under the **group** for team games (ownership transfer unsupported). Never delete/move `PackageLink`.
- Edits **not** counted as modifications: root rename, root move/rotate, toggling root `ScreenGui`/`SurfaceGui`/`BillboardGui.Enabled`, external Weld target. All other edits (even unlocking a read-only script!) mark modified and disable `AutoUpdate`.
- `AutoUpdate` pulls **only on place open**; **Update All** saves places without publishing and skips modified copies (close other Studio windows first). Publish nested packages **inside-out**. Per-copy root attribute overrides survive updates.
- Packages save authoring time, **not memory** — avoid 1 script per copy (use tags + one `CollectionService` controller). Keep packages outside Rojo trees. Audit version drift by scanning `PackageLink` (`PackageId`, `VersionNumber`).

**Version History and 7-layer backup strategy:**
- Layers: `Pre*` attributes -> disk change snapshots (`TerrainRegion`/JSON/`.lua`) -> `.rbxm` disk archive -> named cloud versions (`Ctrl Alt S`) -> Script History -> Git -> local `.rbxl`.
- **Never keep backup folders in-place:** bloated places hit `1.07M+` instances (`15 fps`) and the **100 MB** place cap (`ReplicatedStorage` downloads to every client).
- **Restore rules:** Version History does **not** cover DataStores, Packages, other places, Configs, or local drafts. Always **disable Team Create before restoring**, then publish and restart servers. For surgical recovery, `Open Local Copy` of an old version and **Paste Into At Original Location**.
- Export `.rbxm` via `plugin:PromptSaveSelectionAsync` (replaces deprecated `PromptSaveSelection`) or `SerializationService:SerializeInstancesAsync({ inst })` + `EncodingService:Base64Encode` (pace disk-archive POSTs at `task.wait(0.13)` under 500 req/min and verify read-back before deleting).

## Team Create Places and Testing Modes

**Team Create & Drafts (Oct 2026):**
- Adding collaborators requires ID verification or facial age estimation (solo exempt; age bands `<9 -> <13`, `9–12 -> <16`, `13–15 -> 9–17`, `16–17 -> 13+`, `18+ -> 16+`, lifted by trusted friends or parent consent). Use a **Group** for >2 editors.
- **Live Scripting** auto-saves every 4–5 min (`Ctrl S` saves immediately); **View Script History** recovers single scripts. **Drafts** (`Experience Settings > Enable Drafts Mode`) store per machine; Team Test runs committed code, not drafts; restoring a collaborator-deleted drafted script puts it under **`Workspace`** (re-parent it!).
- Shared-place rules: last-write-wins, no locks/branches, assign `Owner` attributes on folders, use `test_<initials>_` prefixes, probe UI off-screen with integer offsets (fractional `UDim` offsets in `StarterGui` caused stale `Padding` under sync), and **disable Team Create before Version History restores**.

**Places, Universes, and Graceful Restarts:**
- `game.GameId` (universe), `game.PlaceId`, `game.PlaceVersion`, `game.JobId` (`PlaceId == 0` and `GameId == 0` in unpublished Studio files). Places share no runtime memory — only universe services (DataStores, MemoryStores, MessagingService, products, badges).
- **Change start place:** Open new start place -> `File > Publish As` -> same experience -> overwrite current start place -> restart servers. Lock non-start test places with **Secure within universe only**.
- **Separate Dev & Live universes:** Map product/pass/badge IDs by `game.GameId` (explicitly handling `0 -> "Studio"`). Never leave `Enable Studio Access to API Services` on carelessly in a live universe.
- **Graceful server restart warning:**
```lua
game.ServerRestartScheduled:Connect(function(restartTime: DateTime, source: Enum.CloseReason)
	local secs = math.max(0, restartTime.UnixTimestamp - DateTime.now().UnixTimestamp)
	noticeRemote:FireAllClients("update", secs, source == Enum.CloseReason.DeveloperUpdate)
end)
```
Use Creator Hub **Restart only outdated versions** with **1–60 min delay** on schema changes.

**Testing Modes & Emulation (Oct 2026: `Play` renamed to `Test`):**
- Modes: **Test** (`F5`, local server+client), **Test Here**, **Run** (`F8`, server only), **Server & Clients** (`F7`, 1 server + 1–8 clients + Party Simulator), **Team Test** (real Roblox servers), **Stop** (`Shift F5`). Client = blue border/Output; Server = green.
- **Studio Pause trap:** Pausing halts `PreAnimation`, `PreSimulation`, `PostSimulation`, `Stepped` — **`PreRender`, `Heartbeat`, and `RenderStepped` keep firing!** Put pauseable sim logic on `PreSimulation`/`PostSimulation`.
- **Network Simulator presets (In / Out latency, jitter, loss):** Ideal Fiber `8ms/0/0%` (still adds 8ms — zero manually for 0ms!), Wired `25/3/0%`, Wi-Fi `30/12/0.2% | 30/15/0.3%`, Mobile 4G `45/20/0.4% | 55/30/0.5%`, Bad 3G `150/70/0.5% | 180/90/0.5%` (additive in Team Test).
- **Scripted testing (Studio-only):** `StudioTestService` (`ExecutePlayModeAsync`, `ExecuteRunModeAsync`, `ExecuteMultiplayerTestAsync`, `GetTestArgs`, `EndTest`), `StudioDeviceSimulatorService`, `UserInputService:CreateVirtualInput()`. Guard Studio test flags behind `if not RunService:IsStudio() then return nil end`.
- **Studio vs Live gaps:** `TeleportService` fails in Studio; `RegisterKeyframeSequence` and runtime `EditableMesh`/`EditableImage` work in Studio and fail live; Studio purchases do not match live `ProcessReceipt`. Always finish the 7-step ladder: Run -> Test -> Device Simulator -> 2 Clients -> Network Simulator 3G -> Team Test -> Published private server.

## Rojo Wally Team Create SetSetting and Roblox Assistant

### `Rojo` and `Wally` Discipline

- **One sync convention per repo:** Decide and document whether the project uses **Rojo** or Studio **Script Sync**—never mix both naming conventions in one repository.
- **Avoid vanished Studio edits:** When `rojo serve` syncs files from disk into Studio, mapped folders must be **code-only** and edited strictly on disk (Studio edits inside Rojo-mapped trees are overwritten on sync).
- **Never live-sync a feature branch into a shared place:** Give each developer or branch a personal dev place, and gate every pull request in CI with **StyLua**, **Selene**, **`luau-lsp`**, and **`rojo build`**.
- **Tool and package pinning (`Wally` + `Rokit`):** Pin CLI tools with **Rokit** and Luau libraries (including React-Lua / Fusion) with **Wally**. For games, commit `wally.lock` so every developer and CI runner gets identical code, and add `Packages/` (and `ServerPackages/`) to `.gitignore`. When teams review shared code in Git PRs, keep it in Wally packages or a monorepo rather than Roblox Packages.

### `Team Create` Safety Rules

- `Team Create` turns a place into a continuously cloud-saved shared document (and supports shared Studio custom ribbon tabs via `CustomRibbonTabs` JSON + Reload custom tabs).
- **Collaborator age-check gate:** Confirm Roblox age-check compatibility for every collaborator **before** promising them Team Create edit access.
- **Disable before reverting:** Never revert or restore a Version History snapshot during an active Team Create session while others are editing—**disable Team Create first**, revert/restore, then re-enable.

### `Plugin:SetSetting` Security and Contention

- `plugin:SetSetting(key, value)` persists plain JSON **per user on that local machine**—not per place and not shared across a team.
- **Key/value character restrictions:** No backslashes in keys or values, and no newlines, quotes, or periods in keys.
- **Contention & secrets:** Multiple open Studio windows can overwrite each other's settings, and Roblox docs warn that `GetSetting`/`SetSetting` can silently fail under contention. **Never store API keys or secrets in `SetSetting`**—it is stored as a readable plain-text JSON file on disk accessible to any process running as the user.

### `Roblox Assistant`

- Roblox Assistant is Studio's built-in AI helper (internally using explore, screen-capture, and playtest subagents).
- It is free within **unpublished daily usage limits** that heavy Studio sessions can exhaust quickly—plan workflows so core development and CI never block on Assistant availability.
