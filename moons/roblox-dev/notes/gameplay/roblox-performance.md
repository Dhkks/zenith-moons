---
title: Roblox Performance reference
---

<!-- tldr:start -->
Roblox performance engineering reference: frame-time math (60 FPS = 16.67 ms, 30 FPS = 33.3 ms), CPU-vs-GPU triage with Roblox MicroProfiler (debug.profilebegin/profileend) and Stats, Luau object pool implementation, reducing draw calls/overdraw/shadows, eliminating per-frame allocations and string churn, algorithmic time-slicing and spatial grids, and desktop vs mobile asset/thermal budgets.
<!-- tldr:end -->

## Profiling Loop and Frame Budgets

Turn "feels laggy" into hard millisecond targets:

| Target FPS | Total Frame Budget | Example 60 FPS Slice Allocation |
|---|---|---|
| `120 FPS` | `8.33 ms` | — |
| `60 FPS` | `16.67 ms` | Gameplay/Luau `~5 ms`, Physics `~3 ms`, Render submit `~4 ms`, UI/Network `~2 ms`, Headroom `~2.6 ms` |
| `30 FPS` | `33.33 ms` | Low-end mobile baseline with thermal headroom |

Because CPU and GPU work overlap in parallel, the slower of the two sets your actual FPS.

### Triage Decision Tree

1. **Instrument hotspots in Luau:** Wrap suspect systems with `debug.profilebegin("SystemName")` and `debug.profileend()` so they appear as named bars in the MicroProfiler (`Ctrl+F6` in Studio/Client).
2. **Read Roblox `Stats` and Developer Console (`F9`):** Check `Stats.HeartbeatTimeMs`, `Stats.PhysicsStepTimeMs`, `Stats.RenderCPUFrameTime`, `Stats.RenderGPUFrameTime`, `Stats.DrawcallCount`, `Stats.InstanceCount`, and `Stats:GetTotalMemoryUsageMb()`.
3. **Branch on the real bottleneck:**
   - **`RenderGPUFrameTime >> CPU` (GPU-bound):** Cut draw calls, transparent particle/UI overdraw, dynamic lights with `Shadows = true`, high triangle counts, and oversized textures.
   - **`CPU >> GPU` (CPU-bound):** Attack O(n²) loops, per-frame `GetDescendants()`/`Raycast` spam, unpooled `Clone()`/`Destroy()`, awake physics parts, and excessive remote traffic.
   - **Periodic spikes:** Look for GC pauses from per-frame table/string allocations, uncached `LoadAsset`/`PreloadAsync`, or unamortized procedural generation chunks.
4. **Re-measure after every single fix.** If the target metric did not drop, revert the change and re-triage.

## Pooling Batching Memory and Asset Ceilings

### Pre-Warmed Luau Object Pool

Avoid spawning and destroying high-frequency parts (bullets, hit sparks, floating damage labels) in hot loops. Park inactive parts far away or disabled rather than parenting to `nil` and re-creating:

```lua
--!strict
export type Pool<T> = {
	acquire: () -> T,
	release: (item: T) -> (),
}

local function createPool<T>(createFn: () -> T, resetFn: (T) -> (), prewarmCount: number): Pool<T>
	local free: { T } = table.create(prewarmCount)
	for _ = 1, prewarmCount do
		local inst = createFn()
		resetFn(inst)
		table.insert(free, inst)
	end

	return {
		acquire = function(): T
			local n = #free
			if n > 0 then
				local inst = free[n]
				free[n] = nil
				return inst
			end
			return createFn()
		end,
		release = function(item: T)
			resetFn(item)
			table.insert(free, item)
		end,
	}
end
```

For `BasePart` projectiles, parking at `CFrame.new(0, -1e5, 0)` with `Anchored = true` avoids costly `Workspace` re-parenting overhead on every shot; reset velocity and trails inside `resetFn`.

### Reducing Draw Calls, Overdraw, and Allocations

- **Draw calls & instancing:** Identical `MeshPart`s sharing the same `MeshId`, `TextureID`/`SurfaceAppearance`, `Material`, and color/transparency batch automatically into fewer draw calls. Reuse shared materials and atlased textures instead of unique per-prop textures.
- **Lighting & shadows:** Disable `CastShadow` on small clutter, VFX parts, foliage cards, and distant props. Cap real-time shadow-casting `PointLight`/`SpotLight` counts aggressively on mobile.
- **Overdraw:** Large stacked semi-transparent `ParticleEmitter`s, `Beam`s, and nested transparent UI frames force the GPU to re-shade pixels repeatedly—keep particle `Size` tight and `Rate` capped.
- **Luau memory & allocations:** Pre-size hot tables with `table.create(n)`, clear and reuse tables with `table.clear(t)`, cache `FindFirstChild`/`GetTagged` references outside `Heartbeat`, avoid building formatted strings every frame when values have not changed, and never leave `RBXScriptConnection`s dangling on destroyed objects.
- **Algorithmic wins ("do less"):**
  - **Time-slicing:** Run enemy AI vision, pathfinding, and chunk building on staggered intervals (e.g., 5–10 Hz or N agents per frame) instead of every `Heartbeat`.
  - **Spatial hashing:** Bucket entities into fixed-size world grid cells (`math.floor(pos.X / cellSize)`) so proximity checks inspect only 9 neighbor cells instead of all `N` actors.
  - **Streaming & LOD:** Enable `Workspace.StreamingEnabled` for large maps and set `MeshPart.RenderFidelity = Enum.RenderFidelity.Automatic` plus `CollisionFidelity = Enum.CollisionFidelity.Box` or `Hull` on non-playable props.

### Practical Desktop vs Mobile Asset Budgets

| Budget Item | Desktop Guideline | Mobile Guideline | Notes |
|---|---|---|---|
| Texture resolution | `1024–2048 px` | `512–1024 px` | Size by on-screen coverage, not zoom-in beauty |
| Hero / rig triangles | `10k–30k` | `3k–10k` | Lower `RenderFidelity` for distant props |
| Draw calls / frame | `< 1,000–1,500` | `< 200–400` | Primary mobile GPU bottleneck |
| Real-time shadow lights | Few (`2–4` active) | `0–1` active | Use `Future`/`ShadowMap` shadows sparingly |
| Audio memory | Streamed music + pooled short SFX | Modest stem count | Cap voices (`24` PC / `16` touch) |

**Mobile thermal throttling:** A game that holds 60 FPS for two minutes and then drops to 20 FPS is overheating the SoC. Leave GPU headroom so sustained play stays cool.

## Frame Budgets MicroProfiler Labels and Stats API

### Frame Budgets, Studio Skew, and MicroProfiler Access

- **Three measurement families:** Compute/frame-rate (MicroProfiler, Script Profiler, Perf Stats), Memory (Dev Console Memory + Luau Heap), Load time (`ReplicatedFirst` timer + Studio `Print Join Size Breakdown`).
- **Targets:** `30 FPS = 33.33 ms`, `60 FPS = 16.67 ms` (default client & server cap), `120 FPS = 8.33 ms`, `240 FPS = 4.17 ms` (Windows max). Mid-phone 60 FPS split: Render `8–10 ms`, Engine sim `2–3 ms`, Client scripts `2 ms`, Headroom `2–3 ms`. Server scripts: `< 5 ms` avg/heartbeat at full lobby. Always judge by **ms** and **worst frames**, not avg FPS alone.
- **Studio skew:** Studio shares client+server+editor in one process—never trust Studio FPS or RAM. Keep offline baking to `<= 2` processes, avoid huge `ServerStorage` archives (measured: `2.36M` instances tanked Edit to `15 FPS`), and remember rate-based `ParticleEmitter`s do not step in Edit mode (`:Emit()` works).
- **MicroProfiler modes:** Desktop `Ctrl+F6` (pause `Ctrl+P`, HTML dump to `%LOCALAPPDATA%\Roblox\logs` / `~/Library/Logs/Roblox`); Mobile Settings -> MicroProfiler On -> open `IP:1338` in desktop browser (`/90` for 90 frames); Live server Dev Console (`F9`) -> MicroProfiler -> Server tab (max **`60` frames**, max **`4 s`** delay). Use Web UI **X-Ray** (`C` toggles count vs size), **Combine & Compare**, **Timers** (spots `0.05 ms x 2,000` death-by-cuts), and **Threads** (checks Parallel Luau spread).
- **Bar colors:** **Orange** = jobs (scripts/physics/anim) > render; **Blue** = render CPU dominated; **Red** = render dominated AND GPU wait `> 2.5 ms` (GPU-bound).

### Key MicroProfiler Labels and Non-Deprecated `Stats` API

- **Scripts:** `Heartbeat`, `PreSimulation`/`Stepped`, `PreRender`/`RenderStepped`, `WaitingHybridScriptJob` (throttled when scripts overrun), `GC`.
- **Physics:** `worldStep`, `stepContacts`, **`stepWorldThrottled`** (ALARM: physics overloaded), `stepHumanoid`, `stepAnimation`, `Distributed Physics Ownership`.
- **Rendering:** `Prepare`/`updateInvalidParts`, **`updateInvalidatedFastClusters`** (`> 4 ms` = excessive avatar/skinned-mesh invalidations), `updateDynamicParts`, `ShadowMapSystem` (quality `>= 4` only), `Id_Opaque`/`Id_Transparent`, `fillGuiVertices`, **`Present/waitUntilCompleted`** (GPU wait).
- **UI/Net:** `UpdateUILayouts`, `Rebuild Z-order list`, `Net PacketReceive`, `Allocate Bandwidth and Run Senders`, `ModelCompleteness Mega Job`.
- **Custom markers:** Pair `debug.profilebegin(constLabel)` / `debug.profileend()` on the same thread with **zero yields** inside and constant strings (wrap throwing code in `pcall` before `profileend`).
- **Debug shortcuts:** Perf Stats `Ctrl+Alt+F7`; `Shift+F2` Render stats, `Shift+F3` Data ping, `Shift+F5` FPS; Network Simulator `Alt+S`. Dev Console **Network** tab = HTTP calls, not replication.
- **`Stats` service (readable in parallel):** Use **`HeartbeatTime`**, **`PhysicsStepTime`**, `FrameTime` (`HeartbeatTimeMs` and `PhysicsStepTimeMs` are **deprecated**!), `RenderCPUFrameTime`, `RenderGPUFrameTime`, **`SceneDrawcallCount`**, `ShadowsDrawcallCount`, `UI2DDrawcallCount`, `UI3DDrawcallCount` (plus `*TriangleCount`), `InstanceCount`, `PrimitivesCount`, `MovingPrimitivesCount`, `ContactsCount`, `DataSendKbps`, `DataReceiveKbps`, `PhysicsSendKbps`, `PhysicsReceiveKbps`, `Stats:GetTotalMemoryUsageMb()`, `Stats:GetMemoryUsageMbForTag(Enum.DeveloperMemoryTag.X)`.

## Memory Budgets DeveloperMemoryTag and Leak Patterns

### Container Costs, Server/Client Ceilings, and Texture Rules

- **Containers:** `ReplicatedFirst`/`ReplicatedStorage` replicate in full to every client at join (measured worst-case: `600k` instances from `323k` enemy animation clips). `ServerStorage` costs every server + Studio (export backups to `.rbxm`, never keep backup folders in place). `StarterGui` copies per player (and per respawn if `ResetOnSpawn = true`).
- **Memory budgets:**
  - *Server:* **`6.25 GiB + 100 MiB * peak_players`** (`20` players ≈ `8.2 GiB`; `30` players ≈ `9.18 GiB`). Stay `< 50%` (and `~3 GB` dashboard guideline). Server allocator does **not** shrink RSS when players leave.
  - *Client:* Low-end phone `< 1 GB`; Mid phone/tablet `1–1.5 GB`; investigate if crash rate `> 2–3%`.
  - *Content:* Weapon kit `< 2,500` instances; animation key density `15–19` keys/s.
- **Textures & meshes:** Texture RAM scales by **pixel count**, never file size (`1024x1024` = `4x` `512x512`; `2048` = `16x`). Target `<= 512x512` (`<= 256x256` minor). Duplicate uploads create separate IDs and load twice—reuse one asset tinted via `SurfaceAppearance.Color` or pack sprite sheets (`ImageRectOffset`/`Size`). 3D importer does not deduplicate meshes—import one piece and duplicate in Studio.
- **`Enum.DeveloperMemoryTag`:** `Internal`, `HttpCache`, `Instances`, `Signals`, `LuaHeap`, `Script`, `PhysicsCollision`, `BaseParts`, `GraphicsSolidModels`, `GraphicsMeshParts`, `GraphicsParticles`, `GraphicsParts`, `GraphicsSpatialHash`, `GraphicsTerrain`, `GraphicsTexture`, `GraphicsTextureCharacter`, `Sounds`, `StreamingSounds`, `TerrainVoxels`, `Gui`, `Animation`, `Navigation`, `GeometryCSG`, `GraphicsSlimModels`.

### Seven Real Leak Patterns and Bounded Pooling

1. Connections on external signals (`RunService`, `Players`) outliving a destroyed instance (`Destroy()` only disconnects the instance's *own* signals).
2. Per-`Player`/`Instance` tables missing `PlayerRemoving`/`CharacterRemoving` cleanup (enable `Workspace.PlayerCharacterDestroyBehavior = Enabled`).
3. Destroyed-but-referenced instances kept alive in tables/closures.
4. Infinite `task.spawn` loops missing `while enemy.Parent do` exit checks.
5. Unbounded caches keyed by untrusted user input.
6. Per-use creation (`Animator:LoadAnimation` per swing, `Instance.new("Sound")` per hit).
7. UI cloned on every open and hidden with `Visible = false` instead of reused/destroyed.

- **Cleanup & pooling:** Use a `Cleaner`/`Trove` cleaning in **reverse creation order** on `Destroying`/`PlayerRemoving` (weak tables `__mode = "k"` fail on parented instances and back-referencing values like `AnimationTrack` -> `Animator`). Pool short-lived effects with a hard cap + drop on exhaustion + disconnect update loop when `liveCount == 0` (measured: `8` pooled `Highlight` hit flashes parented once to `workspace` swapping `Adornee`; damage numbers capped at `12` with `0.55 s` merge).

## Step-by-Step Memory Leak Hunting and Worked Cases

### Six-Step Leak Workflow and False Positives

1. Confirm true leak vs false positive -> 2. Identify growing `DeveloperMemoryTag` -> 3. Build a fast multiplier soak loop -> 4. Binary-search systems -> 5. Diff Luau Heap snapshots -> 6. Fix, prove flat line, keep soak as regression test.

- **False leaks (not leaks):** Flat server RAM after players leave (compare at equal player count over time); Luau heap sawtooth with **flat troughs** (GC churn; rising **troughs** = leak); first `5–10 min` warmup; asset cache plateauing after ~10 zone round-trips; streaming RAM climbing while exploring (stand still `5 min`). Always take `>= 3` samples post-warmup and report slope in **MB/hr** or **KB/rep**. Client leaks are far more urgent than equal server leaks (`~1–1.5 GB` phone ceiling vs `8+ GB` server).
- **Automated slope sampler:** Sample every `30 s` over a rolling `20`-sample (`10 min`) window, skip `< 5 MB`, and compute least-squares `MB/hr` slope across every `DeveloperMemoryTag`, `InstanceCount`, and `Total`.
- **Multiplier loops & bisection:** Run server `player:LoadCharacterAsync()` (`5` warmup + `N` cycles with `task.wait(1)`; healthy game `< +1` instance/respawn), menu open/close, wave spawn/kill, or join/leave cycles. Wait several idle seconds before sampling (cannot force full GC). Add a `ServerScriptService:GetAttribute("DisabledServices")` comma list to binary-search `32` systems in `5` runs, and tag threads with `debug.setmemorycategory("Combat")` to break down `LuaHeap` directly.
- **Luau Heap snapshot diffing:** Warmup -> Snapshot A -> run action **`100x`** -> idle `10 s` -> Snapshot B -> hunt counts growing by **`+100`**: `+100 function` = leaked connection closure; `+100 table` = leaked per-use table; `+100 thread` = immortal `task.spawn` loop; check Unparented Instances / Unique References and walk Graph bottom-up to `Module @Path` / `upvalue`.

### Six Worked Leak Cases

- **Case A (Global `Heartbeat` inside `CharacterAdded`):** Pins character forever even with `PlayerCharacterDestroyBehavior = Enabled` -> disconnect on `character.AncestryChanged` (`parent == nil`) or `Cleaner`.
- **Case B (Zombie async `PlayerAdded`):** Player leaves during `loadProfileAsync` -> `PlayerRemoving` fires first -> load writes orphan `profiles[player]` -> **re-check `if player.Parent == nil` after EVERY yield** and release locks.
- **Case C (`LoadAnimation` per swing):** Grows `Animation` tag -> cache per `(Animator, Animation)` and clear on character removal.
- **Case D (Immortal entity loop):** `while true do task.wait(0.2) think(enemy) end` -> check `while enemy.Parent ~= nil` (and re-check after wait) or use one registry loop.
- **Case E (User-input cache):** Exploiters send random strings -> hard entry cap + length validation.
- **Case F (`CollectionService` + streaming):** `GetInstanceAddedSignal` fires on every stream-in -> always pair with `GetInstanceRemovedSignal` teardown.

## Script Performance Scheduling and Time-Slicing

### Script Profiler and `RunService` Phase Discipline

- **Script Profiler (Dev Console -> ScriptProfiler):** Sample Client or Server at `1 kHz` (default) or `10 kHz` (1/5/10 min or Manual). **Functions** (flat) exposes top cost; **Callgraph** shows hierarchy under `Heartbeat`/`Stepped`. Sleeping threads (`task.wait`) do not appear. Name handler functions (`local function onHeartbeat`) to avoid `<anonymous>`. JSON Export reports `TotalDuration` (µs) and flags (`bit 0 = native`, `bit 1 = plugin`).
- **`RunService` phases:** `PreRender` (`RenderStepped`) blocks client render directly (**camera/aim/render-critical ONLY**); `PreAnimation` runs before Animator; `PreSimulation` (`Stepped`) before physics (forces/velocities); `PostSimulation`/`Heartbeat` after physics (**default for game logic & server**); `BindToRenderStep` for priority-ordered client camera/input.

### Eight High-Leverage Script Optimization Patterns

1. **Visibility-gated UI loops (`bindVisibleLoop`):** Connect `PreRender` ONLY while `guiObject.Visible` AND ancestor `LayerCollector.Enabled` are true, disconnecting immediately when hidden (measured: replaced dozens of per-card idle loops with 1 driver + 60-sparkle shared pool). For 3D effects check `Camera:WorldToViewportPoint` every few frames.
2. **Cadence scheduler with random phase (`Scheduler.every`):** Drive jobs from one `Heartbeat`, initialize `acc = math.random() * interval` (prevents synchronized frame spikes), pass actual `elapsed` (`job.acc`), and iterate backwards. Target rates: Camera/own FX `60 Hz`, foliage sway `30 Hz`, nameplates `10 Hz`/on-change, quest timers `4 Hz` + write-on-change, AI think `2–10 Hz` random phase, leaderboards `1 Hz`/on-change.
3. **Distance LOD tiers (measured):** `60 Hz` `<= 60` studs, every 2nd frame `<= 150`, every 4th `<= 300`, time-only `> 300` or off-screen; re-evaluate tier every `15` frames with random phase.
4. **Write only on change:** Skip identical `Text`, `Size`, `Position`, or attribute writes (avoids `UpdateUILayouts` and network replication).
5. **Event-driven & cached collections:** Replace per-frame `GetChildren()`/`GetDescendants()`/`GetTagged()` with `ChildAdded`/`ChildRemoved` or `CollectionService` signals.
6. **Zero per-frame allocations:** Reuse tables (`table.clear`/`table.create`), pass `task.delay(t, fn, a, b)` instead of closures, compute in inline `Vector3`.
7. **Time-slicing (`sliced(items, budgetMs, work)`):** Loop while `(os.clock() - start) * 1000 < budgetMs`, then `RunService.Heartbeat:Wait()` (for `2,000`-row UI grids, wave spawns, and map builds).
8. **Kill `O(N^2)` server loops:** Distance-filter hit broadcasts (`320` studs), cache a `2`-stud terrain height grid (rebuilt every `4 s`, max error `0.233` studs) instead of per-enemy ground raycasts, yield between players in periodic state pushes, and slow active-only resyncs (`5 s -> 30 s`).

## Physics Performance Collision Humanoids and BulkMoveTo

### Simulation, Sleep, Collision Fidelity, and Query Flags

- **Anchor & sleep:** Anchor all static scenery/props/VFX/UI parts. Unanchored parts sleep when settled—minimize awake bodies (inspect via `PhysicsSettings.AreAwakePartsHighlighted`) and break ragdoll self-collisions with `NoCollisionConstraint`. Keep `Workspace.PhysicsSteppingMethod = Adaptive` (`60/120/240 Hz`; `Fixed` forces `240 Hz` on everything). Alarm in MicroProfiler: `stepWorldThrottled`.
- **`CollisionFidelity`:** `Box` (cheapest) -> `Hull` (low) -> `Default` (avoid on big meshes) -> `PreciseConvexDecomposition` (heaviest CPU/RAM; audit with Explorer filter `CollisionFidelity=PreciseConvexDecomposition`). For large landmarks, disable visual mesh collision and build simple invisible collider parts (measured: `13` invisible parts).
- **Disable all 3 flags on decor:** Set **`CanCollide = false`, `CanTouch = false`, `CanQuery = false`** on every visual-only, foliage, and VFX part (`40k` queryable decor parts slow every raycast). Verify walkable map edits with a fixed ray grid before/after (measured: `1,620`-ray grid).

### Humanoids, Ownership, `BulkMoveTo`, and Queries

- **Humanoids are expensive:** Use `AnimationController` + `Animator` for static NPCs (shopkeepers/statues). For active NPCs, disable unused states (`Climbing`, `Swimming`, `Seated`, `FallingDown`, `Ragdoll`, `Flying`) via `Humanoid:SetStateEnabled(state, false)` **on the physics-owning side** (server for server-owned NPCs, client for local player). Pool NPCs, play NPC animations on clients, drive procedural joints via `Motor6D.Transform` (not `C0`/`C1`), and avoid frequent avatar scale changes (`updateInvalidatedFastClusters > 4 ms`).
- **Explicit ownership:** Call `part:SetNetworkOwner(nil)` on server for server-driven NPCs/vehicles to eliminate `Distributed Physics Ownership` handoff overhead; simulate cosmetic projectiles client-side.
- **Batch anchored moves (`workspace:BulkMoveTo`):** Worth using when moving hundreds of parts is a profiled bottleneck. Pass `Enum.BulkMoveMode.FireCFrameChanged` (skips Position/Orientation Changed events). Measured foliage sway: `30 Hz` within `120` studs of camera using `table.clear`-reused `partsBuf`/`cfBuf`, with all parts `Anchored = true` and `CanCollide/CanTouch/CanQuery = false` (moving collidable parts invalidates physics broadphase).
- **Spatial queries & `Touched`:** Use `RaycastParams` include lists, cache slowly changing ground queries (`2`-stud height grid, `4 s` refresh), and prefer cadenced `GetPartBoundsInBox` (`0.1 s`) over `Touched` on large zones (clear `Touched` debounce tables on `PlayerRemoving`).

## Rendering Instancing LOD Highlights and Zone Culling

### Instancing, LOD/SLIM, Shadows, VFX Caps, and Highlights

- **Instancing & draw calls:** Identical `MeshPart`s auto-instance only when sharing the exact same `MeshId` AND matching `SurfaceAppearance` (or `TextureContent`/`Material`). Import individual pieces and duplicate in Studio (importing whole scenes generates unique `MeshId`s and destroys instancing). Decals batch poorly (`200` decals = `200` draw calls). Inspect via `Shift+F2`.
- **LOD & `Model.LevelOfDetail`:** Set `MeshPart.RenderFidelity = Automatic` or `Performance` (note: ignored when `Workspace.MeshStreamingAndImprovedLoDs` is Enabled). Under `StreamingEnabled`, **`Model.LevelOfDetail = SLIM`** (plus `Workspace.EnableSLIMAvatars`) is recommended over `StreamingMesh` imposters; imposters/SLIM have zero collision/raycasts; pin `Disabled` explicitly if art style rejects stand-ins.
- **Lights, shadows, overdraw, UI:** Set `CastShadow = false` on small/distant/moving/scenery parts and `Light.Shadows = false` where unneeded. Shadows disable automatically **below quality level 4**—never rely on shadows for gameplay readability. Avoid stacked transparent shells (large screen-filling particles crush mobile fill rate). `CanvasGroup` consumes texture RAM and re-renders whenever children change.
- **ParticleEmitter rule & measured VFX caps:** **Mutating `ParticleEmitter` properties every frame is expensive**—configure once and trigger via `:Emit()`. Measured caps: Sword swing `140` beams / `30` emitters (low: `44 / 10`); Finisher `210 / 44`; Element layer `12` meshes / `20` emitters; Open portal `6` emitters, `7` beams, `6` meshes, `2` lights, `5` sounds (asleep `> 300` studs); Forge burst `3,200` particles/2 s (`5,600` ultimate, onlookers `50%`); Kill splats `3/s` (merge loot bursts within `0.25 s`); Loot icons `24` max; Damage numbers `12` max (`0.55 s` merge).
- **Highlights cap & gotcha:** Current Docs (Oct 2026) cite **`255`** simultaneous Highlights on client (older Docs/builds used **`31`**). **Disabled Highlights STILL consume a slot** and can block another outline on the same model! Share 1 `Highlight` on a group `Folder`/`Model` (e.g. enemies), cap flash pools (`8`), and destroy unused Highlights.
- **Ambient distance sleep:** Check camera distance at `2 Hz` with separate `wake < sleep` hysteresis (measured: portals `300`, shopkeepers `280`, hub showpieces `520–650`, gate frames `900`) and trim layers at quality `<= 3`.

### Client Zone Culling for Interiors and Cities

Streaming removes *far* objects, not *near-but-occluded* interiors/floors.
- **Mechanism:** Client-side reparenting of **decor-only** `Model`/`Folder`s into an off-Workspace holding `Folder` (client reparenting does not replicate; server property updates still arrive while referenced). Never toggle `Transparency` (overwrites server state, saves little) and never cull collision, doors, `ProximityPrompt`s, or script-referenced gameplay instances.
- **Rules & streaming:** Evaluate visibility from **camera position** (3rd-person camera can sit outside the character's room) using inside/outside, tower `floor ± 1`, or cell PVS tables; show immediately, hide with **`0.5–1.0 s` hysteresis** to stop doorway thrashing. Set cullable models to `ModelStreamingMode = Atomic`, register on `Added`/stream-in, unregister on `Destroying`/removal (never cull `Persistent` models expecting RAM savings), and benchmark doorway hitch vs frame savings on a real phone.

## Network Performance Bandwidth Budgets and Packing

### Hidden Wire Traffic, Data Ping, and Hard Limits

- **Hidden traffic:** Server property writes, server `TweenService`, `SetAttribute` on replicated instances, `Instance.new`/`Clone`/`Destroy`, physics assemblies, streaming, and join payload. Biggest measured trap: large JSON attributes on `Player` replicate to **every client**—move owner-only attributes onto a disabled `ScreenGui` (`ResetOnSpawn = false`) inside `PlayerGui` and mirror locally if needed.
- **Network ping vs Data ping:** Data ping measures round-trip through the replication queue (`>=` network ping). When Data ping `>>` Network ping, the server send queue is backed up or Heartbeat is degraded -> capture server MicroProfiler (`Allocate Bandwidth and Run Senders`).
- **Hard limits:** `UnreliableRemoteEvent` payloads **`> 1,000` bytes are silently dropped** (keep `<= ~900 B`); client->server throttle is **`~500` req/s/client** per pool (`RemoteEvent` and `UnreliableRemoteEvent` separate); `HttpService` `~500` req/min/server. ("50 KB/s per client" is undocumented folklore—always measure.)

### Budgets, 96 -> 3.5 kbps Worked Reduction, and Measurement

- **Worked 20-player action budget (Server->Client ≈ `30 kbps`/player):** Engine char movement `8–12 kbps`, unanchored physics `0–4 kbps`, combat remotes `6 kbps`, enemy state `5 kbps`, UI/economy `1 kbps`, headroom `6 kbps`. Below `~10 kbps`/system, binary packing rarely beats clarity.
- **`96 -> 3.5 kbps` enemy reduction (`40` enemies @ `10 Hz` x `30 B`):**
  1. Interest tiers (`<= 60` studs full rate, `<= 150` quarter rate, `> 150` `0`) -> `110` updates/s.
  2. Send on change (`50%` idle) -> `55` updates/s.
  3. Pack into 1 `UnreliableRemoteEvent` `buffer` per tick (**`9` bytes/enemy**: `u16 id`, `i16 x/y/z` at `SCALE = 4` quarter-stud = `±8,191` studs, `u8 yaw` `0..255`; fits `~100` enemies under `900 B`; client interpolates) -> **`~3.5–4 kbps`**.
- **Cosmetic hit batching:** Batch at `20 Hz`, distance-filter per player (`320` studs), cap `MAX_PER_PACKET = 20` hits (drop excess), send via `UnreliableRemoteEvent`. Throttle anim speed syncs (`>= 6%` immediate, else `<= 1/0.25 s`) and prefetch compiled clip buffers by zone.
- **Measuring bandwidth:** (1) Controlled A/B on `Stats.DataSendKbps / #Players:GetPlayers()` averaged over `30 s` with `8+` clients; (2) remote wrapper `NetStats` estimating byte weights (`nil/bool=1`, `num=8`, `str=#s+2`, `buf=len+2`, `Vec3=12`, `CFrame=24`, `Inst=4`) to rank top 5 talkers; (3) `Print Join Size Breakdown` (top 20 join payload contributors).

## Mobile Optimization Touch Checks and Weather Tiers

### Phone Failure Modes, `GraphicsPreset`, and Touch/Soak Checks

- **5 phone failure modes:** OOM crashes (silent exit—track Performance Dashboard RAM % & OOM exits), GPU fill rate (high-DPI + transparent overdraw), thermal throttling (hits after **`5–10 min`** sustained load), single-thread CPU hitches, slow mobile downloads/join stutter. Design for a **~3-year-old mid-range phone**.
- **In-game 3-tier `GraphicsPreset` (`Performance` / `Balanced` / `Quality`):** `UserGameSettings.SavedQualityLevel` returns `Automatic` for most players (effective level hidden). Recommend default via heuristic: `GuiService:IsTenFootInterface()` -> `Balanced`; `TouchEnabled and not KeyboardEnabled` + `min(ViewportSize.X, Y) < 500` -> `Performance` (phone) else `Balanced` (tablet); PC `1–4` `Performance`, `5–7` `Balanced`, `8+/Automatic` `Quality`. Save player choice and pause world effects behind full-screen menus. Never lock gameplay features behind device heuristics.
- **Touch UI automated bar (`844x390` & `667x375`):** Drawn text `>= 12 px` (including `TextScaled`), tap targets `>= 44 px`, gaps `>= 8 px`, zero overlaps/off-screen, desktop->phone->desktop round-trip exact match.
- **Testing & preloading:** Studio Device Simulator tests layout only (runs on PC hardware)—run a **15-minute real-device soak** (low Android + older iOS). Preload selectively with `ContentProvider:PreloadAsync` (never poll `ContentProvider.RequestQueueSize`—slow/unreliable) and defer non-essential menus until opened.

### Weather Performance Budgets and Fairness-Preserving Governor

Alive particles = `Rate * Lifetime` (halve lifetime before rate; 10 large dust sheets near camera cost more than 1,000 tiny rain streaks).

| Weather Tier | Alive Particles | Large (`>4` stud) | Splash Rays/s | Lightning Segs | Script Time | Footprints |
|---|---|---|---|---|---|---|
| High (Desktop/Console) | `2500` | `30` | `100` | `120` | `< 0.5 ms` | `40` |
| Medium (Recent Mobile) | `1000` | `12` | `40` | `60` | `< 0.3 ms` | — |
| Low (Older Phone/Q1–3) | `300` | `4` | `0` | `30` | `< 0.2 ms` | `10` |
| Off (Player Setting) | `0` | `0` | `0` | `0` (flash only) | `< 0.1 ms` | `0` |

- **PvP fairness invariant (CRITICAL):** Tiers may scale particle counts, splashes, footprints, lightning segments, wet materials, and gust SFX—but **`Atmosphere` fog/haze density, sky cloud cover, hazard telegraphs, gameplay multipliers (grip/sight/hearing), and weather state MUST stay identical across all tiers** so low-tier players cannot see farther. Always offer a `Full / Reduced / Off` setting for low-end + photosensitivity.
- **Adaptive governor:** Track `RenderStepped` EMA (`avg += (dt - avg) * 0.05`). Step **down fast** if `avg > 1/40` (`< 40 FPS`) for `> 4 s`; step **up slow** if `avg < 1/55` (`> 55 FPS`) for `> 30 s` (never exceed player cap). Pause sampling when window loses focus (`WindowFocusReleased`/`Focused`). Adjust `Rate`/lifetime on switch (never destroy emitters mid-storm). Keep precipitation camera-local, zero rate + stop splash rays indoors (keep muffled audio), and reduce lightning `> 1,500` studs to flash + sound.

## Performance Audit Playbook and Reference Budgets

Run every performance pass as a strict measurement loop: name the problem, capture a repeatable baseline on the target device class, fix only the largest profiled item, re-measure in the exact same scenario, and leave a regression guard. Never optimize on intuition, never change multiple variables before re-measuring, never declare victory from Studio timings alone, and never add periodic "clear everything" hacks to mask memory leaks.

### Nine-Step Audit Sequence

1. **Name exactly one problem and side.** Classify as **compute** (frame time in ms and worst-frame spikes, never average FPS), **memory** (growth slope or OOM crash), or **load time** (join or zone load) on **client**, **server**, or **both**.
2. **Reproduce under production-like load.** Two Studio clients do not approximate a 30-player server, and Studio overhead skews client numbers. Record baselines—frame ms, memory MB by category, and join seconds—on a real low-end Android phone and an older iPhone (do not trust the Device Simulator for performance).
3. **Profile compute with MicroProfiler.** Open MicroProfiler with `Ctrl+F6` or `Ctrl+Alt+F6` (Roblox docs conflict; try both), pause with `Ctrl+P`, capture `30–90` frames, and sort **Timers** by total time and call count. For server compute, capture up to `60` frames in Developer Console -> MicroProfiler -> Server tab. Identify the family first (script, physics, render, network, UI), then instrument suspect Luau systems via `multi_edit` with `debug.profilebegin("ConstantName")` / `debug.profileend()`—use constant strings, keep begin/end balanced, and never span a yield.
4. **Compare against reference budgets:**
   - **60 FPS phone frame split (rules of thumb):** Rendering `8–10 ms`, engine simulation `2–3 ms`, client scripts `<= 2 ms` total, headroom `2–3 ms`.
   - **Server script heartbeat:** Under ~`5 ms` average per heartbeat at full player count.
   - **Measured content ceilings (reference project):** Weapon kit folder `< 2,500` instances; single sword swing VFX `<= 140` beams and `<= 30` emitters (`44` and `10` on low quality); `<= 3` `Highlight` instances per effect (pooled); ambient effects asleep beyond **`300` studs**.
5. **Hunt memory leaks by slope, not snapshots.** Hold workload constant, take `>= 3` readings after warm-up, compute `MB/hour` or `KB/repetition`, and project time to ceiling. Use Developer Console Memory or `Stats:GetMemoryUsageMbForTag` via `execute_luau`, and tag large scripts with `debug.setmemorycategory`. Multiply suspected leaks in a loop (respawn, zone change, menu toggle, equip/unequip), bisect systems cleanly, and diff heap snapshots before/after `N` cycles. Check top culprits: connections to external instances that `Destroy()` does not sever, per-player tables leaked on `PlayerRemoving`, per-object infinite loops, uncapped pools/caches, and menus cloned on every open. Note that server memory staying flat after players leave is not proof of a leak (allocator retention).
   - **Memory targets and disputed server ceiling:** Keep client memory well under **`1 GB`** on low-end phones in the heaviest zone; investigate whenever crash rate exceeds **`2–3%`**. Server memory docs disagree between **`6.25 GiB + 100 MiB/player`** (target `< 50%`) and staying under ~**`3 GB`**—budget conservatively beneath both.
6. **Audit texture memory and draw calls.** Open `Shift+F2` for draw calls and frame time, and verify `GraphicsTexture` memory in the Developer Console on a real phone. Keep most textures at `512` or below sized to on-screen use; note that Blockbench-style textured voxel art is cheaper in geometry but more expensive in texture memory than flat-shaded meshes.
7. **Measure network bandwidth and fan-out.** Assign a per-player bandwidth budget with an owner (worked example for a 20-player action game: ~**`30 kbps/player`** server-to-client). Do fan-out math on every `FireAllClients` at max server size. Remember the Developer Console Network tab reports **HTTP/web calls, not replication**—find top replicators via A/B toggling or remote instrumentation. Put position-like streams on `UnreliableRemoteEvent` batched under `1,000` bytes with distance interest tiers, anchor static props, stay well under the ~`500 req/s` client remote cap, and inspect join payload with **Print Join Size Breakdown**.
8. **Audit instance counts and script size via `execute_luau`.** Count instances per folder, separating client-replicated containers (`ReplicatedStorage`, `Workspace`, `StarterGui`). Remove backups, archives, and imported raw sources from the place (export `.rbxm` locally and use Version History)—the reference project degraded to ~`15 FPS`, ~`18 GB` Studio RAM, and cloud-save timeouts at ~**`1.07M` instances**. Split scripts before ~**`200,000` characters** (undocumented measured cap). Delete only what is proven unreferenced, never by name grep alone.
9. **Run a real-phone mobile soak.** Soak for **`15` minutes** every release (thermal throttling rarely appears in `60 s`). Ship a live-switchable graphics preset with a low tier for every effect, halved onlooker VFX, distance-sleeping ambience, and identical gameplay telegraphs across all tiers.

### Audit Report Format

Report a table (`Symptom | Before | Cause | Fix | After | Guard Left`) plus a short list of any missing budgets.
