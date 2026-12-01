---
title: Roblox Animation Craft reference
---

<!-- tldr:start -->
Roblox animation authoring and craft reference covering Studio Clip/Curve Editor, Moon Animator and publishing, game principles/silhouettes/timing charts, R15 locomotion numbers, blind-panel fixes and swordsman run key poses, combat craft, swing biomechanics, 60-degree blade grip/wrist limits, pre-pronation and spin moves, code/spec authoring, creature craft, mocap/Mixamo licensing, and the 60 Hz quality standard and 6-gate review checklist.
<!-- tldr:end -->

## Clip Editor Curves Moon Animator and Publishing

### Studio Clip Editor and Curve Editor
- Open via `Avatar > Clip Editor` on a Workspace rig with ONLY `AssemblyRootPart` anchored (`Model.PrimaryPart` does not set it), `Part1` names matching the live rig, and weapon attached via `Motor6D` (`RightHand -> Handle`, `RightGrip` destroyed). Default grid is `30 fps`; `Right-click > Add Keyframe Here` inserts at click time, not the scrubber.
- **6-step workflow:** Plan (`5–15 min`) -> Block in `Constant` (key all tracks per pose) -> Breakdowns -> Spline (overlap: hips lead, chest `+1` f, hand `2–4` f) -> Polish -> Review at `1x`, `0.25x`, and `60 Hz`. Duplicate key 0 to the last frame for seamless loops and put seam easing on the 2nd-to-last key.
- **Curve Editor:** Converting `KeyframeSequence` -> `CurveAnimation` is permanent for custom `KeyframeSequence` tools. Set `Gear > Default Rotation Type` to **Quaternions** before converting—once converted to Euler Angles it cannot convert back to Quaternions. `Optimize Keyframes` deletes default/identity tracks (breaks intentional rest overrides—key `0.1 deg` off rest) and can soften 2-frame holds.
- **Editor IK (`Manage IK`):** Always bakes to FK per key (drifts between keys—key every `2–4` frames on contacts or use runtime `IKControl`). R15 elbows have no built-in editor hinge limit; keep them pure `Rx` (`3–146 deg`).
- **Animation Events:** Add `KeyframeMarker`s via `Gear > Show Animation Events`. Keep `End` named keyframe only for default character animation replacements.
- **Moon Animator 2 & Blender bridges:** Use legitimate Creator Store Moon Animator 2 only (pirated local plugins are an account risk). Moon CFrame/camera tracks do not export to `AnimationClip` assets, and custom easings bake dense keys (thin before shipping). Open-source Blender Animations live bridge runs on localhost port `31337`; always rewrite legacy `Cubic` -> `CubicV2`, split `> 120 deg` turns, and match rest poses.

### Publishing, Ownership, and Preloading
- `⋯ > Save` writes a local `KeyframeSequence` into `ServerStorage.RBX_ANIMSAVES` (archive `.rbxm` externally and purge `RBX_ANIMSAVES` so places stay under `~1M` instances). Never ship `RegisterKeyframeSequence` temporary IDs.
- `⋯ > Publish to Roblox` -> select the owning **Group** as Creator -> store `rbxassetid://<id>` as data (`<Clip>Id`, `<Clip>UpperId`, `ClipId_*`). Publish ALL clips on a rig together (never mix Animator and Lua fallback on one rig). Bulk uploads use Open Cloud Assets API (`.rbxm`/`.rbxmx` from `SerializationService`).
- Preload with `ContentProvider:PreloadAsync(anims)` + `Animator:LoadAnimation` on kit equip (eliminates `~5 s` first-cast lag), and verify `track.Length > 0` with 2 players on a live server.

## Principles Posing Silhouettes and Timing Charts

### Game Principles and Posing Pillars
- **Game trade-off:** Buy readability with pose contrast, silhouettes, and VFX rather than slow film anticipation. Core pillars: line of action (`C`/`S` curve), balance (CoM over support, contrapposto), asymmetry (QA flags mirrored arms `r > 0.9` over `0.4 s`), negative space (weapon and off-hand outside torso), and silhouette contrast between consecutive keys.
- **Gameplay camera check:** Default camera sits `10–20` studs behind/above (bystanders `30–60` studs). Test flat-color/`Highlight` silhouettes zoomed out to `~100 px` tall from behind, 3/4 behind, and side. Tilt horizontal cuts `10–20 deg` diagonally so they read from behind.
- **R15 box-rig workarounds (1.6x = `~9` studs, upper arm `1.48`, forearm `1.29`, hip `~3.5`):** No clavicle (keep overheads brief, lean torso back, never translate limbs `> 0.05` studs); no forearm twist bone (share roll with shoulder); twist through waist; keep hands `>= 1.2` studs from shoulder on wind-up and `>= 1.4` studs out on follow-through; head yaw `<= 40 deg` relative to chest (avoids head corner hitting shoulder); root drop `>= -1.0` stud (scale 1).

### Timing, Spacing, and Frame Charts (30 FPS)
- `Keyframe.Time` stores seconds (rounded to `1 ms`; `1 f = 0.033 s`, `3 f = 0.100 s`, `6 f = 0.200 s`, `15 f = 0.500 s`).
- **`CubicV2` 6-frame spacing:** `In (u^3)`: `0, 0.5, 3.7, 12.5, 29.6, 57.9, 100%`; `Out (1-(1-u)^3)`: `0, 42.1, 70.4, 87.5, 96.3, 99.5, 100%`; `InOut`: `0, 1.9, 14.8, 50, 85.2, 98.1, 100%`. Peak speed is **`3x` average**—check against joint speed caps (`2,200–2,600 deg/s`). Use `In` leaving wind-up, `Out` leaving strike (`Hit` at peak speed), `Linear` on `0.035–0.045 s` strikes, and dense PCHIP->Linear (`0.3 deg` / `1.2 rad/s` tol) for complex arcs.
- **Reference frame charts (`30 fps`):**
  - Light attack (`18–24 f`): `1 f` input reaction, `2–5 f` windup (`In`), `1–3 f` strike, `2–3 f` moving contact hold (`Hit`), `3–5 f` follow-through (`Out`), `4–10 f` recovery (`ComboWindow ~70%` recovery).
  - Heavy attack (`40–55 f`): `6–16 f` windup (incl. held coil), `2–4 f` strike, `3–5 f` contact, `6–8 f` follow-through, `15–25 f` recovery. Reactable PvP startup `>= 8 f` (`~0.25 s`).
  - Enemy telegraph `>= 0.45 s` (bosses `>= 0.5 s`, dodge i-frames `0.40 s`); dash `0.30 s` (`+45%` lean at `0.045 s`, `+18%` overshoot at `0.255 s`); jump `0.42 s`; land only after `> 0.3 s` airborne (`2–4 f` compress, `4–8 f` recover); idles `4 s` loop, fidgets after `10 s` then `16–26 s`; weapon-rig idle `8 s`.
- **`AdjustSpeed` scaling:** Scales markers, fades, and angular speeds proportionally (release clips never `< 0.6x`; enemy clips never `< 1x` except stagger `0.5x`; scaled enemy walks `0.85 / sqrt(scale)`). Balance tie-in: ability damage floor `max(0.45 * cooldown, 1.2 * animLen)`.

## Locomotion Run Cycles Idles and Blind Panels

### Scale-1 R15 Locomotion Reference Numbers (30 FPS)
- Default `WalkSpeed = 16` (`7.3` leg-lengths/s on `2.19`-stud hip height) is a **run** (`~8 f/step`), not a walk. No-slide foot travel = `WalkSpeed / 30` studs/frame (`0.533` @ 16, `0.867` @ 26).
- **Walk:** `12 f/step`, `5.5 studs/s` (`AdjustSpeed(WalkSpeed / 5.5)`), `4.4`-stud stride, `55%` stance, bob `0.23`, pelvis yaw `+-7 deg`, chest `+-11 deg`, shoulder `-24/+26 deg`.
- **Run:** `8 f/step`, `16 studs/s`, `8.53`-stud stride, `26%` stance, bob `0.36`, `~15 deg` lean, elbows `72–92 deg`.
- **Sprint:** `6 f/step`, `26 studs/s`, `10.4`-stud stride, `22%` stance, `~24 deg` lean, shoulder `-55/+65 deg`, elbows `85–100 deg`.
- **Jump (`35 f`):** takeoff `f5`, `16 f` airborne (`8 f` apex), `3 f` absorb (`~80 deg` knees), `2 f` hold, recover `~13 f`.
- Block-rig overlap caps: swing-foot lift `0.3–0.45` studs (`> 0.45` jams shin), **pelvis pitch `<= 8 deg`** (lean with chest, not pelvis), stance travel `stride * stance < 2.6` studs.

### Blind-Panel Lessons and Idle Breathing
- **Walk (`5.7 -> 8.7`):** Uneven `12 f/step` timing: Contact `f0`, Down `f2` (flat hold), Passing `f6`, Up `f10` (flat hold + heel peel)—rises `8 f`, falls `4 f` (no sine bob). Shift hips `~0.2` studs + `5 deg` hip drop over support foot, and **roll chest TOWARD swing side** (wrong sign doubled head sway `0.48 -> 0.78`; right sign cut to `0.11`; keep head lateral `<` pelvis lateral).
- **Run (`5.3 -> 9.0`) & Sprint (`7.7 -> 9.0`):** Add `3` flight frames (`>= 0.3` studs both feet clear + heel kick); widen chest counter-yaw to `+-20 deg` (plus counter-roll `~sin(pitch) * yaw`); open elbows behind (`55–60 deg`) and close in front (`92–105 deg`). Port working Run arm extremes (`-70/+66` shoulder, `62/95` elbows) to Sprint.
- **Jump (`7.0 -> 8.3`):** Arms lead push-off by `1 f` (`f2` back -> `f5` forward-up); keep air arms forward/outside knees (bent `45–55 deg` elbows drop panel `8.3 -> 7.3`); hold pelvis up until contact; add `1–4 deg` L/R asymmetry.
- **Idle & secondary motion:** `4–5 s` loop (inhale:exhale `40:60`, waist `1–3 deg` or stylized `8 deg` breath, shoulders `1–2 deg`, neck `< 1 deg`, hip shift `0.05–0.25` studs); key arms in torso space weakly coupled (`0.2`) so hands trail; no dead holds (`< 4 deg/s` all joints `> 0.3 s`); fidgets after `10 s` then `16–26 s` non-repeating. Desync crowds (`0.9–1.1x` speed, random phase). For local flaws port a working fix; for global silhouette flaws re-author after 2 stalled rounds; always use a **3-reviewer median** (single reviewers swing `1.5–2.3` pts).

### Worked Scale-1 R15 Swordsman Run (`0.5 s`, 8 Linear Keys @ `0.0625 s`, `GroundSpeed = 10`)
Keys `0..3` (`CFrame.Angles(rx, ry, rz)` deg; Keys `4..7` mirror L/R negating torso/head/leg `ry`/`rz`, while keeping sword arm non-mirrored swaying `-34..-46 rx`):
- `LowerTorso (+py)`: K0 `-8, 7, 0 (-0.032)` | K1 `-8, 4.9, 2.1 (-0.193)` | K2 `-8, 0, 3 (-0.281)` | K3 `-8, -4.9, 2.1 (-0.006)`
- `UpperTorso`: K0 `-29.5, -10.8, 0` | K1 `-32, -11.3, -1.4` | K2 `-34.5, -5.2, -2` | K3 `-32, 3.9, -1.4`
- `Head`: K0 `30.5, 5, 0` | K1 `33, 3.5, 0` | K2 `35.5, 0, 0` | K3 `33, -3.5, 0`
- `RUpperLeg / RLowerLeg / RFoot`: K0 `(38,0,-3)/(-26)/(6,0,3)` | K1 `(32.8,0,-3)/(-52)/(27.2,0,3)` | K2 `(10.2,0,-3)/(-46)/(43.8,0,3)` | K3 `(-18,0,-3)/(-26)/(22,0,3)`
- `LUpperLeg / LLowerLeg / LFoot`: K0 `(-24,0,3)/(-58)/(-15,0,-3)` | K1 `(-2,0,3)/(-88)/(3,0,-3)` | K2 `(34,0,3)/(-102)/(54,0,-3)` | K3 `(46,0,3)/(-50)/(16,0,-3)`
- `LUpperArm / LLowerArm / LHand`: K0 `(42.2,-6,-12)/(94.6)/(-8,0,0)` -> K3 `(-4.5,-6,-12)/(77.4)/(-8,0,0)`
- `RUpperArm / RLowerArm / RHand`: K0 `(-46.3,10,20)/(25.6)/(-30,0,0)` -> K3 `(-37.7,10,20)/(20.7)/(-30,0,0)`

## Combat Craft Biomechanics Grip and Swings

### Biomechanics, Grip, and Wrist Limits
- **Kinetic chain (empirical -> 30 fps):** Pelvis leads trunk (`18–40 ms` / `+1 f`), trunk leads elbow (`55–65 ms` / `+2 f`), `35–60 deg` hip-shoulder separation at wind-up peak (`~4 f` pre-contact) dropping to `10–15 deg` at contact; forearm pronation peaks at/after contact; wrist cocks radial in wind-up and snaps ulnar in last `2 f`; sword elbow extends last `~6 f` (not locked at contact); off-elbow stays quiet.
- **Two grip/hand conventions (pick one per project and lock it):**
  - *60-deg handshake grip (scale-1 R15):* Handle blade `+Y`, true edge `-Z`, `RightGripAttachment` at `(0, -0.162, 0)` ori `(-90, 0, 0)`, **`Tool.Grip = CFrame.Angles(math.rad(30), 0, 0)`** (or `+45 deg` edge-lead roll: `CFrame.fromEulerAnglesYXZ(math.rad(30), math.rad(-45), 0)`). Wrist solver limits: flex/ext **`65/60 deg`**, radial/ulnar **`20/38 deg`**, pronation/supination **`80/85 deg`** -> blade sits **`25–75 deg`** off forearm on thumb side.
  - *Hand-space convention (1.6x R15, 9.5-stud blade, 20% = 1.9-stud pommel):* Blade hand `-Z`, edge `-X`, wrist bake clamp **`70 / 30 / 85 deg`** (flex/dev/twist; QA `75 / 40 / 95`). Build hand orientation via `z = -dir.Unit`, `x = -(edge - z * edge:Dot(z)).Unit`, `CFrame.fromMatrix(Vector3.zero, x, z:Cross(x), z)`.
- **Arm twist & pre-pronation:** Measure roll as intrinsic angular velocity about the bone's long axis (never swing-twist decomposition). Enforce **0 in-swing roll reversals** and `<= 25 deg/f` outside contact: pronate early in slow wind-up/hang, remove redundant strike keys between hang and contact, spread `~120 deg` blade flips over `2` frames, and show the **flat of the blade** to the raised 3/4 camera at `Hit`.

### Swing Craft, Off-Hand, Pommels, and Spins
- **Phases & combo timings:** `rest -> wind-up -> coil (In) -> strike (Out, dense 0.035–0.045 s, Hit) -> follow-through -> settle (InOut) -> rest`. Production hit times / min gaps: Sword `0.20 / 0.20 / 0.217 / 0.367 s` (`0.42`), Katana `0.217 / 0.217 / 0.20 / 0.383 s` (`0.42`), Staff `0.40 / 0.38 / 0.62 s` (`0.60`), Heavy `0.42 / 0.38 / 0.74 s` (`0.70`).
- **1H off-hand anchors (1.6x chest frame, lags chest 2 f @ 60 Hz):** Guard `(-0.7, -0.7, -1.9)`, counter-swing `(-3.5, 0.05, 0.85)`, chamber `(-1.95, -1.75, 0.25)`, cast `(-0.85, 0.45, -2.75)`. Two-handed off-hand sits `1.15` studs below R hand (`0.42` at scale 1) rolled `180 deg`; release grip whenever holding buries the arm.
- **Anti-clipping rules:** Flat wind-up before sprint->thrust; insert a front "chop" key between overhead and floor drive (avoids `~180 deg` back-flip); halve root yaw in `0.1 s` flurries; for long pommels use 1H overheads/drives, push hand `0.3–0.45` studs further out, and end on rest (fixed `22/22` clips); check staffs at `120 Hz` on both ends.
- **Spins & flips:** Key `LowerTorso` Root **every frame** (sparse `360 deg` collapses via shortest-arc interpolation) and disable `Humanoid.AutoRotate` until `Stopped`. Accelerate multi-spins (`8, 7, 6 f/turn`); keep hips over pivot foot; backflips must drift backward (`~18 f` flight at `~4` studs, somersault `8 -> 24 -> 3 deg/f`) and export `end_offset_studs` so code shifts HRP on clip end.
- **Combat plumbing:** Publish `<Clip>Upper` (legs weight 0) for moving attacks; keep Carry at `Action` matching swing end pose (fades back last `0.22 s`); runtime hit-stop only (`30–60 ms` light, `80–150 ms` heavy/finisher); server hits at `marker - 0.06 s` from exported data.

## Code Authoring Spec Moves Creatures and Mocap

### Authoring Clips in Code and Spec-Driven Moves
- Build `KeyframeSequence`s parent-before-child (`Keyframe:AddPose`, `Pose:AddSubPose`); `Weight > 0` = key, `Weight = 0` = placeholder; top-level `HumanoidRootPart` always `Weight = 0` (travel on `LowerTorso`, scaled `x1.6` for body-scaled rigs, unscaled for `Model:ScaleTo`); limbs rotation-only (`<= 0.05` studs); attach `KeyframeMarker`s to existing keyframes; ban reserved move names (`Attack`, `Origin`, `FX`, `LocalCast`, `Moves`, `ItemRig`).
- Spec format (`scale 1`, floor `-3.19`, R shoulder `(0.97, 0.85, 0)`): `{ name, len, sp=0.1, lag={neck=0.035, waist=0.015, larm=0.05}, keys={{ t, e, d, mk, sp, root, waist, neck, R={hand,dir,edge?}, L="grip"|{hand}, feet }} }`. Coordinate-descent arm solver bounds `sx[-110,215] sy[-120,120] sz[-70,170] e[0,150] wx/wy[-75,75]`; analytic leg IK holds planted feet `<= 0.04` studs.
- Thinning tolerances (verified at `60 Hz` against Animator rotvec model): body `0.75 deg` (hips `0.5 deg`) / `0.03` studs (feet `0.05` planted / `0.12` air); lossless buffer `0.03 deg` / `0.002` studs; weapon hinges `0.004 rad` / `0.003` units (`<= 0.5 s` gap); spec baker `5 deg` / `0.09` studs. Preserve first/last keys, `+-1 f` of markers, and split `> 120 deg` segments.

### Animating Creatures and Monsters
- Communicate weight through timing ratios (long anticipation/recovery, fast strike, whole-body settle + `Step` VFX), never slow playback (`< 1x` forbidden except `0.5x` stagger). Scaled enemies walk at `0.85 / sqrt(scale)`; scale shared root translations by `enemyHeight / refHeight`.
- Gait & family rules: Quadrupeds use 4-beat walk, 2-beat diagonal trot, 3-beat canter, 4-beat gallop (key digitigrade hock opposite knee); Flyers run wing flap as a separate additive/partial loop; Crawlers use alternating tripods + level body; Floaters hover `1–4` studs (`1–3 s` bob) with client-spun orbits. Lock facing at telegraph (`>= 0.45 s` regular, `>= 0.5 s` boss); speed follow-through (`1 / 0.7`) after last blow rather than whole clip.

### Capture, Mocap Cleanup, and Licensing
- **Studio capture:** `Live Animation Creator` (`.mp4`/`.mov`, 1 person, full body, `< 15 s`, stable tripod) and `Face Capture` (`<= 60 s` to `FaceControls`). Best for idles/emotes/blocking; weak for fast combat/props.
- **5-pass mocap cleanup:** (1) Fix `>= 30 deg/f` flips; (2) Quaternion/rotvec Gaussian filter (`sigma 0.8–2 f` fast / `3–4 f` slow, protecting `90 ms` around markers); (3) Lock foot plants with IK and ground-fit; (4) Thin (`0.75 deg` / `0.03` studs, `< 120 deg` segments); (5) Game retime (cut player wind-up to `2–6 f`, add `2–4 f` moving hold + `Hit`, exaggerate hips/spine `20–50%`, lengthen enemy telegraphs `>= 0.45 s`). Zero limb translations (`> 0.05` studs).
- **Licensing:** **Mixamo** (Adobe) is royalty-free for personal/commercial games, but **forbids** raw redistribution (asset packs, Creator Store free models, UGC avatar meshes). **CMU Mocap DB** original BVH/ASF-AMC is free for commercial games (no direct resale), but 3rd-party FBX conversions (e.g. 4TU = CC BY-NC 4.0) add non-commercial restrictions—convert original sources yourself. Always log source, license snapshot, date, and group asset ID.

## Animation Quality Standard and Review Gates

### 60 Hz Quality Standard and Scoring Formula
Evaluated at `60 Hz` in `HumanoidRootPart` space on real `Animator:StepAnimations(1/60)` (not offline slerp):
- **Score:** `max(0, 100 - sum(weight * clamp(severity, 0, 1)))`. Ship bar: **`>= 80` with `0` criticals** (audit baseline of raw clips: `93%` bad, median `31/100`).
- **Critical blockers (auto-fail):**
  - `arm_in_body` (`w=20`): arm capsule (`r = 0.85 * halfW`) penetrates `94%` torso / `86%` head box `> 0.6` studs AND `>= 0.05 s` over `0.45` studs (flag `> 0.15`).
  - `pops` (`w=12`): any arm/hand turn **`> 50 deg/f`** (`3,000 deg/s`); general pop `>= 30 deg/f` and `3x` neighbors (`+-2 f`) or accel `> 300,000 deg/s^2`.
  - `elbow_inverted` (`w=10/8`): hyperextension **`> 15 deg`** (flag `> 8 deg`); sideways `|Z| > 20 deg` (`w=6/5`).
  - `elbow_flip` (`w=10/8`): swivel jump **`> 70 deg/f`** (flag `> 30 deg/f` when bent `> 40 deg` and `> 0.45` studs off line).
  - `rest_flash` (`w=8`): both arm joints `<= 8 deg` from rest between `>= 40 deg` poses within `0.2 s`.
  - `max_key_segment >= 120 deg`.
- **Key non-critical metrics:** `blade_through_body` (`w=8`, `> 0.25` studs for `> 0.05 s` on `r=0.12` 9.5-stud blade), `wrist_range` (`w=8/5`, QA `75/40/95 deg` vs bake `70/30/85`), `dead_offhand` (`w=8`, `< 45 deg/s` for `> 35%` of hard-moving time), `wrist_snap` (`w=6/4`, `> 30 deg/f`), `shoulder_range` (`w=6/5`, `> 48 deg` behind frontal plane high / `> 62 deg` low), `hand_path_corners` (`w=5`, `> 50 deg` turn or `> 75%` speed delta at `> 12 studs/s`), `linear_spans` (`w=4`, `>= 3` spans `> 0.12 s` / `> 20 deg`), `exit_snap` (`w=4`, `> 75 deg` from idle), `entry_snap` (`w=3`, `> 90 deg`), `chicken_wing` (`w=4/3`, elbow `> 0.55` above shoulder for `>= 0.15 s`), `joint_offset` (`w=4`, `> 0.05` studs), `dead_hold` (`w=3`, `< 4 deg/s` all joints `> 0.3 s`).
- **Sustained angular speed caps (deg/s outside active frames):** `LowerTorso 1500`, `UpperTorso 1100`, `Head 1000`, `UpperArm 2400`, `LowerArm 2600`, `Hand 2200`.

### 6-Gate Pre-Ship Review Checklist
Inspect in context (real rig/weapon/priority) from player (`10–20` studs behind), bystander (`30–60` studs side), and target front at `1x`, `0.25x`, and `60 Hz`:
1. **Gameplay:** `Hit` matches server `marker - 0.06 s`; markers fire once (not duplicated by `Upper` copy); cancel windows + buffer work; enemy telegraphs `>= 0.45 s` (`>= 0.5 s` boss); seamless loop at `60 Hz`.
2. **Readability:** Input-frame motion; `~100 px` silhouette reads from behind; distinct wind-ups; synced trails/VFX.
3. **Craft:** Mixed `CubicV2` easing (`In` wind-up, `Out` strike); `2–4 f` contact moving hold + `4–8 f` settle; kinetic chain `1 f/link`; no twinning (`r > 0.9`); active off-hand.
4. **Technical safety:** Score `>= 80`, `0` criticals in real `Animator`; model-vs-Animator `< 3 deg`; no legacy `Cubic`; GLB 180-deg fix applied; carry == swing end.
5. **Shippable:** Lowest working priority; group-published IDs (`0` `RegisterKeyframeSequence`); `PreloadAsync`; verified live with 2 players (`Length > 0`); `<= 2,500` inst/folder & `<= 200k` chars script `Source`.
6. **Polish:** Secondary overlap, desynced crowd breathing, runtime hit-stop/shake.

## 60 FPS Combat Frame Data and Snappy-Weighty Knob

### Unified Snappy-to-Weighty Knob (`w`) and 60 FPS Timing Matrix

Dial character feel continuously along `w` in `[0, 1]` (`0` = snappy battlegrounds, `1` = weighty heavy combat; all frame counts at **`60 fps`**):

- **Interpolation rules:** `anticipation = lerp(3, 14, w)` f, extreme hold `lerp(0, 6, w)` f, `recovery = lerp(12, 26, w)` f, `overshoot = lerp(12%, 4%, w)`, `overlap = base * (1 + w)`, `exaggeration = lerp(1.5, 1.1, w)`, `fadeTime = lerp(0.05, 0.18, w)` s, light hitstop `lerp(5, 4, w)` f, heavy hitstop `lerp(11, 8, w)` f (weighty weapons sell mass via drag/follow-through rather than overlong freezes).
- **60 fps Snappy (`w = 0`) vs Weighty (`w = 1`) baselines:**
  - **Idle:** `90–150` vs `180–300` f (`3–5 s` human rest breathing); vertical bob `0.06–0.12` vs `0.03–0.06` studs; arm lag `4–8` vs `10–20` f.
  - **Walk / Run / Sprint:** Walk `40–48` vs `56–64` f (`±25–35°` vs `±20–28°` legs); Run `26–30` vs `32–40` f (lean `-12..-20°` vs `-6..-12°`); Sprint `20–24` (`-35°`) vs `26–32` (`-20°`) f.
  - **Dash (front / side / back):** `18–28 / 14–20 / 18–24` f vs `26–36 / 20–28 / 24–32` f (side dash physics `~32 studs/s × 0.25 s ≈ 8` studs; front `45–50 studs/s`, flattened `LookVector.Y`).
  - **M1 hits 1–3:** Antic `3–5`, strike `2`, active `2–3`, hold `3–4`, rec `10–16` (`20–30` f total; contact-to-contact `18–24` f) vs antic `10–16 (+2–4 hold)`, strike `3–4`, rec `18–28` (`38–55` f; contact-to-contact `30–40` f).
  - **M1 4th finisher:** `45–60` f (antic `8–12 + 2–3 hold`, hitstop `8–14` f) vs `65–95` f (antic `18–28 + 4–8 hold`, hitstop `6–10` f).
  - **Sword light / heavy:** `30–40` / `50–70` f (blade lag `1–2` f) vs `48–70` / `90–140` f (blade lag `2–4` f); peak arc speed at `60–70%` of swing, horizontal follow-through `30–60°` past center, combo window opens at `~70%` recovery.
  - **Hit reaction:** Zero anticipation, snap `1–3` vs `2–4` f, settle `8–14` vs `14–24` f.
  - **Polish limits:** Overlap chain `torso +1, arm +2, hand/weapon +3, head +2–4` f (`2x` for weighty); max static hold `6` vs `10` f (drift `1–3°` vs `0.5–1.5°`); peak strike `30–45°/f` (1 smear allowed) vs `12–25°/f`.

### Empirical Fighting & Action Game Anchors (60 FPS)

- **Jump & multi-hit floors:** Under Roblox default physics (`Gravity = 196.2`, `JumpPower = 50`), jump apex lands at **`~15` f** (`0.255 s`, `16` f for `JumpHeight = 7.2`) with `~31` f flat airtime—use **`0` f** pre-jump anticipation so movement stays responsive. Multi-hit combos need **`>= 16` f** between hits at `60 fps` to read cleanly without per-hit VFX/SFX separation.
- **Fighting-game frame benchmarks:** SF6 Ryu (`5LP 4/3/7` hitstop `9`, `5MP 6/4/11` hitstop `11`, `5HP 10/5/18` hitstop `13`, Drive Impact `26/2/35` hitstop `25`, Drive Parry `1` f startup); GGST Attack Levels `Lv0–Lv4` hitstop `11/12/13/14/15` f, hitstun `12/14/16/19/21` f (counter hits add `11/21/31` f freeze + slow); Tekken 8 jab `i10`, launchers `i14–17`; DBFZ Vanish `7+9 / 3 / 23`.
- **Hitstop & Sakurai shake:** Freeze **both** attacker and victim (`Capcom L/M/H 8/12/16 f`, `Smash 0.65*dmg + 6` capped at `30 f`), vibrate the victim (`30%` on attacker: horizontal grounded, vertical airborne, scaled up with camera distance, hurtboxes stationary), or use **hit-drag** (`10–25%` speed for `2–4` f) on heavy blades. Because server `AdjustSpeed(0)` replicates inconsistently, broadcast `hitstop(attacker, victim, frames)` and pause tracks locally on every client—never freeze on the exact last keyframe (keep `>= 1` trailing frame).
- **Action-game craft transfers:** **Guilty Gear Xrd** zero-interpolation stepped `Constant` keys on 2s/3s + `±3–8°` off-axis asymmetry translate directly to anime R6 strikes; **Sekiro** uses a `12` f (`0.2 s`) deflect decaying to `4/0` f on spam with crisp `2–3` f alternating deflect snaps; **Elden Ring** delayed wind-ups (`20–40` f subtle drift) stay fair only when weapon silhouette stays unambiguous; **God of War** separates partial vs complete cancel windows and adds `10–15°` recoil on weapon catches; **Sifu** hand-keys `2–3` f (`3–6°`) strike recoil after `Hit`; **Hi-Fi Rush** aligns combo contacts to a BPM grid (`120 BPM = 30` f) while exempting jumps/dashes/parries; **Absolver** alternates mirrored orthodox/southpaw stances for seamless combo variety.

## R6 Combat Move Craft Weapon Grips and Reference QA

### Camera Readability Math and R6 Gait/Aim/Lean Rules

- **Camera readability math (`FOV = 70°` @ 1080p):** `64 px/stud` at `12` studs, `51 px/stud` at `15` studs, `39 px/stud` at `20` studs (`5°` on a `2`-stud limb is only `~9 px` at `15` studs). Separate adjacent key poses by **`>= 30°`** on the primary limb, keep limbs `20–30°` clear of the torso, and commit **`>= 25–30°`** torso twist at contact so rear gameplay cameras read every move.
- **R6 gait, aim, and lean rules:** Rigid-leg R6 walk bob inverts human gait (lowest at contact `py = -k * 2 * (1 - cos phi)` with `k = 0.6–1.0`, highest at passing `+0.02..+0.06`), and `WalkSpeed = 16` requires accepting **`40–60%`** foot slide. Pick one of 3 R6 run archetypes: straight-arm pump (`<= ±70°`), trailing ninja sprint (`arms x -60..-90`, `torso x -25..-35`), or brawler jog (`arms x +20..+40`). On horizontal punches (`x ≈ 90°`), set **`arm_z ≈ torso_y`** to keep the fist on centerline across torso twist; under torso lean, compensate **`arm_x = desired_world - torso_x`**. Never delay a counter-rotating head with overlap (causes whip-snap), key spins at least every `90–120°`, and re-solve R6 planted-foot locks per frame so fast 2-frame strikes do not drag the stance foot. For R15 translation, split spine twist/lean `40% LowerTorso / 60% UpperTorso` (hips lead `1–2` f).

### Battlegrounds Weapon Grips and Reference-Clip QA Loop

- **Roblox battlegrounds & weapon patterns:** Attach throwing/hand-swapping weapons with a `ToolGrip` `Motor6D` on **`Torso`/`UpperTorso`** -> `BodyAttach` (`RequireHandle = false`, played at `Action` priority to override `toolnone`); use hand attachment only for hand-locked weapons. Share identical wind-up keys through pull-back peak for readable feints (e.g., M2 feints), use `±3°` 2-frame `Constant` jitter for `~1 s` guard-break "shaky block" stuns, and stage two-beat/timed-flash counters with `~10` f (`167 ms`) held cocked silhouettes before `2–3` f impact frames.
- **Reference-clip QA loop:** Sample `~24` frames into a `60 fps` timing sheet (`clip_frame * 60 / clip_fps`), decompose phases and camera yaw before authoring, inspect matching front-3/4, side, and rear views, and iterate `3–8` rounds strictly in priority order: **`silhouette > contact timing > twist/lunge commitment > details`** (always checking floor penetration, foot skate, self-intersection, missing `Hit` markers, loop seams, and excusing intentional `Hit`-frame smears).
