---
title: Roblox Materials and Surfaces reference
---

<!-- tldr:start -->
- `MaterialVariant` resolves by `(BaseMaterial, Name)` only as a descendant of `MaterialService` and falls back silently to the built-in material on mismatch—use `<Base><Surface><Variant>` names, a fail-loud `MaterialRegistry`, and add-before-remove `ThemeSwitcher` swaps.
- Size Part variant maps to `1024` (`~128 px/stud`, `StudsPerTile 8`) and terrain to `512` (`~64 px/stud`); use `Regular` for lines/grout and `Organic` for natural ground; raise `Lighting.EnvironmentSpecularScale` above `0` or metal renders as plastic.
- Current `Decal`/`Texture` supports `UVOffset`, `UVScale`, `Rotation`, same-face `ZIndex`, PBR `*MapContent`, and `Emissive*` (`Shiny`/`Specular` are deprecated). Break repetition at micro/meso/macro scales (non-multiple overlays like `37` vs `8`), align floor grids by `OffsetStudsU/V`, pull single trim rows onto Parts, and pool client-only impact decals (`32–64` slots).
- Choose flat stylized, stylized PBR (best default for phone-heavy games: `32–64 px/stud`, `15–30` variants, flat cheap tier), or realistic PBR upfront; route looks through shared layers so mid-project direction changes stay affordable.
<!-- tldr:end -->

## MaterialService Custom Materials Registry and Theme Swaps

### Resolution Rules, Naming API, and Physics/Sound
- **Identity & fallback:** A `BasePart` stores `Material` (enum) and `MaterialVariant` (string), never an instance reference. Resolution requires a `MaterialVariant` descendant of `MaterialService` matching **both `BaseMaterial` and `Name`** (folders inside `MaterialService` work). `MaterialService:GetMaterialVariant(material, name)` returns the variant or `nil`. Any mismatch falls back silently to the built-in material—scripts setting `part.MaterialVariant` MUST also set `part.Material` (unlike the Properties window).
- **Base overrides:** Per-material override properties (`GrassName`, `RockName`, etc.) are Not Scriptable; call `MaterialService:SetBaseMaterialOverride(material, name)` / `GetBaseMaterialOverride(material)` from code. Mixing legacy terrain materials with `MaterialVariant`s carries a performance penalty—migrate to 2022 materials first.
- **Naming schema:** Treat names like a public API: `<Base><Surface><Variant>` (e.g., `SlateCliffMossy`, `WoodPlanksDockWorn`). Put base material first to spot collisions, omit zone/world names, put wear/mood last, and never rename in-use variants without rewriting every `BasePart.MaterialVariant` via `execute_luau` in the same edit. Prefix third-party Creator Store variants and delete any pack containing scripts.
- **Physics & sound:** `Humanoid.FloorMaterial`, vehicle grip tables, and default physics read `BaseMaterial` (never variant name). Precedence: Part `CustomPhysicalProperties` > `MaterialVariant` > override > base defaults (`Plastic` density `0.7`/friction `0.3`, `Ice` friction `0.02`/weight `3`, `Rubber` friction `1.5`, `Metal` density `7.85`). Choose base for behavior (e.g., slippery wood = base `Ice` + wood color map); use a `Surface` attribute when footsteps must differ from base.

### CC0 Conversion, `StudsPerTile`, Pattern, and Budgets
- **Resolution & density:** Built-ins target `128 px/stud` for Parts (`1024` across `8x8` studs) and `64 px/stud` for Terrain (`512` across `8x8` studs), though uploads accept up to `4096`. Downscale 2K CC0 sets to **`1024` for Part variants** (`StudsPerTile = 8`) and **`512` for terrain** (`StudsPerTile = 8` at `512`, or `16` at `1024`); distant roofs/cliffs `32–64 px/stud`. Converting real-world scale (~`0.28 m/stud` for ~5-stud avatars) gives a starting point; stylized games often scale `StudsPerTile` up `1.5–2x`. Prioritize scale on bricks/planks/tiles, density on close camera surfaces.
- **Map slots:** `_diff` -> `ColorMap` (strip directional shadows), `_nor_gl` -> `NormalMap` (OpenGL only, never `_nor_dx`), `_rough` -> `RoughnessMap` (linear single-channel), `_metal` -> `MetalnessMap` (metals only; needs `EnvironmentSpecularScale > 0`), `_arm` -> split G/B, `_ao` -> multiply softly into color, `_disp` -> unused. Map properties are Plugin-security.
- **Pattern:** `Enum.MaterialPattern.Regular` for bricks/planks/tiles/grout; `Organic` for rock/dirt/sand/moss/bark (evenly spread detail—hero cracks cut off).
- **Budget:** Part variants use `3–4` maps; terrain overrides with 3 `TerrainDetail`s pull `12+` maps. Skip unused maps, share identical normal IDs across faces, and budget per visible zone.

### Fail-Loud `MaterialRegistry` and `ThemeSwitcher`
Keep live variants in `MaterialService.Active` and inactive theme folders (identical `BaseMaterial/Name` sets) in `ReplicatedStorage.MaterialThemes` (or `ServerStorage` until needed). Add incoming variants **before** destroying old ones to prevent a one-frame base-material flash. Run `apply` on server for global swaps or client for per-player themes (never both).

```lua
--!strict
-- MaterialRegistry (ReplicatedStorage): fails loudly; always sets Material + MaterialVariant together.
local MaterialService = game:GetService("MaterialService")
export type Entry = { base: Enum.Material, name: string }
local Registry = {
	Entries = {
		SlateCliffMossy = { base = Enum.Material.Slate, name = "SlateCliffMossy" },
		WoodPlanksDockWorn = { base = Enum.Material.WoodPlanks, name = "WoodPlanksDockWorn" },
		GrassMeadow = { base = Enum.Material.Grass, name = "GrassMeadow" },
	} :: { [string]: Entry },
}
function Registry.check(): { string }
	local missing: { string } = {}
	for id, e in Registry.Entries do
		if MaterialService:GetMaterialVariant(e.base, e.name) == nil then table.insert(missing, id) end
	end
	if #missing > 0 then warn("MaterialRegistry missing: " .. table.concat(missing, ", ")) end
	return missing
end
function Registry.apply(part: BasePart, id: string): boolean
	local e = Registry.Entries[id]
	if not e then warn("MaterialRegistry unknown id", id); return false end
	part.Material, part.MaterialVariant = e.base, e.name
	return true
end
return Registry
```

```lua
--!strict
-- ThemeSwitcher: swap theme folders add-first so no frame resolves to base material.
local themes = game:GetService("ReplicatedStorage"):WaitForChild("MaterialThemes")
local active = game:GetService("MaterialService"):WaitForChild("Active")
local function applyTheme(themeName: string)
	local theme = themes:FindFirstChild(themeName)
	if not theme then warn("unknown material theme", themeName); return end
	local incoming, old = theme:Clone(), active:GetChildren()
	for _, v in incoming:GetChildren() do v.Parent = active end
	incoming:Destroy()
	for _, v in old do v:Destroy() end
end
```

## Tiling Textures Part Trim Strips and Decal Tricks

### Current `Decal` and `Texture` API (2026)
`Texture` inherits from `Decal`. Supported properties: `UVOffset` (`Vector2`), `UVScale` (`Vector2`), `Rotation` (degrees clockwise on UVs), `ZIndex` (int, render order on the **same face**, lower first), `ColorMapContent`, PBR maps (`NormalMapContent`, `RoughnessMapContent`, `MetalnessMapContent` — setting any makes the decal PBR), `EmissiveMaskContent`, `EmissiveStrength` (default `1`), `EmissiveTint` (default white). `Shiny` and `Specular` are **deprecated and non-functional**. Treat PBR map assignment as edit-time (`execute_luau`) and swap prepared templates at runtime. Test how `UVScale`/`UVOffset` combine with `Texture.StudsPerTile`/`OffsetStuds` before mixing them.

### Seamless Tiling and Three-Scale Repetition Breakup
- **Making a tile seamless:** Offset 50% horizontally and vertically with wrap-around, paint out the center cross, and offset back. Repeat on **every map** (seamless color + non-seamless normal shows light seams). Equalise/high-pass large-scale brightness drift so grids don't stripe from afar, remove standout knots/cracks, and inspect tiled **`4x4`** from distance and low angle.
- **Three scales:**
  - *Micro:* Evenly spread detail; `MaterialPattern.Organic` on `MaterialVariant`s.
  - *Meso:* Vary `Color` slightly across Parts, rotate alternate `Texture`s `90°` via `Rotation`, or stack **one** low-contrast transparent `256 px` breakup `Texture` at a **non-multiple tile size** (e.g., base `8` studs + overlay `37` studs repeats every `296` studs; `Transparency = 0.4`, `ZIndex = 10`). Avoid multiple transparent overlays on walls (overdraw).
  - *Macro:* Corner/edge grime decals, props (crates/plants/puddles), and lighting variation.

### World-Grid Floor Alignment and Plain-Part Trim Strips
`Texture` tiles from each Part's own face corner. Snap floor/wall dimensions to tile sizes, or run `alignTopTexture` via `execute_luau` on unrotated axis-aligned floors (verify sign/axis on one test pair first; flip sign or swap X/Z if seams worsen). To pull **row `r` (0-based)** of an `N`-equal-row trim sheet onto a plain Part face of height `h` (`Size.Y` on side faces): set `StudsPerTileV = N * h`, `OffsetStudsV = -r * h`, and tile `StudsPerTileU` freely (for mixed heights: `StudsPerTileV = h * sheetPx / rowPx`). Pad `>= 8 px` at `1024` between rows against mip bleed and snap Part heights to strip sizes.

```lua
--!strict
-- World-align Top-face Textures on unrotated floor parts, and map one trim row onto a side face.
local function alignTopTexture(part: BasePart, tex: Texture)
	if tex.Face ~= Enum.NormalId.Top then return end
	local half = part.Size / 2
	local corner = part.CFrame:PointToWorldSpace(Vector3.new(-half.X, half.Y, -half.Z))
	tex.OffsetStudsU = -(corner.X % tex.StudsPerTileU)
	tex.OffsetStudsV = -(corner.Z % tex.StudsPerTileV)
end

local function applyTrimRow(part: BasePart, face: Enum.NormalId, image: string, rows: number, row: number, uStuds: number)
	local h = part.Size.Y
	local t = Instance.new("Texture")
	t.Name, t.Texture, t.Face = "TrimRow", image, face
	t.StudsPerTileV, t.OffsetStudsV, t.StudsPerTileU = rows * h, -row * h, uStuds
	t.Parent = part
end
```

### Cheap Decal Tricks and Pooled Client-Only Impact Decals
- **Atlas decals:** Pack `cols x rows` signs into one texture (`UVScale = Vector2.new(1/cols, 1/rows)`, `UVOffset = Vector2.new(col/cols, row/rows)` with cell padding for mips; verify offset convention once).
- **Variety & layering:** Combine `Rotation`, `Color3`, and `Transparency` to disguise repeats. Use `ZIndex` bands with gaps (`0–9` base, `10–19` breakup, `20–29` grime, `30+` signs/posters).
- **Z-fighting & curves:** Place decals on an invisible non-colliding host (`CanCollide/CanTouch/CanQuery/CastShadow = false`) offset `0.01–0.02` studs off walls. On curved meshes, use a small offset mesh patch (`~0.01` studs out) with `SurfaceAppearance` (`AlphaMode.Transparency`, Part `Transparency = 0`). Keep PBR damage decals small (`256–512`) and count per view, not per place.
- **Pooled client impact decals:** Never spawn impact decals on the server; cap at **`32–64`** slots on phones and aim `Front` (`-Z` LookVector) outward along the hit normal:

```lua
--!strict
-- Client ring-buffer pool for bullet holes / scorch marks.
local MAX_DECALS, SIZE = 64, 1.2
local TEMPLATE: Decal = script:WaitForChild("ImpactDecal") :: Decal
type Slot = { host: Part, decal: Decal }
local pool: { Slot }, nextIdx = {}, 1
local function placeImpact(pos: Vector3, normal: Vector3)
	local slot = pool[nextIdx]
	if not slot then
		local h = Instance.new("Part")
		h.Name, h.Size, h.Transparency, h.Anchored = "ImpactHost", Vector3.new(SIZE, SIZE, 0.05), 1, true
		h.CanCollide, h.CanTouch, h.CanQuery, h.CastShadow = false, false, false, false
		local d = TEMPLATE:Clone(); d.Face = Enum.NormalId.Front; d.Parent = h
		slot = { host = h, decal = d }; pool[nextIdx] = slot
	end
	nextIdx = nextIdx % MAX_DECALS + 1
	slot.host.CFrame = CFrame.lookAt(pos + normal * 0.03, pos + normal * 2) -- Front (-Z) faces viewer
	slot.decal.Rotation = math.random(0, 359); slot.decal.Transparency = 0; slot.host.Parent = workspace
end
```

## Stylized vs Realistic Material Pipelines and CC0 Conversion

### Comparing the Three Pipelines
| Aspect | Flat Stylized | Stylized PBR (Default Hybrid) | Realistic PBR |
|---|---|---|---|
| Surface source | `Color` on SmoothPlastic/Plastic, palette atlases, vertex color | Painted or simplified color, chunky normals, high roughness | Scans / photo PBR sets, full maps |
| Maps & density | `0–1` map, very low/none | `1–3` maps, `32–64 px/stud` | `3–4` maps, `64–128 px/stud` |
| Phone parity | Near identical to desktop | Close | Noticeably flatter as shadows drop |
| Avatar fit & genres | Natural (simulators, tycoons, obbies) | Fits well (RPGs, adventure, TD) | Clashes unless avatars restricted (horror, mil-sim, showcase) |

- **Why realism is expensive on Roblox:** Blocky avatars clash with photoreal worlds; no custom shaders, lightmaps, or controllable SSR; `EnvironmentSpecularScale`/`DiffuseScale` default to `0` (forgetting this ships plastic metal); `ShadowSoftness` and shadow maps degrade on phones; `4 x 1024` maps on `40` unique props blow phone memory. Realistic Roblox games must rely on **strict library reuse** (tiling variants + trim sheets), not unique hero textures.
- **Why stylized has hidden costs:** Style consistency across artists requires written palette/shape rules; Roblox has no unlit shader (painted light gets re-lit); flat `SmoothPlastic` under default lighting looks like free models unless backed by strong lighting, gradients, and bevels.

### Seven Production Rules for Stylized PBR (and Decision Order)
1. **Color = identity, normal = form, roughness = mostly constant** (one varying map suffices for most props).
2. **One texel density band** at play distance (e.g., `48 px/stud`; heroes `64`).
3. **Metal is rare and deliberate** (gold/steel accents only; everything else metalness `0`; set `EnvironmentSpecularScale` so accents gleam).
4. **No texture detail below `~0.25` studs** (vanishes into noise on phones).
5. **Share everything:** trim sheets for kits, `15–30` `MaterialVariant`s game-wide, template `SurfaceAppearance`s.
6. **Keep flat stylized as the cheap tier** for distant buildings and background filler.
7. **Lock lighting into the material spec:** record `LightingStyle`, ambient values, and environment scales alongside material rules.

- **Decision order:** (1) Is realism the core pitch? If yes -> realistic PBR + strict library reuse. (2) High mobile share? Avoid realistic base. (3) Multiple artists? Favor stylized PBR with trim sheets + variant library. (4) Monthly live-ops zones? Favor shared libraries + few heroes. (5) Match genre visual conventions for CTR. (Prototypes/jams: stay flat stylized.)
- **Deliberate vs broken mixes:** Realistic terrain + stylized characters, stylized world + `Realistic` lighting style, or flat hub + stylized PBR zones work; mixing one photo prop into a painted room or changing texel density across a zone border fails the neighbour test.
- **Cost to pivot mid-project (cheapest -> hardest):** `MaterialVariant` theme swap -> Terrain overrides/script repaint -> `SurfaceAppearance` templates -> Trim sheets -> Unique hero textures -> Remodeling silhouettes. Route looks through shared layers early.

### Batch-Converting Realistic CC0 Sets to Stylized (Blender Python)
Remove frequency without breaking tiling: (1) wrap-around blur + luminance posterize (`4–8` bands) + hue/saturation shift; (2) soften normal vectors in `Non-Color` space (`keep = 0.3–0.6`, renormalize—never blend as sRGB color); (3) flatten roughness (`0.7–0.9` or drop slot); (4) raise `StudsPerTile` `1.5–2x`; (5) judge in Studio beside hand-made assets.

```python
import bpy, numpy as np

def load_rgba(path, non_color=False):
    img = bpy.data.images.load(path)
    if non_color: img.colorspace_settings.name = 'Non-Color'
    w, h = img.size; px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px)
    return px.reshape(h, w, 4), w, h

def save_rgba(arr, w, h, path, name):
    out = bpy.data.images.new(name, w, h, alpha=True); out.pixels.foreach_set(arr.ravel())
    out.filepath_raw, out.file_format = path, 'PNG'; out.save()

def wrap_blur(rgb, r):
    out = rgb.copy()
    for axis in (0, 1):  # np.roll wraps edges so seamless tiling stays intact
        out = sum(np.roll(out, k, axis=axis) for k in range(-r, r + 1)) / (2 * r + 1)
    return out

def stylize_cc0(diff_path, nor_path, out_col, out_nor, bands=6, blur=2, sat=1.15, keep=0.4):
    px, w, h = load_rgba(diff_path)
    rgb = wrap_blur(px[:, :, :3], blur)
    lum = (rgb * np.array([0.2126, 0.7152, 0.0722])).sum(axis=2, keepdims=True)
    q = np.round(lum * bands) / bands
    rgb = q + (rgb * (q / np.maximum(lum, 1e-4)) - q) * sat
    px[:, :, :3] = np.clip(rgb, 0.0, 1.0); save_rgba(px, w, h, out_col, "stylized_color")

    npx, nw, nh = load_rgba(nor_path, non_color=True)
    n = npx[:, :, :3] * 2.0 - 1.0; n[:, :, 0:2] *= keep
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    npx[:, :, :3] = n * 0.5 + 0.5; save_rgba(npx, nw, nh, out_nor, "soft_normal")
```
