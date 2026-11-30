#!/usr/bin/env python3
"""Remove Google Flow's visible corner marks (Gemini sparkle, "AI" pill, "Veo" tag) from keyframe
stills and Veo clips, writing cleaned copies. The originals are never touched.

Google's invisible SynthID watermark is not affected. Use only on your own Flow output, and keep
YouTube's "AI use" / altered-content disclosure set to Yes for any video that uses it.

Usage:
  python clean_marks.py <in.png|in.mp4> <out.png|out.mp4> [--crop] [--debug mask.png]
  python clean_marks.py --folder production/<slug> [--crop clip_C.mp4 clip_F.mp4] [--force]

--folder cleans every keyframe and clip that shots.csv uses into a clean/ folder next to it
(assets/kf01.png -> assets/clean/kf01.png). assemble.py prefers those copies automatically.
Files already cleaned are skipped unless --force.

--crop: for clips with a camera push-in the sparkle moves with the picture, so inpainting a fixed
box leaves a trail. Those clips are cropped to 0.8x (centred, biased toward the top, where faces
usually are) and scaled back to full size instead, which pushes the corner mark out of frame.

How the inpainting works: each mark sits at a fixed spot in the bottom-right corner. Inside small
boxes around those spots, pixels clearly brighter than an inpainted estimate of the background are
masked (convex hull per blob, grown a little), and OpenCV inpaints them. For video the mask comes
from the temporal median of the clip's frames, so moving content is not masked; the audio track is
copied unchanged.

Needs: python -m pip install opencv-python-headless numpy   (and ffmpeg on PATH)
"""
import argparse
import csv
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

# Boxes as fractions of width/height (x0, y0, x1, y1), measured on 768x1376 stills and 720x1280 clips.
BOXES = {
    'sparkle': (596 / 768, 1206 / 1376, 684 / 768, 1288 / 1376),
    'sparkle_low': (600 / 768, 1282 / 1376, 684 / 768, 1348 / 1376),  # left by edits of marked images
    'ai_pill': (672 / 768, 1296 / 1376, 750 / 768, 1356 / 1376),
    'veo_tag': (672 / 720, 1246 / 1280, 716 / 720, 1272 / 1280),
}
IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.webp')
VIDEO_EXT = ('.mp4', '.mov', '.webm', '.mkv')
CROP = 0.8  # --crop keeps the central 80% (biased toward the top) and scales it back up


def build_mask(img, thresh=6, grow=3, min_area=30):
    """Marks are light, semi-transparent overlays. Estimate the background under each box by
    inpainting the whole box from its surroundings, keep pixels clearly brighter than that
    estimate, then fill each blob's convex hull (so dark text inside a pill is covered too)."""
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mask = np.zeros((h, w), np.uint8)
    for x0, y0, x1, y1 in BOXES.values():
        X0, Y0, X1, Y1 = int(x0 * w), int(y0 * h), min(w, int(round(x1 * w))), min(h, int(round(y1 * h)))
        pad = 16
        PX0, PY0, PX1, PY1 = max(0, X0 - pad), max(0, Y0 - pad), min(w, X1 + pad), min(h, Y1 + pad)
        region = gray[PY0:PY1, PX0:PX1]
        box = np.zeros_like(region)
        box[Y0 - PY0:Y1 - PY0, X0 - PX0:X1 - PX0] = 255
        bg = cv2.inpaint(region, box, 8, cv2.INPAINT_TELEA)
        diff = region.astype(np.int16) - bg.astype(np.int16)
        m = ((diff > thresh) & (box > 0)).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
        hull_mask = np.zeros_like(m)
        for i in range(1, n):
            if stats[i, cv2.CC_STAT_AREA] < min_area:
                continue
            pts = cv2.findNonZero((lab == i).astype(np.uint8))
            cv2.fillConvexPoly(hull_mask, cv2.convexHull(pts), 255)
        sub = mask[PY0:PY1, PX0:PX1]
        mask[PY0:PY1, PX0:PX1] = np.maximum(sub, hull_mask)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))
    return cv2.dilate(mask, k)


def clean_image(src, dst, debug=None):
    img = cv2.imread(str(src), cv2.IMREAD_COLOR)
    if img is None:
        sys.exit(f'cannot read {src}')
    mask = build_mask(img)
    out = cv2.inpaint(img, mask, 6, cv2.INPAINT_TELEA)
    cv2.imwrite(str(dst), out)
    if debug:
        cv2.imwrite(str(debug), mask)
    return f'{int(mask.astype(bool).sum())} px inpainted'


def clean_video(src, dst, debug=None):
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    if not frames:
        sys.exit(f'cannot read {src}')
    h, w = frames[0].shape[:2]
    sample = np.stack(frames[:: max(1, len(frames) // 40)])
    median = np.median(sample, axis=0).astype(np.uint8)
    mask = build_mask(median)
    if debug:
        cv2.imwrite(str(debug), mask)
    tmp = Path(dst).with_suffix('.noaudio.mp4')
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
                          '-s', f'{w}x{h}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-crf', '14',
                          '-preset', 'medium', '-pix_fmt', 'yuv420p', str(tmp)], stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(cv2.inpaint(f, mask, 6, cv2.INPAINT_TELEA).tobytes())
    p.stdin.close()
    p.wait()
    # copy the original audio (if any) back in
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(tmp), '-i', str(src), '-map', '0:v',
                    '-map', '1:a?', '-c', 'copy', '-shortest', str(dst)], check=True)
    tmp.unlink()
    return f'{int(mask.astype(bool).sum())} px inpainted per frame'


def crop_video(src, dst):
    vf = (f'crop=trunc(iw*{CROP}/2)*2:trunc(ih*{CROP}/2)*2:(iw-ow)/2:(ih-oh)/4,'
          f'scale=trunc(iw/{CROP}/2)*2:trunc(ih/{CROP}/2)*2:flags=lanczos,setsar=1')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(src), '-vf', vf, '-c:v', 'libx264',
                    '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'copy', str(dst)], check=True)
    return f'cropped to {CROP:g}x toward the top'


def clean(src, dst, crop=False, debug=None):
    src, dst = Path(src), Path(dst)
    if src.resolve() == dst.resolve():
        sys.exit('refusing to overwrite the original; give a different output path')
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() in VIDEO_EXT:
        return crop_video(src, dst) if crop else clean_video(src, dst, debug)
    return clean_image(src, dst, debug)


def clean_folder(folder, crop_names, force):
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
    crop_names = {Path(c).name.lower() for c in crop_names}
    done = skipped = 0
    for rel in files:
        src = folder / rel
        if src.parent.name == 'clean' or src.suffix.lower() not in IMAGE_EXT + VIDEO_EXT:
            continue
        if not src.is_file():
            print(f'  - {rel}: not made yet, skipped')
            continue
        dst = src.parent / 'clean' / src.name
        if dst.is_file() and not force and dst.stat().st_mtime >= src.stat().st_mtime:
            skipped += 1
            continue
        note = clean(src, dst, crop=src.name.lower() in crop_names)
        done += 1
        print(f'  {rel} -> {dst.relative_to(folder).as_posix()}: {note}', flush=True)
    print(f'Cleaned {done} file(s), {skipped} already clean. Originals untouched.')
    missing = crop_names - {Path(r).name.lower() for r in files}
    if missing:
        print(f'  ! --crop names not used by any shot: {", ".join(sorted(missing))}')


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
    ap.add_argument('--crop', nargs='*', default=None,
                    help='single file: crop instead of inpaint; --folder: the clip names to crop')
    ap.add_argument('--force', action='store_true', help='--folder: redo files that are already clean')
    ap.add_argument('--debug', help='single file: also save the mask')
    a = ap.parse_args()
    if a.folder:
        clean_folder(a.folder, a.crop or [], a.force)
    elif a.src and a.dst:
        print(f'{a.dst}: {clean(a.src, a.dst, crop=a.crop is not None, debug=a.debug)}')
    else:
        ap.error('give <src> <dst>, or --folder production/<slug>')


if __name__ == '__main__':
    main()
