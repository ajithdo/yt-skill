#!/usr/bin/env python3
"""Compute comparison statistics for a batch of Shorts.

Inputs:
  --data    batch-data.csv from collect_batch.py
  --coding  optional CSV you (the agent) fill in after viewing the contact sheets:
            video_id plus any categorical columns, e.g. tone, format, hook_type, ending, overlays, branding.
            See reference/coding-guide.md for the standard columns and values.
Output: a Markdown report (default <data folder>/batch-stats.md) with
  - overall medians and ranges (views, length, words per minute)
  - Spearman rank correlations: views vs length, age, words per minute
  - top 5 vs bottom 5 by views
  - for each coding column: counts and medians per group (groups under 3 Shorts are flagged)
Standard library only. Small samples: treat every result as a pattern to test, not a rule.
"""
import argparse
import csv
import statistics as st
from pathlib import Path


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def ranks(vals):
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    r = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spearman(xs, ys):
    pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(pairs) < 5:
        return None, len(pairs)
    rx, ry = ranks([p[0] for p in pairs]), ranks([p[1] for p in pairs])
    mx, my = st.mean(rx), st.mean(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5
    sy = sum((b - my) ** 2 for b in ry) ** 0.5
    return (cov / (sx * sy) if sx and sy else None), len(pairs)


def med(rows, key):
    vals = [num(r.get(key)) for r in rows]
    vals = [v for v in vals if v is not None]
    return st.median(vals) if vals else None


def fmt_views(v):
    return '-' if v is None else (f'{v / 1e6:.1f}M' if v >= 1e6 else f'{v / 1e3:.0f}K')


def fmt(v, digits=0, suffix=''):
    return '-' if v is None else f'{v:.{digits}f}{suffix}'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--data', default='research/video-analysis/batch-data.csv')
    ap.add_argument('--coding', help='CSV with video_id + categorical columns')
    ap.add_argument('--out', help='Markdown output path (default: batch-stats.md beside --data)')
    a = ap.parse_args()

    data_path = Path(a.data)
    rows = list(csv.DictReader(data_path.open(encoding='utf-8-sig')))
    coding_cols = []
    if a.coding:
        coded = {r['video_id']: r for r in csv.DictReader(Path(a.coding).open(encoding='utf-8-sig'))}
        coding_cols = [c for c in next(iter(coded.values())).keys() if c != 'video_id'] if coded else []
        missing = [r['video_id'] for r in rows if r['video_id'] not in coded]
        for r in rows:
            r.update({c: (coded.get(r['video_id'], {}).get(c) or '').strip() for c in coding_cols})
    else:
        missing = []

    rows = [r for r in rows if num(r.get('views')) is not None]
    rows.sort(key=lambda r: -num(r['views']))
    n = len(rows)
    L = [f'# Batch statistics ({n} Shorts)', '',
         f'Source: `{data_path.name}`' + (f' + `{Path(a.coding).name}`' if a.coding else ''), '']
    if missing:
        L += [f'Not coded: {", ".join(missing)}', '']

    wpms = [num(r['words_per_min']) for r in rows if num(r.get('words_per_min'))]
    views = [num(r['views']) for r in rows]
    L += ['## Overall', '',
          '| Measure | Value |', '|---|---|',
          f'| Median views | {fmt_views(med(rows, "views"))} (range {fmt_views(min(views))}–{fmt_views(max(views))}) |',
          f'| Median length | {fmt(med(rows, "duration_s"), 0, " s")} |',
          f'| Median age at collection | {fmt(med(rows, "age_days"), 0, " days")} |',
          f'| Median like rate | {fmt(med(rows, "like_pct"), 1, "%")} |',
          f'| Median comments per million views | {fmt(med(rows, "comments_per_million"))} |',
          (f'| Words per minute | median {st.median(wpms):.0f}, range {min(wpms):.0f}–{max(wpms):.0f} ({len(wpms)} Shorts) |'
           if wpms else '| Words per minute | no transcripts |'), '']

    L += ['## Rank correlations with views (Spearman)', '', '| Against | rho | Shorts |', '|---|---|---|']
    for key, label in [('duration_s', 'Length'), ('age_days', 'Age at collection'), ('words_per_min', 'Words per minute'),
                       ('like_pct', 'Like rate')]:
        rho, k = spearman(views, [num(r.get(key)) for r in rows])
        L.append(f'| {label} | {fmt(rho, 2) if rho is not None else "too few"} | {k} |')
    L += ['', 'Rough guide: |rho| under 0.3 weak, 0.3–0.6 moderate, over 0.6 strong. With 20 Shorts, anything under ~0.45 can be chance.', '']

    k = min(5, n // 2)
    if k:
        top, bot = rows[:k], rows[-k:]
        L += [f'## Top {k} vs bottom {k} by views', '', f'| Measure | Top {k} | Bottom {k} |', '|---|---|---|',
              f'| Median views | {fmt_views(med(top, "views"))} | {fmt_views(med(bot, "views"))} |',
              f'| Median length | {fmt(med(top, "duration_s"), 0, " s")} | {fmt(med(bot, "duration_s"), 0, " s")} |',
              f'| Median words per minute | {fmt(med(top, "words_per_min"))} | {fmt(med(bot, "words_per_min"))} |',
              f'| Median like rate | {fmt(med(top, "like_pct"), 1, "%")} | {fmt(med(bot, "like_pct"), 1, "%")} |',
              f'| Shorts | {", ".join(r["video_id"] for r in top)} | {", ".join(r["video_id"] for r in bot)} |', '']

    for col in coding_cols:
        groups = {}
        for r in rows:
            groups.setdefault(r.get(col) or '(blank)', []).append(r)
        L += [f'## By `{col}`', '', '| Group | Shorts | Median views | Median length | Median like rate | Median comments/M |',
              '|---|---|---|---|---|---|']
        for g, rs in sorted(groups.items(), key=lambda kv: -(med(kv[1], 'views') or 0)):
            flag = ' (small group)' if len(rs) < 3 else ''
            L.append(f'| {g}{flag} | {len(rs)} | {fmt_views(med(rs, "views"))} | {fmt(med(rs, "duration_s"), 0, " s")} | '
                     f'{fmt(med(rs, "like_pct"), 1, "%")} | {fmt(med(rs, "comments_per_million"))} |')
        L.append('')

    out = Path(a.out) if a.out else data_path.with_name('batch-stats.md')
    out.write_text('\n'.join(L), encoding='utf-8')
    print('\n'.join(L))
    print(f'\nWrote {out}')


if __name__ == '__main__':
    main()
