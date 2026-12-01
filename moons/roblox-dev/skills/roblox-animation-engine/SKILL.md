---
name: roblox-animation-engine
description: Build, debug, optimize, and verify Roblox animation playback at the engine level using Animator, AnimationTrack, Motor6D, AnimationConstraint, Bone, KeyframeSequence, CurveAnimation, markers, replication, LOD, and Studio StepAnimations harnesses. Use for Animator bugs, rotation-vector vs nlerp interpolation, priority blending, Avatar Joint Upgrade AnimationConstraint migration, RunService PreSimulation frame order, Humanoid states, default Animate overrides, ScaleTo vs BodyHeightScale, asset permissions, animation memory/instance budgets, or Studio animation debugging.
---

# Roblox Animation Engine

Diagnose and implement reliable Roblox animation playback across `Animator`, `Motor6D`, `AnimationConstraint`, `Bone`, `KeyframeSequence`, and `CurveAnimation` with exact frame-order timing, replication ownership, LOD throttling, and Studio verification.

## When to use

- Fixing animations that fail to play, snap, flip 180 degrees, desync in live servers, or break under Avatar Joint Upgrade (`AnimationConstraint`).
- Implementing priority layering, marker-driven events, default `Animate` overrides, `ScaleTo` / body-scale stride math, or animation LOD.
- Profiling and reducing animation instance counts, `AnimationTrack` leaks, or verifying playback parity in Studio Edit and Play modes.

## Rules

- **Use `Animator` only, created on the server.** Replace deprecated `Humanoid:LoadAnimation` and `AnimationController:LoadAnimation` with `Animator:LoadAnimation`. Keep one `Animator` per rig inside `Workspace` (or `WorldModel`), cache tracks to stay under the `256`-track hard limit, and preload with `ContentProvider:PreloadAsync`.
- **Support `AnimationConstraint`, `Motor6D`, and `Bone` everywhere.** Avatar Joint Upgrade spawns R15 avatars with `AnimationConstraint` (`IsA("Motor6D")` is false; `C0`/`C1`/`Part0`/`Part1` are deprecated read-only aliases). Never write `Transform` in `PreAnimation` or `Heartbeat`—only `RunService.PreSimulation` survives the Animator step.
- **Account for exact Animator math.** `Animator` uses quaternion nlerp only when every `Keyframe` in the sequence (including marker-only keyframes) is evenly spaced and every pose is `Linear`; otherwise it linearly blends rotation vectors (`axis * angle`). Replace deprecated reversed `PoseEasingStyle.Cubic` with `CubicV2`, keep segments `< 120 deg`, avoid exact `180 deg` turns, and rank `Enum.AnimationPriority.Core` lowest (`-1`, despite its enum value `1000`).
- **Never ship Studio-only temporary clip IDs.** `KeyframeSequenceProvider:RegisterKeyframeSequence` and `AnimationClipProvider:RegisterActiveAnimationClip` silently fail on live servers (`track.Length == 0`). Publish under the experience's owning group or use a custom Lua player; test permissions on a published live server.
- **Separate server truth from client presentation.** Never trust client marker callbacks for gameplay hits—extract marker times to server data (lead `markerTime - 0.06 s`). Let LOD skip pose writes and procedural layers, never track time or gameplay events.

## Workflow

1. **Inspect rig joints and clips.** Use `execute_luau` to inspect `Animator`, `Motor6D`/`AnimationConstraint`/`Bone` hierarchies, `RBX_ANIMSAVES` instance counts, and `KeyframeSequence` pose trees (`Weight > 0`, segments `> 120 deg`, legacy `Cubic`, arm translations `> 0.05` studs).
2. **Audit scripts for engine traps.** Use `script_read` to inspect playback controllers and `multi_edit` to migrate deprecated `LoadAnimation`, `KeyframeReached`, `Cubic`, `RenderStepped`/`Stepped`, and `Motor6D`-only checks to modern `Animator`, `GetMarkerReachedSignal`, `CubicV2`, `PreRender`/`PreSimulation`, and joint-agnostic helpers.
3. **Verify in Edit mode with `StepAnimations`.** Run `execute_luau` (keep calls `< 1.5 s`, one at a time) to step clips with `Animator:StepAnimations(1/60)` after waiting for `track.Length > 0`, verify `Transform` outputs, and build anchored FK filmstrips captured with `screen_capture` (restore `Camera.CameraType = Custom` afterward).
4. **Test runtime playback and replication.** Run `start_stop_play` with `video_capture` to check transitions, `EvaluationThrottled` anti-compounding, LOD wake-up, and `Animate` handbacks; confirm live-server asset permissions (`track.Length > 0`) on a published test server.

## References

- Animator internals, rotation-vector vs nlerp interpolation, easing, tracks, and priority mixing: notes title="Roblox Animation Engine reference" section="Animator Internals Interpolation and Priorities"
- Motor6D, AnimationConstraint (AJU), Bone CFrame math, and rig joint tables: notes title="Roblox Animation Engine reference" section="Joints Motor6D AnimationConstraint and Bones"
- KeyframeSequence, CurveAnimation channels, and marker/event semantics: notes title="Roblox Animation Engine reference" section="KeyframeSequence CurveAnimation and Markers"
- RunService frame order, Humanoid states, default Animate script, and scale math: notes title="Roblox Animation Engine reference" section="Frame Order Humanoid States Default Animate and Scale"
- Replication ownership, asset permissions, Open Cloud upload, LOD schedules, and memory budgets: notes title="Roblox Animation Engine reference" section="Replication Permissions LOD and Performance"
- Studio Edit vs Play testing, 6-suspect debugging triage, and engine gotchas table: notes title="Roblox Animation Engine reference" section="Studio Testing Debugging and Engine Gotchas"
- Playback Module Track Cache Hit-Stop and Default Animate Swap: notes title="Roblox Animation Engine reference" section="Playback Module Track Cache Hit-Stop and Default Animate Swap"
- Animation Terminology and API Disambiguation: notes title="Roblox Animation Engine reference" section="Animation Terminology and API Disambiguation"
- Moon Animator 2 Save Format Import Export and Camera Tracks: notes title="Roblox Animation Engine reference" section="Moon Animator 2 Save Format Import Export and Camera Tracks"
- 2026 Roblox Animation Pipeline Open Cloud and Runtime Probes: notes title="Roblox Animation Engine reference" section="2026 Roblox Animation Pipeline Open Cloud and Runtime Probes"
