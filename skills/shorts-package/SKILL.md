---
name: shorts-package
description: Prepare a finished YouTube Short for upload - final title, description with sources, hashtags, pinned comment, custom cover, AI-content disclosure decision and a publishing checklist, and upload it as Unlisted when the user asks. Use when the user is about to upload a Short or asks for a title, description, hashtags or upload settings.
license: MIT
allowed-tools: Bash, Read, Write, Edit, WebSearch, WebFetch
metadata:
  version: "0.4.0"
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
4. **Custom cover:** make one for every Short with `SKILL_DIR/scripts/make_cover.py`.
   - **Picture:** that Short's main character in a big-emotion pose with its story object. Make it as a smallest-change Flow edit of a recent keyframe of that character (`shorts-assets`), then clean its corner mark with `shorts-produce/scripts/clean_marks.py`.
   - **Headline:** 2–4 words in the top quarter that add curiosity rather than repeating the title. Example from Short #001: "252 CARROTS LATER...". The script glows the story object (`--glow-hue`) and keeps the bottom quarter free, where the feed shows the title.
   - **Check it at feed size:** Read the `-feed.png` it writes. If the headline doesn't read at 180×320, shorten it.
   - **Save it** as `<exact title> - cover.jpg` in `production/<slug>/`, and copy it to the profile's **Covers folder** if there is one.
   - YouTube Studio accepts a custom Shorts thumbnail up to 2160×3840 (9:16) and under 50 MB (checked November 2026). Also name a fallback frame (timestamp from `timeline.csv`) that shows the story object and a face clearly, for the mobile app's frame picker.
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
   - [ ] Final video is named exactly as the title and copied to the profile's Final videos folder
   - [ ] Visible AI marks are cleaned, and the AI disclosure is Yes
   - [ ] Custom cover is made, checked at feed size and saved as `<title> - cover.jpg`

## Upload (only when the user asks)

Never upload unless the user asks for it in the current session. Then:
1. **Browser:** use a browser tool the user has signed in to YouTube themselves; never type a password. Open YouTube Studio and check that the URL shows the profile's **Channel ID** before doing anything.
2. **Files:** run `python "SKILL_DIR/scripts/upload_server.py" production/<slug>` in the background. In page JS, fetch the video from `http://127.0.0.1:8765/`, wrap it in a `File` named exactly as the title, and give it to Studio's upload input through a `DataTransfer` (see the script's docstring). The cover goes to the Thumbnail section's file input the same way.
3. **Details:**
   - Retype the exact title (Studio may take it from the file name and drop characters).
   - Paste the description with its sources.
   - Add the tags one at a time, pressing Enter after each.
   - Made for kids = **No**; altered or synthetic content = **Yes**; set the custom cover.
4. **Visibility: Unlisted.** Save, then confirm in the Content list that it shows Unlisted, and note the link in `package.md`.
5. Stop the server. Set `status=uploaded-unlisted` in `production/log.csv`.

## Rules

- Never invent sources. Copy them from `script.md`'s fact table.
- No misleading titles and no hashtag spam.
- Never post or pin comments, and never change visibility beyond what the user asked; those stay with the user.
