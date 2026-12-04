---
name: shorts-produce
description: Produce a YouTube Short from its storyboard - AI or recorded voiceover (ElevenLabs "Adam" by default, Kokoro as the free fallback), word-timed burned-in captions, a timed animatic with placeholder cards to check pacing, then the final 1080x1920 video with ducked music (faster-whisper, FFmpeg). Use when the user wants a voiceover, captions/subtitles, an animatic, or to assemble or render the final Short.
license: MIT
allowed-tools: Bash, Read, Write, Edit, AskUserQuestion
metadata:
  version: "0.4.6"
---

# Shorts produce

`SKILL_DIR` is this skill's directory. Scripts are in `SKILL_DIR/scripts/`. Work in `production/<slug>/`, which should contain `script.md` (from `shorts-script`) and `shots.csv` (from `shorts-storyboard`).

## One-time setup (ask before installing)

- **FFmpeg** with libass. Check with `ffmpeg -filters | grep ass`. Windows: `winget install -e --id Gyan.FFmpeg`.
- **Python packages:**
  ```bash
  python -m pip install "kokoro>=0.9.4" soundfile faster-whisper pillow numpy opencv-python-headless
  ```
  (`numpy` and `opencv-python-headless` are for `clean_marks.py` and `motion_graphics.py`; `clean_marks.py` also reads the mark maps in `scripts/marks/`.)
  If pip fails on a very new Python (for example, no PyTorch wheel yet), install Python 3.12 and use it for these steps.
- **espeak-ng,** which Kokoro uses for unusual words.
  - Windows: the MSI from the espeak-ng GitHub releases page.
  - macOS: `brew install espeak-ng`.
  - Linux: `apt install espeak-ng`.
- **Model downloads on first run,** from Hugging Face: the Kokoro model (about 330 MB) and the Whisper `small.en` model (about 480 MB).
- **ElevenLabs API key** (for the default voice): the user sets `ELEVENLABS_API_KEY` in their own terminal or Windows user environment. Never ask them to paste the key into the chat. The key needs text-to-speech access; `--list-voices` also needs `voices_read`.

## Steps

### 1. Voiceover → `voice.wav`

Use the voice choice in `channel-profile.md`. When the profile names none, use the default ElevenLabs voice.

- **ElevenLabs (the default):** voice **"Adam"** (`ookcfIYgQDpBT5ueX6gr`), model `eleven_multilingual_v2`, speed **1.05** (about 170 wpm), the same voice for every Short. These are the script's defaults:
  ```bash
  python "SKILL_DIR/scripts/elevenlabs_tts.py" production/<slug>/script.md
  ```
  - If the profile names another ElevenLabs voice, pass `--voice <ID>` and `--speed <n>`.
  - It reads only the ```` ```narration ```` block, writes `voice_elevenlabs.mp3`, `voice.wav` and `voice_settings.json`, and reports the words per minute.
  - **Licence:** free-plan takes are **test-only**; the final voice of anything published is made on a paid plan. Note the plan in `licences.md`.
- **AI voice (Kokoro, the free fallback):**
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

### 4b. Clean the visible AI marks (no blur, no cropping)

Flow stills carry a Gemini sparkle (and, on newer builds, a frosted "AI" pill), and Veo clips carry a "Veo" tag, all in the bottom-right corner. Remove them only when YouTube's AI disclosure (altered or synthetic content) will be set to **Yes**; Google's invisible SynthID watermark stays either way.

```bash
python "SKILL_DIR/scripts/clean_marks.py" --folder production/<slug> --check
```

- **When:** run it on the keyframes **before** the clips are made, so every clip starts from a clean frame, and again after the clips arrive. It writes cleaned copies of every keyframe and clip that `shots.csv` uses into `assets/clean/` and never touches the originals; finished copies are skipped.
- **How:** the marks are fixed see-through overlays, so they are subtracted exactly and the real picture underneath comes back. Where nothing real survives (a sparkle the image model re-painted from a marked reference, or the "AI" pill), the spot is filled with sharp texture patches copied from right next to it. Never hide a mark with blur, smudgy inpainting or cropping: viewers see the smudge, and a crop changes the approved framing.
- **Check:** Read every `boards/marks-check-N.png` (before | after | after at 4x contrast). A mark left behind shows clearly at 4x.
  - If the image model painted extra sparkle copies or a whitish ghost elsewhere in a still, add `--fill kfNN=x0,y0,x1,y1` (a box in that still's own pixels) and rerun. Only the light, greyish mark pixels inside the box are filled.
  - For a ghost too faint to be found, `--fill kfNN=x0,y0,x1,y1:all` fills the whole box. Keep such a box clear of leaves, pebbles and other distinct objects, whose texture would be copied in; use several boxes around them.
- **A clip that starts with a sparkle** (the script warns) carries a moving mark: regenerate it from the cleaned keyframe.
- `assemble.py` uses the `assets/clean/` copy of a file whenever one exists (its log marks those shots "(clean)").
- **Before upload,** check the bottom-right corner of the final video at 4x contrast on a dozen frames.

### 5. Caption-free base render → `base_nocap.mp4`

```bash
python "SKILL_DIR/scripts/assemble.py" production/<slug> --no-captions --out base_nocap.mp4 --music "<licensed track>"
```

Captions are burned in step 6, on top of the graphics, so they are left out here.

- **Music:** the track is looped, set to `--music-db` (default −20 dB), ducked under the voice with a sidechain compressor, and faded out at the end. Without `--music`, the video has the voice only.
- **Output format:** H.264 + AAC, 1080x1920, 30 fps, loudness normalised to about −14 LUFS.
- **Placeholders:** it reports any shot still on a placeholder, or a keyframe standing in for a missing clip. Don't continue to step 6 until there are none.

### 6. Motion graphics, sound effects and captions → `<exact title>.mp4`

`SKILL_DIR/scripts/motion_graphics.py` is a reusable engine. It draws animated graphics on every frame of `base_nocap.mp4`, adds a small punch-in on every cut, synthesises sound effects, burns `captions.ass` on top and mixes the effects under the voice and music.

1. **Design this Short's own `graphics.json`** from its script; never copy an earlier Short's list. Run `motion_graphics.py production/<slug> --list-words` for word indexes. Plan:
   - **one recurring visual gag or meter** that pays off across the video (example from Short #001: a "NIGHT VISION" HUD that loads to 99%, stalls, and keeps coming back at 0%);
   - **labels** for the key terms as the narrator says them;
   - **rings and arrows** for "look here";
   - **counters** for numbers;
   - **bursts, stamps, typewriter titles, a scanner sweep, shakes, punches and flashes** on the beats that earn them.

   Graphic types, options and an example are in the script's `--help`. Times refer to `words.json` (`"w12"`, `"w12.end"`, `"w12+0.3"`) or to shots in `timeline.csv` (`"s16"`, `"s16.end"`). Colours follow the playbook's code.
2. **Placement:** keep graphics out of the caption band and the Shorts UI (the right-hand buttons and the bottom title area); the script warns on overlap. Don't repeat text that is already baked into an image.
3. **Preview stills before the full render:** `--preview s3 w40 21.5` writes `boards/mg-preview.jpg`. Read it, fix positions, repeat.
4. **Render:**
   ```bash
   python "SKILL_DIR/scripts/motion_graphics.py" production/<slug> --out "<exact title>.mp4"
   ```
5. **Delivery:**
   - Name the file exactly as the title, emoji included.
   - When `channel-profile.md` has a **Final videos folder**, the script also copies the finished video there (final videos only; `--no-deliver` skips it).
   - Never delete: an existing output is moved to `_old/<date>/` before it is replaced.
   - Sound effects are synthesised by the script, so they need no licence. Note them in `licences.md`.
   - Set `status=rendered` in `production/log.csv`.

## Rules

- **Licensed audio only:** use music and effects the user has rights to, such as the YouTube Audio Library or CC0, or synthesised by `motion_graphics.py`. Keep a licence note in `production/<slug>/licences.md`.
- **Voices:** don't clone a real person's voice without their consent.
- **Real people:** no private individuals' likeness and no photos of real people in assets. Real public or historical figures appear only in real-story Shorts, in the house style (see the `shorts-assets` SKILL.md, "Real stories").
- **Never delete files:** move anything you would overwrite into `_old/<date>/` first.
- **Visible AI marks** are removed only when the AI disclosure is set to Yes, and only by `clean_marks.py` (exact un-blending and sharp patch fills): never blur, smudge or crop.
- **Don't claim it's final** if `assemble.py` reported placeholders.
