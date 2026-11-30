# Google Flow: what matters for this pipeline

Checked on 29 November 2026 against Google's Flow help pages. Flow changes often, so the cost Flow shows before you click Generate is the one that counts. Update this file and `MODELS` in `scripts/assetlib.py` when Flow changes.

Sources:
- Credits: https://support.google.com/flow/answer/16526234
- Models: https://support.google.com/flow/answer/16352836
- Creating videos (frames, ingredients, `@` characters): https://support.google.com/flow/answer/16353334
- Characters: https://support.google.com/labs/answer/16935308

## Credits

| Plan | Credits |
|---|---|
| No subscription | 50 a day |
| Google AI Plus | 50 a day + 200 a month |
| Google AI Pro | 50 a day + 1,000 a month |
| Google AI Ultra | 50 a day + 10,000 or 25,000 a month |

- **Rollover:** unused daily and monthly credits do not roll over.
- **Per generation:** credits are charged per generation, not per request. Set outputs to **1**.
- **Images:** the credits page lists no cost for image generation. Check the number Flow shows. Through gflow, images cost no credits (observed November 2026); Nano Banana Pro stops after roughly 70 images a day.

## Video models

| Model | Credits (non-Ultra) | Lengths | Inputs | Notes |
|---|---|---|---|---|
| **Veo 3.1 Lite** (default here) | 10 per clip (Ultra: 5) | 4, 6 or 8 s, 720p | Text, first frame, first + last frame, ingredients (8 s only) | Best value for 8 s clips |
| **Omni Flash 1.2**, 720p | 3 per second up to 10 s, 6 per second for 11–15 s | 3–10 s (paid plans: up to 15 s) | Text, frames, ingredients, video editing | Extending clips needs a paid plan |
| **Omni Flash 1.2**, 360p | 1 per second up to 10 s, 2 per second for 11–15 s | Same | Same | Upscaling to 1080p is free on paid plans for clips up to 10 s. Good for simple motion |
| Veo 3.1 Fast / Quality, Omni Flash 1.1 | 20 / 100 / varies | | | **Retire 5 December 2026**. Don't plan new clips with them |

Image models in Flow: Nano Banana Pro (fine control; use it for references and keyframes), Nano Banana 2.1 (fast standard) and Nano Banana 2 Lite (the free default). Default: Nano Banana Pro; fall back to Nano Banana 2.1 only when Pro has hit its daily limit.

## Features this pipeline uses

- **Frames:** Video → Frames, then add a start frame and optionally an end frame. Animating our own keyframe keeps the look closest to the approved still. This is the default for clips.
- **Ingredients:** Video → Ingredients, then add reference images. Use it when a clip has no keyframe. Use clean references on a plain background, as Flow's own tips recommend. About 3 images per video is the practical limit for Veo, so `make_prompts.py` lists at most 3.
- **Characters:** in a project, click Characters on the left, upload or generate **1–2 images**, give it a name (and optionally a voice), then type `@Name` in prompts.
  - Characters are created inside a project, so keep **one Flow project for the channel**.
  - Use the full-body front image plus the face close-up.
- **Image editing:** Nano Banana can edit an image you give it ("same image, but …"). Fixing one detail this way keeps everything else the same, unlike re-rolling.
- **Aspect ratio:** choose 9:16 (portrait) for every image and clip, so nothing is cropped away later.
- **Audio:** Veo and Omni may generate sound. `assemble.py` drops clip audio, because the Short uses one narrator, one music bed and the effects you choose. Prompts still say "no one speaks" so characters don't move their lips.

## Typical Short

- **About 6–10 references,** made new for each Short (only the style frame and brand props come from `library/`).
- **About 20–30 keyframes,** one per shot.
- **4–6 Veo 3.1 Lite clips** of 8 s, each feeding 2–4 shots: 40–60 credits.
- **Monthly capacity on Pro:** 1,000 monthly credits plus up to 50 daily credits covers roughly 15–40 Shorts a month on video credits. Your time is the real limit.
