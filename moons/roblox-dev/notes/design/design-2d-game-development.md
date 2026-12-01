---
title: Design 2D Game Development reference
---

<!-- tldr:start -->
Roblox 2D and 2.5D game development reference: GUI 2D vs locked-camera 2.5D selection and 3-lock PlaneConstraint side-scroller setup, RunService.PreRender fixed-step ScreenGui engine with pooled ImageLabels and pixel-stepping platformer physics, blur-free Aseprite pixel art pipeline and ImageRectOffset SpriteAnimator, Tiled 0xF0000000 GID chunked tilemaps, Camera2D, ScaleType.Tile parallax, AssetService:CreateEditableImage RGBA pixel buffers, and deterministic 2D multiplayer over 900-byte buffer UnreliableRemoteEvent snapshots.
<!-- tldr:end -->

## Choosing 2D vs 2.5D and Locked-Plane Side-Scrollers

Choose **GUI 2D** (`1–3 weeks` prototype, `100–300` live GUI particles on mid phones) for authentic pixel art, tight integer-pixel collision, or embedded minigames (`ResetOnSpawn = false`, pause loop when closed, server-validate rewards). Choose **Locked-Camera 2.5D** (`2–5 days` prototype) when you need native Roblox multiplayer, 3D lighting/`ParticleEmitter`s, or existing avatars.
- **GUI rotation & scaling gotchas:** `GuiObject.Rotation` pivots around center (not `AnchorPoint`), breaks clipping on rotated parents/rounded corners (never rotate the playfield for shake), and `UIScale` scales `UIStroke`/text (keep HUD in a separate `ScreenGui`).

### Locked-Camera 2.5D Side-Scroller (3 Mandatory Locks)

Gameplay lives on X/Y at `Z = PLANE_Z`; camera sits at `+Z` looking `-Z` (`RightVector = +X`). Use `Camera.FieldOfView` `15–30 deg` (`20–40` compromise; no orthographic camera) with distance `d = (viewHeight / 2) / tan(FOV / 2)` (`40` stud height @ `25 deg` -> `~90` studs).
1. **Body lock (`PlaneConstraint`, never deprecated `Plane`):** Place one shared `Attachment` under `workspace.Terrain` oriented with `CFrame.fromMatrix(Vector3.new(0, 0, PLANE_Z), Vector3.zAxis, Vector3.yAxis)` (X axis = plane normal = world Z). On spawn, `PivotTo` the character onto `PLANE_Z`, attach `PlaneConstraint` to `HumanoidRootPart`, disable player-to-player collision via collision groups (tiny cosmetic Z offset avoids z-fighting), keep knockback `Z = 0`, and run a `0.5 s` server watchdog snapping drift `> 2` studs. Keep walkable depth `8–16` studs.
2. **Input lock:** Feed only world X to `humanoid:Move(Vector3.new(moveX, 0, 0), false)` + `humanoid.Jump = true` (gamepad `Thumbstick1` deadzone `0.25`, touch buttons `>= 60–80` px). Note: `PlayerModule:GetControls():Disable()` is unofficial and expected to break when Roblox's Input Action System becomes default — plan to disable the default movement `InputContext`.
3. **Camera lock (`BindToRenderStep` at `Enum.RenderPriority.Camera.Value`, never `Heartbeat`):** Re-assert `CameraType.Scriptable`, snap Y on landing (`FloorMaterial ~= Air`) unless rising/falling past bounds, apply `2–4` stud deadzone + eased look-ahead, **clamp target to level bounds before smoothing** (`1 - math.exp(-k * dt)`), and update both `camera.CFrame` and **`camera.Focus`** (prevents LOD/lighting pops). Place an `AudioListener` on the character (replacing legacy `SoundService:SetListener`) and check `StreamingMinRadius` at long camera distances.

## ScreenGui 2D Engine and Platformer Collision Physics

### Fixed-Timestep Loop and Pooled Renderer

Use `RunService.PreRender` (supersedes deprecated `RenderStepped`) with a spiral-of-death guard (`60 Hz` default, `120 Hz` fighting, `30 Hz` puzzle; budget `< 1 ms/step` on mid phones; never yield inside `step`):

```lua
--!strict
local RunService = game:GetService("RunService")

local function startLoop(fixedDt: number, maxSteps: number, step: (number) -> (), render: (number, number) -> ())
	local acc = 0
	return RunService.PreRender:Connect(function(frameDt: number)
		acc += math.min(frameDt, fixedDt * maxSteps)
		local steps = 0
		while acc >= fixedDt and steps < maxSteps do
			step(fixedDt)
			acc -= fixedDt
			steps += 1
		end
		if acc > fixedDt then acc = fixedDt end -- drop excess backlog
		render(acc / fixedDt, frameDt)
	end)
end
```

- **World & Renderer:** Keep entities in plain arrays with `prevX/prevY` copied at start of `step` (set both on teleport) and O(1) deferred swap-remove (never rely on array order for Z). Prewarm a pool of `ImageLabel`s (`Visible = false`, kept parented, `< 200` active changing GuiObjects comfortable, `200–600` ok with dirty checks, `> 1,000` risky), snap camera first (`camX = math.round(r.camX)`), position entities at `math.round(ix) - camX`, cull with `8` px margin, and quantize Y-sort `ZIndex = y // 4`.

### Pixel-Stepping Tile Collision and Platformer Feel

Resolve **X then Y** separately (resolving together snags seams). Store integer `x, y, w, h` + fractional `remX, remY`; step 1 logical pixel at a time (`math.round(rem)`), zeroing `rem` on collision. Use floor division `//` for negative coords and inclusive range `x // ts` to `(x + w - 1) // ts`. One-way platforms trigger only when `dir == 1`, `(y + h) % ts == 0`, and `now >= ignoreOneWayUntil` (`+0.2 s` on drop-through).
- **Jump derivation (`16 px` tiles, `60 Hz`):** From desired height `h` (`3–4.5` tiles, e.g., `56 px`) and apex time `t` (`0.30–0.45 s`, e.g., `0.38 s`): **`g = 2h / t^2`** (`775.6 px/s^2`), **`v = 2h / t`** (`294.7 px/s`).
- **Tuning defaults:** Run `90–150 px/s`, ground accel `0.05–0.12 s`, decel `0.04–0.10 s`, air accel `50–80%`, fall gravity mult `1.5–2.5`, one-shot jump-cut mult `0.4–0.5`, max fall `250–400 px/s`, coyote `0.06–0.10 s` (zero on jump), jump buffer `0.08–0.15 s`, ceiling corner nudge `2–4 px`, invuln `0.5–1.5 s`.
- **Moving platforms & stomps:** Move platforms by integer delta -> carry riders (detected *before* moving) -> resolve crush -> step player. Stomp checks `vy > 0` and **`prevY + h <= enemy.y`**. Fast projectiles (`~30 px/step`) should use swept/ray checks instead of 1-px stepping.

## Pixel Art Pipeline and ImageRectOffset Animation

### Exporting Without Blur

Roblox GUI texture safe ceiling is **`1024 x 1024`** (`4 MB` RGBA; larger textures risk downscaling which breaks every `ImageRectOffset`). Virtual resolutions dividing 1080p/720p cleanly: `320 x 180`, `384 x 216`, `256 x 144`.
- **Aseprite CLI:** `aseprite -b hero.aseprite --sheet hero.png --data hero.json --format json-array --sheet-type packed --shape-padding 2 --extrude --list-tags --ignore-empty --merge-duplicates` (hard alpha only — partial alpha makes dark fringes; omit `--scale` for GUI). Convert JSON at build/editor time to a `table.freeze` Luau `Atlas` module, adding **`+ 1`** to 0-based `meta.frameTags`.
- **Integer scaling nuance:** Either scale each sprite directly (`UDim2.fromOffset(w * scale, h * scale)` with `math.round(px + f.ox) * scale` — avoids `UIScale` text/stroke scaling and sub-pixel rounding issues) OR use an integer `UIScale` (`s = math.max(1, math.floor(math.min(avail.X / W, avail.Y / H)))`) on a dedicated `World` Frame with HUD in a separate `ScreenGui`. Always set `ResamplerMode.Pixelated` and `ScaleType.Stretch`.
- **3D pixel art:** `Decal`/`Texture`/meshes lack nearest-neighbor filtering -> use `SurfaceGui` + pixelated `ImageLabel` (`CastShadow = false`), pre-scale `8x/16x`, or use voxel geometry. Watch `IsLoaded` in dev (tiny sprites can get moderation-declined; split sheets by feature).

### `ImageRectOffset` Frame Animator

`ImageRectOffset` and `ImageRectSize` are in **stored image pixels**; setting either size dimension to `0` renders the entire sheet. Never swap `Image` per frame (flickers on first play). Horizontal mirroring via `ImageRectOffset(f.x + f.w, f.y)` + `ImageRectSize(-f.w, f.h)` is an undocumented community technique (test in target build; fails for asymmetric art). `ImageColor3` only multiplies (use white silhouette frames for hit-flash).

```lua
--!strict
export type Clip = { frames: { number }, loop: boolean, events: { [number]: string }? }
export type AnimState = { clip: Clip, pos: number, t: number, speed: number, finished: boolean }

local function stepAnim(s: AnimState, durations: { number }, dt: number, outEvents: { string })
	if s.finished then return end
	s.t += dt * s.speed
	local guard = 0
	while guard < 64 do
		local frameIdx = s.clip.frames[s.pos]
		local dur = math.max(durations[frameIdx], 1 / 240)
		if s.t < dur then break end
		s.t -= dur
		guard += 1
		if s.pos < #s.clip.frames then
			s.pos += 1
		elseif s.clip.loop then
			s.pos = 1
		else
			s.finished = true
			return
		end
		local ev = s.clip.events and s.clip.events[s.pos]
		if ev then table.insert(outEvents, ev) end
	end
end
```

Run `stepAnim` in the fixed step, emit position-1 events inside `play()`, and guard locomotion `play()` calls so they do not restart every tick.

## Tilemaps Parallax and EditableImage Pixel Buffers

### Tiled Maps, Chunking, Camera2D, and Parallax

Separate **Collision** (`0` empty, `1` solid, `2` one-way, `3` hazard), **Visual** layers, and **Objects**; tile IDs must be append-only and level-versioned. Always strip all 4 Tiled GID bits (`0xF0000000`, including hex bit `0x10000000`):

```lua
--!strict
local function decodeGid(raw: number): (number, boolean, boolean, boolean)
	return bit32.band(raw, bit32.bnot(0xF0000000)),
		bit32.btest(raw, 0x80000000), bit32.btest(raw, 0x40000000), bit32.btest(raw, 0x20000000)
end
```

- **Chunked rendering:** Build `16 x 16` tile chunk `Frame`s (skips empty tiles, keeps a 1-chunk margin ring around viewport to stop thrash, dirty-checks `Position` -> `2–6` writes/frame; keep animated tiles outside static chunks). Pre-bake rotated/flipped tiles instead of rotating `ImageLabel`s. For 2.5D tile-to-Part conversion, run 2D greedy rectangle merging (cap well below `2,048` studs/axis) and flip Y.
- **Camera2D & Parallax:** Deadzone (`32 x 48`), look-ahead (`40`), follow only on ground or `|py - cy| > viewH * 0.35`, ease region bounds over `0.3–0.5 s`, apply whole-pixel shake (`2–4` px) **after** camera snap. For parallax, use one `ImageLabel` per layer with `ScaleType.Tile`, `Size = UDim2.fromOffset(viewW + tileW, tileH)`, wrapping via `x = -(math.round(camX * fx) % tileW)` (`factorY ≈ 0.25 * factorX`) scaled by a comfort slider.

### `EditableImage` Pixel Buffers

Enable **Allow Mesh / Image APIs** in Experience Settings or creation fails live. Max size is **`1024 x 1024`** (immutable; default `512 x 512`; `320 x 180` = `225 KB`, `512 x 512` = `1 MB`). **Hard display cap: only 1 `EditableImage` refreshes visually per frame** (composite dynamic effects into one framebuffer and drive animations from `RunService.PreRender`, not deprecated `RenderStepped`). Always `pcall` creation, build a fallback for `nil` (device RAM cap), `Destroy()` when done, and never read collision from `ReadPixelsBuffer` (keep a `1 B/px` solidity mask).

```lua
--!strict
--!native
local AssetService = game:GetService("AssetService")

local function createFramebuffer(w: number, h: number)
	local ok, img = pcall(function()
		return AssetService:CreateEditableImage({ Size = Vector2.new(w, h) })
	end)
	if not ok or not img then return nil end
	local pixels = buffer.create(w * h * 4) -- RGBA, little-endian u32 = 0xAABBGGRR
	return {
		image = img,
		pixels = pixels,
		w = w,
		h = h,
		setPixel = function(x: number, y: number, r: number, g: number, b: number, a: number)
			local u32 = bit32.bor(r, bit32.lshift(g, 8), bit32.lshift(b, 16), bit32.lshift(a, 24))
			buffer.writeu32(pixels, (y * w + x) * 4, u32)
		end,
		present = function()
			img:WritePixelsBuffer(Vector2.zero, Vector2.new(w, h), pixels)
		end,
		attach = function(label: ImageLabel)
			label.ImageContent = Content.fromObject(img)
			label.ResampleMode = Enum.ResamplerMode.Pixelated
		end,
	}
end
```

Note the opposite opacity conventions: buffer alpha uses `255 = opaque`, whereas primitive `DrawRectangle`/`DrawCircle`/`DrawLine` take transparency (`0 = opaque`). `EditableImage` does not replicate server->client — replicate seeds, strokes, or crater `{x, y, r}` diffs.

## 2D Multiplayer Server Authority and Buffer Snapshots

GUI objects never replicate automatically. Pick one architecture: **Server Simulation + Snapshots** (competitive real-time), **Client Authority + Server Checks** (casual co-op: validate `maxSpeed * elapsed * 1.2 + slack` and tile solidity), or **Discrete Commands over reliable `RemoteEvent`** (turn-based/cards/puzzle). For single-player leaderboards, send a per-step input mask log (`3,600 B` raw per 60 s @ 60 Hz) and replay headless on server.

### Deterministic Shared Sim and `900`-Byte Packet Layout

Put `Shared.Sim` in `ReplicatedStorage`: fixed `dt = 1 / 60`, `Random.new(seed)` stored in state, numeric array loops only (never `pairs` on dicts), zero clock reads, and triangle-wave moving platforms as pure functions of `tick`.
- **Server (`RunService.Heartbeat`):** Step at `60 Hz` (`< 0.5 ms`/match), consume **exactly 1 input/player/tick** (consuming all queued enables speed hacks; cap `MAX_QUEUED = 8`; repeat `lastMask` on drop), and send snapshots every `3` ticks (`20 Hz`) over `UnreliableRemoteEvent`.
- **Packet budget:** `UnreliableRemoteEvent` drops packets above `1,000 B` (design for **`<= 900 B`**; remote rate cap `~500 req/s` per client):
  - **Header (`13 B`):** `f64` serverTime (`workspace:GetServerTimeNow()`), `u32` tick, `u8` count.
  - **Per entity (`9 B`):** `u16` id, `u16` x (`half-px`: `0..32,767` px), `u16` y (`half-px`), `u8` sprite, `u8` frame, `u8` flags.
  - **Per-player tail (`12 B`):** `u32` ackSeq, `f32` vx, `f32` vy (include exact `f32` pos or `0.5 px` tolerance plus coyote/dash timers if reconciling to stop 1-px shimmer).
  - **Capacity:** `(900 - 13 - 12) // 9 = 97` entities (`40` entities @ `20 Hz` = `7.5 KB/s` downstream/player).
- **Client inputs (`5 + count` bytes):** `u32` firstSeq, `u8` count (`1..8`), `u8` redundant last `4` input masks (server validates `len == 5 + count`).

```lua
--!strict
local HEADER, PER_ENT, TAIL = 13, 9, 12

local function writeSnapshotBody(serverTime: number, tickNum: number, ents: { any }): buffer
	local count = math.min(#ents, (900 - HEADER - TAIL) // PER_ENT)
	local b = buffer.create(HEADER + count * PER_ENT + TAIL)
	buffer.writef64(b, 0, serverTime)
	buffer.writeu32(b, 8, tickNum)
	buffer.writeu8(b, 12, count)
	for i = 1, count do
		local e, off = ents[i], HEADER + (i - 1) * PER_ENT
		buffer.writeu16(b, off, e.id)
		buffer.writeu16(b, off + 2, math.clamp(math.round(e.x * 2), 0, 65535))
		buffer.writeu16(b, off + 4, math.clamp(math.round(e.y * 2), 0, 65535))
		buffer.writeu8(b, off + 6, e.sprite)
		buffer.writeu8(b, off + 7, e.frame)
		buffer.writeu8(b, off + 8, e.flags)
	end
	return b
end
```

### Interpolation and Client Reconciliation

- **Remote entities:** Buffer up to `16` snapshots, discard out-of-order `snap.tick <= lastTick`, and interpolate at `workspace:GetServerTimeNow() - 0.1` (`INTERP_DELAY = 0.1 s` = 2 intervals @ `20 Hz`; never extrapolate remote players into walls). Implicit full snapshots avoid ghost leaks from dropped spawn/despawn events.
- **Local player:** Prune input history `seq <= ackSeq`, rewind to server state, replay pending inputs via `Shared.Sim`, smooth `1–2 px` errors over `~100 ms` (`1 - math.exp(-k * dt)`), and snap errors `> 1` tile.
