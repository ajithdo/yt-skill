# Known pitfalls

These come from the first real run of this workflow: 20 Shorts from a 30M-subscriber 3D-animation channel, November 2026.

## Gemini

- **The free tier is about 20 requests per model per day.** The 429 message says so ("limit: 20 requests per day on Free Tier") and gives a reset countdown. A Google AI Pro/Ultra subscription raises limits in the AI Studio website, not in the API. Only Cloud Billing on the key's project moves the API to the paid tier.
- **Overload (HTTP 503) is common,** especially on the newest models. `watch_batch.py` falls back through several models.
- **Flash-Lite contradicts larger models on audio.** On one Short, Flash-Lite reported "no sound effects", while 3.6 Flash listed 18 effects and a music drop. Flash-Lite's sound-effect lists, shot counts ("1 continuous shot" on Shorts with many visible cuts) and words-per-minute figures were wrong several times.
  - Calculate words per minute from the transcript yourself; `collect_batch.py` does this.
  - Count shots from the frames.
- **Gemini answers can come back cut short.** For example, one answer contained only a fragment of the narration. Check every answer has a "(0)" transcript section; if not, rerun that Short with `--no-frames`.
- **Gemini's own word counts are wrong.** Recount from the sentences.

## YouTube

- **Captions often fail with HTTP 429** (too many requests) while the video download still works. Frames are unaffected. The narration then comes from Gemini only.
- **Dubbed channels carry 20+ caption tracks,** each marked as an original-language track (`ar-orig`, `hi-orig` and so on). Without `--sub-lang en`, the tool picked Arabic. `watch_batch.py` passes `--sub-lang en` by default.
- **Vertical Shorts downloaded at 360x640** until the vendored download rule was patched (see `vendor/claude-video/NOTICE.md`).

## Frames

- **Scene detection under-samples some Shorts,** giving 9–13 frames for a 25–35 s Short with many cuts. Treat those as thin evidence and say so in the report.
- **A sampled frame is not a shot.** Frames about 1 s apart show *roughly* how fast the cuts are; avoid exact shot counts.

## Analysis

- **Views depend on age.** Report each Short's age and the Spearman of views against age. In the first batch it was about −0.06, so views were mostly front-loaded, but check every batch.
- **Ties matter in rank correlations.** `batch_stats.py` averages tied ranks. A quick formula that ignores ties gave −0.21 instead of −0.06 for views against age.
- **Group medians on 3–8 Shorts are fragile.** Report group sizes. A split that looks obvious (for example story vs explainer) can turn out flat, while a less obvious one (light vs serious tone) separates clearly. Test several codings before concluding.
- **Engagement and reach can point opposite ways.** In the first batch, serious topics had higher like and comment rates but half the views.
- **Look for real brands.** One Short named and showed a real product in a way that looked like a paid integration. The descriptions were empty, and yt-dlp can't see YouTube's paid-promotion label. Report it as unconfirmed.

## Ethics and copyright

- Delete downloaded videos (the scripts do), and keep the frames and transcripts private.
- Study patterns and principles. Never copy a script, shot sequence or character.
