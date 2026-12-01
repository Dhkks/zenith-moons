---
name: roblox-team-workflows
description: Coordinate Roblox development teams safely across Team Create, Git/Rojo, multi-place packages, Luau code review, onboarding documentation, live releases, incident response, and disaster recovery. Use when setting up Team Create permissions or drafts, claiming map areas, reviewing Luau pull requests, onboarding new Roblox devs, managing packages across multiple places, running a pre-release check, responding to a live SEV1/SEV2 incident, rolling back saves or places, or writing a disaster recovery plan.
---

# Roblox Team Workflows

Keep multi-developer Roblox places safe from accidental overwrites, coordinate packages across places, catch Luau bugs in risk order, and recover cleanly from live incidents.

## When to use

- Organizing team roles, path-based ownership maps, workstream contracts, and Team Create access (including contractor sandboxes and Live Scripting vs Drafts).
- Reviewing Luau diffs or Studio scripts in risk order, setting up StyLua/Selene/luau-lsp gates, writing onboarding docs, ADRs, or generated remote/module indexes.
- Managing `PackageLink` assets across multi-place experiences, checking cross-place drift, or migrating packages after an owner leaves.
- Running a pre-release checklist, deploying kill switches and graceful server restarts, handling a SEV1/SEV2 live incident, writing a blameless post-mortem, or drilling disaster recovery.

## Rules

- **Group-own every team game and isolate sandboxes as separate experiences.** Permissions attach to an experience (universe), not a single place; contractors and testers need separate experiences, and Asset Privacy experience grants are permanent.
- **Never use Studio Undo in a shared place; disable Team Create before Version History restores.** Protect in-progress folders with expiring `ClaimedBy`/`ClaimUntil` attributes checked by tools, and keep backups off-place.
- **Review Luau in risk order, not top to bottom.** Check trust boundaries (`unknown` remote args), persistence/yields, lifecycle cleanup, casts, contracts, then readability. Always ask "what if this grant runs twice?"
- **Separate the four project documents.** Keep a short in-place Project Map, an append-only Changelog (with request quote, paths, honest verification label, and revert), a verbatim Decisions Log, and dated/generated Systems Notes.
- **Contain live incidents before diagnosing.** Any DataStore or Robux issue starts at `SEV1`: flip kill switches, put saves in read-only mode, or roll back before hunting the bug.
- **Remember packages do not auto-deploy live.** Every package update still requires Update All, publishing each affected place, and restarting outdated servers.

## Workflow

1. **Establish ownership and Team Create rules.** Put the experience in a Group, assign path-based `Owner` / `Claims` attributes, agree on Live Scripting vs Drafts as a whole team, and lock `Publish experiences` to two leads.
2. **Enforce pre-review and onboarding hygiene.** Read modules with `script_read`, keep diffs under `~400` lines, run automated checks (StyLua, Selene, `luau-lsp`, tests), apply fixes with `multi_edit`, and generate the `ReplicatedStorage` remote + module-header index via `execute_luau`.
3. **Audit multi-place packages and assets.** Run the `PackageLink` JSON manifest check via `execute_luau` in each place before multi-place releases, maintain Dev/Stable package pairs, verify restricted asset permissions per universe, and test visually with `start_stop_play` and `screen_capture` on a canary/test place.
4. **Run the pre-release gate before publishing.** Use `execute_luau` to verify zero live `TEST_FLAGS`, zero `RegisterKeyframeSequence` calls, real non-zero product/pass IDs, script lengths `< 200,000`, and group-owned animations, then publish and schedule Creator Hub **Restart only outdated servers** (`1–60` min delay) for schema/remote changes.
5. **Respond to live incidents and drill DR.** Classify SEV1–SEV4 within 5 minutes, contain via `LiveFlags` / read-only saves / rollback, inspect hourly `DataStore:GetVersionAtTimeAsync` snapshots within 30 days before writing restores, post player updates every `30–60` minutes, write a blameless post-mortem with prevent/detect/mitigate owners, and run quarterly off-Roblox restore drills.

## References

- Team roles, path ownership, workstream contracts, Team Create permissions, drafts, and expiring area claims: notes title="Roblox Team Workflows reference" section="Team Roles Ownership Claims and Team Create Protocols"
- Risk-ordered Luau code review, 8 Luau smells, four-document system, onboarding, ADRs, and generated remote/module index: notes title="Roblox Team Workflows reference" section="Luau Code Review and Documentation Onboarding"
- Three sharing layers, Asset Privacy rules, dev/stable packages, cross-place drift manifest, and departing-owner migration: notes title="Roblox Team Workflows reference" section="Packages and Shared Assets Across Multi-Place Games"
- Pre-release checks, kill switches, versioned stores, SEV1–SEV4 incident runbook, DataStore restores, post-mortems, and disaster recovery: notes title="Roblox Team Workflows reference" section="Releases Live Incidents Rollbacks and Disaster Recovery"
