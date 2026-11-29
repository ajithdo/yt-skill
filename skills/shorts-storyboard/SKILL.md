---
name: shorts-storyboard
description: Turn an approved Shorts script into a shot-by-shot storyboard (one shot per caption phrase), a shots.csv for automatic assembly, and ready-to-use visual prompts or Blender scene notes in the channel's consistent style, with overlays, sound effects and music cues. Use when the user wants a storyboard, shot list, scene plan, CGI plan or image/video-generation prompts for a Short.
license: MIT
allowed-tools: Bash, Read, Write, Edit, AskUserQuestion
metadata:
  version: "0.2.0"
---

# Shorts storyboard

`SKILL_DIR` is this skill's directory. Read `SKILL_DIR/../shorts-playbook/playbook.md` (sections 5–7), `channel-profile.md` (the Look and Voice sections), and `production/<slug>/script.md`.

## Outputs

All go in `production/<slug>/`:

1. **`storyboard.md`:** the human-readable plan.
2. **`shots.csv`:** read by `shorts-produce/scripts/assemble.py`. Exact columns:
   ```
   shot,narration,asset,motion,start,end,notes
   ```
   - `shot`: 1, 2, 3…
   - `narration`: the exact narration words this shot covers, copied from the narration block in order. Together the rows must cover the whole narration with no gaps or overlaps. Leave it blank only for a final silent picture.
   - `asset`: the file the shot will use, for example `assets/shot01.png` or `assets/shot05.mp4`. It doesn't need to exist yet; missing files become labelled placeholder cards in the animatic.
   - `motion`: `zoom-in`, `zoom-out`, `pan-left`, `pan-right`, `pan-up`, `pan-down` or `none`, for still images.
   - `start` and `end`: leave blank. Timing comes from the voiceover's word timestamps. Fill them only to force a timing, in seconds.
   - `notes`: a short description; it appears on placeholder cards.
   - Write it as proper CSV: wrap any cell that contains a comma or quote in double quotes, for example `"You see, every step"`.
3. **`prompts.md`:** what the user needs to make each asset with their visual method.

## How to cut the script into shots

- **One shot per caption phrase** of about 2–5 words, so a new picture lands about every 1–1.5 s. A 35 s explainer has roughly 20–30 shots.
- **Shot 1 shows the first line's action immediately.** No title cards and no logos.
- **New scene:** start with one wide establishing shot, then go medium and close.
- **Key objects:** use macro close-ups with a shallow depth of field.
- **Explaining a mechanism:** cutaways, x-ray views and slow push-ins.
- **Overlays** use the playbook's colour code, specified per shot:
  - glow or outline on the key object;
  - green, red or yellow states;
  - cyan motion arrows;
  - measurement lines;
  - thought bubbles;
  - prop labels.
- **Colour:** keep the story object in the profile's accent colour, against muted or cool surroundings.
- **Brand:** put the channel's mark on one prop, a T-shirt or a sign in at least one shot.
- **Last shot:** the picture ending from the script. Hold it 1–2 s after the last word.
- **Sound effects** on physical actions and on overlay pop-ins.
- **Music:** one bed for the whole video. Mark any planned drop before the reveal and the return.

## storyboard.md format

```markdown
# Storyboard: <title>
Style bible: <style words from the profile> | Accent: <colour> | Characters: <names>

| # | Narration | Shot (size/angle/lens) | What we see | Overlay / on-screen text | SFX | Music |
|---|---|---|---|---|---|---|
```

## prompts.md: depends on the visual method in the profile

- **Style prefix:** write it once and reuse it verbatim in every prompt. It includes the profile's style words, lighting, lens and colour rules, and the vertical 9:16 format.
- **Character sheets:** one fixed paragraph per recurring character (age, build, hair, clothes, colours), reused verbatim so they stay consistent.
- **AI images:** one prompt per shot (style prefix + subject + action + camera + overlay note). Say which overlays to add later in the editor rather than asking the model to draw text.
- **AI video:** the image prompt plus a 1-line motion prompt (camera move + subject motion, 1–3 s).
- **Blender:** per scene, list the props and models, materials (accent object emissive or saturated), lighting (soft area lights, slight rim), camera (focal length, depth of field), motion, and which shots share a scene, so each scene is built once and rendered from several cameras.
- **Free asset sources** where they fit: CC0 models and textures (e.g. Poly Haven), or the asset browser of the user's tool. Remind the user to keep a licence note for every asset.

## Steps

1. Read the script and profile, and draft the shot list.
2. Check that the `narration` cells, joined in order, exactly reproduce the narration block. Fix any gaps.
3. Write `storyboard.md`, `shots.csv` and `prompts.md`. Set `status=storyboard` in `production/log.csv`.
4. Tell the user the shot count, the number of distinct scenes or assets to build, and a rough effort estimate (simple stills vs animated shots).
5. Offer the animatic next: `shorts-produce` can render a timed preview with placeholders plus voice and captions before any visuals are made.

## Rules

- Original visuals only. Don't recreate another channel's characters, sets, mascots or signature shots.
- No real people's likeness, and no photos of public figures in assets.
- If the visuals will be realistic AI imagery, note in `storyboard.md` that YouTube's altered/synthetic content disclosure may apply; `shorts-package` will check it.
