---
title: Roblox HUD and World UI reference
---

<!-- tldr:start -->
Reference for Roblox gameplay HUDs, notifications, maps, and world-space UI: HUD zone maps, dynamic `TopbarInset` slot tables and automated overlap checks, centre-stage popup gates, 8-channel notification and toast queueing (`byKey` merging, `SetCore`, `ExperienceNotificationService`), server-synced race HUD telemetry, square `MapSpec` rotating minimaps and `EditableImage` fog of war, `BillboardGui`/`SurfaceGui`/`ViewportFrame` rules, client-owned anti-wallhack nametags, `p.Z < 0` off-screen waypoint clamping, and FTUE tutorial guidance patterns.
<!-- tldr:end -->

## HUD Zone Architecture Slot Tables and Popup Gates

### Zone Map and Phone HUD Adaptations

Reserve the centre third of the screen for 3D play and assign every HUD widget to an explicit zone:
- **Top-left:** Roblox top bar + custom settings aligned to `GuiService.TopbarInset`.
- **Top-centre:** active boost pill + compact goal/quest card (`DisplayOrder` ~8).
- **Left edge:** `2`-wide navigation rail (`2x4` on phones—`3`-wide collides at `667x375`) with `!` badges.
- **Bottom-left:** currency stack + rate readout (`$12.4K/s`), kept clear of the phone thumbstick.
- **Bottom-centre:** primary action bar/hotbar; anchor adjacent buttons relative to the bar (`UDim2.new(0.5, dx, 1, dy)`) and re-place on `AbsolutePosition`/`AbsoluteSize` changes rather than hardcoded 1080p offsets.
- **Right edge:** side dock (folds to top-right row on phones); **bottom-right** reserved for touch jump/combat.

Phone-specific tuning: hide non-essential HUD while modal panels open; add invisible `48 px` hit pads to compact buttons; enlarge HP/stamina bars `1.85x` (`15 px` text on `30 px` bars); keep captions `>= 12.5 px` drawn; scale boss bars `0.64–0.72` on short screens; collapse quest trackers to a `70x96` tab (`<= 2` rows when viewport height `< 420 px`).

### Dynamic Slot Tables, Overlap Audits, and Idle Budgets

Eliminate hand-positioned HUD collisions by placing stacked lanes with one shared slot table (`GAP = 8 px`, `belowInset` starting at `GuiService.TopbarInset.Max.Y + gap`, `fit` shrinking a `SlotScale` `UIScale` clamped `0.55..1`). Run the **exact same placement function** in an automated checker across `5` viewports (`1920x1080` down to `667x375`) asserting `0` overlaps and `0` sub-minimum tap targets.

- **Perf budget:** `0` idle per-frame Lua (disconnect `RenderStepped` once springs settle); use engine looping tweens (`RepeatCount = -1`); poll quest timers at `4 Hz` and write `.Text` only on change; isolate constantly animating HUD widgets into their own small `ScreenGui`.

### Popup Arbitration and Centre-Stage Gate

Queue non-urgent celebrations one at a time behind a single gate blocked during tutorials, cutscenes, open panels, finales, and death (`+8 s` post-death cooldown, `20 s` gap after death, `>= 15 s` alive; daily greeting waits `20 s` post-tutorial; max queue wait `20 s`). Shrink competing centre-stage banners down to `>= 0.55` or wait `<= 8 s`. Pool floating numbers (`<= 12` live) and merge same-kind gains within `0.55 s`.

```lua
--!strict
local GuiService = game:GetService("GuiService")

local function placeColumn(objects: { [string]: GuiObject }, slots: { any }, top: number, bottomLimit: number, gap: number)
	local y = top
	for _, slot in slots do
		local obj = objects[slot.name]
		if obj and obj.Visible then
			if slot.belowInset then y = math.max(y, GuiService.TopbarInset.Max.Y + gap) end
			local scale = obj:FindFirstChild("SlotScale") :: UIScale?
			local h = obj.AbsoluteSize.Y / (if scale then scale.Scale else 1)
			if slot.fit and scale then
				scale.Scale = math.clamp((bottomLimit - y) / h, 0.55, 1)
				h *= scale.Scale
			end
			obj.AnchorPoint = Vector2.new(0.5, 0)
			obj.Position = UDim2.new(0.5, 0, 0, y)
			y += h + gap
		end
	end
end

-- Popup gate: serialize celebrations and hold while blockers are active
local queue: { { kind: string, play: () -> () } }, blockers: { [string]: boolean }, running = {}, {}, false
local function enqueuePopup(p: { kind: string, play: () -> () })
	for _, q in queue do if q.kind == p.kind then return end end
	table.insert(queue, p)
	if running then return end
	running = true
	task.spawn(function()
		while #queue > 0 do
			local waited = 0
			while next(blockers) ~= nil and waited < 20 do waited += task.wait(0.25) end
			local nextItem = table.remove(queue, 1)
			if nextItem then nextItem.play() end
		end
		running = false
	end)
end
```

## Notification Toast and Platform Alert Systems

### Choosing Among the 8 Notification Channels

| Channel | Lifetime | Use For | Avoid For |
| --- | --- | --- | --- |
| Floating number | `0.6–1.2 s` | Damage, coin/XP gains (pooled `<= 12`, `UnreliableRemoteEvent`) | Errors or text sentences |
| Toast | `2.5–7 s` | Passive confirmations, unlocks, pickups | Form errors (use inline) or must-click actions (use inbox) |
| Banner | `2–4 s` | Queued major events, wave start, server announcements | Routine loot spam |
| Inline status | Persistent | Form validation, disabled-button reasons, cooldown state | Global server events |
| Modal | Blocking | Destructive or irreversible confirmations only | Passive info |
| Inbox / log | Persistent | Offline earnings, trades, actionable rewards | Transient buffs |
| Chat system message | Chat scroll | Optional echo via `TextChannel:DisplaySystemMessage` | Sole delivery (chat may be hidden/restricted) |
| Out-of-experience | Offline push | High-value return hooks (cap `1/day/user/experience`) | First-join opt-in prompts |

### Queueing, Reading-Time Lifetime, Merging, and Preemption

Drive all notifications through one data-driven `NotificationKinds` table (`channel`, `priority` `1..4`, `merge`: `none`/`sum`/`replace`/`count`, `mergeWindow`, `minTime`, `sound`, `locKey`). The server sends `{ kind, key, params, amount }`—**never formatted English**—coalesces non-amount duplicates (`MIN_GAP = 0.25 s`), summarises burst loot (`LootSummary`), filters other players' names/text with `TextService`, and throttles `MessagingService` cross-server drops to the top `1–2` rarities only.

- **Visible & waiting caps:** `2–3` visible on phone, `3` tablet, `4–5` PC/console; `8–10` waiting; drop stale `priority <= 1` items after `12–15 s`.
- **Lifetime & hover pause:** `math.clamp(1.6 + words * 0.3, minTime or 2.5, 7)` (~200 wpm); pause countdown while hovered, touched, or gamepad-selected.
- **Capped merging:** Index both visible and waiting toasts by `byKey` (`kind:key`); on merge, sum amount or increment `(x3)` and extend expiry by `+0.75 s` **capped at `shownAt + 7 s`** so passive income never creates an immortal toast.
- **Preemption & perf:** Higher priority evicts the oldest lowest-priority visible toast; priority `4` bypasses the popup gate. Run the `0.1 s` tick loop **only** while `#visible > 0 or #waiting > 0` (`0` idle cost). Animate slot `Position` directly instead of letting `UIListLayout` snap-jump. Rate-limit routine toast SFX to `<= 1` per `0.5 s`. Place top-right on PC and top-centre/upper-right on phone (never bottom-right). Stress-test by firing every kind `10x` in one frame.

```lua
--!strict
local function toastLifetime(text: string, minTime: number?): number
	local words = select(2, string.gsub(text, "%S+", ""))
	return math.clamp(1.6 + words * 0.3, minTime or 2.5, 7)
end

-- Server coalescer: drop duplicate non-amount notifications within 0.25 s
local lastSent: { [Player]: { [string]: number } } = {}
local function sendNotify(remote: RemoteEvent, player: Player, kind: string, key: string, params: { [string]: any }?, amount: number?)
	local per = lastSent[player] or {}
	lastSent[player] = per
	local k, now = kind .. ":" .. key, os.clock()
	if amount == nil and per[k] and now - per[k] < 0.25 then return end
	per[k] = now
	remote:FireClient(player, kind, key, params or {}, amount)
end
```

### Platform Channels (`SetCore` and `ExperienceNotificationService`)

- **`StarterGui:SetCore("SendNotification", { Title, Text, Icon, Duration, Button1, Button2, Callback = BindableFunction })`:** LocalScript only; wrap in `pcall` with retry for early CoreScript registration races. Reserve for system/debug notices.
- **Out-of-experience notifications:** Prompt with `ExperienceNotificationService:CanPromptOptInAsync()` and `PromptOptIn()` at a moment of value (not first join) and listen to `OptInPromptClosed`. Deliver from your backend via Open Cloud User Notifications API (requires opted-in user `>= 13`, experience `>= 100` visits, not moderated, max `1/day/user/experience`).

## Race HUD Minimap Projection and Fog of War

### Server-Synced Race HUD Telemetry

Avoid per-frame server replication by reading player/workspace attributes (`RacePosition`, `RaceLap`, `RaceLapStartedAt`, `RaceWrongWay`, `BestLap`, `RaceState`, `RaceEndsAt`) and firing one reliable remote per gate crossing `{ gate, lapTime, deltaToBest }`:

- **Lap timer:** Compute `workspace:GetServerTimeNow() - RaceLapStartedAt` locally (never `os.clock()`, which drifts from server time); format `string.format("%d:%06.3f", mins, secs)` in monospaced `Font.fromEnum(Enum.Font.RobotoMono)`, caching `lastText` before assigning `.Text`. Round race countdowns **up** so `"1"` holds until `"GO"`.
- **Splits & position:** Show split deltas for `~2.5 s` with explicit `+`/`-` signs and colour-blind safe colours (raw sector time if no best exists). Debounce rank changes `0.3 s` client-side (snap immediately at finish line) and localize ordinals.
- **Speedometer:** Read driver-owned `chassis.AssemblyLinearVelocity` flattened to XZ, multiply by one documented `DISPLAY_SCALE`, smooth frame-rate independently (`1 - math.exp(-12 * dt)`), map needle to `-120 + 240 * clamp(shown / maxDisplay, 0, 1)`, and trigger shift light at `90%` redline. Keep speedo above—never under—the mobile throttle thumb.

```lua
--!strict
local RunService = game:GetService("RunService")
local function bindSpeedo(chassis: BasePart, label: TextLabel, needle: GuiObject, maxDisplay: number, scale: number)
	local shown, lastText = 0, ""
	return RunService.PreRender:Connect(function(dt: number)
		local v = chassis.AssemblyLinearVelocity
		local speed = Vector3.new(v.X, 0, v.Z).Magnitude * scale
		shown += (speed - shown) * (1 - math.exp(-12 * dt))
		local txt = tostring(math.floor(shown + 0.5))
		if txt ~= lastText then label.Text = txt; lastText = txt end
		needle.Rotation = -120 + 240 * math.clamp(shown / maxDisplay, 0, 1)
	end)
end
```

### Rotating Minimap Projection and Fog of War

- **One square `MapSpec`:** Define `{ originX, originZ, sizeX, sizeZ }` once (padded to a square so markers never stretch, map up = world **`-Z`**). Project `uv = ((x - originX) / sizeX, (z - originZ) / sizeZ)` and `heading = math.deg(math.atan2(look.X, -look.Z))`.
- **Pan + rotate without anchor drift:** `GuiObject.Rotation` always pivots around element **centre**, not `AnchorPoint`. Pan `mapImage` via `Size = UDim2.fromScale(zoom, zoom)`, `AnchorPoint = uv`, `Position = UDim2.fromScale(0.5, 0.5)` inside a centred parent frame rotated by `-heading`. Place markers as children of `mapImage` at `UDim2.fromScale(uv.X, uv.Y)` (`AnchorPoint 0.5, 0.5`), counter-rotate upright icons by `+heading`, pool marker frames, and update remote racers/players at `10–15 Hz` (local player every frame). **Server must filter hidden enemies** before replicating positions (prevents minimap wallhacks).
- **Clipped circular window:** Put the rotated parent inside a single `CanvasGroup` (`UICorner(0.5, 0)`) and throttle updates to `10–20 Hz` (never 60 Hz; pause minimap while full-screen world map is open).
- **Map surface & fog of war:** Pre-rendered top-down images downscale above `1024 px` (use tiles for huge worlds); `ViewportFrame` minimaps should render block-out geometry only and move only `CurrentCamera`. For fog of war, store a server coarse grid (e.g. `64 x 64`) in the player profile and render via (1) pre-split region overlays (cheapest), (2) a `64 x 64` `EditableImage` alpha mask (`16 KB`, `ResampleMode = Default` soft blur, `WritePixelsBuffer` deltas—requires "Allow Mesh / Image APIs" and **must handle `nil` return** when memory budget is exhausted), or (3) a small frame grid (`<=` a few hundred cells).

## World-Space BillboardGui SurfaceGui and Nametags

### `BillboardGui`, `SurfaceGui`, and `ViewportFrame` Rules

- **`BillboardGui.Size` unit law:** **Scale = world studs** (shrinks with distance); **Offset = screen pixels** (constant screen size). Inside a Scale billboard, size children with Scale + `TextScaled` + `UITextSizeConstraint`. Anchor via a named `Attachment` adornee or `ExtentsOffsetWorldSpace = Vector3.new(0, 1, 0)` + small `StudsOffsetWorldSpace` rather than hardcoded Y offsets.
- **`MaxDistance` and lighting:** `BillboardGui.MaxDistance` defaults to `0` (infinite), and `Instance.new("SurfaceGui")` can also default to `0`—always set `MaxDistance` explicitly (`60–150` studs nameplates, `90–120` enemy bars) and set `LightInfluence = 0` for unlit clarity in dark scenes.
- **`SurfaceGui` texture RAM trap:** At `SizingMode = PixelsPerStud`, a `40 x 20` stud wall at `100 pps` allocates a `4000 x 2000` render surface! Use `50–100 pps` for close terminals, `20–50` for room signs, `5–20` for distant billboards—or set `SizingMode = FixedSize` with an explicit `CanvasSize` budget. Put per-player interactive `SurfaceGui`s in `PlayerGui` with `Adornee` set to the world part; use `ProximityPrompt` instead of clickable moving billboards.
- **`ViewportFrame` budget:** Frame models from `Model:GetBoundingBox()`, place animated rigs inside a child `WorldModel`, keep **one shared preview viewport** (never one per inventory slot), and pause rotation when closed.
- **Verification gotcha:** Automated screen captures can omit `AlwaysOnTop` billboards—always verify them in a live playtest.

### Trailing Ghost HP Bar and Client-Managed Nametags

Create nametags on the **client** (server billboards replicate identically to everyone except a single `PlayerToHideFrom`, leaking enemy positions). Set `Humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None` on every player (`CharacterAdded`/`StarterCharacter`) and NPC template so default Roblox tags never double-draw.

| Relationship | Visibility Policy | Range | `AlwaysOnTop` |
| --- | --- | --- | --- |
| Self | Hidden (show in HUD) | — | No |
| Party / squad | Name + HP bar | `200–300` studs | Yes |
| Teammate | Name + bar when damaged (dimmed through walls) | `~120` studs | Optional |
| Neutral | Name only, occluded | `60–80` studs | No |
| Enemy | Optional name + bar when damaged & in LOS | `~50` studs | **NEVER** (anti-wallhack) |
| Stealthed | Hidden (withhold replication on server if critical) | `0` | No |

Run one client refresh loop every `0.3 s` ranking candidates by distance, capping full tags at `MAX_FULL = 16` (party/targeted first, remainder `NameOnly`), and doing at most `1` camera-to-head LOS raycast per enemy per tick. Update HP fills via `Humanoid.HealthChanged` (hold ghost bar `0.35 s`, slide `0.45 s` `Quad Out`). Display `Player.DisplayName` (filter custom titles via `TextService`), build world tags via `CollectionService` (`GetInstanceRemovedSignal` cleans up streamed-out models), and stress-test with `50` dummy rigs on a low-end phone.

```lua
--!strict
local TweenService = game:GetService("TweenService")
local SLIDE = TweenInfo.new(0.45, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

local function bindGhostHp(fill: Frame, ghost: Frame)
	local current, pending: thread? = 1, nil
	return function(frac: number)
		frac = math.clamp(frac, 0, 1)
		fill.Size = UDim2.fromScale(frac, 1)
		if frac >= current then ghost.Size = fill.Size; current = frac; return end
		current = frac
		if pending then task.cancel(pending) end
		pending = task.delay(0.35, function()
			pending = nil
			TweenService:Create(ghost, SLIDE, { Size = UDim2.fromScale(current, 1) }):Play()
		end)
	end
end
```

## Off-Screen Waypoints and Tutorial UI Guidance

### Off-Screen Objective Marker Math and Driver

Use `BillboardGui` only for on-screen labels; use a pooled `ScreenGui` (`<= 8–12` active markers) driven by a single `RunService:BindToRenderStep("ObjectiveMarkers", Enum.RenderPriority.Camera.Value + 1, ...)` (updating in `Heartbeat` lags one frame behind fast camera turns):

- **Inset matching:** `Camera:WorldToViewportPoint(world)` matches `ScreenGui.IgnoreGuiInset = true` (or `ScreenInsets.None`); `Camera:WorldToScreenPoint(world)` matches `IgnoreGuiInset = false`. Mismatching shifts every marker vertically by the topbar height.
- **Behind-camera mirror flip:** When `p.Z < 0`, X/Y are inverted—negate `dir = -dir` (fallback `Vector2.new(0, 1)` when directly behind). Clamp to safe-area box minus marker size + `8–16 px` margin (excluding phone thumbstick/jump/minimap zones).
- **Arrow rotation & distance:** Rotate **only** the arrow child (`atan2(dir.Y, dir.X) + 90°` for up-pointing art) so distance text stays upright. Measure distance from the **character** (camera zoom causes jumps), format integers `< 100` and steps of `10` above (`1 stud = 0.28 m`) at `4–10 Hz`, and fade out under `~10` studs.
- **Streaming & anti-ESP:** Replicate objective `Vector3` coordinates (not `Instance` refs that vanish under `StreamingEnabled`). Never send unpinged enemy positions; run occlusion raycasts at `2–5 Hz` per marker, never 60 Hz.

```lua
--!strict
local function projectMarker(camera: Camera, world: Vector3, insetPx: number): (Vector2, boolean, number)
	local vp = camera.ViewportSize
	local p, onScreen = camera:WorldToViewportPoint(world)
	local centre, pos = vp / 2, Vector2.new(p.X, p.Y)
	if onScreen and p.Z > 0 then return pos, false, 0 end
	local dir = pos - centre
	if p.Z < 0 then dir = -dir end
	if dir.Magnitude < 1e-3 then dir = Vector2.new(0, 1) end
	local halfW, halfH = centre.X - insetPx, centre.Y - insetPx
	local scale = math.min(halfW / math.abs(dir.X + 1e-6), halfH / math.abs(dir.Y + 1e-6))
	return centre + dir * scale, true, math.deg(math.atan2(dir.Y, dir.X)) + 90
end
```

### FTUE Metrics and 9 Tutorial Guidance Patterns

- **Pacing targets:** Join-to-control `<= 10 s` (`12 s` load cap), first action `10–20 s`, first reward `< 60 s` (Discovery penalises `< 60 s` and `1–3 min` bounces), objective text `<= 8 words`, stuck hint after `6–10 s` of zero progress, `>= 3` core-loop completions in `5 min`, full tutorial `< 3 min`, early step retention `>= 90%`, completion `>= 70%`.
- **Server-owned state:** Never let the client declare a step complete; save completed **step IDs** (never array indices) on the server, version `AnalyticsService` funnels when steps change, top players up to exact price before purchase steps so economy cannot softlock, and have server-side Skip grant skipped step rewards once.
- **9 teach-by-doing step patterns:** (1) Do it once, (2) Repeat `3–10` times pointing nearest target only, (3) Try first + delayed stuck hint, (4) Already done server pre-check, (5) Contextual just-in-time tip, (6) Progressive HUD button reveal (`TutHook` attribute, spotlight `DisplayOrder` `204`, hand `205` in the button's exact coordinate space so scaled phones don't drift), (7) Optional non-gating social step, (8) Short skippable server moment, (9) Pre-funded affordable purchase.
- **World guidance matrix:** `Beam` (`FaceCamera = true`, character attachment -> `workspace.Terrain` attachment) for off-screen/distant goals; `Highlight` (`DepthMode = Occluded`, engine cap `255`, keep `1`/step for mobile perf) for look-alike targets; `ProximityPrompt` for auto-glyph walk-ups; off-screen edge arrow; short interruptible camera nudge (disabled under `ReducedMotionEnabled`). Rebuild guidance on `Player.CharacterAdded` and fade cues once the player acts unaided.
