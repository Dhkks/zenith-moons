---
title: Roblox Cutscene Production reference
---

<!-- tldr:start -->
End-to-end Roblox cutscene production reference covering narrative blocking, shot grammar and vertical FOV ranges, 180-degree geography, performance editing and A/B animatics, decoded reference timing, Blender 5 slotted-action filmset export and R15/R6 coordinate bridges, Roblox cutscene runtime contracts, awakenings, manga 2D screen effects, catalog costumes and held props, Studio MCP capture/camera traps, GateGuard 3-point lighting lessons, and blind-review scoring gates.
<!-- tldr:end -->

## Narrative Direction Blocking Coverage and Geography

### Dramatic Intention and Blocking First

Design cutscenes around a concrete change in state rather than camera gymnastics:

- **Dramatic delta:** Write down what the audience knows before vs after the scene, plus what each character knows before vs after. Express beats using playable physical verbs (`bar entry`, `conceal recognition`, `claim ground`) instead of abstract emotion labels (`sad`, `angry`).
- **Block shared space before choosing cameras:** Establish spatial relationships, walking lanes, sightlines, and prop contacts in one continuous world-space pass. Start from minimum useful coverage—a shared two-shot that reads both actors' relationship—and add singles, reverses, or inserts only when they reveal information the baseline view cannot.
- **Shot-job discipline:** Every shot must complete two sentences: *"Look here, because..."* and *"This reveals/withholds..."*. If a shot adds no new spatial, physical, or dramatic fact, fold it back into the held view.
- **Falsifiable planning:** Replace vague notes (*"make it more cinematic"*) with testable criteria (for example, keeping a blocking palm clear of the torso silhouette on both R15 and R6, or keeping hand-to-latch contact within tolerance during the grip hold).

### Shot Grammar and Vertical FOV Ranges

Use Roblox vertical `FieldOfView` (degrees) intentionally, remembering that **camera distance controls perspective while FOV controls angular framing**—tightening FOV crops perspective flatly and is not equivalent to dollying closer, and film focal lengths are not portable across sensor sizes:

- **`ESTABLISH` (wide, FOV `50–65`):** Slow push or subtle drift to anchor who is where and establish the playable landmark.
- **`HERO` (medium close-up, FOV `28–40`):** Subtle drift covers `5–15%` of frame height across the shot; a true push-in moves from medium to MCU (`~50%` height change).
- **`OTS` / `DIALOGUE` (over-the-shoulder, FOV `35–45`):** Preserve consistent screen direction and eyeline matches across reverses.
- **`ACTION`:** Short duration tracking body trajectory rather than static head center.
- **`CLIMAX`:** Hard cut closer on the action frame, low angle, runtime `Shake` (`0.2–0.35`) fired on the cut. Shoot from the side a gesture moves *away* from—never straight down the lens axis.
- **`IMPACT` / `REACTION` / `INSERT`:** Tight framing whose duration is set by a readable exit condition, not a hardcoded brief timer.
- **`AFTERMATH`:** Wide frame with a slow pull-back showing consequence and space.
- **`RETURN`:** Smooth `0.55 s` ease behind the player back to gameplay FOV `70`.

### Framing, Geography, and Safe Margins

- **One camera idea per shot:** Pick one clean motion—push, pull, track, gentle drift, or locked tripod—with cubic easing. When a move runs right up to a cut, key the final frame before the jump so the cut snaps cleanly instead of drifting. Never bake shake into camera keyframes; trigger runtime shake markers so Reduced Motion can strip it cleanly.
- **180-degree line and continuity ledger:** Track character positions, eyelines, focal point, action phase, prop hand/contact, and knowledge state across every cut. Crossing the axis requires an orienting cue (a visible movement across the line, a neutral re-establishing angle, or a declared disorientation beat)—a bare hard cut confuses geography.
- **Lens-axis foreshortening:** Pointing an arm or raised palm straight toward the lens hides the gesture in front of the torso/face, especially from low angles. Place the camera off-axis so the arm reads cleanly in profile against negative space.
- **Mobile and letterbox safe margins:** Place close-up eyelines along the upper third, keep `>= 10%` headroom for tall hats/helmets, keep subject heads within the middle `60%` horizontally (narrow mobile aspect crops), keep key props/accessories inside the `0.11–0.89` normalized vertical letterbox band, and keep the camera `>= 0.3` studs clear of walls and floors.

## Performance Editing Pacing Acting and Gameplay Handback

### Acting Beats, 60 FPS Timing, and Anime-on-Twos

Structure character acting as `stimulus -> interpretation -> choice -> visible action`, and cut on **dramatic information** (often holding on the listener's silent decision) rather than ping-ponging mechanically between speakers:

- **Dialogue gestures (`60 fps`):** Anticipation `6–10` frames before the `Line` marker, snap `3–6` frames, overshoot `2–3` frames, settle `8–14` frames, moving hold (`drift`) through the subtitle, and a crisp head accent on the stressed word.
- **Reactions (`60 fps`):** Enter in `2–4` frames with **zero anticipation**, then exit/settle over `10–20` frames.
- **Awakening acting (`60 fps`):** Crouch/dip anticipation `4–8` frames, upward rise snap `4–6` frames, burst pose hold `10–20` frames while the shockwave expands.
- **Anime-on-twos:** Step peak impact/action beats with `Constant` keys spaced `2` frames apart while keeping smooth cubic easing for subtle acting between beats. Reserve the sharpest snap and longest hold for the climax. Intentional fast smears (`> 40 deg/frame`) must coincide with a `Hit`/`Impact` marker or stepped constant hold so QA distinguishes them from pops.
- **Stillness and reaction exit conditions:** Quiet, attentive stillness is valid active listening; fix staging and spatial tension before injecting nervous idle wobble. End a reaction shot only when its **exit condition** is met (the character's decision or interrupted task reads clearly, essential subtitle text is readable, and the next action is clear)—never copy a fixed stopwatch duration from another scene.

### Edit Diagnosis and A/B Blocking Protocol

Diagnose pacing and readability defects in blocking animatics before polishing curves:

- **Mechanical dialogue:** Camera alternates strictly on speech turns -> hold across the speaker change onto the listener's reaction.
- **Dragging shot:** No new physical or knowledge change occurs after the beat lands -> trim earlier or stage a secondary beat.
- **Rushed cut:** Viewer cannot finish reading gesture or subtitle -> verify reaction exit condition and extend the hold.
- **Confusing cut:** Eyeline or spatial relation broke -> verify continuity ledger and add an orienting transition.
- **Stiff acting / detached ending:** Holds freeze dead or final camera points away from the next playable goal -> add subtle moving holds and frame the playable exit landmark before handback.
- **A/B animatic testing:** Compare Variant A (held shared coverage) against Variant B (one motivated cut) with identical subtitles, timing, and viewport size. Present with neutral labels, alternate viewing order, and ask uncoached viewers what changed and where they should go next.
- **J/L-cut boundary:** Plan audio lead/lag editorially, but do not claim an active J-cut or L-cut unless real audio playback crosses the cut—overlapping subtitles or silent gaps are not audio edits.

### Reference Analysis Rigor and Gameplay Handback

- **Decoded PTS vs scrub previews:** Never derive exact cut boundaries from YouTube storyboard scrub thumbnails (`1–2 s` nominal tile spacing). Keep requested seek time, decoded frame PTS, stream timebase, and offset separate; inspect consecutive decoded frames to bracket cuts and watch continuous playback to judge weight and rhythm. Keep *observed*, *inferred*, *proposed*, and *not assessed* notes strictly separate.
- **Manga/panel timing drafts:** Static panels specify composition and beat order only; start blocking at `2.0 s` wide, `1.0 s` tall strip, `1.5 s` standard panel, then retime to `0.3–0.6 s` for strikes, `0.8–1.2 s` for reactions, and reading duration for dialogue.
- **Two-part gameplay handback:** Verify **visual orientation** (ending frame clearly faces the player's next landmark/route) separately from **runtime restoration** (camera eased back to `Custom`, controls unlocked, anchor/hide/local cast/FX cleaned up across normal end, permitted skip, death/respawn, and interruption).

## Blender Cutscene Filmset Export and Rig Bridge

### Eight-Gate Blender Production Workflow

Run Blender cutscene work through explicit gates so geometry, animation, and presentation stay reproducible:

1. **Brief and delivery contract:** Decide upfront whether output is a Roblox-connected export, a standalone Blender render proof, or planning-only.
2. **Calibrate rigs and cameras:** Set `1 Blender unit = 1 stud` and configure a single cutscene camera with **vertical sensor fit** and a **`24 mm` sensor** so Blender's vertical field of view matches Roblox `Camera.FieldOfView` directly.
3. **Block the entire scene:** Author full-scene `60 fps` clips keyed inclusively at frame `0` and `FRAMES` (a single-key clip reports `Length == 0` in Roblox and looks unloaded).
4. **Solve contacts:** Measure hand/foot endpoints directly against world props rather than eyeballing from one angle.
5. **Choose coverage in motion:** Review cuts and drifts in moving blocking animatics, not isolated stills.
6. **Separate presentation lighting:** Keep Blender-only lights, worlds, DOF, and compositor passes in a dedicated script, collection, and separate presentation `.blend` run *after* final export. Rebuilding a cutscene scene from data discards manual edits inside the scene collection, and a partial failure after clearing can leave a stale `.blend` on disk. Never mutate export rigs or source camera curves to flatter an offline render.
7. **Progressive render and decode check:** Inspect camera-accurate stills (start/end frames, cut neighbors, contacts, extrema), then a low-cost moving animatic, then a revision-scoped lossless image sequence. Verify frame count, gaps, and decode integrity (explicitly noting whether video encoding includes `0..FRAMES` `N+1` frames or `0..FRAMES-1` `N` frames at `60 fps`), and reopen the saved `.blend` to verify clean dependencies.
8. **Deliver and verify in Roblox Studio:** Stand-in map proxies often quantize colors and omit avatar accessories—never certify final lighting, color balance, or accessory clearance from raw Blender stand-ins alone. Also verify real 16:9 camera framing rather than center-cropped `4:3` preview strips.

### Blender 5.0 Curves and Roblox Coordinate/Rig Bridge

- **Blender 5.0 slotted actions:** `Action.fcurves` was removed in Blender 5.0. Read and write animation curves through assigned action slots and channelbags (`bpy_extras.anim_utils.animdata_get_channelbag_for_assigned_slot` or `action_ensure_channelbag_for_slot`).
- **Coordinate and rotation conversion:** Roblox character space uses `+X` right, `+Y` up, `+Z` back (`-Z` forward). Mapping Roblox `(x, y, z)` into Blender yields `(-x, z, y)`. Character-space Euler tuples `(x, y, z)` in degrees follow `Rx * Ry * Rz` (`CFrame.Angles`) conjugated by each joint's `C0` rotation; evaluated joint transforms obey `(P0 * C0)^-1 * (P1 * C1)`.
- **Root travel and grounding:** Key root translation (`px, py, pz`) on `LowerTorso` (R15) or `Torso` (R6)—never on `HumanoidRootPart`, and never drive both the clone root and torso translation simultaneously. Default R15 avatars stand with root height **`3.192` studs** (`HipHeight 2.192` + half `2`-stud root; head top `5.458`), not stock `3.0`. Automated sole-grounding helpers only shift vertical height to the lowest foot and return a new pose copy—they do **not** prevent horizontal foot slip or lock two feet/hands simultaneously.
- **R15 `AnimationConstraints` and limb thickness:** Modern R15 avatars use `15` `AnimationConstraint` instances instead of `Motor6D`s; capture their attachment frames (preferring `Motor6D` if duplicates exist), knowing clips play identically. Blocky R15 limbs are `1` stud thick, so cross-body reaches clip the torso—prefer same-side gestures, counter-pitch the head when leaning the torso to keep eyelines level, and roll/lean the torso toward waist props because pure arm IK fails silently out of reach.
- **Mandatory independent R6 adaptation:** Stock R6 has `6` rigid parts (`Torso`, `Head`, `Left/Right Arm`, `Left/Right Leg`) with no elbow, knee, or waist articulation, and derived R6 playback uses stock R6 stand proportions rather than captured player scale. Re-author meaning-bearing beats for straight-arm silhouettes, leg splits, torso leans, root drops, and head aim, then re-verify R6 contacts and framing separately. Note that valid dense `LINEAR` or stepped `CONSTANT` anime-on-twos exports will trigger false positives in legacy Bezier-only auditors.

## Roblox Cutscene Runtime Awakenings and Manga 2D FX

### Runtime Schema, Triggers, Preloading, and Replay

- **Hard limits and markers:** Keep scene IDs ASCII alphanumeric + underscore, starting with a letter, max **`43` chars** (even if runtime accepts 60). Cap `60 fps` clips at `30 s` (`4–10 s` awakenings, `10.5 s` gate). Fire runtime markers from a timestamp table rather than `KeyframeMarker` events so late joins and seeks trigger cleanly.
- **Preloading:** Preload imminent scenes with **`0.75–1.0 s`** lead time and warm nearest zones first; late-loading clips make the director seek past `t = 0` and drop opening cues like `Letterbox`.
- **Triggers and server checks:** Support invisible `zone` volumes (`Transparency = 1`), `ProximityPrompt` triggers (server checks live character, `distance + 4` studs, scene's own prompt, `Enabled == true`), or server API calls. On `Replay = "saved"` scenes, hide prompts after first completion (otherwise they stay visible and no-op) and clear Studio DataStore progress between Play tests. Live `Replay = "always"` enforces a silent **`15 s`** cooldown (or scene duration if longer); Studio Play is exempt.
- **NPC hiding, join intros, and accessibility:** List replaced world NPCs in the hide config so they do not double-render (hiding covers `BasePart`, `Decal`, and Humanoid name/health bars—handle `BillboardGui`, `ParticleEmitter`, and `Light` explicitly). Match `SpawnLocation` to join-intro anchors, and set explicit subtitle `hold` durations across cuts. Ease camera return over **`0.55 s`** (`Letterbox` default `0.11`, `0–0.2`; `Skip` delay `2 s`). Because `GuiService:GetSafeZoneOffsets` is `RobloxScript`-only, measure bottom safe inset by diffing two probe `ScreenGui`s (`ScreenInsets.None` vs `DeviceSafeInsets`). Verify longest localized subtitles on phones (`TextScaled` != `PreferredTextSize`). `ReducedMotionEnabled` (read at start) strips shake/roll and selected FX, **not** authored cuts/motion; capping `Impact`/`Flash` at **`2/s`** (bursts `>= 0.6` height count) does not certify world-light luminance flashes.

### Awakenings, Budgets, and Manga 2D Screen Effects

- **Awakening authority & budgets:** Keep awakenings unskippable by default (`30 s` cooldown tracked per `UserId`), ignore early client `Ended`, and **never** accept client-supplied anchors (teleport exploit). Take only the caster's camera while onlookers see anim/VFX/light shake; pull camera in front of walls and stay within `~12` studs of caster. Cap concurrent full auras at **`4` PC / `2` touch** (outline-only beyond), gate extra decor above quality `0.5`, cap live particles at **`900` PC / `360` touch** (`1,500` peak gate), and reuse `rbxasset://textures/particles/` (`forcefield_glow_main`, `fire_sparks_main`, `sparkles_main`, `smoke_main`, `fire_main`, `explosion01_*`, `SquareParticle.png`). Runtime `Slowmo` (`0.05–1`) scales VFX/particles only—author slow motion into animation/camera keys. Impact frames need a sky dome (`Brightness = -1/+1, Saturation = -1`) and must yield aura `Highlight`s for those 2 frames (Roblox renders **one `Highlight` per model**).
- **Manga 2D screen effects (local to camera owner, max `6` layers):**
  - `speedlines`: 4 quadrant cells stepping on twos (`1/12 s`), off under Reduced Motion.
  - `burst`: ~2-frame scale-in, 2-cell flicker, fades final `35%`; `>= 0.6` height counts toward `2/s` flash cap and disables under Reduced Motion.
  - `word`: `TextLabel` (not `ImageLabel`, avoids image-text moderation), fonts `Bangers`/`LuckiestGuy`/`FredokaOne`/`PermanentMarker`/`Creepster`/`DenkOne`, `1–16` chars, `~0.06` stroke, `UIScale` `1.6 -> 1` in `0.05 s`, shake on twos, `0.15 s` fade.
  - `backdrop`: camera-locked unlit `SurfaceGui` clamped **`>= 3` studs behind farthest cast** (open backgrounds only).
  - `CastLight`: neutral `PointLight` per actor **`3` studs from head toward camera** (`Brightness ~1.5, Range ~10`) to keep white outfits clean in colored lighting.
- **Costumes, held props, and creatures:** Apply catalog outfits via `HumanoidDescription` using `SetAccessories(list, false)` (`true` wipes prior slots; max `10`; set all `6` `BodyColors` or body builds black; verify IDs with `GetProductInfo` + retry). Supply classic `shirt` + `pants` on R6 paths (layered clothing skipped). Build held props (`<= 12` parts, `<= 8` studs/side and from grip) attached via `RightGripAttachment`/`LeftGripAttachment` on `Handle` (plain welds re-weld to `Head`), with **`+Y` along blade/out top of fist** and **`+Z` up forearm**. Custom creatures use `Humanoid.RequiresNeck = false` and a named `Head` part.

## Studio MCP Cutscene Testing Capture and Blind Review

### Studio MCP Testing and Capture Gotchas

- **Transfer sizing and module isolation:** Studio MCP blocks `HttpService` loopback calls; stage large payloads as self-contained Luau chunks **`<= 60,000` UTF-8 bytes** inside `ServerStorage` (verified by length + checksum). In `execute_luau`, calling `require()` loads an isolated module copy separate from the running game—always invoke running cutscene `Play`/`Forget` actions through a `BindableFunction` (`Api:Invoke(...)`), and recreate fresh `ModuleScript` instances for a module and its dependents when hot-updating in Edit mode.
- **`execute_luau` camera-reset trap:** Studio MCP snapshots `CameraType` at the start of an `execute_luau` call and restores it on return. Never leave an `execute_luau` call open while starting or skipping a cutscene—returning after start re-applies `Scriptable` and permanently traps the player's camera. Schedule starts/skips via deferred callbacks in a call that returns immediately, split probe arming and reading into separate calls, and recover a stuck camera via `task.delay(0.3, ...)` setting `CameraType.Custom`.
- **Zero-FPS viewport stalls and client quality:** Unfocused Studio windows or sleeping displays drop `RenderStepped` to `0/s` (`ViewportSize = 1x1`, `screen_capture` timeouts, overtime exits). Play mode renders `0` frames until the game viewport receives a focus click. Also set `settings().Rendering.QualityLevel = Enum.QualityLevel.Level21` inside the Play **Client** context (Edit-mode quality does not carry into Play Client). Remember server-played NPC casters require published asset IDs; Studio-only local clips play only on the local player client.
- **Windows preview capture:** For high-fps local recordings of Studio playback, FFmpeg `ddagrab` targeting the DWM window rect sustains `~58 fps` (faster than `gdigrab` `46 fps` or `gfxcapture` `38 fps`), and a 2-pulse magenta `END` flash `0.25 s` after the last frame gives a deterministic crop and sync marker.

### GateGuard Worked Example: Lighting and Blind-Review Postmortem

A `9.05 s`, 5-shot dusk shrine-gate walk-in demo illustrates both clean character lighting and why technical passes do not guarantee good cinematics:

- **3-point `SpotLight` rig** (mounted on invisible `0.4`-stud anchored cubes, `Shadows = false`, stored inside the map build script so map rebuilds do not wipe them):
  - `GuardKey` (warm camera-side above): pos `(3.5, 14.5, -141.0)` -> target `(0, 11, -147.3)`, RGB `(255, 190, 130)`, `Brightness = 3`, `Range = 16`, `Angle = 45`.
  - `GuardRim` (cool upper-left backlight): pos `(-2.5, 14.5, -151.8)` -> target `(0, 11.3, -147.3)`, RGB `(150, 185, 255)`, `Brightness = 2.5`, `Range = 12`, `Angle = 60`.
  - `GuardFill` (soft warm under-fill): pos `(1.8, 9.2, -142.3)` -> target `(0, 10.8, -147.3)`, RGB `(255, 205, 165)`, `Brightness = 2.2`, `Range = 11`, `Angle = 60`.
- **Blind-review failure lessons:** Despite passing every automated check, cold-play sync, and R15/R6 end/skip/death test, the scene failed 3 consecutive blind-review rounds (medians `5.7`, `6.4`, `7.5` vs `8.5` bar), blocked every round by **Timing & Weight (`1/2`)** because characters froze motionless during holds. Reviewers also flagged: a pointing arm aimed straight at the camera at `~2 s` (forced meaning onto subtitles), helmet crest nearing the top frame edge, blown-out white shirt in wides, a rear-view final shot hiding the listener's reaction, and a hard cut back to gameplay instead of an eased return.

### Evidence Separation and Blind-Review Rubric

Keep technical eligibility, evidence sufficiency, craft critique, and numeric scoring strictly separate:

- **Hard gates (release blockers; any failure caps score at `5.0`):** (G1) authoring/data validation passes; (G2) R15 and R6 Play tests pass normal end, skip, and death/respawn; (G3) continuous moving previews exist for both R15 and R6 (plus side-by-side likeness image when matching a character reference). Map edits invalidate gate fingerprints even without re-exporting clips. Missing moving video is **`not assessable`**, never `0`.
- **Weighted blind scoring (3 independent reviewers watching continuous R15 + R6 videos, `0/1/2` points per criterion):**
  - `C1` Camera & Composition (`W = 3`), `C2` Timing & Weight (`W = 3`), `C3` Screen & VFX (`W = 2`), `C4` Sync (`W = 2`), `C5` Reference Match (`W = 2`), `C6` Cleanliness (`W = 2`), optional `C7` Likeness (`W = 2`).
  - Score formula: `10 * sum(weight * points / 2) / sum(weight)`. Ship bar: median **`>= 8.5`**, max **`3`** fix rounds, with each reviewer outputting at most `3` concrete `Fix:` items.
- **Scope honesty:** Do not claim voice/SFX dispatch, facial rig playback, sky-swapping boss intros, or published-game playback from keyless Studio-only clips unless actually built and verified in a live playtest.


## Automated Frame Audit and Look-Drift Gate

Run these companion scripts from `$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/` to catch staging and grade drift across cutscene shots and Studio captures:

- **`blender_frame_audit.py`:** headless camera frame auditor printing (1) ASCII raycast Frame Map + Frame Share `%` (flags bare surfaces `>= 15%`), (2) prop readability (`% inside`, `% tall/wide`, flags `< 3%` unreadable or edge-clipped props), and (3) scene-wide BVH floating-object detection (`FLOATS` gap to nearest surface, exits `1` if floating).
- **`compare_look.py`:** compares rendered frames or videos (`numpy` + `ffmpeg`) against one approved hero style frame on Rec.709 mean luma (`±20/255`), mean saturation (`±0.08`), and circular saturation-weighted mean hue (`±20°`) to catch lighting/color-grade drift across shots.
