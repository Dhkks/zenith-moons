---
title: Roblox Modeling Readability reference
---

<!-- tldr:start -->
Practical readability engineering for Roblox 3D models: `70 deg` vertical FOV studs-to-pixels math (`1 px ≈ d/520` on `720 px` phone), 5 gameplay distance bands, paired proportion exaggeration, 4-view/roster silhouette testing (`Highlight`), 12 art-direction perception rules, distance-calibrated bevels/chamfers and non-bevel edge highlights, sagitta cylinder segment counts, directional triangle spend + `RenderFidelity` (`250/500`-stud LOD), `4–8` page modeling style bibles, and an 8-level critique/paintover workflow with copy-paste Blender Python and Studio Luau checks.
<!-- tldr:end -->

## Roblox Camera Scale and Distance Exaggeration

### Fixed Roblox Constants and Studs-to-Pixels Math
- **Scale & movement:** `1 stud = 0.28 m`. Classic blocky avatar `~5 studs` (`1.4 m`); realistic avatar `~6–6.5 studs` (`1.8 m`). `CharacterJumpHeight = 7.2 studs` (`JumpPower = 50`), walk speed `16 studs/s`, max slope `89 deg`.
- **Camera:** Default vertical FOV `70 deg` (clamped `1–120 deg`), `NearPlaneZ` `0.1–0.5 studs` (keep 1st-person tools `>= 0.5 studs` in front), zoom `0.5–400 studs`, default start `~12–13 studs` behind head pitching `10–40 deg` down, occlusion `Zoom`.
- **Pixel formula:** `pixels = size_studs * screen_height_px / (2 * d * tan(FOV / 2))`. At `70 deg` (`2 * tan(35 deg) ≈ 1.40`): `pixels = size * H / (1.40 * d)`. Use **`720 px`** (conservative phone render height) and **`1080 px`** (PC).
- **Phone (`720 px`) minimums:** `1 px ≈ d / 520` studs; minimum reliable feature (`2 px`) `≈ d / 260`; comfortable (`3 px`) `≈ d / 170`.
  - `8 studs` (hand/counter): `1 px = 0.015`, `3 px = 0.05 studs`.
  - `15 studs` (follow cam): `1 px = 0.03`, `3 px = 0.09 studs`.
  - `40 studs` (buildings/ranged): `1 px = 0.08`, `3 px = 0.25 studs` (`0.1`-stud bar = `1.3 px` phone -> vanishes).
  - `100 studs` (landmarks): `1 px = 0.19`, `3 px = 0.6 studs`.
  - `300 studs` (skyline): `1 px = 0.6`, `3 px = 1.8 studs` (`40`-stud tower at `300` studs = `~69 px` phone, same screen height as an `8`-stud enemy at `60` studs).
- **Horizontal FOV (`2 * atan(tan(35 deg) * aspect)`):** `4:3` tablet (`1.33`) `~86 deg`; `16:9` PC (`1.78`) `~102 deg`; `19.5:9–20:9` phone (`2.17–2.22`) `~113 deg` (exposes side facades clipped on 16:9; UI covers corners).
- **Avatar-unit architecture (5-stud baseline):** Door height `7–8 studs` (`1.4–1.6x`; real 2 m = `7.1` studs is tight with hats), door width `4–6 studs` (`0.8–1.2x`), corridor `8–12 studs`, indoor ceiling `10–15 studs` (real `2.5 m = 9` studs pops camera), table `2.5–3 studs`, step rise `1–1.5 studs` (stairs `1–2` rise / `2–3` tread), see-over low wall `< 3 studs`, jumpable `< 6 studs`.

### Five Distance Bands, Exaggeration Rules, and Gameplay Safety
- **Bands** (design dual-band assets for the farther band first): (1) **Hand (`0–10`)**: tools, close pets, counters; (2) **Character (`10–25`)**: avatars, NPCs, melee; (3) **Engagement (`25–80`)**: ranged enemies, nearby buildings, pickups (highest payoff); (4) **Landmark (`80–400`)**: gates, towers, arenas; (5) **Skyline (`400+`)**: streamed silhouettes.
- **Character multipliers:** Head `1.3–2x` (chibi `2.5–3x`), hands/feet `1.3–1.6x`, eyes `1.5–3x`, signature weapon `1.3–2x`, heavy shoulders `1.4–2x`, waist/neck **`0.7–0.9x`**. Always **exaggerate in pairs** (one up, neighbor down, or model looks inflated).
- **Prop multipliers & Lantern Rule:** Window frames/trims `2–4x`, handles/knobs/lamps `1.5–2.5x`, roof overhang `1.5–2x`, fence posts `0.4–0.8 studs` with `>= 0.6`-stud gaps, sign letter height `>= d / 25 studs` (switch to icons if smaller). **Lantern Rule:** exaggeration shrinks as objects grow (`2`-stud prop `~2x`, `20`-stud building `~1.2x`, mountain `1x`). Untextured styles add **`~1.5x`** extra trim boost because no painted edges exist.
- **Gameplay traps:** Size doorways for largest allowed avatar + `>= 1 stud` margin/side; set decorative path props `CanCollide = false` or base-hugging Box colliders for Pathfinding; keep path-adjacent props within `15 studs` under `1.5x` avatar height (or `CanQuery = false` for custom camera); decouple weapon hitboxes from oversized meshes; test grips on small and large avatars. **Never exaggerate** realistic PBR games, obby/parkour walkable tops, UGC bounds, modular outer snap grids, or VR stereo scale. Sprint FOV (`+6 to +10 deg`) shrinks features; `20 deg` icon cameras distort gameplay models.
- **Matched Blender camera:** `1 BU = 1 stud`, non-export `Scale_Ref` with `5` and `6.5` proxies; Lens Unit `Field of View`, Sensor Fit `Vertical`, `70 deg`; render `1560x720` (`2.17` phone) + `1920x1080` (16:9 Safe Areas); keyframe `Track To` head camera at `12.5, 25, 40, 80` units (`3–4` up, `15–20 deg` down).

### Studio Pixel-Height Measurement Script
```lua
local Selection = game:GetService("Selection")
local camera = workspace.CurrentCamera
local TARGET_HEIGHT = 720

local target = Selection:Get()[1]
assert(target, "Select a Model or BasePart first")
local cf, size = target:IsA("Model") and target:GetBoundingBox() or target.CFrame, target:IsA("Model") and select(2, target:GetBoundingBox()) or target.Size

local minY, maxY, half = math.huge, -math.huge, size / 2
for _, sx in { -1, 1 } do
	for _, sy in { -1, 1 } do
		for _, sz in { -1, 1 } do
			local screen, onScreen = camera:WorldToViewportPoint(cf * Vector3.new(half.X * sx, half.Y * sy, half.Z * sz))
			if onScreen then
				minY, maxY = math.min(minY, screen.Y), math.max(maxY, screen.Y)
			end
		end
	end
end
if minY < math.huge then
	local px = maxY - minY
	local dist = (camera.CFrame.Position - cf.Position).Magnitude
	print(string.format("%s: %.0f px here, ~%.0f px on %dp phone, %.1f studs", target.Name, px, px * TARGET_HEIGHT / camera.ViewportSize.Y, TARGET_HEIGHT, dist))
end
```

## Shape Language Silhouettes and Art-Direction Principles

### Hierarchy, Shape Grammar, Negative Space, and Tangents
- **Read order:** **Silhouette -> Big value groups -> Colour -> Surface detail.** Graphics quality 1 strips shadows and bright player avatars compete; silhouette never disappears.
- **Mass ratios:** Primary **`60–70%`** (reads `>= 30` studs), Secondary **`20–30%`** (`2–5` masses, reads `10–30` studs), Tertiary **`< 10%`** (aliases past `15%`). Step each tier **`2–3x`** smaller in longest dimension. In untextured art, promote detail up one tier (thick secondary buckle) and use zero-tri flat colour blocks over `0.05`-stud ridges.
- **Grammar:** `~70%` dominant shape family + `~30%` accent family; pair **straights against curves** on the same mass; break repetition with **`20–40%`** spacing variation, **`30–50%`** size variation, and `2–6 deg` lived-in lean.
- **Negative space & tangents:** Gaps must be `>= 2 px` at max distance (`~0.1–0.15` studs at `15`, `~0.5` studs at `60`); verify in **idle pose**, not T-pose. Fix tangents (barely touching edges) by overlapping `>= 10%` of the smaller shape or clearly separating.

### Four-View Silhouette, Roster Testing, and Studio Highlight Script
- **4 required Roblox views (at real pixel height):** Side (`90 deg`), Front 3/4 (`45 deg`, `>= 1` secondary breaks outline), High 3/4 (`30–40 deg` down, follow cam), Top-down (`70–90 deg` / `80 deg` Blender for pets/pickups). Test heights: Hero `150–250 px`, Enemies `40–80 px`, Landmarks `30–60 px`, UI icons `64–128 px`; **hard ID floor `30–40 px`**. Flip horizontally to catch lopsidedness.
- **Roster test:** Line up black silhouettes at real scale; unique primary per role, size steps `>= 1.5x`, higher threat = spikier/leaning (never colour-only), upgrades add silhouette (crest/gem/raised lid). Skip individual tests for background crowds (test skyline), single kit pieces (test assembled building), and 1st-person weapons (test behind hand).
- **Blender Workbench sheet:** `Roster` collection spaced `1` unit apart at ground origin; Engine `Workbench`, Lighting `Flat`, Single Colour `(0,0,0)`, white BG, Outline/Cavity/Shadow off; 4 ortho cameras rendered small (`512x128` for ~6 enemies).
```lua
-- Command bar: toggle black silhouette on selected Models/BaseParts (max 255 Highlights active; remove before publish)
local Selection = game:GetService("Selection")
local TAG, removed = "SilhouetteCheck", 0
for _, h in workspace:GetDescendants() do
	if h:IsA("Highlight") and h.Name == TAG then h:Destroy(); removed += 1 end
end
if removed == 0 then
	for _, target in Selection:Get() do
		if target:IsA("Model") or target:IsA("BasePart") then
			local h = Instance.new("Highlight")
			h.Name, h.FillColor, h.FillTransparency, h.OutlineTransparency = TAG, Color3.new(0, 0, 0), 0, 1
			h.DepthMode, h.Adornee, h.Parent = Enum.HighlightDepthMode.Occluded, target, target
		end
	end
end
```

### Twelve Art-Direction Perception Principles (Fix Cause Model-Wide)
1. **Primary mass owns identity:** Cover secondaries—if the base mass still reads wrong (e.g., dragon snout on flower boss), rebuild the primary mass.
2. **Pareidolia near faces:** 1 centreline part = mohawk; 2 symmetric = ears/horns; `5–7` overlapping parts in a ring = one cohesive frame (mane/petals).
3. **Taper = grown; uniform = made:** Organic appendages peak at `30–40%` length and taper (`>= 1` voxel tip, no floating cubes).
4. **Decisions beat density:** 5 bold shapes beat 10 ragged ones; lock one detail/bevel/voxel scale per asset.
5. **Value directs the eye:** Place darkest dark against brightest bright at the focal point (recessed sockets/mouth); shrink any non-focal gold/neon accent that out-areas the focal point.
6. **Uneven repetition + `5–15%` asymmetry:** Equal spacing looks like a comb; mix corner hero shapes + uneven fillers with subtle `5–15%` variation.
7. **Bridge every joint:** Add a **collar** (ruff/guard/sepals), **flare/fillet** (trunk-to-roots), or **wrap/overlap**; unbridged joints look pasted.
8. **Load & support:** Thicken supports toward load and balance top-heavy masses with grounded contact.
9. **Distinct part signatures:** Separate part families (roots vs leaves) by thickness, tip sharpness, value, and flow direction.
10. **Check all 4 angles every round:** Catches flat-fan silhouettes and hollow backs early.
11. **Visible preview artifacts are real:** Fix or prove absent in-game; never wave them away.
12. **Briefs name symptoms; liked images are truth:** Treat "remove mohawk petal" as "fix isolated spike", **lock** user-approved versions against redesign (save every version; user preference overrides rubric score).

## Bevels Chamfers and Untextured Edge Highlights

### Distance-Sized Bevel Widths and Segment Cost
- Perfect `90 deg` corners have zero width and disappear when neighboring planes share similar lighting. Bevels catch light without painted textures, controlled by **screen width (`>= 2 px`)**, **light-to-normal contrast** (high ambient kills bevels), and **material specular/roughness**.
- **Width formula:** `max(1–3% object size, 2-px distance rule)` (double for landmarks):
  - `5–10 studs` (tools/pets/counters): min `0.02–0.04`, typical `0.03–0.06 studs`.
  - `15 studs` (characters/nearby props): min `~0.06`, typical `0.06–0.12 studs`.
  - `40 studs` (buildings/ranged): min `~0.15`, typical `0.15–0.3 studs`.
  - `100 studs` (landmarks): min `~0.4`, typical `0.4–0.8 studs`.
- **Toy threshold:** Bevels **`> 6–8%`** of smallest dimension read as soft/inflated plastic toys. Lock widths per size band in the style bible.
- **Segment choice:**
  - `1-seg` **Chamfer** (`~2` tris/span): crisp single highlight; mandatory for flat-shaded faceted low-poly (`3-seg` flat looks stepped), distant architecture, mobile.
  - `2-seg` **Soft bevel** (`~4` tris + corners): smooth gradient with `Weighted Normal` (or `Harden Normals`, **never both**); default stylized props/characters.
  - `3+ seg` **Round bevel** (`6+` tris): hero silhouette curves only.
  - *Budget trick:* `1-seg` chamfer with `Harden Normals = OFF` + `Smooth by Angle` > chamfer angle mimics a 2-seg gradient at half tris (slightly softens flats—verify in Studio).
- **Hidden GPU vertex cost:** Hard edges, UV seams, and colour splits duplicate render vertices (worst case `~3` verts/tri on flat chamfered boxes). A smooth `2-seg` bevel shares vertices and can cost **fewer GPU vertices** than a sharp flat box despite more triangles.

### Roblox Lighting, Materials, Alternatives, and Untextured Rock Recipe
- **Lighting & quality:** `Lighting.Technology` is deprecated (use `LightingStyle`/modern Studio lighting controls); realistic lighting paths sharpen bevel speculars, while voxel lighting (`~4`-stud cells) skips local small-bevel shadows. Strong sun key + moderate `Ambient`/`OutdoorAmbient` preserves highlights. Geometry bevels survive graphics quality 1 when shadows vanish.
- **Materials & colour pipeline:** `SmoothPlastic` gives clean diffuse; `Glass/Metal/Foil` or lower-roughness `MaterialVariant` boost edge speculars. `MeshPart.Color` multiplies imported vertex colours (verify in Studio); `SurfaceAppearance` overrides texture and vertex-colour blending under it is undocumented—test first. Check importer's ignore-vertex-colours toggle and export GLB with `export_vertex_color='ACTIVE'` or FBX with sRGB vertex colours.
- **4 non-bevel edge alternatives:** (1) Vertex-colour edge brightening (needs edge loops near corners or colour smears across full face); (2) Single quad light trim strip on ridges/frames; (3) Inverted-hull outline (doubles tris + draw call unless merged; thins at distance; never abuse `Highlight` for world outlines); (4) Shared `256`/`512` gradient palette atlas strip mapped to bevel faces.
- **Untextured Rock Recipe (`< 400` tris, `20–60` studs):** Cube -> Subdiv 2 (apply) -> sculpt chunky flat top (straight vs curve) -> Decimate Planar `10–15 deg` -> Decimate Collapse `~250` tris (apply) -> Bevel Absolute `0.15` studs, `1 seg`, Angle `35 deg`, Clamp Overlap ON (`~350–400` tris) -> Flat shade -> add `Col` (`Face Corner`, `Byte Color`, white) -> Vertex Paint `Dirty Vertex Colors` (Highlight `150 deg`, Dirt `30–60 deg`, Blur `1`, Iter `1`) constrained to **`0.75–1.0`** (wider contrast creates patchy triangle streaks!) + optional `+5%` top-face lift -> box-project UVs -> export FBX sRGB vertex colours -> Studio `SmoothPlastic` + `MeshPart.Color`.
- **Do NOT bevel:** Strict voxel grids, `>= 300`-stud skylines, colliders, thin parts where bevel `> 1/3` thickness, or touching modular kit seams.

## Camera-Driven Triangle Spend and LOD Allocation

### Sagitta Segment Math and Camera Visibility Priorities
- Triangles earn their keep only on **(1) silhouette curvature**, **(2) curved interior shading**, and **(3) untextured colour borders**. Flat subdivisions, interior faces, and `< d / 520` studs detail are waste.
- **Sagitta formula:** `s = r * (1 - cos(pi / n))`. Smooth silhouettes need `s <= 1 px` (`d / 520` studs on `720 px` phone):
  - `r = 0.25` (handle/finger): `9` (`8` studs) / `7` (`15`) / `4` (`40`) / `3` (`100`).
  - `r = 1.0` (barrel/limb): `18` (`8`) / `14` (`15`) / `8` (`40`) / `6` (`100`).
  - `r = 3.0` (tower/crown): `31` (`8`) / `23` (`15`) / `14` (`40`) / `9` (`100`).
  - `r = 10.0` (dome/big rock): `57` (`8`) / `42` (`15`) / `26` (`40`) / `16` (`100`).
- **Style factor:** Use **`~1/2`** of table for soft low-poly, **`~1/3`** for faceted low-poly. Always scale segments by both radius and distance; delete hidden cylinder caps (`n - 2` tris each).
- **Visibility ranking:** (1) Top & upper sides (camera pitches `15–40 deg` down); (2) Player avatar **BACK** (capes/packs/sheathed gear are on screen most of the session—spend more on back than front); (3) NPC/enemy front 3/4; (4) Free-standing backs; (5) Undersides & against-wall backs = delete.
- **Prune vs invest:** Delete grounded bottoms + bottom bevel rings (saves up to `~20%` on rounded bevelled props), touching modular faces, `Select All by Trait -> Interior Faces`, map-edge backs, and sub-1px detail. Pair open-bottom meshes with simple Box colliders (`CollisionFidelity` Default/Precise can misbehave on open shells). Invest saved tris in top silhouettes, deforming joint loops, one focal feature, and planned colour borders.
- **Skip directional culling on:** Physics/flippable props, rotating shop/inspect items, UGC accessories, `< 300`-tri meshes, and free-fly/top-down cameras.

### Zone Budgets, Instancing, `RenderFidelity`, and Blender Spend Script
- **Zone spend shares:** Hero landmarks (`1–3`/zone) `15–25%`; Path-side props (`<= 25` studs) `30–40%`; Interactables `15–20%`; Background filler `15–25%`; Skyline `5–10%`.
- **Instancing > unique low-poly:** 40 clones of one `1,200`-tri rock render cheaper and look sharper than 40 unique `400`-tri rocks.
- **`MeshPart.RenderFidelity = Automatic`:** Roblox auto-simplifies at **`250` and `500` studs**. Assets viewed `< 250` studs keep full tris; auto-LOD drops thin antennae/spikes—thicken silhouette-critical protrusions and inspect at `250` and `500` studs.
```python
# Blender (Object mode): report triangle spend by world-space direction
import bpy
obj = bpy.context.active_object
rot = obj.matrix_world.to_3x3().normalized()
buckets = {"top": 0, "bottom": 0, "front": 0, "back": 0, "left": 0, "right": 0}
total = 0
for poly in obj.data.polygons:
    tris = poly.loop_total - 2
    total += tris
    n = rot @ poly.normal
    ax = max(range(3), key=lambda i: abs(n[i]))
    key = ("top" if n.z > 0 else "bottom") if ax == 2 else (("front" if n.y < 0 else "back") if ax == 1 else ("right" if n.x > 0 else "left"))
    buckets[key] += tris
print(f"{obj.name}: {total} tris")
for k, v in buckets.items():
    print(f"  {k:6s} {v:6d}  {100 * v / max(total, 1):5.1f}%")
# Flags: grounded prop with bottom > 10% -> delete underside; wall prop with back > front -> misbuilt.
```

## Style Bibles Structured Critique and Paintovers

### Twelve-Part Modeling Style Bible (`4–8` Pages)
- **8 drift sources (most visible first):** Scale, edge treatment, segment density, colour/value, material choice, shading style, detail density, proportions. Skip formal bibles for solo jams; write once a 2nd artist joins or asset count `> 50`.
- **Authoring rules:** Numbers over adjectives, ranges for taste (`lean 2–4 deg`), 1 rule/line + 1-clause why, versioned changelog with migration notes, and reuse the exact numbers in procedural/AI generators.
- **12 sections:** (1) 1-para intent + 3 boundary refs (on-target, too detailed, too plain); (2) Scale sheet (`5`/`6.5` proxies + exaggeration multipliers); (3) Snap grids (`0.5–1` props, `2–4` buildings) & pivots (bottom-centre grounded, back-bottom walls, grip held, forward `-Z`); (4) Edge table by size band (e.g., `< 3` studs `0.06–0.08` 2-seg Weighted Normal; `3–10` `0.12–0.2` 2-seg; buildings `0.2–0.3` 1-seg chamfer Smooth by Angle `30 deg`; rocks `0.15` 1-seg flat); (5) Segment table by radius (`<0.5: 8`, `0.5–2: 12`, `2–6: 16`, `>6: 24+`); (6) Target + **hard ceiling** tri budgets (small `300/800`, med `1k/2.5k`, building `3k/6k`); (7) Palette hex/RGB + value bands (large `35–65%`, accents `> 75%`, shadow `< 25%`, max `4 + 1 accent`/asset, **one** colouring method per class); (8) Allowed `Material`/`MaterialVariant` (`Neon < 5%` area); (9) Shape grammar + do/don't pairs (`roof sag 0.3–0.5`, `plank gaps >= 0.15`, width variance `15–30%`); (10) `3–5` **golden assets** in shared `.blend` + Studio `StyleGolden` folder; (11) Naming/file conventions for automated pre-export checks; (12) Yes/No reviewer checklist.

### Studio Palette/Material Audit and Greyscale Value Scripts
```lua
-- Command bar: audit selected models against style-bible palette & materials (extend with MaterialVariant whitelist; skips vertex/texture maps)
local Selection = game:GetService("Selection")
local PALETTE = {
	wood_mid = Color3.fromHex("8A5A3B"), wood_dark = Color3.fromHex("5C3A26"),
	stone_light = Color3.fromHex("B8B2A7"), stone_dark = Color3.fromHex("6E6A63"),
	leaf_mid = Color3.fromHex("5E9E4A"), accent_gold = Color3.fromHex("F2C14E"),
}
local ALLOWED = { [Enum.Material.SmoothPlastic] = true, [Enum.Material.Slate] = true, [Enum.Material.Neon] = true }
local TOL, issues = 0.04, 0
local function okColor(c)
	for _, p in PALETTE do
		if math.abs(c.R - p.R) <= TOL and math.abs(c.G - p.G) <= TOL and math.abs(c.B - p.B) <= TOL then return true end
	end
	return false
end
for _, root in Selection:Get() do
	for _, part in root:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 then
			local bad = {}
			if not okColor(part.Color) then table.insert(bad, "colour " .. part.Color:ToHex()) end
			if not ALLOWED[part.Material] then table.insert(bad, "material " .. part.Material.Name) end
			if #bad > 0 then issues += 1; print(part:GetFullName(), table.concat(bad, ", ")) end
		end
	end
end
print(("Style audit done: %d parts off-bible"):format(issues))
```
```lua
-- Command bar (review copy only; remove before publish): greyscale value check
local Lighting = game:GetService("Lighting")
local existing = Lighting:FindFirstChild("ValueCheck")
if existing then existing:Destroy() else
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Name, cc.Saturation, cc.Contrast, cc.Parent = "ValueCheck", -1, 0, Lighting
end
-- Verify: 2-3 clear value groups/model, separation from ground/sky, strongest dark-vs-light at focal point.
```

### Eight-Level Critique Order, Paintovers, and Iteration Checkpoints
- **Review in context:** Real camera, `2.17` phone aspect, beside golden assets/neighbours, darkest + brightest lighting + low graphics, shrunk to thumbnail pixel size.
- **Fixed 8-level order (STOP at first failing level):** 1. Purpose -> 2. Silhouette/primary -> 3. Proportions -> 4. Value -> 5. Colour -> 6. Edges/surface -> 7. Detail -> 8. Technical (tris/pivot/scale/UVs/collision/export).
- **4 paintover types:** Line (`2–5 min`, arrows/outlines), Shape-fill (`5–10 min`, primary mass), **Value (`10–20 min`, most useful for untextured)**, Colour (`15–30 min`, bible swatches). Use Blender **Annotate** (live) or **Grease Pencil** (persistent layer). Paint top failing level only, **slightly exaggerate** fixes (artists apply ~50%), never paint unbuildable texture, deliver side-by-side with numbered notes.
- **Note formula:** `what + where + why + how much`, cite level & bible rule, split **`3–5` must-fix** vs nice-to-have, explicitly list what works, compare revisions under identical camera/lighting.
- **3 checkpoints & stop rule:** (1) **Blockout** (`15–60 min`, grey primitives in Studio -> L1–L3); (2) **Mid pass** (`1–4 hr`, final shapes + rough colour, no bevels -> L4–L5); (3) **Final** (bevels/detail -> L6–L8). Stop when must-fix pass, matches golden assets, and round budget fits visibility (`1` round background crate; `4–5` hub hero/boss).


## Frequency Discipline Wear Physics and Quantitative Framing Gates

- **70/30 proportion split:** favor asymmetric `70/30` material/detail splits and flag monotonous `45–55%` mid-splits. Add rest areas (e.g. armored arm vs bare arm) so hero detail has contrast.
- **Wear physics:** accumulate dirt bottom-up from ground splash and place edge chips at first-contact corners—never scatter random scuffs mid-panel.
- **Sculpt frequency hierarchy:** mid-frequency forms carry the read; never jump straight from blobby primary forms to noisy high-frequency alphas. Details must **not** alter silhouette (`IoU >= 0.98` gate between secondary and detail passes). Carve creases slightly deeper than feels right because soft lighting eats sharpness.
- **Multi-look critique protocol:** inspect at grazing angles (`60–80°` off normal) to expose lumps/seams, sweep a moving light over a **neutral standard shader** (MatCaps bake lighting and hide plane errors), flip upside-down to reset eye bias, and squint at `~128 px` thumbnail size. Check eyes in perspective, never ortho alone.
- **Additional numeric gates:**
  - **Albedo linear bounds:** keep neutral albedo linear luminance inside `0.04–0.90` (avoid dead blacks and blown whites).
  - **90° roughness Turn Test:** sweep key light `90°` to verify distinct roughness reads (metal/cloth/skin).
  - **Phone 360px separation:** subject maintains `>= 12/255` luma separation from background when scaled to `360 px` wide.
  - **Coplanar z-fight check:** flag same-facing overlapping faces within `<= 2 mm` (`~0.007` studs).
- **Automated camera frame audit:** run `$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/blender_frame_audit.py` for an ASCII raycast frame-share map (flags bare surfaces `>= 15%`), unreadable (`< 3%`) or edge-clipped props, and scene-wide BVH `FLOATS` detection.
