---
name: roblox-luau-core
description: Script and modify living Roblox Studio experiences safely in Luau with services, Instances, events, RunService, CollectionService tags, Attributes, client/server containers, New Type Solver, and Studio verification workflows. Use when writing Luau scripts, placing Scripts/LocalScripts/ModuleScripts, editing a place or Rojo project, fixing wait()/spawn() deprecations, or verifying changes in Studio.
---

# Roblox Luau Core and Studio Workflow

Write clean, modern Luau scripts and modify existing Roblox Studio places safely without duplicating systems, leaking connections, or overwriting synced files.

## When to use

- Creating or editing `Script`, `LocalScript`, and `ModuleScript` logic in Studio or Rojo projects.
- Deciding container placement (`ServerScriptService`, `ServerStorage`, `ReplicatedStorage`, `StarterPlayerScripts`, `StarterCharacterScripts`, `StarterGui`, `Workspace`).
- Wiring `RunService`, `CollectionService` tags, `Attributes`, `BindableEvent`, and `task` scheduling.
- Auditing an existing place before edits and collecting honest verification evidence.

## Rules

- **Respect source of truth.** Check whether Studio or external Rojo/package files own each subtree before editing so sync does not wipe changes.
- **Inspect before adding.** Search existing modules, remotes, tags, and scripts first; never create duplicate controllers that double-bind input or mutate state twice.
- **Author inspectable hierarchy.** Keep authored folders, remotes, UI shells, and attachments visible in Explorer; reserve runtime construction for genuinely dynamic repetition.
- **Use modern Luau APIs only.** Use `task.wait`, `task.spawn`, and `task.delay` instead of deprecated `wait`, `spawn`, and `delay`. Set `Instance.Parent` last after configuring properties.
- **Keep authority on the server.** Never trust client arguments, never put secrets in `ReplicatedStorage`, and use `:WaitForChild` with timeouts on clients for replicated objects.
- **Always clean up.** Disconnect long-lived `RBXScriptConnection`s on teardown, remove temporary debug parts/prints/harnesses, and never report static inspection as Studio-tested.

## Workflow

1. **Inventory the place.** Use `search_game_tree`, `inspect_instance`, `script_search`, and `script_grep` to map existing containers, `RunContext`, remotes, tags, and naming conventions.
2. **Read owners before editing.** Call `script_read` on existing feature owners and shared `ModuleScript`s so new code extends established patterns and cleanup helpers.
3. **Apply minimal edits.** Use `multi_edit` to update or create scripts in their proper execution container, and `execute_luau` (Edit DataModel) to author static folders, remotes, tags, and `Attributes`.
4. **Verify at the matching risk rung.** Run `start_stop_play` and inspect both server and client logs via `get_console_output` and `screen_capture` (or `video_capture` for motion).
5. **Clean up experiments.** Remove temporary harnesses, debug parts, and diagnostic prints via `execute_luau` / `multi_edit`, stop play mode, and verify the edit-mode tree is clean.

## References

- Execution containers, services, and client/server split: notes title="Roblox Luau Core reference" section="Execution Contexts and Services"
- Instance creation, events, Attributes, and CollectionService tags: notes title="Roblox Luau Core reference" section="Instances Events and Tags"
- Luau New Type Solver, task library, and common scripting pitfalls: notes title="Roblox Luau Core reference" section="Luau Type Solver and Pitfalls"
- Living-place discipline, Studio MCP mapping, and verification ladder: notes title="Roblox Luau Core reference" section="Studio Workflow and Verification Ladder"
- Luau Language Compiler Limits and Tables: notes title="Roblox Luau Core reference" section="Luau Language Compiler Limits and Tables"
- RunContext Module Caching and Dependency Injection: notes title="Roblox Luau Core reference" section="RunContext Module Caching and Dependency Injection"
- Strict Mode Generics Validators and Type Functions: notes title="Roblox Luau Core reference" section="Strict Mode Generics Validators and Type Functions"
- Attributes CollectionService and Metatable OOP: notes title="Roblox Luau Core reference" section="Attributes CollectionService and Metatable OOP"
- Deferred Signals Signal Library and Custom Schedulers: notes title="Roblox Luau Core reference" section="Deferred Signals Signal Library and Custom Schedulers"
- Error Handling Retries Promises and Telemetry: notes title="Roblox Luau Core reference" section="Error Handling Retries Promises and Telemetry"
- Strings Patterns UTF-8 and TextService Filtering: notes title="Roblox Luau Core reference" section="Strings Patterns UTF-8 and TextService Filtering"
- Buffers Binary Codecs and Cross-Boundary Serialization: notes title="Roblox Luau Core reference" section="Buffers Binary Codecs and Cross-Boundary Serialization"
- Luau Benchmarks Native Codegen and GC Memory Model: notes title="Roblox Luau Core reference" section="Luau Benchmarks Native Codegen and GC Memory Model"
- Parallel Luau Actors and SharedTable: notes title="Roblox Luau Core reference" section="Parallel Luau Actors and SharedTable"
- Luau Tables Strings and Time Recipes: notes title="Roblox Luau Core reference" section="Luau Tables Strings and Time Recipes"
- Destroying Deferred Semantics BulkMoveTo and FindFirstChild: notes title="Roblox Luau Core reference" section="Destroying Deferred Semantics BulkMoveTo and FindFirstChild"
- RunService Phases Metatables and Parallel Luau: notes title="Roblox Luau Core reference" section="RunService Phases Metatables and Parallel Luau"
- RunService Script Strict Types Vector3 WaitForChild and Text Filtering: notes title="Roblox Luau Core reference" section="RunService Script Strict Types Vector3 WaitForChild and Text Filtering"
- Dependency Injection Event Bus and Determinism: notes title="Roblox Luau Core reference" section="Dependency Injection Event Bus and Determinism"
- Nil-Safe Cleanup Tables and Holed Array Iteration: notes title="Roblox Luau Core reference" section="Nil-Safe Cleanup Tables and Holed Array Iteration"
