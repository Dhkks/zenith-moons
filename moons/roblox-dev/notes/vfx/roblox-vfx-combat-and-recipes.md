---
title: Roblox VFX Combat and Recipes reference
---

<!-- tldr:start -->
Production reference for Roblox combat and ability VFX: six-phase hit timing, four-tier saturated value hierarchy, blind-review readability and escalation rules, frontal crescent slash recipes, three-beat projectiles, ground AoE telegraphs, persistent auras and ForceField shields, collectible pickup FX, six elemental kits, approved ice-ball cast-to-explosion choreography, material-aware impact sparks and decal pools, greyscale 1024x1024 flipbook authoring, Blender sRGB-to-linear preview calibration, server-validated replication payloads, and client performance governors.
<!-- tldr:end -->

## VFX Design Playbook and Readability Rules

### Six-Phase Hit Model and Timing
Build combat hits from distinct short phases rather than one lingering cloud; when an effect starts to feel long, cut duration sharply:
1. **Anticipation** (pre-hit): converging specks, imploding ring, highlight pulse, charge glint.
2. **Hot frame** (`1–2` frames at `30 fps`, `< 0.1 s`, e.g., `0.05 s`): additive star flash, `Size 0->20`, `Transparency 0`, `Brightness 20`, `LightEmission 1`, `ZOffset 6`.
3. **Body** (`0.2–0.4 s`, e.g., `0.3 s`): slash meshes/cards (`4x4` flipbook), `Transparency 0->0.5->1`, `ZOffset -0.2..0.1`.
4. **Secondary** (`0.3–0.8 s`): directional sparks/shards/debris along swing (not radial), `Brightness 30`, `LightEmission 1`, `ZOffset 0`.
5. **Ground** (`0.3–0.7 s`): expanding wind rings (`Transparency 0.85->1`, `Brightness 0.1`, `ZOffset 2`) plus a dark contrast ring (`Transparency 0.5->1`, `LightEmission 0.25`, `ZOffset 1`).
6. **Tail** (`0.6–2.0 s`): low-opacity haze (`Transparency 0.9->1`, `Brightness 0.05`).

### Four-Tier Value Hierarchy and Readability (Blind Review Rules)
Monochrome bright effects lose contrast against both light and dark maps. Put four tiers in every frame:
- **Saturated dark ink:** deep tinted dark (navy for ice/teal, oxblood for fire, blue-black for void, deep plum for violet)—never neutral grey, which reads muddy. Dark only reads over something bright or as a deep tint of the element, never near-black on a dark floor.
- **Saturated element body:** mid-value core hue.
- **Thin white-hot core/rim:** leading edges and glints only; wide white flattens the shape. Add a thin dark outline or tint to white sparks over pale floors.
- **At most one contrasting accent hue**, used sparingly (e.g., gold on blue, cyan on fire).
- **Void / dark elements:** near-black body with a bright silhouette rim only (`shell scale ~1.02`, `Transparency ~0.45`, body never glows); verify readability in dark zones.
- **Character silhouette stays clean:** spawn large translucent sheets ahead of the torso, use rims with transparent centers, and keep effect `PointLight`s (`Shadows = false`, `Brightness ~1–2`, short `Range`, max `1/preset` or `2/kit`) above/behind or ahead of the body so they do not tint shins.
- **Hit flash discipline:** small (`~0.6x` body/crescent), `1–2` frames at `30 fps`, placed **1 frame after contact** at the blade or crescent head—never torso-centered.
- **Smoke and streaks:** use textured cauliflower puffs with lighter tops, darker dense cores, varied size/drift, rolling motion, and fast fade (never flat soft discs lingering `~1 s`). Keep thin `Beam` streaks at low `Brightness` (bloom fattens bright hairlines); cut flat light-shaft panels unless additive, tapered along and across, and radial from source.

### Escalation Without Clutter
A 3-spin sword attack scored `8.1` median in v1, then dropped to `7.7` in v2.1 after adding a vortex, rune circle, smoke, and extra rings despite using only `~150` particles (far under `900 PC / 360 mobile` caps). Screen clarity—not particle count—is the bottleneck:
- Pay for every added layer by cutting or shrinking another; re-check silhouette at game distance after each addition.
- Never repeat an identical layer per beat: escalate radius `+15–30%`, raise brightness, shorten duration, shift hue toward white-hot, and accelerate turns (e.g., `8, 7, 6` frames/turn) with a brief snap/hold on contact.
- Allow **at most one** growing environmental element (vortex, ground sigil, or light pool).
- Make the finisher the sole peak: one bigger, brighter forward arc on the contact frame with blade high and edge leading, clearing fast.

### Claims Dedup, Palette Recolouring, and Runtime Asset Traps
- **Rarity tier ladder:** `<Legendary` base kit -> `Legendary+` shockwave -> `Mythic+` crater + ult charge -> `Celestial+` slash layer -> `Divine+` dark bursts/smoke -> `Eternal` climax pillar.
- **Runtime traps:** `EditableImage`/`EditableMesh` fail in published games by default (capped `1024x1024`, strict memory)—bake 4-tone toon erosion sheets offline. Fresh uploads fail `ContentProvider:PreloadAsync` for `20–60 s`; preload on equip and own all uploaded textures.
- **Claims deduplication and role-attribute recolouring** (`Attribute "C" = "main" | "hot" | "dark" | "glow" | "spark" | "debris" | "deep"`):
```lua
--!strict
local claims: { [Instance]: { [string]: number } } = setmetatable({}, { __mode = "k" }) :: any
local Claims = {}
function Claims.claim(owner: Instance, kinds: { string }, duration: number)
	local t = claims[owner]; if not t then t = {}; claims[owner] = t end
	local untilT = os.clock() + duration
	for _, k in kinds do t[k] = math.max(t[k] or 0, untilT) end
end
function Claims.isClaimed(owner: Instance, kind: string): boolean
	local t = claims[owner]; return t ~= nil and (t[kind] or 0) > os.clock()
end

local function recolour(root: Instance, palette: { [string]: Color3 })
	for _, d in root:GetDescendants() do
		local role = d:GetAttribute("C")
		local col = if type(role) == "string" then palette[role] else nil
		if not col then continue end
		if d:IsA("ParticleEmitter") or d:IsA("Beam") or d:IsA("Trail") then d.Color = ColorSequence.new(col)
		elseif d:IsA("BasePart") or d:IsA("Light") then d.Color = col end
	end
end
```

## Slash and Weapon VFX Recipes

### Frontal Rule and Runtime Contract
- **Slashes stay frontal:** clamp every crescent within `±100°` of `LookVector` (`120°–200°` arc span; drift `<= 10°` further), starting on the weapon side and sweeping across the front, with debris and ground marks biased forward. Retire `360°` rings for standard slashes (they read as auras or behind-the-back hits). Only an explicit spin attack may wrap around, and its finisher still launches forward.
- **Suppress weapon `Trail` on wide sweeps (`> ~120°`) and stabs:** trails draw wedges or streaks behind the back; the crescent mesh or thrust cone already carries the path.
- **Client-only single loop:** drive all active effects from one `Heartbeat` connection that disconnects when idle. Wrap each `step(t)` in `pcall` (destroying the model on error) and add `Debris:AddItem(root, life + 3)`. Every VFX part uses `Anchored = true`, `CanCollide/CanQuery/CanTouch/CastShadow = false`.

### Seven-Layer Crescent Stack (Drop from Bottom on Mobile/Crowds)
1. **Crescent body:** `Part` + `SpecialMesh` (`FileMesh`), `Material.Neon`, `VertexColor` tint, outer radius `6.5–9` studs at scale 1, `112` segments (44 facets visibly at 7.5 studs), thickness profile `sin(pi * u^1.36)^0.7`. Confirm strip textures show on `Neon` in Studio (fallback: `SmoothPlastic` + `VertexColor` gain). Note `SpecialMesh` centers on bounding box—verify swing pivot once via `meshYawOffset`.
2. **Hot leading edge:** additive `Beam` (`FaceCamera = true`, `24` segments, `LightEmission = 1`) on 2 tangent attachments (`CurveSize = 4/3 * tan(band/4) * r`), `90°–100°` long, `Width` `1.1–2 -> 0` over `0.34–0.45 s`, lifted onto dished lip (`~0.15 * r`), paired with a white-hot rim mesh (`VertexColor = 2.2`).
3. **Brush erosion:** 5 baked tail-first, inner-before-rim erosion textures on a front-loaded schedule `stage = floor(5 * sqrt(x))`. Cross-fade stage `k` into `k+1` on a second mesh with soft-edged strips (`1024x256`, `u` tail->head, `v` inner->outer, white rim `v 0.82–0.9`) to prevent stair-stepping; avoid hairline flipbook cards on large arcs.
4. **Dark contrast smear:** `SmoothPlastic` `SpecialMesh`, `~10%` element value (or deep element tint over dark floors), `Transparency = 0.12`, lagging `18°–20°` behind the head over the inner half, 3 erosion stages.
5. **Glow card:** additive `ParticleEmitter` (`VelocityPerpendicular`, `Speed = 0.001`, `EmissionDirection = Top`, `Emit(1)`), `Brightness 1.0–1.2`, `Transparency 0.45–0.7`.
6. **Head-spawned sparks, petals, glints:** aimed along swing tangent + `35–55%` outward. Sparks: `16`, speed `34–58`, `Drag 6`, life `0.2–0.38 s`; petals: `24`, speed `30–62`, `Drag 3.2`, gravity `-14`, life `0.55–0.95 s`; glints `3–6`; square sparks `13`/crescent.
7. **Ground + light:** flat disc/ring card (`Transparency 0.65–0.8`, life `0.45–0.5 s`) + 1 shadowless `PointLight` (`0.3–0.35 s`).

### Exact Timing (30 fps Post-`Hit`) and Combat Presets
- **Flash:** f`0–2` (`0–0.07 s`), star `0 -> 6–7 -> 40%`. **Sweep-in:** f`3–4` (`0.11–0.13 s`), ease-out exp `2.2` while yawing `-span*(1-r)` to `0`. **Hold:** f`1–2` (`0.03–0.05 s`), never frozen—keeps drifting (`~30°` crescent) through **Erode** f`10–12` (`0.34–0.40 s`, fades last `60%`). **Linger:** to `1.1–1.3 s`.

| Preset | Core Recipe & Timing | Budget (q=1: Particles / Meshes / Beams / Lights) |
|---|---|---|
| `SlashSweep` | `9`-stud `200°` crescent + `7.2`-stud `160°` filament `+0.04 s`, white rim, wide ink, `+4`-stud forward dark ground pool; sweep `0.12`, hold `0.04`, erode `0.36` | `51 / 9 / 4 / 1` |
| `CrescentDouble` | Two staggered front crescents (clamped front, drift `<= 10°`), white rim, dark smear, square sparks | `54 / 5 / 4 / 1` |
| `ThrustPierce` | 3 nested cones (ink `4.2`, element `3.0`, white needle `0.9`) grow `0.05–0.07 s` and collapse from base; 2 wind lines; shock rings at `6` & `10.5` studs (`0.22–0.44 s`) | `27 / 3 / 5 / 1` |
| `OverheadCleave` | Vertical crescent (`tilt 90`) into floor `~5.5` studs ahead, floor star `t=0.07`, dark+additive ground crack (`1.1 s`), ring, shards, dust | `49 / 6 / 2 / 1` |
| `DashTrail` | Ink/element/white chasing streaks (`0.15–0.22 s` tail chase), `4` Neon afterimages (`0.06 s` interval; skips `Archivable=false`), backward speed lines, launch ring; `0.27 s` ease-out `2.4` | `28 / 1 + 4 ghosts / 4 / 1` |
| `HitSpark` | `8`-stud star + dark impact frame (`0.14 s`), shock rings, small cut, `18` sparks in `80°` cone, shards, glints | `33 / 0 / 0 / 1` |
| `ChargeUp` | Converging motes (`speed ≈ radius/life`), 2 imploding ground rings, rising aura streaks, growing core, ready glint; retime via `speed = lead_authored / lead_clip` (`0.75 s` base) | `69 / 2 / 0 / 1` |

- **Marker sync:** `TrailOn` clears and enables `Trail` (skipped on `NoTrailClips`), `Hit` routes `"1"`/`"2"` -> `CrescentDouble`, `"3"` -> `OverheadCleave`, `"heavy"` -> `SlashSweep`, `"dash"` -> `CrescentDouble` `1.3x` `3` studs ahead, `"thrust"` -> `ThrustPierce`; `DashStart` reads distance; `Deflect` -> `HitSpark` `0.7x` at blade; skip upper-body duplicate tracks (`KitUpper` attribute).

### Studio Slash Assembly, Tweens, and Debris Craft
- **Slow-mo & beams:** Halve `TimeScale` (or double `Lifetime`/halve `RotSpeed`) while aligning `0.2–0.3 s` slashes. Parent slash beams under one pivot `Attachment`; sweep `<= 175°` (avoids `180°` reverse-spin), reset `Width0`/`Width1` `> 1x -> 0`, layer thinner tail accents. Blade charge beams: tween `0 -> target`, disable on hit.
- **Impact & debris:** Pair `Circular` reversing `Highlight` fill (`1 -> 0.6 -> 1`) with an expanding + shrinking `~0.05 s` flash. Place `3–5` `LockedToPart` arc spark emitters (`Acceleration` + 2-bump `Size`). Emit rock/leaf bursts from `Disc`/`Cylinder` surface (`Speed 90–100`, `Drag 5–7`, `Acceleration.Y -30`); pair linear shockwaves with `Neon` ground wind (`Transparency ~0.96 -> 1`).

## Projectiles AoE Telegraphs and Ability Kits

### Three-Beat Projectile Recipe (`Projectile`)
Drive muzzle, travel, and impact from one clock (`9` muzzle, `~19` live wake, `25` impact particles, `1` Trail, `1` light, `2` Neon parts, `2` adornments at quality 1):
- **Muzzle (cast frame, `1–2` studs ahead):** flash `0.6–0.7x` impact (`1.8` vs `2.6` studs), `0.05–0.07 s` (2 f), `LightEmission = 1`; `6–10` `VelocityParallel` sparks in `20°–25°` cone, speed `18–34`, `Drag 6`, life `0.16–0.3 s`. Skip smoke on light shots.
- **Travel:** Neon `Ball` `0.9` studs + near-white core `0.5` studs (void uses dark body + `ForceField` `1.15`-stud rim); `Trail` (`FaceCamera = true`, `WidthScale 1->0`, `Transparency 0.05->0.45->1`) tuned for `12–30` stud streaks (`40–60` studs/s -> `0.3–0.4 s`, `80–120` -> `0.18–0.25 s`, `150–250` -> `0.08–0.12 s`, `300+` -> `Beam` tracer); wake `Rate 36`, life `0.22–0.36`, `Drag 5` + dark decor wake `Rate 12` (`LightEmission 0`); 1 shadowless `PointLight` (`Brightness 1.4`, `Range 9`). On impact set `Rate = 0` and destroy after max wake life.
- **Impact (`0.8–0.9 s`):** flash **1 frame after contact** (`~2.6` studs); `12–18` sparks in `60°–70°` cone around hit normal; `6–8` dark chips (`Acceleration -40`); normal-aligned bright (`0.4 -> 3.6`, `0.3 s`) + delayed dark (`0.6 -> 4.4`, `0.42 s`, `+0.03 s`) surface rings; light pulse `3 -> 0` over `0.2 s`. Visual raycasts never deal damage; server confirms early hits via `handle:Impact(pos)`.
- **Capped-turn homing** (`45–90°/s` gentle, `120–180°/s` strong, `360°+/s` needs slow speed or telegraph):
```lua
--!strict
local function steer(dir: Vector3, want: Vector3, turnRate: number, dt: number): Vector3
	local angle = math.acos(math.clamp(dir:Dot(want), -1, 1))
	if angle < 1e-4 then return dir end
	return dir:Lerp(want, math.min(1, (turnRate * dt) / angle)).Unit
end
```

### Ground AoE Telegraphs (`Telegraph`)
Use `CylinderHandleAdornment` (`Height = 0.03`, `AlwaysOnTop = false`) and `BoxHandleAdornment` for flat, lighting-independent readability with **zero particles** (never culled; marked `important` by default):
- **Four-layer stack** (lift each `+0.012` studs to stop z-fighting): (1) dark outline `+0.32` studs wider, `Transparency 0.2`; (2) base fill `Transparency 0.78`; (3) progress fill `Transparency 0.45` growing with `~1.3` ease-in + `0.22`-stud hot leading edge (`Transparency 0.15`); (4) bright rim `0.16` studs inside edge (`Transparency 0.05`). Fade in `0.08 s`; pop white on exact damage frame (`~0.22 s` fade).
- **Ground placement:** raycast from `+3` studs down `40` studs (excluding characters/VFX), align Y to hit normal, lift `+0.04` studs (for `r > 12` on uneven terrain sample `4–5` points and lift to highest). For cones, push outline back by `outline / sin(angle/2)` and verify `CylinderHandleAdornment.Angle` start direction once via `coneSectorOffset`.
- **Fairness timing (`0.25 s` reaction + escape at `16` studs/s; add `+0.1–0.2 s` for mobile):** Circle `r=6`: `0.8–1.0 s` (`0.65 s` min); Circle `r=10`: `1.1–1.4 s` (`0.9 s` min); Cone `r=14, 60°`: `0.7–0.9 s` (`0.5 s` min); Line `24x4`: `0.6–0.8 s` (`0.45 s` min); Boss ult `r=20`: `2.0–2.5 s` (`1.5 s` min).
- **Colour-blind language:** enemy danger warm red-orange, friendly teal/blue, heal green; outline + rim + filling motion carry meaning without colour. Late clients fill `duration - (GetServerTimeNow() - startedAt)` (pop only if `< 0.15 s`).
- **Shared server hit test** (give player `0.5–1` stud margin):
```lua
--!strict
export type Shape = { kind: string, radius: number?, angle: number?, length: number?, width: number? }
local function inside(cf: CFrame, shape: Shape, point: Vector3): boolean
	local p = cf:PointToObjectSpace(point)
	local flat = Vector3.new(p.X, 0, p.Z)
	if math.abs(p.Y) > 6 then return false end
	if shape.kind == "circle" then return flat.Magnitude <= (shape.radius or 8)
	elseif shape.kind == "cone" then
		local d = flat.Magnitude
		if d > (shape.radius or 12) then return false elseif d < 1e-3 then return true end
		return math.acos(math.clamp(-flat.Unit.Z, -1, 1)) <= math.rad((shape.angle or 60) * 0.5)
	elseif shape.kind == "line" then
		return -p.Z >= 0 and -p.Z <= (shape.length or 20) and math.abs(p.X) <= (shape.width or 4) * 0.5
	end
	return false
end
```

### Beam Lasers and Teleports
- **`BeamLaser`** (`15` charge, `~9` live, `16` end particles, `3` Beams [2 below quality `0.55`], `1` endpoint light): charge converging motes + growing orb -> dark edge + body + white core Beams with width wobble & texture scroll, wall raycast clip, per-frame endpoint glow/sparks/light -> end burst.
- **`Teleport`** (`49` particles, `3` adornments, `2` Neon parts, `1` destination light): source imploding ring, converging motes, collapsing column -> after `delay`, destination flash, column burst, bright + dark rings, sparks, dust. Culled ability calls return no-op handles so callers never need nil checks.

## Auras Shields Status Effects and Pickups

### Persistent Character Effects Contract
- Keep persistent streams light: `3–8/s` per layer, `10–20` live particles (`12` players × `15` = `180`, 1/5 of `900` PC cap).
- Attach via `Attachment`s on `HumanoidRootPart` and `HandleAdornment`s (`Adornee = root`)—never weld extra parts to character bodies. Feet offset: `-(root.Size.Y / 2 + Humanoid.HipHeight)` on R15 (`-3` on R6).
- Sleep with hysteresis: **sleep `> 160` studs, wake `< 136` studs (`85%`)**. Keep aura lights off by default.
- Replicate persistent states via character **Attributes** (`Aura`, `AuraLevel`) so late joiners and stream-ins reconstruct cleanly:
```lua
--!strict
local function watchAura(character: Model, api: { Aura: (Model, { [string]: any }) -> any })
	local handle: any = nil
	local function refresh()
		local el, lvl = character:GetAttribute("Aura"), character:GetAttribute("AuraLevel")
		local intensity = if type(lvl) == "number" then math.clamp(lvl, 0, 1) else 1
		if type(el) ~= "string" then
			if handle then handle:Destroy(); handle = nil end; return
		end
		if not handle then handle = api.Aura(character, { element = el, intensity = intensity })
		else handle:SetIntensity(intensity) end
	end
	character:GetAttributeChangedSignal("Aura"):Connect(refresh)
	character:GetAttributeChangedSignal("AuraLevel"):Connect(refresh)
	refresh()
end
```

### Aura, Shield, Status, and Character Burst Recipes
- **Aura** (`~15` particles, `2` Trails, `2` adornments, `1` Highlight): `Highlight` rim (`FillTransparency = 1`, `OutlineTransparency = 0.3`, `Occluded`); feet motes `Rate 7`, life `1.1–1.6 s`, `Acceleration +2.5 Y`, size `0->0.22->0`; dark decor specks `Rate 3` (`LightEmission 0`); breathing foot ring (`2.55–2.8` studs at `2.4 rad/s`) over dark ring; 2 orbiting decor `Trail`s (`Lifetime 0.35`, radius `2.1`, opposite `2.4–3.2 rad/s`). One `intensity` scalar (`0..1`) drives rates, outline alpha, ring alpha, and wisp toggle.
- **Shield** (`~3` live, `10`/hit, `34` break, `1` Highlight, `1` break light): anchored `ForceField` `Ball` (radius `clamp(0.6 * charHeight, 3, 8)`) moved to root each frame (grow-in `5%->100%` ease-out-back `0.22 s`) + breathing `Highlight` rim (`OutlineTransparency 0.3 ± 0.1` at `7.5 rad/s`) + surface glints `4/s`. On `:Hit(worldPos)`, spawn tangent `CylinderHandleAdornment` ripple (`Radius 0.2->1.8`, `Transparency 0->1` over `0.35 s`, cap `4` live) + `10` sparks + `70%` white flash (`0.18 s`). On `:Break()`, expand `1.3x` & fade `0.18 s`, emit `22` tumbling shards (`gravity -30`) + `12` sparks + ring `R -> 2.2R` (`0.32 s`) + light above (`2 -> 0`, `0.25 s`). Timeout fades quietly in `0.25 s`.
- **Status effects (1–2 layers; share 1 `Highlight` per character via arbiter):** Burning (orange outline + foot embers `6/s`, `0.8 s`); Frozen (ice rim + falling frost `3/s` + slowed anim); Poisoned (chest green bubbles `4/s`); Stunned (3 orbiting head stars, radius `0.9`, `4 rad/s`); Regenerating (green pulse/tick).
- **One-shot character bursts:** **Heal** (`~39` particles): expanding ring `1.2->4.5` (`0.55 s`), ground disc, rising motes, `6` gold chest glints. **Buff** (`~48` particles): **imploding** ring `4.5->1.1` (`0.32 s`, distinguishes from Heal without colour), pop ring, 3 streak volleys. **Level-up** (`~76` particles): 2 escalating foot rings, rising body scan ring, light pillar starting *above* head, sparkle fountain, confetti, 1 light above.

### Studio Aura Authoring and Anti-Sync Checklist
- **Daylight-first authoring:** Build and tune auras in bright/neutral lighting before dark showcases (dark-authored auras wash out in daylight; bright-authored auras almost always read stronger in dark scenes, void/shadow excepted).
- **Simultaneous re-enable sync test:** Disable and re-enable all aura emitters simultaneously in Studio to catch lockstep pulsing hidden by staggered Edit-mode creation; break sync by varying `Lifetime` ranges, `Speed`, `Rate`, and `FlipbookStartRandom`.
- **Fade & non-flickering glow discipline:** Never let aura particles pop in or out—taper both ends with `Size` (longer motes/wisps) or `Transparency` (large glows/dots). Eliminate stationary glow/ripple flicker with a symmetric `V`-curve `Transparency` (`1 -> target -> 1` at `0.5`) and `Rate = 2 / Lifetime`.
- **Hierarchy, shapes, and live-count audit:** Split ground-plane and body emitters into separate parts inside one aura `Model` for independent scaling (re-zero `Attachment` offsets after reparenting). Use `Shape = Sphere` (centered smoke) / `Disc` (circular snowfall, ground mist) over `Box` to avoid square edges; use `FaceCameraWorldUp` for vertical streaks and off-center textures with gentle `RotSpeed` (`-45..45°/s`) for organic drift. Audit per-emitter `Rate * Lifetime` (`~6–10` live decor per emitter, never `50–200`).

### Collectible Pickup FX (Idle Glint, Magnet Pull, Collect Pop)
- **Authority & pooling:** server holds pure data records (`id`, `position`, `value`, `kind`, `ownerUserId`)—never server `BasePart`s or `Touched`. Pre-warm client visual pools (`Anchored = true`, `CanCollide/CanTouch/CanQuery = false`), cap visible pickups, and use one pooled `ParticleEmitter` part per kind.
- **Idle glint:** update all bobs in one `PreRender` loop with `workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)` (phase seeded by `id`). Emit 1 sparkle every `1.5–3 s` randomly instead of continuous rate.
- **Magnet pull:** accelerate toward **torso** (`speed = min(speed + 120 * dt, 90)` studs/s, arrive `< 1.5` studs). Fire batched collect remotes every `0.1–0.25 s` at pull start (cancel on reject); server validates batch (`<= 40` IDs), owner, and `magnetRadius + 6` studs latency slack.
- **Collect pop (within 1 frame of arrival):** scale `-> 1.3x` in `0.05 s` then return to pool (never `Destroy`), `Emit(6–12)` sparkles, pitch-climb pickup SFX `+1` semitone per collect within `0.5 s`, aggregate floating HUD gains in `0.2 s` windows.

## Elemental Kits Ice Ball and Material Impacts

### Six Elemental VFX Kits
Shared rules: frontal `120°–200°` arc for slashes; 3 tones/frame (Wind exempt—dark looks like smoke); distinct greyscale-readable motion signature; status effects reuse the idle layer at low rate; scale tier by count/size/layer drops using one texture set per element. Drop bottom layers first on mobile:

| Element | Core / Body / Dark | Motion & Shape | Priority Layers (Top -> Bottom) |
|---|---|---|---|
| **Fire** | white-yellow / orange->red / brown-black smoke | rises, accelerates up, flickers; teardrops/licks | 1) 4x4/8x8 flipbook (`LE 0.5–1`, `+Y` accel); 2) Smoke (`LE 0`, `LI ~1`); 3) Upward `Drag` embers; 4) Flickered `PointLight` (heavy) |
| **Ice** | white / pale cyan->blue / deep navy | **snaps in instantly**, holds, shatters (never fades in); hex shards | 1) Instant-size shards -> hold -> tween out; 2) Low frost mist (`-Y` accel); 3) `2–5` glints; 4) Shatter fragments w/ gravity on expiry |
| **Earth** | warm sand / ochre->brown / dark grey dust | falls w/ gravity, heavy bounce; chunks/cracks | 1) Rock meshes/chunks + gravity/bounce; 2) Radial ground dust ring; 3) Pooled crack decal (`2–4 s`); 4) Heavy-only shake |
| **Water** | white foam / teal->blue / deep blue shadow | arcs, splashes, drips; curls/droplets | 1) Curved `Beam` (`TextureSpeed`, `CurveSize`) or swept mesh; 2) Gravity+drag splash droplets; 3) Short white foam; 4) Dark wet decal |
| **Wind** | white streaks / pale mint-grey / **none** | spirals, fast sideways sweeps; thin streaks | 1) Long thin `Trail`s or fast squashed streaks; 2) Orbital `RotSpeed` swirl or ring mesh; 3) Floor-tinted kicked dust |
| **Lightning** | white / electric blue-violet / dark violet afterimage | instant jumps, flicker, branching; jagged polylines | 1) Segmented jagged `Beam`/Neon regenerated every `1–3` f (`life < 0.2 s`); 2) Random forks; 3) Impact sparks; 4) Faint dark-violet afterimage |

- **Frontal QA guard:** assert `flatLook:Dot(flatToPoint.Unit) >= math.cos(math.rad(halfAngleDeg))` for melee slashes.

### Approved Ice Ball Cast-to-Explosion Choreography (`30 fps`, `3.7 s` / `110` Frames)
1. **Ready** (f`0–11`): neutral stance.
2. **Charge** (f`12–48`, `ChargeStart` f`12`): frost motes/mist spiral *into* hands; ball grows from seed with overshoot. Preferred pose: two-handed deep wide lunge, cupped hands at waist lighting forearms/face, swirling ground mist, subtle tremble before drawing back to one hand.
3. **Wind-up & throw** (f`49`, `Release`): whip chain `hips -> torso -> shoulder -> elbow -> wrist` keeps planted foot flat (`0.0004` studs slide).
4. **Flight** (f`49–63`): `~0.5 s` slight arc ahead with frost trail and sparkles.
5. **Impact & Explosion** (f`64` `Impact` -> f`90`): ball stays visible to ground contact; **explosion starts 1 frame later**: flash f`0–2` (`5`-stud white-cyan star `0.06 s` + `9`-stud glow `0.1 s`), frosted shockwave (`2 -> 19.5` studs), dark+additive frost-crack decal (f`1–38`), faceted hex crystal cluster (`1` centre + `5` main `20°–48°` lean + `4` base spikes in `ice_mound`, staggered 1 f, back-ease overshoot, hold `~10 f`, shatter f`16–20` into `3` shards/spike gravity `-40`), low cold mist (`9` puffs `LE 0.15`, pulled toward camera so spikes don't hide them), glitter; recover f`90–110`.

### Material-Aware Hit Sparks and Pooled Impact Decals
- `RaycastResult.Material` reports base `Enum.Material` (not `MaterialVariant` name). Resolve in order: `ImpactKind` attribute (instance/ancestors) -> `MaterialVariant` -> `Enum.Material` -> `DEFAULT`.
- **Profiles:** `Metal`/`DiamondPlate` (10 additive fast sparks, decal `0.45`, `10 s`); `Wood`/`WoodPlanks` (7 tumbling splinters, `0.55`, `10 s`); `Concrete` (8 dust + chips, `0.6`, `10 s`); `Grass` (6 dirt, no decal); `Water` (12 splash + ring, no decal).
- **Spark aim:** `reflect = dir - 2 * dir:Dot(normal) * normal`; emit along `(normal + reflect).Unit` from one pooled emitter per profile.
- **Decal ring buffer:** pre-allocate `64–150` anchored non-colliding front-`Decal` parts (fewer mobile); place at `Position + Normal * 0.02` (`0.01–0.05` stops z-fighting) with random roll and `±15%` size jitter; overwrite oldest; fade `Transparency -> 1` over last `1 s`. Skip decals on thin parts (`minDim < decalSize`), `Grass`/`Water`, or unanchored parts (unless welded); on shotguns/miniguns emit sparks for all hits and throttle decals.

## Flipbook Textures and Preview Calibration

### Authoring Greyscale VFX Textures and Flipbooks
Keep all VFX sprites and strips white/greyscale + alpha so Roblox recolours one texture library across all elements via `Color` (`main`/`hot`/`dark`/`glow`/`spark`/`debris`/`deep`), including dark ink (`LightEmission = 0`):
- **Exact canvas dimensions:**
  - Single sprites: `256x256` (small fast sparks) or `512x512`.
  - Beam/trail strips: `512x128` or `1024x256`.
  - Flipbooks: **strictly `1024x1024`** (`Grid2x2` = `512 px` cells, `Grid4x4` = `256 px` default, `Grid8x8` = `128 px`, gutter `0`, clipped frame per cell `f00..f15` left-to-right, top-to-bottom). Studio rejects non-`1024x1024` flipbook sheets.
- **Mip-bleed safe margins:** inset art by `16 px` (`512` cell), `12 px` (`256` cell), or `8 px` (`128` cell) so soft blurs hit `0%` alpha before cell borders (even crisp sparks need `1–2 px` AA + padding).
- **Fix dark alpha halos ("fade to black"):**
  - Set **every** fill and gradient stop colour to pure white (`#FFFFFF`) and vary opacity only; transparent black creates grey/dark fringes when filtered.
  - Inspect exports over **both mid-grey and white** backgrounds (a ring visible on white only = dark fringe). Run an edge-dilate/bleed pass if blurs still fringe.
  - Test in Studio under both `LightEmission = 1` (hides fringes) and `LightEmission = 0` (exposes every fringe on dark ink and smoke).
- **Export and upload rules:** PNG with alpha (never JPG), scale `1x` for 1024, **Trim = OFF** (trimming breaks grid alignment and pivot centers), transparent background, own account uploads only, abstract shapes. Remember a `1024` sheet uses 4x the memory of `512` and low-memory phones auto-disable flipbooks to frame 0—ensure frame 0 reads acceptably standalone.

### Offline Preview Colour and Framing Calibration (Blender -> Roblox)
When rendering offline VFX previews to match Roblox Studio:
- **Linearise Roblox `Color3` (sRGB):** Roblox `Color3` values are sRGB while Blender shaders expect scene-linear. Skipping conversion double-applies gamma and makes effects pale/pastel (measured `+1.4` to `+1.8` blind-review points gained from conversion alone). Apply per channel (`c` in `0..1`):
```lua
-- Same sRGB -> linear formula used for preview parity and Rec. 709 checks
local function srgbToLinear(c: number): number
	return if c <= 0.04045 then c / 12.92 else ((c + 0.055) / 1.055) ^ 2.4
end
```
- **View transform:** set Blender Color Management to **`Standard`**—never `AgX` or `Filmic`, which desaturate bright emissive VFX. Calibrate `LightEmission`/`Brightness` multipliers against one side-by-side Studio `screen_capture`.
- **Exact game framing and ground height:** shoot from third-person game camera distance and height on a neutral stage (dark ink vanishes on a dark stage), tracking root during dashes. Match floor height to exact character ground (`0.16` studs too low—`2.84` vs `3.0`—buried all ground decals).
- **Motion micro-details:** use front-loaded sqrt erosion over linear, `0.03 s` holds over `0.05 s`, continue drifting arcs during fade, and emulate effect `PointLight`s accurately. Never hide a Roblox defect with a preview-only clean-character pass—fix the effect itself.

## VFX Replication and Performance Budgets

### Server-Validated Replication Protocol
Caster predicts on input (`important = true`, avoiding `80–250 ms` RTT lag) and sends `(presetId, aim)` only—never trusting client size, colour, CFrame, or Instances. Server validates in 7 steps:
1. **Shape:** `type(presetId) == "number"` and `typeof(aim) == "Vector3"`.
2. **Allowlist:** `presetId` in client-castable `CastRules` (reject server-only presets like boss telegraphs/level-ups).
3. **Finite:** reject NaN (`v ~= v`) and huge vectors.
4. **Alive:** character exists and `Humanoid.Health > 0`.
5. **Clamp range:** clamp aim (e.g., `160` studs projectile, `40` teleport) so caster alignment stays close.
6. **Rate limits:** per-preset cooldown with `0.05 s` clock-jitter grace + per-player token bucket (**burst `6`, refill `3/s`**).
7. **Authoritative gameplay + broadcast:** resolve hits/damage on server, then send one 6-field positional payload `(caster, presetId, cf, elementIndex, seed, aux)` to players within **`250` studs**, skipping caster (`presetId`/`elementIndex` use append-only tables; `Random.new(seed)` syncs deterministic onlooker choices):
```lua
--!strict
local Players = game:GetService("Players")
local RADIUS, rng = 250, Random.new()
local function broadcast(remote: RemoteEvent, caster: Player?, presetId: number, cf: CFrame, elementIndex: number, aux: Vector3?, skip: Player?)
	local seed = rng:NextInteger(1, 2147483646)
	for _, p in Players:GetPlayers() do
		local root = p.Character and p.Character:FindFirstChild("HumanoidRootPart")
		if p ~= skip and root and root:IsA("BasePart") and (root.Position - cf.Position).Magnitude <= RADIUS then
			remote:FireClient(p, caster, presetId, cf, elementIndex, seed, aux)
		end
	end
end
```
- Use `UnreliableRemoteEvent` (`< 900` bytes; Roblox drops `> 1000` bytes) for frequent cosmetics; reliable `RemoteEvent` for gameplay telegraphs/heals (include `Workspace:GetServerTimeNow()` start time for late receivers). Use character Attributes for persistent states.

### Budgets, Culling, and Client Governor
- **Seven client cost axes:** fill-rate overdraw (biggest mobile killer: one `40`-stud near puff costs more than `300` distant sparks), particle simulation (`EmitCount + Rate * Lifetime.Max`), draw calls, instance churn, per-frame `ParticleEmitter` property churn, shadow-casting lights, and per-effect script loops (use one `debug.profilebegin("FxStep")` stepper).
- **Hard budgets:** per-module live cap **`900` PC / `360` touch** (drop decor `> 75%`); full arena governor **`3,000`–`3,200`** particles/2s caster (`5,600` ult, onlookers `0.5x`); sword swing `<= 140` beams / `30` emitters (`44 / 10` low detail); kit folder `<= 16` emitters, `2` lights (`Range 18`, `Brightness 1.6`), `< 2,500` instances; `<= 3` large non-floor pieces + `1` floor/cast; `<= 35%` screen share (`55%` ult); camera-line pieces `>= 0.75` Transparency; life caps `1.4 s` (`2.2 s` floors). Pool cap: `peak concurrency + 25%`.
- **Distances & sleepers:** onlookers half-detail/drop decor `> 160` studs, cull `> 220` studs; ambient emitters sleep staggered (`4/frame`) with `0.85x` hysteresis (e.g., sleep `230`, wake `200`; portals `> 300`, waterfalls `> 650`). Target **`< 33 ms` (30 FPS)** on phone in worst repeatable 4–8 player fight; cut onlookers -> decor -> large transparent sheets -> streams -> own FX (never cull gameplay telegraphs or own hit confirms).
```lua
--!strict
-- FxGovernor: decide once at spawn; gameplay FX never skipped (min scale 0.5)
local Players = game:GetService("Players")
local BUDGET, FAR_DECOR, FAR_ALL, ONLOOKER = 3000, 160, 220, 0.5
local live, detail = 0, 1
local function request(r: { cost: number, position: Vector3, life: number, owner: Player?, gameplay: boolean? }): number
	local cam = workspace.CurrentCamera
	local dist = if cam then (r.position - cam.CFrame.Position).Magnitude else 0
	local mine = r.owner == Players.LocalPlayer
	local scale = detail * (if mine then 1 else ONLOOKER)
	if r.gameplay then
		scale = math.max(scale, 0.5)
	else
		if not mine then
			if dist > FAR_ALL then return 0 end
			if dist > FAR_DECOR then scale *= 0.5 end
		end
		if live + r.cost * scale > BUDGET then
			if mine and live + r.cost * scale * 0.5 <= BUDGET * 1.2 then scale *= 0.5 else return 0 end
		end
	end
	local spent = r.cost * scale; live += spent
	task.delay(r.life, function() live -= spent end)
	return scale
end
```
