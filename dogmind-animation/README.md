# DogMind Animation Sample (30s)

Real character animation sample for DogMind: rigged 2D cartoon characters
(Main Dog + @Owner stickman) articulated in code — walk/trot/run leg cycles,
pointing arm, head tilt, ear flop, tail wag, blinking, pupil tracking,
squash-and-stretch. No still-image zoom/pan.

## Files
- `animate.py` — the whole animation (characters, scene, timeline, captions)
- `narration.txt` — Helio voiceover lines

## Render
Requirements: Python 3 + Pillow, ffmpeg, DejaVu Sans Bold font.

```bash
# 1. Generate the four voice lines (Helio) into build/line1..4.mp3
#    (any TTS works; line timings are in animate.py LINES)
# 2. Render silent video
python3 animate.py build/video_only.mp4
# 3. Mix voice (delays 0.4s / 7s / 13s / 20.6s) + SFX, loudness ~-16 LUFS
```

Preview a single frame: `python3 animate.py --frame 10 frame.png`

Output: 1920x1080, 30fps, 30s MP4.
