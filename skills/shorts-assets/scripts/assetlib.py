"""Shared helpers for the shorts-assets scripts: reading the production CSVs, paths and Flow costs.

Files in production/<slug>/ (paths inside them are relative to that folder):
  assets.csv  id,kind,name,description,file,file2,status,notes
              kind = style | character | set | prop.  IDs start with STYLE_, CHAR_, SET_ or PROP_.
              description is the locked text that is pasted verbatim into every prompt.
  shots.csv   shot,narration,asset,motion,start,end,notes,camera,overlay,refs,keyframe,clip_start
              refs = asset IDs separated by ';'.  keyframe = the still for this shot.
              asset = a video clip (or any file) that replaces the keyframe when it exists.
  clips.csv   clip,file,model,seconds,first_frame,last_frame,refs,prompt,shots
              One row per video generation in Flow.  shots = shot numbers separated by ';'.
"""
import csv
import re
import sys
from pathlib import Path

# Windows consoles and pipes often default to a legacy code page; never crash on arrows or accents.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass

KINDS = {'style': 'STYLE_', 'character': 'CHAR_', 'set': 'SET_', 'prop': 'PROP_'}
IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.webp', '.bmp'}
VIDEO_EXT = {'.mp4', '.mov', '.webm', '.mkv', '.m4v'}

# Google Flow credits per generation, from the Flow help page "Manage your Google Flow credits"
# (support.google.com/flow/answer/16526234), read 29 Nov 2026. Flow shows the live cost before
# you click Generate; trust that over this table.
MODELS = {
    'veo-3.1-lite': {'seconds': {4, 6, 8}, 'flat': 10, 'ultra_flat': 5,
                     'label': 'Veo 3.1 Lite (720p)', 'ingredients_seconds': {8}},
    'veo-3.1-fast': {'seconds': {4, 6, 8}, 'flat': 20, 'ultra_flat': 10,
                     'label': 'Veo 3.1 Fast', 'retires': '2026-12-05', 'ingredients_seconds': {8}},
    'omni-flash-1.2-720p': {'seconds': set(range(3, 16)), 'per_s': 3, 'per_s_over_10': 6,
                            'label': 'Omni Flash 1.2 (720p)'},
    'omni-flash-1.2-360p': {'seconds': set(range(3, 16)), 'per_s': 1, 'per_s_over_10': 2,
                            'label': 'Omni Flash 1.2 (360p; 1080p upscale is free on paid plans up to 10 s)'},
}


def credits(model, seconds, ultra=False):
    m = MODELS.get(model)
    if not m:
        return None
    if 'flat' in m:
        return m['ultra_flat'] if ultra else m['flat']
    s = int(seconds)
    return m['per_s'] * min(s, 10) + m['per_s_over_10'] * max(0, s - 10)


def read_csv(path):
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as f:
        return [{(k or '').strip(): (v or '').strip() for k, v in row.items()} for row in csv.DictReader(f)]


def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def split_ids(cell):
    return [x.strip() for x in re.split(r'[;|]', cell or '') if x.strip()]


def load(folder):
    folder = Path(folder).resolve()
    assets = read_csv(folder / 'assets.csv')
    shots = read_csv(folder / 'shots.csv')
    clips = read_csv(folder / 'clips.csv')
    return folder, assets, shots, clips


def resolve(folder, rel):
    return (folder / rel).resolve() if rel else None


def exists(folder, rel):
    p = resolve(folder, rel)
    return bool(p and p.is_file())


def read_profile(folder):
    """Find channel-profile.md in the production folder's parents and return its text ('' if none)."""
    for parent in [folder, *folder.parents]:
        p = parent / 'channel-profile.md'
        if p.is_file():
            return p.read_text(encoding='utf-8', errors='replace')
    return ''


def profile_number(text, label):
    """Read a number from a profile line such as '- **Flow credits per Short:** 60'."""
    m = re.search(rf'{label}[^\n:]*:\**\s*~?(\d+(?:\.\d+)?)', text, re.I)
    return float(m.group(1)) if m else None


def clip_offsets(shots, durations, video_shots):
    """Start offset (s) into its video file for each shot that plays a clip.

    clip_start wins when filled in. When it is blank, a shot continues from where the previous
    use of the same file stopped (0 for the first use), so one 8 s clip can feed several shots,
    including shots that are not next to each other. assemble.py uses the same rule.
    """
    pos, out = {}, {}
    for s in shots:
        f = video_shots.get(s.get('shot'))
        if not f:
            continue
        cs = s.get('clip_start', '')
        start = float(cs) if cs else pos.get(f, 0.0)
        out[s['shot']] = start
        pos[f] = start + durations.get(s['shot'], 0.0)
    return out


def shot_durations(folder, shots, wpm=170.0):
    """Seconds per shot: from timeline.csv (written by assemble.py) when present, else estimated."""
    timeline = {r.get('shot'): r for r in read_csv(folder / 'timeline.csv')}
    out = {}
    for s in shots:
        t = timeline.get(s.get('shot'))
        if t and t.get('duration'):
            out[s['shot']] = float(t['duration'])
        else:
            n = len(re.findall(r'\S+', s.get('narration', '')))
            out[s['shot']] = max(0.8, n / (wpm / 60.0)) if n else 1.5
    return out
