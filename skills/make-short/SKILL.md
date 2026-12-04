---
name: make-short
description: End-to-end pipeline for one original curiosity-driven animated YouTube Short in the style of top 3D explainer channels like Zack D Films - idea, fact-checked script, storyboard, every character/background/prop generated and approved as reference images before any video, consistent keyframes and a few budgeted AI clips, voiceover, captions, animatic, final render and upload package - with approval checkpoints. Use when the user says "make me a Short", "next video", "Zack D Films style video", or wants the whole workflow rather than one step.
license: MIT
allowed-tools: Bash, Read, Write, Edit, WebSearch, WebFetch, AskUserQuestion
metadata:
  version: "0.4.6"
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
| 8. Final render | `SKILL_DIR/../shorts-produce/SKILL.md` (steps 4b–6) | `assets/clean/…`, `base_nocap.mp4`, `graphics.json`, `<exact title>.mp4` |
| 9. Package | `SKILL_DIR/../shorts-package/SKILL.md` | `package.md`, `<exact title> - cover.jpg` |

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
7. **Keyframes:** one still per shot from the approved references. Review the keyframe board and render the keyframe animatic, then **checkpoint**: the user approves and confirms the credits for the clips. Then clean the keyframes' marks (produce step 4b), so every clip starts from a clean frame.
8. **Clips:** generate only the planned clips and check them against the references.
   - This stage happens in Flow (the user, or Claude through a browser if the user asks), so the session can pause after handing over `prompts.md`.
   - When the user says the files are ready, file them in (inbox) and carry on.
9. **Final render:** report any shots still on placeholders or standing-in keyframes. Then clean the visible AI marks (produce step 4b), render the caption-free base (step 5), and run the motion-graphics pass with this Short's own `graphics.json` (step 6). Preview stills before the full render.
10. **Package:** prepare `package.md`, make the custom cover, and show the upload checklist. Upload only if the user asks (shorts-package, "Upload").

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
- **Opening:** mid-scene, with the title carrying the premise. Line 1 states the character's goal within 3 seconds, and the first seconds are real motion (a clip, even a macro or hands-only one), never a repeated still.
- **Story:** a character with stakes, the reveal after the midpoint, and an ending on a picture.
- **Length and pace:** 25–40 s for explainers and 45–60 s for stories, at ≈170 wpm, with a new shot every 1–1.5 s. Each action beat plays one continuous clip segment; no clip slivers under 1 s between stills.
- **Visuals:** the locked house style (one style frame for the whole channel, the same in every Short), new characters, sets and props for every Short (recurring ones only when the user asks), the overlay colour code, an accent-coloured story object, and the channel's name on an in-world item in at least 2 shots.
- **Polish:** visible AI marks cleaned by exact un-blending and sharp patch fills, never blurred or cropped, and checked at 4x contrast (disclosure on), a motion-graphics pass designed for this Short, synthesised sound effects, the final file named exactly as the title, and a custom cover.
- **Consistency:** references before keyframes, keyframes before clips. No video credits are spent before the user approves the keyframe animatic.

## Rules

- **Checkpoints:** stop at each one and wait for the user. Never skip ahead to rendering or uploading.
- **Installs and spending:** ask before installing system-wide software or using paid services.
- **Uploading:** never upload to YouTube or post anywhere on the user's behalf unless the user asks in the current session. Then follow the `shorts-package` "Upload" section: Unlisted only, and never post or pin comments.
- **Never delete files:** move anything you would overwrite into `_old/<date>/` first.
