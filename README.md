# shorts-analyzer

A Claude Code skill for studying a channel's YouTube Shorts and working out what its best-performing ones do differently.

You give it a list of Shorts. It produces four things:

- **Frames Claude can look at:** a frame at each scene change, laid out as one labelled contact sheet per Short.
- **Audio notes:** Gemini's transcript of the narration, plus notes on music, sound effects and pacing (optional; needs a free key).
- **A dataset:** views, likes, comments, age, views per day, speaking speed and dubbed-language count for every Short.
- **Stats and a written comparison:** group medians, rank correlations, top 5 vs bottom 5, and an evidence-labelled report (OBSERVED / GEMINI / CALCULATED / HYPOTHESIS).

Built on a reviewed, vendored copy of [claude-video](https://github.com/bradautomates/claude-video) (MIT). See `skills/analyze-shorts/vendor/claude-video/NOTICE.md` for the review and the two local patches.

## Install

**As a Claude Code plugin:**

```
/plugin marketplace add ajithdo/yt-skill
/plugin install shorts-analyzer@yt-skill
```

Start a new session, then type `/analyze-shorts` and pick the suggested skill (normally `/shorts-analyzer:analyze-shorts`). You can also just ask Claude to "analyse these Shorts".

**Or copy the skill folder** `skills/analyze-shorts` into `~/.claude/skills/` for all projects, or into `.claude/skills/` for one project.

## Requirements

- **Python 3.10+.**
- **ffmpeg/ffprobe, yt-dlp and Deno:** yt-dlp needs a JavaScript runtime (Deno) for YouTube.
- **Pillow:** `pip install pillow`.
- **Optional: a free Gemini API key** from https://aistudio.google.com/apikey, saved by you in `~/.config/watch/.env` as `GEMINI_API_KEY=...`.

On Windows, run the setup script. It checks what's missing and asks before installing anything with winget:

```powershell
powershell -ExecutionPolicy Bypass -File skills\analyze-shorts\scripts\setup-windows.ps1
```

On macOS: `brew install ffmpeg yt-dlp deno && python3 -m pip install pillow`.

## Use

Ask Claude something like:

> Analyse these 20 Shorts from @somechannel and tell me what the top performers do differently: <links>

The skill walks Claude through six steps:

1. Collect the evidence with `scripts/watch_batch.py`.
2. Build contact sheets with `scripts/contact_sheets.py`.
3. Build the dataset with `scripts/collect_batch.py`.
4. View every contact sheet and code each Short (tone, format, hook type, ending, overlays, branding).
5. Compute the stats with `scripts/batch_stats.py`.
6. Write the comparison from `reference/report-template.md`.

You can also run the scripts yourself. Each one has `--help`.

## Limits

- **Gemini free tier:** about 20 requests per model per day. A Google AI Pro subscription does not raise API limits; Cloud Billing does. The runner falls back through several models and logs why each one failed.
- **YouTube:** often refuses caption downloads with HTTP 429. Frames still work, and Gemini supplies the transcript.
- **Small models:** Gemini Flash-Lite's sound-effect lists, shot counts and speaking speeds are unreliable. The skill calculates speed itself and counts shots from frames.
- **Time:** each Short takes about 1–3 minutes.

## Responsible use

- **Downloads are temporary.** Video files are deleted as soon as frames are extracted. YouTube's Terms of Service restrict downloading, so use this for private research and make your own decision about it.
- **Keep frames, transcripts and contact sheets private.** They are other creators' work. Don't commit them to a repo (`.gitignore` excludes them) or reuse them in your own videos.
- **Study principles, not content.** Never copy a script, shot sequence or character.

## Licence

MIT for this repo's own code. The vendored claude-video code is MIT, © Bradley Bonanno.
