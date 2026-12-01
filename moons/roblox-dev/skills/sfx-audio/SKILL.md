---
name: sfx-audio
description: Design, source, vet, mix, and wire licensed Roblox combat and UI sound effects using a pooled client module or the Audio API. Use for SFX, hit/swing/footstep/UI click sounds, repetitive or late-feeling hits, SoundGroup buses, rolloff, and audio licensing.
---

# Roblox Combat and UI SFX

Build licensed, layered, on-beat sound effects for Roblox combat, footsteps, and UI using a pooled client audio module (or the Audio API for sidechain ducking and beat-locked playback).

## When to use

- Adding combat SFX (swings, impacts, spells, parries, crits, kills), footsteps, or UI feedback.
- Fixing audio that sounds repetitive, late, clipped, too quiet on mobile, or ignores volume sliders.
- Searching for Roblox-licensed Creator Store audio or preparing private uploads from licensed libraries.
- Wiring `KeyframeMarker`-synced sounds, `SoundGroup` buses, distance rolloff, or captions.

## Rules

- **Never invent an asset ID.** Ship unverified takes as `rbxassetid://REPLACE_ME` until replaced with an ID returned by `search_asset` in this session or supplied by the user. Skip placeholders with one warning per sound name.
- **Licensed sources only.** Prefer Roblox-licensed Creator Store audio first, then user-licensed premium libraries (uploaded privately under the experience owner or group). Every real ID requires a `source` entry and a line in the project audio manifest. Never distribute library sounds on the Creator Store or store raw audio files in repos, plugins, or free models.
- **Never download audio files.** The user downloads, edits, normalizes, and uploads private library assets.
- **Play cosmetic sounds on the client.** Local actions, predicted neutral contact, UI, and footsteps play locally; other players' actions play on each client from replicated events or animation markers at ~0.7x volume. Server-played sounds arrive a round trip late.
- **Predict only neutral contact.** Wait for server confirmation before playing crit, block, kill, loot, or player-hurt cues. Play kill and hurt confirmations 2D for that player only.
- **Route every sound through a bus.** Assign `Sound.SoundGroup` under `SoundService > Master > SFX / Music / UI / Ambience` so volume sliders control every sound.
- **Pair cues with visuals and captions.** Every gameplay-relevant telegraph or off-screen threat needs a visual twin and caption hook (skip captions for UI clicks, footsteps, and ambient beds).

## Workflow

1. **Inspect existing audio setup.** Use `script_read` or `execute_luau` to check `SoundService` buses, `StarterPlayerScripts` (including `RbxCharacterSounds`), and existing combat/UI scripts in Studio.
2. **Search Roblox-licensed Creator Store audio first.** Call `search_asset` with `scope = "creator_store"`, `assetType = "Audio"`, `verifiedCreatorsOnly = true`, `priceFilter = "free"`, `audioMaxDuration = 3`, and layer keywords from the preset table. Keep results authored by Roblox (flag community uploads for explicit user approval) and present name, creator, duration, and ID for the user to audition in Toolbox.
3. **Insert only on request.** If the user asks to preview a candidate in Studio, call `insert_asset` into a scratch folder. For missing layers, provide library keywords and editing specs (`-18 LUFS` momentary max, `-1 dBTP`, mono for 3D, trimmed head/tail, measured `peak`) or leave `rbxassetid://REPLACE_ME`.
4. **Scaffold or update the client SFX module.** Use `multi_edit` (or `execute_luau` to create instances) to add the pooled client SFX module in `ReplicatedStorage`, set up `SoundService > Master > SFX / Music / UI / Ambience`, register layered definitions with `source` metadata, and configure `InverseTapered` rolloff presets and voice caps (`24` PC / `16` touch).
5. **Bind markers, UI, and sliders.** Wire `Animator` tracks to `KeyframeMarker` maps (`TrailOn`, `Hit`, `DashStart`, `Impact`, `Deflect`, `Footstep`, `ChargeStart`, `Release`), hook UI buttons to `playUI`, map 0..1 settings sliders with `base * v^2`, and attach the caption handler. Call `preload` on spawn or equip.
6. **Verify in Play mode.** Use `start_stop_play` to test in Studio and confirm via `execute_luau` or playtesting: on-beat transient alignment (0.25x speed), no placeholder warnings for wired cues, crowd voice stealing without clipping, slider extremes, and live group-server playback.

## References

- Licensed sources, vendor rules, and Roblox upload limits: notes title="SFX Audio reference" section="Licensed Sourcing and Upload Rules"
- Audio vetting thresholds and user editing pipeline: notes title="SFX Audio reference" section="Vetting Checklist and Editing Pipeline"
- Layering, variation, timing, buses, rolloff, and accessibility: notes title="SFX Audio reference" section="Sound Design Mixing and Spatial Playbook"
- Combat, spell, footstep, and UI preset keywords and marker maps: notes title="SFX Audio reference" section="Combat and UI Sound Presets"
- Classic Sound vs Audio API, pooled client module architecture, and ship review: notes title="SFX Audio reference" section="Client Pooled Module and Audio API"
- Audio API Sync Emitters and Voice Input: notes title="SFX Audio reference" section="Audio API Sync Emitters and Voice Input"
- SoundGroup Mixer Bounds and Spatial Voice Caps: notes title="SFX Audio reference" section="SoundGroup Mixer Bounds and Spatial Voice Caps"
- Sound Asset Auditing Onset Trims and Layered Loops: notes title="SFX Audio reference" section="Sound Asset Auditing Onset Trims and Layered Loops"
- Adaptive Music and Beat Sync: notes title="SFX Audio reference" section="Adaptive Music and Beat Sync"
- Sound Fundamentals and Audio API Graph: notes title="SFX Audio reference" section="Sound Fundamentals and Audio API Graph"
- Spatial Mixing Combat Outcomes and Weapon Sound Design: notes title="SFX Audio reference" section="Spatial Mixing Combat Outcomes and Weapon Sound Design"
- Ambient Soundscapes Character Footsteps and Vehicle Audio: notes title="SFX Audio reference" section="Ambient Soundscapes Character Footsteps and Vehicle Audio"
- Music Playback Pipelines and 2026 Licensing Risk: notes title="SFX Audio reference" section="Music Playback Pipelines and 2026 Licensing Risk"
