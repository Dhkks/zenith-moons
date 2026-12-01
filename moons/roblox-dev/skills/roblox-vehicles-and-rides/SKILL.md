---
name: roblox-vehicles-and-rides
description: Build Roblox cars, boats, aircraft, multi-seat vehicles, theme park rides, and racing AI with raycast or constraint suspension, Ackermann steering, arcade drifting, torque curves, buoyancy, flight models, Input Action System controls, damage/wreck states, garage spawners, StreamingEnabled safety, and server anti-exploit validation. Use for vehicles, cars, suspension, drifting, boats, planes, helicopters, coasters, ziplines, elevators, or vehicle anti-cheat.
---

# Roblox Vehicles and Rides

Build responsive, stable Roblox vehicles and rides by calibrating forces to Roblox gravity (`196.2 studs/s^2`), keeping driver physics local while validating envelopes on the server, and handling `StreamingEnabled` before cars move fast.

## When to use

- Building arcade or sim-lite cars (raycast suspension vs constraint builds), boats, aircraft, helicopters, or multi-seat combat vehicles.
- Tuning suspension stiffness/damping, centre of mass, anti-roll bars, Ackermann steering, slip-angle tyres, drifting, or automatic gearboxes.
- Building roller coasters, elevators, cable cars, ziplines, or spline-following racing AI.
- Fixing flipping cars, vehicle streaming holes, parked-car fling exploits, or touch/gamepad driving controls.

## Rules

- **Choose chassis by speed and physics need.** Use raycast suspension (single rigid root + 4 `VectorForce` corners) for racing and high speeds (`>120 studs/s`); use constraint wheels (`PrismaticConstraint`/`SpringConstraint`/`HingeConstraint`) for off-road crawling, physical collisions, and towing. Avoid legacy `VehicleSeat` hinge-surface drive and deprecated `Body*` movers.
- **Keep centre of mass low and colliders clean.** Put real mass on an invisible low box root, mark body panels `Massless = true`, and use smooth cylinder/ball wheel colliders with `NoCollisionConstraint` against the chassis.
- **Give network ownership only to the active driver.** Keep idle/parked vehicles at `SetNetworkOwner(nil)` or anchored (never leave auto ownership on parked cars). Re-apply `SetNetworkOwner` immediately after unanchoring.
- **Match ride driver to motion type.** Use a shared `workspace:GetServerTimeNow()` clock for client-driven coasters, server-owned `PrismaticConstraint` servos for standing elevators, and rider-client movers with server arrival audits for ziplines.
- **Prepare for `StreamingEnabled` early.** Set vehicle templates to `ModelStreamingMode = Atomic`, add `PersistentPerPlayer` for the active driver, and stream ahead with `Player:AddReplicationFocus` or `RequestStreamAroundAsync` before teleports.

## Workflow

1. **Inspect vehicle templates and seats.** Use `search_game_tree` and `inspect_instance` to verify templates live in `ServerStorage`, have one `VehicleSeat` (`Role = "Driver"`), plain `Seat` instances for passengers/gunners, and `ModelStreamingMode = Atomic`.
2. **Author shared specs and server authority.** Use `multi_edit` to place vehicle/engine specs in `ReplicatedStorage` and build server-side spawner, ownership, damage/wreck, self-righting, and speed/hover validation modules.
3. **Implement client physics and multi-device controls.** Use `multi_edit` to run suspension, steering, engine/gearbox, or flight/buoyancy on `RunService.PreSimulation` (or `RunService:BindToSimulation` under Server Authority) driven by `VehicleSeat.ThrottleFloat`/`SteerFloat` or `InputContext`/`InputAction`.
4. **Test physics stability, streaming, and exploits.** Run `start_stop_play` with `execute_luau` telemetry and `video_capture` to verify cornering, ramps, self-righting, seat exit clearance, streaming at top speed, and `get_console_output`.

## References

- Chassis choice, constraint suspension math, CoM, anti-roll, and self-righting: notes title="Roblox Vehicles and Rides reference" section="Chassis Selection Constraints and Suspension"
- Ackermann steering, slip-angle tyres, drifting, engine RPM, and gearbox curves: notes title="Roblox Vehicles and Rides reference" section="Steering Drifting Engine and Gearbox"
- Boats, buoyancy, waves, aircraft flight tiers, and coasters/elevators/ziplines: notes title="Roblox Vehicles and Rides reference" section="Boats Aircraft and Theme Park Rides"
- Multi-seat roles, touch/gamepad Input Actions, damage/wreck states, and garage spawner: notes title="Roblox Vehicles and Rides reference" section="Multi-Seat Controls Damage and Garage"
- Ownership policy, server driving anti-cheat, StreamingEnabled, and racing AI: notes title="Roblox Vehicles and Rides reference" section="Vehicle Authority Streaming and Racing AI"
