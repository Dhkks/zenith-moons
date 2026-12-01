---
name: design-game-craft
description: Raise Roblox game quality to top-studio craft across horror, survival, shooters, melee battlegrounds, souls-like RPGs, rhythm, tower defense, house building, and vehicles. Use when improving input feel, combat readability, horror pacing, client-predicted netcode, single-owner art direction, rhythm audio sync, build-tool UX, live-ops cadence, or benchmarking against 16 high-craft Roblox teardowns.
---

# Design High-Craft Roblox Games

Apply the shared engineering, art-direction, game-feel, and live-ops habits of 16 top high-production Roblox studios across 10 genres so your game feels responsive, readable, fair, and built to last.

## When to use

- Auditing why combat, movement, shooting, or driving feels sluggish or unreadable compared to flagship Roblox games.
- Designing horror pacing, entity rule tables, audio-first threat warnings, or co-op stealth without griefing.
- Architecting client-predicted / server-validated combat, capped parry/shot rewinds, momentum anti-exploit thresholds, vehicle streaming, song-clock rhythm sync, or versioned house-building saves.
- Planning named/flagged live updates, community-responsive patch notes, or cosmetic-first monetization under 2026 rules.

## Rules

- **Copy mechanisms, never surfaces.** Borrow the input grammar, netcode pattern, or pacing rule, and invent your own world, characters, art, and names.
- **Fix response before adding polish.** Deliver same-frame client feedback (sound, flash, hit-stop, scaled shake, reaction anim) while the server decides outcomes; offer comfort toggles for flashes, shake, and hit-stop.
- **Enforce one tell and one counter per threat.** Pair distinct verbs (hide, look away, freeze, duck, run, parry) with color + shape + spatial audio cues; put horror warnings on a dedicated `SoundGroup` the music slider cannot mute.
- **Predict locally, decide centrally, and measure real ceilings.** Validate shots, parries, and stuns with client timestamps plus a short capped rewind; set movement anti-exploit caps from measured legitimate tech plus margin (never base walk speed); normalize competitive hitboxes (e.g., fixed rig/volumes).
- **Own one coherent visual style and budget detail where the camera looks.** One art owner + one base shape/palette keeps character rosters and modular build kits coherent; stream open worlds ahead of fast vehicles and keep VFX bright-cored, dark-edged, and short-lived so the next action stays readable.
- **Ship behind feature flags and respect players in the store.** Gate major updates/characters behind flags for record-day load; sell cosmetics, creative capacity, or time rather than unearnable PvP power; disclose exact numerical odds + fail-closed `PolicyService` on every paid random roll and luck modifier.

## Workflow

1. **Audit feel, readability, and authority.** Use `script_read` and `execute_luau` to inspect input latency, hit/parry/block validation, `SoundGroup` routing, `Workspace.StreamingEnabled`, and DataStore save versioning.
2. **Implement craft upgrades.** Use `multi_edit` to add client-predicted feedback with server reconciliation, timestamped rewind caps, entity/weapon data tables, pooled VFX/UI frames, or feature flags.
3. **Polish art consistency and device comfort.** Use `generate_material`, `generate_texture`, and `generate_mesh` to align modular kits and silhouettes to one palette/rig budget; wire touch/gamepad parity and comfort toggles.
4. **Verify under real play conditions.** Run `start_stop_play`, inspect combat readability, sightlines, and mobile HUD via `screen_capture` and `video_capture`, and validate exploit thresholds, room hide-spot reachability, and save recovery via `execute_luau`.

## References

- Cross-studio craft pillars (feel, readability, horror pacing, netcode, art direction, cadence, community, monetization): notes title="Design Game Craft reference" section="High-Craft Principles Across Top Studios"
- Horror and survival teardowns (Pressure, Grace, Dandy's World, Piggy, Evade, Apocalypse Rising 2): notes title="Design Game Craft reference" section="Teardowns Horror and Survival Craft"
- Shooters, combat, and PvP teardowns (Phantom Forces, Arsenal, BedWars, Blade Ball, Jujutsu Shenanigans, Deepwoken): notes title="Design Game Craft reference" section="Teardowns Shooters Combat and Competitive PvP"
- Building, rhythm, tower defense, and vehicle teardowns (Welcome to Bloxburg, Funky Friday, Anime Vanguards, Driving Empire): notes title="Design Game Craft reference" section="Teardowns Building Rhythm Strategy and Vehicles"
