---
title: Roblox Animation Systems reference
---

<!-- tldr:start -->
Roblox gameplay animation systems reference covering custom locomotion controllers and universal gait bands, weapon hand conventions, melee combos, input buffering and stance/charge state machines, ability kits and KitGuard, hit reactions, catch-up hit-stop and equip flourishes, enemy/boss attribute protocols and telegraph floors, first-person viewmodels, mount architectures, emotes, additive/Scriptable cameras, cinematic ultimate anchors, and marker-synced VFX/audio timing.
<!-- tldr:end -->

## Locomotion Controller and Gait Architecture

### `sense -> decide -> apply` Controller and Priority Stack
- Keep default `Animate` alive underneath at `Core`/`Idle` and run custom locomotion at `Movement` on `RunService.Heartbeat` (post-physics velocity and `FloorMaterial`). Hand back `Climbing`, `Swimming`, `Seated`, `Ragdoll`, `FallingDown`, `PlatformStanding`, dead, and downed states to `Animate` so rare states never T-pose.
- Pure `decide()` (no side effects -> unit-testable) tracks `IDLE` (`smooth < 1`) <-> `GAIT` (`Walk`/`Jog`/`Run`) -> `AIR` (`Jump` if `now - jumpAt < 0.42` and `vy > -4`, else `Fall`) -> `LAND` (`airFor > 0.3`, `landAgo < 0.5`, `smooth < 6` so bunny-hops do not stumble). Smooth horizontal speed with `smooth += (speed - smooth) * math.min(1, dt * 10)` and `1 stud/s` downshift hysteresis.
- **Replacers vs Overriders:** Arbitrate via character attributes (`Dashing`, `CutsceneLock`, `PremiumMotionLocal`, `KitControl`, `FlourishLocal`, `GuardingLocal`, `BladeUnheld`). *Replacers* (`Dashing`, `CutsceneLock`, ragdoll) animate legs -> stop locomotion. *Overriders* (`Action4` abilities, full-body swings) sit above -> keep locomotion running underneath so legs do not reset to frame 0 on exit.

### Universal Gait Bands, Phase Swaps, and Carry
- One universal locomotion set serves all weapons; weapon classes add only a right-arm `Carry` layer at `Action` matching the swing end pose (fades back over last `0.22 s` of swing). Suppress `Animate`'s `toolnone` via `AdjustWeight(0.001, 0.15)` (stopping lets `Animate` restart it).
- Measured `1.6x` avatar gait bands (`[enter, nextEnter]` must stay inside `[minRate, maxRate] * GroundSpeed` to prevent foot slide): `Walk` (`GroundSpeed=11`, `1..16`, rate `0.4..1.7`), `Jog` (`22`, `16..38`, `0.6..1.8`), `Run` (`64`, `>= 38`, `0.55..1.45`).
- Phase-preserving swap (all gaits share lead foot at `t = 0`, 2 steps/loop): call `nextT:Play(0.15, 1, rate)`, then set **`nextT.TimePosition = phase * nextT.Length` AFTER `Play()`** (setting before `Play` is wiped). Fades: Jump/Land `0.08 s`, from Land `0.25 s`, gait swap `0.15 s`, Fall `0.2 s`, idle variants `0.4 s`.
- Fidgets: first after `10 s` still, then `16–26 s` non-repeating; cancel over `0.25 s` on input. Dash steering fix: bind `RenderPriority.Input.Value + 1` calling `humanoid:Move(dir, false)` so Humanoid stops braking against `LinearVelocity`.

## Weapon Combat Combos and Stance Charge Moves

### Weapon Grip, Classes, and Combo Chains
- Replace default `Tool` `RightGrip` `Weld` with a `Motor6D` (`SwordMotor`, `RightHand -> Handle`, `C0 = RightGripAttachment.CFrame`, `C1 = Tool.Grip`) so clips can key the weapon (also keep `C0` code control for free-body spins/tosses). Pick one project hand-space convention (`-Z` blade, `-X` edge, `20%` pommel behind grip, `GripExact = true` override; exclude `"orbit"` from part-name scans). Opt into weapon classes via `WeaponClass` attribute.
- Author one clip per swing (easier markers, `<Clip>Upper` copies, cancels, server sync). Measured hit times / min gaps: Sword `0.20 / 0.20 / 0.217 / 0.367 s` (`0.42`, reworked 4-slice `0.20/0.20/0.23/0.30` len `0.42/0.42/0.47/0.62`), Katana `0.217 / 0.217 / 0.20 / 0.383 s` (`0.42`), Staff `0.40 / 0.38 / 0.62 s` (`0.60`), Heavy `0.42 / 0.38 / 0.74 s` (`0.70`), Scythe `0.42 / 0.38 / 0.54 s` (`0.60`). Combo window `0.9–1.1 s`; default `SwingCooldown = 0.55 s`.
- Press pipeline: check blockers (`Dashing`/`GuardingLocal`/`FlourishLocal`/`CutsceneLock`) -> gate `max(SwingCooldown, minGap)` -> buffer **one** press within `0.15 s` -> auto-face target within `26` studs -> stop previous (`0.06 s`), play next (`0.04 s` chained / `0.1 s` fresh; upper copy when moving) -> schedule hit via token-guarded `task.delay(hit / speed)`. Attack move-speed scale: `0.9x`.
- **Server pacing rule:** When `step.hit > next.hit` (e.g. finisher `0.367` -> step 1 `0.20`), add `(step.hit - next.hit) / speed` to `nextAllowed` so server never receives two hits closer than `minGap`. For abilities, client fires cast `0.06 s` (`CLIENT_LEAD`) after start and server schedules `marker - 0.06`; trust claimed cast origin within `1 s` and `12–40` studs (else re-center on root).
- Staff marker tricks (`StaffSpin="turns,dur,dir,axis,up,down"`, `StaffSplit`/`StaffJoin`, `StaffFlip`, `StaffThrow`/`StaffCatch`): skip upper copies and stand aside during flourishes.

### Stance and Charge Moves (`READY -> STANCE -> RELEASE -> DASH -> RECOVER`)
- Design rules: start cooldown (`12 s`) **at press** (not release); cancel refunds `25%` (`min 1.5 s` remaining); short charges win (`0.15–0.7 s`, scaling damage `60% -> 100% * mult`); require grounded state (anchoring mid-air freezes players); **measure hold duration on the server** (`+-50 ms` jitter tolerance) so exploiters cannot spoof full charge; support mobile release-on-slide and analog trigger hysteresis (`> 0.6` press / `< 0.4` release).
- Author stance for pose quality (`1.2 s`, `41%` hip drop, `< 8 deg` torso twist, `40 deg` lean) and scale playback speed (`1.2 / 0.7 = 1.71x`) so the `Full` marker lands at `0.7 s`. Loop a hold clip or auto-release at cap—never rely on one-shot end hold (fades out after `0.3 s`). Never slow release clips `< 0.6x` (`Draw -> Cut` dash fails). Fit weapon sheaths to the **stance pose** (`>= 0.68` studs clearance), not idle. Code moves HRP during release dash (`450 studs/s`, timed from marker table). Preload tracks on equip or first use lags `~5 s`.

## Ability Kits Hit Reactions and Equip Flourishes

### Ability Kits Architecture and `KitGuard`
- Shared `AbilityController` + thin per-kit client + server `MOVES` hit table + `KitGuard`. Store clips in a dedicated `Clips` subfolder—naming a flat-folder move `Attack`, `Origin`, `FX`, `LocalCast`, `Moves`, or `ItemRig` shadows remotes/modules and silently breaks damage.
- Last move in `moves` is the ultimate (`cinematic = true` cutscene, `false` in-view lock `0.9 * min(len, 3) s`, `nil` normal). Load at `Action4`, `0.05 s` fade (`0.06 s` preview); auto-target `90 studs + halfTargetSize`; travel moves force full-body from frame 0 (`<= 0.45 s` + `0.25 s` post-release), dash raycast stops `2.5` studs short of walls. Keep kit folders `<= 2,500` instances and script `Source <= 200,000` chars.
- `KitGuard` checks: `20/s` rate limit (`30` burst), finite aim, alive/holding tool, cooldown `authored * 0.95` (persists across respawn), busy gap `hold * 0.7`, origin within `12` studs, cancel delayed hits on death. Caps: reach `200`, radius `240`, dmg mult `6`, pull hold `0.5–4 s` (bosses never pulled).
- Beat strengths (`0..1.3`): `Fire 0.2`, `Slash 0.25`, `Spin 0.3`, `Phalanx 0.45`, `Plant/Burst 0.5`, `Strike/Land 0.6`, `Dive 0.8`, `Shock 0.9`, `Erupt/Collapse 1.0`, `Impact 1.2`, `Detonate/Execute 1.3`. Balance floor: `max(0.45 * cd, 1.2 * clipLen)`.

### Hit Reactions, Catch-Up Hit-Stop, and Guard/Parry
- Reaction ladder (strict priority): (1) Pooled white `Highlight` flash (`<= 8` concurrent, `0.1 s` fade, `Highlight` engine cap `255`), (2) Directional flinch (`HitFront/Left/Right`, `Action2`, `0.05 s` fade—skip during `Stagger`/`Knockup`/`Caught`/`Stun`/`Death`), (3) Boss `HeavyHit` (`Action2`), (4) `Stagger` (`0.5x` speed—sole `< 1x` enemy clip; `1.6 s` regular / `0.9 s` boss; at `75/50/25%` HP), (5) `Knockup`/`Caught`, (6) `Stun` (`2.2 s` on parry), (7) `Death` (`Action4`, held final frame).
- **Catch-up hit-stop (zero clock drift):** Slow attacker's local `Action4` tracks ONLY (legs keep running; skip `KitUpper`; mutex one at a time; off under Reduced Motion) to **`0.12x`** for `d = 0.03 + 0.045 * strength` (`strength >= 0.45` -> `50–88.5 ms`), then accelerate to **`1.88x`** for `d` (`0.12d + 1.88d = 2d` exact wall-clock recovery).
- **Guard/Parry:** Upper-body `Action` clip (`GuardingLocal`, `0.5x` move speed). Parry window `0.26 s` from input (`0` dmg, `2.2 s` enemy stun); held block `0.25x` dmg; re-arm cooldown `0.55 s`.

### Equip Draws, Flourishes, and Energy Ignition
- 3 tracks (`~3 s`): upper-body `Action2` clip (end pose over right shoulder—avoids `180 deg` wrist snap; PCHIP-baked Linear `0.3 deg` tol), procedural `C0` spin/toss (`G = 47.6 studs/s^2` in body frame, `0.08 s` regrips) on every client, and beat-minus-peak SFX.
- Server selects non-repeating flourish (`Tool:SetAttribute("Flourish", name)`), validates client relay (`1/s` cooldown, matches attribute), and broadcasts. Cancel immediately (restore `C0`) on any `Action2+`, dash, guard, death, or unequip; block swings during draw.
- Energy ignition: hide blade parts past `45%` reach via `LocalTransparencyModifier = 1`, wait for `FlourishRevealAt` (`~0.93–0.98 s`), grow stand-in over audio-derived duration (`0.18–0.40 s / pitch`), then swap back.

## Enemy NPC and Boss Animation Protocols

### Server Attribute State Protocol
- Server never plays or loads enemy clips—it writes replicated Model attributes (prefix per system) and times hits from exported marker tables (`Tele 0.1`, `Hit 0.6`, `dur 1.0` fallback): `Anim`, `AnimSpeed`, `AnimLoop`, **`AnimT` (`workspace:GetServerTimeNow()`, MUST be written LAST so client listens only to `GetAttributeChangedSignal("AnimT")`)**, plus `Hurt`/`HurtT` (`Action2`), `Layer`/`LayerT` (`Action3`), `State`, `StunUntil`, `Phase`, `Detach_<key>`, `Dead`.
- Priority & fade table: `Idle` (`0.2/0.2`), `Movement` (`0.2/0.2`), `Action` one-shots/stuns (`0.08` in / `0.1–0.15` out), `Action2` hurt (`0.05`), `Action3` layers (`0.06/0.12`), `Action4` death (`0.08`, held).
- Late-join & death hold:
```lua
local offset = math.max(0, workspace:GetServerTimeNow() - t0)
if def and not loop and not def.loop and name ~= "Death" and offset > def.dur / math.max(speed, 0.05) then return end
track:Play(0.08, 1, speed)
if offset > 0.05 and track.Length > 0 then -- ignore <0.05 s normal latency
	track.TimePosition = math.min(offset * speed, track.Length - 0.05)
end
```
  Schedule `track:AdjustSpeed(0)` at `len / speed - offset - 0.06` on `Death` to stop the `0.3 s` auto-fade back to idle. Schedule data-table FX via token-guarded `task.delay(markTime / speed - offset)`, skipping `< 0`.
- Lookup fallback chain: `ClipId_<clip>` -> `def.clips[clip].id` -> Lua keyframe player -> Studio mirror -> procedural root bob (never frozen). For `Detach_<key>`, spawn dropped copies at `Bone.TransformedWorldCFrame` (not rest pose); a part is visible only when no key hides it.
- Part-way joined combos: set `AnimT = now - offset / speed` where `offset = firstHitTime - max(window, minTele, gap)`; use telegraph tokens to cap simultaneous attacks per player. Enemy locomotion: walk `> 1.5 studs/s`, run `> 1.2 * walkSpeed`, rate `clamp(smooth / refSpeed, 0.7, 1.6)`, scaled walk `0.85 / sqrt(scale)`.

### Boss Phases, Intros, and Telegraph Rules
- Bosses carry `~34` clips (vs `~17` regulars). Intros: once per player (profile flag), triggered within `170` studs, skippable after `2 s`, untouchable, keep arena props `> 8` studs tall out of camera lanes.
- Phase shifts (e.g. `50%` / `20%` HP): boss is untouchable during `PhaseShift`, **its own hits still land**, and arena hazards start only after `PhaseShift` ends.
- **Fairness invariants:** Colors = Red (block/dodge), Gold (unblockable—**only last combo link may be gold**), Blue (push/pull), Violet (summon). Boss dash i-frames = `0.40 s` from dash start; **`(Hit - Tele) / speed >= 0.5 s` in every phase** (verify after phase speed buffs!); following ground markers lock `>= 0.45 s` before blow. Bosses resist ultimate pull (`HeavyHit` recoil instead) and have shorter stagger (`0.9 s`).

## First-Person Viewmodels Mounts and Emotes

### First-Person Viewmodels (`Camera + 2`)
- Parent a local `Model` under `Workspace.CurrentCamera`: anchored invisible `Root` + 2 arms + weapon via `Motor6D`s + `AnimationController`/`Animator` (client-only). Set **all viewmodel parts `CanCollide=false, CanQuery=false, CanTouch=false, CastShadow=false, Massless=true`** (queryable parts block camera raycasts). Hide the 3P tool locally so the shooter never sees two weapons.
- Bind at `Enum.RenderPriority.Camera.Value + 2` (after camera/recoil). Damp with `1 - math.exp(-k * math.min(dt, 0.1))`: `BASE_OFFSET = CFrame.new(0.35, -0.55, -1.1)`, sway `k = 12` (derive from per-frame camera orientation delta so touch/gamepad match mouse), bob `0.03 X / -0.04 Y` (`0` under `ReducedMotionEnabled`, `*(1 - adsAlpha * 0.8)`), ADS `k = 14`.
- Compute exact ADS offset once in rest pose from a forward-pointing `Sight` Attachment: `CFrame.new(0, 0, -eyeDistance) * root.CFrame:ToObjectSpace(sight.WorldCFrame):Inverse()`.
- Wall clipping: scale viewmodel `0.5x` (`Model:ScaleTo`) and bring proportionally closer (keeps world lighting), plus forward raycast/spherecast wall-push fallback; avoid `ViewportFrame` (loses world lighting/shadows/particles). Replicate aim pitch/yaw at `10–20 Hz` via `UnreliableRemoteEvent` to drive 3P waist/neck. Unbind and destroy on death, unequip, leaving FP, or `CharacterRemoving`.

### Mounts and Rideable Creatures
- **A. Welded to rider (small mounts/pets):** Clone on server, set all mount parts `Massless=true, CanCollide=false, CanQuery=false`, weld inside Character, save & raise `Humanoid.HipHeight`. Mount `Animator` replicates from rider client **only if created on server**. Rider pose at `Action`+ must key legs so rider does not run in saddle.
- **B. Vehicle mount (dragons/war horses):** Own root + welded `Seat`, `root:SetNetworkOwner(rider)` on sit and `nil` on leave, driven by `LinearVelocity` + `AlignOrientation` + hover raycast (or `ControllerManager` + `GroundController`). Because it is not a player character, play clips on server OR replicate a `Gait` attribute and animate on all clients.
- **Continuous 3-track gait blend** (keep all 3 weights `>= 0.001` for phase, `0.15 s` fade): `walkW = clamp(v / 8, 0, 1)`, `runW = clamp((v - 8) / 16, 0, 1)`, `Idle = 1 - walkW`, `Walk = walkW * (1 - runW)` (`speed/8` clamped `0.5..1.5`), `Run = runW` (`speed/24` clamped `0.6..1.4`). Always restore `HipHeight`/`WalkSpeed` on dismount, `Died`, and `CharacterRemoving`.

### Emotes and Social Animation
- Built-in API: `GuiService:SetEmotesMenuOpen`, `HumanoidDescription:SetEmotes`/`SetEquippedEmotes` (max `8`), `Humanoid:PlayEmoteAsync(name)` (wrap in `pcall`; requires default `Animate` script alive, and custom `Movement` loco buries `Core` emotes). `SetCoreGuiEnabled(EmotesMenu, false)` hides the wheel but not `/e`.
- Custom emotes: `Action` priority, `Emoting = true`, cancel (`0.15 s` fade) on `MoveDirection.Magnitude > 0.1`, combat, dash, damage, `Sit`, or `CutsceneLock`. Synced social moments use server attribute `"<userId>:<index>:<serial>"` + `GetServerTimeNow()` (`TimePosition = (now - t0) % Length`). Never trust replicated character animations for gameplay state; release `GuiService.SelectedObject` when closing gamepad wheels.

## Cutscenes Camera FX Ultimates and VFX Timing

### Additive Camera FX and Scriptable Cutscenes
- `PlayerModule` owns `RenderPriority.Camera` (`200`). Use **additive** FX for everyone and `Scriptable` ONLY for the ultimate caster and intros (never steal onlooker cameras).
- **Zero-drift undo/redo pattern:** Remove applied camera offset at `Camera - 1` (`camera.CFrame *= applied:Inverse()`), apply summed finite envelopes + `trauma^2` Perlin shake (`math.noise(now * 16, seed)`, linear decay `1.45/s`, `2.6 deg` base) at `Camera + 1` (ult cam at `Camera + 4`). Envelopes modify translation + roll only (`FOV +-12`, `Offset 1.6` studs, `Roll +-4 deg`) and end at exact `0`. Single FOV owner combines all sources into one `Camera.FieldOfView` write.
- Climax order: Hit-stop -> `1–2` impact frames (`1/30 s` each) -> FOV kick at half hit-stop -> **shake starts when freeze ends** -> blur (`0.09 s`) -> color punch (`0.35 s`). Under `GuiService.ReducedMotionEnabled`: gameplay FX = `0.5x` FOV only; ult cam = no impact frames/blur, `0.3x` shake, `0.25x` kick, `0.5x` FOV; ability hit-stop off.
- Mobile-safe letterbox `ScreenGui`: `IgnoreGuiInset = true`, `ScreenInsets = None`, `SafeAreaCompatibility = None`, `ClipToDeviceSafeArea = false` (`3.5–7.5%` additive, `9.5–12%` cutscene).
- **Mandatory `Scriptable` cutscene runner:** Set `CutsceneLock`, record which `ScreenGui`s were enabled (restore only those), blend back over `0.55 s` to saved base FOV/zoom, and hook `Died:Once`, `CharacterRemoving:Once`, weapon swap, hijack, and a **`0.2 s` watchdog** (`> 0.6 s` stall or `> total + 2 s`). Wall avoidance snaps in immediately and eases out.

### Cinematic Ultimates Anchor Contract
- Shared `compute(castCF, spec)` (`fwd`, `right`, optional `up` else floor raycast `+20..-80`) aligns 4 owners with `0.00` center drift: server pulls before damage (`t = 0.15`, `pullOnly = true`, `0.7 s` glide, stack `<= 1.5` studs) and sets `FinisherAnchor`/`UltAnchorT`; enemies hold via `CaughtSeq`/`CaughtClimax` (caster queries `localClimax`, onlookers use server time; `spec.t == climax marker`); ult camera frames anchor (tiered Epic->Eternal: FOV `-3/+5` to `-8/+14`, trauma `0.40` to `0.95`, caster cutscene `1–2` action shots + camera-time slow-mo `0.32x..0.16x` that never alters server time); VFX draws at anchor and suppresses duplicate kit shakes via `Gate()`.

### Marker-Synced VFX and Audio Peak Timing
- Hang body VFX off markers (track time), pre-scheduled timelines off wall clock (protected by catch-up hit-stop), and server events off `GetServerTimeNow()`. Token-guard every `task.delay(markTime / speed - offset)` and skip `KitUpper` tracks.
- **Trails vs Crescents:** Always call `Trail:Clear()` before enabling on `TrailOn`/`TrailOff` (prevents body-crossing streaks). Trails work for arcs `< 120 deg`; use directional **slash crescents** (`~15` studs at `1.6x`, `0.1–0.3 s` fade) for wide sweeps. Afterimages only above `26 studs/s` (`0.05 s` spacing, max `10`; finisher `3` ghosts `0.035 s` apart starting `0.06 s` pre-hit).
- **Readability budgets:** `1` live ground disc, `3` large pieces, `<= 35%` screen share (`55%` ult), `>= 0.75` transparency on camera-to-head line (`0.85` inside), life `<= 1.4 s` (`2.2` floor / `2.8` ult), `2` lights/kit, `16` emitters/kit, `3,200` particles/`2 s` (`5,600` ult caster; onlookers half; manually thin `:Emit()` by graphics quality). Deduplicate overlapping systems with `claim(char, {"climax"}, dur)`.
- **Sound peak alignment:** Measure audio onset/peak (e.g. scrape `0.37 s`, swish `0.13 s`) and start at `beatAt - peak` (if late, seek `sound.TimePosition = math.min(-startIn, peak)` before `:Play()`).

## Animation Controller Module and Stand-Aside Flags

Give every joint set **one owner at a time** per character model (created in `StarterCharacterScripts` / `CharacterAdded`, tagged to prevent double-init on hot reload).

### Priority Convention & Stand-Aside Architecture
- **Production priorities:** Locomotion (`Movement`), weapon carry arm-only (`Action`), equip flourishes / weapon-part clips (`Action2`, `0.06 s` fade), abilities & attacks (`Action4`, `0.05 s` fade-in).
- **Stand-aside flags:** Instead of external systems calling `Stop()` on tracks they do not own (which the controller would restart next frame), they set character attributes (`KitControl`, `CutsceneLock`, `Ragdoll`, `BladeUnheld`). The controller watches these attributes plus `root.Anchored` and `HumanoidStateType` (`Physics`, `PlatformStanding`, `Dead`), fades its locomotion loop to weight `0` (keeping it playing in phase), stops active actions/fidgets, refuses new plays, and fades weight back to `1` when clear.
- **Step in `RunService.PreAnimation`:** Runs immediately before the engine evaluates animations so track/weight/speed changes take effect this frame.

```lua
--!strict
-- Core gait hysteresis, rate throttling, and upper-body action dispatch (built on AnimPlay)
local function chooseGait(self, speed: number): string
	local L = self.config.loco
	local h = L.hysteresis or 1.5 -- studs/s deadband prevents flicker at gait boundaries
	local thresholds = { 0, L.walkAt or 1, L.jogAt or 16, L.runAt or 38 }
	local names = { L.idle, L.walk, L.jog, L.run }
	local cur = 1
	for i = 1, 4 do if names[i] == self.locoName then cur = i end end
	local best = 1
	for i = 2, 4 do
		if names[i] then
			local th = thresholds[i] + (i > cur and h or -h)
			if speed >= th then best = i end
		end
	end
	return names[best] :: string
end

-- Throttle AdjustSpeed (>3% delta) to avoid network noise on replicated characters
local function updateRate(self, speed: number)
	local tr, def = self.locoTrack, self.config.clips[self.locoName]
	if not (tr and def) then return end
	local rate = (def.groundSpeed and def.groundSpeed > 0)
		and math.clamp(speed / def.groundSpeed, self.config.loco.rateMin or 0.6, self.config.loco.rateMax or 1.8) or 1
	if math.abs(rate - self.lastRate) / math.max(self.lastRate, 1e-3) > 0.03 then
		tr:AdjustSpeed(rate); self.lastRate = rate
	end
end

-- Action play: replaces running action only if higher priority or interruptible; uses upperId while moving
function AnimController.play(self, name: string, opts): boolean
	if self.destroyed or self.aside then return false end
	local def = self.config.clips[name]
	local rank = AnimPlay.rank(def.priority)
	local cur = self.action
	if cur and not cur.done then
		if not cur.interruptible and rank <= cur.rank then return false end
		cur.done = true; cur.cancel(def.fade or 0.08)
		if cur.onDone then cur.onDone(false) end -- callbacks must never yield; task.spawn long work
	end
	local id = (def.upperId and self:_speed() > 1) and def.upperId or def.id
	-- call AnimPlay.play(self.animator, id, ...) and store ActionState
	return true
end
```

### Tuned Numbers & Production Edge Cases
- **Reference tuning:** Ground speeds `11 / 22 / 64` studs/s (`Walk / Jog / Run`), switches at `16` and `38` studs/s (`±1.5` hysteresis), fall after `> 0.15 s` airborne, interruptible land after `> 0.3 s` airborne, first idle fidget after `10 s` still then `16–26 s` (never repeating `lastFidget`, suppressed during combat/actions), `fade = 0.2 s`.
- **Horizontal speed only:** Compute `Vector3.new(v.X, 0, v.Z).Magnitude` (never 3D speed, which plays Run while falling). On moving platforms/conveyors, subtract floor velocity or use `Humanoid.MoveDirection * WalkSpeed`.
- **WalkSpeed buffs & combo latency:** Recompute gait thresholds when `WalkSpeed` changes. On the server, allow combo-window requests within `window + clamp(RTT / 2, 0, 0.15 s)`.
- **NPC scaling:** At `100+` NPCs, use the server-attribute + client-animator hybrid instead of server-side tracks.

## Enemy Client Animator and Attribute Sync Module

Never play tracks on the server for large enemy counts: the server writes compact attributes and uses exported marker times from data for gameplay, while every client plays clips locally via `workspace:GetServerTimeNow()`.

### Server Attribute Protocol (Commit-Last Pattern)
Write `AnimSerial` (and `Dead`) **last** so clients re-read a consistent snapshot on `GetAttributeChangedSignal`:
- `Kind` (string), `AnimClip` (string, `""` = locomotion), `AnimT0` (number, `GetServerTimeNow() - offset / speed` for mid-clip combo joins), `AnimSpeed` (number), `AnimLoop` (boolean), `AnimSerial` (number, commit flag).
- Overlays & flinches: `AnimLayer` + `AnimLayerT0`; `Hurt` + `HurtSerial` (skipped when current clip has `noFlinch = true`, e.g. caught/stunned).
- Death: `DeadT0` written before `Dead = true`; death clip freezes at `Length - 1e-3` via `AdjustSpeed(0)` so it never fades back to idle.

```lua
--!strict
-- Client synced playback: handles late joiners, streaming, LOD wake, and async clip loading
local function playSynced(tr: AnimationTrack, t0: number, speed: number, loop: boolean, hold: boolean, fade: number)
	tr.Looped = loop
	tr:Play(fade, 1, speed)
	local function seek()
		if not tr.IsPlaying or tr.Length <= 0 then return end
		local elapsed = math.max(0, (workspace:GetServerTimeNow() - t0) * speed)
		if loop then tr.TimePosition = elapsed % tr.Length
		elseif elapsed < tr.Length then tr.TimePosition = elapsed
		elseif hold then tr.TimePosition = tr.Length - 1e-3; tr:AdjustSpeed(0)
		else tr:Stop(0) -- finished one-shot: never replay for late joiners
		end
	end
	if tr.Length > 0 then seek()
	else task.spawn(function()
		local dl = os.clock() + 5
		while tr.Length <= 0 and os.clock() < dl do task.wait() end
		seek()
	end) end
end
```

### LOD, Scaling, and Production Gotchas
- **CollectionService + Streaming:** Tag enemies (`"Enemy"`), `WaitForChild` `HumanoidRootPart` and `AnimationController.Animator` on stream-in, hook cosmetic markers (`Step`, `FX_*`) gated by `FX_RANGE = 150` studs, and sleep all tracks beyond `SLEEP_RANGE = 400` studs (`~60%` radius on touch devices, checked every `0.5 s` staggered). Release cached tracks after prolonged sleep/stream-out to bound memory.
- **Speed & scale rules:** Never play enemy clips below `1x` (except stagger at `0.5x`). Scale locomotion `groundSpeed * model:GetScale()` (or slow walks by `0.85 / sqrt(scale)`), clamped `0.7–1.6x`. Strip root yaw from turn clips (server rotates `HumanoidRootPart`).
- **Boss & fairness rules:** Boss dodge i-frames `0.40 s`, warnings/combo links `>= 0.5 s`, markers locked `>= 0.45 s` before impact; add a timeout fallback pose on boss intros so slow devices never soft-lock. Never expose secret target picks in public attributes before telegraphing; never spawn gameplay projectiles from client `Proj` markers.

## Camera Shake Envelopes Impact Flashes and Phone Letterbox

Gameplay camera FX must be **additive** (never `CameraType.Scriptable`), **removed before** the camera module runs (`Camera.Value - 1`), and **applied after** (`Camera.Value + 1`) so offsets never accumulate into drift. Always read `workspace.CurrentCamera` per frame (never cache at require time).

### Envelope Math, Caps, and `ReducedMotionEnabled`
- **Attack/Hold/Release envelope:** Smoothstep attack `u*u*(3-2*u)` -> hold `1` -> quadratic release `(1 - t/r)^2` ending at exact `0`. Cancelling jumps into release from current level so there is no pop.
- **Trauma² + `math.noise`:** Square trauma (`s = tr * tr`) so light hits barely shake and heavy hits punch; sample `math.noise(seed, t * freq, channel)` (unique seed per effect; `freq = 18` desktop, `12–14` on 30 FPS phones) instead of frame-rate-dependent `math.random`.
- **Translation + roll only:** Never pitch/yaw for shake (moves the crosshair). In first person or shift lock, avoid large `+X` kicks; use FOV and roll only when fully zoomed in.
- **Hard caps:** `CAP_FOV = ±12°`, `CAP_OFFSET = 1.6` studs (`SHAKE_OFFSET = 0.6`), `CAP_ROLL = ±4°` (`SHAKE_ROLL = 2.5°`). Under `GuiService.ReducedMotionEnabled`, halve FOV only and zero offset/roll/blur/flashes. Suppress completely during cutscenes, death cams, and spectating.

```lua
--!strict
-- Remove before default camera, apply after (prevents drift; bind all custom cameras with explicit priority)
RunService:BindToRenderStep("CameraFXRemove", Enum.RenderPriority.Camera.Value - 1, function()
	local cam = workspace.CurrentCamera
	if applied.fov ~= 0 then cam.FieldOfView -= applied.fov end
	if applied.cf ~= CFrame.identity then cam.CFrame = cam.CFrame * applied.cf:Inverse() end
	applied.cf, applied.fov = CFrame.identity, 0
end)

RunService:BindToRenderStep("CameraFXApply", Enum.RenderPriority.Camera.Value + 1, function()
	-- sum active envelopes -> clamp FOV/offset/roll -> respect ReducedMotionEnabled -> apply:
	local cf = CFrame.new(offset) * CFrame.Angles(0, 0, roll)
	cam.CFrame = cam.CFrame * cf
	cam.FieldOfView += fov
	applied.cf, applied.fov = cf, fov
end)
```

### Measured Presets, Impact Flashes, and Notched-Phone Letterbox
- **Presets:** `Dash` (`attack=0.06, release=0.25, fov=+9, offset=(0,0,0.7), roll=2.5°` + `blur=5` for `0.1 s` on high graphics only); `Jump` (`attack=0.05, hold=0.05, release=0.3, fov=+3, offset=(0,-0.35,0)`); `HitLight` (`hold=0.02, release=0.12, trauma=0.35`); `HitHeavy` (`hold=0.04, release=0.25, trauma=0.7, fov=-2`); `Landing` (`offset=(0,-1.2,0), trauma=0.4`, scaled quadratically by `fallSpeed` from `45` to `140` studs/s). Distance falloff `playAt(e, pos, inner, outer)` measures from `Camera.CFrame.Position`, scaling by `k*k` (send world shakes only for large events).
- **Impact flashes (`ColorCorrectionEffect`):** Time with `os.clock()` / `task.delay(0.08)` (never frame counts); white flash `Brightness=0.6, Contrast=0.4`, mono `Saturation=-1, Contrast=0.6`, tween back over `0.12 s`. Always gate behind `ReducedMotionEnabled` and a user flashing toggle.
- **Notched-phone letterbox:** Set all four on the `ScreenGui`: `IgnoreGuiInset = true`, `ScreenInsets = Enum.ScreenInsets.None`, `ClipToDeviceSafeArea = false`, `SafeAreaCompatibility = Enum.SafeAreaCompatibility.None`, `ResetOnSpawn = false`, and exclude the top/bottom frames from UI scalers.
