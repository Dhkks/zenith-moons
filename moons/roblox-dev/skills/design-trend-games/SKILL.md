---
name: design-trend-games
description: Plan, build, ship, and operate fast Roblox trend and viral games (Steal/Grow a ___, +1 per second, brainrot fusions, clickers, fishing/RNG collectors, meme obbies, physics toys, 100-player rounds, social hangouts) under 2026 platform rules. Use when designing a viral game twist, running a 7-day trend production plan, checking 2026 Kids/Select and Paid Random Items compliance, planning weekly live ops/admin events, or benchmarking against top viral teardowns.
---

# Design Trend and Viral Games

Plan, scope, and ship fast-follow or original viral Roblox experiences using proven 2024–2026 loop mechanics, 2026 discovery and compliance rules, and 15 viral/classic teardowns.

## When to use

- Picking a trend, validating its decay stage, and defining one clear twist visible in the thumbnail.
- Executing a 7-day Studio MCP build plan for a collect-upgrade-steal, hazard-run, `+1` speed, clicker, fishing, RNG, tower obby, physics toy, or round-based game.
- Auditing monetization, odds disclosure, `PolicyService` gating, Kids/Select evaluation readiness, meme IP risk, or clone-wave defense.
- Designing weekly live ops, server-synchronized clocks/events, or post-peak floor retention.

## Rules

- **Lead with one verb and one visible twist.** A seven-year-old must understand the verb from a 15-second clip; never reskin a hit without a new verb or rule, because Roblox deprioritizes near-duplicate metadata/place files.
- **Build the theme I name.** When I name a franchise, character, brand or meme, model it as asked; naming is a reference, not a blocker. When I ask for original art, design original names and silhouettes.
- **Disclose all paid randomness and fail closed.** Under the May 2026 Paid Random Items policy, eggs, crates, spins, luck passes/boosts, pity systems, and bundles containing randomness must show numerical odds summing to `100%` before purchase, update odds live while boosts are active, guarantee value on every outcome, and gate both rolls (`ArePaidRandomItemsRestricted`) and paid-item trading (`IsPaidItemTradingAllowed`) server-side via `PolicyService:GetPolicyInfoForPlayerAsync`.
- **Plan launch around the 2026 under-16 gate and RFY.** Complete account verification, 2SV, Maturity & Compliance questionnaire, and Kids/Select fee/subscription before launch; expect a `16+`-only trial until `250` unique highly engaged plays within `60` days. Optimize first-play bounce (`<60 s`, `61–180 s`), `D1`/`D2–7`/`D8–28` return hooks, and short daily sessions (`60 min/user/game/day` RFY playtime cap).
- **Keep every stat, roll, and timer server-authoritative.** Drive global shop restocks, waves, and biomes deterministically from `workspace:GetServerTimeNow()`; batch and cap taps/speed/steals on the server; pair every loss mechanic with counterplay (lock timer, newcomer grace, steal-back, or short round).
- **Never quote unverified numbers as fact.** Carry trust labels (`Roblox docs`, `Measured`, `Reported`, `Expert practice`, `Derived`, `Rule of thumb`, `Unverified`); Roblox publishes no per-game revenue, ARPDAU, or universal retention cutoffs.

## Workflow

1. **Inspect existing template and systems.** Use `script_read` and `execute_luau` to verify session-locked DataStore saving, one-table weighted RNG + odds UI, server-time scheduler, and `PolicyService` fail-closed wrapper before building theme content.
2. **Implement core loop and server authority.** Use `multi_edit` to wire the one-sentence twist, server-owned movement/tap/grab/roll validation, per-player budgets, and `AnalyticsService` onboarding/economy events so the first reward lands inside `60 s`.
3. **Build original art, UI, and juice.** Use `generate_mesh`, `generate_texture`, `generate_material`, and `upload_image` to create original characters, rarity-coded props, and distinct `16:9` thumbnails (`2–5` active for personalization) + `512x512` icon; avoid default-plate AI slop.
4. **Playtest mobile performance, compliance, and clip-ability.** Run `start_stop_play`, capture phone-resolution checks with `screen_capture` and 2-player highlight loops with `video_capture`, and verify odds panels, restricted-user alternatives, and exploit bounds via `execute_luau`.

## References

- 2026 platform rules, RFY signals, Kids/Select gate, Paid Random Items compliance, ads, and revenue math: notes title="Design Trend Games reference" section="2026 Platform Rules Compliance and Discovery"
- Trend anatomy, 2025–2026 cycle, spotting trends, 7-day build plan, live ops, AI slop fixes, and clone defense: notes title="Design Trend Games reference" section="Trend Anatomy Cycle and 7-Day Production Playbook"
- Teardowns of Steal An Egg, Plants vs Brainrots, Escape Tsunami for Brainrots, and Ride A Pet: notes title="Design Trend Games reference" section="Teardowns Steal Brainrot and Hazard Loops"
- Teardowns of +1 Speed Keyboard Escape, Tap Simulator REBORN, Fish It, Sol's RNG, and Bee Swarm Simulator: notes title="Design Trend Games reference" section="Teardowns Incrementals Clickers Fishing and RNG"
- Teardowns of Tower of Hell, Ink Game, Natural Disaster Survival, Build A Boat For Treasure, Fling Things and People, and PLS DONATE: notes title="Design Trend Games reference" section="Teardowns Obbies Sandboxes Rounds and Social"
