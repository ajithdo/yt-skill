---
name: shorts-performance
description: Analyse the user's own YouTube Shorts results from a YouTube Studio export - stayed-to-watch (viewed vs swiped away), average percentage viewed, subscriber conversion, series comparison - and turn them into concrete next steps and playbook updates. Use when the user shares Studio analytics, asks how their Shorts are doing, or wants to know what to make next.
license: MIT
allowed-tools: Bash, Read, Write, Edit, AskUserQuestion
metadata:
  version: "0.2.0"
---

# Shorts performance

`SKILL_DIR` is this skill's directory.

## Get the data

Ask the user to export from YouTube Studio: **Analytics → Advanced mode → Content (or Shorts) → choose the dates → Export current view → CSV**. Then unzip it and give you **`Table data.csv`**.

Exports work best with:
- 10+ Shorts;
- each Short at least 7 days old.

If they can't export, they can type the key numbers for each Short: title, views, stayed to watch %, average % viewed, subscribers gained.

## Run

```bash
python "SKILL_DIR/scripts/studio_report.py" "Table data.csv" --out analytics/report-<date>.md
```

- **Per-video signals** compare each Short with the channel's own medians:
  - **hook:** stayed to watch, ±5 points;
  - **retention:** average % viewed, ±10 points;
  - **conversion:** subscribers per 1,000 views, at 1.5× the median.
- **Series groups** come from the title tag, for example "(Clever World #3)".
- **Column names vary between Studio versions.** The report lists which ones it matched. If a key column is missing, say so.

## Interpret it, and write the "Next steps" section of the report

- **Weak hook** (low stayed-to-watch): check the first frame and first line against playbook section 2. Is the action visible in frame 1? Is the title doing the setup?
- **Weak retention** (low average % viewed): check the pacing (shots longer than about 2 s), the reveal timing (after the midpoint?) and the ending (a picture or a summary?).
- **High stayed but low conversion:** the content is good but the channel isn't clear yet. Use a consistent series tag, look and brand prop.
- **Series:** give more uploads to the top series by median stayed-to-watch and average % viewed. Pause a series after 5+ uploads that stay below the channel median.
- **Next ideas:** suggest 3 next ideas that extend the best-performing Short's angle. Hand over to `shorts-ideas`.
- **Playbook updates:** propose specific edits to `channel-profile.md` (length targets, series), and note any playbook rule the data contradicts.

## Rules

- **Don't promise views or income.**
- **Sample size:** with fewer than ~10 Shorts or under 7 days of data, call results "early signals".
- **Comparisons:** compare the channel with itself. Don't use other channels' thresholds as pass/fail lines.
