---
name: asset-art-direction
description: Plan, generate, source, normalize, and validate cohesive Roblox visual assets (3D meshes, PBR textures, materials, icons, and UI art) using visual-system contracts, drift checks, 3-distance review, Studio MCP generation tools (generate_mesh, generate_texture, generate_material, upload_image, search_asset), 9-slice/seamless tile QA, collision proxies, LODs, and license provenance manifests. Use for art direction, style guides, asset consistency, texture seams, mesh QA, or asset rights.
---

# Asset Art Direction and Visual Quality Gates

Turn visual intent into a consistent, runtime-ready Roblox asset family using explicit visual contracts, controlled Studio MCP generation/sourcing, deterministic quality gates, and recorded provenance.

## When to use

- Defining a cohesive art direction / visual target so generated or sourced Roblox props, materials, and UI icons do not clash.
- Generating or vetting textures, materials, meshes, or UI art via `generate_texture`, `generate_material`, `generate_mesh`, `upload_image`, `search_asset`, and `insert_asset`.
- Checking tileable textures (`3×3` seam tests), 9-slice UI frames, 3D mesh topology/pivots/collision proxies, or tracking asset licenses and provenance.

## Rules

- **Define a visual system with measurable axes, not vague mood words or living artists' names.** Lock shape language, silhouette priorities, value bands, semantic palette roles, material response, lighting direction, detail density, and camera scale before producing a batch.
- **Approve one visual target before scaling up.** Capture the real Roblox viewport at native play scale with a representative character, prop, material patch, and HUD element together; judge every later asset against that target.
- **Never ship uninspected generated output.** Generated textures and meshes are draft source material—verify dimensions, alpha channels, `3×3` tile seams, normals, pivots, UV texel density, `CollisionFidelity`, and `RenderFidelity` in Studio before approval.
- **Keep UI text and states code-native.** Generate ornamental frames, icons, and portraits (`SliceCenter` 9-slice panels), never rasterized labels or baked button text.
- **Record provenance for every shipped asset.** Never assume "free" or "AI-generated" equals clear commercial rights; log source/tool, license terms, attribution, and edits in the project asset manifest.

## Workflow

1. **Inspect existing visual direction.** Capture representative views with `screen_capture` and inspect existing `MaterialVariant`s, `SurfaceAppearance`s, `MeshPart`s, and UI icons with `search_game_tree` / `inspect_instance`.
2. **Lock the visual contract and manifest.** Specify concrete visual axes (shape, silhouette, palette roles, texel density, polygon/texture budgets) and build a manifest listing required assets, variants, pivots, and collision roles.
3. **Generate or source in coherent families.** Use `generate_texture`, `generate_material`, `generate_mesh`, `search_asset`, `insert_asset`, or `upload_image` with invariant art-direction prompt blocks so related props share lighting, scale, and edge treatment.
4. **Verify at three distances in Studio.** Test seamless materials on a `3×3` tiled surface, inspect 3D pivots/collisions/LODs via `execute_luau`, and capture native-scale gameplay views with `screen_capture` to catch visual drift before approving.

## References

- Structured asset pipeline and invariant prompt blocks: notes title="Asset Art Direction reference" section="Asset Pipeline and Prompt Structure"
- 10 visual-system axes, 3-distance review, and style drift signals: notes title="Asset Art Direction reference" section="Visual System and Drift Control"
- Seamless 3x3 textures, 9-slice UI, and 3D topology/PBR/collision/LOD gates: notes title="Asset Art Direction reference" section="Textures UI Art and 3D Quality Gates"
- Asset rights, license verification, and provenance manifest fields: notes title="Asset Art Direction reference" section="Asset Rights and Provenance"
- Blender Blockbench FBX Bevels and Environment APIs: notes title="Asset Art Direction reference" section="Blender Blockbench FBX Bevels and Environment APIs"
- MaterialService PBR Normal Maps and 3D Asset Formats: notes title="Asset Art Direction reference" section="MaterialService PBR Normal Maps and 3D Asset Formats"
- Surfaces ResampleMode TextureID Trim Sheets and Vertex Colours: notes title="Asset Art Direction reference" section="Surfaces ResampleMode TextureID Trim Sheets and Vertex Colours"
- Topology Voxels Silhouette Weighted Normals Terrain and WorldPivot: notes title="Asset Art Direction reference" section="Topology Voxels Silhouette Weighted Normals Terrain and WorldPivot"
- Concept Sheets Voxel Pets Texel Density and Skinning: notes title="Asset Art Direction reference" section="Concept Sheets Voxel Pets Texel Density and Skinning"
