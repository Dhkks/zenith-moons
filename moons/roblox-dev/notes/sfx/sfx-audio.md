---
title: SFX Audio reference
---

<!-- tldr:start -->
Complete reference for licensed Roblox combat and UI sound effects: approved audio sources and 2026 Roblox upload limits, `-18 LUFS` / `-1 dBTP` quality vetting and editing pipeline, layered sound design, round-robin variation, animation-marker timing, `SoundGroup` bus mixing, `InverseTapered` rolloff presets, combat/UI search-keyword presets, Classic `Sound` vs Audio API tradeoffs, and pooled client SFX module architecture.
<!-- tldr:end -->

## Licensed Sourcing and Upload Rules

Source sounds only from Roblox-licensed Creator Store audio or commercial libraries the developer holds a valid license for. Re-read vendor purchase licenses before shipping; facts below were verified 2026-10-29.

| Source | Tier | Cost | Commercial Games | Upload to Roblox | Attribution | Official URL |
|---|---|---|---|---|---|---|
| **Roblox Creator Store (Roblox-licensed)** | Pro partner catalogue (100,000+ SFX/music, e.g., APM Music, Monstercat) | Free | Yes, inside Roblox | No upload needed; use existing ID | None stated | https://create.roblox.com/docs/audio/assets |
| **Sonniss GameAudioGDC** | Pro library content | Free (~7.5 GB GDC 2026 + archives) | Yes: worldwide, royalty-free, unlimited projects | Private asset inside game | Not required | https://gdc.sonniss.com ; https://sonniss.com/gdc-bundle-license/ (v2.0, 2026-08-27) |
| **BOOM Library** | Top tier (designed & construction kits) | Paid per library (single-user vs team EULA) | Yes, video games named; no extra fees | Private asset inside game | Not required for synced use | https://www.boomlibrary.com/terms-conditions-regular/ |
| **A Sound Effect** | High (independent & pro marketplace; vet each pack) | Paid per library (seats on invoice) | Yes, video games & mobile apps; perpetual, royalty-free | Private asset inside game | Not mentioned in EULA | https://asoundeffect.com/license-agreement (2026-10-17) |
| **Soundly (Pro)** | High (pro catalogue + add-ons) | Subscription | Yes, video games in sync grant | Private asset inside game | Not required | https://getsoundly.com/assets/Soundly-EULA.pdf (2024-11-04) |
| **Splice Sounds** | Mid-high (music-oriented; vet SFX packs) | Subscription (~$12.99-$19.99/mo) | Yes, video games; royalty-free, perpetual for downloads | Private asset inside game | Not required | https://splice.com/terms |

**Universal vendor restrictions:**
- **No redistribution:** Never expose standalone sounds (raw or processed) in public repos, plugins, free models, or shared place files. Sonniss explicitly keeps redesigned sounds under its license.
- **Private Roblox uploads only:** Never enable "Distribute on Creator Store" for library sounds. Upload privately under the experience owner (the Group for group games).
- **Vendor caveats:** Soundly covers released versions after cancellation, not new major versions (risky for live Roblox games; also excludes its Freesound add-on). Splice users should save the per-sample certified license PDF. Sonniss, A Sound Effect, and Soundly forbid AI training.
- **Avoid / unverified:** Epidemic Sound (business route unclear for games), Artlist (does not name games; bars separate asset files), ZapSplat (mixed quality, attribution on free tier), and unverified community Creator Store uploads (only if the user explicitly accepts unverified rights).

**Roblox audio upload rules (2026):**
- Formats: `.mp3`, `.ogg`, `.wav`, `.flac`; `< 20 MB`; `< 7 min`; `<= 48 kHz`; mono, stereo, 3.0, or 5.1.
- Monthly caps: `2,000` per 30 days (ID-verified) or `100` (unverified).
- Private by default; grant experience permission. Personal uploads play silently in live group games—always upload to the group.
- Takedowns fail silently; maintain an audio manifest (`source`, license, uploader, date, `peak`) and load-check IDs.

**Studio MCP sourcing flow:**
```lua
-- Use Studio MCP search_asset (first choice):
-- scope = "creator_store", assetType = "Audio", query = "sword swing whoosh",
-- verifiedCreatorsOnly = true, priceFilter = "free", audioMaxDuration = 3, maxResults = 20
```
Filter for creator `Roblox`, show candidates (name, creator, duration, ID) for user audition in Toolbox, and call `insert_asset` into a scratch folder only when requested. Record `source = "Creator Store, Roblox-licensed, <asset name>"` or `"<vendor> <pack>, <licence>, uploaded by <group>, <date>"`. Leave unfound layers as `rbxassetid://REPLACE_ME`.

## Vetting Checklist and Editing Pipeline

Reject any candidate failing a threshold; most raw library takes require editing before upload.

| Check | Threshold | Why |
|---|---|---|
| Sample rate | `48 kHz` or `44.1 kHz` native (never upsampled) | Roblox supports up to 48 kHz; lower rates dull impact cracks |
| Clipping | Zero flat-topped peaks; true peak `<= -1 dBTP` | Clipped audio cannot be rescued by lowering gain; lossy encoding can overshoot `0 dB` |
| Onset | First transient within `~10 ms` of start after trim; `peak` measured | Marker plays seek to `peak` so cracks hit on-frame (`30 ms` fuses, `80 ms` reads as lag) |
| Dry for 3D | No baked room/hall reverb; decay `< -60 dB` within `0.3 s` (melee) | Engine spatialization provides space; baked reverb smears combos and breaks at range |
| Loudness | `-18 LUFS` momentary max (`400 ms` window), `+-1 LU` for all one-shots & UI | Uniform loudness makes `volume` the whole mix and keeps headroom |
| Tails | Trimmed at `-60 dB` with fade; `<= 0.6 s` melee, `<= 2 s` explosions | Long tails stack under combos and exhaust voice caps |
| Variations | `>= 3` takes for frequent actions (swings, hits, clicks, pickups); `4-6` for footsteps | Pitch jitter alone cannot disguise a single repeated file |
| Channels | Mono for all 3D positional SFX; stereo only for 2D UI, own sweeteners, music, ambience | Positional sources are points; mono halves memory and prevents phase issues |
| Character | Consistent weapon size/material across takes; no voice or music bleed | Mismatched takes break round-robin cohesion |

**Why `-18 LUFS` momentary max:** Roblox does not normalize SFX loudness. Matching every file to `-18 LUFS` makes per-layer `volume` control the entire mix without balance shifts when swapping takes, matches mobile/handheld loudness norms (Roblox's primary audience), and leaves headroom for 3-4 stacked layers plus other players before master clipping. Use momentary max because integrated LUFS gating is unreliable below ~0.5 s. Keep UI and footsteps quiet via `volume` (`0.15` to `0.35`), not quieter exports.

**User editing pipeline (run locally on licensed copies, never in repo):**
1. Import at native `48` or `44.1 kHz`; archive untouched originals privately.
2. Trim head to just before the transient (keep `30-60 ms` swell on whooshes and full build on risers); trim tail at `-60 dB`.
3. Apply `1-2 ms` fade-in (skip if transient is at sample 0) and `10-50 ms` fade-out.
4. High-pass rumble below `30-40 Hz`; clean clicks and room noise.
5. Sum 3D sounds to mono and check for phase hollowing (if hollow, keep one channel).
6. Normalize to `-18 LUFS` momentary max with `-1 dBTP` true-peak limit.
7. Export `.ogg` (Vorbis quality `>= 6`), same sample rate, named `<Def>_<layer>_<nn>.ogg`.
8. Measure transient `peak` time in seconds and record it in the layer definition.
9. Upload privately under the experience owner and log a manifest entry.

**Recommended tools:** Free: Audacity, ocenaudio, Youlean Loudness Meter (free). Pro: REAPER (batch loudness + true-peak render), iZotope RX (de-click/de-noise/de-reverb), Adobe Audition (Match Loudness), Soundminer, Soundly.

## Sound Design Mixing and Spatial Playbook

**Layering:** Stack distinct frequency roles rather than raising volume for bigger actions. Split pre-designed library files or use construction-kit stems so each layer keeps its own round-robin bag and timing.

| Layer | Role | Sword Example |
|---|---|---|
| Transient | Instant read (`5-60 ms`) | Slash crack, contact thud |
| Body | Weight and material | Metallic or air swish |
| Tail | Scale and space (keep short) | Lower, quieter whoosh `+0.1 s` |
| Sweetener (optional) | Elemental or special identity | Ice crackle, electric zap, ring |

**Variation:**
- Shuffle takes into a round-robin bag and draw without replacement, swapping if the first draw matches the previous take.
- Apply `+-3%` to `+-6%` pitch jitter and `+-1` to `+-2 dB` volume jitter on transients and bodies.
- Keep learned tonal cues at fixed pitch (`NumberRange.new(1)`): crit stings, charge risers, kill confirms.
- Combo pitch climb: multiply by `1.059 ^ step` (one semitone per hit), capped at 4-5 steps.
- `PlaybackSpeed` shifts pitch and duration together; use a lower source recording or pitch-shift effect rather than slowing roars down.

**Timing and authority:**
- Cosmetic audio runs on the client. Play other players' combat from replicated events or animation markers at `~0.7x` (`onlookerVolume`).
- Predict only neutral hit contact (`HitSpark`). Wait on the server for crit, block, kill, loot, and player-hurt cues; play kill and hurt confirms 2D for that player only.
- Latency budget: `0-30 ms` late fuses with visuals; `80 ms+` feels like input lag.
- On `KeyframeMarker` callbacks, set `onBeat = true` so layers start at `TimePosition = layer.peak`. Start whooshes on `TrailOn` (or from `0` on `Hit` to cover a `0.11-0.13 s` VFX sweep-in)—never trim a swing to its peak.
- Cancel delayed layers if an animation stops early; let already-ringing tails finish except charge risers (stop immediately). Never pause audio during hit-stop.

**Mix and buses:**
- Build `SoundService > Master > SFX / Music / UI / Ambience` (`SoundGroup` hierarchy). Set `Sound.SoundGroup = bus`—do not parent sounds inside `SoundGroup` objects.
- Map `0..1` settings sliders with a squared curve: `bus.Volume = base * v * v` (defaults: `Master = 1`, `SFX = 1`, `Music = 0.7`, `UI = 0.8`, `Ambience = 0.8`).
- Mix hierarchy: own actions loudest > enemies > UI well below combat > music/ambience bed.
- Duck `Music` and `Ambience` by `3-6 dB` (`250-500 ms` release) on heavy impacts by tweening the `SoundGroup` volume (classic `Sound` lacks sidechain).

**Spatial vs 2D and rolloff:**
- A `Sound` under a `BasePart` or `Attachment` is 3D; under `SoundService` or GUI it is 2D.
- Third-person cameras sit `15-25` studs behind the player, so play the local player's own combat sounds 2D (or with large min distance) and other players' sounds on their `HumanoidRootPart`.
- Never keep Roblox's `10 / 10000` stud defaults. Use `Enum.RollOffMode.InverseTapered` (smoothly hits zero at max distance):

| Preset | Min (studs) | Max (studs) |
|---|---|---|
| `footstep` | 5 | 50 |
| `melee` | 8 | 100 |
| `ability` | 12 | 200 |
| `explosion` | 30 | 450 |

**Voice caps, footsteps, preloading, and accessibility:**
- Cap live one-shot voices (`24` PC, `16` touch), enforce per-name cooldown (`30 ms` prevents 20 identical frame-stacked hits) and `maxInstances`, choke rapid repeats (`Swing`, `ChargeUp`), distance-gate beyond `rolloff.max`, and steal the oldest lowest-priority voice (never steal priority 5 hurt/kill confirms).
- Pool and reuse `Sound` instances; call `ContentProvider:PreloadAsync` on equip/spawn (fresh uploads can fail to preload for `20-60 s`).
- Footsteps: override default audio with an empty `LocalScript` named `RbxCharacterSounds` in `StarterPlayerScripts`, then trigger per-surface defs on `Footstep` animation markers for every character.
- Accessibility: invoke a caption handler with 3D world position (for directional indicators) on gameplay-bearing cues only; pair every telegraph with a visual cue; ensure high-priority cues carry `1-4 kHz` energy to read on phone speakers.

## Combat and UI Sound Presets

Use these keywords for `search_asset` or licensed library searches. Delays are in seconds after trigger (`@0.12`).

| Sequence / Event | Sound Def | Transient | Body | Tail / Sweetener |
|---|---|---|---|---|
| Any swing (`TrailOn`) | `Swing` (choke, pri 2) | — | sword swing whoosh light (x3) | — |
| Wide heavy sweep | `SlashSweep` (choke, pri 3) | sword slash swipe metal (`peak 0.003`) | heavy sword swing whoosh | soft air whoosh `@0.12`, pitch `0.82-0.9` |
| Double slash | `CrescentDouble` (pri 3) | blade slice swipe (`peak 0.003`) | fast sword whoosh; 2nd body `@0.08`, pitch `1.05-1.12` | magic sparkle shimmer `@0.05`, pitch `1.25-1.4` |
| Overhead slam | `OverheadCleave` (pri 3, ability) | heavy ground impact hit `@0.11` (`peak 0.004`) | heavy weapon swing whoosh low (`0.88-0.95`) | rock debris crumble `@0.17`, pitch `0.65-0.75` |
| Forward stab | `ThrustPierce` (choke, pri 3) | spear stab whoosh short (`peak 0.05`) | blade ring shing metal (quiet, `1.6-1.7`) | body punch impact thump `@0.05`, pitch `1.25-1.35` |
| Dash | `DashTrail` (choke, pri 2) | dash launch thump (`peak 0.004`, `0.78-0.85`) | fast whoosh pass by (`1.08-1.15`) | wind whoosh tail `@0.15` |
| Neutral contact | `HitSpark` (pri 4, predicted) | sword hit impact flesh (x3, `peak 0.004`) | metal hit clang short (`1.2-1.28`) | impact grit debris small (`0.8-0.9`) |
| Heavy charge | `ChargeUp` (choke, fixed pitch, captioned) | — | energy charge riser power up | metal ping ting bright `@0.95`, pitch `2.0` |
| Ice impact | `IceExplosion` (pri 4, explosion, captioned) | ice impact hit (`peak 0.004`, `1.15-1.25`) | ice shatter glass break | ice crackle freeze `@0.15`; cold wind whoosh (`0.68-0.74`) |
| Ice projectile | `IceBallCharge` / `IceBallRelease` | — | ice magic charge (`1.3`) / magic projectile whoosh (`1.15-1.25`) | ice crackle freeze `@0.2` / ice sparkle crackle (`1.4-1.5`) |
| Lightning cast | `LightningBallCharge` / `LightningBallRelease` / `LightningExplosion` | — / electric zap spark (`peak 0.013`) / thunder crack close (`peak 0.003`) | electric charge riser + buzz hum / magic projectile whoosh / electric zap spark | electric zap spark `@0.35` / — / heavy ground impact hit |
| Ground slam | `GroundImpact` (pri 3, ability) | ground slam heavy impact (`peak 0.004`) | — | rock debris crumble `@0.08`, pitch `0.6-0.7` |
| Server outcomes | `Blocked` / `Crit` (2D, pri 5) / `Kill` (2D, pri 5) | sword block parry metal clash / critical hit sting metal ring (`1.5`) / kill confirm sting (fixed) | — | — |
| Footsteps | `Footstep` (pri 1, cd `0.08`, max `2`) | footstep concrete/grass/wood/metal/sand (4-6 takes, `vol 0.3`) | — | — |
| UI (2D, `UI` bus) | `UIHover` / `UIClick` / `UIConfirm` / `UIError` / `CoinPickup` | ui hover tick soft (`0.15`, cd `0.06`) / ui button click (x3, `0.35`) / ui confirm positive / ui error negative / coin pickup collect (x3) | — | — |

Keep UI sounds in one cohesive timbre family from a single pack with a consistent pitch ladder (higher for positive, lower for negative).

**KeyframeMarker routing maps:**
- `Default`: `TrailOn` -> `Swing`; `Hit` (`"1"`, `"2"`, `"dash"`, default -> `CrescentDouble`; `"3"` -> `OverheadCleave`; `"heavy"` -> `SlashSweep`; `"thrust"` -> `ThrustPierce`); `DashStart` -> `DashTrail`; `Impact` (`"ice"` -> `IceExplosion`; `"lightning"` -> `LightningExplosion`; default -> `GroundImpact`); `Deflect` -> `Blocked`; `Footstep` -> `Footstep`.
- `IceBallCast`: `ChargeStart` -> `IceBallCharge`, `Release` -> `IceBallRelease`, `Impact` -> `IceExplosion`.
- `LightningBallCast`: `ChargeStart` -> `LightningBallCharge`, `Release` -> `LightningBallRelease`, `Impact` -> `LightningExplosion`.

## Client Pooled Module and Audio API

**Classic `Sound` vs Audio API:**

| Aspect | Classic `Sound` + `SoundGroup` | Audio API |
|---|---|---|
| Objects | `Sound`, `SoundGroup`, `SoundEffect` children | `AudioPlayer` -> `Wire` -> `AudioEmitter` (3D) or `AudioFader` -> `AudioDeviceOutput` (2D); `AudioListener` -> output |
| Docs stance | Broadly supported, now marked discouraged | Recommended for new projects |
| Strengths | Simple setup, zero listener boilerplate, universal compatibility | True fader buses, `AudioCompressor` `"Sidechain"` ducking, custom curves (`SetDistanceAttenuation`), sample-accurate `Play(atTime)` on `SoundService:GetMixerTime()`, `AudioInteractionGroup` |
| Gotchas | No native sidechain; `PlaybackSpeed` couples pitch & length | 3D is silent without a listener (`SoundService.DefaultListenerLocation` `Camera`/`Character` or custom); `AudioPlayer.Volume` defaults to `1` (not `0.5`); pin names must match (`Wire.Connected`) |

Use classic `Sound` for fast setup and broad compatibility; switch to the Audio API for sidechain ducking, beat-locked music/stingers, directional emitters, or voice chat—keeping the same pooling, layering, round-robin bag, and voice-cap architecture (`AudioPlayer` + `AudioEmitter` pairs).

**Pooled client module contract (`ReplicatedStorage.ClientSFX`, `--!strict`, client-only):**
- **Voice pool:** Reuse `Sound` instances parked under `SoundService.SFXPool`. On `Sound.Ended` (if not `IsPlaying`), reset `busyUntil = 0` and reparent to the pool. On `Sound.Destroying` (if a target `BasePart` is destroyed), remove the voice from the pool and destroy its `Terrain` `Attachment` anchor (used for `Vector3` targets).
- **Voice stealing:** Free voice first -> allocate up to `maxVoices` (`24` PC, `16` touch when `TouchEnabled and not KeyboardEnabled`) -> steal oldest voice with `v.priority <= priority`. Estimate busy window as `(TimeLength - skip) / speed` (fallback `2 s` if unloaded).
- **Round-robin bag:** Clone `layer.ids`, Fisher-Yates shuffle, swap first/last if top equals `bag.last`, pop from end. Warn once per name on `REPLACE_ME` placeholders or missing `layer.source`.
- **Per-play cancellation:** `play(name, at?, opts?)` returns `cancel(stopPlaying?)`. Delayed layers check `token.cancelled`; `cancel(false)` cancels pending delayed layers while letting active tails ring (used on `AnimationTrack.Stopped`), while `cancel(true)` stops active voices immediately (used on interrupted `ChargeUp` risers).

**Client usage example (`StarterPlayerScripts/SFXClient.client.luau`):**
```lua
--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local SFX = require(ReplicatedStorage:WaitForChild("ClientSFX"))
SFX.setupBuses()
SFX.preload()

local localPlayer = Players.LocalPlayer

local function onCharacter(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	local root = character:WaitForChild("HumanoidRootPart", 10)
	if not humanoid or not root or not root:IsA("BasePart") then return end
	local animator = humanoid:WaitForChild("Animator", 10)
	if not animator or not animator:IsA("Animator") then return end

	local isLocal = player == localPlayer
	-- Own actions 2D at full volume; other players 3D on root at 0.7x
	local unbind = SFX.bindAnimator(animator, SFX.Maps.Default, if isLocal then nil else root, {
		volume = if isLocal then 1 else SFX.Config.onlookerVolume,
		onPlay = { SwordHeavy = "ChargeUp" },
	})
	character.AncestryChanged:Connect(function(_, parent)
		if parent == nil then unbind() end
	end)
end

local function onPlayer(player: Player)
	player.CharacterAdded:Connect(function(c) onCharacter(player, c) end)
	if player.Character then task.spawn(onCharacter, player, player.Character) end
end
Players.PlayerAdded:Connect(onPlayer)
for _, p in Players:GetPlayers() do task.spawn(onPlayer, p) end

-- UI hooks (2D, UI bus) and settings sliders (0..1 -> base * v^2):
-- button.MouseEnter:Connect(function() SFX.playUI("UIHover") end)
-- button.Activated:Connect(function() SFX.playUI("UIClick") end)
-- SFX.setBusVolume("Music", sliderValue)
-- SFX.setCaptionHandler(function(text, worldPos) --[[ show caption + arrow ]] end)
```

**Pre-shipping review checklist:**
1. Every real asset ID has a `source` field and manifest line; no library audio distributed on Creator Store; no raw files in repo.
2. Playtest muted, then eyes closed: every combat outcome must read clearly in both modes.
3. Inspect at `0.25x` speed: impact transients land on the hit frame.
4. Trigger frequent sounds 50 times consecutively: zero ear fatigue or obvious repetition.
5. Crowd test (8 players, 20 enemies): no master clipping, phasing, or dropped priority-5 cues.
6. Phone speaker test: critical cues cut through in `1-4 kHz`.
7. Slider extremes (`0` and `1` per bus): no essential gameplay cue depends solely on a mutable bus.
8. Live server test under the experience group: zero silent assets from personal-ownership uploads.

## Audio API Sync Emitters and Voice Input

- **`AudioPlayer` asset property & sample-aligned sync:** Avoid deprecated `AudioPlayer.AssetId` in new code—use **`AudioPlayer.Asset`** (`Content`). To start multi-stem adaptive music phase-locked to the exact sample, schedule all stems together with `AudioPlayer:Play(atTime)` using **`SoundService:GetMixerTime()`** (e.g., `local t = SoundService:GetMixerTime() + 0.05` passed to each stem).
- **Pooled `AudioEmitter` rigs:** Every `AudioPlayer` must wire to an `AudioEmitter` or `AudioDeviceOutput`. For spatial one-shots, pre-allocate a pool of `N` emitter rigs—each an anchored, non-colliding, non-querying helper part (`CanCollide = false`, `CanQuery = false`, `CanTouch = false`) holding an `Attachment` plus pre-wired `AudioPlayer` -> `AudioEmitter`.
- **`AudioDeviceInput` access lists & `AudioAnalyzer` caveat:** `AudioDeviceInput` exposes a player's mic (`Player`, `Muted`, `Active`, `Volume`) when `VoiceChatService.UseAudioApi` routes voice into the audio graph. Restrict who hears a mic by setting `AccessType = Enum.AccessModifierType.Allow` and calling `audioDeviceInput:SetUserIdAccessList(userIds)`. **Gotcha:** `AudioAnalyzer` exposes levels client-side only (never raw audio) and its **spectrum returns empty whenever any upstream input is an `AudioDeviceInput`**.

## SoundGroup Mixer Bounds and Spatial Voice Caps

### `SoundGroup` Mixer Rules

- `SoundGroup.Volume` accepts values from **`0` to `10`**, not just `0` to `1`—map a player's `100%` mixer slider to the authored reference level (usually **`1.0`**) so `100%` means "as mixed" without clipping.
- **Assign every sound at creation:** If a player drags the Music slider to `0%` and a track keeps playing, a `Sound` (often spawned at runtime) was created without a `SoundGroup`. Assign `SoundGroup` in your central play helper and run an audit script to catch unassigned sounds.
- **Dedicated warning bus:** Never route gameplay danger or warning cues onto the `Music` `SoundGroup`—put warnings on their own `SoundGroup` so muting music cannot silence critical threat audio.

### `Spatial Audio` Voice Limits and Mixing Hygiene

- **Request dry source audio:** When generating or sourcing SFX, always ask for **dry** clips with no baked room reverb or long tails—Roblox's emitters and `SoundEffect`s supply world space, and baked reverb clashes with the environment.
- **Remote vehicle voice cap:** Limit simultaneously audible remote vehicle engines/tyres to the **nearest `4–6` cars** (rule of thumb) to preserve audio voice budget and clarity.
- **Weather bed ducking & central captions:** Duck ambient weather beds slightly whenever combat cues play so critical hits and telegraphs remain audible, and emit accessibility sound captions from the same single sound-play helper that handles pooling and throttling.

## Sound Asset Auditing Onset Trims and Layered Loops

Five field-proven Roblox audio pitfalls and fixes:

1. **Reused ID drift:** Config labels drift far from actual uploaded audio (e.g., a `"chime"` entry reused in 95 places that was actually a lightsaber deflect). Audit every `Sound` instance and `rbxassetid://(%d+)` literal in scripts via `execute_luau`, querying `MarketplaceService:GetProductInfoAsync(id, Enum.InfoType.Asset)` (replaces deprecated `GetProductInfo`; throttle `task.wait(0.2)` per call). Sort by reference count, audition the top 20 solo, and centralize IDs behind semantic role keys (`UI.Confirm`, `Combat.Deflect`) in one config table.
2. **Over-aggressive batch onset trimming:** Naive amplitude threshold trimming clips quiet swells and turns whooshes into harsh clicks. Trim a few milliseconds *before* the **`-40 dB`** crossing, and preview trim offsets non-destructively in Studio using `Sound.PlaybackRegion` with `Sound.PlaybackRegionsEnabled = true`.
3. **Fade-ins too short:** Swells `< 10 ms` feel abrupt and disconnected from motion. Target **`30–60 ms`** whoosh fade-ins and align the audio **loudness peak**—not file start—to the animation contact frame.
4. **Phasey combo overlaps:** Enforce **`1` active voice per sound key per source** (stop/fade prior instance), apply a global concurrent cap per key (e.g. **`4`** simultaneous hits), and add **`±3–5%`** random `PlaybackSpeed` variance to eliminate comb-filtering.
5. **Baked single-file loops:** Splitting sustained weapon/ambient loops into separate `Sound` layers (e.g., low body hum vs high swing whine) routed to separate `SoundGroup`s lets mix/settings duck fatiguing highs without silencing the whole cue. Always stop layered loop tables with nil-safe iteration (never `ipairs` over an array literal that may contain `nil`).

## Adaptive Music and Beat Sync

Static looping tracks flatten combat and exploration pacing. Make Roblox music respond dynamically to gameplay intensity using two complementary methods—**vertical layering** and **horizontal re-sequencing**—driven from the audio clock rather than frame deltas.

### Decibel Gain and Headroom

Human loudness perception is logarithmic. Settings sliders and ducking curves should reason in decibels (`dB`) or perceptual powers rather than raw linear amplitude:

```lua
--!strict
local function linearToDb(linear: number): number
	if linear <= 0.0001 then
		return -80
	end
	return 20 * math.log10(linear)
end

local function dbToLinear(db: number): number
	if db <= -80 then
		return 0
	end
	return 10 ^ (db / 20)
end
```

- Leave headroom on `Master` so stacked stems and SFX peak below `0 dBFS` (target roughly `-14` to `-18 LUFS` depending on mix density). Treat a limiter on `Master` as a safety net, not a mixing substitute.
- For sidechain ducking under voice or heavy combat impacts: use the Roblox Audio API (`AudioCompressor` sidechain input) or tween a `SoundGroup` / `AudioFader` down by `-3` to `-12 dB` with a fast attack (`~10 ms`–`80 ms`) and smooth release (`250`–`500 ms`) to prevent audible pumping.

### Vertical Layering (Stem Re-Orchestration)

Author all stems (e.g., `Base`, `Percussion`, `Tension`) at identical BPM and exact bar-aligned sample length. Start every stem at the same instant so they remain phase-locked, then fade individual volumes smoothly (`0.5`–`1.5 s` tweens; instant cuts sound mechanical):

```lua
--!strict
local TweenService = game:GetService("TweenService")

export type StemRig = {
	stems: { [string]: Sound },
	tweens: { [string]: Tween },
}

local function startStems(rig: StemRig, activeName: string)
	for name, sound in rig.stems do
		sound.Looped = true
		sound.Volume = if name == activeName then 0.7 else 0
		sound.TimePosition = 0
		sound:Play()
	end
end

local function setIntensityTier(rig: StemRig, tier: number, fadeSec: number?)
	local info = TweenInfo.new(fadeSec or 0.8, Enum.EasingStyle.Sine, Enum.EasingDirection.Out)
	local targets = {
		Base = 0.7,
		Percussion = if tier >= 1 then 0.7 else 0,
		Tension = if tier >= 2 then 0.7 else 0,
	}
	for name, targetVol in targets do
		local sound = rig.stems[name]
		if not sound then continue end
		if rig.tweens[name] then rig.tweens[name]:Cancel() end
		local tw = TweenService:Create(sound, info, { Volume = targetVol })
		rig.tweens[name] = tw
		tw:Play()
	end
end
```

Keep active stem counts modest on mobile devices to stay within voice and memory budgets.

### Horizontal Re-Sequencing and Stingers

Split music into musical sections (`Explore`, `Combat`, `Boss`, `Victory`) trimmed cleanly at bar boundaries with zero-crossing loop seams. Queue section switches and execute them at the next beat or bar boundary using the active track's `TimePosition` (or `SoundService:GetMixerTime()` with `AudioPlayer:Play(atTime)`):

```lua
--!strict
local BPM = 120
local BEATS_PER_BAR = 4
local SEC_PER_BEAT = 60 / BPM
local SEC_PER_BAR = SEC_PER_BEAT * BEATS_PER_BAR

local function currentBeat(timePos: number): number
	return math.floor(timePos / SEC_PER_BEAT)
end

local function secondsUntilNextBar(timePos: number): number
	local remainder = timePos % SEC_PER_BAR
	return SEC_PER_BAR - remainder
end
```

Transition polish ladder:
1. **Immediate crossfade (`0.2`–`0.5 s`):** acceptable for low-stakes ambient shifts.
2. **Quantized switch:** wait `secondsUntilNextBar(active.TimePosition)` then crossfade so downbeats stay locked.
3. **Transition bridge:** play a short 1–2 bar fill connecting Section A to Section B.
4. **Stingers:** layer one-shot musical accents (boss reveal, quest complete) over the active bed without interrupting the loop.

### Smoothed Intensity and Hysteresis

Never map raw enemy count or a single damage event straight to music tiers; it causes jarring oscillation. Smooth inputs toward a `0..1` intensity value and apply **hysteresis** (higher threshold to escalate than to de-escalate):

```lua
--!strict
local intensity = 0
local tier = 0

local function updateIntensity(nearbyEnemies: number, hpRatio: number, dt: number): number
	local threat = math.clamp(nearbyEnemies / 5, 0, 1) * (1 - 0.4 * math.clamp(hpRatio, 0, 1))
	local alpha = 1 - math.exp(-1.5 * dt)
	intensity += (threat - intensity) * alpha

	if tier == 0 and intensity > 0.60 then
		tier = 1
	elseif tier == 1 and intensity < 0.40 then
		tier = 0
	elseif tier == 1 and intensity > 0.82 then
		tier = 2
	elseif tier == 2 and intensity < 0.62 then
		tier = 1
	end
	return tier
end
```

**Gotchas:**
- Never drive beat-synced gameplay or bar transitions from accumulated `Heartbeat` `dt`—frame jitter causes drift. Read `Sound.TimePosition` or `SoundService:GetMixerTime()`.
- Always verify stem alignment and loop wrap seams on both headphones and speakers; a 5 ms trim gap creates an audible click every bar.

## Sound Fundamentals and Audio API Graph

### Classic `Sound` Defaults, Bridge APIs, and Waveform Calibration
Roblox docs discourage classic `Sound`/`SoundGroup`/`SoundEffect` in favor of the modular Audio API, though classic remains supported:
- **Defaults & quirks:** `Sound.Volume` (`0.5`, `0..10`, multiplies `SoundGroup.Volume` default `0.5`—`0.5 * 0.5 = 0.25`); `PlaybackSpeed` (`1`, **not replicated**); `PlaybackRegionsEnabled`/`PlaybackRegion`/`LoopRegion` (`0..60000`); `RollOffMode` (`Inverse`), `RollOffMinDistance` (`10`), `RollOffMaxDistance` (`10000`); `PlayOnRemove` (`false`, fires on `Destroy` or `Parent = nil`); `TimeLength` (`0` until loaded); `PlaybackLoudness` (`0..1000`, client).
- **Useful helpers:** `SoundService.VolumetricAudio` makes sounds on large `BasePart`s surround the listener inside and attenuate directionally outside; `SoundService:PlayLocalSound(sound)` plays a local copy regardless of parent; `Sound:GetUnderlyingAudioPlayer()` bridges classic sounds to the Audio API; `PitchShiftSoundEffect` / `AudioPitchShifter` (`0.5..2`) decouple pitch from duration.
- **Dense waveform measurement (`AudioPlayer:GetWaveformAsync`) & aliasing trap:** sampling a `2 s` file at only `60` points drifted by `±48%`. Sample densely (`~2000` samples/s, clamped `64..200000`), set `Volume = target / measured`, start `15 ms` before measured onset, correlate waveforms in Edit to catch duplicate uploads, and keep removed/forbidden IDs as inert table rows:
```lua
--!strict
local function measure(assetId: string, sps: number?): { peak: number, rms: number, onset: number, length: number }?
	local p = Instance.new("AudioPlayer"); p.Asset = assetId; p.Parent = game:GetService("SoundService")
	local dl = os.clock() + 10
	while not p.IsReady and os.clock() < dl do task.wait(0.1) end
	if not p.IsReady then p:Destroy(); return nil end
	local len = p.TimeLength
	local wave = p:GetWaveformAsync(NumberRange.new(0, len), math.clamp(math.floor(len * (sps or 2000)), 64, 200000))
	p:Destroy()
	if #wave == 0 then return nil end
	local peak, sumSq, onset = 0, 0, 0
	for _, v in wave do local a = math.abs(v); if a > peak then peak = a end; sumSq += v * v end
	for i, v in wave do if math.abs(v) >= peak * 0.1 then onset = (i - 1) / #wave * len; break end end
	return { peak = peak, rms = math.sqrt(sumSq / #wave), onset = onset, length = len }
end
```

### Modular Audio API Graph, Effects, and Per-Category Buses
- **Four roles:** Producers (`AudioPlayer`, `AudioDeviceInput`, `AudioTextToSpeech`), Consumers (`AudioEmitter`, `AudioDeviceOutput` with `.Player` filter, `AudioSpeechToText`, `AudioAnalyzer`), Modifiers (all support `Bypass`), and Bridges (`Wire` with `SourceInstance`/`TargetInstance`/`SourceName` `"Output"`/`TargetName` `"Input"`/`Connected`, `AudioListener`). Many wires to 1 input mix; 1 output to many wires splits.
- **Core properties & gotchas:**
  - `SoundService.DefaultListenerLocation`: `Default` (camera only if voice chat enabled), `Character`, `Camera`, or `None` (use `None` for custom category buses; re-parent camera listeners on `Workspace:GetPropertyChangedSignal("CurrentCamera")`). `SoundService.CharacterSoundsUseNewApi` switches default character sounds.
  - `AudioPlayer`: `Volume` defaults to **`1`** (2x classic `0.5`), `AutoLoad = true`, `AutoPlay = false` (local only), `IsReady` (can drop under extreme memory pressure), `PlaybackSpeed` (`0..20`), `Play(atTime?)`/`Stop(atTime?)`/`Cancel(actionId)`. `Ended` does **not** fire on loop or early stop—watch `IsPlaying`.
  - `AudioEmitter` / `AudioListener`: `AudioInteractionGroup` must match exactly; `DistanceAttenuationMode` (`Custom` default, or `Inverse`/`InverseTapered`/`Linear`/`LinearSquared` with `DistanceAttenuationBounds` `4..10000`); `SetDistanceAttenuation`/`SetAngleAttenuation` accept up to `400` points (`0..180°`); `GetAudibilityFor(other)` (`0..1`, usable for AI stealth hearing); `AcousticSimulationEnabled` is gated by `SoundService.AcousticSimulationEnabled` (`false` default).
  - **Key effects:** `AudioFader` (`Volume 1`), `AudioEqualizer` (`Low/Mid/HighGain -80..10 dB`, `MidRange 400..4000 Hz`), `AudioFilter` (`Lowpass/Highpass/Peak/Shelf/Bandpass/Notch`, `Frequency 2000`, `Q 0.707`), `AudioCompressor` (`Threshold -40 dB`, `Ratio 40`, `Attack/Release 0.1`, extra `"Sidechain"` input pin), `AudioLimiter` (`MaxLevel 0 dB`, `Release 0.01`), `AudioGate`, `AudioReverb` (`DecayTime 1.5`, `WetLevel -6 dB`), `AudioEcho`, `AudioChorus`/`AudioFlanger`, `AudioDistortion`, `AudioPitchShifter` (`0.5..2`), `AudioTremolo`, `AudioAnalyzer` (`PeakLevel`/`RmsLevel` are `0` on server and do not fire `Changed`—poll; disable `SpectrumEnabled` when unused).
  - **Voice/Speech:** `VoiceChatService.UseAudioApi`; `AudioTextToSpeech` (max `300` chars/req, bake reused lines with `AssetService:CreateAssetAsync()`); `AudioSpeechToText` (17 languages, fuzzy-match expected phrases).
- **Master & sidechain wiring:** `Fader(SFX/UI/Music/Ambience) -> Master -> AudioCompressor(-18, Ratio 3, A 0.01, R 0.15) -> AudioLimiter(-1) -> AudioDeviceOutput`; route `Music` through `AudioCompressor(-30, Ratio 6, A 0.02, R 0.4)` with combat/dialogue wired to `"Sidechain"`.

## Spatial Mixing Combat Outcomes and Weapon Sound Design

### Spatial Knobs, Cosine Falloff, and Effective Mix Targets
- **Classic listener & global knobs:** `SoundService:SetListener(Enum.ListenerType.Camera | ObjectPosition | ObjectCFrame | CFrame, target)` (hybrid listeners interpolate between camera and character). Lower `SoundService.DopplerScale` (default `1`) for fast projectiles/vehicles; `DistanceFactor = 3.33`, `RolloffScale = 1`.
- **Smooth cosine `SetDistanceAttenuation` curve** (avoids harsh distance drop-offs; pair with `SetAngleAttenuation` for directional roars/megaphones; disable acoustic simulation in crowded arenas to save CPU and avoid mud):
```lua
--!strict
local function falloffCurve(near: number, far: number, steps: number?): { [number]: number }
	local curve: { [number]: number } = { [0] = 1, [near] = 1 }
	local n = steps or 8
	for i = 1, n do
		local t = i / n
		curve[near + (far - near) * t] = 0.5 + 0.5 * math.cos(math.pi * t)
	end
	return curve
end
```
- **Effective loudness hierarchy (`robust RMS * Volume * busVolume`):** level **one-shots by peak** (`0.1–0.25`, big events `0.3`) and **beds by RMS**: blade swing `0.267`, stingers/ultimates `0.25`, blade hit `0.173`, combat abilities `0.165`, enemy `0.11`, UI reel `0.10`, UI reward `0.07`, UI click `0.025`, music `0.017–0.03` (shop `0.045`), ambience bed `0.008` (`0.004–0.018`).
- **Quieting rules (relevance beats volume):** never let footsteps trigger swing accents; kill motion hums in idle/showcases; mute player weapons during full-screen menus; remove masking beds instead of merely lowering them. Enforce per-family enemy crowd caps, swing caps (`7` own / `28` total + choke), and cooldowns (`1 s` aggro alert, `8 s` 2D boss boom, `2.5–4.5 s` rare enemy chime within `80` studs, waterfalls max `90` studs).

### Weapon Sound Fonts, Pre-Scheduled Peaks, and Physics-Driven Beds
- **Pre-schedule `beat - peak`:** when an animation marker time is known, `task.delay(beat - peak)` so the swell leads into impact; if late (`startIn <= 0`), seek `TimePosition = math.min(-startIn, peak)` and play immediately. Ignition animations (`0.18–0.40 s`) can derive duration from audio energy length `/ pitch`.
- **Data-driven weapon & enemy profiles:** define one weapon voice table (`pitch`, `SoundGroup`, shared font: ignition/hum/swing/clash/retract/lock + role fallbacks + per-weapon override) and enemy profiles (`voiceFamily`, `element`, `weight`, `pitch`) wired to `Roar`/`Charge`/`Breath`/`Slam`/`Claw` markers.
- **Relative-velocity speed beds:** compute handle speed *relative to character root* (ignoring walking/moving platforms) to swell chain jingles or energy hums smoothly:
```lua
--!strict
local function speedBed(handle: BasePart, root: BasePart, loop: Sound, base: number, maxVol: number, fullSpeed: number)
	loop.Looped = true; loop.Volume = base; loop:Play()
	local smoothed = 0
	return game:GetService("RunService").Heartbeat:Connect(function(dt: number)
		local rel = (handle.AssemblyLinearVelocity - root.AssemblyLinearVelocity).Magnitude
		smoothed += (math.clamp(rel / fullSpeed, 0, 1) - smoothed) * math.min(1, dt * 8)
		loop.Volume = base + (maxVol - base) * smoothed
		loop.PlaybackSpeed = 0.9 + 0.2 * smoothed
	end)
end
```

### Combat Outcome Spectrum Matrix and Networked Feedback
Separate outcomes by **spectrum and envelope**, never just volume:
- **Whiff:** air only (never a fail sting). **Hit:** `60–150 ms` transient. **Heavy/finisher:** add low sub + longer tail matching hit-stop length (`40 ms` stop -> short crack; `120 ms` stop -> sub decay filling freeze). **Crit:** bright fixed-pitch tonal sting above impact band. **Blocked:** dry wood/metal clack, no flesh/tail. **Parried:** rising ring + short hit-stop. **Immune/armoured:** dull high-cut thud. **Shield break:** loud crystal shatter once. **Kill:** 2D tonal confirm killer-only. **Player hurt:** 2D low dry thump + cloth/vocal + `1–4 kHz` mids. **Low HP (`< ~25%`):** filtered heartbeat or mix low-pass.
- **Network & telegraphs:** on mispredicted neutral hit rejection, **do nothing extra** (never play a delayed miss sound). Send attacker a compact `Outcome` enum (`1..8`); batch onlookers per frame over `UnreliableRemoteEvent`. Give boss telegraphs **`0.5–0.8 s` minimum lead** (meteor `0.75 s`, lightning `1.5 s`), combining a 3D emitter with a low 2D floor, and duck impacts slightly *under* telegraphs. Put separate emitters on large bosses' heads (roars) and feet (stomps). Verify in Studio with `0.2–0.3 s` incoming replication lag, blind outcome-naming tests, and a `15 min` fatigue session.

## Ambient Soundscapes Character Footsteps and Vehicle Audio

### Layered Ambient Soundscapes, Overlap Hysteresis, and One-Shot Pools
- **Data model:** `Soundscape = { id, priority, fade, beds, oneShots, reverb? }`, sharing one client context table (`night`, `weather`, `indoor`, `underwater`, `combat`) with lighting/weather. Zero remotes.
- **Zone resolution (never `Touched`):** query listener position at **`4–10 Hz`**; highest `priority` wins, ties broken by **smallest zone volume**. Apply **dwell hysteresis (`0.3–0.5 s`, e.g., `0.4 s`)** plus exit bounds `1–3` studs larger than entry (switch immediately on teleport/respawn):
```lua
--!strict
local current: string?, candidate: string?, since = nil, nil, 0
local function resolve(winner: string?, now: number, switchTo: (string?) -> ())
	if winner == current then candidate = nil; return end
	if winner ~= candidate then candidate, since = winner, now; return end
	if now - since >= 0.4 then current, candidate = winner, nil; switchTo(winner) end
end
```
- **Bed crossfading without restarts:** allocate **one `AudioPlayer` + per-bed `AudioFader` per unique bed asset** so shared beds (e.g., wind across day/night) play uninterrupted. Use **equal-power (`sin`/`cos`)** crossfades; cap active beds at **`3–5`**; stop beds only after `~10 s` at volume `0` and restart at a **random `TimePosition`**. Indoors, low-pass the outdoor bed and interpolate a single ambience-bus `AudioReverb` rather than muting outdoors.
- **One-shot pool:** pre-create `6–12` emitter rigs (`Attachment` on anchored helper part + `AudioEmitter` + `AudioPlayer`), stealing oldest `busyUntil`, gating schedulers by layer conditions + bed volume threshold (no birds inside caves), with `>= 3` non-repeating variants.

### Custom Character Footsteps and Humanoid States
- **Stock `RbxCharacterSounds`:** client-only script per character under `PlayerScripts` running speed-scaled running loops that drift from footfalls. Replace cleanly by placing an empty `LocalScript` named `RbxCharacterSounds` in `StarterPlayerScripts` (or copy/fork during Play test and log fork date; never just zero volumes).
- **Material-aware animation footsteps:** listen via `Animator.AnimationPlayed` -> `track:GetMarkerReachedSignal("Footstep")`, gate grounded with `hum.FloorMaterial ~= Enum.Material.Air`, distance-cull **`60–100` studs** (`80` studs) *before* raycasting, cap `8–12` simultaneous footstep voices, and jitter pitch `0.92–1.08` / volume `0.85–1.15`. Raycast downward `-(hum.HipHeight + root.Size.Y)` (because `FloorMaterial` only reports base `Enum.Material`, missing `MaterialVariant`/custom surfaces), checking `hit.Instance:GetAttribute("FootstepSurface")` first, then `hit.Material.Name`, combined with a per-character `FootstepSet` attribute (`Human`/`Heavy`/`Robot`/`Barefoot`):
```lua
--!strict
local function surfaceKey(char: Model, hum: Humanoid, params: RaycastParams): string
	local root = hum.RootPart; if not root then return "Default" end
	params.FilterDescendantsInstances = { char }
	local hit = workspace:Raycast(root.Position, Vector3.new(0, -(hum.HipHeight + root.Size.Y), 0), params)
	if not hit then return "Default" end
	local ov = hit.Instance:GetAttribute("FootstepSurface")
	return if typeof(ov) == "string" then ov else hit.Material.Name
end
```
- **Other states:** `Jumping` (`StateChanged`: cloth + scuff); `Freefall -> Landed` (fall-speed-scaled thump, skip tiny steps; wind loop fades in after `~0.6 s` falling); `Swimming` (entry splash + stroke markers); `Climbing` (markers + forward raycast); `Death` (server death event, not local `Humanoid.Died`).

### Vehicle Engine and Tyre Audio (RPM, Load, and Slip)
- **Engine layers:** `3–4` reference-RPM loops (`idle`, `low`, `mid`, `high`) in **two sets: on-load** (accelerating) and **off-load** (engine braking/lift-off—the cue players notice most), plus dedicated idle, throttle intake/turbo, and shift/backfire one-shots. Start all loops together at volume `0`; exponentially smooth `rpm` and `load` (`50–120 ms` time constant). Blend windows with equal-power `sin` + `sqrt(load)`/`sqrt(1 - load)` and clamp `PlaybackSpeed = math.clamp(rpm / rpmRef, 0.5, 2.0)`:
```lua
--!strict
local function window(rpm: number, lo: number, mid: number, hi: number): number
	if rpm <= lo or rpm >= hi then return 0 end
	local t = if rpm < mid then (rpm - lo) / (mid - lo) else (hi - rpm) / (hi - mid)
	return math.sin(t * math.pi / 2)
end
```
- **Tyre & chassis:** grounded lateral-slip skid loop (pitch rises with slip/speed), material-crossfaded rolling noise + gravel spray, suspension landing thumps, top-speed wind, and collision one-shots capped `~6/s` per car.
- **Routing, replication & LOD:** local driver plays **2D**; remote cars play **3D** on chassis with manual clamped radial-velocity pitch nudge (skip engine Doppler). Never send per-frame audio remotes—derive speed/slip from replicated `AssemblyLinearVelocity` and replicate `rpm`/`gear`/`throttle` via attributes at `5–10 Hz`. LOD: `< 30–60` studs full layers, `60–200` single mid loop + wind, `> 200` silent, cap nearest **`4–6`** audible remote cars.

## Music Playback Pipelines and 2026 Licensing Risk

### Two-Deck Crossfading, Context Stacks, and Mobile Stem Budgets
- **Client-only authority:** drive music strictly on each client from replicated state so one player's boss fight never hijacks another player's mix. Persist bus volumes in DataStore.
- **Two-deck `AudioPlayer` + `AudioFader` playlist:** crossfade `4 s` *before* track end (`TimeLength - TimePosition <= fadeTime`, because `Ended` fires too late), `2.5 s` fade-in on join, `Sine InOut` equal-power tween, and insert `30–90 s` silences between exploration tracks to prevent 30-minute fatigue. Use `LoopRegion` (`PlaybackRegionsEnabled` in classic) for intro + looping body.
- **Context priority stack (`cutscene > boss > shop > zone > default`):** `AudioPlayer:Stop()` preserves `TimePosition` and `Play()` resumes from it—pause background music at silence (`1 s` fade into shop, `1.4 s` return) instead of restarting from `0`. Route musical stingers through the **Music** bus so muting music mutes jingles too; fire stingers immediately unless music has a strong pulse.
- **Mixer-time bar quantization & cancellation:** compute next downbeat from `SoundService:GetMixerTime()` and save the action ID from `Play(atTime)` / `Stop(atTime)` so `Cancel(actionId)` aborts a queued switch if combat ends early:
```lua
--!strict
local function nextBar(startedAt: number, bpm: number, beatsPerBar: number): number
	local barLen = 60 / bpm * beatsPerBar
	return startedAt + (math.floor((game:GetService("SoundService"):GetMixerTime() - startedAt) / barLen) + 1) * barLen
end
```
- **Mobile memory budget:** `4` stems × `5` states = `20` long tracks; on low-end devices keep only current + next state loaded and preload boss tracks at the boss entrance.

### 2026 Music Licensing Risk, Commissioning, and Boombox Liability
- **Five sources ranked by risk:** (1) Roblox Creator Store licensed library (lowest *in-experience* risk), (2) self-made (archive DAW project files + dated exports as proof), (3) commissioned (low with clear contract), (4) royalty-free/stock (medium—audit EULA for bans on games/interactive/UGC platforms; AI music depends on generator terms at generation time), (5) unowned commercial music (high—account strikes, not just takedowns).
- **Privacy & silent takedowns:** March 2022 privacy changes locked legacy third-party audio; music faces stricter moderation than SFX. Never let collaborators upload unverified audio to the main group. Run a periodic in-game load-check verifying `IsLoaded` on every music ID, alert analytics on failures, and keep fallback tracks per context.
- **Trailers & Streamer Mode:** Roblox Creator Store rights target *in-experience* playback; off-platform YouTube/TikTok trailers and creator VODs vary by partner—use owned music for trailers and ship a **"Streamer Mode"** toggle swapping to owned tracks to prevent Content ID claims.
- **Five-point commissioning contract:** (1) **Grant** (perpetual, worldwide, experience + sequels + trailers/ads/social/streams), (2) **Exclusivity**, (3) **Content ID** (ban registration or require channel whitelisting), (4) **Deliverables** (stems, loop points, stingers, master `<= 48 kHz`, `< 7 min`), (5) **Credit** + traceable payment archived in the audio manifest.
- **Boomboxes / player-supplied audio:** highest liability feature (copyright strikes + harassment). **Never sell raw ID entry as a gamepass.** Ship a curated owned/Roblox-library tracklist; if custom IDs are permitted, enforce a reviewed whitelist, per-player mute, server volume cap, global "all boomboxes off" setting, and age/region gates.
