"""How much a held weapon shakes, on a saved weapon take (main session, Dec 2; owner: "make sure weapons dont shake").
Each frame, the weapon's direction and its roll about its own length, in the world (as a camera sees them), against
the same path smoothed over a few frames (a Gaussian, sigma 2 frames at 60 fps): what's left is shake. A real swing
stays: it is smooth, so its smoothed path follows it. Changes nothing.
  blender -b <take - with weapon.blend> -P shake_check.py -- [--json out.json]
Prints, per figure: the direction's and the roll's residual (degrees: median, 95%, most) and the frames past 2 / 6."""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
s = bpy.context.scene
FWD, SIDE = Vector((0, -1, 0)), Vector((0, 0, 1))


def gauss(a, sigma=2.0):
    k = np.exp(-0.5 * (np.arange(-6, 7) / sigma) ** 2)
    k /= k.sum()
    pad = np.pad(a, ((6, 6), (0, 0)), mode="edge")
    return np.array([(pad[i:i + 13] * k[:, None]).sum(0) for i in range(len(a))])


out = {}
for name in ("R15_Weapon", "R6_Weapon", "Manny_Weapon"):
    w = bpy.data.objects.get(name)
    if w is None:
        continue
    D, E, ok = [], [], []
    for f in range(s.frame_start, s.frame_end + 1):
        s.frame_set(f)
        M = w.matrix_world.to_3x3()
        if abs(M.determinant()) < 1e-9:  # put away in a hand-off
            D.append((0, 0, 1)); E.append((1, 0, 0)); ok.append(False)
            continue
        M = M.normalized()
        D.append(tuple(M @ FWD)); E.append(tuple(M @ SIDE)); ok.append(True)
    D, E, ok = np.array(D), np.array(E), np.array(ok)
    Ds = gauss(D)
    Ds /= np.linalg.norm(Ds, axis=1, keepdims=True)
    dres = np.degrees(np.arccos(np.clip((D * Ds).sum(1), -1, 1)))
    # roll: the side axis about the (own) direction, against its smoothed self
    Ep = E - D * (E * D).sum(1, keepdims=True)
    Ep /= np.maximum(1e-9, np.linalg.norm(Ep, axis=1, keepdims=True))
    Es = gauss(Ep)
    Es = Es - D * (Es * D).sum(1, keepdims=True)
    Es /= np.maximum(1e-9, np.linalg.norm(Es, axis=1, keepdims=True))
    rres = np.degrees(np.arccos(np.clip((Ep * Es).sum(1), -1, 1)))
    # frames next to a put-away gap read the gap's placeholder: leave them out
    near_gap = np.convolve(~ok, np.ones(13), mode="same") > 0
    use = ok & ~near_gap
    speed = np.r_[0, np.degrees(np.arccos(np.clip((D[1:] * D[:-1]).sum(1), -1, 1)))]
    # edge first? at the tip, the motion across the blade's own line against the edge's axis (1: the edge leads)
    G = []
    for f in range(s.frame_start, s.frame_end + 1):
        s.frame_set(f)
        G.append(tuple(w.matrix_world.translation))
    G = np.array(G)
    reach = max(((w.matrix_world @ v.co) - w.matrix_world.translation).length for v in w.data.vertices)
    tip = G + D * reach
    v = np.zeros_like(tip)
    v[1:-1] = (tip[2:] - tip[:-2]) * (s.render.fps / 2.0)
    vp = v - D * (v * D).sum(1, keepdims=True)
    sp_ = np.linalg.norm(vp, axis=1)
    fast = use & (sp_ > 10.0)  # studs a second at the tip: a swing
    align = np.abs((Ep * (vp / np.maximum(1e-9, sp_[:, None]))).sum(1))
    if fast.sum():
        print(f"EDGE {name}: {int(fast.sum())} swing frames; edge leads (|cos| > 0.9) on {100 * (align[fast] > 0.9).mean():.0f}%, "
              f"flat leads (< 0.5) on {100 * (align[fast] < 0.5).mean():.0f}%, mean {align[fast].mean():.2f}", flush=True)
    r = dict(frames=int(use.sum()),
             dir_median=float(np.median(dres[use])), dir_p95=float(np.percentile(dres[use], 95)),
             dir_max=float(dres[use].max()), dir_over_2=int((dres[use] > 2).sum()),
             roll_median=float(np.median(rres[use])), roll_p95=float(np.percentile(rres[use], 95)),
             roll_max=float(rres[use].max()), roll_over_6=int((rres[use] > 6).sum()),
             speed_p95_deg_per_frame=float(np.percentile(speed[use], 95)))
    slow = use & (speed < 3.0)  # held, not swung: here any wobble is shake
    Gs = gauss(G)
    gres = np.linalg.norm(G - Gs, axis=1)  # the weapon's own point (where the hand holds it) against its smooth path
    if slow.sum():
        r.update(slow_grip_p95=float(np.percentile(gres[slow], 95)), slow_grip_max=float(gres[slow].max()))
        print(f"HAND {name}: held, the grip's wobble 95% {r['slow_grip_p95']:.3f} most {r['slow_grip_max']:.3f} studs",
              flush=True)
    if slow.sum():
        r.update(slow_frames=int(slow.sum()), slow_dir_p95=float(np.percentile(dres[slow], 95)),
                 slow_dir_max=float(dres[slow].max()), slow_roll_p95=float(np.percentile(rres[slow], 95)),
                 slow_roll_max=float(rres[slow].max()))
        bad = np.where(slow & ((dres > 1.0) | (rres > 3.0)))[0] + s.frame_start
        runs = []
        for f in bad:
            if runs and f - runs[-1][1] <= 3:
                runs[-1][1] = int(f)
            else:
                runs.append([int(f), int(f)])
        r["slow_shake_runs"] = runs
        print(f"HELD {name}: {int(slow.sum())} slow frames; direction 95% {r['slow_dir_p95']:.2f} most {r['slow_dir_max']:.1f}; "
              f"roll 95% {r['slow_roll_p95']:.2f} most {r['slow_roll_max']:.1f}; wobbling {len(bad)} frames in {runs[:10]}",
              flush=True)
    out[name] = r
    print(f"SHAKE {name}: direction {r['dir_median']:.2f} / {r['dir_p95']:.2f} / {r['dir_max']:.1f} deg, "
          f"{r['dir_over_2']} frames past 2;  roll {r['roll_median']:.2f} / {r['roll_p95']:.2f} / {r['roll_max']:.1f}, "
          f"{r['roll_over_6']} past 6;  swing speed 95% {r['speed_p95_deg_per_frame']:.1f} deg/frame", flush=True)
if "--json" in argv:
    json.dump(out, open(argv[argv.index("--json") + 1], "w"), indent=1)
