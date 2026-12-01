---
name: roblox-project-planning
description: Scope, estimate, roadmap, and ship Roblox games for solo developers and small teams, reskin an existing codebase into a new universe, or execute high-risk production refactors (strangler migrations, place-size cleanup, fast-join deferred loading, phone UI overhauls). Use when planning a Roblox project, writing a 30-day launch plan, sizing capacity and milestones, controlling scope creep, reskinning a template, auditing place instance counts, optimizing ReplicatedStorage join time, or running a mobile UI overhaul.
---

# Roblox Project Planning

Turn a Roblox game idea or refactor into countable content units, checkable phase gates, realistic capacity math, and measurable Studio verification.

## When to use

- Planning a new Roblox experience, defining core loops, content units, per-zone budgets, and place architecture.
- Building a Now/Next/Later roadmap, PERT three-point milestone schedule, solo 30-day launch plan, or small-team capacity budget.
- Reskinning a proven Roblox codebase into a brand-new universe without leaking template IDs, DataStores, or animation permissions.
- Running production migrations (strangler-fig system replacement), weekly place-size cleanups, join-time / deferred-loading optimizations, or phone UI overhauls.

## Rules

- **Count content and gate style before volume.** Turn scope into an explicit unit count (e.g., zones, enemies, weapons) and approve one finished style unit and vertical slice before scaling production.
- **Express pacing in player minutes, not studs or HP.** Derive zone lengths, enemy HP, and upgrade costs from target play times so economy adjustments do not force map rebuilds.
- **Plan with productive hours and visible buffers.** Apply a team focus factor (`0.3–0.7`), add `30–50%` for integration/testing, and keep a `20–30%` milestone buffer plus a `10%` change budget and pre-written kill list.
- **Protect non-negotiables.** Never cut data safety, `ProcessReceipt` idempotency, server remote validation, phone layouts, or the Content Maturity questionnaire.
- **Build alongside, swap reversibly, delete last.** Migrate legacy systems zone-by-zone behind flags, verify unreferenced assets before deletion, and never store backup folders inside the place.
- **Measure in Studio before and after.** Treat `ReplicatedStorage` instance count, script `Source` length (`< 200,000` chars), zone budgets, and off-screen phone layout checks as numeric gates.

## Workflow

1. **Define loops, content units, and architecture.** Write the 30-second, 5-minute, and session loops, define one countable content unit, pick single-place vs multi-place vs streaming + deferred loading, and set per-zone instance/emitter/light/triangle budgets.
2. **Audit the current place numerically.** Run `execute_luau` to count instances per service and top folders (`ReplicatedStorage` separately from `ServerStorage`), flag scripts approaching `150,000`–`200,000` chars, and inspect existing architecture via `script_read`.
3. **Size capacity and lock phase gates.** Compute weekly productive hours, estimate deliverables with three-point `(O + 4M + P) / 6` ranges, assign checkable exit criteria for Prototype -> Vertical Slice -> Alpha -> Closed Beta -> Soft Launch -> Launch, and schedule Roblox platform readiness items early.
4. **Execute high-risk refactors behind flags.** For system rewrites, claim zones via workspace attributes only after `pcall(init)` succeeds and preserve legacy reward/FX side effects. For template reskins, isolate a new universe, DataStore names, products, and group-owned assets before touching art.
5. **Optimize join time and phone layouts.** Move non-essential kits to `ServerStorage` with deferred loading and `DescendantCount` checks, instrument `ReplicatedFirst` join telemetry, and test phone arrangements (`W x 430`) off-screen via `execute_luau` plus visual checks with `start_stop_play`, `screen_capture`, and `video_capture`.
6. **Verify gates and log decisions.** Edit config/modules with `multi_edit`, re-run budget, reference-proof, and phone layout scripts via `execute_luau`, check prototype assets created via `generate_mesh`, `generate_texture`, `generate_material`, `search_asset`, `insert_asset`, or `upload_image`, and record owner decisions verbatim.

## References

- Content unit counting, phase gates, pacing targets, budgets, and place architecture: notes title="Roblox Project Planning reference" section="Scoping Content Units Phase Gates and Place Architecture"
- Focus-factor capacity, team shapes, decision rights, Now/Next/Later roadmaps, PERT estimates, and scope control: notes title="Roblox Project Planning reference" section="Capacity Roadmaps Milestones and Scope Control"
- Solo 30-day week-by-week launch plan, cut list, and blast-radius template reskin checklist: notes title="Roblox Project Planning reference" section="Solo 30-Day Launch Plan and Template Reskins"
- Strangler-fig enemy roster migration, tuning math, deletion policy, and weekly place-size audits: notes title="Roblox Project Planning reference" section="Production Case Studies - Strangler Migrations and Place Size"
- Join-time telemetry, ServerStorage deferred-asset loading, streaming checks, and automated phone UI overhaul: notes title="Roblox Project Planning reference" section="Production Case Studies - Fast Join Deferred Loading and Phone UI"
