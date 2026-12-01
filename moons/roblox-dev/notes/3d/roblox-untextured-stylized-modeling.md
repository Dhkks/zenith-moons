---
title: Roblox Untextured Stylized Modeling reference
---

<!-- tldr:start -->
End-to-end untextured stylized and faceted low-poly craft for Roblox: shape grammar, segment counts, `720p` facet pixel sizing (`~12 px`, `5–12` facets), Blender 4.1+ `Bevel + Harden Normals` / `Weighted Normal` / `Data Transfer` foliage normals + `Normals Only` FBX export, Flat Colour vs Gradient Atlas vs Vertex Colour tradeoffs, mip-safe `>= 8–16 px` vertical gradient strips with Blender UV mappers, `60/30/10` value scripts, Roblox `Lighting` (`1.5–2.5x` sun/ambient, `LookDev` strip), and Luau library consistency/palette-snapping scripts.
<!-- tldr:end -->

## Stylized Shapes Faceted Low-Poly and Asset Budgets

### Faceted Low-Poly vs Smooth Stylized and Shape Language
- **Two distinct lanes:** **Faceted low-poly** uses flat normals + per-face/gradient colour (`100–2k` tris, **`3 * T`** GPU verts—6x smooth's `~T / 2`). **Smooth stylized** uses smooth shading + bevels + weighted normals (`500–8k` tris, shared verts). Mix by role only (faceted = rocks, cliffs, crystals, canopies, ice; smooth = characters, pets, NPCs, water, pickups, cloth)—never put a faceted rock beside a smooth rock of equal size.
- **Shape language:** Circles = friendly (pets/shops/healers); Squares = sturdy (forges/tanks); Triangles = fast/dangerous (enemies/crystals). Pick 1 dominant shape, exaggerate scale contrast (lantern `2x`), thicken rims for phones, taper/bulge parallel lines, add `2–6 deg` stack rotations / `<= 3–4 deg` post/tree lean, and keep 1 focal feature per prop. Validate with black silhouette, squint (`2–3` value bands), and `128 px` thumbnail tests.
- **Segment counts (cylinder/sphere sides):** Tiny bolt/rivet `4–6`; held grip/neck `6–8`; barrel/post `8–12`; tower/wheel `12–24`; hero dome/halo `24–48`. *Octagon trick:* `8`-sided + `1`-seg bevel reads round at distance and catches 16 highlights.

### Facet Pixel Sizing, Recipes, and Budgets
- **Camera pixel math (`70 deg` FOV -> `H / (1.4 * d)` px/stud):** `10s`: `77` (`1080p`) / `51` (`720p`); `25s`: `31/21`; `50s`: `15/10`; `100s`: `8/5`; `200s`: `4/3`.
- **Facet rules (`20,000`-tri Roblox cap):** Target **`>= ~12 px`** per facet on `720p` and **`5–12` facets** across the longest silhouette (constant in pixels: `4`-stud rock @ `25s` -> `~0.6s`/facet; `40`-stud cliff @ `100s` -> `2.5–4s`/facet). Keep slivers **`<= 8:1`**, flatten planar quads before export, run `Decimate Collapse` -> `Decimate Planar (5–10 deg)` -> `Triangulate`. Never facet skinned deforming meshes (facets flicker—use segmented rigid MeshParts or smooth), `< 30 px` props, or huge distant top-down islands.
- **Asset recipes:**
  - *Faceted rock (`~100` tris / `~300` GPU verts):* Ico Sphere Subdiv 2 (`80` faces) -> squash wider (`4x4x2.6`) -> hand-pull `3–4` verts for flat top + heavy side -> Displace Voronoi `10–15%` -> Collapse `60–120` tris -> Planar `5–10 deg` -> flatten base (`Z=0`) & sink `0.2s` -> Shade Flat + Triangulate + gradient strip with `0.02–0.05` per-face V jitter -> `4–6` distinct plane variants.
  - *Trees (`200–1,500` tris):* `5–8`-sided tapered trunk + root flare + `1–2` branches + `3–5` overlapping displaced icosphere blobs (`2–3` greens, darker underside).
  - *Buildings & greyboxing:* Greybox in Studio Parts (`Blockout_<Name>` carrying pivot/footprint), ship 1:1 Blender meshes (Parts/Unions bloat instances). Doors `8–10` tall x `6` wide (`12–14` for `9`-stud avatar), walls `1–2` thick, roof overhang/sag, chunky frames.
- **Triangle budgets:** Small prop `100–800`; Medium `1k–4k`; Hero landmark `5k–10k` w/ LOD; Tree `200–1.5k`; Modular wall `500–4k`; Enemy `3k–6k`; Boss `10k–15k`.

## Clean Stylized Shading Weighted and Custom Normals

### Five Blender 4.1+ Normal Techniques (Auto Smooth Checkbox Removed)
1. **Split sharp edges:** `Shade Auto Smooth` (`Smooth by Angle` modifier) at **`30–40 deg`** (`< 30` facets gentle curves; `> 45` smears corners). For mixed smooth+faceted (smooth stem + faceted cap): `Shade Smooth` + `Mark Sharp` or `5–15 deg` on cap only.
2. **Bevel + Harden Normals (fixes "inflated cube"):** Amount **`2–5%`** of smallest major dimension sized to **`2–3 px`** on `720p` (`0.05s` @ `10` studs; `0.1–0.15s` @ `25` studs; skip bevels @ `100` studs), Segments `1` (small/far) or `2` (heroes), Limit `Angle ~30 deg`, Shape `0.5`, `Clamp Overlap = On`, **`Harden Normals = On`**.
3. **Weighted Normal modifier (works on booleans/hand-chamfers):** Place **last** in stack; Mode `Face Area`, Weight **`50–70`** (push toward `100` if flats still show gradients), Threshold `0.01`, **`Keep Sharp = On`**. Use `Set Face Strength` (`Strong/Medium/Weak`) + `Face Influence` when small key flats (logo plates) lose to huge curved faces.
4. **Data Transfer normals for soft volumes (foliage/clouds/cartoon hair):** Join `3–8` overlapping displaced icospheres; enclose in an unexported smooth UV-sphere/shrinkwrapped **proxy**; add `Data Transfer` (Face Corner Data -> **Custom Normals**, source = proxy, `Nearest Face Interpolated`); restrict with Vertex Groups on character heads. Keep blobs overlapping (hollow interiors look oddly lit) and map gradient UVs to height/proxy normal so colour and shading agree.
5. **Hand-edited normals (heroes only):** `Mesh > Normals > Point to Target / Set from Faces / Copy-Paste Vectors` (e.g., aiming face normals forward so side sun never darkens faces).

### Clean Export and Studio Verification
- **Export checklist:** Clean geometry first, edit normals last (**never** run `Merge by Distance` afterward). Triangulate before export so quad splits match computed normals, **Apply all modifiers**, and export **FBX** with Geometry -> Smoothing = **`Normals Only`** (`Face`/`Edge` smoothing groups destroy custom normals!) or **GLB** with `Normals` enabled.
- **Worked `3`-stud crate (`~250–350` tris):** `3x3x3` cube -> inset 4 sides `0.3s`, extrude in `0.1s` -> Bevel `0.08s` (`1 seg`, `30 deg`, `Clamp Overlap`, `Harden Normals`) -> `Shade Smooth` -> `Weighted Normal` last (`Face Area`, weight `50–70`, `0.01`, `Keep Sharp`) -> `Triangulate` -> Apply + FBX `Normals Only`.
- **Studio stress test & LOD:** Inspect on `SmoothPlastic` with `EnvironmentSpecularScale ≈ 1` and low sun (`ClockTime 7/17`) next to a white `SmoothPlastic` cube + sphere. `RenderFidelity = Automatic` can shift custom normals on hero props at distance—test `Precise` on affected heroes only. Skip custom normals on faceted/voxel styles, `< 30 px` props, or hand-painted textures.

## Colouring Methods and Gradient Palette Workflow

### Flat Colour vs Gradient Atlas vs Vertex Colour
- **Multiply rule:** Every Roblox colour path multiplies (only darkens).
- **Flat Colour (`MeshPart.Color`, no texture):** `1` colour/MeshPart (`400` 3-colour props = `1,200` instances vs `400`; dressed zone budget `3k–10k`), instant runtime recolour, `0` texture RAM. Use for `> 50`-stud architecture, `<= 3`-colour sparse props, or `Neon` glows. Built-in patterned `Material` smears on collapsed UVs—use `SmoothPlastic`.
- **Gradient/Palette Atlas (`TextureID` or `SurfaceAppearance.ColorMap`):** Unlimited swatches, `1` instance/mesh, `64x64 ≈ 16 KB`, `256x256 ≈ 256 KB` uncompressed (safe upload cap `1024x1024`). `SurfaceAppearance` `AlphaMode = Overlay` reveals `MeshPart.Color` on transparent texels; `TintMask` applies `SurfaceAppearance.Color` on opaque texels (multiplies `ColorMap`, zero perf hit). **Gotcha:** `SurfaceAppearance.ColorMap` is NOT scriptable at runtime—swap `MeshPart.TextureID` or pre-built `SurfaceAppearance` clones for zone/season recolours.
- **Vertex Colour (`Color Attributes`):** `0` texture RAM, `1` instance, works with built-in materials, adds `+5–20%` tris for hard colour edges, destroyed by decimation (decimate first!), **forbidden on Marketplace UGC** (`(1,1,1)` required).
  - *Traps:* New MeshParts default to Medium Stone Grey `(163, 162, 165)` -> **`~36%` darker** unless set to `Color3.fromRGB(255, 255, 255)`; Blender glTF drops unused colour attributes unless set to active (`export_vertex_color='ACTIVE'`); OBJ strips vertex colours; tick **`Ignore Vertex Colors`** in Importer on noisy AI meshes; only combine vertex colour + atlas for **grey-only vertex AO**.

### Mip-Safe Vertical Gradient Strips and UV Mapping Scripts
- **Sizing table:** `64x64` (`8` strips x `8 px`, prototype); `128x128` (`16 x 8 px`, `<= 40` studs); **`256x256` (`16 x 16 px`, game base/distant safe)**; **`512x256` (`32 x 16 px`, large palette phone-safe)**. Always use `>= 8 px` (`>= 16 px` for distant cliffs/low-RAM phones that halve texture mips), extend edge pixels `1–2 px`, keep UVs `>= 2 px` inside borders, group similar hues adjacent, export **8-bit PNG** (never JPG), and version layouts as immutable APIs (`forest_L1_summer.png` / `forest_L1_autumn.png`, reserve `1–2` blank strips).
- **Strip anatomy (dark bottom -> light top):** Bottom **`15%`** contact shadow (`~25%` darker, shifted `10–15 deg` toward shadow hue), Middle **`70%`** body ramp (`~3` smooth steps), Top **`15%`** highlight (`~10%` lighter, shifted warm/cool), total HSV value spread **`<= 40`**. Add solid accents + a neutral grey ramp for `TintMask`. Verify with a 16-cube test chart at close range and `100` studs.
- **Blender workflow:** Assign material slots as colour IDs while modeling, run mapper script, then collapse to **1 shared palette material** before export.
```python
# Blender: map faces to vertical gradient strips by material slot (V = world Z height)
# For flat swatches instead, set loop[uv].uv = ((face.material_index % STRIPS + 0.5) / STRIPS, 0.5)
import bpy, bmesh
from mathutils import Vector

STRIPS, V_MIN, V_MAX = 16, 0.12, 0.95
SLOT_TO_STRIP = {0: 3, 1: 5, 2: 9}
obj = bpy.context.active_object
mw = obj.matrix_world
zs = [(mw @ Vector(c)).z for c in obj.bound_box]
zmin, h = min(zs), max(max(zs) - min(zs), 1e-6)
bpy.ops.object.mode_set(mode='EDIT')
bm = bmesh.from_edit_mesh(obj.data); uv = bm.loops.layers.uv.verify()
for f in bm.faces:
    u = (SLOT_TO_STRIP.get(f.material_index, 0) + 0.5) / STRIPS
    for lp in f.loops:
        t = ((mw @ lp.vert.co).z - zmin) / h
        lp[uv].uv = (u, V_MIN + t * (V_MAX - V_MIN))
bmesh.update_edit_mesh(obj.data); bpy.ops.object.mode_set(mode='OBJECT')
# Variants: add +-0.02..0.05 per-face V jitter for faceted rocks; map normal.z for canopies.
```
```lua
--!strict
-- Studio audit: classify MeshPart colouring methods & flag Medium Stone Grey vertex-colour trap
local root = workspace:FindFirstChild("ForestKit") or workspace
local counts: { [string]: number } = {}
for _, d in root:GetDescendants() do
	if d:IsA("MeshPart") then
		local sa = d:FindFirstChildWhichIsA("SurfaceAppearance")
		local m = if sa then "SurfaceAppearance/" .. sa.AlphaMode.Name
			elseif d.TextureID ~= "" then "TextureID"
			elseif math.abs(d.Color.R - 163/255) < 0.01 and math.abs(d.Color.G - 162/255) < 0.01 then "flat/vertex (DEFAULT GREY)"
			else "flat/vertex"
		counts[m] = (counts[m] or 0) + 1
	end
end
for m, n in counts do print(string.format("%-32s %d", m, n)) end
```

## Colour Scripts Value Structure and Studio Lighting

### 60/30/10 Value Structure, Colour Scripts, and Rec. 601 Audit
- **Value hierarchy (`3–5` bands, `60%` dominant / `30%` supporting / `10%` focal):** Judge HSV Value **on screen under game light**: ground `35–60` (low–med sat so both black and white player avatars read), walls `1` band away, interactables lightest band/sat spike (combine shape + `Neon`/`Highlight`/motion so they beat bright avatars), characters/enemies `>= 1` band off ground. Never put pure black/white in environment (reserves for UI/eyes/VFX).
- **Hue shifting & palette caps:** Shift `10–25 deg` shadow->light (peak sat in midtones). Caps: Shared base `12–20`, Zone `8–16`, Prop **`2–4`**, Whole game `60–120`. Paint `200x120 px` zone thumbnails in play order and enforce: **neighbouring zones differ in `>= 2` of (dominant hue, value key, saturation)**; hub distinct from all zones.
```lua
--!strict
-- Edit-time Rec. 601 value audit (healthy: ~60% in 1 bucket, 5-10% in lightest bucket)
local root = workspace:FindFirstChild("SwampZone"); assert(root, "zone not found")
local B, counts, area, outliers = 5, table.create(5, 0), table.create(5, 0), {} :: { BasePart }
for _, d in root:GetDescendants() do
	if d:IsA("BasePart") and d.Transparency < 1 then
		local v = 0.299 * d.Color.R + 0.587 * d.Color.G + 0.114 * d.Color.B
		local b = math.clamp(math.floor(v * B) + 1, 1, B)
		counts[b] += 1
		local s = d.Size; local f = { s.X * s.Y, s.Y * s.Z, s.X * s.Z }; table.sort(f)
		area[b] += f[2] + f[3]
		if v > 0.85 and not d:IsA("MeshPart") then table.insert(outliers, d) end
	end
end
local tot = 0; for _, a in area do tot += a end
for b = 1, B do print(string.format("%.1f-%.1f: %4d parts, %5.1f%%", (b-1)/B, b/B, counts[b], tot > 0 and 100*area[b]/tot or 0)) end
print("Very light Parts to review:", #outliers)
```

### Calibrating Roblox Lighting and Building a Look-Dev Room
- **Key ratios:** Sun-lit faces should read **`1.5–2.5x`** brighter than shadow faces on a white/mid-grey `SmoothPlastic` cube. Use warm `ColorShift_Top` + cool `Ambient`/`OutdoorAmbient` + ground-tinted `ColorShift_Bottom` for free global hue shift.
- **Scales & sun angle:** `EnvironmentDiffuseScale = 0.2–0.5` (**lower `Ambient`/`OutdoorAmbient`** to avoid washout); `EnvironmentSpecularScale = 0–0.2` (near `1` magnifies normal flaws). Keep sun **`30–50 deg`** above horizon at a quarter angle to camera (avoid noon `ClockTime ≈ 12` and harsh low `7`/`17`).
- **Shadows & materials:** `LightingStyle = Soft` (flat cartoon/sim) vs `Realistic` (crisp shadows, `ShadowSoftness` active, exposes bad normals); `GlobalShadows = true` outdoors (splits indoor `Ambient` from `OutdoorAmbient`); set `CastShadow = false` on small scatter props; **bake contact shadows** (gradient bottom `15%` or dark blob) because low graphics drops shadows. Default to `SmoothPlastic` (never mix `Plastic` Parts with `SmoothPlastic` MeshParts); budget `Neon` tightly with Bloom threshold `> 1`; keep `Glass` small on phones; light night zones with deep-blue ambient + local `PointLight` pools (local shadows OFF except heroes).
```lua
--!strict
-- Command Bar: build an off-map LookDev strip (move to ServerStorage or delete before publish)
local folder = Instance.new("Folder"); folder.Name = "LookDev"; folder.Parent = workspace
local ORIGIN, SP = Vector3.new(0, 3, -200), 6
local function mk(sh, col, x, z, nm)
	local p = Instance.new("Part"); p.Name, p.Shape, p.Size, p.Color = nm, sh, Vector3.new(4,4,4), col
	p.Material, p.Anchored, p.CanCollide, p.Position, p.Parent = Enum.Material.SmoothPlastic, true, false, ORIGIN + Vector3.new(x*SP, 0, z*SP), folder
end
for i, g in { { "White", Color3.new(1,1,1) }, { "MidGrey", Color3.fromRGB(128,128,128) }, { "Black", Color3.fromRGB(20,20,20) } } do
	mk(Enum.PartType.Block, g[2], i-1, 0, g[1].."Cube"); mk(Enum.PartType.Ball, g[2], i-1, 1, g[1].."Sphere")
end
for i, c in { Color3.fromRGB(122,164,74), Color3.fromRGB(86,120,60), Color3.fromRGB(140,102,70), Color3.fromRGB(176,170,160), Color3.fromRGB(230,200,90), Color3.fromRGB(90,140,200) } do
	mk(Enum.PartType.Block, c, i-1, 2, "Chip"..i)
end
local gr = Instance.new("Part"); gr.Name, gr.Size, gr.Color = "Ground", Vector3.new(60,1,30), Color3.fromRGB(110,140,80)
gr.Material, gr.Anchored, gr.Position, gr.Parent = Enum.Material.SmoothPlastic, true, ORIGIN + Vector3.new(12, -2.5, 6), folder
```

## Mixed Asset Library Consistency Audits and Checks

### Seven-Step Normalization Order and Per-Source Fixes
- **Mismatch priority (fix top-down):** (1) Scale & proportion -> (2) Shading mode (faceted vs smooth) -> (3) Edge bevels -> (4) Palette & value -> (5) Material (`SmoothPlastic` vs `Plastic`) -> (6) Detail density (`>= 0.4` studs detail floor, `>= 0.2` min thickness) -> (7) Silhouette language.
- **Per-source fixes:**
  - *Studio Parts:* Unify `Plastic` -> `SmoothPlastic`, replace key visible sharp Parts with a tiny kit of bevelled mesh primitives, run palette snapper.
  - *Multi-artist Blender:* Share 1 `.blend` template with stud units, player proxy, palette PNG, saved Bevel/Weighted Normal presets, and a measuring bevel cube.
  - *CC0 packs (Kenney/Quaternius):* Lock 1 scale factor/pack, remap UVs to house atlas and apply house shading in Blender before import, log attribution.
  - *Creator Store:* Strip/audit scripts first, remove baked-light textures, check hidden vertex colours.
  - *Voxel & AI meshes:* Lock uniform stud voxel size across library; retopo/decimate AI meshes, strip noisy vertex colours (`Ignore Vertex Colors`), and prune below detail floor.
- **Neighbour test & governance:** Place every candidate between 2 of `10–20` approved golden assets in `LookDev` (colour + greyscale, close + gameplay distance). Distribute via Packages, tag approved exceptions with `StyleException = true`, and re-run audits before every update.

### Redmean Library Audit, Reversible Palette Snapper, and Studio Checks
```lua
--!strict
-- Edit-time library audit + reversible palette snapper (wrap snapper in ChangeHistoryService; add WedgePart/CornerWedgePart if used)
local ROOT = workspace:FindFirstChild("Zones") or workspace
local PALETTE = {
	Color3.fromRGB(122,164,74), Color3.fromRGB(86,120,60), Color3.fromRGB(140,102,70), Color3.fromRGB(176,170,160),
	Color3.fromRGB(230,200,90), Color3.fromRGB(90,140,200), Color3.fromRGB(240,236,228), Color3.fromRGB(52,48,60),
}
local ALLOWED = { [Enum.Material.SmoothPlastic] = true, [Enum.Material.Neon] = true, [Enum.Material.Glass] = true }
local MAX_DIST, SNAP_ABOVE, MIN_THICK = 30, 12, 0.2 -- redmean 0..765 (~30 visibly different)

local function distRM(a: Color3, b: Color3): number
	local r1, g1, b1, r2, g2, b2 = a.R*255, a.G*255, a.B*255, b.R*255, b.G*255, b.B*255
	local rm, dr, dg, db = (r1+r2)/2, r1-r2, g1-g2, b1-b2
	return math.sqrt((2 + rm/256)*dr*dr + 4*dg*dg + (2 + (255-rm)/256)*db*db)
end
local function nearest(c: Color3): (Color3, number)
	local best, bd = PALETTE[1], math.huge
	for _, p in PALETTE do local d = distRM(c, p); if d < bd then best, bd = p, d end end
	return best, bd
end

local off, badMat, tex, thin, snapped = 0, 0, 0, 0, 0
local DO_SNAP = false -- set true to snap plain Parts/untextured MeshParts (records OriginalColor)
for _, d in ROOT:GetDescendants() do
	if d:IsA("BasePart") and d.Transparency < 1 then
		local target, dist = nearest(d.Color)
		if dist > MAX_DIST then off += 1 end
		if not ALLOWED[d.Material] then badMat += 1 end
		local hasTex = d:IsA("MeshPart") and (d.TextureID ~= "" or d:FindFirstChildWhichIsA("SurfaceAppearance") ~= nil)
		if hasTex then tex += 1 end
		if math.min(d.Size.X, d.Size.Y, d.Size.Z) < MIN_THICK then thin += 1 end
		if DO_SNAP and not d:GetAttribute("StyleException") and (d:IsA("Part") or (d:IsA("MeshPart") and not hasTex)) and dist > SNAP_ABOVE then
			if d:GetAttribute("OriginalColor") == nil then d:SetAttribute("OriginalColor", d.Color) end
			d.Color = target; snapped += 1
		end
	end
end
print(string.format("Audit: off=%d badMat=%d textured=%d thin=%d snapped=%d", off, badMat, tex, thin, snapped))
```
- **Re-verify per Studio version:** (1) `MeshPart.Color` tinting on opaque `TextureID`; (2) `SurfaceAppearance.ResampleMode = Pixelated` mip selection at distance; (3) `RenderFidelity = Automatic` custom-normal preservation; (4) exact shadow/bloom/mip drops per graphics quality level; (5) uploaded texture size cap (`1024` safe ceiling vs `4096`).
