#!/usr/bin/env python3
"""Make review boards (contact sheets) so you and Claude can check consistency at a glance.

  refs       every reference image in assets.csv, labelled with its ID      → boards/refs-board.jpg
  keyframes  every shot in order: its clip frame, keyframe or a MISSING tile → boards/keyframes-1.jpg, -2…
  inbox      every image or video in inbox/, numbered                       → boards/inbox-board.jpg
             plus boards/inbox-index.csv (number,file), so files downloaded from Flow with random
             names can be identified by eye and renamed to the names the plan expects.

Images that are not 9:16 are flagged in red. Claude can open a board with its Read tool and compare
faces, clothes, colours and sets across all shots in one look.

Usage: python boards.py production/001-slug [refs|keyframes|inbox|all]
Requires Pillow; ffmpeg for video frames.
"""
import argparse
import csv
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assetlib import IMAGE_EXT, VIDEO_EXT, clip_offsets, load, resolve, shot_durations, split_ids  # noqa: E402

TW, TH, BAND, GAP = 216, 384, 92, 10
BG, MISSING, TEXT, DIM, WARN = (24, 28, 32), (60, 64, 70), (235, 235, 235), (150, 160, 170), (255, 90, 80)


def font(size):
    from PIL import ImageFont
    for name in ('arialbd.ttf', 'Arial Bold.ttf', 'DejaVuSans-Bold.ttf',
                 '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def video_frame(path, t, tmp):
    if not shutil.which('ffmpeg'):
        return None
    out = Path(tmp) / f'{path.stem}_{t:.2f}.png'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{max(0.0, t):.2f}', '-i', str(path), '-frames:v', '1',
                    str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out if out.is_file() else None


def tile(path, label, sub, tmp, t=None):
    """One labelled tile. path may be None (missing)."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (TW, TH + BAND), BG)
    d = ImageDraw.Draw(im)
    src = None
    if path and path.is_file():
        if path.suffix.lower() in VIDEO_EXT:
            src = video_frame(path, t or 0.5, tmp)
        elif path.suffix.lower() in IMAGE_EXT:
            src = path
    flag = ''
    if src:
        try:
            pic = Image.open(src).convert('RGB')
            ratio = pic.width / pic.height
            if abs(ratio - 9 / 16) > 0.03:
                flag = f'not 9:16 ({pic.width}x{pic.height})'
            pic.thumbnail((TW, TH))
            im.paste(pic, ((TW - pic.width) // 2, (TH - pic.height) // 2))
        except OSError:
            flag = 'unreadable'
    else:
        d.rectangle([0, 0, TW - 1, TH - 1], fill=MISSING)
        d.text((14, TH // 2 - 20), 'MISSING', fill=WARN, font=font(30))
    d.text((6, TH + 4), label[:26], fill=TEXT, font=font(17))
    y = TH + 26
    if flag:
        d.text((6, y), flag[:30], fill=WARN, font=font(14))
        y += 18
    for line in textwrap.wrap(sub or '', 30)[:3 if not flag else 2]:
        d.text((6, y), line, fill=DIM, font=font(14))
        y += 18
    return im


def sheet(tiles, cols, title, out):
    from PIL import Image, ImageDraw
    rows = (len(tiles) + cols - 1) // cols
    W = cols * TW + (cols + 1) * GAP
    H = 60 + rows * (TH + BAND + GAP) + GAP
    im = Image.new('RGB', (W, H), (12, 14, 16))
    ImageDraw.Draw(im).text((GAP, 16), title, fill=(255, 196, 0), font=font(26))
    for k, t in enumerate(tiles):
        r, c = divmod(k, cols)
        im.paste(t, (GAP + c * (TW + GAP), 60 + r * (TH + BAND + GAP)))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=88)
    return out


def refs_board(folder, assets, tmp):
    tiles = []
    for a in assets:
        for key, tag in (('file', ''), ('file2', ' (2)')):
            if a.get(key):
                tiles.append(tile(resolve(folder, a[key]), a['id'] + tag, a.get('name', ''), tmp))
    if not tiles:
        return []
    return [sheet(tiles, 5, f'{folder.name}: references ({len(tiles)} images)', folder / 'boards' / 'refs-board.jpg')]


def keyframe_boards(folder, shots, tmp, per_page=24):
    durations = shot_durations(folder, shots)
    video_shots = {s['shot']: s['asset'] for s in shots
                   if Path(s.get('asset', '')).suffix.lower() in VIDEO_EXT}
    offsets = clip_offsets(shots, durations, video_shots)
    tiles = []
    for s in shots:
        n = s.get('shot', '?')
        asset, kf = resolve(folder, s.get('asset')), resolve(folder, s.get('keyframe'))
        if asset and asset.is_file():
            t = offsets.get(n, 0.0) + durations.get(n, 1.0) / 2
            label = f'{n} · {asset.name}' + (f' @{offsets[n]:.1f}s' if n in offsets else '')
            path = asset
        elif kf and kf.is_file():
            t, label, path = None, f'{n} · {kf.name}', kf
        else:
            t, label, path = None, f'{n} · {(kf or asset).name if (kf or asset) else "no file"}', None
        refs = ', '.join(i.split('_', 1)[-1] for i in split_ids(s.get('refs')) if not i.startswith('STYLE_'))
        sub = (f'[{refs}] ' if refs else '') + (s.get('narration') or '(hold)')
        tiles.append(tile(path, label, sub, tmp, t))
    outs = []
    for p in range(0, len(tiles), per_page):
        k = p // per_page + 1
        outs.append(sheet(tiles[p:p + per_page], 6, f'{folder.name}: shots {p + 1}-{min(p + per_page, len(tiles))}',
                          folder / 'boards' / f'keyframes-{k}.jpg'))
    return outs


def inbox_board(folder, tmp):
    inbox = folder / 'inbox'
    files = sorted(p for p in inbox.glob('*') if p.suffix.lower() in IMAGE_EXT | VIDEO_EXT) if inbox.is_dir() else []
    if not files:
        print(f'No images or videos in {inbox}.')
        return []
    tiles = [tile(p, f'#{k}', p.name, tmp, 1.0) for k, p in enumerate(files, 1)]
    (folder / 'boards').mkdir(parents=True, exist_ok=True)
    with (folder / 'boards' / 'inbox-index.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['number', 'file'])
        w.writerows([k, p.name] for k, p in enumerate(files, 1))
    return [sheet(tiles, 5, f'{folder.name}: inbox ({len(files)} files)', folder / 'boards' / 'inbox-board.jpg')]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder')
    ap.add_argument('mode', nargs='?', default='all', choices=['refs', 'keyframes', 'inbox', 'all'])
    a = ap.parse_args()
    try:
        import PIL  # noqa: F401
    except ImportError:
        sys.exit('Pillow is missing: python -m pip install pillow')
    folder, assets, shots, _ = load(a.folder)
    tmp = tempfile.mkdtemp(prefix='boards-')
    try:
        outs = []
        if a.mode in ('refs', 'all'):
            outs += refs_board(folder, assets, tmp)
        if a.mode in ('keyframes', 'all') and shots:
            outs += keyframe_boards(folder, shots, tmp)
        if a.mode == 'inbox':
            outs += inbox_board(folder, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for o in outs:
        print('Wrote', o)


if __name__ == '__main__':
    main()
