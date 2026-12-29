"""Fit a held weapon's direction to the source video, frame by frame, for an RGB MoCap take (main session, Dec 2).

The capture's wrists don't say where a blade or a barrel points, so the weapon's direction is read from the video:

1. The capture's camera and body. FlowHMR saved a static camera (K, world_to_camera) and every frame's 3D joints and
   joint rotations in its Y-up world. Its placement drifts from the picture over a clip (depth and side), so each
   frame's projected body is first lined up with the figure in the frame: the figure is what differs from the clip's
   background (the 15th percentile of each pixel over time), and a 2D scale and shift of the projected body is searched
   for the best overlap with it.
2. 2D: from the lined-up hand, every direction (2 degrees apart) is scored by the thin straight ridge (a blade, a
   barrel) that runs along it, measured with the image's second derivative across the direction, over the length the
   weapon shows. Directions back along the forearm are left out. The direction of every frame is then chosen together
   by dynamic programming, so motion-blurred frames are bridged by their clear neighbours.
3. 3D: the 2D direction fixes a plane through the camera. Within it, how much the weapon leans toward or away from the
   camera comes from the capture's own wrist rotation (its guess at the hand), so the weapon matches the video exactly
   on screen and keeps the hand's estimate in depth.

    python weapon_fit.py <project dir> <video> <out dir> --length <m, grip to tip> [--hand right] [--alpha 30]
    python weapon_fit.py ... --check 0,24,72     # also a contact sheet of those video frames with the fit drawn on

Writes <out dir>/weapon-fit.json: per video frame, the weapon's direction in the capture's world, the 2D angle and the
lined-up hand, the evidence for it, and whether the frame was seen or bridged.
"""
import argparse, json, math, pathlib
import numpy as np
import cv2
from scipy.optimize import minimize

SMPL = dict(pelvis=0, lhip=1, rhip=2, spine1=3, lknee=4, rknee=5, spine2=6, lankle=7, rankle=8, spine3=9, lfoot=10,
            rfoot=11, neck=12, lcollar=13, rcollar=14, head=15, lshoulder=16, rshoulder=17, lelbow=18, relbow=19,
            lwrist=20, rwrist=21)
BONES = [(0, 3), (3, 6), (6, 9), (9, 12), (12, 15), (9, 16), (16, 18), (18, 20), (9, 17), (17, 19), (19, 21),
         (0, 1), (1, 4), (4, 7), (0, 2), (2, 5), (5, 8), (7, 10), (8, 11), (16, 17), (1, 2)]
RADIUS = {(0, 3): .13, (3, 6): .14, (6, 9): .15, (9, 12): .07, (12, 15): .06, (9, 16): .07, (16, 18): .055,
          (18, 20): .045, (9, 17): .07, (17, 19): .055, (19, 21): .045, (0, 1): .09, (1, 4): .075, (4, 7): .055,
          (0, 2): .09, (2, 5): .075, (5, 8): .055, (7, 10): .045, (8, 11): .045, (16, 17): .08, (1, 2): .09}
LOW = 4  # the outline fit works at a quarter of the video's size


def load_capture(project):
    project = pathlib.Path(project)
    takes = sorted(project.glob("flowhmr/people/*/person_*/takes/*/corrected_initial_joints.npz"))
    assert takes, f"no corrected take in {project}"
    take = takes[0].parent
    d = np.load(take / "corrected_initial_joints.npz")
    cam = json.loads((take / "scene_camera.json").read_text(encoding="utf-8-sig"))
    return dict(take=take, joints=d["joints"].astype(float), rot=d["rotations"].astype(float), fps=float(d["fps"]),
                W2C=np.array(cam["world_to_camera"], float), K=np.array(cam["K"], float))


def to_cam(cap, p):
    return np.asarray(p, float) @ cap["W2C"][:3, :3].T + cap["W2C"][:3, 3]


def project_cam(cap, c):
    uv = c @ cap["K"].T
    return uv[..., :2] / uv[..., 2:3]


def sample(cap, t):
    """Joints at time t (seconds), linear between capture frames; rotations from the nearer frame."""
    x = t * cap["fps"]
    n = len(cap["joints"])
    i0 = int(np.clip(math.floor(x), 0, n - 1))
    i1 = min(i0 + 1, n - 1)
    a = float(np.clip(x - i0, 0, 1))
    return cap["joints"][i0] * (1 - a) + cap["joints"][i1] * a, cap["rot"][i0 if a < 0.5 else i1]


def prior_dir(R, hand="right", alpha=30.0):
    """The hand's own guess at the weapon: out of the thumb side of the fist, leaning toward the fingers by alpha.
    SMPL's rest pose has the right arm along -X, palm down (-Y), thumb forward (+Z); the left arm along +X."""
    a = math.radians(alpha)
    if hand == "right":
        return R[SMPL["rwrist"]] @ np.array([-math.sin(a), 0.0, math.cos(a)])
    return R[SMPL["lwrist"]] @ np.array([math.sin(a), 0.0, math.cos(a)])


def read_video(video):
    """Every frame at half size (HALF); coordinates elsewhere stay in full-size pixels."""
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(cv2.resize(fr, (fr.shape[1] // HALF, fr.shape[0] // HALF), interpolation=cv2.INTER_AREA))
    cap.release()
    return frames, fps


HALF = 2


# ---------- 1. line the projected body up with the figure ----------

def body_mask(uv, z, cap, shape, s, tx, ty, c):
    """Capsules of the projected body at 1/LOW size after scaling by s about c and shifting by (tx, ty) (full px)."""
    m = np.zeros(shape, np.uint8)
    p = ((uv - c) * s + c + (tx, ty)) / LOW
    f = cap["K"][0, 0] / LOW
    for a, b in BONES:
        r = max(1, int(round(RADIUS[(a, b)] * f * s / (0.5 * (z[a] + z[b])))))
        cv2.line(m, (int(p[a, 0]), int(p[a, 1])), (int(p[b, 0]), int(p[b, 1])), 1, 2 * r, cv2.LINE_8)
    hr = max(2, int(round(0.11 * f * s / z[SMPL["head"]])))
    cv2.circle(m, (int(p[SMPL["head"], 0]), int(p[SMPL["head"], 1])), hr, 1, -1)
    return m


def iou(m, F, Fsum):
    inter = float((F * m).sum())
    return inter / (m.sum() + Fsum - inter + 1e-6)


def fit_outline(cap, frames, fps):
    q = LOW // HALF
    small = [cv2.cvtColor(cv2.resize(f, (f.shape[1] // q, f.shape[0] // q), interpolation=cv2.INTER_AREA),
                          cv2.COLOR_BGR2GRAY).astype(np.float32) for f in frames]
    bg = np.percentile(np.stack(small[::2]), 15, axis=0)
    out = []
    prev = None
    for i, g in enumerate(small):
        F = np.clip((np.abs(g - bg) - 10) / 22, 0, 1)
        F = cv2.GaussianBlur(F, (0, 0), 1.2)
        Fsum = float(F.sum())
        J, _ = sample(cap, i / fps)
        c3 = to_cam(cap, J)
        uv = project_cam(cap, c3)
        z = c3[:, 2]
        c = uv[SMPL["pelvis"]].copy()

        def cost(x):
            return -iou(body_mask(uv, z, cap, g.shape, x[0], x[1], x[2], c), F, Fsum)

        # start from the figure's own size and centre (the thin weapon opened away), and from the last frame
        fig = cv2.morphologyEx((F > 0.5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        starts = [] if prev is None else [prev]
        if fig.sum() > 50:
            ys, xs = np.nonzero(fig)
            b1 = body_mask(uv, z, cap, g.shape, 1.0, 0.0, 0.0, c)
            by, bx = np.nonzero(b1)
            if len(bx):
                s0 = float(np.clip(math.sqrt(len(xs) / len(bx)), 0.3, 2.0))
                bc = np.array([bx.mean(), by.mean()]) * LOW
                want = np.array([xs.mean(), ys.mean()]) * LOW
                t0 = want - (c + s0 * (bc - c))
                starts.append(np.array([s0, t0[0], t0[1]]))
        if not starts:
            starts = [np.array([1.0, 0.0, 0.0])]
        best = None
        for x0 in starts:
            for x1 in (x0, x0 * (1, 1, 1) + (0.0, 0.0, -0.08 * x0[0] * 400)):  # also try the body a little higher
                r = minimize(cost, x1, method="Nelder-Mead",
                             options=dict(initial_simplex=[x1, x1 + (0.05, 0, 0), x1 + (0, 20, 0), x1 + (0, 0, 20)],
                                          xatol=0.5, fatol=1e-4, maxiter=120))
                if best is None or r.fun < best.fun:
                    best = r
        x, v = best.x, best.fun
        prev = np.array(x, float)
        out.append(dict(s=float(x[0]), tx=float(x[1]), ty=float(x[2]), iou=float(-v)))
    # smooth the placement a little (it has no reason to jitter)
    arr = np.array([[o["s"], o["tx"], o["ty"]] for o in out])
    from scipy.ndimage import gaussian_filter1d
    arr = gaussian_filter1d(arr, 1.0, axis=0, mode="nearest")
    for o, a in zip(out, arr):
        o["s"], o["tx"], o["ty"] = map(float, a)
    return out


def placed(cap, t, pl):
    J, R = sample(cap, t)
    c3 = to_cam(cap, J)
    uv = project_cam(cap, c3)
    c = uv[SMPL["pelvis"]].copy()
    return J, R, c3, (uv - c) * pl["s"] + c + (pl["tx"], pl["ty"])


# ---------- 2. the weapon's direction on screen ----------

ANG = np.radians(np.arange(0, 360, 2.0))


def hessians(gray, sigma):
    g = cv2.GaussianBlur(gray, (0, 0), sigma)
    hxx = cv2.Sobel(g, cv2.CV_32F, 2, 0, ksize=3) * sigma ** 2
    hyy = cv2.Sobel(g, cv2.CV_32F, 0, 2, ksize=3) * sigma ** 2
    hxy = cv2.Sobel(g, cv2.CV_32F, 1, 1, ksize=3) * sigma ** 2
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) * sigma / 8.0
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) * sigma / 8.0
    return hxx, hxy, hyy, gx, gy


def ray_scores(img, hand, elbow_dirs, length_px, half=HALF, scales=(1.6, 3.2), body=None):
    """Score of each direction in ANG from the hand (full px) in a half-size frame. Returns (score, visible length).
    scales: the widths looked for (Gaussian sigma at half size): thin for a blade, wider for a gun's body.
    body: a half-size mask of the figure's limbs and torso; ridges inside it (limb edges) count as nothing."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    L = max(40, int(length_px / half))
    r = np.arange(int(0.10 * L), int(1.15 * L))
    h = np.asarray(hand, float) / half
    best = np.full(len(ANG), -1e9)
    best_len = np.zeros(len(ANG))
    Hs = [hessians(g, s) for s in scales]
    for ox in (-10, 0, 10):
        for oy in (-10, 0, 10):
            px = h[0] + ox + np.cos(ANG)[:, None] * r[None, :]
            py = h[1] + oy + np.sin(ANG)[:, None] * r[None, :]
            nx, ny = -np.sin(ANG)[:, None], np.cos(ANG)[:, None]
            tx, ty = np.cos(ANG)[:, None], np.sin(ANG)[:, None]
            resp = np.zeros(px.shape, np.float32)
            for hxx, hxy, hyy, gx, gy in Hs:
                mx, my = px.astype(np.float32), py.astype(np.float32)
                rm = lambda im: cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                a, b, c = rm(hxx), rm(hxy), rm(hyy)
                hnn = a * nx * nx + 2 * b * nx * ny + c * ny * ny
                htt = a * tx * tx + 2 * b * tx * ty + c * ty * ty
                gn = rm(gx) * nx + rm(gy) * ny  # a step across the line (a silhouette edge), not a thin ridge
                resp = np.maximum(resp, np.abs(hnn) - 0.7 * np.abs(htt) - 2.0 * np.abs(gn))
            resp = np.clip(resp, 0, None)
            if body is not None:
                inside = cv2.remap(body, px.astype(np.float32), py.astype(np.float32), cv2.INTER_NEAREST,
                                   borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                resp[inside > 0] = 0.0
            tau = np.percentile(resp, 70)
            cum = np.cumsum(resp - tau, axis=1)
            k = np.argmax(cum, axis=1)
            sc = cum[np.arange(len(ANG)), k]
            upd = sc > best
            best[upd] = sc[upd]
            best_len[upd] = (r[k[upd]]) * half
    for d, width in elbow_dirs:
        diff = np.abs((ANG - d + np.pi) % (2 * np.pi) - np.pi)
        best[diff < np.radians(width)] = -1e9
    return best, best_len


def dp_path(S, step_cost=0.35, sigma_deg=42.0):
    """Viterbi over angles: maximize sum of scores minus a cost on the change of angle between frames.
    sigma_deg: a swing that spins a sword round overhead turns it 30 to 40 degrees a frame at 24 fps (Dec 2)."""
    n, m = S.shape
    d = np.abs((ANG[:, None] - ANG[None, :] + np.pi) % (2 * np.pi) - np.pi)
    trans = step_cost * (np.degrees(d) / sigma_deg) ** 2
    acc = S[0].copy()
    back = np.zeros((n, m), int)
    for t in range(1, n):
        tot = acc[None, :] - trans  # [to, from]
        back[t] = np.argmax(tot, axis=1)
        acc = tot[np.arange(m), back[t]] + S[t]
    path = [int(np.argmax(acc))]
    for t in range(n - 1, 0, -1):
        path.append(int(back[t][path[-1]]))
    return path[::-1]


# ---------- 3. into 3D ----------

MAX_LEAN = 40.0  # degrees toward or away from the camera, at most

def lift(cap, a_px, theta, c3_hand, prior_c, rho=None, trust_length=False):
    """The 3D direction (camera frame) that runs from the hand along screen angle theta.
    How much it leans toward or away from the camera: from how much of the weapon shows (rho = visible length / full
    length) where the weapon is clearly seen (trust_length), else as the prior leans; toward or away, as the prior says."""
    Kinv = np.linalg.inv(cap["K"])
    ra = Kinv @ np.array([a_px[0], a_px[1], 1.0])
    rb = Kinv @ np.array([a_px[0] + 10 * math.cos(theta), a_px[1] + 10 * math.sin(theta), 1.0])
    ra /= np.linalg.norm(ra)
    rb /= np.linalg.norm(rb)
    u = rb - ra * (rb @ ra)
    u /= np.linalg.norm(u)  # on-screen direction at the hand's depth
    alpha, beta = prior_c @ u, prior_c @ ra
    if alpha < 0.15:  # the prior points elsewhere on screen: a moderate lean, toward or away as the prior says
        beta = math.copysign(math.sin(math.radians(25)), beta if abs(beta) > 0.05 else 1.0)
        alpha = math.sqrt(max(0.0, 1 - beta ** 2))
    else:  # at most MAX_LEAN toward or away: these videos show weapons mostly side-on (a blade seen at full length)
        n_ = math.hypot(alpha, beta)
        alpha, beta = alpha / n_, beta / n_
        if abs(beta) > math.sin(math.radians(MAX_LEAN)):
            beta = math.copysign(math.sin(math.radians(MAX_LEAN)), beta)
            alpha = math.cos(math.radians(MAX_LEAN))
    d = alpha * u + beta * ra
    return d / np.linalg.norm(d)


# ---------- the SAM path: every frame's own body and hand keypoints (sam_keypoints.py) ----------

MHR = dict(lsho=5, rsho=6, lelb=7, relb=8, lhip=9, rhip=10, neck=69,
           right=dict(wrist=41, mcp=(28, 32, 36, 40), index=28, middle=32, pinky=40, elbow=8),
           left=dict(wrist=62, mcp=(49, 53, 57, 61), index=49, middle=53, pinky=61, elbow=7))


def torso_frame(P):
    """x toward the body's left, y up the spine, z = x cross y (the same construction on the rigs)."""
    x = P[MHR["lsho"]] - P[MHR["rsho"]]
    x = x / np.linalg.norm(x)
    up = P[MHR["neck"]] - 0.5 * (P[MHR["lhip"]] + P[MHR["rhip"]])
    y = up - x * (up @ x)
    y = y / np.linalg.norm(y)
    return np.stack([x, y, np.cross(x, y)])  # rows


def fist(P, h):
    return 0.35 * P[h["wrist"]] + 0.65 * P[list(h["mcp"])].mean(0)


def on_screen(p2, P, f2, f3, theta, K, o):
    """Is the other fist on the weapon, read on screen? Within 0.08 m (at the weapon fist's depth) of the weapon's 2D
    line through the weapon fist, between 0.45 m behind and 0.75 m ahead of it, and the fists within 0.35 m in 3D.
    Returns (on, metres along the line on screen). The 3D test alone (within 0.10 m of the lifted line) failed on long
    two-handed grips, where a wrong lean throws the line off: Dec 2, the greatsword's other fist lay on the handle's
    line on screen in 114 of 241 frames, the 3D test found 16 (two_hands_check.py)."""
    mpp = f3[2] / K[0, 0]
    u = np.array([math.cos(theta), math.sin(theta)])
    r2 = fist(p2, o) - f2
    along = float(r2 @ u) * mpp
    off = float(abs(r2[0] * u[1] - r2[1] * u[0])) * mpp
    gap = float(np.linalg.norm(fist(P, o) - f3))
    return bool(off < 0.08 and -0.45 < along < 0.75 and gap < 0.35), along


def grip_prior(P, h, side, alpha):
    """Out of the thumb side of the fist (pinky knuckle to index knuckle), leaning toward the fingers by alpha."""
    k = P[h["index"]] - P[h["pinky"]]
    k = k / np.linalg.norm(k)
    f = P[h["middle"]] - P[h["wrist"]]
    f = f - k * (f @ k)
    f = f / np.linalg.norm(f)
    d = k + math.tan(math.radians(alpha)) * f
    return d / np.linalg.norm(d)


LIMBS = [(5, 7, .055), (7, 62, .045), (6, 8, .055), (8, 41, .045), (9, 11, .08), (11, 13, .06), (10, 12, .08),
         (12, 14, .06), (5, 69, .07), (6, 69, .07), (69, 0, .06)]
# MHR70: shoulders 5/6, elbows 7/8, wrists 62 (left) / 41 (right), hips 9/10, knees 11/12, ankles 13/14, neck 69, nose 0


def body_mask(p2, P, K, shape, keep=None):
    """Half-size mask of the figure's limbs, torso and head from its keypoints; keep = a full-size point left clear."""
    m = np.zeros(shape, np.uint8)
    f = K[0, 0] / HALF
    grow = 0.03  # metres past each limb's radius, so its outline (a strong edge) is covered too
    for a, b, r in LIMBS:
        z = max(0.3, 0.5 * (P[a, 2] + P[b, 2]))
        cv2.line(m, tuple(int(v) for v in p2[a] / HALF), tuple(int(v) for v in p2[b] / HALF), 1,
                 max(2, int(2 * (r + grow) * f / z)), cv2.LINE_8)
    torso = np.array([p2[5], p2[6], p2[10], p2[9]]) / HALF
    t = np.zeros(shape, np.uint8)
    cv2.fillConvexPoly(t, torso.astype(np.int32), 1)
    r = max(3, int(0.08 * f / max(0.3, P[69, 2])))  # shoulder and hip points sit inside the body: grow to its outline
    m |= cv2.dilate(t, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    z = max(0.3, P[0, 2])
    cx = (p2[3] + p2[4] + p2[0]) / 3 / HALF  # ears and nose
    cv2.circle(m, tuple(int(v) for v in cx), int((0.13 + grow) * f / z), 1, -1)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    if keep is not None:  # never mask the fist the weapon comes out of
        z = max(0.3, P[41, 2])
        cv2.circle(m, tuple(int(v) for v in np.asarray(keep) / HALF), int(0.07 * f / z), 0, -1)
    return m


def prior_angle(K, f3, d):
    a = K @ f3
    b = K @ (f3 + 0.3 * d)
    return math.atan2(b[1] / b[2] - a[1] / a[2], b[0] / b[2] - a[0] / a[2])


def lift_k(K, a_px, theta, prior_c, rho=None, trust_length=False):
    cap = dict(K=K)
    return lift(cap, a_px, theta, None, prior_c, rho, trust_length)


def fit_sam(a):
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    S = np.load(a.sam)
    ok = S["ok"].astype(bool)
    K = S["K"].astype(float)
    kp2 = S["pred_keypoints_2d"].astype(float)
    P3 = S["pred_keypoints_3d"].astype(float) + S["pred_cam_t"].astype(float)[:, None, :]
    frames, fps = read_video(a.video)
    n = min(len(frames), len(ok))
    # frames with no usable keypoints: NaN output, or where the person tracker had no box (its own frame rate)
    ok = ok & np.isfinite(kp2).all(axis=(1, 2)) & np.isfinite(P3).all(axis=(1, 2))
    tracks = sorted(pathlib.Path(a.project).glob("flowhmr/people/*/person_0001/tracking.npz"))
    if tracks:
        obs = np.load(tracks[0])["observed"].astype(bool).ravel()
        rate = json.loads((pathlib.Path(a.project) / "flowhmr/project.json").read_text(encoding="utf-8")).get("fps", 30)
        idx = np.clip(np.round(np.arange(len(ok)) / fps * rate).astype(int), 0, len(obs) - 1)
        ok = ok & obs[idx]
    # fill frames SAM missed from their neighbours
    good = np.where(ok[:n])[0]
    assert len(good) > n // 2, "SAM failed on most frames"
    for arr in (kp2, P3):
        for j in range(arr.shape[1]):
            for c in range(arr.shape[2]):
                arr[:n, j, c] = np.interp(np.arange(n), good, arr[good, j, c])
    h = MHR[a.hand]
    o = MHR["left" if a.hand == "right" else "right"]
    scales = (1.6, 3.2, 6.0) if a.kind == "blade" else (2.4, 4.8, 7.0)
    S_, LEN, info, PRI = [], [], [], []
    for i in range(n):
        P, p2 = P3[i], kp2[i]
        f2 = fist(p2, h)
        f3 = fist(P, h)
        ex = [(math.atan2(*(p2[h["elbow"]] - f2)[::-1]), 28)]
        two = np.linalg.norm(fist(P, o) - f3) < 0.25
        if two:  # the other forearm comes toward this fist too
            ex.append((math.atan2(*(p2[o["elbow"]] - f2)[::-1]), 22))
        length_px = K[0, 0] * a.length / f3[2]
        mask = body_mask(p2, P, K, frames[i].shape[:2], keep=f2)
        sc, ln = ray_scores(frames[i], f2, ex, length_px, scales=scales, body=mask)
        if not ok[i]:
            sc = np.where(sc > -1e8, 0.0, sc)
        if a.kind == "blade":
            pr = grip_prior(P, h, a.hand, a.alpha)
        else:
            other = fist(P, o)
            pr = other - f3 if (two or np.linalg.norm(other - f3) < 0.5) else P[h["wrist"]] - P[h["elbow"]]
            pr = pr / np.linalg.norm(pr)
        PRI.append(prior_angle(K, f3, pr))
        S_.append(sc)
        LEN.append(ln)
        info.append(dict(f2=f2, f3=f3, P=P, two=bool(two)))
    S_ = np.array(S_)
    peak = np.array([s.max() for s in S_])
    scale = np.median(peak[peak > 0]) if (peak > 0).any() else 1.0
    Sn = np.clip(S_ / scale, -1, 2.0)
    raw = Sn.copy()  # the picture's own evidence, before the hand's estimate and the hand keys
    # the hand's own estimate pulls softly where the picture is clear, and decides where it says little (blurred
    # swings): its weight grows as the frame's best evidence falls below a typical clear frame's
    pk = np.clip(Sn.max(axis=1), 0, 1)
    lam = a.prior_weight + 0.9 * (1 - pk)
    Sn = Sn + lam[:, None] * np.cos(ANG[None, :] - np.array(PRI)[:, None])
    Sn[S_ < -1e8] = -50
    # hand keys: screen angles read off the frames by eye where the blade is only a blur (keyframe polish)
    keys = {}
    for item in filter(None, a.keys.split(",")):
        fr, deg = item.split(":")
        keys[int(fr)] = float(deg)
    for fr, deg in keys.items():
        if 0 <= fr < len(Sn):
            dd = np.degrees(np.abs((ANG - math.radians(deg) + np.pi) % (2 * np.pi) - np.pi))
            Sn[fr] = np.where(dd < 8, 4.0 * np.exp(-(dd / 5.0) ** 2), -5.0)
    path = dp_path(Sn)
    # the weapon's true length: where it shows longest (lying across the picture), among clearly seen frames
    rho_all = np.array([LEN[i][k] / max(1.0, K[0, 0] * a.length / info[i]["f3"][2]) for i, k in enumerate(path)])
    clear = np.array([raw[i, k] > 1.0 for i, k in enumerate(path)])
    cal = 1.0  # a length read from the picture saturates (Dec 2): the given length stands
    res = []
    for i, k in enumerate(path):
        theta = float(ANG[k])
        inf = info[i]
        P = inf["P"]
        rho = float(rho_all[i] / cal)
        if a.kind == "blade":
            prior = grip_prior(P, h, a.hand, a.alpha)
        else:  # a gun: the barrel runs from this fist toward the other one when both hold it, else along the arm
            other = fist(P, o)
            prior = other - inf["f3"] if inf["two"] or np.linalg.norm(other - inf["f3"]) < 0.5 else P[h["wrist"]] - P[h["elbow"]]
            prior = prior / np.linalg.norm(prior)
        d_c = lift_k(K, inf["f2"], theta, prior, rho, trust_length=bool(raw[i, k] > 0.6 and i not in keys))
        T = torso_frame(P)
        conf = float(raw[i, k])  # the picture's own evidence for the chosen direction
        # is the other hand on the weapon? how far along it (metres, + toward the far end) and how far off its line
        rel = fist(P, o) - inf["f3"]
        along = float(rel @ d_c)
        off = float(np.linalg.norm(rel - d_c * along))
        on3 = off < 0.10 and -0.45 < along < 0.75
        on2, along2 = on_screen(kp2[i], P, inf["f2"], inf["f3"], theta, K, o)
        if on2 and not on3:  # the lean was off: take the place along it from the picture
            along = float(np.clip(along2 / max(0.6, math.hypot(d_c[0], d_c[1])), -0.45, 0.75))
        res.append(dict(frame=i, t=i / fps, theta_deg=math.degrees(theta), hand_px=[float(v) for v in inf["f2"]],
                        visible=rho, evidence=conf, seen=bool(conf > 0.35 and ok[i]), sam=bool(ok[i]), keyed=i in keys,
                        two_hands=inf["two"], other_along=along, other_off=off,
                        fist_gap=float(np.linalg.norm(fist(P, o) - inf["f3"])),
                        other_on=bool(on3 or on2), other_on_3d=bool(on3), other_on_screen=bool(on2),
                        dir_cam=[float(v) for v in d_c], dir_torso=[float(v) for v in T @ d_c],
                        torso_cam=[[float(v) for v in row] for row in T],
                        prior_torso=[float(v) for v in T @ prior]))
    seen = sum(r["seen"] for r in res)
    print(f"weapon direction: {seen} of {len(res)} frames seen clearly, {len(keys)} hand keys, the rest bridged; SAM missed {int((~ok[:n]).sum())}",
          flush=True)
    (out / "weapon-fit.json").write_text(json.dumps(dict(video=str(a.video), sam=str(a.sam), hand=a.hand, kind=a.kind,
                                                         length=a.length, fps=fps, frames=res), indent=1))
    print(out / "weapon-fit.json", flush=True)
    if a.check:
        idx = [int(v) for v in a.check.split(",")]
        tiles = []
        for i in idx:
            img = frames[i].copy()
            p2 = kp2[i] / HALF
            for j in (5, 6, 7, 8, 9, 10, 41, 62, 69):
                cv2.circle(img, (int(p2[j, 0]), int(p2[j, 1])), 4, (90, 220, 90), -1, cv2.LINE_AA)
            for j in h["mcp"]:
                cv2.circle(img, (int(p2[j, 0]), int(p2[j, 1])), 3, (255, 200, 60), -1, cv2.LINE_AA)
            r = res[i]
            hh = np.array(r["hand_px"]) / HALF
            L = K[0, 0] * a.length / info[i]["f3"][2] / HALF
            e = hh + L * np.array([math.cos(math.radians(r["theta_deg"])), math.sin(math.radians(r["theta_deg"]))])
            cv2.line(img, tuple(int(v) for v in hh), tuple(int(v) for v in e), (0, 0, 255) if r["seen"] else (0, 200, 255),
                     3, cv2.LINE_AA)
            cv2.putText(img, f"{i}  {r['evidence']:.2f}", (12, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
            tiles.append(cv2.resize(img, (512, int(512 * img.shape[0] / img.shape[1]))))
        while len(tiles) % 2:
            tiles.append(np.zeros_like(tiles[0]))
        sheet = np.vstack([np.hstack(tiles[k:k + 2]) for k in range(0, len(tiles), 2)])
        cv2.imwrite(str(out / "check-fit.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(out / "check-fit.jpg", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", help="the RGB MoCap project (used without --sam)")
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--sam", default="", help="sam_keypoints.py output for this video: anchors on its own keypoints")
    ap.add_argument("--kind", default="blade", choices=("blade", "gun"))
    ap.add_argument("--length", type=float, default=1.0, help="metres from the grip to the weapon's far end")
    ap.add_argument("--hand", default="right")
    ap.add_argument("--alpha", type=float, default=25.0)
    ap.add_argument("--prior-weight", type=float, default=0.3)
    ap.add_argument("--keys", default="", help="hand keys: frame:screen angle (deg, 0 right, 90 down), comma separated")
    ap.add_argument("--check", default="")
    a = ap.parse_args()
    if a.sam:
        return fit_sam(a)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cap = load_capture(a.project)
    frames, fps = read_video(a.video)
    print("frames", len(frames), "fps", fps, flush=True)
    pls = fit_outline(cap, frames, fps)
    print("outline fit: IoU median %.2f, lowest %.2f" % (np.median([p["iou"] for p in pls]), min(p["iou"] for p in pls)),
          flush=True)
    W, E, OW, OE = ((SMPL["rwrist"], SMPL["relbow"], SMPL["lwrist"], SMPL["lelbow"]) if a.hand == "right" else
                    (SMPL["lwrist"], SMPL["lelbow"], SMPL["rwrist"], SMPL["relbow"]))
    S, LEN, info = [], [], []
    for i, img in enumerate(frames):
        J, R, c3, uv = placed(cap, i / fps, pls[i])
        hand = uv[W] + 0.25 * (uv[W] - uv[E])  # the fist sits a little past the wrist
        ex = [(math.atan2(*(uv[E] - uv[W])[::-1]), 28)]
        if np.linalg.norm(J[W] - J[OW]) < 0.3:
            ex.append((math.atan2(*(uv[OE] - hand)[::-1]), 22))
        length_px = cap["K"][0, 0] * a.length * pls[i]["s"] / c3[W, 2]
        sc, ln = ray_scores(img, hand, ex, length_px)
        S.append(sc)
        LEN.append(ln)
        info.append(dict(hand=hand, length_px=length_px, c3=c3[W], R=R))
    S = np.array(S)
    peak = np.array([s.max() for s in S])
    scale = np.median(peak[peak > 0]) if (peak > 0).any() else 1.0
    Sn = np.clip(S / scale, -1, 2.0)
    Sn[S < -1e8] = -50
    path = dp_path(Sn)
    res = []
    W2Cr = cap["W2C"][:3, :3]
    for i, k in enumerate(path):
        theta = float(ANG[k])
        inf = info[i]
        rho = float(LEN[i][k] / max(1.0, inf["length_px"]))
        prior_w = prior_dir(inf["R"], a.hand, a.alpha)
        prior_c = W2Cr @ prior_w
        d_c = lift(cap, inf["hand"], theta, inf["c3"], prior_c, rho)
        d_w = W2Cr.T @ d_c
        conf = float(Sn[i, k])
        res.append(dict(frame=i, t=i / fps, theta_deg=math.degrees(theta), hand_px=[float(v) for v in inf["hand"]],
                        visible=rho, evidence=conf, seen=bool(conf > 0.35), dir_world=[float(v) for v in d_w],
                        prior_world=[float(v) for v in prior_w], placement=pls[i]))
    seen = sum(r["seen"] for r in res)
    print(f"weapon direction: {seen} of {len(res)} frames seen clearly, the rest bridged", flush=True)
    (out / "weapon-fit.json").write_text(json.dumps(dict(video=str(a.video), project=str(a.project), hand=a.hand,
                                                         length=a.length, fps=fps, frames=res), indent=1))
    print(out / "weapon-fit.json", flush=True)
    if a.check:
        idx = [int(v) for v in a.check.split(",")]
        tiles = []
        for i in idx:
            img = frames[i].copy()
            J, R, c3, uv = placed(cap, i / fps, pls[i])
            uv = uv / HALF
            for p, q in BONES:
                cv2.line(img, tuple(int(v) for v in uv[p]), tuple(int(v) for v in uv[q]), (90, 220, 90), 2, cv2.LINE_AA)
            r = res[i]
            h = np.array(r["hand_px"]) / HALF
            L = info[i]["length_px"] / HALF
            e = h + L * np.array([math.cos(math.radians(r["theta_deg"])), math.sin(math.radians(r["theta_deg"]))])
            cv2.line(img, tuple(int(v) for v in h), tuple(int(v) for v in e), (0, 0, 255) if r["seen"] else (0, 200, 255),
                     3, cv2.LINE_AA)
            cv2.putText(img, f"{i}  {r['evidence']:.2f}", (12, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
            tiles.append(cv2.resize(img, (512, int(512 * img.shape[0] / img.shape[1]))))
        while len(tiles) % 2:
            tiles.append(np.zeros_like(tiles[0]))
        sheet = np.vstack([np.hstack(tiles[k:k + 2]) for k in range(0, len(tiles), 2)])
        cv2.imwrite(str(out / "check-fit.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(out / "check-fit.jpg", flush=True)


if __name__ == "__main__":
    main()
