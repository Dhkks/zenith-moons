---
title: Roblox Luau Core reference
---

<!-- tldr:start -->
Core Roblox Luau scripting and living-place Studio workflow: service container execution rules, instance parenting and event cleanup, Attributes and CollectionService tag patterns, New Type Solver settings, task library replacements, Studio MCP inspection/edit/verify ladder, and honest verification evidence levels.
<!-- tldr:end -->

## Execution Contexts and Services

Always fetch Roblox services with `game:GetService("ServiceName")` rather than direct property indexing (service names can be renamed in Explorer).

| Container | Runs On | Purpose & Security Boundary |
|---|---|---|
| `ServerScriptService` | Server | Authoritative `Script`s and server-only `ModuleScript`s; never replicated to clients |
| `ServerStorage` | Server | Server-only templates, loot tables, and secret config; invisible to clients |
| `ReplicatedStorage` | Both | Shared `ModuleScript`s, `RemoteEvent`s, shared assets; readable by all clients (no secrets) |
| `StarterPlayerScripts` | Client | Persistent client `LocalScript`s cloned once into `PlayerScripts` (survive respawn) |
| `StarterCharacterScripts` | Client | Per-character client `LocalScript`s recreated on every respawn |
| `StarterGui` | Client | Authored `ScreenGui` templates cloned into each player's `PlayerGui` |
| `Workspace` | Both | Replicated 3D world and live characters; subject to streaming and network ownership |

Always inspect `Script.RunContext` (`Legacy`, `Server`, `Client`) in existing projects—modern places can run client-context `Script`s outside legacy `LocalScript` locations.

- **Cross-machine communication:** Use `RemoteEvent` (preferred one-way async) or `RemoteFunction` (client-to-server request/reply only; never invoke a client from the server, as a disconnected or malicious client can stall the server thread).
- **Same-machine communication:** Use `BindableEvent` / `BindableFunction` (or pure Luau signal modules) for server-to-server or client-to-client decoupling. Bindables never cross the network and provide zero security boundary.
- **Client replication timing:** Objects stream in asynchronously after join. Use `parent:WaitForChild("ChildName", 10)` on the client (omitting a timeout logs an infinite-yield warning after ~5 s). Server-created static objects can be indexed directly on the server.

## Instances Events and Tags

### Set Properties Before Parenting

Setting `Parent` replicates the instance immediately. Configure all properties and children first, then assign `Parent` last so clients receive one complete replication packet:

```lua
--!strict
local Workspace = game:GetService("Workspace")

local pad = Instance.new("Part")
pad.Name = "LaunchPad"
pad.Size = Vector3.new(6, 1, 6)
pad.CFrame = CFrame.new(0, 4, 0)
pad.Anchored = true
pad.Material = Enum.Material.SmoothPlastic
pad.Parent = Workspace -- parent last
```

### Frame Loops and Connection Cleanup

Use `RunService.Heartbeat` (post-physics), `PreSimulation` / `PostSimulation`, or client `RenderStepped` (camera/visuals only), scaling every motion by `dt`. Store every `RBXScriptConnection` and disconnect it on teardown, or use `:Once()` for single-shot events:

```lua
--!strict
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local spinConn = RunService.Heartbeat:Connect(function(dt: number)
	pad.CFrame *= CFrame.Angles(0, math.rad(90) * dt, 0)
end)

-- Cleanup when feature/round stops:
spinConn:Disconnect()

-- Player-scoped teardown prevents memory leaks:
Players.PlayerRemoving:Connect(function(player: Player)
	-- release tables, connections, and limiters keyed by player
end)
```

### Data-Driven Systems with Attributes and CollectionService

Use `Attributes` for compact, designer-editable typed metadata on instances (`SetAttribute`, `GetAttribute`, `GetAttributeChangedSignal`) instead of cluttering the tree with `IntValue`/`StringValue` children (except `leaderstats`, which still uses `Folder` + `ValueBase` objects to display on the default player list). Pair Attributes with `CollectionService` tags to discover instances without hardcoded paths—and always validate schemas at the boundary plus handle `GetInstanceRemovedSignal`:

```lua
--!strict
local CollectionService = game:GetService("CollectionService")

local activeCleanup: { [Instance]: () -> () } = {}

local function bindDoor(inst: Instance)
	if not inst:IsA("Model") then return end
	local level = inst:GetAttribute("AccessLevel")
	if type(level) ~= "number" then
		warn(`Door {inst:GetFullName()} missing numeric AccessLevel attribute`)
		return
	end
	-- attach behavior and store teardown callback
	activeCleanup[inst] = function()
		-- disconnect door listeners here
	end
end

for _, door in CollectionService:GetTagged("Door") do
	bindDoor(door)
end
CollectionService:GetInstanceAddedSignal("Door"):Connect(bindDoor)
CollectionService:GetInstanceRemovedSignal("Door"):Connect(function(inst: Instance)
	local clean = activeCleanup[inst]
	if clean then
		activeCleanup[inst] = nil
		clean()
	end
end)
```

## Luau Type Solver and Pitfalls

- **Modern task library:** Replace deprecated `wait()`, `spawn()`, and `delay()` with `task.wait()`, `task.spawn()`, and `task.delay()`. Legacy globals throttle unpredictably and run on an older 30 Hz scheduler.
- **New Luau Type Solver:** General release since Nov 2025. Non-strict places receive it automatically; `--!strict` places opt in via Workspace `UseNewLuauTypeSolver`, and `LuauTypeCheckMode` sets the place default. Type checking is edit-time only (zero runtime overhead)—always diagnose warnings against the solver actually active in the place.
- **Leaderstats rule:** Create the `leaderstats` `Folder` and its `IntValue`/`NumberValue`/`StringValue` children on the **server** in `Players.PlayerAdded`, and parent `stats` to `player` last.
- **No client trust:** Even simple remotes (shop purchase, door toggle) must send only an ID/intent (`"iron_sword"`), never prices, damage, or computed outcomes. Validate types, ranges, ownership, and state on the server.
- **Debounce & re-entrancy:** `.Touched` fires rapidly across multiple limb parts; track per-character cooldowns and disconnect when parts are destroyed.

## Studio Workflow and Verification Ladder

Treat a Roblox place as a living scene, not a blank codebase.

### Living-Place Rules

1. **Check sync ownership first.** If a Rojo `*.project.json` or package manager owns a subtree, edit the source files rather than making Studio-only edits that sync will overwrite.
2. **Reuse before creating.** Search remotes, modules, tags, and folders before adding new ones. Duplicate controllers double-bind input, save twice, or double-apply damage.
3. **Keep experiments isolated and remove them.** Guard any Studio-only test harness with `RunService:IsStudio()`, call the real production boundary instead of reimplementing it, and delete temporary debug parts, remotes, scripts, tags, Attributes, and prints before finishing.

### Studio MCP Tool Mapping

| Phase | Studio MCP Tools |
|---|---|
| Inspect & inventory | `search_game_tree`, `inspect_instance`, `script_search`, `script_grep` |
| Edit scripts & instances | `script_read`, `multi_edit`, `execute_luau` |
| Run & capture evidence | `start_stop_play`, `get_console_output`, `screen_capture`, `video_capture` |
| Interactive playtest | `character_navigation`, `user_keyboard_input`, `user_mouse_input` |

### Risk-Based Verification Ladder

Pick the lowest rungs that actually cover the change's risk; never claim a higher rung from lower-rung checks:

1. **Static:** JSON/Rojo configs parse; Luau types/diagnostics clean.
2. **Run / Play (`start_stop_play`):** Correct execution context, hierarchy, zero new server/client Output errors, happy path + cleanup.
3. **Lifecycle:** Death, Reset Character, rapid respawn, reopen/rejoin, streaming transitions.
4. **Server & Clients (2+ clients):** Remotes, ownership, targeted vs broadcast replication, simultaneous players, leave during async work.
5. **Device & Controller Emulators:** Portrait/landscape mobile safe insets, touch controls, gamepad focus navigation, console distance.
6. **Stress & Failure:** Malformed payloads, spam, empty/overflow data, disconnects.

### Evidence Classification

Record exact mode, client count, setup, observed server **and** client `get_console_output`, and pass/fail. Separate results honestly:
- **Executed:** Observed running in Studio with Output/capture evidence.
- **Statically checked:** Parsed, type-checked, or inspected without running.
- **Prepared, not run:** Harness or test plan ready for manual Studio run.
- **Unverified:** No check performed.

## Luau Language Compiler Limits and Tables

### Core Semantics, `const`, and Exact Compiler Limits

- **Truthiness & numbers:** Only `nil` and `false` are falsy (`0`, `""`, `{}` are truthy). `number` is float64 (exact integers up to `2^53 = 9,007,199,254,740,992`). `vector` is a native 3-float `Vector3` value type (zero heap allocation).
- **`const` (2026, verify Studio version):** Contextual keyword (`const MAX_SPEED = 32`, `const function f() end`) forbids binding reassignment (including `+=`), not table mutation—pair with `table.freeze`.
- **Use-before-definition & recursion:** Reading a local above its declaration compiles as a **global** (`nil` at runtime). `local function f` desugars to `local f; f = function...` (supports recursion); `local f = function()` resolves recursive `f` as a global. Forward-declare `local f: () -> (); f = function() ... end` (never `local function f`, which shadows and leaves upvalues `nil`).
- **Hard compiler limits (`Bytecode.h`):** **`200`** active locals/function, **`255`** registers/function, **`200`** upvalues/closure, and **`200,000`-char `Script.Source` cap** (exceeding throws `"Unable to assign property Source"`). Fix by splitting modules, grouping config into a table, wrapping blocks in `do ... end`, or passing parent locals explicitly.
- **Operators & control flow:** `%` takes sign of **divisor** (`-7 % 3 == 2`); `math.fmod(-7, 3) == -1`. `//` is floor division (`-7 // 2 == -4`, works per-component on vectors). Prefer `if c then a else b` over `a and b or c` (breaks when `b` is `false`/`nil`). No `goto`, no proper tail calls (convert deep recursion to explicit iterative stacks). Generalized iteration visits `1..#t` then hash part; mutating the current key (including `nil`) is safe, **adding new keys is undefined**.
- **Sandbox & de-opt:** No `io`, `package`, `loadfile`, `dofile`, or `__gc`. `getfenv`, `setfenv`, and `loadstring` mark the environment impure and **disable import + O2 inlining optimizations** even when only reading. Directives (`--!strict`, `--!native`, `--!nolint`) must precede all code.

### Closures, Upvalues, and `table` Library Gotchas

- **Loop scoping & closure caching:** `for` variables are fresh per iteration (closures capture distinct values). Closures with no upvalues or only immutable module-level upvalues are **cached** by Luau (`function() end == function() end` may be `true`)—never use anonymous functions as unique keys/tokens. Reassigned upvalues allocate mutable cells; guard before yields (`busy[player] = true`) and never capture `player.Character` once at script top.
- **Multiple returns:** Truncated to 1 value everywhere except the last position (`return pcall(f), extra` drops extra returns of `pcall`).
- **`table` methods:** `table.create(n, v?)`, `table.clear(t)` (retains capacity), `table.clone(t)` (shallow, keeps metatable, result is never frozen), `table.freeze(t)` (**shallow only**—write recursive `deepFreeze` for nested configs), `table.move(src, a, b, t, dst?)` (overlap-safe). Deprecated: `table.foreach`, `table.foreachi`, `table.getn`.
- **`table.sort` crash trap:** Uses unstable introsort; comparator **must** be a strict weak ordering (`comp(a, a) == false`). Using `<=` throws `invalid order function for sorting` **only when values tie**—always add a deterministic tie-breaker (`a.userId < b.userId`).
- **Boundary key conversion:** Non-string keys (`Player`, numeric `UserId`) break or stringify across remotes/DataStores—convert `{ [Player]: number }` to `{ [tostring(player.UserId)]: number }` at boundaries.

## RunContext Module Caching and Dependency Injection

### `RunContext`, Double-Run Trap, and Client Startup Order

- **`Script.RunContext` (`LocalScript` ignores it):** `Legacy (0)` (Workspace/ServerScriptService), `Server (1)` (runs on server even in `ReplicatedStorage`—avoid: source replicates to clients!), `Client (2)` (valid in `ReplicatedStorage`/`ReplicatedFirst`), `Plugin (3)`.
- **Double-run trap:** A `Script` with `RunContext = Client` inside `StarterPlayerScripts`, `StarterCharacterScripts`, `StarterGui`, or `StarterPack` runs **twice** (original + cloned copy). Rule: `LocalScript`s in Starter containers; `Client`-context `Script`s ONLY in `ReplicatedStorage`/`ReplicatedFirst`.
- **Client startup order:** (1) `ReplicatedFirst` loads & runs (must `WaitForChild` other services) -> (2) rest loads (`game.Loaded`/`game:IsLoaded()`) -> (3) `PlayerScripts` + `ReplicatedStorage` Client `Script`s run (`ReplicatedStorage` ready without `WaitForChild`) -> (4) character spawns -> (5) `StarterCharacterScripts` run.
- **Lifecycle:** `Enabled = false` drops yielded threads while active thread runs until yield/return; `Enabled = true` starts fresh (modules stay cached). `script.Parent = nil` **keeps script running**—must `Destroy()`. `ScreenGui.ResetOnSpawn` defaults `true` (set `false` for persistent UI). Plugins should edit source via `ScriptEditorService:UpdateSourceAsync`.

### Module Caching, Require-by-String, and Splitting Large Scripts

- **Per-VM caching:** Modules must return **exactly 1 non-nil value** and execute once per Luau VM (Server, each Client, **each Actor**, and Command Bar/plugins are separate VMs). To test edits in Edit mode/Command Bar, use **clone-require**: clone module, parent alongside original, `pcall(require, clone)`, destroy clone.
- **Require-by-string:** `./Utils` (`script.Parent`), `../Shared/Types`, `@self/Child` (`script`), `@game/ReplicatedStorage/...`. **Non-blocking** (throws if child hasn't replicated on client yet). Asset-ID `require(1234567)` is server-only and runs untrusted third-party code.
- **200,000-char `Source` cap:** Set an alarm at **`150,000` chars** (target `100–1,500` lines/module). When splitting a large module, pass non-reassigned parent locals as args (reassigned ones in a shared state table), and verify via clone-require deep diff + use-before-definition scan.
- **No top-level yields:** Yielding at module top level blocks all requirers and stalls client boot.

### Dependency Injection and DAG Container

- **DI ladder:** Direct `require` (pure utilities/frozen config) -> `Module.init(deps)` (most game services) -> `Module.new(deps)` (multi-instance/heavily tested) -> avoid global service locators.
- **Narrow structural interfaces:** Depend on `{ spend: ..., grant: ... }` instead of a 30-method `EconomyService`, and inject hidden world deps (`now: () -> number`, `Random.new(seed)`, narrow `Store` adapters) for instant headless unit tests.
- **DAG `Container`:** Register `(name, needs, factory)`, build topologically via DFS, freeze each service's `deps` table (prevents undeclared usage), and report the exact cycle path (`economy -> achievements -> economy`) instead of hanging on cyclic `require`. Still separate synchronous `build`/`init` from `task.spawn`-isolated `start`. Break real cycles with Signals, a 3rd shared module, or a late getter. Return `table.freeze(Module)` and never export mutable internal state tables.

## Strict Mode Generics Validators and Type Functions

### Solver Modes, Table Subtyping, and Refinements

- **Modes & New Type Solver:** `--!nocheck`, `--!nonstrict` (default), `--!strict`; place default `Workspace.LuauTypeCheckMode`. New Type Solver (semantic subtyping, GA Nov 2025, Beta toggle removed **7 Jan 2026**; controlled via `Workspace.UseNewLuauTypeSolver`). Pin one solver across the team. Convert shared foundation modules to `--!strict` first so nonstrict files don't leak `any` upward.
- **Special types:** `any` (unsafe opt-out), `unknown` (safe untrusted boundary—must narrow), `never` (empty/unreachable), `nil`. Variadic type syntax: `(...number) -> number`.
- **Tables & `read`/`write`:** Unannotated `{}` is **unsealed** (grows); annotated or returned tables are **sealed** (width subtyping accepts extra fields on pass, forbids adding fields). `read x: number` makes a property read-only and **covariant** (type-level only; pair with `table.freeze`).
- **Refinements:** Narrow via truthiness, `type`/`typeof`, singleton `==`, `not`, `assert`, `and`/`or`, and `IsA` (prefer `IsA` over `::` casts—it validates at runtime). **Yield gotcha:** Type refinements do NOT protect against runtime mutation across yields (`task.wait()` can let an Instance be destroyed—re-check `Parent`). `WaitForChild(name)` returns `Instance`; `WaitForChild(name, timeout)` returns `Instance?`.

### Generics, Variance, Exhaustive Unions, and Validators

- **Inference & empty tables:** Generics infer from **arguments**, not target annotations; always annotate empty tables (`local q: { number } = {}`). Default type params are supported (`type Box<T = number>`).
- **Invariance & no generic bounds:** Mutable arrays are **invariant** (`{ Sword }` is rejected where `{ Item }` is expected). Workarounds: pass a capability/projection callback (`totalValue<T>(items: { T }, valueOf: (T) -> number)`), or use read-only properties/indexers.
- **Generic classes (`RingBuffer<T>`):** `typeof(setmetatable(...))` cannot take type parameters. Export a method-only `RingBuffer<T>`, keep a private `Internal<T>` with fields, and confine one audited cast `(setmetatable(self, RingBuffer) :: any) :: RingBuffer<T>` inside `.new<T>`.
- **Exhaustive tagged unions:** Narrow inline on a discriminant (`kind`) and close with `else local unreachable: never = e; return unreachable end` so adding a variant becomes a compile error.
- **Typed runtime validators (`Check<T> = (unknown) -> (T?, string?)`):** Build composable `V.number(min, max)` (checks `NaN` + range), `V.integer`, `V.stringOf(maxLen)` (bytes + `utf8.len`), `V.oneOf` (annotate explicitly so literal unions don't widen to `string`), `V.instanceOf`, and `V.array(item, maxCount)` (checks dense `count == #t`, caps before `table.create`, returns a fresh copy to strip extra keys).
- **Type functions (new solver):** Builtins `keyof<T>`, `index<T, K>`; user-defined `type function Readonly(t)` / `Pick(t, keys)` via `types` (`singleton`, `unionof`, `newtable`, `properties`, `setreadproperty`). Sandbox allows only `types`, `math`, `table`, `string`, `bit32`, `utf8`, `buffer` (no Roblox APIs); export resulting type aliases rather than `export type function`.

## Attributes CollectionService and Metatable OOP

### Instances, Lookup Collisions, and Attributes Spec

- **`Clone()` & `Destroy()`:** `Clone()` skips `Archivable = false` instances (`nil` for root) and copies Attributes/Tags. Destroyed instances stay readable while referenced—check `inst.Parent ~= nil` or `inst:IsDescendantOf(game)`. `QueryDescendants(selector)` (2026) supports CSS-like queries; `GetDebugId()` is not stable across sessions.
- **Name collision trap:** `Instance.Name` max `100` chars. Dot access collides with properties (`Size`, `Parent`). **Measured bug:** an animation clip named `Origin` placed beside a `RemoteEvent` named `Origin` broke weapon damage silently -> separate folders + `IsA` check on every lookup.
- **Attributes exact spec:** **15 supported types** (`string`, `boolean`, `number`, `UDim`, `UDim2`, `BrickColor`, `Color3`, `Vector2`, `Vector3`, `CFrame`, `NumberSequence`, `ColorSequence`, `NumberRange`, `Rect`, `Font`; tables/Instances/functions throw). Names: alphanumeric + `.-/_`, no spaces, `<= 100` chars, **cannot start with `RBX`**. Cross-channel ordering (attribute + `RemoteEvent`) is not guaranteed.
- **Player attribute fan-out trap (measured):** Large JSON attributes on `Player` replicate to **every** client on every write, causing severe lag. Store owner-only attributes on a container inside `PlayerGui` (replicates to owner only), mirror locally if needed, and slow periodic resyncs (`5 s -> 30 s`).

### `CollectionService` Patterns and 2026 `CreateCollection`

- **API & deprecations:** `GetTagged(tag)` returns unordered instances currently **in DataModel** (`Parent = nil` excluded). Deprecated: `GetCollection`, `ItemAdded`, `ItemRemoved`. Keep tag names in a `table.freeze` registry so typos don't silently return `{}`.
- **Idempotent yielding binder:** Connect `GetInstanceRemovedSignal` and `GetInstanceAddedSignal` **before** iterating `GetTagged` (wrap setup in `task.spawn`). Reserve `active[inst] = false` before `pcall(setup, inst)` and re-check `active[inst] == nil` after any yield (invoke returned cleanup immediately if removed mid-setup).
- **Ordering & streaming:** **Set attributes BEFORE `AddTag`** on server so client binders see attributes immediately. Server tag edits overwrite all client-local tags. Stream-out fires `Removed`; stream-in drops client-local tags/attributes and re-fires `Added`—store client state in tables keyed by a stable ID attribute. Tag parent `Model`s (40 lava models, not 5,000 child parts) and drive them from **one shared `RunService` loop**.
- **2026 `CollectionService:CreateCollection(query, root?)` (verify Studio version):** Live CSS-like selector (`ClassName`, `#Name`, `.Tag`, `[Prop = val]`, `[$Attr]`, `>`, `>>`, `:has`, `:not`; default `Workspace`) with `OnAdded`/`OnRemoved`/`OnTouched`/`OnHeartbeat`/`OnPreRender`/`OnPropertyChanged`/`OnAttributeChanged`, `Enabled`, `ForEach`, `Destroy()`.

### Metatable OOP: When and When Not

- **4 styles:** (1) Metatable class (shared methods + resource `Destroy`, stays on one side of network/save), (2) Closure object (true privacy via sandbox, allocates closures/upvalues per instance—fine for 20 UI panels, bad for 5,000 projectiles), (3) Plain data + module functions (serializable, strict-typed, hot-reload friendly), (4) SoA / ECS (thousands of homogeneous entities). Singletons = plain modules, never classes. Max **1 level** of inheritance; prefer frozen data tables with hook functions (`def.onDeath`).
- **Metamethod traps:** `__index` functions defeat inline caching and cannot yield. Empty `__newindex` proxies break `#proxy`, `next`, `table.insert/sort/concat`, `table.clone`, and miss nested writes (`proxy.stats.hp = 5`)—use explicit setters and `table.freeze`. `__eq` only fires when **both** operands are tables and dictionary keys still use identity. Re-requiring a cloned/edited class creates a new metatable (`getmetatable(obj) == Class` becomes `false`)—use a `kind` string for runtime identity.

## Deferred Signals Signal Library and Custom Schedulers

### `Workspace.SignalBehavior = Deferred` and `task` Exact Semantics

- **Signal rules:** `GetPropertyChangedSignal`/`GetAttributeChangedSignal` return the same signal per name. `ValueBase.Changed` passes the **new value**. **Physics gotcha:** physics updates to `BasePart.Position`/`CFrame` do **not** fire `GetPropertyChangedSignal`—poll in `RunService`. `Destroy()` disconnects signals on the instance/descendants; `Parent = nil` does **not**.
- **Deferred semantics:** Resumption points = input, `PreRender`, `PreAnimation`, `PreSimulation`, `PostSimulation`, `Heartbeat`, `task.wait/spawn/delay`, `BindToClose`. Gotchas: (1) mutations inside handlers are invisible on the line after `Fire()`; (2) `Destroying`/`AncestryChanged` run **after** destroy/reparent; (3) `Disconnect()` drops queued invocations, **but** destroying an instance still runs queued handlers—validate state at handler top; (4) use `:Once()` to prevent multi-fire before manual disconnect; (5) re-entrancy depth cap = **`10`**.
- **`task` library:** `task.spawn` runs **immediately** up to first yield (unlike legacy `spawn`, which deferred—use `task.defer` if code relied on deferral). `task.defer` coalesces work to end of current resumption cycle. `task.wait(s?)` resumes on the first `Heartbeat` after `s` (`~16.7 ms` min at 60 FPS, unthrottled). `task.cancel(t)` **throws** on the currently running or `"normal"` thread.
- **Coroutines & double-resume:** **2026 `coroutine.finally(co, cb)`** (verify Studio version) fires LIFO on `"finished"`/`"error"`/`"cancelled"`. **Never** call `coroutine.resume` on a thread yielded by the engine (`task.wait`, `WaitForChild`, web calls)—only resume threads you yielded with `coroutine.yield()` via `task.spawn(thread, ...)`. Non-yieldable contexts (`coroutine.isyieldable()`): metamethods, `table.sort`, `string.gsub` (`pcall`/`xpcall` ARE yieldable).

### Production Signal Library (Pooled Runner Threads + CoW)

Hot signals calling `task.spawn(fn, ...)` create hundreds of threads/s. Pool idle coroutine runners (`MAX_IDLE_RUNNERS = 16`) with copy-on-write handler arrays (`Connect`/`Disconnect` clone array; `Fire` snapshots reference with zero alloc and checks `conn.Connected` before invoking):

```lua
local idleRunners: { thread } = {}
local MAX_IDLE_RUNNERS = 16
local function serve(fn: (...any) -> (), ...: any) fn(...) end
local function runnerBody(fn: (...any) -> (), ...: any)
	serve(fn, ...)
	while #idleRunners < MAX_IDLE_RUNNERS do
		table.insert(idleRunners, coroutine.running())
		serve(coroutine.yield())
	end
end
-- Dispatch: task.spawn(table.remove(idleRunners) or coroutine.create(runnerBody), fn, ...)
```

- In deferred mode, wrap `task.defer(function(...) if conn.Connected then conn._fn(...) end end, ...)` so disconnect between `Fire` and resumption cancels execution.
- `WaitFor(timeout)` returns `(boolean, T...)` using a `finished` guard that cancels the losing timer/connection. Observable `Value<T>` guards `NaN` (`new == old or (new ~= new and old ~= old)`). Cleanup `Bag` swaps `self._tasks = {}` first and cleans in reverse order (`#tasks, 1, -1`).

### Custom Schedulers: `TimerQueue`, Budgeted `Jobs`, and `Scope`

- **Binary min-heap `TimerQueue`:** Use for hundreds+ timers, pausable/scaled clocks (`setScale(0)`), owner-scoped bulk cancel, and fake-clock unit tests. `O(log n)` push/pop, `O(1)` lazy cancel (`handle.cancelled = true`), compact when `#heap > 64 and live < #heap // 4`, `seq` FIFO tie-breaker, `ran > 5000` safety valve against 0-delay loops, non-yielding inline `pcall` callbacks.
- **Budgeted cooperative `Jobs`:** `BUDGET = 0.002` s (`2 ms`) with unique `YIELD_TOKEN = newproxy(false)`. Jobs call `Jobs.checkpoint()` (yields `YIELD_TOKEN` when `os.clock() >= deadline`). If `coroutine.resume` returns anything other than `YIELD_TOKEN`, the job yielded through the engine—**drop it immediately** and warn to prevent double-resume corruption.
- **Structured `Scope`:** Track spawned/delayed threads per character and cancel on `Died`/`CharacterRemoving`, skipping `t == coroutine.running()` or `"dead"`.

## Error Handling Retries Promises and Telemetry

### `pcall`, `xpcall`, `AppError`, and Boundary Policies

- **`pcall` blind spots:** `pcall` runs in the current thread and does **NOT** catch errors in `task.spawn`/`defer`/`delay`, event callbacks, or `coroutine.resume` (returns `false, err`, silent if unchecked). Avoid closure allocation via method form `pcall(store.GetAsync, store, key)`. `assert(v, msg)` evaluates `msg` **eagerly**—avoid expensive string building in hot paths.
- **`xpcall` trace handler:** Runs **before stack unwind**, capturing the true site with `debug.traceback(tostring(err), 2)`. Keep the handler tiny, non-yielding, and error-free. Rethrow cleanly with `error(err, 0)` (no stacked `Script:line:` prefixes).
- **Structured `AppError`:** `{ code, message?, retryable, cause?, trace? }` with `__tostring` metatable (otherwise `ScriptContext.Error` prints `table: 0x...`); convert to plain table before crossing remotes/DataStores. Use discriminated `Result` unions (`{ ok: true, ... } | { ok: false, reason: ... }`) for expected domain failures; reserve exceptions for bugs and infrastructure errors.
- **Boundary rules:**
  - *Bootstrap:* Core systems (data, purchases, combat) fail fast; optional systems isolate via `xpcall`. Failed `require` caches its error permanently.
  - *`RemoteFunction.OnServerInvoke`:* Outer `pcall` returning fixed `{ ok = false, code = "ServerError" }` (never leak server paths/traces). Aggregate rejected payloads—never `warn` per bad packet.
  - *Per-entity loop quarantine:* Iterate backwards (`#entities, 1, -1`), `pcall(e.update, e, dt)`, count `strikes[e]`; at `MAX_STRIKES = 3`, remove and `pcall(e.destroy, e)`.
- **Error fingerprinting:** Normalize numbers (`%d+%.?%d*` -> `#`), hex (`0x%x+` -> `0x?`), quoted strings (`"[^"]*"` -> `"?"`), cap `200` chars, warn once per key, flush counts periodically, and route `ScriptContext.Error` into the same reporter.

### Retries, Circuit Breakers, and Promises

- **Fallible web-backed APIs:** `DataStoreService`, `MemoryStoreService`, `HttpService`, `MarketplaceService`, `Players:*Async`, `TeleportService`, `BadgeService`, `GroupService`, `PolicyService`, `TextService:FilterStringAsync`, `ContentProvider:PreloadAsync`, `InsertService:LoadAsset`.
- **Exponential backoff + full jitter:** Default `attempts = 5`, `baseDelay = 0.5 s`, `maxDelay = 8 s`, `cap = math.min(maxDelay, base * 2^(attempt - 1))`, wait `rng:NextNumber(0, cap)`. Provide `retryIf(err)` to skip permanent errors (bad args, value too large, `403`), re-check preconditions (player still in game) after every wait, fit inside `BindToClose`'s `30 s` ceiling, and ensure writes are idempotent (`UpdateAsync`).
- **Circuit breaker:** Track consecutive failures; open until `os.clock() + cooldown` once `>= threshold`; reset on success.
- **Promises (`evaera/roblox-lua-promise`):** Ideal for `Promise.all`, `allSettled`, `race`, `:timeout`, `Promise.fromEvent`, `Promise.retryWithDelay`. **Critical traps:** (1) `:cancel()` and `:timeout()` do **NOT** abort in-flight engine calls (writes must be idempotent); (2) put cleanup in `:finally()`, **never** only in `onCancel` (leaks on normal resolve); (3) always `return` inner Promises from `:andThen`; (4) register `Promise.onUnhandledRejection`; (5) never burst 200 DataStore reads in `Promise.all` or allocate Promises in hot loops.

## Strings Patterns UTF-8 and TextService Filtering

### Strings, Lua Patterns, UTF-8, and Escaping

- **Byte vs UTF-8:** `#s` counts **bytes** (ASCII `1 B`, Latin accents `2 B`, CJK `3 B`, emoji `4 B+`). Use `utf8.len(s)` (returns code points or `nil, pos` on invalid UTF-8) and `utf8.offset(s, maxChars + 1)` to truncate player names safely—never `string.sub` blindly. Count code points for UI limits and bytes for storage budgets. Prefer `string.upper(s)` over `s:upper()` (builtin fastcall).
- **`string.split` & `string.format`:** `string.split(s, sep?)` defaults to `","`, is plain text, and preserves empty slices (`"a,,b"` -> `{"a","","b"}`). In `string.format`, `%*` formats any type via `tostring`; **`%d` errors on fractional numbers** (floor/round first). Never display raw `tostring` of computed floats (`0.1 + 0.2`). Use `os.date("!%Y-%m-%d %H:%M", os.time())` (`!` = UTC) or client `DateTime.now():FormatLocalTime("LLL", locale)`.
- **Lua patterns (NOT regex):** No `a|b`, no `{n,m}`, lazy quantifier is `-`, character classes (`%a %d %w`) are **ASCII-only**. Magic chars: `^ $ ( ) % . [ ] * + - ?` (escape with `text:gsub("[%^%$%(%)%%%.%[%]%*%+%-%?]", "%%%0")`). **Always pass `plain = true`** (`string.find(s, text, 1, true)`) for user searches (stops crafted pattern CPU abuse). `string.gsub` returns **2 values** (wrap `(string.gsub(...))`); escape `%` as `%%` in replacement strings; `gsub` callbacks cannot yield.
- **Traps & performance:** `tonumber("inf")`/`"nan"` may parse—verify finite. `endsWith` must guard `suffix == ""` (`string.sub(s, -0)` returns whole string). Escape `< > & " '` -> `&lt; &gt; &amp; &quot; &apos;` on any dynamic text in `RichText = true` labels. Avoid O(n²) `..` in loops (`table.create` + `table.concat`), format only on change, and send raw numbers (not formatted strings) over remotes.

### `TextService` Non-Chat Filtering Pipeline

Any displayed text not fully developer-authored (pet names, signs, guild names, plot titles, mail, external API text, DataStore-loaded user text) MUST be filtered on the **server** via `TextService:FilterStringAsync` (chat MUST use `TextChatService`).

1. **`TextService:FilterStringAsync(text, fromUserId, textContext)`** (server-only, yields, wrap in `pcall`): Call **once per submission**; do **not** retry in a loop (retries internally); never filter per keystroke. **Throws if `fromUserId` is not currently in the server.** Pass `Enum.TextFilterContext.PublicChat` for public text (`PrivateChat` is default).
2. **Audience getters on `TextFilterResult`:**
   - `GetNonChatStringForBroadcastAsync()`: strictest; signs, boards, guilds, overhead pet names; stays valid for all users even after the author leaves (safe default).
   - `GetNonChatStringForUserAsync(toUserId)`: single-viewer age-filtered result—**never** show to another player.
   - **`GetChatForUserAsync(toUserId)` is DEPRECATED and returns `""`!**
- **Store raw, filter on show:** Persist **raw string + author `UserId`** in DataStore (never store filtered strings—rules change and per-viewer results differ) and keep raw text in server-only tables, never replicated attributes. Cache broadcast results per session and per-viewer results by `(author, viewer)` (evict on leave).
- **Fail closed & validate:** On failure or offline author, display a neutral placeholder (`"..."`, species name)—**never** raw text. Validate `utf8.len` (`1..MAX_CHARS`), ownership, and per-player cooldown (`~10 s`) **before** yielding, re-check `sign.Parent` and `player.Parent` after yielding, and test filtering in a **published private server** (Studio filtering is looser; cited limit ~`1,000` req/min/server).

## Buffers Binary Codecs and Cross-Boundary Serialization

### `buffer` API, Quantization, and `EncodingService`

- **`buffer` rules:** `buffer.create(size)` (zero-filled, max **`1 GiB = 1,073,741,824` bytes**), `fromstring`, `tostring`, `len`, `read/write` (`i8/u8/i16/u16/i32/u32`, `f32/f64`, `string`, `bits` `0..32`), overlap-safe `copy`, `fill`. **0-based byte offsets** (bit offsets for `readbits`/`writebits`), **little-endian**, no auto-grow (OOB throws). Integer writes wrap/truncate (`writeu8(..., 300)` writes `44`)—clamp and round first. `f32` has ~7 sig digits (never `==` round-tripped floats).
- **Growable writer & quantization:** Double capacity (`while cap < need do cap *= 2 end`), `buffer.copy`, trim in `finish()`. Put a **version byte at offset 0**. Quantize only on output (re-quantizing every tick accumulates drift): `4096`-stud coords at `1/8` stud fit `3 x i16 = 6 B`; yaw fits `u8` (`1.4°`) or `u16` (`0.0055°`); LEB128 varint encodes 7 bits/byte + high continuation bit (`1–5 B`). Measured binary animation clips: `0.03°` / `0.002` studs error, `19–235 KB`/creature (`1.6 MB` full roster).
- **Boundary rules:** Remotes/Bindables copy buffers; a `buffer` **cannot** be shared across Actors; Attributes don't support buffers; base64-encode for JSON/DataStores/Attributes (avoid huge base64 attributes > few hundred KB—slows Studio Properties).
- **`EncodingService`:** `Base64Encode`/`Base64Decode` (`4/3` size growth; decode throws on invalid), `CompressBuffer`/`DecompressBuffer` (`Enum.CompressionAlgorithm.Zstd`, levels `-7..22`, default `1`), `ComputeBufferHash`/`ComputeStringHash` (`Md5`, `Sha1`, `Sha256`, `Blake2b`, `Blake3`—for change detection, not passwords).
- **Perf:** `10,000` f32 triples = `120 KB` in 1 GC-untraced object; `--!native` compiles buffer ops to direct memory access. Only beats tables on batched volume, not a single `Vector3`.

### Cross-Boundary Limits, JSON Traps, and Schema-Driven `Codec<T>`

| Channel | Format | Hard Limit |
|---|---|---|
| `DataStore` | JSON | `4,194,304` chars/key (`4 MB`; warn at `50%`) |
| `UnreliableRemoteEvent` | Engine binary | `> 1,000` bytes dropped |
| `MessagingService` | JSON-like | `1 KB`/message |
| `MemoryStore` | JSON-like | `32 KB`/value |

- **Safe table subset:** Every table is EITHER a dense array (`1..n`, no `nil` holes) OR a string-keyed record (never mixed); values = finite `number`, `string`, `boolean`, safe nested tables; no metatables/functions/threads/Instances (unseen/streamed Instances arrive as `nil`—send stable IDs).
- **JSON & numeric traps:** `{}` encodes as `[]`; sparse arrays or numeric `UserId` keys turn into strings or truncate (**always `tostring(userId)`**); currency in `f32` stalls at `2^24 = 16.77M`; `os.time()` fits `u32` until 2106, `UnixTimestampMillis` requires `f64`.
- **Hybrid profile size math (`2,000` items):** JSON records `120 KB` -> positional arrays `[12,3,1200,0]` `30 KB` -> binary `16 KB` (base64 `~21.3 KB`). Keep small currencies/flags readable JSON; pack only huge collections in `{ fmt = "b1z", data = "..." }`.
- **Schema-driven `Codec<T>` (`size`, `write`, `read`):** Single descriptor prevents encode/decode drift, pre-computes exact `size` (1 `buffer.create`), caps `Codec.array(item, maxCount)` **before** `table.create` (stops 12-byte remote allocating `65,535` slots), rejects **trailing bytes**, and uses append-only frozen ID tables.
- **Rolling-update safety:** If `raw.Schema > CURRENT_SCHEMA`, mark session `readOnly = true` (refuse to save!) or kick; mutate loaded tables in place to preserve unknown fields; ship readers 1 release before writers.

## Luau Benchmarks Native Codegen and GC Memory Model

### Honest Benchmarking and VM Micro-Patterns

- **Benchmark harness:** Run in Server Run mode, calibrate to `~20 ms`/round, write output to a module-level `sink` (blocks O2 dead-code elimination), run **`7` rounds** with `task.wait()` between, report **median** (spread `> 30%` = noisy), track `gcinfo()` KB delta, alternate A/B order, test `--!native` on/off, and remove breakpoints.
- **Frame-budget math:** `cost_per_frame = cost_per_item * items * rate_hz / fps` (measured: 25-bone rig pose `~22 µs` -> 30 rigs @ 60 Hz = `0.66 ms`, distance LOD halves to `0.36 ms`; 200 enemies x 20 players @ 4 Hz staggered = `0.27 ms` vs `4 ms` @ 60 Hz).
- **VM facts (`luau.org`):** `for k, v in t`, `pairs`, `ipairs`, `next` are tied; `table.create(n)` + `t[i] = v` fastest known-size fill; uniform table literals `{ a = 1, b = 2 }` enable inline caching; `obj:Method()` has a fast path (no need to cache methods/math imports), **except** `string.byte(s, i)` beats `s:byte(i)` (builtin fastcall). Pass `task.defer(enemy.think, enemy)` instead of wrapper closures. `Vector3` is inline (0 alloc); `CFrame` allocates userdata per op—compute in `Vector3`, build `CFrame` once.
- **Structural wins:** Time-sliced `O(1)` `head/tail` queue (`1 ms` budget; avoids `table.remove(q, 1)` shifting `12.5M` elements on 5,000 jobs); zero-alloc `Ring<T>`; `CELL = 32` spatial hash keyed by `Vector3` with `table.clear` + `out` param (prevents scratch-table aliasing).

### Native Codegen (`--!native` / `@native`)

- Documented for **server-side scripts** (`@native` applies only to that function, not nested functions). Ideal for pure math/table/`buffer` loops (`1.5x` to several x speedup); poor for engine-API-bound or run-once code.
- **Rules:** Annotate parameter types—especially **`Vector3`** (otherwise compiler inserts table checks). Avoid `getfenv`/`setfenv`, non-numeric args, and breakpoints (breakpoints disable native).
- **Hard limits & diagnostics:** Per-game total native memory limit (`"Memory allocation limit reached for native code generation"`), **`64K` instructions/code block**, **`32K` internal blocks/function**, **`1M` instructions/script**. Inspect native budget with `debug.dumpcodesize()` in Server Command Bar, `<native>` in Script Profiler, and `[native]` in Dev Console heap view.

### Luau Garbage Collection and Memory Model

- **Inline vs Heap:** Inline (0 alloc): `nil`, `boolean`, `number`, `vector` (`Vector3`). Heap-allocated: `string` (interned), `table`, uncached `function`, `thread` (plus full stack), `buffer` (bytes untraced by GC), `userdata` (`Instance`, `CFrame`, `Color3`, `RBXScriptConnection`).
- **Sticky table capacity:** `table.clear(t)` and deleting keys **never shrink** capacity—drop references (`bigIndex = nil`) after one-off spikes. `__mode = "ks"` allows shrinking, but resizing mid-iteration can miss keys.
- **Incremental collector (NOT generational):** Mark -> Atomic -> **16 KB paged Sweep** (saves `16 B`/object on 64-bit). Sawtooth graph: **rising troughs = leak**, **tall/fast teeth = churn**. Cannot force full GC; read heap KB via `gcinfo()`.
- **Missing Lua features & leak traps:** **No `__gc` finalizers** (explicit cleanup mandatory). **No ephemerons:** in `__mode = "k"` tables, if the value references the key (directly or via upvalue), neither is ever collected! Never rely on weak tables for `Instance` cleanup (two lifetimes)—remove explicitly on `Destroying`/`PlayerRemoving`. Clear one-time captured upvalues (`bigData = nil`) inside closures. Use `debug.setmemorycategory(name)` / `debug.resetmemorycategory()` to attribute `LuaHeap` by system.

## Parallel Luau Actors and SharedTable

### Actor VM Isolation and Thread-Safety Levels

- Each `Actor` (inherits `Model`) owns an isolated Luau VM. Scripts inside the **same** Actor run serially; parallelism requires **many Actors** (Docs cite **`64` Actors on a 4-core target** for load-balanced raycasts).
- Prefer `signal:ConnectParallel(fn)` and `actor:BindToMessageParallel(topic, fn)` over `Connect` + `task.desynchronize()`. Calling `desynchronize`/`synchronize` outside an Actor errors. **`require` is forbidden in parallel**—require modules in serial at startup. `task.spawn`/`defer`/`delay`/`wait` inherit the current phase.
- **4 safety levels:** `Unsafe` (default if untagged), `Read Parallel` (reads/spatial queries like `Raycast`, `Blockcast`, `GetPartBoundsInBox`), `Local Safe` (read/write inside owning Actor), `Safe`. Creating, parenting, destroying, or writing Instances requires `task.synchronize()`.
- **Isolation pitfalls:** ModuleScripts are NOT shared across Actors (`64` Actors requiring a large config = `64` copies in RAM). `script:GetActor()` returns `nil` inside a `ReplicatedStorage` ModuleScript even when required by an Actor (must be descendant of Actor). `buffer`s cannot be shared across Actors. `actor:SendMessage(topic, ...)` is async and **deep-copies** args (no functions; pass IDs, never huge tables; never crosses network).

### `SharedTable` and Worker Pool Pattern

- **`SharedTable`:** Cross-Actor without copying; atomic per-op. Keys = strings or non-neg ints `< 2^32`; values = primitives, `SharedTable`, serializable datatypes (no functions or `Instance` keys). Share via `SharedTableRegistry:GetSharedTable(name)` or `SendMessage`.
- **Atomic operations:** `SharedTable.increment(st, key, delta)` (returns old value; much faster than `update`), `SharedTable.update(st, key, fn)` (`fn` **must be pure**—retries under contention), `clone(st, deep?)` (shallow = atomic snapshot), `cloneAndFreeze`, `isFrozen`, `size`, `clear`. Never write `st.k = st.k + 1` (race). Copy hot fields into locals at job start (`SharedTable` reads are slower than plain tables).
- **Worker pool & determinism:** Clone a disabled template `Script` into N Actors (`worker.Enabled = true`, parent to Actor, Actor to `ServerScriptService`), slice work via `table.move` + `SendMessage`, write results to `SharedTable`, and resolve conflicts deterministically (e.g. lowest ID wins, re-check `Parent`) in the serial phase. Parallel work must still finish within the frame budget.

## Luau Tables Strings and Time Recipes

Copy-paste `--!strict` Luau helpers covering common runtime pitfalls:

- **Cycle-safe `deepCopy<T>(value, seen?)`:** Memoize `visited[value] = out` before recursing keys/values so cycles and shared refs don't stack-overflow. Use `table.clone` for fast 1-level copies (cloning a frozen table yields a mutable copy).
- **Recursive `deepFreeze<T>(t)`:** Check `not table.isfrozen(t)`, recurse nested table values, then call `table.freeze(t)` for config modules.
- **Fair Fisher-Yates `shuffle<T>(list, rng)`:** Loop `for i = #list, 2, -1` swapping `list[i]` with `list[rng:NextInteger(1, i)]` (or `Random:Shuffle`). Never pass random comparators to `table.sort`.
- **Single-source `pickWeighted(entries, rng)`:** Sum weights, roll `rng:NextNumber() * total`, subtract until `< 0`, fallback `entries[#entries].id`; compute disclosed UI odds from the exact same table.
- **Safe removal during iteration:** Order-preserving backwards loop (`for i = #list, 1, -1` with `table.remove`) or `O(1)` order-agnostic `swapRemove` (`list[i] = list[last]; list[last] = nil`). Dictionary emptiness: `next(t) == nil` (`O(1)`).
- **Compact formatting:**
  - `abbreviate(n)` truncates via `math.floor(n * 100) / 100` + single-return `gsub("%.?0+$", "")` so boundary values never print `"1000K"` (for `> 2^53` use Big number formatting in `Roblox Game Math reference`).
  - `commas(n)`: `s:reverse():gsub("(%d%d%d)", "%1,"):reverse()` stripping leading `,` (English-only).
  - `formatDuration(seconds)`: `s = math.max(0, math.floor(seconds))`, `h = s // 3600`, `m = (s % 3600) // 60`, `sec = s % 60` (`math.ceil` for countdowns so `0:00` appears only at expiry).
  - `trim(s) = (s:gsub("^%s+", ""):gsub("%s+$", ""))`; `words(s)` via `s:gmatch("%S+")`.
- **Clock selection & UTC daily reset:**
  - `os.clock()` = benchmarks & server-only cooldowns (never persist); `workspace:GetServerTimeNow()` = synced client/server countdowns; `os.time()` / `DateTime.now()` = UTC wall-clock saved timestamps (never trust client `os.time()`).
  - `const DAY = 86400`: `dayIndex(u) = u // DAY`, `secondsUntilNextReset(u) = DAY - (u % DAY)`, `canClaim = lastDay == nil or dayIndex(now) > lastDay`, streak continues iff `dayIndex(now) == lastDay + 1`.

## Destroying Deferred Semantics BulkMoveTo and FindFirstChild

- **`Instance.Destroying` under Deferred signals:** Under `Immediate` signal behavior `Destroying` fires before teardown, **but under `Deferred` events (mandatory with Server Authority) handlers execute after destruction**. Clear per-character tables on `AncestryChanged`/`Destroying`. Because `Instance:Destroy()` is **idempotent**, calling it cleanly from both `Destroying` and manual teardown handlers is safe.
- **`Workspace:BulkMoveTo(partList, cframeList, eventMode)`:** Both arrays must have identical lengths; worth using from tens of moving parts upward (e.g., client foliage sway near the camera at `30 Hz`, static far away). **Streaming gotcha:** Under `StreamingEnabled`, parts in a client bulk list can stream out and break or bloat updates—track streamed-in residency via `CollectionService` signals or `AncestryChanged`.
- **`FindFirstChild` pitfalls:** Always use `:FindFirstChild("Size")` instead of dot indexing when a child can collide with an Instance property name (`Size is not a valid member` / returns property). Disable Studio's auto-increment naming preference so duplicated instances do not silently shift names and break lookups. **GLB import gotcha:** Roblox imports every `.glb` file as a top-level `Model` named `"Scene"`—rename immediately after import and never rely on `FindFirstChild("Scene")`.

## RunService Phases Metatables and Parallel Luau

### `RunService` Frame Phases (`PreRender`, `PreSimulation`, `Heartbeat`)

Put every per-frame job in the phase that owns it:

| Phase | Timing | Belongs Here | Never Put Here |
| --- | --- | --- | --- |
| `PreRender` (client) | Before rendering | Lightweight visual-only simulation (cloth/ropes, camera at `RenderPriority.Camera` using `1 - exp(-k * dt)`) | Heavy gameplay work, procedural `Motor6D.Transform` writes (overwritten by animation step) |
| `PreSimulation` | Before physics (after animation evaluates) | Control inputs, physics forces, and procedural animated joint `Transform` writes | Reading `Part.CFrame` or `Part0.CFrame` for FK chains (still holds last frame's value) |
| `Heartbeat` | After physics (also runs in Studio Edit mode) | Post-physics game logic, timers, plugin edit-mode loops | Camera updates (causes judder), animated joint `Transform` writes |

Always disconnect per-character `Heartbeat` connections on death or `CharacterRemoving`, and clear per-player tables on `PlayerRemoving`.

### Fixed Timestep Accumulator

Stepping simulation logic with raw variable frame `dt` produces divergent results at 30 FPS vs 60 FPS (and Roblox's physics engine does not give you a deterministic fixed-step loop for custom 2D/kinematic sims). Advance by a constant `FIXED_DT` (e.g., `1 / 60`) with a frame-delta clamp, a max-steps-per-frame spiral guard, and an interpolation alpha for rendering:

```lua
--!strict
local FIXED_DT = 1 / 60
local MAX_FRAME_DT = 0.25
local MAX_STEPS = 4
local accumulator = 0

local function onStep(frameDt: number)
	accumulator += math.min(frameDt, MAX_FRAME_DT)
	local steps = 0
	while accumulator >= FIXED_DT and steps < MAX_STEPS do
		stepSimulation(FIXED_DT)
		accumulator -= FIXED_DT
		steps += 1
	end
	local alpha = accumulator / FIXED_DT
	renderInterpolated(alpha)
end
```

For kinematic ships and moving platforms, anchor the model and move it via `PivotTo` on a fixed timestep on the server while clients interpolate smoothly.

### Metatables Across Serialization and Signal Boundaries

Metatables customize indexing, arithmetic, comparison, calls, and iteration for Luau OOP classes, but **metatables are stripped across every engine boundary**:
- **`DataStoreService` saves** and **`RemoteEvent`/`RemoteFunction` sends** drop metatables and cannot serialize functions, `Instance`s, `NaN`, or `math.huge`.
- **`BindableEvent` copies table arguments**, stripping metatables, dropping functions, and breaking mixed-key tables.
- Pass plain validated data tables across saves, remotes, and bindables, and reconstruct class wrappers on the receiving side. Run a pre-save validation pass rejecting `NaN`, `±math.huge`, functions, metatables, and `Instance`s.

### Parallel Luau (`Actor`s)

Scripts parented under `Actor` instances can execute independent CPU-heavy work (noise generation, voxel arrays, spatial math) across worker threads with `task.desynchronize()`.
- **Synchronize before DataModel writes:** Call `task.synchronize()` before writing to the DataModel or calling `Terrain:WriteVoxels`—DataModel mutation is strictly serial.
- **Profile first:** Fix algorithmic waste and update frequency in the MicroProfiler before introducing `Actor` boundaries or `--!native`.

## RunService Script Strict Types Vector3 WaitForChild and Text Filtering

### `RunService` and `Script` Execution Rules

- **`RunService` (`NotReplicated`):** Every machine runs its own frame loop. In Studio, pressing **Pause** does not freeze every `RunService` event—know which events still fire while paused. Always keep per-frame connections disconnectable, guard Studio plugin UI creation with `RunService:IsEdit()`, and gate test/fuzz harnesses with location + `RunService:IsStudio()` + no remote trigger.
- **`Script` boundaries:**
  - `Script.Source` is protected—live game scripts cannot read or write it.
  - A `LocalScript` inside `Workspace` or `ReplicatedStorage` does nothing (use Starter containers or a `RunContext = Client` `Script` in `ReplicatedStorage`). Conversely, placing a `RunContext = Client` `Script` inside a Starter container runs client code **twice**.
  - Prefer one entry `Script` per side calling module `init()` / `start()` methods, and pick one file-sync naming convention (Rojo or Studio Script Sync) per repository.

### `Strict Type Checking`

- `--!strict` forces nil-narrowing on optional returns (`FindFirstChild`, casts) and catches typos before human review, though it never replaces runtime validation at client-server trust boundaries.
- Enforce type checking in CI (`luau-lsp`) so type errors cannot accumulate silently. Projects migrating from the new type solver beta were instructed to set `UseNewLuauTypeSolver` explicitly from `Default` to `Enabled`.

### `Vector3` Performance, Precision, and Serialization

- `Vector3` is a native Luau value type: vector arithmetic allocates **zero** GC heap objects.
- **Float32 precision trap:** `Vector3` and `CFrame` store 32-bit floats—never pack timestamps, `UserId`s, or large counters into `Vector3`/`CFrame` components.
- **DataStore error `104`:** Saving a raw `Vector3` or `CFrame` to `DataStoreService` fails with error `104` every time; serialize to plain number arrays at the boundary.
- **Comparisons:** Never compare computed vectors with `==`; use `math.abs(a - b) < 1e-6` or `Vector3:FuzzyEq` / `CFrame:FuzzyEq`.
- **Terrain road/path carving snippet:** Clear hills above a spline segment with `Terrain:FillBlock(frame * CFrame.new(0, clearH / 2, 0), Vector3.new(width + 2 * shoulder, clearH, step * 1.5), Enum.Material.Air)`.

### `WaitForChild` Race Traps

- `WaitForChild` is both the most common race fix and a frequent cause of hangs/races. Always pass an explicit timeout (`WaitForChild(name, timeout)`) whenever absence is possible.
- **Deferred folder trap:** Returning from `WaitForChild("LargeFolder")` only confirms the folder instance arrived—**not** that all of its descendants finished replicating.
- **StreamingEnabled trap:** Never fix streamed-out nil errors by raising `WaitForChild` timeouts; an un-timeouted `WaitForChild` on a streamed instance can freeze a player's loading screen forever. Pair timeouts with a loading-screen watchdog and bind streamed world objects via `CollectionService` tags (`GetInstanceAddedSignal`).

### `Text Filtering` (`TextService`)

- Filtered output replaces blocked words with `#` characters ("my sign is all hashtags" is expected filter behavior, not a bug).
- Never call `TextService:FilterStringAsync` for an author who has already left the server.
- Filter **every** piece of user-authored text that can be viewed by other players—including custom signs, pet/clan names, custom leaderboard labels, and public in-game bug/issue boards. By contrast, official DisplayNames and Usernames fetched via `UserService` are already moderated by Roblox.

## Dependency Injection Event Bus and Determinism

### Dependency Injection Without Frameworks

Pass side-effecting dependencies (clock, RNG, store wrapper, HTTP, remotes) as an optional typed `deps: Deps?` table to `.new(deps)` or `init(deps)` instead of hardcoding `game:GetService`/`os.time`/`math.random` inside business logic. This avoids circular `require` chains (wire modules in one bootstrap script) and keeps unit tests fast and `--!strict`-checked:

```lua
--!strict
export type Deps = {
	now: () -> number,
	grant: (userId: number, amount: number) -> (),
}

local DEFAULT_DEPS: Deps = {
	now = os.time,
	grant = function() end,
}

local function createService(deps: Deps?)
	local d: Deps = deps or DEFAULT_DEPS
	return {
		claim = function(userId: number)
			local day = d.now() // 86400
			if day > 0 then d.grant(userId, 100) end
		end,
	}
end
```

If a module needs more than `~8` injected dependencies, split its responsibilities.

### Pure-Luau Event Bus vs `BindableEvent`

Within a single execution context (server-only or client-only), broadcast domain facts (`EnemyKilled`, `LevelledUp`) through a pure-Luau signal bus instead of `BindableEvent`: **`BindableEvent` deep-copies table arguments**, stripping metatables and breaking table identity. Use direct function calls for commands needing return values. Remember an in-memory bus never crosses the replication boundary.

Clone the handler list on emit (`table.clone`) and dispatch via `task.spawn` so a throwing or self-disconnecting subscriber cannot break remaining listeners, never rely on subscriber ordering, and disconnect per-player handlers on cleanup:

```lua
--!strict
local function createSignal<T...>()
	local listeners: { (T...) -> () } = {}
	return {
		connect = function(fn: (T...) -> ()): () -> ()
			table.insert(listeners, fn)
			return function()
				local i = table.find(listeners, fn)
				if i then table.remove(listeners, i) end
			end
		end,
		fire = function(...: T...)
			for _, fn in table.clone(listeners) do
				task.spawn(fn, ...)
			end
		end,
	}
end
```

### Deterministic Simulation Boundaries on Roblox

- **Deterministic:** `Random.new(seed)` (one stream per subsystem), pure Luau arithmetic, `math.noise`, custom fixed-timestep (`1/60 s`) simulation over integer-indexed arrays.
- **Non-deterministic:** Roblox 3D physics across machines/frames, variable-`dt` stepping, `pairs` dictionary iteration order (sort keys first), remote/event arrival order, and `os.clock`/`tick`. Never trust client simulation outputs — replay recorded inputs server-side to verify.

## Nil-Safe Cleanup Tables and Holed Array Iteration

### Why Cleanup Tables Silently Leak

Building an array literal with optional references—such as `local toStop = { hum, loLoop, hiLoop, guardSound }`—and iterating with `ipairs(toStop)` stops immediately at the **first `nil`** element. If `loLoop == nil`, `hiLoop` and `guardSound` are never visited, stacking leaked looping `Sound` instances or `RBXScriptConnection`s on every swing with zero runtime errors.

- **`#t` does not save you:** Luau's length operator `#t` on a holed array has an undefined border (it may return `1` or `4` depending on internal hash/array allocation), so `for i = 1, #t` can still skip entries.
- **Hidden hole sources:** `{ a(), b() }` drops extra returns of `a()` and creates a hole at `[1]` whenever `a()` returns `nil`. Tables populated from `FindFirstChild(...)` or optional sound/VFX layers are the most common offenders.
- **Mutating while iterating:** Calling `table.remove(t, i)` inside a forward `ipairs` loop shifts subsequent elements down and skips the next item—always iterate backwards (`for i = #t, 1, -1 do`).

### Fixes That Cannot Skip

1. **Nil-skipping collector (`track` / `Janitor:Add`):**

```lua
--!strict
local toStop: { Sound } = {}
local function track(s: Sound?)
	if s then table.insert(toStop, s) end
end
```

2. **Varargs that may contain `nil` (`table.pack` or `select("#", ...)`):**

```lua
--!strict
local function stopAll(...: Sound?)
	local args = table.pack(...)
	for i = 1, args.n do
		local s = args[i]
		if s then s:Stop() end
	end
end
```

3. **Keyed dictionary + generalized iteration:** Store `{ hum = hum, lo = loLoop, hi = hiLoop }` and iterate with `for _, s in toStop do s:Stop() end` (omitted `nil` keys never block other keys).

### QA Audit

Use `script_grep` to scan for `ipairs({` and `in ipairs(` over tables populated from `FindFirstChild` or multi-return helpers, and include a test weapon/ability where every optional audio/VFX layer is `nil`.
