---
name: roblox-economy-architecture
description: Architect and balance Roblox game economies—soft/hard/event currency wallets with paid/free buckets, arbitrage loop checks, inflation and time-to-afford math, upgrade pricing curves and server buy-max, composable data-driven drop tables, alias sampling, soft/hard pity effective rates, player-driven trading markets and MemoryStore listing boards, sharded economy telemetry, MAD anomaly alerts, and agent-based economy simulation. Use when designing currencies, upgrade tracks, loot tables, trading markets, economy telemetry, or pre-launch balance simulations.
---

# Roblox Economy Architecture

Design, instrument, and stress-test Roblox currencies, upgrade tracks, drop tables, player trading markets, and live balancing pipelines so progression stays in target time-to-afford bands without inflation, arbitrage, or market collapse.

## When to use

- Designing a multi-currency wallet (`Coins`, `GemsPaid`/`GemsFree`, `Event[eventId]`) and checking conversion graphs for money-printing loops.
- Tuning exponential gate ratios (`p/g`), multiplier stacking, rebirth costs, per-level upgrade payback, rounded price curves, or server-side buy-max.
- Structuring composable drop tables, computing expected item supply, building alias samplers, or calculating exact soft-pity / featured-guarantee / duplicate-protection rates.
- Launching player-driven trading markets, wash-trade-resistant price signals, market fees, or MemoryStore cross-server listing boards.
- Building sharded `DataStore` economy aggregates, robust-Z anomaly alerts, or agent-based pre-launch/CI economy simulations.

## Rules

- **One currency per job; fit the 5-currency analytics limit.** Never put fixed-price cosmetics in an exponential currency. Store `GemsPaid` and `GemsFree` separately from day one for refunds and provenance, align pack sizes and prices to a common unit, and never let paid currency expire.
- **Keep conversions one-way and round in the house's favor.** Floor gains, ceil costs, enforce minimum amounts, and run a best-case Floyd-Warshall arbitrage check across all conversion edges.
- **Derive every track and gate from one income model.** Measure prices in minutes of play (`T = P / I`), keep multiplicative upgrade cost ratio `r` well above its per-level multiplier, cap total luck/multipliers, and compute buy-max on the server from prefix sums in one non-yielding block.
- **Keep drop tables as versioned data, never scattered in scripts.** Separate `pick` (relative weights) from `independent` (absolute chances), guard sub-table nesting depth (`<= 4`), evaluate multi-roll packs roll by roll for pity, and diff expected item supply in tests on every config edit.
- **Bind progression power in trading economies; MemoryStore is an index, never truth.** Put a 3–7 day trade cooldown on new acquisitions, keep market taxes `<= 10–15%`, never trade premium currency, compute displayed prices as trimmed medians over distinct account pairs, and back MemoryStore listings with profile escrow + DataStore decision records.
- **Segment economy metrics by progress cohort and avoid A/B testing tradeable supply.** Always pair observed time-to-afford with gate conversion funnels (survivorship), shard custom telemetry keys by `JobId`, alert via same-weekday MAD `robustZ`, and use simulations for relative same-seed comparisons only.

## Workflow

1. **Inspect existing economy config and modules.** Use `script_read` to inspect currency, upgrade track, drop table, trading, and telemetry modules.
2. **Author pure shared math and server wallet/market services.** Use `multi_edit` to place `UpgradeTrack`, `DropTables`, and `roundCurve` in `ReplicatedStorage`, and `Wallet`, `DropEval`, `Listings`, and `EconomyTelemetry` under `ServerScriptService`.
3. **Run pre-publish math and simulation checks.** Use `execute_luau` to run `findArbitrage`, expected-drop supply diffs, `pityStats`, monotonic rounding assertions, and quick gate-time simulations against the real config modules.
4. **Verify live flows in Play mode.** Use `start_stop_play` and `screen_capture` to confirm buy-max button counts match server charges, contextual currency counters display clearly, and trade/lopsided warnings render cleanly.

## References

- Currency roles, paid/free buckets, event currency lifecycle, `Wallet`, and `findArbitrage`: notes title="Roblox Economy Architecture reference" section="Currency Architecture Wallet Buckets and Arbitrage Checks"
- Time-to-afford `T=P/I`, multiplier stacking, rebirth math, payback `L*`, `UpgradeTrack` buy-max, and `roundCurve`: notes title="Roblox Economy Architecture reference" section="Inflation Math Pricing Curves and Buy-Max"
- Data-driven `DropTables`, `DropEval`, recursive expected drops, Vose alias sampling, and `pityStats`: notes title="Roblox Economy Architecture reference" section="Drop Tables Alias Sampling and Pity Math"
- Item binding, trade cooldowns, wash-trade-resistant medians, market fees, policy gates, and MemoryStore `Listings`: notes title="Roblox Economy Architecture reference" section="Player-Driven Trading Economies and Listing Boards"
- Cohort segmentation, survivorship, sharded `EconomyTelemetry`, `robustZ` alerts, and live balancing loop: notes title="Roblox Economy Architecture reference" section="Live Economy Telemetry Sharded Aggregates and Balancing"
- Agent-based economy simulation, baseline/change insights, calibration, and CI golden tests: notes title="Roblox Economy Architecture reference" section="Agent-Based Economy Simulation and CI Regression"
