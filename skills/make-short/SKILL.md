---
name: make-short
description: End-to-end pipeline for one original curiosity-driven animated YouTube Short in the style of top 3D explainer channels like Zack D Films - idea, fact-checked script, storyboard, every character/background/prop generated and approved as reference images before any video, consistent keyframes and a few budgeted AI clips, voiceover, captions, animatic, final render and upload package - with approval checkpoints. Use when the user says "make me a Short", "next video", "Zack D Films style video", or wants the whole workflow rather than one step.
license: MIT
allowed-tools: Bash, Read, Write, Edit, WebSearch, WebFetch, AskUserQuestion
metadata:
  version: "0.3.1"
---

# Make a Short (full pipeline)

`SKILL_DIR` is this skill's directory. The stage skills are its siblings. At each stage, read the stage's SKILL.md and follow it:

| Stage | Instructions | Output in the project |
|---|---|---|
| 0. Profile | `SKILL_DIR/../shorts-playbook/SKILL.md` | `channel-profile.md` |
| 1. Idea | `SKILL_DIR/../shorts-ideas/SKILL.md` | `content-ideas/ideas-backlog.md` |
| 2. Script | `SKILL_DIR/../shorts-script/SKILL.md` | `production/<slug>/script.md` |
| 3. Storyboard | `SKILL_DIR/../shorts-storyboard/SKILL.md` | `storyboard.md`, `shots.csv`, `assets.csv`, `clips.csv`, `prompts.md` |
| 4. Voice + captions + animatic | `SKILL_DIR/../shorts-produce/SKILL.md` (steps 1–3) | `voice.wav`, `captions.ass`, `animatic.mp4` |
| 5. References | `SKILL_DIR/../shorts-assets/SKILL.md` (steps 1–3) | `refs/…`, `boards/refs-board.jpg` |
| 6. Keyframes | `SKILL_DIR/../shorts-assets/SKILL.md` (step 4) | `assets/kfNN.png`, keyframe animatic |
| 7. Clips | `SKILL_DIR/../shorts-assets/SKILL.md` (step 5) | `assets/clip_*.mp4` |
| 8. Final render | `SKILL_DIR/../shorts-produce/SKILL.md` (step 5) | `final.mp4` |
| 9. Package | `SKILL_DIR/../shorts-package/SKILL.md` | `package.md` |

Read `SKILL_DIR/../shorts-playbook/playbook.md` once at the start. It is the format standard for every stage.

## Flow

1. **Profile:** if `channel-profile.md` is missing, create it first (stage 0).
2. **Idea:** the user names an idea, picks one from the backlog, or asks for options. If they ask for options, generate 5 and let them pick with AskUserQuestion.
3. **Script:** write it, then **checkpoint**. Show the title options, narration and length estimate, and wait for approval or edits.
4. **Storyboard:** write it, then **checkpoint**. Show:
   - the shot count;
   - the cast, sets and props (marking library reuse);
   - which shots become clips, with the credit total.
5. **Voice, captions and animatic:**
   - Before installing anything, check the setup and ask.
   - Render the animatic, then **checkpoint**: the user watches it and approves the pacing.
6. **References, before any video:** make the style frame (or reuse the library's), every character, set and prop. Review the reference board, then **checkpoint**: the user approves the cast and sets.
7. **Keyframes:** one still per shot from the approved references. Review the keyframe board and render the keyframe animatic, then **checkpoint**: the user approves and confirms the credits for the clips.
8. **Clips:** generate only the planned clips and check them against the references.
   - This stage happens in Flow (the user, or Claude through a browser if the user asks), so the session can pause after handing over `prompts.md`.
   - When the user says the files are ready, file them in (inbox) and carry on.
9. **Final render:** report any shots still on placeholders or standing-in keyframes.
10. **Package:** prepare `package.md` and show the upload checklist.

Keep `production/log.csv` (`slug,title,series,status,updated`) up to date at every stage, so the user can resume any video later with "continue <slug>".

## Resuming

When the user says "continue" or names a slug:
1. Read `production/log.csv`.
2. Find the stage from `status`: script → storyboard → animatic → references → keyframes → assets-ready → rendered → packaged. Run `check_assets.py` to see exactly which files are still missing.
3. Continue from the next stage.

## Standards (from the playbook; the short version)

- **Original:** use the format, never another channel's content. No Zack D Films names, characters or branding. Search before choosing a topic.
- **Facts:** two sources per key claim.
- **Tone:** light and family-safe by default.
- **Opening:** mid-scene, with the title carrying the premise.
- **Story:** a character with stakes, the reveal after the midpoint, and an ending on a picture.
- **Length and pace:** 25–40 s for explainers and 45–60 s for stories, at ≈170 wpm, with a new shot every 1–1.5 s.
- **Visuals:** the house style (one style frame for the whole channel), the overlay colour code, an accent-coloured story object, and the channel's brand on a prop.
- **Consistency:** references before keyframes, keyframes before clips. No video credits are spent before the user approves the keyframe animatic.

## Rules

- **Checkpoints:** stop at each one and wait for the user. Never skip ahead to rendering or uploading.
- **Installs and spending:** ask before installing system-wide software or using paid services.
- **Uploading:** never upload to YouTube or post anywhere on the user's behalf. Prepare the package; the user uploads.
