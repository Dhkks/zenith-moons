"""Bring an existing weapon-fit.json up to weapon_fit.py's on-screen test for the other hand (main session, Dec 2),
without fitting again: the test is made after the directions are chosen and changes none of them.
  python -P two_hands_update.py <keypoints.npz> <weapon-fit.json> [...more pairs]
Frames SAM missed are filled from their neighbours, as in the fit."""
import sys, json, math
import numpy as np

MHR = {"right": dict(wrist=41, mcp=(28, 32, 36, 40)), "left": dict(wrist=62, mcp=(49, 53, 57, 61))}


def fist(P, h):
    return 0.35 * P[h["wrist"]] + 0.65 * P[list(h["mcp"])].mean(0)


def on_screen(p2, P, f2, f3, theta, K, o):  # the same as weapon_fit.on_screen
    mpp = f3[2] / K[0, 0]
    u = np.array([math.cos(theta), math.sin(theta)])
    r2 = fist(p2, o) - f2
    along = float(r2 @ u) * mpp
    off = float(abs(r2[0] * u[1] - r2[1] * u[0])) * mpp
    gap = float(np.linalg.norm(fist(P, o) - f3))
    return bool(off < 0.08 and -0.45 < along < 0.75 and gap < 0.35), along


args = sys.argv[1:]
for npz, fj in zip(args[0::2], args[1::2]):
    S = np.load(npz)
    fit = json.load(open(fj, encoding="utf-8"))
    h = MHR[fit.get("hand", "right")]
    o = MHR["left" if fit.get("hand", "right") == "right" else "right"]
    K = S["K"].astype(float)
    kp2 = S["pred_keypoints_2d"].astype(float).copy()
    P3 = (S["pred_keypoints_3d"].astype(float) + S["pred_cam_t"].astype(float)[:, None, :]).copy()
    ok = S["ok"].astype(bool) & np.isfinite(kp2).all(axis=(1, 2)) & np.isfinite(P3).all(axis=(1, 2))
    n = min(len(kp2), len(fit["frames"]))
    good = np.where(ok[:n])[0]
    for arr in (kp2, P3):
        for j in range(arr.shape[1]):
            for c in range(arr.shape[2]):
                arr[:n, j, c] = np.interp(np.arange(n), good, arr[good, j, c])
    before = sum(1 for fr in fit["frames"] if fr.get("other_on"))
    added = 0
    for fr in fit["frames"][:n]:
        i = fr["frame"]
        on3 = bool(fr.get("other_on_3d", fr.get("other_on")))
        on2, along2 = on_screen(kp2[i], P3[i], fist(kp2[i], h), fist(P3[i], h), math.radians(fr["theta_deg"]), K, o)
        if on2 and not on3:
            d = fr["dir_cam"]
            fr["other_along"] = float(np.clip(along2 / max(0.6, math.hypot(d[0], d[1])), -0.45, 0.75))
            added += 1
        fr["other_on"], fr["other_on_3d"], fr["other_on_screen"] = bool(on3 or on2), on3, on2
    json.dump(fit, open(fj, "w", encoding="utf-8"))
    print(f"{fj}: other hand on {before} -> {sum(1 for fr in fit['frames'] if fr['other_on'])} frames "
          f"({added} from the picture)", flush=True)
