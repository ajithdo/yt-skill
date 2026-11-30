#!/usr/bin/env python3
"""Custom cover (thumbnail) for a Short, 1080x1920.

The hero image is that Short's main character in a big-emotion pose with its story object, made
as a smallest-change Flow edit of a recent keyframe and cleaned with clean_marks.py. This script
adds a gentle grade, a glow on the story object and a 2-4 word headline in the top quarter, keeps
the bottom quarter free (the feed puts the title there), and writes a feed-size check.

  python make_cover.py --hero cover/hero_clean.png --line1 "252 CARROTS" --highlight 252 \
      --line2 "LATER..." --out "production/<slug>/<exact title> - cover.jpg"

  (Example values from Short #001; write each Short's own headline.)

--glow-hue  the story object's colour, used to find and glow it: orange (default), red, yellow,
            green, cyan, blue, purple, pink, or "none".
--line1     main headline line (white, with --highlight words in yellow).
--line2     optional second line (in the glow colour).
Writes the cover and <out>-feed.png (the cover at Shorts-feed size, 180x320, beside a 360x640
copy) to check that the headline still reads.

Needs: python -m pip install pillow numpy opencv-python-headless
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
YEL, WHT, INK = (255, 210, 31), (255, 255, 255), (18, 22, 36)
# OpenCV hue ranges (0-179) and a matching glow colour for each story-object colour
HUES = {'orange': ((3, 20), (255, 140, 30)), 'red': ((0, 6), (255, 64, 64)), 'yellow': ((20, 35), (255, 210, 31)),
        'green': ((36, 85), (59, 227, 106)), 'cyan': ((86, 100), (47, 224, 255)), 'blue': ((100, 128), (80, 150, 255)),
        'purple': ((129, 150), (190, 110, 255)), 'pink': ((151, 172), (255, 110, 190))}
HEAVY = ['C:/Windows/Fonts/ariblk.ttf', '/Library/Fonts/Arial Black.ttf',
         '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'DejaVuSans-Bold.ttf']
SHIFT = 110  # move the picture down to make room for the headline


def font(size):
    for p in HEAVY:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def base_image(path):
    src = Image.open(path).convert('RGB')
    im = src.resize((W, round(src.height * W / src.width)), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    top = cv2.GaussianBlur(np.repeat(a[:1], SHIFT, axis=0), (0, 0), 6)  # extend the top edge upwards
    a = np.concatenate([top, a], axis=0)
    if a.shape[0] < H:
        a = np.concatenate([a, np.repeat(a[-1:], H - a.shape[0], axis=0)], axis=0)
    a = a[:H]
    blend = np.linspace(0, 1, 40)[:, None, None]
    a[SHIFT:SHIFT + 40] = a[SHIFT:SHIFT + 40] * blend + top[-1:] * (1 - blend)
    return a


def object_mask(a, hue):
    if hue == 'none':
        return np.zeros(a.shape[:2], np.uint8)
    (h0, h1), _ = HUES[hue]
    hsv = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = ((h >= h0) & (h <= h1) & (s > 150) & (v > 90)).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] > 4000:
            keep[lab == i] = 255
    return keep


def grade(a, mask, glow_rgb):
    yy, xx = np.mgrid[0:H, 0:W]
    out = (a - 118) * 1.10 + 120  # gentle contrast lift; keeps the house look
    light = np.exp(-(((xx - 540) / 520) ** 2 + ((yy - 900) / 620) ** 2))
    out = out * (0.80 + 0.32 * light[..., None])  # soft key light on the subject
    mf = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 2)[..., None]
    g = np.array(glow_rgb, np.float32) / 255
    out = out * (1 - mf) + (out * (0.85 + 0.3 * g) + 10 * g) * mf  # richer story object
    vig = 1 - 0.38 * np.clip(((xx - 540) / 760) ** 2 + ((yy - 960) / 1150) ** 2, 0, 1)
    return np.clip(out * vig[..., None], 0, 255)


def glow(a, mask, glow_rgb):
    if not mask.any():
        return a
    m = mask.astype(np.float32) / 255
    halo = cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9), np.uint8)), (0, 0), 26)
    halo = np.clip(halo * 1.5 - m * 1.2, 0, 1)[..., None]
    warm = np.clip(np.array(glow_rgb, np.float32) * 0.6 + np.array([255, 220, 120]) * 0.4, 0, 255)
    a = a + halo * warm * 0.85
    edge = cv2.morphologyEx(mask, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8))
    edge = cv2.GaussianBlur(edge.astype(np.float32) / 255, (0, 0), 1.6)[..., None]
    a = a * (1 - edge * 0.6) + np.clip(warm + 30, 0, 255) * edge * 0.6
    return np.clip(a, 0, 255)


def text_sprite(text, size, fill, stroke=14):
    f = font(size)
    l, t, r, b = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), text, font=f, stroke_width=stroke)
    pad = 40
    w, h = r - l + pad * 2, b - t + pad * 2
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad - l + 8, pad - t + 12), text, font=f, fill=(0, 0, 0, 200), stroke_width=stroke,
                            stroke_fill=(0, 0, 0, 200))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(img).text((pad - l, pad - t), text, font=f, fill=fill + (255,), stroke_width=stroke,
                             stroke_fill=INK + (255,))
    return img


def rich_line(words, size, highlight):
    sprites = [text_sprite(w, size, YEL if w.upper() in highlight else WHT) for w in words]
    gap = -70  # each sprite carries 40 px padding per side; this leaves a normal word space
    img = Image.new('RGBA', (sum(s.width for s in sprites) + gap * (len(sprites) - 1),
                             max(s.height for s in sprites)), (0, 0, 0, 0))
    x = 0
    for s in sprites:
        img.alpha_composite(s, (x, 0))
        x += s.width + gap
    return img


def fit(sprite, max_w):
    if sprite.width <= max_w:
        return sprite
    return sprite.resize((max_w, round(sprite.height * max_w / sprite.width)), Image.LANCZOS)


def paste_center(canvas, sprite, cy, angle=2.5):
    sprite = sprite.rotate(angle, resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(sprite, (W // 2 - sprite.width // 2, cy - sprite.height // 2))


def utf8_console():
    """Titles carry emoji; don't let a legacy Windows console encoding crash the printout."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError):
            pass


def main():
    utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--hero', required=True, help='cleaned hero image (9:16)')
    ap.add_argument('--line1', required=True, help='main headline, 2-4 words in total with --line2')
    ap.add_argument('--line2', default='')
    ap.add_argument('--highlight', nargs='*', default=[], help='words of line 1 drawn in yellow')
    ap.add_argument('--glow-hue', default='orange', choices=sorted(HUES) + ['none'])
    ap.add_argument('--out', required=True, help='"<exact title> - cover.jpg"')
    a = ap.parse_args()

    words = (a.line1 + ' ' + a.line2).split()
    if len(words) > 5:
        print(f'  ! the headline has {len(words)} words; 2-4 read best at feed size', file=sys.stderr)
    glow_rgb = HUES[a.glow_hue][1] if a.glow_hue != 'none' else YEL
    img = base_image(a.hero)
    mask = object_mask(img, a.glow_hue)
    if a.glow_hue != 'none' and not mask.any():
        print(f'  ! no {a.glow_hue} story object found to glow; try another --glow-hue or "none"', file=sys.stderr)
    img = glow(grade(img, mask, glow_rgb), mask, glow_rgb)
    canvas = Image.fromarray(img.astype(np.uint8)).convert('RGBA')
    band = np.zeros((520, W, 4), np.uint8)  # darken the top so the headline reads on any picture
    band[..., 3] = np.linspace(170, 0, 520).astype(np.uint8)[:, None]
    canvas.alpha_composite(Image.fromarray(band, 'RGBA'), (0, 0))
    highlight = {w.upper() for w in a.highlight}
    paste_center(canvas, fit(rich_line(a.line1.split(), 170, highlight), 1020), 175)
    if a.line2:
        paste_center(canvas, fit(text_sprite(a.line2, 128, glow_rgb, 13), 1000), 345)

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rgb = canvas.convert('RGB')
    if out.suffix.lower() in ('.jpg', '.jpeg'):
        rgb.save(out, quality=93, subsampling=0)
    else:
        rgb.save(out)
    feed = Image.new('RGB', (360 + 20 + 180, 640), (24, 24, 24))
    feed.paste(rgb.resize((360, 640), Image.LANCZOS), (0, 0))
    feed.paste(rgb.resize((180, 320), Image.LANCZOS), (380, 0))
    feed_path = out.with_name(out.stem + '-feed.png')
    feed.save(feed_path)
    print(f'wrote {out} ({out.stat().st_size / 1e6:.1f} MB) and {feed_path.name}')


if __name__ == '__main__':
    main()
