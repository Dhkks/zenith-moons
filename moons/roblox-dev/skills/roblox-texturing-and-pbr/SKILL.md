---
name: roblox-texturing-and-pbr
description: Unwrap UVs, author and bake SurfaceAppearance PBR maps (ColorMap, OpenGL NormalMap, RoughnessMap, MetalnessMap, EmissiveMaskContent), configure Substance Painter presets, paint stylized/hand-painted and toon textures, build trim sheets and palette/gradient atlases, and manage vertex colors for Roblox. Use when fixing UV stretch, inverted DirectX normals, glossy roughness, TintMask/Transparency AlphaMode bugs, trim sheets, or vertex-color darkening.
---

# Roblox Texturing and PBR

Author, bake, and configure memory-efficient UVs, `SurfaceAppearance` PBR maps, OpenGL normal maps, stylized hand-painted textures, trim sheets, palette atlases, and vertex colors that render accurately in Roblox Studio.

## When to use

- Unwrapping UVs within Roblox's 1-UV `[0, 1]` spec, matching texel density, and setting mip-safe packing margins and bake padding.
- Setting up `SurfaceAppearance` maps, `AlphaMode` (`Overlay`, `Transparency`, `TintMask`, `Opaque`), Cycles baking, or Substance Painter export templates.
- Baking tangent-space OpenGL normal maps and diagnosing inverted bumps, diagonal creases, seam lines, or black rays.
- Designing hand-painted/toon textures that survive Roblox lighting, reusable `TintMask` trim sheets, palette/gradient atlases, or vertex-colored meshes.

## Rules

- **Respect Roblox UV and texture channel rules.** Keep **1 UV set** in `[0, 1]` (no UDIMs, no extra UV2 maps) and **1 material per mesh**. Never export packed ORM/ARM textures: `RoughnessMap`, `MetalnessMap`, and `EmissiveMaskContent` must be separate **8-bit linear grayscale** PNGs, and `NormalMap` must be **OpenGL (`+X +Y +Z`) tangent-space** linear RGB.
- **Lock triangulation and UV seams before normal baking.** Every hard edge (`> ~60 deg`) MUST be a UV seam with bake padding (`16 px` at `1024`). Triangulate before baking and export with identical triangulation; avoid mirrored UVs on normal-mapped hero meshes.
- **Avoid `AlphaMode` and color-space traps.** Data maps saved as sRGB turn `0.5` roughness into `~0.21` glossy plastic. For soft cutouts (`AlphaMode.Transparency`), set `MeshPart.Transparency >= 0.02` (`0` forces hard cutout). For `TintMask`, keep unpremultiplied RGB under `alpha = 0` or untinted trim turns black.
- **Know what scripts can and cannot mutate.** `SurfaceAppearance` texture map properties are plugin/edit-time only (swap pre-built `SurfaceAppearance`/`MeshPart` clones at runtime), whereas `SurfaceAppearance.Color`, `EmissiveTint`, and `EmissiveStrength` can be tuned at runtime.
- **Set `MeshPart.Color = white` on vertex-colored meshes.** Vertex colors multiply with `MeshPart.Color` (default Medium Stone Grey `163,162,165` darkens `~36%`), and Marketplace UGC requires `VertexColor = (1, 1, 1)`.
- **Share textures across kits.** If `> ~10` meshes share a look, switch from unique PBR sets to a shared trim sheet, `TintMask` kit, or palette atlas (one `1024` map costs `4x` the memory of `512`).
- **Never ship a hero asset with flat part colours.** Run the painted base toolkit so ridges, grooves, occlusion and height are in the `ColorMap`, then view it from four sides. Use an image model only for drawn motifs, always on the UV guide, and prove alignment with the overlay before you accept the picture.

## Workflow

1. **Inspect existing materials and maps.** Use `search_game_tree` and `inspect_instance` (or `execute_luau`) to audit `SurfaceAppearance`, `MaterialVariant`, `AlphaMode`, `MeshPart.Color`, and texture resolutions across the target assets.
2. **Author or generate textures cleanly.** Unwrap UVs in Blender (`Follow Active Quads` for trim strips, `Average Islands Scale` + `8/16 px` margins for `1024`), bake PBR/OpenGL normals in Cycles or Substance Painter (`Roblox (SurfaceAppearance)` preset, OpenGL normals, infinite dilation), or prototype textures/materials via `generate_texture` and `generate_material`.
3. **Upload and wire in Studio.** Upload PNGs with `upload_image` (recording Image IDs, not Decal IDs), wire `SurfaceAppearance` / `MaterialVariant` properties and `TintMask` runtime sync helpers via `execute_luau` and `multi_edit`, and set `MeshPart.Color = Color3.new(1, 1, 1)` on vertex-colored meshes.
4. **Calibrate under real Studio lighting.** Run an orbiting `PointLight` normal check (`execute_luau` + `start_stop_play`) and compare against grey/chrome calibration spheres with `screen_capture` across daylight and low-graphics settings; raise roughness `~0.1` if Studio Fresnel rims shine too brightly.

## References

- Roblox 1-UV rules, hard-edge seam packing, texel density targets, and UV measurement script: notes title="Roblox Texturing and PBR reference" section="UV Unwrapping Texel Density and Packing"
- SurfaceAppearance maps, AlphaMode traps, Cycles baking, Substance Painter presets, and memory math: notes title="Roblox Texturing and PBR reference" section="SurfaceAppearance PBR Cycles and Substance Painter"
- OpenGL vs DirectX normals, MikkTSpace/triangulation rules, Cycles bake script, and artefact fixes: notes title="Roblox Texturing and PBR reference" section="Normal Maps OpenGL Baking and Diagnostics"
- Hand-painted lighting workarounds, toon ramps, TintMask trim sheets, palette atlases, and vertex colors: notes title="Roblox Texturing and PBR reference" section="Hand-Painted Stylized Trim Sheets Atlases and Vertex Colors"
- SurfaceAppearance Production Workflow Look-Dev and Audit: notes title="Roblox Texturing and PBR reference" section="SurfaceAppearance Production Workflow Look-Dev and Audit"
- Baking AO Lighting Gradients Consolidation and Blob Shadows: notes title="Roblox Texturing and PBR reference" section="Baking AO Lighting Gradients Consolidation and Blob Shadows"
- Procedural Material and Skybox QA Gates: notes title="Roblox Texturing and PBR reference" section="Procedural Material and Skybox QA Gates"
- Painted base steps, controls, image-model repaint on a UV guide, and cloth without plastic shine: notes title="Roblox Texturing and PBR reference" section="Painted Base Method and Image Model Repaint"
- Painted base code, unwrap and surface reading: notes title="Roblox Texturing and PBR reference" section="Painted Base Toolkit Part 1 Unwrap and Read the Surface"
- Painted base code, paint: notes title="Roblox Texturing and PBR reference" section="Painted Base Toolkit Part 2 Paint"
- Painted base code, UV guide, alignment check and preview: notes title="Roblox Texturing and PBR reference" section="Painted Base Toolkit Part 3 Guide and Check"

- Skin color zones, saturation dial, iris lens fake, low-poly UV shadow tricks, and FFT seamless texture toolkit: notes title="Roblox Texturing and PBR reference" section="Skin Color Zones Seamless FFT Textures and Low-Poly UV Tricks"
