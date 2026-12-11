# DogMind Reel — What Does Your Dog's Gum Color Say? (project source)

Built 2026-12-11. Fresh build — nothing reused from the raisin project.
Deliverable: `files/dogmind-reel-gum-colour-9x16.mp4` (1080×1920, 30fps, 64.07s)
+ Drive upload (link + size in the upload file). Upload file:
`files/dogmind-reel-gum-colour-upload-file.md`.

## Inputs
- Script: `files/dogmind-reel-gum-colour-script.md` (9 beats, facts verified
  against Merck Veterinary Manual triage table; narration wording unchanged).
- Voice: `voice.mp3` — Helio, 64.08s, 165 words. Garble checks passed
  (97.9% match). Helio pronounces "all is well" like "all as well" — voice
  pronunciation, not a garble; captions use script words.
- Word timings: `words.json` (tiny model). Note: it splits "heatstroke" into
  "heat"+"stroke" and mishears "is"→"as", "him"→"them" — the build script
  merges the split and uses script words for captions.
- SFX: `~/workspace/video-studio/sfx/` (34 CC0 WAVs).

## Files here
- `scene_plan.md` — 22 scenes with voice-exact boundaries + SFX plan.
- `prompts.md` — style lock + all 22 image prompts (2 replaced after QC, see below).
- `build_gum_reel.py` — full build: stills → zoompan segments + drifting
  overlays → concat → captions → voice+SFX mix → loudnorm two-pass → final mux.
- `build/captions.ass` — orange-word karaoke captions (9:16, Montserrat 64).
- `build/words_script.json` — script words with tiny-model timings.
- `build.log` — full build log (EXIT=0).
- `images/` — 24 generated WEBPs: 22 used (22 unique MD5s) + 2 unused v1s
  (`img05-pale-gum` and `img12-bright-red-sun`, replaced by `-v2` files after
  visual QC because the gum colour was not clearly visible in v1).
- `build/` — segment mp4s, stills, overlay PNGs, mix audio, frame grabs
  (`build/frames/`), final transcription word list.

## Verification (all done before delivery)
- `video_qc.py` PASS: 64.07s, 1080×1920 @30fps, 23.6 MB, −16.90 LUFS,
  true peak −0.83 dBTP, 0 black, 0 silent intervals.
- Frames read at 9 timestamps: dog/stickman correct, chart colours correct
  (pink/pale/yellow/blue/red, labels legible), captions legible orange word,
  no stray overlay words.
- Motion (mean abs pixel diff): 19.65–35.32 across 7 intervals — every scene moves.
- Faster-whisper re-transcription of the finished file: hook + ending word-exact.
- Drive size verified exact: 23,575,235 bytes.

## Rebuild
`python3 build_gum_reel.py` (idempotent — skips finished segments; delete
`build/seg*.mp4` to force a re-render, delete `build/mix*.m4a` to redo audio).
Needs ffmpeg 8.x, PIL, `~/workspace/whisper-venv/bin/python` (pysubs2,
faster-whisper), Montserrat font.
