---
name: shorts-package
description: Prepare a finished YouTube Short for upload - final title, description with sources, hashtags, pinned comment, cover frame, AI-content disclosure decision and a publishing checklist. Use when the user is about to upload a Short or asks for a title, description, hashtags or upload settings.
license: MIT
allowed-tools: Read, Write, Edit, WebSearch, WebFetch
metadata:
  version: "0.2.0"
---

# Shorts package

`SKILL_DIR` is this skill's directory. Read `production/<slug>/script.md`, `storyboard.md` and `channel-profile.md`, plus playbook section 1 (`SKILL_DIR/../shorts-playbook/playbook.md`).

Write `production/<slug>/package.md` containing the items below, then set `status=packaged` in `production/log.csv`.

1. **Title:** the chosen title, with one emoji and the series tag. Give 2 alternatives for later A/B tests.
   - Keep it under about 60 characters so it isn't cut off in the Shorts feed.
   - No clickbait the video doesn't deliver.
2. **Description** (3–6 lines):
   - one plain sentence on what the viewer learns;
   - a "Sources:" list with the script's verified sources (title + URL);
   - credits for music and assets as the licences require;
   - 3–5 relevant hashtags, `#shorts` optional.
3. **Pinned comment:** one question that invites answers, for example "Which would you try?" or "Did you know this one?". No engagement bait.
4. **Cover frame:** recommend the frame (timestamp from `timeline.csv`) that shows the story object and a face most clearly. For Shorts, YouTube picks the cover from the video.
5. **AI-content disclosure:** decide whether YouTube's "altered or synthetic content" setting should be on.
   - It's generally needed when the video shows **realistic** people, places or events that a viewer could mistake for real footage.
   - It's generally not needed for clearly stylised animation or simple visual effects.
   - Check YouTube's current Help Centre page before advising, because the rules change. State your recommendation and the reason.
6. **Made for kids:** recommend "No" unless the channel deliberately targets children. Explain that the choice is the creator's legal responsibility.
7. **Checklist:**
   - [ ] Final video is 1080x1920
   - [ ] No placeholders remain
   - [ ] Captions are readable
   - [ ] Music and assets are licensed, with a licence note saved
   - [ ] Facts are sourced in the description
   - [ ] Title delivers what the video shows
   - [ ] Disclosure is set
   - [ ] Series tag is consistent

## Rules

- Never invent sources. Copy them from `script.md`'s fact table.
- No misleading titles and no hashtag spam.
