---
name: roblox-studio-business
description: Plan Roblox studio finances, DevEx cashouts, contractor statements of work, intake backdoor scanning, group payout cascades, revenue-share splits, commissions pricing, IP/licensing compliance, Creator Store USD selling, and developer portfolios. Use when calculating DevEx rates or team budgets, writing a contractor SOW or revenue-share agreement, scanning delivered .rbxm models for backdoors, allocating a points pool, pricing a Roblox commission, checking open-source Luau licenses, or auditing game IP.
---

# Roblox Studio Business

Manage the money, contracts, asset intake security, IP/licensing compliance, and hiring operations around a Roblox game or small studio. *(General operational information, not legal, tax, or financial advice; minors require parent/guardian involvement.)*

## When to use

- Calculating DevEx payouts (`0.0038` standard vs `0.0054` U.S. 18+ R15 vs `0.0035` legacy), cash-flow lag, studio runway, and Robux/USD monthly budgets.
- Hiring freelancers, drafting statements of work with numbered acceptance criteria and change orders, scanning delivered models for backdoors, and offboarding cleanly.
- Designing group revenue splits (accounting for Roblox's per-experience -> group payout cascade), vesting/exit clauses, CSV batch payouts, or deterministic points pools.
- Pricing Roblox commissions (fixed/hourly/retainer), writing minimal contracts, handling Roblox asset-upload ownership, or building a discipline-specific Roblox developer portfolio.
- Auditing third-party asset and Luau open-source licenses (MIT, Apache-2.0, MPL-2.0, GPL), using Roblox License Manager / Rights Manager, or selling plugins/models for USD on the Creator Store.

## Rules

- **Write revenue shares in Earned Robux, never USD.** Roblox sets and changes DevEx rates; group recurring payouts move Robux, and each member handles their own DevEx minimum (`30,000` Earned Robux) and taxes.
- **Pay contractors fixed; reserve shares for vested core team members.** Always model shares off revenue (not profit), compute effective percentages through the experience -> group cascade, and include vesting, contribution, and exit clauses.
- **Scan every delivered model in a scratch place before insertion.** Art deliveries must contain zero scripts; inspect any flagged `require(`, `loadstring`, `getfenv`, `HttpService`, or long single-line obfuscation before Play mode.
- **Upload all game assets to the owning group and keep a license log.** Never ship unlicensed ("no licence" on GitHub/DevForum), non-commercial (`CC BY-NC`), or unknown-license assets; keep MIT/Apache notices in vendored module headers.
- **Protect minors and keep records from month one.** Involve a parent or guardian for any under-18 contract, payout, or tax setup, keep communication in visible team channels, and maintain monthly revenue/payout/expense/license logs.

## Workflow

1. **Model revenue, DevEx, and studio runway.** Compute Earned Robux (70% creator share on passes/products), apply the realistic blended DevEx rate (checking for legacy pre-Sep-2025 balances), budget on 3-month averages, and verify 3 months of fixed-cost runway before hiring fixed commitments.
2. **Scope and contract external work.** Write numbered, checkable acceptance criteria (tri counts, texture caps, StyLua/Selene, test cases), includes/excludes, 2 revision rounds, review window, change-order rule, asset-upload ownership (source files or group upload), and paid 2–4 hour trial.
3. **Inspect incoming assets and code in Studio.** Load contractor `.rbxm` deliveries into `ServerStorage.Intake` in a **scratch place** (never the live place) and run the read-only intake scanner via `execute_luau`; read flagged scripts via `script_read`, check budgets/visuals via `screen_capture` (without pressing `start_stop_play` until code is reviewed), and audit license headers across `ReplicatedStorage` / `ServerScriptService`.
4. **Calculate splits and audit IP.** Use `execute_luau` to run the deterministic largest-remainder `allocate(pool, points)` calculator for multi-contributor pools, verify effective cascade shares, and inventory every `rbxassetid://` and third-party Luau library into the project license log (updating module headers with `multi_edit` where needed).
5. **Execute offboarding and quarterly reviews.** Same day an engagement ends: remove group/sandbox/repo/Discord access, re-upload any personal-account assets under the group, rotate secrets/API keys, update splits with prior notice, and review the studio risk register quarterly.

## References

- DevEx rates (0.0038 / 0.0054 / 0.0035), eligibility, cash flow, studio layers, monthly budget, runway, and risk register: notes title="Roblox Studio Business reference" section="DevEx Rates Eligibility Cash Flow and Studio Finance"
- Hiring decisions, paid trials, 8-step contractor lifecycle, numbered acceptance criteria, change orders, intake backdoor scanner, and offboarding: notes title="Roblox Studio Business reference" section="Hiring Contractors Statements of Work and Intake Security"
- Revenue-vs-profit share math, vesting/exit clauses, Roblox per-experience -> group payout cascade, CSV batch payouts, and points-pool allocator: notes title="Roblox Studio Business reference" section="Revenue Splits Group Payout Cascades and Points Pools"
- Commission pricing models, rate formulas, scope templates, minimal contracts, asset handover, minor safety, and developer portfolios: notes title="Roblox Studio Business reference" section="Commissions Pricing Contracts and Developer Portfolios"
- Copyright/trademarks, Creator Store USD selling rules, License Manager/Rights Manager, asset license log, and Oct 2026 Luau OSS license table: notes title="Roblox Studio Business reference" section="IP Copyright Licensing Creator Store and Open-Source Luau"
