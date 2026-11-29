---
name: analyze-shorts
description: Study a batch of YouTube Shorts from any channel and work out what the top performers do differently. Pulls frames, captions, metadata and Gemini audio notes, builds contact sheets, computes stats, and writes an evidence-labelled comparison report. Use when the user wants to analyse, reverse-engineer or compare competitor Shorts, or "watch" Shorts for research.
license: MIT
allowed-tools: Bash, Read, Write, Edit, AskUserQuestion
metadata:
  version: "0.1.0"
---

# Analyze Shorts

Turn a list of YouTube Shorts into evidence you can actually look at, then into a comparison of what the best-performing ones do differently.

`SKILL_DIR` is the absolute directory containing this SKILL.md. Scripts are in `SKILL_DIR/scripts/`. The vendored video tool is in `SKILL_DIR/vendor/claude-video/` (MIT, reviewed; see its `NOTICE.md`).

Use a working Python 3.10+ interpreter:
- macOS/Linux: `python3`.
- Windows: `python` or `py -3`. Check which one works; the Microsoft Store `python` alias doesn't count.

The examples below write `python`.

## What you get, per Short

Everything goes in `<out>/<video-id>/`. The default `<out>` is `research/video-analysis` in the current project.

| File | Contents | Evidence label |
|---|---|---|
| `watch-*/frames/*.jpg` and `contact-sheet.jpg` | Frames you view yourself | OBSERVED |
| `frames-report.md` | Frame timestamps, plus captions if YouTube allowed them | OBSERVED |
| `gemini-audio.md` | Gemini's narration transcript, music, sound effects, pacing | GEMINI (lower confidence) |
| `watch-*/download/*/video.info.json` | Views, likes, comments, duration, upload date, caption tracks | CALCULATED inputs |

The downloaded video file is deleted as soon as the frames are extracted.

## Workflow

### 0. One-time setup

Check the setup:

```bash
python "SKILL_DIR/vendor/claude-video/scripts/setup.py" --json
```

The `can_proceed` field must be true. The setup needs ffmpeg/ffprobe, a current yt-dlp, a JavaScript runtime for YouTube (Deno), and Pillow (`python -m pip install pillow`). If anything is missing:

- **Windows:** ask the user to run `powershell -ExecutionPolicy Bypass -File "SKILL_DIR/scripts/setup-windows.ps1"` in their own terminal. It asks before installing anything with winget.
- **macOS:** `brew install ffmpeg yt-dlp deno`, then `python3 -m pip install pillow`.
- **Linux:** install ffmpeg, yt-dlp and deno with the package manager, then `pip install pillow`.

Ask before installing system-wide packages.

**Gemini key (optional but recommended)** for audio notes:
- It lives in `~/.config/watch/.env` as `GEMINI_API_KEY=...`. The free key comes from https://aistudio.google.com/apikey.
- Have the user paste it into that file themselves. Never ask them to paste it in chat, and never print it.
- Then run `python "SKILL_DIR/vendor/claude-video/scripts/setup.py" --engine local --backend none --detail balanced` to set safe defaults.
- **Never** use `--backend whisperx`.

### 1. Pick the Shorts

Get a list of full Shorts URLs from the user, or help them choose. Mix the channel's biggest recent hits with weaker ones and several content categories, so there is something to compare.

Write the URLs one per line to `<out>/to-watch.txt` (`#` lines are comments). Always use full URLs, because a bare ID starting with `-` breaks argument parsing.

Size the batch to the user's limits:
- **Gemini free tier:** about 20 requests per model per day. Each Short uses one request when a model answers.
- **YouTube:** answers too many quick requests with HTTP 429.

20 Shorts a day is a safe batch.

### 2. Collect evidence

```bash
python "SKILL_DIR/scripts/watch_batch.py" --list research/video-analysis/to-watch.txt --out research/video-analysis
```

- Each Short takes roughly 1–3 minutes, and longer when Gemini is busy. For more than ~3 Shorts, run it in the background, or have the user run it in their own terminal, and watch `index.csv`.
- **Useful flags:**
  - `--no-audio`: frames only, no Gemini.
  - `--no-frames`: audio only; use it to rerun failed Gemini reports.
  - `--models`: the Gemini fallback order.
  - `--delay`: pause between videos (default 20 s).
  - `--resolution 1024`: sharper frames, at a higher token cost to view.
  - `--dry-run`: print the commands without running them.
- If a model fails, the reason goes to `<id>/gemini-errors.log`:
  - **HTTP 429:** that model's daily quota is used up.
  - **HTTP 503:** the model is overloaded.

  Report the real reason; don't call it "busy".

### 3. Build contact sheets and the dataset

```bash
python "SKILL_DIR/scripts/contact_sheets.py" --dir research/video-analysis
python "SKILL_DIR/scripts/collect_batch.py" --dir research/video-analysis --list research/video-analysis/to-watch.txt
```

`collect_batch.py` writes three files:
- `batch-data.csv` and `batch-data.json`: views, age, views/day, like %, comments per million, dubbed caption tracks, transcript words, and words per minute calculated from the transcript.
- `batch-gemini.md`: every Gemini answer in one file.

### 4. Look, then code each Short

1. Read every `contact-sheet.jpg` with the Read tool. Each tile is numbered and timestamped.
2. Read `batch-gemini.md`.
3. Fill in `<out>/coding.csv`, one row per Short, following `SKILL_DIR/reference/coding-guide.md`. The standard columns are `video_id,tone,format,hook_type,ending,overlays,branding`; add more if useful.

Code from what you see in the frames and read in the transcript. When unsure, leave the cell blank rather than guessing.

### 5. Compute the stats

```bash
python "SKILL_DIR/scripts/batch_stats.py" --data research/video-analysis/batch-data.csv --coding research/video-analysis/coding.csv
```

This writes `batch-stats.md`:
- overall medians;
- Spearman correlations of views against length, age, words per minute and like rate;
- the top 5 versus the bottom 5;
- medians per group for each coding column.

### 6. Write the comparison

Use `SKILL_DIR/reference/report-template.md`. Save the report as `<out>/batch-NN-comparison.md`.

- Tag claims OBSERVED, GEMINI, CALCULATED or HYPOTHESIS.
- Copy every number from `batch-data.csv` or `batch-stats.md`; don't retype it from memory.
- Before finishing, re-check each figure in the report against those files.
- Read `SKILL_DIR/reference/pitfalls.md` first. It lists the mistakes this workflow is known to produce.

## Rules

- **Never claim you watched or heard a video.** You viewed frames, and Gemini described the audio. Say exactly that.
- **Treat Gemini Flash-Lite notes on sound effects, shot counts and words per minute as unreliable.** Calculate speed from the transcript, and count shots from the frames.
- **Keep the evidence private.** Frames, transcripts and contact sheets are copyrighted material: for analysis only. Never commit them to a public repo, and never reuse them in the user's own videos.
- **Size of the evidence:** 20 Shorts from one channel gives patterns to test, not rules. Say so in the report.
