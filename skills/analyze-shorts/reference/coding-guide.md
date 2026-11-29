# Coding guide

Fill in `coding.csv` after viewing each Short's `contact-sheet.jpg` and reading its Gemini transcript. Use exactly these values so `batch_stats.py` can group them. Leave a cell blank if you can't tell.

```
video_id,tone,format,hook_type,ending,overlays,branding
```

| Column | Values | How to decide |
|---|---|---|
| `tone` | `light` / `serious` | **serious** = crime, death, injury, danger, espionage, injustice, horror. **light** = everything else: wonder, comedy, hacks, puzzles, animals, food |
| `format` | `story` / `mechanism` | **story** = a character wants something and something happens to them (fables, true stories, schemes). **mechanism** = explains how a thing, animal or process works, even if a person appears |
| `hook_type` | `mid-scene` / `instructions` / `if-you-question` / `other` | Use the first spoken sentence, which is also the first caption in frame 1. **mid-scene** = an action already under way with no setup ("She lifted the blanket…"). **instructions** = steps addressed to the viewer ("Push the needle…", "You would cut…"). **if-you-question** = "If you…" or a direct question ("…can you fit a 10th?") |
| `ending` | `reaction` / `punchline` / `twist` / `payoff` / `resolution` / `loop` / `summary` | What the last 2–3 frames show. **reaction** = a face reacting. **punchline** = a comic beat. **twist** = a zoom-out or reveal that changes the meaning. **payoff** = the result of the process. **resolution** = a story outcome (arrest, survival). **loop** = it returns to the opening shot. **summary** = it ends on a spoken summary with no strong picture |
| `overlays` | `yes` / `no` | Glows, outlines, arrows, measurement lines, x-ray cutaways or 2D icons drawn over the 3D scene. Mark `no` only if none appear in the frames. Note in the report when a Short had too few frames to judge (under ~15) |
| `branding` | `yes` / `no` | The channel's name or logo appears on props inside the scene (T-shirts, signs, packaging, posters) rather than as a corner watermark |

Add columns when the batch calls for them, for example `category`, `series`, `has_character`, `seasonal` or `real_brand`. Keep the values short and consistent, because each distinct value becomes its own group.
