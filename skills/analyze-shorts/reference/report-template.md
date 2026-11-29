# Batch NN: <N> recent <Channel> Shorts, compared

**Data collected:** <date>. The Shorts were uploaded <range>, so they were <min>–<max> days old at collection.

**Inputs:** `batch-data.csv`, `coding.csv`, `batch-stats.md`, plus the contact sheets in each video folder.

**Labels used:** OBSERVED (seen in frames), GEMINI (Gemini's notes, lower confidence), CALCULATED (from metadata or transcripts), HYPOTHESIS (interpretation).

## Summary

5–7 numbered findings. Lead each with the pattern in bold, then the count or number behind it ("14 of 20", "median 8.1M vs 3.8M"). If a finding corrects an earlier belief, say so.

## What I could and couldn't see

- **Frames:** how many Shorts, at what resolution. Name any Short with fewer than ~15 frames as thinly sampled.
- **Narration:** how many Gemini transcripts, and which are missing or cut short.
- **Audio notes:** which Gemini model produced them. If Flash-Lite, say its sound-effect, shot-count and wpm notes are unreliable.
- **Views:** a single snapshot, with the Shorts' age range. Give the Spearman of views against age, to show whether age confounds the comparison.
- **Sample:** how many Shorts, from how many channels, over what period.

## The <N> Shorts

| # | Short | Category | Views | Age | Views/day | Length | wpm | Hook | Ending |
|---|---|---|---|---|---|---|---|---|---|

Sort by views. Link every title. Take the numbers from `batch-data.csv`.

## What they have in common

Use three subsections: **Script**, **Visuals**, **Audio** (GEMINI, low confidence). Give every pattern as a count across the batch, with 2–3 concrete examples. Describe what is on screen in your own words, and don't reproduce long stretches of narration.

## What separates the biggest hits

Put the `batch-stats.md` group comparisons in a table: tone, format, hook type, top 5 versus bottom 5, and the correlations. Then give 3–4 HYPOTHESIS points on what the top performers share, plus a caution paragraph on confounds such as age, sample size and engagement versus reach.

## Implications for <user's channel>

Be honest when the user's planned format resembles the weaker performers. Give 4–6 concrete adjustments.

## Gaps and next steps

List the reruns needed (missing audio, thin frames), the next batch to run, and what the user's own analytics will settle better.
