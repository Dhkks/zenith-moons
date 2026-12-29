---
title: Roblox Animation Pipelines reference
---

<!-- tldr:start -->
Roblox production animation pipelines reference covering the Lua KeyframePlayer and PoseDriver weapon rig player (<=0.084 deg Animator parity, ~22 us/rig), v2 binary clip buffer format (smallest-three 6-byte quats, greedy thinning), KSB baked clip stubs and .rbxm archiving (2.36M -> 955k instances), 13-stage 24x36 Viterbi Arm IK baker, 22-metric 60 Hz Arm QA scorer, self-inverse GLB enemy 180-deg axis fix, offline and runtime ground fitting, 3-point Weapon Design Rig builder, and safe sliced Studio tooling.
<!-- tldr:end -->

## Lua Keyframe Player and Weapon Rig Player

### Why Lua Playback Exists (The `RegisterKeyframeSequence` Trap)
- `KeyframeSequenceProvider:RegisterKeyframeSequence(ks)` works in Studio Edit and Play Solo but **silently fails in live servers** (`Play()` returns no error, `track.Length == 0`, rig stays frozen, markers never fire). Defenses: lint-ban `RegisterKeyframeSequence` in shipped scripts, add a live tripwire (`if not IsStudio() then task.delay(3, warn if Length <= 0)`), and test on a published private server. Published `<Clip>Id` attributes always take precedence; publish ALL clips on a rig or NONE.

### `KeyframePlayer` Internals and Measured Parity
- Measured accuracy vs `Animator:StepAnimations`: 10 R15 clips `<= 0.084 deg`, 60 baked enemy clips `<= 0.056 deg / 0.002 studs` (3 exact-180 deg exceptions), 5-track blend `0.04 deg`, markers `319/319`. CPU cost: **`~22 us`/frame** per 25-bone rig (`39–60 us` largest boss).
- Parses `Pose.Weight > 0` as keys (top-level pose ignored, bound by pose name), storing rotation vectors (`axis * angle`). Dispatches **quaternion nlerp** ONLY when every `Keyframe` in the sequence (including marker-only keyframes) is evenly spaced (`1e-4 s`) AND all keys are `Linear`; otherwise precomputes closest-pair **rotation-vector blend** across `{a, flip(a)} x {b, flip(b)}`.
- Track semantics: float32 time stepping (`f32(max(t,0) + f32(dt*speed))`), linear weight fades, natural one-shot end holds last pose + `0.3 s` fade, `Stop(fade)` keeps advancing time while fading, events queued and flushed via `task.spawn` after joint writes.
- Priority mixer: ranks `Core = -1` lowest, distributes `rem = 1` top-down (`S <= rem -> w`, else `w * rem / min(S, 1)`), writes `Transform` on `Motor6D`/`AnimationConstraint`/`Bone` inside one `PreSimulation` loop (Edit: `Heartbeat`). `Compose(model, basePose, scratch)` overlays `Action+` tracks onto a procedural base.
- LOD (re-tiered every `15` frames, frustum checked every `3` frames, distance subtracts `1.5 * FXHeight`): local/bosses `1x`, `< 60` `1x`, `<= 150` `1/2`, `<= 300` `1/4`, `> 300` or off-screen advances time + markers only.
- Batched local-char replication (`<= 24` ops/frame): sends speed immediately if `>= 6%` delta or sign flip (else `0.25 s` throttle), weight max `4/s`, latency compensation `start + (now - sentTime) * speed`.

### `PoseDriver` (Weapon Rig Player)
- Binds poses by **`parentPoseName .. "\0" .. poseName`** against `Part0.Name .. "\0" .. Part1.Name` (disambiguates duplicate part names; requires `Weight = 0` `Handle` root and nested poses for chained hinges). Verified `<= 0.001 rad` across `80` rigs.
- Differences from `KeyframePlayer`: per-joint even-spacing check (`1 ms`), `Stop(fade)` freezes time, dual cache (weak per-instance + content key `FXModule|clipName|kfCount|lastTime`), avoids `Constant`/`Elastic`/`Bounce` easing (reversed in `PoseDriver`). LOD: own/`< 40` `1x`, `<= 120` `1/3`, `<= 300` `1/10`, `> 300` `1/30`. Edit test: `PoseDriver.SetManual(rig, true)` + `Step(rig, 0)` + `Step(rig, 1.7)`.

## Binary Clip Buffers Stubs and Instance Budgets

### v2 Binary Clip Buffer Format (Little-Endian `buffer`)
- Header: `u8 version=2`, `f32 length`, **`u8 loop` (byte 5)**, **`u8 priority` (byte 6, `Value % 256`)** — fixed offsets let servers patch loop/priority from stubs without re-encoding — `u16 nTimes` (`<= 16,384`, 14-bit index) + `f32[nTimes]`, `u16 nEvents` (`f32 t, u8 kind, str name, str value`), `u16 nJoints`.
- Per joint: `str jointName`, `u8 flags` (`1`=nlerp, `2`=animated offset, `4`=per-key ease, `8`=constant offset), `u16 nKeys`, optional `f32 S` (`max |comp|` -> precision `S / 32767` studs) + optional `i16[3]` constant offset, then `nKeys` records of `u16 (timeIndex | (droppedComp << 14))` + `i16[3]` smallest-three quaternion (+ optional `i16[3]` offset / `u8 ease`).
- **Smallest-three quaternion (`6` bytes vs `36`-byte matrix, `~0.003 deg` resolution):** Negate `q` so largest component is positive, store its index (`0..3`) in top 2 bits of `u16`, quantize remaining 3 as `round(c * 32767 / sqrt(0.5))` (`Q3 = 46340.95`). Decode recovers `d = sqrt(max(0, 1 - a^2 - b^2 - c^2))`, normalizes, and canonicalizes `w >= 0`.
- Ease codes `0..12` resolve legacy `Cubic` reversal at encode time. Greedy forward thinning (`0.03 deg / 0.002 studs`, max run `48` keys) merges only `Linear` runs without crossing hemisphere/rotvec flips and verifies dropped keys AND midpoints. Example: `1 s` 3-KF 1-joint clip = **`77` bytes** vs `17` instances. Send raw `buffer` over remotes (base64 adds `+33%`).

### Baked Clip Stubs, Archiving, and Cutting a Million Instances
- **Stub anatomy:** Clone `KeyframeSequence` keeping metadata, tags, attributes, and ONLY observable keyframes (`first`, `last`, named keyframes, marker keyframes) with markers (zero `Pose`s), storing base64 v2 buffer in attribute `KSB` (plus `KSBaked`, `KSOff`, `KSArc`).
- **Validation gate:** Sample original vs decoded stub at `30 Hz` (`clamp(ceil(len*30), 10, 240)` + 2 past end); reject if `max(angleDeg, posStuds * 100) > 0.25`.
- **Safe archiving pattern:** Serialize original `KeyframeSequence` via `SerializationService:SerializeInstancesAsync({ks})` + `EncodingService:Base64Encode` (verify `<roblox!` header, pace any `HttpService` calls at `0.13 s` to stay under `500 req/min`), read back -> deserialize -> verify -> ONLY THEN destroy original. Never store in-place backup folders inside the place; restore stubs before hand-editing or A/B diffs.
- **Measured instance-cut order (2.36M -> 955k -> ~420k):** (1) Measure folders (`735k` ref models, `642k` `RBX_ANIMSAVES`, `323k` enemy clips in `ReplicatedStorage`); (2) Archive unused `.rbxm` externally; (3) Ban in-place backups (`1.07M` deleted); (4) Delete dead copies (`207k` duplicated enemy model folders); (5) Thin keys; (6) Bake `KSB` stubs (`ReplicatedStorage 392k -> 107k`, `ServerStorage 1.96M -> 420k`, weapon clips `108k -> 69k`); (7) Stream enemy buffers on demand (`19–235 KB`/kit, `~1.6 MB` roster, `0.23 s` build). Audit all `:GetPoses()`/`:IsA("Pose")` callers first.

## Arm IK Baker Internals

### 13-Stage Deterministic Arm Re-Solver (`60 Hz`, HRP Space, 1.6x R15)
Preserves body keys (optionally thinned), keyframe times, markers, and clip length while re-solving all 6 arm joints:
1. **Sample & Importance (`imp` in `0..1`):** Sample using the offline Animator rotation-vector model (baseline `0.25`; markers `exp(-0.5 * ((t - mk)/0.07)^2)`; fast cuts `tipSpeed > 18 studs/s`; holds `0.8` when `< 4 studs/s` for `>= 0.15 s`; de-weight snap frames `> 25 deg/f` & `3x` neighbors or grip jump `> 0.45` studs).
2. **Target shaping:** Add chest-turn drag (`0..3` frames at `150..500 deg/s` scaled by `1 - imp`); push targets out of `94%` torso/head boxes (margins `UpperTorso 1.2`, `LowerTorso 0.95`, `Head 1.3`, vertical exit `2.5x` cost, blade-through-body exit `+6`); rotate blade `10..70 deg` around 8 orthogonal axes to clear torso (`1 - 0.7*imp`); detect two-handed holds (L hand `<= 1.3` studs from hilt `-2.2..+0.6` for `>= 0.15 s`).
3. **Candidate grid & exact 2-bone IK:** Evaluate **`24` hand rolls (`15 deg`) x `36` elbow swivels (`10 deg`) = `864` candidates/frame** with slanted pure-hinge `Rx(theta)` (`[0.06, 2.55]` rad) and swing-twist wrist clamp (**flex `70`, dev `30`, twist `85 deg`**).
4. **Unary + Viterbi DP transition costs:** Score blade direction/miss (`imp`), roll, wrist excess `(ex/12)^2` + comfort, chest-frame pole preference, elbow end stops (`< 0.18` / `> 2.35 rad`), arm capsule penetration `220 * penMul * (depth - 0.08)^2`, behind-back, and chicken wing. Viterbi transition penalizes `dSwivel > 25 deg` (`+30`), `dRoll > 50 deg` (`+20`), clamped wrist delta, and elbow travel (`0.15` studs).
5. **Continuous refinement & off-hand:** Unwrap roll/swivel -> Gaussian `sigma = 1` -> re-solve -> continuous wrist-twist unwrapping (smoothstep `> 60 deg` jumps). Solve L arm after R arm blending hilt target (`1.15` studs below R hand, `180 deg` roll), pushed original L hand, and context anchors (`guard`, `counter-swing`, `chamber`, `cast` when dead `< 45 deg/s` or buried `> 0.55` studs); release hilt if two-handed buries arm `> 0.45`.
6. **Smoothing, flip guard, key fitting, body thin, & repair rounds:** Hemisphere-aligned Gaussian (`sigma 0.8` blade / `3.5` free) -> dense flip guard (`> 45 deg/f` smoothstepped over `+-4..12` frames) -> shared-time arm key fit (`shoulder 1.0`, `elbow 1.2`, `wrist 1.5 deg * tolScale`, max span `0.4 s`, `< 120 deg`, `Linear -> CubicV2 InOut/Out/In`, snap `+-3 f`) -> body thin v2 (`0.75 deg`, hips `0.5 deg`, `0.03` studs, planted foot `<= 0.05` studs) -> exact instance budget check (`<= 15% + 30`, kit `<= 2,500`; always force mid-key on `> 120 deg`) -> up to `4` whole-solve repair rounds (L1 `11x` collision, L2 wider push, L3 cut importance / release hilt).
7. **Fingerprint safety:** Writer refuses install if instance/keyframe/pose counts or weighted component checksum drifted since dump (`|csum - csum0| > 0.002 * poses + 0.01`).

## Arm QA Metrics and Bulk Clip Repair

### 22-Metric 60 Hz Arm QA Scorer
Evaluated in HRP space on **real `Animator:StepAnimations(1/60)`** (deliberate gap: baker clamps wrists `70/30/85 deg`, QA flags `75/40/95 deg`). `Score = max(0, 100 - sum(weight * clamp(sev, 0, 1)))` (`bad = score < 70 or any critical`):
- **Criticals:** `arm_in_body` (`w=20`, `> 0.6` studs AND `>= 0.05 s > 0.45`), `pops` (`w=12`, arm/hand `> 50 deg/f`; general `>= 30 deg/f` & `3x` neighbors or accel `> 300k deg/s^2`), `R/L_elbow_inverted` (`w=10/8`, `> 15 deg`; flag `> 8`), `R/L_elbow_flip` (`w=10/8`, `> 70 deg/f`; flag `> 30`), `rest_flash` (`w=8`, upper `<= 8 deg` & fore `<= 16 deg` between `> 40 deg` poses within `0.2 s`).
- **Weighted flags:** `blade_through_body` (`w=8`, `> 0.25` for `> 0.05 s`), `R/L_wrist_range` (`w=8/5`, `75/40/95`), `dead_offhand` (`w=8`, `> 35%` dead), `R/L_wrist_snap` (`w=6/4`, `> 30 deg/f`), `R/L_elbow_sideways` (`w=6/5`, `|Z| > 20 deg`), `R/L_shoulder_range` (`w=6/5`, `> 48` high / `> 62` low), `hand_path_corners` (`w=5`, `> 50 deg` or `> 75%` speed delta `> 12 studs/s`), `R/L_chicken_wing` (`w=4/3`, `> 0.55` above shoulder `>= 0.15 s`), `R/L_joint_offset` (`w=4/4`, `> 0.05` studs), `frozen_arm_spin` (`w=4`), `mirrored_arms` (`w=4`, `r > 0.9`), `exit_snap` (`w=4`, `> 75 deg`), `entry_snap` (`w=3`, `> 90 deg`), `dead_hold` (`w=3`, `< 4 deg/s > 0.3 s`), `linear_spans` (`w=4`, `>= 3` spans `> 0.12 s` / `> 20 deg`). Reported-only: LDLJ smoothness, kinetic chain (`+35 ms`/link), overspeed caps (`LT 1500, UT 1100, Head 1000, UA 2400, LA 2600, Hand 2200 deg/s`).

### Install Gates, Scale-Out Lessons, and R15 Export QA
- **Install gate:** `model_vs_animator_maxdeg < 3 deg` (`loaded == true`), `0` criticals, `after >= before + 15`, blade fidelity `dev_mean <= 15 deg` (`<= 35 deg` on backlog polish) / `dev_max <= 60 deg`, `max_key_segment < 120 deg`. Never bake an already-`ProBaked` clip; keep before-dumps for rollback; leave user-authored `~90`-score clips untouched.
- **Scale-out lesson (hundreds of clips from median `31` -> `80.0–97.4`, `0` criticals):** Running ~18 multi-threaded bakers froze Studio for 25 min—cap offline numeric workers to `<= 2` single-threaded processes (`OMP/OPENBLAS/MKL_NUM_THREADS=1`), keep Studio calls `< 1.5 s` (`<= 2` writes / `<= 4` plays), and never use `--all` when kits contain appended shared moves without local clips.
- **Scripted R15 `.rbxmx` export QA gates:** `foot_slide_studs < 0.02`, `lowest_body_point_studs > -0.05`, `ik_unreachable_max_studs == 0`, `wrist.blade_err_max_deg < 5`, `body_overlap.body_max_studs < 0.05`, `body_overlap.blade_max_studs < 0.05`, `motor6d_fk_check_max_err_studs == 0`. Author hand targets in torso space so hip drops do not lift hands above shoulders; `.rbxmx` is the lowest-risk import path (exact `KeyframeSequence` + markers).

## Enemy Import Axis Fix and Ground Fitting

### Self-Inverse GLB Enemy 180-Degree Axis Fix
- Root cause in Studio 3D Importer on skinned GLB rigs (proven across `343/348` clips in `20` kits): bind pose converts only at root (`Rest_root = C * R_g`, `Rest_nonroot = R_g`, `C = CFrame.Angles(0, math.pi, 0)`), while every imported `Pose` was conjugated as `Rest^-1 * C * A * C` (`2–19` studs error, mirrored front-to-back) AND the Root pose was placed at keyframe top level where Animator ignores it.
- **Exact self-inverse fix** (applying twice = identity; cuts error to `0.01–0.08` studs):
  - Non-root bone: `P_correct = Rest:Inverse() * C * Rest * P * C`
  - Root bone: `P_correct = P * C`
  - Wrap top-level poses under a `Weight = 0` placeholder Pose named after the BasePart holding the Root bone (`Keyframe > <RootPart>(w=0) > Root > ...`) and normalize prop-layer paths.
- Auto-detect & stamp `AxisFix = "fixed" | "wrapped"` (on KF1, fix root iff `angleOf(P * C) < angleOf(P)`; else compare summed non-root pose angles before vs after by `> 5 deg`). On `Turn*` clips where server `AlignOrientation` owns turning, strip Y-yaw from Root poses (`yaw = atan2(-lv.X, -lv.Z); p.CFrame = CFrame.Angles(0, -yaw, 0) * p.CFrame`) and stamp `RootYawStripped = true`.
- **Enemy import intake:** Author in Blender facing `-Y` (`YawFix = 0`), keep model untouched after 3D Import, identify by bone/part content (never `FindFirstChild("Scene")`), run `Prepare` (AABB + Root ground `HumanoidRootPart`, `WeldConstraint`, `AnimationController+Animator`, `AlphaMode = Transparency` on wing cards, loop/priority + snapped markers), move clips OUT of enemy models into per-enemy folders (`-207k` copies), apply Axis Fix, then Ground Fit and Stub.

### Offline and Runtime Ground Fitting Pipeline
- **Offline fitter (flat floor target `ground + 0.08` studs):** Classifies joints by lowercase name (`root`, `core`, `head` limit `55 deg`, `limb` limit `125 deg`; tests all 8 OBB corners of non-invisible parts). Solves moments in strict time order (lifting core -> folding chains root-first if lying else far-joint-first with 12-step bisection -> relaxing unneeded folds `0.9`/frame -> draping down limbs up to `80 deg` at `260 deg/s` -> residual root lift), inserts moments at worst dips (`<= 12` rounds), smooths `correction = fitted * original^-1` with Gaussian `sigma = 0.06 s`, and writes back sparsely. Fixed 18 deaths (`-9.37 -> >= 0`) and 205 clips (`-7.79 -> -0.17`). Skip intentional ground-slams/vanish clips.
- **Runtime clamp (slopes & raised visible floors, `46–90 us`/enemy/frame, 0 allocs):** Active only for reacting/dying enemies within `320` studs: `5x5` ray grid (`3x3` on skinned Bone rigs), least-squares plane (`<= 40 deg`), tilt lying body by death progress, lift `max(0, 0.06 - clearance)` instantly and settle at `<= 6 studs/s`. Also fix template `HipHeight`s and tag visible floors (`EnemyFloor`).

## Weapon Design Rig Builder and Studio Tooling

### 3-Point Weapon Design Rig Builder
- **Route 1 (GLB with 3-point reference frame):** Embed `RbxRefA (0,-0.48,0)`, `RbxRefB (0,-0.2875,0)`, `RbxRefC (0.037,-0.48,0)` to recover exact orthonormal basis (`rot = basis(A,B,C) * basis(MA,MB,MC)^-1`, `sc = |B-A| / |MB-MA|`, `W(v) = A + rot:VectorToWorldSpace((v - MA) * sc)`), immune to importer pivot/re-centering/180Y rotation. Destroy ref parts and ALL importer joints/welds first (leftover welds freeze `Motor6D`s).
- Build `Handle` (`PrimaryPart`, anchored in storage only, `Scale` attr, `BladeFrame` Attachment); set all other parts unanchored, `Massless=true, CanCollide/CanTouch/CanQuery=false`; create world-aligned `Motor6D` per hinge (`C0 = handle.CFrame:ToObjectSpace(J)`, `C1 = part.CFrame:ToObjectSpace(J)` -> identity rest `Transform`); weld details and hanging chains (`CH`) rigidly via `WeldConstraint`. Build `Idle` (`8 s` Loop `Idle`) and `Special` (`Action`/`Action2`) with `CFrame.new(px*sc, py*sc, pz*sc, qx, qy, qz, qw)`, `Weight = 0` `Handle` root, thinned (`0.004 rad` / `0.003` units, max `0.5 s` gap, `< 80` instances).
- **Route 2 (MeshParts from Open Cloud):** Reset uploader `PivotOffset`, create via `AssetService:CreateMeshPartAsync(Content.fromUri(id), { CollisionFidelity = Box, RenderFidelity = Precise })`, and nest Poses matching chained `Part0 -> Part1` trees so `PoseDriver` binds `Part0\0Part1`. Avoid `"bit"` substring scans that match `Orbit_*` parts; use `GripExact = true` when authored grip should bypass the `28%` butt rule.

### 10-Step Animated Weapon Pipeline & Safe Studio Tooling
- **End-to-end weapon pipeline (`~1–1.5 h`/weapon):** Import `No Rig` GLB (`Merge Meshes OFF`) -> extract blade profile (`sat > 0.25` Neon = blade color) & thin hinges -> build Design rig + FX -> render/upload icon -> register sheath (`> 9.0` len / `> 2.2` width / heavy / scythe -> `none`; ignition -> `energy`; curved `sag/len >= 0.03` -> `saya`; else `sword`) -> author spec moves (ban reserved names `Attack`, `Origin`, `FX`, `LocalCast`, `Moves`, `ItemRig`; never spin one motor from both clip and FX) -> validate `< 200k` chars & `< 2,500` folder instances -> bake & run per-move Arm IK QA -> verify hold, `PoseDriver.Step`, and FX in Studio.
- **Safe Studio execution architecture (via Studio MCP `execute_luau` / `multi_edit`):**
  1. Treat Studio as I/O + ground-truth oracle (`Animator:StepAnimations`, waiting up to `2 s` for `Length > 0`, dividing offsets by `rig:GetScale()`).
  2. Cap every `execute_luau` call at **`< 1.5 s`**, one call at a time; slice long jobs with explicit resume indices.
  3. Bypass Edit-mode `require()` cache by cloning `ModuleScript` beside original, `pcall(require, clone)`, then destroying clone.
  4. Before editing shared data scripts, enforce: idempotency check, `< 200,000` char `Source` check, `200`-local check, `loadstring` compile, clone-require verify, and automatic revert on failure.
  5. Never rely on `game.Selection` or `workspace:GetDescendants()`, and always restore `Camera.CameraType = Custom` after `screen_capture`.

## Clip Builder Animator-Accurate Sampler Thinning and Packing

Offline QA, IK bakers, filmstrips, and Lua players must match the real `Animator` (naive `CFrame:Lerp` slerp was measured up to `178°` off on large turns far from rest, whereas this rotation-vector/nlerp model matched within `0.24°`).

### Joint-Agnostic FK, Pose Helpers, and `KeyframeSequence` Builder
Supports both `Motor6D` and `AnimationConstraint` (reading `Attachment0.CFrame`/`Attachment1.CFrame` instead of read-only `C0`/`C1` aliases):

```lua
--!strict
export type JointInfo = { joint: Instance, part0: BasePart, part1: BasePart, c0: CFrame, c1: CFrame, name: string, depth: number }

local function jointFrames(j: Instance): (BasePart?, BasePart?, CFrame, CFrame)
	if j:IsA("Motor6D") then return j.Part0, j.Part1, j.C0, j.C1
	elseif j:IsA("AnimationConstraint") and j.Attachment0 and j.Attachment1 then
		local p0, p1 = j.Attachment0.Parent, j.Attachment1.Parent
		return (p0 and p0:IsA("BasePart")) and p0 or nil, (p1 and p1:IsA("BasePart")) and p1 or nil,
			j.Attachment0.CFrame, j.Attachment1.CFrame
	end
	return nil, nil, CFrame.identity, CFrame.identity
end

-- Parents-first FK: Part1 = Part0 * C0 * Transform * C1:Inverse()
local function fk(joints: { JointInfo }, rootName: string, rootCF: CFrame, poses: { [string]: CFrame }): { [string]: CFrame }
	local cf = { [rootName] = rootCF }
	for _, j in joints do
		if cf[j.part0.Name] then cf[j.name] = cf[j.part0.Name] * j.c0 * (poses[j.name] or CFrame.identity) * j.c1:Inverse() end
	end
	return cf
end
local function transformFor(j: JointInfo, part0CF: CFrame, desiredPart1CF: CFrame): CFrame
	return (part0CF * j.c0):Inverse() * desiredPart1CF * j.c1
end

-- {rx, ry, rz [, px, py, pz]} in degrees and studs (keep CFrame.Angles XYZ order everywhere)
local function poseCF(t: { number }): CFrame
	return CFrame.new(t[4] or 0, t[5] or 0, t[6] or 0) * CFrame.Angles(math.rad(t[1]), math.rad(t[2]), math.rad(t[3]))
end
```

**Builder invariants:**
- **Easing goes on the leaving pose:** Author "ease into key `k`" by writing key `k`'s `EasingStyle`/`EasingDirection` onto the joint's previous pose. Always use `Enum.PoseEasingStyle.CubicV2` (legacy `Cubic` plays reversed).
- **Top-level root pose stays `Weight = 0`:** It is never applied; key root travel on `LowerTorso` (first child). Quantize `Keyframe.Time` to `1 ms` (`math.round(t * 1000) / 1000`).
- **Arm joints rotation-only:** Limb translations `> 0.05` studs look detached. Keep adjacent key turns `<= 120°` (check via `(a:Inverse() * b):ToAxisAngle()`, never Euler subtraction; `180°` is ambiguous).
- **Studio test stepping:** For Edit-mode tests only (never ship), register via `AnimationClipProvider:RegisterAnimationClip` (replaces deprecated `KeyframeSequenceProvider`), wait for `track.Length > 0`, `tr:Play(0)`, then `animator:StepAnimations(1e-4)` followed by `1/60` (`dt` must be `> 0`).
- **Edit-mode filmstrip mannequins:** Compute `fk` at `t = i * 0.06`, clone `BasePart`s with `Anchored = true`, `CanCollide/CanQuery/CanTouch = false`, and `ClearAllChildren()` (preserves `MeshPart` mesh data; keep `SpecialMesh` children if present).

### Animator-Accurate Rotation Pairing, Thinning, and Binary Packing
- **Interpolation rule:** If **every** keyframe (including marker-only frames) is evenly spaced (`<= 1e-4 s` tolerance) **and** every key is `Linear`, the `Animator` uses shortest-path quaternion **nlerp**. Otherwise it linearly blends **rotation vectors** (`axis * angle`), picking the closest pair among `{a, flip(a)} x {b, flip(b)}` where `flip(v) = -(v / |v|) * (2*pi - |v|)`. Translations scale by `Model:GetScale()`.
- **Easing shapes:** `Constant` In jumps immediately (`u > 0 ? 1 : 0`), Out holds (`0`), InOut jumps at `u >= 0.5`; legacy `Cubic` swaps In/Out; `Bounce` InOut uses BounceIn on both halves.
- **Dense-key thinning:** Because thinned clips are unevenly spaced (leaving nlerp), check intermediate dense samples using paired rotation vectors (`va:Lerp(vb, u)`). Production tolerances: **`0.75°` / `0.03` studs** for body re-bakes (`0.5°` hips), **`0.03°` / `0.002` studs** for lossless buffer stubs, `maxGap = 0.4–0.5 s`, max `90°` between keys on spinning joints, and never drop keyframes with markers or names.
- **Smallest-three quaternion packing (8 bytes/key):** Store `u16 = timeIndex | (droppedIdx << 14)` (up to `16,383` times) + three `i16` components scaled by `32767 / sqrt(0.5)` (`~0.0025°` step, `< 0.04°` clip round-trip). Normalize before packing and after unpacking, version the buffer header, and store Base64 via `EncodingService:Base64Encode(buf)` on a stub `KeyframeSequence` attribute (`KSB`) while keeping marker/first/last keyframes intact.

```lua
local Q_SCALE = 32767 / math.sqrt(0.5)
local function packQuat(q: { number }): (number, number, number, number)
	local big, bi = -1, 1
	for i = 1, 4 do if math.abs(q[i]) > big then big, bi = math.abs(q[i]), i end end
	local sign = q[bi] < 0 and -1 or 1
	local out = {}
	for i = 1, 4 do
		if i ~= bi then table.insert(out, math.clamp(math.floor(q[i] * sign * Q_SCALE + 0.5), -32767, 32767)) end
	end
	return bi - 1, out[1], out[2], out[3]
end
```

## Lua Keyframe Player Core Implementation

A self-contained Luau player for `KeyframeSequence`s (matching the real `Animator` within `< 0.09°` on R15/enemy clips and `~22 µs` per 25-bone rig) lets Studio and live games run identical code without publishing every iteration.

### Core Architecture & Measured Animator Parity Rules
1. **Single `RunService.PreSimulation` loop:** Runs after the engine `Animator` and before physics; never write `Transform` in `RenderStepped`. Scan `Motor6D`, `AnimationConstraint` (`Attachment1.Parent.Name`), and `Bone` descendants, marking dirty on `DescendantAdded`/`DescendantRemoving` and cleaning up on `Destroying`.
2. **Float32 track time & fades:** Advance time in float32 (`buffer.writef32`/`readf32`) wrapped modulo `Length` on loops (prevents float32 drift after `2–3` hours). Linear fades; a finished one-shot holds its final pose and fades out over **`0.3 s`** (`END_FADE`); a track stopped early keeps advancing time during its fade; `Play` resets `TimePosition = 0`.
3. **Priority/weight mixer (per joint):** Sort active tracks by priority rank (`Core = -1`, then `.Value` descending) then play sequence descending. Walk priority groups: for each joint, if group sum `S <= rem`, each track gets `w`; else `w * rem / math.min(S, 1)`. Cap offset weights at `1`. Combine multiple rotations on a joint via same-hemisphere weighted quaternion sum (`qlog`), preserving the single-track rotation vector when `n == 1`. If total weight `E < 1`, scale the rotation vector by `E` toward rest.
4. **Deferred event dispatch:** Queue `GetMarkerReachedSignal`, `KeyframeReached`, `Stopped`, `Ended`, and `DidLoop` during `advance` and fire **after** all `Transform` writes complete so handlers see the current frame's pose and cannot mutate the active track list mid-iteration. Use `t0 = -1` on a track's first frame so `t = 0` markers always fire.
5. **Distance LOD (`60 / 150 / 300` studs):** Re-tier staggered (`(frame + phase) % 15 == 0`) to write every `1 / 2 / 4` frames or `0` (time-only). **Always advance time and events** even when skipping writes so loops stay in phase and markers fire on time. Provide `SetImportant(model, true)` for the local player and cutscene/boss rigs.
6. **Clean handback:** Track `r.written[joint] = cf`. When a joint is no longer driven by any track, reset `joint.Transform = CFrame.identity` only if `cur:FuzzyEq(cf, 1e-4)` (so other writers are not clobbered).

```lua
-- Per-joint priority budget distribution (core mixer snippet)
local S, SP = groupS[name], groupSP[name]
local e = (S <= ac.rem) and w or w * ac.rem / math.min(S, 1)
local wp = math.min(w, 1)
local ep = (SP <= ac.remP) and wp or wp * ac.remP / math.min(SP, 1)
-- Single contributor keeps rotation vector; >=2 contributors sum same-hemisphere quaternions
if ac.n == 0 then
	ac.rv1 = rv
else
	if not ac.hasQ then
		local x, y, z, ww = quatOf(ac.rv1)
		ac.qx, ac.qy, ac.qz, ac.qw, ac.hasQ = x * ac.E, y * ac.E, z * ac.E, ww * ac.E, true
	end
	local x, y, z, ww = quatOf(rv)
	local sg = (ac.qx * x + ac.qy * y + ac.qz * z + ac.qw * ww < 0) and -e or e
	ac.qx += x * sg; ac.qy += y * sg; ac.qz += z * sg; ac.qw += ww * sg
end
ac.p += p * ep; ac.E += e; ac.EP += ep; ac.n += 1
```

### Production Extensions & Verification Checklist
- **When to use vs skip:** Engine `Animator` is cheaper and replicates free if all clips can be published. Use a Lua player when iterating on hundreds of clips/week, generating runtime clips, or requiring identical Studio/live playback.
- **Replication:** Lua `Transform` writes do not replicate; build a batched, throttled state relay with late-joiner sync requests (`what is playing, time, weight, speed`).
- **Parallel Luau:** Sampling is pure math (Actors) while `Transform` writes stay serial—only pays off above `~30` visible rigs. Reuse scratch tables (`acc`, `groupS`, `groupSP`) to avoid GC spikes.
- **Pre-ship A/B checklist:** Diff against `Animator:StepAnimations` on uneven/even, eased/Linear, large-turn, and 5-track blends (`< 1°` max error); verify `t = 0`, end, and loop-wrap markers; test Stop/Play/AdjustWeight mid-fade and runtime joint add/remove; re-run A/B after major Roblox engine updates.


## Studio JSON Keyframe Importer and BVH Intake

Use `$ZENITH_MOON_ROBLOX_DEV/scripts/anim/keyframes.luau` to load Blender-exported JSON motion into Roblox Studio as a playable `KeyframeSequence` with zero uploads:

- **Handles both `Motor6D` and `AnimationConstraint`:** modern R15 rigs created via `Players:CreateHumanoidModelFromDescription` use `AnimationConstraint`, which silently freezes under `Motor6D`-only loaders. `keyframes.luau` resolves both transparently via `T = C0^-1 * P^-1 * C * C1`.
- **Root motion and rubber stretch:** normalizes root translation by body height, supports `IN_PLACE` travel subtraction, and supports optional cartoon scale/stretch poses.
- **Zero-upload playtest:** outputs into `ServerStorage.PRCombos_DELETE` for immediate `KeyframeSequenceProvider:RegisterKeyframeSequence` preview.

For external motion capture (Mixamo, SMPL, RGB MoCap), use `$ZENITH_MOON_ROBLOX_DEV/scripts/anim/bvh_in.py`:

- **Twist-preserving conversion:** converts Y-up BVH directly into Roblox-axis R15 full-rotation matrices (preserving forearm twist instead of dropping roll).
- **2-character takes:** supports `--align` for synchronized multi-character mocap clips plus automatic or imported foot-contact flags.
- **Official R6 block measurements:** `$ZENITH_MOON_ROBLOX_DEV/assets/r6_measurement.json` stores exact native Studio `R6.rbxmx` CFrames, sizes, and child bounds for verification.
