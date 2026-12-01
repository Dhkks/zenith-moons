---
title: Roblox Social and Commerce reference
---

<!-- tldr:start -->
Roblox platform growth, social, and monetization reference (Oct 2026): 28-day RFY, Creator Rewards, Roblox Plus, DevEx rates, experience subscription state machines and per-cycle ledgers, CommerceService physical goods, BadgeService achievement mirrors, Experience Notifications and Events, Friend Invites and referral mailboxes, Avatar Context Menus and block sync, and CaptureService photo mode.
<!-- tldr:end -->

## Discovery RFY Creator Rewards and Roblox Plus

- **Recommended For You (RFY, June–Aug 2026):** Measurement window expanded from `7` to **`28` days** (D1, D2–7, D8–28). Keeps playtime, play days, qualified sessions, intentional co-play days, spend days, and Robux spent; removed `qPTR`; added `PTR` and **first-play bounce rate**. Counts only organic Home RFY joins. Since **Oct 19, 2026**, a custom 16:9 thumbnail (ideally `1920x1080`, up to `5`) is mandatory for Home recommendations. Discovery metrics changed on Oct 12, 2026 (not like-for-like before/after). Experiments Early Harm Detection refreshes every `5 min`.
- **Creator Rewards (replaced Premium Payouts July 24, 2025; Creator Affiliate links deprecated July 2025):**
  - *Daily Engagement:* **`5` Robux/day** per Active Spender (`>= $9.99` qualifying spend in past `60 d`) playing `10+ min` in `24 h` if your game is among their **first `3`** launched that day.
  - *Audience Expansion:* **`35%`** of a new/reactivated user's first **`$100`** qualifying spend in `60 d` via Share Link (or first session direct/search) playing `10+ min` (requires `100+` avg DAU for `60 d`, ID-verified owner, 1 reward/user). Paid with a **`60`-day hold**.
- **Roblox Plus (replaced Premium Apr 30, 2026; 10% Premium Robux bonus ended May 30, 2026):** `$4.99/mo`; members get `10%` off in-game/avatar items (`20%` from month 3)—**Roblox funds the discount**, creator payout unchanged. Plus members join paid private servers free; Roblox pays creators up to **`100` Robux/subscriber/server** for top 5 paid private servers with `60+` cumulative min in `30 d`. Sign-up bonus: `250` Robux/mo × `3` months (`750` max) via `MarketplaceService:PromptRobloxSubscriptionPurchase(player)` (replaces deprecated `PromptPremiumPurchase`; `Player.HasRobloxSubscription` replaces `MembershipType`).
- **DevEx & Regional Pricing:** Never quote the stale `$0.0035`/Robux rate—standard DevEx rose to **`$0.0038`/Robux** (Sept 2025), and **US 18+** spend earns **`$0.0054`/Robux (`+42%`)** (June 8, 2026) in R15-compliant games (`Avatar Settings = R15 Only` + R15 animation packs). DevEx is requested by an individual (group revenue needs group payout first); transferred Plus Robux cannot be DevEx'd. Regional pricing is **ON by default for passes** (Mar 30, 2026; dev products opt-in)—always display live `GetProductInfoAsync` prices and rank donation boards by receipt `CurrencySpent`, never list price. Creator Store USD sales pay `100%` minus tax & processing (ID-verified).

## Subscriptions State Machine and Billing

`GetUserSubscriptionStatusAsync` returns `IsSubscribed` and `IsRenewing` (enough for access perks, not deliveries). Use server-only `GetUserSubscriptionDetailsAsync(player, subId)` (`SubscriptionState`: `NeverSubscribed`, `SubscribedWillRenew`, `SubscribedWillNotRenew`, `SubscribedRenewalPaymentPending`, `Expired`; `NextRenewTime`, `ExpireTime`, `ExpirationReason`: `ProductInactive`, `ProductDeleted`, `SubscriberCancelled`, `SubscriberRefunded`, `Lapsed`) and `GetUserSubscriptionPaymentHistoryAsync(player, subId)` (up to `1 year` of cycles, newest first: `CycleStartTime`, `CycleEndTime`, `PaymentStatus` = `Paid` | `Refunded`).

### Two-Gate Rule (Grace Period Safe)

- **Access gate (`IsSubscribed`):** Keep VIP areas, multipliers, and auras active during `SubscribedRenewalPaymentPending`. Never revoke on transient API error.
- **Delivery gate (confirmed `Paid` cycle containing `now`):** Grant monthly bundles, currency, or daily stipends **only** when `history[1].PaymentStatus == Enum.SubscriptionPaymentStatus.Paid` and `now >= cycleStart and now < cycleEnd`. Key idempotency on `CycleStartTime.UnixTimestamp` inside the session-locked profile, writing the marker before granting.
- **Refresh schedule:** On profile load, on `Players.UserSubscriptionStatusChanged`, `10 s` after `PromptSubscriptionPurchaseFinished(didTryPurchasing)` (never grant on prompt event), and every `15 min` for long sessions.

```lua
--!strict
-- Server: separate access vs paid-cycle delivery
local okS, status = pcall(MarketplaceService.GetUserSubscriptionStatusAsync, MarketplaceService, player, subId)
if okS then setAccess(player, subId, status.IsSubscribed == true) end
local okH, hist = pcall(MarketplaceService.GetUserSubscriptionPaymentHistoryAsync, MarketplaceService, player, subId)
if okH and type(hist) == "table" and hist[1] then
	local c = hist[1]; local now = os.time()
	if c.PaymentStatus == Enum.SubscriptionPaymentStatus.Paid and now >= c.CycleStartTime.UnixTimestamp and now < c.CycleEndTime.UnixTimestamp then
		if (data.lastCycleGranted[subId] or 0) < c.CycleStartTime.UnixTimestamp then
			data.lastCycleGranted[subId] = c.CycleStartTime.UnixTimestamp
			grantMonthlyBundle(player, data)
		end
	end
end
```

- **Economics & design:** Robux subs pay `70%`/mo (`~5`-day hold, min `49 R$`, price editable once per `60 d` with `30 d` notice for increases, non-refundable). Local-currency subs pay `70%` month 1 and **`100%`** month 2+ (`30`-day hold, fixed tiers, non-editable—delete/recreate). Design **orthogonal** add-ons (not Silver/Gold—users can hold all subs at once). When replacing a Game Pass, keep the pass check forever so legacy buyers keep perks.
- **UI & webhooks:** Check `PolicyService` `IsEligibleToPurchaseSubscription` server-side; render prices from client-only `GetSubscriptionProductInfoAsync` (`DisplayPrice .. DisplaySubscriptionPeriod`); add a "Manage subscription" button calling `PromptCancelSubscription`. Use webhooks (HTTPS POST, `2XX` within `5 s`, `5` retries, verify HMAC-SHA256 `roblox-signature` + `300 s` replay window, dedupe on `NotificationId`) for analytics/support only—never entitlement.

## Physical Commerce and Avatar Sales

### `CommerceService` Physical Goods

- **APIs:** `CommerceService:GetCommerceProductInfoAsync(id)` (numeric or `"COM-..."`, returns `IsForSale`, `Item = { Name, Description, IconImageAssetId, DisplayPrice, IsPurchasable }`, `Benefits`), `PromptCommerceProductPurchase(player, id)` (webview; client passes `LocalPlayer`), `PromptCommerceProductPurchaseFinished(player, id)` (**webview closed only—NOT purchase confirmation**). Never use legacy `PromptRealWorldCommerceBrowser` or `UserEligibleForRealWorldCommerceAsync`.
- **Eligibility & limits:** Max `500` commerce products/game, `100` on sale simultaneously (no two on-sale products sharing one Shopify item; up to `5` PDP accordions via `Roblox.pdp_info_` metafields). Buyers: **US-only**, **13+** (**18+ in Texas**)—check `PolicyService:GetPolicyInfoForPlayerAsync(player).IsEligibleToPurchaseCommerceProduct` server-side and hide the separate `$` merch tab from ineligible users. Creators: 18+, ID/email/2SV verified, Shopify holder.
- **Digital benefit bundles:** Require (`> 100k` 90d avg DAU AND `> 1M` Robux avg monthly earnings AND `>= 1` bundle sold/3 mo) OR `$50,000` annual ad spend. Bundled benefits cannot have been sold before, cannot be Robux/currency, and cannot be random.
- **Critical gotchas:**
  - Checkout webview **forces Android into portrait**—restore `playerGui.ScreenOrientation` inside `PromptCommerceProductPurchaseFinished`.
  - Editing Shopify price takes bundles off sale; deleting a Shopify item deletes linked commerce products; **groups owning commerce items cannot transfer ownership**.
  - Avatar-item benefits auto-grant and auto-revoke on refund (moderated items revoke after `7 d`). Dev-product benefits arrive via `ProcessReceipt` and are **NOT auto-revoked**—handle `CommerceProductOrderRefunded` webhooks (`2XX` in `5 s`, `5` retries, dedupe `NotificationId` and `order_id`).

### In-Experience Avatar Item Sales

- **Commission:** `30%` item creator + **`40%`** game owner (`30`-day escrow; upload fee `80 R$`, or `500 R$` with emissive mask, plus publishing advance). Enable **Allow Third Party Sales** for third-party UGC booths.
- **`AvatarEditorService`:** Client bridge to inventory/catalog; `AvatarEditorService:GetOutfitsAsync` lists outfits (requires permission flow) and `Players:GetHumanoidDescriptionFromOutfitIdAsync` loads one.

## Badges and Achievement Ledger

- **APIs & quotas (Oct 2026):** `BadgeService:AwardBadgeAsync(userId, badgeId)` (server-only, renamed from `AwardBadge`), `UserHasBadgeAsync(userId, badgeId)` (server: recent users only—offline users silently return `false`!), `CheckUserBadgesAsync` (max `10` IDs), `GetUserBadgesAsync` (max `100` IDs, returns `{ BadgeId, AwardedDate }`), `GetBadgeInfoAsync` (briefly cached; `IsEnabled`, `AwardCount`, `PastDayAwardCount`, `Rarity`). Suppress default client popup with `StarterGui:SetCore("BadgesNotificationsActive", false)`.
- **Limits:** `5` free badges per `24 h` (GMT) per game, then `100 R$` each; `512x512` icon cropped to a circle; Open Cloud legacy badge API `100` req/min/key. Rate limits: `AwardBadgeAsync`/`UserHasBadgeAsync` = **`50 + 35 * p / min`**; `Check`/`GetUserBadgesAsync` = **`10 + 5 * p / min` per server**.
- **Two-layer architecture:**
  1. **Saved Achievement Ledger (truth):** Record `{ earnedAt, tier, badge = "none" | "pending" | "confirmed" | "skipped" }` in the player's profile first.
  2. **Budgeted Badge Mirror (server worker):** Drain pending awards at `<= 80%` of server rate budget, check cached `GetBadgeInfoAsync().IsEnabled` (plus live config flag for time-limited event badges since `IsEnabled` stays cached on long-lived servers), call `AwardBadgeAsync`, and mark `"confirmed"`. On error/false, verify `UserHasBadgeAsync` -> `"confirmed"` else exponential backoff (`2^attempts`, cap `6`) and retry next join.
- **Rules:** Players can delete badges from their profile and re-earn them; creators **cannot revoke** badges. Never re-award `"confirmed"` entries (respects deletion). Backfill existing players with one batched `GetUserBadgesAsync` call per join. Watch `PastDayAwardCount` spikes on hard badges as an exploit signal.

## Experience Notifications and Events

### Three Re-Engagement Channels

1. **Personal Experience Notifications (`13+` only):** Requires `>= 100` visits. Create templates in Dashboard only (max `99` chars, `{parameters}`, `{experienceName}`; `int64Value` friend mentions silently drop unless friends AND friend opted into activity updates). Limit: **`1`/user/day/experience**; `launchData` max `200` bytes; analytics appear after `100` impressions.
   - Server Luau package (`OpenCloud.V2.UserNotification.createUserNotification`) requires no API key and nests `joinExperience`/`analyticsData` **inside `payload`**; external REST (`POST /cloud/v2/users/{userId}/notifications`, `4,000` req/s/key) puts `join_experience`/`analytics_data` at **top level**.
   - Client opt-in: check `ExperienceNotificationService:CanPromptOptInAsync()` in `pcall`, then call `PromptOptIn()` only after a delayed payoff (crop/egg/craft) with a 1-line custom context prompt—suppressed if `< 13`, already opted in, or prompted in past **`30` days** (`OptInPromptClosed` does not report acceptance).
2. **Update Announcements:** Dashboard broadcast, `60` chars, once per **`3` days**, reaches all opted-in players including `< 13`.
3. **Experience Events & RSVPs:** Up to `10` active/upcoming events, reaches all ages. Trending sort needs event started `<= 7 d` ago and `>= 1,000` RSVPs. Discover active IDs at runtime via `SocialService:GetUpcomingExperienceEventsAsync()` and prompt via `PromptRsvpToEventAsync(eventId)` (`Enum.RsvpStatus`); read `GetJoinData().GameJoinContext.EventId` on arrival.

### Offline Scheduling Queue

Never gate progression behind opt-in, and no ads or false urgency. Schedule delayed notifications in a MemoryStore `SortedMap("NotifyQueue_v1")` (1 key `u<userId>`, `sortKey = dueAt`, TTL clamped to `3,888,000 s` = `45 d`), poll with jitter (`15 + math.random() * 5`), claim a `120 s` lease via `UpdateAsync`, suppress if online in `HashMap("Presence_v1")` (`60 s` heartbeat / `120 s` TTL), send via `createUserNotification`, and `RemoveAsync`.

## Friend Invites Referrals and Share Links

### Four Invite Mechanisms

1. **In-game invite prompt:** Always check `SocialService:CanSendGameInviteAsync(player, recipientId?)` in `pcall`, then call `PromptGameInvite(player, ExperienceInviteOptions)` (`PromptMessage` silently omitted if it overflows UI; `InviteMessageId` must include `{experienceName}`; `LaunchData` max `200` chars). **`GameInvitePromptClosed` always passes an empty `recipientIds` array**—never reward on close.
2. **Friend Referral (invite modal link):** Works for non-friends, never expires, sets `GetJoinData().ReferredByPlayerId` (requires game live `>= 1 d`). Match code caps to the Dashboard Referral Rewards banner.
3. **Creator Hub Share Links:** Unlimited per game, feed Acquisition analytics, carry `LaunchData`.
4. **Generated Share Links (server-only):** `SocialService:PromptLinkSharingAsync(player, options)` (replaces deprecated `PromptLinkSharing`; `ExpirationSeconds` default `86,400 s`, `FallbackLinkId`, `PreviewTitle`/`Description`/`AssetId`, `LaunchData`; fires `SocialService.ShareSheetClosed`). Use `Player:GetFriendsWhoPlayedAsync()` to target lapsed friends.

### Late `GetJoinData()` and Offline Referral Mailbox

- **`GetJoinData()` arrives late:** Poll up to `10` times at `1 s` intervals instead of reading once in `PlayerAdded`:

```lua
--!strict
local function readJoinData(player: Player)
	for _ = 1, 10 do
		if player.Parent ~= Players then break end
		local jd = player:GetJoinData()
		if (jd.ReferredByPlayerId and jd.ReferredByPlayerId ~= 0) or (jd.LaunchData and jd.LaunchData ~= "") then return jd end
		task.wait(1)
	end
	return player:GetJoinData()
end
```

- **Untrusted `LaunchData`:** Use compact versioned verbs (`v1|zone|<key>`), whitelist server-side, never grant currency/items from it.
- **Offline Inviter Mailbox:** Reward only on **qualified arrival** (brand-new profile + e.g. `10` cumulative min or tutorial complete; never block low `AccountAge`, which hurts Audience Expansion). Use 2 DataStores: `ReferralClaims_v1[invitee_<id>]` (1-credit-ever idempotency) and `ReferralMailbox_v1[inbox_<inviterId>]` (append-only via `UpdateAsync` enforcing `LIFETIME_CAP`/`DAILY_CAP`), nudge live inviters via `MessagingService`, and mark applied in the inviter's session-locked profile.

## Avatar Context Menus Profiles and Blocks

### Avatar Context Menu (ACM) and Inspect Menu

- **ACM (off by default, client-only):** Toggle with `StarterGui:SetCore("AvatarContextMenuEnabled", bool)`, close via `SetCore("AvatarContextMenuTarget", nil)`, add/remove `Enum.AvatarContextMenuOption.{Friend, Chat, InspectMenu, Emote}` or `{"Label", bindableEvent}` via `"AddAvatarContextMenuOption"`/`"RemoveAvatarContextMenuOption"`, and theme via `"AvatarContextMenuTheme"`.
  - Disable ACM in combat/shooter/obby zones (clicks collide with attacks); toggle per zone and clear `AvatarContextMenuTarget = nil` on exit. Because ACM cannot update while open, the server must re-verify zone, distance, and cooldown when the option fires.
- **Inspect Menu (on by default):** Earns **`40%`** game-owner commission on avatar items. Default shows Roblox profile avatar—use `GuiService:InspectPlayerFromHumanoidDescription(hum:GetAppliedDescription(), name)` for custom-outfit games, or `GuiService:SetInspectMenuEnabled(false)` for creature games (`CloseInspectMenu()` to dismiss).

### CoreGui Startup Backoff, Profiles, and Block Sync

- **Retry `SetCore`/`GetCore`:** CoreGui scripts register asynchronously; wrap `StarterGui:SetCore` and `GetCore` (especially `"GetBlockedUserIds"`) in `pcall` with exponential backoff or retry loop (`20 × 0.5 s`).
- **Bidirectional silent block sync:** `GetCore("GetBlockedUserIds")` and `"PlayerBlockedEvent"`/`"PlayerUnblockedEvent"` (`BindableEvent`s) are **client-only**. Sync the initial list and live updates to the server (cap `MAX_BLOCKS = 500`, validate positive ints), check **both directions** (`eitherBlocked(a, b)`), and drop trade/party/duel requests **silently** so the sender never learns they are blocked.
- **Profile APIs & privacy:** `Players:GetUserThumbnailAsync(userId, type, size)` (returns URL + `isReady`), `Player:IsFriendsWithAsync` (cached), `GetFriendsOnlineAsync` (`30 s` cache), `Players:GetFriendsAsync(userId)` (`FriendPages`), `Players:GetProfileConfigurationFromUserIdAsync(userId)` (server-only, throttled). Always display `DisplayName` + `@Username`, filter player bios with `TextService`, and never expose account age, country, other games played, or non-friend online status.

## Photo Mode and CaptureService

All `CaptureService` APIs are **client-only**—the server never receives the captured image.

- **APIs:** `CaptureService:CaptureScreenshot(onCaptureReady)` (returns temporary `contentId` for `ImageLabel`), `PromptSaveCapturesToGallery(captures, cb)`, `PromptShareCapture(capture, launchData, onAccepted, onDenied)`, `CaptureService.CaptureBegan` / `CaptureEnded` (also fire for built-in Roblox menu captures), and `CaptureService.UserCaptureSaved`.
- **Clean capture flow:** Hide photo toolbar and wait `1` frame via `RunService.RenderStepped:Wait()` before calling `CaptureScreenshot` so UI buttons do not appear in the shot. Always hide HUD, chat bubbles, and nametags on `CaptureBegan` and restore on `CaptureEnded`:

```lua
--!strict
toolbar.Enabled = false
RunService.RenderStepped:Wait()
CaptureService:CaptureScreenshot(function(contentId: string)
	toolbar.Enabled = true
	preview.Image = contentId
	preview.Visible = true
end)
CaptureService.CaptureBegan:Connect(function() setHudVisible(false) end)
CaptureService.CaptureEnded:Connect(function() setHudVisible(true) end)
```

- **Leashed free camera:** Bind `CameraType = Scriptable` at `Enum.RenderPriority.Camera.Value + 1`, leash distance to **`30–60` studs** around the character (prevents `StreamingEnabled` holes and wall/scouting exploits), run spherecast collision against walls/terrain, and attach watchdog cleanup on exit, death, respawn, teleport, or character removal.
- **Local staging & compliance:** Parent filters (`ColorCorrectionEffect`, `BloomEffect`, `DepthOfFieldEffect`) to `Lighting` client-only, freeze local animations (`AnimationTrack:AdjustSpeed(0)`) or particles (`ParticleEmitter.TimeScale = 0`), hide other players via `LocalTransparencyModifier`, and clean up on exit. Never auto-prompt save/share, never re-prompt after denial, never reward saves/shares with currency (policy risk), and validate `launchData` (`photo:<zoneId>`) against a server whitelist on `Player:GetJoinData()`.

## Sponsored Ads UGC Boundaries and Marketplace Rules

### `Sponsored Ads` Campaign Rules

- Sponsored Ads are billed in **ad credits** and **Robux**; ad credits are excluded from Roblox Plus discounts, and Ads Manager access/billing requires eligible account age.
- **Irreversible credit conversion:** Converting Robux into ad credits is **permanent**, credits can only be spent inside Ads Manager, and Robux earned at the **US 18+ rate converts first**.
- **Separate retention cohorts by traffic source:** Players acquired from Sponsored Ads, short-form viral videos, and organic Home recommendations retain and monetize very differently—always segment retention and A/B test funnels by acquisition source.

### `UGC` vs In-Game Gameplay Gear

- **Gameplay gear is not UGC:** Weapons, armor, cosmetics, and tools that exist only inside your experience are ordinary game assets—they do **not** require UGC Marketplace specifications, upload fees, or Marketplace bundle validation.
- **Marketplace UGC limits:** Standard `MeshPart` imports cap at `20,000` triangles, while UGC avatar items carry stricter Marketplace budgets and rules.
- **Emotes and free-Limited cautions:** Avoid launching **emotes** as a first UGC product for a new creator because validator thresholds are unpublished and every iteration incurs upload fees. Before running any in-experience **free-Limited UGC** reward event, verify current Marketplace policy and experience eligibility guidelines directly in official docs.
