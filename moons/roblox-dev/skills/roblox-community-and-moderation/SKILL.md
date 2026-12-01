---
name: roblox-community-and-moderation
description: Build policy-compliant Roblox text chat, voice chat routing, in-game rule reporting, UGC moderation, studio group roles, Discord servers, and content creator partnerships. Use when customizing TextChatService or migrating to 2027 PlatformIntegratedChat, routing team/radio voice with AudioDeviceInput, building a player report or moderator panel, auditing Roblox group permissions, setting up a compliant Discord community, or preparing for a creator/influencer traffic surge.
---

# Roblox Community and Moderation

Implement child-safe, 2026/2027 policy-compliant communication, moderation, studio group governance, and community/creator workflows on Roblox.

## When to use

- Customizing `TextChatService` (proximity chat, `TextSource.CanSend` mutes, `TextChatCommand`, `TextChannelWindow`, system/NPC bubbles) and preparing for 2027 `PlatformIntegratedChat`.
- Enabling or routing voice chat (`VoiceChatService`, `AudioDeviceInput` team access lists, radio chains) while keeping gameplay fair for non-voice players.
- Building an in-game rule-report flow, moderating player-generated text/builds/avatars, reading the Safety Dashboard, or staffing and logging moderators.
- Designing Roblox Group role ladders, least-privilege permissions, server-side rank checks (`GroupService:GetRolesInGroupAsync`), and offboarding security.
- Running a compliant Discord server (no in-game links, 16+ page links, anti-scam/anti-raid) or partnering with video creators (Creator Rewards, hide-UI camera, surge prep, attribution).

## Rules

- **Roblox owns child safety; you own game rules.** Escalate child endangerment, grooming, harassment, or scams to Roblox Report Abuse immediately; never handle safety issues via volunteer moderator DMs.
- **Narrow communication only; never widen or log player text/voice.** Never transport player chat over `RemoteEvent`, never store raw chat or record voice, and design gameplay to work fully without text or voice chat.
- **Design for 2027 `PlatformIntegratedChat` now.** Do not build features that read `TextChatMessage.Text` or depend permanently on `PrefixText`; use `TextChatCommand` for commands and `TextChannelWindow` for custom UI.
- **Enforce all staff powers server-side with `GroupService:GetRolesInGroupAsync` and a live-config deny list.** Never use deprecated `GetRankInGroup`, never trust client rank UI, log every action, and restrict `Moderate experiences` to vetted 18+ adults.
- **Zero off-platform Discord links or incentives inside games.** Mirror all codes and patch notes on-platform, require adult moderation and paid-promotion disclosure for creator deals, and never grant creators admin powers or rigged luck.

## Workflow

1. **Audit communication and compliance surfaces.** Use `script_read` and `execute_luau` to check for forbidden custom chat remotes, deprecated `Player.Chatted` / `GetRankInGroup` calls, missing `TextService:FilterStringAsync` on UGC, or disallowed in-game Discord handles/links.
2. **Implement compliant `TextChatService` and `VoiceChatService` hooks.** Edit server/client modules with `multi_edit`: own each chat callback (`OnIncomingMessage`, `OnBubbleAdded`, `OnChatWindowAdded`) in one non-yielding module, wire proximity `ShouldDeliverCallback`, `TextSource.CanSend` mutes, `TextChatCommand` commands, and team `AudioDeviceInput:SetUserIdAccessList` (verifying `MaxPlayers <= 100` for voice).
3. **Wire server-side reporting, UGC safety, and `StaffRanks`.** Add category-only `ReportPlayer` (no free text, rate-limited, server-attached context, 30–90 day retention), server-checked/logged `ModAction` with a live-config deny list, and broadcast/per-user text filtering.
4. **Add creator filmability and attribution.** Implement `CollectionService`-tagged HUD hide toggle (`ToggleCreatorCam`) with a touch recovery button and server-side `CreatorCodeRedeemed` `AnalyticsService:LogCustomEvent` attribution, then test HUD hiding and chat/report UI via `start_stop_play`, `screen_capture`, and `video_capture`.
5. **Audit group roles and safety dashboards.** Configure the dedicated Owner account with 2SV, least-privilege role ladder, per-experience contractor permissions, `Place Copying` OFF, weekly Safety Dashboard & Activity History checks, and surge-readiness kill switches.

## References

- TextChatService object model, 2027 PlatformIntegratedChat migration, proximity delivery, mutes, commands, tags, and custom channels: notes title="Roblox Community and Moderation reference" section="TextChatService Customization and 2027 Platform-Integrated Chat"
- VoiceChatService eligibility, 100-player cap, AudioDeviceInput team/radio routing, exploit limits, and non-voice parity: notes title="Roblox Community and Moderation reference" section="Voice Chat Audio API Routing and Non-Voice Design"
- Safety Dashboard, category-only report flow, UGC filtering, escalation ladder, and server-checked moderator panels: notes title="Roblox Community and Moderation reference" section="Player Reports UGC Filtering and In-Game Moderation"
- Group vs user ownership, permission risk tiers, studio role ladder, StaffRanks with deny list, payouts, and offboarding: notes title="Roblox Community and Moderation reference" section="Studio Groups Roles Permissions and Security"
- 2026 Discord rules, server security/scam defenses, Creator Rewards Audience Expansion, creator camera, deals, and surge prep: notes title="Roblox Community and Moderation reference" section="Discord Servers and Content Creator Partnerships"
