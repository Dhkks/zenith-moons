---
name: roblox-debugging
description: Diagnose and fix Roblox bugs systematically with reproduce/isolate/bisect workflows, Luau error and stack-trace reading, Studio breakpoints and structured logging, client-server desync inspectors, race-condition/yield-order analysis, DataStore/session-lock triage, live-server state dumps, physics/ownership diagnostics, UI layout/input debugging, crash/error telemetry, gated debug panels, and in-game bug reports. Use when debugging errors, desyncs, races, freezes, live-only bugs, physics flings, or broken UI.
---

# Roblox Debugging and Diagnostics

Fix Roblox bugs at their root cause instead of guessing with `task.wait()` or silent `pcall`s: reproduce reliably, isolate server vs client and the first wrong value, bisect systematically, and leave a permanent guard.

## When to use

- Triaging Luau errors, `Infinite yield possible`, `Script timeout`, stack overflows, or client/Studio freezes.
- Diagnosing client-server desyncs, stale UI values, race conditions, yield-order bugs, or duplicate bindings.
- Investigating DataStore throttling (`301–306`), 4-second cache illusions, stuck session leases, or `104`/`105` shape errors.
- Debugging live-only failures, physics jitter/flings/ownership flips, or UI clipping/input-sinking/gamepad focus traps.
- Setting up structured loggers, Creator Dashboard Error Report telemetry, gated QA debug panels, or in-game bug report buttons.

## Rules

- **Three universal rules:** (1) Reproduce before changing code. (2) Explain the cause in one sentence before patching (`task.wait` or silent `pcall` is a guess, not a fix). (3) Leave a guard (assertion, validation, unit spec, telemetry counter, or Studio tripwire).
- **Read the first error and the caller.** In Output, scroll to the first error—later `Infinite yield possible` or `Requested module experienced an error while loading` messages are cascades. In stack traces (innermost on top), the bug is usually 1–2 frames lower.
- **Preserve stack traces and structured context.** Never parse `debug.traceback` text; use `debug.info(level, "sln")` for structured metadata, `xpcall(fn, withTrace)` at system boundaries, and `error(msg, 2)` to blame callers.
- **Keep variable data out of Error Report strings.** Creator Dashboard caps Error Report at **500 unique errors** and **500 unique warnings** (reset every 6 h). Normalize numbers/hex/IDs so one bug never exhausts the quota.
- **Gate every diagnostic tool server-side.** Check `UserId` or `GroupService:GetRolesInGroupAsync` (never deprecated `GetRankInGroup`) on every debug/dump/log remote, rate-limit calls, never `print`/`warn` inside `LogService.MessageOut`, and never edit live player DataStore keys directly (copy to `Debug_<key>` first).

## Workflow

1. **Locate and reproduce.** Use `get_console_output`, `script_grep`, and `script_read` to capture the first error and write a minimal repro spec (start state, steps, expected vs actual, failure rate). Use `start_stop_play` with Stress levers (lag, multi-client, seeded RNG) for intermittent bugs.
2. **Isolate side and first bad value.** Separate server vs client (`RunService:IsServer()`), inspect both DataModels via `execute_luau` and `inspect_instance`, or attach Studio tripwires / `Seq.mark` yield logs / `DebugInspect` diffs.
3. **Bisect if cause is unclear.** On a copy, bisect by system (`Script.Enabled = false`), by version, or in time (30 s metric logs). For UI bugs, use Play + Device Emulator + `screen_capture` and `GetGuiObjectsAtPosition` / `_DebugStroke`.
4. **Apply root fix and permanent guard.** Patch with `multi_edit` (avoiding `task.wait` band-aids), add boundary validation or invariant assertions, and remove temporary debug strokes/hooks.
5. **Prove under stress.** Re-run the repro via `start_stop_play` for `>= 2x` the original failure count and verify zero Output errors via `get_console_output`.

## References

- Reproduce/isolate/bisect method, stress levers, and Heisenbugs: notes title="Roblox Debugging reference" section="Debugging Method Reproduce Isolate and Bisect"
- Error catalog, stack traces, Studio breakpoints, and structured logging: notes title="Roblox Debugging reference" section="Luau Errors Stack Traces and Studio Debugger"
- Desync classes, sticky client writes, and Desync Inspector: notes title="Roblox Debugging reference" section="Debugging Client-Server Desync"
- Single-VM yield races, scheduler traps, and connect-then-iterate: notes title="Roblox Debugging reference" section="Debugging Race Conditions and Yield Order"
- DataStore throttling, 4s cache, stuck leases, and shape validators: notes title="Roblox Debugging reference" section="Debugging DataStore Problems"
- Live-only diff matrix, ServerTag, log ring buffers, and state dumps: notes title="Roblox Debugging reference" section="Debugging Live Servers"
- Assembly dumps, ownership watcher, jitter, flings, and Touched traps: notes title="Roblox Debugging reference" section="Debugging Physics and Network Ownership"
- Pointer hit inspection, draw order, clipping, AutomaticSize, and input sinking: notes title="Roblox Debugging reference" section="Debugging UI Layout and Input"
- Error Report 500-slot cap, Performance Dashboard, and custom pipelines: notes title="Roblox Debugging reference" section="Crash and Error Telemetry"
- Gated QA commands, live stats overlay, and in-game bug report button: notes title="Roblox Debugging reference" section="Gated Debug Panels and In-Game Bug Reports"
- Debugging Audit Protocol and Bug Report Format: notes title="Roblox Debugging reference" section="Debugging Audit Protocol and Bug Report Format"
