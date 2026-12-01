---
title: Roblox Animation Engine reference
---

<!-- tldr:start -->
Roblox animation engine reference covering Animator internals, measured rotation-vector vs nlerp interpolation, AnimationTrack lifecycle and priority weight mixing, Motor6D/AnimationConstraint/Bone CFrame composition, KeyframeSequence and CurveAnimation APIs, markers, RunService PreSimulation frame order, Humanoid states, default Animate formulas, ScaleTo vs BodyHeightScale, replication ownership, asset permissions, LOD schedules, instance budgets, and Studio Edit/Play debugging.
<!-- tldr:end -->

## Animator Internals Interpolation and Priorities

### Object Pipeline and Hard Limits
- Pipeline: `AnimationClip` (`KeyframeSequence`, `CurveAnimation`, or `AnimationGraphDefinition`) -> `Animation` (`AnimationId` / `AnimationContent`) -> `Animator:LoadAnimation(anim)` -> `AnimationTrack` -> Animator evaluates after `PreAnimation` and writes `Transform` on `Motor6D`, `AnimationConstraint`, or `Bone`.
- Replace deprecated `Humanoid:LoadAnimation`, `AnimationController:LoadAnimation`, and `KeyframeSequenceProvider` with `Animator:LoadAnimation` and `AnimationClipProvider`. Although API dumps tag `AnimationController`, docs still recommend it as the lightweight non-Humanoid container for a server-created `Animator`.
- `Animator` must be a descendant of `Workspace` (or `WorldModel` in a `ViewportFrame`) before calling `LoadAnimation`. Enforce **one `Animator` per rig**; joint scanners must stop at nested models that have their own `Animator` (such as animated held weapons).
- Hard cap: **256 loaded tracks per `Animator`**. Cache tracks per `[Animator][AnimationId]` (weak-keyed table) or reuse `Animator:GetTrackByAnimationId(id)`.

### Measured Interpolation and Easing Rules
- Only `Pose` instances with `Weight > 0` act as keys; `Weight == 0` poses are structural placeholders. The top-level `Pose` (`HumanoidRootPart` or top `Root` bone) is **never applied**.
- Segment easing is read from the segment's **first (leaving)** key.
  - `CubicV2`: `In = u^3`, `Out = 1 - (1 - u)^3`, `InOut` piecewise cubic.
  - Legacy `Cubic` (deprecated): **`In` and `Out` play reversed** (`Cubic In` -> `CubicV2 Out`, `Cubic Out` -> `CubicV2 In`).
  - `Constant`: `In` jumps immediately, `Out` holds until end, `InOut` jumps at midpoint (`0.5`).
  - `Elastic` (period `0.3`, `InOut` `0.45`) and `Bounce` (`InOut` uses `BounceIn` on both halves): bake overshoot into explicit keys when exact parity matters.
- **Rotation interpolation dispatch (measured):** `Animator` uses shortest-arc quaternion **nlerp** ONLY when **all keyframes in the sequence (including marker-only keyframes) are evenly spaced AND every key uses `Linear`**. Otherwise—and on every eased segment—it linearly blends **rotation vectors** (`axis * angle` from rest), choosing the closest pair among `{a, flip(a)}` and `{b, flip(b)}` where `flip(v) = -(v / |v|) * (2*pi - |v|)` and exponentiating `CFrame.fromAxisAngle`.
- Slerp disagrees with rotation-vector blending by up to `178 deg` (`9–12 deg` on overhead shoulders); the rotation-vector model matches `Animator` within `0.24 deg` (median `0.03 deg`). Keep key-to-key turns **`< 120 deg`** and never author exact **`180 deg`** turns (coin-flip direction; held at clip end as `-axis * pi`).

### Track Lifecycle and Priority Weight Mixing
- Defaults: `Play(fadeTime=0.1, weight=1, speed=1)`, `Stop(fadeTime=0.1)`, `AdjustWeight(weight=1, fadeTime=0.1)`, `AdjustSpeed(speed=1)`.
- Key gotchas: `Length == 0` until loaded (`GetTimeOfKeyframe` errors while unloaded); `TimePosition` is writable only after `Play()`; `Play()` restarts at `0`; `Looped` takes effect at end of current pass; `Stop(fade)` sets `IsPlaying = false` immediately while continuing to advance time and blend until `Ended`; natural non-looped end holds the last pose and auto-fades over **`0.3 s`**; track time advances in float32 (`f32(t + f32(dt * speed))`). Never compare `WeightCurrent` with `==` (use tolerance `1e-3`).
- `Enum.AnimationPriority` true rank (lowest to highest): **`Core` (`Value = 1000`, rank `-1`—never sort by `.Value`)** < `Idle` (`0`) < `Movement` (`1`) < `Action` (`2`) < `Action2` (`3`) < `Action3` (`4`) < `Action4` (`5`).
- Per-joint weight distribution (top priority down, starting `rem = 1`): let `S = sum(w)` of active tracks keying that joint at the current priority. If `S <= rem`, each gets `w` and `rem -= S`; else each gets `w * rem / math.min(S, 1)` and `rem = 0`. Remaining weight blends toward rest (`CFrame.identity`). Offsets cap each track's weight at `1`.
- Recommended layer map: `Core` (`Animate` loco/emotes) < `Idle` (idles, `toolnone`) < `Movement` (custom loco) < `Action` (basic swings, carry layer—never `Action2` or it cancels flourishes) < `Action2` (equip flourishes `0.06 s` fade, weapon-part clips) < `Action3` (hit reactions/dodges) < `Action4` (abilities `0.05 s` fade).

## Joints Motor6D AnimationConstraint and Bones

### Joint Equations and Agnostic Lookup
Three engine joint types accept animated `Transform` writes:
- `Motor6D`: `Part1.CFrame = Part0.CFrame * C0 * Transform * C1:Inverse()`
- `AnimationConstraint`: `Part1.CFrame = Part0.CFrame * Attachment0.CFrame * Transform * Attachment1.CFrame:Inverse()` (`Part0 = Attachment0.Parent`, `Part1 = Attachment1.Parent`)
- `Bone` (inherits `Attachment`): `bone.TransformedWorldCFrame = parentAnimatedFrame * bone.CFrame * bone.Transform`

```lua
local function getJointFrames(j: Instance): (BasePart?, BasePart?, CFrame, CFrame)
	if j:IsA("Motor6D") then
		return j.Part0, j.Part1, j.C0, j.C1
	elseif j:IsA("AnimationConstraint") then
		local a0, a1 = j.Attachment0, j.Attachment1
		return a0 and a0.Parent :: BasePart?, a1 and a1.Parent :: BasePart?,
			a0 and a0.CFrame or CFrame.identity, a1 and a1.CFrame or CFrame.identity
	end
	return nil, nil, CFrame.identity, CFrame.identity
end
```

### Avatar Joint Upgrade (`AnimationConstraint`)
- Under Avatar Joint Upgrade (`StarterPlayer.AvatarJointUpgrade`), R15 avatars spawn with `15` `AnimationConstraint`s, `BallSocketConstraint`s (whose cone limits also constrain `IKControl`), and `NoCollisionConstraint`s, with `0` `Motor6D`s (`~2%` extra avatar memory; R6 unaffected).
- `AnimationConstraint.C0`, `C1`, `Part0`, and `Part1` are **deprecated read-only aliases**—writing throws errors. Never animate `RigAttachment.CFrame` per frame; write `.Transform` in `RunService.PreSimulation`.
- Simulated mode (`IsKinematic = false`): `AngularStrength`/`LinearStrength` (`f / 60`, default `1` = 60 Hz; `> 1` destabilizes), `AngularDamping`/`LinearDamping` (`1` = critical; `Workspace.ImprovedAnimationConstraint` separates linear/angular pairs), `MaxTorque`/`MaxForce`. Keep `Root` (and usually `Waist`) `IsKinematic = true`. For ragdoll death: `BreakJointsOnDeath = false` (or disable `StarterPlayer.ClassicDeath`), drop `MaxTorque`, call `Animator:ApplyJointVelocities(joints)` after disabling rigid couplings, set state `Physics` (replaces deprecated `Ragdoll`), and ramp `MaxTorque` over `0.2–0.5 s` on get-up.
- Known caveats: `Character:ScaleTo` has reported breakage under AJU Phase 2; `Workspace.UseFixedSimulation` ignores `Transform` writes while animations play (verify before relying on both).

### CFrame Composition, Inverse Solve, and Mirroring
- Inverse solve (desired world `Part1` -> `Transform`): `Transform = (Part0.CFrame * C0):Inverse() * desiredPart1 * C1` (take `.Rotation` for rotation-only limbs).
- Conjugate world rotation `R` into joint frame on top of animation: `J = Part0.CFrame * C0 * Transform`; `Transform' = Transform * (J.Rotation:Inverse() * R * J.Rotation)`.
- Composition order: `Transform * extra` applies in child/joint frame after animation (wrist roll, additive tweaks); `extra * Transform` applies in parent frame before animation (spine lean, aim re-targeting).
- Euler order: `CFrame.Angles` is `XYZ`; use `CFrame.fromOrientation` (`fromEulerAnglesYXZ`, `Ry * Rx * Rz`) for yaw-then-pitch aim so diagonals do not roll the head.
- R15 rest axes (zero-rotation `RigAttachment`s): `+X` right, `+Y` up, `-Z` forward (`rx > 0` swings limb forward / leans torso back; `ry > 0` turns left; `rz > 0` tilts right side up / rolls CCW from behind). YZ-plane mirror: `CFrame.new(-t.X, t.Y, t.Z, qx, -qy, -qz, qw)`.
- Precision traps: `Transform` re-orthonormalizes on readback (`FuzzyEq(other, 1e-4)`), never accumulate `t = t * smallDelta`, compute in local/root space on large maps (float32 CFrames), and compute FK from root in `PreSimulation` because `BasePart.CFrame` lags by 1 frame until physics.

### Skinned Meshes (`Bone`) and Rig Setup
- `Bone.CFrame` and `Bone.WorldCFrame` return the **un-animated rest pose**; always read **`Bone.TransformedWorldCFrame`** for live VFX/sockets.
- Skinned `MeshPart` collision uses the **bind pose only** (`CanCollide = false` on visual meshes; attach hitboxes or rigid props to `Bone` via `RigidConstraint` since `Bone` inherits `Attachment`).
- Hard limits: **4 bone influences/vertex**, **20,000 tris/mesh**, root bone unweighted at `(0,0,0)` (top-level `Root` bone keys are ignored—author motion on first child). Production budgets: `40` bones regular enemies, `60` bosses.
- Rigs & Tools: R15 Motor6Ds live in `Part1` (`Root`, `Waist`, `Neck`, `Left/RightShoulder`, `Elbow`, `Wrist`, `Hip`, `Knee`, `Ankle`); R6 Motor6Ds live in `HRP`/`Torso` with spaces (`Right Shoulder`) and rotated `C0`/`C1` (incompatible with R15). Replace default `Tool` `RightGrip` `Weld` with a `Motor6D` (`RightHand -> Handle`) to key weapon swings. Set `ModelStreamingMode = Atomic` on rigs and make moving weapon parts `Massless = true`, `CanCollide/CanTouch/CanQuery = false`.

## KeyframeSequence CurveAnimation and Markers

### `KeyframeSequence`, `Keyframe`, and `Pose`
- `KeyframeSequence` properties: `Loop`, `Priority`, `Length` (max `Keyframe.Time`), hidden plugin property `AuthoredHipHeight` (default `1.35`, preserve when cloning/converting). `GetKeyframes()` is **not guaranteed sorted**—always sort by `Time`.
- `Pose` binds to `Part1.Name` (or `Bone.Name`) under parent `Part0.Name`. `Pose:GetSubPoses()` returns all children including non-Poses; check `IsA("Pose")`. `Pose.MaskWeight` is deprecated—use track weights and partial-body clips (`Weight = 0` placeholders). `NumberPose` drives scalar `FaceControls` channels.
- Instance explosion: one full R15 keyframe spawns `~16` `Pose` instances (`2 s @ 30 fps ~= 1,000` instances). Adding a key at an existing time costs `3` poses/arm; adding a *new* keyframe time costs `1` `Keyframe` + `3` ancestor placeholders (`HRP`, `LowerTorso`, `UpperTorso`). Snap split points within `2–3` frames of existing keyframes and never ship raw `KeyframeSequence` trees in `ReplicatedStorage`.
- `KeyframeSequenceProvider:RegisterKeyframeSequence` and `RegisterActiveKeyframeSequence` return Studio-only IDs that fail silently on live servers. Use `AnimationClipProvider:GetAnimationClipAsync` for recovery and published IDs (or a custom Lua player) in production.

### `CurveAnimation` Channels and Gotchas
- `CurveAnimation` organizes joints as nested `Folder`s (`Part1`/`Bone` name; root folder can target a sub-tree like `UpperTorso`) holding `Vector3Curve` `"Position"` and `RotationCurve` or `EulerRotationCurve` `"Rotation"`, plus a `Folder` named after `FaceControls` with one `FloatCurve` per FACS property and `MarkerCurve` for events.
- `FloatCurveKey.new(time, value, interpolation?)` uses `Enum.KeyInterpolationMode` (`Constant=0`, `Linear=1`, `Cubic=2`, default `Cubic`). `RightTangent` is writable **only** in `Cubic` mode—setting it on `Linear`/`Constant` throws a runtime error, and changing away from `Cubic` clears it.
- `FloatCurve.Length` and `MarkerCurve.Length` return **key count**, not seconds. `Vector3Curve:GetValueAtTime(t)` returns a 3-element array `{x?, y?, z?}`, not a `Vector3`.
- **Mutation trap:** Calling `EulerRotationCurve:X()`/`:Y()`/`:Z()` or `Vector3Curve:X()`/`:Y()`/`:Z()` creates an empty `FloatCurve` child if missing—do not call them in read-only inspectors (`FindFirstChild` instead).
- Conversion caveat: `RotationCurve` `Linear` is documented as slerp, whereas uneven `KeyframeSequence` keys blend rotation vectors—converting large turns can diverge significantly (`9–12 deg` to `178 deg`). `Elastic`, `Bounce`, and `Constant In`/`InOut` have no native curve equivalent and must be baked.

### Markers and Event Semantics
- Prefer `KeyframeMarker` (`Name` + `Value` string, multiple per timestamp) and `track:GetMarkerReachedSignal(name)` (works for both `KeyframeSequence` and `MarkerCurve`) over legacy `KeyframeReached` (only keep a final keyframe named `End` when replacing Roblox default character animations).
- Firing rule: markers fire on the first animation step where `previousTime < m <= currentTime` (up to 1-frame jitter: `17 ms @ 60 fps`, `33 ms @ 30 fps`). Markers at `t = 0` fire on the first step after `Play()`; `TimePosition` jumps skip intermediate markers; `AdjustSpeed(0)` pauses them; a marker after the last pose extends `Length`; a marker at exact `Length` races with `Stopped`.
- Adding a marker-only keyframe off the uniform grid breaks the even-spacing check and switches the entire sequence from nlerp to rotation-vector blending—attach markers to existing keyframes whenever possible.
- **Remote & Upper-copy traps:** `Animator.AnimationPlayed` fires on *every* `Play()` of a cached track—guard listener attachment with a weak `hooked[track]` table or callbacks multiply. Tag upper-body duplicate clips (`UpperCopy = true`) so VFX/sound listeners skip them and do not double-fire.
- **Server authority:** Never trust client marker signals for damage or cooldowns. Export marker times to a build-time data module (`MoveTimes`); server schedules hits from data scaled by playback speed (production lead: `markerTime - 0.06 s`) and never loads clips.

## Frame Order Humanoid States Default Animate and Scale

### Client Frame Order and Timing
1. `PreRender(dtRender)` (supersedes `RenderStepped`; `BindToRenderStep` priorities: `First=0`, `Input=100`, `Camera=200`, `Character=300`, `Last=2000`)
2. Render
3. `PreAnimation(dtSim)` — last hook to call `Play`/`AdjustWeight`/`AdjustSpeed`/`TimePosition` for the current frame
4. **Animation step** — Animator evaluates and writes `Transform`
5. `PreSimulation(dtSim)` (supersedes `Stepped`) — **write procedural overlays and custom Lua keyframe `Transform`s here**
6. Transform batch -> Physics simulation (multi-substep) -> `PostSimulation(dtSim)`
7. `Heartbeat(dt)` (`task.wait`/`task.delay` resume here) -> Replication

- Use one ordered `PreSimulation` dispatcher (e.g., 10 spine lean, 20 look-at, 30 arm IK, 40 foot lock, 50 recoil) because separate connections have undefined order.
- Under `Animator.EvaluationThrottled` (or unkeyed joints), multiplying `joint.Transform = offset * joint.Transform` compounds forever. Either skip when `animator.EvaluationThrottled` or cache `lastAnimated` (update only when `not current:FuzzyEq(lastWritten, 1e-4)`) and write `lastAnimated * offset`.
- Clamp `dt = math.min(dt, 1 / 20)` against mobile background spikes; smooth with `1 - math.exp(-k * dt)`; time timelines in seconds (`os.clock()` locally, `workspace:GetServerTimeNow()` synced). Under `Workspace.SignalBehavior = Deferred`, markers resume at the next resumption point.
- Fixed simulation (`Workspace.UseFixedSimulation`): use `BindToSimulation` / `BindToAnimation` (`Enum.StepFrequency`), guard side effects with `RunService:IsResimulating()`.

### Humanoid States and Default `Animate` Script
- `Enum.HumanoidStateType`: `Running` covers standing still (there is no `Idle` state); use `Physics` instead of deprecated `Ragdoll`; `RunningNoPhysics` is deprecated; `StateChanged(old, new)` is the only reliable `Landed` detector (`Jumping(false)` is not landing; `FreeFalling(false)` can fire mid-air).
- `ChangeState` and `SetStateEnabled` must run on the network owner (owning client for players; `SetStateEnabled` does not replicate). Disable Humanoid forces cleanly via `Humanoid.EvaluateStateMachine = false` or `ChangeState(Physics)`. Set `BreakJointsOnDeath = false` for death clips/ragdolls and `RequiresNeck = false` before disabling Neck on a living character.
- Default `Animate` LocalScript (`StarterCharacterScripts` overrides it): runs `stepAnimate` every `0.1 s`; loco/emotes at `Core`, `toolnone` at `Idle`, `toolslash`/`toollunge` at `Action`; `jumpAnimDuration = 0.31 s`; watches `KeyframeReached` `"End"`.
- Swap `Animate` `AnimationId`s only on `player.CharacterAppearanceLoaded` (avatar packs overwrite earlier edits) and never mutate them in a loop (triggers preload rebuilds). Suppress `toolnone` arm-out by fading its weight to `0.001` or keying right arm at `Movement`+.
- Default R15 walk/run blend (`runSpeed = (speed / 16) * 1.25 / heightScale`): `< 0.75 * heightScale` idle; `<= 0.5` walk (`speed / 6.4`, run `0.0001` for phase); `0.5..1` crossfade at `1x`; `>= 1` run (`speed / 12.8`, `1.25x` at `WalkSpeed = 16`). `getHeightScale()` uses `HipHeight / 2` (damped by `ScaleDampeningPercent`) when `AutomaticScalingEnabled`, else `Character:GetScale()`. Replace deprecated `Humanoid:PlayEmote` with `Humanoid:PlayEmoteAsync`.

### Scaling and Animation Math
- **Humanoid body scales** (`BodyHeightScale`, `BodyWidthScale`, `BodyDepthScale`, `HeadScale`, `BodyTypeScale`, `BodyProportionScale`): `Model:GetScale()` stays **`1`**, so `Animator` applies clip root translations **literally**—author or bake root offsets at the in-game scale (e.g., `1.6x`).
- **`Model:ScaleTo(k)`**: `Model:GetScale()` returns `k`, and `Animator` **multiplies clip translations by `k`** (do not pre-scale offsets, or they double-scale; multiply procedural offsets by `GetScale()` yourself).
- Stride rate: `rate = currentSpeed / (groundSpeed * characterScale)`. Dynamic similarity (Froude scaling): cadence scales as **`1 / sqrt(scale)`** (enemy walk formula `0.85 / sqrt(scale)`).
- Character-scaled gravity for animated arcs (`workspace.Gravity = 196.2` treats 1 stud as 5 cm): `G_anim = 9.81 * (charHeightStuds / realHeightMeters)` (`47.6 studs/s^2` for an `8.74`-stud / `1.8 m` avatar).

## Replication Permissions LOD and Performance

### Replication Ownership and Network Architectures
- All track replication runs through a **server-created `Animator`** (a client-created `Animator` never replicates).
- Player character `Animator`: tracks loaded/played on the owning client (or server) replicate to all clients. Non-player NPC/prop `Animator`: must play on the **server** to replicate.
- Replicated: clip ID, `Play`/`Stop`/fade, weight, speed, priority, `Looped`, approximate start `TimePosition`. **Not replicated:** `Transform` writes, procedural layers, clip contents, marker events (each client fires its own). Avoid calling `AdjustSpeed`/`AdjustWeight` every frame on replicated tracks.
- Three production architectures:
  1. **Owner plays** (player characters): instant local input, Animator replicates clip, server validates VFX/flourish remotes (`1/s` rate limit).
  2. **Server plays** (few hero NPCs): simple, higher server CPU/bandwidth.
  3. **Server writes state attributes, clients animate** (scales to crowds): server writes `Anim`, `AnimSpeed`, `AnimLoop`, `AnimT` (`GetServerTimeNow()`, written last), never loads clips; late joiners seek `TimePosition = (serverNow - AnimT) * speed`; clients run local LOD. Custom Lua relays batch speed changes immediately at `>= 6%`, else max every `0.25 s` (weights max `4/s`).

### Asset Permissions and Open Cloud Upload
- Animations are **Restricted** by default (Asset Privacy toggle does not make animations public; Open Use is permanent). Same owner (user->user or group->group) always works; cross-owner requires Creator Hub grants to **Collaborators** or **Experiences** by universe ID (**experience grants cannot be revoked**; staging universes need their own grants).
- Permission failure prints a clickable grant prompt in Studio but **fails silently (`Length == 0`) in live servers**. Always verify on a published live test server with a `>= 10 s` preload timeout (`ContentProvider:PreloadAsync`).
- Bulk uploads: replace legacy cookie endpoints with Open Cloud Assets API (`.rbxm`/`.rbxmx`, `1` asset/call, `20 MB` max, group/user creator).

### Animation LOD Schedules and Anti-Pop Rules
- **Golden rule:** LOD may skip writing `Transform`, sampling, procedural layers, and cosmetic FX—never skip advancing track time or firing gameplay events.
- Engine controls: `Workspace.ClientAnimatorThrottling`, `Animator.PreferLodEnabled` (default `true`; disable only on hero rigs), `Animator.EvaluationThrottled`.
- Production custom LOD tiers (re-evaluated every `15` frames with per-rig random phase `0..14`):
  - Characters/enemies: local or `< 60` studs = `1x`; `<= 150` = `1/2`; `<= 300` = `1/4`; `> 300` or off-screen (frustum check every `3` frames) = time-only. Bosses/active combat targets stay `1x` within `300` studs.
  - Weapon-part rigs: own or `< 40` = `1x`; `<= 120` = `1/3`; `<= 300` = `1/10`; `> 300` = `1/30`.
  - Screen-size metric (better for huge bosses): `size = (radius / math.max(dist, 1)) * (70 / cam.FieldOfView)` -> `> 0.05` tier 1, `> 0.02` tier 2, `> 0.008` tier 4, else tier 0.
- Anti-pop: add distance hysteresis (`55` promote / `65` demote), write an immediate catch-up pose when waking from tier 0, and fade IK out over `0.2 s` before dropping clip rate.

### Performance, Instance, and Memory Budgets
- Places degrade past `~1M` instances (`~15 fps` in Studio). `StreamingEnabled` does not stream `ReplicatedStorage`.
- Production budgets: weapon kit folder `<= 2,500` instances; normal combat clips `22–30` keys/s; ultimates `15–19` keys/s; weapon-part clip sets `< 80` instances (`0.12–0.19 s` spacing); `Script.Source` hard cap **`200,000` chars**; Luau locals **`200`/scope**; simultaneous `Highlight` limit **`255`** (disabled still consume slots—pool `8` hit flashes).
- Cleanup order: archive `RBX_ANIMSAVES`/`AnimSaves`/backups to external `.rbxm` via `SerializationService`, thin keys (`0.75 deg` body, `0.5 deg` hips, `0.03 deg` lossless buffer), prune orphan `Weight = 0` poses, stub or publish clips.
- CPU & memory: Lua player costs `~22 us`/25-bone rig-frame (`39–60 us` boss); use `workspace:BulkMoveTo(parts, cfs, Enum.BulkMoveMode.FireCFrameChanged)` for anchored props; disable `Model.LevelOfDetail` on animated meshes; monitor `Enum.DeveloperMemoryTag.Animation` and `LuaHeap`.

## Studio Testing Debugging and Engine Gotchas

### Studio Mode Matrix and Edit `StepAnimations` Harness
- **Edit mode:** `StepAnimations` works (PluginOrOpenCloud security, requires `dt > 0`, e.g. `1e-4`), KSP temp IDs work; **no physics, no `Transform` part movement, no `ViewportFrame` advancing, no `ParticleEmitter.Rate`**.
- **Play Solo:** physics and KSP IDs work; hides replication and permission bugs.
- **Local Server (2 clients) + Incoming Replication Lag:** tests replication; still hides KSP/live-permission failures.
- **Published Live Server:** the only proof of published IDs and group permissions.

```lua
-- Edit-mode ground-truth sampler (run via execute_luau; keep calls < 1.5 s)
local ksp = game:GetService("KeyframeSequenceProvider")
local id = ksp:RegisterKeyframeSequence(ks) -- Studio-only! Never ship.
local anim = Instance.new("Animation"); anim.AnimationId = id
local track = animator:LoadAnimation(anim)
track.Priority = Enum.AnimationPriority.Action4; track.Looped = false
local t0 = os.clock()
while track.Length <= 0 and os.clock() - t0 < 2 do task.wait() end
track:Play(0); animator:StepAnimations(1e-4)
for i = 1, math.ceil(track.Length * 60) do
	animator:StepAnimations(1 / 60)
	-- read (joint :: any).Transform here
end
track:Stop(0); animator:StepAnimations(1 / 60); track:Destroy()
for _, j in joints do (j :: any).Transform = CFrame.identity end
```

- Edit-mode R15 dummy fix: `Players:CreateHumanoidModelFromDescriptionAsync` returns no `Motor6D`s in Edit and `BuildRigFromAttachments` fails quietly—build the 15 `Motor6D`s from `*RigAttachment` pairs or clone a verified rig.
- Edit-mode `require()` caches modules permanently—clone the `ModuleScript` beside the original, `pcall(require, clone)`, then destroy the clone (only after require completes).
- Filmstrips: compute FK from sampled `Transform`s, clone anchored non-colliding parts shifted sideways (`~5` studs/frame on a 9-stud rig), capture with focused Studio window (unfocused captures return black), and reset `Camera.CameraType = Enum.CameraType.Custom`.

### 6-Suspect Debugging Triage
Isolate in strict order: **1. Asset** (`AnimationId`, `Length > 0`, `dumpKS` for `> 120 deg`, exact `180 deg`, legacy `Cubic`, arm translation `> 0.05`, keyed root pose) -> **2. Track** (`GetPlayingAnimationTracks` priority/weight/speed/time, `AnimationPlayed`) -> **3. Priority/Blend** (solo track, disable `Animate`, disconnect `PreSimulation`) -> **4. Rig** (verify `Motor6D`/`AnimationConstraint`/`Bone` names on fresh R15 dummy) -> **5. Replication** (2-client truth table) -> **6. Timing** (`PreSimulation` order, `EvaluationThrottled` compounding, `dt` clamp).

### High-Impact Engine Gotchas Lookup
| Symptom | Root Cause | Fix |
|---|---|---|
| Works in Studio, frozen live (`Length == 0`) | `RegisterKeyframeSequence` ID or missing group/universe permission | Publish under owning group or use Lua player; grep `RegisterKeyframeSequence` before release |
| First cast plays `0.5–5 s` late | Asset streamed on first `Play()` | Call `ContentProvider:PreloadAsync` and `LoadAnimation` on equip |
| Limb flips wildly (`~178 deg`) or snaps | Exact `180 deg` key, `> 120 deg` segment, or slerp vs rotvec mismatch | Split segments `< 120 deg`; verify with `StepAnimations` |
| Ease-in/out plays backwards | Deprecated `PoseEasingStyle.Cubic` | Convert to `CubicV2` with `In`/`Out` swapped |
| Procedural look-at spins endlessly | `PreSimulation` multiplying into `Transform` while throttled/unkeyed | Skip when `EvaluationThrottled` or cache `lastAnimated` base |
| `IKControl` still bends at `Weight = 0` | `Weight = 0` does not disable solving/smoothing | Set `IKControl.Enabled = false` |
| Clip named `Origin` broke damage | `FindFirstChild("Origin")` hit clip instead of `RemoteEvent` | Store clips in a dedicated `Clips` subfolder |
| `CreateHumanoidModelFromDescriptionAsync` idle in Edit | Returns no `Motor6D`s in Edit mode | Build joints from `*RigAttachment` pairs |
| Unanimated or backwards GLB enemy | 3D Importer 180 deg Y turn + ignored top-level root pose | Author facing `-Y` (`YawFix = 0`), apply self-inverse axis fix, wrap root pose |
| `Transform` writes ignored under `UseFixedSimulation` | Known Server Authority engine bug | Test target engine version before mixing clips with `Transform` writes |

## Playback Module Track Cache Hit-Stop and Default Animate Swap

Production playback wrapper (`AnimPlay` in `ReplicatedStorage`) avoiding the 256-track limit, post-`Play` priority bugs, `Length == 0` freezes, marker leaks, and post-cancel `Hit` markers during fade-out.

```lua
--!strict
local ContentProvider = game:GetService("ContentProvider")
local AnimPlay = {}
local anims: { [string]: Animation } = {}
local function animFor(id: string): Animation
	local a = anims[id]
	if not a then a = Instance.new("Animation"); a.AnimationId = id; anims[id] = a end
	return a
end
-- Weak-key track cache + Destroying cleanup; LoadAnimation once per (Animator, id).
local cache: { [Animator]: { [string]: AnimationTrack } } = setmetatable({}, { __mode = "k" }) :: any
function AnimPlay.track(animator: Animator, id: string): AnimationTrack
	local byId = cache[animator]
	if not byId then
		byId = {}; cache[animator] = byId
		animator.Destroying:Once(function() cache[animator] = nil end)
	end
	local tr = byId[id] or animator:LoadAnimation(animFor(id))
	byId[id] = tr; return tr
end
function AnimPlay.preload(animator: Animator?, ids: { string })
	local list = {}; for _, id in ids do table.insert(list, animFor(id)) end
	ContentProvider:PreloadAsync(list) -- preload Animation instances, not strings
	if animator then for _, id in ids do AnimPlay.track(animator, id) end end
end
-- Core has enum value 1000 but blends lowest; never compare .Value directly.
function AnimPlay.rank(p: Enum.AnimationPriority): number
	return p == Enum.AnimationPriority.Core and -1 or p.Value
end
-- One connection per (track, marker); swap handler table per play.
local mState: { [AnimationTrack]: any } = setmetatable({}, { __mode = "k" }) :: any
local function setMarkers(tr: AnimationTrack, handlers: { [string]: (string) -> () })
	local st = mState[tr] or { h = {}, c = {} }; mState[tr] = st; st.h = handlers
	for name in handlers do
		if not st.c[name] then
			st.c[name] = tr:GetMarkerReachedSignal(name):Connect(function(v: string)
				local fn = st.h[name]; if fn then fn(v) end
			end)
		end
	end
end
local tokMap: { [AnimationTrack]: number } = setmetatable({}, { __mode = "k" }) :: any
local connMap: { [AnimationTrack]: RBXScriptConnection } = setmetatable({}, { __mode = "k" }) :: any
function AnimPlay.play(animator: Animator, id: string, o: any): (AnimationTrack, (number?) -> ())
	o = o or {}
	local tr = AnimPlay.track(animator, id)
	local tok = (tokMap[tr] or 0) + 1; tokMap[tr] = tok
	if o.priority then tr.Priority = o.priority end
	if o.looped ~= nil then tr.Looped = o.looped end
	setMarkers(tr, o.markers or {})
	tr:Play(o.fade or 0.1, o.weight or 1, o.speed or 1)
	if o.duration then
		local function fit()
			if tokMap[tr] == tok and tr.Length > 0 then tr:AdjustSpeed(tr.Length / math.max(o.duration, 1e-3)) end
		end
		if tr.Length > 0 then fit() else task.spawn(function()
			local dl = os.clock() + 3; while tr.Length <= 0 and os.clock() < dl do task.wait() end; fit()
		end) end
	end
	if connMap[tr] then connMap[tr]:Disconnect() end
	connMap[tr] = tr.Ended:Connect(function() -- Ended replaces deprecated Stopped
		connMap[tr]:Disconnect(); connMap[tr] = nil
		if tokMap[tr] == tok then setMarkers(tr, {}); if o.onEnded then o.onEnded() end end
	end)
	return tr, function(fade: number?)
		if tokMap[tr] == tok and tr.IsPlaying then
			setMarkers(tr, {}); tr:Stop(fade or 0.1); if o.onStopped then o.onStopped() end
		end
	end
end
-- Overlapping-safe hit-stop (0.04-0.1 s): keeps original speed; latest token restores.
local frozen: { [AnimationTrack]: { speed: number, tok: number } } = {}
local hsSeq = 0
function AnimPlay.hitStop(tracks: { AnimationTrack }, seconds: number)
	hsSeq += 1; local mine = hsSeq
	for _, t in tracks do
		if frozen[t] then frozen[t].tok = mine else frozen[t] = { speed = t.Speed, tok = mine } end
		t:AdjustSpeed(0)
	end
	task.delay(seconds, function()
		for t, f in frozen do
			if f.tok == mine then frozen[t] = nil; if t.IsPlaying then t:AdjustSpeed(f.speed) end end
		end
	end)
end
-- Phase-synced crossfade (Play first; TimePosition only sets while playing).
function AnimPlay.crossfade(from: AnimationTrack?, to: AnimationTrack, fade: number, keepPhase: boolean?)
	if from == to then return end
	local ph = (keepPhase and from and from.IsPlaying and from.Length > 0) and (from.TimePosition / from.Length) or nil
	if not to.IsPlaying then to:Play(fade) end
	if ph and to.Length > 0 then to.TimePosition = ph * to.Length end
	if from and from.IsPlaying then from:Stop(fade) end
end
return AnimPlay
```

### Default Animate Swap, ToolNone, and Clip Resolution
- **Default Animate swap:** Edit `Animate/<folder>/<Animation>.AnimationId` on the server in `CharacterAppearanceLoaded` (not `CharacterAdded`), then `t:Stop(0)` all playing tracks.
- **Suppress `toolnone`:** On client `animator.AnimationPlayed`, call `track:AdjustWeight(0.001, 0)` when `track.Animation.Name == "ToolNoneAnim"`.
- **Clip resolution:** Published `<Name>Id` attribute -> Lua player for unpublished `KeyframeSequence`s -> Studio-only `AnimationClipProvider:RegisterAnimationClip` (replaces deprecated `KeyframeSequenceProvider`; never ship). Tag `<Clip>Upper` (`IsUpperCopy = true`) to prevent duplicate VFX hooks.
- **Gotchas:** Default `fadeTime` is `0.1 s` (pass `0` before ragdoll/death); `AdjustSpeed` does not shorten real-time fades; derive clip `duration` and server hit windows from one config.

## Animation Terminology and API Disambiguation

Quick disambiguation of commonly confused Roblox animation terms and engine contracts:

- **Priority vs Weight:** `Core < Idle < Movement < Action < Action2 < Action3 < Action4`. `Core` has enum value `1000` yet blends lowest—never compare `.Value` directly. Priority decides who claims weight budget first; a weight-1 `Action` track completely hides a `Movement` track on every joint it keys, leaving unkeyed joints (e.g., legs on an upper-body copy) to lower priorities.
- **`WeightCurrent` vs `WeightTarget`:** Both are not replicated; `WeightTarget` is read-only. Passing weight to `Play`/`AdjustWeight` sets the target reached over `fadeTime`; read `WeightCurrent` for the live blended value.
- **`Stopped` vs `Ended`:** `AnimationTrack.Stopped` is deprecated and fires when stop is requested (while the track still fades out and advances time). `AnimationTrack.Ended` fires only after the fade finishes and the track stops affecting the rig—use `Ended` for cleanup.
- **`KeyframeSequence` vs published `Animation` vs `CurveAnimation`:** `KeyframeSequence` and `CurveAnimation` are data instances in the place; only a published `Animation` asset ID plays live through the engine `Animator` (Studio-only registration via `AnimationClipProvider` / legacy `KeyframeSequenceProvider` never works in live games).
- **`Motor6D` vs `AnimationConstraint` vs `Bone`:** All three receive `Transform` from `Animator`. `Motor6D` is rigid; `AnimationConstraint` (Avatar Joint Upgrade) supports force-based active ragdoll when `IsKinematic = false`; `Bone` deforms skinned meshes with no physics assembly. Do not write `Motor6D`-only code for R15 avatars.
- **Stub vs Animation:** A baked stub is a marker-only `KeyframeSequence` whose `Pose` instances are stripped into a binary attribute; the engine `Animator` plays nothing on it—it requires a Lua keyframe player.
- **Animation LOD vs Mesh LOD:** Animation LOD (`Animator.EvaluationThrottled`) skips evaluation/writes on distant or off-screen rigs; mesh LOD swaps geometry detail. Never read limb world positions from distant characters for server gameplay.
- **Hit-stop vs Slow motion:** Hit-stop is a brief local freeze (`0.04–0.1 s`) on attacker and target only; never slow all tracks globally on a multiplayer server.
- **`IKControl` vs Baked IK:** `IKControl` solves only at runtime and never writes keyframes into exported clips; bake offline if you need editable keys.
- **Telegraph (`Tele`):** Gameplay timing data owned by the server, not merely a cosmetic client marker.

## Moon Animator 2 Save Format Import Export and Camera Tracks

### Native Save Schema and Joint Math

Moon Animator 2 (Creator Store `4725618216`; defaults `60` fps, `300` frames, limits `60..216,000` frames) stores project files under `ServerStorage.MoonAnimator2Saves.<FileName>` (superseding legacy `xSIXxAnimationSaves`, `MoonAnimationSaves`, and `MoonAnimatorExport`):

- **Root & child tree:** Each save is a `StringValue` (**not** playable or uploadable directly) holding JSON `{ Items: [{ Path: { ItemType, InstanceTypes, InstanceNames } }], Information: { Created, Modified, Length, Looped, FPS?, ExportedPriority } }`, where `InstanceNames[1] == "game"`. It supports `72` `ItemType`s (`Rig`, `Camera`, `BasePart`, `Model`, `Motor6D`, `AnimationConstraint`, `IKControl`, `FaceControls`, `Humanoid`, `ParticleEmitter`, `Sound`, `Beam`, `Trail`, `Light`, `Lighting`, post-FX, UI). Child folders are numbered by 1-based item index (`"1"`, `"2"`, ...):
  - **Rig tracks:** `"Rig"` -> `"_joint"` folders containing `_hier` (dot-separated `Part1` path), `default` (`CFrameValue` rest pose), and `_keyframes/<startFrame>/{Values/<offset>, Eases/<offset>/{Type, Params}}`.
  - **Property & event tracks:** `<PropertyName>/{default?, <startFrame>/{Values, Eases}}` (non-`ValueBase` types use a `Value` attribute plus sibling type markers like `EnumType`, `ColorSequence`, `NumberSequence`); events live in `MarkerTrack/<startFrame>/{name, width, KFMarkers/<val>/{Val}}`.
- **C1-inverted joint storage:** Moon stores joint poses in inverted C1 form (`default * Transform^-1`); runtime readers reconstruct `Motor6D.Transform = storedValue:Inverse() * default`.
- **Critical save traps:** Never name an animated instance purely numeric (like `"1"`), which collides with item-index folder names and corrupts saves. Deleting or renaming referenced targets throws an open error (`attempt to index nil with 'CFrame'`).

### Import, Export, Camera Tracks, and Programmatic Caveats

- **Importing (`Shift+I`, "Import to Rig"):** Accepts **`KeyframeSequence` only**—selecting a `CurveAnimation` or a published animation ID without place permission silently does nothing. Placing a local `KeyframeSequence` in `ServerStorage` bypasses permission errors; imported times snap to the file's FPS grid.
- **Exporting rigs (`5`, "Export Rigs"):** Writes one `KeyframeSequence` per rig inside `<Rig>.AnimSaves` (non-rig projects report no exportable items). Moon's `13` easing styles × `4` directions (`In`, `Out`, `InOut`, `OutIn`, including `Sine`, `Quad`, `Quart`, `Quint`, `Expo`, `Circ`, `Back`, `Sextic`) are baked into dense in-between keys for styles Roblox lacks. **Three export gotchas:** (1) File FPS is not preserved—a `12 fps` stepped feel plays smoothly at `60` unless keyed with `Constant`; (2) playback diverges if runtime rig scale differs from export scale; (3) an Event track's own `Name` does **not** export as a `KeyframeMarker`—add key/value rows in the **Events** tab (`Code Begin`/`Code End` run in Studio preview only).
- **Camera export is NOT a `KeyframeSequence`:** Moon exports cameras as a `Folder` (`FOV`, per-frame `Frames` `CFrameValue`s at file FPS, `Settings`) driven relative to a `Camera Reference` part (`Camera.CFrame = ref.CFrame * Frames[f].Value` on `RenderStepped`).
- **Missing IK & `Easy Weld` trap:** Moon Animator 2 has **no built-in IK posing solver** (`IKControl` is only an animatable property item). When welding weapon/prop parts via `Easy Weld`, enable **Animatable** to create a `Motor6D` (plain `Weld`s cannot animate). Moon's `Character Inserter` provides `Motor6D` `R6`/`R15`/`Old R15` templates when default `AnimationConstraint` avatars interfere with legacy workflows.
- **Programmatic access & runtime players:** `_G.MoonGlobal` is reachable from `execute_luau` but undocumented and version-fragile across plugin builds—treat it as read-only inspection only, author standard `KeyframeSequence`s for Moon import, or use open-source/community players (`Moonlite`, `Moon2Cutscene` with `Bones` and `AnimationConstraint` support) when playing multi-track Moon saves at runtime.

## 2026 Roblox Animation Pipeline Open Cloud and Runtime Probes

### 2025–2026 Engine, Importer, and Upload Changes

- **Avatar Joint Upgrade (AJU):** Default-enabled for R15 (`StarterPlayer.AvatarJointUpgrade = Default`), superseding `Motor6D` on R15 avatars (R6 stays `Motor6D`).
- **ACE Importer rewrite:** Uses Import 3D backend with `.fbx` and `.gltf`/`.glb` support, multi-clip import, auto-save to `ServerStorage.RBX_ANIMSAVES`, `Rig Scale` (`1 stud = 0.28 m`), `Rest Pose Source` (`Imported Rig` vs `Zeroed Rotations`), and `Rig Type` (`R15` or `Custom`—no `R6` option). Avoid naming a mesh identically to a bone (converts to zeroed-rotation `Motor6D` or deletes the bone); `{Name}_Geo` auto-binding works for R15 only.
- **Adaptive Animation R6 FBX regression:** Adaptive Animation can break Blender/FBX R6 imports (`Torso` animation fails to move), though script-authored R6 `KeyframeSequence`s drive `RootJoint` normally; community workaround is disabling `Workspace.Retargeting`.
- **Permissions, Open Cloud, and Marketplace Packs:** Animation permissions can be granted cross-owner via Creator Hub (animations remain Restricted, never Open Use). Legacy cookie upload (`data.roblox.com/ide/publish/UploadNewAnimation`) is retired—use **Open Cloud Assets API v1** (`POST /assets/v1/assets`, `assetType = "Animation"`, max `20 MB`, `asset:read` + `asset:write`), sending Content-Type **`model/x-rbxm` for both `.rbxm` and `.rbxmx`** (`model/x-rbxmx` returns HTTP `400`; Studio-serialized files are safest). **Animation Graphs** live under `RBX_ANIMSAVES`. **Marketplace Animation Packs** are R15 `CurveAnimation`-only (`<= 10 s`/clip, `8–9` clips, validator rejects part translations `> 1.5` studs).
- **Preview API & `AuthorityMode`:** Use `AnimationClipProvider:RegisterAnimationClip` / `RegisterActiveAnimationClip` (`active://`) instead of deprecated `KeyframeSequenceProvider`. The target rig must be parented inside `Workspace` (`DataModel`) or `track.Length` stays `0`, and preview registration fails under `Workspace.AuthorityMode = Server`.

### Live Runtime Easing Probes, `StepAnimations`, Default `Animate`, and Bridges

- **Measured runtime easing (`0° -> 90°` over `1 s`, sampled at `0.25 / 0.50 / 0.75 s`):**
  - `Linear`: `21.6° / 45.0° / 68.4°` (nlerp causes up to `~3.5°` drift on a `58°` step—keep authored steps `< 30°` to stay within `~1°` of Blender).
  - `CubicV2`: `In = 1.4 / 11.2 / 38.0`, `Out = 52.0 / 78.8 / 88.6`, `InOut = 5.6 / 45.0 / 84.4`.
  - Legacy `Cubic` (deprecated): `In = 52.0 / 78.8 / 88.6`, `Out = 1.4 / 11.2 / 38.0` (reversed!).
  - `Constant`: `Out = 0 / 0 / 0` (holds), `In = 90 / 90 / 90` (snaps immediately).
  - `Bounce`: `Out = 42.5 / 68.9 / 87.5`, `In = 2.5 / 21.1 / 47.5`; `Elastic`: `Out = 82.0 / 91.4 / 90.5`, `In = 0.5 / 1.4 / 8.0`.
  - Contrary to outdated doc warnings, `CubicV2`, `Bounce`, and `Elastic` all match `TweenService` `In`/`Out` direction; only legacy `Cubic` is inverted. Leave deprecated `PoseBase.Weight` / `Pose.MaskWeight` at defaults and use `AnimationTrack:AdjustWeight`.
- **Edit-mode `StepAnimations` gotchas:** Calling `track:Stop()` in Edit mode takes effect only after the **next** `StepAnimations` call. Scrubbing a non-looping track onto its exact final frame sticks it on the `Animator` so it keeps posing the rig. Wait a frame after `Play()` before relying on `StepAnimations(0)`.
- **Default `Animate` script quirks & IDs:** Override default clips code-free via Studio `Avatar Settings > Movement > Custom Clips`. R6 `Animate` (`idle` `180435571`/`180435792`, `walk` `180426354`, `jump` `125750702`, `fall` `180436148`, `climb` `180436334`, `sit` `178130996`, `toolnone` `182393478`, no swim) plays **only `walk`** (never `run`) and applies `speed / 14.5` speed scaling **only when the ID equals default `180426354`** (custom R6 walks stay at `1x` unless scripted). R15 defaults: `idle` `507766388`/`507766666`, `walk` `913402848`, `run` `913376220`, `jump` `507765000`, `fall` `507767968`, `climb` `507765644`, `swim` `913384386`/`913389285`, `sit` `2506281703`, `mood` `14366558676`.
- **Blender bridges:** Legacy Den_S (Blender `2.80`, base32 `.obj` metadata, no skinned meshes) breaks on Blender `4.3+/5.0`. Use **Cautioned RBXMonkey** (`v3.1.2+`, GPL-3.0, Blender `4.2–5.2`, Studio `16708835782`), which supports clipboard, zlib `.rbxanim`, and localhost port `31337` live sync, preserves `CubicV2`/`Bounce` (except `InOut`), face controls (`"fc"`), and deform-bone rigs.
