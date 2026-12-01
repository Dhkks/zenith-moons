---
name: roblox-testing-and-qa
description: Test and verify Roblox games rigorously with the 6-level proof ladder, Studio MCP Luau static audits, TestEZ and Jest-Lua unit tests, dependency-injected fakes, save-migration fixture and golden tests, controllable clocks, VirtualInput and StudioTestService UI automation, StreamingEnabled stream-out QA, dupe-hunting harnesses, server soak tests, multi-client device playtesting protocols, genre QA passes, and tiered release checklists. Use when writing unit/integration tests, auditing Luau code, testing saves/streaming/dupes/UI, or running pre-release QA.
---

# Roblox Testing and QA

Prove Roblox features work under real multiplayer, latency, streaming, save-migration, and abuse conditions using honest proof levels, fast pure-Luau tests, and repeatable Studio/live QA protocols.

## When to use

- Running static Luau audits and compile checks after script edits via Studio MCP.
- Writing TestEZ or Jest-Lua unit tests with injected clocks, RNG, and `FakeStore`s.
- Testing DataStore schema migrations against historical fixtures and golden files, or testing daily/event resets with a controllable `Clock`.
- Automating UI/multi-client flows with `StudioTestService` + `VirtualInput`, or forcing `StreamingEnabled` stream-out to catch nil crashes.
- Running economy dupe-hunting harnesses, multi-hour server soak tests, structured multi-client/device playtests, genre QA passes, or release checklists.

## Rules

- **Report honest proof levels.** Tag verification accurately (`Static` / `Unit` / `Edit dry run` / `Solo play` / `Multi-client` / `Live`). Never call an Edit-mode dry run "play-tested"—Edit mode does not step rate-based `ParticleEmitter`s, physics, replication, or `ViewportFrame` animations.
- **Audit in priority order.** Fix P0 errors first (DataStore `pcall`/`UpdateAsync`/`BindToClose`, `ProcessReceipt` idempotency/save-before-grant, client-trusted currency, non-yielding `while true`), then P1/P2 server warnings (remote validation, `InvokeClient`, loop connections, paid-random policy, deprecated `wait`/`spawn`/`delay`), then P3 info (`Instance.new` parent-first, unguarded `FindFirstChild` chains).
- **Test pure cores with fakes, not `task.wait`.** Inject `now`, seeded `Random`, and a `FakeStore` (with latency/failure knobs) so economy, RNG, validators, and migrations run deterministically in milliseconds. Use TestEZ (not Jest-Lua) on Open Cloud where `FFlagEnableLoadModule` cannot be set.
- **Never test migrations, time-travel, dupes, or load on production stores.** Route QA harnesses to test places or isolated scopes, anonymize production save fixtures before committing to Git, and gate `/time` and `CheatService` commands strictly to test place IDs.
- **Test failure paths, not just happy paths.** Dupe bugs live in slow/failing stores, disconnects, and server hops; streaming bugs live under `StreamOutBehavior = Opportunistic` with reduced target radius; release gates require written rollback targets and a `+1h` post-publish check.

## Workflow

1. **Run static MCP audit and compile check.** Use `execute_luau` to run `compileCheck` (`loadstring` syntax pass) and static safety checks across `ServerScriptService` and `ReplicatedStorage`, then `script_grep` and `script_read` to inspect flagged modules and fix with `multi_edit`.
2. **Run unit, migration, and clock specs.** Execute TestEZ/Jest-Lua suites (via Lune, `run-in-roblox`, or `execute_luau` / Open Cloud on a test place) verifying pure economy/RNG (4-sigma tolerances), fixture-to-golden migrations (idempotence + paid-value preservation + rollback compatibility), and all 9 clock boundaries.
3. **Run UI, streaming, and abuse harnesses.** Use `start_stop_play` with `StudioTestService` + `VirtualInput` (or `user_mouse_input`/`user_keyboard_input` + `screen_capture` + `get_console_output`), `StreamChaos` / `Opportunistic` streaming QA, and the `ConservationAudit` dupe-hunting script under `FakeStore` delay/failure knobs.
4. **Execute multi-client, device, and soak passes.** Verify the 9-row multiplayer matrix, 6-slot device matrix (`844x390` & `667x375` touch checks, `150–250 ms` lag), genre-specific breaker pass, and multi-hour `SoakSampler` run using non-deprecated `Stats` fields.
5. **Sign off release checklist and first hour.** Record rollback version, feature flag defaults, any `Not play-tested` items, publish, smoke test PC + phone, and review Error Report + Performance Dashboard at `+1h`.

## References

- Six-level proof ladder, Studio MCP Luau audit, compileCheck, and Edit dry runs: notes title="Roblox Testing and QA reference" section="Proof Ladder and Studio MCP Luau Audits"
- Dependency injection, FakeStore, TestEZ vs Jest-Lua, 4-sigma odds, and CI runners: notes title="Roblox Testing and QA reference" section="Unit Testing with TestEZ and Jest-Lua"
- Fixture/golden save migration tests, rollback fixtures, and controllable Clock: notes title="Roblox Testing and QA reference" section="Save Migration Fixtures and Controllable Clocks"
- StudioTestService + VirtualInput UI automation and StreamingEnabled QA: notes title="Roblox Testing and QA reference" section="UI Automation and StreamingEnabled QA"
- ConservationAudit dupe-hunting attacks, SyntheticLoad, and SoakSampler curves: notes title="Roblox Testing and QA reference" section="Dupe Hunting and Server Soak Testing"
- Multiplayer matrix, Snapshot+Delta, CheatService, TesterMark, and playtest runbook: notes title="Roblox Testing and QA reference" section="Multi-Client and Device Playtesting Protocols"
- Seven genre breaker checklists and tiered A-H release gates: notes title="Roblox Testing and QA reference" section="Genre QA Passes and Release Checklists"
