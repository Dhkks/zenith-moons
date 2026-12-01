---
name: roblox-untextured-stylized-modeling
description: Author, shade, colour, light, and normalize untextured stylized and faceted low-poly Roblox 3D assets. Covers smooth stylized vs faceted low-poly rules, Blender 4.1+ Smooth by Angle, Bevel Harden Normals, Weighted Normal, Data Transfer foliage normals, Flat Colour vs Gradient Palette Atlas vs Vertex Colour tradeoffs, 64x64-512x256 mip-safe vertical gradient strips, 60/30/10 colour scripts, Studio LightingStyle/sun-ambient ratios, look-dev rooms, and mixed-library normalization/palette-snapping scripts. Use when building untextured stylized worlds, fixing inflated shading or gradient strip bleeding, tuning Roblox lighting for flat art, or unifying mixed asset packs.
---

# Roblox Untextured Stylized Modeling

Produce cohesive untextured stylized and faceted low-poly Roblox worlds where clean custom normals, mip-safe gradient palette strips, disciplined 60/30/10 value scripts, and calibrated Studio lighting replace expensive unique PBR textures.

## When to use

- Choosing between faceted low-poly (flat normals, `~12 px` facets) and smooth stylized (`Bevel + Harden Normals` + `Weighted Normal` + `Data Transfer` foliage normals).
- Deciding among Flat `Color`, Gradient Palette Atlas (`TextureID` / `SurfaceAppearance`), and Vertex Colour (`Color Attributes`) without hitting default-grey darkening or mipmap strip bleeding.
- Laying out versioned vertical gradient palette atlases (`15%` contact shadow / `70%` body / `15%` highlight) and mapping UVs by material slot or world height in Blender.
- Designing `60/30/10` zone colour scripts, calibrating Roblox `Lighting` (`1.5–2.5x` sun-to-ambient ratio, `30–50 deg` sun, look-dev room), or normalizing mixed CC0/Part/AI asset libraries.

## Rules

- **Never mix faceted and smooth on the same asset class.** Use faceted low-poly (`~12 px` min facet on `720p`, `5–12` facets across silhouette, aspect `<= 8:1`, `3 * T` GPU verts) for rocks/cliffs/crystals/canopies, and smooth stylized (`~0.5 * T` GPU verts) for characters/pets/pickups/water. Never facet skinned deforming meshes or tiny `< 30 px` props.
- **Export custom normals with modifiers applied and `Normals Only`.** In Blender 4.1+ (Auto Smooth checkbox removed), stack `Bevel` (`2–5%` / `2–3 px` wide, `1–2` segs, `30 deg`, `Harden Normals`) -> `Smooth by Angle` (`30–40 deg`) -> `Weighted Normal` last (`Face Area`, weight `50–70`, `Keep Sharp`). Triangulate before export, never `Merge by Distance` after normal edits, and set FBX Smoothing = **`Normals Only`** (or GLB with Normals ON).
- **Remember every Roblox colour path multiplies (only darkens).** New `MeshPart`s default to Medium Stone Grey `(163, 162, 165)` (`~36%` darker on vertex-coloured meshes)—always set `MeshPart.Color = white` (`255, 255, 255`), strip unwanted AI/generator vertex colours (`Ignore Vertex Colors`), and never leave vertex colours on Marketplace UGC.
- **Size gradient atlas strips for phone mipmaps and lock layouts as an API.** Use **`>= 8 px`** strip width (`<= 40` studs) or **`>= 16 px`** (`256x256` / `512x256` for distant props/phones), keep UVs `>= 2 px` inside borders, export 8-bit PNG (never JPG), cap ramp HSV value spread at `<= 40`, and never move existing columns (version layouts like `forest_L1_summer.png`). Swap palettes at runtime via `MeshPart.TextureID` or pre-built `SurfaceAppearance` clones (`ColorMap` is not scriptable at runtime).
- **Tune lighting and colours together under real game light.** Target **`1.5–2.5x`** sun-to-ambient brightness on a white/mid-grey `SmoothPlastic` cube, `30–50 deg` sun elevation (avoid noon `12` and harsh low-angle `7`/`17`), `EnvironmentDiffuseScale = 0.2–0.5` (lowering `Ambient`/`OutdoorAmbient` to compensate), `EnvironmentSpecularScale = 0–0.2`, and bake contact shadows (bottom `15%` strip or grey vertex AO) so low graphics never float props.
- **Normalize mixed libraries in strict mismatch order.** Fix Scale -> Shading -> Edge bevels -> Palette/value -> Material (`SmoothPlastic` vs `Plastic`) -> Detail floor (`>= 0.4` studs, min thickness `>= 0.2`) -> Silhouette, and pass every new asset through the neighbour test in a look-dev room.

## Workflow

1. **Lock style spec, colour script, and look-dev room.** Sketch `200x120 px` zone colour scripts (neighbouring zones differ in `>= 2` of hue, value key, saturation; `60/30/10` area split), build the Studio `LookDev` strip via `execute_luau` (white/mid-grey/black `SmoothPlastic` cubes + spheres + palette chips + ground plate), and tune `Lighting` + `LightingStyle` (`Soft` vs `Realistic`) with `screen_capture`.
2. **Model, shade, and UV-map in Blender.** Build faceted rocks/trees/props or smooth weighted-normal assets (`Data Transfer` proxy normals for multi-blob canopies), run the Blender flat-swatch or world-Z vertical gradient strip mapper (`SLOT_TO_STRIP`), consolidate to 1 palette material, triangulate, and export FBX (`Normals Only`) or GLB.
3. **Import, assign palettes, and audit in Studio.** Upload 8-bit PNG atlases with `upload_image`, import meshes (`insert_asset` or 3D Importer, ticking `Ignore Vertex Colors` on noisy external meshes), and run `execute_luau` audits: colouring-method classifier (catches default-grey trap), Rec. 601 value-bucket distribution, and redmean library consistency audit / reversible palette snapper (`OriginalColor` attribute, `StyleException` opt-out).
4. **Verify under low graphics and gameplay distance.** Toggle greyscale (`ColorCorrectionEffect.Saturation = -1`), inspect `RenderFidelity = Automatic` normals and mip bleed at `100+` studs, test `SmoothPlastic` speculars next to golden assets via `start_stop_play` and `screen_capture`, and delete or move `LookDev` to `ServerStorage` before publishing.

## References

- Faceted vs smooth stylized shapes, segment counts, 720p facet pixel math, asset recipes, and budgets: notes title="Roblox Untextured Stylized Modeling reference" section="Stylized Shapes Faceted Low-Poly and Asset Budgets"
- Blender 4.1+ Smooth by Angle, Bevel Harden Normals, Weighted Normal, Data Transfer foliage, and FBX/GLB export: notes title="Roblox Untextured Stylized Modeling reference" section="Clean Stylized Shading Weighted and Custom Normals"
- Flat Colour vs Gradient Atlas vs Vertex Colour tradeoffs, mip-safe vertical strip math, and Blender/Luau mappers: notes title="Roblox Untextured Stylized Modeling reference" section="Colouring Methods and Gradient Palette Workflow"
- 60/30/10 value scripts, hue shifting, Rec. 601 audit, Roblox LightingStyle ratios, and look-dev room builder: notes title="Roblox Untextured Stylized Modeling reference" section="Colour Scripts Value Structure and Studio Lighting"
- 7-step mixed library normalization, Luau redmean audit and reversible palette snapper, and Studio checks: notes title="Roblox Untextured Stylized Modeling reference" section="Mixed Asset Library Consistency Audits and Checks"
