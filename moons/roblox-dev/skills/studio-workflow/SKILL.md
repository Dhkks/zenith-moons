---
name: studio-workflow
description: Master Roblox Studio daily workflows: Explorer queries, Command Bar scripting, Studio settings and shortcuts, Rojo/Wally/Selene/StyLua/Git CI and Open Cloud publishing, Toolbox backdoor auditing, Packages, Version History backups, Team Create/Drafts, Places/Universes, and Testing/Network Simulator modes. Use for Studio navigation, Rojo setup, backdoor scanning, Team Create safety, multi-client tests, and place backups.
---

# Roblox Studio Workflow, Tooling, and Testing

Run reliable Roblox Studio workflows across Explorer inspection, Command Bar/Edit scripting, external Rojo/Git/CI pipelines, Toolbox security, Team Create, backups, and testing.

## When to use

- Filtering large places with Explorer queries, configuring Studio settings/shortcuts/custom tabs, or running safe Command Bar / `execute_luau` audits.
- Setting up or troubleshooting Rojo, Rokit, Wally, Selene, StyLua, `luau-lsp`, Git branching, GitHub Actions CI, and Open Cloud Place Publish / Luau Execution.
- Vetting Creator Store models for backdoors, managing `PackageLink` reuse, or restoring Version History / `.rbxm` backups without bloating the place.
- Collaborating in Team Create / Drafts, managing Dev vs Live universes and graceful server restarts, or testing with Multi-Client, Device/Network Simulator, and `StudioTestService`.

## Rules

- **Never overlap Rojo and Studio ownership.** Keep Rojo-managed folders code-only; in Rojo trees edit disk files (not Studio), and remember `$ignoreUnknownInstances` defaults `false` when `$path` is set.
- **Quarantine and scan every Creator Store insert.** Insert untrusted models into an empty scratch place, disable scripts, scan `LuaSourceContainer.Source` for obfuscation/`require(<num>)`/`getfenv`/`loadstring`/`LoadAsset`, and strip scripts before moving art.
- **Never store backups inside the place or rely on Team Create Undo.** Archive `.rbxm`/JSON on disk and use named Version History saves (`Ctrl Alt S`); disable Team Create before restoring an older cloud version.
- **Separate Dev and Live universes.** Never enable `Studio Access to API Services` on a live universe casually — Studio tests write directly to live DataStores.
- **Use modern Studio APIs and pauseable RunService events.** Prefer `Test`/`Test Here`, `PreSimulation`/`PostSimulation` (which pause under Studio Pause, unlike `Heartbeat`), `PromptSaveSelectionAsync`, and `AssetService:LoadAssetAsync`.
- **Keep Edit-mode scripts safe and non-stale.** Guard with `RunService:IsRunning()`, keep calls `< 1.5s`, use `clone-require` to bypass Edit `require` caching, and never depend on `Selection` in automated tools.

## Workflow

1. **Inspect and query the place.** Use `search_game_tree`, `inspect_instance`, or Explorer query syntax (`Map.** is:BasePart Anchored=false`) and `script_grep` to locate targets cleanly.
2. **Audit third-party assets and packages.** After `search_asset` / `insert_asset`, run the read-only backdoor and `PackageLink` version-drift audit scripts via `execute_luau`.
3. **Run local and CI code checks (Rojo repos).** Pin tools in `rokit.toml`, then run `wally install`, `stylua --check src`, `selene src`, `rojo sourcemap` + `luau-lsp analyze`, `< 195k` char source check, and `rojo build -o build.rbxl`.
4. **Snapshot before bulk edits or releases.** Create a named Version History save (`save_place` / `Ctrl Alt S`), `Terrain:CopyRegion` snapshot, or `Pre<Pass>_<Prop>` attributes (encoding `EnumItem`s as `"Enum:" .. name`).
5. **Climb the 7-step testing ladder.** Run `start_stop_play` / `execute_luau` (`Server`/`Client`) / `get_console_output` and `screen_capture` through Run -> Test -> Device Simulator -> Server & Clients (2+) -> Network Simulator (3G) -> Team Test -> Published private server (note Studio vs Live gaps like `TeleportService` and `RegisterKeyframeSequence`).
6. **Publish and roll out cleanly.** Publish via Studio (mandatory after changing `EditableImage`, `EditableMesh`, `PartOperation`, `SurfaceAppearance`, or `BaseWrap`) or Open Cloud, then schedule delayed server restarts (`ServerRestartScheduled`).

## References

- Explorer query syntax, Command Bar / clone-require, settings, shortcuts, and custom tabs: notes title="Studio Workflow reference" section="Explorer Queries Command Bar and Studio Setup"
- Rojo vs Script Sync, Rokit/Wally/Selene/StyLua/luau-lsp, Git CI, and Open Cloud APIs: notes title="Studio Workflow reference" section="Rojo Wally Selene StyLua and Git CI"
- Creator Store backdoor audit, PackageLink reuse, and 7-layer Version History backups: notes title="Studio Workflow reference" section="Toolbox Safety Packages and Version Backups"
- Team Create, Drafts, Places/Universes, graceful restarts, and Testing/Network Simulator: notes title="Studio Workflow reference" section="Team Create Places and Testing Modes"
- Rojo Wally Team Create SetSetting and Roblox Assistant: notes title="Studio Workflow reference" section="Rojo Wally Team Create SetSetting and Roblox Assistant"
