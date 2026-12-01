---
title: Gameplay Combat and Shooter reference
---

<!-- tldr:start -->
Roblox shooter and ranged combat reference: hitscan vs stepped-projectile tradeoffs, near-to-far damage falloff curve, learnable recoil patterns and cone spread bloom/recovery in Luau, time-to-kill (TTK) formula and headshot multipliers, server-authoritative lag-compensation history buffers, and PvE enemy combat state machines.
<!-- tldr:end -->

## Hitscan vs Projectile Shooting Models

Choose the shooting model from the intended player skill and counterplay (many shooters mix both—hitscan rifles/pistols alongside projectile rockets/plasma):

| Dimension | Hitscan (`Workspace:Raycast`) | Projectile (Stepped Swept Cast) |
|---|---|---|
| Travel | Instant along ray | Moves over time (`speed`, optional gravity arc) |
| Core skill | Flick aim & tracking | Leading moving targets, arc prediction |
| Counterplay | Cover, peeking, off-angles | Sidestepping, dodging |
| Range limiter | Explicit distance damage falloff | Speed + lifetime (`range / speed`) |
| Roblox implementation | Filtered `Workspace:Raycast` | Server/client stepped `prevPos -> nextPos` `Raycast`/`Spherecast` (avoid unanchored `.Touched` bullets that tunnel) |

### Core Hitscan Resolution Pattern (Server)

```lua
--!strict
local Workspace = game:GetService("Workspace")

local function applyConeSpread(unitDir: Vector3, spreadRad: number, rng: Random): Vector3
	if spreadRad <= 0 then return unitDir end
	local yaw = rng:NextNumber(-spreadRad, spreadRad)
	local pitch = rng:NextNumber(-spreadRad, spreadRad)
	return (CFrame.lookAt(Vector3.zero, unitDir) * CFrame.Angles(pitch, yaw, 0)).LookVector
end

local function computeFalloff(dist: number, nearStuds: number, farStuds: number, minMult: number): number
	if dist <= nearStuds then return 1 end
	if dist >= farStuds then return minMult end
	local t = (dist - nearStuds) / (farStuds - nearStuds)
	return 1 + (minMult - 1) * t
end

local function resolveHitscan(
	shooter: Player,
	origin: Vector3,
	dir: Vector3,
	weapon: { range: number, damage: number, near: number, far: number, minMult: number, headMult: number }
)
	local char = shooter.Character
	if not char then return end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { char }
	params.CollisionGroup = "WeaponQuery"

	local hit = Workspace:Raycast(origin, dir.Unit * weapon.range, params)
	if not hit then return end
	local targetModel = hit.Instance:FindFirstAncestorOfClass("Model")
	local hum = targetModel and targetModel:FindFirstChildOfClass("Humanoid")
	if not hum or hum.Health <= 0 then return end

	local dmg = weapon.damage * computeFalloff(hit.Distance, weapon.near, weapon.far, weapon.minMult)
	if hit.Instance.Name == "Head" then
		dmg *= weapon.headMult -- typically 1.5x to 2.0x
	end
	hum:TakeDamage(dmg)
end
```

Always validate `origin` against the shooter's server-side head/muzzle position (within a small latency tolerance) so exploiters cannot fire rays from behind walls.

### PvE Shooter Enemy States

A compact 4-state machine covers most PvE gunners (built via `gameplay-ai-and-navigation`):
- `IDLE / PATROL` -> spots player (raycast LOS + vision cone) -> `ALERT` (brief reaction delay `0.2–0.45 s` so hits feel fair).
- `ALERT` -> in range + LOS -> `ATTACK` (burst fire with explicit reload pauses and cover seeks).
- `ATTACK` -> loses LOS -> `SEARCH` (move to `lastKnownPos`) -> timeout -> `PATROL`.
- Any state -> takes unseen damage -> `ALERT` (turn toward attacker direction).

## Recoil Spread TTK and Lag Compensation

### Time-to-Kill (TTK) Balance Equation

Never tune damage, fire rate, and HP independently; calculate TTK from all three (the first bullet lands at `t = 0`):

```lua
--!strict
local function computeTtkSeconds(targetHp: number, damagePerShot: number, roundsPerSec: number): (number, number)
	local shotsToKill = math.ceil(targetHp / damagePerShot)
	local ttk = (shotsToKill - 1) / roundsPerSec
	return shotsToKill, ttk
end
```

- **Low TTK (`0.2–0.4 s`):** Tactical positioning and first-shot advantage dominate; unforgiving.
- **High TTK (`0.8–1.5 s+`):** Sustained tracking, movement tech, and team coordination dominate.
- **Reload cadence:** Magazine size and reload duration create intentional vulnerability windows and combat rhythm.

### Learnable Recoil and Spread Bloom

- **Recoil:** Apply a deterministic pattern table (`{ pitchKick, yawKick }` indexed by burst shot number) to camera orientation on fire, then spring-recover smoothly toward base aim when firing stops.
- **Spread (bloom):** Start `baseSpread` tight so first-shot taps are crisp; add `spreadPerShot` (clamped at `maxSpread`) plus movement penalty while strafing/jumping; decay linearly back to `baseSpread` each frame (`Heartbeat`/`RenderStepped`).
- **Hit feedback:** Never leave shots silent—pair every confirmed hit with a reticle hitmarker (distinct color/shape for headshot and kill confirm), surface-matched impact particles/decals, directional damage indicator, and SFX (`sfx-audio`).

### Multiplayer Lag Compensation Basics

On networked Roblox servers, the target has moved slightly by the time a shooter's fire packet arrives (`~half RTT` + interpolation buffer):
1. Record a ring buffer of recent server-side character root/head `CFrame` snapshots keyed by `Workspace:GetServerTimeNow()` (last `~0.35 s`).
2. When a fire request arrives, clamp the shooter's rewind window (`math.min(player:GetNetworkPing(), 0.25)`) so high-ping exploiters cannot shoot targets far behind cover.
3. Validate the shot against interpolated historical bounds at `now - rewindSec`, while checking static world geometry (`Map` collision group) to ensure no wall penetration.
4. Keep final damage, ammo deduction, fire-rate cooldowns, and death state strictly server-authoritative.

## Combat Pipeline Damage Formula and Kill Credit

### End-to-End Combat Pipeline

Flow: Client intent (`Swing`/`Dash`/`Guard`/`Ability`) -> server rate/state check -> scheduled hit query -> single `CombatCore` -> single `hurt` entry point -> reactions -> single `KillPayload` (`killer, assisters, enemyId, zone, rank, isRare, position`) -> reliable confirms + `UnreliableRemoteEvent` FX filtered within **`320 studs`**. Split combat scripts before `~50 KB` (`200,000`-char Roblox source cap).

- **Measured combat knobs:** Crit base `5%`, `2x` mult, `60%` cap; temp damage buff cap `1.5x / 12 s`; Momentum `+5%/hit` up to `+20%` (`2.5 s`); global dealt cap `math.min(amount, base * 50)`. Ability damage floor: scale ability UP (never down, max `6x`) if per-cast damage falls below basic swings over `max(0.45 * cooldown, 1.2 * animLen)`. Dash i-frames `0.40 s`; parry window `0.26 s` (`0` dmg + `2.2 s` stun); held block `25–30%` dmg (`MinHold = 0.3 s`, guard re-arm `0.55 s`); stagger at `75/50/25%` HP (`1.6 s`, boss `0.9 s`).
- **Knockback ownership:** Server computes `vel = dir * strength * 20 + Vector3.new(0, strength * 8, 0)`. For players: `FireClient` -> owning client runs `hum:ChangeState(Enum.HumanoidStateType.Freefall); root.AssemblyLinearVelocity = vel`. For server-owned NPCs: `root:ApplyImpulse(vel * root.AssemblyMass)`.

### Canonical Damage Formula Order

Keep the formula in a pure Instance-free `ModuleScript` for unit testing, keep floats throughout, and round **once** at health subtraction and display:

1. `d = base * moveMult * (1 + sumAddPct)` (single additive bucket).
2. `for _, m in more do d *= m end` (few multiplicative `"more"` factors).
3. `if crit then d *= critMult end` (crit BEFORE mitigation so armor reduces crits proportionally; server-rolled, cap `50–60%`).
4. `d *= effectiveness` (`1.5x` strong / `0.75x` weak across `5–6` types: `Physical/Fire/Ice/Shock/True`).
5. Mitigation (skipped for `"True"`):
   - **Hyperbolic armor:** `d *= K / (K + math.max(armor, 0))` -> linear effective HP `HP * (1 + armor / K)`; level-relative `K = a + b * attackerLevel`.
   - **Resistance:** `d *= 1 - math.min(resist[dtype] or 0, 0.75)` (cap `75%`; debuffs may push negative).
   - **Flat reduction with floor:** `d = math.max(d - flat, d * 0.1)`.
6. `d *= contextMult` (PvP/difficulty) -> shields -> `Humanoid:TakeDamage` (respects `ForceField`; direct `Health =` bypasses it). Record `overkill = dmg - clampedRemoved`.
- **DoTs:** Snapshot attacker stats at cast time; apply victim mitigation per tick on a `0.5–1 s` server scheduler.

### Damage Ledger, Kill Credit, Assists and Recaps

Record every hit inside the damage core clamped to **actual HP removed (never overkill)** with a `12 s` sliding window. On heal, subtract healed HP from **oldest** entries first. Clear on death/respawn/leave.

- **Attribution:** Environmental/void kills and suicides credit the last player attacker within `3–6 s` (record `0`-damage "touch" entries for knockback shoves). Tag placed hazards/turrets with `Owner`. Team kills never grant credit.
- **Assists & anti-farm:** Award assist at `>= 10–25%` victim max HP in window plus `0`-damage support entries (healed killer, stunned victim), paying `~50%` kill reward. Cap PvP payouts (`2` paid kills/victim/min) and ignore spawn-protected/AFK victims.
- **Feed & recap:** Server sends reliable feed (filter custom names; client shows `4–6` lines fading `4–6 s`, merging multi-kills `"x3"`). Victim-only death recap lists top `3` sources + `"other"`, biggest hit, `t_death - t_first`, and assisters.

## Hitboxes Melee End to End and Client Prediction

### Pure-Math Hitboxes and Server Timing

Never use `Touched` for melee (tunnels fast swings, client-spoofable, double-hits). Remember `Blockcast`/`Spherecast`/`Shapecast` ignore parts they start inside. Use **data-driven shapes queried on the server at hit time**, with the exact same `Shapes.contains(shape, origin, point, bodyRadius)` module (`origin:PointToObjectSpace(point)` where `-l.Z` is forward) driving server hits and client telegraphs:

- **Cone check:** Flat dist `<= reach + bodyRadius` (overlap `< bodyRadius` auto-hits), widen half-angle by `math.deg(math.asin(math.clamp(bodyRadius / dist, 0, 1)))`, plus vertical `math.abs(dy) <= height`.
- **Timing & bank pacing:** Author hit times in data matching animation `Hit` markers (e.g. `0.20/0.20/0.23/0.30 s`) and schedule `task.delay(math.max(0, def.hitTime - oneWay), ...)` where `oneWay = math.clamp(player:GetNetworkPing() / 2, 0, 0.25)`. Use token-bucket bank pacing (`0.42 s` min chain interval) waiting the remainder instead of refusing bunched post-lag packets. Cap lag rewind at **`250 ms`**.
- **Melee end-to-end architecture:** Put **zero scripts inside `Tool`** (`CanBeDropped = false`). One server `CombatService` + one `CombatClient` read shared `CombatConfig` keyed by `tool.Name` (defaults: 3-hit `Damage = {10,10,18}`, `Cooldown = 0.35 s`, `ComboWindow = 0.9 s`, `FinisherRecovery = 0.6 s`, `Windup = 0.15 s`, `HitboxSize = (6,5,6)` at `+3.5` forward, `FrontDot > 0.2` for `0.3x` block). **Mandatory post-windup re-validation:** inside `resolveHit`, re-verify attacker is alive, not stunned, and still holds the same weapon.

### Client Hit Prediction with Per-Target Echo Suppression

Split melee feel cleanly: client predicts immediate hit-stop, target flash, impact SFX/VFX, and camera kick at contact; server owns health, **damage numbers**, knockback, stun, death, and kill credit.

Suppress duplicate feedback per **target** (not per swing, so multi-enemy sweeps where the server confirms a subset never double-flash):

```lua
--!strict
local ECHO_WINDOW = 0.35
local predictedAt: { [Model]: number } = {}

local function onLocalContact(target: Model)
	predictedAt[target] = os.clock()
	HitFeedback.play(target)
end

local function onServerHitConfirmed(attacker: Player, target: Model, damage: number, blocked: boolean)
	DamageNumbers.show(target, damage)
	if attacker == LocalPlayer then
		local t = predictedAt[target]
		if t and (os.clock() - t) <= ECHO_WINDOW then
			predictedAt[target] = nil
			if blocked then HitFeedback.playBlockClank(target) end
			return -- suppress echo
		end
	end
	HitFeedback.play(target)
end
```

Monitor prediction rejection rate: **`> 10%`** rejections in normal play means client/server hitboxes or timings disagree—fix parity, not the window.

## Explosions Ballistics and Arena Shooter Validation

### Custom Server Explosion Pipeline

Never rely on default `Explosion` damage: `DestroyJointRadiusPercent` breaks joints (instant-killing through health/shields) and `Explosion.Hit` fires once per R15 part with zero cover check. If using `Explosion` for physics push only, set `DestroyJointRadiusPercent = 0`, `Visible = false`, `ExplosionType = NoCraters`.

Custom server pipeline:
1. Validate explosion source server-side (never accept blind client `"explode at P"`).
2. `Workspace:GetPartBoundsInRadius(center, radius, overlap)` -> deduplicate by `"Damageable"`-tagged ancestor `Model`.
3. Sample multiple points (`HumanoidRootPart`, `Head`, `UpperTorso`, fallback `GetPivot().Position`); measure distance from the **nearest** sample.
4. Cover check: raycast from `center + Vector3.new(0, 0.5, 0)` to each sample excluding `"Damageable"` bodies -> `exposure = clearCount / #pts`.
5. Quadratic falloff with inner plateau: `t = dist / radius`; if `t <= inner` then `1` else `(1 - clamp((t - inner)/(1 - inner), 0, 1))^2`. Route `maxDamage * falloff * exposure` through `CombatCore` (`DamageType = "Explosion"`).
6. Apply knockback on the target's owning machine (cap vertical launch), broadcast 1 `UnreliableRemoteEvent` to nearby clients (VFX matching real radius), and stagger chain reactions by `0.05–0.15 s`.

### Closed-Form Ballistics, R15 Hit Zones and Shooter Validation

- **Simulated points over physical parts:** At `600 studs/s` (`10 studs/frame`), physical bullets tunnel thin walls. Step closed-form math from `t = now - startTime` (zero dt drift, supports late-join fast-forward): `p(t) = p0 + v0*t + 0.5*a*t^2`, `v(t) = v0 + a*t` (linear drag: `p(t) = p0 + v0*(1 - exp(-c*t))/c`).
- **Aim & lead math:** Launch angle `tan(theta) = (s^2 ± sqrt(s^4 - g*(g*d^2 + 2*h*s^2))) / (g*d)` (`-` flat, `+` lob; `disc < 0` out of range). Moving target lead solves `(vt·vt - s^2)t^2 + 2(delta·vt)t + delta·delta = 0` for smallest positive root (iterate `2–3x` with gravity).
- **Swept-cast traps:** Cast **eye-to-muzzle** first (prevents wall-hug shooting through walls); run `GetPartBoundsInRadius` on step 1 because `Spherecast` misses overlapping point-blank targets; cap max distance and flight time; cap ricochets (`r = v - 2*(v·n)*n`) to `2–3`; measure penetration thickness via a reverse cast from `hitPos + dir * maxThickness` back toward `hitPos`.
- **R15 hit zones & accessories:** Head `1.5–2.0x` (sniper `2.5–4x`), Torso `1.0x`, Arms `0.8–0.9x`, Legs `0.75–0.9x`. Exclude `Accessory` handles from raycasts (or map via `AccessoryWeld` + proximity check to attached limb) so big hats/backpacks never distort hitboxes.
- **Server shot validation:** NaN-safe unit check (`m = v.Magnitude; m > 0.99 and m < 1.01`), `shotTime <= now + 0.05` and `now - shotTime <= 0.5`, interval `>= minInterval * 0.8`, origin within `6 + speed * 0.3` (or `12` studs) of **server `Head.Position`** (not `HumanoidRootPart`, which breaks over-the-shoulder shots), spread cone dot check `aim.Unit:Dot(shot.Unit) >= math.cos(math.rad(maxCone + 0.25))`, and server re-raycast ignoring `claimedHit` for damage. Respawn using `player:LoadCharacterAsync()` (replaces deprecated `Player:LoadCharacter()`), and aim via screen-center `Camera:ViewportPointToRay` / Input Actions rather than desktop-only `player:GetMouse()`.

## Status Effects Downed States and CC Timestamps

### Status Effects and Single `WalkSpeed` Owner

Drive all timed effects with `workspace:GetServerTimeNow()` (never `os.time()` 1 s resolution) on one `5–10 Hz` server loop, with `while now >= nextTick and nextTick <= expiresAt and ticks < 3` catch-up caps and preserved `nextTick` on refresh.

- **6 stacking policies:** `Refresh`, `Extend` (with `maxDuration`), `Intensity` (`maxStacks`, drop-all vs step-down), `Independent` (capped), `Strongest` (weaker pauses for paid potions; ticks down for auras), `PerSource`. Save paid consumables as **remaining duration** on leave; clear `clearOnDeath` flags on death.
- **Stat order & reflect guard:** `(base + sumFlat) * (1 + sumPctAdds) * prodIndependentMuls`, clamped (`WalkSpeed >= 30%` base so slows never root; damage taken `>= 10%`). Tag damage `Direct/DoT/Reflect` so thorns/reflect (`0.3 s` throttle) never infinite-loops.
- **Single `WalkSpeed` owner:** Gameplay systems only write `SpeedMul_<name>` / `SpeedRoot_<name>` attributes; one controller recomputes `WalkSpeed` on `AttributeChanged` (re-bound on respawn).
- **CC diminishing returns:** Per-category ladder `{ 1, 0.5, 0.25, 0 }` resetting after `15 s` (cleared on death/leave); scale boss CC (`bossScale`) and cap PvE player stuns `<= 1 s` with tell + immunity.

### Server-Authoritative Freeze and Stun Timestamps

Never use `Frozen = true` + `task.delay` (overlapping casts let the first timer cancel the second, and script errors freeze players forever). Store server-time timestamps as attributes on the **character `Model`** (never `Player`, so respawn clears automatically):

```lua
--!strict
local function applyFreeze(char: Model, seconds: number)
	local now = workspace:GetServerTimeNow()
	if (char:GetAttribute("FreezeImmuneUntil") or 0) > now then return end
	local untilTime = math.max(char:GetAttribute("FrozenUntil") or 0, now + seconds)
	char:SetAttribute("FrozenUntil", untilTime)
	char:SetAttribute("FreezeImmuneUntil", untilTime + 2.0)
end
```

Clear `FrozenUntil = nil` on `Humanoid.Died` so death/ragdoll is never frozen. Every server action checks `(char:GetAttribute("FrozenUntil") or 0) > workspace:GetServerTimeNow()`. Clients watch `GetAttributeChangedSignal("FrozenUntil")`, apply a **keyed** input lock (`InputLock.set("Freeze", true)` so expiry never unlocks a cutscene), toggle VFX, and schedule `task.delay(remaining, refresh)`.

### Downed, Revive and Bleed-Out States

Track `LifeState = "Alive" | "Downed" | "Dead"` and `BleedEnd` (server timestamp) as attributes. Intercept lethal damage BEFORE `Humanoid.Health` reaches `0` when downs remain: clamp `Health = 1`, set `LifeState = "Downed"`, `BleedEnd = now + 30` (shorten subsequent downs `30 -> 20 -> 10 s`), set crawl `WalkSpeed = 4`, `JumpPower = 0`, and optionally disable Reset (`StarterGui:SetCore("ResetButtonCallback", false)`). Prevent bypasses (disable `Explosion` joint breaking, handle `FallenPartsDestroyHeight`). Hits while downed subtract `amount * 0.1` from `BleedEnd`.

Run one `2–4 Hz` server loop for bleed-out (paused during revive); clients count down via `BleedEnd - workspace:GetServerTimeNow()`. Server spawns a `ProximityPrompt` on the downed root; non-teammate clients hide it locally, while server re-validates team, alive, and range on `Triggered`, restoring `25–40%` max HP + `1–2 s` shield. End encounter immediately on team wipe and have AI deprioritize downed players.

## Weapon Motor6D Grips and Sticky-Free Attack Input

### Locking Held Weapons on `Motor6D` During Attacks

`Motor6D` satisfies `Part0.CFrame * C0 * Transform == Part1.CFrame * C1`. Procedural idle sway or clearance springs running during attack clips fight the weapon trajectory and cause snapping.

1. Disable procedural grip offsets from attack accept through recovery end, resetting any clearance spring on lock state change.
2. Bind to **`RunService.PreSimulation`** (replaces legacy `RunService.Stepped`; runs after `Animator` evaluates tracks) and write `gripMotor.Transform = CFrame.identity` every frame while locked (unless `clipKeysGrip == true`, in which case leave the clip's `Transform` untouched)—otherwise the last frame's `Transform` persists.
3. Keep one constant `HOLD_TILT` in `gripMotor.C0` across both idle and attack so idle-to-attack transitions never snap.
4. Fix body clipping up the arm/wrist joint chain, never by twisting the grip inside the hand. Test at `track:AdjustSpeed(0.1)`.

### Hold-to-Attack Input That Never Sticks

`ContextActionService` releases can be lost on alt-tab, modal menus, CoreGui overlays, death, or simultaneous mouse+gamepad presses:

- Drive the hold loop through the exact same `Combat.tryAttack()` pace/stamina/state gate as single clicks, guarded by a `loopRunning` boolean so Mouse + Gamepad `Begin` never spawns two loops.
- Clear `held = false` on `UserInputState.End`, `UserInputState.Cancel`, `UserInputService.WindowFocusReleased`, death, menu open, and CC lock.
- Inside the loop, poll physical hardware state (`UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton1)` / `UserInputService:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonR2)`) to recover releases swallowed by UI.
- Clamp loop waits to `math.max(Combat.timeUntilNextAttack(), 1 / 60)` (never spin at `0`), back off `~0.2 s` while denied, and throttle stamina-deny UI/audio notices to `1.5 s`. Server never trusts client hold state and rate-limits every attack identically.
