---
name: roblox-pricing-and-offers
description: Design and instrument Roblox store pricing, managed regional pricing, PriceCache, GetUsersPriceLevelsAsync gift/trade gates, Robux value ladders, server-side OfferEngine, ethical Limited-Time Offers (LTOs), AnalyticsService economy/onboarding/shop funnels, cohort LTV, and ad payback unit economics. Use when pricing passes or packs, building a shop or offer popup system, adding countdown offers, instrumenting funnels, or calculating ARPDAU, LTV, and ad payback.
---

# Roblox Pricing, Offers, Funnels, and Unit Economics

Build stores that display accurate per-player prices under managed pricing, convert players with honest value ladders and server-gated offers, and measure onboarding, conversion, cohort LTV, and ad payback cleanly.

## When to use

- Replacing hard-coded Robux labels with live `GetProductInfoAsync` lookups and adding `GetUsersPriceLevelsAsync` regional arbitrage gates.
- Designing 3–5 rung Robux price ladders, starter packs, contextual offers, or a centralized server `OfferEngine`.
- Implementing Limited-Time Offers (LTOs), rotating shops, discounts, or atomic quantity-limited items without dark patterns.
- Wiring a typed server `AnalyticsService` module for economy events, onboarding funnels, shop funnels, and batched custom events.
- Computing cohort `LTV_7`/`LTV_30`/`LTV_60`, Creator Rewards upside, and sponsored ad payback.

## Rules

- **Fetch every displayed price on the client via `GetProductInfoAsync`.** Regional pricing (up to 70% off), Price Optimization, and Roblox Plus discounts (10–20% off) make hard-coded prices wrong. Fall back to `"BUY"`, never a guessed number, and verify with Dynamic Price Check.
- **Gate paid gifts and trades by price level.** Call `GetUsersPriceLevelsAsync` on join (never persist across sessions); allow paid gifts only when `sender >= recipient` and paid trades only when `a == b` (fail closed).
- **Compute value ladders and discounts from code.** Assert strictly rising value-per-Robux at boot, compute bonus labels from grant tables, and keep reference `"was"` prices live for `>= 30` days (avoid hard-coded `"was"` prices on regionally priced items).
- **Centralize all unprompted offers in one server `OfferEngine`.** Enforce an `8 s` global gap, max `1` unprompted offer per first session for non-payers, and block during onboarding, combat, rolls, cutscenes, deaths, or open panels. Never trigger LTO discounts on failure moments.
- **Every LTO timer must be a server fact that never restarts.** Store personal `endsAt` in the profile on first actual view (never on join), sync client countdowns with `workspace:GetServerTimeNow()`, and always honor `ProcessReceipt` if a window closes mid-prompt.
- **Log `AnalyticsService` server-only, in `pcall`, with low-cardinality fields.** Events do not fire from Studio or clients. Respect limits: `5` currencies, `100` custom event names, `3` custom fields (`8,000` unique combinations). Never put user IDs or timestamps in fields.
- **Measure payback on unique new players in consistent units.** Convert Robux at your real DevEx rate (or compare Robux-to-Robux via ad credits), separate `CPP` from cost per new player, and judge tests over `>= 7` days with retention guardrails.

## Workflow

1. **Inspect existing store, config, and analytics scripts.** Use `script_read` to locate product/pass tables, shop UI cards, popup triggers, and `AnalyticsService` calls.
2. **Build server pricing, offer, and analytics services.** Use `multi_edit` to add `PriceLevels`, `OfferEngine`, `OfferService` (for LTOs), and a single `Analytics` server wrapper under `ServerScriptService`, plus shared `PriceCache` and `Ladder` modules in `ReplicatedStorage`.
3. **Wire dynamic shop cards and countdowns.** Use `multi_edit` and `execute_luau` to bind shop cards to `PriceCache.Get` with `BUY`/`OWNED`/`ACTIVE`/`COMING SOON`/`UNAVAILABLE` states and phone-friendly `>= 54 px` tap targets.
4. **Validate ladders and playtest flows.** Run `execute_luau` to execute `Ladder.Bonuses` boot assertions and `start_stop_play` + `screen_capture` to verify shop states, popup blocking, and server-synced countdowns.

## References

- Managed pricing, `PriceCache`, and `GetUsersPriceLevelsAsync` gates: notes title="Roblox Pricing and Offers reference" section="Managed Pricing PriceCache and Price-Level Gates"
- Value ladders, `Ladder.Bonuses`, store layout, `OfferEngine`, and cohort bucketing: notes title="Roblox Pricing and Offers reference" section="Price Ladders Store Layout and Server Offer Engine"
- Ethical LTO rules, `OfferService` server timers, truthful discounts, and MemoryStore stock limits: notes title="Roblox Pricing and Offers reference" section="Limited-Time Offers Honest Timers and Quantity Limits"
- `AnalyticsService` limits, typed server module, onboarding/shop funnels, and drop-off diagnosis: notes title="Roblox Pricing and Offers reference" section="AnalyticsService Funnels and Onboarding Measurement"
- ARPDAU/ARPPU/conversion, Creator Rewards in LTV, cohort LTV logging, and ad payback math: notes title="Roblox Pricing and Offers reference" section="Unit Economics Cohort LTV and Ad Payback"
