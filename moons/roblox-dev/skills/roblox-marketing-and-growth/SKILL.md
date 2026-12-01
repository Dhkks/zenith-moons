---
name: roblox-marketing-and-growth
description: Grow and launch Roblox experiences using 2026 Recommended for You discovery signals, soft-launch and 2-week launch playbooks, weak-launch/empty-server rescue tactics, storefront icons/thumbnails/descriptions and semantic search, Freecam trailers and short-form video capture, child-safe ad and influencer disclosure rules, Ads Manager campaign math and LaunchData attribution, Roblox Communities and SocialService invites, update hype cycles, competitor teardowns, and ConfigService A/B testing. Use when launching or relaunching a game, running sponsored ads, capturing trailers/shorts, optimizing store pages/icons, growing a Community, analyzing competitors, or running A/B experiments.
---

# Roblox Marketing and Growth

Drive sustainable Roblox player acquisition and retention by aligning your launch, storefront, video capture, paid campaigns, on-platform Community, update cadence, and A/B experiments with how Recommended for You actually ranks games.

## When to use

- Planning a soft launch, first-two-weeks launch log, or rescuing a weak launch with empty servers and low CCU.
- Optimizing 16:9 thumbnails, 512x512 icons (small-size readability), semantic search descriptions, and localized store pages.
- Recording clean gameplay trailers or 9:16 short-form clips with Freecam, UI-hide toggles, and share-link attribution.
- Running Ads Manager campaigns, calculating CPP/ROAS on unique users, or tagging ad cohorts via whitelisted `LaunchData`.
- Setting up separate studio Groups vs fan Communities, `SocialService` invites, update hype countdowns, competitor stopwatch teardowns, or `ConfigService` A/B experiments.

## Rules

- **Growth on Roblox is organic retention made visible.** Recommended for You ranks on per-user averages from organic Recommended joins only (play-through rate, 0–60 s and 61–180 s bounce, D1/D2–7/D8–28 play days, playtime capped at 60 min/day, co-play days, spend days). Ads and off-platform traffic do not directly boost ranking.
- **Fix the first 60 seconds before buying traffic or adding content.** Measure phone join time, deliver a first reward under 60 s, gate all pop-ups away from minute 1, and consolidate places/shrink server size at low CCU.
- **Respect 2026 youth, link, and disclosure rules.** Ads are permitted to all users (April 2026)—keep creative child-safe, honest, and free of "free Robux" or false scarcity. Never put external handles/URLs in game text; social links are 16+ only. Paid creators must disclose clearly ("paid" / "#ad") spoken, on-screen, and via platform labels.
- **Whitelist `LaunchData` and separate plays from unique users.** `LaunchData` is player-controlled—whitelist tags to protect analytics cardinality and never grant valuable items from it. Always compute ad ROAS on unique users and wait 48 h for attribution lag.
- **Separate your studio Group from your fan Community.** Use non-deprecated `Player:IsInGroupAsync` and `GroupService:GetRolesInGroupAsync` on the server; never reward likes, favorites, or invite clicks (reward invites only after real play).
- **Enroll A/B experiments at exposure, not join.** Call `ConfigService:GetConfigForPlayerAsync(player)` + `GetValue` only when the player reaches the tested feature, run the full 14–60 day duration without peeking, and test bold changes at low DAU.

## Workflow

1. **Inspect storefront, onboarding, and growth wiring.** Use `script_read` to review `AcquisitionTag`, `SocialService` invite handlers, `GroupService` rank checks, `ConfigService` experiment wrappers, and countdown modules.
2. **Implement server-authoritative growth services.** Use `multi_edit` to add `AcquisitionTag`, `Experiments` (`ConfigService`), deterministic `Bucket`, `Countdown`, and `GroupService`/`SocialService` handlers under `ServerScriptService` and `ReplicatedStorage`.
3. **Run icon, capture, and media checks in Studio.** Use `execute_luau` to build the `IconSizeTest` grid (`150/100/64/48 px`) or toggle clean-capture UI hiding, then use `start_stop_play` with `screen_capture` and `video_capture` to record authentic footage and verify readability.
4. **Upload and validate creatives.** Use `upload_image` for approved custom thumbnails/icons, verify no narration/lyrics in video thumbnails (`3/month` cap), and log release dates on analytics charts.

## References

- RFY signals, 60-min cap, soft launch, 2-week launch plan, and rescuing empty servers: notes title="Roblox Marketing and Growth reference" section="Discovery Algorithm First-Play Bounce and Launch Plan"
- Icon/thumbnail specs, `IconSizeTest` harness, semantic search, Audience Expansion, and store templates: notes title="Roblox Marketing and Growth reference" section="Storefront Icons Thumbnails Descriptions and Search"
- Built-in Freecam, video thumbnail rules, 9:16 UI-hide capture, share links, and 2026 youth ad/disclosure rules: notes title="Roblox Marketing and Growth reference" section="Trailers Freecam Short-Form Video and Youth Ad Rules"
- Ads Manager objectives/lag, unique-user CPP/ROAS math, `AcquisitionTag`, and campaign patterns: notes title="Roblox Marketing and Growth reference" section="Sponsored Ads Campaign Math and Attribution"
- Studio Group vs fan Community, `IsInGroupAsync`/`GetRolesInGroupAsync`, `SocialService` invites, and update hype `Countdown`: notes title="Roblox Marketing and Growth reference" section="Communities Invites Co-Play and Update Hype Cycles"
- 3-tier competitor stopwatch teardown, `ConfigService` `Experiments`, `Bucket` split, and MDE/SRM math: notes title="Roblox Marketing and Growth reference" section="Competitor Teardowns and ConfigService A-B Testing"
