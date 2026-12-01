---
title: Roblox Testing and QA reference
---

<!-- tldr:start -->
End-to-end Roblox testing and QA guide covering the 6-level proof ladder, Studio MCP Luau static audits, TestEZ/Jest-Lua unit testing with fakes, save-migration fixture/golden suites, controllable clocks, StudioTestService/VirtualInput UI automation, StreamingEnabled stream-out QA, dupe-hunting and soak harnesses, multi-client device playtesting, and genre/release checklists.
<!-- tldr:end -->

## Proof Ladder and Studio MCP Luau Audits

### Six Levels of Proof

Always label verification honestly ("Edit dry run passed; not play-tested"); runtime code is not "done" until play-tested.

1. **Static** (compile, `--!strict`, Selene, StyLua, project scans): proves syntax/obvious traps absent, not runtime correctness.
2. **Unit tests** (pure Luau): proves formulas, odds, migrations, validators; misses engine integration.
3. **Edit-mode dry run** (real code on scratch clones in Edit): proves builders execute, layouts compute, counts/budgets pass; does **NOT** test timing, replication, physics, input, `ParticleEmitter` rate emission (`:Emit()` works), or `ViewportFrame` animation stepping (`Animator:StepAnimations(dt)` requires `dt > 0`; `CreateHumanoidModelFromDescriptionAsync` rigs in Edit lack expected joints; Command Bar `require` uses a separate VM cache).
4. **Solo play test:** 1-player runtime; misses multiplayer, latency, late joiners.
5. **Multi-client play test:** replication, join order, UI isolation; misses real devices/networks.
6. **Live test** (private server, real devices): real environment; misses rare scale races.

### Studio MCP Automated Luau Audit

After editing scripts, run a Studio MCP audit using `execute_luau`, `script_grep`, `script_read`, `multi_edit`, and `start_stop_play`:

- **Priority fix order:**
  1. **P0 Errors:** Data (`DataStore` without `pcall`, `SetAsync` on player saves, missing `BindToClose`), Purchases (`ProcessReceipt` missing/wrong return enum, missing `PurchaseId` idempotency, granting before saving), Trust boundary (client sets currency), Freezes (`while true` without yield—ensure `task.wait` inside a nested `task.spawn` does not falsely excuse the outer loop).
  2. **P1–P2 Server Warnings:** Unvalidated remote args, `RemoteFunction:InvokeClient`, `:Connect()` inside loops, Paid Random Items missing `PolicyService` check, deprecated `wait`/`spawn`/`delay`.
  3. **P3 Info:** `Instance.new(cls, parent)` setting parent before properties; unguarded `FindFirstChild(...).Prop` chains (especially dangerous in streaming clients).
- **MCP workflow:** Strip comments/strings before scanning via `execute_luau`, inspect hits with `script_read` (static scans do not follow `require`), patch via `multi_edit` in P0 -> P3 order, and verify runtime behavior with `start_stop_play` + `screen_capture`/`video_capture`. Never silence a finding without proof, never wrap DataStore in `pcall` while ignoring `ok`, and replace polling loops with events rather than blindly swapping `wait` to `task.wait`.

### Project-Wide Scans and `compileCheck`

Scan via `execute_luau` for: compile errors, use-before-definition locals (silently read global `nil`), remotes referenced but never created, missing `WaitForChild`/`require` targets, stray Studio-only APIs (`RegisterKeyframeSequence`), and `Script.Source` approaching the `200,000`-char hard cap.

```lua
--!strict
local function compileCheck(root: Instance): number
	local failures = 0
	for _, inst in root:GetDescendants() do
		if inst:IsA("LuaSourceContainer") then
			local fn, err = loadstring((inst :: any).Source :: string, "=" .. inst:GetFullName())
			if not fn then
				failures += 1
				warn("[compile] " .. tostring(err))
			end
		end
	end
	print(string.format("[compile] %d failure(s)", failures))
	return failures
end
```

## Unit Testing with TestEZ and Jest-Lua

### High-ROI Targets and Dependency Injection

Unit-test pure cores first: economy math, RNG drop tables, schema migrations, remote argument validators, config invariants, and purchase logic. Skip unit tests for visual feel, VFX, animation timing, and non-deterministic physics (Open Cloud runs no physics).

- **Inject clock & RNG:** Pass `now: number` (`os.clock()` live; `0, 1.9, 2.0` in tests) and `rng: () -> number` (or seeded `Random.new(seed)`) so unit specs never call `task.wait`.
- **Prefer `FakeStore` over brittle mocks:** Inject a tiny `{ get, update }` store interface backed by an in-memory table with `failNext` and `calls` counters; use `jest.fn()` spies only when invocation itself is the contract (e.g. analytics fired once, retry waited 3x).
- **Pure remote validators:** Extract `validateBuy(itemId: unknown, qty: unknown, catalog)` and test against `nil`, tables, negatives, `0/0` (`NaN`), `math.huge`, `1.5`, and `10,000`-char strings.

```lua
--!strict
local FakeStore = {}
FakeStore.__index = FakeStore
function FakeStore.new()
	return setmetatable({ data = {} :: { [string]: any }, failNext = 0, calls = 0 }, FakeStore)
end
function FakeStore:update(key: string, fn: (any) -> any): any
	self.calls += 1
	if self.failNext > 0 then self.failNext -= 1; error("FakeStore: simulated failure") end
	local new = fn(self.data[key])
	if new ~= nil then self.data[key] = new end
	return new
end
return FakeStore
```

### TestEZ vs Jest-Lua and High-Payoff Patterns

- **TestEZ:** Drop-in, zero fast flags, works cleanly on Open Cloud. `*.spec` returns `function()`. Matchers: `.to.equal`, `.to.be.near(v, tol)`, `.to.throw()`, `.to.be.a("table")`, `.to.be.ok()`, `.never`. Lifecycle: `beforeEach`/`afterEach`/`beforeAll`/`afterAll`; focus/skip: `itFOCUS`/`itSKIP`. Run via `TestEZ.TestBootstrap:run({ roots })` -> `results.failureCount`.
- **Jest-Lua:** Wally dev-deps `jsdotlua/jest@3.10.0` + `jsdotlua/jest-globals@3.10.0`. No globals—require `describe`, `it`, `expect`, `jest` from `JestGlobals`. Needs `jest.config` (`{ testMatch = { "**/*.spec" } }`) and `FFlagEnableLoadModule = true` in `ClientAppSettings.json` for `debug.loadmodule`. **Open Cloud caveat:** cannot set fast flags on Open Cloud—use TestEZ there.
- **Table-driven specs:** Loop `{ name, level, rebirths, expect }` rows inside `describe`; add a row for every live bug.
- **Statistical odds (4-sigma rule):** Standard deviation `sqrt(p * (1 - p) / N)`. Allow ~4 sigma (~1 in `16,000` false fail) + seeded `Random`: `p = 0.33, N = 20k -> tol 0.013`; `p = 0.01, N = 100k -> tol 0.0013`; `p = 0.001, N = 1M -> tol 0.00013`. For ultra-rare items, assert weight-table ratios directly.
- **Config invariants:** Loop all catalog items checking types, non-negative prices, and unique names; collect offending IDs into `bad = {}` and assert `#bad == 0` so failures name the exact broken item.

### CI Runners and Anti-Flake Hygiene

Run pure Luau specs on every push in **Lune**; run engine specs nightly/pre-release via **`run-in-roblox`** or **Open Cloud Luau Execution** (run the whole suite in 1 task due to the `5/min` create limit, against a dedicated test place, returning compact summary `<= 4 MB`). Eliminate flakes by replacing `task.wait` with injected clocks, seeding RNG, sorting dict keys, resetting module state between specs, using fakes instead of live DataStore/HTTP, and co-locating `Foo.luau` + `Foo.spec.luau`.

## Save Migration Fixtures and Controllable Clocks

### Fixture Saves, Golden Files, and Rollback Tests

- **3 fixture sources:** (1) Release snapshots captured at every schema bump; (2) Anonymized production samples (new, veteran, whale, banned—strip usernames/chat before committing to Git); (3) Pathological hand-written shapes (missing parent tables, `nil`, `NaN`, negatives, huge arrays, unknown item IDs).
- **Layout:** `tests/migrations/fixtures/v03_*.json` (>= 1 per shipped version), `tests/migrations/golden/v03_*.json` (expected output at `CURRENT`), and `run_migrations.spec.luau`.
- **Mandatory assertions per fixture (pure, fast in Lune):**
  1. Deep-copy input before migrating (shallow `table.clone` hides in-place nested mutation bugs).
  2. Output `Schema == Migrations.CURRENT`.
  3. **Idempotence:** `diff(out, Migrations.migrate(deepCopy(out))) == nil`.
  4. **Golden match:** deterministic recursive `diff` against golden JSON (inject clock or strip audit timestamps so goldens don't churn).
  5. **Paid-value preservation:** `(tonumber(out.Gems) or 0) + #(out.PaidItems or {}) >= paidTotal(input)`—never shrink paid currency/items.
- **Golden & rollback discipline:** Regenerate goldens only via an explicit `UPDATE_GOLDEN=1` flag, review diffs carefully, never delete a failing fixture. Add **rollback fixtures**: feed saves written by the *new* schema into the *previous* release's loader to prove forward-compatibility (no crash, unknown fields preserved).

### Controllable `Clock` Service and Nine Boundary Tests

Use server `os.time()` / `DateTime.now().UnixTimestamp` (UTC) for calendar resets, `workspace:GetServerTimeNow()` for client countdowns, and `os.clock()` for short local durations—never trust client wall clocks.

```lua
--!strict
-- ReplicatedStorage/Shared/Clock.luau
local RunService = game:GetService("RunService")
local Clock = {}
local offset, frozenAt: number? = 0, nil
local function real(): number
	return if RunService:IsServer() then os.time() else workspace:GetServerTimeNow()
end
function Clock.now(): number return if frozenAt then frozenAt else real() + offset end
function Clock.day(t: number?): number return (t or Clock.now()) // 86400 end
function Clock.advance(s: number) if frozenAt then frozenAt += s else offset += s end end
function Clock.freeze(at: number?) frozenAt = at or Clock.now() end
function Clock.unfreeze() frozenAt = nil end
return Clock
```

Replicate `offset` via an attribute on `ReplicatedStorage` for client countdown UI, and `script_grep` periodically for stray `os.time(`/`DateTime.now(` calls bypassing `Clock`.

- **9 mandatory unit boundary tests (pure functions taking `now`):** (1) exact reset `day * 86400` -> new day; (2) `day * 86400 - 1` -> old day; (3) double claim same day `+3600` -> rejected; (4) missed day `+2 * 86400` -> streak reset/grace; (5) long absence `+400 * 86400` -> no overflow, offline cap enforced; (6) backwards clock `lastClaim > now` -> clamp `math.max(0, now - last)`; (7) event window before/inside/exact-end/after; (8) first-ever claim `lastClaim == nil`; (9) UTC reset without local DST drift.
- **QA `/time` safety:** Gate `/time +1d`, `/time +6h`, `/time freeze`, `/time reset` strictly to known test place IDs (time-shifted saves write future timestamps that break real-time claims); never persist offset across server restarts.

## UI Automation and StreamingEnabled QA

### `StudioTestService` and `VirtualInput` Automation

- **`StudioTestService` API:**
  - `ExecutePlayModeAsync(args)` / `ExecuteRunModeAsync(args)`: Plugin-only, yields, returns `EndTest(value)` result; errors if a session is active.
  - `ExecuteMultiplayerTestAsync(numPlayers, args)`: Plugin-only, 1 server + `1–8` clients.
  - `GetTestArgs()`: Server scripts (**known issue: may fail on clients**—server must forward suite name via a `ReplicatedStorage` attribute).
  - `EndTest(value)` and `AddPlayers(n)` (`+1–8` mid-test clients for staggered/late-join tests): Server-only.
  - `CanLeaveTest()` / `LeaveTest()` (tests disconnect/reconnect): Client-only. `EditModeActive`: Plugin boolean.
- **`VirtualInput`:** Obtain via `UserInputService:CreateVirtualInput()` (may return `nil`; **never** use internal `VirtualInputManager`). Methods: `SendKey`, `SendMouseButton`, `SendMousePosition`, `SendMouseDelta`, `SendPointerAction`, `SendTextInput`. Client-only; throws if interacting with `CoreGui` or core-bound keys like `Escape`.

```lua
--!strict
-- Client helper (Studio only; guard with RunService:IsStudio())
local GuiService = game:GetService("GuiService")
local function click(vi: VirtualInput, button: GuiObject)
	local inset = GuiService:GetGuiInset() -- verify vs ScreenGui.IgnoreGuiInset
	local center = button.AbsolutePosition + button.AbsoluteSize / 2 + inset
	vi:SendMousePosition(center)
	vi:SendMouseButton(center, Enum.UserInputType.MouseButton1, true)
	vi:SendMouseButton(center, Enum.UserInputType.MouseButton1, false)
end
```

- **Test hygiene:** Give interactive buttons stable names (`Buy_Sword`), expose UI/server completion via attributes so tests poll facts (`waitFor(pred, timeout)`) instead of arbitrary `task.wait(2)`, keep one short suite per flow, and report pass/fail back to the server to call `EndTest`. For exploratory Studio MCP checks, combine `start_stop_play`, `user_mouse_input`/`user_keyboard_input`, `screen_capture`, `execute_luau` (Client context), and `get_console_output`.

### `StreamingEnabled` QA (Forcing Stream-Out)

Streaming properties are **not scriptable**—maintain a QA place or Rojo branch with:
- `StreamOutBehavior = Opportunistic` (default `LowMemory` hides nil crashes on high-RAM dev PCs).
- `StreamingTargetRadius` reduced to `~1/4` of live (must stay `> StreamingMinRadius`, default `64`).
- `StreamingIntegrityMode` and `ModelStreamingBehavior` (`Improved`) matching live.

- **6 stream-out test routes** (inspect Streaming Stats via `Shift+Ctrl+F3` -> `Shift+1` 4x): (1) walk far away, wait, return to spawn; (2) interact, leave, return, interact again (catches "works once" doors/NPCs); (3) join at a far spawn; (4) server teleports (verify `Player:RequestStreamAroundAsync` first); (5) UI tracking out-of-range bosses/waypoints; (6) die and respawn at an unstreamed checkpoint.
- **Studio `StreamChaos` stressor:** A Studio-only `LocalScript` that every `4 s` picks a random `CollectionService:GetTagged("Streamable")` instance and calls `victim:Destroy()` client-side to surface stale-reference bugs immediately (always follow up with real streaming tests). Pair with client `script_grep` sweeps for unguarded `workspace.`/`FindFirstChild(` chains and one-shot `GetTagged(` missing `GetInstanceAddedSignal`/`RemovedSignal`.

## Dupe Hunting and Server Soak Testing

### Economy Dupe-Hunting Harness (Test Universe Only)

**Conservation invariants:** (1) No item GUID appears in two inventories simultaneously (in memory OR read back from saved DataStore); (2) total fungible currency changes only by logged faucets/sinks; (3) no item vanishes (loss == dupe bug class).

```lua
--!strict
-- ServerScriptService/QA/ConservationAudit (test builds only)
local Audit = {}
function Audit.snapshot(profiles: { [string]: any })
	local owners: { [string]: string }, dupes: { string }, currency = {}, {}, 0
	for ownerKey, data in profiles do
		currency += tonumber(data.Coins) or 0
		for guid in data.Items or {} do
			if owners[guid] then table.insert(dupes, ("%s in %s and %s"):format(guid, owners[guid], ownerKey))
			else owners[guid] = ownerKey end
		end
	end
	return { owners = owners, dupes = dupes, currency = currency }
end
function Audit.check(before, after, expectedDelta: number): { string }
	local problems = table.clone(after.dupes)
	if after.currency - before.currency ~= expectedDelta then
		table.insert(problems, ("currency delta %d, expected %d"):format(after.currency - before.currency, expectedDelta))
	end
	for guid in before.owners do
		if after.owners[guid] == nil then table.insert(problems, "item vanished: " .. guid) end
	end
	return problems
end
return Audit
```

- **5 scripted attack classes** (`>= 2` clients; snapshot -> attack -> wait saves -> read back saved store -> `Audit.check`):
  1. **Trades:** Fire accept `50x` in 1 frame; mutate offer between partner accept and confirm; offer same GUID in 2 concurrent trades; `LeaveTest()` right after confirm; sell/equip offered item while pending; trigger manual save mid-commit.
  2. **Gifts/Mail:** Gift offline player then rejoin different server and re-gift before claim; concurrent claim from 2 scripts; gift negative/`NaN`/`math.huge`/string currency.
  3. **World drops:** 2 players touch drop same frame; drop and disconnect immediately; drop then `BindToClose` before pickup.
  4. **Rejoins & hops (session lock):** Transfer item, leave within `1 s`, rejoin a different server immediately—prove old server never overwrote new state.
  5. **Purchases:** Invoke `ProcessReceipt` twice with same `PurchaseId`; inject save failure -> return `NotProcessedYet` -> verify retry grants once.
- **Failure & latency injection:** Re-run every attack with `FakeStore.failNextUpdate = true` and `FakeStore.delayUpdate = 3` (safe fast + dupes slow exposes a yield between check and write). Any non-empty `Audit.check` blocks release.

### Load and Multi-Hour Server Soak Testing

Never run third-party bot fleets against Roblox (ToU). Combine `ExecuteMultiplayerTestAsync` (`1–8`), Team Test / private server humans (`10–50`), and **synthetic server load** (remote handlers delegate to service methods accepting actor IDs; drive `40` negative synthetic IDs at `4` actions/s in a test place gated by `game:GetAttribute("QA_Load")`, stubbing DataStores).

- **Soak sampler (`30–60 s` interval on published private server for several hours WITH join/leave churn):** Log non-deprecated `Stats.HeartbeatTime`, `Stats.PhysicsStepTime`, `Stats:GetTotalMemoryUsageMb()`, `Stats:GetMemoryUsageMbForTag(Enum.DeveloperMemoryTag.Script)`, `InstanceCount`, `MovingPrimitivesCount`, `DataSendKbps`, plus custom table/connection/NPC counters.
- **7 curve diagnoses:** Rise then plateau = healthy warmup; flat-baseline sawtooth = healthy rounds; rising-baseline sawtooth = round leak; climb proportional to joins = `PlayerRemoving` leak; rising `InstanceCount` = undestroyed instances; rising `HeartbeatTime` with flat memory = growing iterated table or stacked connections; rising `DataSendKbps` at constant players = growing replicated state. Compare identical empty-server states at hour 1 vs hour 4 against pre-written pass thresholds.

## Multi-Client and Device Playtesting Protocols

### Nine-Row Multiplayer Test Matrix

Verify every shared/visible feature across all 9 cases:
1. **A joins, then B:** B receives A's current state (join snapshot).
2. **B joins mid-action:** No stuck VFX or half-open state.
3. **A leaves mid-interaction** (trade, party, dungeon, shop): locks clear, no dupe/loss, B unblocks.
4. **A rejoins rapidly** (same or different server): session lock holds, no double rewards/stale save.
5. **Simultaneous claims:** Race-free winner/purchase/pickup.
6. **UI isolation:** A never sees B's private UI/data.
7. **Respawn:** No duplicate connections; persistent state intact.
8. **Streaming walk-away/return:** No nil error or lost state.
9. **Network Simulator (`150–250 ms` + jitter):** Prediction/validation agree; no double-click exploits.

- **Snapshot + Delta pattern:** Store authoritative table (`doorOpen`), broadcast `"delta"` only on real change, and send `"snapshot"` to each `PlayerAdded` (or client `"ready"` remote).

### QA Tooling: Command Bar Trap, `CheatService`, and `TesterMark`

- **Command Bar `require` trap:** Command Bar runs in a separate Luau VM; requiring a module there returns a separate copy and will not mutate live game state. Route QA actions through server-gated remotes calling real gameplay APIs (`Economy.addCoins`, `Profiles.resetToDefault`).
- **`CheatService`:** Server allowlist (`RunService:IsStudio() or DEV_USER_IDS[player.UserId]`), strict arg validation, audit print per call, covering currency, items, levels, time skips, NPC spawn/clear, rare events, god mode, and profile reset.
- **`TesterMark` bug marker:** Tester hotkey -> server checks `isTester`, `2 s` rate limit, generates 6-char code via `HttpService:GenerateGUID(false):sub(1, 6)`, logs `[MARK <code>] build=<BUILD> t=<DistributedGameTime> pos=<HRP.Position> players=<#Players> note=<note>`, and returns code to HUD so bug reports map directly to server logs. Always display build label (`0.42.3`) on test builds.

### Structured Sessions, Device Matrix, and Runbook

- **3 session types (never mix):** *Verification* (2–4 devs, 30–45 m, pass/fail test cards), *Exploratory* (mixed + fresh eyes, 45–60 m, bug hunting), *Experience* (~5 brand-new players, 20–40 m silent observation; intervene only if stuck `> 2 m`). Rehearse in Studio before inviting live testers.
- **6-slot device matrix:** Low phone (`2–3 GB` RAM: OOM/FPS/join time), Mid notched phone (safe areas/tap targets), Tablet (aspect ratio), PC low graphics (visual fallbacks), PC high (baseline), Console/gamepad (selection nav, exitable menus). Minimum pass set: low phone + another touch device + PC + gamepad + `>= 1` poor/mobile network. Mobile dev console: chat `/console`.
- **45-min Verification Runbook:** Assign Host (drives cards, does not play), Players (run cards, spam mark key, no live debugging), Scribe (logs verdicts/codes). `0–5 m` join & verify build labels -> `5–30 m` priority cards -> `30–38 m` free play changed areas -> `38–42 m` rejoin/hop/late-join -> `42–45 m` confirm fail list. Triage same day: Blocker (data/money/crash/softlock), Major, Minor, Polish.
- **Shared-place hygiene:** Check logs for collaborators before testing; disable Edit lighting previews before Play; NEVER use Undo in shared Team Create (rolls back others' edits—snapshot terrain via `Terrain:CopyRegion`); restore temporarily moved objects.

## Genre QA Passes and Release Checklists

### Genre Breaker Checklists

Assign a named "breaker" tester on a real server/devices with evidence per row and turn every failure into a regression spec:

- **Obby / Platformer:** Wall-hop/corner-clip/emote/tool/shift-lock/ragdoll skips (server enforces sequential checkpoints); moving platform reaching later checkpoint; safe static respawn; rejoin restores stage; double-buy stage skip (idempotent); `30 FPS` throttled phone jumps; speed/fly checks.
- **Simulator / Eggs / RNG:** Hatch `10,000x` via test command vs disclosed odds (3-sigma/chi-square); fire hatch remote faster than animation; simultaneous hatch with exact currency on 2 devices (no negative balance); `PolicyService` paid-random restriction; single-source odds table; hatch at full inventory (no silent loss); rebirth mid-hatch (complete or refund).
- **Tycoon:** Rejoin/hop rebuilds plot cleanly without double droppers; simultaneous plot claim (1 owner); owner leaves with guest inside; non-owner touching collector; shutdown during autosave; spam-click button on laggy net (1 charge); 2-hour soak (droppers clean up drops).
- **Tower Defense:** Full-match AFK handling; server geometry check rejecting path/wall/overlap/OOB placement; sell same frame as upgrade (no profit); server-timed waves under lag; player leave mid-match cleanup; low-end phone at wave 40.
- **Racing:** Ordered checkpoints blocking corner/respawn cuts; drive backwards then forwards across finish; server-timed laps; flip/OOB resets facing forward; server speed check on client-owned vehicle.
- **Combat / PvP:** Server range + LOS check; server cooldown per player/weapon; deterministic same-frame kill credit; ignore post-death/leave hits; spawn protection.
- **Trading / Economy:** Run full `ConservationAudit` dupe-hunting suite.

### Tiered Release Gates (A–H) and First-Hour Runbook

- **Tiers:** *Hotfix* = A + affected play test + H; *Regular Update* = A, B, C, D (if data), E (if money), F, G, H; *Big Launch* = all sections + mixed-device live test + rollback plan. Always note rollback target (Version History + feature flag kill switch) and list any `Not play-tested` items explicitly.
- **A Code:** Compile/type/lint/scans/specs green; zero debug leftovers/hardcoded `UserId`s; cheat allowlist current; feature flag defaults verified.
- **B Gameplay:** Written play-test script passes; edge inputs (`0`/max/neg/empty/full/mash/mid-transition); death/respawn/teleport mid-action leaves zero stuck states; reachable without cheats.
- **C Multi:** 2-client join order both ways, leave/rejoin mid-action, simultaneous claim, UI isolation, streaming, `150–250 ms` lag.
- **D Data:** Fixture migrations green, defaults on new fields, save on leave/`BindToClose` verified with `UseCache = false`, fast-rejoin session lock, no test grants in live store.
- **E Money:** Live (not test) product/pass IDs, displayed odds == rolled table, `ProcessReceipt` idempotent, buy while full/dying/teleporting, pass checked on join + in-session, policy compliance.
- **F UI:** Desktop (`1920x1080`, `1366x768`, `1280x720`) + phone (`844x390`, `667x375`) + real phone feel; layout switch round-trip restores original; safe areas, gamepad nav, reduced motion, localization fit.
- **G Perf & Hygiene:** Mid-phone heaviest area steady `30+` (ideal `60`) FPS, no new `> 100 ms` hitches; server `60 Hz` avg (worst `< ~50 ms`) at full lobby; server RAM `< 50%` of `6.25 GiB + 100 MiB/player`; `Print Join Size Breakdown`; effect caps + low-quality tier; `100x` open/close soak flat on `LuaHeap`/`Instances`; zero backup folders; visual decor `CanCollide/CanTouch/CanQuery = false`; asset permissions owned by experience owner.
- **H Publish & `+1h` Decision:** Record rollback version -> publish (gradual migration if risky) -> smoke test live on PC + phone -> check server console, Error Report (new since version), Performance Dashboard (crash/OOM by version), community reports -> written `+1h` decision (`keep` / `hotfix` / `flag off` / `rollback`).
