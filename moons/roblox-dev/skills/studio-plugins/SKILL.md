---
name: studio-plugins
description: Build, theme, undo-proof, secure, audit, and publish Roblox Studio plugins. Use when writing Studio plugins, DockWidgets (CreateDockWidgetPluginGuiAsync), Studio ThemeChanged styling, crash-safe ChangeHistoryService TryBeginRecording/FinishRecording undo helpers, Selection normalization and Handles bulk tools, PluginSecurity audits, or Creator Store plugin publishing and USD selling.
---

# Roblox Studio Plugin Development and Security

Build crash-safe, Studio-themed, properly sandboxed Roblox Studio plugins with clean undo recordings, normalized bulk selection ops, and Creator Store compliance.

## When to use

- Creating or refactoring a Roblox Studio plugin (`RunContext = Plugin`, toolbar buttons, `PluginAction`, `PluginMenu`, `DockWidgetPluginGui`).
- Replacing deprecated `CreateDockWidgetPluginGui` or `ChangeHistoryService:SetWaypoint` with modern async/recording APIs.
- Building bulk selection tools, viewport `PluginMouse` / `Handles` / `ArcHandles` gizmos, or virtualized high-row-count DockWidget lists.
- Auditing third-party plugins for `PluginSecurity` risks, hardening local HTTP plugin bridges, or publishing/selling/updating plugins on the Creator Store.

## Rules

- **Guard startup with `RunService:IsEdit()`.** Return immediately before creating toolbars or UI when `LoadUserPluginsInRunModes` loads the plugin into Play DataModels.
- **Use modern plugin APIs only.** Call `plugin:CreateDockWidgetPluginGuiAsync` (not deprecated `CreateDockWidgetPluginGui`), `ChangeHistoryService:TryBeginRecording` / `FinishRecording` (not `SetWaypoint`), and `plugin:PromptSaveSelectionAsync` (not `PromptSaveSelection`).
- **Never call `Undo()`, `Redo()`, `ResetWaypoints()`, or `SetEnabled(false)` from a plugin.** Undo operates on the shared stack and can roll back collaborators. Recover stale recordings at startup via `FinishRecording("", Enum.FinishRecordingOperation.Cancel)` and wrap every write in a coroutine-safe recording helper.
- **Clean everything on `plugin.Unloading` and keep visual helpers in `CoreGui`.** Toolbars and widgets auto-clean; connections and DataModel instances do not. Never leak `ThemeChanged` connections inside rebuilt rows.
- **Normalize `Selection:Get()` before mutating.** Deduplicate ancestor-descendant pairs, skip `Locked` parts by default, warn on `PackageLink` ancestors, and never use `Selection` for automated/agent jobs.
- **Treat `PluginSecurity` as high-privilege, not a sandbox.** Reading `.Source` is ungated; never store secrets in `plugin:SetSetting` (plain JSON on disk), bind local bridges to `127.0.0.1` with a per-session token, and never ship Creator Store-forbidden patterns (`require(id)`, `loadstring`, `getfenv`, `LoadAsset`).

## Workflow

1. **Scaffold plugin lifecycle and entry points.** Use `multi_edit` (or Rojo `*.plugin.luau`) to add the `RunService:IsEdit()` guard, `Janitor` bound to `plugin.Unloading`, `Recorder.recoverStale()`, versioned `plugin:GetSetting` wrapper, and prefixed `CreateToolbar` / `CreatePluginAction` IDs.
2. **Build themed DockWidget UI.** Call `CreateDockWidgetPluginGuiAsync` with `initialEnabledShouldOverrideRestore = false`, bind `settings().Studio.ThemeChanged` once per widget via `ThemeRole` attributes, throttle refreshes via a `Heartbeat` dirty flag, and virtualize lists over 500 rows.
3. **Wrap mutations in crash-safe recordings.** Compute raycasts/scans first, then apply writes synchronously inside `TryBeginRecording` -> `FinishRecording(Commit | Cancel)` using `coroutine.create` so yields or errors auto-cancel.
4. **Normalize selections and bulk edits.** Deduplicate ancestor roots, move models via `PivotTo`, store reversible `Pre_*` attributes for Team Create safety, and bind `Cancel` to Escape / `Deactivation` / `BindToClose` / `Unloading` for drags.
5. **Audit and test before publishing.** Test locally via `PluginDebugService` (`Ctrl Shift L`) or inspect/audit plugin scripts via `execute_luau` and `script_read`. Archive each released `.rbxm` and publish updates over the same asset ID.

## References

- Plugin lifecycle, IsEdit guard, Janitor cleanup, entry points, and versioned settings: notes title="Studio Plugins reference" section="Plugin Lifecycle Entry Points and Settings"
- CreateDockWidgetPluginGuiAsync, Studio ThemeChanged, virtualization, input, and menus: notes title="Studio Plugins reference" section="DockWidgets Theming and Virtualized UI"
- TryBeginRecording/FinishRecording, coroutine-safe Recorder, drag patterns, and undo limits: notes title="Studio Plugins reference" section="Crash-Safe Undo with ChangeHistoryService"
- Selection normalization, Studio grid/snap settings, PluginMouse, Handles, and bulk ops: notes title="Studio Plugins reference" section="Selection Normalization Handles and Bulk Ops"
- PluginSecurity capabilities, audit scanner, local bridges, and Creator Store selling/updates: notes title="Studio Plugins reference" section="Plugin Security Auditing and Creator Store Publishing"
