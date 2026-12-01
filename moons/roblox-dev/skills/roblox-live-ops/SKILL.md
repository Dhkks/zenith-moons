---
name: roblox-live-ops
description: Plan and operate Roblox live ops—2026 publishing and Kids/Select audience gates, version-skew safe updates and bleed-off server restarts, Experience Events, UTC event calendars, Experience Notifications, codes, Battle Pass / Season Pass architecture, Feature Flags with sticky percentage rollouts and kill switches, lazy seasonal economy resets, and config-driven in-game Patch Notes / incident banners. Use when shipping updates, scheduling events, building a battle pass, adding feature flags, planning a seasonal wipe, or writing patch notes.
---

# Roblox Live Ops

Ship updates, events, battle passes, feature rollouts, seasonal resets, and player communications on Roblox without version-skew corruption, missed deadlines, broken receipts, or trust-destroying surprises.

## When to use

- Navigating 2026 publishing gates (age checks, 2SV, Kids/Select evaluation, soft launch) and safe multi-version server restarts.
- Building UTC-derived event calendars, Experience Events, 60-character update announcements, Experience Notifications, and expiring redemption codes.
- Designing and coding a completable Battle Pass / Season Pass with retroactive mid-season upgrades and lazy season finalization.
- Implementing sticky percentage feature flags (`minBuild` + allowlist + per-flag salt), staged rollouts, and incident kill switches.
- Running lazy seasonal economy resets, ranked soft resets, or currency conversions while preserving paid value.
- Building a config-driven in-game What's New panel, writing honest nerf notes, or deploying live incident banners.

## Rules

- **Preserve unknown save fields across versions.** Old and new servers run simultaneously after a publish; preserving unknown fields prevents data loss without forcing immediate full restarts. Clear all Studio test switches before publishing.
- **Drive every schedule, rotation, and countdown from UTC server time.** Never use client clocks or server uptime. Store calendars, flags, and patch notes as validated JSON in `ConfigService` (keeping previous valid config on parse/validation errors) and sync client countdowns with `workspace:GetServerTimeNow()`.
- **Honor every boundary receipt.** Never return `NotProcessedYet` forever because a season or event ended—grant to the ended season and auto-claim, or disable the buy button 10 minutes before close.
- **Give every feature flag a safe default and `minBuild`.** Release flags default **off**; kill switches default **on** and apply immediately. Hash `flagName:userId` for sticky per-flag rollouts, send clients evaluated booleans only (never raw flag configs), and use expand-and-contract migrations for data shape changes.
- **Never wipe paid value, receipts, or settings.** Split profiles into `Permanent` and `Season` from day one, run seasonal rollovers lazily on profile load (idempotent on `seasonId`, guarded against rolling early), use a new `OrderedDataStore` per season, and announce resets 3–4 weeks ahead.
- **Make the in-game What's New panel canonical.** Under-13 players cannot receive Experience Notifications and external links are banned in-game. Show What's New once per integer version (skipping brand-new players), list nerfs with exact numbers and reasons, and keep a config-driven `< 120`-char incident banner ready.

## Workflow

1. **Inspect existing config, save, and live-ops modules.** Use `script_read` to check `ConfigService` wrappers, profile schemas, `ProcessReceipt`, and UI panels.
2. **Implement server-authoritative live-ops services.** Use `multi_edit` to add validated `Calendar`, `SeasonService`, `Flags`, `SeasonRollover`, and `WhatsNew` modules under `ServerScriptService`, plus shared UTC `Schedule` / `SeasonTypes` in `ReplicatedStorage`.
3. **Validate configs and boundary logic.** Use `execute_luau` to run `Calendar.validate` against staged JSON, test `Flags.bucket` uniformity, and simulate season-end rollover and boundary receipt grants.
4. **Playtest UI and rollout states.** Use `start_stop_play` and `screen_capture` with `ConfigService:SetTestingValue` to verify What's New dismissal, incident banners, kill-switch fallback messages, and battle pass claim states.

## References

- 2026 publishing gates, Kids/Select evaluation, version skew, and bleed-off restarts: notes title="Roblox Live Ops reference" section="Publishing Audiences Version Skew and Server Restarts"
- Experience Events, 60-char announcements, `ExperienceNotificationService`, validated `Calendar` JSON, and codes: notes title="Roblox Live Ops reference" section="Event Calendars UTC Schedules Notifications and Codes"
- Battle pass XP budget math, free/premium split, `SeasonService`, and boundary receipts: notes title="Roblox Live Ops reference" section="Battle Pass and Season Pass Architecture"
- 4 flag kinds, `Flags` sticky djb2 rollout + `minBuild`, staged rollout plan, and flag debt: notes title="Roblox Live Ops reference" section="Feature Flags Staged Rollouts and Kill Switches"
- Reset ladder, `Permanent`/`Season` split, lazy `SeasonRollover`, ranked soft-reset math, and compensation: notes title="Roblox Live Ops reference" section="Economy Resets Seasonal Wipes and Lazy Rollover"
- Channel limits, nerf/mistake notes, config-driven `WhatsNew`, and live incident banners: notes title="Roblox Live Ops reference" section="Patch Notes What's New Panel and Incident Comms"
