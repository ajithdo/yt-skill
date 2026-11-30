---
name: shorts-script
description: Write a fact-checked, original 25–60 second YouTube Shorts narration script with title, hook options, beat structure, caption phrasing and sources, following the proven animated-explainer format (mid-scene hook, character with stakes, "You see," reveal, picture ending). Use when the user wants a Shorts script, a hook, a voiceover text, or to turn an idea into a script.
license: MIT
allowed-tools: Bash, Read, Write, Edit, WebSearch, WebFetch, AskUserQuestion
metadata:
  version: "0.4.0"
---

# Shorts script

`SKILL_DIR` is this skill's directory. Read `SKILL_DIR/../shorts-playbook/playbook.md` (sections 0–4, 7 and 8) and `channel-profile.md` before writing.

## Input

An idea: from `content-ideas/ideas-backlog.md` by number, from the user, or from `shorts-ideas`.

## Steps

1. **Research.** Use WebSearch or WebFetch to confirm every key claim against two primary or authoritative sources (papers, official bodies, patents, museums, reputable encyclopaedias as a starting map). Note each source's URL.
   - If a claim can't be confirmed, cut it or soften it ("scientists think…").
   - If the core premise fails, stop and tell the user.
2. **Choose the template** (A–F) and the target length.
   - Explainers: 25–40 s, so 75–115 words.
   - Stories: 45–60 s, so 130–170 words.
   - Both assume ≈170 wpm.
3. **Write the narration.**
   - **First line:** mid-scene action (or instructions, or "If you…?" when the template calls for it). Make frame 1 able to show it. It also states the character's goal or premise, so a viewer knows within 3 seconds what they are trying to do. Write it so the first seconds can be real motion: an action a video clip can show, even as a macro or hands-only shot.
   - **Shape:** one sentence per beat, short clauses, concrete nouns you can picture.
   - **Reveal:** "You see," (or "But…", "Meaning…") introduces it after the midpoint.
   - **Ending:** a line that sets up the final picture (reaction, punchline, twist, payoff or loop), never a vague summary.
   - **Wording:** plain words, no "in this video", no "subscribe".
4. **Write the title:** 3–8 words, stating the premise, one emoji at the end, plus the series tag if the profile has series. Give 3 options.
5. **Write 5 alternative first lines,** each under 15 words.
6. **Check originality.** WebSearch the title and premise. The script must not follow an existing video's wording or beat-by-beat story. Note what you checked.
7. **Measure it:**
   ```bash
   python "SKILL_DIR/scripts/script_stats.py" production/<slug>/script.md
   ```
   This reports word count, estimated length at 170 wpm, the first-line length and the longest sentence. Fix it if it's outside the target.
8. **Save** to `production/<slug>/script.md`, using the format below.
   - `<slug>` is `NNN-short-title`, where NNN is the next number in `production/`.
   - Add or update the row in `production/log.csv` (`slug,title,series,status,updated`) with `status=script`.
9. **Show the user** the title options, the narration, the length estimate and any facts you softened or cut. Ask for approval before the storyboard stage.

## script.md format

````markdown
# <Chosen title>
- Series: <series> | Template: <A–F> | Target: <s> s | Words: <n> | Est. length: <s> s
- Title options: 1) … 2) … 3) …

## Narration
```narration
<the exact narration, one sentence per line>
```

## Alternative first lines
1. …

## Beats
| # | Beat | Narration line(s) | Picture idea |
|---|---|---|---|

## Ending picture
<what the last 2 seconds show>

## Facts and sources
| Claim | Source 1 | Source 2 | Status |
|---|---|---|---|

## Originality check
<searches run, what exists, how this differs>
````

The ```` ```narration ```` block must contain only the words to be spoken. The voiceover script (`shorts-produce`) reads exactly that block.

## Rules

- Original wording and story only. Never paraphrase another creator's script.
- Facts need sources. Don't present a guess as a fact.
- Light and family-safe unless the profile says otherwise. For risky topics (stunts, chemicals, medical), describe what happened, never give instructions someone could copy dangerously.
