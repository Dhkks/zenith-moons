---
name: roblox-rigging-and-importing
description: Rig, weight-paint, export (FBX/GLB), import, retarget, and validate Roblox R15 characters, StarterCharacters, custom skinned creatures, weapon/prop Motor6D rigs, welded armor, layered clothing cages (WrapLayer/WrapTarget), and Dynamic Heads (FaceControls/FACS). Use for Blender rigging conventions, bone roll, 4-influence skinning, 3D Importer settings, GLB vs FBX export, Mixamo retargeting, HipHeight, ArmorFit, RigidConstraint bone sockets, or facial animation setup.
---

# Roblox Rigging and Importing

Author clean Blender armatures, skinning weights, cages, and FACS heads; export with exact FBX/GLB settings; import idempotently into Studio; and retarget clips reliably across R15, custom characters, creatures, and weapon rigs.

## When to use

- Setting up R15 rigs, `StarterCharacter` models, custom skinned creature families (biped, quadruped, flyer, crawler, floater), or `Motor6D` weapon/prop rigs.
- Configuring Blender bone roll, 4-influence linear-blend skinning, FBX vs GLB exports, or Studio 3D Importer presets.
- Retargeting animations (Mixamo, scale/proportion/rest-pose differences), fitting animation-safe armor and `RigidConstraint` bone sockets, authoring layered clothing cages, or setting up Dynamic Heads (`FaceControls`).

## Rules

- **Lock Blender scale and axes before animating.** Use `1 Blender unit = 1 stud` at final in-game height, `+Z` up, character facing **`-Y`**, `30 fps`, all transforms applied, and local bone `+X = character right` (so `+X` rotates limbs forward and tilts torsos back). The net GLB->Roblox axis map is `(x, y, z) -> (-x, z, y)` with `YawFix = 0`.
- **Obey Roblox skinning and mesh hard limits.** Keep meshes `<= 20,000` tris (`10,742` across 15 avatar parts; `<= 4,000` for layered clothing), max **`4` bone influences/vertex**, normalized to `1.0`, zero weights on the `Root` bone, and zero unweighted vertices. Turn **off** Blender's "Preserve Volume" while judging deformation (Roblox uses linear blend skinning).
- **Match export format to asset type.** Use **GLB** (`+Y Up`, `export_optimize_animation_size=False`, `export_reset_pose_bones=True`, `export_all_influences=False`) for props, script-rigged weapons, and multi-action creatures; use **FBX** (`FBX Unit Scale`, `Z Forward`, `Y Up`, `Add Leaf Bones=off`, `Simplify=0`, `Custom Properties=on` for FACS) for Marketplace avatars, layered clothing, dynamic heads, and single-clip Animation Editor imports.
- **Never assume `Motor6D`-only on R15.** Default R15 rigs use `15` `AnimationConstraint`s (`0` `Motor6D`s). Never edit `RigAttachment` CFrames per frame, never `Weld` to a `Bone` (use `RigidConstraint`), and never name a mesh identically to its bone (causes rest-zeroing `Motor6D` conversion).
- **Reset `PivotOffset` and clean imports idempotently.** Identify imported models in `Workspace` by expected part/bone names (never `Selection` or `FindFirstChild("Scene")`), reset Open Cloud uploaded MeshPart `PivotOffset = CFrame.new()`, and never weld a part that already has a `Motor6D`.

## Workflow

1. **Inspect or generate assets.** Use `search_asset` / `insert_asset` (or `generate_mesh` / `generate_texture` / `generate_material` for rapid prototyping) and inspect imported hierarchies, `*RigAttachment` offsets, `Bone` trees, and `RBX_ANIMSAVES` with `execute_luau`.
2. **Validate rig and import conventions.** Run `execute_luau` to check `HipHeight`, `AnimationConstraint`/`Motor6D` presence, zero-weight/missing bones, `PivotOffset` resets, `HumanoidRootPart` sizing, and `ScaleTo` vs body-scale translation behavior; test a 2-key calibration clip (`RightUpperArm +90 deg X`, `UpperTorso +30 deg Y`).
3. **Wire rigging scripts and retargeting.** Use `script_read` and `multi_edit` to implement idempotent `prepare()` rig builders, `SwordMotor` weapon equip (`RightGrip` replacement), `ArmorFit` scaling, `RigidConstraint` bone sockets, or conjugation/rest-pose retargeting tables.
4. **Verify deformation and attachments.** Step a range-of-motion (ROM) clip in Edit with `execute_luau` (`Animator:StepAnimations`) and inspect with `screen_capture`, then test live runtime deformation, layered clothing, and first-person armor fade with `start_stop_play` and `video_capture`.

## References

- R15 measured anatomy, attachment offsets, StarterCharacter, HipHeight, and scaling: notes title="Roblox Rigging and Importing reference" section="R15 Anatomy StarterCharacter and Scaling"
- Blender scene setup, bone roll conventions, and 4-influence skinning rules: notes title="Roblox Rigging and Importing reference" section="Blender Armature Bone Roll and Skinning"
- FBX vs GLB export settings, 3D Importer presets, intake scripts, and Blender-to-Roblox pose math: notes title="Roblox Rigging and Importing reference" section="FBX GLB Export 3D Importer and Intake"
- Retargeting math (scale, conjugation, rest-pose, Mixamo) and 5 creature rig families: notes title="Roblox Rigging and Importing reference" section="Retargeting and Creature Rig Families"
- Custom weapon Motor6D rigs, ArmorFit, RigidConstraint sockets, and layered clothing cages: notes title="Roblox Rigging and Importing reference" section="Custom Weapon Rigs Accessories and Layered Clothing"
- Dynamic Heads, FaceControls 50 FACS channels, 17 Marketplace poses, and FBX custom properties: notes title="Roblox Rigging and Importing reference" section="Dynamic Heads and Facial Animation"
- Starter Skeleton Library and Rig Templates: notes title="Roblox Rigging and Importing reference" section="Starter Skeleton Library and Rig Templates"
