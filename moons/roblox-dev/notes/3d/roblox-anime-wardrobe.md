---
title: Roblox Anime Wardrobe and R6 Reconstruction reference
tags: [3d, anime, wardrobe, r6, r15, uv, matte, fabric, capture]
---

<!-- tldr:start -->
Two Roblox character outfit pipelines: tailored UV-painted R15/R6 outfits with separate Character Head Packets (Method 1) and per-part 3D reconstruction on classic block R6 (Method 2), plus empirical Studio matte calibration (`Fabric` vs local `SurfaceAppearance` gray-mesh bug), block R15 live capture (`capture_block_r15.luau`), and matte GLB patching (`matte_glb.py`).
<!-- tldr:end -->

## Method 1 Tailored Rigs and Character Head Packets

Use Method 1 when you need clean deformation, UV-painted garments, interchangeable heads, and reliable rigging on blocky R15 (or adapted R6).

- **Start from a unit-scale live rig:** never guess R15 block heights from memory. Run `$ZENITH_MOON_ROBLOX_DEV/scripts/anime/capture_block_r15.luau` in Studio to dump all 15 parts, `HumanoidRootPart`, attachments, and `Motor6D`/`AnimationConstraint`/`RigAttachment` `C0`/`C1` frames (asserting `< 0.005` studs position / `< 0.01` rad orientation coincidence at bind pose).
- **Separate Character Head Packet:** keep the head as its own 4-view reference packet (front, left, right, back on neutral ground). Seat the head by **jaw and face width**, never by the hair bounding box, so oversized hair never shrinks the face.
- **Give garments real returns and thickness:** add turned-in cuff, collar, and hem returns so camera angles under sleeves or waistlines never show paper-thin edges or exposed inside backfaces.
- **Evaluate UV guides without hidden clutter:** hide interior caps and undersides when generating UV paint guides for image models so the model spends pixels on visible cloth instead of unseen joint caps.
- **Fix joint-cap bleed with dual materials:** when front and back garment colors meet across one shared waist or neck cap, split the cap into separate front/back material assignments so UV bleeding cannot stain the opposite side.
- **Chest and shoulder top-down paint template:** use a 2:1 chest layout with 2x shoulder padding and lock a 2-texel border around island edges so shoulder seams stay crisp under Studio mipmapping.

## Method 2 Per-Part R6 Reconstruction

Use Method 2 when reconstructing stylized characters directly as rigid classic R6 blocks (`2x2x1` torso, `1x2x1` limbs) via external 3D generators (Tripo, Meshy, Rodin, Cube3D).

- **Classic R6 block proportions:** torso `2x2x1` studs, arms and legs `1x2x1` studs. Measure horizontal torso slices at belt, chest, and shoulder before modeling or prompting parts so armor and waist silhouettes stay anchored to the joint pivots.
- **4-job symmetric budget:** generate `Head`, `Torso`, one arm (`RightArm`), and one leg (`RightLeg`), then mirror across the local axis for left limbs. On every mirrored limb, **reverse triangle winding and transform normals** before export so Studio does not render inside-out faces.
- **6-cell isolated part sheet:** for each unique part, prepare one clean turnaround sheet containing 6 isolated cells (front, left, right, back, overhead, underside) against a flat neutral background with no overlapping limbs or props.
- **Triangle budgets per R6 piece:** aim for ~`5,000` tris on `Head`, ~`2,800` on `Torso`, and ~`1,800` on each limb (`< 4,000` if publishing as Marketplace accessory).
- **Underside and cap texture repair:** 3D generators frequently blur or smear flat shoulder, wrist, and boot-sole caps. Repaint or project flat solid colors onto joint caps before packing final textures.

## Studio Matte Calibration and Block R15 Capture

Empirical Studio measurements avoid shiny plastic anime clothes and broken local previews:

- **Local-URI `SurfaceAppearance` gray-mesh trap:** attaching a local `rbxasset://` or unsaved `SurfaceAppearance` in Studio Edit previews can render the mesh flat gray. Validate matte look with native `Enum.Material.Fabric` + `Reflectance = 0` first, and only verify final `SurfaceAppearance` PBR maps once uploaded/published.
- **Measured `Fabric` matte benchmark:** switching anime garments/caps from default smooth plastic to `Enum.Material.Fabric` with `Reflectance = 0` drops peak specular glint from `91` down to `9` (on a 0–255 luminance scale).
- **Diagnosing shiny patches:** compare an unlit albedo capture against a moving-camera orbit view. Highlights that stay fixed belong in the painted albedo texture (repaint them); highlights that slide with the camera are material specular/roughness errors (fix in material/GLB).
- **Stock block R15 landmark measurements:** measured live with `BodyTypeScale = 0`, `ProportionScale = 0`: waist height `2.40` studs, neck height `4.00` studs, upper arm width `1.00` studs (watch out for drifted community templates reporting `3.22 / 4.49 / 0.84`).
- **Coordinate basis conversion:** map Roblox to Blender using `(-x, y, -z)` consistently across exported joints, meshes, and attachment positions.
- **Face-to-arm skin matching:** verify head-to-body skin color drift with CIEDE2000 (bring typical raw drift `4.4–5.7` down below `~3.2` by matching median lit skin patches).
- **Companion scripts:**
  - `$ZENITH_MOON_ROBLOX_DEV/scripts/anime/capture_block_r15.luau`: Studio ModuleScript dumping exact live R15 block geometry, attachments, and joint transforms to JSON.
  - `$ZENITH_MOON_ROBLOX_DEV/scripts/anime/matte_glb.py`: pure-Python glTF 2.0 binary patcher setting `roughnessFactor=1`, `metallicFactor=0`, `KHR_materials_specular.specularFactor=0`, and `KHR_materials_ior.ior=1` so anime exports stay matte everywhere.
  - `$ZENITH_MOON_ROBLOX_DEV/scripts/anime/replicate_images.py`: stdlib-only Python runner supporting `$file` uploads, `--dry-run`, `--resume`, and SHA-256 receipts for batch image edits.
