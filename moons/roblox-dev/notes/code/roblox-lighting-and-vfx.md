---
title: Roblox Lighting and VFX reference
---

<!-- tldr:start -->
Roblox Lighting and VFX production reference: LightingStyle (Realistic/Soft) and PrioritizeLightingQuality replacing deprecated Lighting.Technology, Atmosphere overriding Fog, client-interpolated lighting attributes, GlobalShadows indoor/outdoor rules and low-quality test, camera-parented Post-Processing priority stacks, explicit ParticleEmitter LightInfluence/LightEmission/Brightness defaults, 1024x1024 Flipbook grid rules, ForceField visuals and TakeDamage caveats, and accessible Impact Frames.
<!-- tldr:end -->

## Lighting GlobalShadows and Post-Processing

### `LightingStyle` and `PrioritizeLightingQuality`

- **`Lighting.Technology` is deprecated and not scriptable** (setting it from a script throws an error). Configure lighting per place in Studio using **`LightingStyle`** (`Realistic` or `Soft`) plus **`PrioritizeLightingQuality`**:
  - Former `Future` look -> `LightingStyle = Realistic` + `PrioritizeLightingQuality = true`.
  - Former `Voxel` look -> `LightingStyle = Soft` + `PrioritizeLightingQuality = false`.
- **`PrioritizeLightingQuality`** controls the low-quality degradation trade-off: whether Roblox keeps advanced shadows at the cost of shorter view distance as graphics quality drops. Choose both properties deliberately rather than inheriting template defaults.
- **Global state discipline:** `Lighting` is global state and Edit-mode previews leak into the place. Treat lighting recipes as first drafts and tune them by eye on both phone and PC because materials, colors, and camera angles shift perceived brightness.

### `Atmosphere` vs Legacy Fog and Weather Replication

- When an `Atmosphere` instance exists under `Lighting`, legacy `FogStart`/`FogEnd`/`FogColor` properties are hidden and ignored. Either drive `Atmosphere.Density`/`Haze` or remove the `Atmosphere`.
- **Never tween `Lighting` on the server.** Have the server replicate weather or zone state via attributes and let each client interpolate `Lighting` properties smoothly locally.

### `GlobalShadows` and the No-Shadow Test

- Keep `GlobalShadows = true` unless your stylized art direction explicitly wants flat shadowless shading. Turning `GlobalShadows = false` removes indoor shadow-leak bugs on poorly sealed rooms, but destroys the indoor/outdoor lighting split.
- **Indoors looks as bright as outdoors:** Caused by `GlobalShadows = false` or `Ambient` channels higher than `OutdoorAmbient`. Keep `GlobalShadows = true`, keep `Ambient <= OutdoorAmbient` per channel, and seal interiors with thick enough walls/ceilings.
- **No-shadow readability check:** Drop Studio's Editor Quality Level to `1–3` (or toggle `GlobalShadows = false` briefly) to verify silhouettes and gameplay contrast still read on low-end devices where shadows drop out.

### `Post-Processing`

- **Isolate personal effects from lighting zones:** Parent personal post-processing (`ColorCorrectionEffect`, `BlurEffect` for low-health vignette, hit flash, or ultimate grade) under `workspace.CurrentCamera` and manage them with a **priority stack**. Parenting personal effects under `Lighting` causes lighting zones to overwrite or clash with them.
- **Low-end mobile budget:** Full-screen post-processing and glows cause frame drops on phones during reward bursts; swap to smaller, more opaque substitutes on low graphics tiers.
- **Honest capture and icon legibility:** Never add Studio-only lighting or post-processing for trailers that does not exist in the live game. For rendered inventory icons, tuned post-processing is what keeps items legible at `64 px` in a busy grid.

## ParticleEmitter LightInfluence Flipbooks and Impact FX

### `ParticleEmitter` and `LightInfluence`

- **The `LightInfluence` trap:** Studio's Insert Object path defaults `LightInfluence = 1`, which makes VFX dark in caves and grey in shade, and differs from `Instance.new("ParticleEmitter")` defaults. Explicitly set `LightInfluence` (typically `0` for glowing/stylized VFX and ribbons), `LightEmission`, and `Brightness` in scripts and templates:

```lua
--!strict
local function createSparkEmitter(parent: Attachment): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.LightInfluence = 0
	emitter.LightEmission = 0.8
	emitter.Brightness = 2
	emitter.Enabled = false
	emitter.Parent = parent
	return emitter
end
```

- **Burst and glint discipline:** Use `ParticleEmitter:Emit(count)` for immediate bursts. For collectible idle glints, emit 1 sparkle every `1.5–3 s` (randomized per item) rather than running a continuous emitter on every coin.
- **Engine constraints:** `ParticleEmitter` requires a 3D parent (`Attachment` or `BasePart`)—it does not render in 2D `ScreenGui`. Avoid retuning `ParticleEmitter` properties every frame.

### `Flipbooks`

- Author particle flipbook sheets at **`1024 x 1024`** with a **`2x2`**, **`4x4`**, or **`8x8`** uniform grid, one clipped frame per cell in playback order.
- **Export rules:** Export with **trim OFF** and exact `1024 x 1024` dimensions (Studio rejects non-`1024x1024` flipbook textures even though docs mention exact layout multiples).
- **Reusable tinting:** Author `4x4` greyscale flipbook sheets and tint them per element via `ParticleEmitter.Color` to save texture memory.

### `ForceField`

- As a visual material, `Enum.Material.ForceField` is animated and view-dependent—suited for shields and holograms, poor for solid architecture.
- As spawn protection, a `ForceField` instance only blocks damage applied via `Humanoid:TakeDamage` (or damage functions that explicitly check `character:FindFirstChildOfClass("ForceField")`); writing `Humanoid.Health -= dmg` directly bypasses it. Always remove the player's `ForceField` immediately when they attack so spawn shields cannot be abused.

### `Impact Frames`

- Render impact frames inside hit-stop for **1–2 frames** (at `1/30 s` per frame, at least one rendered frame) using either a full-screen white/negative `Frame`/`ImageLabel` or a toggled high-contrast/negative-saturation `ColorCorrectionEffect`.
- **Readability:** Never let the white flash obscure the impact pose or landing.
- **Photosensitivity gate:** Route every large-area brightness change (impact frames, full-screen white flashes, sky lightning, color inversions, strobing rarity reveals) through a single accessibility toggle (`GuiService.ReducedMotionEnabled` + in-game flash-reduction setting).

## ShadowSoftness SurfaceLight TintColor and Telegraphing

### `ShadowSoftness`

- `Lighting.ShadowSoftness` only takes effect when `LightingStyle = Enum.LightingStyle.Realistic` (formerly `ShadowMap` / `Future`) **and** the player's device can render shadow maps.
- Shadow quality degrades automatically on weaker hardware, so never rely on soft shadows alone to separate foreground silhouettes or communicate gameplay space.

### `SurfaceLight` and `Neon` Emission

- `SurfaceLight` requires a `BasePart` face to emit from (alongside `PointLight` and `SpotLight` as Roblox's local light classes).
- **Emission does not illuminate the world:** Giving a window or lamp part `Enum.Material.Neon` creates bloom/self-glow but casts zero light onto nearby surfaces. Pair Neon glow modules with real lights—such as a `SurfaceLight` per window face or one interior `PointLight`—whenever light should spill onto snow, walls, or ground.

### `ColorCorrectionEffect.TintColor`

- `ColorCorrectionEffect` (`Brightness`, `Contrast`, `Saturation`, `TintColor`) and `BlurEffect` (`Size`) under `Lighting` or `workspace.CurrentCamera` affect the entire 3D viewport.
- **Color-blind limitation:** `TintColor` is strictly multiplicative per RGB channel and `Saturation` scales intensity only—neither can remap red-green information onto the blue-yellow axis. Never ship a `TintColor`/`Saturation` post-process as a "color-blind correction filter"; instead use shape, pattern, value contrast, and dedicated palette swaps.
- **Lightning flash recipe:** On a weather-owned `ColorCorrectionEffect`, spike `Brightness` by `+0.3` to `+0.5` with a slightly cool `TintColor`, then decay back to baseline over `0.15–0.3 s` (gated behind the photosensitivity/flashes comfort toggle).

### AoE `Telegraphing` Math and Readability

A combat telegraph is gameplay information rendered as VFX: **shape** shows where the hit lands, **fill/progress** shows when it lands, and **color** shows whose attack it is (friendly vs hostile).

- **Timing floor:** Enemy telegraphs must outlast network latency plus human reaction time—use **`0.4–0.8 s`** with clear ground markers for standard combat attacks.
- **Escape-distance formula:** Never size a telegraph radius larger than a player can escape during its warning window unless a dash/iframe counter is expected:
  $$R \le \text{speed} \times (\text{warning} - 0.25)$$
- **Arena proportion rule:** Keep arena edges within roughly **`3` telegraph radii** so encounters stay tight and readable without empty kiting space.
- **Role clarity:** Telegraph every threatening enemy attack and pair distinct enemy roles with distinct silhouettes so players read incoming danger even at low graphics tiers where decorative particles are reduced.

## Beam Ribbons Layered Auras and VFX Decomposition

### Non-`FaceCamera` `Beam` Geometry and Scaling Gotchas

- **Ribbon width axis (`FaceCamera = false`):** When `FaceCamera` is disabled, a `Beam` spreads its width along each `Attachment`'s **local Y axis** while the curve travels along the **local X axis**. To wrap a multi-segment beam cleanly around a cylinder or helix without pinching or flipping, construct each attachment's orientation with `CFrame.fromMatrix(position, tangent, ribbonUp)`, where `tangent` points along the path direction and `ribbonUp` is orthogonal to both the path tangent and outward radial normal (`tangent:Cross(radial).Unit`).
- **Avoid negative `CurveSize1` creases:** When both end attachments point their local X axes forward along the direction of travel, keep `CurveSize1` **positive** (matching the forward tangent direction). Setting a negative `CurveSize1` causes the cubic spline to overshoot past the endpoint and fold back, creating bright overlapping seams at segment joints.
- **`Model:ScaleTo` skips `PointLight.Range`:** Scaling a VFX assembly with `Model:ScaleTo(scale)` proportionally adjusts `Beam` widths and curve sizes, `ParticleEmitter` sizes and speeds, and `BillboardGui` dimensions, **but leaves `PointLight.Range` unchanged**. Whenever you derive a character-scale variant from a full-size VFX showcase (for example scaling a 34-stud showcase down to `0.45x`), multiply every descendant `Light.Range` explicitly by the same scale factor.

### Layered Character Aura Architecture

Build complex collectible or ability auras as composable layers rather than a single high-rate particle emitter:

- **Server attachment vs. client animation:** Keep server logic minimal—weld the cloned aura rig to the spawning character and trigger one-shot burst events. Tag animated aura instances with `CollectionService` and drive continuous rotation, precession, vertical bobbing, pulsing, and orbital motion locally in a single client `RunService` updater so animations never replicate CFrames across the network and clean up cleanly when removed.
- **Layer roles for visual readability:** Combine distinct silhouettes instead of stacking identical bright particles:
  - Core vertical beam (`FaceCamera = true`) backed by softer outer glow/haze beams and thin framing streaks.
  - Helical beam ribbons (two offset spirals 180 degrees apart, tapering width and fading transparency at both ends) for directional motion.
  - Tilted ring meshes with slow tilt precession, counter-rotating ground pinwheels, and flat `SurfaceGui` radial decals (glow, swirl, ripple) anchored beneath the feet.
  - Ground ripple particles using `Enum.ParticleOrientation.VelocityPerpendicular` so expanding rings stay flush with the floor plane.
- **Standardized burst attributes:** Store `EmitCount`, `EmitDelay`, and `EmitDuration` attributes on burst `ParticleEmitter` children. A shared burst runner honors `EmitDelay`, then either toggles `Enabled = true` for `EmitDuration` seconds (when present) or fires `:Emit(EmitCount)` for instant shockwaves, flashes, and spark sprays.
- **Preview lighting discipline:** Author and balance auras in bright/daylight lighting first, then verify or showcase against a dark night preview (`Lighting.ClockTime` near `0.3`) via `execute_luau` and `screen_capture` and restore the original `Lighting` settings afterward. Effects tuned solely in darkness wash out in daylight, whereas bright-authored effects almost always read stronger in dark scenes (void/shadow VFX excepted).

### Multi-Stage VFX Decomposition and Complexity Tiers

Before creating instances in Studio, decompose any requested effect into timeline phases and match its instance budget to its gameplay role:

- **Combat ability timeline:** `Anticipation` -> `Charge` -> `Release` -> `Impact` -> `Residual` -> `Cleanup`. Synchronize impact frames, hit-stop, camera impulse, and audio markers to the same hit timestamp so effects stay readable at full combat speed.
- **Character aura timeline:** `Activation` -> `Formation` -> `Idle Loop` -> `Movement Response` -> `Deactivation`.
- **Match technology to silhouette:** Use `ParticleEmitter` for amorphous wisps, sparks, smoke, and bursts; `Beam` and `Trail` for ribbons, energy streams, and weapon arcs; custom `MeshPart` geometry (rings, cones, slashes, shockwaves) with UV-scrolled or flipbook textures whenever crisp silhouettes or rotating 3D structures are needed.
- **Five complexity tiers:**
  1. **Minimal:** Highlight/outline, subtle glow, or low-rate ambient sparkles for high-count simulator props or mobile-first scenes.
  2. **Standard:** Coordinated color palette, 2–3 particle/trail layers, simple tweened pulse.
  3. **Advanced:** Custom textures or flipbooks, moving mesh rings/arcs, scripted procedural orbits.
  4. **Elite:** Multi-stage combat or collectible compositions with timed bursts, character-animation sync, and custom meshes.
  5. **Cinematic:** Full transformation or boss-intro sequences combining environment lighting shifts, camera choreography, and multi-phase cleanup.
- **Non-negotiable engineering checks:** Never mask weak composition with particle spam or excessive bloom; keep player gameplay readability unobstructed; never leave orphaned emitters or unbounded `RunService` connections running after cancellation; and inspect any third-party VFX plugin or template via `search_game_tree` and `inspect_instance` rather than assuming undocumented attributes or APIs exist.

## Lighting Properties Atmosphere Sky and Clouds

### Deprecated `Lighting.Technology` Migration and Global Property Defaults
`Lighting.Technology` is deprecated and `RobloxScriptSecurity` (scripting it errors); `Lighting.ShadowColor` is a no-op (tint shadows with `Ambient` + `ColorShift_Bottom`). Migrate legacy modes to `LightingStyle` + `PrioritizeLightingQuality`:
- `Future` -> `Realistic`, `PrioritizeLightingQuality = true`; `ShadowMap` -> `Soft`, `true`; `Voxel` -> `Soft`, `false`; `Compatibility`/`Legacy` -> `Soft` + `ColorGradingEffect` (`TonemapperPreset.Retro`), light `Brightness <= 1`.
- Voxel uses `4x4x4` stud cells: make interior walls/roofs `>= 4` studs thick and merge moving multi-part props (e.g., 200-part windmill -> 1 mesh) to prevent continuous relighting.
- **API defaults & traps:** `Ambient` `(0.5,0.5,0.5)` (occluded/indoor; if any channel exceeds `OutdoorAmbient`, bleeds outdoors); `OutdoorAmbient` `(0.5,0.5,0.5)` (clamped `>= Ambient`; ignored if `GlobalShadows = false`); `Brightness = 1` (sun/moon direct only); `ColorShift_Top`/`Bottom` `(0,0,0)`; `EnvironmentDiffuseScale = 0` (lower `Ambient` when raising or scene washes out); `EnvironmentSpecularScale = 0` (set `~1` for PBR metal); `ExposureCompensation = 0` (`-5..5`, `+1` = 2x); `GlobalShadows = false` (does **not** fire `LightingChanged`—use `GetPropertyChangedSignal`); `ShadowSoftness = 0.5` (`0..1`, `Realistic` only); `ClockTime = 14` (`NotReplicated`); `GeographicLatitude = 41.73`. `GetMoonPhase()` always returns `0.75`.
- **Edit-mode safety:** snapshot all `Lighting` properties + `Archivable` children before preview scripts run and restore on exit (`LightingSnapshot`). Tag perf-disabled lights (`ThinnedForPerf`) instead of deleting them.

### `Atmosphere`, `Sky`, `Clouds`, and Six Post-Processing Effects
- **`Atmosphere` (in `Lighting`, hides legacy `Fog*`):** tune in order: `Density` (`0.25–0.35` clear, `0.4–0.55` hazy, `0.6+` fog; visual only—pair with streaming/LOD) -> `Offset` (`0–0.25` open world, `0.25–0.5` crisp horizon; low `Offset` + high `Density` ghosts skybox through mountains) -> `Haze` (`0–3`) + `Color` -> `Glare` (`0–2`, **requires `Haze > 0`**) + `Decay` (**requires `Haze > 0` and `Glare > 0`**).
- **`Sky` (in `Lighting`):** `SunAngularSize` (`21`, `0–60`, `0` hides sun), `MoonAngularSize` (`11`), `StarCount` (`3000`), `SkyboxOrientation` (`Y->X->Z`, wrap `% 360`; does NOT rotate sun/moon, `Clouds`, or indoor sky reflections). Call `ContentProvider:PreloadAsync({ sky })` before parenting to `Lighting` to prevent default-sky flash.
- **`Clouds`:** renders **only** under `Workspace.Terrain`; `Cover` (`0.5`), `Density` (`0.7`), driven by `Workspace.GlobalWind`.
- **Post-processing (`Lighting` = global, `CurrentCamera` = per-player):**
  - `BloomEffect` (`Intensity 0.4`, `Size 24`, `Threshold 0.95`): combat VFX use `Threshold 1.5–2` so white walls do not bloom; stylized Neon uses `0.9–1`.
  - `BlurEffect` (`Size 24`): does not blur UI; tween menu blur `0 -> 12–20`, clean up on close, honor reduced motion.
  - `ColorCorrectionEffect` (`Brightness/Contrast/Saturation = 0`, `TintColor = white`): manage per-player layers on `CurrentCamera` via priority stack (`GradeStack`: zone `0`, low HP `10`, status `20`, cutscene `100`).
  - `DepthOfFieldEffect` (`FocusDistance`, `InFocusRadius`, `Far/NearIntensity`): great for shop previews (`FocusDistance 8`, `InFocusRadius 3`, `Far 0.6`, `Near 0`), off in 3P combat.
  - `SunRaysEffect` (`Intensity 0.05–0.15` natural, `Spread 0..1` only).
  - `ColorGradingEffect` (`Default`/`Retro`): **must live in `Lighting`**; only the most recently parented instance applies (never stacks).

## Local Lights Shadows and Time of Day

### Local Light Classes, Limits, and Mobile Budgets
- `PointLight` (sphere, prefer `Attachment`), `SpotLight` (cone, `Angle <= 180`, `Face`, works on `Attachment`/`BasePart`), `SurfaceLight` (whole face, `Angle 0..180`, **must parent to `BasePart`**).
- **Hard limit:** max `Range = 120` studs on all three classes (up from 60). Raising `Brightness` never extends `Range`—it only clips the center. Enable **Show Light Guides** in Studio.
- **Shadow traps:** lights inside lamp meshes with `Shadows = true` self-shadow (move `Attachment` outside or set shade `CastShadow = false`). Set `CastShadow = false` on all VFX parts, clutter, and large glass. `Material.Neon` and `LightEmission` do **not** emit real light—fake ground pools with Decals or `VelocityPerpendicular` cards.
- **Budgets:** mid-range phone `<= 8–12` visible local lights, `<= 2–3` with `Shadows = true`; VFX lights always `Shadows = false` (`1–2/cast`, `Range 14–18`, `Brightness 1.5–1.6`, max `4` toon glows alive; aura floor `SpotLight` `6–7` studs up, `Brightness 5`, `Angle 90`, `Range 10–12`).
- **Client `LightDirector` (10 Hz cull `220` studs + flicker) and `flashLight`:**
```lua
--!strict
local function flashLight(root: Instance, color: Color3, range: number, brightness: number, life: number): PointLight
	local l = Instance.new("PointLight")
	l.Color, l.Range, l.Brightness, l.Shadows, l.Parent = color, math.min(range, 120), brightness, false, root
	local tw = game:GetService("TweenService"):Create(l, TweenInfo.new(life, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Brightness = 0 })
	tw.Completed:Once(function() l:Destroy() end); tw:Play()
	return l
end
```
Tag ambient lights `"Culled"` / `"Flicker"` via `CollectionService`; toggle `light.Enabled = (pos - camPos).Magnitude <= 220` every `0.1 s` and modulate enabled `"Flicker"` lights with summed sine waves (`13.1`, `5.3`, rare `0.7` dip `-0.35`).

### Synchronized Non-Linear Time of Day and Mood Stack
- `ClockTime` (`0–24`) is `NotReplicated` and static. Publish once on `Workspace`: `DayEpoch = Workspace:GetServerTimeNow()`, `DayCycle = 360`, `DayShare = 0.62` (longer daytime). Never read client `ClockTime` for gameplay rules.
```lua
--!strict
local function clockAt(now: number, epoch: number, cycle: number, dayShare: number): number
	local phase = ((now - epoch) / cycle) % 1
	if phase < dayShare then return 6 + 12 * (phase / dayShare) end
	return (18 + 12 * ((phase - dayShare) / (1 - dayShare))) % 24
end
```
- **Mood keyframes** (evaluate at `10–20 Hz` with smoothstep `t*t*(3-2*t)`): `0h` Amb `(20,24,45)`, Out `(40,48,85)`, Bri `0.6`, Top `(60,70,120)`, Exp `-0.2`, AtmoD `0.35`, Haze `1.2`; `6h` Amb `(70,55,60)`, Out `(140,110,110)`, Bri `1.6`, Top `(255,150,90)`, AtmoD `0.4`, Haze `2`; `12h` Amb `(90,90,100)`, Out `(150,150,160)`, Bri `2.5`, Top `(255,245,230)`, AtmoD `0.3`, Haze `1`; `18h` Amb `(80,55,60)`, Out `(150,100,95)`, Bri `1.5`, Top `(255,120,70)`, AtmoD `0.42`, Haze `2.2`.
- **Single-controller blend stack:** `dayCurve(hour) -> zone mood (1.5–3 s; never alter ClockTime per zone) -> interior (0.5–1 s) -> weather (5–20 s) -> cutscene` (player attribute flag pauses mood controller, blends back `1–2 s`). Keep night blue-violet ambient at `15–25%` brightness so silhouettes read at `50` studs on dim phones.

## Stylized Lighting Recipes and Contrast Checks

### Readability Floors and Contrast Math
- **Shadows disable completely below graphics quality level `4`:** contrast must survive in `ColorShift_Top`, `Ambient` tint, and base material values.
- **Luminance `< 0.06`** (near-black) hides material textures; cap Neon/glow to `<= 1/6` of an object's pixels.
- Run a greyscale check (`Saturation = -1`): if characters sit within `~10%` value of the floor, brighten or separate them. Target Rec. 709 contrast ratio **`>= 3.0`** before lighting:
```lua
--!strict
local function luminance(c: Color3): number
	local function lin(v: number): number
		return if v <= 0.04045 then v / 12.92 else ((v + 0.055) / 1.055) ^ 2.4
	end
	return 0.2126 * lin(c.R) + 0.7152 * lin(c.G) + 0.0722 * lin(c.B)
end
local function contrast(a: Color3, b: Color3): number
	local la, lb = luminance(a), luminance(b)
	if la < lb then la, lb = lb, la end
	return (la + 0.05) / (lb + 0.05)
end
```
- **Performance/transition notes:** replace huge terrain seas (`5000 x 1900` studs stalled joins) with flat water parts + Underwater recipe. Blend `1.5–3 s` across walk borders, `0.3–0.6 s` under teleport fades, and `5–20 s` for weather. Use named `RecipeBloom`/`RecipeGrade` in `Lighting` so recipe tweens (`Enum.EasingStyle.Sine` for `number`/`Color3`, direct assign for `boolean`/`Enum`) never touch camera effects.

### Eleven Starting Recipes (RGB 0–255)
| Recipe | Lighting (Style / Clock / Amb / Out / Bri / Top / Spec) | Atmosphere (D / Off / Color / Decay / Haze) | Bloom (I/S/T) & Grade (Con / Sat / Tint) |
|---|---|---|---|
| **1. Bright cartoon** | `Soft` / `13.5` / `(110,110,125)` / `(150,150,160)` / `2.5` / `(255,240,215)` / `0` | `0.25` / `0.1` / `(200,225,255)` / `(120,160,210)` / `0.5` | `0.5/24/1.2` · `0.08 / 0.15 / white` (Bri `+0.02`) |
| **2. Toon arena** | `Soft/Real` / `16` / `(70,70,85)` / `(100,100,115)` / `2` / `(255,225,190)` / `0.1` | `0.30` / `0.15` / `(180,190,210)` / `(90,100,130)` / `1` | `1.0/40/1.6` · `0.12 / -0.05 / white` |
| **3. Golden hour** | Lat `30` / `17.6` / `(90,70,70)` / `(130,100,90)` / `2.2` / `(255,190,120)` / Diff `0.4` | `0.35` / `0.2` / `(255,200,160)` / `(200,120,110)` / `1.5` (Gl `0.4`) | `0.7/32/1.1` · `0.10 / 0.10 / (255,245,235)` + SunRays `0.06` |
| **4. Readable night** | `0` / `(60,70,110)` / `(80,95,140)` / `0.6` / `(150,170,255)` / Exp `0.2` | `0.30` / `0` / `(60,75,120)` / `(30,35,70)` / `0.5` | `0.8/30/0.95` · `0.10 / -0.10 / (220,230,255)` |
| **5. Neon city** | `Real` / `22` / `(40,30,60)` / `(60,45,90)` / `0.4` / — / `0.6` | `0.40` / `0` / `(90,50,120)` / `(40,20,80)` / `2` | `1.2/36/0.9` · `0.15 / 0.20 / (240,225,255)` |
| **6. Fog horror** | `Real` / `20.5` / `(35,35,40)` / `(55,55,60)` / `0.5` / — / Diff `0.1` | `0.55` / `0` / `(120,125,130)` / `(70,75,80)` / `2.5` | `0.3/20/1.5` · `0.05 / -0.45 / (235,245,240)` |
| **7. Underwater** | `(40,90,110)` / `(60,130,150)` / `1.2` / `(120,220,230)` | `0.60` / `0` / `(40,140,160)` / `(10,60,90)` / `0` | `0.6/40/1.0` · `0.05 / -0.10 / (200,240,245)` + audio LP |
| **8. Crystal cave** | `(50,40,80)` / `(60,50,90)` / `0.3` / Exp `0.3` / `0.8` | `0.45` / — / `(90,70,140)` / `(40,30,80)` / `1` | `1.0/30/0.9` · `0.12 / 0.20 / white` |
| **9. Lava & ember** | `(90,45,30)` / `(120,60,40)` / `1.2` / Top `(255,150,90)` Bot `(255,80,30)` | `0.45` / — / `(180,90,60)` / `(110,40,30)` / `2` (Gl `0.2`) | `0.9/36/1.0` · `0.15 / 0.10 / (255,235,220)` |
| **10. Frost** | `11` / `(120,135,160)` / `(160,175,200)` / `2.5` / `(220,235,255)` / `0.4` | `0.35` / — / `(210,225,245)` / `(150,170,210)` / `1` (Gl `0.3`) | `0.5/24/1.4` · `0.08 / -0.20 / (240,248,255)` |
| **11. Void** | `(30,20,45)` / `(40,25,60)` / `0.2` (inverted VFX rims) | `0.50` / — / `(40,20,60)` / `(10,0,20)` / `3` | `1.2/48/0.9` · `0.20 / 0.10 / (230,215,255)` |

## Highlights and Selection Adornments

### `Highlight` Limits, Defaults, and GPU Costs
- **Client cap = `255` simultaneous `Highlight`s** (raised from the old `31` limit; extras are silently ignored).
- **Disabled `Highlight`s still consume a slot:** destroy unused `Highlight`s instead of setting `Enabled = false`.
- **Rebuild vs animate:** adding or destroying a `Highlight` can trigger geometry rebuilds (frame spikes + extra draw calls), while animating properties on an existing `Highlight` is cheap—keep a persistent `Highlight` (with a low-priority `HIDDEN` request at transparency `1`) on targets that flash frequently.
- **Mobile GPU cost:** the first on-screen `Highlight` incurs most of the pass cost (up to `1 ms` on phones), and mobile cost scales with screen coverage. Off-screen, disabled, or fully transparent highlights cost `0` GPU.
- **Wallhack & nesting traps:** `DepthMode` defaults to `AlwaysOnTop` (set `Occluded` unless wallhacks are intended), and `FillColor`/`FillTransparency`/`OutlineColor`/`OutlineTransparency` should all be set explicitly. Avoid nested highlighted parent/child objects (breaks draw order) and parent `Highlight` under its target (or clean up on `target.Destroying`) so orphaned `Adornee` highlights do not linger.

### Container Pattern, `HighlightArbiter`, and Recipes
- **Container Highlight:** point 1 `Highlight.Adornee` at an `EnemiesFolder` to outline the entire roster in 1 slot; a per-enemy flash temporarily overrides it.
- **Priority Arbiter:** one `Highlight` per target managed via `request(target, id, priority, look, fade)` / `release(target, id)` so hit flashes, aggro rims, and hover outlines never stomp each other; destroys the `Highlight` when empty (or holds a `HIDDEN` floor for frequent combat flashes).
- **Seven recipes (never signal state by colour alone—pair with pulse/shape/icon):**
  - Hit flash: red/white fill `0.3–0.5`, no outline, `0.03 s` in / `0.12–0.2 s` out; throttle `1 / 0.12 s`; stronger `>= 12%` max HP.
  - Charge pulse: reversing ease-in-out fill (never opaque).
  - Aggro/elite rim: coloured outline, `FillTransparency = 1`, `Occluded`.
  - Enemy readability stroke: black outline, `Occluded`, 1 container Highlight.
  - Teammates through walls: team outline `0.3`, `AlwaysOnTop`.
  - Tutorial target: pulsing outline + guide beam + label (`<= 4` biggest pieces).
  - Interactable hover: thin white outline, `Occluded`, `0.1 s` fade.

### Zero-Slot Selection Adornments and Alternatives
- `SelectionBox` (`LineThickness = 0.15`, `SurfaceTransparency = 1`), `SelectionSphere` (`PVInstance`), `SurfaceSelection` (`TargetSurface`), and `BoxHandleAdornment` / `CylinderHandleAdornment` (`AlwaysOnTop`, `ZIndex`) consume zero `Highlight` slots.
- Other zero-slot options: enlarged welded `Neon` shell (`Transparency 0.9–0.97`, non-colliding, `CastShadow = false`), `ForceField` shield shell, direct `Part.Color` flash tween, `BillboardGui` markers for distant targets, and flat foot-ring particles for RTS units.

## ParticleEmitters In Depth

### Parents, Shapes, Caps, and Hidden Traps
- Parent must be a `BasePart` (uses `Shape` and `EmissionDirection`) or `Attachment` (rotate the `Attachment`). **`Shape = Sphere` and `Cylinder` do not render correctly on `Attachment`s—parent to `BasePart`.**
- `ShapePartial`: `Sphere` hemisphere (`1` full, `0.5` dome), `Cylinder` top radius (`0` cone), `Disc` inner radius (`0.7` + `Surface` + `Outward` = ground burst ring).
- **Hard caps and defaults:**
  - `Rate`: default `20`, capped at **`400/s` desktop, `100/s` mobile**.
  - `Lifetime`: capped at **`20 s`** (`0` blocks emission).
  - `Color` and `Size`: `ColorSequence`/`NumberSequence` max **20 keypoints** (envelopes randomize per particle).
  - `LightInfluence`: `0` via `Instance.new()`, `1` via Studio UI Insert—always set explicitly (`0` for glowing/stylized VFX).
  - `Brightness` (scales emissive when `LightInfluence == 0`): set inverse to screen area (large sheets `< 1`, mid `~1`, tiny sparks/flashes higher). Negative `LightEmission` tricks for dark smoke are undocumented—re-verify after engine updates.
  - `Acceleration` is **world-space** (does not rotate with emitter). `Drag` halves speed roughly every `1 / Drag` s. `WindAffectsDrag` requires `Drag > 0`. `TimeScale` (`0.2–0.4` slow-mo QA, `0` frozen). `Squash > 0` stretches Y / thins X. `ZOffset` sorts toward `+` / away `-` camera without scaling.
  - **`ZOffset` layering vs ground clipping:** Between sibling slash layers (not over a character or ground), tiny `ZOffset` steps (`0.001–0.05`) suffice; on near-ground `VelocityPerpendicular` sprites, keep `ZOffset = 0` and lift the emitter slightly above the floor (raising `ZOffset` near the ground clips half the sprite underground at oblique camera angles).
  - **`VelocityPerpendicular` direction & 180° flip quirk:** Reverse a backward-sweeping slash by toggling `EmissionDirection` (`Top` vs `Bottom`) and flipping `RotSpeed` sign. Rotating a slash rig `180°` can flip individual `VelocityPerpendicular` emitters inconsistently in Studio—re-check and flip affected emitters manually. Because `RotSpeed` is in degrees/second, short `0.2–0.3 s` slashes need `> 360°/s` to sweep visibly.
  - **`LightEmission = 1` authoring shortcuts:** Pure black areas in third-party textures become invisible under `LightEmission = 1` (useful to strip black backgrounds/outlines from snow, wind, or spark sprites). Lowering `Brightness` under `LightEmission = 1` acts as a fast single-slider opacity control without re-editing multi-point `Transparency` curves (under `LightEmission = 0`, lowering `Brightness` darkens instead).
  - **Motion, orientation, shape, and static-sheet tricks:** Use off-center sprite textures with gentle random `RotSpeed` (`-45..45°/s`) for free floating drift on embers/wisps; use `Orientation = FaceCameraWorldUp` for vertical rising lines (note `Squash` distorts diagonal textures); prefer `Shape = Disc` (snowfall, ground mist) or `Sphere` (body smoke) over `Box` to prevent visible square edges at higher rates; use a `2x2`/`4x4` static-variant sheet with `FlipbookMode = Loop`, `FlipbookFramerate = 0.01` (not `0`), and `FlipbookStartRandom = true` to pick one random static image per particle.
- **Flipbooks:** `Grid2x2`/`Grid4x4`/`Grid8x8`/`Custom` on **`1024x1024`** sheets only; `FlipbookFramerate` caps at **`30 fps`**, while `OneShot` ignores framerate (`fps = frames / lifetime`). `FlipbookStartRandom` + framerate `~0` picks 1 static random frame/particle. **Low-memory phones auto-disable flipbooks to frame 0**—keep frame 0 readable.

### Bursts vs Streams, Lifecycle, and Helpers
- **Streams (`Enabled` + `Rate`):** engine scales with graphics quality, but streams do **not** run in Edit mode.
- **Bursts (`Enabled = false` + `:Emit(n)`):** work in Edit mode, but **bypass engine quality thinning**—scale `EmitCount` yourself using a client `detail` scalar (`0..1`) and `EmitCount`/`EmitDelay`/`MinDetail` attributes.
- Destroying an emitter kills its live particles immediately—wait `longestLife + 0.1 s` before recycling/destroying, and call `:Clear()` before reusing a pooled emitter.
- **Flat-card trick:** `Orientation = VelocityPerpendicular`, `Speed = 0.001`, `SpreadAngle = (0,0)`, `EmissionDirection = Top`/`Bottom` aligned with Attachment normal.
- **Curve presets:** cubic ease-out `Size` reaches `~80%` by `35%` life; fast fade `(0,0)(0.25,0.5)(0.8,0.9)(1,1)`; hold-then-fade `(0,0)(0.4,0.2)(0.75,0.8)(1,1)`; card in/out `(0,1)(0.2,0)(0.7,0)(1,1)`. On fade-outs, insert an intermediate hold keypoint (e.g., `(0,0)(0.5–0.6,0)(1,1)`) so sprites do not start fading at `t = 0`. For stationary continuous glows or ground ripples that flicker at `Rate = 1, Lifetime = 1`, use a symmetric `V`-shaped `Transparency` curve (`1 -> target -> 1` peaking at `0.5`) with `Rate = 2 / Lifetime` so two half-cycle-offset particles sum to a steady glow.
```lua
--!strict
local Burst = { detail = 1 }
local function emitOne(e: ParticleEmitter, scale: number)
	local n = e:GetAttribute("EmitCount"); n = if type(n) == "number" then n else 1
	local minD = e:GetAttribute("MinDetail")
	if type(minD) == "number" and Burst.detail < minD then return end
	e:Emit(math.max(1, math.floor(n * scale * Burst.detail + 0.5)))
end
function Burst.play(root: Instance, scale: number?)
	local s = scale or 1
	for _, d in root:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			local delay = d:GetAttribute("EmitDelay")
			if type(delay) == "number" and delay > 0 then
				task.delay(delay, function() if d.Parent then emitOne(d, s) end end)
			else emitOne(d, s) end
		end
	end
end
```

## Beams and Trails Craft

### `Beam` Bézier Geometry, Defaults, and Preload Bug
- Requires two distinct `Attachment`s inside `Workspace` (`BasePart` or `Terrain`). Cubic Bézier handles: `P1 = A0 + CurveSize0 * A0.XAxis`, `P2 = A1 - CurveSize1 * A1.XAxis`.
- **Exact circular arc** of span `θ` and radius `r`: `CurveSize = (4/3) * tan(θ/4) * r`. For a **semicircle (`180°`)**, `k = (4/3) * r ≈ 1.333 * r` with attachments at `±r` and both handles toward the bulge. Chain two semicircles for a full ring.
- **Key defaults & rules:** `Segments` defaults to `10` (use **`40–80`** for smooth arcs; must be `>= keypoints - 1`), `Transparency` defaults to **`0.5`** everywhere, `FaceCamera` defaults to `false` (`true` for slashes/ribbons, `false` for waterfalls/forcefields/surface smoke), `Brightness` `0..10000` (`LightInfluence = 0`), `ZOffset` prevents z-fighting on shared attachments, `TextureMode` (`Stretch` repeats `TextureLength` times; `Wrap`/`Static` repeats every `TextureLength` studs), `SetTextureOffset(0..1)`.
- **Solid-slab bug:** an unset, invalid, or **unloaded** `Texture` draws a solid coloured bar; fresh uploads can fail `ContentProvider:PreloadAsync` for **`20–60 s`**. Preload on equip/load and keep `Transparency = 1` until loaded.
- **Single-pivot hierarchy & `< 180°` tween clamp:** Parent all slash `Beam`s and their `Attachment0`/`Attachment1` pairs under one pivot `Attachment` so a single CFrame tween sweeps the entire multi-beam slash. Clamp single-tween yaw rotation to `<= 175°` (never `180°`—`TweenService` has ambiguous shortest-arc direction at `180°` and can spin backwards); chain a short follow-through tween if extra rotation is needed, and finish sweep slightly before width-fade ends.
- **Attribute-driven width reset & end clipping:** Store base `Width0`/`Width1` as Attributes on each `Beam`, reset **both** `Width0` and `Width1` to `attr * startMultiplier` (`> 1`, because shrinking begins immediately on frame 0), and tween both to `0` over `beamDuration`. Clip blunt beam texture ends with tight `1 -> 0` / `0 -> 1` `Transparency` shoulders instead of editing the image. Keep `Segments` low (`1–2`) on straight non-curving beams (only raise to `40–60` when curving). Note Roblox's single-beam self-transparency sorting artifact (tail visible through head from one side), masked in practice by fast slash speed.
- `TweenService` cannot tween `NumberSequence`/`ColorSequence`—rebuild in `PreRender` or tween a `NumberValue`. Chained beam joins show faint hairlines; overlap ends or hide under a flash.

### `Trail` Rules and Wraparound/Teleport Bugs
- Width equals distance between `Attachment0` and `Attachment1`; **reassigning attachments erases all drawn segments**.
- `Lifetime` (`0.01..20 s`, default `2`) and `Color` update existing segments live; `MinLength` (default `0.1`, set above idle jitter to prevent flicker) and `MaxLength` (`0` = uncapped) control segment spacing/trim; `WidthScale` (`1 -> 0` for sword tapers).
- **Teleport streak bug:** always call `trail:Clear()` right before `trail.Enabled = true`, and own your own disable timer (`Enabled = false` lets live segments expire).
- **Wraparound sheet bug:** weapon `Trail`s only read cleanly on arcs **`< ~120°`**; sweeps of `150–350°` wrap across the torso even in `0.24 s`. Switch to `Beam` or mesh crescents for wide sweeps. For fast projectiles use short `Lifetime` (`0.15–0.3 s`, trail length `3–6x` projectile length) to hide low-FPS polygonization.

### Semicircle Crescent `Beam` and Safe `Trail` Window
```lua
--!strict
local function makeArc(pivot: BasePart, radius: number, texture: string, color: Color3): Beam
	local a0 = Instance.new("Attachment")
	a0.CFrame = CFrame.fromMatrix(Vector3.new(radius, 0, 0), Vector3.zAxis, Vector3.yAxis); a0.Parent = pivot
	local a1 = Instance.new("Attachment")
	a1.CFrame = CFrame.fromMatrix(Vector3.new(-radius, 0, 0), -Vector3.zAxis, Vector3.yAxis); a1.Parent = pivot
	local k = 4 / 3 * radius
	local b = Instance.new("Beam")
	b.Attachment0, b.Attachment1, b.CurveSize0, b.CurveSize1 = a0, a1, k, k
	b.Segments, b.FaceCamera, b.Texture, b.TextureSpeed = 60, true, texture, 0
	b.LightEmission, b.LightInfluence, b.Brightness = 1, 0, 2
	b.Color, b.Transparency = ColorSequence.new(color), NumberSequence.new(0)
	b.Width0, b.Width1, b.Parent = radius * 2, 0, pivot
	return b
end
local function trailWindow(trail: Trail, duration: number, token: {}, current: () -> {})
	trail:Clear(); trail.Enabled = true
	task.delay(duration, function() if current() == token then trail.Enabled = false end end)
end
```


## Hidden Default Bloom Quirk

In Roblox Studio, a place with **no enabled `BloomEffect`**—including a place containing a `BloomEffect` with `Enabled = false`—still runs Roblox's built-in default bloom on any light/emissive pixel brighter than `2`.

- To truly disable bloom for unlit VFX calibration or clean Edit-mode comparisons, insert an **enabled `BloomEffect`** with `Enabled = true`, `Intensity = 0`, `Size = 0`, and `Threshold = 4`.
- Snapshot and restore `Lighting`, `Atmosphere`, `Sky`, `Clouds`, and all `PostEffect`s around preview runs (see `$ZENITH_MOON_ROBLOX_DEV/scripts/vfx/Stage.luau` `leave()`).
