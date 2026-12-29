---
title: Roblox 3D Vehicle Modeling and Hinge QA reference
tags: [3d, vehicle, car, blender, subd, hinge, door-check, wheels, crush, meshpart]
---

<!-- tldr:start -->
End-to-end Blender 3D vehicle modeling and QA for Roblox: mirrored all-quad sub-D cage hand-shaping, zebra fairness checks, post-subdiv panel cutting, outermost/highest hinge placement, 24-step BVH door clash checks (`door_check.py`), parametric wheels (`wheels.py`), `<20k`-tri per-MeshPart Roblox budgets, offline damaged mesh variants (`crush.py`), and `HingeConstraint`/`Motor6D` handoff.
<!-- tldr:end -->

## Sub-D Body Cage and Hand-Shaping Rules

Never rely on raw AI 3D generation for hero vehicles—automotive reflections immediately expose wavy triangles and broken panel flow.

- **Side-first chained reference views:** generate or gather the pure side profile first, then derive front, rear, and top views chained from it. Reject any orthographic pair whose aspect/length drifts more than `3%`.
- **Single uncut mirrored all-quad cage:** keep one clean half-body cage with a Mirror modifier (`Use Clipping`) and zero cutouts during shaping. Aim for `6–8` faces across half a hood, edge-length ratio `<= 1.5:1`, and push any valence-3/5 poles onto flat (`< 5°` curvature) or hidden areas.
- **Blender 5.x sub-D mechanics:** store edge sharpness on the `crease_edge` float attribute (old `edge.crease` removed). Use manual `BMLoop` ring walks + `bmesh.ops.subdivide_edges(..., quad_corner_type='STRAIGHT_CUT')` for loop insertion.
- **Surface fairing and LoopTools substitutes:** prefer Taubin fairing (in `$ZENITH_MOON_ROBLOX_DEV/scripts/vehicle/cage_kit.py` `fair`) over plain Laplacian smoothing so curved fenders do not shrink inward. `cage_kit.py` also provides `space`, `relax`, and `circle` replacements.
- **Reflection and fairness gates:** inspect the subdivided shell with Blender's horizontal and vertical zebra reflection MatCaps (`check_reflection_horizontal.exr`, `check_reflection_vertical.exr`) checking G0 gaps, G1 creases, and G2 wavy curvature jumps. Track vertex-normal deviation (`fairness()`) numerically after every cage tweak.

## Panel Cutting Hinges Wheels and BVH Door Clash Check

- **Cut only after subdividing:** solidify the finished outer shell (`~0.015–0.02` studs) and cut wheel arches, windows, doors, hood, and trunk only on the dense post-subdiv mesh—never cut holes in the sparse control cage.
- **Shut lines and dark voids:** carve `0.02–0.03` stud shut-line ribbons between opening panels so lighting reads seams crisply. Place dark `Void` backing boxes behind grilles and intakes so players never see through the car body. Trim rubber window seals (`trim_seals`) where opening doors sweep past them, and split faces cleanly along `paint_zones` for crisp two-tone liveries.
- **Hinge placement math (`rig.py`):** place side door hinges at the **outermost vertex** of the hinge edge (so the door swings out into the gap instead of clipping the fender). Place hood/trunk lid hinges at the **highest vertex** of the hinge edge (so the lid clears the scuttle/cowl). Measure `openSign` automatically via a small trial rotation instead of guessing axis signs.
- **24-step BVH clash sweep (`door_check.py`):** generalizes to **any hinged Roblox door, gate, chest, or hatch**, not just cars. Checks four hard assertions: (1) hinge lies within `3 cm` (`~0.11` studs) of the panel, (2) first step moves outward/upward, (3) zero new BVH face clashes against the rest-pose contact set across 24 sweep steps, (4) exact return to rest pose.
- **Parametric wheels (`wheels.py`):** builds lathe-profiled tyre, split-spoke/twin-spoke rim, drilled brake disc, and separate caliper as clean modular pieces so brake calipers stay static while the wheel spins.

## Roblox Export Budgets Damaged Variants and Rig Handoff

Adapt automotive assets strictly to Roblox `MeshPart` limits before importing:

- **Scale and subdivision budget:** convert meters to studs (`studs = meters / 0.28`, e.g. `4.5 m` sedan ≈ `16.1` studs; check quick proportions with `$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/proportions_lib.py` `car_proportions(length, unit="studs")`). Use `subdivLevels: 1` (never level 2+) so the full vehicle stays inside mobile budgets (`5–15k` tris for traffic cars, `15–30k` tris total for hero cars split across multiple `MeshPart`s, **every individual `MeshPart <= 20,000` tris**).
- **Split into separate `MeshPart`s:** export `Body`, `Door_FL/FR/RL/RR`, `Hood`, `Trunk`, `Wheel_FL/FR/RL/RR`, `Glass_*`, `Lamp_*`, and `Interior` separately. That matches Roblox's `<= 20k` per-mesh cap, enables detachable panels on impact, and lets glass use `SmoothPlastic`/`Glass` transparency and lamps use `Neon`.
- **Damaged variants instead of morph targets:** Roblox does **not** drive arbitrary glTF morph targets (`Crush_Front/Rear/Left/Right`) on static vehicle `MeshPart`s (shape keys only map to `FaceControls`/FACS on Dynamic Heads). Run `$ZENITH_MOON_ROBLOX_DEV/scripts/vehicle/crush.py` **offline in Blender** to generate C1 smoothstep + buckling crumple fields (verifying cabin safety cell moves `<= 1 cm`, `< 1%` flipped faces, `0` wheels deformed), then export static `<Part>_Damaged.glb` swap meshes (or detachable `WeldConstraint` panels).
- **Rig handoff to Roblox constraints:** export `hingeAxis`, `openSign`, `openLimit`, and wheel `spinAxis` metadata and convert them to Roblox `HingeConstraint` (`Attachment0`/`Attachment1`) or `Motor6D` joints inside Studio, paired with an invisible low-center-of-mass root collider and smooth cylinder wheel colliders (see `roblox-vehicles-and-rides` for Luau chassis/suspension/networking).
- **Companion scripts (`$ZENITH_MOON_ROBLOX_DEV/scripts/vehicle/`):** `common.py`, `cage_kit.py`, `panels.py`, `rig.py`, `door_check.py`, `wheels.py`, `crush.py`.
