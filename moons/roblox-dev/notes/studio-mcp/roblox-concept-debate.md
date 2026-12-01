---
title: Roblox Concept Debate reference
---

<!-- tldr:start -->
Structured five-round adversarial workflow for vetting Roblox game concepts before coding: weighted multi-axis scoring (retention 30%, market timing 25%, solo scope 25%, revenue 20%), sunk-progression moat and IP-safety gates, seven-vector red-team failure analysis, June 2026 RFY discovery retention targets, realistic DevEx and anti-paid-randomness compliance rules, and solo scope / anti-treadmill checks.
<!-- tldr:end -->

## Adversarial Concept Debate Protocol

Run an adversarial multi-perspective evaluation to force a clear `SHIP` or `KILL` choice rather than polite consensus.

### Five-Round Sequence

1. **Round 0 — Candidate Generation:** When no concept is fixed upfront, produce five distinct candidates that satisfy the four theme gates (open niche, instant thumbnail readability, visual tier escalation, original IP). Record each candidate's theme, primary player verb, proof of an open niche, and a one-sentence description of its 12-second muted clip moment.
2. **Round 1 — Parallel Independent Scoring:** Evaluate every candidate independently across four axes (`0–10` scale):
   - **Retention (`30%`)**
   - **Market timing and niche opening (`25%`)**
   - **Solo scope realism (`25%`)**
   - **Revenue ceiling (`20%`)** — intentionally weighted lowest because a shipped game that retains players outperforms a high-margin spreadsheet that never launches.
   Every axis must back its number with dated data or explicit math, name the sharpest objection to the current frontrunner, and state one specific piece of evidence that would change the score. Reject lazy evaluations that cluster every candidate around `7–8` and require meaningful score separation.
3. **Round 2 — Adversarial Red Team:** Target only the top two ranked concepts. Argue strictly against them without balancing positives. Deliver the single highest-probability failure mode (not merely the most dramatic), the relevant Roblox base rate, a concrete picture of the experience 30 days after failing, the single best mitigation, and a verdict: `FATAL`, `SURVIVABLE WITH CHANGES`, or `NO FATAL FLAW FOUND`.
4. **Round 3 — Structured Rebuttal:** Route the red-team findings back to the market and scope evaluations. Each must either **concede** (permanently lowering its score) or **rebut** with a verifiable counter-fact. Reject hedged non-answers ("fair point, still confident").
5. **Round 4 — Binding Verdict:** Resolve factual disputes in favor of dated primary sources over pure speculation, enforce all conceded score drops, and issue `SHIP <concept>` or `KILL FIELD`.

### Binding Decision Rules

- **No compromise hybrids:** Never invent a blended concept that no round defended. Choose an explicitly argued winner or kill the entire slate and restart Round 0.
- **Normalize `KILL` outcomes:** Unrebutted fatal red-team attacks must trigger a kill rather than pushing a shaky concept into production.
- **Steelman the opposition:** Every `SHIP` decision must articulate the strongest counter-argument against itself and explain why that risk is acceptable.
- **Isolate design from implementation:** Save the verdict to `docs/VERDICT.md` and end the session before starting implementation in a fresh context so coding momentum does not quietly dilute design gates.

### Required `docs/VERDICT.md` Sections

- Date and binary decision (`SHIP <concept>` or `KILL FIELD`)
- Weighted breakdown across all four axes
- Core verb and gameplay loop
- Rarity table (`6–8` tiers with probabilities summing to exactly `1.0`)
- Exact description of the 12-second silent, context-free clip moment
- Strongest counter-argument and override rationale
- Explicit kill-switch metrics with evaluation dates
- Scope of the first implementation commit

## Market Timing Moats and Red-Team Failure Audit

### Market Timing and Competitive Moats

- **Timestamp every claim:** Gather live figures from Roblox Charts/Discover, Rolimon's, RoMonitor, or Rotrends before scoring, and attach dates to every CCU or trend number.
- **Peak decay threshold:** Classify any trend whose peak occurred more than ~`8` weeks ago as declining rather than active.
- **Size versus openness:** Separate large genres from accessible ones. Established hubs can post huge CCU while leaving zero room for newcomers.
- **Sunk-progression moat:** Players with dozens of hours invested in a progression or collection game rarely abandon their progress for a clone. Score head-to-head clones of entrenched leaders below `4`. Reserve scores above `7` for themes with no incumbent exceeding `5,000` CCU. Competing as a slightly polished clone is not a viable niche opening; claiming an unserved theme is.

### Mandatory Four-Part Theme Gate

Every candidate must clear all four filters:
1. **Open niche:** No established rival above `5,000` CCU.
2. **Instant thumbnail clarity:** Readable at a single glance by a 10-year-old player.
3. **Visual tier escalation:** High-rarity items or rewards look dramatically stronger than common tiers without text explanation.
4. **Clean original IP:** Zero anime, manhwa, licensed characters, or recognizable third-party memes. Failing IP cleanliness forces an automatic **`0`** score because DMCA takedowns and repeat-infringer termination are binary existential risks.

### Red-Team Failure Audit

Anchor every critique in platform base rates: most Roblox experiences never clear `30,000` earned Robux, and most derivative clones stall below `1,000` visits. Require the concept to explain specifically why it clears those baselines.

Test the top two candidates across seven failure vectors:
- **Incumbent moat:** Who currently holds this audience and why would players reset progress to switch?
- **Trend timing:** Will a multi-week build ship into the declining slope of the trend?
- **Zero-budget cold start:** Without ad spend, identify the concrete source of the first `500` retained players (reject vague "post on social media" plans).
- **Week-four treadmill:** What retains players in month two once the initial index is finished and developer energy drops?
- **Theme-stripped differentiation:** Strip away the cosmetic skin—does any gameplay distinction remain against ten existing live titles?
- **Binary legal/policy exposure:** Check IP risk, gambling-adjacent paid randomness, and missing odds disclosures as hard blockers, not tradeable risks.
- **Economy exploits:** Pinpoint the likeliest duplication vector and whether one dupe glitch permanently ruins progression or trading.

If no genuine fatal defect exists after checking all seven vectors, state that concisely and stop instead of padding weak complaints.

## Retention Algorithm Revenue Compliance and Solo Scope

### June 2026 RFY Discovery and Retention Benchmarks

For zero-ad-budget launches, organic Recommended For You (RFY) distribution dominates growth because paid and external referral traffic do not feed RFY ranking signals.

- **Measured RFY signals:** Three retention windows across 28 days (**Day 1**, **Day 2–7**, **Day 8–28**), playtime, play days, qualified sessions, **intentional co-play days**, spend days, Robux spent, play-through rate, and **first-play bounce rate** (replacing the retired qualified play-through metric).
- **Retention rules to enforce:**
  - **90-second hook:** First-play bounce directly impacts ranking; concepts whose hook takes longer than `90` seconds to land score below `5`. Clickbait thumbnails that raise clicks but spike immediate bounces hurt discovery.
  - **Week 3–4 retention anchor:** Specify an explicit Day `8–28` return driver (rebirth ladder, collection index completion, rotating limited rarities, or daily luck resets).
  - **Intentional co-play hook:** Include at least one mechanic that rewards playing alongside friends or other players so co-play signals are not wasted.
  - **Rarity pacing curve:** Deliver a visually exciting rare pull inside the first `2–3` minutes to secure Day 1 engagement, then widen odds across upper tiers so Week 3 still holds unattained goals.
- **Day 1 reference targets:** `20%` good, `30%` strong, `40%+` top-tier.

### Realistic Revenue Modeling and Monetization Compliance

- **DevEx and platform math:** DevEx pays `$0.0038` per earned Robux with a `30,000` earned-Robux minimum cashout (`~$114`, capped at one request per calendar month). After Roblox's `30%` marketplace cut before DevEx, net developer take-home is roughly a quarter of gross player spend. Solidly monetized games typically earn about `3–8` Robux per visit. Remember local self-employment tax obligations apply regardless of US tax forms.
- **Median-first modeling:** Always forecast the **median** monthly outcome first (with explicit conversion rate, ARPPU, and the visits/CCU required to clear the `30,000`-Robux floor), followed by P90 and outlier scenarios. Score concepts low if the median case cannot clear `$114` within three months.
- **Mandatory anti-gambling rules:**
  - **Never sell paid random outcomes** (no paid crates, eggs, or spins). Starting June 2026, paid random items trigger a minimum PEGI 16 rating and face strict gambling enforcement in Belgium, the Netherlands, and EU consumer rules—devastating for core Roblox age bands.
  - **Keep random rolls free** and sell deterministic upgrades instead. Proven genre performers in descending order: luck multiplier gamepass, auto-roll gamepass, consumable luck potions, inventory/storage expansion, and cosmetics.
  - **Global odds disclosure:** Display exact numerical probabilities for every possible outcome summing to `100%` before any related purchase.

### Solo Scope Realism and Anti-Treadmill Checks

Assume every solo schedule underestimates real work by ~`40%`, especially alongside school, work, or freelance interruptions.

- **Avoid weekly content life support:** Score below `5` any concept that dies within six weeks without weekly hand-authored updates. Prefer a **finite front-loaded index** (`~120–200` entries, `15–30` hours to complete) paired with an infinite rebirth loop so weekly updates act as growth upside rather than survival.
- **Custom 3D asset ceiling:** Count unique custom models upfront. Requiring more than `~30` bespoke models fails solo scope; design systems where color variants, scale adjustments, and particle-tint swaps multiply a compact base set into a rich catalog.
- **Underestimated schedule sinks:** Verify the build plan explicitly budgets for rare-pull VFX polish (the main marketing clip), dupe-resistant inventory serialization, an index UI that handles hundreds of entries cleanly, and session-locked persistence (**ProfileStore** rather than raw DataStore or legacy DataStore2).
- **Theme-swappable architecture:** Reward data-driven codebases where launching a new theme only requires swapping config tables (`shared/config/`) instead of rewriting core game services.

## Steam-to-Roblox Screening and Loop Archetypes

### Seven-Filter Steam-to-Roblox Screening (Round 0 Sourcing)

When generating Round 0 candidates without a fixed theme, screen fast-rising PC titles—monitoring live SteamDB trending charts, Steam top sellers, and Steam Next Fest free-demo spikes—and cross-check Roblox search results for active copies and player counts. Adapt **mechanics only** with an original title, original characters, and original art (never copy names, art, or assets). Record the exact check date because trends shift weekly, and require a candidate to pass all seven filters:

1. **Fresh momentum:** Released on Steam within roughly three weeks, surging via a viral free demo, or launching within two weeks with strong wishlist/community hype.
2. **Proven player demand:** Visible on Steam trending or top-seller charts, `20,000+` peak concurrent players, or clear short-form video traction.
3. **Open Roblox niche:** No existing Roblox adaptation above roughly `2,000` concurrent players and fewer than `5` competing copies.
4. **Instant clip readability:** One primary player action that a viewer understands within a 12-second muted video clip.
5. **Roblox platform fit:** Naturally supports a multiplayer server, short repeatable sessions, and an upgrade or rarity-driven collection loop on mobile.
6. **Rapid solo buildability:** Reachable as a playable vertical slice in roughly `5` days of AI-assisted solo work; reject realistic shooters, complex vehicle sims, and sprawling open worlds.
7. **Kid-safe compliance:** Zero gore, NSFW themes, or real-money gambling mechanics.

Before writing a design spec, research the reference title's full core loop, progression pacing, and what players praise or criticize in reviews—then reject the first spec draft if it drifts into generic simulator boilerplate instead of capturing why the source mechanics feel compelling.

### Eight Repeatable Roblox Loop Archetypes

Use these proven structural patterns when brainstorming original themes before running the seven-filter gate and five-round adversarial debate:

1. **Single-building management sim:** Customers arrive at one upgradable venue, request an action or product, pay currency, and fund faster/higher-tier stations.
2. **Collect plus global mutation weather:** Grow, catch, or craft collectibles paired with server-wide timed weather events that mutate items into rare variants.
3. **Growing autonomous workforce:** Recruit helpers that harvest, haul, or produce while leveling up and evolving visually into higher tiers.
4. **Day-build, night-defense co-op:** Prepare structures and upgrades during a calm daytime window, then survive escalating enemy waves together at night.
5. **District-by-district restoration:** Begin in a ruined space and rebuild zone after zone, with each rebirth unlocking a new area to restore.
6. **Craft-and-sell market stall:** Craft items, set display inventory or prices, serve NPC shoppers, and reinvest into a larger storefront.
7. **Light-physics co-op delivery:** Transport fragile cargo across comedic obstacle layouts together while keeping ragdoll physics light enough to stay playable on mobile.
8. **Excavate-and-display museum curator:** Dig up, clean, and showcase finds sorted by rarity so visiting NPCs donate scaled by total collection value.

### High-Leverage V2 Post-Launch Retention Pillars

Once the core vertical slice is live, prioritize three expansion systems that extend mid-game and late-game retention without requiring constant hand-authored story content:

- **Rebirth-unlocked customizable land with Build Mode:** Tie rebirth milestones to opening new playable plots that players arrange freely, combining fresh space with personal layout ownership.
- **Server-wide mutation weather and multi-tier collection book:** Pair shared server events with rare visual mutations (`~9` rarity tiers) tracked in a persistent index so players always have an open-ended chase goal.
- **Worker levels, evolutions, and specialized roles:** Add progression depth to recruited helpers so players have rewarding mid-game upgrades bridging early unlocks and late-game rebirths.
