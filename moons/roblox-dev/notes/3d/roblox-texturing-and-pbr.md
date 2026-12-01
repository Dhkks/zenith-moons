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
