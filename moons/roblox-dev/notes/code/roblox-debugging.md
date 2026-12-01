---
title: Roblox Debugging reference
---

<!-- tldr:start -->
Systematic Roblox debugging playbook covering reproduce/isolate/bisect, Luau error catalog and Studio breakpoints/logging, client-server desyncs, yield-order races, DataStore triage, live-server state dumps, physics/ownership diagnostics, UI layout/input inspection, crash/error telemetry, and gated QA/bug-report tooling.
<!-- tldr:end -->

## Debugging Method Reproduce Isolate and Bisect

### Three Universal Rules and Symptom Router

1. **Reproduce before changing code.**
2. **Explain the cause in one sentence before fixing** (`task.wait()` or silent `pcall` is a guess, not a fix).
3. **Leave a guard** (assertion, remote validation, unit spec, telemetry counter, or Studio tripwire).

- **Quick router:** Runtime errors -> Luau Errors; live-only -> Live Servers + Race Conditions; wrong UI number -> Desync; data loss/rollback -> DataStore Problems; dupes -> DataStore + Race Conditions; jitter/fling -> Physics & Ownership; dead touch/gamepad button -> UI Layout & Input; multi-hour lag -> Live Servers.

### Reproduce Reliably

- Write a concrete repro spec: `Start` (data, client count, simulated lag), numbered `Steps`, `Expected`, `Actual` with observed failure rate (`7 of 10`). After fixing, prove at `>= 2x` original runs under stress (`0 of 20`, not `0 of 3`).
- Reach state fast (Studio/allowlist gated): cheat service, named fake profiles (`fresh`, `legacy_v3` on separate keys), and seeded `Random.new(seed)` reading `workspace:GetAttribute("DebugSeed")` (log seed at start).
- **Stress levers for intermittent bugs:** Studio incoming replication lag (ordering/replication), client CPU-burn script (`dt` assumptions), 3–8 multi-client test (contention/ownership), auto-clicker loop (debounces/races), artificial `task.wait(2)` in Studio DataStore wrapper (load-order races), small-radius `StreamingEnabled` (missing instances), and random `task.wait(math.random() * 0.5)` before suspect yields.

### Isolate, Bisect, and Heisenbugs

- **First split: Server or client?** Check Output color (green = server, blue = client), print `RunService:IsServer()`, and toggle Client/Server DataModel in Studio.
- **Find first wrong value:** Work backward from the symptom. Attach Studio-only attribute tripwires on `GetAttributeChangedSignal` (`v ~= v` catches `NaN`). **Deferred caveat:** under `SignalBehavior = Deferred`, attribute listener tracebacks do not show the writer—funnel writes through one setter and trace there.
- **Shrink data:** Copy a broken player profile to a test key (never edit live keys) and binary-halve fields/items (`~7` rounds reduces `100` items to `1`).
- **Bisect (`~log2(N)` runs; 400 scripts = 9 runs):**
  - *By system (on a copy):* Disable via `Script.Enabled = false` (never delete; note `LocalScript:IsA("Script")` is true—check `ClassName`; `RunContext` overrides container). Bisect whole systems, not single scripts, to avoid fake `WaitForChild` hangs.
  - *By version:* `git bisect` (Rojo) or Studio Version History restored to a **separate test place** (DataStores are shared across versions—if old code still fails, suspect stored data or auto-updated packages).
  - *In time:* Log metrics every `30 s` to pinpoint the first drift interval.
- **Heisenbugs:** Breakpoints alter timing (use `os.clock()` + sequence logs); per-frame `print(GetFullName())` alters frame time (log on change); debug `WaitForChild` shifts resume order (use `FindFirstChild` + log nil); adding a 2nd client changes network ownership.

## Luau Errors Stack Traces and Studio Debugger

### Reading Stack Traces and Common Error Catalog

Stack traces print innermost frame on top; the real bug is usually 1–2 frames lower (caller passed `nil`). Trace text format is not a stable API—never parse it; use `debug.info(level | fn, "slnaf")` (`s` source, `l` line, `n` name, `a` arity/variadic, `f` function).

- `attempt to index nil with 'X'`: Unchecked `FindFirstChild`, bad ID, streamed-out instance, respawning character, or early `return`. Fail loud at boundaries with `error(("unknown id %q"):format(id), 2)` (level `2` blames caller; `1` = current line; `0` = no prefix).
- `X is not a valid member of Y`: Wrong property name (`Part.Color3` vs `Part.Color`), typo, or client replication lag (`WaitForChild`).
- `attempt to call a nil value` / `missing method`: `.` vs `:` mismatch, `local function` defined below first use, or module returned early.
- `Unable to cast value to Object`: Wrong type or client-invisible `Instance` serialized as `nil` over a remote.
- `Infinite yield possible on 'Parent:WaitForChild("Name")'` (5 s warning): Typo/trailing space, **earlier error stopped creator script** (scroll up!), client waiting on `ServerStorage`, outside streaming radius, or stale cached character/GUI.
- `Script timeout: exhausted allowed execution time`: Non-yielding `while`/`repeat` or giant `GetDescendants()`. **Measured freeze bug:** rare-item UI helper retried parenting forever after card rebuild destroyed parent -> cap retries (`for _ = 1, 4`) checking `parent and parent.Parent` + `task.wait()`.
- `stack overflow`: Missing base case, cyclic table walk, `__index` reading `self.x` instead of `rawget`, or `Changed` mutating the same property. Deferred re-entrancy limit = `10`.
- `Requested module experienced an error while loading`: Cascade—scroll up to the first module error.
- `The Parent property of X is locked`: Re-parenting a `Destroy()`ed instance after a yield/defer -> check `inst.Parent ~= nil`.
- **When traces lie:** `task.spawn`/`task.defer` drop spawner origin (wrap in Studio `spawnTraced` capturing `debug.traceback("spawned from:", 2)`). `pcall` strips traces—use `xpcall(fn, function(err) return tostring(err) .. "\n" .. debug.traceback("", 2) end)` at boundaries. Inspect stuck coroutines via `task.delay(10, function() if coroutine.status(t) ~= "dead" then warn(debug.traceback(t)) end end)`.

### Studio Debugger, Developer Console, and Structured Logging

- **Studio Breakpoints:** Standard, Conditional (`enemy.Name == "Boss"`), Logpoint (prints without editing script; continues by default), Temporary (Remove on Hit). Set **Trigger At** (`Client`/`Server`/`Edit`) so shared ModuleScripts pause only the intended side. Stepping: `F11` Step Into, `F10` Step Over, `Shift+F11` Step Out. Breakpoints disable `--!native` for that function and alter timing.
- **Log files & Dev Console:** Local logs live in `%LOCALAPPDATA%\Roblox\logs` (Windows) / `~/Library/Logs/Roblox` (macOS). Open live Dev Console with `F9` (`Ctrl+F9`/`Cmd+F9`), chat `/console`, or Menu -> Settings -> Developer Console (mobile). Client tab is public; Server tab requires edit permission.
- **Production Tagged Logger (`Shared/Log`):** Levels `debug=1, info=2, warn=3, error=4` (default `info` in Studio, `warn` live via `RunService:IsStudio()`), per-tag overrides, `[S]`/`[C]` prefix, per-key `1 s` rate throttle (errors always pass) to stop Heartbeat floods, and safe `pcall(string.format, fmt, ...)` formatting.
- **Output triage (5 steps):** (1) Scroll to first error -> (2) filter Server/Client + Errors -> (3) group high-count repeats (`600x` = Heartbeat nil) -> (4) separate `CoreGui`/`CorePackages` -> (5) separate plugin vs game scripts.

## Debugging Client-Server Desync

### Four Desync Classes and Six Root Causes

1. **Missing:** Client sees `nil` (server-only container, unstreamed part, client-only instance).
2. **Stale (most common):** Client stuck on old value (local client write, batched flip, unsubscribed UI).
3. **Divergent:** Both sides simulate independently (cooldowns, hitches -> client "ready", server rejects).
4. **Out of order:** Remote beats instance creation (`Instance` arrives `nil`), `UnreliableRemoteEvent` reordered, or deferred handler ordering.

- **Sticky client writes:** Client `SetAttribute` stays local; the server never changed the attribute so it never re-replicates until the next server write. Rule: server-owned replicated state is strictly **read-only on clients**.
- **Same-frame flip batching:** Setting `5 -> 0` in one frame may never replicate -> use a `RemoteEvent` or monotonic serial attribute for moments.
- **Channel rule:** Persistent public state -> server attributes/properties; moments -> `RemoteEvent`; high-rate cosmetics -> `UnreliableRemoteEvent`; private per-player state -> `RemoteEvent` with **versioned deltas + snapshot resync** (ignore `d.version <= version`; on `d.version ~= version + 1`, invoke rate-limited `RequestSnapshot` and count resyncs as a health metric).
- **Time sync:** Never compare `os.clock()`/`os.time()` across machines; replicate server `EndsAt` and compute `EndsAt - workspace:GetServerTimeNow()`.
- **Streaming:** Streamed-out parts have `Parent == nil`; re-streamed parts are new instances -> bind via `CollectionService` `GetInstanceAddedSignal`/`GetInstanceRemovedSignal`.

### Direct Inspection Tools and UI Mirage

- **Gated Desync Inspector (`DebugInspect` `RemoteFunction`):** Server checks `IsStudio() or ALLOWED[player.UserId]` and `typeof(target) == "Instance"`, snapshots attributes (`"@"..k`), `Position`, `Anchored`, `Transparency`, and `ChildCount`. Client compares (`0.5` stud tolerance for `Vector3`): `nil` return = client-only instance; persistent attr diff = illegal local client write; `ChildCount` diff = streaming or client children.
- **Sticky-Write Watcher:** Tag `DebugWatch`; both client (`[C attr]`) and server (`[S attr]`) log `AttributeChanged` with `GetServerTimeNow()`. A client log without a server log exposes the local write.
- **UI Desync & Asset Mirage:** Print at the **label writer** (silent = missing subscription; wrong value = bad data; two writers = duplicate un-destroyed UI or stale respawn binding). Animations/sounds working only in Studio are usually dev-owned asset permission errors, not desyncs.

## Debugging Race Conditions and Yield Order

### Single-VM Races and Scheduler Traps

Luau executes one thread at a time per VM, yet races occur across any **yield** (`task.wait`/`delay`, `WaitForChild`, yielding `require`, DataStore/MemoryStore/Http/Marketplace `*Async`, `InvokeServer`/`InvokeClient`, `Event:Wait()`, `MoveToFinished:Wait()`, `Completed:Wait()`), undefined sibling script start order, `SignalBehavior = Deferred`, and batched replication. **First step:** list every yield between cause and symptom.

- `task.spawn(fn)` runs immediately up to its first yield **before** the caller's next line (finish setup first or use `task.defer`).
- `task.defer(fn)` runs at the next resumption point in the same frame—NOT "after replication/load".
- `task.wait(n)` is a longer fuse that hides races on PC and fails on phones—wait for the explicit condition (`DataLoaded` attribute, child, or signal).
- Event re-entrancy differs between `Immediate` and `Deferred`—always finish all state mutations **before** firing signals.

### Common Race Patterns and Fixes

- **`WaitForChild` traps:** Stale character/GUI, client waiting on server-only container (`5 s` infinite yield), two scripts deadlocking on each other's created instances (create in one bootstrap), duplicate sibling names, streaming, and missing timeout when `nil` is legal.
- **Connect-then-iterate:** For `PlayerAdded`, `CharacterAdded`, `CollectionService`, and `ChildAdded`, connect the listener **first**, then iterate existing items (`Players:GetPlayers()`) with `task.spawn`, guarded by an `initialised[player]` set (cleared on `PlayerRemoving`) so no join is missed or double-initialized.
- **Character & leave races:** On clients, descendants replicate after `CharacterAdded`. Re-check `if player.Character ~= character then return end` after **every** yield. Track `loaded` state on profiles so `PlayerRemoving` during a DataStore load never saves an empty profile.
- **Server request races (duplication):** Rate limits do NOT stop concurrent check -> yield -> spend races. Fix by: (1) deducting/marking before yielding, (2) per-player `busy[player]` lock with `pcall` guaranteed release, (3) cross-server idempotency keys.
- **Module init:** Keep module top levels yield-free; use explicit synchronous `init` -> `start` bootstrap.

### Race-Catching Tools

- **`Seq.mark(tag, detail)`:** Studio logger printing `[seq N fFRAME clock]` (monotonic counter + `Heartbeat` frame counter disambiguates same-frame order).
- **Injected Studio jitter:** Gate `task.wait(math.random() * 0.3)` behind a `DebugJitter` attribute at suspect yields—if repro rate rises, you proved a race and narrowed the yield site.

## Debugging DataStore Problems

### Symptom-to-Cause Triage

- `10–30 s` saves followed by errors `301–306`: Throttling / 30-slot queue overflow -> log budgets.
- Peak-hour load failures: Experience-wide budget exhaustion (shared across all servers + Open Cloud!) or Roblox outage.
- Load fails after crash, succeeds minutes later: Stuck session lease.
- Rollback (minutes/hours): Dropped save or unfenced stale overwrite -> inspect version history.
- Immediate read shows old value after save: **4-second local `GetAsync` cache** -> verify with `DataStoreGetOptions.UseCache = false` before investigating anything else.
- `104 CantStoreValue` / `105 ValueTooLarge`: Invalid value shape or unbounded array growth.

### Budget Diagnostics and Stuck Leases

- Run a `60 s` server watcher calling `DataStoreService:GetRequestBudgetForRequestType(t)` (`StandardRead`/`StandardWrite`/`GetAsync`/`SetIncrementAsync`/`UpdateAsync`/`GetSortedAsync`), warning when `< 10`, and pace optional bursts with `waitForBudget(t, need, maxWait)`.
- Top burst culprits: un-staggered autosaves, frequent `GetSortedAsync` (cache `>= 60 s`), per-kill `IncrementAsync`, save-on-every-change, unpaced migrations, immediate retries without backoff+jitter, and hot single keys (shard or use MemoryStore).
- **Stuck lease inspection (uncached read-only):** Future expiry + live `JobId` = genuinely in another server; future expiry + dead `JobId` = crashed server (clears at expiry); past expiry + still failing = claim-logic bug; same `JobId` = fast rejoin before `PlayerRemoving` finished (allow same-`JobId` reclaim). Studio stop leaves a ~90 s lease unless Studio takeover is configured. Never clear a live lease while its owner server may still run.

### Version History, Open Cloud Repros, and Shape Validation

- Never debug on live player keys—copy the key/version to `Debug_<key>` first.
- Use `store:ListVersionsAsync(key, Enum.SortDirection.Descending)` + `GetVersionAsync(key, version)`: value drops written by a lower session counter or different `JobId` prove an unfenced overwrite (stamp `JobId` + monotonic session counter on every save).
- **Open Cloud Luau Execution** runs headlessly (game scripts/physics do not auto-run; `4 MB` script/return, `5 min` max, `450 KB` logs, `10` incomplete tasks/place, `5` creates/min; **DataStore calls hit REAL stores**)—ideal for migration/loader repros on copied keys.
- **Studio traps:** Error `403` when Studio API access is off; when ON, Studio touches **live stores** unless routed to a `"PlayerData_Studio"` store or test place; Studio shutdown `BindToClose` timing differs from live.
- **Shape validator:** Walk tables before saving in Studio (and on error live) to catch `104` (Instances, functions, mixed array+dict keys, `NaN`/`±inf`, invalid UTF-8 `utf8.len(v) == nil`) and `105` (measure `#HttpService:JSONEncode(v)` per top-level field; store integers `> 2^53` as strings).

## Debugging Live Servers

### Live vs Studio Diff Matrix

Ask "what is my Studio repro missing?": real latency/packet loss, `30+` concurrent players (budgets/ownership), multi-hour uptime (memory leaks/unbounded tables), low-end phones/touch/gamepad, asset permissions (dev-owned animations/sounds), teleports/`TeleportData`/reserved servers, real `ProcessReceipt` retries/dupes, real streaming radii, and `BindToClose` under load.

### Server Identity and In-Server Diagnostics

- At startup compute `SERVER_TAG = ("%s v%d"):format(string.sub(game.JobId, 1, 8), game.PlaceVersion)`, expose via `workspace:SetAttribute("ServerTag", SERVER_TAG)` (show in Settings menu so player screenshots identify server + version), and attach to every telemetry event.
- Join a specific live server via gated admin teleport: `TeleportOptions.ServerInstanceId = jobId` with `TeleportService:TeleportAsync`.
- **Dev Console triage order:** (1) Server Log filtered to errors/warnings -> (2) Server Memory + `LuaHeap` + Script Profiler (multi-hour lag) -> (3) Reporter's Client Log (`/console`) -> (4) Server MicroProfiler (hitches). Treat prod command bar as read-only by default.
- **Gated Admin Log Ring Buffer:** Connect `LogService.MessageOut` storing only warnings/errors (skip `MessageOutput`, cap `400` chars) in a `200`-line ring buffer, served via allowlisted, `2 s` rate-limited `RemoteFunction`. **Never `print`/`warn` inside `MessageOut`** (infinite feedback loop) and scrub PII.
- **State Dump Registry:** Every system registers `registerDump(name, (target: Player?) -> string)` returning compact summaries (counts, phase, owner) called inside `pcall`. Immediately reveals multi-hour leaks (e.g. `activeFights=3400` because despawned NPCs skipped `Died` -> clean on `Destroying`).
- **Temporary Log Escalation:** Gated command raising one log tag to `debug` (local or via `MessagingService`) with `task.delay(minutes * 60, ...)` auto-revert.

### Off-Server Sinks and Feature-Flag Bisection

- Error Report (`500` unique error cap—keep `msg` template stable and put variables in structured fields); `AnalyticsService` (aggregates/funnels); `HttpService` (`~500` req/min/server—batch 1 req every `30–60 s`, sample noisy rejects e.g. `1%`, ship drop counter, keys in `HttpService:GetSecret`, never log chat); avoid DataStore for logs.
- Use feature flags to live-bisect crashes without republishing, canary `5%` of servers by `JobId` hash, and always test kill switches in both ON and OFF states before release.

## Debugging Physics and Network Ownership

### Two Questions and Studio Diagnostic Tools

Before reading code ask: (1) **What is the assembly?** (root, rigidly connected parts, mass, anchored?) (2) **Who simulates it over time?** Always test ownership bugs with **`>= 2` clients**.

- **Visualizers:** Viewport Visualization -> **Network owners** (Green = local owns & sims, Red = buffer zone, White/Grey = server or other client, Black = no owner/asleep); `PhysicsSettings` `Are Assemblies Shown`, `Are Owners Shown`, `Are Awake Parts Highlighted`.
- **Ownership Watcher** (no engine owner-changed event exists): Server `Heartbeat` polling every `0.25 s` on `CollectionService` tag `WatchOwner`, calling `pcall(root.GetNetworkOwner, root)` + `root:GetNetworkOwnershipAuto()` on `part.AssemblyRootPart or part`. Rapid flips prove ownership ping-pong.
- **Command-Bar Assembly Dump (Server view):** Print `AssemblyRootPart`, `AssemblyMass`, `AssemblyLinearVelocity.Magnitude`, `AssemblyAngularVelocity.Magnitude`, `CanSetNetworkOwnership()`, and `#part:GetConnectedParts(true)` (unexpectedly large count = accidental weld).
- **Studio Velocity Watchdog:** `Heartbeat` scan of unanchored assembly roots warning when `AssemblyLinearVelocity.Magnitude > 300` to catch which assembly flings first.

### Jitter, Flinging, Ownership Flips, and Humanoid/`Touched` Traps

- **4 jitter causes:** (1) Ownership ping-pong between equidistant players -> set `root:SetNetworkOwner(nil)` (NPCs/shared props) or driver (vehicles). (2) Script fighting physics (per-frame `CFrame` on unanchored part) -> pick ONE mover: anchored kinematic `CFrame`, OR unanchored constraints (`AlignPosition`/`AlignOrientation`/`LinearVelocity`) on the owning side. (3) Low server Heartbeat or high ping -> reduce server moving assemblies and animate cosmetics client-side. (4) Sleeping body ignoring tiny force -> nudge `AssemblyLinearVelocity`.
- **4 fling causes:** (1) Spawn/teleport overlap -> spawn above floor or check `GetPartsInPart`. (2) Uncapped constraints -> cap `MaxForce`/`MaxTorque`/`MaxVelocity`. (3) Joint mass mismatch -> set `Massless = true` on decorative parts welded to a non-massless body. (4) Client exploit or client-owned prop overlap -> collision groups + `SetNetworkOwner(nil)` + velocity cap.
- **Unexpected ownership flips:** Welding unanchored parts to a character gives the client ownership; Seats hand vehicle ownership to occupant; unanchoring resets to auto; ragdoll/`BreakJointsOnDeath` splits assemblies. **Rule:** re-assert owner on `AssemblyRootPart` after every structural change (weld, unweld, anchor toggle).
- **Humanoid & `Touched` pitfalls:** Sliding -> `Massless` / `HipHeight`; accidental trips -> `Humanoid:SetStateEnabled(FallingDown/Ragdoll, false)`; stuck `PlatformStand` -> restore on every exit + max control timeout (e.g. `0.45 s + 0.25 s`); `Touched` fires client-originated contacts per limb/step (debounce per character), `TouchEnded` is unreliable for zones (use periodic `GetPartBoundsInBox`), and `CanTouch = false` suppresses `Touched` even when `CanCollide = true`.

## Debugging UI Layout and Input

### Three Studio Inspection Tools (Play Test + Device Emulator Only)

Never trust Edit mode for UI debugging—always inspect in **Play Test + Device Emulator**.

1. **Object-at-pointer:** On debug click, call `PlayerGui:GetGuiObjectsAtPosition(p.X - inset.X, p.Y - inset.Y)` (`UserInputService:GetMouseLocation()` minus `GuiService:GetGuiInset()`; if off by `36 px`, check `IgnoreGuiInset`). Print topmost-first `FullName`, `ClassName`, `Active`, `Visible`, `ZIndex`—the first `Active = true` or button is eating clicks.
2. **Outline everything:** Studio toggle adding `UIStroke` (`Name = "_DebugStroke"`, `Thickness = 1`, `ApplyStrokeMode = Enum.ApplyStrokeMode.Border`, HSV color from `#fullName % 12`) to every `GuiObject` to expose invisible overlays and zero-size frames. Turn OFF before measuring layout.
3. **AbsoluteSize chain:** Walk `cur.Parent` printing `AbsoluteSize`, `AbsolutePosition`, and `Size` up to `ScreenGui`; the first unexpected ancestor is the root cause. Remember: reading `AbsoluteSize` on the same frame as setting `Size` returns stale values, and `TextBounds` already includes `UIScale` and preferred text size.

### Draw Order, Clipping, `AutomaticSize`, and Scale Failures

- **Draw order:** `ScreenGui.DisplayOrder` orders across ScreenGuis; within one ScreenGui, `ZIndexBehavior = Sibling` (default) orders children above parents and `ZIndex` among siblings only—if `ZIndex = 100` does nothing, an ancestor branch sits lower. Move tooltips to a higher `DisplayOrder` ScreenGui and enforce fixed bands (HUD `0–9`, menus `10–19`, modals `20–29`, toasts `30`, debug `100`).
- **Clipping:** `ClipsDescendants` does **NOT** clip rotated children, and `UICorner` does **NOT** clip children. Use `CanvasGroup` sparingly (each allocates texture memory—avoid per list item on mobile).
- **`AutomaticSize` traps:** Scale-sized children on the same axis as parent `AutomaticSize` create circular sizing (collapse to `0` or flicker) -> use Offset or child `AutomaticSize` on the auto axis. `TextScaled` + `AutomaticSize` is circular -> use fixed `TextSize` (+ `UIScale`) or fixed box + `UITextSizeConstraint`. Never resize inside an `AbsoluteSize` handler of the same subtree (hits deferred re-entrancy limit; coalesce with `task.defer`).
- **Double `UIScale`:** Walk ancestors multiplying `UIScale.Scale` (`0.8 * 0.8 = 0.64`) and verify final rendered px at `390 px` phone height (`14 px` @ `1080p` scaled globally shrinks to `~5 px`).

### Input Sinking and Gamepad Focus Diagnostics

- Log `UserInputService.InputBegan(input, gp)`: no event = core/platform consumed it; `gp == true` = UI, `Active = true` overlay, `TextBox`, or chat consumed it; `gp == false` = bug in your own handler. Set `Active = false` on decorative full-screen frames, check `Interactable = false`, and check `ContextActionService` `Sink` priorities.
- Log `GuiService:GetPropertyChangedSignal("SelectedObject")`: check `nil` on menu open, invisible-but-`Selectable = true` elements (hide with `Visible = false` or `Selectable = false`), lost focus after list rebuild (reselect by ID), and missing `SelectionGroup = true` (`AddSelectionParent` is deprecated).

## Crash and Error Telemetry

### Creator Dashboard Error Report and Performance Dashboard

- **Error Report limits:** Near real-time server/client Luau errors and warnings filtered by `1h/1d/7d/30d`, place, severity, platform/OS, and "new errors since version". Hard caps: top **500 unique errors**, top **500 unique warnings** by count, plus top **100 new errors per version**; counts reset every **6 hours**. Up to **100 Ignore/Group rules** per experience (exact or regex; no nested repeaters; cannot start with `.*`; applies only after saved).
- **Critical normalization rule:** Keep `UserId`s, coordinates, and names OUT of error message strings so one bug cannot burn all `500` unique slots. Normalize numbers (`%d+%.?%d*` -> `#`) and hex addresses (`0x%x+` -> `#`).
- **Performance Dashboard:** Requires **`>= 100` DAU**. Tracks client FPS, crash rate (crashes / ended sessions), **unexpected OOM exits**, memory % of device RAM, and server CPU/FPS/memory (stay `< 50%` and `~3 GB` guideline). **Triage threshold:** investigate whenever crash rate exceeds **`2–3%`**, especially post-release.
- **Native/OOM crashes emit zero Luau errors:** They never fire `ScriptContext.Error`. Infer them from sessions that started without a clean exit marker plus heartbeat loss, segmented by device/memory tier.

### Custom Error Pipeline and Release Triage

- Hook `ScriptContext.Error(msg, trace, script?)` (guard `script` for `nil`). Errors caught by `pcall`/`xpcall` bypass `ScriptContext.Error` and must be reported manually. Never report inside retry loops—report only the final outcome + retry count.
- **Two-layer rate limit:** Client reports each distinct error once/session, max **`20`** total (`msg:sub(1, 500)`, `trace:sub(1, 2000)`). Server validates `type == "string"`, caps **`10` reports/min/player** (clear `allowance[player] = nil` on `PlayerRemoving`), caps **`200` distinct keys** per **`60 s`** window, and batches HTTP flushes in `pcall` + `game:BindToClose(function() pcall(flush) end)` (respecting `~500` req/min/server `HttpService` cap—never 1 request per error, and never log telemetry errors back through telemetry).
- Rank bugs by **unique sessions affected** (not raw count), alert on rate per `1,000` sessions, and strip PII (anonymous session ID; support GDPR deletion).
- **Business telemetry to pair with errors:** Purchase receipts processed vs granted, DataStore save failures/retries, session lock conflicts, join time (`ReplicatedFirst` -> playable), worst server Heartbeat/min, remote validation rejects, and stuck-player watchdogs.
- **First-hour release triage:** Error Report (new since version) -> Performance Dashboard crash/OOM by platform -> business counters -> live server console -> decide keep / hotfix / feature-flag kill switch / rollback.

## Gated Debug Panels and In-Game Bug Reports

### Gated Tester Commands, Debug Panels, and Live Stats Overlay

- **5 mandatory security rules:**
  1. Authorize server-side on **every call** (client UI hiding is cosmetic).
  2. Allowlist by stable `UserId` or cached `pcall` `GroupService:GetRolesInGroupAsync(userId, groupId)` (`GetRankInGroup` is deprecated). Never allowlist by username/DisplayName/client flag.
  3. Default-deny with role tiers (`1=viewer`, `2=tester`, `3=lead`), returning identical `"denied"` for unknown commands and missing permissions.
  4. Environment-gate economy/data commands (`testOnly = true` -> `RunService:IsStudio() or TEST_PLACES[game.PlaceId]`) or strip dangerous modules from prod Rojo builds.
  5. Strictly validate args (`type(name) == "string"`, `#args <= 8`, finite/range checks), audit-log every call, tag QA currency (`"qa_give"`), clear `roleCache[p] = nil` on `PlayerRemoving`, and wire a live kill-switch flag.
- **Unified routing & UX:** Route `RemoteFunction`, `TextChatCommand.Triggered`, and debug panel buttons into one server `commands[name]` registry. Server sets a `QA_Role` attribute after auth; client builds the panel only if set, styled with a bright border + `"QA"` label so screenshots cannot be mistaken for live player footage (sections: Teleport, Economy, Time, Spawns, Visuals, Data, Info with `PlaceVersion`/`JobId`/ping/FPS).
- **Gated live stats overlay:** Server keeps a `120`-sample Heartbeat ring buffer (`~2 s` @ `60 Hz`) for avg Hz + worst ms; gated `DebugServerStats` `RemoteFunction` (`0.5 s` rate limit, cleared on `PlayerRemoving`) returns `{ hz, worstMs, totalMb, luaHeapMb, instances, players, sendKbps }`. Client `ScreenGui` (`DisplayOrder = 1000`, `ResetOnSpawn = false`, toggled via `Shift+F7` or hidden mobile trigger) tracks `PreRender` FPS + worst ms (early-returning when disabled for zero hidden cost) and polls once per `1 s`.

### In-Game Bug Report Button with Automatic Context

- **Server-authoritative fields:** `player.UserId` (never from client payload), `game.PlaceVersion` + build string, `game.JobId`, `os.time()`, `player:GetNetworkPing()`, `HumanoidRootPart.Position`, server state (round/quest/schema version), and `HttpService:GenerateGUID(false)`.
- **Untrusted client hints (validate types & sizes):** Allowlisted `category` (`Gameplay`/`Purchase`/`UI`/`Performance`/`Other`; pre-select `Purchase` inside shop), `text` (`<= 500` chars), `device` (`TouchEnabled`, `GamepadEnabled`, `KeyboardEnabled`, `GuiService:IsTenFootInterface()`, `ViewportSize`), last **`20`** `MessageError`/`MessageWarning` lines from `LogService:GetLogHistory()` (each `<= 300` chars), and open UI state.
- **Anti-abuse & sink:** Server enforces `COOLDOWN = 60 s` per player (clear on `PlayerRemoving`), per-server/min cap, and duplicate drop. Flush batched every `60 s` + `BindToClose` to your own HTTPS endpoint (secrets in Secret Store) with DataStore fallback—avoid direct chat-app webhooks from game servers. Never ask for PII (email/Discord handle violates Roblox Community Standards), filter via `TextService` if ever shown to other players, group triage by `placeVersion` + first error line, and route every `Purchase` report to human data review.

## Debugging Audit Protocol and Bug Report Format

A patch without a written reproduction is a guess; adding `task.wait(n)` or wrapping an unknown nil error in silent `pcall` / `if x then` hides root causes instead of fixing them. Follow this sequence even when the cause looks obvious.

### Symptom Quick-Finder

| Symptom | First Family to Inspect |
| --- | --- |
| Error text in Output | Error message, first error, and caller frame (Step 3) |
| Works in Studio, broken live | Live-server differences, then race conditions |
| UI displays wrong or stale number | Client-server desync |
| Progress lost, rolled back, or duped | DataStore leases, cache, and writer identity |
| Parts vibrate or players launch | Physics assemblies and network ownership |
| Button ignores phone or gamepad input | UI layout, `ZIndex`/`DisplayOrder`, and input handling |
| Lag worsens over hours | Memory leak slope (use `roblox-performance`) |
| Periodic frame hitches | MicroProfiler capture |

### Ten-Step Studio MCP Debugging Protocol

1. **Classify the symptom** using the quick-finder above and record environment details (Studio vs live, device class, frequency).
2. **Write a concrete reproduction before editing code.** Document start state, steps, expected vs actual behavior, and failure rate (e.g., `3/10` runs). Reach states rapidly with Studio-gated cheat commands, fixture profiles, seeded RNG, multi-client tests, and simulated network latency via `start_stop_play`.
3. **Read the error accurately.** Inspect `get_console_output` and scroll to the **first** error—subsequent errors and `Infinite yield possible` warnings are often downstream cascades. Inspect the stack frame **below** the top frame because callers usually passed the bad argument. Never parse `debug.traceback` strings (use `debug.info` for structured metadata), and never raise script timeouts—yield long loops cleanly instead.
4. **Answer server or client first.** Inspect both DataModels via `execute_luau` and `inspect_instance` (or Studio's Client/Server toggle) to check for stale or divergent copies.
5. **Find the first wrong value.** Trace backward from the visible symptom using an attribute changed signal or a single asserting setter tripwire until you locate where the value first became wrong.
6. **Bisect systematically on a copy.** Never bisect in a shared place while teammates test. Disable systems by halves (`Script.Enabled = false`) and log each step. For regressions ("worked last week"), bisect Version History—unless the defect lives in persisted DataStore state.
7. **State the cause in one sentence** describing the exact event sequence that created the bad value. If you cannot write that sentence, keep investigating.
8. **Apply the family-appropriate fix via `multi_edit`:**
   - **Desync:** Replicate state via attributes or snapshots, never as one-shot events (late joiners and re-streamed instances miss them); keep remotes for moments. Treat server-owned state as read-only on clients. Version remote-driven state so clients can resync. Compute player-facing countdowns from `workspace:GetServerTimeNow()` and a server end timestamp—never compare `os.clock()` or `os.time()` across machines.
   - **Races and yield order:** Connect `PlayerAdded`/`CharacterAdded` listeners first, then iterate existing players/characters with a double-init guard. Re-check `player.Character == character` after any yield. Mutate server state before yielding or hold a per-player busy flag. Keep module top levels non-yielding under an explicit bootstrapper, and expose readiness via an explicit flag or signal rather than `task.wait(n)`.
   - **Physics and ownership:** Identify the assembly and live owner across two clients before reading code. Keep one mover per assembly, set explicit ownership for NPCs/vehicles/interactive props (re-asserted after welds), restore `Humanoid` states on every ability exit with a time cap, and never use `TouchEnded` for zone exits.
   - **UI and input:** Debug in Play mode with the Device Emulator and `screen_capture` (not Edit mode). Verify ancestor `ZIndex` and `DisplayOrder`, a single `UIScale` per branch, `gameProcessedEvent` checks, non-`Active` decorative overlays, and `GuiService.SelectedObject` when opening gamepad menus.
   - **DataStores:** Run an uncached read (`UseCache = false`), inspect budgets, check stuck leases and writer identity, and review version history for every data-loss report. Never debug directly on a real player's live key.
   - **Live servers:** Stamp every log line with `game.JobId` and `game.PlaceVersion`. Use allowlisted admin commands to fetch server logs, dump state, or raise log verbosity; batch off-server telemetry without PII; gate risky systems behind feature flags. Remember Open Cloud Luau Execution cannot attach to running live game servers.
9. **Verify under stress.** Re-run the reproduction at least **`2x`** as many times as it originally took to fail, under latency, multiple clients, and a real phone where relevant (three clean runs do not prove a timing bug fixed).
10. **Leave a permanent guard** (assertion, validator, regression test, metric counter, or tripwire) and strip temporary injected delays or debug seeds before publishing. Never run untested fix code in a live production console.

### Required Bug Report Format

```text
Symptom: ...
Repro: steps, failure rate
Cause (one sentence): ...
Fix: file and change
Verified: N runs under <conditions>, 0 failures
Guard left: ...
```
