"""Proportion calculator for vehicles, characters, furniture, stairs, doors, and containers.

All functions return heuristic starting dimensions as a dict; pass **overrides to adjust any key.
By default unit="studs" (1 stud = 0.28 m); pass unit="m" for meters. Counts and angles are never scaled.
"""

METERS_PER_STUD = 0.28
STUDS_PER_METER = 1.0 / METERS_PER_STUD


def _unit_scale(unit: str) -> float:
    u = unit.lower()
    if u in ("stud", "studs"):
        return STUDS_PER_METER
    if u in ("m", "meter", "meters"):
        return 1.0
    raise ValueError(f"unsupported unit '{unit}' (use 'studs' or 'm')")


def _convert_linear(out: dict, unit: str, skip: set[str]) -> dict:
    s = _unit_scale(unit)
    if s == 1.0:
        return out
    return {k: (v * s if k not in skip and isinstance(v, (int, float)) else v) for k, v in out.items()}


def car_proportions(length: float, category: str = "sedan", unit: str = "studs", **overrides) -> dict:
    """Return suggested part dimensions from overall vehicle length (sedan/suv/bus/truck)."""
    presets = {
        "sedan": dict(
            width=0.37, height=0.30, wheelbase=0.58,
            wheel_d_of_h=0.44, wheel_w_of_d=0.35,
            grille_w_of_w=0.55, grille_h_of_h=0.20,
            head_w_of_w=0.18, head_h_of_h=0.10,
            ground_clear_of_h=0.10, doors=4,
        ),
        "suv": dict(
            width=0.38, height=0.38, wheelbase=0.60,
            wheel_d_of_h=0.40, wheel_w_of_d=0.36,
            grille_w_of_w=0.60, grille_h_of_h=0.24,
            head_w_of_w=0.17, head_h_of_h=0.11,
            ground_clear_of_h=0.14, doors=4,
        ),
        "bus": dict(
            width=0.24, height=0.27, wheelbase=0.50,
            wheel_d_of_h=0.30, wheel_w_of_d=0.32,
            grille_w_of_w=0.40, grille_h_of_h=0.12,
            head_w_of_w=0.10, head_h_of_h=0.06,
            ground_clear_of_h=0.08, doors=2, door_w=1.1,
        ),
        "truck": dict(
            width=0.30, height=0.45, wheelbase=0.55,
            wheel_d_of_h=0.28, wheel_w_of_d=0.38,
            grille_w_of_w=0.50, grille_h_of_h=0.16,
            head_w_of_w=0.16, head_h_of_h=0.09,
            ground_clear_of_h=0.10, doors=2, door_w=0.95,
        ),
    }
    if category not in presets:
        raise ValueError(f"car_proportions: unknown category '{category}' ({list(presets)})")
    s = _unit_scale(unit)
    r = presets[category]
    width = length * r["width"]
    height = length * r["height"]
    wheelbase = length * r["wheelbase"]
    overhang = length - wheelbase
    wheel_d = height * r["wheel_d_of_h"]
    door_w = r["door_w"] * s if "door_w" in r else wheelbase / 2 - 0.05 * s
    out = {
        "width": width,
        "height": height,
        "wheelbase": wheelbase,
        "front_overhang": overhang * 0.45,
        "rear_overhang": overhang * 0.55,
        "wheel_diameter": wheel_d,
        "wheel_width": wheel_d * r["wheel_w_of_d"],
        "door_front_w": door_w,
        "door_rear_w": door_w,
        "grille_w": width * r["grille_w_of_w"],
        "grille_h": height * r["grille_h_of_h"],
        "plate_w": 0.36 * s,
        "plate_h": 0.13 * s,
        "headlight_w": width * r["head_w_of_w"],
        "headlight_h": height * r["head_h_of_h"],
        "turn_signal_w": width * r["head_w_of_w"] * 0.35,
        "turn_signal_h": height * r["head_h_of_h"] * 0.5,
        "exhaust_d": max(0.05 * s, height * 0.05),
        "ground_clearance": height * r["ground_clear_of_h"],
        "doors": r["doors"],
    }
    out.update(overrides)
    return out


def human_proportions(
    height: float,
    gender: str = "male",
    style: str = "realistic",
    heads: float = 3.0,
    unit: str = "studs",
    **overrides,
) -> dict:
    """Return suggested human/chibi landmarks (Z=0 at sole) scaled from overall height."""
    _unit_scale(unit)
    wide = gender.lower() != "female"
    if style == "chibi":
        head_h = height / heads
        out = {
            "head_height": head_h,
            "shoulder_z": height * 0.62,
            "chest_z": height * 0.50,
            "waist_z": height * 0.42,
            "hip_z": height * 0.32,
            "knee_z": height * 0.16,
            "ankle_z": height * 0.02,
            "shoulder_width": head_h * (1.35 if wide else 1.25),
            "hip_width": head_h * (1.20 if wide else 1.30),
            "arm_length": height * 0.30,
        }
    else:
        head_h = height / 7.5
        out = {
            "head_height": head_h,
            "shoulder_z": height * 0.82,
            "chest_z": height * 0.73,
            "waist_z": height * 0.62,
            "hip_z": height * 0.50,
            "knee_z": height * 0.28,
            "ankle_z": height * 0.04,
            "shoulder_width": head_h * (2.00 if wide else 1.80),
            "hip_width": head_h * (1.55 if wide else 1.75),
            "arm_length": height * 0.44,
        }
    out["torso_length"] = out["shoulder_z"] - out["hip_z"]
    out["leg_length"] = out["hip_z"]
    out.update(overrides)
    return out


def ergonomic_reference(height: float | None = None, unit: str = "studs", **overrides) -> dict:
    """Return human ergonomic reference values (default 1.70 m or ~6.07 studs)."""
    s = _unit_scale(unit)
    h = 1.70 * s if height is None else height
    out = {
        "eye_height_standing": h * 0.93,
        "eye_height_seated": h * 0.69,
        "shoulder_height": h * 0.82,
        "elbow_height": h * 0.62,
        "reach_up": h * 1.24,
        "reach_forward": h * 0.42,
        "hand_length": h * 0.108,
        "hand_width": h * 0.045,
        "grip_diameter": 0.032 * s,
        "finger_width": 0.018 * s,
        "stride_length": h * 0.42,
        "step_over_max": h * 0.25,
    }
    out.update(overrides)
    return out


def furniture_proportions(item: str, unit: str = "studs", **overrides) -> dict:
    """Return standard ergonomic furniture dimensions (fixed real-world scale converted to unit)."""
    presets = {
        "chair": dict(seat_height=0.45, seat_depth=0.43, seat_width=0.45, back_height=0.40, back_angle_deg=100, leg_thickness=0.04),
        "table_dining": dict(height=0.74, top_thickness=0.04, knee_clearance=0.29, leg_thickness=0.06),
        "table_coffee": dict(height=0.42, top_thickness=0.035, leg_thickness=0.05),
        "sofa": dict(seat_height=0.42, seat_depth=0.58, back_height=0.62, arm_height=0.22, arm_width=0.18, cushion_thickness=0.12),
        "cabinet": dict(depth=0.35, shelf_spacing=0.30, plinth_height=0.08, door_thickness=0.02),
        "bed": dict(frame_height=0.45, mattress_thickness=0.25, headboard_height=1.0, width_single=0.90, width_double=1.50, length=2.0),
        "desk": dict(height=0.74, top_thickness=0.035, knee_clearance=0.60),
    }
    if item not in presets:
        raise ValueError(f"furniture_proportions: unknown item '{item}' ({list(presets)})")
    out = _convert_linear(dict(presets[item]), unit, skip={"back_angle_deg"})
    out.update(overrides)
    return out


def stair_proportions(total_rise: float, width: float | None = None, unit: str = "studs", **overrides) -> dict:
    """Return stair step count, riser, and tread using Blondel's law: 2*riser + tread ~= 0.63 m."""
    s = _unit_scale(unit)
    riser_target = 0.17 * s
    num_steps = max(1, round(total_rise / riser_target))
    riser = total_rise / num_steps
    tread = 0.63 * s - 2 * riser
    out = {
        "num_steps": num_steps,
        "riser_height": riser,
        "tread_depth": max(0.22 * s, tread),
        "width": (1.0 * s if width is None else width),
        "handrail_height": 0.95 * s,
        "headroom": 2.05 * s,
    }
    out.update(overrides)
    return out


def door_window_proportions(kind: str, unit: str = "studs", **overrides) -> dict:
    """Return standard door/window dimensions converted to unit."""
    presets = {
        "interior_door": dict(width=0.85, height=2.03, frame_thickness=0.05),
        "exterior_door": dict(width=0.95, height=2.10, frame_thickness=0.06),
        "window_standard": dict(width=1.0, height=1.2, sill_height=0.9, frame_thickness=0.06),
        "window_large": dict(width=1.8, height=1.6, sill_height=0.6, frame_thickness=0.07),
    }
    if kind not in presets:
        raise ValueError(f"door_window_proportions: unknown kind '{kind}' ({list(presets)})")
    out = _convert_linear(dict(presets[kind]), unit, skip=set())
    out.update(overrides)
    return out


def container_proportions(height: float, kind: str = "bottle", unit: str = "studs", **overrides) -> dict:
    """Return proportional bottle/jar section dimensions from overall height."""
    _unit_scale(unit)
    presets = {
        "bottle": dict(d_of_h=0.32, cap=0.09, neck=0.15, shoulder=0.10, base=0.02, label_bottom=0.30, label_top=0.65),
        "jar": dict(d_of_h=0.55, cap=0.14, neck=0.06, shoulder=0.08, base=0.03, label_bottom=0.25, label_top=0.75),
    }
    if kind not in presets:
        raise ValueError(f"container_proportions: unknown kind '{kind}' ({list(presets)})")
    r = presets[kind]
    out = {
        "diameter": height * r["d_of_h"],
        "cap_height": height * r["cap"],
        "neck_height": height * r["neck"],
        "shoulder_height": height * r["shoulder"],
        "base_height": height * r["base"],
        "label_band_bottom": height * r["label_bottom"],
        "label_band_top": height * r["label_top"],
    }
    out.update(overrides)
    return out
