---
name: roblox-vehicle-modeling
description: Model, panel-cut, hinge-check, wheel-build, and export 3D vehicles in Blender for Roblox (`<20k` tris per MeshPart, studs scale, offline damaged swap variants, 24-step BVH door clash checks, HingeConstraint handoff).
---

# Roblox 3D Vehicle Modeling

Use for building game-ready cars, vans, trucks, and hinged hard-surface assemblies in Blender for Roblox. For Luau chassis physics, suspension, steering, replication, and driving AI, pair with `roblox-vehicles-and-rides`.

## Workflow

1. Lock chained orthographic side-first references (`<= 3%` aspect drift) and calculate stud baselines via `scripts/mesh/proportions_lib.py` (`car_proportions(..., unit="studs")`).
2. Shape a single uncut mirrored all-quad sub-D cage (`subdivLevels: 1` for Roblox); fair with Taubin smoothing (`cage_kit.py`) and inspect zebra reflection MatCaps.
3. Solidify and cut arches, doors, hood, trunk, grilles (`Void` backing), and `0.02–0.03` stud shut lines only **after** subdividing (`panels.py`).
4. Build modular tyres, rims, discs, and calipers (`wheels.py`).
5. Compute outward/highest hinge pivots (`rig.py`) and pass the 24-step BVH sweep (`door_check.py` — also reusable for any Roblox door, chest, or gate).
6. Bake static `<Part>_Damaged.glb` variants offline with `crush.py` (do not rely on glTF morph targets in Roblox vehicles).
7. Split every part (`Body`, `Door_*`, `Hood`, `Trunk`, `Wheel_*`, `Glass_*`, `Lamp_*`, `Interior`) into separate `< 20,000`-tri `MeshPart`s in studs (`m / 0.28`), and wire hinges to Roblox `HingeConstraint` / `Motor6D`.

## Companion scripts (`$ZENITH_MOON_ROBLOX_DEV`)

- `scripts/vehicle/common.py` — shared vehicle builders and materials.
- `scripts/vehicle/cage_kit.py` — sub-D cage workbench, Taubin `fair`, `space`/`relax`/`circle`, and cage metrics.
- `scripts/vehicle/panels.py` — panel cutting, shut lines, `trim_seals`, `Void` housings, `paint_zones`.
- `scripts/vehicle/wheels.py` — parametric tyre, rim, brake disc, caliper.
- `scripts/vehicle/rig.py` — outermost/highest hinge placement and trial-rotation `openSign`.
- `scripts/vehicle/door_check.py` — 24-step BVH clash sweep for any hinged part.
- `scripts/vehicle/crush.py` — offline C1 crumple generator for static damaged mesh variants.

## Reference notes

- Sub-D body cage, zebra checks, and Taubin fairing: notes title="Roblox 3D Vehicle Modeling and Hinge QA reference" section="Sub-D Body Cage and Hand-Shaping Rules"
- Panel cutting, hinges, wheels, and BVH door clash sweep: notes title="Roblox 3D Vehicle Modeling and Hinge QA reference" section="Panel Cutting Hinges Wheels and BVH Door Clash Check"
- Roblox budgets, damaged variants, and HingeConstraint handoff: notes title="Roblox 3D Vehicle Modeling and Hinge QA reference" section="Roblox Export Budgets Damaged Variants and Rig Handoff"
