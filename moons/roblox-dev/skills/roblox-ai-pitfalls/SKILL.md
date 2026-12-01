---
name: roblox-ai-pitfalls
description: Detect and fix common 2026 Roblox AI coding, networking, DataStore, monetization, physics, animation, UI, input, and 3D asset import mistakes. Use when auditing AI-generated Luau, replacing deprecated or renamed 2026 APIs, hardening RemoteEvents and ProcessReceipt, fixing Motor6D/Animator bugs, enforcing mobile UI safe areas and Input Action System, or troubleshooting FBX/GLB imports.
---

# Roblox AI Pitfalls Audit and Repair

Catch and eliminate the recurring mistakes AI models make in 2026 Roblox Luau, networking, persistence, physics, UI, and asset imports.

## When to use

- Reviewing or fixing AI-generated Luau scripts before playtesting or shipping.
- Auditing a place for legacy or pre-2026 renamed APIs (`wait`, `BodyVelocity`, `FindPartOnRay`, non-`Async` methods, `Enum.Font`, legacy Chat).
- Hardening client-server trust boundaries, `StreamingEnabled` code, `DataStore` saves, `ProcessReceipt` monetization, or `Motor6D` / `Animator` setups.
- Fixing broken responsive UI, touch/gamepad input, or 100x-scaled / grey / missing-modifier 3D asset imports.

## Rules

- **Search the real place before writing.** Leading models fail most on contextual discovery (OpenGameEval Dec 2025). Always inspect existing scripts, remotes, and folder names first.
- **Never trust client numbers or client-owned physics.** Clients send intent only; the server recomputes prices, damage, ranges, cooldowns, and ownership, and rejects `NaN`, `math.huge`, and foreign instances.
- **Enforce 2026 API names.** Replace `wait`/`spawn`/`delay`, `Body*` movers, `FindPartOnRay`, `Humanoid:LoadAnimation`, `Enum.Font`, `tick()`, `InvokeClient`, legacy `Chat`, and pre-Jan 2026 non-`Async` methods.
- **Protect data and purchases.** Use `UpdateAsync` or session-locked profiles (never `GetAsync` -> `SetAsync`), block saves when initial load failed, and grant DevProducts once per `PurchaseId` inside a single `ProcessReceipt` after saving.
- **Never write `Motor6D.C0` per frame or create `Animator` on the client.** Drive procedural aim on `Motor6D.Transform` in `RunService.PreSimulation`, and use the server-created `Animator`.
- **Never rescale animated rigs in Studio or use bare `TextScaled`.** Fix FBX/GLB scale and modifiers in Blender; enforce `>= 12px` text, `>= 44px` taps, `>= 8px` gaps, `DeviceSafeInsets`, and `UserInputService.PreferredInput`.

## Workflow

1. **Discover existing architecture.** Run `search_game_tree`, `script_search`, and `script_read` to map existing services, remotes, and naming conventions before editing.
2. **Run the 14-pattern stale-API and security lint pass.** Use `script_grep` to scan all scripts for legacy scheduler/movers/raycasts, pre-2026 non-`Async` calls, `InvokeClient`, `GetAsync`/`SetAsync` races, `PromptProductPurchaseFinished` grants, `Enum.Font.`, `tick()`, `RegisterKeyframeSequence`, and client-trusted remote arguments.
3. **Audit networking, DataStores, and physics.** Inspect `OnServerEvent` handlers, `DataStore` wrappers, `ProcessReceipt`, `Motor6D` loops, and `Animator` setups with `script_read`. Patch root causes cleanly via `multi_edit`.
4. **Verify UI, input, and imported meshes in Studio.** Run `execute_luau` checks for `ScreenInsets`, `UITextSizeConstraint`, `PreferredInput` / Input Action System bindings, `CollisionFidelity`, `CanTouch`/`CanQuery` on decor, and Toolbox backdoor scripts after any `insert_asset`.
5. **Confirm visually and in multi-client Play.** Capture desktop and phone viewports via `screen_capture` (restoring camera/previews), and verify under 2+ clients, simulated latency, and `StreamingEnabled` via `start_stop_play` when authorized.

## References

- Stale 2026 API replacements, Luau modern idioms, and 14-pattern lint regexes: notes title="Roblox AI Pitfalls reference" section="Stale APIs and Luau Lint Pass"
- Remote validation, rate limits, StreamingEnabled, Next Gen Replication, and ownership: notes title="Roblox AI Pitfalls reference" section="Networking Security and Replication Pitfalls"
- DataStore 2026 limits, UpdateAsync, BindToClose, ProcessReceipt, and monetization changes: notes title="Roblox AI Pitfalls reference" section="DataStore and Monetization Pitfalls"
- Motor6D math, AnimationPriority trap, Server Authority Animator cap, and physics gotchas: notes title="Roblox AI Pitfalls reference" section="Physics Motor6D and Animation Pitfalls"
- Responsive UI math, Input Action System, UI Styling, and Blender FBX/GLB import fixes: notes title="Roblox AI Pitfalls reference" section="UI Layout Input and Asset Import Pitfalls"
