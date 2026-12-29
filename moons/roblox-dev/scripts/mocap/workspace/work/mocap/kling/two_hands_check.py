"""How often the other fist lies on the weapon's line in the picture (main session, Dec 2).
The fit's other_on asks for the other fist within 0.10 m of the weapon's lifted 3D line; on a long two-handed grip
a wrong lean throws that off. This measures the same thing on screen: the other fist's distance from the 2D line
through the weapon fist at the fit's angle, in metres at the fist's depth, and its place along that line.
  python -P two_hands_check.py <keypoints.npz> <weapon-fit.json> [right|left]"""
import sys, json, math
import numpy as np

S = np.load(sys.argv[1])
fit = json.load(open(sys.argv[2], encoding="utf-8"))
hand = sys.argv[3] if len(sys.argv) > 3 else fit.get("hand", "right")
MHR = {"right": dict(wrist=41, mcp=(28, 32, 36, 40)), "left": dict(wrist=62, mcp=(49, 53, 57, 61))}
h, o = MHR[hand], MHR["left" if hand == "right" else "right"]
K = S["K"].astype(float)
kp2 = S["pred_keypoints_2d"].astype(float)
P3 = S["pred_keypoints_3d"].astype(float) + S["pred_cam_t"].astype(float)[:, None, :]


def fist(P, hh):
    return 0.35 * P[hh["wrist"]] + 0.65 * P[list(hh["mcp"])].mean(0)


rows = []
for fr in fit["frames"]:
    i = fr["frame"]
    if i >= len(kp2) or not np.isfinite(kp2[i]).all() or not np.isfinite(P3[i]).all():
        continue
    a2, b2 = fist(kp2[i], h), fist(kp2[i], o)
    z = fist(P3[i], h)[2]
    m_per_px = z / K[0, 0]
    t = math.radians(fr["theta_deg"])
    u = np.array([math.cos(t), math.sin(t)])
    rel = b2 - a2
    along = float(rel @ u) * m_per_px
    off = float(abs(rel[0] * u[1] - rel[1] * u[0])) * m_per_px
    gap3 = float(np.linalg.norm(fist(P3[i], o) - fist(P3[i], h)))
    rows.append((i, fr.get("two_hands"), fr.get("other_on"), round(off, 3), round(along, 3), round(gap3, 3)))
two = [r for r in rows if r[1]]
on2d = [r for r in rows if r[3] < 0.08 and -0.45 < r[4] < 0.75 and r[5] < 0.35]
print(f"frames {len(rows)}; fists within 0.25 m (two_hands) {len(two)}; fit's other_on {sum(1 for r in rows if r[2])}; "
      f"on the line on screen (off < 0.08 m, along -0.45..0.75, fists within 0.35 m) {len(on2d)}")
runs, cur = [], []
for r in rows:
    if r in on2d:
        cur.append(r[0])
    elif cur:
        runs.append((cur[0], cur[-1])); cur = []
if cur:
    runs.append((cur[0], cur[-1]))
print("on screen runs (video frames):", runs)
print("sample two-handed frames (frame, two, other_on, off m, along m, gap m):", two[::max(1, len(two) // 12)])
