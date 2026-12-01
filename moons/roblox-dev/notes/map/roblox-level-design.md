---
title: Roblox Level Design reference
---

<!-- tldr:start -->
- Lock R15 metrics (`5` studs, `16` studs/s, `7.2` `JumpHeight`, `70°` vFOV) and keep landmarks `>= 3–5°` angular size, hub first walks `< 15 s`, and compression ceilings `>= 3` avatar heights.
- Teach via Show -> Try -> Test -> Combine, consistent single-meaning visual language, escalating stuck hints, and `AnalyticsService:LogOnboardingFunnelStepEvent`.
- Poll hub queue pads with `GetPartBoundsInBox` (not `Touched`), space `ProximityPrompt`s `>= 20` studs, size combat arenas from dodge math (`R <= s * (t - 0.25)`), and tick objective capture at `4 Hz`.
- Validate obby stages with exact `JumpHeight`/`JumpPower` arc math and animate moving hazards client-side via `workspace:GetServerTimeNow()`.
- Use `CharacterAutoLoads = false` + `Player:LoadCharacterAsync()`, `RequestStreamAroundAsync` at death, `WorldRoot` boundary groups, `0.25–0.5 s` server OOB sweeps, pooled interiors above `Y = 0` (`~1500` spacing), and `UpdateAsync` playtest heatmaps.
<!-- tldr:end -->

## Scale Metrics Flow Sightlines and Landmarks

- **Roblox defaults:** R15 `~5` studs; `WalkSpeed = 16` studs/s (`100` studs = `6 s`, `240` studs = `15 s`); `JumpHeight = 7.2` (`JumpPower = 50` if enabled); `MaxSlopeAngle = 89°`; `1`-stud steps auto-climb; `CameraMaxZoomDistance = 400`; `FieldOfView = 70°` vertical (`~86°` hFOV on 4:3 tablet, `~102°` on 16:9 PC, `~113°` on 19.5:9 landscape phone, `~36°` portrait).
- **Reading order & flow:** 1. Light/contrast -> 2. Motion -> 3. Sky silhouettes -> 4. Openings -> 5. Text. Target `>= 80%` of first-time testers finding the critical path without UI. Keep compression spaces `< 5 s` walk with ceiling `>= 3` avatar heights (prevents camera slam-in). Change `>= 2` cues at thresholds; overhead arches read from `~50` studs.
- **Landmarks & streaming:** Angular size `angle = 2 * atan(H / (2 * D))`; screen pixels `= (angle / fov) * ViewportSize.Y`. Target `>= 3–5°` (`50` studs at `500` = `5.7°` / `~88 px` at 1080p; `< 2°` is a speck on phone). One global landmark per district; keep within `~1000` studs (`StreamingTargetRadius = 1024`) or use a low-detail `Persistent` stand-in sparingly.
- **Hub & zone patterns:** Polar hubs (plaza `100` radius, stations at `170–220`, `46`-stud tree keep-clear) rescale cleanly. Linear chains (e.g. `10` zones x `624` studs, `20–34`-stud guide paths) use invisible `CanQuery = true` combat floors (`EnemyFloor`) and `EnemyWalkCenter`/`EnemyWalkHalfSize` attributes. Audit sightline leaks from eye height, `+30–50` studs (jumps), and `400`-stud max zoom; gap-fill beside gates.

```lua
--!strict
local function landmarkPixels(landmark: Model, eye: Vector3): number
	local cam = workspace.CurrentCamera
	local cf, size = landmark:GetBoundingBox()
	local d = (cf.Position - eye).Magnitude
	if d < 1 then return cam.ViewportSize.Y end
	local angle = 2 * math.atan(size.Y / (2 * d))
	return (angle / math.rad(cam.FieldOfView)) * cam.ViewportSize.Y
end
```

## Teaching Through Level Design and Onboarding Funnels

- **Visual language:** One cue = one meaning (e.g. hazard neon colour + particles, never used decoratively). Audit after every art pass for `Enum.Material.Neon` parts matching `DANGER_COLOR` (tolerance `0.08`) that lack the `"Hazard"` tag.
- **Four teaching beats:** **Show** (framed in travel direction on arrival) -> **Try** (walled sides so mechanic is sole exit, soft floor, instant retry) -> **Test** (same silhouette, real failure cost) -> **Combine** (only with already-mastered mechanics). Keep cause and effect in the same camera frame.
- **Stuck detection & hints:** Client `Heartbeat` checks `HINT_AFTER = 45 s` without progress or `STILL_AFTER = 12 s` within `STILL_RADIUS = 10` studs of `ObjectivePos`; escalate world cue -> soft UI cue -> text (suppress in combat).
- **Onboarding funnel telemetry:** Poll `"TeachStep"` exit volumes (`Step`, `StepName` attributes) every `0.5 s` via `workspace:GetPartsInPart` with character `OverlapParams`, and log first-time players using `AnalyticsService:LogOnboardingFunnelStepEvent(player, step, stepName)` (steps `1–100`; skipped steps auto-complete, so log bypasses separately).

## Lobby Hub Design Prompts and Queue Pads

- **Time & space budgets:** `0 s` first frame (spawn faces centrepiece/action), `< 15 s` (`240` studs) to first station/exit, `< 20 s` returning-player exit (place a "Continue" portal near spawn framed with live hub content), `< 10 s` station-to-station. Core plaza radius `40–70` studs for `~5` typical concurrent hub players; reserve a `30°` approach cone out to `30` studs in front of stations; keep loiter nodes off the spawn axis and exits never hidden behind the centrepiece.
- **`ProximityPrompt` rules:** Default `MaxActivationDistance = 10` studs, `RequiresLineOfSight = true`, `Exclusivity = OnePerButton`. Space prompts `>= 20` studs apart (`2x` activation radius), mount on chest-height `Attachment`s in front of decor (or disable `CanQuery` on decor), and verify mobile touch buttons don't overlap Jump.
- **Queue pads & teleports:** Size `~4` studs diameter/player (`16` studs across for 4-player pad), `PAD_HEIGHT = 8`. Never use `Touched`/`TouchEnded` (animation jitter)—poll `workspace:GetPartBoundsInBox` (`Health > 0`, `COUNTDOWN = 10`, `MAX_PLAYERS = 8`; `TeleportAsync` supports max `50` players/call). For in-place portals, always call `Player:RequestStreamAroundAsync(pos)` before pivoting. Handle `TeleportService.TeleportInitFailed` for retries.

```lua
--!strict
local Players, TeleportService = game:GetService("Players"), game:GetService("TeleportService")
local function playersOnPad(pad: BasePart): { Player }
	local out: { Player } = {}
	local seen: { [Player]: boolean } = {}
	local cf = pad.CFrame * CFrame.new(0, 4, 0)
	for _, p in workspace:GetPartBoundsInBox(cf, Vector3.new(pad.Size.X, 8, pad.Size.Z)) do
		local plr = Players:GetPlayerFromCharacter(p.Parent)
		local hum = plr and plr.Character and plr.Character:FindFirstChildOfClass("Humanoid")
		if plr and hum and hum.Health > 0 and not seen[plr] then seen[plr] = true; table.insert(out, plr) end
	end
	return out
end
```

## Combat Arenas Encounter Layout and Objective Maps

### Combat Arenas & Encounters
- **Dodge & arena sizing:** `R <= s * (t - 0.25)` (`0.25 s` reaction; at `16` studs/s: `0.6 s -> 5.6` studs, `1.0 s -> 12` studs, `1.5 s -> 20` studs). Arena radius `>= largestTelegraph + bossRadius + 2 * dashDistance` (cap max edge at `~2.5–3x` telegraph radius). Clear ceiling `>= 30` studs.
- **Cover & spawns:** `< 2` studs (auto-step kerb), `2.5–3.5` (low jumpable cover), `4–6` (avoid—awkward chest/head band), `7+` (full cover; leave room behind so occlusion camera doesn't slam in). Spawn enemies `> 140` studs from tutorial landing, `>= 35` studs from players, preferring outside their `60°` forward cone; cap concurrent melee enemies at `5–8`, overlap waves at `~25%` left, space ambient encounters every `150–300` studs (`10–20 s`). For arena seals, verify all participants are inside, make barriers visible, and wrap fights in `pcall` so `seal:lower()` always runs.

### Objective Maps (CTF, KotH, Control Points)
- **Shared rules:** Equal team arrival within `~1 s` (measure via `PathfindingService:CreatePath()` waypoint sums), 3 lanes (main, flank, vertical/interior) for `8–16` players, `10–20 s` between engagements. Zone radii: `8–12` studs (1v1–3v3), `14–20` studs (4v4–8v8), rarely `> 24`.
- **Modes:** **CTF:** return trip `<= 45–60 s`, `>= 2` base exits, `5–10%` carrier slow, dropped flag returns in `10–20 s` raycast-snapped to ground (never in kill volume). **KotH:** sink hill slightly lower than `>= 2` attacker approaches; announce rotating hills `10–15 s` early. **Control Points:** 3 points (`A/B/C`), `10–20 s` between adjacent points.
- **Server capture tick (`4 Hz`):** Cylinder test (`Vector2.Magnitude <= radius`, `math.abs(dy) <= 12`), alive and unseated (`Health > 0 and SeatPart == nil`), multi-player rate capped at `math.min(count, 3)`, contested freezes progress, replicate `Owner`/`Progress` via attributes.

## Obby and Platforming Jump Math and Stage Validation

- **Jump physics (`g = 196.2` studs/s², `s = 16` studs/s):**
  - `JumpHeight = 7.2`: `v = sqrt(2gh) ≈ 53.2`, flat airtime `2v/g ≈ 0.54 s`, root travel `≈ 8.7` studs.
  - `JumpPower = 50` (`CharacterUseJumpPower = true`): `v = 50`, peak `6.4`, airtime `0.51 s`, root travel `≈ 8.2` studs. Never mix both modes.
  - Height-adjusted airtime: `t = (v + sqrt(v^2 - 2*g*dh)) / g` (+`1.5` studs edge-to-edge character width bonus). At `JumpHeight 7.2` / `16` studs/s: `dh = +7 -> 5.1`, `+5 -> 6.7`, `0 -> 8.7`, `-5 -> 9.9`, `-10 -> 11.0` studs.
- **Pacing & difficulty math:** Split chains `> 5–6` jumps with checkpoints (`>= 8x8` stud safe landings). Clean-run probability `P = p1 * p2 * ...` (`0.9^6 = 53%` / `1.9` tries; `0.8^8 = 17%` / `6` tries). Timing windows: start `>= 1 s`, never `< 0.4 s` for required jumps, constant period per stage. Add a client downward-raycast blob shadow for `1–2`-stud poles; use `AssemblyLinearVelocity` on anchored conveyors.
- **Client-synced hazards & modular stages:** Animate moving sweepers/killers client-side with `workspace:GetServerTimeNow()` (server-moved hazards desync with client movement) and validate leaderboard run times on server. Snap modular stages via `Entry`/`Exit` `Attachment`s (`stage:PivotTo(exitCf * stage:GetPivot():ToObjectSpace(entry.WorldCFrame):Inverse())`).

```lua
--!strict
-- Obby JumpReach + Stage Validator
local function maxGap(dh: number, jumpHeight: number, runSpeed: number, extraReach: number): number
	local g = workspace.Gravity
	local v = math.sqrt(2 * g * jumpHeight)
	local disc = v * v - 2 * g * dh
	if disc < 0 then return -1 end
	return ((v + math.sqrt(disc)) / g) * runSpeed + extraReach
end
-- Sort "Platform"-tagged parts by Order attribute; flag edgeGap > reach (IMPOSSIBLE) or > 0.9 * reach (HARD).
```

## Spawn Points Safe Zones Respawn and OOB Recovery

### Custom Respawn Pipeline (`CharacterAutoLoads = false`)
- **`Player:LoadCharacter()` is deprecated—use `Player:LoadCharacterAsync()`.** It yields and clears `Backpack`/`PlayerGui` (set `ScreenGui.ResetOnSpawn = false` for persistent HUD).
- **Genre budgets:** Obby `< 1 s`, Arena PvP `2–5 s`, PvE `3–6 s`. Give `12–20` studs open area per simultaneous spawn, ceiling `>= 3` avatar heights, `24`-stud PvP occupancy check, never on moving parts.
- **Pipeline:** On `Humanoid.Died`, record respawn context (`Hub|Realm|Arena`) on server, pick candidate spot, immediately call `Player:RequestStreamAroundAsync(spot.Position, RESPAWN_DELAY)` (predictive streaming only covers `SpawnLocation`), wait presentation delay, call `pcall(player.LoadCharacterAsync, player)`, `PivotTo(spot)`, grant `ForceField` (`Visible = false` if hidden; note `ForceField` only blocks `Humanoid:TakeDamage()`, NOT direct `Health` writes—centralize damage and cancel protection if player attacks/leaves). Run a `10 s` watchdog so no player stays dead on error.
- **Safe zones:** Poll at `4 Hz` (`0.25 s`) with `2–4` stud exit hysteresis (`EXIT_MARGIN = 3`) and `5–10 s` combat tag (`COMBAT_TAG_SECONDS = 8`); replicate `InSafeZone` attribute for UI.

### Boundaries, Kill Planes & 3-Layer Fall Recovery
- **Boundary collision groups (`WorldRoot` replaces deprecated `PhysicsService` methods):** Register `"Boundary"`, set `Boundary` vs `Default = false` and `Boundary` vs `Players = true`, assign `part.CollisionGroup = "Boundary"`. Because `CanQuery` only disables when `CanCollide = false`, exclude the `Boundaries` folder or group in `RaycastParams`.
- **3-layer recovery:** 1. `Workspace.FallenPartsDestroyHeight` (`-500` default, Studio-only) -> 2. Thick anchored `FallCatch` kill planes (`CanCollide = false`, `CanTouch = true`) -> 3. Server OOB/fall sweep (`0.25–0.5 s` poll; never trust `Touched` alone because fast falls tunnel and clients can strip touch interest). Record last safe grounded spot (`FloorMaterial ~= Enum.Material.Air and SeatPart == nil`, excluding moving/kill parts), check per-zone `MaxDrop` or world AABB bounds, zero `AssemblyLinearVelocity`/`AssemblyAngularVelocity`, `PivotTo(safe + (0, 3, 0))`, grant `1.5 s` invisible `ForceField`, and fall back to `LoadCharacterAsync()` if repeated recoveries trigger.

## Instanced Interiors and Playtest Heatmaps

### Pooled Instanced Interiors
- **Slot placement:** `FallenPartsDestroyHeight` defaults to `-500`, so place slots **high above** the map (`SLOT_BASE = CFrame.new(-6000, 2000, -6000)`), spaced `>= StreamingTargetRadius + interiorSize` (`SLOT_SPACING = 1500`, `MAX_SLOTS = 40` in an 8-column grid), keeping all coordinates `< 10,000` studs from origin to avoid float jitter.
- **Pooling & transitions:** Pool empty **shells** (`ModelStreamingMode.Atomic`) and load/clear per-owner furniture separately; cap pool by measured memory. Door flow: server validates prompt -> opens/assigns slot -> client fades (`0.3–0.6 s`) -> server calls `Player:RequestStreamAroundAsync(entry, timeout)` -> `PivotTo` + zero velocity + `CurrentInterior` attribute -> client fades in and pushes local `Lighting`/`Atmosphere`/`ColorCorrectionEffect`/reverb layer (`Lighting` is global). Anchor interior props, keep spatial audio range `<< 1500`, eject visitors on `PlayerRemoving`, and lazy-close empty slots after `30–60 s`.

### Playtest Heatmaps (Position & Death Maps)
- **Capture & aggregation:** Quantise to `CELL = 4–16` studs (`8` typical; key `p.X // CELL .. "," .. p.Z // CELL`), stamp `MAP_VERSION` (bump on every layout edit), and have the damage system stamp `LastDamageCause` and `LastAttackerPosition` attributes before death (OOB stamps `"fall"`). Log both `deathCells` and `killFromCells` (exposes unintended sniper perches/spawn sightlines) without user IDs. Flush every `5–10 min` + `game:BindToClose` (sample `10–20%` of servers at scale) using **`DataStore:UpdateAsync`** (never `SetAsync`, which overwrites concurrent servers). Shard large maps (`512x512` @ 8 studs = `4,096` cells) to stay well under the `4 MB` value limit.
- **Studio visualization:** Enable Studio API Services, read aggregated cells, normalise colour ramp at the **95th percentile** (one outlier won't wash out the map), and draw anchored non-colliding `HeatmapOverlay` parts (`Transparency = 0.4`, raycast to floor for multi-story support) or an `EditableImage` minimap. Strip overlays before publishing.
