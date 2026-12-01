---
title: Design Game Craft reference
---

<!-- tldr:start -->
Cross-studio Roblox craft synthesis and 16 high-craft game teardowns (2026-10-29 snapshot) covering same-frame feel, one-tell/one-counter combat and horror pacing, client-predicted/server-validated netcode, single-owner art direction, rhythm audio sync, build-tool UX, streaming, and respectful 2026 monetization.
<!-- tldr:end -->

## High-Craft Principles Across Top Studios

Patterns extracted across 16 high-production Roblox games in 10 genres (snapshot 2026-10-29, Halloween event week; trust labels: **Roblox docs**, **Measured**, **Rule of thumb**, **Unverified**). Copy mechanisms, never names, characters, or art.

### 1. Feel, Feedback, and Readability
- **Same-frame client response, server decision:** Melee (Jujutsu Shenanigans), shots (Phantom Forces), blocks (BedWars), and parries (Blade Ball) trigger client feedback immediately while the server arbitrates outcome.
- **Layer and scale feedback by weight:** Combine sound, flash, hit-stop, camera shake, and reaction animation; light hits get a tick, heavy hits get hit-stop/shake, finishers get a camera move. Always ship comfort toggles (shake, flashes, hit-stop) and tune the **first five actions** (first shot, jump, corner) first.
- **One tell, one counter:** Every enemy attack or horror entity needs anticipation, impact, and punishable recovery, plus distinct required verbs (look, don't look, freeze, duck, hide, run) so overlaps create decisions.
- **Fast-clearing VFX & spatial audio:** Bright core, dark outline, short lifetime so the next hit stays readable in crowded arenas. Gunfire and monster tells must convey *direction and distance*; normalize competitive hitboxes (fixed rig/hit volumes).

### 2. Horror Pacing, Netcode, and Data Safety
- **Tension is a budget:** Open quiet, teach the mistake cost before the first chase, and explain deaths diegetically (in-world documents). A visible clock (Grace) or shared noise penalty (Dandy's World) gives hiding a cost so hide spots can be generous. Keep asymmetric groups small (`6` players) and validate generated room hide spots/routes server-side.
- **Predict locally, decide centrally:** Validate reach, rate, and line of sight server-side; use client timestamps with a short **capped rewind** for parries, blocks, and shots. Measure legitimate movement-tech top speed to set anti-exploit thresholds (never base walk speed). Evaluate Roblox Server Authority (full release July 2026) where applicable.
- **Local judgement & ownership:** Judge non-interacting rhythm notes locally and sanity-check score summaries server-side; grant vehicle physics ownership to the driver and validate speed/teleports server-side; show ping and server choice; protect high-stakes saves (permadeath, complex houses) with atomic versioned writes.

### 3. Art Direction, Cadence, Community, and Respectful Monetization
- **One style owner & smart budgets:** One designer-artist + style bible + one base shape/palette keeps `60+` characters or modular furniture kits coherent. Use light for wayfinding, enable `StreamingEnabled` + LOD on large worlds, and spend triangles where the camera looks (FPS viewmodels, cars).
- **Named, flagged updates & late peaks:** Jujutsu Shenanigans, Apocalypse Rising 2, Driving Empire, and Bloxburg all set all-time tracker peaks **years after creation** via major updates. Ship big releases behind **feature flags** and kill switches; multiply content via modifiers, raids, and team-size modes; join platform events (The Hunt, The Takeover).
- **Community & UGC:** Ship visible feedback-driven patch notes, offer group perks, give players build tools (Piggy Build Mode, Bloxburg), and design clip-able mastery moments.
- **Store discipline:** Cosmetics, creative capacity, and time first (Evade, Funky Friday, Grace, Deepwoken, JJS). Make any paid PvP ability earnable with a free ranked rotation; pair paid revives with free/ad paths; disclose exact numeric odds + fail-closed `PolicyService` on all paid random rolls and luck passes. RFY's 28-day retention weighting (June 2026) directly rewards these craft habits.

## Teardowns Horror and Survival Craft

### Pressure (Co-op Deep-Sea Horror Roguelite)
- **Snapshot [Measured]:** `493.0M` visits, `86.8%` rating, `112,111` ATH (2026-03-28, *Half A Slice Of Cake* update), `~12.2 min` avg session, `50`-player lobby teleporting small runs; passes `75–599` (cosmetics, `25%` Kroner boost, admin; second revive `30` Robux or ad-funded [Unverified]).
- **Craft & tech:** **Audio is the primary sensor** — put creature warning audio on a dedicated `SoundGroup` the music slider cannot mute, tuned so warning distance > reaction + travel time to nearest locker. Counting rooms down `100 -> 1` builds dramatic arc; diegetic death documents teach counters; `50+` modifiers [Unverified] add cheap endgame depth. Validate every procedurally generated room socket for a reachable hide spot and creature path server-side; separate run currency (Research) from meta currency (Kroner) with zero stat creep; add loud-audio/flash content warnings.

### Grace (First-Person Speed Horror)
- **Snapshot [Measured]:** Created 2024-09-03 (mostly solo dev [Unverified]); `461.4M` visits, **`93.0%` rating**, `46,672` ATH (2026-04-01), `~8.1 min` avg session, `50`-player servers, **zero public game passes**.
- **Craft & tech:** Visible run clock turns hiding into a cost so hide spots can be generous. Each entity requires a **distinct verb** (cover, crouch-stop, look away, stare, walk away, sidestep, slide) and entities interact (freeze entity slows chaser [Unverified]), creating deep choices from a small cast. Slide/crouch-slide physics give speedrun depth. Validate look-at/stillness on the server using a dot-product cone over a **`0.2–0.4 s` grace window** (never 1-frame checks); pair screen-edge color cues with shape + sound for colorblind safety.

### Dandy's World (Co-op Cartoon Horror Roster)
- **Snapshot:** Created 2024-01-26 (BlushCrunch / Qwelver); `7.81B` visits, `87.9%` rating, `35`-player servers [Measured]; `875K` ATH (Easter event, `498.8K` 30-day peak), `33` Toons + `33` Twisteds, `19` floors [Roblox docs, Creator Spotlight May 2025]; cosmetic-only seasonal passes `100–700`.
- **Craft & tech:** One designer-artist owns all art; one base character shape + one trait yields both a playable hero and a Twisted villain (shared rig, unique silhouettes via meshes/accessories). Point lights guide navigation and mark danger. Missed machine skill checks emit **shared server noise** that pulls Twisteds, creating non-griefing co-op tension; floor modifiers (blackouts, puddles) remix floors via data. Keep seasonal pack end dates honest and credit player feedback in patch notes.

### Piggy (Asymmetric Chapter Horror + UGC)
- **Snapshot [Measured]:** Created 2020-01-23; **`14.44B` visits**, `90.3%` rating, `533,409` ATH (2020-05-24, Book 1 finale), `83.3K` 30-day peak (6 yrs later), `6`-player servers, `~11.2 min` avg session; passes `x2 Tokens 300`, `x2 Piggy Chance 150`, `Build Map Slots 100`.
- **Craft & tech:** `6`-player servers keep 1 hunter meaningful; **1-slot inventory** forces co-op routing across data-defined item-lock graphs while keeping mobile UI tiny. Always include a **bot hunter fallback** (patrol + sight cone + last-seen memory) so quiet servers never stall. Scheduled chapter drops with short cutscenes turned maps into weekly YouTube appointments; Build Mode turns players into map makers (enforce part caps, reachable exits, no scripts, text/decal filtering). Disclose hunter-weight pass effects plainly.

### Evade (Momentum Movement Survival)
- **Snapshot [Measured]:** Created 2022-06-10; `9.40B` visits, **`93.9%` rating**, `197,261` ATH vs **`165,296` 30-day peak** (held `~85%` of peak 4 yrs later), `15`-player servers, `~12.8 min` avg session; cosmetic/emote-only passes `300–600`.
- **Craft & tech:** **Simple chasers + deep stackable movement** (air-strafe, bunny hop, slide hop, emote dash, ramp launches) is cheaper to build and deeper to master than complex AI. Ensure at least one top movement technique (slide hop) works cleanly on **touchscreens**; design open looping maps with ramps; revives/carries turn speed mastery into teamwork. Set anti-exploit speed thresholds from **measured legit top tech + margin** (log before rubber-banding).

### Apocalypse Rising 2 (Hardcore Open-World Survival)
- **Snapshot [Measured]:** Created 2017-06-11; `200.7M` visits, `85.8%` rating, `43,831` ATH on **2026-09-18** (9 yrs after creation), `~17.1 min` avg session, root max `120` players; free since Jul 2022 (`1,000` Robux paid access removed [Unverified]); passes `2x Infected Loot 500`, `Starter Kits 250–500`, `Hair 75`.
- **Craft & tech:** **Full inventory drop on death** makes every scavenged item meaningful; long-range gunfire/vehicle audio turns every shot into a tactical decision. Enable `Workspace.StreamingEnabled` from day one with persistent landmarks; drive zombies via a per-region **Spawn Director** (spawn near players with budget) + interest management; server-own death-drop containers to prevent dupes; sell bounded starter comfort (lost on death), never endgame guns, and disclose loot-drop multiplier odds.

## Teardowns Shooters Combat and Competitive PvP

### Phantom Forces (Tactical PC-Grade FPS Classic)
- **Snapshot [Measured]:** Created 2015-08-31 (StyLiS Studios); `1.81B` visits, `90.7%` rating, `32`-player servers, `~11.9 min` avg session, zero public passes (cases/credits historically [Unverified]).
- **Craft & tech:** Skip default `Tool` guns — build custom **first-person viewmodel arms**, ADS transitions, weapon sway, recoil/spread/falloff/headshot sheets, and attachments that **trade** stats rather than pure power creep. Parallel ladders (rank unlocks guns; kills unlock attachments) keep starter guns viable. Detect hits on client for instant feel, then **validate server-side** (shot origin distance, fire rate, line of sight, latency-aware rewind window); use unreliable remotes for cosmetic tracers, reliable for damage, and ship mobile/console aim assist. Disclose odds on any paid cosmetic cases.

### Arsenal (Zero-Loadout Gun-Game Arcade Shooter)
- **Snapshot [Measured]:** Created 2015-08-18 (ROLVe); `6.32B` visits, `88.5%` rating, `152,613` tracker peak, `16`-player servers, `~8.2 min` avg session; **morphs all avatars to R6**; `25%` BattleBucks/XP group perk; fixed-price cosmetic bundles `245–725`.
- **Craft & tech:** Removing loadout choice **is** the onboarding — players jump straight into combat and try a new weapon every validated kill (server owns weapon ladder as data, unified damage pipeline for hitscan/projectile/melee). **Normalize hitboxes** via fixed rig/volumes so avatar cosmetics never shrink targets; prioritize cosmetics visible at victory (kill effects, announcers, taunts); keep promo codes cosmetic-only; add smart spawn selection + spawn protection on compact maps.

### BedWars (Competitive Team Building-PvP Sandbox)
- **Snapshot [Measured]:** Created 2021-05-27 (Easy.gg); **`11.81B` visits**, `82.3%` rating, `334,747` ATH, `45.6K` 30-day peak, `40`-player lobbies teleporting match modes (squads, doubles, 30v30, Lucky Block, ranked); passes `Battle Pass 799`, `Kit Bundle 799`, `VIP 400`, kits `399` each.
- **Craft & tech:** Defendable bed gates respawns; first block purchase teaches both economy and defense inside `60 s`. **Predict block placement with instant client ghost blocks** and server-owned voxel validation/rollback; knockback + flash + sound drive void melee (validate melee reach/rate server-side); destroy match maps between rounds to prevent dirty state/part leaks. Reuse one ruleset across modes/seasons; if selling PvP kits, keep every kit **earnable** and run a free ranked rotation.

### Blade Ball (One-Input Rising-Tempo Parry Duel)
- **Snapshot [Measured]:** Created 2023-06-17; `6.51B` visits, **`93.5%` rating**, `13.07M` favorites, `511,924` ATH, `27.5K` 30-day peak, `16`-player servers, `~13.1 min` avg session; passes `VIP 240`, `Double Coins 240`, `Instant Spin 120`, `Trading Sign 112`.
- **Craft & tech:** One button + escalating ball speed creates instant TikTok-friendly drama where losses feel fair. Server owns homing ball path (clients interpolate); **parry validation uses client timestamps with a short capped rewind** so `100 ms+` ping stays fair without enabling exploits; enforce a **miss lockout cooldown** and rate limit to defeat autoclickers. Highlight target clearly at top speed; display ping + server selector; disclose odds + `PolicyService` on all spins/cases and `IsPaidItemTradingAllowed` on trades; avoid slow free-ability grinds (`~7` coins/KO vs `300` first ability [Unverified]).

### Jujutsu Shenanigans (Anime Battlegrounds Fighter)
- **Snapshot [Measured]:** Created 2022-04-17; `7.80B` visits, `86.3%` rating, `63,615` CCU, **`697,083` ATH on ~2026-10-24** (4.5 yrs after creation, Halloween update), `25`-player servers, `~17.0 min` avg session; passes `Early Access 345`, `Emote Slots 175`, `Build Saves 125`, `Kill Sound 120`, `Awakening Outfits 115`.
- **Craft & tech:** 3-press basic combo + 1-button block gets players brawling in seconds, while **hidden timing bonuses** (re-press on animation marker via `AnimationTrack:GetMarkerReachedSignal`, validated server-side) and an **Awakening meter** build skill ceiling and climax. Use bright-core/dark-edge short-lived pooled VFX capped for `25`-player fights, hit-stop + scaled shake, ragdoll KO punctuation, client-predicted hits with **server stun/freeze timestamps**, and **feature flags/kill switches** for record-day updates. Restrict/filter custom kill sounds and use original anime-style characters (no trademarked IP).

### Deepwoken (Paid-Access Souls-Like Permadeath RPG)
- **Snapshot [Measured]:** Created 2019-10-12; **`400` Robux paid access**, `1.65B` visits, `86.3%` rating, `62,422` ATH (2022-12-23, *Verse 2* update), `30`-player servers; **only `2` passes** (Emote Packs `150` each).
- **Craft & tech:** Paid access filters for committed players and deters throwaway griefers. Commitment combat (readable wind-ups, parry/posture meter, punishable recoveries) + **readable deaths** make permanent stakes fair; deep spreadsheet-worthy build synergies keep community theorycrafting alive offline. Multi-place world layers carry state across teleports; **permadeath wipes must only run on server-confirmed death, saved atomically and logged** (a data-bug wipe destroys trust); enforce a **combat-log timer** so players cannot escape death by leaving; keep store strictly cosmetic.

## Teardowns Building Rhythm Strategy and Vehicles

### Welcome to Bloxburg (Life-Sim and Precision House Builder)
- **Snapshot [Measured]:** Created 2014-11-04; **`10.15B` visits**, `14.03M` favorites, `88.5%` rating, **`592,451` ATH on 2025-06-28** (>10 yrs after launch, v1.0 map revamp), `~25.5 min` avg session, `12`-player servers; went F2P Jun 2024 after ~10 yrs at `25` Robux [Unverified]; passes `Transform Plus 600`, `Multiple Floors 360`, `Premium 300`, `Excellent Employee 300`, `Advanced Placing 250`, `Large Plot 250`, `Marvelous Mood 180`, `Basements 100`.
- **Craft & tech:** **The build tool is the product** — snapping, live previews, clear costs, confirmation, and **undo** are mandatory. Author modular furniture under **one warm palette and material set** so any player combination looks good. Short rhythm-minigame jobs give a first paycheck in minutes; decaying needs make built rooms functional. Keep servers small (`12`) or instance interiors; validate plot bounds/overlap/cost server-side; serialize thousands of placed items as **compact versioned data** (IDs, grid coords, rotations, color indices) and stream houses progressively exterior-first. Sell creative capacity, not dominance.

### Funky Friday (Hub-Stage Rhythm PvP)
- **Snapshot [Measured]:** Created 2021-02-26; `2.03B` visits, `90.2%` rating, `125,314` ATH, `~15.3 min` avg session, `20`-player servers; only `2` passes (`Animation Customization 399`, `2x Points 349`).
- **Craft & tech:** Physical hub stages act as zero-menu matchmaking and public performance. **Schedule notes strictly from `Sound.TimePosition`** (smoothed), never accumulated frame deltas (a few tens of ms drift ruins feel); preload audio with `ContentProvider:PreloadAsync` before countdown; ship an **audio offset calibration** setting (essential for phones/Bluetooth); **pool note GUI frames** instead of instantiating per note. Judge notes locally on each client (mobile-tested timing windows) and sanity-check score summaries server-side against chart maximums. Use only **original or licensed music** compliant with 2026 audio rules.

### Anime Vanguards (High-Craft Gacha Tower Defense)
- **Snapshot [Measured]:** Created 2024-01-28 (Kitawari); `2.10B` visits, **`96.7%` rating** (highest in batch on `2.7M` votes), **`48.2 min` avg session** (longest in batch), `340,167` ATH, `84.5K` 30-day peak, `24`-player servers; passes `Shiny Hunter 1,299`, `Cosmetic Recolor 799`, `Display All Units 599`, `VIP 299`, `Extra Unit Storage 149`.
- **Craft & tech:** Guided first summon + easy Stage 1 deliver a favorite unit and win in `<60 s`. Placement shows exact **AoE shapes** (circles, cones, lines); uncluttered info-rich HUD exposes DPS, range, cooldown, upgrade cost, and enemy HP; mode ladder (story, challenges, raids, infinite) reuses units/maps with cross-mode upgrade materials. Move enemies along **data waypoints** (not physics), run spatial-query targeting server-side, cap/tier VFX for `24`-player co-op, and author original anime-style characters. Summons, pity, and `Shiny Hunter` are PRI/probability modifiers: roll server-side from the same table displaying live `100%` odds + fail-closed `PolicyService` alternatives.

### Driving Empire (Licensed Open-World Vehicles and Racing)
- **Snapshot [Measured]:** Created 2019-06-23 (Voldex); `3.39B` visits, **`31.81M` favorites** (highest in batch), `93.0%` rating, **`89,566` ATH on 2026-08-15** (7 yrs post-creation), `~16.4 min` avg session, `22`-player servers; passes `15–500` (`VIP`, `Track`, `Luxury`, `Delivery`, `Water`, `Boost`, `Bus`, `Radio`).
- **Craft & tech:** First-minute retention hinges on starter-car cornering feel across touch and gamepad; scale FOV, camera pullback, motion blur, and engine pitch with speed; tune distinct handling profiles per vehicle class. Grant **network ownership to the driver** for crisp steering while the server checks speed/teleports and validates race checkpoints; keep vehicle models atomic and **stream ahead of fast drivers**; enforce `1` active vehicle per player with idle/distance despawn + mobile LODs. Design original cars unless holding official licenses (like NASCAR 2026), disclose branded child-facing promos, and keep Car Radio compliant with 2026 audio rules.
