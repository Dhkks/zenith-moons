---
name: roblox-voxel-modeling
description: Author, mesh, shade, rig, and assemble Roblox voxel and blocky assets from MagicaVoxel, Goxel, Blockbench, Blender Python, or Luau Parts. Covers binary-fraction stud grids, greedy meshing and T-junctions, HSV/OKLab hue-shifted palettes and mipmap-safe textures, per-corner baked vertex AO, rigid voxel character joints/Motor6D rigs, chibi hero class rosters and rarity ladders, and 4-neighbour modular autotiling. Use when building voxel props, characters, chibi heroes, modular tiles, or fixing voxel scale/seams/AO/bleeding in Roblox.
---

# Roblox Voxel Modeling

Build crisp, grid-aligned Roblox voxel models, characters, chibi hero rosters, and modular tile worlds using binary-fraction stud grids, greedy meshing, hue-shifted palettes, baked per-corner AO, and clean rigid rigs.

## When to use

- Picking binary-fraction voxel grains (`1`, `0.5`, `0.25`, `0.125` studs) and normalizing MagicaVoxel, Goxel, or Blockbench exports into Blender and Roblox Studio.
- Greedy-meshing voxels under the `20,000`-tri cap, fixing T-junctions, setting cell-unit stud UVs, or baking per-corner vertex AO (`color_srgb`).
- Designing HSV/OKLab hue-shifted 3-step ramps, role-slot recolor tables, or mipmap-safe `>= 8x8 px` palette swatches (`SurfaceAppearance.ResampleMode = Pixelated`).
- Rigging rigid voxel characters (`Motor6D` manifests, `100%` single-bone rigid skinning, `Constant`-easing stepped animation), collectible chibi hero rosters/rarity ladders, or `4x4`/`8x8` modular autotiled worlds.

## Rules

- **Use binary-fraction voxel grains only for tiled or scripted art.** Pick `1`, `0.5`, `0.25`, or `0.125` studs (hierarchy: `4`-stud modules -> `0.5` env -> `0.25` chars/props -> `0.125` hero detail) and compute `index * cell`, never `pos += 0.3` (decimal floats cause sky cracks and z-fighting). Keep `>= 2 px/cell` at gameplay distance (`>= 4 px/cell` for faces/icons).
- **Avoid odd-cell pivot and tool-scale traps.** Even cell counts with bottom-center pivots stay on grid; odd counts shift edges by half a cell. Always import a `16x16x16` reference cube (`4x4x4` studs at `0.25`) to verify MagicaVoxel (`1 unit/voxel`), Blockbench (use glTF/GLB, never ASCII FBX), and Blender (`1 BU = 1 stud`) scale.
- **Keep palette colours bit-exact and mipmap-safe.** Author colours with `Color3.fromRGB` integers (`Color3.new(0.5, 0.5, 0.5) ~= Color3.fromRGB(128, 128, 128)` breaks greedy merging) and quantise in OKLab. Expand 1-px palette swatches to `>= 8x8 px` (`128x128` for 256 colours) or split per colour; set `SurfaceAppearance.ResampleMode = Pixelated` for painted pixel textures and `MeshPart.Color = white` whenever vertex colours are present.
- **Greedy-mesh static voxels and bake AO cleanly.** Stay under **`20,000` tris/mesh**, shade flat (`poly.use_smooth = False`), use watertight greedy or cap rect width at `~16` cells for terrain T-junctions, and triangulate per-corner AO along the **darker diagonal** (`color_srgb`, never linear `.color`). Avoid `PreciseConvexDecomposition` on stepped voxels—use non-colliding visuals + simple box colliders.
- **Keep voxel character rigs rigid.** Use gap, overlap, ball/cap, or sleeve joints with elbows/knees bent **`<= 90–110 deg`**, `100%` single-bone weights (smooth weights warp cubes into lozenges), or explicit `Motor6D` manifests from `model:GetPivot()`.
- **Scale modular tile worlds with chunking.** `256x256` studs of `4`-stud tiles creates `4,096+` tiles (`> 12k` instances); swap interiors to `8x8`/`16x16` Fill tiles, bake `32x32` chunks late, or use Roblox `Terrain` (`4`-stud grid) for bulk and group chunks with `ModelStreamingMode`.

## Workflow

1. **Lock grid hierarchy, palette, and tool path.** Choose binary-fraction cell sizes (`4 / 0.5 / 0.25 / 0.125`), define 3-step hue-shifted HSV/OKLab role palettes (`Color3.fromRGB`), and author in MagicaVoxel (`.vox` -> Blender VOX extension), Goxel (quantised palette), Blockbench (`Generic Model` -> glTF/GLB), or Blender Python.
2. **Mesh, bake AO, and export GLB.** Run `greedy_mesh` (with cell-unit tiling UVs on per-colour meshes) or `bake_voxel_ao` (`color_srgb`, darker-diagonal split), apply flat shading and optional `5–10%` hero bevels (`10–15%` for chibi heroes), and export GLB (`+Y Up`, Apply Modifiers, Normals ON).
3. **Import, audit, and configure in Studio via MCP.** Import via 3D Importer (`Scale Unit = Studs`) or `insert_asset`, upload `>= 8x8`-swatch/stud textures via `upload_image`, and run `execute_luau` for the grid alignment audit (`CELL = 0.25`, `TOL = 1e-3`), OKLab palette quantiser, `MeshPart.Color = white`, `SmoothPlastic`/`Neon` (`CastShadow = false` on `Neon`), and box colliders.
4. **Wire rigs, autotilers, and lighting checks.** Use `script_read` and `multi_edit` for `buildJoints` `Motor6D` manifests, `placeTiles` 4-neighbour autotilers, `Vox` X-run Part builders (for destructible voxels), and role-palette swappers; verify `RenderFidelity` at `300` studs, low-graphics phone readability, and greyscale value separation (`ColorCorrectionEffect.Saturation = -1`) with `start_stop_play`, `screen_capture`, and `video_capture`.

## References

- Binary-fraction stud grids, tool comparison (MagicaVoxel/Goxel/Blockbench), style archetypes, and grid audit script: notes title="Roblox Voxel Modeling reference" section="Scale Grids Tools Style Archetypes and Grid Audit"
- Colour routes, 8x8 mipmap-safe textures, HSV/OKLab hue-shifted ramps, and Luau palette/quantise scripts: notes title="Roblox Voxel Modeling reference" section="Palettes Hue Shifting Colour Routes and Filtering"
- Greedy meshing, T-junctions, cell-unit UVs, X-run Part builder, and GLB export: notes title="Roblox Voxel Modeling reference" section="Greedy Meshing T-Junctions and Studio Export"
- Lysenko per-corner vertex AO baker, edge treatments, and Roblox voxel lighting: notes title="Roblox Voxel Modeling reference" section="Voxel Baked Vertex AO Edges and Lighting"
- Voxel proportions, 4 rigid joint shapes, Motor6D manifest, stepped animation, and chibi hero rarity rosters: notes title="Roblox Voxel Modeling reference" section="Voxel Characters Joints Rigging and Chibi Rosters"
- Modular tile edge contracts, 4-neighbour autotiler script, variation hashes, prop budgets, and world chunking: notes title="Roblox Voxel Modeling reference" section="Modular Tiles Autotiling Props and World Budgets"
