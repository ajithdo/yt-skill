---
name: shorts-storyboard
description: Turn an approved Shorts script into a shot-by-shot storyboard (one shot per caption phrase) with camera, overlays, sound and music cues; a shots.csv for automatic assembly; the cast/sets/props list (assets.csv) that every shot draws from; and a credit-budgeted plan of which shots become AI video clips (clips.csv). Use when the user wants a storyboard, shot list, scene plan or CGI plan for a Short.
license: MIT
allowed-tools: Bash, Read, Write, Edit, AskUserQuestion
metadata:
  version: "0.4.0"
---

# Shorts storyboard

`SKILL_DIR` is this skill's directory. Read `SKILL_DIR/../shorts-playbook/playbook.md` (sections 5–7), `channel-profile.md` (the Look and Voice sections), and `production/<slug>/script.md`.

## Outputs

All go in `production/<slug>/`:

1. **`storyboard.md`:** the human-readable plan.
2. **`shots.csv`:** read by `shorts-produce/scripts/assemble.py` and the `shorts-assets` scripts. Exact columns:
   ```
   shot,narration,asset,motion,start,end,notes,camera,overlay,refs,keyframe,clip_start
   ```
   - `shot`: 1, 2, 3…
   - `narration`: the exact narration words this shot covers, copied from the narration block in order. Together the rows must cover the whole narration with no gaps or overlaps. Leave it blank only for a final silent picture.
   - `notes`: what we see, in one sentence (the action). It goes into the keyframe prompt and onto placeholder cards.
   - `camera`: shot size, angle and lens, for example `Wide establishing shot at eye level` or `Macro close-up, shallow depth of field`.
   - `overlay`: graphics drawn on the picture, in the playbook's colour code, with any text in quotes, for example `yellow measurement line labelled "7 STOREYS"`. Blank if none.
   - `refs`: the IDs from `assets.csv` that appear in the shot, separated by `;`, characters first.
   - `keyframe`: the still for this shot: `assets/kf01.png`, `assets/kf02.png`… Every shot has one.
   - `asset`: only for shots that play a video clip, the clip file from `clips.csv`, for example `assets/clip_A.mp4`. Blank for still shots.
   - `motion`: for stills, `zoom-in`, `zoom-out`, `pan-left`, `pan-right`, `pan-up`, `pan-down` or `none`. For clip shots, blank or `punch-in` (a 1.25× closer crop of the same footage).
   - `clip_start`: seconds into the clip. Leave it blank to continue from where the previous use of that clip stopped.
   - `start` and `end`: leave blank. Timing comes from the voiceover's word timestamps. Fill them only to force a timing, in seconds.
   - Write it as proper CSV: wrap any cell that contains a comma or quote in double quotes, and double any quote inside, for example `"red label ""8 MONTHS"""`.
3. **`assets.csv`:** every character, set and prop the shots use, plus the house style, each with a locked description. See `SKILL_DIR/../shorts-assets/SKILL.md` for the columns and how to write descriptions. Take only the style frame and brand props from `library/library.csv`. Design **new characters, sets and props from this script**, always in the channel's locked house style; reuse older ones only when the user asks for a recurring character. For a **real story**, research the real people, places and objects first (see "Real stories" in the `shorts-assets` SKILL.md).
4. **`clips.csv`:** which shots become AI video clips, within the profile's credit budget. Columns and the budget rule are in the `shorts-assets` SKILL.md. If the visual method is Blender, or there is no video budget, leave it out: every shot is then a still with motion.
5. **`prompts.md`:**
   - AI visuals: don't write it by hand. Run `python "SKILL_DIR/../shorts-assets/scripts/make_prompts.py" production/<slug>`.
   - Blender: write the scene notes described below.

## How to cut the script into shots

- **One shot per caption phrase** of about 2–5 words, so a new picture lands about every 1–1.5 s. A 35 s explainer has roughly 20–30 shots.
- **Shot 1 shows the first line's action immediately.** No title cards and no logos. Plan it as real motion (a video clip, even a macro or hands-only one) that raises a visual question, never a still repeated across the first shots.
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
- **Brand:** pick a `PROP_brand_<item>` that fits this story's world (the channel name, spelled exactly, on a T-shirt, cap, mug, box, bag, poster, sign, badge, newspaper, truck…) and add it to `assets.csv`. Put it in the `refs` of **at least 2 shots**: one in the first third, and one clear close-up or the ending shot. Name those shots in `storyboard.md`. For a real story, put it on something that fits the real setting without changing facts (a background poster, a prop, a modern character's shirt), never on a real person's real uniform or a real company's product.
- **Last shot:** the picture ending from the script. Hold it 1–2 s after the last word.
- **Sound effects** on physical actions and on overlay pop-ins.
- **Music:** one bed for the whole video. Mark any planned drop before the reveal and the return.

## storyboard.md format

```markdown
# Storyboard: <title>
Style: <STYLE_ id> | Accent: <colour> | Cast: <CHAR_ ids> | Sets: <SET_ ids> | Clips: <n> (<credits> credits)

| # | Narration | Camera | What we see | Refs | Still or clip | Overlay / on-screen text | SFX | Music |
|---|---|---|---|---|---|---|---|---|
```

## Planning for consistent AI visuals

- **Reuse sets:** a Short usually needs only 2–4 sets and 1–3 characters. Fewer assets mean fewer things that can drift.
- **One keyframe per shot,** built from the references. Close-ups of hands and objects are keyframes too: give them the prop's ID in `refs`.
- **Pick clips for motion that carries meaning:** pouring, falling, machines moving, the reveal, a reaction. Let one 8 s clip feed 2–4 shots: a wide, a `punch-in`, and a later moment via `clip_start`. Keep the rest as stills with zoom or pan; Zack-style pacing cuts every 1–1.5 s, so stills don't feel static.
- **First frames:** the shot that opens a clip is the clip's start frame (`first_frame` in `clips.csv` = that shot's keyframe).
- **One continuous clip segment per action beat:** when one action spans several shots, those shots play the same clip in sequence (a blank `clip_start` continues where the previous shot stopped), so the motion never jumps.
- **No clip slivers under 1 second between stills.** A short burst of motion sandwiched between two stills reads as dropped frames. Example (Short #001): a 0.8 s "grab" clip between two stills looked like skipped frames, and one continuous 2.5 s segment fixed it.
- **Clip prompts forbid unwanted effects:** say "no glow, no fire, no sparkles, no particles" unless the shot needs them.
- **Credit cap:** keep the clips within the profile's "Flow credits per Short", and pass `max_credits` on every video generation.

## Blender notes (when the visual method is Blender)

- Per scene, list the props and models, materials (accent object emissive or saturated), lighting (soft area lights, slight rim), camera (focal length, depth of field), motion, and which shots share a scene, so each scene is built once and rendered from several cameras.
- **Free asset sources** where they fit: CC0 models and textures (e.g. Poly Haven), or the asset browser of the user's tool. Remind the user to keep a licence note for every asset.

## Steps

1. Read the script, the profile and `library/library.csv` (if any), and draft the shot list.
2. Check that the `narration` cells, joined in order, exactly reproduce the narration block. Fix any gaps.
3. Write `storyboard.md`, `shots.csv`, `assets.csv` and `clips.csv`. Then run:
   ```bash
   python "SKILL_DIR/../shorts-assets/scripts/check_assets.py" production/<slug>
   ```
   Fix its errors. For AI visuals, also run `make_prompts.py` as above.
4. Set `status=storyboard` in `production/log.csv`.
5. Tell the user:
   - the shot count;
   - the characters, sets and props to make (and which come from the library);
   - the clips and their credit total.
6. Offer the animatic next: `shorts-produce` can render a timed preview with placeholders plus voice and captions before any visuals are made. Then `shorts-assets` makes the references and keyframes.

## Rules

- Original visuals only. Don't recreate another channel's characters, sets, mascots or signature shots.
- No private individuals' likeness, and never upload photos of real people to an image tool. In a **real-story** Short, real public or historical figures may be shown in the house style (not photoreal), looking like the real people as described in text, and only doing what they really did. The AI disclosure is then always on.
- If the visuals will be realistic AI imagery, note in `storyboard.md` that YouTube's altered/synthetic content disclosure may apply; `shorts-package` will check it.
