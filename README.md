# shorts-studio

A Claude Code plugin for making original, curiosity-driven animated YouTube Shorts, the kind of format big 3D-explainer channels like Zack D Films made popular. It takes you from idea to upload-ready video, and it can study other channels' Shorts too.

It teaches Claude the **format** (measured from real Shorts), never the **content**. Every idea, script and visual is original to your channel.

## What it does

| Say to Claude… | Skill | You get |
|---|---|---|
| "Make me a Short" / "next video" | `make-short` | The full pipeline below, with checkpoints for your approval |
| "Give me 10 video ideas" | `shorts-ideas` | Ideas that passed checks for visual payoff, stakes, originality and facts, added to `content-ideas/ideas-backlog.md` |
| "Write the script for idea 7" | `shorts-script` | A fact-checked narration with sources, 3 titles, 5 hook options and length checks |
| "Storyboard it" | `shorts-storyboard` | A shot list (one shot per caption phrase), `shots.csv`, and image/video prompts or Blender scene notes in a consistent style |
| "Do the voiceover and captions" / "render the animatic" | `shorts-produce` | AI voice (Kokoro, free and local) or your own; word-timed captions; a timed animatic with placeholder cards; the final 1080x1920 render with ducked music |
| "Get it ready to upload" | `shorts-package` | Title, description with sources, hashtags, pinned comment, cover frame and AI-disclosure advice |
| "How are my Shorts doing?" (with a Studio export) | `shorts-performance` | Hook, retention and conversion signals per video and per series, plus next steps |
| "Analyse these 20 Shorts from @channel" | `analyze-shorts` | Frames, Gemini audio notes, stats and an evidence-labelled comparison of what the top performers do |
| "What makes a good Short?" / set up my channel | `shorts-playbook` | The format rules and your `channel-profile.md` |

## The format it follows (`skills/shorts-playbook/playbook.md`)

It comes from an analysis of 20 Zack D Films Shorts in November 2026. Treat it as hypotheses until your own analytics confirm them.

- **Hook:** the title states the premise; the first line drops you mid-action (14 of 20).
- **Story:** a character with stakes; the reveal after the midpoint ("You see, …"); an ending on a picture (a reaction, punchline, twist or payoff).
- **Pace:** about 170 words per minute, a new shot every 1–1.5 s, 25–40 s for explainers and 45–60 s for stories.
- **Visuals:**
  - an overlay colour code (green works, red fails, yellow look here);
  - measurement lines and x-ray cutaways;
  - an accent colour on the story object;
  - your brand on a prop inside the scene.
- **Captions:** 2–3 words, white bold, just below centre.
- **Tone:** light topics reached about twice the views of dark ones.

## Install

```
/plugin marketplace add ajithdo/yt-skill
/plugin install shorts-studio@yt-skill
```

Start a new Claude Code session, open your channel's project folder, and say "make me a Short". The first run creates `channel-profile.md` by asking you a few questions.

You can also copy the whole `skills/` folder into `~/.claude/skills/`. Keep the skill folders together, because they reference each other.

## Requirements

Everything is free and runs locally, except the optional Gemini key.

| For | Needs |
|---|---|
| Ideas, scripts, storyboards, packaging | Nothing beyond Claude Code (web search is used for fact checks) |
| Voiceover, captions, rendering | Python 3.10+, FFmpeg (with libass), and `pip install "kokoro>=0.9.4" soundfile faster-whisper pillow`; espeak-ng for Kokoro. Models (~0.8 GB) download on first use |
| Competitor analysis | yt-dlp, Deno, FFmpeg, Pillow; optional free Gemini API key. Windows setup: `skills/analyze-shorts/scripts/setup-windows.ps1` |
| Performance reports | A YouTube Studio CSV export |

**Visuals are made by you** in Blender, an AI image or video tool, or a mix. The storyboard gives you the shot list, prompts and file names. Until the assets exist, the animatic shows placeholder cards.

## Project layout it creates

```
channel-profile.md
content-ideas/ideas-backlog.md
production/
  log.csv                      # every video's stage, so you can "continue <slug>"
  001-short-title/
    script.md  storyboard.md  shots.csv  prompts.md
    voice.wav  words.json  captions.ass  timeline.csv
    assets/    animatic.mp4  final.mp4  package.md
analytics/report-YYYY-MM-DD.md
research/video-analysis/       # analyze-shorts output (keep private)
```

## Responsible use

- **Make original work.** Never copy another channel's scripts, titles, characters, sets or branding. The skills search for existing videos and push for a new angle.
- **Facts:** need two sources each, listed in the video description.
- **Rights:** use only music, effects and models you have rights to, and keep licence notes.
- **AI disclosure:** follow YouTube's rules for realistic AI visuals. The package step reminds you.
- **Competitor research:** it downloads videos temporarily and deletes them after frame extraction. Keep frames and transcripts private; YouTube's Terms restrict downloading, so that decision is yours.
- **Uploading:** Claude never uploads or posts for you.

## Licence

MIT for this repo's code. The vendored claude-video code (in `skills/analyze-shorts/vendor/`) is MIT, © Bradley Bonanno.
