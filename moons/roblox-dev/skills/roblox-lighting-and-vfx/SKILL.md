---
name: roblox-lighting-and-vfx
description: Author and tune Roblox Lighting, GlobalShadows, PrioritizeLightingQuality, Atmosphere, camera-scoped Post-Processing, ParticleEmitter LightInfluence, 1024x1024 Flipbooks, ForceField visuals, and accessible Impact Frames. Use when configuring LightingStyle, fixing dark particles in caves or shade, authoring VFX flipbook sheets, preventing lighting zones from clobbering hit-flash post-processing, or auditing VFX readability on low-end mobile devices.
---

# Roblox Lighting and VFX

Build readable, low-end-safe Roblox lighting, post-processing stacks, particle emitters, flipbooks, and combat impact flashes without Edit-mode leaks, zone clashes, or cave-dark particles.

## When to use

- Setting up `Lighting` (`LightingStyle`, `PrioritizeLightingQuality`, `GlobalShadows`, `Atmosphere`) and client-interpolated weather or zone transitions.
- Adding `Post-Processing` (`ColorCorrectionEffect`, `BlurEffect`, `BloomEffect`) for damage flashes, ultimates, or thumbnails without colliding with zone lighting.
- Authoring or scripting `ParticleEmitter`, `Beam`, `Trail`, `Flipbooks`, `ForceField` shields, or combat `Impact Frames`.

## Rules

- **Never script `Lighting.Technology`.** It is deprecated and non-scriptable; set `LightingStyle` (`Realistic` or `Soft`) and `PrioritizeLightingQuality` deliberately in Studio (`Future` = `Realistic` + `PrioritizeLightingQuality` on; `Voxel` = `Soft` + off).
- **Server attributes, client interpolation.** Never tween `Lighting` on the server; replicate target zone/weather attributes and interpolate locally on each client.
- **Keep personal post-processing on `CurrentCamera`.** Never parent personal hit-flash or low-health effects under `Lighting` in a game with lighting zones; manage them on the camera via a priority stack.
- **Set `LightInfluence` explicitly in code.** Studio-inserted emitters default to `LightInfluence = 1` (making effects dark/grey in caves and shade) and differ from `Instance.new`; explicitly set `LightInfluence` (usually `0`), `LightEmission`, and `Brightness`.
- **Gate full-screen flashes for accessibility.** Every impact frame, white flash, sky lightning, or color inversion must honor reduced-motion/photosensitivity toggles and never obscure the hit landing.
- **Test at low graphics quality and on phone.** Validate readability with Editor Quality Level `1–3` (or `GlobalShadows = false`) and replace full-screen mobile reward glows with smaller opaque effects.

## Workflow

1. **Inspect current lighting and VFX hierarchy.** Use `search_game_tree` and `inspect_instance` on `Lighting`, `CurrentCamera`, and VFX templates to check for `Atmosphere`, `GlobalShadows`, zone scripts, and emitter defaults.
2. **Author lighting and camera stacks.** Use `execute_luau` to configure `Lighting` properties in Studio, seal interior walls, and set up client-side attribute listeners and camera-parented post-processing stacks via `multi_edit`.
3. **Create or update VFX textures and emitters.** Use `generate_texture` / `upload_image` for `1024x1024` un-trimmed flipbooks (`2x2`, `4x4`, or `8x8`), and author `ParticleEmitter` templates or scripts setting `LightInfluence`, `LightEmission`, and `Brightness` explicitly.
4. **Verify across quality tiers.** Run `start_stop_play`, inspect console warnings with `get_console_output`, and verify cave/shade brightness, indoor/outdoor contrast, and low-quality readability using `screen_capture` and `video_capture`.

## References

- `LightingStyle`, `PrioritizeLightingQuality`, `Atmosphere` vs Fog, `GlobalShadows`, and camera-stacked `Post-Processing`: notes title="Roblox Lighting and VFX reference" section="Lighting GlobalShadows and Post-Processing"
- `ParticleEmitter` defaults and `LightInfluence`, `1024x1024` `Flipbooks`, `ForceField` visuals, and accessible `Impact Frames`: notes title="Roblox Lighting and VFX reference" section="ParticleEmitter LightInfluence Flipbooks and Impact FX"
- ShadowSoftness SurfaceLight TintColor and Telegraphing: notes title="Roblox Lighting and VFX reference" section="ShadowSoftness SurfaceLight TintColor and Telegraphing"
- Beam Ribbons Layered Auras and VFX Decomposition: notes title="Roblox Lighting and VFX reference" section="Beam Ribbons Layered Auras and VFX Decomposition"
- Lighting Properties Atmosphere Sky and Clouds: notes title="Roblox Lighting and VFX reference" section="Lighting Properties Atmosphere Sky and Clouds"
- Local Lights Shadows and Time of Day: notes title="Roblox Lighting and VFX reference" section="Local Lights Shadows and Time of Day"
- Stylized Lighting Recipes and Contrast Checks: notes title="Roblox Lighting and VFX reference" section="Stylized Lighting Recipes and Contrast Checks"
- Highlights and Selection Adornments: notes title="Roblox Lighting and VFX reference" section="Highlights and Selection Adornments"
- ParticleEmitters In Depth: notes title="Roblox Lighting and VFX reference" section="ParticleEmitters In Depth"
- Beams and Trails Craft: notes title="Roblox Lighting and VFX reference" section="Beams and Trails Craft"

- Hidden default bloom quirk (enabled `BloomEffect` with `Intensity = 0` disables >2 bloom): notes title="Roblox Lighting and VFX reference" section="Hidden Default Bloom Quirk"
