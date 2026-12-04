#!/usr/bin/env python3
"""Remove Google Flow's visible corner marks (Gemini sparkle, "AI" pill, "Veo" tag) from keyframe stills
and Veo clips with no blur and no cropping, writing cleaned copies. The originals are never touched.

Google's invisible SynthID watermark is not affected. Use only on your own Flow output, and keep
YouTube's "AI use" / altered-content disclosure set to Yes for any video that uses it.

Usage:
  python clean_marks.py <in.png|in.mp4> <out.png|out.mp4> [--fill x0,y0,x1,y1[:all] ...]
  python clean_marks.py --folder production/<slug> [--fill kf26=626,1214,656,1292 ...] [--force] [--check]

--folder cleans every keyframe and clip that shots.csv uses into a clean/ folder next to it
(assets/kf01.png -> assets/clean/kf01.png). assemble.py prefers those copies automatically.
Files already cleaned are skipped unless --force.

--check (with --folder) writes boards/marks-check-N.png: before | after | after with contrast x4, the
bottom-right corner of every file. Look at every tile; a mark that is left shows up clearly at x4.

--fill <name>=x0,y0,x1,y1 is for sparkle copies or soft whitish ghosts the image model painted into the
picture itself, seen on the check board. Inside that box (pixels of the file itself) it finds the pixels
that are lighter and greyer than the box's surroundings and fills only those with sharp patches copied
from right next to them; coloured objects in the box are left alone. Add :all (kf16=600,1190,662,1268:all)
to fill the whole box instead, for a ghost too faint to find; keep such a box clear of distinct objects
(leaves, pebbles), whose texture would be copied in, and use several boxes around them. Repeat the flag
for more boxes; a file named in --fill is always redone.

How it works:
- Sparkle on stills: a fixed white overlay, out = k*a*255 + (1 - k*a)*bg. The opacity map `a`
  (marks/flow_sparkle_768x1376.npz, max about 0.39) was fitted on flat-background takes. Each image gets
  its own strength k (about 0.78 on Flow's 2026-12 build), the one that leaves no edge of the star.
  Inverting the blend gives back the real pixels underneath; the 2-3 px outline is then re-filled with
  sharp patches copied from right next to it (patch_fill.py).
- Stacked sparkle (k > 1.05): the image model re-painted an older sparkle, copied from a marked reference
  image, under the new one. Nothing real survives there, so the star is filled with sharp patches,
  steered by a smooth estimate of the colours around it. Prevent it by attaching only cleaned images
  (assets/clean/, refs made from clean files) to Flow prompts.
- "AI" pill (newer builds): frosted glass, not invertible; filled with sharp patches when present.
- Veo tag on clips: a fixed white "Veo" (marks/veo_tag_720x1280.npz, max opacity about 0.5), un-blended
  in every frame with a per-clip, per-channel strength, plus a light denoise on the letter strokes only
  (the inversion amplifies compression noise there). The audio is copied untouched.
- Clips should start from cleaned keyframes. A clip that starts with a sparkle carries a moving mark
  that cannot be un-blended at a fixed spot: the script warns, and the fix is to regenerate that clip
  from the cleaned keyframe. Never crop or blur instead.

Stills are measured on 768x1376 (Flow 9:16) and clips on 720x1280; other sizes are scaled.

Needs: python -m pip install opencv-python-headless numpy   (and ffmpeg on PATH)
"""
import argparse
import csv
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from patch_fill import fill  # noqa: E402

MARKS = HERE / 'marks'
IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.webp')
VIDEO_EXT = ('.mp4', '.mov', '.webm', '.mkv')

# Sparkle and pill, measured on 768x1376 stills
STAR_A = np.load(MARKS / 'flow_sparkle_768x1376.npz')['star_a'].astype(np.float32)
STAR_X0, STAR_Y0 = 594, 1202          # top-left of STAR_A in the still
STAR_CX, STAR_CY = 639.2, 1247.2      # centre of the sparkle
PILL = (686, 1307, 737, 1345)         # x0, y0, x1, y1 of the frosted "AI" pill
# Veo tag, measured on 720x1280 clips: the model covers this region
VEO = np.load(MARKS / 'veo_tag_720x1280.npz')
VEO_REGION = (660, 1236, 720, 1280)

grad = lambda x: np.hypot(cv2.Sobel(x, cv2.CV_32F, 1, 0), cv2.Sobel(x, cv2.CV_32F, 0, 1))  # noqa: E731


# ---------------------------------------------------------------- stills

def star_alpha(shape, s, cx=None, cy=None):
    """The sparkle's opacity map, scaled by s, centred at (cx, cy) in an array of `shape`."""
    cx = STAR_CX * s if cx is None else cx
    cy = STAR_CY * s if cy is None else cy
    M = np.float32([[s, 0, cx - s * (STAR_CX - STAR_X0)], [0, s, cy - s * (STAR_CY - STAR_Y0)]])
    return cv2.warpAffine(STAR_A, M, (shape[1], shape[0]), flags=cv2.INTER_LINEAR)


def unblend(f, a):
    a = np.clip(a, 0, 0.92)[..., None]
    return ((f - a * 255) / (1 - a)).astype(np.float32)


def fit_star_k(f, s):
    """The strength that leaves the least star edge after un-blending (about 0 when there is no sparkle)."""
    r_ = int(round(61 * s))
    x0, y0 = max(int(round(STAR_CX * s)) - r_, 0), max(int(round(STAR_CY * s)) - r_, 0)
    r = f[y0:y0 + 2 * r_, x0:x0 + 2 * r_]
    a = star_alpha(r.shape, s, STAR_CX * s - x0, STAR_CY * s - y0)
    e = grad(a)
    e /= max(float(e.max()), 1e-6)
    best = 0.0
    for ks in (np.linspace(0.2, 2.4, 111), None):
        if ks is None:
            ks = np.linspace(best - 0.03, best + 0.03, 13)
        cost = [float((grad(unblend(r, a * k).mean(-1)) * e).sum()) for k in ks]
        best = float(ks[int(np.argmin(cost))])
    return best


def telea(f, hole, r=6):
    """A smooth estimate, used only to steer which sharp patches go where (never left in the picture)."""
    return cv2.inpaint(f.clip(0, 255).astype(np.uint8), hole.astype(np.uint8) * 255, r,
                       cv2.INPAINT_TELEA).astype(np.float32)


def pill_box(s):
    return tuple(int(round(v * s)) for v in PILL)


def pill_present(f, s):
    x0, y0, x1, y1 = pill_box(s)
    p = lambda v: int(round(v * s))  # noqa: E731
    inner = f[y0 + p(6):y1 - p(6), x0 + p(8):x1 - p(8)].mean()
    around = np.concatenate([f[max(y0 - p(16), 0):y0 - p(6), x0:x1].reshape(-1, 3),
                             f[y0:y1, max(x0 - p(16), 0):x0 - p(6)].reshape(-1, 3)]).mean()
    return inner - around > 18


def pill_hole(shape, s):
    x0, y0, x1, y1 = pill_box(s)
    m = np.zeros(shape[:2], np.uint8)
    r = (y1 - y0) // 2
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1)
    cv2.circle(m, (x0 + r, y0 + r), r, 255, -1)
    cv2.circle(m, (x1 - r, y0 + r), r, 255, -1)
    k = max(3, int(round(7 * s)) | 1)
    return cv2.dilate(m, np.ones((k, k), np.uint8)) > 0


def light_marks(f, box, s):
    """Pixels inside box that are lighter and greyer than the box's surroundings: sparkle copies the image
    model painted (sharp, clearly whiter) and soft whitish ghosts. Coloured objects (leaves, gold, skin)
    are left alone."""
    x0, y0, x1, y1 = box
    h, w = f.shape[:2]
    inside = np.zeros((h, w), bool)
    inside[y0:y1, x0:x1] = True
    rg = 2 * int(round(14 * s)) + 1
    ring = (cv2.dilate(inside.astype(np.uint8), np.ones((rg, rg), np.uint8)) > 0) & ~inside
    lab0 = cv2.cvtColor(f.clip(0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    out = np.zeros((h, w), bool)
    for sigma, chroma_f, lift, grow in ((1.5, 0.7, 4, 5), (3.0, 1.0, 5, 9)):   # sharp copies, soft ghosts
        lab = cv2.GaussianBlur(lab0, (0, 0), sigma * s)
        L, C = lab[..., 0], np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
        m = inside & (C < chroma_f * np.median(C[ring])) & (L > np.median(L[ring]) + lift)
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lab_, st, _ = cv2.connectedComponentsWithStats(m)
        keep = np.isin(lab_, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 20 * s * s])
        g = max(3, int(round(grow * s)) | 1)
        out |= cv2.dilate(keep.astype(np.uint8), np.ones((g, g), np.uint8)) > 0
    return out


def clean_still(f, boxes=()):
    """f: float32 BGR still. Returns (cleaned float32, note)."""
    h, w = f.shape[:2]
    s = w / 768
    if abs(h / 1376 - s) > 0.03 * s:
        print(f'  ! {w}x{h} is not a 9:16 Flow still; mark positions are scaled from 768x1376', flush=True)
    S = lambda v: max(1, int(round(v * s)))  # noqa: E731
    log = []
    a = star_alpha(f.shape, s)
    k = fit_star_k(f, s)
    if k <= 0.3:
        log.append('no sparkle')
    elif k <= 1.05:
        f = unblend(f, a * k)
        e = grad(a)
        band = cv2.dilate((e > e.max() * 0.12).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        f = fill(f, band, f.copy(), lam=1.5, half=S(3), win=S(30))
        log.append(f'sparkle un-blended (k={k:.2f}), outline re-filled')
    else:
        g = max(3, int(round(7 * s)) | 1)
        hole = cv2.dilate((a > 0.02).astype(np.uint8), np.ones((g, g), np.uint8)) > 0
        f = fill(f, hole, telea(f, hole, 10), lam=0.6, half=S(4), win=S(70))
        log.append(f'stacked sparkle (k={k:.2f}) filled')
    for x0, y0, x1, y1, whole in boxes:
        box = (max(x0, 0), max(y0, 0), min(x1, w), min(y1, h))
        if whole:
            hole = np.zeros(f.shape[:2], bool)
            hole[box[1]:box[3], box[0]:box[2]] = True
            f = fill(f, hole, telea(f, hole, 10), lam=0.3, half=S(5), win=S(90))
            log.append(f'box {x0},{y0},{x1},{y1} filled whole')
            continue
        hole = light_marks(f, box, s)
        if not hole.any():
            log.append(f'! no light mark found in box {x0},{y0},{x1},{y1} (add :all to fill the whole box)')
            continue
        f = fill(f, hole, telea(f, hole, 10), lam=0.0, half=S(5), win=S(120))
        log.append(f'box {x0},{y0},{x1},{y1}: {int(hole.sum())} mark px filled')
    if pill_present(f, s):
        hole = pill_hole(f.shape, s)
        f = fill(f, hole, telea(f, hole), lam=0.3, half=S(4), win=S(70))
        log.append('AI pill filled')
    return f, '; '.join(log)


def clean_image(src, dst, boxes=()):
    im = cv2.imread(str(src), cv2.IMREAD_COLOR)
    if im is None:
        sys.exit(f'cannot read {src}')
    out, note = clean_still(im.astype(np.float32), boxes)
    cv2.imwrite(str(dst), out.clip(0, 255).round().astype(np.uint8))
    return note


# ---------------------------------------------------------------- clips

def read_frames(path, step=1):
    cap = cv2.VideoCapture(str(path))
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if i % step == 0:
            yield fr
        i += 1
    cap.release()


def veo_model(w, h):
    """The tag's opacity a and colour C, and its region, for a w x h clip."""
    s = w / 720
    x0, y0, x1, y1 = (int(round(v * s)) for v in VEO_REGION)
    x1, y1 = min(x1, w), min(y1, h)
    a, C = VEO['a'], VEO['C']
    if (y1 - y0, x1 - x0) != a.shape:
        a = cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
        C = cv2.resize(C, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
    return a.astype(np.float32), C.astype(np.float32), (x0, y0, x1, y1)


def unblend_veo(r, a, C, k):
    ak = np.clip(a[..., None] * np.asarray(k, np.float32).reshape(1, 1, -1), 0, 0.9).astype(np.float32)
    return ((r.astype(np.float32) - ak * C) / (1 - ak)).astype(np.float32)


def fit_veo_k(path, a, C, box):
    """Per-channel strength that leaves no edge of the letters, over frames across the clip."""
    x0, y0, x1, y1 = box
    sample = [fr[y0:y1, x0:x1].astype(np.float32) for fr in read_frames(path, 12)]
    e = grad(a)
    e /= max(float(e.max()), 1e-6)
    ks = np.linspace(0.6, 1.4, 81)
    out = []
    for ch in range(3):
        cost = []
        for k in ks:
            ak = np.clip(a * k, 0, 0.9).astype(np.float32)
            cost.append(sum(float((grad(((r[..., ch] - ak * C[..., ch]) / (1 - ak)).astype(np.float32)) * e).sum())
                            for r in sample))
        out.append(float(ks[int(np.argmin(cost))]))
    return out


def clean_video(src, dst):
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    ok, first = cap.read()
    cap.release()
    if not ok:
        sys.exit(f'cannot read {src}')
    warn = ''
    k_star = fit_star_k(cv2.resize(first, (768, 1376), interpolation=cv2.INTER_AREA).astype(np.float32), 1.0)
    if k_star > 0.5:
        warn = (' | ! it starts with a Flow sparkle (moving mark): regenerate this clip from the cleaned '
                'keyframe in assets/clean/')
    a, C, box = veo_model(w, h)
    x0, y0, x1, y1 = box
    k = fit_veo_k(src, a, C, box)
    # compression noise at the letter strokes is amplified by 1/(1-a): denoise only there, by that much
    amp = 1 / (1 - np.clip(a * max(k), 0, 0.9))
    wgt = cv2.GaussianBlur(np.clip((amp - 1.08) / 0.5, 0, 1).astype(np.float32), (0, 0), 0.8)[..., None]
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}',
                            '-r', f'{fps}', '-i', '-', '-i', str(src), '-map', '0:v', '-map', '1:a?',
                            '-c:v', 'libx264', '-crf', '12', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                            '-c:a', 'copy', str(dst)], stdin=subprocess.PIPE)
    for fr in read_frames(src):
        u = unblend_veo(fr[y0:y1, x0:x1], a, C, k).clip(0, 255).round().astype(np.uint8)
        den = cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(u), None, 7, 7, 3, 9).astype(np.float32)
        fr[y0:y1, x0:x1] = (u * (1 - wgt) + den * wgt).clip(0, 255).round().astype(np.uint8)
        enc.stdin.write(fr.tobytes())
    enc.stdin.close()
    if enc.wait():
        sys.exit(f'ffmpeg failed on {src}')
    return f'Veo tag un-blended (k={[round(x, 2) for x in k]}){warn}'


# ---------------------------------------------------------------- driver

def clean(src, dst, boxes=()):
    src, dst = Path(src), Path(dst)
    if src.resolve() == dst.resolve():
        sys.exit('refusing to overwrite the original; give a different output path')
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() in VIDEO_EXT:
        if boxes:
            print(f'  ! --fill is for stills; ignored for {src.name}')
        return clean_video(src, dst)
    return clean_image(src, dst, boxes)


def corner(img):
    h, w = img.shape[:2]
    return cv2.resize(img[h - int(0.145 * h):, w - int(0.26 * w):], (300, 300), interpolation=cv2.INTER_NEAREST)


def boost(x):
    x = x.astype(np.float32)
    return np.clip((x - cv2.GaussianBlur(x, (0, 0), 6)) * 4 + 128, 0, 255).astype(np.uint8)


def first_look(path):
    """A still, or the frame 1 s into a clip."""
    if path.suffix.lower() in VIDEO_EXT:
        cap = cv2.VideoCapture(str(path))
        cap.set(cv2.CAP_PROP_POS_MSEC, 1000)
        ok, fr = cap.read()
        cap.release()
        return fr if ok else None
    return cv2.imread(str(path), cv2.IMREAD_COLOR)


def check_board(folder, files):
    tiles = []
    for rel in files:
        src = folder / rel
        dst = src.parent / 'clean' / src.name
        if not (src.is_file() and dst.is_file()):
            continue
        a, b = first_look(src), first_look(dst)
        if a is None or b is None:
            continue
        t = np.hstack([corner(a), corner(b), corner(boost(b))])
        cv2.putText(t, src.name, (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
        tiles.append(t)
    if not tiles:
        print('  no cleaned files to check yet')
        return
    while len(tiles) % 2:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles), 2)]
    (folder / 'boards').mkdir(exist_ok=True)
    for j in range(0, len(rows), 4):
        out = folder / 'boards' / f'marks-check-{j // 4 + 1}.png'
        cv2.imwrite(str(out), np.vstack(rows[j:j + 4]))
        print(f'  check board: {out.relative_to(folder).as_posix()}')


def parse_fills(items, single=False):
    """['kf26=626,1214,656,1292', 'kf16=600,1190,662,1268:all'] -> {'kf26': [(x0, y0, x1, y1, False)], ...};
    in single-file mode the name is optional."""
    out = {}
    for it in items or []:
        name, _, box = it.rpartition('=')
        if not name and not single:
            sys.exit(f'--fill {it}: give it as <file name>=x0,y0,x1,y1 with --folder')
        box, _, mode = box.partition(':')
        if mode not in ('', 'all'):
            sys.exit(f'--fill {it}: the only suffix is :all')
        try:
            x0, y0, x1, y1 = (int(v) for v in box.split(','))
        except ValueError:
            sys.exit(f'--fill {it}: expected x0,y0,x1,y1')
        out.setdefault(Path(name).stem.lower(), []).append(
            (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), mode == 'all'))
    return out


def clean_folder(folder, fills, force, check):
    folder = Path(folder)
    shots = folder / 'shots.csv'
    if not shots.is_file():
        sys.exit(f'no shots.csv in {folder}')
    files = []
    with open(shots, encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            for key in ('keyframe', 'asset'):
                cell = (row.get(key) or '').strip()
                if cell and cell not in files:
                    files.append(cell)
    files = [r for r in files if Path(r).parent.name != 'clean' and Path(r).suffix.lower() in IMAGE_EXT + VIDEO_EXT]
    done = skipped = 0
    for rel in files:
        src = folder / rel
        if not src.is_file():
            print(f'  - {rel}: not made yet, skipped')
            continue
        dst = src.parent / 'clean' / src.name
        boxes = fills.get(src.stem.lower(), [])
        if dst.is_file() and not force and not boxes and dst.stat().st_mtime >= src.stat().st_mtime:
            skipped += 1
            continue
        note = clean(src, dst, boxes)
        done += 1
        print(f'  {rel} -> {dst.relative_to(folder).as_posix()}: {note}', flush=True)
    print(f'Cleaned {done} file(s), {skipped} already clean. Originals untouched.')
    unused = set(fills) - {Path(r).stem.lower() for r in files}
    if unused:
        print(f'  ! --fill names not used by any shot: {", ".join(sorted(unused))}')
    if check:
        check_board(folder, files)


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
    ap.add_argument('src', nargs='?')
    ap.add_argument('dst', nargs='?')
    ap.add_argument('--folder', help='production/<slug>: clean every keyframe and clip in shots.csv')
    ap.add_argument('--fill', action='append', metavar='[NAME=]X0,Y0,X1,Y1[:all]',
                    help='also fill this box of a still with sharp patches (repeatable)')
    ap.add_argument('--force', action='store_true', help='--folder: redo files that are already clean')
    ap.add_argument('--check', action='store_true', help='--folder: write boards/marks-check-N.png')
    a = ap.parse_args()
    if a.folder:
        clean_folder(a.folder, parse_fills(a.fill), a.force, a.check)
    elif a.src and a.dst:
        boxes = [b for v in parse_fills(a.fill, single=True).values() for b in v]
        print(f'{a.dst}: {clean(a.src, a.dst, boxes)}')
    else:
        ap.error('give <src> <dst>, or --folder production/<slug>')


if __name__ == '__main__':
    main()
