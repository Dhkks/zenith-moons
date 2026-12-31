---
title: Design Genre Playbooks reference
---

<!-- tldr:start -->
Consolidated Roblox blueprints for 20 game genres and 17 top Roblox game case studies: core loops, server sizes, session targets, replication and persistence patterns, monetization boundaries, live-ops cadences, concrete thresholds, and genre-specific Roblox failure modes.
<!-- tldr:end -->

## Competitive PvP Shooters Fighters and Sports

### Battle Royale
- **Loop & scale:** Lobby -> drop (`30–60 s`) -> loot (`1–3 m`) -> mid/end zones -> results (`10–20 s`); `6–15 m` matches; `10–30` players (`12–20` viable at low CCU; keep 1 queue + timer start + bots).
- **Architecture:** Lobby + Match place (`TeleportService`, reserved servers, MemoryStore queues; never trust teleport data, re-read DataStore). Server-owned shrinking `Vector2` zone (pre-baked valid endpoints, `0.5–1 s` distance tick, not `Touched`). Lightweight world pickup models (not full `Tool`s), 5-slot inventory, server distance + LOS pickup validation. `StreamingEnabled` + `Atomic` buildings + `RequestStreamAroundAsync` on drop.
- **Monetization & gotchas:** Cosmetic-only (skins, wraps, drop trails, battle pass). Avoid high lobby minimums, client-side zone damage, unreachable final circles, and phone RAM crashes on drop.

### Battlegrounds and Arena Fighters
- **Loop & scale:** Exchange (`1–5 s`) -> fight (`10–60 s`) -> open session (`20–60 m`) or Bo3/Bo5 (`60–99 s` rounds). **`10–20`** players/server (`<8` empty, `>25` chaos/physics cost).
- **Architecture:** Data-driven move registry (startup/active/recovery, hitbox, damage), `100–200 ms` input buffer, server state machine rejecting illegal transitions, instant client anim (`<100 ms`), server root ring buffer (`20–30 Hz`, rewind cap **`250 ms`**), knockback sent to victim client + server.
- **Numbers & gotchas:** 4-hit M1, dash CD `1.5–3 s`, 4 abilities (`5–25 s` CD), ult `30–60 s`, combo cap `3–4 s`, get-up i-frames `0.5–1 s`, 1 bounce/combo, respawn `2–5 s + 2 s` shield, ragdoll `1–2 s`, `>55%` duel WR balance alert, mobile `<=8` buttons + soft lock. Avoid infinite combos (use hitstun decay/evasive), client-owned knockback ignores, and `10+` concurrent ragdolls.

### Shooters (FPS and TPS)
- **Loop & scale:** First shot `<30 s`; match `8–12 m`; intermission `15–30 s`; join-in-progress team balance; match by input type; ranked only after healthy casual CCU.
- **Architecture:** Shared weapon table; client-reported hits validated server-side with capped rewind (`MAX_REWIND = 0.25 s`, `HIT_TOLERANCE = 4`, `ORIGIN_SLACK = 8`, finite/NaN check, `workspace:Raycast` LOS). Server owns ammo, reload, cadence, damage; shotguns = 1 packet/trigger. FPS local viewmodel; TPS camera raycast -> muzzle fire. Disable `StreamingEnabled` (or huge min radius) on combat maps so enemies never vanish while shooting.
- **Numbers & gotchas:** Fast TTK `0.2–0.4 s` vs Slow `0.8–1.5 s`; test at `50/150/250 ms` ping; mobile auto-fire + aim assist. Monetize skins/passes/earnable sidegrades (no stronger paid guns; never auto-ban on one aimbot stat).

### Sports
- **Loop & scale:** `3–8 m` matches, **`3v3–6v6`** (not 11v11) with hot-swap bots + AI keeper; practice area in lobby; mobile `<=5` context buttons + pass snap.
- **Architecture:** **Possession model + deterministic server flight** — attach ball to carrier; pass/shoot sends intent -> server broadcasts 1 launch packet (`origin, velocity, t0`), shared closed-form gravity+drag using `workspace:GetServerTimeNow()`, server raycasts bounces and confirms goals/OOB before banners. Disable streaming on small pitches; character collision groups stop flinging; `TextService` filter club names; Elo with high K for first `20–30` matches.
- **Gotchas:** Unanchored ball owned by last toucher (goal-teleport exploits + handover jumps), per-frame CFrame replication, premature client `"GOAL"` banners, real sports IP.

## Progression RPG RNG Simulators and Tycoons

### Combat and RPG
- **Loop & scale:** Explore -> fight -> salvage/forge/rebirth. `8–12 m`/zone; live enemy cap `~8`/zone, `~60`/server.
- **Architecture:** Shared `DamageMath` (`100/(100+armor)` curve; `% maxHealth` normalized opt-in PvP w/ `2` paid kills/victim/m anti-farm cap). Instant client swing (`<100 ms`) + server hit/CD/LOS check. Shared base rigs + variants (`+15%` size/`+30%` HP/`+15%` dmg) + elites (`1/8`, `2.5–12x` HP). Per-player drops; caster-only cinematic ults; mobile cap = attack + dodge + `2–4` abilities.
- **Numbers & gotchas:** Regular `2–5` hits; mini-boss `20–40 s` (`~25x` HP, 2 phases, open arena resets after `20 s` empty); world boss `1–3 m` (`~150x` HP, 3 phases); telegraphs `0.4–0.8 s`; engaged AI first hit `0.4–0.7 s`, CD `x0.6`, think `x0.4`. Avoid locked gate bosses (`82%` funnel drop) and 100+ bespoke weapon kits blowing scope.

### RNG and Collection Games
- **Loop & scale:** Roll -> reveal -> collect/display -> salvage/fuse -> raise luck/zone cap. Manual spin `3.2 s` (`~19/m`), auto `2.56 s`, Fast Roll `x0.5`, speed floor `0.38x`; `9` tiers; golden roll `20%` (`2x` luck); hard pity (e.g. `500` rolls Epic+).
- **Architecture:** Single `RollTable` module driving BOTH server `Random` roll and exact displayed `%` odds (summing to `100%`, 4 sig figs past first non-zero, `"Info"`/`"Details"` label, live-updated with boosts). Progress-cap max roll tier by furthest zone. Mandatory `PolicyService:GetPolicyInfoForPlayerAsync` (fail closed) checking `ArePaidRandomItemsRestricted` & `IsPaidItemTradingAllowed`.
- **Monetization & gotchas:** Direct-buy weekly exclusives (`799–999 R$`), Fast/Double Roll, VIP, boosts. Avoid hand-typed `"1 in N"` mismatches, near-miss reels on paid rolls, uncapped luck saturation, and missing auto-delete filters on phones.

### Simulators
- **Loop & scale:** Verb -> fill bag (`20–60 s`, walk `<25%` of cycle) -> sell -> upgrade -> unlock zone (`10–30` zones) -> pets (`5–9` tiers, `3–6` starter slots) -> rebirth; `2–4 w` content cadence.
- **Architecture:** Server category multiplier stacking (additive within category, multiplicative across, per-category caps e.g. `Pets <= 39`, `Boosts <= 2`, `Friends <= 0.3`), replicated breakdown UI. Fast travel between unlocked zones; duplicate sinks (fuse/salvage/auto-delete); `PolicyService` + `%` odds on paid eggs/luck.
- **Gotchas:** Uncapped multiplicative explosion, zone 3–5 progression walls, dead-looking servers split across 30 zones, and mobile inventory clutter.

### Tycoons
- **Loop & scale:** Free first dropper -> earn -> buy next button (`1–3` visible near last build) -> expand/rebirth/decorate. `6–12` plots/server (auto-assigned, visible to neighbors); early payback `10–60 s` (growth `x1.1–1.3`), wait `<=2 m` early / `5–10 m` late.
- **Architecture:** Single `TycoonChain` module (`id, cost, income, requires, model, kind`). **Zero physical server droppers** (10 players x 15 droppers = `150 parts/s` crash): tick `ips * dt` on server (`1 s` loop) and spawn client visual-only drops for nearby plots. Save button IDs (`owned` + `version`), NEVER positions; silently rebuild on rejoin (animate new buys only); cap offline income at `15%` active, `8 h` max (`0` pre-tutorial).
- **Gotchas:** Physical droppers, 10 buttons visible at once, playing 150 build animations on rejoin, finished-plot dead ends, forced PvP base destruction.

## Co-op Waves Strategy Survival and Horror

### Tower Defense
- **Loop & scale:** `20–50`-player lobby -> `TeleportService` reserved match (`1–4` players). Story `10–20 m`, Challenge `8–15 m`, Raid `15–25 m`, Endless `30–90 m`; `150–400` late-wave enemies, up to `80` towers.
- **Architecture:** **Server-simulated data records + pooled client models** (NEVER `Humanoid:MoveTo` or server `PivotTo`). Shared `PathMath` polyline + binary search in 1 `Heartbeat` loop (`< 4 ms` server budget, `< 50 KB/s`/player, server time scale for free `2x` / paid `3x`). Towers retarget at fire rate (not `60 Hz`). Batch spawn/death over reliable remotes/`buffer`, slow corrections over `UnreliableRemoteEvent`. Server placement validation: in-match -> loadout -> cash -> caps -> bounds -> no overlap -> tagged surface. Scale enemy **HP** (`+60–80%`/extra player, `+8–15%`/wave), NEVER enemy count; pay partial rewards per wave cleared; sell refund `50–80%`.
- **Gotchas:** Humanoids failing at `100–200` enemies, per-enemy per-frame remotes, `0` disconnect rewards, untaught stealth waves, anime IP infringement.

### Zombie and Wave Survival Co-op
- **Loop & scale:** Wave `45 s–3 m`, intermission shop/repair `15–30 s`, match `15–45 m`; solo viable to mid waves; late joiners get catch-up gear + cash.
- **Architecture:** Credit-budget Wave Director (`budget = floor((8 + 4w + w^1.35) * (1 + 0.6*(players - 1)))`, special/boss every 5th wave, trickle spawn from multiple points, hard alive cap). Downed crawl -> `3–5 s` `ProximityPrompt` revive -> spectate -> respawn next intermission. Prefer server-data + client-rendered zombies, or stripped `Humanoid`s using shared flow-fields/waypoints (never per-zombie `PathfindingService`/frame).
- **Gotchas:** Linear party scaling, spawning full wave at once, instant death with long wait, unlimited mid-fight Robux revive prompts, bullet-sponge HP.

### Survival and Crafting
- **Loop & scale:** Trip `2–10 m` (`~50%` need bar), day `8–20 m`, craft `0 s` basic / `2–10 s` advanced, `2–6` co-op default. Pick run-based or personal-plot persistence first (avoid shared persistent worlds first).
- **Architecture:** Pack bases plot-relative on a `4`-stud grid into `buffer` (**`8 bytes/piece`**: `u16 kind, i16 gx, i16 gy, i8 gz, u8 rot`; stays far below `4 MB` DataStore limit), load batched nearest-first, anchor parts with `CanTouch = false`, `CanQuery = false`, `StreamingEnabled`. Fuzz server inventory split/merge/disconnect for dupes; gather instanced nodes (not voxel terrain); attack nearest wall instead of complex base pathing.
- **Gotchas:** Float world-space JSON hitting `4 MB`, spawning `2,000` parts in 1 frame, offline raiding, brittle tools/fast needs, full-base integrity recalc per hit.

### Horror and Story
- **Loop & scale:** Build (`1–3 m`, `~120 s`) -> Spike (`5–60 s`, min `8 s`) -> Release (`30 s–2 m`, `45 s`). Chapters `15–30 m`; round-based `<= 5 m` if dead wait; death costs `<= 1–2 m`.
- **Architecture:** Server `TensionDirector` (`0..1` tension, `1 s` tick), fair monster AI (sight cone, hearing radius, decaying last-known-pos memory, chase speed `<=` player sprint so stamina decides escape). Player-scoped cutscenes skippable after `<= 3 s` (never before first control). Enforce low-graphics phone minimum light + flashlight, audio subtitles/edge pulses, and reduced-flashing toggles.
- **Gotchas:** Constant jump scares, omniscient AI, pitch-black low-end phones, dead players idling, strobing/maturity policy violations.

## Open Worlds Naval Vehicles and Social RP

### Naval and Open-Sea Adventure
- **Loop & scale:** Voyages `3–10 m`, sessions `30–90 m`, stop-worthy POI/event every **`30–90 s`** of sailing; solo viable on small ships, `2+` crew on large.
- **Architecture:** Arcade ship controller (`VectorForce`, `AlignOrientation`, `LinearVelocity`) on a flat physics plane with **client-side visual wave bobbing** (no full physics buoyancy). Helmsman owns network ownership + server speed/teleport checks. Welded seated crew roles (Helm, Gunner, Repair `ProximityPrompt`, Lookout pings, Angler). `StreamingEnabled` + `Atomic`/`Persistent` islands + impostors + fast travel; hull-zone damage holes; partial cargo loss on sink.
- **Gotchas:** Empty oceans, physics waves throwing crew off decks, fast turn/ownership deck slipping, giant Terrain water blowing phone RAM, forced PvP.

### Open-World City and Crime Roleplay
- **Loop & scale:** Asymmetric cops vs criminals; first robbery `<3 m`, run `2–10 m`, session `20–60 m`; `20–30` players/server; police cap `33–40%` + team-switch cooldowns.
- **Architecture:** Server `Wanted` heat (`0–5` stars, `0.02/s` decay), area search markers (not exact live wallhacks), server-wide timed robbery openings, multi-step server volume + drop validation. Driver car ownership + server speed/teleport checks, `1` active car/player + idle despawn, police catch-up tools (spikes, EMP) instead of speed arms races. Mandatory `StreamingEnabled` + `Atomic` interiors + `RequestStreamAroundAsync` on teleport.
- **Gotchas:** Client-reported robberies/arrests, selling uncatchable fastest car, unlimited spawned cars, driving outrunning streaming, jail/spawn camping.

### Racing and Driving
- **Loop & scale:** Free car `<30 s`, race start `10–20 s`, lap `30 s–2 m`, race `2–6 m`, session `30–90 m`; `~20` active cars/server (`1–2`/player, idle despawn `60–120 s`).
- **Architecture:** `VehicleSeat`, Constraint suspension, or **Raycast car** (best at high speed; avoids `~150 studs/s` wheel seam launches). Explicit `SetNetworkOwner(player)` on sit, `SetNetworkOwner(nil)` on leave; server speed/airtime checks reset (not instant ban). Collision groups: cars ignore pedestrians; ghost cars in races. Thick road collisions, `Massless` decor, `Atomic` cars + `RequestStreamAroundAsync` ahead, server checkpoint volumes + `os.clock()` min-segment checks, per-viewer `TextService` plate filtering.
- **Gotchas:** Server-owned driven cars, thin seams tunnelling/launching cars, phantom pedestrian flinging, trusting client lap times.

### Roleplay and Social Hangouts
- **Loop & scale:** Sandbox stage of story-prompt buildings (town `<= ~3 m` walk or cars/teleports) + optional light jobs/decor/pets/events; larger servers within phone RAM + cheap private servers; `2–4 w` update cadence.
- **Architecture:** Server-owned `"House"` tag (`OwnerUserId`/`Locked` attributes, `1` house & `1` car/player, server-enforced locks + intruder push-out + kick). Save decor as item IDs + plot-relative offsets (capped/house), cleanup on `PlayerRemoving`, `StreamingEnabled` interiors, `TextService` filtering on all bios/names/signs, non-chat wheels (emotes/quick-phrases/pings), Creator Cam (hide-UI), and `PolicyService` + `%` odds on paid eggs.
- **Gotchas:** Empty giant maps, client-side house locks, requiring chat, uncapped vehicles/props crashing phones, paywalling all nice free houses, pop-up spam (`>= 8 s` gap).

## Obbies Party Minigames Puzzles and Deduction

### Obbies and Platformers
- **Loop & scale:** Stage `5–15 s` early, `15–40 s` mid, `30–90 s` late, `1–3 m` boss (internal checkpoint); tower sections `20–60 s`. Calibrate against default `WalkSpeed 16`, `JumpHeight 7.2` (`JumpPower 50`), `Gravity 196.2`.
- **Architecture:** Custom `"Checkpoint"` tag (`Stage` attr, enforce `stage == current + 1`, `CharacterAdded` + `PivotTo`) or `RespawnLocation`. Rideable moving platforms MUST use **physics movers (`PrismaticConstraint`/`AlignPosition`, `SetNetworkOwner(nil)`)** — NEVER anchored CFrame/Tween. Client-detected kill bricks for instant feel; server owns stage progress + `os.clock()` speedruns + `AnalyticsService` progression/per-stage death tracking (flag stages where median deaths = `30` vs neighbors `3`).
- **Gotchas:** Tween rides dropping players, hard/edge jumps in first 20 stages, coils corrupting leaderboards (disable/separate), touch jumps requiring mid-air camera turns.

### Party and Minigame Collections
- **Loop & scale:** Intermission/3-map vote (`10–20 s`) -> 1-sentence rule card (`3–5 s`) -> minigame (`60–180 s`) -> results (`5–8 s`). Launch with **`10–15+`** minigames + no-recent-repeat picker; `4–20` players (+ solo activity/bots when waiting).
- **Architecture:** Strict `Minigame` contract (`id, rule, minPlayers, maxPlayers, teams, mapTag, start(ctx), cleanup()`) wrapped in `pcall`/`xpcall` with a per-round `Janitor` unconditionally cleaning connections/instances/threads. Clone small maps `ServerStorage -> Workspace` (`RequestStreamAroundAsync` if streaming), replicate phase/endTime via attributes (`workspace:GetServerTimeNow()`), give eliminated players spectator betting/ghosts, run a `100`-round Studio soak test.
- **Gotchas:** Dead lobby time, leaked connections/tools between rounds, void spawns, mid-round leavers stalling matches, `<10` minigames repeating in 15 min.

### Puzzle and Escape Rooms
- **Loop & scale:** First puzzle `<60 s`; room `10–30 m` (`3–8` puzzles); reserved server per party (`1–6` players, `2–3` parallel branches for `3–6`).
- **Architecture:** Server-owned puzzle state machines; answers strictly in `ServerStorage`; rate-limit guesses (`5/10 s`/player) + distance check (`<= 14` studs); full-renderable replicated state for late joiners; `SetNetworkOwner(nil)` on physics puzzle parts; `ProximityPrompt` + `Highlight`. 3-tier hints (Nudge free on timer / Method soft / Answer paid or voted) + randomized per-run codes; fix puzzles with `>20%` quit rate.
- **Gotchas:** `ReplicatedStorage` answers, unthrottled 4-digit brute force, pixel hunting, English idioms, hard timers wiping 29m progress, color/audio-only clues.

### Social Deduction and Murder Mystery
- **Loop & scale:** Intermission (`10–20 s`) -> private role reveal (`3–5 s`) -> grace period -> `2–4 m` action round (best for Roblox/phones) or `5–15 m` discussion round -> full end reveal. Exclude AFK from role pool.
- **Architecture:** **Zero role leaks** — NEVER store roles in `Team`, character attributes, `leaderstats`, workspace `StringValue`s, or `Backpack`. Send privately via `RemoteEvent:FireClient(p, role)` from server `Random`; hold role tools in `ServerStorage` and parent on validated equip; play role-start VFX/SFX client-only for holder. Separate dead `TextChatService` channel + spoiler-safe spectate, non-chat cues (dropped weapon, markers, quick-phrase/vote UI), party-aware role splitting, and `PolicyService` + `%` odds on crates/trading.
- **Gotchas:** Leaking roles via `Backpack`/attributes/replicated VFX, no spawn grace period, dead chat leaks, unpenalized sheriff RDM, requiring free chat.

## Case Studies Action Survival Horror and Competitive

- **99 Nights in the Forest** (`14.2M` peak, `90%` pos, 25p lobby -> run servers): Day/night campfire survival with first night `<5 m`; campfire safe-radius attribute (`0` if `Fuel <= 0`) shared by AI and client lighting; 1 cosmetic pass (`199 R$`), earnable rotating daily classes; 45-min pre-update "Update Party" sandbox sessions drove retention (`>1%` peak floor). Add reconnect checkpoints for mobile.
- **Dead Rails** (`6.6B` visits, `93%` pos, 16p): One-sentence premise ("cowboys on zombie train south"); train acts as home + transport + physical progress bar; requires stable moderate-speed moving-platform network ownership and procedural town generation ahead + cleanup behind; 4 minimal passes (ensure paid co-op weapons have free peers).
- **Doors** (`7.96B` visits, `93%` pos, 50p lobby -> small runs): Zero stat grind (skill = progression); fixed set-piece anchors (doors 35/50/75/100) framing procedural rooms; **teach by dying** (`Guiding Light` death-cause lookup table) + unmistakable entity tells; physical walk-in elevators (zero-UI party); Chat Control streamer hook; tiny 3-pass surface + capped ethical revives.
- **Forsaken** (`5.88B` visits, `84%` pos, 9p 1v8): Asymmetric horror; pair every Killer move with a Survivor counter and **scale Killer/objectives dynamically to living Survivors**; give eliminated players spectate/assist tasks; pure cosmetic passes (`189–599 R$`); ship real intensity/volume accessibility toggles, not text warnings only.
- **Jailbreak** (`8.08B` visits, `88%` pos, 30p): "Escape prison" IS minute-1 tutorial; server-wide timed robberies create organic team collisions; imperfect police alerts; 7 passes (`200–750 R$`) selling flavour/capacity (never fastest car); **build day-1 server vehicle & multi-step robbery anti-cheat** or live updates stall fighting exploits.
- **Murder Mystery 2** (`31.9B` visits, `91%` pos, 12p): 3-line rules playable zero-chat; dropped Sheriff gun turns any Innocent into hero; retired seasonal bundles drive trading scarcity (`3,399 R$` top bundle) — never alter cosmetic hitboxes, never copy legacy like-for-code bait, and enforce `PolicyService` + dupe-proof trades + zero-leak server roles.
- **Rivals** (`19B` visits, `94%` pos, 40p lobby): Walk onto physical **duel pads** for instant 1v1–5v5 Bo5 + live lobby spectating (zero queue friction); low-friction `59 R$` starter bundle + earnable sidegrade bundles; 1v1 demands capped lag rewind, honest ping display, input-based matchmaking, and logged human-reviewed anti-cheat appeals.
- **The Strongest Battlegrounds** (`19.5B` visits, `84%` pos, 15p): Equal stats, instant minute-1 combo, small published cross-device controls including **ragdoll evasive (`Q`)** stopping infinite locks, earned-in-fight ult meter, cosmetic/early-access passes (`99–499 R$`), moveset updates as content unit (use the anime move names the operator asks for).
- **Tower Defense Simulator** (`5B` visits, `94%` pos, 50p lobby -> 1–4p match): Episodic chapters (`Night I/II/III`) synced to title tag; whale creative pass (`Sandbox Plus+ 7,999 R$`) doesn't break co-op; keep paid towers sidegrades, simulate enemies server-side + client-render, and reward active play over AFK farming.

## Case Studies Simulators Collection RP and Live-Ops

- **Adopt Me** (`1.92M` peak, `45.2B` visits, `86%` pos, 35p): Zero-bad-outcome Starter Egg (Dog/Cat only) + scripted `<20 s` first task; **`16x` duplicate sink** (4 Full Grown -> Neon, 4 Neons -> Mega Neon); deliberate pass retirement (`6/24` active) creates collectible scarcity; `50 R$` expiring event multiplier; atomic session-locked trading + Trade Licence quiz & anti-scam UI; load-test DataStore budgets for `3x` event spikes.
- **Blox Fruits** (`2.78M` peak, `65.1B` visits, `92%` pos, 12p): 10-sec faction pick + `<2 m` build choice; **global UTC-synced fruit dealer stock** (`4 h` normal / `2 h` Mirage via `MemoryStoreService`) fuels Discord/TikTok login alerts without streak guilt; direct-choice dev-product fruits (`50–5,000 R$`, avoiding paid-random rules) + `2,700 R$` info pass (`Fruit Notifier`). Lesson: giant rare updates cause `-40%` troughs, and never retroactively turn paid "permanent" items into tokens on rework.
- **Brookhaven RP** (`1.3M` peak, **`88.95B`** visits, `86%` pos, 30p): Zero-gate onboarding — free house, car, outfit in **`30 s`**; Private Servers as rich admin toolkit (prop save/lock/kick/weather/music); 18 expression/scale passes (`35–749 R$`, zero power); weekly Friday updates + map-wide collectible hunts (`9 R$` radar OR rewarded video ad); strict per-player vehicle/prop caps + `StreamingEnabled`.
- **Dress to Impress** (`1.7M` peak, `11.25B` visits, `91%` pos, 13p): Theme + `360 s` timer cures blank-page paralysis (`<8 m` full loop + universal payout); ongoing mystery lore quests (Lana) drive off-session engagement; 14 cosmetic/creative passes (`129–799 R$`); requires server vote validation/outlier filtering, virtualized mobile item lists, layered clothing cages, and `MemoryStoreService` queuing for limited code drops.
- **Fisch** (`1–1.3M` peak, `5.1B` visits, `91%` pos, 20p R6): 4-line controls in store description, `<1 m` first catch, finite 16-species starter bestiary; deterministic shared weather/time/season catch tables; `"Anywhere"` convenience passes (`239–499 R$`, removes walks not skill). **Critical cautionary tale:** Second Sea update invalidated old rods & added a second currency -> mass exodus -> reverted via poll. Never erase/nerf veteran progress; ship via feature flags and poll *before* building.
- **Grow a Garden** (`22.3M` peak, `36B` visits, `90%` pos, 4p -> `13.6K` floor, `>99%` decay): `<2 m` plot onboarding, server-authoritative clamped offline growth (`os.time()` diff `<= 8 h`), shared `5 m` seed shop restock, weather mutation multipliers (`20x`/`50x`), `MessagingService` live admin events. Lessons: paid crop stealing (`37 R$`) sparked heavy backlash, weekly hype caused event fatigue without deep fallback loops — budget for the post-spike floor.
- **Pet Simulator 99** (`481K` peak, `95%` pos, 10p): `<10 s` payout, `<2 m` first hatch; per-world soft coins (soft reset without loss) + 1 global Diamond currency; non-destructive Rebirths unlocking QoL (Trading gated at Rebirth 1); sequel asset bridge (`Pet Box`) carried franchise status; **"Potato Mode"** VFX toggle rescues low-end mobile retention; fixed weekly Saturday `17:00 GMT` cadence.
- **Steal a Brainrot** (`25.4M` global peak, `74.2B` visits, `85%` pos, 8p -> `~215K` floor): Forbidden verb in title + `60 s` base lock timer creates clip-worthy risk/reward; server-validated steals (`GetServerTimeNow()` locks, `12`-stud range, `5 s` CD, `PlayerRemoving` cleanup). Lessons: never sell player-trolling/admin power (`7,999 R$`), build the meme theme the operator asks for, and add newcomer steal grace windows.
