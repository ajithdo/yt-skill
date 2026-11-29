#!/usr/bin/env python3
"""Build one labelled contact sheet per Short so all its frames can be viewed in a single image.

Reads <dir>/<video-id>/frames-report.md (written by watch_batch.py), takes the frames of the
latest watch-* run, and writes <dir>/<video-id>/contact-sheet.jpg. Each tile is numbered and
stamped with its timestamp. Requires Pillow (pip install pillow).
"""
import argparse
import math
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit('Pillow is missing: run  python -m pip install pillow')

FRAME_RE = re.compile(r'frame_(\d+)\.jpg` \(t=(\d\d:\d\d(?::\d\d)?)')
TITLE_RE = re.compile(r'\*\*Title:\*\* (.+)')
DUR_RE = re.compile(r'\*\*Duration:\*\* \S+ \(([\d.]+)s\)')


def load_font(size):
    for name in ('DejaVuSans-Bold.ttf', 'arialbd.ttf', 'Arial Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
                 'C:/Windows/Fonts/arialbd.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def build(folder, tile_width, font, small):
    report = folder / 'frames-report.md'
    if not report.is_file():
        return None, 'no frames-report.md'
    text = report.read_text(encoding='utf-8-sig', errors='replace')
    runs = sorted((p for p in folder.glob('watch-*') if (p / 'frames').is_dir()), key=lambda p: p.stat().st_mtime)
    if not runs:
        return None, 'no frames folder'
    frames_dir = runs[-1] / 'frames'
    items = [(frames_dir / f'frame_{n}.jpg', t) for n, t in FRAME_RE.findall(text)]
    items = [(p, t) for p, t in items if p.is_file()]
    if not items:  # report from another run: fall back to whatever frames exist, without timestamps
        items = [(p, '') for p in sorted(frames_dir.glob('frame_*.jpg'))]
    if not items:
        return None, 'no frame images'
    title = (TITLE_RE.search(text).group(1).strip() if TITLE_RE.search(text) else folder.name)
    dur = (DUR_RE.search(text).group(1) + 's') if DUR_RE.search(text) else ''
    first = Image.open(items[0][0])
    tile_h = int(first.size[1] * tile_width / first.size[0])
    cols = 8 if len(items) <= 40 else 10
    rows = math.ceil(len(items) / cols)
    sheet = Image.new('RGB', (cols * tile_width, rows * tile_h + 40), 'white')
    ImageDraw.Draw(sheet).text((8, 10), f'{folder.name} | {title} | {dur} | {len(items)} frames', fill='black', font=font)
    for i, (path, t) in enumerate(items):
        tile = Image.open(path).convert('RGB').resize((tile_width, tile_h))
        d = ImageDraw.Draw(tile)
        label = f'{i + 1} {t}'.strip()
        d.rectangle([0, 0, 12 + 11 * len(label), 24], fill='black')
        d.text((4, 2), label, fill='yellow', font=small)
        sheet.paste(tile, ((i % cols) * tile_width, 40 + (i // cols) * tile_h))
    out = folder / 'contact-sheet.jpg'
    sheet.save(out, quality=85)
    return out, f'{len(items)} frames, {sheet.size[0]}x{sheet.size[1]}'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dir', default='research/video-analysis', help='folder holding one sub-folder per video')
    ap.add_argument('ids', nargs='*', help='video IDs (default: every sub-folder with a frames-report.md)')
    ap.add_argument('--tile-width', type=int, default=180)
    a = ap.parse_args()
    root = Path(a.dir)
    folders = [root / i for i in a.ids] if a.ids else sorted(p for p in root.iterdir() if (p / 'frames-report.md').is_file())
    font, small = load_font(20), load_font(18)
    for folder in folders:
        out, info = build(folder, a.tile_width, font, small)
        print(f'{folder.name}: {out if out else "skipped"} ({info})')


if __name__ == '__main__':
    main()
