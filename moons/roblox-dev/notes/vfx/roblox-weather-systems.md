---
title: Roblox Weather Systems reference
---

<!-- tldr:start -->
Complete reference for synchronized Roblox weather systems: server-authoritative weather state machine and deterministic slot-aligned attributes, single-controller client smoothstep blending, camera-local two-layer rain with roof/interior occlusion, pooled raycast splashes and wet surfaces, mobile-safe snow, blizzard, sandstorm and ash Atmosphere/particle recipes, and seeded midpoint-displacement lightning with speed-of-sound thunder delay, WCAG 2.3.1 flash caps, and telegraphed hazard strikes.
<!-- tldr:end -->

## Weather State Machine and Replication

### Ownership Split and Commit Ordering
- **Server Weather Director:** writes only 4 `Workspace` attributes (`WeatherFrom`, `WeatherState`, `WeatherStart`, `WeatherBlend`). Never touches `Lighting`, emitters, or audio (server `Lighting` tweens replicate every step and cause bandwidth spikes and choppy fades).
- **Server Gameplay Hooks:** read server weather state directly for `grip`, `sight`, and `hearing` multipliers; never trust client weather state.
- **Single Client Renderer:** owns `Lighting`, `Atmosphere`, `Clouds`, `Workspace.GlobalWind`, precipitation, and weather audio. Route day curve, zone moods, weather, and cutscenes through one client controller to prevent flicker.
- **Commit ordering:** write `WeatherFrom`, `WeatherStart`, and `WeatherBlend` **before** `WeatherState`, and have clients listen only to `Workspace:GetAttributeChangedSignal("WeatherState")`.
- **Late-joiner sync:** compute `WeatherStart = slot * SLOT + EPOCH` (not `now`) so servers starting at different times agree on blend progress:
  `t = math.clamp((Workspace:GetServerTimeNow() - WeatherStart) / math.max(WeatherBlend, 0.01), 0, 1)`
  `alpha = t * t * (3 - 2 * t)` (smoothstep).

### State Graph and Deterministic Forecast (`WeatherDefs` + `WeatherDirector`)
Require severe states to pass through milder steps (`Clear -> Overcast -> Rain -> Storm`). Attach `blendIn` to the **target** state:
```lua
--!strict
export type WeatherDef = {
	weight: number, minDuration: number, maxDuration: number, blendIn: number,
	next: { string }, gameplay: { grip: number, sight: number, hearing: number },
}
local Defs: { [string]: WeatherDef } = {
	Clear    = { weight = 5, minDuration = 240, maxDuration = 480, blendIn = 20, next = { "Overcast" },          gameplay = { grip = 1,   sight = 1,    hearing = 1   } },
	Overcast = { weight = 3, minDuration = 120, maxDuration = 300, blendIn = 25, next = { "Clear", "Rain" },     gameplay = { grip = 1,   sight = 0.9,  hearing = 1   } },
	Rain     = { weight = 2, minDuration = 120, maxDuration = 240, blendIn = 15, next = { "Overcast", "Storm" }, gameplay = { grip = 0.8, sight = 0.75, hearing = 0.8 } },
	Storm    = { weight = 1, minDuration = 60,  maxDuration = 150, blendIn = 10, next = { "Rain" },              gameplay = { grip = 0.7, sight = 0.55, hearing = 0.6 } },
}
```
- **Deterministic cross-server seed:** `SLOT = 120` s, fixed post-launch `EPOCH = 1_767_225_600`, `UNIVERSE_SALT = 7331`. Re-anchor every `64` slots (`anchor = slot - (slot % 64)`) from `"Clear"`, stepping `Random.new(s * 92821 + UNIVERSE_SALT)` with `0.35` transition chance per slot, polled every `1 s`. Gate QA/live-ops `Workspace:GetAttribute("ForceWeather")` to developers on the server.

### Client Looks Table and Channel Ordering
```lua
type Look = { density: number, haze: number, cover: number, wind: Vector3, rain: number }
local Looks: { [string]: Look } = {
	Clear    = { density = 0.30, haze = 0.5, cover = 0.45, wind = Vector3.new(4, 0, 2),  rain = 0   },
	Overcast = { density = 0.38, haze = 1.5, cover = 0.75, wind = Vector3.new(8, 0, 3),  rain = 0   },
	Rain     = { density = 0.45, haze = 2.5, cover = 0.85, wind = Vector3.new(12, 0, 4), rain = 0.6 },
	Storm    = { density = 0.55, haze = 4.0, cover = 0.95, wind = Vector3.new(22, 0, 8), rain = 1   },
}
```
- Sequence transitions naturally: clouds -> haze -> precipitation (e.g., start rain at `alpha = 0.4`) -> sound. Swap skybox/textures at `alpha = 0.5` behind haze. Note `Workspace.GlobalWind` moves `Clouds`, terrain grass, and all `WindAffectsDrag` emitters.

## Rain Splashes Roof Occlusion and Wet Surfaces

### Camera-Local Host and Two-Layer Rain Emitters
- Spawn a client-only invisible host `Part` (`Anchored = true`, `CanCollide/CanQuery/CanTouch = false`), sized `70 x 4 x 70` studs, positioned `~25` studs above `CurrentCamera`.
- **Snap host position every `RenderStepped`—never lerp** (lerping makes rain drift sideways on turns). Lead fast cameras (e.g., vehicles at `100` studs/s) by `velocity * 0.3`.
- **Keep `LockedToPart = false`** (`true` turns rain into a sliding screen overlay).
- Use two layers instead of one dense box: a small near box with fewer larger blurry drops, plus a wider far box with thinner higher-transparency streaks.
- Starting `ParticleEmitter` settings: `Shape = Box`, `ShapeStyle = Volume`, `EmissionDirection = Bottom`, `Speed = 60–80`, `Lifetime = 0.5–0.8`, `Orientation = VelocityParallel` (tilts automatically with wind), `Size = 0.08–0.12`, `Squash = 2–3`, `Transparency = 0.4–0.7`, `LightEmission = 0..0.2` (higher glows at night), `WindAffectsDrag = true`, `Drag ~ 0.5`, `Rate = intensity * maxRate`.

### Roof and Interior Occlusion
- **Preferred:** authored interior zone volumes fade emitter `Rate` to `0` and cross-fade to a muffled indoor rain loop over `~0.5 s`.
- **Raycast fallback:** cast `60` studs straight up from `camPos` every `0.2 s` (`IgnoreWater = true`, excluding character + rain folder) and ramp rate down over `0.3 s` on hit. Under trees/lattices, cast 3 rays in a small triangle requiring `>= 2` hits (or place foliage in an ignored collision group). On narrow eaves, optionally shrink the host slab when a roof sits within `10` studs.

### Pooled Raycast Splashes (`< ~100` Raycasts/sec)
Pool `8–16` `Attachment`s on one anchored helper part. Every `0.05–0.1 s`, pick `2–8` uniform disc points (`radius = 35 * math.sqrt(rng:NextNumber())`), cast down `80` studs from `center + (dx, 40, dz)`, skip sheltered/`NoRain` hits, move the round-robin attachment to `hit.Position + hit.Normal * 0.05`, and call `emitter:Emit(2)` (`Lifetime 0.15–0.25 s`, upward `Speed 4–8`, optional flipbook ring; emit water ring when `hit.Material == Enum.Material.Water`):
```lua
--!strict
local Workspace = game:GetService("Workspace")
local rng = Random.new()
local function splashTick(center: Vector3, count: number, emitters: { ParticleEmitter }, params: RaycastParams)
	for i = 1, count do
		local angle = rng:NextNumber(0, math.pi * 2)
		local r = 35 * math.sqrt(rng:NextNumber())
		local hit = Workspace:Raycast(center + Vector3.new(math.cos(angle) * r, 40, math.sin(angle) * r), Vector3.new(0, -80, 0), params)
		local e = emitters[(i - 1) % #emitters + 1]
		if hit and e.Parent and e.Parent:IsA("Attachment") then
			(e.Parent :: Attachment).WorldPosition = hit.Position + hit.Normal * 0.05
			e:Emit(2)
		end
	end
end
```

### Wet Surfaces, Audio, and Comfort Tiers
- **Wetness lag:** begin darkening `~10 s` after rain starts; dry over `~60 s` after rain stops. Combine `ColorCorrectionEffect` (lower brightness, slight desaturation, cooler tint), higher `Atmosphere.Haze` / lower `Glare`, faded pre-placed puddle decals, raised `Terrain.WaterWaveSize`/`WaterWaveSpeed`, and optional client-local `MaterialService:SetBaseMaterialOverride` (preload `MaterialVariant`s via `PreloadAsync`, swap at `alpha ~0.5`, measure hitch risk in MicroProfiler).
- **Audio & tiers:** tie a non-positional ambience loop to intensity, cross-fading to muffled roof rain (or `AudioFilter` low-pass) when sheltered. Ship `"weather effects: full / reduced / off"` (`reduced` drops near drops and splashes; `off` keeps sound and grade) and cap near-drop opacity so enemies and pickups stay readable.

## Snow Blizzard Sandstorm and Ash Recipes

### Air-First Rule and Engine Caveats
Sell slow or dense storms through **air** (`Atmosphere`, `Clouds`, `GlobalWind`, `ColorCorrectionEffect`, sound) first so quality tiers scale only `layers` particle rates and storms remain legible even with particles off:
- Adding an `Atmosphere` hides legacy `Lighting` fog properties. `Atmosphere.Color` barely shows at low `Haze` (e.g., `Haze = 1` reads grey), and `Density > ~0.6` swallows skyboxes and distant terrain (verify objectives/teammates still read).
- `Clouds` **must** be parented under `Workspace.Terrain`.
- **Security:** `Atmosphere` is client-side and exploiters can delete it—never base competitive stealth on client fog alone.

### Atmosphere and Clouds Starting Presets
| Storm | Density | Offset | Color (RGB) | Decay (RGB) | Glare | Haze | Clouds.Cover |
|---|---|---|---|---|---|---|---|
| Clear baseline | `0.30` | `0.25` | `(199,199,199)` | `(106,112,125)` | `0` | `0` | `0.5` |
| Light snow | `0.38` | `0.20` | `(215,225,235)` | `(170,180,195)` | `0` | `1.5` | `0.8` |
| Blizzard | `0.60` | `0.05` | `(235,240,245)` | `(220,225,235)` | `0` | `6.0` | `1.0` |
| Sandstorm | `0.55` | `0.05` | `(200,150,95)` | `(150,100,60)` | `0` | `7.0` | `0.9` |
| Ash fall | `0.48` | `0.10` | `(120,110,100)` | `(80,65,55)` | `0` | `4.0` | `1.0` |

### Per-Storm Particles, Gusts, Ground, and Audio
- **Light snow:** `80 x 4 x 80` host `~30` studs above camera, offset upwind by `GlobalWind * lifetime * 0.5` (`~48` studs at wind `6`, life `8 s`). `Rate 60–150`, `Lifetime 6–9`, `Speed 2–4`, `Size 0.15–0.3`, `RotSpeed -40..40`, `Acceleration (0,-1,0)`, `Drag 1–2`, `WindAffectsDrag = true`, `Orientation = FacingCamera`, `LightEmission 0`, `Brightness 1–1.5` (stays white at dusk). **Never call `Terrain:FillBlock` at runtime** (heavy replicated voxel churn); blend pre-authored `MaterialVariant` swaps or client `Terrain:SetMaterialColor` on `Grass` over minutes, and pool footprint decals (`~20 s` fade). Audio: hushed high-cut wind, drop ambience a few dB, crunch footsteps.
- **Blizzard:** two emitters on one host—streaks (`Rate 400–800` full tier, `Speed 20–35`, `Lifetime 1.5–2`, `VelocityParallel`, `Squash 1–2`, `Size 0.06–0.1`, `Transparency 0.5–0.8`, `Drag 2–3`) + close parallax big flakes (`Rate 20–40`, `Size 0.3–0.5`, `Transparency 0.3`). **Gusts:** every `4–10 s`, lerp `GlobalWind` `+50–80%` over `1 s` and back over `2–3 s` synced with gust one-shot audio and pitch-lifted wind loop (server owns gust schedule if wind affects projectiles).
- **Sandstorm:** primary dust sheets (`Size 8–20`, `Transparency 0.85–0.95`, soft-noise texture, `Rate 10–25`, `Lifetime 3–5`) + sparse fast grains (`Rate 100–200`, `Size 0.04–0.06`) + second low ground-hugging host (`camY - 3`). **Mobile overdraw warning:** large transparent dust sheets can halve phone FPS—keep counts low and cut sheets **first** on low quality tiers. Fade art-placed dune meshes; audio hiss + low rumble + prop rattles.
- **Ash fall:** dark grey snow (`Rate 40–100`, slower `RotSpeed`, optional flutter flipbook) **plus** glowing embers (`Rate 5–15`, `LightEmission 1`, orange-to-dark `Color`, `Lifetime 3–5`, slight upward `Acceleration` early—without embers, ash reads as dirty snow). Pair with red-orange grade/low sun, distant glowing plume, and low rumble + crackle + synced distant booms.

### Quality-Scaled `StormLook` Data Shape
```lua
--!strict
export type StormLook = {
	atmosphere: { density: number, offset: number, haze: number, color: Color3, decay: Color3 },
	cloudsCover: number, wind: Vector3, gustStrength: number,
	layers: { [string]: number }, -- scale ONLY layers rates by quality tier
	grade: { brightness: number, saturation: number, tint: Color3 },
}
```

## Procedural Lightning Thunder Delay and Safety

### Seeded Midpoint Displacement and Segment Pooling
- Server sends `{ seed, position, strikeAt }` (`strikeAt` in `Workspace:GetServerTimeNow()` seconds; `0.05–0.3` ambient strikes/s, or derive from forecast seed with zero remotes). Render bolt visuals only within `~1500` studs; beyond that play distant thunder only.
- Use **`5–6` generations** (`32–64` main segments for `~300`-stud height; `> 7` wastes parts). Start width `1.2`, lateral `offset = length * 0.18` (halved each generation), `12%` branch chance when `width > 0.4` (length `* 0.7`, offset `* 1.5`, width `* 0.45`), and cap total segments (e.g., `120`):
```lua
--!strict
export type Segment = { a: Vector3, b: Vector3, width: number }
local function perpendicular(dir: Vector3, rng: Random): Vector3
	local any = if math.abs(dir.Y) < 0.9 then Vector3.yAxis else Vector3.xAxis
	local p1 = dir:Cross(any).Unit
	local p2 = dir:Cross(p1).Unit
	local t = rng:NextNumber(0, math.pi * 2)
	return p1 * math.cos(t) + p2 * math.sin(t)
end
local function buildBolt(top: Vector3, bottom: Vector3, seed: number, generations: number): { Segment }
	local rng = Random.new(seed)
	local segs: { Segment } = { { a = top, b = bottom, width = 1.2 } }
	local offset = (bottom - top).Magnitude * 0.18
	for _ = 1, generations do
		local nxt: { Segment } = {}
		for _, s in segs do
			local dir = (s.b - s.a).Unit
			local mid = (s.a + s.b) / 2 + perpendicular(dir, rng) * rng:NextNumber(-offset, offset)
			table.insert(nxt, { a = s.a, b = mid, width = s.width })
			table.insert(nxt, { a = mid, b = s.b, width = s.width })
			if #nxt < 120 and rng:NextNumber() < 0.12 and s.width > 0.4 then
				local bEnd = mid + (mid - s.a).Unit * (s.b - s.a).Magnitude * 0.7 + perpendicular(dir, rng) * offset * 1.5
				table.insert(nxt, { a = mid, b = bEnd, width = s.width * 0.45 })
			end
		end
		segs, offset = nxt, offset * 0.5
	end
	return segs
end
```
- **Pool bolt segments—never create ~60 parts per strike.** Pool either anchored `Neon` parts (`Size (w, w, len)`, `CFrame.lookAt(mid, b)`, non-colliding/non-querying, `CastShadow = false`) or `Beam` segments (`FaceCamera = true`, `LightEmission = 1`, 2 `Attachment`s on one anchored part for softer edges).

### Flicker Timing, Speed-of-Sound Thunder, and WCAG 2.3.1 Safety
- **Flicker sequence (`< ~0.3 s` total; longer reads like neon tubing):** `0.00 s` full bolt + peak flash -> `0.05 s` hide branches, main `60%` -> `0.10 s` full bolt second stroke + smaller flash -> `0.18 s` hide (optional faint main afterglow to `0.30 s`). Scale `ColorCorrectionEffect` flash (`Brightness +0.3..+0.5`, cool tint, `0.15–0.3 s` decay) by distance; add `PointLight` for close strikes only; pulse `Atmosphere.Glare` or cloud colour for sheet lightning.
- **Thunder delay:** realistic `343 m/s` at `0.28 m/stud` = **`1225` studs/s** (stylised games often pick `400–700` studs/s so storms feel wider—keep one constant everywhere). Compute delay from **`strikeAt`** (never remote arrival time) so laggy clients never hear thunder before seeing the flash. Select clip by distance (rolloff alone keeps harsh highs): `< 200` studs sharp crack, `200–800` crack + roll, `> 800` low rumble only.
- **WCAG 2.3.1 photosensitivity gate:** hard limit **`<= 3` flashes in any 1-second rolling window** (prefer `<= 1` strong flash per `2–3 s`), keep the 2nd stroke weaker so a multi-stroke bolt counts as one flash, **never** flash full-screen saturated red, and expose a `"reduce flashing"` toggle (dims flash while keeping bolts and thunder):
```lua
--!strict
local recent: { number } = {}
local function allowFlash(now: number): boolean
	for i = #recent, 1, -1 do
		if now - recent[i] > 1 then table.remove(recent, i) end
	end
	if #recent >= 3 then return false end
	table.insert(recent, now)
	return true
end
```
- **Hazard strikes:** telegraph `1–2 s` ahead (`strikeAt = now + telegraph`) with ground ring + rising crackle, bias toward tall/lightning-rod props, exclude lobbies/safe zones, and resolve damage server-side at `strikeAt` via `Workspace:GetPartBoundsInRadius`.
