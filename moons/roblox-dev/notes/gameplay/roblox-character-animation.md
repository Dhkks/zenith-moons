---
title: Roblox Character Animation reference
---

<!-- tldr:start -->
Roblox R6 and R15 character animation authoring and validation reference: authentic Studio-derived rigs (Aeresei R6 IK+FK V2.22 and Cautioned R15 Motor6D/skinned FBX), Blender MCP persistent-session rules and security boundaries, Pose Mode keyframing and Bezier Graph Editor polish, stud-calibrated foot-drift and loop-seam gates, .rbxanim vs FBX export, centisecond-accurate GIF preview encoding, Studio MCP playback verification, and custom Luau animation data hygiene (Euler wrap, joint holes, easing spikes).
<!-- tldr:end -->

## Authentic Rigs Toolchain and Security Boundaries

### Required Stack and Authentic Rigs

Never animate block proxies, generated models, or generic humanoids—only authentic Studio-derived Roblox rigs:

- **R6:** **Aeresei R6 IK + FK Blender Rig V2.22** (DevForum topic `3586405`; download directly from original attachments—no redistribution license; pinned `.blend` SHA-256 `ff75c44b...edcdc8`, matching zero-script Studio `.rbxm` SHA-256 `a85e1ce1...93444`). Contains `__PrimaryArmature` (`_Rbx_R6_Rig_` marker, `MasterControl`, `LowerTorso-FK`, `*-IK`/`*-FK`, pole targets, head target) driving constrained `InternalArmature` (`HumanoidRootPart`, `Torso`, `Head`, `Left/Right Arm`, `Left/Right Leg`). **Forward direction is Blender `+Y`** (older `-Y` front cameras show the back).
- **R15 / Custom Avatar (Motor6D):** Create stock R15 via Studio Rig Builder (or select the target avatar via Studio MCP `inspect_instance`) and transfer with **Cautioned's Blender Animations (ultimate edition)** Studio plugin (Creator Store asset `16708835782`) + **Blender Animations Importer/Exporter 2.6.3** add-on (GPL-3.0-or-later, release `6ed4dca`, zip SHA-256 `218b5e43...`). Preserve the rig-named `__*Meta` empty carrying `RigMeta` inside the shared `RIG:` collection plus bone custom properties (`is_transformable`, `transform`, `transform1`, `nicetransform`). Roblox's official skeleton-only R15 template is reference material only, not a visible character.
- **Skinned R15 (FBX):** Must originate from a verified Studio export with visible armature-deformed meshes; matching bone names alone never qualify.
- **Toolchain versions:** Blender `4.5+` (`4.5 LTS` recommended), Blender MCP `1.6.4` (localhost, telemetry disabled), external Python Pillow `>= 10, < 13` (not needed inside Blender), Roblox Studio MCP.

### Security and Session Boundaries

- **Persistent interactive Blender GUI only:** Connect to an already-open interactive Blender GUI through Blender MCP. Never spawn disposable or `--background` Blender processes and never call `bpy.ops.wm.quit_blender()` (tears down native render state unrecoverably).
- **Untrusted `.blend` hygiene:** Open third-party `.blend` files with **script auto-execution disabled**. Audit embedded text blocks, drivers, and handlers before running any rig script; never click "Allow Execution" on unverified files. Always save an incremented working copy—never overwrite cached rig masters.
- **Cautioned 2.6.3 network boundary:** The add-on includes optional OAuth/asset-delivery networking and a `127.0.0.1` live-sync HTTP server with permissive CORS. Keep OAuth, online asset access, auto-connect, and live-sync OFF during authoring; enable live-sync strictly during an explicit Studio transfer window (and avoid untrusted web browsing while open), then stop it immediately. Never expose Blender MCP or live-sync beyond loopback.

## Blender MCP Posing Curves and Export

### Defaults and Posing Protocol

- **Sensible defaults:** R15 (when unspecified), `30 FPS`, in-place motion, `24–32 frames`; looping for walks/runs/idles, one-shot for attacks/jumps/emotes. For a 24-frame loop, play frames `1–24` and key a duplicate of frame `1` at frame `25` for seam/tangent verification.
- **Pose Mode only:** Keyframe `pose.bones` exclusively—never keyframe mesh objects directly (`0` mesh curves allowed). Always query exact armature names, bone names, parent hierarchy, constraints, and `rotation_mode` before posing; never rename user rig bones. Key controls on constrained rigs (`__PrimaryArmature` on R6) and deform bones on FK-only rigs. Preserve each bone's Euler `rotation_mode`; quaternion controls use normalized **WXYZ** `rotation_quaternion`.
- **Incremental pose batches:** Never generate an entire animation in one monolithic Python call. Pose in order: Torso/hips -> Legs/foot contacts -> Arms -> Head/secondary. After each key pose or body-group batch: (1) query resulting bone transforms; (2) render front and side views from an export-excluded `Review` collection; (3) visually critique balance, silhouette, weight, arcs, and contacts (trust the rendered image over numbers if they disagree); (4) fix issues before moving on.
- **Graph Editor polish:** Use `CONSTANT` interpolation while blocking, then switch to `BEZIER` (auto-clamped baseline) with deliberate slow-in, slow-out, anticipation, follow-through, overlap, and stylized silhouette exaggeration. **Zero `LINEAR` or `CONSTANT` keys may remain in the final animation.**

### Stud Calibration and Numeric Completion Gates

Never guess scale from nominal "R15". Measure a known span on the rig in Studio (`studio_distance_studs`) and the matching span in Blender (`blender_scene_distance`):

```text
scene_units_per_stud = blender_scene_distance / studio_distance_studs
```

Require all completion checks to pass before export:
- `0` mesh-object animation curves; `0` final `LINEAR`/`CONSTANT` keys.
- Max planted-foot drift during contact intervals: **`<= 0.02 studs`** (converted via `scene_units_per_stud`).
- Loop seam match (frame `1` vs duplicated frame `N+1`): location delta `<= 0.0001` scene units, rotation `<= 0.1 deg`, scale `<= 0.0001`, tangent slope `<= 0.001` value/frame.

### Export Routing: `.rbxanim` vs Skinned FBX

Exclude helper controls, unrelated actions, and the `Review` collection (cameras/lights) from export:

- **Motor6D part rigs (R6 V2.22 & Cautioned R15):** Export to **`.rbxanim`** via Cautioned's `object.rbxanims_bake_file` (`rbxanim_export`). Do **not** export Motor6D rigs as generic FBX (loses `RigMeta` and Motor6D joint mapping).
- **Verified skinned R15 rigs (FBX):** Unit system `None`, rotation degrees, **`Z Forward`, `Y Up`**; select authentic armature + driven meshes only; **disable leaf bones**; bake at **`1` sample/frame** with **no simplification**; export **1 active action only** (disable NLA strips and all-actions); **deform bones only** with evaluated controls baked.

## Preview Media and Studio Verification

### Looping Preview GIF Specification

Render preview media ONLY after saving the working `.blend` and completing the Roblox export:

- **Framing and lighting:** For R6 V2.22 (facing `+Y`), use a fixed 3/4-front orthographic camera at `512x512`, location `(6.8, 8.8, 4.8)`, target `(0, 0, 2.55)`, ortho scale `6.4`, with three area lights (key, fill, rim) inside the export-excluded `Review` collection.
- **Frame range:** Render playback frames only (`1–24` for a `1–25` keyed loop) to identical RGB PNGs inside the persistent Blender GUI session—never substitute a screen recording.
- **Encoding (external Python Pillow `>=10,<13`):** Build one shared adaptive 256-color median-cut palette across all frames, Floyd-Steinberg dithering, `loop = 0`, `disposal = 2`, `optimize = False`.
- **Exact centisecond pacing:** GIF delays store integer centiseconds (`10 ms` ticks). Distribute remainders across frames instead of independently rounding each frame—for `24` frames at `30 FPS`, use `[30, 30, 40] * 8` ms = exact `800 ms` (`30.0 FPS` average). Reopen the saved GIF to verify frame count, dimensions, total duration, `loop == 0`, and `disposal == 2`.

### Roblox Studio MCP Validation

After importing the `.rbxanim` or FBX into Studio:
1. Inspect the target rig (`inspect_instance`) to verify `Humanoid`/`Animator` and intact `Motor6D` or `Bone` hierarchy.
2. Use `execute_luau` and `start_stop_play` to load the `Animation` onto the rig's `Animator`, play it at `1.0x` and `0.25x` (`track:AdjustSpeed(0.25)`), and check loop seams, foot planting, and contact timing.
3. Capture viewport checks with `screen_capture` / `video_capture` and inspect `get_console_output` for asset load or bone-binding warnings.

## Animation Data Hygiene and Load Validation

When building custom Luau keyframe players (writing `Motor6D.Transform`) or converting procedural/JSON pose tables in Roblox, three data bugs produce glaring visual glitches that are easy to miss at full speed and obvious at `0.25x`:

1. **Euler `±180 deg` wrap:** Linearly interpolating Euler angles from `+170 deg` to `-170 deg` spins `340 deg` the wrong way across `0` for 1–2 frames. **Fix:** Convert poses to `CFrame` at load time and interpolate with `CFrame:Lerp` (shortest-arc quaternion slerp, zero gimbal lock). If interpolating scalar angles directly, wrap the delta using Luau's floored `%`:

```lua
--!strict
local TAU = 2 * math.pi
local function angleDelta(a: number, b: number): number
	return (b - a + math.pi) % TAU - math.pi
end
local function lerpAngle(a: number, b: number, t: number): number
	return a + angleDelta(a, b) * t
end
```

2. **Sparse joint holes:** Authoring tools often omit unchanged joints on intermediate keyframes. A naive two-key sampler reads `nil` and snaps that limb to `CFrame.identity` (rest pose) for one interval. **Fix:** Run a load-time `fillHoles(keys, jointNames)` pass that fills every missing joint by `CFrame:Lerp` between its nearest `before` and `after` keys using `t = (key.time - before.time) / (after.time - before.time)` (or holds the single available neighbor at track ends).
3. **Cubic ease-in on fast wide arcs:** Applying `t^3` over `0.2 s` at `30 FPS` (`6` frames) dumps **`70%`** of the motion into the last 2 frames (`~105 deg` of a `150 deg` slash teleports across the screen). For arcs `< 0.25 s`, use quadratic ease-in or insert an explicit mid-swing key so no single `30 FPS` frame carries more than `35%` of the rotation.

### Load-Time Validator (`execute_luau` QA Gate)

Run an automated validator at require/load time in Studio to catch all three defects before shipping:
- Warn on any adjacent Euler channel jump `> 180 deg`.
- Log and auto-fill any joint omitted from a keyframe.
- Sample every interval at `30 FPS` and warn if any single frame exceeds **`40%`** of a `> 90 deg` total joint swing.
- Always review fast melee/jump clips at **`30 FPS`** and **`0.25x`** playback speed.

## Authoring vs Export Contract and Blender 5 Slotted Actions

### Editable Curves vs Baked Transport Samples (Gate Correction)

Keep authoring convenience separate from export transport:

- **Sparse Bezier is an authoring default, not an export rejection gate:** Dense baked `LINEAR` samples, deliberate linear steady motion/contact compensation, and stepped `CONSTANT` anime accents are completely valid in final exports whenever evaluated motion, contacts, and midpoint error checks pass. Never apply ease-in/out per baked interval or convert baked `LINEAR` keys back to `BEZIER` (causes velocity ripple and overshoot).
- **Midpoint and loop-velocity validation:** Validate source vs imported Roblox playback at both sample timestamps and **midpoints** around impacts, foot contacts, and peak angular velocity; raise sample density until tolerances pass. For loops, verify one-sided endpoint velocities (`P'(0+) ≈ P'(T-)`) and contact states—Blender's cyclic-intent flag does not auto-cycle, and its cyclic range duplicates frame `1` at `N+1` (retain closing key for export duration semantics if required, omit from preview GIF frames).
- **Roblox easing & curve boundaries:** `Pose.EasingStyle` uses `Enum.PoseEasingStyle` (`Linear`, `Constant`, `CubicV2`, `Bounce`, `Elastic` + `In`/`Out`/`InOut`), **not** `TweenService`'s larger `Enum.EasingStyle` (`Sine`, `Quad`, `Quart`, `Quint`, `Exponential`, `Circular`, `Back` must be sampled/baked). Never use deprecated `Enum.PoseEasingStyle.Cubic` (inverted `In`/`Out` math). `FloatCurveKey` `Cubic` segments use **Hermite** slopes (`RightTangent`/`LeftTangent` in channel-units/s)—Blender Bezier handle times do not transfer by raw slope copy without reparameterization or sampling.
- **Audit-tool caveats and provenance:** When using legacy Bezier-only auditors (`audit_action`), pass explicit `loop_required` and `contacts_required` booleans, specify `review_front_direction` for non-R6 rigs (`+Y` default is R6 V2.22 only), and report interpolation-only warnings alongside independent source-vs-import error checks instead of breaking a valid bake. If live-sync fails on Motor6D R15 transfers, fall back to OBJ import; verify rig provenance (`community-r6-ik-fk-control-rig`, `studio-motor6d-import`, `studio-or-fbx-skinned-r15`, never proxy/unverified). For R6 V2.22 cross-machine working-copy recovery (machine-local 32-byte HMAC lineage key), open the older `.blend` with auto-execution off and append **only** the named armature `Action` datablock into a fresh master copy.

### Blender 4.4+/5.x Slotted Actions and MCP Tooling

Blender 5.0 removed `action.fcurves`, `action.groups`, `action.id_root`, `context.space_data.action`, `bones[i].select`/`.hide`, and `BLENDER_EEVEE_NEXT` (renamed back to `BLENDER_EEVEE`):

- **Slotted channelbags:** Actions now store curves in `Action -> slots` + `layers[] -> strips[] -> channelbags[] -> fcurves`. Bind **both** `ad.action` and `ad.action_slot = slot` explicitly (`act.slots.new(id_type="OBJECT", name=...)`), and access F-curves via `bpy_extras.anim_utils.animdata_get_channelbag_for_assigned_slot(ad)` or `action_ensure_channelbag_for_slot(action, slot)` with `group_name=` (replacing `action_group=`). Use `render.fps / render.fps_base` for effective FPS.
- **Keyword-only `keyframe_insert` and quaternion handles:** In Blender 5.1+, all arguments to `keyframe_insert(data_path, *, index=-1, frame=...)` after `data_path` are keyword-only. Because Blender interpolates quaternion channels per component rather than true SLERP, call `q.make_compatible(prev_q)` (`q_prev · q_curr >= 0`) before keying. When fixing hemisphere flips on editable Bezier curves, **negate Bezier handle values alongside the flipped key components** (or rebake all 4 components together)—negating key values alone corrupts handles. Insert intermediate keys for intentional multi-turn rotations.
- **Rendering and baking changes:** Set `ImageFormatSettings.media_type` (`"IMAGE"`/`"VIDEO"`) **before** `file_format` (`"FFMPEG"`). Viewport playblast (`bpy.ops.render.opengl`) fails in headless `-b` mode (needs `temp_override` in GUI); use `BLENDER_WORKBENCH` + `bpy.ops.render.render(animation=True)` for headless previews. Bake constraints via `bpy.ops.nla.bake(..., bake_types={'POSE'}, channel_types={'ROTATION', 'LOCATION'})`—omit `SCALE` (Roblox ignores bone scale) and call `scene.frame_set(f)` before reading/setting `pose_bone.matrix`.
- **Blender MCP choice:** `ahujasid/mcp-for-blender` (MIT, port `9876`) excels for animation via `look(mode="frames", frame_count=2..12, shading="xray")`. Official Blender Lab MCP (`Blender 5.1+`, GPL-3.0) offers bundled 5.x API docs but lacks frame-strip capture and **clashes on default port `9876`**.

## R15 Rig Calibration Two-Bone Orientation and Native Studio Pitfalls

### Model-Wide Graph Discovery, Matrix Algebra, and Empirical Calibration

Never hardcode R15 rest offsets or guess rotation signs across avatars:

- **Kinematic graph discovery:** Standard R15 has `15` body parts plus `HumanoidRootPart`. Traverse `Motor6D` and `AnimationConstraint` model-wide (storage `Parent` != kinematic parent); reject null endpoints, cycles, duplicate incoming edges, or disconnected chains, and fail closed. Target FK/IK obeys `Wchild = Wparent * A0 * T * inverse(A1)` and `T = inverse(A0) * inverse(Wparent) * Wchild * A1` (`A0/A1` = `C0/C1` or `Attachment0/1.CFrame`). Cache the full evaluated tree before writing and keep non-root joints rotation-only (note force-based `AnimationConstraint` with `IsKinematic = false` can lag targets).
- **Blender pose-delta math:** With rest matrix `B` (`Bone.matrix_local`) and posed matrix `P` (`pose_bone.matrix`, multiply by `armature.matrix_world` once for world), unconstrained local delta is `D = inverse(Bc) * Bp * inverse(Pp) * Pc` (root: `Pc = Bc * D`). Do not equate `matrix_basis` with evaluated pose under constraints or blindly apply armature transforms/bone rolls.
- **Anatomical basis, pivot math, and mirroring:** Build `U = normalize(pelvis->head)`, orthogonalize `R` (L->R landmarks) against `U`, `F = normalize(U x R)`, and verify `F` via an independent front witness (face/metadata, never camera). Proper Roblox orientation is **`[R, U, -F]`** (`LookVector = -Z`; `[R, U, F]` is a negative-determinant reflection). With `J = Wparent * A0`, pre-offset `R(aLocal, θ) * Tbase` uses `aLocal = inverse(rot(J)) * aW` while post-offset `Tbase * R(aLocal, θ)` uses `aLocal = inverse(rot(J * Tbase)) * aW`. Mirror via reflection conjugation (`S * R * S`) + reflected position, remapping L/R and re-solving against target bind frames—never negate all Eulers.
- **Empirical `+/-eps` & twist calibration:** Apply `+eps` and `-eps` separately from the same baseline on a clone and check opposite displacement. Because `a x (x - p)` vanishes along the twist ray, verify axial twist/yaw using **two noncollinear landmarks or orientation vectors** and preserve oblique axes. Calibrate neutral, L/R shoulders, elbows, forearm twist, hips/knees/ankles, and torso turn (including turned root) before full authoring.

### Two-Bone Orientation, Sole Lock, Reaches, FACS, and Native Studio Pitfalls

- **Two-bone IK & foot-sole lock:** Measure `L1 = |jMid.a0.Position - jProx.a1.Position|` and `L2 = |jDist.a0.Position - jMid.a1.Position|`, clamp reach to `[|L1 - L2| + eps, (L1 + L2) * 0.996]` (reporting residual against the *original* target), transport the prior bend vector across collinear pole singularities, and complete 3D orientation with a second witness before recovering `T`. Prevent ankle pitch/roll floor penetration by offsetting foot world target by `-(wFootRot * Vector3.new(jAnkle.a1.X, -footSize.Y * 0.5, jAnkle.a1.Z))` before computing ankle position.
- **Straight reaches through torso turns:** Separate hand trajectory, elbow extension, palm orientation, shoulder clearance, and aim space; solve proximal-to-distal against evaluated parents; sample unmodified source before batch edits; check perpendicular side and top views (camera-axis foreshortening hides bent arms).
- **`EulerRotationCurve` probe & FACS presets:** Probe an isolated unparented `EulerRotationCurve` with a quarter-turn via `GetRotationAtTime` to verify angular units and always set `RotationOrder` explicitly. `Head.FaceControls` `[0..1]` recipes (verify per-rig support): **Blink** (`Left/RightEyeClosed = 1.0`, `LeftCheekRaiser = 0.15`), **Duchenne Smile** (`LipCornerPuller = 0.8`, `CheekRaiser = 0.55`, `JawDrop = 0.15`), **Combat Roar** (`Corrugator = 0.9`, `BrowLowerer = 0.85`, `NoseWrinkler = 0.6`, `JawDrop = 0.75`, `LowerLipDepressor = 0.7`), **Shock/Hit** (`Inner/OuterBrowRaiser = 0.9/0.85`, `EyeUpperLidRaiser = 0.8`, `JawDrop = 0.65`), **Saccades** (`EyesLook*` leading head turns `2–4` f).
- **Native Studio pitfalls & boxing cues:** (1) Stock R15 spawns with `15` `AnimationConstraint`s (`C0/C1/Part0/Part1` are read-only—use `Attachment0/1`; convert to `Motor6D` on a backup clone only when needed, copying full `Attachment0/1.CFrame` rotations). (2) `rig.AnimSaves` can be an `ObjectValue`—follow `.Value` and anchor new one-shot clips at the existing idle `t = 0` pose. (3) For Edit preview posing, compute the full world-CFrame cache, anchor parts, **and** write `constraint.Transform` so constraints don't fight part writes. (4) For stationary runtime `Animator` clones, unanchor all parts **except `HumanoidRootPart`**. (5) `RegisterKeyframeSequence` leaves `TimePosition == 0` in Edit—verify playback in Play mode or via `StepAnimations`, and `return HttpService:JSONEncode(report)` from `execute_luau`. (6) In Blender static checks, cancel playback (`screen.is_animation_playing` -> `animation_cancel`), bind action+slot, call `frame_set`, and update the view layer. (7) Boxing cues: staggered knees, mobile rear heel (never lock full sole flat on rear cross), straight wrist at impact (no late throwing snap), no jab/hook pullback telegraphs, duck via knee flexion not waist fold.

## R6 Motor6D Matrices V2.22 Controls Multi-Easing and Phantom Bends

### Canonical Stock R6 `Motor6D` Rest Geometry

Stock R6 has `6` rigid parts (`Torso` `2x2x1`, `Head` `2x1x1` or `1x1x1` mesh, `HumanoidRootPart` `2x2x1`, arms & legs `1x2x1`; arms centered at `X = ±1.5`). Verify on the target rig; canonical stock `C0`/`C1` rest transforms (position + EulerXYZ degrees):

- `RootJoint` (`HRP -> Torso`): `C0 (0, 0, 0) (-90°, 0°, -180°)` | `C1 (0, 0, 0) (-90°, 0°, -180°)`
- `Neck` (`Torso -> Head`): `C0 (0, 1, 0) (-90°, 0°, -180°)` | `C1 (0, -0.5, 0) (-90°, 0°, -180°)`
- `Right Shoulder` (`Torso -> Right Arm`): `C0 (1, 0.5, 0) (0°, 90°, 0°)` | `C1 (-0.5, 0.5, 0) (0°, 90°, 0°)`
- `Left Shoulder` (`Torso -> Left Arm`): `C0 (-1, 0.5, 0) (0°, -90°, 0°)` | `C1 (0.5, 0.5, 0) (0°, -90°, 0°)`
- `Right Hip` (`Torso -> Right Leg`): `C0 (1, -1, 0) (0°, 90°, 0°)` | `C1 (0.5, 1, 0) (0°, 90°, 0°)`
- `Left Hip` (`Torso -> Left Leg`): `C0 (-1, -1, 0) (0°, -90°, 0°)` | `C1 (-0.5, 1, 0) (0°, -90°, 0°)`

Because shoulder and hip rest frames bake `±90° Y`, raw `Motor6D.Transform` forward limb pitch is **`+Z` on Right** and **`-Z` on Left**, while `RootJoint`/`Neck` map local `Z` up, `Y` back, `X` left. Convert intuitive character-space motion to raw R6 `Transform` via `C0rot^-1 * move * CFrame.Angles(x, y, z) * C0rot`. On rigid-leg splits of angle `phi`, compensate torso height (accounting for `1`-stud leg depth corners) with drop `2 * (1 - cos(phi)) - 0.5 * sin(phi)`.

### Aeresei R6 V2.22 Controls, Clearance, Multi-Easing, and Phantom Bends

- **V2.22 Blender control basis (`__PrimaryArmature`, world `+Y` forward, `+X` right, `+Z` up):** Keep `MasterControl` at `(0, 0, 0)` for in-place clips (`Left/RightLeg-IK` parent to `MasterControl`, not `LowerTorso-FK`). On `LowerTorso-FK`, `loc.x` = right/left, `loc.y` = up/down (`+Z`/`-Z`), `loc.z` = back/forward (`-Y`/`+Y`), `rx` `+` arches back / `-` pitches forward, `ry` `+` twists right shoulder forward. On `Left/RightArm_FK`, `loc.y` `-` raises socket, `loc.z` `+` protracts, `rx = +90°` raises horizontally forward; verify mirrored `ry`/`rz` signs via a `+20°` tip-delta probe (`LeftArm_FK` outward -> `-X`, `RightArm_FK` outward -> `+X`). On `Leg-IK`, `loc.y` `+` lifts foot and `loc.z` `-` steps forward.
- **Clearance corridors (artistic baselines, calibrate per rig):** Keep shoulder socket translation within `|lx| <= 0.06`, `|ly| <= 0.08`, `-0.08 <= lz <= +0.14` studs (gain reach via torso yaw `15–40°` and pitch `-10..-25°`), and leg IK hip-to-ankle distance within `0.65..1.96` studs. Avoid inward arm adduction near neutral pitch (`-25° <= rx <= +35°`, keep `3–12°` open); clear the torso front plane (`Y = +0.5`) with `rx >= +45..110°` and `lz >= +0.06..0.14` before crossing the chest; abduct `5–15°` outward on back-swings (`rx < -20°`). Remember centerline mid/tip sampling is a partial diagnostic, not a full OBB collision proof.
- **Blender multi-easing & orthogonal axis phase-shift:** Combine Blender's `13` interpolation modes (`CONSTANT`, `LINEAR`, `BEZIER` `AUTO_CLAMPED`, `SINE`, `QUAD`, `CUBIC`, `QUART`, `QUINT`, `EXPO`, `CIRC`, `BACK` `0.6–1.35`, `BOUNCE`, `ELASTIC`) across orthogonal axes to create curved 3D arcs with zero extra keys—for example, pair `CUBIC EASE_OUT` on arm opening abduction (`ry`) + protraction (`lz`) with `QUART EASE_IN` on forward pitch (`rx`) so the arm clears the chest early, or pair `QUAD EASE_OUT -> QUAD EASE_IN` foot lift (`ly`) with `CUBIC EASE_IN_OUT` stride (`lz`).
- **Procedural lean & phantom bends for rigid R6 limbs:**
  - **Velocity-lean overlay (`PreSimulation`):** Drive a critically damped spring (`omega = 14 rad/s`) on `RootJoint.Transform` (forward pitch `clamp(-localVel.Z * 0.008, -0.22, 0.22)`, strafe bank `clamp(-localVel.X * 0.010, -0.25, 0.25)`) with `Neck.Transform` counter-tilt `-0.65x`; capture or reset baseline each frame so overlays never compound when `Animator` pauses or throttles.
  - **Phantom knee compression:** Drop `Torso` `-0.20..-0.38` studs, pitch forward `+8..+14°`, flare stance legs `±4°` roll and `±8°` yaw, keeping hip socket offset `<= 0.14` studs.
  - **Phantom elbow swing amplification:** Wind up torso `-25°` -> snap `+30°` with a 3-axis diagonal shoulder sweep and a `1–2`-frame `+0.12`-stud socket extension along the swing vector at impact.

## Animator Limits Bones and FACS Gotchas

- **`Animator` creation & loading:** Replace deprecated `Humanoid:LoadAnimation` with `humanoid:FindFirstChildOfClass("Animator"):LoadAnimation(anim)`. Always create a single `Animator` per rig on the **server** (never client-created on player characters); use `Animator:StepAnimations` for Edit-mode previewing.
- **256-track hard cap:** Each `Animator` enforces a hard ceiling of **`256` loaded `AnimationTrack`s** (`"AnimationTrack limit of 256 tracks for one animator exceeded, new animations will not be played"`). Cache one track per clip per `Animator` instead of reloading per trigger.
- **`Animation` loading & playback:** Preload `Animation` assets via `ContentProvider:PreloadAsync`, and compute duration/speed scaling (`Length / speed`) only after `track.Length > 0`. Note that Animation Editor "Save" creates a local `KeyframeSequence` in `ServerStorage` with no asset ID until published.
- **Deprecated animation APIs:** Replace `AnimationTrack.KeyframeReached` with `AnimationTrack:GetMarkerReachedSignal(name)`. Replace `KeyframeSequenceProvider` with `AnimationClipProvider` for registering temporary clips.
- **`AdjustSpeed` gotchas:** `track:AdjustSpeed(rate)` takes effect immediately with no ramp (`> 0` forward, `< 0` reverse, `0` pause; standard run baseline = `16` studs/s). Avoid calling `AdjustSpeed` every frame on replicated characters—it generates unnecessary network traffic.
- **`AnimationController` for non-Humanoid rigs:** Use `AnimationController` + `Animator` on weapons, props, and small wildlife instead of giving every small animal a heavy `Humanoid`.
- **`Bone` animated world frame:** `Bone.CFrame` is the rest pose relative to parent, `Bone.Transform` is the animated offset, and **`Bone.WorldCFrame` returns the un-animated rest pose**—read **`Bone.TransformedWorldCFrame`** for the live animated world CFrame. Joint lookup helpers must check `Motor6D`, `AnimationConstraint`, and `Bone`.
- **`CurveAnimation`, `FaceControls`, and FACS:** `CurveAnimation` uses per-channel `RotationCurve`/`FloatCurve` instances with the same publishing/permissions as `KeyframeSequence` (UGC emotes require `CurveAnimation`, standard R15, `< 10 s`, root near origin, and no frame pops). Dynamic Heads expose `~50` numeric FACS properties on `FaceControls`: inside a `CurveAnimation`, facial channels live in a `Folder` named after the `FaceControls` instance containing one `FloatCurve` per FACS property (`JawDrop`, `LeftEyeClosed`, etc.). **FACS import rule:** never put the same FACS pose name on two frames (one frame per pose).

## IKControl Quaternions Pose Binding and Animation LOD

### `IKControl` vs Baked IK

- `IKControl` is Roblox's built-in declarative runtime IK solver with built-in smoothing. Do not confuse it with pre-baked IK animation clips: baked clips need no runtime `IKControl` overhead, while dynamic foot/hand/aim targeting uses `IKControl`.
- **Parenting rule:** The target constraint and the `IKControl` must share the same parent `Model`.

### Quaternions, `Lerp`, and Interpolation Hygiene

- **Quaternion construction:** Avoid gimbal lock on multi-axis joints (shoulders, hips) using quaternions—construct a `CFrame` directly with `CFrame.new(x, y, z, qX, qY, qZ, qW)`. Compact custom clip buffers often store rotation vectors (`axis * angle` from `CFrame:ToAxisAngle()`) or record an nlerp flag for evenly spaced linear sequences.
- **180-degree ambiguity and span limits:** `CFrame:Lerp` interpolates along the shortest arc, which becomes ambiguous near `180°` and flips between frames. Euler lerping across `180°` causes one-frame forearm spins—use wrapped angle deltas or `CFrame:Lerp`, keep baked keyframe spans `<= 0.4 s` and `< 120°`, and never solve keys independently while hoping interpolation bridges them cleanly.
- **Frame-rate-independent smoothing:** Replace constant-fraction per-frame lerp (`a:Lerp(b, 0.1)`)—which runs faster on 120–240 Hz monitors and feels sticky on pickup magnets—with `1 - math.exp(-k * dt)`. Snap camera-local particle hosts directly to the camera each frame rather than lerping them. Model designer curves as `invLerp -> clamp -> shape -> lerp` with named shapes in config.
- **Delayed replication interpolation:** Never snap networked entity positions directly on packet receipt; interpolate at a delayed render timestamp.

### `KeyframeSequence`, `Pose`, `KeyframeMarker`, and `Part0`/`Part1` Binding

- **Pose naming (`Part1`, never joint name):** `Animator` binds each `Pose` (or curve folder) to the joint whose **`Part1`** (or `Bone`) matches `Pose.Name`—naming a `Pose` `RightShoulder` instead of `RightUpperArm` fails silently. For custom weapon rigs, name the weight-0 root pose after the motors' `Part0` (e.g., `Handle`), ensure every moving piece has a named `Motor6D` with `C0`/`C1` sharing the rest world frame, and weld static pieces. Accept both `Motor6D` and `AnimationConstraint` in joint lookups.
- **Pose CFrame meaning:** `Pose.CFrame` is the joint's `Transform` relative to rest (`Part1 = Part0 * C0 * Transform * C1:Inverse()`). Avoid `AnimationTrack:Stop(0)` on rigs whose `Motor6D.MaxVelocity == 0`.
- **Instance explosion and publishing:** Every `Keyframe`, `Pose`, and `KeyframeMarker` is an `Instance`—a `2 s` clip at `30 fps` over `25` joints spawns `~1,500` `Pose` instances (and dense per-frame curves can exceed `KeyframeSequence` size). Add markers with `Keyframe:AddMarker(marker)` (`Name` = event like `Hit`/`ComboWindow`/`TrailOn`/`Footstep`, `Value` = string param). Runtime-built `KeyframeSequence`s cannot be published to an asset ID on a live server—publish offline, convert before uploading Marketplace bundles, or run a custom Lua keyframe player.

### Animation Level of Detail (LOD)

- Reduce update frequency for distant or off-screen NPC rigs and swap/toggle LOD models on the client a few times per second (not every frame).
- **Combat exception:** Never LOD a rig the player is actively fighting, even at long range (e.g., a ranged duel at `100` studs).
- **State wake-up:** Drive clips from server timestamps/attributes so late joiners, re-streamed enemies, and rigs waking from LOD sleep land on the exact current frame.

## ScaleTo StepAnimations Slerp TimePosition WeightCurrent and SmoothTime

### `Model:ScaleTo` and Animation Scaling

- `Model:ScaleTo(scale)` scales a model uniformly around its pivot—with the pivot at a tree trunk base or character feet, grounding stays intact—and is preferred over resizing parts manually.
- **Character translation mismatch:** Know whether characters are scaled via `HumanoidDescription` body-scale values or `Model:ScaleTo`, and author root/limb translation keys to match (test a `ScaleTo(2)` rig with translation keys on both root children and limbs).
- **`AnimationConstraint` gotcha:** Do **not** assume `ScaleTo` works cleanly on `AnimationConstraint`-upgraded characters—scaling them can detach or misplace limbs.

### `Animator:StepAnimations` (Offline Edit-Mode Testing)

- `Animator:StepAnimations(deltaTime)` is the only way to drive the real engine `Animator` without entering Play mode, making it essential for offline verification, baking, and A/B tests against custom Lua keyframe players.
- Step clips in Edit mode with `animator:StepAnimations(1 / 60)` and record `Motor6D.Transform` values across evenly keyed, unevenly keyed, linear, eased, large-angle, and multi-track test clips.
- **Zero-step caveat:** Avoid relying on `StepAnimations(0)` right after `Play(0)` to apply the first pose—vault tooling sources contradict on whether a `0` delta applies the initial frame; verify or advance by a small positive step.

### `Slerp` vs `KeyframeSequence` Rotation Blending

- Spherical linear interpolation (`Slerp`) rotates at constant angular velocity along the shortest arc, which is what linear `RotationCurve` keys in `CurveAnimation` document.
- **Measured `KeyframeSequence` divergence:** Unevenly keyed `KeyframeSequence` clips blend using a rotation-vector formula that can diverge from `Slerp`—measured at `9–12°` mid-segment on overhead shoulder swings and up to **`178°`** on extreme wide-turn clips (an offline rotation-vector model matched hundreds of baked clips to `0.03°` median and `0.24°` on those 15 outlier clips). Do not assume `KeyframeSequence` and `CurveAnimation` produce identical mid-segment orientations on large rotations.

### `TimePosition`, `WeightCurrent`, and `IKControl.SmoothTime`

- **`AnimationTrack.TimePosition`:**
  - Always call `track:Play()` **before** assigning `track.TimePosition` (setting it prior to `Play` is overwritten).
  - For late-joining clients syncing an already-running attack/emote, compute `TimePosition = elapsedOffset * speed` and clamp to **`math.min(offset * speed, track.Length - 0.05)`** so the clip never lands directly on `Length` and immediately ends/fades out.
- **`AnimationTrack.WeightCurrent`:**
  - Moves linearly toward `WeightTarget` at a constant rate of `math.abs(target - current) / fadeTime` per second.
  - Both `WeightCurrent` and `WeightTarget` are **NotReplicated**, and `WeightTarget` is read-only.
  - If `WeightCurrent` gets stuck below `1`, check for an overriding fade or an `AdjustWeight` call issued after `Stop()`.
- **`IKControl.SmoothTime`:**
  - Defaults to **`0.05 s`** (critically damped approach to target; `0` disables smoothing). `IKControl` with `Type = Enum.IKControlType.LookAt` provides built-in smoothed look-at without custom solver code.
  - **Disable cleanly:** Even when `IKControl.Weight == 0`, `SmoothTime` and `Pole` can still influence the pose—set **`ikControl.Enabled = false`** to turn an `IKControl` completely off.
