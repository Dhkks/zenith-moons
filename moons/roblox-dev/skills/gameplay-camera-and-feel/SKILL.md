---
name: gameplay-camera-and-feel
description: Build smooth Roblox game cameras and satisfying impact juice with frame-rate-independent exponential smoothing, deadzones, look-ahead, bounds clamping, 3D third-person orbit with wall-occlusion raycasts, first-person look, trauma-squared screen shake, local hit-stop, eased squash-and-stretch, damage popups, and reduced-motion toggles. Use for custom cameras, camera jitter, clipping walls, screen shake, hit-stop, or punchy game feel.
---

# Gameplay Camera Systems and Impact Feel

Build responsive, frame-rate-independent Roblox `Camera` controllers and layered impact feedback ("juice") that stay strictly off the authoritative simulation.

## When to use

- Replacing or extending Roblox's default camera (`Enum.CameraType.Scriptable`) for 3D orbit, over-the-shoulder, first-person, top-down, side-scroller, multi-target framing, or cutscene blends.
- Fixing camera jitter, FPS-dependent lerp speed, wall clipping, or teleport whips.
- Making hits, jumps, dashes, pickups, or explosions feel punchy with trauma screen shake, hit-stop, eased tweens, flashes, and particles.

## Rules

- **Never lerp with a constant per-frame fraction.** `pos:Lerp(target, 0.1)` changes feel between 30 FPS and 144 FPS. Always use `1 - math.exp(-rate * dt)` or a critically damped spring.
- **Update cameras after character movement.** Bind custom camera logic with `RunService:BindToRenderStep("Camera", Enum.RenderPriority.Camera.Value + 1, ...)` so it never lags a frame behind character motion.
- **Compose shake as a final additive offset.** Apply trauma-based shake (`trauma^2 * noise(t)`) to the rendered `Camera.CFrame` *after* smooth follow and occlusion—never shake the character body or feed shake into the follow target.
- **Keep hit-stop local and non-blocking.** Roblox servers cannot pause `Workspace` time globally for one player's hit; implement hit-stop by briefly pausing attacker/target `AnimationTrack:AdjustSpeed(0)` (never `0` on audio) and restoring via real-time `task.delay(0.04..0.12, ...)`, while still buffering player input.
- **Scale juice by importance tier and ship accessibility toggles.** Use small/medium/large presets so routine actions never exhaust the player, and expose Reduce Screen Shake (`0..1` multiplier) and Reduce Flashing settings.

## Workflow

1. **Inspect existing camera and combat hooks.** Use `script_grep` and `script_read` to check existing `CameraType` overrides, `BindToRenderStep` priorities, and hit/land/pickup event signals.
2. **Build the camera rig.** Use `multi_edit` in `StarterPlayerScripts` to implement exponential follow, deadzone/look-ahead or yaw/pitch orbit with clamped pitch (`~[-80°, +45°]`), occlusion `Raycast` push-in, and hard-cut reset on teleport/respawn.
3. **Layer proportional impact feedback.** Wire a trauma shake module, local hit-stop, `TweenService` easing curves (`Back`/`Quad` `Out`), brief hit-flash, and pooled burst particles into discrete event hooks.
4. **Verify across frame rates and walls.** Run `start_stop_play` and inspect camera motion against corners, teleports, and rapid multi-hits using `video_capture` and `get_console_output`.

## References

- Exponential smoothing, deadzones, look-ahead, and bounds clamping: notes title="Gameplay Camera and Feel reference" section="Smooth Follow Deadzones and Bounds"
- 3D orbit collision, first-person look, group framing, and blends: notes title="Gameplay Camera and Feel reference" section="Third-Person Orbit First-Person and Framing"
- Trauma-squared shake math, local hit-stop, and TweenService easing cheat sheet: notes title="Gameplay Camera and Feel reference" section="Trauma Shake Hit-Stop and Easing"
- Importance-tier feedback bundles, knockback/popups, and accessibility toggles: notes title="Gameplay Camera and Feel reference" section="Impact Tiers and Accessibility Toggles"
- CurrentCamera FieldOfView and RenderStep Layering: notes title="Gameplay Camera and Feel reference" section="CurrentCamera FieldOfView and RenderStep Layering"
- Haptics Juice Budgets and Distance Culling: notes title="Gameplay Camera and Feel reference" section="Haptics Juice Budgets and Distance Culling"
- Critically Damped Springs Anticipation and Mobile Hit-Stop: notes title="Gameplay Camera and Feel reference" section="Critically Damped Springs Anticipation and Mobile Hit-Stop"
- Roblox Camera RenderStep Cutscenes and Layering: notes title="Gameplay Camera and Feel reference" section="Roblox Camera RenderStep Cutscenes and Layering"
- Camera Obstruction Occlusion and Custom Collision: notes title="Gameplay Camera and Feel reference" section="Camera Obstruction Occlusion and Custom Collision"
- Vehicle Chase Cameras Speed Effects and Safe Springs: notes title="Gameplay Camera and Feel reference" section="Vehicle Chase Cameras Speed Effects and Safe Springs"
- Screen Damage Effects and Content Maturity Hit FX: notes title="Gameplay Camera and Feel reference" section="Screen Damage Effects and Content Maturity Hit FX"
- Feedback Timing Audio Haptic Sync and Hit-Stop Math: notes title="Gameplay Camera and Feel reference" section="Feedback Timing Audio Haptic Sync and Hit-Stop Math"
- Squash Stretch Anticipation and UI Juice: notes title="Gameplay Camera and Feel reference" section="Squash Stretch Anticipation and UI Juice"
- Reward Celebrations and Mobile Juice Governor: notes title="Gameplay Camera and Feel reference" section="Reward Celebrations and Mobile Juice Governor"
