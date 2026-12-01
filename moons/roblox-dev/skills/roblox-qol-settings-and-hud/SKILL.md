---
name: roblox-qol-settings-and-hud
description: Build Roblox player QoL settings menus, server-validated settings persistence, graphics presets and VFX density scaling, SoundGroup audio mixers with ducking, single-owner FOV and camera shake sliders, comfort toggles (reduced motion, 3-per-second flash limiter, damage numbers, client hit-stop), UI scale, hide HUD, compact mode, runtime colour-blind palettes, PreferredTextSize, cross-device tooltips, and multi-device QoL audits. Use when adding game settings, audio mixers, low-end graphics toggles, FOV/shake sliders, comfort options, UI scaling, HUD hide, compact mode, tooltips, or running a QoL audit.
---

# Roblox QoL Settings and HUD

Ship a unified, server-validated player settings architecture and HUD customization layer that respects Roblox platform settings, scales cleanly across phone, tablet, desktop, and console, and serves both QoL and accessibility from one schema.

## When to use

- Designing a settings menu with a shared client/server schema, overrides-only DataStore persistence, per-device buckets, and per-section reset.
- Adding low-end graphics presets (`Auto`/`Low`/`Medium`/`High`), VFX density scaling, decorative shadow toggles, and a frame-time suggestion watchdog.
- Wiring a `SoundGroup` audio mixer (`Master`/`Music`/`SFX`/`UI`/`Voice`) with perceptual curves, mute-music toggle, and reference-counted ducking.
- Implementing a single-owner FOV controller, 0–100% camera shake scaling, custom camera sensitivity/invert compliance, and a unified `Comfort` gate (reduced motion, 3/s flash limiter, damage numbers, client-only hit-stop).
- Adding player `UIScale`, Hide HUD (with critical exemptions and touch/gamepad restore), compact layout mode, runtime colour-blind role tokens, `PreferredTextSize`, and hover/gamepad/touch tooltips.
- Prioritizing QoL work by effort vs impact or running a 4-device QoL release audit.

## Rules

- **Respect platform-owned settings first.** Never rebuild or fight Roblox's graphics quality slider, mouse/gamepad sensitivity, camera Y-invert, shift lock, or master volume. Read `UserGameSettings` and `GuiService` (`ReducedMotionEnabled`, `PreferredTextSize`) live and layer game-specific controls on top.
- **One schema, server-validated, overrides-only.** Define every setting in one `ReplicatedStorage` `SettingsSchema` module (`kind`, `default`, `min`/`max`/`step`, `options`). Sanitize on the server (reject `NaN`, cap patch size at `32` keys, rate-limit `40/min`), store only values differing from defaults on the profile autosave, and bucket device-specific keys (`graphics_touch`, `graphics_desktop`, `graphics_console`).
- **One owner per concern.** Route all `FieldOfView` writes through one `FovOwner` bound at `RenderPriority.Camera + 1`, all shake scaling at the sum point, all comfort checks through one `Comfort` gate, all VFX `Emit` calls through one `vfxScale` helper (exempting `GameplayVFX`), and all sounds through `SoundGroup`s under `SoundService.Master`.
- **Make settings reachable from the first second.** Players who need larger text, reduced motion, or no flashes need them during the loading screen and tutorial. Name options by effect ("Reduce screen flashes"), never by diagnosis, and replace removed flashes with a low-opacity vignette and directional damage arc.
- **Preserve usability across all four devices.** Clamp player `UIScale` to `0.8–1.3` multiplied onto responsive scale, keep `HudCritical` exempt from Hide HUD with a persistent touch restore button, implement compact mode as a layout variant (auto-suggested at `ViewportSize.Y < 500`), and trigger tooltips on mouse hover (`0.4 s`), gamepad `SelectionGained`, and touch `TouchLongPress`.

## Workflow

1. **Audit existing settings, audio, VFX, and HUD.** Use `script_read` and `execute_luau` to find ungrouped `Sound` instances (`SoundGroup == nil`), direct `Camera.FieldOfView` writes, raw `ParticleEmitter:Emit` calls, and hard-coded UI `Color3` values.
2. **Build the shared settings foundation.** Use `multi_edit` to create `SettingsSchema` (`ReplicatedStorage`), `SettingsService` (`ServerScriptService`), and `ClientSettings` (`StarterPlayerScripts`) with debounced patching and flush-on-close.
3. **Wire audio, graphics, camera, comfort, and HUD controllers.** Use `multi_edit` and `execute_luau` to set up `SoundService.Master` groups, `AudioMixer` + `Ducker`, `GraphicsTweaks`, `FovOwner`, `Comfort` gate, `UiScaleController`, `Palette`, and cross-device tooltips.
4. **Verify on all device classes.** Run `start_stop_play` and inspect phone (`ViewportSize.Y < 500`), tablet, desktop, and gamepad layouts with `screen_capture` and `video_capture`, checking Low preset telegraphs, max UI scale + largest text, Hide HUD restore, and settings persistence across rejoin.

## References

- Shared settings schema, server validation, overrides-only saves, per-device buckets, and accessibility cross-link rules: notes title="Roblox QoL Settings and HUD reference" section="Settings Schema Server Validation and Persistence"
- Low-end graphics presets, VFX density scaling, frame-time watchdog, SoundGroup hierarchy, perceptual curves, and ducking: notes title="Roblox QoL Settings and HUD reference" section="Graphics Presets Audio Mixer and SoundGroups"
- Single-owner FOV, 0-100% shake, custom camera sensitivity/invert, Comfort gate, 3/s flash limiter, hit-stop, and damage numbers: notes title="Roblox QoL Settings and HUD reference" section="Camera Settings Comfort Toggles and Flash Limiter"
- Player UIScale clamping, Hide HUD exemptions, compact layout variant, runtime colour-blind tokens, PreferredTextSize, and 3-device tooltips: notes title="Roblox QoL Settings and HUD reference" section="UI Scale Hide HUD Compact Mode Palettes and Tooltips"
- Effort-ranked Top 25 QoL wins and 11-section 4-device QoL audit protocol: notes title="Roblox QoL Settings and HUD reference" section="QoL Prioritization and Multi-Device Audit Checklist"
