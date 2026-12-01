---
title: Roblox Texturing and PBR reference
---

<!-- tldr:start -->
Roblox texturing and PBR reference covering 1-UV [0,1] unwrapping, texel density and mip-safe packing margins, SurfaceAppearance maps/AlphaModes/runtime security, Blender Cycles and Substance Painter OpenGL PBR baking, normal-map diagnostics and orbiting-light checks, hand-painted lighting workarounds, TintMask trim sheets, palette/gradient atlases, and vertex color rules.
<!-- tldr:end -->

## UV Unwrapping Texel Density and Packing

### Roblox UV Rules and Unwrapping Tools
- **Hard rules:** Exactly **1 UV set** per mesh (delete extra UV2/lightmap maps; keep `UVMap`), coordinates inside **`[0, 1]`** (no UDIMs; use `MaterialVariant`/`StudsPerTile` or `Texture` instances for tiling), **1 material per mesh** (multi-material meshes split on import). Overlapping UVs are allowed—offset duplicates by `+1` during baking and move back inside `[0, 1]` before export. **Never** unwrap, pack, or alter layered-clothing `_InnerCage`/`_OuterCage` UVs.
- **Seams:** Hide seams on hard edges (`> ~60 deg`), undersides, inner limbs, and material splits. **Mandatory normal-bake rule:** every hard edge must be a UV seam (`Select Sharp Edges` -> `Mark Seam`).
- **Blender tools:** `Unwrap` (`Angle Based`/`Conformal`/`Minimum Stretch`) for characters/heroes; `Smart UV Project` for flat hard-surface/VFX/bakes (avoid on characters/hand-painted); `Cube Projection` for blocky/voxel; `Follow Active Quads` (`Length Average`) for straight trim/VFX strips (`U` along arc, `V` across width). Run `Average Islands Scale` before packing and inspect `Display Stretch`.

### Texel Density, Margins, and Measurement
- **Engine baselines:** Default Part materials = **`128 px/stud`** (`1024 / 8`); Terrain = **`64 px/stud`** (`512 / 8`); Roblox asset sizing guide (`256` for `5x5`, `512` for `10x10`, `1024` for `20x20`) = **`51.2 px/stud`**. Practical targets: large env `16–32 px/stud`, mid props `32–64 px/stud`, hero props/weapons/characters/UGC `64–128 px/stud`; UV coverage `>= 60%` on unique textures. Texture ceiling: docs state `4096` max (with `1024` UV spec note; Marketplace cap `2048`; treat `1024` as practical default).
- **Mip-safe island margin vs bake padding:**
  - `512 px`: min island margin **`4 px`**, bake padding **`8 px`**
  - `1024 px`: min margin **`8 px`** (`0.0078` fraction), bake padding **`16 px`**
  - `2048 px`: min margin **`16 px`**, bake padding **`32 px`**
- **World-space texel density & coverage check (Blender Python):**
```python
import bpy, bmesh, math
TEX = 1024
obj = bpy.context.active_object
bm = bmesh.new(); bm.from_object(obj, bpy.context.evaluated_depsgraph_get()); bm.transform(obj.matrix_world)
uv = bm.loops.layers.uv.active
a3, a2 = 0.0, 0.0
for f in bm.faces:
    a3 += f.calc_area(); pts = [l[uv].uv for l in f.loops]
    a2 += abs(sum(pts[i][0]*pts[(i+1)%len(pts)][1] - pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts)))) * 0.5
bm.free()
print(f"{obj.name}: {(math.sqrt(a2/a3)*TEX if a3>0 else 0):.1f} px/stud, UV coverage {a2*100:.1f}%")
```

## SurfaceAppearance PBR Cycles and Substance Painter

### `SurfaceAppearance` Channels, `AlphaMode`, and Memory
- **Separate channels only (no packed ORM/ARM):**
  - `ColorMap` (`ColorMapContent`): 8-bit RGB(+A), **sRGB**. Dielectric albedo `RGB 30–240`; metal refs: gold `(255,195,85)`, steel `(190,190,195)`, copper `(240,160,125)`.
  - `NormalMap` (`NormalMapContent`): 8-bit RGB, **Linear**, **OpenGL** tangent-space (`+X +Y +Z`).
  - `RoughnessMap` (`RoughnessMapContent`): 8-bit grayscale, **Linear** (`0` glossy, `1` matte; most surfaces `0.4–0.9`; spec/gloss conversion `roughness = 1 - glossiness`).
  - `MetalnessMap` (`MetalnessMapContent`): 8-bit grayscale, **Linear** (strictly `0` or `1`; avoid `~0.5` muddy plastic).
  - `EmissiveMaskContent`: 8-bit grayscale, **Linear**; tinted by `EmissiveTint`, scaled by `EmissiveStrength` (Marketplace `0–40`, higher upload fee).
- **Color-space trap:** Exporting Roughness as sRGB shifts `0.5` down to `~0.21` linear (wet plastic). Check PNG mid-grey = RGB `128`. Use `Standard` View Transform while authoring.
- **`AlphaMode` rules:** `Overlay` (default: alpha `0` shows `MeshPart.Color`); `Transparency` (**critical:** `MeshPart.Transparency == 0` forces hard alpha cutout -> set `MeshPart.Transparency >= 0.02` for soft fades); `TintMask` (alpha masks `SurfaceAppearance.Color` tint -> **keep unpremultiplied RGB under `alpha = 0`** or untinted trim turns black; author tinted areas near-white); `Opaque` (ignores alpha).
- **Security split:** Texture map properties are Plugin/edit-time only (swap pre-built `SurfaceAppearance`/`MeshPart` clones at runtime); `SurfaceAppearance.Color`, `EmissiveTint`, and `EmissiveStrength` are runtime-writable (note `SurfaceAppearance` overrides `MeshPart.TextureContent`/`TextureID`):
```lua
--!strict
local function bindTint(part: MeshPart)
	local sa = part:FindFirstChildOfClass("SurfaceAppearance")
	if not sa then return end
	local function apply() sa.Color = part.Color; sa.EmissiveTint = part.Color end
	apply(); part:GetPropertyChangedSignal("Color"):Connect(apply)
end
```
- **Texture memory (raw / +33% mips / ~4:1 block-compressed):** `512`: `1 / 1.3 / 0.35 MB`; `1024`: `4 / 5.3 / 1.3 MB`; `2048`: `16 / 21 / 5.3 MB`. Skip unused maps and drop roughness/metalness to half color res where viable.

### Blender Cycles Baking and Substance Painter Presets
- **Cycles baking (Blender 4.x/5.x):** Samples `16–64` (color/normal/roughness), `128+` (AO). Add an unconnected `Image Texture` node per material slot, set `Non-Color` or `sRGB`, **select and make active** (else empty bake), hide other objects (`hide_render = True`) so AO does not bake black, `margin = 16`, `margin_type = 'EXTEND'`, and save the PNG explicitly.
  - Bake types: Color = `Diffuse` (**Color pass only**, untick Direct/Indirect); Roughness = `Roughness`; Metalness = route metallic to `Emission` (`Strength = 1`) -> bake `Emit`; Emissive = `Emit`; AO = `Ambient Occlusion` (multiply subtly into albedo—Roblox has no AO map slot).
  - Selected-to-active extrusion: `0.02–0.05` studs (weapons/props), `0.05–0.1` studs (characters), `max_ray_distance = extrusion * 2.0`; cage = low-poly duplicated & inflated (`Alt+S`) with identical vertex order.
- **Substance Painter setup:** PBR metallic-roughness template, **Normal map format = OpenGL** (Painter often defaults to DirectX!), Compute tangent space per fragment ON, UV tiles/UDIM OFF, auto-unwrap OFF. Use `"Roblox (SurfaceAppearance)"` / `"Roblox (MaterialVariant)"` or custom 8-bit PNG preset with **Dilation infinite** (`Color` sRGB + alpha per `AlphaMode`, `Normal` OpenGL, `Roughness` Gray, `Metalness` Gray, `Emissive` Gray). Calibrate under neutral HDRI + Studio grey/chrome spheres; raise roughness `~0.1` if Studio Fresnel rims over-shine.

## Normal Maps OpenGL Baking and Diagnostics

### OpenGL Convention, Tangent Basis, and Baking Script
- Roblox supports **tangent-space OpenGL (`+X +Y +Z`, `Y+`) only**. Flat normal `(0, 0, 1)` = RGB `(127/128, 127/128, 255)`. Visual check: a raised rivet shows lighter green on its **top** half in OpenGL. Converting from DirectX (`Y-`): **invert the Green channel only**.
- **Tangent-basis protection:** Blender bakes in MikkTSpace while Roblox's exact reconstruction is undocumented. Prevent diagonal shading creases by: (1) **triangulating before baking and exporting identical triangulation**, (2) applying/locking final smoothing normals (`Smooth by Angle`), (3) marking **every hard edge (`> ~60 deg`) as a UV seam** with `16 px` padding at `1024`, and (4) **avoiding mirrored UVs** on normal-mapped hero meshes (bitangent handling is undocumented and `+1` UV offset violates `[0, 1]`).
- **Blender Cycles selected-to-active OpenGL normal bake:**
```python
import bpy
def bake_normal(high, low, size=1024, extrusion=0.03, cage=None, path="//N.png"):
    scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.samples = 16
    img = bpy.data.images.new(f"{low.name}_Normal", size, size, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    for slot in low.material_slots:
        nt = slot.material.node_tree; node = nt.nodes.new('ShaderNodeTexImage'); node.image = img
        for n in nt.nodes: n.select = False
        node.select = True; nt.nodes.active = node
    bpy.ops.object.select_all(action='DESELECT')
    high.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
    args = dict(type='NORMAL', normal_space='TANGENT', normal_r='POS_X', normal_g='POS_Y', normal_b='POS_Z',
                use_selected_to_active=True, margin=16, margin_type='EXTEND',
                max_ray_distance=extrusion*2.0, use_clear=True)
    if cage is not None: args.update(use_cage=True, cage_object=cage.name)
    else: args.update(cage_extrusion=extrusion)
    bpy.ops.object.bake(**args)
    img.filepath_raw = bpy.path.abspath(path); img.file_format = 'PNG'; img.save()
```
- **Other helper bakes (mask inputs only):** AO (`AO`), Curvature (Cycles Pointiness / Geo Nodes edge angle -> `Emit`), Position (`Position` -> `Emit`), ID mask (`Diffuse Color`), Height (`Emit`). Explode close high/low pairs (e.g. fingers) to prevent cross-bleed.

### Artefact Diagnostic Table and Studio Light Test
- **Dents instead of bumps:** DirectX map -> invert Green channel.
- **Faint diagonal X creases:** Baked on quads, re-triangulated differently on export -> triangulate before bake.
- **Dark/bright lines along UV borders:** Hard edge missing UV seam, or padding `< 8–16 px`.
- **Flat-face banding gradients:** All-smooth shading compressed into 8-bit -> split hard edges or add bevel + weighted normals.
- **Black patches / cross-bleed / wavy projections:** Ray started inside high-poly (increase extrusion or use cage), neighboring parts bled (explode / tighten `max_ray_distance`), or skewed rays (use cage or more low-poly loops).
- **All lavender `(128,128,255)` or weak/washed:** Missed selection order (`high` selected, `low` active) or saved as sRGB instead of `Non-Color`.
- **Studio test:** Orbit an anchored non-colliding `PointLight` (`Range = 12`, `Brightness = 3`, radius `4` studs, `Y = 2`) around `NormalTest` via `RunService.Heartbeat` in Run mode to confirm highlights track the light across every seam and bevel.

## Hand-Painted Stylized Trim Sheets Atlases and Vertex Colors

### Hand-Painted and Toon Workarounds Under Roblox Lighting
- Roblox lights every opaque surface—**painted AO is safe, painted directional highlights invert when rotated**. Workarounds: compress painted value range, set high roughness (`~1.0`) + `Metalness = 0` to suppress sky specular, add subtle uniform `EmissiveMaskContent` (note Marketplace `0–40` cap & night glow), or isolate tiny accents on separate `Neon` parts (Bloom threshold `~1.2–1.5`).
- Paint rules: hue-shift shadows cooler/more saturated and lights warmer/less saturated; verify in greyscale; `32–64 px/stud` density; bold strokes (`2 px` cracks vanish on phones); ground-darken bottom `10–20%` of tall props; save Blender texture images manually (`Image > Save`).
- **Toon/cel & VFX erosion:** Smooth UV gradient/AO + noise -> **Constant** Color Ramp (`3–4` bands) -> bake. VFX erosion: UV gradient * noise -> alpha threshold (`AlphaMode.Transparency`, `EmissiveMaskContent` = same mask, `EmissiveStrength = 4`, fade via `Part.Transparency`), or pack 4 stepped frames into `4x4` flipbooks.
- **Procedural numpy trim row (linear 0..1 -> Blender `img.pixels.foreach_set(arr[::-1].ravel())`):**
```python
import numpy as np
def painted_row(w=1024, h=128, base=(0.82, 0.82, 0.86), edge=0.12):
    y = np.linspace(0.0, 1.0, h)[:, None]
    val = np.where(y < edge*0.3, 1.15, np.where(y > 1 - edge*0.3, 0.55, 1.0 - 0.25*y))
    rgb = np.repeat(np.clip(np.array(base)[None, None, :] * val[..., None], 0, 1), w, axis=1)
    return np.concatenate([rgb, np.ones((h, w, 1))], axis=2)
```

### Trim Sheets, Palette Atlases, and Vertex Colors
- **Trim sheets (on `1024 px`):** Tile horizontally with `>= 8 px` vertical padding between rows; map via `Follow Active Quads`. Row guide: edge bevels `16–64 px`, panels `128–256 px`, patterns `64–128 px`, untinted metal/gold accents (`alpha = 0` under `TintMask`) `32–128 px`, emissives `32–64 px`, square decals `64–128 px`. One `TintMask` trim served `6` armor sets (`78` pieces) via runtime `SurfaceAppearance.Color = setColor`; switch to per-set painted albedos (keeping shared N/R/M) once sets scale past `~12–18`.
- **Palette & gradient atlases:** `32x32` to `256x256`, swatches `>= 8x8 px` to resist mip bleed, collapse UVs (`S 0`) into swatch centers (or map world-Z along vertical gradient strips). **One-way door:** collapsed UVs prevent later tiling—keep an unwrapped source copy. Key texture caches by `(file, image)` to avoid name collisions.
- **Vertex colors:** Use Blender `Face-Corner`, `Byte Color` attributes; glTF exports active attribute as `COLOR_0` (`export_vertex_color = 'ACTIVE'`). Multiplies with `MeshPart.Color` -> set `MeshPart.Color = Color3.new(1, 1, 1)` (default grey `163,162,165` darkens `~36%`). **Forbidden on UGC** (must be `(1, 1, 1)`). Always export clean UVs even on vertex-colored meshes; keep vertex colors low-frequency/low-contrast (high-frequency noise causes patchy triangle streaks).
- **`Overlay` stud trick:** Mostly-transparent `ColorMap` in `AlphaMode.Overlay` reveals `MeshPart.Color` under `alpha = 0`, letting one shared stud overlay tile across color-split meshes.

## SurfaceAppearance Production Workflow Look-Dev and Audit

### Budget, Asset-Class Map Matrix, and Export/Import Hygiene
Pipeline order: **Plan -> Author -> Export -> Import -> Template -> Place -> Audit -> Look-dev**. Skipping **Template** and **Audit** breaks instancing and turns re-uploads into manual rework.
- **Docs PBR texel budget (`256x256` per `2x2x2` studs, `1024` practical ceiling):** `1x1x1` -> `64–128`; `2x2x2` -> `256` (also rigid-accessory non-albedo cap); `4x4x4` -> `512`; `8x8x8` -> `1024`. Uploader accepts `4096`, but treat `1024` as the in-world max and test any `2048` hero map on low-memory phones. Drop roughness/metalness to half color res where viable; keep normals at color res when they define form.
- **Map list by class:** Flat stylized prop (`Color` only; or better, `MeshPart.Color`/vertex color and zero texture—avoid wasting 1024 maps on flat swatches); beveled stylized (`Color` + `Normal`); realistic non-metal (`Color`, `Normal`, `Roughness`); metal weapon/armor (all 4 + optional `Emissive`); sign/lantern (`Color` + `Emissive`); foliage card (`Color` + straight alpha).
- **Export checks:** Enforce one suffix convention (`_ALB/_MTL/_NOR/_RGH` or `_diff/_nor_gl/_rough/_metal`, e.g., `<Asset>_<Map>_<Size>.png`). Export **meshes with tangent data** (missing tangents corrupt tangent-space OpenGL normal shading), **1 UV set**, straight alpha, and 8-bit single-channel grayscale data maps. `.glb`/`.gltf` and linked `.fbx` auto-wire `SurfaceAppearance` in 3D Importer; `.obj` does not—always inspect imported slots.

### `SurfaceLooks` Templates, Bulk Wiring, and Pre-Release Audit
Identical `MeshPart`s only instance when both mesh and `SurfaceAppearance` IDs match—import each mesh once, store one template `SurfaceAppearance` per look in `ServerStorage.SurfaceLooks` (or `ReplicatedStorage` for runtime swaps), and **clone** templates onto MeshParts. Write `*Content` properties with `Content.fromUri` via `execute_luau` (Plugin-security at edit time; wrap in `ChangeHistoryService` if needed). When re-uploading, update the template and re-clone onto users matching the old `ColorMap` while preserving per-instance `d.Color` tint (measure draw calls in MicroProfiler if varying `Color` at scale).

```lua
--!strict
-- execute_luau: bulk-create SurfaceAppearance templates via *Content and audit workspace PBR usage.
local ServerStorage, Lighting = game:GetService("ServerStorage"), game:GetService("Lighting")
local function upsertTemplate(folder: Folder, name: string, maps: { color: string?, normal: string?, rough: string?, metal: string?, alpha: Enum.AlphaMode? })
	local sa = (folder:FindFirstChild(name) or Instance.new("SurfaceAppearance")) :: SurfaceAppearance
	sa.Name, sa.Parent = name, folder
	if maps.color then sa.ColorMapContent = Content.fromUri(maps.color) end
	if maps.normal then sa.NormalMapContent = Content.fromUri(maps.normal) end
	if maps.rough then sa.RoughnessMapContent = Content.fromUri(maps.rough) end
	if maps.metal then sa.MetalnessMapContent = Content.fromUri(maps.metal) end
	sa.AlphaMode = maps.alpha or Enum.AlphaMode.Overlay
end

local looks: { [string]: number }, metalUsers, hardCutout, leftoverTex = {}, 0, 0, 0
for _, d in workspace:GetDescendants() do
	if d:IsA("SurfaceAppearance") then
		local k = table.concat({ d.ColorMap, d.NormalMap, d.RoughnessMap, d.MetalnessMap }, "|")
		looks[k] = (looks[k] or 0) + 1
		if d.MetalnessMap ~= "" then metalUsers += 1 end
		local p = d.Parent
		if p and p:IsA("MeshPart") then
			if d.AlphaMode == Enum.AlphaMode.Transparency and p.Transparency == 0 then hardCutout += 1 end
			if p.TextureID ~= "" then leftoverTex += 1 end -- hidden under SA, still downloads: clear it
		end
	end
end
local uniq = 0; for _ in looks do uniq += 1 end
print(("unique=%d metal=%d envSpec=%.2f hardCutout=%d leftoverTexID=%d"):format(uniq, metalUsers, Lighting.EnvironmentSpecularScale, hardCutout, leftoverTex))
```

### Look-Dev Room and Runtime Cases (`CreateSurfaceAppearanceAsync`, `ResampleMode`)
- **Look-dev room:** Include calibration references—matte grey sphere (`128`, rough `1`), chrome sphere (`metal 1`, rough `0.05`), white card (`sRGB 240`), black card (`sRGB 30`)—switchable game lighting presets using current `Lighting.LightingStyle` (`Realistic`/`Soft`) + `PrioritizeLightingQuality` (replaces deprecated `Lighting.Technology`), the **same HDRI sky** used in Blender, real `EnvironmentDiffuseScale`/`EnvironmentSpecularScale` values (both default `0`), and low/high quality + phone checks.
- **Runtime looks:** Scripts can write `Color`, `AlphaMode`, `EmissiveStrength`, `EmissiveTint`, and `ResampleMode` (`ResampleMode.Pixelated` keeps sharp nearest-neighbor edges for pixel/voxel art). Swap pre-built `ReplicatedStorage` templates for texture/damage changes.
- **Generated looks (`AssetService:CreateSurfaceAppearanceAsync`):** Yields, not thread-safe, accepts **`EditableImage` `Content.fromObject(img)` only** (not asset IDs), maps immutable after creation, reads red channel only for roughness/metalness/emissive. Always guard `CreateEditableImage` with `pcall` and a `nil` fallback when device editable memory is exhausted (verify exact `EditableImage` draw method signatures before shipping).

## Baking AO Lighting Gradients Consolidation and Blob Shadows

### What Survives Dynamic Lighting (and Why Roblox Needs Bakes)
Test every bake: **does it stay right if the object rotates, the sun moves, or a lamp turns off?**
- **Safe:** Ambient occlusion (moderate strength), cavity/edge-wear curvature, vertical height gradients (upright static props), static contact shadows, indirect bounce light (static interiors).
- **Unsafe:** Directional sunlight/cast shadows (only in fully controlled unlit rooms) and baked specular highlights (never—engine draws its own).
- **Roblox gap:** Voxel lighting runs on coarse `4x4x4` stud cells, `LightingStyle` (`Realistic`/`Soft`) + `PrioritizeLightingQuality` degrades on phones, `SurfaceAppearance` has **no AO slot**, and `EnvironmentDiffuseScale`/`SpecularScale` default to `0` (flattening shadowed form).

### AO-into-Albedo, Stylized Gradients/Curvature, and Vertex Colors
Blend AO softly with a floor (`40–50%` min brightness so crevices never turn black) and slight sky/bounce tint: `colour_out = colour_in * max(floor, lerp(1, tinted_ao, strength))`.
- **Strength bands:** Realistic PBR + `Realistic` lighting `0.2–0.35`; mixed/mobile `0.35–0.5`; stylized/`Soft`/flat ambient `0.5–0.8`; small distant props upper end; large architecture & tiling CC0 `MaterialVariant`s `0.2–0.3` (strong tiled AO reads as repeating dirt). Bake AO at `128+` samples or denoise.
- **Stylized workhorses:** Object-space Z height gradient (cooler/darker base -> warmer/lighter top, baked via `EMIT`) + pointiness/geometry curvature mask (+`10–20%` lighter convex edges, darker concave).
- **Vertex-color baking:** Set `scene.render.bake.target = 'VERTEX_COLORS'` for zero texture memory on beveled low-poly/voxel/palette kits (poor on large flat quads or high-frequency detail; keep soft so triangle strips don't show).

```python
import bpy, numpy as np

def bake_ao_into_color(color_path, ao_path, out_path, strength=0.4, floor=0.5, tint=(0.88, 0.85, 0.92)):
    """Composite CC0 _ao (or _arm R channel) into color with tinted floor (note: sRGB-encoded multiply)."""
    col, ao = bpy.data.images.load(color_path), bpy.data.images.load(ao_path)
    if tuple(col.size) != tuple(ao.size): ao.scale(*col.size)
    w, h = col.size
    c, a = np.empty(w * h * 4, dtype=np.float32), np.empty(w * h * 4, dtype=np.float32)
    col.pixels.foreach_get(c); ao.pixels.foreach_get(a)
    c, a = c.reshape(h, w, 4), a.reshape(h, w, 4)[:, :, 0:1]
    t = np.array(tint, dtype=np.float32).reshape(1, 1, 3)
    tinted = t * a + (1.0 - t * a) * a
    c[:, :, 0:3] *= np.maximum(1.0 + (tinted - 1.0) * strength, floor)
    out = bpy.data.images.new("ao_composite", w, h, alpha=True)
    out.pixels.foreach_set(c.ravel()); out.filepath_raw, out.file_format = out_path, 'PNG'; out.save()
```

### Full Room Bakes, Consolidation Bakes, Blob Shadows, and Verification
- **Full/hybrid lighting bakes (fixed lobbies, shops, horror rooms):** Require **unique non-tiling UVs** (budget: `1x 1024` atlas/room, max `2` for a hero room; `40x40` studs @ `32 px/stud` = `1280x1280` floor alone). Always use the **same HDRI** in Blender's world as the Roblox `Sky` so bounce colors agree.
  - *Hybrid (most robust):* Bake `DIFFUSE` with **Color + Indirect only** (Direct unticked) so bounce light stays warm while Roblox draws dynamic sun/lamp shadows.
  - *Fully baked unlit room:* Bake `COMBINED`/`DIFFUSE` (all passes), flat roughness near `1`, `0` metalness, uniform white emissive mask at tuned low `EmissiveStrength`, **plus a real `PointLight` matching baked lamps** so moving avatars don't look flat/pasted in.
- **Consolidation bake (draw-call cut):** Duplicate a multi-material prop, add one atlas UV map (`Smart UV Project`), assign 1 material with target image, bake `Selected to Active` (`Color`-only diffuse, roughness, normal) at `2x` and downscale, delete old UV map, and export as 1 `MeshPart` + 1 `SurfaceAppearance`.
- **Dynamic blob shadows:** Soft dark radial gradient on a small pooled client-only transparent host raycast downward under pets/vehicles/loot, fading with height.
- **4 Studio checks (`execute_luau` + `screen_capture`):** (1) Rotate `90°`/`180°` (spots baked directional light); (2) Day-night presets (spots glowing nights/dirty noons); (3) Grayscale (AO reads as form, not stains); (4) Neighbour test beside unbaked assets.

## Procedural Material and Skybox QA Gates

Measured automated acceptance gates from 99 procedural PBR materials and 46 six-face Roblox skyboxes (blind 3-reviewer pass bar `8.5/10`).

### Proving Tiling and Automating Material Gates
Eyeballing one tile misses periodic seams. Enforce both math checks before uploading with `upload_image`:
- **Wrap-diff (`<= 1.25` on both axes):** Divide the pixel step across wrapped edges (last row -> first row, last col -> first col) by the 95th-percentile interior step. Seamless maps score `~1.0`.
- **Half-tile re-bake shift proof (`MAD <= 0.004`):** Re-bake the procedural shader with UV offset `(0.5, 0.5)` and compare mean absolute difference against the original bake rolled by half a tile. Catches border-aligned mortar/plank seams that fool wrap-diff. Make noise/patterns periodic in shader space (integer/even tile counts, wrapped coords) rather than post-patching seams.
- **Automated map gates:** Export 5 separate `1024x1024` PNGs (`Color`, `Color_Neutral` for tinting, `Normal`, `Roughness`, `Metalness`—never channel-packed); OpenGL `+Y` normals (mean XY `~0.5`, mean Z high); **no baked directional light** (correlation between Color luminance and Normal X or Y **`< 0.25`**; height-based grout darkening is fine); dielectric albedo away from `0`/`1`, metalness near binary, bright metal albedo.
- **Reviewer failure patterns:** Low normal relief was the #1 fail; game-distance readability sank mud, icy snow, arcane lava, and crystal (`4.2–5.8`) until lava got crust relief + emissive rework (`8.8`) and crystal dropped host rock/extra facets; long single-board knot-free planks passed where short busy boards tiled badly. Narrow to winning families instead of forcing failing themes.

### Six-Face Skybox Conventions and Seam/Pole QA
- **Roblox face convention (`Y` up, front `-Z`):** `SkyFt` `-Z`, `SkyBk` `+Z`, `SkyRt` `+X`, `SkyLf` `-X`, `SkyUp` `+Y`, `SkyDn` `-Y`. Verify `SkyUp`/`SkyDn` in-plane rotation once in Studio via `screen_capture`.
- **Generate from 3D view direction, never lat-long:** Evaluating each face pixel directly from its 3D ray eliminates cube seams and pole pinches by construction.
- **Measured gates:**
  - *Cube seam ratio (`<= 1.6`):* Worst ratio across all 12 cube edges of cross-seam step vs adjacent interior row step (ratio handles star fields).
  - *Pole pinch ratio (`<= 2.5`):* Angular gradient near `SkyUp`/`SkyDn` center vs outer rings (catches lat-long `1/r` convergence).
- **Studio parity & clouds:** If the sky paints a sun disc, set `Sky.CelestialBodiesShown = false` (never two suns). Match `Atmosphere.Color` within **`~25` RGB** of the sky's horizon color so fog melts cleanly. Author crisp shaded clouds (lit tops, darker bases) rather than soft noise, and verify the preview camera has **zero roll** before critiquing tilted horizons.
