---
name: design-economy-and-balance
description: Balance Roblox game economies, progression curves, rebirth math, faucets and sinks, spreadsheets, expected value, variance, rarity ladders, pity timers, simulator/RNG teardowns, time-to-kill (TTK) weapon sheets, and boss fight patterns. Use for economy modeling, exponential curves, big-number formatting, drop-rate pacing, luck inflation fixes, weapon breakpoints, or boss telegraph and group scaling math.
---

# Design Economy, Drop Math, TTK, and Boss Balance

Model Roblox progression, monetization, RNG rarity ladders, weapon breakpoints, and boss fights from a single mathematical source of truth so curves scale cleanly without stalls, inflation, or mobile-hostile combat.

## When to use

- Designing zone gates, XP/cost/income curves, buy-max math, rebirth scaling, or big-number displays.
- Auditing faucets vs sinks, building a 7-tab balance spreadsheet, or tearing down a simulator/RNG loop.
- Computing rarity drop pacing, luck-inflation collapse, pity timers, coupon-collector completion, or fragment crafting.
- Tuning weapon STK/TTK breakpoints across range bands or structuring multi-phase, group-scaled Roblox boss fights.

## Rules

- **Measure every price in minutes of play (`T(n) = C(n) / I(n)`).** Aim for a sawtooth curve (rising tension inside a region, relief at new income sources/rebirths) and keep zone price-to-income growth ratio `g / i` in `1.05–1.20`.
- **Keep one source of truth between spreadsheets and Luau.** Export balance sheets into a shared pure `Curves` / `Weapons` / `RollTable` `ModuleScript` and run pre-publish balance assertions in Studio via `execute_luau`.
- **Respect IEEE 754 limits and floor displayed currencies.** Exact Luau integers end at `2^53` (`~9e15`); floor abbreviated numbers (`formatNumber`) so players never see `"1.00K"` when they hold `999` and cannot afford a `1,000` purchase.
- **Disclose true code-computed odds and cap luck inflation.** Persist pity counters in the player profile, check `PolicyService`, sum displayed paid-roll percentages to `100%`, and cap stacked luck so multipliers never collapse multiple rarity tiers (`log_r(L)`).
- **Tune combat for mobile RTT (`100–250 ms`).** Compute body, head, and mixed STK/TTK separately using `(STK - 1) / fireRate`; avoid sub-`0.3 s` body TTK on mobile-heavy shooters; give boss tells `>= 0.5 s` (`1–3 s` room-wide) and lock aim `>= 0.45 s` before impact.

## Workflow

1. **Inspect existing config and combat tables.** Use `search_game_tree` and `script_read` to locate currency, zone gate, loot table, weapon, and boss modules.
2. **Author pure math modules.** Use `multi_edit` to centralize `Curves`, floor-based `formatNumber`, `Pacing` RNG simulators, weapon TTK tables, or boss `Bag` / `applyDamage` phase-gate modules in `ReplicatedStorage` / `ServerStorage`.
3. **Run pre-publish assertions and Monte Carlo checks.** Use `execute_luau` to verify monotonic gates, power anchors, `p50/p90/p99` drop percentiles, and weapon STK breakpoints across `5/15/30/50/80` studs.
4. **Playtest pacing and boss readability.** Use `start_stop_play` and `video_capture` / `get_console_output` to test buy-max precision, boss phase clamping, mobile telegraph visibility, and `AnalyticsService:LogEconomyEvent` sources/sinks.

## References

- Progression curves, buy-max, anchor solving, rebirth scaling, and floor formatter: notes title="Design Economy and Balance reference" section="Progression Curves Rebirth and Big Numbers"
- 7-tab spreadsheets, faucets/sinks, EV, assertions, and simulator/RNG teardown: notes title="Design Economy and Balance reference" section="Spreadsheets Faucets Sinks and Simulator Teardown"
- Geometric drop math, luck collapse, pity timers, coupon collector, and fragments: notes title="Design Economy and Balance reference" section="Rarity Ladders Pity Variance and Drop Math"
- Weapon STK/TTK breakpoints, range falloff, and multi-phase boss fight patterns: notes title="Design Economy and Balance reference" section="Time-to-Kill Math and Boss Fight Patterns"
