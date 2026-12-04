#!/usr/bin/env python3
"""Sharp exemplar fill (Criminisi-style), used by clean_marks.py.

It fills a hole with real patches copied from right next to it, so the result keeps the surrounding
texture instead of a blur. An optional guide image steers which patch goes where, so edges like a rock
rim or a plank line carry straight through the hole. A guide can be, for example, the colours that
un-blending recovered under a mark, or a smooth inpaint.

    from patch_fill import fill
    out = fill(img_float32, hole_bool, guide=None, lam=0.6, half=4, win=56)

- half: patch radius (4 means 9x9 patches).
- win: how far away (px) source patches may come from.
- lam: how strongly the guide steers the choice (0 means texture match only).
"""
import cv2
import numpy as np


def fill(img, hole, guide=None, lam=0.6, half=4, win=56):
    img = img.astype(np.float32).copy()
    hole = hole.astype(bool).copy()
    if not hole.any():
        return img
    ys, xs = np.nonzero(hole)
    m = half + win + 4
    y0, y1 = max(ys.min() - m, 0), min(ys.max() + m + 1, img.shape[0])
    x0, x1 = max(xs.min() - m, 0), min(xs.max() + m + 1, img.shape[1])
    I = img[y0:y1, x0:x1]
    H = hole[y0:y1, x0:x1]
    G = cv2.GaussianBlur((guide if guide is not None else img)[y0:y1, x0:x1].astype(np.float32), (0, 0), 2.0)
    L = cv2.GaussianBlur(I, (0, 0), 2.0)           # low-pass of the image, compared with the guide
    conf = (~H).astype(np.float32)
    P = 2 * half + 1
    h, w = H.shape
    while H.any():
        front = H & (cv2.dilate((~H).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
        cm = cv2.boxFilter(conf, -1, (P, P), normalize=True)
        gy, gx = np.gradient(cv2.cvtColor(np.clip(G, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32))
        data = np.hypot(gx, gy) / 255.0
        pri = np.where(front, cm * (data + 0.05), -1)
        py, px = np.unravel_index(int(np.argmax(pri)), pri.shape)
        py, px = int(np.clip(py, half, h - half - 1)), int(np.clip(px, half, w - half - 1))
        tI = I[py - half:py + half + 1, px - half:px + half + 1]
        tH = H[py - half:py + half + 1, px - half:px + half + 1]
        tG = G[py - half:py + half + 1, px - half:px + half + 1]
        sy0, sy1 = max(py - win, half), min(py + win, h - half - 1)
        sx0, sx1 = max(px - win, half), min(px + win, w - half - 1)
        win_I = I[sy0 - half:sy1 + half + 1, sx0 - half:sx1 + half + 1]
        win_L = L[sy0 - half:sy1 + half + 1, sx0 - half:sx1 + half + 1]
        win_H = H[sy0 - half:sy1 + half + 1, sx0 - half:sx1 + half + 1]
        known = (~tH).astype(np.float32)
        cost = np.zeros((sy1 - sy0 + 1, sx1 - sx0 + 1), np.float32)
        if known.sum() > 0:
            cost += cv2.matchTemplate(win_I, tI, cv2.TM_SQDIFF, mask=np.repeat(known[..., None], 3, 2))
        if tH.any() and lam > 0:
            cost += lam * cv2.matchTemplate(win_L, tG, cv2.TM_SQDIFF, mask=np.repeat(tH.astype(np.float32)[..., None], 3, 2))
        bad = cv2.boxFilter(win_H.astype(np.float32), -1, (P, P), normalize=False, borderType=cv2.BORDER_CONSTANT)
        bad = bad[half:-half, half:-half] > 0      # source patches must lie wholly outside the hole
        cost[~np.isfinite(cost)] = np.inf
        if (~bad & np.isfinite(cost)).any():
            cost[bad] = np.inf
        # else (hole wider than the search window): fall back to patches that touch the hole
        by, bx = np.unravel_index(int(np.argmin(cost)), cost.shape)
        sy, sx = sy0 + by, sx0 + bx
        src = I[sy - half:sy + half + 1, sx - half:sx + half + 1]
        tI[tH] = src[tH]
        conf[py - half:py + half + 1, px - half:px + half + 1][tH] = cm[py, px]
        L[py - half:py + half + 1, px - half:px + half + 1][tH] = \
            cv2.GaussianBlur(I, (0, 0), 2.0)[py - half:py + half + 1, px - half:px + half + 1][tH]
        tH[:] = False
    img[y0:y1, x0:x1] = I
    return img
