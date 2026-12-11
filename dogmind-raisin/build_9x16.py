#!/usr/bin/env python3
"""DogMind Christmas raisin 9:16 build (1080x1920, 30fps).

Layout: thumbnail A on top (1080x608), full 16:9 picture below
letterboxed ZERO crop (1080x608), orange-word captions burned in the
black band BELOW the video (captions_9x16.ass, MarginV 340).
Picture is re-rendered caption-free from the same per-scene filters as
assemble_16x9.py (ass filter stripped) so captions appear exactly once.
Segmented/resume-safe: 12 chunks in build9/, valid chunks skipped.
Audio: same mix_norm.wav as 16:9 (~-16 LUFS).

Usage:
  python3 build_9x16.py chunk N   # render chunk N (1..12)
  python3 build_9x16.py final     # concat chunks + mux audio
"""
import re, subprocess, sys
from pathlib import Path
import assemble_16x9 as a16

ROOT = Path(__file__).resolve().parent
BUILD9 = ROOT / "build9"
THUMB = ROOT.parent.parent / "files" / "dogmind-video-raisin-thumbnail-A.png"
OUT = ROOT.parent.parent / "files" / "dogmind-video-raisin-9x16.mp4"
FPS = 30

def chunk9_path(c):
    return BUILD9 / f"chunk{c:02d}.mp4"

def chunk9_valid(c, t0, t1):
    p = chunk9_path(c)
    if not p.exists() or p.stat().st_size < 1_000_000:
        return False
    try:
        return abs(a16.probe_dur(p) - (t1 - t0)) < 0.6
    except Exception:
        return False

def chunk_ass9(c, t0, t1):
    lines = (ROOT / "captions_9x16.ass").read_text().splitlines()
    out = []
    for line in lines:
        if line.startswith("Dialogue:"):
            parts = line.split(",", 9)
            start, end = a16.parse_ass_time(parts[1]), a16.parse_ass_time(parts[2])
            if end <= t0 or start >= t1:
                continue
            parts[1] = a16.ass_time(max(start, t0) - t0)
            parts[2] = a16.ass_time(min(end, t1) - t0)
            line = ",".join(parts)
        out.append(line)
    BUILD9.mkdir(parents=True, exist_ok=True)
    p = BUILD9 / f"captions9_chunk{c:02d}.ass"
    p.write_text("\n".join(out) + "\n")
    return p

def render_chunk9(c):
    BUILD9.mkdir(parents=True, exist_ok=True)
    eff_dir = a16.make_effect_stamps()
    s_idx, e_idx = a16.chunk_bounds()[c - 1]
    t0, t1 = a16.SCENES[s_idx]["start"], a16.SCENES[e_idx - 1]["end"]
    if chunk9_valid(c, t0, t1):
        print(f"9x16 chunk {c}: already valid, skip", flush=True)
        return
    dur = t1 - t0
    # input 0 = thumbnail; then scene/effect inputs in same order as 16:9
    inputs = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(THUMB)]
    for idx in range(s_idx, e_idx):
        sc = a16.SCENES[idx]
        n = max(2, round(sc["end"] * FPS) - round(sc["start"] * FPS))
        inputs += ["-i", str(a16.VAR / f"scene{sc['index']:03d}.jpg")]
        if sc["effect"] != "none":
            inputs += ["-loop", "1", "-t", f"{n / FPS:.3f}", "-i", str(eff_dir / f"{sc['effect']}.png")]
    # reuse exact 16:9 scene filter graph, shift input indices +1, strip burned captions
    filt = (a16.BUILD / f"filter_chunk{c:02d}.txt").read_text()
    filt = re.sub(r"\[(\d+):v\]", lambda m: f"[{int(m.group(1)) + 1}:v]", filt)
    filt, nsub = re.subn(r",ass=[^,]+,format=yuv420p\[out\]\s*$", "[vid]", filt)
    assert nsub == 1, f"caption tail not found in filter_chunk{c:02d}"
    ass = chunk_ass9(c, t0, t1)
    filt += (
        ";\n[0:v]scale=1080:608:flags=lanczos,setsar=1,fps=30,format=yuv420p[thumb]"
        ";\n[vid]scale=1080:608:flags=lanczos,setsar=1,fps=30,format=yuv420p[main]"
        ";\n[thumb][main]vstack=inputs=2[stack]"
        f";\n[stack]pad=1080:1920:0:0:color=black,ass={ass},format=yuv420p[out]"
    )
    script = BUILD9 / f"filter9_chunk{c:02d}.txt"
    script.write_text(filt)
    tmp = BUILD9 / f"chunk{c:02d}.tmp.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
           "-filter_complex_script", str(script), "-map", "[out]",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-r", str(FPS),
           "-video_track_timescale", "30000", str(tmp)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"9x16 chunk {c} ffmpeg failed: {r.stderr[-2000:]}")
    tmp.replace(chunk9_path(c))
    print(f"9x16 chunk {c}: scenes {s_idx+1}-{e_idx} {t0:.2f}-{t1:.2f}s "
          f"-> {chunk9_path(c).stat().st_size/1e6:.1f} MB "
          f"dur={a16.probe_dur(chunk9_path(c)):.2f}s", flush=True)

def make_final():
    for c, (s_idx, e_idx) in enumerate(a16.chunk_bounds(), 1):
        t0, t1 = a16.SCENES[s_idx]["start"], a16.SCENES[e_idx - 1]["end"]
        if not chunk9_valid(c, t0, t1):
            sys.exit(f"9x16 chunk {c} missing/invalid — render it first")
    lst = BUILD9 / "concat.txt"
    lst.write_text("".join(f"file '{chunk9_path(c)}'\n" for c in range(1, 13)))
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(lst), "-i", str(a16.BUILD / "mix_norm.wav"),
         "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
         "-t", str(a16.DURATION), "-movflags", "+faststart", str(OUT)], check=True)
    print(f"FINAL 9x16 {OUT} {OUT.stat().st_size} bytes dur={a16.probe_dur(OUT):.2f}s")

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "chunk":
        render_chunk9(int(sys.argv[2]))
    elif cmd == "final":
        make_final()
    else:
        sys.exit(f"unknown command {cmd}")
