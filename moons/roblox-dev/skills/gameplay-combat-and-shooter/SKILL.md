---
name: gameplay-combat-and-shooter
description: Build first-person and third-person Roblox shooters and ranged combat systems with hitscan vs projectile models, damage falloff, headshot multipliers, learnable recoil patterns, firing spread bloom and recovery, time-to-kill (TTK) balance math, server-authoritative lag-compensated hit validation, and PvE shooter AI states. Use for FPS weapons, guns, recoil, spread, TTK tuning, or hit registration.
---

# Gameplay Combat and Shooter Systems

Implement crisp, fair Roblox ranged combat by choosing intentionally between hitscan and projectiles, balancing TTK as a coupled system, keeping recoil learnable, and validating hits authoritatively on the server.

## When to use

- Building FPS, third-person shooter, bow/spell projectile, or PvE arena combat on Roblox.
- Deciding between hitscan raycasts and physical/stepped projectiles.
- Tuning damage falloff, headshot multipliers, recoil kick, spread bloom/recovery, reload pacing, or time-to-kill (TTK).
- Fixing spongy or twitchy TTK, laser-sniper pistols, unfair pure-random recoil, or multiplayer hit-registration disputes.

## Rules

- **Server decides damage and ammo.** Clients play immediate local tracers, muzzle flashes, and neutral hit sparks for responsiveness; the server validates fire rate, magazine/ammo, origin sanity, line-of-sight/lag-rewound hitbox, and applies damage.
- **Tune TTK as one coupled equation.** Balance `targetHP`, `damagePerShot`, and `fireRate` together (`TTK = (ceil(HP / dmg) - 1) / rps`); use headshot multipliers (`1.5–2.0×`) to reward precision without wrecking body TTK.
- **Keep first shot accurate and recoil learnable.** Use a fixed/repeatable recoil pattern with smooth recovery instead of wild pure-random kick; grow spread cone while firing/moving and decay cleanly on pause.
- **Add range falloff to hitscan weapons.** Without near/far falloff, close-range weapons snipe across the map.
- **Always expose FOV and sensitivity options.** Missing FOV/sensitivity controls cause motion sickness; offer gamepad aim slowdown/magnetism for cross-platform fairness.

## Workflow

1. **Inspect character, camera, and remote contracts.** Use `search_game_tree` and `script_read` to inspect existing weapon tools, viewmodels, `Camera` scripts, and combat remotes.
2. **Author weapon config as data.** Define damage, fire rate, magazine size, reload time, falloff distances, headshot multiplier, spread bounds, and recoil tables in a shared `ReplicatedStorage` `ModuleScript` (client reads presentation stats; server enforces authoritative stats).
3. **Implement client feel + server validation.** Use `multi_edit` to build local tracer/recoil/hitmarker presentation plus server-authoritative `Workspace:Raycast` (or swept projectile stepping) with collision group filtering and lag-history validation.
4. **Playtest combat feel and multiplayer hit reg.** Run `start_stop_play` (including multi-client tests), verify TTK, falloff, recoil recovery, and kill confirms via `video_capture` and `get_console_output`.

## References

- Hitscan vs projectile tradeoffs, raycast/projectile patterns, and PvE shooter AI: notes title="Gameplay Combat and Shooter reference" section="Hitscan vs Projectile Shooting Models"
- Falloff curves, recoil patterns, spread bloom, TTK math, and lag compensation: notes title="Gameplay Combat and Shooter reference" section="Recoil Spread TTK and Lag Compensation"
- Combat Pipeline Damage Formula and Kill Credit: notes title="Gameplay Combat and Shooter reference" section="Combat Pipeline Damage Formula and Kill Credit"
- Hitboxes Melee End to End and Client Prediction: notes title="Gameplay Combat and Shooter reference" section="Hitboxes Melee End to End and Client Prediction"
- Explosions Ballistics and Arena Shooter Validation: notes title="Gameplay Combat and Shooter reference" section="Explosions Ballistics and Arena Shooter Validation"
- Status Effects Downed States and CC Timestamps: notes title="Gameplay Combat and Shooter reference" section="Status Effects Downed States and CC Timestamps"
- Weapon Motor6D Grips and Sticky-Free Attack Input: notes title="Gameplay Combat and Shooter reference" section="Weapon Motor6D Grips and Sticky-Free Attack Input"
