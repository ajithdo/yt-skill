---
name: shorts-produce
description: Produce a YouTube Short from its storyboard - AI or recorded voiceover, word-timed burned-in captions, a timed animatic with placeholder cards to check pacing, then the final 1080x1920 video with ducked music - all locally and free (Kokoro TTS, faster-whisper, FFmpeg). Use when the user wants a voiceover, captions/subtitles, an animatic, or to assemble or render the final Short.
license: MIT
allowed-tools: Bash, Read, Write, Edit, AskUserQuestion
metadata:
  version: "0.3.1"
---

# Shorts produce

`SKILL_DIR` is this skill's directory. Scripts are in `SKILL_DIR/scripts/`. Work in `production/<slug>/`, which should contain `script.md` (from `shorts-script`) and `shots.csv` (from `shorts-storyboard`).

## One-time setup (ask before installing)

- **FFmpeg** with libass. Check with `ffmpeg -filters | grep ass`. Windows: `winget install -e --id Gyan.FFmpeg`.
- **Python packages:**
  ```bash
  python -m pip install "kokoro>=0.9.4" soundfile faster-whisper pillow
  ```
  If pip fails on a very new Python (for example, no PyTorch wheel yet), install Python 3.12 and use it for these steps.
- **espeak-ng,** which Kokoro uses for unusual words.
  - Windows: the MSI from the espeak-ng GitHub releases page.
  - macOS: `brew install espeak-ng`.
  - Linux: `apt install espeak-ng`.
- **Model downloads on first run,** from Hugging Face: the Kokoro model (about 330 MB) and the Whisper `small.en` model (about 480 MB).

## Steps

### 1. Voiceover → `voice.wav`

Use the voice choice in `channel-profile.md`:

- **AI voice (Kokoro):**
  ```bash
  python "SKILL_DIR/scripts/tts.py" production/<slug>/script.md --voice am_michael --speed 1.0
  ```
  It reads only the ```` ```narration ```` block and reports the length and words per minute. Aim for 160–180 wpm. If it's slow, rerun with `--speed 1.05`–`1.1`.
- **Own voice:** the user records the narration block in a quiet room (phone or Audacity, one take per line is fine), exports it as `production/<slug>/voice.wav`, and trims long silences.

### 2. Captions and word timings

```bash
python "SKILL_DIR/scripts/captions.py" production/<slug>/voice.wav --script production/<slug>/script.md
```

- **Output:** `words.json` (word timings aligned to the script's exact words), `phrases.json` and `captions.ass`. The captions are white bold, 2–3 words at a time, with a dark outline, sitting just below the centre of the frame.
- **Style options:** `--size`, `--margin-v`, `--uppercase` and `--font`.
- **If many words were "adjusted",** the read doesn't match the script. Check `voice.wav` and re-record or regenerate it.

### 3. Animatic, before any visuals are made

```bash
python "SKILL_DIR/scripts/assemble.py" production/<slug>
```

- **Shot timing:** each shot starts on its first narration word, using the `narration` column in `shots.csv`.
- **Missing assets** become labelled placeholder cards, so the first render is a timed preview: `animatic.mp4`.
- **Shot timings** are saved to `timeline.csv`. The user can use them to time animations in Blender or AI video tools.
- **Review with the user:** check the pacing (playbook target: about 1–1.5 s per shot), the caption readability and whether the ending lands. Fix the script or storyboard now, while it's cheap.

### 4. Visuals (the `shorts-assets` skill)

References, keyframes and clips are made with `SKILL_DIR/../shorts-assets/SKILL.md`. `assemble.py` shows, for each shot, the first file that exists:
1. its `asset` (usually a video clip);
2. its `keyframe` (a still);
3. a placeholder card.

So rerun step 3 at any point to see progress:
- **Still images** get a gentle zoom or pan from the `motion` column.
- **Video clips** are cropped to 9:16 and start at `clip_start` seconds. When `clip_start` is blank, the shot continues where the previous use of the same clip stopped, so one 8 s clip can feed several shots. `motion` = `punch-in` crops in 1.25× for a closer framing. If a clip runs out before its shot ends, the last frame is held.
- **`timeline.csv`** records which file and clip offset each shot used.

### 5. Final render → `final.mp4`

```bash
python "SKILL_DIR/scripts/assemble.py" production/<slug> --music "<licensed track>"
```

- **Music:** the track is looped, set to `--music-db` (default −20 dB), ducked under the voice with a sidechain compressor, and faded out at the end. Without `--music`, the video has the voice only.
- **Output format:** H.264 + AAC, 1080x1920, 30 fps, loudness normalised to about −14 LUFS.
- **File name:** it writes `final.mp4` only when every planned file exists; if any shot is on a placeholder, or a keyframe is standing in for a missing clip, it writes `animatic.mp4` again.
- **Afterwards:** set `status=rendered` in `production/log.csv`.

### 6. Sound effects (optional)

`assemble.py` mixes voice and music only. For sound effects, either:
- export the final video, add the effects in a free editor (DaVinci Resolve, Kdenlive, CapCut where available) using `timeline.csv` for timing; or
- add them to `voice.wav` before step 5.

## Rules

- **Licensed audio only:** use music and effects the user has rights to, such as the YouTube Audio Library or CC0. Keep a licence note in `production/<slug>/licences.md`.
- **Voices:** don't clone a real person's voice without their consent.
- **No real people:** no likeness or photos of real people in assets.
- **Don't claim it's final** if `assemble.py` reported placeholders.
