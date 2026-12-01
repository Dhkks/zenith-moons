---
name: roblox-materials-and-surfaces
description: Configure Roblox MaterialService, MaterialVariant libraries, adaptive theme swaps, and fail-loud MaterialRegistry scripts; author seamless tiling Textures, non-multiple breakup overlays, world-aligned Part tiling, plain-Part trim strips, 2026 PBR Decals (UVScale, UVOffset, Rotation, ZIndex, *MapContent), and pooled client-only impact decals; choose and convert between flat stylized, stylized PBR, and realistic PBR material pipelines. Use when fixing silent MaterialVariant fallbacks, plastic-looking metal (EnvironmentSpecularScale), tiling seams or repetition, Decal z-fighting, or mixed art styles.
---

# Roblox Materials and Surfaces

Build maintainable `MaterialService` custom material libraries, seamless tiling `Texture` and `Decal` systems for `BasePart` worlds, and coherent flat, stylized PBR, or realistic material pipelines that hold up on phones.

## When to use

- Designing a `MaterialVariant` library, `<Base><Surface><Variant>` naming schema, runtime `MaterialRegistry`, or seasonal `ThemeSwitcher` folder swaps.
- Authoring seamless tiling maps, hiding repetition across micro/meso/macro scales, aligning `Texture` grids across neighboring Parts, pulling single trim-sheet rows onto plain Parts, or using `Decal` `UVScale`/`UVOffset`/`Rotation`/`ZIndex` and PBR maps.
- Implementing pooled client-only impact decals or curved mesh decals without z-fighting or draw-call leaks.
- Picking a flat stylized, stylized PBR, or realistic material pipeline, batch-converting realistic CC0 texture sets to stylized maps, or changing art direction mid-project.

## Rules

- **Set both `Material` and `MaterialVariant`, and never rely on silent fallback.** A `MaterialVariant` resolves by `(BaseMaterial, Name)` only while a descendant of `MaterialService`; mismatches silently render as the built-in base material. Route runtime assignments through a registry that sets both properties and validates on server and client startup.
- **Pick `BaseMaterial` for physics and footsteps, not visuals.** `Humanoid.FloorMaterial` and physics defaults read the base material (precedence: Part `CustomPhysicalProperties` > `MaterialVariant` > override > base default). Prefix third-party variants and strip any scripts from Creator Store material packs.
- **Size maps to texel density and set `EnvironmentSpecularScale`.** Use `1024` for close Part variants (`StudsPerTile` ~8 -> `128 px/stud`), `512` for terrain (`64 px/stud`), leave unused maps blank (no metalness on rock/wood), and raise `Lighting.EnvironmentSpecularScale` above its `0` default before judging metallic materials.
- **Keep patterns honest and repetition broken at three scales.** Use `MaterialPattern.Regular` for bricks/planks/grout and `Organic` for rock/dirt/moss. Make every map in a tiling set seamless, equalise large-scale brightness, pair breakup overlays at non-multiple tile sizes (e.g., `37` vs `8`), and cap transparent overlay/decal counts per view.
- **Use modern `Decal`/`Texture` APIs and pool runtime decals client-side.** Author PBR maps via `*MapContent` (ignore deprecated `Shiny`/`Specular`), offset invisible non-colliding host Parts `0.01–0.02` studs to stop z-fighting, use mesh decals on curved meshes, and cap client-only impact decals to `32–64` pooled slots.
- **Lock the material pipeline early and route looks through shared layers.** Most Roblox games ship best on **stylized PBR** (`32–64 px/stud`, `15–30` variants, flat-color cheap tier for distant filler) with `LightingStyle`, ambient, and environment scales written into the material spec.

## Workflow

1. **Audit existing materials and lighting.** Run `execute_luau` to list `MaterialService` variants, parts with missing `MaterialVariant` lookups, `Lighting.LightingStyle`, `EnvironmentDiffuseScale`, and `EnvironmentSpecularScale`; inspect existing scripts with `script_read`.
2. **Create or convert material assets.** Author or prototype tiling variants and decals via `generate_material`, `generate_texture`, and `upload_image` (or `search_asset`/`insert_asset` followed by prefixing and stripping scripts), sizing Part maps to `1024` and terrain/overlay maps to `512`/`256`.
3. **Wire registries, tiling, and decals in Studio.** Use `execute_luau` and `multi_edit` to build `MaterialRegistry`, `ThemeSwitcher` (add incoming variants before destroying old ones), world-aligned floor `Texture` offsets, plain-Part trim rows, sprite-sheet `Decal` atlases, and client-only pooled `ImpactDecals`.
4. **Verify visually across scales and lighting.** Run `start_stop_play` with `screen_capture` (and `video_capture` for theme swaps or pooled impacts) on a `4x4` tile check, at low graphics, and beside neighboring assets to confirm seamless tiling, readable values, and zero silent fallbacks.

## References

- MaterialService resolution, naming API, CC0 variants, physics/sound, ThemeSwitcher, and MaterialRegistry: notes title="Roblox Materials and Surfaces reference" section="MaterialService Custom Materials Registry and Theme Swaps"
- Decal/Texture PBR API, seamless tiling, 3-scale breakup, grid alignment, Part trim strips, atlases, and pooled impact decals: notes title="Roblox Materials and Surfaces reference" section="Tiling Textures Part Trim Strips and Decal Tricks"
- Flat vs stylized PBR vs realistic pipelines, Roblox realism costs, CC0-to-stylized conversion, and direction changes: notes title="Roblox Materials and Surfaces reference" section="Stylized vs Realistic Material Pipelines and CC0 Conversion"
