#!/usr/bin/env python3
"""DogMind glossy 3D sample: animate 12 generated 3D pictures into 30s video.

Each picture stays for its own narration phrase (+ a short pause), with
zoom/pan camera moves, crossfades, and drawn effects (question marks,
sparkles, hearts). Captions are burned in a second pass from word timings.
"""
import json, math, os, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
IMG = ROOT / "images"
BUILD = ROOT / "build"
SFX = Path.home() / "workspace/video-studio/sfx"
OUT = Path.home() / "workspace/goals/dogmind-youtube-channel/files/dogmind-3d-sample-30s.mp4"
W, H, FPS, TARGET = 1920, 1080, 30, 30.0

PHRASES = [l.strip() for l in (BUILD / "phrases.txt").read_text().splitlines() if l.strip()]

def dur(p):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(p)]).decode().strip())

def scene_paths():
    paths = []
    for i in range(1, 13):
        hits = sorted(IMG.glob(f"scene{i:02d}.*"))
        hits = [h for h in hits if h.suffix.lower() in (".webp", ".png", ".jpg", ".jpeg")]
        if not hits:
            sys.exit(f"missing scene{i:02d}")
        paths.append(hits[0])
    return paths

# ---------- timing ----------
phrase_durs = [dur(BUILD / f"phrase{i:02d}.mp3") for i in range(1, 13)]
pause = (TARGET - sum(phrase_durs)) / 11.0
scene_durs = [d + pause for d in phrase_durs[:-1]] + [phrase_durs[-1]]
starts, t = [], 0.0
for d in scene_durs:
    starts.append(t); t += d
print("phrase durs", [round(d, 2) for d in phrase_durs], "pause", round(pause, 3),
      "scene starts", [round(s, 2) for s in starts], "total", round(t, 3))

# ---------- image prep ----------
def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)

bases = []
for p in scene_paths():
    im = Image.open(p).convert("RGB")
    bases.append(cover(im, 2400, 1350))

# camera moves per scene: (zoom_from, zoom_to, pan_x, pan_y) pan in -1..1
MOVES = [
    (1.00, 1.10,  0.4, 0.0), (1.12, 1.02, -0.3, 0.1), (1.02, 1.14, 0.0, -0.2),
    (1.10, 1.00, -0.4, 0.0), (1.00, 1.10,  0.3, 0.1), (1.12, 1.03, 0.2, 0.0),
    (1.03, 1.13,  0.0, -0.1), (1.00, 1.08, 0.6, 0.0), (1.10, 1.02, 0.0, 0.2),
    (1.02, 1.11, -0.2, 0.0), (1.12, 1.03, 0.0, -0.1), (1.04, 1.00, 0.0, 0.0),
]

def ease(x):
    return x * x * (3 - 2 * x)

def frame_base(idx, local):
    """local: 0..1 progress through scene."""
    base = bases[idx]
    z0, z1, px, py = MOVES[idx]
    z = z0 + (z1 - z0) * ease(local)
    cw, ch = int(W * 1.18 / z), int(H * 1.18 / z)
    cw, ch = min(cw, base.width), min(ch, base.height)
    cx = base.width / 2 + px * (base.width - cw) / 2 * ease(local)
    cy = base.height / 2 + py * (base.height - ch) / 2 * ease(local)
    x0 = int(max(0, min(base.width - cw, cx - cw / 2)))
    y0 = int(max(0, min(base.height - ch, cy - ch / 2)))
    return base.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)

# ---------- effects ----------
FONT_Q = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 150)

def draw_qmarks(d, tsec, seed):
    for k, (x, y, s) in enumerate([(0.68, 0.16, 1.0), (0.78, 0.10, 0.75), (0.86, 0.20, 0.6)]):
        pop = min(1.0, max(0.0, (tsec - k * 0.18) / 0.25))
        if pop <= 0:
            continue
        scale = s * (0.6 + 0.4 * pop) * (1 + 0.05 * math.sin(tsec * 5 + k))
        bob = math.sin(tsec * 3.2 + k * 1.7 + seed) * 12
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                                  int(150 * scale))
        d.text((W * x, H * y + bob), "?", font=font, fill=(255, 200, 40, 255),
               stroke_width=10, stroke_fill=(20, 16, 8, 255), anchor="mm")

def star(d, cx, cy, r, alpha):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=(255, 226, 130, alpha))

def draw_sparkles(d, tsec, seed):
    spots = [(0.18, 0.22), (0.82, 0.18), (0.62, 0.30), (0.30, 0.62), (0.90, 0.55), (0.12, 0.70)]
    for k, (x, y) in enumerate(spots):
        ph = (tsec * 0.9 + k * 0.37 + seed) % 1.0
        r = 14 + 34 * math.sin(ph * math.pi)
        a = int(230 * math.sin(ph * math.pi))
        if a > 10:
            star(d, W * x, H * y, r, a)

def heart(d, cx, cy, s, alpha):
    d.ellipse([cx - s, cy - s * 0.9, cx, cy + s * 0.1], fill=(255, 105, 150, alpha))
    d.ellipse([cx, cy - s * 0.9, cx + s, cy + s * 0.1], fill=(255, 105, 150, alpha))
    d.polygon([(cx - s * 0.92, cy - s * 0.25), (cx + s * 0.92, cy - s * 0.25),
               (cx, cy + s * 1.05)], fill=(255, 105, 150, alpha))

def draw_hearts(d, tsec, seed):
    for k in range(6):
        ph = (tsec * 0.45 + k * 0.21 + seed) % 1.0
        x = W * (0.58 + 0.07 * k) + math.sin(tsec * 2 + k * 2.1) * 16
        y = H * (0.62 - 0.38 * ph)
        a = int(235 * math.sin(ph * math.pi))
        if a > 10:
            heart(d, x, y, 20 + 10 * math.sin(k * 2.3), a)

def add_effects(im, idx, tsec):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    if idx in (1, 2, 3):        # confused scenes 2-4
        draw_qmarks(d, tsec, idx)
    if idx in (6, 8, 11):       # realization / arrival / hero
        draw_sparkles(d, tsec, idx * 0.13)
    if idx in (9, 10, 11):      # eating / camera / hero
        draw_hearts(d, tsec, idx * 0.07)
    return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

# vignette
vig = Image.new("L", (W, H), 0)
vd = ImageDraw.Draw(vig)
vd.ellipse([-W * 0.25, -H * 0.35, W * 1.25, H * 1.35], fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(180))
black = Image.new("RGB", (W, H), (6, 8, 18))

def render_frame(gt):
    idx = max(i for i, s in enumerate(starts) if gt >= s)
    local_t = gt - starts[idx]
    local = min(1.0, local_t / scene_durs[idx])
    im = frame_base(idx, local)
    fade = 0.35
    if idx > 0 and local_t < fade:
        prev = frame_base(idx - 1, 1.0)
        im = Image.blend(prev, im, ease(local_t / fade))
    im = add_effects(im, idx, local_t)
    return Image.composite(im, black, vig.point(lambda v: int(255 - (255 - v) * 0.45)))

# ---------- render silent video ----------
silent = BUILD / "video_only.mp4"
proc = subprocess.Popen(
    ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "medium", "-crf", "18",
     "-pix_fmt", "yuv420p", str(silent)], stdin=subprocess.PIPE)
for n in range(int(TARGET * FPS)):
    proc.stdin.write(render_frame(n / FPS).tobytes())
proc.stdin.close(); proc.wait()
print("silent video done", silent.stat().st_size)

# ---------- audio: narration phrases at scene starts + SFX ----------
sfx_plan = [  # (scene index, file, delay into scene, volume)
    (1, "pop-01.wav", 0.05, 0.5), (2, "pop-02.wav", 0.05, 0.5),
    (4, "whoosh-02.wav", 0.0, 0.35), (6, "ding-01.wav", 0.05, 0.55),
    (7, "whoosh-03.wav", 0.0, 0.4), (8, "sparkle-01.wav", 0.1, 0.5),
    (9, "pop-03.wav", 0.4, 0.4), (11, "sparkle-02.wav", 0.1, 0.55),
    (11, "ding-02.wav", 0.7, 0.4),
]
inputs, filters, labels = [], [], []
for i in range(12):
    inputs += ["-i", str(BUILD / f"phrase{i+1:02d}.mp3")]
    ms = int(starts[i] * 1000)
    filters.append(f"[{i}:a]aresample=48000,adelay={ms}:all=1,apad=whole_dur=30[v{i}]")
    labels.append(f"[v{i}]")
for j, (sc, name, delay, vol) in enumerate(sfx_plan):
    inputs += ["-i", str(SFX / name)]
    ms = int((starts[sc] + delay) * 1000)
    filters.append(f"[{12+j}:a]aresample=48000,volume={vol},adelay={ms}:all=1,apad=whole_dur=30[s{j}]")
    labels.append(f"[s{j}]")
filters.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,atrim=0:30[mix]")
mix = BUILD / "mix.wav"
subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex",
                ";".join(filters), "-map", "[mix]", "-ar", "48000", str(mix)], check=True)

# two-pass loudnorm to about -16 LUFS
meas = subprocess.run(["ffmpeg", "-i", str(mix), "-af",
                       "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
                       "-f", "null", "-"], capture_output=True, text=True).stderr
stats = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
print("loudnorm measured", stats)
ln = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={stats['input_i']}"
      f":measured_TP={stats['input_tp']}:measured_LRA={stats['input_lra']}"
      f":measured_thresh={stats['input_thresh']}:offset={stats['target_offset']}:linear=true")
norm = BUILD / "mix_norm.wav"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mix), "-af", ln,
                "-ar", "48000", str(norm)], check=True)

# ---------- captions: whisper word timings, script words ----------
narr = BUILD / "narration_mix.wav"
nf, nl = [], []
for i in range(12):
    ms = int(starts[i] * 1000)
    nf.append(f"[{i}:a]aresample=48000,adelay={ms}:all=1,apad=whole_dur=30[n{i}]")
    nl.append(f"[n{i}]")
nf.append("".join(nl) + "amix=inputs=12:normalize=0,atrim=0:30[nmix]")
subprocess.run(["ffmpeg", "-y", "-v", "error",
                *[a for i in range(12) for a in ("-i", str(BUILD / f"phrase{i+1:02d}.mp3"))],
                "-filter_complex", ";".join(nf), "-map", "[nmix]", "-ar", "48000",
                str(narr)], check=True)
whisper_py = Path.home() / "workspace/whisper-venv/bin/python"
subprocess.run([str(whisper_py), str(Path.home() / "workspace/video-studio/tools/transcribe_words.py"),
                str(narr), str(BUILD / "words_raw.json"), "--model", "tiny"], check=True)
raw = json.loads((BUILD / "words_raw.json").read_text())["words"]
script_words = " ".join(PHRASES).split()
print("whisper words", len(raw), "script words", len(script_words))
if len(raw) == len(script_words):
    words = [{"text": sw, "start": rw["start"], "end": rw["end"]}
             for sw, rw in zip(script_words, raw)]
else:  # fallback: proportional timing inside each phrase
    words, wi = [], 0
    for i, phrase in enumerate(PHRASES):
        toks = phrase.split()
        weights = [len(re.sub(r"[^A-Za-z]", "", t)) + 2 for t in toks]
        total = sum(weights); cur = starts[i]
        for tok, wgt in zip(toks, weights):
            span = phrase_durs[i] * wgt / total
            words.append({"text": tok, "start": round(cur, 3), "end": round(cur + span, 3)})
            cur += span
(BUILD / "words.json").write_text(json.dumps({"words": words}, indent=1))
subprocess.run([str(whisper_py), str(Path.home() / "workspace/video-studio/tools/words_to_ass.py"),
                str(BUILD / "words.json"), str(BUILD / "captions.ass")], check=True)

# ---------- final mux ----------
OUT.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-i", str(norm),
                "-vf", f"ass={BUILD / 'captions.ass'}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-r", str(FPS),
                "-c:a", "aac", "-b:a", "192k", "-t", "30",
                "-movflags", "+faststart", str(OUT)], check=True)
print("FINAL", OUT, OUT.stat().st_size)
