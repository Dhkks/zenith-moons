---
title: Roblox Rigging and Importing reference
---

<!-- tldr:start -->
Roblox rigging and importing reference covering measured R15 anatomy and attachments, StarterCharacter and HipHeight math, Blender armature/bone-roll conventions (-Y front, +Z up, X right), 4-influence LBS weight painting, FBX vs GLB export and 3D Importer presets, Blender-to-Roblox quaternion/pose conversion, retargeting and 5 creature rig families, custom weapon Motor6D rigs, ArmorFit and layered clothing cages (WrapLayer/WrapTarget), and Dynamic Heads/FACS (FaceControls).
<!-- tldr:end -->

## R15 Anatomy StarterCharacter and Scaling

### Measured R15 Baseline and Joint Geometry
- Blocky R15 baseline (`Players:CreateHumanoidModelFromDescriptionAsync`, scale `1`): `15` body parts + `HumanoidRootPart` (`2x2x1` at `(0,0,0)`). Stored part positions differ from jointed runtime positions by up to `0.19` studs (`~5.2` stored vs **`~5.5` jointed height**, head top `+2.27`, soles `-3.19`, `HipHeight = 2.192`). At `1.6x` body scale: `~9` studs tall, hip `~3.5` studs.
- All `15` `*RigAttachment`s have **zero rotation** (`+X` swings limbs forward / leans torso back, `+Y` turns left, `+Z` swings right / tilts torso left). The **only rotated default attachment** is `Left/RightGripAttachment` (`0, -0.158, 0`, rotated `-90 deg` about `X`).
- Slanted upper-arm geometry: shoulder-to-elbow inset is `0.501` studs, making true upper-arm bone length `sqrt(0.501^2 + 0.774^2) = 0.922` studs (not vertical `0.774`). Elbow-to-wrist `0.807` (at `1.6x`: `1.48` & `1.29`); hip-to-knee `0.920`, knee-to-ankle `1.009`, ankle-to-sole `~0.26`.
- Default R15 avatars spawn with **`15` `AnimationConstraint`s and `0` `Motor6D`s**—always check both (`FindFirstChildWhichIsA("AnimationConstraint") or FindFirstChildWhichIsA("Motor6D")`). Poses bind to **part names** (`LowerTorso`, never `Root` joint); root motion goes on `LowerTorso`, never `HumanoidRootPart`.
- Imported R15 Avatar Body spec: `15` watertight `<Part>_Geo` meshes; skeleton `Root > HumanoidRootNode > LowerTorso > UpperTorso > Head` (**never add a `Neck` bone**—breaks standard R15 clips); `_Att` attachment meshes (`RightGrip_Att` at `(90, 0, 0)` in I-pose); optional Advanced R15 up to `37` bones (`HumanoidRigDescription` + `DigitsRigDescription`); tri budgets: Head `4,000`, Torso `1,750`, each limb `1,248`, total **`10,742`**; bounds `[1x4x0.5, 8x10x4]` studs.

### `StarterCharacter`, `HipHeight`, and Scaling Rules
- Stay R15 for player characters whenever possible (`HumanoidDescription` or welded armor preserves catalog clothes/emotes). Non-R15 `StarterCharacter` requires `Model` named `StarterCharacter` in `StarterPlayer`, `Humanoid` + explicit `Animator`, `HumanoidRootPart` as `PrimaryPart`, zero anchored parts, visual parts non-colliding, and a custom `Animate` `LocalScript` in `StarterCharacterScripts`.
- For dynamic character swaps, set `Players.CharacterAutoLoads = false` and assign `player.Character = char` **before** parenting to `workspace` (do not swap `StarterCharacter` at runtime).
- `HipHeight` places root center at `HipHeight + HRP.Size.Y / 2` above ground. Compute from lowest oriented part box corner:
```lua
local ext = math.abs(cf.RightVector.Y) * half.X + math.abs(cf.UpVector.Y) * half.Y + math.abs(cf.LookVector.Y) * half.Z
lowest = math.min(lowest, cf.Position.Y - ext)
local hipHeight = (hrp.Position.Y - hrp.Size.Y / 2) - lowest
```
- **Scaling distinction:** `Humanoid` body scale `NumberValue`s (`BodyHeightScale`, etc.) keep `Model:GetScale() == 1`, so `Animator` applies clip root translations **literally** (bake at game scale). `Model:ScaleTo(k)` multiplies clip root translations by `Model:GetScale()`.

## Blender Armature Bone Roll and Skinning

### Scene, Axis Chain, and Bone Roll
- Blender scene: Unit System `None` (or Metric `1.0`), **`1 Blender unit = 1 stud`** at final in-game height, Degrees, **`30 fps`**, `+Z` up, character facing **`-Y`** (character right `-X`, left `+X`).
- Measured GLB axis chain: Blender (`-Y` front, `+Z` up) -> glTF `+Y Up` `(x, z, -y)` -> Roblox 3D Importer rotates `180 deg` about Y -> net map **`Blender (x, y, z) -> Roblox (-x, z, y)`** (`LookVector = -Z`, `+Y` up, `+X` right). Pass `YawFix = 0` explicitly. Quaternion map: `(w, x, y, z) -> (w, -x, z, y)` (proper rotation, det `+1`).
- Roll convention: Blender bone `+Y` runs head->tail; `edit_bone.align_roll(vec)` aims **`+Z`**. Align local **`+X = character right` (`(-1, 0, 0)`)** for vertical bones; sideways bones (`|y.x| > 0.8`, wings/T-pose arms) use `+X = forward (-Y)` on left and `backward (+Y)` on right so `+X` flaps both tips up.
- Naming & pose rules: mirror requires separator (`Left`/`Right`, `.L/.R`, `_L/_R`, `L_/R_`—not `ArmL`); unique ASCII names (no `.001`); never match mesh name to bone name (triggers rest-zeroing `Motor6D` conversion; suffix meshes `<Part>_Geo`). Never key bone scale (`Pose.CFrame`/`Bone.Transform` ignore scale). Disconnect translating bones (`Hips`/`LowerTorso`); bake constraints/drivers/B-Bones on export.
- **Calibration clip (10-minute test):** Frame `0` rest; Frame `10` `RightUpperArm +90 deg X` (must raise forward toward `LookVector`); Frame `20` `UpperTorso +30 deg Y` (must turn left).

### 4-Influence Linear Blend Skinning
- Roblox skinned meshes import as one `MeshPart` + `Bone` tree using **linear blend skinning** (no dual-quaternion skinning, no body shape-key correctives). Weights cannot be edited in Studio.
- Hard limits: **4 influences/vertex**, **0 influences on `Root`**, normalized to `1.0`, **`<= 20,000` tris/mesh**, no zero-weight vertices (spikes left at rest). House bone budgets: `40` regulars, `60` bosses; drop weights `< 4%` after normalizing.
- **Blender traps:** Turn **off** `Preserve Volume` on the Armature modifier (dual-quaternion hides elbow collapse/candy-wrapper twist). Run `Weights > Clean` (`0.01`), `Weights > Limit Total` (`4`), and `Weights > Normalize All` (`Lock Active` off) before export so viewport matches Roblox. Paint while scrubbing a range-of-motion (ROM) action covering every joint extreme.
- Scripted multi-island skinning (stylized armor/creatures): rigid islands bind `1.0` to one bone (use for swarm units too); organic shells use inverse-distance segment weights `1 / (d + 0.05)^4`, top 4, drop `< 4%`, normalize.
- Joint deformation without correctives: `3` edge loops per bending joint (elbow pivot slightly back, knee slightly front); split forearm twist across `1–2` twist bones driven by Copy Rotation Y (`0.33` / `0.66`) and baked on export (drive in Lua if runtime IK moves the hand); optional clavicle and half-angle knee/elbow cap helper bones.

## FBX GLB Export 3D Importer and Intake

### GLB vs FBX Export Settings
- **Use GLB** for props, script-rigged weapons, and multi-action creature rigs: `export_format='GLB'`, `use_selection=True`, `export_yup=True`, `export_apply=False` (apply geometry modifiers manually), Vertex Color `Active`, `Use Rest Position = on`, `export_skins=True`, `export_all_influences=False` (max 4), `export_animations=True`, `export_animation_mode='ACTIONS'`, `export_anim_single_armature=True`, `export_reset_pose_bones=True`, `export_force_sampling=True`, `export_frame_step=1`, **`export_optimize_animation_size=False`** (`True` strips constant channels so lower-priority tracks bleed through), `export_anim_slide_to_zero=True`. Clear active action and zero pose bones before export.
- **GLB partial-clip fix:** Forced sampling writes every bone into every action; strip unowned bone channels/samplers from the GLB JSON chunk or export via custom JSON/Studio builder.
- **Use FBX** for Marketplace avatars, layered clothing, dynamic heads, and single-clip Animation Editor imports: `Path Mode = Copy` + `Embed Textures = on`, **`Apply Scalings = FBX Unit Scale`** (never stack `0.01` scale -> 100x bug), `Forward: Z Forward, Up: Y Up`, `Add Leaf Bones = off`, `Only Deform Bones = on`, `Bake Animation` with `Simplify = 0` and `Key All Bones = on`, `NLA Strips`/`All Actions`/`Force Start/End Keying = off`, `Custom Properties = on` (dynamic heads).

### 3D Importer Presets and Intake Pipeline
- Key settings (`1 stud = 0.28 m`—meter assets import `~3.6x` wrong if `Scale Unit = Studs`): `Upload to Roblox = off` while iterating, `Merge Meshes = off`, `Use Imported Pivot = on`, `Keep Zero Influence Bones = on` when preserving `RigidConstraint` sockets or unweighted family bones, `Uses Cage = on` for `_InnerCage`/`_OuterCage`, `Rig Type` = `R15` / `Custom` / `No Rig`, `Animation Offset = 0` for dynamic heads.
- **Open Cloud upload trap:** Meshes imported via Open Cloud + `InsertService:LoadAsset` arrive with rotated `PivotOffset`—reset `part.PivotOffset = CFrame.new()` before measuring or pivoting. For runtime MeshPart creation use `AssetService:CreateMeshPartAsync(Content.fromUri(id), { CollisionFidelity = ..., RenderFidelity = ... })` (`CollisionFidelity` is immutable afterward).
- **Idempotent Studio intake (`prepare`):** Scan top-level `workspace:GetChildren()` by expected part/bone names (never `Selection` or `FindFirstChild("Scene")`); create invisible non-colliding `HumanoidRootPart` (`YawFix = 0` for `-Y` GLBs); collect `Motor6D.Part1` parts first and weld ONLY unjointed parts (`WeldConstraint`); reuse single `AnimationController` + `Animator`; snap `KeyframeMarker`s within `1e-3 s` to existing keyframes; rename/move clips out of `ServerStorage.RBX_ANIMSAVES.Scene` and archive unused copies.

### Blender-to-Roblox Pose Math
- World-aligned `Motor6D`/`AnimationConstraint` rigs: evaluate `scene.frame_set(f)` (never read `matrix_basis`), compute `Q_bone = rot(pose_bone.matrix) * rot(bone.matrix_local)^-1`, `Transform = Q_parent^-1 * Q_child`, map quaternion `(w, x, y, z) -> (w, -x, z, y)` and build in Luau via `CFrame.new(px, py, pz, -qx, qz, qy, qw)`.
- `Bone` rigs: `rel = parent.matrix_local^-1 * child.matrix_local`, `local = (parent_pose.matrix * rel)^-1 * child_pose.matrix` (already in bone space; scale translations only). Keep arm translations `<= 0.05` studs (rotation-only on limbs) and top-level root pose `Weight = 0`.

## Retargeting and Creature Rig Families

### Retargeting Four Rig Differences
1. **Proportions only:** Copy rotations directly; scale root translation by `enemyHeight / refHeight` (or hip-height ratio); fix hand/foot contacts via runtime `IKControl` or offline IK re-solve. Scale walk playback rate by `0.85 / sqrt(scale)` (do not force clip rate when strides disagree `2–4x`).
2. **Joint frame / roll mismatch (same rest):** Conjugate rotation and translation by frame difference `R`:
```lua
local rot = R:Inverse() * (cf - cf.Position) * R
local pos = R:VectorToObjectSpace(cf.Position)
if pose.Name == rootPose then pos *= posScale end
pose.CFrame = CFrame.new(pos) * rot
```
   For GLB 180-deg Y import bugs (`C = CFrame.Angles(0, math.pi, 0)`): non-root `P' = Rest^-1 * C * Rest * P * C`, root `P' = P * C` (self-inverse).
3. **Rest-pose difference:** Delta retargeting leaves rest error (`40 deg` arm offset between A-pose and T-pose). For absolute retargeting: `Motor6D` `Tt = C0t^-1 * C0s * Ts * C1s^-1 * C1t`; `Bone` `Tt = Bt^-1 * Rp^-1 * Bs * Ts * Rc` (or pose target into source's rest once and pre-multiply that offset every frame).
4. **Hierarchy / naming (Mixamo -> R15):** Use an explicit map table (never substring match—`LeftArm` hits `LeftArmTwist`): `Hips -> LowerTorso` (root translation), `Spine + Spine1 + Spine2 -> UpperTorso` (multiply parent-to-child), `Neck + Head -> Head`, `LeftShoulder + LeftArm -> LeftUpperArm`, `LeftForeArm -> LeftLowerArm`, `LeftHand -> LeftHand`, `LeftUpLeg/Leg/Foot(+ToeBase) -> LeftUpperLeg/LowerLeg/Foot`. Splitting 1 spine into 3 uses bottom-heavy weights `0.40 / 0.35 / 0.25`. QA: drop limb translations `> 0.05` studs; keep end frame within `75 deg` and start frame within `90 deg` of idle.

### Five Shared Creature Rig Families
Standardize enemy skeletons into 5 families (`12` shared clips/family: Idle, Walk, Run, Spawn, Taunt, HitFront/Left/Right, Stagger, Stun, Knockup, Death; unique attacks only) to halve clip count (`~300 -> ~150`):
- **Biped (`12` studs ref, `16` core + `<= 10` extra):** `Root > LowerTorso > UpperTorso > [Neck(opt) >] Head [> Jaw, HeadProp]`, R15 arms/legs + `Weapon`/`ShieldL`/`Back`/`Cape1..3`/`Tail1..2`, A-pose `40 deg` down (note: adding `Neck` breaks strict R15 compatibility).
- **Quadruped (`8` studs, `26` bones):** `Root > Hips > Spine > Chest > (Neck > Head > Jaw, Ears/Horns; LegFrontL/R1..2 > FootFront)` + 3-segment digitigrade hind legs `LegBackL/R1..3 > FootBack` + `Tail1..3`, standing square.
- **Flyer (`5` studs, `<= 28` bones):** `Root > Body > (Neck > Head > Jaw; WingL/R1..3 fore; WingL/R4..5 hind; Abdomen..2 > Tail/Sting; Legs)`, wings flat. Author wing flap as a separate partial-body layer.
- **Crawler (`7` studs, `<= 24` bones):** `Root > Body > (Head > Jaw/Mandibles; L/R1..3_1..3 legs; Shell; Tail1..2)`. Keep unused middle legs unweighted for 4-legged variants (`Keep Zero Influence Bones = on`).
- **Floater (`7` studs, hover `1–4` studs, `<= 22` bones):** `Root > Core > (Head/Mask > Jaw; ArmL/R1..2 > Hand; Shroud1..3; TL/TR1..3; Orbit1..3; Rotor; PropL/R)`, arms `30 deg` down. Strip spinning rotors/orbits from clips and drive procedurally.
- Shared rules: `AnimationController` + `Animator`, invisible non-colliding `HumanoidRootPart` at hips, `RigidConstraint` props, `<= 40` bones regular / `<= 60` boss, texel density `~20 px/stud`, markers (`Tele`, `Hit`, `Proj`, `Summon`, `MoveStart`/`MoveEnd`, `Step`, `FX_*`) exported to server tables (`>= 0.45 s` telegraph, `>= 0.5 s` bosses).

## Custom Weapon Rigs Accessories and Layered Clothing

### Custom Weapon and Prop Rigs
- Five patterns: (1) Keyed hinge Design rig (`Handle` root + world-aligned `Motor6D` per moving piece + `AnimationController`/`Animator`); (2) Continuous spin/orbit driven in `PreSimulation` (`Motor6D.Transform` or `Weld.C0`—never both clip and code on one joint); (3) Held weapon `SwordMotor` replacing `Tool`'s `RightGrip` `Weld`; (4) Static-mesh boss (`Motor6D`s driven client-side); (5) World props (`Anim_<name>` + `AnimPivot` + local `AnimAxis`).
- Replacing `RightGrip` on equip (must also watch `hand.ChildAdded` because `Tool` recreates `RightGrip` on equip; disconnect on unequip):
```lua
local m = Instance.new("Motor6D")
m.Name = "SwordMotor"; m.Part0 = hand; m.Part1 = handle
m.C0 = rightGripAttachment.CFrame; m.C1 = tool.Grip; m.Parent = hand
```
- Hand-space convention: blade along hand `-Z` (`LookVector`), edge `-X`, grip `0.19 * handWidth` below hand center on Y (default `28%` from pommel unless `GripExact = true`; scythes `1.1` studs from butt, shaft `-Z`, head `+Y`). Weld static details and hanging weapon chains with `WeldConstraint` (no physics chains on held tools). Keep weapon hinge clips `< 80` instances (`0.12–0.19 s` spacing; thinned `0.004 rad` / `0.003` units, max `0.5 s` gap).

### Animation-Safe Armor and Bone Sockets
- Never modify `Motor6D`, `AnimationConstraint`, or `Humanoid` scales when equipping armor. Weld non-physical pieces (`Anchored=false, Massless=true, CanCollide/CanQuery/CanTouch=false`) into `Character.Armor` and refit on `BodyHeightScale`/`UpperTorso` resize using per-axis ratio `k = body.Size / REF[body.Name]`: `piece.Size = template.Size * k`, `Weld.C0 = CFrame.new(offset * k) * CFrame.Angles(rad(rot))` (author pieces aligned to part axes to avoid shear).
- Copy `body.LocalTransparencyModifier` to welded armor every frame in `RunService.PreRender` so first-person zoom fades armor cleanly. Target `0` rest-pose intrusions, `<= 3,300` tris/mesh, `15,000–20,000` tris/full set.
- **Skinned rig sockets:** `Weld` cannot connect to a `Bone`—use `RigidConstraint` with `Attachment0 = bone` and `Attachment1 = propAttachment` (enable `Keep Zero Influence Bones` on import). Disable `rc.Enabled` to drop/detach props at runtime.

### Layered Clothing Cages (`WrapLayer` and `WrapTarget`)
- Requires `1` `MeshPart` (`<= 4,000` tris, watertight, quads preferred, `<= 8x8x8` studs around attachment, textures `<= 2048x2048`), R15 skinning (`<= 4` influences, no root weight), `<Name>_InnerCage` and `<Name>_OuterCage` (`Uses Cage = on` in importer; adjust outer only; **never delete cage vertices or edit cage UVs**), and `>= 1` attachment (`BodyFrontAttachment` tops, `WaistCenterAttachment` bottoms).
- `WrapLayer.AutoSkin`: `Disabled` (default; unskinned garments freeze), `EnabledPreserve` (fills missing weights, keeps authored), `EnabledOverride` (replaces all weights from cage). Stack via `WrapLayer.Order` (lower = closer to body). Non-R15 creatures do not support layered clothing.
- Authoring limits for clothed avatars: keep arm raises `< ~150 deg` with elbows slightly out, avoid full splits/extreme torso twists, and test on puffy jackets/robes in Play mode.

## Dynamic Heads and Facial Animation

### `FaceControls` Hierarchy and API
- Dynamic Heads skin `Head_Geo` to face bones parented under root face joint `DynamicHead` (child of R15 `Head`). On import, Studio generates `FaceControls` (`50` base numeric FACS channels `0..1` covering brows, eyes, mouth/lips, cheeks/nose, tongue; sides are the **character's** left/right), hides face joints, and blocks direct facial `Bone` access.
- **`FaceControls` properties do not replicate** when written directly from scripts. Drive facial animation via `AnimationTrack` (`NumberPose` in `KeyframeSequence` or `FloatCurve` inside a `FaceControls` folder in `CurveAnimation`—keys only face channels so it layers cleanly over body clips) or update procedurally on every client (rule of thumb blink: every `2–6 s`, close `0.06 s`, open `0.1 s`).

### Blender FACS Setup and Marketplace Validation
- Budget **`< 50` face joints** (`Head > DynamicHead`, horizontal `LeftEye`/`RightEye`, `8` eyelid bones, jaw/lips/brows/cheeks/tongue). Optional `_Con` control rig baked on export. Max `4` influences/vertex with Auto Normalize; weight lower eye corners for cheek raises.
- Timeline: **Frame `0` = Neutral**; Frames `1..N` = one base FACS pose per frame (never duplicate a FACS pose name across two frames); later frames = corrective combinations (**at most 3** base names joined by `_`, e.g. `Funneler_JawDrop_Pucker`). Key Location + Rotation on all face joints on every pose frame.
- `17` Marketplace-required base poses: `LeftEyeClosed`, `RightEyeClosed`, `EyesLookDown`, `JawDrop`, `Pucker`, `Left/RightLipCornerPuller`, `ChinRaiser`, `ChinRaiserUpperLip`, `Left/RightCheekRaiser`, `Left/RightInnerBrowRaiser`, `Left/RightLipCornerDown`, `Left/RightLowerLipDepressor`.
- String Custom Properties on `Head_Geo`: `RootFaceJoint = "DynamicHead"`, `Frame0 = "Neutral"`, `Frame1 = ...`. Export **FBX** with `Custom Properties = on`, `Add Leaf Bones = off`, `Animation = on`, `NLA Strips`/`All Actions`/`Force Start/End Keyframes = off`. Import with **`Animation Offset = 0`** so Frame 0 neutral is preserved.
- Marketplace checks: outer cage marks `3` landmarks (left eye, right eye, mouth on 2nd vertex loop); passes `5` pose tests (L/R blink, mouth open, happy, sad); `Plastic` material, `Transparency = 0`, `VertexColor = 1,1,1`, separate eyebrow/eyelash accessories.
- Non-FACS creatures/stylized faces: use Decal/`TextureID` swaps, a `Jaw` hinge bone/Motor6D pivoted in front/below the ear (not mouth corners; roar `40–60 deg`, rigid teeth), or welded neon eye parts.

## Starter Skeleton Library and Rig Templates

Nine starter armature templates (`.fbx` / `.glb` for Roblox 3D Importer, `.blend` for editing) cover standard humanoids, creatures, and articulated weapons:

| Rig Template | Bones | Target Archetype & Key Joints |
|---|---|---|
| `R6_Blocky` | 7 | Classic 6-part body with exact R6 part names |
| `R15_Blocky` | 16 | Exact R15 part names (`UpperTorso`, `LeftUpperArm`, `RightFoot`, etc.) so 3D Importer builds a `Humanoid` |
| `Quadruped_Wolf` | 26 | Dogs, wolves, horses, mounts: digitigrade hind legs, tail, jaw, ears |
| `Bird_Winged` | 19 | Birds, dragons, bats: 3-bone wings, tail fan |
| `Spider_8Leg` | 30 | Spiders, crabs, mechs: 8 three-bone legs suited for procedural IK |
| `Serpent_Chain` | 16 | Snakes, worms, eels, tentacles: 12-bone spine chain |
| `Weapon_Sword` | 6 | Swords with hinged or bending blade |
| `Weapon_Bow` | 9 | Bending limbs, string halves, `StringPull` bone carrying the arrow |
| `Weapon_Flail` | 8 | Flails, chains, whips: 6 links between `Handle` and `Head` |

### Construction & Blender Export Conventions
- **Scale & units:** `1 Blender unit = 1 stud`. Apply object/armature scale (`Ctrl+A`) before export so every bone has scale `(1, 1, 1)` and rotation `(0, 0, 0)` in the bind pose; set Roblox 3D Importer file dimensions to **Studs**.
- **Facing & handedness:** Characters face `-Y` in Blender (imports as Roblox forward `-Z`) with left along `+X`. Modeling facing `+Y` makes every walk cycle move backwards.
- **Roots:** Characters use a meshless `HumanoidRootPart` (R6/R15) or `RootPart` bone placed at world origin `(0, 0, 0)`. Weapons use `Handle` as root and grip so the model drops directly into a `Tool` (if replacing the weapon mesh, move the mesh to align the grip—do not move the `Handle` bone).
- **Rigid boxes vs skinned meshes:** Starter rigs weight each box 100% to one bone for zero stretching. Swapping boxes for one continuous mesh enters skinned-mesh territory (Roblox supports up to **4 bone influences per vertex**).
- **Bones vs `Motor6D`:** 3D Importer creates `Bone` instances inside `MeshPart`s (best for smooth skinned creatures). Tools, ragdolls, per-limb hitboxes, and equipment generally need separate parts connected by `Motor6D`s. Do not mix `Bone` and `Motor6D` on the same limb.
- **One animation per import file:** Roblox 3D Importer reads one animation track per exported file; export walk, run, and attack clips separately from the same rig.

### Runtime Cost & Common Import Mistakes
- **Chain and multi-leg budgets:** Drive 12-bone serpent spines and 6-link flails procedurally on the client (replicate only the root for 50+ creatures). Eight 3-bone spider legs = 8 IK solves per creature; throttle or swap to canned clips at distance on mobile.
- **Renaming R15 bones:** Breaks automatic `Humanoid` assembly and makes catalog animations fail silently.
- **Flipped bone roll symmetry:** Causes mirrored animations to bend the opposite knee/elbow backwards; verify left/right roll symmetry before animating.
- **Anchoring errors:** Only anchor the root part for static display; unanchor for moving creatures, and never animate weapon bones from the server (play on the owning client and replicate state).
- **Test-import verification:** Always run a test import in Studio and record working 3D Importer settings (`RigType`, file dimensions, scale) before building a clip library on top of a new rig.
