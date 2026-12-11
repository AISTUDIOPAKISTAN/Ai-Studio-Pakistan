# DogMind — Christmas Raisin Video Project

**Title:** The Christmas Cake Ingredient That Shut Down Dogs' Kidneys — And Nobody Knew Why
**Channel:** DogMind (@DogMind2) · Playlist: Why Dogs Do That
**Script:** `files/dogmind-video-raisin-script.md` (3,186 words, H5 mystery-object hook, C4 share CTA)
**Voice:** Brian (ElevenLabs v3, supplied mp3, 1099.88s / 18:20)
**Style:** glossy 3D pictures, Main Dog + @Owner stickman (see `prompts.md` for the character lock). No overlay words — captions only.

## Outputs

| File | Spec | Size |
|---|---|---|
| `files/dogmind-video-raisin-16x9.mp4` | 1920×1080, 30fps, 1099.97s, captions burned, ~-16 LUFS | 384,038,748 bytes |
| `files/dogmind-video-raisin-9x16.mp4` | 1080×1920, 30fps, thumbnail A top (1080×608), full 16:9 below zero-crop (1080×608), captions in black band below, same audio | 254,173,601 bytes |
| `files/dogmind-video-raisin-thumbnail-A.png` | "ONE RAISIN?" 1280×720 (recommended) | — |
| `files/dogmind-video-raisin-thumbnail-B.png` | "POISON UNTIL 2021?" 1280×720 | — |
| `files/dogmind-video-raisin-youtube-upload-file.md` | Title, description, chapters, sources, 15 tags, first comment | — |
| `files/dogmind-video-raisin-facebook-upload-file.md` | <400-char caption, 10 hashtags, first comment, normal post not Reel | — |

Drive 16:9: https://drive.google.com/file/d/1LyfSvEXR21MJTIWk6QQbkaP5wZWQmsgs/view?usp=drivesdk
Drive 9:16: https://drive.google.com/file/d/1RTQhYB89LafvDljp2Ahb3P1-VF2OpbNS/view?usp=drivesdk

## Scene plan

241 scenes, contiguous 0 → 1099.88s, cut on voice word starts (picture
duration follows the voice per segment). 48 glossy 3D base images
(`images/base01–48.webp`) expanded to 241 distinct variants
(`images/variants/scene001–241.jpg`). Modules: hook/Christmas table 39,
illness/kidney/vet 25, poison control/dose/hiding 40, clue
constraints/chemistry 32, playdough/tartaric/lab 43, emotion/coin-flip/
cake 30, practical safety/finale 32. Drawn effect overlays (no words):
sparkle 38, question 35, heart 18, glow 15, arrow 7, none 128.
Motion (zoom/pan) in every scene. Details: `scene_plan.json`,
`README-timing.md`, `prompts.md`.

## Captions

White bold Montserrat, black outline, 3–4 word phrases, spoken word
orange (#FFA500) and enlarged. `captions_16x9.ass` (1920×1080, MarginV
40) and `captions_9x16.ass` (1080×1920, MarginV 340, black band below
the video). 823 phrases / 3,186 word events, script words only.

## How to render

```bash
cd hidden_files/raisin-project
python3 assemble_16x9.py variants   # 241 variant JPGs from base images
python3 assemble_16x9.py chunk N    # 16:9 chunk N of 12 (resume-safe)
python3 assemble_16x9.py audio      # voice + SFX mix, loudnorm ~-16 LUFS
python3 assemble_16x9.py final      # concat + mux -> 16:9 mp4
python3 build_9x16.py chunk N       # 9:16 chunk N of 12 (resume-safe;
                                    # re-renders picture caption-free,
                                    # thumbnail A top, captions in band)
python3 build_9x16.py final         # concat + same audio -> 9:16 mp4
```

Chunks can render in parallel once `build/effects/*.png` exist, e.g.
`seq 1 12 | xargs -P 4 -I{} python3 build_9x16.py chunk {}`.
Encode: libx264 veryfast, crf 18, yuv420p, 30fps; audio AAC 192k.

Timing/alignment scripts: `transcribe_chunked.py`, `build_timing.py`
(faster-whisper chunked transcription aligned to script words; see
`README-timing.md`). No secrets or large binaries in this folder's docs;
build chunks and mixes live in `build/` and `build9/` and are not pushed.
