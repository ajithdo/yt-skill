# Shorts format playbook

The rules every Shorts-production skill in this plugin follows.

**Where these rules come from:** an analysis of 20 Zack D Films Shorts collected in November 2026, plus earlier research.
- They are hypotheses that worked for one big channel, not laws. Replace them with your own channel's data once you have 20–30 uploads (see `shorts-performance`).
- Numbers in brackets are what was measured in that batch.

## 0. Originality (non-negotiable)

- **Use the format, not the content.** Never copy, closely paraphrase or "re-skin" another channel's script, title, story, character, shot sequence or branding. That includes Zack D Films: no "Zack" names, logos or look-alike mascots.
- **Search before choosing a topic.** If the same topic already exists as a popular Short, find a new angle, setting or payoff. If you can't, drop the topic.
- **Facts:** back each key claim with two primary or authoritative sources. Frame contested science as "scientists think…".
- **Light and family-safe by default.** No gore, and no real private individuals.

## 1. Title: carries the premise

- 3–8 words, usually a plain statement or "How/Why…", with one emoji at the end. Examples: "Why Revolving Doors Have Side Doors 🤔", "Researchers Discovered Crows Can Count 😮".
- The title states the premise, and line 1 shows the character already going after their goal (section 2).
- Add a series tag when useful, for example "(Clever World #12)". Mark fiction as "(fable)" or "(fiction)".

## 2. Hook: start mid-scene

| Hook type | When to use | Pattern | Batch share |
|---|---|---|---|
| **Mid-scene** (default) | Most videos | First line = an action already happening, with a person, animal or object: "She lifted the blanket…", "They flashed a three on the screen…". No "Have you ever…", no "In this video…" | 14/20 |
| **Instructions** | Hacks, DIY, absurd how-tos | "Push the needle through…", "You would cut…", "She'll need to shove an entire turkey…" | 3/20 |
| **"If you…" / question** | What-ifs, puzzles, everyday-design reveals | "If you dropped a huge banana peel on the road, could it…?" | 3/20 |

Frame 1 must *show* the first line happening. No logo intro, no title card.

**Line 1 states the character's goal or premise within 3 seconds**, inside the mid-scene action, so the viewer knows what the character is trying to do. Example (Short #001): "Ravi crunched his twelfth carrot, switched off the light, and waited for his night vision." **The first seconds show real motion** (a video clip, even a macro or hands-only one) and pose a visual question. Never open on a still image repeated across the first shots.

## 3. Beat templates

Pick one per video and write about one sentence per beat.

| Template | Beats | Best for |
|---|---|---|
| **A. Hidden-test fable** | setup → problem → temptation → right choice → punished for it → reversal → "You see," reveal → moral → reaction shot | morals, honesty, kindness |
| **B. Mechanism with a person** (use this for explainers) | person needs or faces X → obstacle → "You see," mechanism (cutaway or x-ray) → payoff → punchline or reaction | how things work, engineering, animals |
| **C. Surprising origin of an everyday thing** | you notice X → the common belief → "but the real reason…" → the story → loop back to X today | design details, customs, symbols |
| **D. Absurd how-to** | step 1 → step 2 → escalation → complication → payoff → slapstick or punchline | comedy, seasonal |
| **E. Physics what-if** | the question → small-scale test → why it fails → scale up with measurements → payoff shot | what-ifs |
| **F. True incident (light-safe)** | mid-action → twist → stakes → resolution | survival, oddities, history |

What worked best in the batch (HYPOTHESIS):
- **Light tone:** median 8.1M views, against 3.8M for serious or dark topics.
- **A character with something at stake:** pure "how a gadget works" explainers with no stakes sat in the bottom half.
- **A held-back payoff:** in the top story Short, the explanation arrived at 0:39.

## 4. Length and word budget

- **Speaking speed:** about **165–180 words per minute** (median 177). Faster narration did not go with more views.
- **Explainers:** 25–40 s, so **75–115 words**.
- **Stories with a twist:** 45–60 s, so **130–170 words**. In the batch, the top two were the longest (55 s and 64 s), and length correlated with views (Spearman 0.58).
- **Shape of the writing:** one sentence per beat, short clauses, no lists, no "firstly".
- **Turn words:** "You see," introduces the reveal (6 of 19 scripts); "Meaning…" and "Now," handle smaller turns.

## 5. Visual grammar

**The house look (same type of video, your own world).** The format and the *kind* of look are free to borrow: 3D CGI people and objects with realistic proportions but a clearly computer-generated finish (a 2019-era late-generation console game made with stock 3D human models: never cartoon or Pixar, never photoreal), tabletop macro shots, x-ray cutaways, fast cuts and colour-coded overlays. Characters, sets, stories and branding must be your own. The style is locked per channel and stays the same in every Short; only the characters, sets and props change.

Default `STYLE_house` description, used in every image prompt (see `shorts-assets`). Words like "stylised", "cute" or "expressive eyes" make image models drift to Pixar-style cartoons, and words like "realistic" alone make them drift to photos, so the description names both looks to avoid:

> 2019-era late-generation console-game real-time render that clearly looks computer-generated, like stock 3D human models in a game engine: realistic adult proportions and normal-sized eyes, game-character faces with a little more detail than a 2018 game (soft eye and lip shading, finer brow detail), soft subsurface skin shading with natural skin tones and only faint pores, fine strand-like video-game hair, plain everyday clothes with believable fabric folds, a visible cloth weave and stitching, higher-resolution textures with subtle surface detail and slight wear, soft real-time global illumination with gentle soft shadows and ambient occlusion, warm natural light with volumetric light rays, soft volumetric clouds and a light haze, gentle bloom, moderate contrast, soft depth of field on distant backgrounds. Not photorealistic, not a photograph, not cinematic film lighting, not a 2020s ray-traced look, not a cartoon, not Pixar or Disney style, no oversized eyes or heads, not anime. Palette: rich natural colours that suit the story's own setting (warm ochres, deep blues, greens, brick reds), never an all-white scene, one story object in a contrasting colour. Camera: close-ups and medium shots at eye level, wide establishing shots to set the place

**Making the look.** Make each scene flat first (simple low-poly game assets in plain colours), then upgrade only the render quality with a minimal-change edit ("keep the same composition, faces and layout; upgrade only the render quality to a 2019 late-generation console-game look"; if one step leaves it too flat, upgrade to a 2018 look first, then one step further to 2019). Anchor every later image on an upgraded frame of the same Short, not on an older flatter style frame, which pulls results back to a flat 2017 look. Period and fable stories get their own period settings, never a modern kitchen or an all-white room.

**Shot types that define the look:**
- wide establishing → medium → macro close-up of hands or the object;
- x-ray or cutaway views of insides;
- a top-down tabletop view;
- a POV from inside an object;
- a reaction close-up for the ending.

**Consistency:**
- Make one style frame and reuse it for every image of every video.
- Make every reference by **editing the style frame with the smallest possible change**: swap only the subject, and keep the camera, light, colour cast and detail level.
- Every character prompt carries the anti-cartoon clause: "normal-sized eyes, simple features, calm natural expression; not a cartoon, not Pixar, no exaggerated expressions."
- References sit on a **plain, softly blurred coloured backdrop, never a white or grey studio**; those pull image models toward stock photos.
- Every Short gets **new characters, sets and props** designed from its own script, always in the locked house style. Reuse a character only when the user asks for a recurring one.
- Make each character, set and prop as a reference image before any shot.
- Build every shot's keyframe from those references (`shorts-assets`).

- **One picture per caption phrase** (2–4 words). Cut about every **1–1.5 s**.
- **Open each new scene** with one wide establishing shot, then go close.
- **Characters:** stock-3D people with realistic proportions, normal-sized eyes and simple, slightly blank faces (see the anti-cartoon clause above). Keep backgrounds simple.
- **Lighting and lenses:** the style frame's flat soft light, shallow depth of field and macro close-ups of hands and objects (a "tabletop" feel).
- **Colour:**
  - Use cool or teal-grey surroundings and give the **story object one warm accent colour** (orange, red or gold), so the eye always finds it.
  - Keep a fixed overlay colour code: **green** = works or safe, **red** = fails or danger, **yellow** = look here, **cyan** = movement arrows.
- **Overlays that explain:**
  - glows and outlines on the key object;
  - measurement lines ("3 in / 6 in", "0.25 mm", "20 ft");
  - x-ray or cutaway views;
  - thought bubbles for temptation or imagination;
  - labels on props ("BASIC" and "SPECIAL" cans) so the story reads with the sound off.
- **Brand inside the world:** every Short shows the channel name, spelled exactly, on an in-world object or clothing item chosen to fit that story (a T-shirt, cap, mug, box, bag, poster, sign, badge, newspaper, truck…), never a corner watermark. It appears in at least 2 shots: one in the first third, and one clear close-up or the ending shot. Seen in 12 of 20.
- **Captions:** burned in, 2–3 words at a time, white bold sans-serif with a dark outline or soft shadow, centred just below the middle of the frame.

## 6. Audio

- **Voice:** one narrator throughout, in a calm storytelling voice.
- **Music:** one continuous track from 0:00, matched to the mood (quirky for comedy, a tense pulse for danger, light for wonder). Duck it under the voice.
- **Sound effects** on physical actions: thuds, cracks, pops, whooshes on graphics, laughs.
- **Optional:** drop the music for 2–4 s right before the reveal, then bring it back.
- **Keep the mix simple** (voice + music + effects) so the video can be auto-dubbed into other languages. All 20 batch Shorts carried 20–21 caption languages.

## 7. Ending: on a picture

Finish on one of these:
- a **reaction** face (pride, tears, amazement);
- a **punchline** (a predator appears, the bagel is impossible to eat);
- a **twist zoom-out**;
- a **payoff shot** (the 10th coin fits);
- a **loop** back to the opening shot.

Never end on a vague summary sentence ("one day this will help…"); the weakest Short in the batch did. No "subscribe" ask.

## 8. Checklist before production

- [ ] Title states the premise, 3–8 words, one emoji
- [ ] First line is mid-action and states the goal within 3 s; the first seconds are real motion
- [ ] There's a character with something at stake
- [ ] Word count fits the length (≈170 wpm)
- [ ] There's a reveal or payoff after the midpoint
- [ ] It ends on a picture
- [ ] Every key fact has two sources
- [ ] It's original: an existing Short doesn't already tell this story with this angle
- [ ] Light or family-safe tone, unless the channel profile says otherwise
