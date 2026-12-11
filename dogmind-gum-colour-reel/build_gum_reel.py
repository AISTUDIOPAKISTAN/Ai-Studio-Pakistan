#!/usr/bin/env python3
"""DogMind gum-colour Reel: 9:16, 22 DISTINCT generated images, voice-exact timing.
Adapted from raisin-sample-v2/build_sample.py (same quality bar):
glossy 3D images, zoompan from 2160x3840 upscales, drifting drawn overlays,
orange-word captions, -16 LUFS two-pass loudnorm, SFX under the voice.
"""
import json, math, re, subprocess
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
IMG = ROOT / "images"
BUILD = ROOT / "build"
OUT = Path.home() / "workspace/goals/dogmind-youtube-channel/files/dogmind-reel-gum-colour-9x16.mp4"
VOICE = ROOT / "voice.mp3"
SFX = Path.home() / "workspace/video-studio/sfx"
W, H, FPS = 1080, 1920, 30
BUILD.mkdir(parents=True, exist_ok=True)

# (stem, start, end) — boundaries at midpoints of inter-beat silence gaps
SCENES = [
    ("img01-hook-lip",          0.00,  2.79),
    ("img02-lift-look",         2.79,  4.53),
    ("img03-pink-healthy",      4.53,  6.49),
    ("img04-good-blood",        6.49,  9.27),
    ("img05-pale-gum-v2",       9.27, 11.99),
    ("img06-anemia-inside",    11.99, 14.39),
    ("img07-cannot-see-vet",   14.39, 17.03),
    ("img08-yellow-gum",       17.03, 19.46),
    ("img09-same-day-vet",     19.46, 22.00),
    ("img10-blue-gum",         22.00, 25.04),
    ("img11-emergency-go",     25.04, 27.42),
    ("img12-bright-red-sun-v2",27.42, 31.92),
    ("img13-cool-water",       31.92, 34.16),
    ("img14-test-intro",       34.16, 36.12),
    ("img15-press-white",      36.12, 40.39),
    ("img16-pink-returns",     40.39, 45.07),
    ("img17-slower-vet",       45.07, 47.62),
    ("img18-black-gum",        47.62, 50.79),
    ("img19-eyelid-check",     50.79, 54.01),
    ("img20-not-mouth",        54.01, 56.30),
    ("img21-whole-body",       56.30, 59.59),
    ("img22-chart",            59.59, 64.08),
]

# (time_s, sfx_file, gain) — no music; heartbeat = two low thumps
SFX_PLAN = [
    (0.00, "whoosh-02.wav",       0.35),
    (2.79, "pop-01.wav",          0.40),
    (4.53, "sparkle-01.wav",      0.35),
    (6.49, "ding-01.wav",         0.35),
    (9.27, "impact-01.wav",       0.55),   # heartbeat thump 1
    (9.72, "impact-01.wav",       0.45),   # heartbeat thump 2
    (11.99, "notification-01.wav", 0.35),
    (15.94, "ding-02.wav",         0.35),
    (17.03, "pop-02.wav",          0.40),
    (19.46, "click-01.wav",        0.40),
    (22.00, "impact-03.wav",       0.50),
    (25.04, "riser-01.wav",        0.35),
    (27.42, "whoosh-03.wav",       0.35),
    (31.92, "drop-01.wav",         0.40),
    (34.16, "click-02.wav",        0.40),
    (36.12, "pop-03.wav",          0.40),
    (40.39, "sparkle-02.wav",      0.35),
    (45.07, "notification-02.wav", 0.35),
    (47.62, "pop-04.wav",          0.40),
    (50.79, "click-03.wav",        0.40),
    (54.01, "whoosh-01.wav",       0.30),
    (56.30, "swipe-01.wav",        0.35),
    (59.59, "ding-01.wav",         0.35),
    (59.90, "sparkle-01.wav",      0.30),
]

def src(stem):
    hits = sorted(IMG.glob(f"media-generation-{stem}-*.webp"))
    assert len(hits) == 1, (stem, hits)
    return hits[0]

def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)

# ---- 0. script-word captions JSON (tiny model mishears: "is"->"as", "him"->"them")
SCRIPT_WORDS = """Your dog's gums can warn you of an emergency. Lift the lip and look.
Pink and moist means healthy. Good blood, good oxygen, all is well.
Pale or white means low blood. Anemia, or bleeding inside that you cannot see. Vet now.
Yellow means the liver is struggling. Same day vet, do not wait.
Blue or purple means no oxygen. This is an emergency. Go now.
Bright red means heatstroke, or a serious infection. Cool him down and call the vet.
Now, the two second test. Press the gum with one finger until it turns white, then let go. If pink comes back in under two seconds, the blood is flowing fine. Slower than that, vet now.
Gums black? That can be normal color. Check the pink inside the lower eyelid instead.
The color is not from the mouth. It is the blood of the whole body, showing through. Check your dog tonight, and tell me in the comments, what color did you see?""".split()
raw = json.loads((ROOT / "words.json").read_text())
# tiny model splits "heatstroke" into "heat"+"stroke": merge back to one word
merged = []
for w in raw:
    if merged and merged[-1]["w"] == "heat" and w["w"] == "stroke":
        merged[-1] = {"w": "heatstroke", "s": merged[-1]["s"], "e": w["e"]}
    else:
        merged.append(w)
raw = merged
assert len(raw) == len(SCRIPT_WORDS), (len(raw), len(SCRIPT_WORDS))
words_script = {"words": [{"text": sw, "start": w["s"], "end": w["e"]}
                          for sw, w in zip(SCRIPT_WORDS, raw)]}
(BUILD / "words_script.json").write_text(json.dumps(words_script))
print("caption words:", len(words_script["words"]), "— script words used, timings from tiny model")

# ---- 1. prepare 2160x3840 stills (source is 1152x2048 9:16, upscale only)
for i, (stem, *_ ) in enumerate(SCENES, 1):
    out = BUILD / f"still{i:02d}.jpg"
    if not out.exists():
        run(["ffmpeg", "-v", "error", "-y", "-i", str(src(stem)),
             "-vf", "scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840",
             "-q:v", "2", str(out)])

# ---- 2. effect overlays (drawn PNGs, transparent)
def overlay_png(name, draw_fn, size=(400, 400)):
    p = BUILD / name
    if p.exists():
        return p
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im), size)
    im.save(p)
    return p

def _qmark(d, s):
    from PIL import ImageFont
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 300)
    d.text((s[0]//2, s[1]//2), "?", fill=(255, 215, 0, 255), font=f, anchor="mm",
           stroke_width=10, stroke_fill=(0, 0, 0, 255))
def _spark(d, s):
    cx, cy = s[0]//2, s[1]//2
    pts = []
    for k in range(8):
        r = 180 if k % 2 == 0 else 45
        a = math.pi/4 * k - math.pi/2
        pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    d.polygon(pts, fill=(255, 215, 0, 230), outline=(255, 255, 255, 255))
def _ring(d, s, color=(255, 60, 60, 235), width=26):
    d.ellipse([width, width, s[0]-width, s[1]-width], outline=color, width=width)
def _timer(d, s):
    d.ellipse([20, 20, s[0]-20, s[1]-20], outline=(0, 220, 255, 235), width=24)
    d.arc([20, 20, s[0]-20, s[1]-20], start=-90, end=180, fill=(255, 215, 0, 255), width=24)

Q  = overlay_png("fx_question.png", _qmark)
SP = overlay_png("fx_sparkle.png", _spark)
AL = overlay_png("fx_alert_ring.png", _ring)
TM = overlay_png("fx_timer_ring.png", _timer)

# per-scene overlay plan: (overlay, x, y, scale, drift_px) in 1080x1920 space
FX = {
    1:  [(Q, 120, 180, 0.55, 25), (Q, 820, 160, 0.40, -25), (Q, 480, 90, 0.32, 15)],
    3:  [(SP, 220, 300, 0.45, 30), (SP, 750, 700, 0.35, -20)],
    4:  [(SP, 800, 250, 0.40, 25), (SP, 150, 900, 0.35, -20)],
    5:  [(AL, 700, 250, 0.55, 20)],
    6:  [(AL, 750, 200, 0.45, -20)],
    8:  [(SP, 800, 350, 0.40, 20)],
    10: [(AL, 720, 280, 0.55, 20)],
    11: [(AL, 350, 180, 0.60, 25), (AL, 750, 900, 0.45, -20)],
    12: [(SP, 780, 300, 0.40, 20)],
    14: [(TM, 700, 350, 0.55, 15)],
    15: [(TM, 720, 300, 0.45, 15)],
    16: [(TM, 700, 320, 0.55, 15), (SP, 200, 800, 0.35, -20)],
    17: [(TM, 700, 300, 0.50, -15)],
    19: [(SP, 800, 300, 0.35, 20)],
    21: [(SP, 820, 250, 0.40, 20), (SP, 150, 900, 0.35, -20)],
    22: [(SP, 180, 500, 0.40, 25), (SP, 880, 500, 0.40, -25), (SP, 530, 950, 0.35, 15)],
}

# ---- 3. render each scene: zoompan + drifting overlays
segs = []
for i, (stem, s, e) in enumerate(SCENES, 1):
    dur = round(e - s, 2)
    frames = int(round(dur * FPS))
    seg = BUILD / f"seg{i:02d}.mp4"
    if seg.exists():
        segs.append(seg)
        continue
    zin = (i % 2 == 1)
    z0, z1 = (1.00, 1.14) if zin else (1.14, 1.00)
    graph = (f"[0:v]scale=2160:3840,zoompan=z='({z0})+({z1-z0})*on/{frames}':"
             f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=30,"
             f"format=yuv420p[v0]")
    for j, (png, x, y, sc, drift) in enumerate(FX.get(i, [])):
        graph += (
            f";[{j+1}:v]scale={int(400*sc)}:-1[ov{j}];"
            f"[v{j}][ov{j}]overlay="
            f"x='{x}+{drift}*t/{dur:.2f}':y='{y}':eof_action=pass[v{j+1}]"
        )
    inputs = ["ffmpeg", "-v", "error", "-y", "-i", str(BUILD / f"still{i:02d}.jpg")]
    for j, (png, *_rest) in enumerate(FX.get(i, [])):
        inputs += ["-i", str(png)]
    n_out = len(FX.get(i, []))
    run(inputs + ["-filter_complex", graph, "-map", f"[v{n_out}]",
                  "-frames:v", str(frames), "-c:v", "libx264", "-crf", "18",
                  "-preset", "veryfast", "-r", "30", str(seg)])
    segs.append(seg)

total_frames = sum(int(round((e - s) * FPS)) for _, s, e in SCENES)
print("total frames:", total_frames, "=> video duration", total_frames / FPS, "s")

# ---- 4. concat
lst = BUILD / "concat.txt"
lst.write_text("".join(f"file '{s}'\n" for s in segs))
silent = BUILD / "video_only.mp4"
if not silent.exists():
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
         "-c", "copy", str(silent)])

# ---- 5. captions ASS from script words (9:16, orange highlight)
ass = BUILD / "captions.ass"
if not ass.exists():
    run([str(Path.home() / "workspace/whisper-venv/bin/python"),
         str(Path.home() / "workspace/video-studio/tools/words_to_ass.py"),
         str(BUILD / "words_script.json"), str(ass),
         "--preset", "9x16", "--highlight", "orange", "--margin-v", "100"])

# ---- 6. mix voice + SFX, then loudnorm two-pass on the MIX
mix = BUILD / "mix.m4a"
if not mix.exists():
    inputs = ["ffmpeg", "-v", "error", "-y", "-i", str(VOICE)]
    filt = []
    for k, (t, f, g) in enumerate(SFX_PLAN):
        inputs += ["-i", str(SFX / f)]
        filt.append(f"[{k+1}:a]volume={g},adelay={int(t*1000)}:all=1[a{k+1}]")
    n = len(SFX_PLAN) + 1
    amix = "".join(f"[a{k}]" for k in range(1, n))
    filt.append(f"[0:a]{amix}amix=inputs={n}:normalize=0:duration=first,apad[aout]")
    run(inputs + ["-filter_complex", ";".join(filt), "-map", "[aout]",
                  "-t", str(total_frames / FPS), "-c:a", "aac", "-b:a", "192k", str(mix)])

norm = BUILD / "mix_norm.m4a"
if not norm.exists():
    p1 = subprocess.run(["ffmpeg", "-v", "info", "-i", str(mix),
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^}]*\"input_i\"[^}]*\}", p1.stderr, re.S)
    meas = json.loads(m.group(0))
    print("loudnorm pass1:", meas)
    run(["ffmpeg", "-v", "error", "-y", "-i", str(mix),
         "-af", ("loudnorm=I=-16:TP=-1.5:LRA=11:"
                f"measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:"
                f"measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:"
                f"offset={meas['target_offset']}:linear=true"),
         "-ar", "48000", str(norm)])

# ---- 7. final mux + burn captions
run(["ffmpeg", "-v", "error", "-y", "-i", str(silent), "-i", str(norm),
     "-vf", f"ass={ass}", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
     "-c:a", "aac", "-b:a", "192k", "-t", str(total_frames / FPS), str(OUT)])
print("DONE", OUT)
