---
name: design-genre-playbooks
description: Choose and architect Roblox game genres using 20 genre playbooks (battle royale, battlegrounds, shooters, sports, combat/RPG, RNG, simulators, tycoons, tower defense, zombie co-op, survival/crafting, horror, naval, city crime RP, racing, social RP, obbies, party minigames, puzzle/escape, social deduction) and 17 top Roblox game case studies. Use when scoping a new Roblox game genre, setting server sizes, choosing replication/persistence models, designing monetization, or avoiding genre-specific failure modes.
---

# Design Genre Playbooks and Top-Game Case Studies

Use proven Roblox genre blueprints and top-game postmortems to align server counts, replication architecture, monetization surfaces, live-ops cadence, and failure-mode prevention before writing code.

## When to use

- Scoping a new Roblox experience in any of the 20 core genres (loops, server size, match length, monetization, retention).
- Selecting the right Roblox technical architecture for a genre (e.g., server-simulated TD/zombie enemies, buffer-packed survival bases, raycast vehicles, `ServerStorage` social-deduction roles, possession-model sports balls, `PlaneConstraint` / `StreamingEnabled` layouts).
- Auditing an existing game against real top-Roblox-game benchmarks and cautionary tales (Adopt Me, Blox Fruits, Brookhaven RP, Doors, Dress to Impress, Fisch, Forsaken, Grow a Garden, Jailbreak, MM2, Pet Simulator 99, Rivals, Steal a Brainrot, TSB, TDS, Dead Rails, 99 Nights).

## Rules

- **Match server architecture to genre scale from day one.** Never spawn raw `Humanoid` waves for 150–400 TD enemies or physical server droppers for 10 tycoon plots; simulate data server-side and render pooled visuals on clients.
- **Hide secret state in `ServerStorage` and deliver privately.** Never put social-deduction roles in `Team`, attributes, `leaderstats`, or `Backpack`, and never put escape-room answers in `ReplicatedStorage`.
- **Keep core fantasy free and onboarding zero-friction.** Deliver the headline verb in `< 30–60 s` (Brookhaven free house/car in `30 s`, Rivals physical duel pads, Doors teach-by-dying); never lock progression behind P2W walls or uncatchable paid vehicles/weapons.
- **Never invalidate veteran progress or budget for viral peaks.** Avoid Fisch Second Sea-style gear nerfs/currency resets, gate trading with session locks and anti-scam UI, enforce `PolicyService` + `%` odds on all paid random items, and plan staffing/infra for the post-spike floor (not 20M+ event peaks).
- **Use physics constraints for rideable platforms and server authority for outcomes.** Rideable obby platforms require `PrismaticConstraint`/`AlignPosition` (`SetNetworkOwner(nil)`), never anchored tweens; validate hits, robberies, lap times, steals, votes, and base saves server-side.

## Workflow

1. **Identify genre group and architecture constraints.** Inspect the current place with `search_game_tree` and `script_read`, then check the matching genre playbook section below for server count, session length, replication model, and gotchas.
2. **Apply genre-critical server invariants.** Use `multi_edit` to enforce server authority (capped hit rewind `<= 250 ms`, data-driven wave/enemy loops, plot-relative `buffer` saves, `PolicyService` gates, private role remotes, or `Janitor` round cleanup).
3. **Audit monetization and retention against case studies.** Verify starter friction, active-vs-AFK rates, low-end mobile toggles ("Potato Mode"), and live-ops cadence (`2–4` weeks) before launch.
4. **Stress-test genre failure modes.** Use `start_stop_play`, `execute_luau`, and `get_console_output` to run genre-specific tests (100-round party soak, `50/150/250 ms` shooter/sports ping, 150-enemy TD wave frame budget, or multi-client role/trade leak checks).

## References

- Battle Royale, Battlegrounds, Shooters FPS/TPS, and Sports playbooks: notes title="Design Genre Playbooks reference" section="Competitive PvP Shooters Fighters and Sports"
- Combat/RPG, RNG/Collection, Simulators, and Tycoons playbooks: notes title="Design Genre Playbooks reference" section="Progression RPG RNG Simulators and Tycoons"
- Tower Defense, Zombie Co-op, Survival/Crafting, and Horror/Story playbooks: notes title="Design Genre Playbooks reference" section="Co-op Waves Strategy Survival and Horror"
- Naval, Open-World City Crime RP, Racing/Driving, and Social RP playbooks: notes title="Design Genre Playbooks reference" section="Open Worlds Naval Vehicles and Social RP"
- Obbies, Party Minigames, Puzzle/Escape Rooms, and Social Deduction playbooks: notes title="Design Genre Playbooks reference" section="Obbies Party Minigames Puzzles and Deduction"
- Case studies (99 Nights, Dead Rails, Doors, Forsaken, Jailbreak, MM2, Rivals, TSB, TDS): notes title="Design Genre Playbooks reference" section="Case Studies Action Survival Horror and Competitive"
- Case studies (Adopt Me, Blox Fruits, Brookhaven, DTI, Fisch, Grow a Garden, PS99, Steal a Brainrot): notes title="Design Genre Playbooks reference" section="Case Studies Simulators Collection RP and Live-Ops"
