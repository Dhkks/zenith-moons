---
name: roblox-3d-modeling
description: Author game-ready Roblox 3D models in Blender and multi-tool DCCs (Maya, 3ds Max, ZBrush, Blockbench, MagicaVoxel) covering topology, retopology, decimation, hard-surface bevels/booleans, Bezier/spline curve sweeps, organic/creature and R15/custom character modeling, weapons/props with Tool.Grip alignment, and modular environment kits. Use when modeling props, characters, creatures, weapons, curves, armor, or modular kits for Roblox.
---

# Roblox 3D Modeling

Model clean, properly scaled, export-ready Roblox 3D assets in Blender (or normalized through Blender from Maya, 3ds Max, ZBrush, Blockbench, or MagicaVoxel) with exact stud units, clean topology, verified weapon/kit contracts, and Studio-ready pivots.

## When to use

- Setting up Blender for Roblox (`1 Blender unit = 1 stud`, `-Y` forward, `+Z` up) or normalizing exports from Maya, 3ds Max, ZBrush, Blockbench, or MagicaVoxel.
- Planning topology, joint edge loops, manual retopology, decimation-to-budget, or hard-surface bevel/weighted-normal/boolean stacks.
- Building horns, pipes, blades, leaves, or trims with Bezier/B-spline/Catmull-Rom curves and rotation-minimizing sweeps.
- Modeling skinned vs segmented creatures, R15 body parts/armor, `Tool.Grip`-aligned weapons, hinged interactive props, or grid-snapped modular environment kits.

## Rules

- **Lock scale, axes, and origins before detailing.** Author at final stud size (`1 unit = 1 stud`), facing **`-Y`** (lands on Roblox `-Z` via GLB), `+Z` up, with `Ctrl+A` Rotation & Scale applied. Never scale in Studio to fix DCC unit mistakes.
- **Obey Roblox hard mesh and rig caps.** Keep every individual mesh **`<= 20,000` tris** (`10,742` across 15 R15 avatar parts; `<= 4,000` for accessories), watertight, 1 material and 1 UV set in `[0, 1]`, and `<= 4` bone influences/vertex.
- **Default to mid-poly bevel + weighted normals for Roblox hard-surface.** Prefer `1–2` segment bevels + `Weighted Normal` (or `Bevel > Harden Normals`, never fighting each other) over unique normal maps unless close-up detail requires baking. Never run booleans on deforming or subdivided meshes.
- **Match topology to deformation.** Skinned hinges need **`>= 3` edge loops**; shoulders/hips need **`>= 5` loops** in A-pose (`~45 deg`); keep `6+`-valence poles out of meshes and place `3/5`-poles on flat rigid areas. Always triangulate before baking normals and export with identical triangulation.
- **Keep modular contact edges flat and pivots uniform.** Pick one pivot rule per kit (`BOTTOM_CENTER` or corner), never bevel touching kit seams, and author true L/R variants in Blender (`Model:PivotTo` with a mirrored `CFrame` does not mirror geometry).
- **Follow the weapon grip and axis contract.** Model weapon grip at origin `(0, 0, 0)`, blade `+Z`, cutting edge `-Y`; in Studio map handle `+Y` to hand `-Z` and keep all held weapon parts unanchored, `Massless = true`, and non-colliding.
- **Detailed or unusual object: use `roblox-reference-modeling`.** For a firearm, machine, creature, vehicle, statue or any object with a reference picture, measure the reference, write the part list and build with that toolkit. Do not start from primitives by eye. For an anime character, hair or face use `roblox-anime-characters`.

## Workflow

1. **Block out and check scale in Studio early.** Use `search_asset` / `insert_asset` (or `generate_mesh` for quick blockouts) alongside an R15 scale proxy, and inspect bounding boxes, `HipHeight`, and doorway clearance via `execute_luau` and `screen_capture`.
2. **Model in Blender using the right craft path.** Build hard-surface kits with non-destructive modifier stacks, curves with centripetal Catmull-Rom or cubic B-splines + adaptive stations, creatures with box/skin/sculpt+retopo, and normalize external DCC exports (Maya/Max/ZBrush/Blockbench/MagicaVoxel) through Blender.
3. **Validate geometry, grid snap, and budgets offline.** Run topology, tri-budget (`<= 20k`), sliver (`<= 8:1`), non-manifold, and modular grid checks before exporting GLB (`export_apply=True`, `export_yup=True`) or FBX (`apply_scale_options='FBX_SCALE_UNITS'`).
4. **Wire Studio placements, grips, and LODs.** Use `script_read` and `multi_edit` to implement `Tool.Grip` solvers, seeded `placeWallLine` kit placement, landmark LOD swappers, or `Humanoid:BuildRigFromAttachments()` rig checks, and verify contact, alignment, and deformation using `execute_luau`, `start_stop_play`, `screen_capture`, and `video_capture`.

## References

- Engine mesh mechanics, Blender scene/modifier/export setup, and multi-tool normalization: notes title="Roblox 3D Modeling reference" section="Fundamentals Blender Workflow and Multi-Tool Intake"
- Joint edge flow, topology audit, retopology, decimation-to-budget, and landmark LODs: notes title="Roblox 3D Modeling reference" section="Topology Retopology Decimation and LOD"
- Hard-surface bevel math, booleans, weighted normals, and procedural plate bands: notes title="Roblox 3D Modeling reference" section="Hard-Surface Modeling Bevels and Booleans"
- Bezier/Catmull-Rom/B-spline math, G2 corner rounding, RMF sweeps, and curve budgets: notes title="Roblox 3D Modeling reference" section="Bezier Splines and Curve-Based Modeling"
- Skinned vs segmented creatures, R15 measured dimensions/pivots, and runtime-scaled armor: notes title="Roblox 3D Modeling reference" section="Organic Creature and Character Rig Modeling"
- Weapon axis contract, Tool.Grip solver, hinged props, and modular kit grid/placement: notes title="Roblox 3D Modeling reference" section="Weapons Props and Modular Environment Kits"

- Blender sculpting anatomy, eye kappa angle, creature pyramid, cloth-fold grammar, neutral-face retopo, and AI-mesh cleanup rubric: notes title="Roblox 3D Modeling reference" section="Sculpting Anatomy Creature Cloth and Retopo Craft"
