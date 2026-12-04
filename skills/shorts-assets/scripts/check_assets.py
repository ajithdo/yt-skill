#!/usr/bin/env python3
"""Check a Short's asset plan before and during generation, and write asset-status.md.

Checks assets.csv, shots.csv and clips.csv together:
  - every ID is unique, has the right prefix (STYLE_, CHAR_, SET_, PROP_) and a usable description;
  - every shot has a keyframe or an asset, and its refs exist in assets.csv;
  - every clip uses a known Flow model and length, starts from a real keyframe, and covers the
    shots that use it (one 8 s clip can feed several shots through clip_start offsets);
  - which reference images, keyframes and clips are still missing;
  - video credits against the budget in channel-profile.md ("Flow credits per Short: 60").
Exit code 1 means there are errors to fix; warnings alone exit 0.

Usage: python check_assets.py production/001-slug [--ultra] [--budget 60] [--wpm 170]
"""
import argparse
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assetlib import (IMAGE_EXT, KINDS, MODELS, VIDEO_EXT, clip_offsets, credits, exists, load,  # noqa: E402
                      profile_number, read_profile, shot_durations, split_ids)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('--ultra', action='store_true')
    ap.add_argument('--budget', type=float, help='video credits allowed for this Short (default: from the profile)')
    ap.add_argument('--wpm', type=float, default=170.0, help='speaking speed used to estimate shot lengths')
    ap.add_argument('--today', help='YYYY-MM-DD, for model retirement checks (default: today)')
    a = ap.parse_args()

    folder, assets, shots, clips = load(a.folder)
    errors, warns = [], []
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    if not shots:
        sys.exit(f'No shots.csv in {folder}.')

    # assets.csv
    by_id = {}
    for x in assets:
        i, k = x.get('id', ''), x.get('kind', '').lower()
        if not i:
            errors.append('assets.csv: a row has no id.')
            continue
        if i in by_id:
            errors.append(f'assets.csv: duplicate id {i}.')
        by_id[i] = x
        if k not in KINDS:
            errors.append(f'{i}: kind "{k}" must be one of {", ".join(KINDS)}.')
        elif not i.startswith(KINDS[k]):
            warns.append(f'{i}: a {k} id should start with {KINDS[k]}.')
        words = len(re.findall(r'\w+', x.get('description', '')))
        if not words:
            errors.append(f'{i}: no description. It is pasted into every prompt, so it must be written.')
        elif k == 'character' and words < 25:
            warns.append(f'{i}: description is {words} words. Characters stay consistent with 25-60 words '
                         '(age, build, face, hair, skin, clothes with colours, one distinguishing detail).')
        if not x.get('file'):
            errors.append(f'{i}: no file name (for example refs/{i}.png).')
        if k == 'character' and not x.get('file2'):
            warns.append(f'{i}: no file2. A second image (face close-up) makes Flow characters far more stable.')
    styles = [x for x in assets if x.get('kind') == 'style']
    if not assets:
        errors.append('No assets.csv: list the style frame, characters, sets and props first.')
    elif len(styles) != 1:
        warns.append(f'Expected exactly one STYLE_ row, found {len(styles)}.')

    # shots.csv
    durations = shot_durations(folder, shots, a.wpm)
    video_shots, used_ids = {}, set()
    for s in shots:
        n = s.get('shot', '?')
        if not s.get('keyframe') and not s.get('asset'):
            errors.append(f'Shot {n}: needs a keyframe (assets/kfNN.png) or an asset.')
        ids = split_ids(s.get('refs'))
        used_ids.update(ids)
        for i in ids:
            if i not in by_id:
                errors.append(f'Shot {n}: unknown ref {i}.')
        if len([i for i in ids if not i.startswith('STYLE_')]) > 6:
            warns.append(f'Shot {n}: {len(ids)} refs. Image models keep 6 references sharp at most; split the shot.')
        if s.get('keyframe') and Path(s['keyframe']).suffix.lower() not in IMAGE_EXT:
            errors.append(f'Shot {n}: keyframe {s["keyframe"]} should be an image (.png/.jpg).')
        asset = s.get('asset', '')
        if asset and Path(asset).suffix.lower() in VIDEO_EXT:
            video_shots[n] = asset
        cs = s.get('clip_start', '')
        if cs:
            try:
                float(cs)
            except ValueError:
                errors.append(f'Shot {n}: clip_start "{cs}" is not a number of seconds.')
                s['clip_start'] = ''
    brand = [i for i in by_id if i.upper().startswith('PROP_BRAND')]
    brand_shots = [k for k, s in enumerate(shots) if any(i in brand for i in split_ids(s.get('refs')))]
    if not brand:
        warns.append('No brand prop. Add a PROP_brand_… row (an object or clothing item that fits this story, printed '
                     'with the channel name in quotes) and put it in at least 2 shots.')
    elif not brand_shots:
        warns.append(f'The brand prop ({", ".join(brand)}) is not in any shot. Add it to at least 2 shots\' refs: '
                     'one in the first third, one close-up or the ending shot.')
    else:
        if len(brand_shots) < 2:
            warns.append(f'The brand prop ({", ".join(brand)}) is in only 1 shot. Use it in at least 2: one in the '
                         'first third, one close-up or the ending shot.')
        if shots and min(brand_shots) >= max(1, len(shots) // 3):
            warns.append(f'The brand prop ({", ".join(brand)}) first appears after the first third of the shots. '
                         'Show it once early.')
    unused = [i for i in by_id if i not in used_ids and not i.startswith('STYLE_')]
    if unused:
        warns.append(f'Not used by any shot (skip making them?): {", ".join(unused)}.')

    # clips.csv
    total = 0
    clip_by_file = {}
    keyframes = {s.get('keyframe') for s in shots if s.get('keyframe')}
    for c in clips:
        cid = c.get('clip', '?')
        model, secs = c.get('model') or 'veo-3.1-lite', c.get('seconds') or '8'
        m = MODELS.get(model)
        if not m:
            errors.append(f'Clip {cid}: unknown model {model}. Use one of {", ".join(MODELS)}.')
            continue
        try:
            secs_i = int(float(secs))
        except ValueError:
            errors.append(f'Clip {cid}: seconds "{secs}" is not a number.')
            continue
        if secs_i not in m['seconds']:
            errors.append(f'Clip {cid}: {m["label"]} makes {sorted(m["seconds"])} s clips, not {secs_i} s.')
        if m.get('retires') and today >= dt.date.fromisoformat(m['retires']):
            errors.append(f'Clip {cid}: {m["label"]} was retired on {m["retires"]}. Use veo-3.1-lite or omni-flash-1.2.')
        elif m.get('retires'):
            warns.append(f'Clip {cid}: {m["label"]} retires on {m["retires"]}.')
        if not c.get('first_frame') and 'ingredients_seconds' in m and secs_i not in m['ingredients_seconds']:
            errors.append(f'Clip {cid}: without a start frame this is an Ingredients clip, which {m["label"]} '
                          f'only makes at {sorted(m["ingredients_seconds"])} s.')
        ff = c.get('first_frame')
        raw_ff = ff.replace('/clean/', '/') if ff else ff
        if ff and ff != raw_ff and raw_ff in keyframes:      # the cleaned copy of a keyframe
            if exists(folder, raw_ff) and not exists(folder, ff):
                warns.append(f'Clip {cid}: start frame {ff} is not made yet: clean the keyframes first '
                             '(shorts-produce/scripts/clean_marks.py --folder).')
        elif ff and ff not in keyframes and not exists(folder, ff):
            warns.append(f'Clip {cid}: start frame {ff} is not a shot keyframe and does not exist yet.')
        for i in split_ids(c.get('refs')):
            if i not in by_id:
                errors.append(f'Clip {cid}: unknown ref {i}.')
        cost = credits(model, secs_i, a.ultra)
        total += cost
        f = c.get('file', '')
        if not f:
            errors.append(f'Clip {cid}: no file name.')
        clip_by_file[f] = (c, secs_i)
        for n in split_ids(c.get('shots')):
            s = next((x for x in shots if x.get('shot') == n), None)
            if not s:
                errors.append(f'Clip {cid}: shot {n} does not exist.')
            elif s.get('asset') != f:
                warns.append(f'Clip {cid}: lists shot {n}, but that shot\'s asset is "{s.get("asset")}" not "{f}".')
    for n, f in video_shots.items():
        if f not in clip_by_file and not exists(folder, f):
            warns.append(f'Shot {n}: plays {f}, which is not in clips.csv and does not exist.')

    # coverage of each clip by its shots
    offsets = clip_offsets(shots, durations, video_shots)
    coverage = {}
    for n, f in video_shots.items():
        if f in clip_by_file:
            c, secs_i = clip_by_file[f]
            st, du = offsets[n], durations.get(n, 0)
            coverage.setdefault(f, []).append((n, st, du))
            if st + du > secs_i + 0.15:
                warns.append(f'Shot {n}: uses {f} from {st:.1f} to {st + du:.1f} s but the clip is {secs_i} s; '
                             f'the last frame will freeze. Lower clip_start or use a longer clip.')

    # budget
    budget = a.budget if a.budget is not None else profile_number(read_profile(folder), 'credits per Short')
    if budget is not None and total > budget:
        warns.append(f'Video credits {total} exceed the budget of {budget:g}. Turn some clips into stills, '
                     'reuse one clip for more shots, or use omni-flash-1.2-360p for simple motion.')

    # status
    missing_refs = [(x['id'], k) for x in assets for k in ('file', 'file2') if x.get(k) and not exists(folder, x[k])]
    missing_kf = [s for s in shots if s.get('keyframe') and not exists(folder, s['keyframe'])]
    missing_clips = [c for c in clips if c.get('file') and not exists(folder, c['file'])]
    ready = [s for s in shots if exists(folder, s.get('asset')) or exists(folder, s.get('keyframe'))]

    kinds = ', '.join(f'{sum(1 for x in assets if x.get("kind") == k)} {k}' for k in KINDS)
    L = [f'# Asset status: {folder.name}', '', f'Checked {dt.datetime.now():%Y-%m-%d %H:%M}.', '',
         f'- Assets: {len(assets)} ({kinds})',
         f'- Reference images missing: {len(missing_refs)}',
         f'- Keyframes missing: {len(missing_kf)} of {sum(1 for s in shots if s.get("keyframe"))}',
         f'- Clips missing: {len(missing_clips)} of {len(clips)} · video credits {total}'
         + (f' / budget {budget:g}' if budget is not None else ''),
         f'- Shots with a real picture: {len(ready)} of {len(shots)}', '']
    if errors:
        L += ['## Errors (fix these)', ''] + [f'- {e}' for e in errors] + ['']
    if warns:
        L += ['## Warnings', ''] + [f'- {w}' for w in warns] + ['']
    if missing_refs:
        L += ['## To make: references', ''] + [f'- {i} ({k})' for i, k in missing_refs] + ['']
    if missing_kf:
        L += ['## To make: keyframes', ''] + [f'- shot {s["shot"]} → {s["keyframe"]}' for s in missing_kf] + ['']
    if missing_clips:
        L += ['## To make: clips', ''] + [f'- clip {c["clip"]} → {c["file"]}' for c in missing_clips] + ['']
    if coverage:
        L += ['## Clip use', '']
        for f, uses in coverage.items():
            L.append(f'- {f}: ' + ', '.join(f'shot {n} {st:.1f}-{st + du:.1f}s' for n, st, du in uses))
        L.append('')
    (folder / 'asset-status.md').write_text('\n'.join(L), encoding='utf-8')
    print('\n'.join(L))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
