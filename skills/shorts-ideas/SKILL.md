---
name: shorts-ideas
description: Generate and validate original, curiosity-driven YouTube Shorts ideas for the user's channel, using proven formats (mid-scene hooks, a character with stakes, a visual payoff) and checking each idea for originality, visual potential and facts. Use when the user asks for video ideas, topics, a content backlog, or "ideas like Zack D Films" for their own channel.
license: MIT
allowed-tools: Read, Write, Edit, WebSearch, WebFetch, AskUserQuestion
metadata:
  version: "0.2.0"
---

# Shorts ideas

`SKILL_DIR` is this skill's directory. The format rules are in `SKILL_DIR/../shorts-playbook/playbook.md`; read them first.

## Inputs

- **`channel-profile.md`** at the project root. If it's missing, follow `SKILL_DIR/../shorts-playbook/SKILL.md` to create it.
- **What the user asks for:** a number of ideas (default 10), and optionally a series, theme, region or season.
- **Existing backlog:** `content-ideas/ideas-backlog.md`, so you don't repeat ideas.

## Steps

1. **Brainstorm 3× the number asked.** Draw from where curiosity lives:
   - everyday objects with a hidden reason;
   - animal abilities;
   - lost technology;
   - engineering at the edge;
   - physics what-ifs;
   - odd true incidents (light-safe ones);
   - fables with a hidden test;
   - absurd how-tos;
   - local or regional ingenuity that global channels ignore.

   Stay inside the channel's series and tone.
2. **Screen each idea.** Drop any that fails:
   - It can be shown in 3 pictures without narration.
   - It can have a character with something at stake (playbook template A–F).
   - It has a payoff or reveal you can *show*.
   - The facts can be checked against two primary or authoritative sources.
   - It suits a light or family-safe tone, unless the profile says otherwise.
   - It can be produced with the user's visual method (from the profile).
3. **Check originality for the survivors.** Use WebSearch, for example `"<topic>" shorts` or `"<topic>" youtube`.
   - If a popular Short already tells the same story, either find a different angle (a different setting, character, payoff or region) or drop the idea.
   - Write the angle down.
   - Never base an idea on a specific existing video's script.
4. **Score 1–5** on curiosity, visual payoff, stakes, originality and ease of production. Keep the top N.
5. **Write each kept idea** using the format below.
6. **Append the ideas** to `content-ideas/ideas-backlog.md`, creating the file if needed. Then show the user a compact table: #, title, series, template, score, difficulty.

## Idea format

```markdown
### <NNN> <Working title with one emoji>
- **Series / template:** <series> / <A–F>
- **First line (mid-scene):** <the opening sentence, under 15 words>
- **Beats:** <4–7 short beats>
- **Payoff picture:** <the final shot>
- **Why people watch:** <the curiosity gap, in one line>
- **Angle vs existing videos:** <what's new, and what you searched>
- **Facts to verify:** <claims plus suggested source types>
- **Difficulty:** E (props, static) / M (mechanisms, simple motion) / H (characters acting, fluids, crowds)
- **Score:** curiosity x, visual x, stakes x, originality x, ease x = total/25
```

Number ideas after the highest number already in the backlog.

## Rules

- Light, original and fact-checkable. No gore, no real private individuals, no medical advice framed as instructions.
- Don't present an idea as verified until the script stage has checked its sources.
- When the user picks an idea, hand over to `shorts-script` (or `make-short` for the full pipeline).
