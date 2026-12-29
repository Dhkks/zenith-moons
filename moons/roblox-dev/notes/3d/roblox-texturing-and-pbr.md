---
title: Roblox Texturing and PBR reference
---

<!-- tldr:start -->
Roblox texturing and PBR reference covering 1-UV [0,1] unwrapping, texel density and mip-safe packing margins, SurfaceAppearance maps/AlphaModes/runtime security, Blender Cycles and Substance Painter OpenGL PBR baking, normal-map diagnostics and orbiting-light checks, hand-painted lighting workarounds, TintMask trim sheets, palette/gradient atlases, and vertex color rules. Also a tested painted-base toolkit (Blender Python) that paints light, occlusion, ridges and grooves from the mesh, UV guides for image-model repaint, and no-shine cloth.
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

## Painted Base Method and Image Model Repaint

A flat colour per part is why a good mesh still looks like a grey-box. The painted base turns the geometry itself into a finished stylized texture: it reads height, facing, occlusion, ridges and grooves of the real mesh and paints them into one `ColorMap`. Run it on every hero prop, weapon, creature and character before you think about an image model.

### Steps
1. Finish and join the mesh. Give each part a material slot; the slot index picks the colour from the palette. Apply scale first, because `edge`, `reach` and `grain` are in studs.
2. `unwrap(obj)`. It keeps one UV set inside `[0, 1]`. Smart projection reached about `0.48` coverage on a pistol of many small parts. For a hero asset seen up close, cut seams by hand and reach `0.6`.
3. `painted_base(obj, path, colors)`. Read the report: `overlap` must be `0`, `outside` must be `False`.
4. `dress(obj, path)`, then render front, three-quarter, side and back. Look at the picture before you accept it.
5. After the look is approved, merge the slots into one material and export.

### Controls
| Control | Effect | Start |
| --- | --- | --- |
| `edge` | width of the light line on ridges, in studs | 1-2% of the object's length |
| `lift` / `cavity` | strength of ridge light / groove dark | `0.55` / `0.5` |
| `reach` | how far occlusion looks, in studs | 10% of the object's length |
| `top` / `bottom` | light at the top, dark at the bottom | `1.12` / `0.74` |
| `tones` | `0` is smooth; `2-3` gives anime cel bands | by style |
| `others` | extra objects that cast occlusion on this one | the body, for clothes |

Keep the painted light weak. Roblox lights the mesh again, so `bottom` below `0.6` turns black at night.

### Repaint with an image model
Use this only when the asset needs drawn motifs (scales, engraving, fabric print, runes) that geometry does not hold.
1. Render `uv_guide(obj, guide)`: white lines are island borders, orange lines are real creases. Send three pictures: the guide, the painted base, and one style reference.
2. Ask for an edit, not a new picture: "Repaint this UV texture. Keep every island at the same position, size and outline. Keep the base colours. Add <motif> on <part>. Flat, even light. No text, no new shapes, no background art."
3. Resize the answer to the exact size of the guide. Never crop.
4. Run `uv_guide(obj, check, size, under=answer)`. Every painted border must sit on its white line. If art drifts by more than 4 px, reject the answer and use a simpler motif. Do not move UVs to chase the picture.
5. Keep text, eyes, logos and other exact marks out of the model's hands. Paint them from coordinates.
6. Derive roughness from the material slot, not from the picture. Never build a normal map from a picture that contains painted light.

### Cloth and skin without plastic shine
Cloth that shines like plastic is a material error, not a colour error. Without PBR maps use `Enum.Material.Fabric` for cloth and `SmoothPlastic` for toon skin, with `Reflectance = 0`. With `SurfaceAppearance`, give cloth and skin a white `RoughnessMap` and a black `MetalnessMap`. Paint the sleeve, glove and trouser colour also on the hidden caps at each joint: a bent elbow or knee shows them.

### Accept
View at game distance and at 200%. Parts separate by value even in greyscale; ridges are lit and grooves are dark; light from one part does not leak onto its neighbour; no seam crosses the front view; mirrored text does not exist.

## Painted Base Toolkit Part 1 Unwrap and Read the Surface

Blender 5.x, `bpy` and `numpy` only. Put Parts 1, 2 and 3 in one file, in this order. `texels` maps each texture pixel back to its place, normal, material slot and connected piece on the mesh. `creases` stores ridges and grooves per connected piece, so light on a barrel does not leak onto the wood beside it.

```python
import bpy, bmesh, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

def unwrap(obj, angle=75, margin=0.004):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    while len(obj.data.uv_layers) > 1:
        obj.data.uv_layers.remove(obj.data.uv_layers[-1])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj

def pieces(mesh):
    owner = list(range(len(mesh.vertices)))
    def root(i):
        while owner[i] != i:
            owner[i] = owner[owner[i]]
            i = owner[i]
        return i
    for a, b in mesh.edge_keys:
        owner[root(a)] = root(b)
    return [root(i) for i in range(len(owner))]

def texels(obj, size=512):
    mesh, move = obj.data, np.array(obj.matrix_world)
    owner = pieces(mesh)
    mesh.calc_loop_triangles()
    uv = np.empty(len(mesh.loops) * 2)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) * size - 0.5
    co = np.array([v.co for v in mesh.vertices]) @ move[:3, :3].T + move[:3, 3]
    turn = np.linalg.inv(move[:3, :3])
    normal = np.array([n.vector for n in mesh.corner_normals]) @ turn
    place, facing = np.zeros((size, size, 3), np.float32), np.zeros((size, size, 3), np.float32)
    piece = np.full((size, size), -1)
    slot, hits = np.full((size, size), -1), np.zeros((size, size), np.int16)
    for tri in mesh.loop_triangles:
        loops = list(tri.loops)
        a, b, c = uv[loops]
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9:
            continue
        low, high = np.floor(np.minimum(np.minimum(a, b), c)).astype(int).clip(0, size - 1), np.ceil(np.maximum(np.maximum(a, b), c)).astype(int).clip(0, size - 1)
        px, py = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
        w1 = ((px - a[0]) * (c[1] - a[1]) - (py - a[1]) * (c[0] - a[0])) / area
        w2 = ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])) / area
        w = np.stack([1 - w1 - w2, w1, w2], -1)
        inside = w.min(-1) >= -1e-6
        y, x, w = py[inside], px[inside], w[inside]
        place[y, x], facing[y, x] = w @ co[list(tri.vertices)], w @ normal[loops]
        slot[y, x], piece[y, x] = tri.material_index, owner[tri.vertices[0]]
        hits[y, x] += (w.min(-1) > 0.02)
    facing /= np.maximum(np.linalg.norm(facing, axis=-1, keepdims=True), 1e-6)
    return {"place": place, "normal": facing, "slot": slot, "piece": piece, "mask": slot >= 0, "overlap": float((hits > 1).sum() / max((slot >= 0).sum(), 1)), "size": size}

def creases(obj, sharp=28, step=0.02):
    owner, found = pieces(obj.data), {}
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    for e in bm.edges:
        bend = math.degrees(e.calc_face_angle_signed(0)) if len(e.link_faces) == 2 else 0
        if abs(bend) > sharp:
            a, b = e.verts[0].co, e.verts[1].co
            n = max(1, int((b - a).length / step))
            found.setdefault((owner[e.verts[0].index], bend > 0), []).extend(a.lerp(b, (i + 0.5) / n) for i in range(n))
    bm.free()
    trees = {}
    for key, points in found.items():
        trees[key] = KDTree(len(points))
        for i, p in enumerate(points):
            trees[key].insert(p, i)
        trees[key].balance()
    return trees

def occlusion(tex, objs, reach, rays=20, seed=1):
    verts, faces = [], []
    for o in objs:
        base = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        faces += [tuple(base + i for i in p.vertices) for p in o.data.polygons]
    tree, rng = BVHTree.FromPolygons(verts, faces), np.random.default_rng(seed)
    out = np.ones((tex["size"],) * 2, np.float32)
    dirs = rng.normal(size=(rays, 3))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    for y, x in np.argwhere(tex["mask"]):
        n, p = tex["normal"][y, x], tex["place"][y, x]
        d = dirs + n * 1.02
        start, near = Vector((p + n * reach * 0.02).tolist()), 0.0
        for v in d.tolist():
            t = tree.ray_cast(start, Vector(v), reach)[3]
            near += 0 if t is None else 1 - t / reach
        out[y, x] = 1 - near / rays
    return out
```

## Painted Base Toolkit Part 2 Paint

`painted_base` works at up to `512` and enlarges to `size`; a 17,000 triangle pistol takes about 8 seconds.

```python
def cloud(place, scale, seed=0, octaves=3):
    rng, total, out = np.random.default_rng(seed), 0.0, 0.0
    for k in range(octaves):
        grid, p = rng.random((17, 17, 17)), place / scale * 2 ** k + 50
        i = np.floor(p).astype(int)
        f = p - i
        f = f * f * (3 - 2 * f)
        v = 0.0
        for c in np.ndindex(2, 2, 2):
            w = np.prod([f[..., a] if c[a] else 1 - f[..., a] for a in range(3)], axis=0)
            v = v + w * grid[tuple((i[..., a] + c[a]) % 17 for a in range(3))]
        out, total = out + v * 0.5 ** k, total + 0.5 ** k
    return out / total

def bleed(rgb, mask, steps):
    rgb, mask = rgb.copy(), mask.copy()
    for _ in range(steps):
        total, count = np.zeros_like(rgb), np.zeros(mask.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            m = np.roll(mask, (dy, dx), (0, 1))
            total += np.roll(rgb, (dy, dx), (0, 1)) * m[..., None]
            count += m
        new = ~mask & (count > 0)
        rgb[new] = total[new] / count[new][:, None]
        mask |= new
    return rgb

def enlarge(a, size):
    t = np.clip((np.arange(size) + 0.5) * a.shape[0] / size - 0.5, 0, a.shape[0] - 1)
    i = np.minimum(t.astype(int), a.shape[0] - 2)
    f = (t - i).astype(np.float32)
    a = a[i] * (1 - f)[:, None, None] + a[i + 1] * f[:, None, None]
    return a[:, i] * (1 - f)[None, :, None] + a[:, i + 1] * f[None, :, None]

def save(path, rgba):
    h, w = rgba.shape[:2]
    img = bpy.data.images.new("paint", w, h, alpha=True)
    img.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path

def painted_base(obj, path, colors, size=1024, others=(), edge=0.03, reach=0.4, grain=0.35, top=1.12, bottom=0.74, lift=0.55, cavity=0.5, tones=0, seed=1, roughness=None, metallic=None):
    work = min(512, size)
    tex = texels(obj, work)
    place, normal, mask = tex["place"], tex["normal"], tex["mask"]
    slot_idx = np.clip(tex["slot"], 0, len(colors) - 1)
    slots = np.array([c for c in colors], np.float32)
    rgb = slots[slot_idx]
    z = place[..., 2]
    low, high = z[mask].min(), z[mask].max()
    tall = (z - low) / max(high - low, 1e-6)
    gmap = cloud(place, grain, seed)
    shade = bottom + (top - bottom) * (0.55 * (normal[..., 2] * 0.5 + 0.5) + 0.45 * tall)
    shade *= 1 + (gmap - 0.5) * 0.22
    coarse = texels(obj, work // 4)
    shade *= 0.45 + 0.55 * enlarge(bleed(occlusion(coarse, [obj, *others], reach)[..., None], coarse["mask"], 4), work)[..., 0]
    if tones:
        shade = bottom + (np.floor((shade - bottom) / (top - bottom) * tones).clip(0, tones - 1) + 0.5) / tones * (top - bottom)
    trees = creases(obj, step=min(0.008, edge * 0.25))
    wobble = 0.55 + 0.9 * cloud(place, grain * 0.4, seed + 7)
    light, dark = np.zeros((work, work)), np.zeros((work, work))
    for y, x in np.argwhere(mask):
        p, own = Vector(place[y, x].tolist()), tex["piece"][y, x]
        if (own, True) in trees:
            light[y, x] = 1 - trees[own, True].find(p)[2] / (edge * wobble[y, x])
        if (own, False) in trees:
            dark[y, x] = 1 - trees[own, False].find(p)[2] / (edge * 1.6)
    light, dark = np.clip(light * 2, 0, 1), np.clip(dark, 0, 1)
    warm, cool = np.array([1.05, 1.0, 0.93]), np.array([0.9, 0.94, 1.1])
    mix = np.clip((shade - bottom) / (top - bottom), 0, 1)[..., None]
    rgb = rgb * shade[..., None] * (cool * (1 - mix) + warm * mix)
    rgb = rgb + (1 - rgb) * (light * lift * 0.6)[..., None] * (0.35 + rgb)
    rgb = rgb * (1 - dark * cavity)[..., None]
    rgb = enlarge(bleed(rgb, mask, 12), size)
    save(path, np.dstack([rgb, np.ones((size, size))]))
    out = {"coverage": round(float(mask.mean()), 3), "overlap": round(tex["overlap"], 4), "outside": bool(uv_outside(obj)), "mean": [round(float(v), 3) for v in rgb.mean((0, 1))]}
    stem = path[:-4] if path.lower().endswith(".png") else path
    if roughness is not None:
        rs = np.array(roughness, np.float32)[np.clip(tex["slot"], 0, len(roughness) - 1)]
        rmap = np.clip(rs + (gmap - 0.5) * 0.08 + dark * 0.12 - light * 0.06, 0.04, 0.98)
        rmap = enlarge(bleed(rmap[..., None], mask, 12), size)[..., 0]
        rpath = f"{stem}_roughness.png"
        save(rpath, np.dstack([rmap, rmap, rmap, np.ones((size, size))]))
        out["roughness_path"] = rpath
    if metallic is not None:
        ms = np.clip(np.array(metallic, np.float32)[np.clip(tex["slot"], 0, len(metallic) - 1)], 0.0, 1.0)
        mmap = enlarge(bleed(ms[..., None], mask, 12), size)[..., 0]
        mpath = f"{stem}_metalness.png"
        save(mpath, np.dstack([mmap, mmap, mmap, np.ones((size, size))]))
        out["metalness_path"] = mpath
    return out
```

## Painted Base Toolkit Part 3 Guide and Check

`uv_guide` draws the layout for an image model, or over a finished texture to prove that it is still aligned. `dress` puts the texture on the object for a preview render.

```python
def uv_outside(obj):
    uv = np.empty(len(obj.data.loops) * 2)
    obj.data.uv_layers.active.data.foreach_get("uv", uv)
    return uv.min() < -1e-4 or uv.max() > 1.0001

def uv_guide(obj, path, size=1024, under=None):
    tex = texels(obj, size)
    n = tex["normal"]
    rgb = np.where(tex["mask"][..., None], 0.5 + n * 0.28, 0.08)
    if under:
        src = bpy.data.images.load(under)
        a = np.empty(src.size[0] * src.size[1] * 4, np.float32)
        src.pixels.foreach_get(a)
        rgb = enlarge(a.reshape(src.size[1], src.size[0], 4)[..., :3], size)
        bpy.data.images.remove(src)
    layer = obj.data.uv_layers.active.data
    owners = {}
    for p in obj.data.polygons:
        loops = list(p.loop_indices)
        for i, l in enumerate(loops):
            m = loops[(i + 1) % len(loops)]
            a, b = obj.data.loops[l].vertex_index, obj.data.loops[m].vertex_index
            owners.setdefault((min(a, b), max(a, b)), []).append((p, layer[l].uv.copy(), layer[m].uv.copy(), a < b))
    for users in owners.values():
        ends = {tuple(round(v, 5) for v in (*(u[1] if u[3] else u[2]), *(u[2] if u[3] else u[1]))) for u in users}
        seam = len(users) != 2 or len(ends) > 1
        bend = len(users) == 2 and users[0][0].normal.angle(users[1][0].normal, 0) > math.radians(28)
        if not (seam or bend):
            continue
        for _, a, b, _ in users:
            t = np.linspace(0, 1, max(2, int((b - a).length * size * 1.5)))[:, None]
            q = ((np.array(a) * (1 - t) + np.array(b) * t) * size - 0.5).round().astype(int).clip(0, size - 1)
            rgb[q[:, 1], q[:, 0]] = (1, 1, 1) if seam else (1, 0.55, 0.1)
    return save(path, np.dstack([rgb, np.ones((size, size))]))

def dress(obj, path, roughness=None, metallic=None, alpha=False):
    mat = bpy.data.materials.new(obj.name + "_paint")
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    nt = mat.node_tree
    main = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(path, check_existing=True)
    node.image.pack()
    nt.links.new(node.outputs["Color"], main.inputs["Base Color"])
    if alpha:
        nt.links.new(node.outputs["Alpha"], main.inputs["Alpha"])
    for img_path, sock in ((roughness, "Roughness"), (metallic, "Metallic")):
        if img_path:
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = bpy.data.images.load(img_path, check_existing=True)
            tn.image.colorspace_settings.name = "Non-Color"
            tn.image.pack()
            nt.links.new(tn.outputs["Color"], main.inputs[sock])
    nt.nodes.active = node
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj
```

Minimal use:

```python
unwrap(obj)
res = painted_base(obj, "C:/work/base.png", [(0.30, 0.13, 0.08), (0.42, 0.45, 0.50), (0.72, 0.50, 0.18)], 1024, roughness=[0.72, 0.28, 0.22], metallic=[0.0, 0.90, 0.95])
uv_guide(obj, "C:/work/guide.png", 1024, under="C:/work/base.png")
dress(obj, "C:/work/base.png", roughness=res["roughness_path"], metallic=res["metalness_path"], alpha=False)
```


## Skin Color Zones Seamless FFT Textures and Low-Poly UV Tricks

- **Skin color zones (break uniform beige):** forehead/bony ridges/fat read **yellow**; thin tissue/SSS (cheeks, nose, ears, eyelids, lips) reads **red**; hollows and male lower-third stubble read **blue-gray**. On darker skin tones, shift hollows toward **purple** and thin tissue toward **orange**. Underpaint pushed zones beneath a translucent base pass.
- **Saturation as stylization dial:** realistic skin stays in the desaturated lower-left half (`HSV S < 0.5`); crossing the midpoint pushes deliberately into stylized territory.
- **Iris lens fake & face contrast priority:** paint a dark outer limbal ring, darker top lid shadow, lighter bottom bounce crescent, and lighter center ring around the pupil. Reserve darkest grayscale values strictly for lashes/pupils so eyes always lead the portrait.
- **Vertex-color frequency limit:** vertex color resolution equals vertex count—keep Roblox vertex colors to broad AO/gradients only, never fine painted detail.
- **Low-poly UV tricks (100% Roblox compatible):** use rotated UV triangles across flat ramp swatches to fake diagonal shading, add extra joint loop cuts to confine UV color bands cleanly, and flip asymmetric UV faces across shared texture islands without doubling atlas space.
- **Upgrading `uv_guide()` for image-model repaint:** color convex ridges and concave folds separately weighted by signed dihedral angle, suppress internal triangulation diagonals on triangulated meshes, and optionally check exact Sutherland-Hodgman triangle-triangle UV overlap before painting. Pair with a 2-pass finish flow (approved color atlas -> aligned grayscale height -> OpenGL `NormalMap` at `1024px`).
- **Seamless FFT texture toolkit (`$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/tex_tools.py`):** periodic anisotropic `pnoise` (vertical drips/streaks), `pblur`, `tile_to`, `make_tileable`, `grade`, wrap-around OpenGL `height_to_normal`, `normal_dx_to_gl`, Whiteout `blend_normals`, `check_albedo`, and cached Poly Haven / ambientCG fetchers. Export **separate** `ColorMap`, `NormalMap`, `RoughnessMap`, and `MetalnessMap` PNGs for Roblox `SurfaceAppearance` (do **not** use `pack_orm`).
