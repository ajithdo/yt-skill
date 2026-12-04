---
name: shorts-playbook
description: The evidence-based format rules for curiosity-driven animated YouTube Shorts (hooks, beat templates, word budgets, visual grammar, captions, audio, endings, originality rules) and the channel-profile setup. Use when the user asks what makes a good Short, wants feedback on a Short idea or script against the format, or needs to create or edit their channel-profile.md.
license: MIT
allowed-tools: Read, Write, Edit, AskUserQuestion
metadata:
  version: "0.4.6"
---

# Shorts playbook

`SKILL_DIR` is the directory containing this file.

- **`SKILL_DIR/playbook.md`:** the format rules. Read it whenever you advise on, write or review a Short.
- **`SKILL_DIR/channel-profile-template.md`:** the template for the user's `channel-profile.md`.

## Channel profile

Every production skill reads `channel-profile.md` from the project root. If it is missing:

1. Ask the user only what you can't infer, with at most 4 questions in one AskUserQuestion call:
   - channel name and one-line promise;
   - 2–3 series ideas;
   - visual method (Blender, AI images, AI video or mixed);
   - voice (own voice or AI voice).
2. Fill the rest with sensible defaults from the playbook, marked `(default)`.
   - For AI visuals (Google Flow), also fill the plan, `Flow credits per Short` (default 60) and `Default video model` (default `veo-3.1-lite`).
   - Create `library/library.csv` with two rows, so every video shares one look and one brand:
     - the `STYLE_house` row (description from playbook section 5);
     - a `PROP_brand_…` row with the channel name in quotes, for example a T-shirt, mug or sign. Use the profile's "Brand mark on props", or the channel name if that is blank.
   - Both images are made in the first video's references stage.
3. Save `channel-profile.md` at the project root and show the user a short summary. Tell them they can edit it any time.

## Reviewing an idea or script

Check it against the playbook's section 8 checklist. Report what passes and what fails, with one concrete fix per failure. Quote the playbook rule, not a creator's video.

## Rules

- These are formats to borrow. Never copy another channel's scripts, titles, characters or branding.
- When the user's own analytics disagree with the playbook, their data wins. Suggest updating the playbook after `shorts-performance` runs.
