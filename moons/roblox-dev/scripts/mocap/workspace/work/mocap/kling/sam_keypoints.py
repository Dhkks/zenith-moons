"""Every frame's body and hand keypoints from RGB MoCap's own SAM 3D Body model (main session, Dec 2).

RGB MoCap runs this model on every frame of a FlowHMR take but keeps only its features and the first second's hips.
This runs the same model, the same way, over a source video at its own frame rate, and saves per frame:
2D keypoints (MHR70, original-video pixels), 3D keypoints plus the camera translation (metres, OpenCV camera), focal
length, the person box, and the joints' global rotations. Nothing in C:\\RGBMoCap is changed; the output goes where asked.

Run with RGB MoCap's own Python (the FlowHMR runtime), never at the same time as another RGB MoCap job (one GPU):

    set TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1
    C:\\RGBMoCap\\runtime\\python.exe -I -X utf8 sam_keypoints.py <video> <project dir> <out.npz>

The person box comes from the project's tracking (its own frame rate), taken at each video frame's time.
"""
import sys, time, json
from pathlib import Path

ROOT = Path(__import__("os").environ.get("RGBMOCAP", r"C:\RGBMoCap"))
sys.path.insert(0, str(ROOT))
video, project, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])

from mocap.runtime_registry import activate as activate_runtime
activate_runtime(ROOT, "flow")
from mocap import flow_backend
flow_backend.activate()
import numpy as np, cv2, torch
from mocap.flow_sam import build_extractor

flow = project / "flowhmr"
people = sorted(flow.glob("people/*/person_*/tracking.npz"))
track = np.load(people[0] if people else flow / "tracking.npz")
boxes30 = track["boxes"].astype(np.float64)
K = np.asarray(track["K"], np.float32) if "K" in track.files else None
state = json.loads((flow / "project.json").read_text(encoding="utf-8"))
rate30 = float(state.get("fps") or state.get("frame_rate") or 30.0)

cap = cv2.VideoCapture(str(video))
fps = cap.get(cv2.CAP_PROP_FPS)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
if K is None:
    f = float(np.hypot(W, H))
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]], np.float32)
print("video", n, "frames at", fps, "fps;", len(boxes30), "tracked boxes at", rate30, flush=True)

extractor = build_extractor(torch.device("cuda"), fast=True, low_memory=True)
collect = getattr(extractor, "_flow_fast_collectors", None)
est = extractor.estimator
keys = ["pred_keypoints_2d", "pred_keypoints_3d", "pred_cam_t", "focal_length", "bbox", "pred_global_rots",
        "pred_joint_coords"]
res = {k: [] for k in keys}
ok_frames = []
t0 = time.time()
for i in range(n):
    ok, frame = cap.read()
    if not ok:
        break
    x = i / fps * rate30
    a, b = int(np.clip(np.floor(x), 0, len(boxes30) - 1)), int(np.clip(np.floor(x) + 1, 0, len(boxes30) - 1))
    w = float(np.clip(x - np.floor(x), 0, 1))
    box = (boxes30[a] * (1 - w) + boxes30[b] * w)[None].astype(np.float32)
    try:
        with torch.no_grad():
            outs = est.process_one_image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), bboxes=box,
                                         cam_int=torch.from_numpy(K[None]), inference_type="full")
        o = outs[0]
        for k in keys:
            v = o.get(k)
            v = v.detach().cpu().numpy() if torch.is_tensor(v) else np.asarray(v)
            res[k].append(v.astype(np.float32))
        ok_frames.append(True)
    except Exception as e:
        print("frame", i, "failed:", type(e).__name__, str(e)[:160], flush=True)
        for k in keys:
            res[k].append(np.full_like(res[k][-1], np.nan) if res[k] else np.zeros(1, np.float32))
        ok_frames.append(False)
    if collect is not None:
        for c in collect:
            c.clear()
    if i % 24 == 0:
        print(f"frame {i}/{n}  {time.time() - t0:.0f}s", flush=True)
cap.release()
out.parent.mkdir(parents=True, exist_ok=True)
np.savez_compressed(out, ok=np.array(ok_frames), fps=fps, K=K, **{k: np.stack(v) for k, v in res.items()})
print("saved", out, sum(ok_frames), "of", len(ok_frames), "frames,", f"{time.time() - t0:.0f}s", flush=True)
