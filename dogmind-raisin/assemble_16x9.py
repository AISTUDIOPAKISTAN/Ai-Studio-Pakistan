#!/usr/bin/env python3
"""DogMind Christmas raisin 16:9 assembly.

241 scenes from scene_plan.json over 48 glossy-3D base images
(Main Dog + @Owner stickman). Distinct variant picture per scene,
zoom/pan motion in every scene (ffmpeg zoompan from a single still,
d=frames, upscaled 3840px source for smoothness; clean cuts between
scenes), drawn effect overlays (no words), orange-word captions
burned per chunk, voice + low SFX, dynamic two-pass loudnorm to
~-16 LUFS. Segmented / resume-safe encode: 12 chunks in build/
(libx264 veryfast, crf 18), valid chunks are skipped on re-run.
Note: parallel chunk renders are safe once build/effects/*.png exist.

Usage:
  python3 assemble_16x9.py variants     # make 241 variant JPGs
  python3 assemble_16x9.py chunk N      # render chunk N (1..12)
  python3 assemble_16x9.py chunks       # render all missing chunks (serial)
  python3 assemble_16x9.py audio        # voice+SFX mix + loudnorm
  python3 assemble_16x9.py final        # concat chunks + mux audio
  python3 assemble_16x9.py all          # everything serially
"""
import hashlib, json, math, os, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
IMG = ROOT / "images"
VAR = IMG / "variants"
BUILD = ROOT / "build"
SFX = Path.home() / "workspace/video-studio/sfx"
VOICE = Path.home() / "workspace/user/files/One_small_raisin_in_Brian_Deep_Resonant_and_C_3_b3zx.mp3"
OUT = Path.home() / "workspace/goals/dogmind-youtube-channel/files/dogmind-video-raisin-16x9.mp4"
W, H, FPS = 1920, 1080, 30
NCHUNKS = 12

plan = json.loads((ROOT / "scene_plan.json").read_text())
SCENES = plan["scenes"]
DURATION = float(plan["duration"])  # 1099.88

# ---------------------------------------------------------------- variants
def make_variants():
    # clean stray media-generation-* files, keep base*.webp only
    removed = 0
    for f in IMG.glob("media-generation-*"):
        f.unlink(); removed += 1
    print(f"cleaned {removed} stray media-generation-* files")
    VAR.mkdir(parents=True, exist_ok=True)
    bases = {}
    def base(n):
        if n not in bases:
            bases[n] = Image.open(IMG / f"base{n:02d}.webp").convert("RGB")
        return bases[n]
    for sc in SCENES:
        i, v = sc["index"], sc["variant"]
        im = base(sc["base_image"]).copy()  # 2048x1152
        bw, bh = im.size
        # deterministic per-scene jitter so repeats are genuinely distinct
        jx = ((i * 37) % 41) - 20          # -20..20 px
        jy = ((i * 53) % 31) - 15
        if v == "full":
            out = im.resize((W, H), Image.LANCZOS)
        elif v in ("crop-left", "crop-right"):
            cw = int(bw * 0.84); ch = int(cw * 9 / 16)
            x0 = 0 if v == "crop-left" else bw - cw
            x0 = max(0, min(bw - cw, x0 + jx))
            y0 = max(0, min(bh - ch, (bh - ch) // 2 + jy))
            out = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
        elif v == "close":
            cw = int(bw * 0.70); ch = int(cw * 9 / 16)
            x0 = max(0, min(bw - cw, (bw - cw) // 2 + jx * 2))
            y0 = max(0, min(bh - ch, (bh - ch) // 2 + jy))
            out = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
        elif v == "flip":
            out = im.transpose(Image.FLIP_LEFT_RIGHT).resize((W, H), Image.LANCZOS)
        elif v == "grade":
            out = im.resize((W, H), Image.LANCZOS)
            warm = (i % 2 == 0)
            r, g, b = out.split()
            if warm:
                r = r.point(lambda p: min(255, int(p * 1.06)))
                b = b.point(lambda p: int(p * 0.93))
            else:
                r = r.point(lambda p: int(p * 0.95))
                b = b.point(lambda p: min(255, int(p * 1.07)))
            out = Image.merge("RGB", (r, g, b))
            out = ImageEnhance.Color(out).enhance(1.08)
        else:
            raise ValueError(v)
        # subtle per-scene grade so even same base+variant repeats differ
        out = ImageEnhance.Brightness(out).enhance(0.995 + (i % 7) * 0.004)
        out = ImageEnhance.Color(out).enhance(0.99 + (i % 5) * 0.012)
        out = ImageEnhance.Contrast(out).enhance(0.995 + (i % 3) * 0.006)
        out.save(VAR / f"scene{i:03d}.jpg", quality=92)
    hashes = [hashlib.md5((VAR / f"scene{s['index']:03d}.jpg").read_bytes()).hexdigest()
              for s in SCENES]
    print(f"variants: {len(hashes)} files, {len(set(hashes))} unique MD5")

# ---------------------------------------------------------------- chunks
def chunk_bounds():
    """Split scenes into NCHUNKS chunks of ~equal duration, on scene starts."""
    target = DURATION / NCHUNKS
    bounds, start_idx = [], 0
    for c in range(NCHUNKS):
        if c == NCHUNKS - 1:
            end_idx = len(SCENES)
        else:
            end_idx = start_idx + 1
            while (end_idx < len(SCENES) and
                   SCENES[end_idx]["start"] < (c + 1) * target):
                end_idx += 1
        bounds.append((start_idx, end_idx))
        start_idx = end_idx
    return bounds

def chunk_path(c):
    return BUILD / f"chunk{c:02d}.mp4"

def probe_dur(p):
    try:
        return float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(p)]).decode().strip())
    except Exception:
        return -1.0

def chunk_valid(c, s_idx, e_idx):
    p = chunk_path(c)
    if not p.exists() or p.stat().st_size < 100_000:
        return False
    want = SCENES[e_idx - 1]["end"] - SCENES[s_idx]["start"]
    return abs(probe_dur(p) - want) < 0.6

# ---------------------------------------------------------------- effects
def _q_stamp(size):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                              int(size * 0.92))
    d.text((size / 2, size / 2), "?", font=font, fill=(255, 200, 40, 255),
           stroke_width=max(4, size // 22), stroke_fill=(20, 16, 8, 255), anchor="mm")
    return im

Q_STAMPS = {s: _q_stamp(s) for s in (110, 150, 200)}

def _glow_stamp(size=520):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for r in range(size // 2, 0, -8):
        a = int(90 * (1 - r / (size / 2)) ** 2)
        d.ellipse([size/2 - r, size/2 - r, size/2 + r, size/2 + r],
                  fill=(255, 220, 130, a))
    return im.filter(ImageFilter.GaussianBlur(30))

GLOW = _glow_stamp()

def _arrow_stamp(w=340, h=170):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(10, h*0.38), (w*0.62, h*0.38), (w*0.62, h*0.12), (w-10, h*0.5),
           (w*0.62, h*0.88), (w*0.62, h*0.62), (10, h*0.62)]
    d.polygon(pts, fill=(255, 140, 30, 240), outline=(60, 30, 0, 255), width=6)
    return im

ARROW = _arrow_stamp()

def _star(d, cx, cy, r, alpha):
    pts = []
    for k in range(8):
        ang = k * math.pi / 4
        rad = r if k % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=(255, 226, 130, alpha))

def _heart(d, cx, cy, s, alpha):
    d.ellipse([cx - s, cy - s * 0.9, cx, cy + s * 0.1], fill=(255, 105, 150, alpha))
    d.ellipse([cx, cy - s * 0.9, cx + s, cy + s * 0.1], fill=(255, 105, 150, alpha))
    d.polygon([(cx - s * 0.92, cy - s * 0.25), (cx + s * 0.92, cy - s * 0.25),
               (cx, cy + s * 1.05)], fill=(255, 105, 150, alpha))

def add_effect(im, effect, tsec, seed):
    """Draw effect overlay on RGB frame; tsec = seconds into scene."""
    if effect == "none":
        return im
    fade = min(1.0, tsec / 0.35)
    if effect == "question":
        for k, (x, y, size) in enumerate([(0.70, 0.17, 200), (0.81, 0.11, 150),
                                          (0.89, 0.21, 110)]):
            pop = min(1.0, max(0.0, (tsec - k * 0.18) / 0.25))
            if pop <= 0:
                continue
            stamp = Q_STAMPS[size]
            if pop < 1.0:
                s2 = max(10, int(size * (0.55 + 0.45 * pop)))
                stamp = stamp.resize((s2, s2), Image.BILINEAR)
            bob = int(math.sin(tsec * 3.2 + k * 1.7 + seed) * 12)
            im.paste(stamp, (int(W * x - stamp.width / 2),
                             int(H * y + bob - stamp.height / 2)), stamp)
        return im
    if effect == "glow":
        pulse = 0.85 + 0.15 * math.sin(tsec * 2.4 + seed)
        s2 = int(GLOW.width * pulse * (0.7 + 0.3 * fade))
        g = GLOW.resize((s2, s2), Image.BILINEAR)
        im.paste(g, (int(W * 0.5 - s2 / 2), int(H * 0.42 - s2 / 2)), g)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        for k, (x, y) in enumerate([(0.3, 0.25), (0.7, 0.2), (0.55, 0.6), (0.82, 0.5)]):
            ph = (tsec * 0.8 + k * 0.3 + seed) % 1.0
            a = int(220 * math.sin(ph * math.pi) * fade)
            if a > 10:
                _star(d, W * x, H * y, 16 + 30 * math.sin(ph * math.pi), a)
        return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    if effect == "arrow":
        slide = min(1.0, tsec / 0.45)
        ease = slide * slide * (3 - 2 * slide)
        x = int(W * (0.18 + 0.30 * ease) + math.sin(tsec * 3 + seed) * 10)
        y = int(H * 0.30)
        im.paste(ARROW, (x, y), ARROW)
        return im
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    if effect == "sparkle":
        spots = [(0.18, 0.22), (0.82, 0.18), (0.62, 0.30), (0.30, 0.62),
                 (0.90, 0.55), (0.12, 0.70)]
        for k, (x, y) in enumerate(spots):
            ph = (tsec * 0.9 + k * 0.37 + seed) % 1.0
            a = int(235 * math.sin(ph * math.pi) * fade)
            if a > 10:
                _star(d, W * x, H * y, 14 + 36 * math.sin(ph * math.pi), a)
    elif effect == "heart":
        for k in range(6):
            ph = (tsec * 0.45 + k * 0.21 + seed) % 1.0
            x = W * (0.58 + 0.07 * k) + math.sin(tsec * 2 + k * 2.1) * 16
            y = H * (0.62 - 0.38 * ph)
            a = int(235 * math.sin(ph * math.pi) * fade)
            if a > 10:
                _heart(d, x, y, 20 + 10 * math.sin(k * 2.3), a)
    return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")

# ---------------------------------------------------------------- camera
# (zoom_from, zoom_to, pan_x -1..1, pan_y -1..1)
MOVES = [
    (1.00, 1.09,  0.3,  0.0), (1.10, 1.01, -0.3,  0.1),
    (1.02, 1.10,  0.8,  0.0), (1.09, 1.02, -0.8, -0.1),
    (1.00, 1.08,  0.0, -0.5), (1.08, 1.00,  0.2,  0.5),
]
# hook scenes 1-4: one continuous raisin-roll — same pan direction,
# zoom keeps tightening across the four scenes
HOOK_MOVES = [
    (1.00, 1.05, 0.5, 0.2), (1.03, 1.08, 0.6, 0.3),
    (1.05, 1.10, 0.3, 0.2), (1.08, 1.14, 0.0, 0.1),
]
SRC_W, SRC_H = 2304, 1296  # variant upscaled 1.2x for zoom headroom

_cache = {}
def scene_src(idx):
    if idx not in _cache:
        if len(_cache) > 3:
            _cache.clear()
        im = Image.open(VAR / f"scene{SCENES[idx]['index']:03d}.jpg").convert("RGB")
        _cache[idx] = im.resize((SRC_W, SRC_H), Image.BILINEAR)
    return _cache[idx]

def ease(x):
    return x * x * (3 - 2 * x)

def frame_base(idx, local):
    src = scene_src(idx)
    if idx < 4:
        z0, z1, px, py = HOOK_MOVES[idx]
    else:
        z0, z1, px, py = MOVES[idx % len(MOVES)]
    e = ease(min(1.0, max(0.0, local)))
    z = z0 + (z1 - z0) * e
    cw = int(SRC_W / z); ch = int(SRC_H / z)
    slack_x, slack_y = SRC_W - cw, SRC_H - ch
    cx = SRC_W / 2 + px * slack_x / 2 * (e - 0.5) * 2 * 0.5
    cy = SRC_H / 2 + py * slack_y / 2 * (e - 0.5) * 2 * 0.5
    x0 = int(max(0, min(slack_x, cx - cw / 2)))
    y0 = int(max(0, min(slack_y, cy - ch / 2)))
    return src.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)

# ---------------------------------------------------------------- captions per chunk
def ass_time(t):
    t = max(0.0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def parse_ass_time(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)

def chunk_ass(c, t0, t1):
    lines = (ROOT / "captions_16x9.ass").read_text().splitlines()
    head, events = [], []
    for ln in lines:
        if ln.startswith("Dialogue:"):
            parts = ln.split(",", 9)
            start, end = parse_ass_time(parts[1]), parse_ass_time(parts[2])
            if end <= t0 or start >= t1:
                continue
            parts[1] = ass_time(max(start, t0) - t0)
            parts[2] = ass_time(min(end, t1) - t0)
            events.append(",".join(parts))
        elif not events:
            head.append(ln)
    p = BUILD / f"captions_chunk{c:02d}.ass"
    p.write_text("\n".join(head + events) + "\n")
    return p

# ---------------------------------------------------------------- render chunk
# ---------------------------------------------------------------- effect stamps
def make_effect_stamps():
    d = BUILD / "effects"; d.mkdir(parents=True, exist_ok=True)
    if all((d / f"{n}.png").exists() and (d / f"{n}.png").stat().st_size > 1000
           for n in ("question", "sparkle", "heart", "glow", "arrow")):
        return d  # already made; avoids parallel chunks rewriting stamps in use
    # question cluster
    im = Image.new("RGBA", (720, 440), (0, 0, 0, 0))
    for (x, y, s) in [(180, 210, 210), (400, 140, 160), (590, 230, 120)]:
        st = _q_stamp(s); im.paste(st, (x - s // 2, y - s // 2), st)
    im.save(d / "question.png")
    # sparkle cluster
    im = Image.new("RGBA", (1600, 900), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    for (x, y, r) in [(280, 200, 52), (1300, 160, 60), (980, 300, 42),
                      (480, 560, 46), (1420, 520, 40), (190, 650, 38),
                      (760, 150, 34), (1150, 680, 36)]:
        _star(dr, x, y, r, 235)
    im.save(d / "sparkle.png")
    # hearts cluster
    im = Image.new("RGBA", (720, 620), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    for (x, y, s) in [(140, 430, 44), (300, 320, 56), (470, 420, 40),
                      (590, 260, 50), (380, 150, 36), (180, 190, 32)]:
        _heart(dr, x, y, s, 240)
    im.save(d / "heart.png")
    # glow
    g = _glow_stamp(900); g.save(d / "glow.png")
    # arrow
    _arrow_stamp(380, 190).save(d / "arrow.png")
    return d

# ---------------------------------------------------------------- render chunk
def render_chunk(c):
    """ffmpeg zoompan per scene (single still input, d=frames; never -loop
    for the scene picture), clean cuts, effect PNG overlay per scene,
    captions burned, veryfast/crf18. Resume-safe: valid chunks skipped."""
    BUILD.mkdir(parents=True, exist_ok=True)
    eff_dir = make_effect_stamps()
    s_idx, e_idx = chunk_bounds()[c - 1]
    t0, t1 = SCENES[s_idx]["start"], SCENES[e_idx - 1]["end"]
    if chunk_valid(c, s_idx, e_idx):
        print(f"chunk {c}: already valid, skip", flush=True)
        return
    ass = chunk_ass(c, t0, t1)
    inputs, filters, labels = [], [], []
    inp = 0
    for idx in range(s_idx, e_idx):
        sc = SCENES[idx]
        n = max(2, round(sc["end"] * FPS) - round(sc["start"] * FPS))
        dur = n / FPS
        inputs += ["-i", str(VAR / f"scene{sc['index']:03d}.jpg")]
        z0, z1, px, py = HOOK_MOVES[idx] if idx < 4 else MOVES[idx % len(MOVES)]
        p = f"(on/{n-1})"
        e = f"({p}*{p}*(3-2*{p}))"
        z = f"{z0}+({z1-z0})*{e}"
        x = f"(iw-iw/zoom)/2+{px}*(iw-iw/zoom)/2*({e}-0.5)*1.6"
        y = f"(ih-ih/zoom)/2+{py}*(ih-ih/zoom)/2*({e}-0.5)*1.6"
        filters.append(
            f"[{inp}:v]scale=3840:2160,zoompan=z='{z}':x='{x}':y='{y}'"
            f":d={n}:s={W}x{H}:fps={FPS},setsar=1[v{idx}]")
        inp += 1
        eff = sc["effect"]
        if eff != "none":
            inputs += ["-loop", "1", "-t", f"{dur:.3f}", "-i", str(eff_dir / f"{eff}.png")]
            fade_out = max(0.0, dur - 0.35)
            scale_anim = ""
            if eff in ("question", "heart", "glow"):
                scale_anim = (",scale=w='trunc(iw*(0.78+0.22*min(1,t/0.4))/2)*2'"
                              ":h='trunc(ih*(0.78+0.22*min(1,t/0.4))/2)*2':eval=frame")
            filters.append(
                f"[{inp}:v]format=yuva420p{scale_anim},"
                f"fade=t=in:st=0:d=0.3:alpha=1,"
                f"fade=t=out:st={fade_out:.3f}:d=0.35:alpha=1[e{idx}]")
            inp += 1
            if eff == "question":
                ox, oy = "1120", "'36+12*sin(3.2*t)'"
            elif eff == "sparkle":
                ox, oy = "'160+8*sin(2.1*t)'", "'50+8*cos(1.7*t)'"
            elif eff == "heart":
                ox, oy = "1060", f"'150-70*t/{dur:.3f}+8*sin(2*t)'"
            elif eff == "glow":
                ox, oy = "510", "40"
            else:  # arrow slides in
                ox, oy = "'240+430*min(1,t/0.45)+10*sin(3*t)'", "300"
            filters.append(f"[v{idx}][e{idx}]overlay=x={ox}:y={oy}[v{idx}o]")
            labels.append(f"[v{idx}o]")
        else:
            labels.append(f"[v{idx}]")
    filters.append("".join(labels) +
                   f"concat=n={len(labels)}:v=1:a=0,ass={ass},format=yuv420p[out]")
    script = BUILD / f"filter_chunk{c:02d}.txt"
    script.write_text(";\n".join(filters))
    tmp = BUILD / f"chunk{c:02d}.tmp.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
           "-filter_complex_script", str(script), "-map", "[out]",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-r", str(FPS),
           "-video_track_timescale", "30000", str(tmp)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"chunk {c} ffmpeg failed: {r.stderr[-2000:]}")
    tmp.replace(chunk_path(c))
    print(f"chunk {c}: scenes {s_idx+1}-{e_idx} {t0:.2f}-{t1:.2f}s "
          f"-> {chunk_path(c).stat().st_size/1e6:.1f} MB "
          f"dur={probe_dur(chunk_path(c)):.2f}s", flush=True)

# ---------------------------------------------------------------- audio
def sfx_plan():
    plan_sfx = []  # (time, file, volume)
    for i, sc in enumerate(SCENES):
        t = sc["start"]
        if i > 0 and i % 5 == 0:
            plan_sfx.append((t, f"whoosh-0{1 + (i // 5) % 4}.wav", 0.16))
        eff = sc["effect"]
        if eff == "sparkle":
            plan_sfx.append((t + 0.1, "sparkle-01.wav" if i % 2 else "sparkle-02.wav", 0.20))
        elif eff == "question" and i % 2 == 0:
            plan_sfx.append((t + 0.05, "pop-01.wav" if i % 4 == 0 else "pop-02.wav", 0.16))
        elif eff == "heart" and i % 2 == 0:
            plan_sfx.append((t + 0.1, "ding-01.wav", 0.12))
        elif eff == "glow":
            plan_sfx.append((t + 0.1, "sparkle-02.wav", 0.16))
        elif eff == "arrow":
            plan_sfx.append((t, "whoosh-02.wav", 0.18))
    # hook: raisin roll pops
    plan_sfx += [(4.3, "pop-03.wav", 0.20), (6.1, "pop-04.wav", 0.20)]
    return sorted(plan_sfx)

def read_wav_mono(path):
    with wave.open(str(path)) as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        data = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            data = data.reshape(-1, ch).mean(axis=1)
    return sr, data

def make_audio():
    BUILD.mkdir(parents=True, exist_ok=True)
    voice_wav = BUILD / "voice_48k.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(VOICE),
                    "-ar", "48000", "-ac", "1", str(voice_wav)], check=True)
    sr, voice = read_wav_mono(voice_wav)
    total = int(math.ceil(DURATION * sr))
    if len(voice) < total:
        voice = np.pad(voice, (0, total - len(voice)))
    voice = voice[:total]
    mix = voice.copy()
    sfx_cache = {}
    plan_sfx = sfx_plan()
    for t, name, vol in plan_sfx:
        if name not in sfx_cache:
            sfx_cache[name] = read_wav_mono(SFX / name)[1]
        s = sfx_cache[name] * vol
        pos = int(t * sr)
        end = min(total, pos + len(s))
        if end > pos:
            mix[pos:end] += s[:end - pos]
    print(f"audio: voice {len(voice)/sr:.2f}s + {len(plan_sfx)} SFX")
    mix = np.clip(mix, -0.98, 0.98)
    mix_wav = BUILD / "mix.wav"
    with wave.open(str(mix_wav), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((mix * 32767).astype(np.int16).tobytes())
    # dynamic two-pass loudnorm to ~-16 LUFS
    meas = subprocess.run(
        ["ffmpeg", "-i", str(mix_wav), "-af",
         "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    stats = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    print("loudnorm measured", stats)
    ln = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={stats['input_i']}"
          f":measured_TP={stats['input_tp']}:measured_LRA={stats['input_lra']}"
          f":measured_thresh={stats['input_thresh']}"
          f":offset={stats['target_offset']}:linear=true")
    norm = BUILD / "mix_norm.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mix_wav),
                    "-af", ln, "-ar", "48000", "-ac", "2", str(norm)], check=True)
    # verify
    meas2 = subprocess.run(
        ["ffmpeg", "-i", str(norm), "-af", "loudnorm=print_format=json",
         "-f", "null", "-"], capture_output=True, text=True).stderr
    stats2 = json.loads(meas2[meas2.rindex("{"):meas2.rindex("}") + 1])
    print("loudnorm result", stats2)

# ---------------------------------------------------------------- final
def make_final():
    bounds = chunk_bounds()
    for c, (s_idx, e_idx) in enumerate(bounds, 1):
        if not chunk_valid(c, s_idx, e_idx):
            sys.exit(f"chunk {c} missing/invalid — render it first")
    lst = BUILD / "concat.txt"
    lst.write_text("".join(f"file '{chunk_path(c)}'\n" for c in range(1, NCHUNKS + 1)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(lst), "-i", str(BUILD / "mix_norm.wav"),
         "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
         "-t", str(DURATION), "-movflags", "+faststart", str(OUT)], check=True)
    print(f"FINAL {OUT} {OUT.stat().st_size/1e6:.1f} MB dur={probe_dur(OUT):.2f}s")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "variants":
        make_variants()
    elif cmd == "chunk":
        render_chunk(int(sys.argv[2]))
    elif cmd == "chunks":
        for c in range(1, NCHUNKS + 1):
            render_chunk(c)
    elif cmd == "audio":
        make_audio()
    elif cmd == "final":
        make_final()
    elif cmd == "all":
        make_variants()
        for c in range(1, NCHUNKS + 1):
            render_chunk(c)
        make_audio(); make_final()
    else:
        sys.exit(f"unknown command {cmd}")
