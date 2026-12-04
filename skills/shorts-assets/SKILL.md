---
name: shorts-assets
description: Make every visual for a Short before any video is generated - a locked bible of the house style, characters, backgrounds (sets) and props; a reference image of each; one keyframe still per shot built from those references; review boards to check that faces, clothes, colours and sets match in every shot; and only then the few planned video clips. Writes ready-to-paste Google Flow (Nano Banana / Veo / Omni Flash) prompts and files downloaded images. Use when the user wants characters, backgrounds or props generated first, consistent characters across shots, keyframes, Flow prompts, a credit budget, or to sort downloaded images.
license: MIT
allowed-tools: Bash, Read, Write, Edit, AskUserQuestion
metadata:
  version: "0.4.6"
---

# Shorts assets: references first, video last

`SKILL_DIR` is this skill's directory. Scripts are in `SKILL_DIR/scripts/` (Python 3 + Pillow; FFmpeg for video frames). Work in `production/<slug>/`.

**Why this order:** a character described only in words drifts from shot to shot, but the same character generated from the same reference images does not. So every picture in the Short comes from one set of approved references:

```
style frame → references (characters, sets, props) → one keyframe per shot → a few video clips → render
              └─ review board ─┘                     └─ review board + animatic ─┘   (credits spent only here)
```

Read `SKILL_DIR/reference/flow-guide.md` for Flow's current models, credit costs and features before you plan clips.

## The three plan files

All paths inside them are relative to `production/<slug>/`.

### `assets.csv`: the bible

```
id,kind,name,description,file,file2,status,notes
STYLE_house,style,House style,"High-detail 2019 console-game render at in-engine cinematic quality that clearly looks computer-generated, like stock 3D human models in a modern game engine … finely detailed skin with natural wrinkles, individually rendered hair strands, every small surface detail crisp (pine needles, bark, fabric threads), warm cinematic key light, soft shadows, shallow depth of field … Still recognisably a game render: not a photograph, not live-action footage, not a cartoon, not Pixar or Disney style … Palette: rich natural colours that suit the story's setting, never an all-white scene, one contrasting story object",../../library/STYLE_house.png,,approved,a man at a kitchen table holding an orange mug
CHAR_amma,character,Amma,"Woman in her 50s, slim, warm brown skin, oval face …",refs/CHAR_amma.png,refs/CHAR_amma_2.png,todo,
SET_well,set,Stepwell,"Deep sandstone stepwell, stone staircases zig-zagging down seven levels …",refs/SET_well.png,,todo,
PROP_pot,prop,Clay pot,"Round unglazed terracotta water pot, bright orange …",refs/PROP_pot.png,,todo,
```

- **`kind`** is `style`, `character`, `set` or `prop`. IDs start with `STYLE_`, `CHAR_`, `SET_` or `PROP_`.
- **`description`** is locked text. It is pasted word for word into every prompt that uses the asset, so write it once and don't change it after its reference image is approved.
- **`file`** is the main reference image. **`file2`** is a second image: for a character, a face close-up (Flow characters take 1–2 images); for a set, an optional reverse angle.
- **`status`** is `todo`, `made` or `approved`. **`notes`**: for the style row, the scene its style frame shows.

How to write descriptions so they stay consistent:

| Kind | Include | Leave out |
|---|---|---|
| Style | Medium and realism level, proportions and eye size, skin, lighting, lens and depth of field, then a "Not …" sentence naming the looks to avoid on both sides (photoreal, photo, cartoon, Pixar, anime). End with `Palette: …` (scene colours) and `Camera: …` (framing, depth of field); everything from `Palette:` on is left out of plain-background references, so full-body references stay full-body. Start from the playbook's house style (section 5). | Subjects, actions; words like "stylised", "cute" or "expressive eyes", which pull models toward cartoons |
| Character (25–60 words) | Age, build, skin tone, face shape, eyes, hair colour and style, each garment with its exact colour, shoes, one distinguishing detail (glasses, freckles, a cap) | Expression, pose, action, camera; vague words like "normal" or "beautiful" |
| Set | The place, layout, materials, light, time of day, colours | People, camera angle |
| Prop | Shape, material, exact colour, size cue, any label text in quotes. The story object gets the accent colour | Hands, background |

**The style is locked; the assets are new.** Every Short uses the channel's one style frame and its description unchanged, and gets new characters, sets and props designed from its own script. Make every reference by **editing the style frame with the smallest possible change**: attach it as the first image, swap only the subject, and keep its render quality, detail level, light and colour cast. Plain references (full body, props) use a **plain, softly blurred coloured backdrop (teal-blue by default), never a white or grey studio**, because those make image models produce stock photos. Every character prompt carries the anti-cartoon clause (normal-sized eyes, simple features, calm natural expression; not a cartoon, not Pixar, no exaggerated expressions); `make_prompts.py` adds it.

**Brand prop (every video):** the channel's name, spelled exactly in bold capitals, on an in-world object or clothing item chosen to fit this Short's story and setting (a T-shirt, cap, mug, box, bag, poster, sign, badge, newspaper, truck…), never a corner watermark.
- Add it as a `PROP_brand_<item>` row whose description quotes the name, for example `PROP_brand_tee`: a plain T-shirt printed with "CHANNELNAME" in big bold capitals.
- Put it in at least 2 shots: one in the first third, and one clear close-up or the ending shot.
- Place it front-facing and readable, not covered by hair, hands or other objects. Check the spelling in every image that shows it, and regenerate when it is misspelled or hidden.
- In a real-story Short, put it on something that fits the real setting without changing facts (a background poster, a prop, a modern character's shirt), never on a real person's real uniform or a real company's product.
- `check_assets.py` warns when a Short has no brand prop, uses it in fewer than 2 shots, or not in the first third.

### `shots.csv`: one row per shot (written by `shorts-storyboard`)

```
shot,narration,asset,motion,start,end,notes,camera,overlay,refs,keyframe,clip_start
```

- **`keyframe`**: the still for this shot, usually `assets/kfNN.png`. Every shot has one.
- **`refs`**: the asset IDs in the shot, separated by `;`, characters first. At most about 6.
- **`camera`**, **`notes`** (what we see) and **`overlay`** (arrows, labels, glows in the playbook's colour code, with any text in quotes) go into the keyframe prompt.
- **`asset`**: only for animated shots, the clip that replaces the keyframe, for example `assets/clip_A.mp4`.
- **`clip_start`**: seconds into the clip where this shot begins. Leave it blank to continue from where the previous shot using the same clip stopped.
- **`motion`**: for stills, `zoom-in`, `zoom-out`, `pan-*` or `none`. For clips, `punch-in` crops in 1.25× for a closer framing from the same footage.

### `clips.csv`: one row per video generation

```
clip,file,model,seconds,first_frame,last_frame,refs,prompt,shots
A,assets/clip_A.mp4,veo-3.1-lite,8,assets/clean/kf03.png,,CHAR_amma;SET_well,"Slow crane down from the rim as villagers dig, revealing the levels below",3;4;6
```

- **`model`**: `veo-3.1-lite` (the default), `omni-flash-1.2-720p` or `omni-flash-1.2-360p`. Fast and Quality retire on 5 December 2026.
- **`first_frame`** (usually a shot's keyframe, as its cleaned copy in `assets/clean/`) makes it a Frames clip, which keeps the look best. A start frame that still carries Flow's sparkle gives a clip with a moving mark that can't be removed cleanly. With it blank, the clip uses `refs` as Ingredients (Veo 3.1 Lite: 8 s only).
- **`prompt`**: camera move and subject motion only. The scripts add the consistency and no-dialogue lines.
- **`shots`**: every shot that plays this clip. One 8 s clip should feed 2–4 shots (a wide, a punch-in, a later moment).

**Budget rule:** animate only what needs motion to make sense, such as pouring, falling, machines and reactions. Everything else is a keyframe with a zoom or pan. Aim for 4–6 clips per Short, about 40–60 credits with Veo 3.1 Lite, or the "Flow credits per Short" figure in `channel-profile.md`.

## The library (reuse across videos)

Keep channel-wide assets in `library/` at the project root, with the same columns in `library/library.csv`:
- **The style frame (`STYLE_house`):** made once and attached to every image of every video. This is what gives the channel one consistent look.
- **The brand props.**
- **Recurring characters and sets, only when the user asks for one.** Every other Short designs its own.

File paths in `library/library.csv` are relative to `library/`, for example `CHAR_milo.png`. When you copy a row into a video's `assets.csv`, prefix them with `../../library/`. When a new asset is likely to come back, copy its approved images and row into the library.

## Steps

### 1. Plan the bible

1. Read `script.md`, `shots.csv`, any `assets.csv` and `clips.csv` drafts, `channel-profile.md` and `library/library.csv`.
2. Complete `assets.csv` with new characters, sets and props for this script; only the style frame and brand props come from the library (plus a recurring character the user asked for). Complete `clips.csv` within the budget.
3. Run the checker:
   ```bash
   python "SKILL_DIR/scripts/check_assets.py" production/<slug>
   ```
   Fix every error. It exits 1 while there are errors, and writes `asset-status.md`.
4. **Checkpoint:** show the cast, sets, props, the clip plan and the credit total. Wait for the user's approval.

**Real stories.** When the Short is based on a real story, person, place or object:
- Research reference photos and descriptions of the real people, places and objects: age, build, face shape, hair, skin tone, clothing of the era, the setting and the key objects.
- Write what you find into the locked descriptions, so the characters and assets look closely like the real ones but are rendered in the house style (the same stock-3D look, not photoreal). Match era-accurate clothes, vehicles, buildings and props.
- Never upload real photos to Flow or any image tool; turn them into detailed text descriptions.
- List the reference sources in each row's `notes`.
- Real private individuals are never shown; public or historical figures only, doing what they really did.

For a fictional story, design original characters that fit the topic, culture and setting.

### 2. Write the prompts

```bash
python "SKILL_DIR/scripts/make_prompts.py" production/<slug>
```

This writes `prompts.md`: every reference, keyframe and clip, in order, with the file name to save each one as and which images to attach. Rerun it whenever the CSVs change; finished items show `[x]`.

### 3. References

1. Make the style frame first, unless the library already has one. Then make each reference with the style frame attached, as a smallest-change edit of it. For each character, make both images, then create a Flow **Character** from them, so `@Name` works in later prompts.
2. **Getting the files in:** the user either saves each download under the name in `prompts.md`, or drops all downloads into `production/<slug>/inbox/`. For the inbox:
   1. Run `python "SKILL_DIR/scripts/boards.py" production/<slug> inbox`.
   2. Open `boards/inbox-board.jpg` with Read and match each numbered picture to its asset or shot, using the descriptions.
   3. Move and rename the files (for example `mv inbox/abc.png refs/CHAR_amma.png`).
   4. Ask the user about any picture you can't place. Never overwrite an approved file without asking.
3. Run `python "SKILL_DIR/scripts/boards.py" production/<slug> refs` and open `boards/refs-board.jpg` with Read. Review it:
   - Is everything in one style (same render look, eyes and lighting as the style frame)? People must have realistic proportions and normal-sized eyes: big heads or huge eyes mean the image drifted to cartoon, so regenerate it with the style frame attached and the "Not a cartoon…" sentence. It must not look like a photo either: visible skin pores, fine individual hair strands or photographic lighting mean it drifted to photoreal. Props must look like 3D renders in the same style, not like photos.
   - Does each character match its description: colours of clothes, hair, skin tone and the distinguishing detail? Is it full body on a plain background?
   - Do both images of a character show the same person?
   - Are sets empty, props clean, the accent colour on the story object, and every image 9:16?
4. List any problems with a concrete fix prompt for each. Prefer editing the image in Flow ("same image, but make the sari saffron-orange as described") over re-rolling.
5. **Checkpoint:** the user approves the references. Set `status=approved` for each.

### 4. Keyframes

1. Make one keyframe per shot from `prompts.md`, attaching the listed references and the quality anchor (`refs/QUALITY_anchor.png`, playbook section 5) with "match the render quality and detail level of the <n>th image", backgrounds and props included.
   - Attach only cleaned images. A raw take's sparkle gets painted into the new image, where it can no longer be subtracted. Clean a single file with `python "SKILL_DIR/../shorts-produce/scripts/clean_marks.py" <raw.png> <clean.png>`.
2. File them in as in step 3, then run `boards.py production/<slug> keyframes` and Read `boards/keyframes-1.jpg` and the following pages. Check every shot:
   - The same face, hair, outfit and colours as the references, and the same set.
   - It matches the narration it sits under, and the framing matches `camera`.
   - The overlay is in the right colour, and its text is spelled exactly.
   - The area just below the centre is clear for captions.
   - No stray text, extra fingers or melted objects.
   - In the brand shots, the channel name is spelled exactly, front-facing and not covered; otherwise regenerate.
3. Regenerate or edit the failures. Name each one: "shot 7: Amma's sari is red, should be saffron-orange".
4. Render the keyframe animatic:
   ```bash
   python "SKILL_DIR/../shorts-produce/scripts/assemble.py" production/<slug>
   ```
   Every shot now shows its real keyframe, so pacing and story can be judged before any video credits are spent.
5. **Checkpoint:** the user watches `animatic.mp4`, approves, and confirms the credit total for the clips.
6. Clean the keyframes' marks now (`shorts-produce` step 4b, `clean_marks.py --folder … --check`), so every clip starts from a clean frame.

### 5. Clips

1. Generate the clips in `clips.csv`, each from its cleaned start frame (`assets/clean/kfNN.png`), with 1 output each, in 9:16.
2. File them in and rerun `boards.py … keyframes`; clip shots show the frame they will use.
3. Check that each clip keeps the character's look. If one drifts, rerun it with the face close-up as the end frame, or turn that shot back into a still by clearing its `asset` cell.
   - Make a contact sheet of each clip and Read it:
     ```bash
     ffmpeg -v error -i assets/clip_A.mp4 -vf "fps=1,scale=240:-1,tile=8x1" -frames:v 1 boards/clip_A-sheet.jpg
     ```
   - Check it for cartoon or photo drift and for unwanted effects (glow, fire, sparkles, particles the prompt didn't ask for). Regenerate when it drifts.
4. Run `check_assets.py`. When nothing is missing, set `status=assets-ready` in `production/log.csv` and continue with the final render (`shorts-produce` step 5).

## Driving Flow from a browser

Do this only when the session has a browser tool and the user asks for it.
- Work in the user's Flow project, one generation at a time, using `prompts.md`.
- Before generating video, state the credits it will use and get a yes. Never go past the budget.
- Never buy credits or change plan or account settings.
- Downloads go to `inbox/`.

## Driving Flow with gflow

When the session has the gflow tools (`gflow_generate_image`, `gflow_generate_video`):
- **Image model:** `nano-pro` (Nano Banana Pro) by default. Switch to `nano2` only when Pro has hit its daily limit (the error "no ogiZ0b frame" on several different prompts, not just one). Record which images were made with which model, and tell the user.
- **Cost:** images cost no credits; video does. Pass `max_credits` on every video generation, and stay within the profile's credits per Short.
- **One request at a time.** Parallel requests trigger Flow's "unusual activity" block.
- **Child characters:**
  - Flow refuses images of a child as local uploads. Reference them by their Flow media ID in the same project instead (only roughly the newest 40 images in the project work this way, so for long jobs reference the newest good image of the child).
  - A child's face can't be a video start frame. Plan those clips around adults, objects or faceless framings (hands, feet, or the mouth only).
- **Keep the IDs:** record every take's media ID in `assets/_takes/media-ids.csv` (`take,media_id`), so later edits can reference it in place.
- **Check every image and clip** on a board or contact sheet for cartoon or photo drift and unwanted effects, and regenerate when it drifts.

## Rules

- **Original:** characters, sets and props must be your own designs. No other channel's characters, mascots or signature sets (no Zack D Films look-alikes), no real brands' logos. No private individuals' likeness, and never upload photos of real people; in a real-story Short, real public or historical figures may be shown in the house style, as described under "Real stories".
- **AI disclosure:** realistic AI imagery can need YouTube's altered/synthetic content label. `shorts-package` checks it.
- **Keep the plan files the source of truth:** edit `assets.csv`, `shots.csv` and `clips.csv`, then regenerate `prompts.md`. Don't hand-edit `prompts.md`.
