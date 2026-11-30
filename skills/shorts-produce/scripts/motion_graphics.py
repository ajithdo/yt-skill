#!/usr/bin/env python3
"""Motion-graphics pass for a Short: animated graphics, cut punch-ins, synthesised sound effects
and burned-in captions on top of a caption-free assembly.

Each Short writes its OWN event list, production/<slug>/graphics.json, designed fresh from its
script. This file is only the engine (graphic types, timing, sound, encoding).

  python motion_graphics.py production/<slug> --list-words          # word indexes for timing
  python motion_graphics.py production/<slug> --preview s3 w40 21.5  # stills + boards/mg-preview.jpg
  python motion_graphics.py production/<slug> --out "<exact title>.mp4"

Inputs in production/<slug>/: base_nocap.mp4 (assemble.py --no-captions --out base_nocap.mp4),
words.json, timeline.csv, captions.ass, graphics.json. Output: the video named by --out, plus
sfx.wav. An existing output is moved to _old/<date>/ first, never deleted. When channel-profile.md
has a "Final videos folder", the finished video is also copied there (skip with --no-deliver).

TIMES: a number of seconds, or "w12" (start of word 12 in words.json, counting from 0), "w12.end",
"s3" (start of shot 3 in timeline.csv), "s3.end", each with an optional offset: "w12+0.3", "s3.end-0.2".

COLOURS (the playbook's code): yellow = look here, green = works/safe, red = fails/danger,
cyan = movement, plus orange, white, ink, or [r, g, b].

EVENT TYPES (every graphic takes at, until, x, y; most take color and sfx):
  label       text, size=96, font=black|heavy|mono, anim=pop|slide-left|slide-right|rise
  pill        text, size=70, icon=<png>, color  (rounded tag; with an icon it reads as a badge)
  counter     template="EATEN: {n}", from, to, count_from, count_until, icon, size   (ticks per step)
  hud         title, value="0%" or from/to + suffix, progress (0-1), fill_until, stall_after,
              note (shown when stalled), glitch=true   (a meter that can fill, stall, blink)
  ring        r=150, width=12, pulse=true   ("look here" circle)
  burst       text="CLICK!", r=150   (comic starburst)
  arrow       dir=down|up|left|right, length=120, move=[x1, y1], move_dur=1.35
  image       path=<png>, height=160   (an icon or cut-out that pops in)
  stamp       text, angle=11   (slams down)
  typewriter  text, size=78
  sweep       r=140, speed=300, blips=[{"x": 0.35, "y": -0.3, "at": "w120"}]   (radar/scanner)
  shake       dur=0.3, amp=12        punch  dur=0.4, amount=0.08        flash  dur=0.18, amount=0.2
  sfx         name=pop|click|whoosh|tick|thud|ping|type|buzz|crunch, gain
Any graphic: "sfx": "none" or another name, "sfx_gain": 0.2.
Top level: "cut_punch": 0.045 (small punch-in on every cut; 0 turns it off).

EXAMPLE graphics.json (from Short #001; an example only, design each Short's own):
  {"cut_punch": 0.045, "events": [
    {"type": "counter", "at": "w0-0.2", "until": "s1.end", "x": 540, "y": 250,
     "template": "CARROT #{n}", "from": 1, "to": 12, "count_until": "w4"},
    {"type": "burst", "text": "CLICK!", "at": "w6+0.1", "until": "s2.end", "x": 470, "y": 380},
    {"type": "hud", "title": "NIGHT VISION", "at": "s3", "until": "s3.end", "x": 540, "y": 270,
     "color": "green", "from": 0, "to": 99, "suffix": "%", "fill_until": "s3+1.5",
     "stall_after": "s3+1.6", "note": "LOADING..."},
    {"type": "ring", "at": "w58", "until": "s15.end", "x": 690, "y": 990, "r": 150},
    {"type": "stamp", "text": "CLAIM", "at": "s31+0.1", "until": "s31.end", "x": 640, "y": 860, "color": "red"},
    {"type": "shake", "at": "w1", "dur": 0.3, "amp": 16}]}

Keep graphics out of the caption band and the Shorts UI (right-hand buttons, bottom title area):
the script warns when one overlaps. Don't repeat text that is already baked into an image.
Needs: python -m pip install pillow numpy opencv-python-headless   (and ffmpeg with libass)
"""
import argparse
import csv
import datetime as dt
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 48000
COLORS = {'yellow': (255, 210, 31), 'green': (59, 227, 106), 'red': (255, 64, 64), 'cyan': (47, 224, 255),
          'orange': (255, 140, 30), 'white': (255, 255, 255), 'ink': (18, 22, 36)}
INK, WHT, YEL = COLORS['ink'], COLORS['white'], COLORS['yellow']
FONT_CANDIDATES = {
    'black': ['C:/Windows/Fonts/seguibl.ttf', 'C:/Windows/Fonts/ariblk.ttf', '/Library/Fonts/Arial Black.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'DejaVuSans-Bold.ttf'],
    'heavy': ['C:/Windows/Fonts/ariblk.ttf', '/Library/Fonts/Arial Black.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'DejaVuSans-Bold.ttf'],
    'mono': ['C:/Windows/Fonts/consolab.ttf', '/System/Library/Fonts/Menlo.ttc',
             '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 'DejaVuSansMono-Bold.ttf'],
}


# ---------------------------------------------------------------- small helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_cubic(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_out_back(p, k=1.9):
    p = clamp(p)
    return 1 + (k + 1) * (p - 1) ** 3 + k * (p - 1) ** 2


def color(v, default=YEL):
    if v is None:
        return default
    if isinstance(v, (list, tuple)):
        return tuple(int(c) for c in v[:3])
    return COLORS.get(str(v).lower(), default)


@lru_cache(maxsize=64)
def font(kind, size):
    for path in FONT_CANDIDATES.get(kind, FONT_CANDIDATES['black']):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def down(img):
    return img.resize((max(1, img.width // 2), max(1, img.height // 2)), Image.LANCZOS)


def with_shadow(img, blur=10, offset=(0, 8), alpha=150):
    pad = blur * 3
    out = Image.new('RGBA', (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    a = img.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 255))
    sh.putalpha(a)
    out.alpha_composite(sh, (pad + offset[0], pad + offset[1]))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(img, (pad, pad))
    return out


# ---------------------------------------------------------------- sprites (drawn at 2x, downsampled)
@lru_cache(maxsize=512)
def text_sprite(text, size, fill=WHT, kind='black', stroke=0.12, shadow=True):
    s = size * 2
    f = font(kind, s)
    sw = int(stroke * s)
    d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    l, t, r, b = d0.textbbox((0, 0), text, font=f, stroke_width=sw)
    img = Image.new('RGBA', (r - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((4 - l, 4 - t), text, font=f, fill=fill + (255,), stroke_width=sw,
                             stroke_fill=INK + (255,))
    img = down(img)
    return with_shadow(img, 8, (0, 6), 140) if shadow else img


@lru_cache(maxsize=64)
def icon_sprite(path, height):
    img = Image.open(path).convert('RGBA')
    return img.resize((max(1, round(img.width * height / img.height)), height), Image.LANCZOS)


def pill(parts, height, border=YEL, bg=(14, 20, 36, 225)):
    gap = height // 6
    w = sum(p.width for p in parts) + gap * (len(parts) - 1) + height
    s = 2
    img = Image.new('RGBA', (w * s, height * s), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([2, 2, w * s - 3, height * s - 3], radius=height * s // 2,
                                          fill=bg, outline=border + (255,), width=6)
    img = down(img)
    x = height // 2
    for p in parts:
        img.alpha_composite(p, (x, (height - p.height) // 2))
        x += p.width + gap
    return with_shadow(img, 10, (0, 8), 150)


@lru_cache(maxsize=32)
def ring_sprite(r, col=YEL, width=12):
    s = 2
    size = (r + width * 3) * 2 * s
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    c = size / 2
    ImageDraw.Draw(img).ellipse([c - r * s, c - r * s, c + r * s, c + r * s], outline=col + (255,), width=width * s)
    out = Image.alpha_composite(img.filter(ImageFilter.GaussianBlur(14)), img)
    e = r * s + width * s // 2 + 3
    ImageDraw.Draw(out).ellipse([c - e, c - e, c + e, c + e], outline=INK + (200,), width=4)
    return down(out)


@lru_cache(maxsize=16)
def burst_sprite(text, r, col=YEL):
    s = 2
    size = int(r * 2.3) * s
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    c, n = size / 2, 14
    pts = []
    for i in range(2 * n):
        rr = (r if i % 2 == 0 else r * 0.70) * s
        ang = math.pi * i / n - math.pi / 2
        pts.append((c + rr * math.cos(ang), c + rr * 0.82 * math.sin(ang)))
    ImageDraw.Draw(img).polygon(pts, fill=col + (255,), outline=INK + (255,), width=10)
    img = down(img)
    t = text_sprite(text, int(r * 0.42), WHT, 'heavy', 0.16, False)
    img.alpha_composite(t, ((img.width - t.width) // 2, (img.height - t.height) // 2))
    return with_shadow(img, 10, (0, 8), 160)


def hud_sprite(title, value, progress, col, blink=False):
    w, h, s = 840, 184, 2
    img = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([3, 3, w * s - 4, h * s - 4], radius=28, fill=(8, 14, 20, 225), outline=col + (255,), width=6)
    f = font('mono', 60 * s)
    d.text((34 * s, 20 * s), title, font=f, fill=col + (255,))
    if not blink:
        d.text((w * s - 34 * s - d.textlength(value, font=f), 20 * s), value, font=f, fill=col + (255,))
    bx0, by0, bx1, by1 = 34 * s, 108 * s, (w - 34) * s, 156 * s
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=10, outline=col + (255,), width=5)
    fill_w = int((bx1 - bx0 - 16) * clamp(progress))
    if fill_w > 4:
        d.rounded_rectangle([bx0 + 8, by0 + 8, bx0 + 8 + fill_w, by1 - 8], radius=6, fill=col + (255,))
    img = down(img)
    return with_shadow(Image.alpha_composite(img.filter(ImageFilter.GaussianBlur(8)), img), 10, (0, 8), 140)


@lru_cache(maxsize=16)
def stamp_sprite(text, col, angle):
    t = text_sprite(text, 120, col, 'heavy', 0.0, False)
    pad, s = 34, 2
    w, h = t.width + 2 * pad, t.height + 2 * pad
    img = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([6, 6, w * s - 7, h * s - 7], radius=26, outline=col + (255,), width=22)
    img = down(img)
    img.alpha_composite(t, (pad, pad))
    a = np.array(img.split()[3]).astype(np.float32)  # worn-ink texture
    a[np.random.default_rng(7).random(a.shape) < 0.10] *= 0.35
    img.putalpha(Image.fromarray(a.astype(np.uint8)))
    return with_shadow(img.rotate(angle, resample=Image.BICUBIC, expand=True), 8, (0, 6), 120)


@lru_cache(maxsize=16)
def arrow_sprite(length, col, direction, width=26):
    s = 2
    L, Wd = length * s, width * s
    img = Image.new('RGBA', (Wd * 3, L), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, head = Wd * 1.5, Wd * 1.4
    d.polygon([(cx - Wd / 2, 0), (cx + Wd / 2, 0), (cx + Wd / 2, L - head), (cx - Wd / 2, L - head)],
              fill=col + (255,), outline=INK + (255,))
    d.polygon([(cx - Wd * 1.4, L - head), (cx + Wd * 1.4, L - head), (cx, L - 4)], fill=col + (255,),
              outline=INK + (255,))
    img = down(img)
    img = {'up': img.transpose(Image.FLIP_TOP_BOTTOM), 'left': img.rotate(-90, expand=True),
           'right': img.rotate(90, expand=True)}.get(direction, img)
    return with_shadow(img, 6, (0, 5), 130)


def sweep_sprite(angle, r, blips):
    s = 2
    size = r * 2 * s
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2
    for k in range(28):  # fading trail
        a0 = angle - (k + 1) * 3.2
        d.pieslice([0, 0, size - 1, size - 1], a0, a0 + 3.4, fill=(90, 255, 140, int(120 * (1 - k / 28))))
    d.line([(c, c), (c + c * math.cos(math.radians(angle)), c + c * math.sin(math.radians(angle)))],
           fill=(200, 255, 210, 255), width=6)
    for (bx, by, al) in blips:
        d.ellipse([c + bx * c - 16, c + by * c - 16, c + bx * c + 16, c + by * c + 16], fill=(170, 255, 190, int(255 * al)))
    mask = Image.new('L', (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    img.putalpha(Image.fromarray(np.minimum(np.array(img.split()[3]), np.array(mask))))
    return down(img).filter(ImageFilter.GaussianBlur(0.6))


# ---------------------------------------------------------------- timing
class Clock:
    """Turns "w12+0.3" / "s3.end" / 4.2 into seconds, from words.json and timeline.csv."""

    def __init__(self, folder):
        wpath, tpath = folder / 'words.json', folder / 'timeline.csv'
        self.words = json.loads(wpath.read_text(encoding='utf-8')) if wpath.is_file() else []
        self.shots = {}
        if tpath.is_file():
            with open(tpath, encoding='utf-8-sig', newline='') as f:
                for row in csv.DictReader(f):
                    self.shots[str(row['shot']).strip()] = (float(row['start']), float(row['end']))

    def __call__(self, v, default=None):
        if v is None or v == '':
            return default
        if isinstance(v, (int, float)):
            return float(v)
        m = re.fullmatch(r'\s*([ws])(\d+)(\.end)?\s*([+-]\s*\d*\.?\d+)?\s*', str(v))
        if not m:
            return float(v)
        kind, n, end, off = m.groups()
        try:
            if kind == 'w':
                w = self.words[int(n)]
                base = float(w['end'] if end else w['start'])
            else:
                st, en = self.shots[n]
                base = en if end else st
        except (IndexError, KeyError):
            sys.exit(f'graphics.json: time "{v}" points at a word or shot that does not exist')
        return base + (float(off.replace(' ', '')) if off else 0.0)

    def cut_starts(self):
        return sorted(st for st, _ in self.shots.values())[1:]


# ---------------------------------------------------------------- drawing
class Canvas:
    def __init__(self, zones):
        self.zones, self.warned, self.frame, self.current = zones, set(), None, None

    def paste(self, spr, cx, cy, scale=1.0, alpha=1.0):
        if spr is None or alpha <= 0.01 or scale <= 0.02:
            return
        if abs(scale - 1) > 0.01:
            spr = spr.resize((max(1, int(spr.width * scale)), max(1, int(spr.height * scale))), Image.BICUBIC)
        x0, y0 = int(round(cx - spr.width / 2)), int(round(cy - spr.height / 2))
        x1, y1 = x0 + spr.width, y0 + spr.height
        if scale <= 1.25:  # skip the oversized first frames of a stamp slam
            self.check(x0, y0, x1, y1)
        fx0, fy0, fx1, fy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if fx0 >= fx1 or fy0 >= fy1:
            return
        a = np.asarray(spr, dtype=np.float32)[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0]
        al = a[..., 3:4] / 255.0 * alpha
        region = self.frame[fy0:fy1, fx0:fx1].astype(np.float32)
        self.frame[fy0:fy1, fx0:fx1] = (region * (1 - al) + a[..., :3] * al).astype(np.uint8)

    def check(self, x0, y0, x1, y1):
        if self.current is None or self.current in self.warned:
            return
        # shadows and glow pad the sprite; test the inner 70%
        mx, my = (x1 - x0) * 0.15, (y1 - y0) * 0.15
        for name, (zx0, zy0, zx1, zy1) in self.zones.items():
            if x0 + mx < zx1 and x1 - mx > zx0 and y0 + my < zy1 and y1 - my > zy0:
                self.warned.add(self.current)
                print(f'  ! event {self.current}: overlaps the {name}; move it', flush=True)
                return


def pop(t, t0, t1, dur=0.28, out=0.14):
    if t < t0 or t > t1:
        return 0.0, 0.0
    return ease_out_back((t - t0) / dur), clamp((t - t0) / 0.08) * clamp((t1 - t) / out)


def ramp(t, t0, t1, v0, v1):
    if t <= t0:
        return v0
    if t >= t1:
        return v1
    return v0 + (v1 - v0) * ease_out_cubic((t - t0) / (t1 - t0))


def draw_event(cv, e, t, folder):
    kind, t0, t1 = e['type'], e['_at'], e['_until']
    if t < t0 or t > t1:
        return
    x, y = e.get('x', 540), e.get('y', 300)
    col = color(e.get('color'))
    sc, al = pop(t, t0, t1, 0.22 if kind in ('burst', 'image') else 0.28)
    if kind == 'label':
        spr = text_sprite(e['text'], int(e.get('size', 96)), color(e.get('color'), WHT if 'color' not in e else col),
                          e.get('font', 'black'))
        anim = e.get('anim', 'pop')
        if anim.startswith('slide'):
            p = ease_out_back((t - t0) / 0.32, 1.3)
            sx = -spr.width / 2 if anim == 'slide-left' else W + spr.width / 2
            cv.paste(spr, sx + (x - sx) * p, y, 1.0, clamp((t1 - t) / 0.14))
        elif anim == 'rise':
            cv.paste(spr, x, y + 40 * (1 - ease_out_cubic((t - t0) / 0.5)), sc, al)
        else:
            cv.paste(spr, x, y, sc, al)
    elif kind in ('pill', 'counter'):
        size = int(e.get('size', 70))
        if kind == 'counter':
            n = round(ramp(t, e['_count_from'], e['_count_until'], float(e.get('from', 0)), float(e.get('to', 0))))
            text = e.get('template', '{n}').format(n=n)
        else:
            text = e['text']
        parts = []
        if e.get('icon'):
            parts.append(icon_sprite(str(folder / e['icon']), int(size * 1.25)))
        parts.append(text_sprite(text, size, col, e.get('font', 'black'), 0.0, False))
        cv.paste(pill(parts, int(size * 1.7), col), x, y, sc, al)
    elif kind == 'hud':
        if 'from' in e:
            fill_until = e['_fill_until']
            v = ramp(t, t0 + 0.15, fill_until, float(e['from']), float(e['to']))
            value = f"{int(v)}{e.get('suffix', '')}"
            prog = float(e.get('progress', v / 100.0))
        else:
            value, prog = str(e.get('value', '')), float(e.get('progress', 0.0))
        stalled = e['_stall_after'] is not None and t > e['_stall_after']
        glitch = e.get('glitch', False) and int(t * 20) % 7 == 0
        blink = (stalled and int(t * 6) % 2 == 0) or glitch
        cv.paste(hud_sprite(e.get('title', ''), value, prog, col, blink), x + (8 if glitch else 0), y, sc, al)
        if stalled and e.get('note'):
            cv.paste(text_sprite(e['note'], 52, col, 'mono', 0.0, True), x, y + 140, 1.0, al)
    elif kind == 'ring':
        pulse = 1 + 0.05 * math.sin((t - t0) * 2 * math.pi * 2.2) if e.get('pulse', True) else 1
        cv.paste(ring_sprite(int(e.get('r', 150)), col, int(e.get('width', 12))), x, y, sc * pulse, al)
    elif kind == 'burst':
        cv.paste(burst_sprite(e.get('text', 'CLICK!'), int(e.get('r', 150)), col), x, y, sc, al)
    elif kind == 'arrow':
        spr = arrow_sprite(int(e.get('length', 120)), col, e.get('dir', 'down'))
        if e.get('move'):
            p = ease_out_cubic((t - t0) / float(e.get('move_dur', 1.35)))
            x1, y1 = e['move']
            cv.paste(spr, x + (x1 - x) * p, y + (y1 - y) * p, 1.0, clamp((t - t0) / 0.12) * clamp((t1 - t) / 0.2))
        else:
            cv.paste(spr, x, y, sc, al)
    elif kind == 'image':
        cv.paste(icon_sprite(str(folder / e['path']), int(e.get('height', 160))), x, y, sc, al)
    elif kind == 'stamp':
        p = clamp((t - t0) / 0.16)
        cv.paste(stamp_sprite(e['text'], color(e.get('color'), COLORS['red']), float(e.get('angle', 11))), x, y,
                 2.2 - 1.2 * ease_out_cubic(p), clamp((t - t0) / 0.05) * clamp((t1 - t) / 0.14))
    elif kind == 'typewriter':
        text, size = e['text'], int(e.get('size', 78))
        n = min(len(text), int((t - t0) / 0.045) + 1)
        shown = text[:n] + ('_' if int(t * 4) % 2 == 0 or n < len(text) else ' ')
        spr = text_sprite(shown, size, color(e.get('color'), WHT), 'mono', 0.10)
        full = text_sprite(text + '_', size, color(e.get('color'), WHT), 'mono', 0.10)
        cv.paste(spr, x - full.width / 2 + spr.width / 2, y, 1.0, clamp((t1 - t) / 0.12))
    elif kind == 'sweep':
        ang = (t - t0) * float(e.get('speed', 300)) - 90
        blips = tuple((b['x'], b['y'], clamp(1 - (t - b['_at']) / 0.7) if t > b['_at'] else 0)
                      for b in e.get('blips', []))
        cv.paste(sweep_sprite(ang, int(e.get('r', 140)), blips), x, y, 1.0,
                 clamp((t - t0) / 0.12) * clamp((t1 - t) / 0.12) * 0.95)


def transform(frame, t, cuts, events, cut_punch):
    import cv2
    s, dx, dy = 1.0, 0.0, 0.0
    for ts in cuts:
        if cut_punch and ts <= t < ts + 0.30:
            s *= 1 + cut_punch * (1 - ease_out_cubic((t - ts) / 0.30))
    flash = 0.0
    for e in events:
        t0, d = e['_at'], float(e.get('dur', 0.3))
        if not (t0 <= t < t0 + d):
            continue
        q = 1 - (t - t0) / d
        if e['type'] == 'punch':
            s *= 1 + float(e.get('amount', 0.08)) * (1 - ease_out_cubic((t - t0) / d))
        elif e['type'] == 'shake':
            dx += float(e.get('amp', 12)) * q * math.sin(t * 97)
            dy += float(e.get('amp', 12)) * q * math.cos(t * 83)
        elif e['type'] == 'flash':
            flash = max(flash, float(e.get('amount', 0.2)) * q)
    if s != 1.0 or dx or dy:
        M = np.float32([[s, 0, (1 - s) * W / 2 + dx], [0, s, (1 - s) * H / 2 + dy]])
        frame = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if flash:
        frame = (frame.astype(np.float32) * (1 - flash) + 255 * flash).astype(np.uint8)
    return frame


# ---------------------------------------------------------------- sound effects (synthesised, no licence needed)
def make_sounds(rng):
    def env(n, a=0.002, decay=0.08):
        t = np.arange(n) / SR
        return np.minimum(1, t / a) * np.exp(-t / decay)

    def pop_s(f0=950, f1=380, d=0.07):
        n = int(d * SR)
        return np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, n)) / SR) * env(n, 0.002, 0.025)

    def click_s():
        n = int(0.06 * SR)
        return rng.standard_normal(n) * env(n, 0.0005, 0.004) * 0.8 + np.sin(
            2 * np.pi * 140 * np.arange(n) / SR) * env(n, 0.001, 0.02)

    def crunch_s():
        n = int(0.32 * SR)
        sig = np.zeros(n, np.float32)
        for _ in range(38):
            k, m = int(rng.random() * (n - 900)), int(200 + rng.random() * 600)
            sig[k:k + m] += rng.standard_normal(m) * env(m, 0.0003, 0.003) * (0.4 + rng.random())
        return np.diff(sig, prepend=0) * np.exp(-np.arange(n) / SR / 0.18)

    def whoosh_s(d=0.35):
        n = int(d * SR)
        noise, y, acc = rng.standard_normal(n), np.zeros(n), 0.0
        cut = np.sin(np.linspace(0, np.pi, n)) * 0.25 + 0.03
        for i in range(n):
            acc += cut[i] * (noise[i] - acc)
            y[i] = acc
        return y * np.sin(np.linspace(0, np.pi, n)) ** 2 * 3

    def ping_s():
        n = int(0.7 * SR)
        t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 1480 * t) + 0.3 * np.sin(2 * np.pi * 2960 * t)) * env(n, 0.002, 0.18)

    def thud_s():
        n = int(0.35 * SR)
        t = np.arange(n) / SR
        return np.sin(2 * np.pi * 70 * t) * env(n, 0.002, 0.09) + rng.standard_normal(n) * env(n, 0.0005, 0.01) * 0.5

    def buzz_s(d=0.16):
        n = int(d * SR)
        return np.sign(np.sin(2 * np.pi * 110 * np.arange(n) / SR)) * env(n, 0.003, 0.08)

    def tick_s():
        n = int(0.02 * SR)
        return np.sin(2 * np.pi * 2300 * np.arange(n) / SR) * env(n, 0.0005, 0.004)

    def type_s():
        n = int(0.03 * SR)
        return rng.standard_normal(n) * env(n, 0.0003, 0.003)

    return {'pop': pop_s, 'click': click_s, 'crunch': crunch_s, 'whoosh': whoosh_s, 'ping': ping_s,
            'thud': thud_s, 'buzz': buzz_s, 'tick': tick_s, 'type': type_s}


DEFAULT_SFX = {'label': ('pop', 0.16), 'pill': ('pop', 0.16), 'ring': ('pop', 0.16), 'image': ('pop', 0.18),
               'burst': ('click', 0.45), 'arrow': ('pop', 0.12), 'stamp': ('thud', 0.40), 'hud': ('pop', 0.18),
               'counter': ('tick', 0.08), 'typewriter': ('type', 0.05), 'sweep': ('ping', 0.09)}


def synth_sfx(events, total):
    rng = np.random.default_rng(3)
    snd = make_sounds(rng)
    out = np.zeros(int(total * SR) + SR, np.float32)

    def add(t0, name, gain):
        if name not in snd or t0 < 0:
            return
        sig = snd[name]()
        i = int(t0 * SR)
        if i < len(out):
            out[i:i + len(sig)] += sig[:len(out) - i] * gain

    for e in events:
        kind = e['type']
        if kind == 'sfx':
            add(e['_at'], e.get('name', 'pop'), float(e.get('gain', 0.2)))
            continue
        name, gain = DEFAULT_SFX.get(kind, (None, 0))
        if kind == 'label' and str(e.get('anim', '')).startswith('slide') or kind == 'arrow' and e.get('move'):
            name, gain = 'whoosh', 0.14
        name, gain = e.get('sfx', name), float(e.get('sfx_gain', gain))
        if not name or name == 'none':
            continue
        if kind == 'counter':
            steps = int(abs(float(e.get('to', 0)) - float(e.get('from', 0))))
            k = max(1, min(steps, 30))
            for j in range(k):
                add(e['_count_from'] + (e['_count_until'] - e['_count_from']) * (j + 1) / k, name, gain)
        elif kind == 'typewriter':
            for j in range(len(e['text'])):
                add(e['_at'] + j * 0.045, name, gain)
        elif kind == 'sweep':
            for b in e.get('blips', []):
                add(b['_at'], name, gain)
        else:
            add(e['_at'], name, gain)
            if kind == 'hud' and color(e.get('color')) == COLORS['red']:
                add(e['_at'] + 0.02, 'buzz', 0.05)
    return out


def write_wav(path, sig):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(sig, -1, 1) * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- setup
def load_events(folder, clock, path):
    data = json.loads(path.read_text(encoding='utf-8'))
    events = data['events'] if isinstance(data, dict) else data
    for i, e in enumerate(events, 1):
        e['_n'] = f"{i} ({e.get('type')}{': ' + str(e.get('text') or e.get('title') or '') if e.get('text') or e.get('title') else ''})"
        e['_at'] = clock(e.get('at'), 0.0)
        e['_until'] = clock(e.get('until'), e['_at'] + float(e.get('dur', 1.2)))
        e['_count_from'] = clock(e.get('count_from'), e['_at'])
        e['_count_until'] = clock(e.get('count_until'), max(e['_at'] + 0.3, e['_until'] - 0.3))
        e['_fill_until'] = clock(e.get('fill_until'), e['_at'] + 1.4)
        e['_stall_after'] = clock(e.get('stall_after'), None)
        for b in e.get('blips', []):
            b['_at'] = clock(b.get('at'), e['_at'])
    cut_punch = float(data.get('cut_punch', 0.045)) if isinstance(data, dict) else 0.045
    return events, cut_punch


def safe_zones(folder):
    """Caption band (from captions.ass) and the Shorts player's own UI."""
    zones = {'Shorts UI buttons (right edge)': (950, 900, W, 1650), 'Shorts title area (bottom)': (0, 1640, W, H)}
    ass = folder / 'captions.ass'
    size, margin = 82, 700
    if ass.is_file():
        for line in ass.read_text(encoding='utf-8', errors='replace').splitlines():
            if line.startswith('Style:'):
                p = [x.strip() for x in line.split(':', 1)[1].split(',')]
                try:
                    size, margin = int(float(p[2])), int(float(p[21]))
                except (IndexError, ValueError):
                    pass
                break
    bottom = H - margin
    zones['caption band'] = (90, bottom - int(size * 2.3), W - 90, bottom + 20)
    return zones


def frames_in(path):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
    p.wait()


def backup(path, folder):
    """Never delete: move an existing file into _old/<date>/ before it is overwritten."""
    if not path.exists():
        return
    dest = folder / '_old' / dt.date.today().isoformat()
    dest.mkdir(parents=True, exist_ok=True)
    target, k = dest / path.name, 2
    while target.exists():
        target = dest / f'{path.stem}_{k}{path.suffix}'
        k += 1
    shutil.move(str(path), str(target))
    print(f'  moved the previous {path.name} to {target.relative_to(folder).as_posix()}')


def final_folder(folder):
    for prof in (folder / 'channel-profile.md', folder.parent / 'channel-profile.md',
                 folder.parent.parent / 'channel-profile.md'):
        if prof.is_file():
            m = re.search(r'Final videos folder:?\**:?[ \t]*`?([^`\n]+?)`?[ \t]*$', prof.read_text(encoding='utf-8'),
                          re.M)
            if m and m.group(1).strip() and not m.group(1).strip().startswith('('):
                return Path(m.group(1).strip())
    return None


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
    ap.add_argument('folder', help='production/<slug>')
    ap.add_argument('--graphics', default='graphics.json')
    ap.add_argument('--base', default='base_nocap.mp4')
    ap.add_argument('--out', default='final.mp4', help='use the exact video title, e.g. "My Title 😮 (Series #1).mp4"')
    ap.add_argument('--preview', nargs='*', help='times (seconds, w12, s3…) to render as stills only')
    ap.add_argument('--list-words', action='store_true', help='print word indexes and times, then stop')
    ap.add_argument('--no-captions', action='store_true')
    ap.add_argument('--no-deliver', action='store_true', help="don't copy to the profile's Final videos folder")
    a = ap.parse_args()

    folder = Path(a.folder).resolve()
    clock = Clock(folder)
    if a.list_words:
        for i, w in enumerate(clock.words):
            print(f'w{i:<4} {w["start"]:7.2f}  {w["word"]}')
        return
    gpath = folder / a.graphics
    if not gpath.is_file():
        sys.exit(f'No {gpath.name} in {folder}. Write this Short\'s own event list first (see this script\'s --help).')
    base = folder / a.base
    if not base.is_file():
        sys.exit(f'No {base.name}. Run: python assemble.py {a.folder} --no-captions --out {a.base}')
    events, cut_punch = load_events(folder, clock, gpath)
    graphics = [e for e in events if e['type'] not in ('shake', 'punch', 'flash', 'sfx')]
    cuts = clock.cut_starts()
    cv = Canvas(safe_zones(folder))

    def render(frame, t):
        frame = transform(frame, t, cuts, events, cut_punch)
        cv.frame = frame
        for e in graphics:
            cv.current = e['_n']
            draw_event(cv, e, t, folder)
        cv.current = None
        return cv.frame

    if a.preview:
        import cv2
        cap = cv2.VideoCapture(str(base))
        out_dir = folder / 'boards'
        out_dir.mkdir(exist_ok=True)
        stills = []
        for v in a.preview:
            t = clock(v)
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, f = cap.read()
            if not ok:
                print(f'  ! no frame at {t:.2f}s')
                continue
            img = Image.fromarray(render(cv2.cvtColor(f, cv2.COLOR_BGR2RGB), t))
            img.save(out_dir / f'mg_preview_{t:05.2f}.png')
            stills.append(img.resize((360, 640)))
        if stills:
            sheet = Image.new('RGB', (360 * len(stills), 640))
            for i, s in enumerate(stills):
                sheet.paste(s, (360 * i, 0))
            sheet.save(out_dir / 'mg-preview.jpg', quality=88)
            print(f'wrote {len(stills)} preview(s) and boards/mg-preview.jpg')
        return

    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                str(base)], capture_output=True, text=True).stdout)
    sfx = folder / 'sfx.wav'
    write_wav(sfx, synth_sfx(events, dur))
    out = folder / a.out
    backup(out, folder)
    vf = '[0:v]ass=captions.ass[v]' if not a.no_captions and (folder / 'captions.ass').is_file() else '[0:v]null[v]'
    enc = subprocess.Popen([
        'ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
        '-i', '-', '-i', str(base), '-i', str(sfx),
        '-filter_complex', f'{vf};[1:a][2:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=false[a]',
        '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
        '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', str(out)],
        stdin=subprocess.PIPE, cwd=str(folder))
    for i, f in enumerate(frames_in(base)):
        enc.stdin.write(render(f, i / FPS).tobytes())
        if i % 150 == 0:
            print(f'  frame {i} ({i / FPS:.1f}s)', flush=True)
    enc.stdin.close()
    enc.wait()
    if enc.returncode:
        sys.exit('ffmpeg failed')
    print('wrote', out)
    dest = None if a.no_deliver else final_folder(folder)
    if dest:
        dest.mkdir(parents=True, exist_ok=True)
        if (dest / out.name).exists():
            backup(dest / out.name, folder)
        shutil.copy2(out, dest / out.name)
        print('copied to', dest / out.name)


if __name__ == '__main__':
    main()
