---
title: Roblox Voxel Modeling reference
---

<!-- tldr:start -->
Complete Roblox voxel modeling reference: binary-fraction stud grids (`1 / 0.5 / 0.25 / 0.125`), MagicaVoxel/Goxel/Blockbench workflows and 3 visual style archetypes, mipmap-safe `>= 8x8` palettes + HSV/OKLab hue-shifted ramps, Blender greedy mesher + cell-unit UVs + Lysenko per-corner vertex AO (`color_srgb`), Luau X-run Part builder, rigid character joint shapes + `Motor6D` manifests + 8-class chibi hero rarity ladders, and `4x4`/`8x8` modular 4-neighbour autotiling with world instance budgets.
<!-- tldr:end -->

## Scale Grids Tools Style Archetypes and Grid Audit

### Binary-Fraction Grids, Readability, and Pivots
- **Roblox constants:** `1 stud = 0.28 m`; default R15 `~5` studs; Terrain & voxel lighting = `4x4x4` stud cells; Part/mesh coords are 32-bit floats. Always use **binary fractions (`1, 0.5, 0.25, 0.125` studs)** for tiled/scripted art and compute `index * cell` (decimal grains like `0.3` accumulate float error into 1-px sky cracks). Keep Part-built voxels `>= 0.25–0.5` studs or instance counts explode.
- **Compatible game grid:** `4`-stud modules -> `0.5` env -> `0.25` chars/props -> `0.125` hero/held detail. Move snap `4` / `0.5`; Rotate snap `90 deg` (`45 deg` breaks world-axis grid; fine only for loose scatter).
- **Phone (`720 px`, `70 deg` FOV) pixels-per-cell:** `10` studs -> `0.5s=26px`, `0.25s=13px`, `0.125s=6px`; `20` studs -> `13 / 6 / 3 px`; `40` studs -> `6 / 3 / 1.6 px`; `80` studs -> `3 / 1.6 / 0.8 px`. Enforce **`>= 2 px/cell`** (`>= 4 px/cell` for faces/eyes/icons); env at `40–80` studs needs `>= 0.5`-stud cells.
- **Pivots & scale verification:** Bottom-corner for unrotated grid tiles, bottom-centre for props/chars/rotating autotiles, joint-centre for limbs. **Odd-cell trap:** `5` cells @ `0.5s` with centre pivot shifts edges by `0.25s` off grid—use even counts or corner pivots. Verify exports with a **`16x16x16` test cube** (`4x4x4` studs @ `0.25s`) beside a `4x4x4` Studio Part (MagicaVoxel OBJ = `1 unit/voxel`, scale by cell size in Blender `1 BU = 1 stud` + `Apply All Transforms`; Blockbench = `16 units/block` in many formats; Importer `Scale Unit = Studs`).

### Tools Compared and Three Style Archetypes
- **MagicaVoxel:** Dense grids up to `256^3` per model, `255` usable palette entries (index `0` empty), `MATL` emit does NOT export (split to `Neon`). Best route: `.vox` -> Blender **MagicaVoxel VOX format** extension (4.2+ LTS) with watertight greedy meshing. No rigging.
- **Goxel:** Unbounded sparse layers, `24-bit` RGB (danger: creates 400 near-identical shades breaking greedy merges—quantise to palette!), exports glTF 2/OBJ/VOX. No rigging.
- **Blockbench:** Box modeller with pixel UVs + bones/keyframe rigging. Use **Generic Model** -> export **glTF/GLB** (Blender cannot import Blockbench's ASCII FBX; glTF triangulates without shared verts); prefer per-face UVs and disable anti-aliased brushes. *Matching mixed tools:* lock `1 px = 1 voxel` (`0.25s` -> `4 px/stud`), shared palette, matching AO.
- **7 shared voxel grammar rules:** 1 grid/model, visible steps (no smooth primitives), 1 main hue + 1 glow colour, 3 tones/material, eyes/hero glow brightest, readable black silhouette at `30–40 px`, merge after building.
- **3 style archetypes:**
  - *A. Glow-trim showpieces:* Very dark tinted body (never neutral grey), `Neon` edges only (Rank 1 few % -> Rank 5 `1/10–1/6` glow, up to `~3k` cells at `0.4s`), 1 `PointLight`/core (`Range 10–16`, `Brightness 1–2`), `Bloom` threshold `> 1`, voxel cube particles `0.05–0.3s` (`20–40` pooled Parts, pause `> 150` studs).
  - *B. Outlined studded toy-box heroes:* `40–50` cells tall; **never real stud geometry** (`~20` tris/face)—use shared overlay (`UV 8 studs/tile`), tiling normal map, or baked square-stud atlas (tuned stud: `44%` cell, top/left `x1.32`, bottom/right `x0.62`, cap `x1.07`, `Neon` smooth). Outlines: inverted hull (`Solidify 0.16s` -> bosses only, doubles tris), `Highlight` (`FillTransparency = 1`, max `255` active), or texture seam lines (crowds).
  - *C. Soft pastel companions:* Iconic rounded blob/fruit/planet, shared face layout across set, 1 silhouette accessory, bob/turn idle (`few hundred` cells).
```lua
--!strict
-- Studio Command Bar: report selected axis-aligned parts off the CELL stud grid
local Selection = game:GetService("Selection")
local CELL, TOL, report = 0.25, 1e-3, {} :: { string }
local function offGrid(v: number): boolean return math.abs(v / CELL - math.round(v / CELL)) * CELL > TOL end
for _, root in Selection:Get() do
	for _, p in (if root:IsA("BasePart") then { root } else root:GetDescendants()) do
		if not p:IsA("BasePart") then continue end
		local _, _, _, r00, r01, r02, r10, r11, r12, r20, r21, r22 = p.CFrame:GetComponents()
		local aligned = true
		for _, v in { r00, r01, r02, r10, r11, r12, r20, r21, r22 } do
			if math.abs(v) > TOL and math.abs(math.abs(v) - 1) > TOL then aligned = false; break end
		end
		if not aligned then table.insert(report, `{p:GetFullName()}: rotated off axes`); continue end
		local h = p.CFrame:VectorToWorldSpace(p.Size / 2)
		local ext = Vector3.new(math.abs(h.X), math.abs(h.Y), math.abs(h.Z))
		local minC, sz = p.Position - ext, ext * 2
		for _, ax in { "X", "Y", "Z" } do
			if offGrid((minC :: any)[ax]) or offGrid((sz :: any)[ax]) then
				table.insert(report, string.format("%s: %s min %.4f size %.4f", p:GetFullName(), ax, (minC :: any)[ax], (sz :: any)[ax]))
			end
		end
	end
end
print(`Grid audit @ {CELL}s: {#report} issue(s)`); for _, l in report do print("  " .. l) end
```

## Palettes Hue Shifting Colour Routes and Filtering

### Four Roblox Colour Routes and Texture Filtering
1. **Palette texture (MV/Goxel OBJ):** 1 tiny shared texture. **Mipmap bleed trap:** 1-px swatches blend with neighbours at `~80` studs. Fix by expanding each swatch to **`>= 8x8 px`** (`128x128` holds `256` colours), snapping UVs to swatch centres, or using `SurfaceAppearance.ResampleMode = Pixelated` (verify distant mip behaviour in Studio).
2. **One mesh per colour:** Zero texture memory, instant scriptable zone recolour via `MeshPart.Color`, supports tiling stud overlays; higher instance count.
3. **Vertex colours (Goxel glTF, `.vox`, AO baker):** Zero texture memory; multiplies with `MeshPart.Color` -> set **`MeshPart.Color = Color3.new(1, 1, 1)`** (verify on 1 test mesh vs matching Part).
4. **Painted pixel texture (Blockbench):** Never put on `MeshPart.TextureID` (bilinear blur, no nearest-neighbour toggle); assign to `SurfaceAppearance.ColorMap` with **`ResampleMode = Pixelated`**.

### Three-Step Hue-Shifted Ramps, OKLab, and Exact Equality
- **Step count:** **3 steps/material** default (shadow, body, lit top); `4` only on close `0.125`-stud hero faces; `5+` turns muddy. Budgets: Prop `2–4` ramps (`6–12` colours), Character `4–6` ramps + accents (`12–20`), Zone `32–48`, Whole game `96–200`.
- **HSV hue-shifting:**
  - *Shadow:* Shift hue **`10–25 deg`** toward blue-violet (`230–270 deg`), Sat `+5..10`, Val `-20..30`. (Under blue `OutdoorAmbient`/skybox, cut shift to **`~10 deg`** to avoid double-shifting shadows purple.)
  - *Lit:* Shift hue **`10–20 deg`** toward yellow (`50–60 deg`), Sat `-5..15`, Val `+10..20`.
- **Perceptual checks:** In greyscale (`ColorCorrectionEffect.Saturation = -1`), all 3 ramp steps must separate and characters/interactables must differ from ground by **`>= 20` value points**. Step OKLab lightness `L` by **`0.10–0.15`** (HSV V misranks yellow vs blue).
- **Bit-exact float trap:** **`Color3.new(0.5, 0.5, 0.5) ~= Color3.fromRGB(128, 128, 128)`** (`0.5` vs `0.50196`)—breaks greedy Part/mesh merges! Author strictly in `Color3.fromRGB` integers, round generated HSV colours, and quantise before merging. Fix role-slot names (`Body`, `BodyShadow`, `BodyLit`, `Trim`, `Eyes`) for 0-cost palette swaps.
```lua
--!strict
-- Hue-shifted 3-step ramp + OKLab palette quantiser for exact greedy merging
local COOL, WARM = 250 / 360, 55 / 360
local function rotHue(h: number, target: number, amt: number): number
	local d = ((target - h + 0.5) % 1) - 0.5
	return (h + math.sign(d) * math.min(math.abs(d), amt)) % 1
end
local function snapRGB(c: Color3): Color3
	return Color3.fromRGB(math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255))
end
local function ramp(body: Color3, shift: number?): (Color3, Color3, Color3)
	local s = shift or 18 / 360
	local h, sat, v = body:ToHSV()
	return snapRGB(Color3.fromHSV(rotHue(h, COOL, s), math.min(1, sat + 0.08), math.max(0, v - 0.25))),
		snapRGB(body),
		snapRGB(Color3.fromHSV(rotHue(h, WARM, s * 0.8), math.max(0, sat - 0.10), math.min(1, v + 0.15)))
end

local function toLin(c: number): number return if c <= 0.04045 then c / 12.92 else ((c + 0.055) / 1.055) ^ 2.4 end
local function toOklab(col: Color3)
	local r, g, b = toLin(col.R), toLin(col.G), toLin(col.B)
	local l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ^ (1 / 3)
	local m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ^ (1 / 3)
	local s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ^ (1 / 3)
	return 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
		1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
		0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
end
local function quantise(root: Instance, palette: { Color3 }): number
	local labs = {}; for i, c in palette do local L, a, b = toOklab(c); labs[i] = { L, a, b } end
	local changed = 0
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then
			local L, a, b = toOklab(d.Color); local best, bd = 1, math.huge
			for i, q in labs do
				local dist = (L - q[1]) ^ 2 + (a - q[2]) ^ 2 + (b - q[3]) ^ 2
				if dist < bd then best, bd = i, dist end
			end
			if d.Color ~= palette[best] then d.Color = palette[best]; changed += 1 end
		end
	end
	return changed
end
```

## Greedy Meshing T-Junctions and Studio Export

### Four Meshing Tiers, T-Junctions, and Export Settings
- **32^3 solid cube math (`20,000`-tri Roblox cap):** Per-voxel cubes `393,216` tris -> culled faces `12,288` -> **greedy meshing `12` tris** (cuts typical `5k–15k` culled chars **`3–10x`**).
- **T-junction sparkles:** Greedy vertices touching a neighbour's long edge can sparkle at grazing angles. Use watertight greedy (Blender `.vox` importer option), cap rectangle widths at `~16` cells on terrain chunks, or ignore on small `0.25s` characters.
- **Tiling UVs & export:** On per-colour meshes, set `loop[uv].uv = (c[u], c[v])` (1 UV unit = 1 cell; test UV wrap on 1 `MeshPart` before bulk export; incompatible with palette textures). Force `poly.use_smooth = False` (flat cube = `24` exported verts, normal), export **GLB** (`+Y Up`, Apply Modifiers, Normals ON), never Merge by Distance across colour objects.
- **Collision & LOD:** Avoid `PreciseConvexDecomposition` on stepped voxels (snags feet)—set visuals `CanCollide = false` and place invisible box colliders stepped every `1–2` studs. `RenderFidelity = Automatic` simplifies at `250`/`500` studs (can melt voxel silhouettes—test `Precise` at `300` studs for landmarks). For runtime/destructible voxels, merge Parts along X-runs (`1,216` cells -> `459` Parts; second Z pass halves slabs; build off-world then `PivotTo`).
```python
# Blender: greedy voxel mesher with 1-UV-unit-per-cell UVs (1 BU = 1 stud)
import bpy, bmesh
from collections import defaultdict

def greedy_mesh(cells, cell_size=0.25, name="Vox"):
    if not cells: return []
    xs, ys, zs = zip(*cells.keys())
    lo, hi = (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))
    quads = defaultdict(list)
    for d in range(3):
        u, v = (d + 1) % 3, (d + 2) % 3
        for side in (1, -1):
            for s in range(lo[d], hi[d] + 1):
                mask, used = {}, set()
                for i in range(lo[u], hi[u] + 1):
                    for j in range(lo[v], hi[v] + 1):
                        p = [0, 0, 0]; p[d], p[u], p[v] = s, i, j
                        col = cells.get(tuple(p))
                        if col is None: continue
                        n = list(p); n[d] += side
                        if tuple(n) not in cells: mask[(i, j)] = col
                for j in range(lo[v], hi[v] + 1):
                    for i in range(lo[u], hi[u] + 1):
                        col = mask.get((i, j))
                        if col is None or (i, j) in used: continue
                        w, h = 1, 1
                        while mask.get((i + w, j)) == col and (i + w, j) not in used: w += 1
                        while all(mask.get((i + k, j + h)) == col and (i + k, j + h) not in used for k in range(w)): h += 1
                        for k in range(w):
                            for m in range(h): used.add((i + k, j + m))
                        pl = s + 1 if side > 0 else s
                        cs = []
                        for du, dv in ((0, 0), (w, 0), (w, h), (0, h)):
                            c = [0, 0, 0]; c[d], c[u], c[v] = pl, i + du, j + dv; cs.append(tuple(c))
                        if side < 0: cs.reverse()
                        quads[col].append((cs, u, v))
    objs = []
    for col, qs in quads.items():
        bm = bmesh.new(); uv = bm.loops.layers.uv.verify(); cache = {}
        vert = lambda c: cache.setdefault(c, bm.verts.new((c[0]*cell_size, c[1]*cell_size, c[2]*cell_size)))
        for q, u, v in qs:
            f = bm.faces.new([vert(c) for c in q])
            for lp, c in zip(f.loops, q): lp[uv].uv = (c[u], c[v])
        m = bpy.data.meshes.new(f"{name}_{col}"); bm.to_mesh(m); bm.free()
        for p in m.polygons: p.use_smooth = False
        o = bpy.data.objects.new(f"{name}_{col}", m); bpy.context.collection.objects.link(o); objs.append(o)
    return objs
```

## Voxel Baked Vertex AO Edges and Lighting

### Lysenko Per-Corner AO, Edge Treatments, and Lighting
- **Per-corner AO:** `SurfaceAppearance` has no AO slot and `4x4x4` lighting misses `0.25s` crevices. For each corner's 3 front neighbours (`s1, s2, corner`): `ao = 0 if (s1 and s2) else 3 - (s1 + s2 + corner)`, mapped to `(0.55, 0.70, 0.85, 1.00)` (or `0.70..1.00` on already-dark palettes). **Diagonal fix:** triangulate along the darker diagonal (`if ao[0] + ao[2] > ao[1] + ao[3]: split 1-3 else 0-2`) or creases form dark diamonds. Vertex AO multiplies tris `2–5x` (on large greedy chunks, bake Cycles AO to a `256–512` image texture with `4–8 px` UV margin instead). Always write **`.color_srgb`** (not linear `.color`) and set `MeshPart.Color = white`.
- **Edges & lighting:** (1) Rim colour in palette (free); (2) Normal-mapped `64`/`128 px` tile (`6–10%` outward border, OpenGL `NormalMap`); (3) Real bevel after greedy meshing (`5–10%` of cell, `1 seg`, `30 deg` -> `2–3x` tris, heroes only). Light with `LightingStyle` (`Realistic` or `Soft`), sun `35–55 deg` high and `20–30 deg` off world axes so top/front/side separate cleanly, and verify on lowest mobile quality.
```python
# Blender: per-corner voxel AO vertex colour baker (writes .color_srgb, splits darker diagonal)
import bpy
AO_LEVELS = (0.55, 0.70, 0.85, 1.00)
def bake_voxel_ao(cells, palette, cell_size=0.25, name="VoxAO"):
    filled = lambda p: p in cells
    verts, faces, colours = [], [], []
    for (x, y, z), key in cells.items():
        bc = palette[key]
        for d in range(3):
            u, v = (d + 1) % 3, (d + 2) % 3
            for side in (1, -1):
                n = [x, y, z]; n[d] += side
                if filled(tuple(n)): continue
                pl = [x, y, z]; pl[d] += (1 if side > 0 else 0)
                cs, ao = [], []
                for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    c = list(pl); c[u] += du; c[v] += dv; cs.append(tuple(c))
                    su, sv = (1 if du else -1), (1 if dv else -1)
                    s1, s2, cc = list(n), list(n), list(n)
                    s1[u] += su; s2[v] += sv; cc[u] += su; cc[v] += sv
                    a, b, k = filled(tuple(s1)), filled(tuple(s2)), filled(tuple(cc))
                    ao.append(0 if (a and b) else 3 - (a + b + k))
                if side < 0: cs.reverse(); ao.reverse()
                i0 = len(verts); verts.extend((c[0]*cell_size, c[1]*cell_size, c[2]*cell_size) for c in cs)
                tris = ((1, 2, 3), (1, 3, 0)) if (ao[0] + ao[2] > ao[1] + ao[3]) else ((0, 1, 2), (0, 2, 3))
                for t in tris:
                    faces.append(tuple(i0 + i for i in t))
                    colours.append([tuple(ch * AO_LEVELS[ao[i]] for ch in bc) for i in t])
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces); m.update()
    attr = m.color_attributes.new(name="Col", type='BYTE_COLOR', domain='CORNER')
    for poly, cols in zip(m.polygons, colours):
        poly.use_smooth = False
        for k in range(3): attr.data[poly.loop_start + k].color_srgb = (*cols[k], 1.0)
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o
```

## Voxel Characters Joints Rigging and Chibi Rosters

### Proportions, Rigid Joints, and Rigging Routes
- **Proportion archetypes:** Chibi `2–2.5` heads (`40–50%` head); Toy `3–4` heads (`25–33%`); Heroic blocky `5–6` heads (`17–20%`); Classic avatar `~20%` head. Minimums: face **`>= 6` cells** (`8–10` ideal), limbs **`>= 2` cells** (`3–4` ideal), hands/feet `1–2` cells oversized, readable black silhouette at `40 px`. Even-width limbs pivot on cell edges; odd-width on cell centres—mirror L/R pivots numerically (negate X).
- **4 rigid joint shapes (keep elbow/knee bends `<= 90–110 deg`):** (1) **Gap** (1-cell gap, chibi toy); (2) **Overlap** (child inserts 1–2 cells); (3) **Ball/cap** (stepped cube/sphere at pivot, `4`-cell even / `3`-cell odd—elbows/knees); (4) **Sleeve** (hollow parent cuff—shoulders/hips/neck).
- **Rig routes & stepped animation:**
  - *Part rig + `Motor6D`:* Zero distortion, per-part `Color` recolour; R15 (`5`-stud / `20`-cell @ `0.25s`: Head `8x8x8`, Torso `8x6x4` split `4/2`, Legs `4x6x4` `3/2/1`, Arms `3x6x3` `3/2/1` + `HumanoidRootPart` `2x2x1` + computed `HipHeight`). Author joints via a Luau manifest rather than relying on importer auto-Motor6Ds.
  - *Rigid-skinned single mesh (`> 15` parts / big creatures):* Assign each limb's vertices **`100%` to 1 bone** (smooth weights distort cubes into lozenges).
  - *Animation:* Use Animation Editor **Constant** easing every `2–4` frames (`1–2` cell root bob, `10–15 deg` head tilt, `30–45 deg` limb swing, axis-aligned rest pose). Skip voxel rigs when Marketplace layered clothing cages are needed.
```lua
--!strict
-- Build exact Motor6D rig from world-space offsets relative to model:GetPivot() (at feet)
type Joint = { name: string, part0: string, part1: string, pivot: Vector3 }
local function buildJoints(model: Model, joints: { Joint })
	for _, j in joints do
		local p0 = model:FindFirstChild(j.part0) :: BasePart?
		local p1 = model:FindFirstChild(j.part1) :: BasePart?
		assert(p0 and p1, `missing part for {j.name}`)
		local old = p1:FindFirstChild(j.name); if old then old:Destroy() end
		local pw = model:GetPivot() * CFrame.new(j.pivot)
		local m = Instance.new("Motor6D")
		m.Name, m.Part0, m.Part1 = j.name, p0, p1
		m.C0, m.C1, m.Parent = p0.CFrame:ToObjectSpace(pw), p1.CFrame:ToObjectSpace(pw), p1
	end
end
-- Run anchored, then unanchor all except HumanoidRootPart. Example (5s @ 0.25s): Neck (0,3,0), Shoulders (+-1.5,2.5,0), Hips (+-0.5,1.5,0).
```

### Collectible Chibi Hero Roster and Six-Tier Rarity Ladder
- **Specs:** `5–7` studs tall, `0.1–0.15`-stud voxels, greedy flats + **`10–15%` outer bevel** (soft-toy highlight), `<= 3x3` footprint, `<= ~9k` tris/hero (8-hero lineup mobile-safe). Emissives as separate `Neon` MeshPart; grip `Attachment` for props; idle = 2-voxel bob + eye-swap blink every `3–5 s`.
- **Proportions & flush pixel face:** Head `40–45%` (wider than shoulders), Torso `25–30%` (belt at `40%`), Legs `20–25%` (`1`-voxel gap). Flush face plate `8–10` voxels (`75–80%` head width; never sunken in hair box); eyes `2x2` or `2x3` at `45–55%` plate height, `2–3` apart; **white highlight upper-outer corner** (top looks like raised brows), optional class iris lower-inner; mouth `1–2` dark voxels; helmets use `2` emissive slits on near-black visor.
- **Class grammar (`60%` primary / `25%` secondary / `10%` skin-darks / `5%` dotted 1-voxel gold/bronze trim):** Give each class a unique headgear silhouette hook and oversized side-held prop (`1.2–1.6x` height): Scout (orange/brown, hood, short blade), Frost Mage (ice blue, tall stepped hat, crystal staff), Ranger (yellow/teal, goggles, tall longbow), Guardian (royal blue/silver, horned helm, tower shield), Healer (pink/white, cap+halo, lantern staff), Reaper (violet/black, slit hood, overhead scythe), Sage (teal/bronze, wide brim, hourglass+ring), Celestial (white/gold, crown+wings, star spear).
- **6-tier rarity ladder (height grows `~+30%` while head stays constant; glow starts at Epic):** Common `5.0–5.2s` (plain, 1 prop) -> Uncommon `5.2–5.6s` (trim 1 garment) -> Rare `5.3–5.6s` (2 trims, 1–2 emissive px, goggles/horns) -> Epic `5.5–6.0s` (full trim, emissive eyes/gems, halo) -> Legendary `~6.0s` (layered robes, runes, orbiting charm) -> Mythic `6.5–7.0s`, `8–9k` tris (gold-dominant armour, wings/crown, soft gold glow).

## Modular Tiles Autotiling Props and World Budgets

### Tile Sizes, Edge Profile Contracts, and Four-Neighbour Autotiling
- **Standard sizes (`0.5`-stud env grain):** `4x4` studs (`8x8` cells—aligns with `4`-stud Terrain) for ground/paths/cliffs/fences; `8x8` studs (`16x16` cells) for building interiors/fills; `2x2` only for steps/edging; `1`-stud (`2`-cell) or `2`-stud height steps.
- **4 edge rules:** (1) Exact nominal footprint (overhanging grass/roots are separate props); (2) Even cell counts + bottom-centre pivot for rotating autotiles; (3) Shared height/colour edge profile contract + decoration kept `>= 1` cell inside edges; (4) **Self-occlusion AO only** (never bake neighbour contact AO into reusable tiles).
- **Autotiling:** 4-neighbour (`N=1 (-Z), E=2 (+X), S=4 (+Z), W=8 (-X)`, 16 masks) collapses by `90 deg` CW turns into **6 canonical pieces**: `Isolated=0`, `End=1`, `Corner=3`, `Straight=5`, `Tee=7`, `Fill=15`. 8-neighbour blob adds diagonal inner corners (`47` cases -> `~12` pieces)—start with 4-neighbour.
```lua
--!strict
-- 4-neighbour autotiler: places 6 canonical bottom-centre-pivoted tile Models on a TILE-stud grid
local TILE = 4
local CANONICAL: { [string]: number } = { Isolated = 0, End = 1, Corner = 3, Straight = 5, Tee = 7, Fill = 15 }
local function rotMask(m: number): number return bit32.band(bit32.bor(bit32.lshift(m, 1), bit32.rshift(m, 3)), 15) end
local LOOKUP: { [number]: { piece: string, turns: number } } = {}
for piece, mask in CANONICAL do
	local m = mask
	for t = 0, 3 do if not LOOKUP[m] then LOOKUP[m] = { piece = piece, turns = t } end; m = rotMask(m) end
end
local function key(x: number, z: number): string return `{x},{z}` end
local function placeTiles(filled: { [string]: boolean }, cells: { Vector2 }, pieces: Folder, origin: CFrame, parent: Instance)
	for _, c in cells do
		local x, z, mask = c.X, c.Y, 0
		if filled[key(x, z - 1)] then mask += 1 end
		if filled[key(x + 1, z)] then mask += 2 end
		if filled[key(x, z + 1)] then mask += 4 end
		if filled[key(x - 1, z)] then mask += 8 end
		local p = LOOKUP[mask]
		local tmpl = pieces:FindFirstChild(p.piece) :: Model?
		assert(tmpl, `missing tile {p.piece}`)
		local tile = tmpl:Clone()
		tile:PivotTo(origin * CFrame.new(x * TILE, 0, z * TILE) * CFrame.Angles(0, -p.turns * math.pi / 2, 0))
		tile.Parent = parent
	end
end
```

### Variation, Prop Budgets, and Large-World Instance Math
- **Breaking grid repetition:** Rotate symmetric `Fill` tiles randomly (`0/90/180/270`), ship `2–4` Fill variants (`3` variants x `4` turns = `12` looks) selected via deterministic hash `bit32.bxor(x * 73856093, z * 19349663) % variantCount` (for `x, z >= 0`), nudge patch tints 1 ramp step via `math.noise(x * 0.15, z * 0.15)`, add `1`-stud terrace steps, and scatter off-grid freely rotated props.
- **Greedy-meshed prop budgets:** Crate/barrel/sign `50–300` tris (`0.25–0.5s`); 4-stud fence `100–300`; lamp post `300–600`; small tree `300–900`; landmark tree `1,000–3,000`; house `1,500–4,000`. Use box colliders on trunks/bases, none on foliage.
- **Tiled world cost trap:** A `256x256`-stud area of `4`-stud tiles = `4,096` tiles x `3` per-colour meshes = **`> 12,000` instances** (heavy on phones). Mitigate by using **`8`-stud or `16`-stud interior Fill tiles** (`4–16x` fewer interior instances), baking `32x32` chunks in Blender only after layout freezes, or using `4`-stud Roblox `Terrain` for bulk + voxel meshes for edges/paths. Group tiles into chunk `Model`s with appropriate `ModelStreamingMode` so ground streams cleanly as solid chunks.
