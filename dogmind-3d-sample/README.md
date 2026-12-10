# DogMind Glossy 3D Sample (30s)

Style sample: glossy 3D cartoon pictures animated into video (zoom/pan
camera moves, crossfades, question-mark/sparkle/heart effects), Helio
narration, orange-word karaoke captions. Pointing theme.

## Files
- `prompts.md` — the 12 image prompts + character lock
- `narration.txt` — voiceover script
- `assemble.py` — full assembly (timing, animation, SFX, loudnorm, captions)
- `images/scene01..12.webp` — generated glossy 3D pictures
- `build/` — phrase voice MP3s, mixes, captions (gitignored)

## Render
Requirements: Python 3 + Pillow, ffmpeg, faster-whisper venv, tts CLI (Helio).
Generate phrase voice files into build/phrase01..12.mp3 (see narration.txt /
build/phrases.txt), then:

```bash
python3 assemble.py
```

Output: files/dogmind-3d-sample-30s.mp4 (1920x1080, 30fps, 30s, ~-16 LUFS).
Each picture stays for its own narration phrase plus a short pause.
