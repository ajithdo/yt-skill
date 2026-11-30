#!/usr/bin/env python3
"""Write prompts.md for one Short: every reference image, keyframe and video clip, in order.

Every prompt is assembled from the locked descriptions in assets.csv, pasted word for word, so
the same character, set and prop are described identically in every image. That, plus the
reference images themselves, is what keeps the look consistent from shot to shot.

Order of work in prompts.md:
  1. Style frame      (STYLE_*)    one image that fixes the look for the whole channel
  2. References       (CHAR_*, SET_*, PROP_*)   characters, empty sets and props on plain backgrounds
  3. Keyframes        one still per shot, made from the references (shots.csv: keyframe, refs)
  4. Video clips      only the shots worth animating, from their keyframe (clips.csv)
Files that already exist are ticked, so you can rerun it any time to see what's left.

Usage: python make_prompts.py production/001-slug [--ultra] [--out prompts.md]
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assetlib import MODELS, credits, exists, load, profile_number, read_profile, split_ids  # noqa: E402

# A plain backdrop keeps references clean for Flow, but a white or grey photo-studio look pushes image models
# toward photographs, so references use the style frame's lighting on a plain, softly blurred coloured backdrop.
PLAIN = ('plain softly blurred coloured backdrop (teal-blue unless stated otherwise, never a white or grey studio), '
         'lit exactly like the style frame')
# References are made by editing the style frame, which keeps the locked house look better than a fresh render.
MATCH = ('Edit the first attached image (the style frame) with the smallest possible change: keep its 3D render '
         'quality, detail level, skin, hair, materials, light and colour cast exactly, and replace only the subject '
         'with what is described here.')
# Added to every prompt that shows a character: image models drift to Pixar-style faces without it.
ANTI_CARTOON = ('Normal-sized eyes, simple features, calm natural expression; not a cartoon, not Pixar or Disney '
                'style, no exaggerated expressions.')
# Added to every clip prompt: Veo likes to add glows and particles nobody asked for.
NO_FX = 'No glow, no fire, no sparkles, no particles, unless asked for above.'
FRAME = ('Vertical 9:16 frame. Keep the main action in the upper two-thirds and leave the area just below '
         'the centre free of important detail (captions go there).')
NO_TEXT = 'No captions, no subtitles, no watermark, no logos or text unless written in quotes above.'
OVERLAY_RULE = ('Draw overlays as clean flat graphics on top of the scene, using this colour code: '
                'green = works or safe, red = fails or danger, yellow = look here, cyan = movement arrows.')


def flow_name(a):
    """Name for the Flow character: the asset name without spaces (Flow mentions are @Name)."""
    return re.sub(r'[^A-Za-z0-9]', '', a.get('name') or a['id'].split('_', 1)[-1]) or a['id']


def box(done):
    return '[x]' if done else '[ ]'


def ref_prompts(a, style, has_style_ref=False):
    """(file key, title, prompt) for each image an asset needs."""
    d = a['description']
    s = f'{MATCH} {style}' if has_style_ref else style
    kind = a['kind']
    if kind == 'style':
        scene = a.get('notes') or 'a person at a table holding one warm-coloured object, in a simple room'
        return [('file', 'style frame', f'{d}. Style reference image showing {scene}. {FRAME} No text.')]
    if kind == 'character':
        return [
            ('file', 'full body, front',
             f'{s}. Full-body 3D character render for reference. {d}. Full body from head to shoes, standing straight, facing '
             f'the camera, relaxed neutral expression, arms slightly away from the body, no props, {PLAIN}. '
             f'{ANTI_CARTOON} Vertical 9:16. No text.'),
            ('file2', 'face close-up, three-quarter view',
             f'{s}. The same character as the reference image: {d}. Head-and-shoulders close-up, three-quarter '
             f'view, gentle natural expression, {PLAIN}. Keep the face, hair, skin tone and clothes exactly as '
             f'in the reference. {ANTI_CARTOON} Vertical 9:16. No text.'),
        ]
    if kind == 'set':
        out = [('file', 'empty set, wide',
                f'{s}. Empty set, no people and no animals: {d}. Wide establishing view at eye level, clean '
                f'composition with open space in the middle for characters. Vertical 9:16. No text.')]
        if a.get('file2'):
            out.append(('file2', 'same set, reverse angle',
                        f'{s}. The same set as the reference image, seen from the opposite side: {d}. No people. '
                        f'Same lighting, colours and props. Vertical 9:16. No text.'))
        return out
    return [('file', 'prop on plain background',
             f'{s}. 3D render of a single prop for reference, in the same render style: {d}. One object, centred, three-quarter view, no hands, {PLAIN}. '
             f'Vertical 9:16. Any label text exactly as written in quotes; otherwise no text.')]


def describe_refs(ids, by_id):
    chars, sets, props = [], [], []
    for i in ids:
        a = by_id.get(i)
        if not a:
            continue
        line = f"{a.get('name') or i}: {a['description']}"
        {'character': chars, 'set': sets, 'prop': props}.get(a['kind'], []).append(line)
    parts = []
    if chars:
        parts.append('Characters: ' + ' | '.join(chars) + '.')
    if props:
        parts.append('Props: ' + ' | '.join(props) + '.')
    if sets:
        parts.append('Setting: ' + ' | '.join(sets) + '.')
    return ' '.join(parts)


def brand_line(ids, by_id):
    """Keyframes that show the brand prop: insist on exact, readable spelling."""
    for i in ids:
        if i.upper().startswith('PROP_BRAND') and i in by_id:
            words = re.findall(r'"([^"]+)"', by_id[i].get('description', ''))
            word = f'"{words[0]}"' if words else 'the channel name'
            return (f'The brand text {word} is printed exactly as spelled here, front-facing and fully readable, '
                    f'not covered by hair, hands or other objects.')
    return ''


def ref_files(ids, by_id, style_id):
    """Reference images to attach, best first: characters, props, sets, then the style frame."""
    order = {'character': 0, 'prop': 1, 'set': 2, 'style': 3}
    chosen = [by_id[i] for i in ids if i in by_id]
    if style_id and style_id not in ids:
        chosen.append(by_id[style_id])
    chosen.sort(key=lambda a: order.get(a['kind'], 9))
    files = []
    for a in chosen:
        files.append(f"`{a['file']}` ({a['id']})" if a.get('file') else a['id'])
        if a['kind'] == 'character' and a.get('file2'):
            files.append(f"`{a['file2']}`")
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--ultra', action='store_true', help='Google AI Ultra pricing (Veo clips at half cost)')
    ap.add_argument('--out', default='prompts.md')
    a = ap.parse_args()

    folder, assets, shots, clips = load(a.folder)
    if not assets:
        sys.exit(f'No assets.csv in {folder}. Write it first (see the shorts-assets SKILL.md).')
    by_id = {x['id']: x for x in assets}
    styles = [x for x in assets if x['kind'] == 'style']
    style = styles[0] if styles else None
    style_text = style['description'].strip().rstrip('.') if style else ''
    style_id = style['id'] if style else None
    # 'Palette: ...' at the end of the style text applies to scenes only, not to plain-background references
    render_text = re.split(r'\bpalette\s*:', style_text, flags=re.I)[0].strip().rstrip('.;,')

    title = folder.name
    script = folder / 'script.md'
    if script.is_file():
        first = script.read_text(encoding='utf-8', errors='replace').splitlines()[:1]
        if first and first[0].startswith('#'):
            title = first[0].lstrip('# ').strip()

    L = [f'# Visual prompts: {title}', '',
         'Generated by `make_prompts.py` from `assets.csv`, `shots.csv` and `clips.csv`. Edit those files, '
         'not this one, then rerun it. `[x]` = the file already exists.', '',
         '**How to use in Google Flow:** one Flow project for the whole channel, so characters can be reused. '
         'Choose **9:16** and **1 output** per prompt. Images: pick the image model (Nano Banana Pro for '
         'keyframes), attach the listed reference images (or type `@` + the character name), paste the prompt. '
         'Download each result and save it under the exact file name shown, or drop the downloads into '
         '`inbox/` and ask Claude to file them.', '']

    # 1-2. references
    todo_refs = 0
    L += ['## 1. Style frame and references (make these first)', '']
    for x in sorted(assets, key=lambda r: list(('style', 'character', 'set', 'prop')).index(r['kind'])
                    if r['kind'] in ('style', 'character', 'set', 'prop') else 9):
        for key, what, prompt in ref_prompts(x, render_text, bool(style and style.get('file'))):
            rel = x.get(key) or f'refs/{x["id"]}{"_2" if key == "file2" else ""}.png'
            done = exists(folder, rel)
            todo_refs += not done
            attach = ''
            if x['kind'] != 'style' and style and style.get('file'):
                attach = f"Attach: `{style['file']}` (style)"
                if key == 'file2' and x.get('file'):
                    attach += f", `{x['file']}` (this {x['kind']})"
                attach += '. '
            L += [f"### {box(done)} {x['id']}: {x.get('name', '')} ({what}) → `{rel}`", '',
                  attach + 'Prompt:', '', '```text', prompt, '```', '']
        if x['kind'] == 'character':
            L += [f"Then in Flow: **Characters → new character**, upload `{x.get('file') or ''}`"
                  f"{' and `' + x['file2'] + '`' if x.get('file2') else ''}, name it "
                  f"**{flow_name(x)}**. Use `@{flow_name(x)}` in later prompts.", '']

    # 3. keyframes
    L += ['## 2. Keyframes (one still per shot, from the references)', '',
          'Check the reference board first (`boards.py <folder> refs`). Make keyframes only from approved '
          'references.', '']
    todo_kf = 0
    for s in shots:
        kf = s.get('keyframe')
        if not kf:
            continue
        done = exists(folder, kf)
        todo_kf += not done
        ids = split_ids(s.get('refs'))
        unknown = [i for i in ids if i not in by_id]
        files = ref_files([i for i in ids if i in by_id], by_id, style_id)
        tags = [f"@{flow_name(by_id[i])}" for i in ids if i in by_id and by_id[i]['kind'] == 'character']
        overlay = s.get('overlay', '')
        has_char = any(by_id[i]['kind'] == 'character' for i in ids if i in by_id)
        prompt = ' '.join(p for p in [
            f"{s.get('camera') or 'Medium shot'}: {s.get('notes') or ''}".strip().rstrip('.') + '.',
            describe_refs(ids, by_id),
            brand_line(ids, by_id),
            (f'Overlay: {overlay}. {OVERLAY_RULE}' if overlay else ''),
            (f'Style: {style_text}.' if style_text else ''),
            (ANTI_CARTOON if has_char else ''),
            FRAME,
            'Match the reference images exactly: same faces, hair, bodies, clothes, colours and set.',
            NO_TEXT,
        ] if p)
        L += [f"### {box(done)} Shot {s.get('shot')} → `{kf}`", '',
              f"Narration: \"{s.get('narration') or '(silent hold)'}\"", '',
              'Attach: ' + (', '.join(files) if files else '(no references)') +
              (f" (or type {' '.join(tags)} for the Flow character)" if tags else '') +
              (f"  ⚠ unknown IDs: {', '.join(unknown)}" if unknown else ''), '',
              '```text', prompt, '```', '']

    # 4. clips
    total = 0
    L += ['## 3. Video clips (spend credits only after the keyframe board is approved)', '']
    if not clips:
        L += ['No `clips.csv`: every shot is a still with a gentle zoom or pan. That costs no video credits.', '']
    for c in clips:
        model = c.get('model') or 'veo-3.1-lite'
        secs = c.get('seconds') or '8'
        cost = credits(model, secs, a.ultra)
        total += cost or 0
        m = MODELS.get(model, {})
        done = exists(folder, c.get('file'))
        used = ', '.join(split_ids(c.get('shots'))) or '?'
        if c.get('first_frame'):
            mode = f"**Frames**: start frame `{c['first_frame']}`" + (
                f", end frame `{c['last_frame']}`" if c.get('last_frame') else '')
        else:
            ing = ref_files(split_ids(c.get('refs')), by_id, None)
            mode = '**Ingredients**: ' + ', '.join(ing[:3]) + (
                f" (Flow takes about 3 reference images per video; left out: {', '.join(ing[3:])})" if len(ing) > 3 else '')
        chars = [by_id[i].get('name') or i for i in split_ids(c.get('refs')) if i in by_id
                 and by_id[i]['kind'] == 'character']
        keep = f"Keep {', '.join(chars)} exactly as in the reference. " if chars else 'Keep everything exactly as in the start frame. '
        prompt = (f"{c.get('prompt', '').rstrip('.')}. {keep}Smooth, natural motion. No one speaks, no dialogue, "
                  f"no music. No text, no captions. {NO_FX}" + (f' {ANTI_CARTOON}' if chars else '') +
                  (f' Style: {style_text}.' if style_text else ''))
        warn = f"  ⚠ {m['label']} retires {m['retires']}" if m.get('retires') else ''
        L += [f"### {box(done)} Clip {c.get('clip')} → `{c.get('file')}` · {m.get('label', model)} · {secs} s · "
              f"{cost if cost is not None else '?'} credits · used by shots {used}{warn}", '',
              f"Flow: Video → {mode} → 9:16 → {secs} s → 1 output.", '',
              '```text', prompt, '```', '']

    budget = profile_number(read_profile(folder), 'credits per Short')
    L += ['## Budget', '',
          f'- Video credits for this Short: **{total}**' + (f' (profile budget: {budget:g})' if budget else ''),
          '- Image generations: check the cost Flow shows before you click (the Flow credits page lists no image '
          'cost at the time of writing).',
          f'- Still to make: {todo_refs} reference image(s), {todo_kf} keyframe(s), '
          f'{sum(1 for c in clips if not exists(folder, c.get("file")))} clip(s).', '']

    (folder / a.out).write_text('\n'.join(L), encoding='utf-8')
    print(f'Wrote {folder / a.out}: {len(assets)} assets, {sum(1 for s in shots if s.get("keyframe"))} keyframes, '
          f'{len(clips)} clips, {total} video credits. To make: {todo_refs} refs, {todo_kf} keyframes.')


if __name__ == '__main__':
    main()
