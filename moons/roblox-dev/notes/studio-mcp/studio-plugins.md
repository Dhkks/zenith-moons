---
title: Studio Plugins reference
---

<!-- tldr:start -->
Complete reference for building and publishing Roblox Studio plugins: RunService:IsEdit lifecycle and Janitor cleanup, versioned GetSetting/SetSetting storage, CreateDockWidgetPluginGuiAsync and Studio theming/virtualized lists, coroutine-safe ChangeHistoryService recordings, Selection normalization and Handles bulk operations, PluginSecurity auditing, and Creator Store USD selling and update compatibility.
<!-- tldr:end -->

## Plugin Lifecycle Entry Points and Settings

**Lifecycle and multi-window traps:**
- Plugins load once per open place window with separate module state sharing one settings file. When `LoadUserPluginsInRunModes` is enabled, plugins also load into Play Server/Client DataModels — **always guard top of script before creating UI:**
```lua
--!strict
local RunService = game:GetService("RunService")
if not RunService:IsEdit() then return end
require(script.Main)(plugin)
```
- The `plugin` global exists **only** in the top-level plugin Script (`RunContext = Plugin`, or `*.plugin.luau` in Rojo 7.5+); pass `plugin` into ModuleScripts.
- `plugin.Unloading` fires on disable, uninstall, update swap, or place close (not on Studio crash). Toolbars, `DockWidgetPluginGui`, and `PluginGui` auto-clean; connections and DataModel instances do **not**. Collect connections, instances, and cleanup functions in a single `Janitor` and clean in reverse order on `plugin.Unloading`.
- Reloading via `PluginDebugService` (`PluginDebuggingEnabled` + `Save as Local Plugin`, delete original script, reload with `Ctrl Shift L`, or `ReloadLocalPluginsOnChange` for Rojo builds) does **not** clear DataModel leftovers or open recordings — clean leftovers at startup.
- **Require cache trap:** `require` caches place `ModuleScript`s for the plugin's lifetime — clone-require or read explicit values instead.
- **3D visual helpers:** Parent gizmos/previews to `CoreGui` (plugins have access; not saved or replicated in Team Create). If DataModel parenting is unavoidable, use a prefixed name (`__MyToolPreview`), tag it, and delete leftovers at startup.

**Entry point APIs:**
- `plugin:CreateToolbar(name)` -> `toolbar:CreateButton(id, tooltip, icon)`, `.Click`, `:SetActive(bool)`, `.ClickableWhenViewportHidden = true` (default `false`; set `true` for tools usable while editing scripts). Never create toolbars conditionally or asynchronously.
- `plugin:CreatePluginAction(actionId, text, statusTip, icon, allowBinding)` -> `.Triggered`. Prefix `actionId` and never rename it (it is the persistence key for user keybindings).
- `plugin:CreatePluginMenu(id, title, icon)` -> `:AddAction`, `:AddNewAction`, `:AddSeparator`, `:AddMenu`, `:Clear()`, `:ShowAsync()`. Create once at startup (creating per right-click leaks).

**Versioned `plugin:GetSetting` / `SetSetting`:**
- Persists plain JSON per user/machine on disk (never store secrets). Keys forbid `\`, newlines, quotes, and `.`; values forbid `\`.
- Multi-window contention can silently drop writes — wrap in `pcall`, store one versioned table (`schema = 2`, plus `lastSeenVersion`) under a single key, migrate on read, and read back after write (`back.schema == s.schema`) to confirm.

## DockWidgets Theming and Virtualized UI

**Widget creation and persistence:**
- Always call **`plugin:CreateDockWidgetPluginGuiAsync(pluginGuiId, info)`** (yields). Non-async `CreateDockWidgetPluginGui` is **deprecated**.
- `DockWidgetPluginGuiInfo.new(initialDockState, initialEnabled, initialEnabledShouldOverrideRestore, floatingXSize, floatingYSize, minWidth, minHeight)`. Keep `pluginGuiId` permanent and prefixed; pass `initialEnabledShouldOverrideRestore = false` to respect user layout (never ship `initialEnabled = true, override = true`).
- `DockWidgetPluginGui` inherits `PluginGui` -> `LayerCollector` (parent `GuiObject`s directly). `HostWidgetWasRestored` detects first-run hints. `BindToClose` **cannot** prevent or delay close (`Enabled` still becomes `false`) — use it (plus `WindowFocusReleased`) only to save drafts. Sync toolbar state via `widget:GetPropertyChangedSignal("Enabled")` -> `button:SetActive(widget.Enabled)`. Design down to 200x150px.

**Studio theming without connection leaks:**
- Read colors via `settings().Studio.Theme:GetColor(Enum.StudioStyleGuideColor.X, Enum.StudioStyleGuideModifier.Y)` (`Default`, `Selected`, `Pressed`, `Disabled`, `Hover`). Core roles: `MainBackground`, `MainText`, `SubText`, `DimmedText`, `Button`, `ButtonText`, `ButtonBorder`, `InputFieldBackground`, `InputFieldBorder`, `Border`, `Item`, `TableItem`, `ErrorText`, `WarningText`, `Separator`, `ScrollBar`.
- Connect `settings().Studio.ThemeChanged` **once per widget**, tag elements with `obj:SetAttribute("ThemeRole", role)`, and re-apply across `root:GetDescendants()`. Never connect `ThemeChanged` per rebuilt row.
- Typography: 14px body / 12px secondary, `Enum.Font.SourceSans` (or `Font.fromEnum`), never `TextScaled`, `TextTruncate = Enum.TextTruncate.AtEnd`, fixed 24–28px row heights, `AutomaticCanvasSize = Y` with `CanvasSize = UDim2.new()`.

**Virtualized lists and dirty-flag refresh:**
- Cap lists (e.g. 500 rows) or virtualize: fixed `ROW_H = 24`, `AutomaticCanvasSize = None`, `CanvasSize = UDim2.fromOffset(0, count * ROW_H)`, pool `math.ceil(AbsoluteWindowSize.Y / ROW_H) + 2` rows updated on `CanvasPosition` and `AbsoluteWindowSize`. Connect `Activated` **once** at row creation and read the row's current index from an attribute.
- For burst events (`SelectionChanged`, `DescendantAdded`, `Enabled`, `WindowFocused`), set `dirty = true` and flush at most once per `RunService.Heartbeat` (fires in Edit) only when `widget.Enabled` and `not busy`.

**Input, cursors, and drag/drop:**
- `UserInputService` does **not** work inside DockWidgets. Use `GuiButton`/`TextBox`, a transparent full-size `Frame.InputBegan` for raw keys while focused, or `PluginAction` for global shortcuts. Call `textBox:ReleaseFocus()` on submit.
- Cursors: `plugin:GetMouse().Icon = "rbxasset://SystemCursors/PointingHand"` (reset `""` on leave).
- Drag/drop: `plugin:StartDrag({ Sender, MimeType, Data, MouseIcon, DragIcon, HotSpot })` with custom `MimeType` (`application/x-mytool-preset`) and validated JSON string `Data`.

## Crash-Safe Undo with ChangeHistoryService

**Modern recording API vs deprecated `SetWaypoint`:**
- `ChangeHistoryService:SetWaypoint` is marked **"deprecated soon"**. Always use recordings (`ChangeHistoryService` is a no-op in running games).
- `TryBeginRecording(name: string, displayName: string?) -> string?`: returns `nil` if this plugin already has an open recording or during solo playtest. Use a stable prefixed machine `name` (`"MyTool.Snap"`) and human `displayName` with counts (`"Snap 12 parts"`).
- `FinishRecording(identifier: string, operation: Enum.FinishRecordingOperation, finalOptions?)`:
  - `Commit`: records undo waypoint.
  - `Cancel`: discards and **reverts** captured changes, and **ignores `identifier`**.
  - `Append`: merges into immediately preceding waypoint (check `GetCanUndo()` matches your waypoint name first so you do not merge into another plugin's step).
- **NEVER call from plugins:** `Undo()`, `Redo()` (operates on the shared stack — one undo in a shared session rolled back ~40 collaborator waypoints), `ResetWaypoints()` (destroys history), or `SetEnabled(false)` (permanently wipes undo/redo stack).

**Crash-safe `Recorder` helper (handles errors AND accidental yields):**
```lua
local CHS = game:GetService("ChangeHistoryService")
local Recorder = {}

function Recorder.recoverStale()
	if CHS:IsRecordingInProgress() then
		CHS:FinishRecording("", Enum.FinishRecordingOperation.Cancel)
	end
end

function Recorder.run(name: string, displayName: string, fn: () -> ()): (boolean, string?)
	local id = CHS:TryBeginRecording(name, displayName)
	if not id then return false, "recording unavailable" end
	local thread = coroutine.create(fn)
	local ok, err = coroutine.resume(thread)
	if ok and coroutine.status(thread) == "dead" then
		CHS:FinishRecording(id, Enum.FinishRecordingOperation.Commit)
		return true, nil
	end
	if coroutine.status(thread) == "suspended" then coroutine.close(thread) end
	CHS:FinishRecording(id, Enum.FinishRecordingOperation.Cancel)
	return false, if not ok then tostring(err) else "yielded inside recording"
end
```
- **Compute, then record:** Run raycasts, scans, HTTP, and math first; open the recording, apply writes synchronously in 1 frame, and commit. Call `Recorder.recoverStale()` at plugin startup (reloads do not cancel open recordings).
- **Interactive drags/sliders:** Either begin on mouse-down, mutate on drag, and `Commit` on mouse-up (wiring `Cancel` to Escape, `plugin.Deactivation`, `BindToClose`, and `Unloading`), OR preview in `CoreGui` and commit once on release.
- **Undo blind spots:** Undo does **not** revert `plugin:SetSetting`, local HTTP files, uploaded assets, or API terrain writes (use `Terrain:CopyRegion`). Re-validate `inst.Parent` after undo/redo (`OnUndo`/`OnRedo`). In Team Create, pair bulk ops with `Pre_*` attribute backups and an explicit recorded Revert button.

## Selection Normalization Handles and Bulk Ops

**`Selection` service and normalization:**
- API: `Selection:Get()` (click order not guaranteed), `Set(list)`, `Add(list)`, `Remove(list)`, `SelectionChanged` (no args — call `Get()`), `SelectionThickness` (default `0.02`). Selection is for human-triggered plugin actions only — never automated/agent jobs.
- **Always normalize before mutating:**
  1. Build a lookup set and keep only **roots** where `inst.Parent ~= nil` and no ancestor is in the set (prevents double-moving a Model and its children).
  2. Decide deliberately between **roots** (`PivotTo`/`GetPivot` for models) and unique **`BasePart`s** (material/color/collision).
  3. Skip `inst.Locked` parts by default and report `skippedLocked`.
  4. Exclude `Terrain`; skip `Tool`/Character rigs by default; walk ancestors for `PackageLink` and warn before modifying packages; confirm selections `> ~5,000` parts; skip unchanged property writes; split multi-frame work into separate announced recordings.

**Studio transform settings (read at use time, never cached at startup):**
- `plugin.GridSize` / `StudioService.GridSize` (studs), `StudioService.RotateIncrement` (degrees), `StudioService.UseLocalSpace`, `plugin.CollisionEnabled`, `plugin:GetJoinMode()` (`Enum.JointCreationMode`), `plugin:GetSelectedRibbonTool()`, `plugin:SelectRibbonTool(tool, pos)` (yields/needs `task.wait()` after).

**Viewport `PluginMouse`, `Handles`, and `ArcHandles`:**
- Only 0 or 1 plugin can be active: `plugin:Activate(exclusiveMouse)`, `plugin:IsActivated()`, `plugin:Deactivate()`, `plugin.Deactivation`.
- `plugin:GetMouse()` exposes `Hit`, `Target`, `UnitRay`, `TargetFilter` (point at preview model), `Button1Down`, `Move`, `Icon`. Use `workspace:Raycast(mouse.UnitRay.Origin, mouse.UnitRay.Direction * 1000, params)` for precise picking. Always restore `mouse.Icon = ""` and disconnect on `Deactivation`.
- Parent `Handles` (linear) and `ArcHandles` (rotational) to `CoreGui` with `Adornee` set. Store start CFrame on `MouseButton1Down`, snap the **delta** (`start + snappedDelta`, never the running result to avoid drift), and wrap each drag in one recording.

**Core bulk-operation safeguards:**
- **Replace with prefab:** Guard `root ~= prefab and not root:IsAncestorOf(prefab)`; clone, `PivotTo`, optionally copy `Name`, `GetAttributes()`, and `CollectionService:GetTags()`; detach old via `old.Parent = nil` instead of `:Destroy()` (safer for undo restore); finish with `Selection:Set(newOnes)`.
- **Set property with backup:** Record `"Pre_" .. prop` attribute once for attribute-supported types (`boolean`, `number`, `string`, `Color3`, `Vector3`, `CFrame`; encode `EnumItem` as string) and skip unchanged values.
- **Distribute along axis:** Sort `PVInstance`s by `GetPivot().Position:Dot(axis)` and interpolate intermediates with `PivotTo` (note: spaces pivots; use `GetBoundingBox` for equal visual gaps).

## Plugin Security Auditing and Creator Store Publishing

**`PluginSecurity` is NOT a sandbox:**
- **Ungated capabilities:** Reading all script `.Source` / `ScriptEditorService:GetEditorSource` (**no permission prompt**), full DataModel CRUD (deleting/renaming `RemoteEvent`s, inserting models), `plugin:SetSetting`, `StudioService:GetUserId()`, `loadstring`.
- **Gated capabilities:** Writing scripts (`Source =`, `ScriptEditorService:UpdateSourceAsync` -> Script Injection prompt), `HttpService` (per-domain prompt; separate from game Allow HTTP Requests; approved domains remain approved across silent cloud plugin auto-updates).
- **Exfiltration risk:** Because script reading is ungated, any single approved HTTP domain lets a malicious plugin exfiltrate every script in the place.
- **Pre-install audit:** Insert plugin into an empty unpublished place (HTTP off) under `ServerStorage.PluginUnderReview` and scan all `LuaSourceContainer.Source` for `require%s*%(%s*%d`, `loadstring`, `[gs]etfenv`, `LoadAsset`, `LinkedSource`, `HttpService`, `%.Source%s*=`, `UpdateSourceAsync`, `\\%d%d%d\\%d%d%d\\%d%d%d`, `string%.char`.
- **Hardening local HTTP bridges & teams:** Bind `127.0.0.1` only (never `0.0.0.0`), whitelist job kinds (no arbitrary code strings), require a per-session random header token, enforce `RunService:IsEdit()` and strict filename allowlists (`[A-Za-z0-9_.-]`), never store API keys in `SetSetting` (use `HttpService:GetSecret` and narrowly scoped test keys), and pin local `.rbxm` builds for production teams.

**Creator Store publishing and USD selling rules (Oct 2026):**
- Select plugin script -> `Plugins > Publish as Plugin` (512x512 thumbnail) -> enable **Distribute on Creator Store** in Creator Hub.
- Eligibility: account `>= 2` days old, age check or government ID (phone does not count). 30-day quota: **10** plugins (verified) / **2** (unverified). Store listing: up to **1 video + 5 images** + optional **Try in Roblox** demo.
- **Forbidden on Creator Store:** custom Lua VMs, `getfenv`/`setfenv`, `require(assetId)`, `loadstring`, `InsertService:LoadAsset`, `AssetService:LoadAssetAsync`, `ModuleScript.LinkedSource`, obfuscation, extremely large scripts.
- **Selling (USD only; no Robux):** Stripe seller account (review up to 7 days; country locked; editing bank details freezes payouts -> edit right after payout), **18+** (or 13–17 with guardian), **2SV**, **individual ownership and individual buyers only** (no group-owned paid plugins). Unsupported countries include Brazil, China, India, Russia. Price **$4.99–$249.99**; **100% net proceeds** after tax/processing; **30-day escrow** then monthly payout on the 1st (~2-month lag); refunds/chargebacks/moderation clawbacks apply unless appealed within **5 days**. Paid plugins opt out of AI training by default (free opted in; opt-out clears dataset in 30d / models in 365d). Asset Privacy is not DRM (paid plugin source remains readable).
- **Updating & compatibility:** Always publish over the **same asset ID** and archive every released `.rbxm` for manual rollback. Track SemVer + `lastSeenVersion` for dismissible changelogs; for local builds without HTTP permission, check updates via `pcall(MarketplaceService.GetProductInfoAsync, ...).Description`. Prefix all place attributes/tags with a format version, migrate lazily inside recordings (never auto-migrate on load), and ship a recorded "Remove all tool data" button.
