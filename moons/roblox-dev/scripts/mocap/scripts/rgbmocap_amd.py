"""Make RGB MoCap (github.com/toyxyz/toyxyz_RGBMocap, default C:/RGBMoCap) run on an AMD Radeon RX 7000-series card
(gfx1101; tested on an RX 7800 XT). Other AMD cards need their own device packages in PACKAGES. It changes RGB
MoCap's runtimes and registry: ask the user first, and run it again after every RGB MoCap install or update.

    python rgbmocap_amd.py [C:/RGBMoCap]

The app is built for NVIDIA only: its runtimes pin CUDA builds of PyTorch (2.7.1+cu128 in `runtime`, 2.8.0+cu128 in
`runtime_exmr`), and its runtime registry refuses any other torch. AMD's own PyTorch for Windows (stable index
https://stable.repo.amd.com/rocm/whl-next/, gfx1101 "Release Ready" in TheRock's support table) shows the Radeon
to PyTorch as a CUDA device, so the app's code runs unchanged once:

  1. both runtimes get torch 2.11.0+rocm10.0.0 and torchvision 0.26.0+rocm10.0.0 with their ROCm libraries
     (the closest AMD builds to the app's pins; every other package is left as the installer pinned it),
  2. mocap/runtime_registry.py pins those versions instead,
  3. .setup/git-runtime-state.json carries that file's new hash (the launcher refuses to start otherwise).

Run it again after every install.cmd or update.cmd: both put the CUDA builds back.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

APP = Path(sys.argv[1] if len(sys.argv) > 1 else "C:/RGBMoCap")
INDEX = "https://stable.repo.amd.com/rocm/whl-next/"
TORCH, VISION, ROCM = "2.11.0+rocm10.0.0", "0.26.0+rocm10.0.0", "10.0.0"
PACKAGES = [f"torch=={TORCH}", f"torchvision=={VISION}", f"amd-torch-device-gfx1101=={TORCH}",
            f"amd-torch-device-gfx110x=={TORCH}", f"amd-torchvision-device-gfx1101=={VISION}", f"rocm=={ROCM}",
            "rocm-bootstrap==0.3.0", f"rocm-sdk-core=={ROCM}", f"rocm-sdk-device-gfx1101=={ROCM}",
            f"rocm-sdk-libraries=={ROCM}"]

uv = APP / ".setup" / "bootstrap-git" / "uv.exe"
env = dict(os.environ, UV_CACHE_DIR=str(APP / ".setup" / "rocm-uv-cache"))
for runtime in ("runtime", "runtime_exmr"):
    subprocess.run([str(uv), "pip", "install", "--python", str(APP / runtime / "python.exe"), "--break-system-packages",
                    "--no-deps", "--link-mode", "copy", "--index-url", "https://pypi.org/simple",
                    "--extra-index-url", INDEX, *PACKAGES], check=True, env=env)

registry = APP / "mocap" / "runtime_registry.py"
text = registry.read_bytes()                     # bytes: the file keeps its own line endings
patched = re.sub(rb"'torch':'2\.[0-9.]+\+cu[0-9]+'", f"'torch':'{TORCH}'".encode(), text)
if patched != text:
    registry.write_bytes(patched)
state_path = APP / ".setup" / "git-runtime-state.json"
state = json.loads(state_path.read_text(encoding="utf-8"))
state["registry_sha256"] = hashlib.sha256(registry.read_bytes()).hexdigest()
state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

check = ("import sys;sys.path.insert(0,{root!r});from mocap.runtime_registry import activate;"
         "activate({root!r},{key!r});import torch;"
         "print({key!r},torch.__version__,torch.cuda.is_available() and torch.cuda.get_device_name(0))")
for key, runtime in (("shared", "runtime"), ("flow", "runtime"), ("hand", "runtime"), ("htd", "runtime"),
                     ("exmr", "runtime_exmr")):
    subprocess.run([str(APP / runtime / "python.exe"), "-I", "-X", "utf8", "-B", "-c",
                    check.format(root=str(APP), key=key)], check=True)
