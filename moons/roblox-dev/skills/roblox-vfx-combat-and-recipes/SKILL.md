---
name: roblox-vfx-combat-and-recipes
description: Design, build, replicate, and optimize Roblox combat and ability VFX including sword slashes, crescents, thrusts, dashes, hit sparks, projectiles, AoE telegraphs, auras, shields, elemental kits, ice explosions, material impacts, pickup FX, flipbooks, and culling budgets. Use for "slash effect", "ability VFX", "elemental VFX", "AoE telegraph", "projectile trail", "aura or shield VFX", "flipbook texture", or "VFX lag on mobile".
---

# Roblox Combat and Ability VFX

Author readable, frontal-accurate, mobile-safe combat and ability VFX in Roblox Studio with strict value hierarchy, client-only rendering, server-validated replication, and hard performance budgets.

## When to use

- Building melee combat VFX (wide sweeps, double crescents, stabs, overhead cleaves, dash afterimages, hit sparks, charge-ups).
- Authoring ability VFX (projectiles, ground AoE telegraphs, auras, shields, heals, buffs, teleports, beam lasers, level-ups, elemental kits).
- Creating material-aware impact sparks/decals, collectible pickup FX, or `1024x1024` greyscale flipbook sheets.
- Fixing dark/muddy VFX, cluttered spin attacks, weapon trail wraparounds, unpreloaded solid-slab beams, or phone frame drops.

## Rules

- **Slashes stay frontal.** Clamp melee arcs within `±100°` of `LookVector` (`120°–200°` span); never use `360°` rings for normal slashes. Explosions, auras, and charges may be radial. Suppress weapon `Trail` on stabs and sweeps `> ~120°`.
- **Three tones every frame.** Combine a saturated dark ink layer (never grey), a saturated element body, and a thin white-hot core/rim (plus at most one accent hue). Void/dark elements use a near-black body with a bright silhouette rim (`scale ~1.02`, `Transparency ~0.45`).
- **Keep the character clean and flashes small.** Spawn large translucent sheets ahead of the torso. Place hit flashes `~0.6x` body size, `1–2` frames (`1/30 s`), 1 frame after contact at the blade/head. Place effect `PointLight`s (`Shadows = false`, max 1 per preset) above/behind or ahead.
- **Grandeur means escalation, not clutter.** Pay for every added layer by cutting or shrinking another; allow at most one growing environmental element and keep the character silhouette clear at game distance.
- **Client renders, server validates.** Caster predicts on input; server validates shape/range/cooldown/token bucket, resolves hits, and broadcasts one 6-field payload to players within `250` studs (persistent states use character Attributes). Never run VFX loops on the server.
- **One Heartbeat stepper, Emit bursts, zero leaks.** Set `Anchored = true`, `CanCollide/CanQuery/CanTouch/CastShadow = false` on all VFX parts. Use `ParticleEmitter:Emit()` (never leave burst emitters enabled), pool emitters/decals, guard steps with `pcall`, and add `Debris` safety nets.
- **Enforce mobile and preload limits.** Keep textures white/greyscale + alpha, `1024x1024` flipbooks with Trim OFF, `PreloadAsync` on equip (`20–60 s` grace for fresh uploads), and scale/cull onlookers (`0.5x`, drop decor `> 160` studs, cull `> 220` studs, live cap `900` PC / `360` touch). Never cull gameplay telegraphs.
- **Generate the slash, ring, crack and smoke assets.** When Blender is available, use the VFX generator for exact UVs, clean alpha and real erosion stages, and run `vfx_check` on every picture before upload. Use generated pictures from a model only for shapes that the generator does not make.

## Workflow

1. **Inspect existing VFX, rigs, and remotes.** Use `script_read` to inspect existing VFX modules, animator marker handlers, and ability remotes; use `execute_luau` to check `ReplicatedStorage` templates, part defaults (`LightInfluence`, `CastShadow`), and `Lighting` bloom thresholds.
2. **Generate or source greyscale textures and meshes.** Call `generate_texture` or `upload_image` for white/greyscale+alpha strips (`1024x256`) and `1024x1024` flipbooks (`2x2`/`4x4`/`8x8`, Trim OFF), `generate_mesh` or `insert_asset` for crescent/ring/crystal meshes, or `search_asset` when sourcing Creator Store assets. Never invent asset IDs.
3. **Author client VFX modules and server replication.** Use `multi_edit` to implement the single-`Heartbeat` timeline module, palette role recoloring (`main`/`hot`/`dark`/`glow`/`spark`/`debris`/`deep`), `KeyframeMarker` bindings (`Hit`, `TrailOn`, `TrailOff`, `DashStart`, `ChargeStart`, `Release`, `Impact`, `Deflect`), server validation (`CastRules`, token bucket, `250`-stud broadcast), and client culling/pooling (`FxGovernor`).
4. **Build or configure Studio templates.** Use `execute_luau` to spawn test rigs, assemble pooled emitters/decals/adornments, and verify `SpecialMesh` centering, `LightInfluence = 0`, and `HandleAdornment` ground alignment.
5. **Verify visually at game distance and mobile tiers.** Run `start_stop_play`, capture frames and clips with `screen_capture` and `video_capture` at third-person game distance across bright and dark zones (tuning auras in daylight first and testing simultaneous emitter re-enable for sync), check `0.25x` slow-mo timing, and verify flat instance counts and `< 33 ms` mobile budgets.

## References

- Six-phase hit model, 4-tier value hierarchy, blind-review readability, escalation, and claims/palette patterns: notes title="Roblox VFX Combat and Recipes reference" section="VFX Design Playbook and Readability Rules"
- Frontal crescent sweeps, double slashes, thrusts, overhead cleaves, dash ghosts, hit sparks, and charge-ups: notes title="Roblox VFX Combat and Recipes reference" section="Slash and Weapon VFX Recipes"
- Three-beat projectiles, homing math, ground AoE telegraphs, server hit-test matching, and beam lasers: notes title="Roblox VFX Combat and Recipes reference" section="Projectiles AoE Telegraphs and Ability Kits"
- Persistent auras, ForceField shields, status effects, heals/buffs/level-ups, and collectible pickup FX: notes title="Roblox VFX Combat and Recipes reference" section="Auras Shields Status Effects and Pickups"
- Six elemental VFX kits, approved ice-ball cast-to-explosion timing, and material-aware impact sparks/decals: notes title="Roblox VFX Combat and Recipes reference" section="Elemental Kits Ice Ball and Material Impacts"
- Greyscale flipbook authoring, alpha-halo fixes, and Blender sRGB-to-linear preview calibration: notes title="Roblox VFX Combat and Recipes reference" section="Flipbook Textures and Preview Calibration"
- Server-validated VFX replication payloads, performance budgets, `estimateCost`, `FxGovernor`, and ambient sleepers: notes title="Roblox VFX Combat and Recipes reference" section="VFX Replication and Performance Budgets"
- What the VFX generator makes, its rules, and unlit glow on see-through meshes: notes title="Roblox VFX Combat and Recipes reference" section="VFX Asset Generator Method and Unlit Glow"
- Blender code for crescent, ring, spike, spiral and shards: notes title="Roblox VFX Combat and Recipes reference" section="VFX Mesh Generator"
- Blender code for the slash texture and its erosion stages: notes title="Roblox VFX Combat and Recipes reference" section="VFX Texture Generator Part 1 Slash Stages"
- Blender code for star, shock ring, ground crack, smoke flipbook and the texture check: notes title="Roblox VFX Combat and Recipes reference" section="VFX Texture Generator Part 2 Bursts Smoke and Check"

- Measured Studio sqrt-light blending, unlit formula, per-page pooled Sequence Player, `rbxmesh`, and concept-vs-motion reviewer: notes title="Roblox VFX Combat and Recipes reference" section="Studio Measured Blending Unlit Calibration and Sequence Player"
