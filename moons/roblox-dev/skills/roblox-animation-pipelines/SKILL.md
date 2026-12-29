---
name: roblox-animation-pipelines
description: Build and operate production Roblox animation pipelines including custom Lua KeyframePlayer and PoseDriver weapon rig players, v2 smallest-three binary clip buffers, pose-stripped baked clip stubs and archiving, Viterbi Arm IK baking and 22-metric 60 Hz QA, GLB enemy 180-degree axis fixes, offline and runtime ground-fitting pipelines, and 3-point Weapon Design Rig builders. Use for Lua keyframe playback, cutting animation instance counts, binary clip compression, arm IK baking/QA, enemy GLB axis bugs, corpse ground fitting, or automated weapon rig pipelines.
---

# Roblox Animation Pipelines

Eliminate Studio-only `RegisterKeyframeSequence` regressions, multi-million-instance place bloat, GLB enemy axis bugs, ground-clipping deaths, and broken melee arms using verified Lua playback, binary clip buffers, IK baking, and Studio MCP tooling.

## When to use

- Replacing Studio-only `KeyframeSequenceProvider:RegisterKeyframeSequence` with a custom Lua `KeyframePlayer` or `PoseDriver` weapon rig player that matches `Animator` within `<= 0.084 deg`.
- Compressing dense `KeyframeSequence` trees into v2 binary `buffer`s and pose-stripped `KSB` stubs to cut hundreds of thousands of instances from `ReplicatedStorage`/`ServerStorage`.
- Running Arm IK baking (`24x36` Viterbi) and 22-metric 60 Hz QA, applying the self-inverse GLB enemy 180-deg axis fix, ground-fitting enemy clips/slopes, or building animated weapon Design rigs.

## Rules

- **Use one code path in Studio and live servers.** Never ship `KeyframeSequenceProvider:RegisterKeyframeSequence` (works in Studio, silently fails live with `Length == 0`). Either publish all clips of a rig (`<Clip>Id` always wins) or run a Lua player (`KeyframePlayer` / `PoseDriver`) uniformly; never mix Animator and Lua fallback on the same rig.
- **Verify every compression, bake, or fix against real `Animator:StepAnimations(1/60)`.** Offline slerp diverges up to `178 deg` from Animator's rotation-vector blend. Enforce hard validation gates: stub round-trip `max(angleDeg, posStuds * 100) <= 0.25` at `30 Hz`; arm bake model-vs-Animator `< 3 deg`, `0` criticals, `max_key_segment < 120 deg`, `loaded == true`; never delete original `.rbxm` sources before deserializing and verifying the archive round-trip.
- **Keep Studio MCP calls fast, sliced, and safe.** Cap each `execute_luau` call to **`< 1.5 s`** (`<= 2` clip writes or `<= 4` truth plays per call, one call at a time; slice long loops with resume index). Never use `game.Selection`, `workspace:GetDescendants()`, or in-place backup folders; never overwrite `Script.Source` past `200,000` chars; restore `Camera.CameraType = Custom` after captures.
- **Preserve clip contracts across every pipeline.** Keep `Weight = 0` root placeholders, marker timestamps, clip length, and `AxisFix` / `ProBaked` idempotency stamps. Never bake a clip twice (`ProBaked` guard) and always restore baked stubs before editing poses or running A/B diffs against Animator.

## Workflow

1. **Audit instances and live-server hazards.** Use `execute_luau` to count `ReplicatedStorage`/`ServerStorage`/`RBX_ANIMSAVES` instances, verify kit folders `<= 2,500`, and inspect scripts via `script_read` for `RegisterKeyframeSequence`, reserved flat-folder names (`Attack`, `Origin`, `FX`, `LocalCast`, `Moves`, `ItemRig`), or `:GetPoses()` readers before stubbing.
2. **Process and repair rigs or clips.** Use `execute_luau` and `multi_edit` to apply the self-inverse GLB `Enemy Import Axis Fix` + `Turn*` root-yaw strip, run offline/runtime ground fitting, build 3-point weapon Design rigs (`Motor6D` hinges + `WeldConstraint` details), or encode v2 binary `KSB` stubs via `SerializationService` + `EncodingService`.
3. **Run 60 Hz truth verification.** Step modified clips in Edit via `execute_luau` (`Animator:StepAnimations(1/60)`, waiting up to `2 s` for `Length > 0`), check 22-metric arm QA (`>= 80`, `0` criticals) or `PoseDriver.SetManual`+`Step` hinge movement, and inspect key-pose sheets via `screen_capture`.
4. **Validate live runtime playback.** Run `start_stop_play` with `video_capture` to confirm Lua player LOD (`~22 us`/rig), streamed buffer decoding, runtime ground-fit slope clamping, and zero console errors.

## References

- Lua KeyframePlayer internals, PoseDriver weapon rig player, and KSP live-failure defenses: notes title="Roblox Animation Pipelines reference" section="Lua Keyframe Player and Weapon Rig Player"
- v2 binary clip buffer layout, smallest-three quats, KSB baked stubs, archiving, and instance cuts: notes title="Roblox Animation Pipelines reference" section="Binary Clip Buffers Stubs and Instance Budgets"
- Arm IK baker 13-stage algorithm (24x36 Viterbi, clearance, off-hand anchors, repair rounds): notes title="Roblox Animation Pipelines reference" section="Arm IK Baker Internals"
- 22-metric 60 Hz Arm QA scorer, install gates, bulk clip repair, and R15 export checks: notes title="Roblox Animation Pipelines reference" section="Arm QA Metrics and Bulk Clip Repair"
- Enemy GLB 180-deg algebraic axis fix, intake pipeline, and offline + runtime ground fitting: notes title="Roblox Animation Pipelines reference" section="Enemy Import Axis Fix and Ground Fitting"
- 3-point Weapon Design Rig builder, 10-step animated weapon pipeline, and safe Studio tooling rules: notes title="Roblox Animation Pipelines reference" section="Weapon Design Rig Builder and Studio Tooling"
- Clip Builder Animator-Accurate Sampler Thinning and Packing: notes title="Roblox Animation Pipelines reference" section="Clip Builder Animator-Accurate Sampler Thinning and Packing"
- Lua Keyframe Player Core Implementation: notes title="Roblox Animation Pipelines reference" section="Lua Keyframe Player Core Implementation"

- Studio JSON keyframe importer (`Motor6D` + `AnimationConstraint`), twist-preserving BVH intake, and R6 measurements: notes title="Roblox Animation Pipelines reference" section="Studio JSON Keyframe Importer and BVH Intake"
