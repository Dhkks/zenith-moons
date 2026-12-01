---
name: design-core-loops-and-onboarding
description: Design Roblox core loops, session arcs, first-time user experience (FTUE), genre-specific first five minutes, retention hooks (dailies, playtime gifts, offline vaults), feature flags, AnalyticsService telemetry, social multiplayer systems, and ethical player-trust guards. Use for core loop design, onboarding funnels, tutorial rewrites, D1/D7/D30 retention, friend boosts, trading safety, or pop-up discipline.
---

# Design Core Loops, Onboarding, Retention, and Trust

Structure Roblox experiences around a fast, rewarding core loop, frictionless first five minutes, honest return hooks, and positive-sum multiplayer systems that align with Roblox Discovery signals and platform policies.

## When to use

- Designing or auditing a game's micro/short/session/long loop hierarchy and session arc.
- Fixing high first-play bounce (`0–180 s`), writing a tutorial state machine, or instrumenting `AnalyticsService` funnels and economy telemetry.
- Adding daily rewards, playtime gifts, spin wheels, quest pools, offline vaults, or runtime feature flags.
- Designing friend boosts, shared kill credit, trading anti-scam rules, opt-in PvP, or `PolicyService` / purchase-offer compliance guards.

## Rules

- **Deliver the first verb and reward inside 30 seconds.** Cap loading screens (e.g., `12 s`, skip after `5 s`), spawn players facing the first target, and never block first control behind long unskippable cutscenes.
- **Optimize for Roblox Discovery signals, not raw AFK time.** Home Recommended ranking weighs play-through rate (PTR), low first-play bounce (`<60 s` and `61–180 s`), play days (`D1`, `D2–7`, `D8–28`), and playtime capped at `60 min/user/game/day` (Creator Rewards requires `>= 10 min` qualifying sessions).
- **Enforce one server-side pop-up gate.** Block automatic pop-ups and game-initiated purchase offers during onboarding (first `180 s` fallback), combat, recent death, open panels/cutscenes, or within `8 s` of another pop-up (`300 s` gap for purchase prompts).
- **Save and verify all retention and trust state on the server.** Compute daily resets with server `os.time()`, mark-save-pay atomically with session locking, check `PolicyService:GetPolicyInfoForPlayerAsync` (fail closed), and use `Player:IsFriendsWithAsync` (never deprecated `IsFriendsWith`).
- **Keep multiplayer positive-sum and chat-optional.** Pay full rewards to every contributor (`>= 10%` damage), give per-player loot, support chat-restricted players via emotes/pings, and filter all custom player text via `TextService:FilterStringAsync`.

## Workflow

1. **Audit current onboarding and UI flow.** Use `search_game_tree` and `script_read` to inspect spawn layout, loading screens, tutorial scripts, pop-up controllers, and `AnalyticsService` calls.
2. **Implement server state machines and telemetry.** Use `multi_edit` to add versioned `Onboarding` state, `LoopTelemetry` (`LogOnboardingFunnelStepEvent`, `LogEconomyEvent`, `LogProgressionCompleteEvent`), UTC-day retention timers, cached `FriendBoost`, and purchase/policy guards.
3. **Wire progressive HUD reveal and device tokens.** Bind client UI visibility to one replicated onboarding attribute and render device-aware prompts (`Keyboard`, `Touch`, `Gamepad`) via `UserInputService`.
4. **Playtest the first five minutes and edge cases.** Run `start_stop_play`, verify first-60-second pacing via `screen_capture` / `video_capture`, check reconnect mid-tutorial and skip paths, and confirm clean telemetry logs via `get_console_output` or `execute_luau`.

## References

- Core loop layers, Roblox Discovery signals, pop-up gate, and AnalyticsService telemetry: notes title="Design Core Loops and Onboarding reference" section="Core Loops Discovery Signals and Telemetry"
- First 60s/5m FTUE, progressive HUD reveal, onboarding state machine, and genre matrix: notes title="Design Core Loops and Onboarding reference" section="FTUE Onboarding and Genre First Five Minutes"
- Daily streaks with grace day, playtime gifts, quests, offline vaults, and feature flags: notes title="Design Core Loops and Onboarding reference" section="Retention Hooks Offline Vaults and Feature Flags"
- Social ladder, friend boosts, shared damage ledger, trading safety, and ethical purchase guards: notes title="Design Core Loops and Onboarding reference" section="Social Design Multiplayer and Ethical Trust"
- Tutorial Guidance Tools and Step Design Patterns: notes title="Design Core Loops and Onboarding reference" section="Tutorial Guidance Tools and Step Design Patterns"
- Tutorial Server Invariants and FTUE Audit Checklist: notes title="Design Core Loops and Onboarding reference" section="Tutorial Server Invariants and FTUE Audit Checklist"
