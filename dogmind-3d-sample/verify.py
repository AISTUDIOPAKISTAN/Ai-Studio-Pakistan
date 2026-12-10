#!/usr/bin/env python3
"""Extract verification frames + motion metrics from the final sample."""
import subprocess
from pathlib import Path
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = Path.home() / "workspace/goals/dogmind-youtube-channel/files/dogmind-3d-sample-30s.mp4"
times = [1.2, 4.5, 8.0, 11.5, 15.0, 18.5, 22.0, 26.0, 29.2]
frames = []
for t in times:
    p = ROOT / "build" / f"verify_{t:.1f}.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(OUT),
                    "-frames:v", "1", str(p)], check=True)
    frames.append(p)
sheet = Image.new("RGB", (1280, 1080))
for i, p in enumerate(frames):
    im = Image.open(p).convert("RGB"); im.thumbnail((426, 360))
    sheet.paste(im, ((i % 3) * 426, (i // 3) * 360))
sheet.save(ROOT / "build" / "verify_contact.jpg", quality=88)
print("contact sheet", ROOT / "build" / "verify_contact.jpg")

def frame_at(t):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(OUT),
                                   "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray",
                                   "-s", "480x270", "-"])
    return np.frombuffer(raw, dtype=np.uint8).astype(float)

for a, b in [(1.0, 1.5), (16.0, 16.5), (27.0, 27.5)]:
    print(f"motion {a}-{b}s mean abs diff",
          round(float(np.mean(np.abs(frame_at(a) - frame_at(b)))), 2))
