---
name: roblox-concept-debate
description: Run an adversarial multi-agent Roblox game concept debate to score candidate ideas across retention, market timing, solo scope realism, and monetization compliance, red-team the top two, and issue a binding SHIP or KILL verdict. Use when choosing a Roblox game idea, validating market moats, auditing June 2026 RFY discovery retention, modeling realistic DevEx revenue without paid randomness, or scoping a solo-buildable Roblox project.
---

# Roblox Concept Debate

Stress-test Roblox game concepts through a structured five-round adversarial review so weak, saturated, unshippable, or policy-risky ideas get killed before writing game code.

## When to use

- Picking a new Roblox game concept from scratch or evaluating a user-supplied theme before starting development.
- Checking whether a genre has an open competitive niche versus an entrenched sunk-progression incumbent.
- Auditing retention hooks for Roblox's Recommended For You (RFY) algorithm, realistic median DevEx revenue, paid-randomness compliance, and solo scope limits.
- Producing a binding `SHIP` or `KILL` decision document (`docs/VERDICT.md`) before opening an implementation session.

## Rules

- **Separate scoring from consensus.** Score candidates independently across four weighted axes: retention `30%`, market timing `25%`, scope realism `25%`, and revenue ceiling `20%`. Reject flat `7–8` clusters and require dated evidence or explicit math for every score.
- **No compromise merges.** Pick one defended candidate or issue `KILL` and return to candidate generation. Never blend two concepts into an untested hybrid.
- **Zero tolerance on IP infringement and paid randomness.** Any concept relying on third-party IP (anime, memes, licensed characters) scores `0` on market viability. Paid crates, eggs, or spins are forbidden; keep random rolls free and monetize deterministic upgrades with full upfront odds disclosure summing to `100%`.
- **Lead with median economics and realistic scope.** Anchor revenue on the median outcome first (not outliers) and verify whether the concept clears the `30,000` earned-Robux DevEx cashout floor. Pad solo schedules by `+40%`, cap custom 3D assets around `30` base models, and mandate session-locked persistence (`ProfileStore`).
- **Concessions stick and counter-arguments are mandatory.** Once a reviewer concedes a red-team point, its lowered score is permanent. Every `SHIP` verdict must state the strongest argument against itself and justify overriding it.
- **Stop after the verdict.** Write `docs/VERDICT.md` and end the design session; start implementation in a clean session so design criteria do not erode during coding.

## Workflow

1. **Generate or normalize candidates (Round 0).** If no theme is provided, draft five candidates that pass the four-part theme filter (no incumbent over `5,000` CCU, single-glance thumbnail clarity, visible rarity escalation, original IP). Define each candidate's core verb, niche opening, and 12-second silent clip moment.
2. **Audit live constraints and existing assets.** Check current Roblox policy, DevEx, and discovery documentation with `http_get` (and live chart trackers for timestamped CCU data). If scoping against an existing Studio place, inspect current models, scripts, and data modules via `search_game_tree`, `script_search`, `script_read`, and `execute_luau` to count real custom-asset load and confirm session-locked DataStore architecture.
3. **Run independent four-axis scoring (Round 1).** Evaluate all candidates separately on market timing/moats, RFY retention (`Day 1`, `Day 2–7`, `Day 8–28`, co-play), median DevEx revenue/compliance, and solo build scope. Require each pass to name the top objection to the leader and one falsifiable fact that would shift its score.
4. **Red-team the top two only (Round 2).** Attack only the top two candidates from a pure downside perspective: identify the single most probable failure mode, cite Roblox base rates, describe the 30-day post-failure state, propose the highest-leverage fix, and classify each as `FATAL`, `SURVIVABLE WITH CHANGES`, or `NO FATAL FLAW FOUND`.
5. **Force concede-or-rebut responses (Round 3).** Send red-team findings back to the market and scope passes. Require either an explicit score reduction (permanent) or a checkable counter-fact; reject vague dismissals.
6. **Issue the binding verdict (Round 4).** Apply the `30 / 25 / 25 / 20` weights, choose `SHIP <concept>` or `KILL FIELD`, and write `docs/VERDICT.md` with weighted scores, core loop, rarity odds summing to `1.0`, 12-second clip spec, strongest counter-argument + override rationale, kill-switch metrics, and first-commit scope. When a shipped concept later enters vertical-slice validation in Studio, verify clip-moment visuals and prototype assets using `generate_mesh`, `generate_texture`, `generate_material`, `search_asset`, `insert_asset`, `multi_edit`, `start_stop_play`, `screen_capture`, and `video_capture`.

## References

- Five-round protocol, weights, concession rules, and `docs/VERDICT.md` template: notes title="Roblox Concept Debate reference" section="Adversarial Concept Debate Protocol"
- Live market timing, sunk-progression moats, theme filters, and red-team failure audit: notes title="Roblox Concept Debate reference" section="Market Timing Moats and Red-Team Failure Audit"
- June 2026 RFY retention targets, DevEx revenue compliance, and solo scope auditing: notes title="Roblox Concept Debate reference" section="Retention Algorithm Revenue Compliance and Solo Scope"
- Steam-to-Roblox Screening and Loop Archetypes: notes title="Roblox Concept Debate reference" section="Steam-to-Roblox Screening and Loop Archetypes"
