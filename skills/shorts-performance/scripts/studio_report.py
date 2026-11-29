#!/usr/bin/env python3
"""Turn a YouTube Studio export into a Shorts performance report.

In YouTube Studio: Analytics > Advanced mode > Content: Shorts (or Content) > pick the date range >
Export current view > Comma-separated values. Unzip it and pass "Table data.csv".
Column names vary between Studio versions, so they are matched loosely; the report says which
columns it found.

Computes per video: views, engaged views, stayed-to-watch / viewed-vs-swiped %, average % viewed,
average view duration, subscribers / likes / shares per 1,000 views, and the series tag from the
title, e.g. "(Clever World #12)". It then compares each video with the channel median and groups by series.

Usage:  python studio_report.py "Table data.csv" [--out analytics/report-2026-12-31.md]
Standard library only.
"""
import argparse
import csv
import datetime as dt
import re
import statistics as st
from pathlib import Path

PATTERNS = {
    'id': r'^(content|video)$',
    'title': r'^video title$|^title$',
    'published': r'publish',
    'duration': r'^duration',
    'views': r'^views$',
    'engaged': r'engaged views',
    'stayed': r'swiped|stayed to watch',
    'apv': r'average percentage viewed',
    'avd': r'average view duration',
    'subs': r'^subscribers( gained)?$',
    'likes': r'^likes$',
    'shares': r'^shares$',
    'comments': r'comments',
}
SERIES_RE = re.compile(r'\(([^()#]+?)\s*#\s*\d+\)')


def num(v):
    if v is None:
        return None
    v = str(v).strip().replace(',', '').replace('%', '')
    if not v:
        return None
    if re.fullmatch(r'\d+:\d{2}(:\d{2})?', v):  # h:mm:ss or m:ss
        parts = [int(x) for x in v.split(':')]
        return float(parts[0] * 60 + parts[1] if len(parts) == 2 else parts[0] * 3600 + parts[1] * 60 + parts[2])
    try:
        return float(v)
    except ValueError:
        return None


def find_columns(header):
    cols = {}
    for key, pat in PATTERNS.items():
        for h in header:
            if re.search(pat, h.strip().lower()):
                cols[key] = h
                break
    return cols


def med(rows, key):
    vals = [r[key] for r in rows if r.get(key) is not None]
    return st.median(vals) if vals else None


def f(v, d=0, suf=''):
    return '-' if v is None else f'{v:,.{d}f}{suf}'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('table', help='"Table data.csv" from a Studio export')
    ap.add_argument('--out', help='Markdown output (default analytics/report-<today>.md)')
    a = ap.parse_args()

    raw = list(csv.DictReader(Path(a.table).open(encoding='utf-8-sig')))
    if not raw:
        raise SystemExit('No rows in the file.')
    cols = find_columns(raw[0].keys())
    if 'views' not in cols:
        raise SystemExit(f'No "Views" column found. Columns: {list(raw[0].keys())}')
    rows = []
    for r in raw:
        title = (r.get(cols.get('title', ''), '') or '').strip()
        if not title or title.lower() == 'total':
            continue
        row = {'title': title, 'id': r.get(cols.get('id', ''), ''), 'published': r.get(cols.get('published', ''), '')}
        for k in ('views', 'engaged', 'stayed', 'apv', 'avd', 'subs', 'likes', 'shares', 'comments', 'duration'):
            row[k] = num(r.get(cols[k])) if k in cols else None
        v = row['views'] or 0
        for k in ('subs', 'likes', 'shares'):
            row[f'{k}_per_1k'] = (row[k] / v * 1000) if row[k] is not None and v else None
        m = SERIES_RE.search(title)
        row['series'] = m.group(1).strip() if m else '(no series tag)'
        rows.append(row)
    rows.sort(key=lambda r: -(r['views'] or 0))
    n = len(rows)

    base = {k: med(rows, k) for k in ('views', 'stayed', 'apv', 'subs_per_1k', 'likes_per_1k', 'shares_per_1k')}
    out = Path(a.out) if a.out else Path('analytics') / f'report-{dt.date.today().isoformat()}.md'
    out.parent.mkdir(parents=True, exist_ok=True)
    L = [f'# Shorts performance report ({n} videos, {dt.date.today().isoformat()})', '',
         f'Columns found: {", ".join(f"{k}={v!r}" for k, v in cols.items())}', '',
         '## Channel medians', '', '| Views | Stayed to watch | Avg % viewed | Subs / 1k views | Likes / 1k | Shares / 1k |',
         '|---|---|---|---|---|---|',
         f'| {f(base["views"])} | {f(base["stayed"], 1, "%")} | {f(base["apv"], 1, "%")} | {f(base["subs_per_1k"], 2)} | '
         f'{f(base["likes_per_1k"], 1)} | {f(base["shares_per_1k"], 2)} |', '',
         '## Videos', '', '| Title | Views | Stayed % | Avg % viewed | Subs/1k | Signal |', '|---|---|---|---|---|---|']
    for r in rows:
        sig = []
        if r['stayed'] is not None and base['stayed'] is not None:
            sig.append('hook strong' if r['stayed'] >= base['stayed'] + 5 else 'hook weak' if r['stayed'] <= base['stayed'] - 5 else '')
        if r['apv'] is not None and base['apv'] is not None:
            sig.append('holds well' if r['apv'] >= base['apv'] + 10 else 'drops off' if r['apv'] <= base['apv'] - 10 else '')
        if r['subs_per_1k'] is not None and base['subs_per_1k']:
            sig.append('converts' if r['subs_per_1k'] >= 1.5 * base['subs_per_1k'] else '')
        L.append(f'| {r["title"][:70]} | {f(r["views"])} | {f(r["stayed"], 1)} | {f(r["apv"], 1)} | '
                 f'{f(r["subs_per_1k"], 2)} | {", ".join(s for s in sig if s) or "-"} |')
    groups = {}
    for r in rows:
        groups.setdefault(r['series'], []).append(r)
    L += ['', '## By series', '', '| Series | Videos | Median views | Median stayed % | Median avg % viewed | Median subs/1k |',
          '|---|---|---|---|---|---|']
    for g, rs in sorted(groups.items(), key=lambda kv: -(med(kv[1], 'views') or 0)):
        flag = ' (under 3 videos)' if len(rs) < 3 else ''
        L.append(f'| {g}{flag} | {len(rs)} | {f(med(rs, "views"))} | {f(med(rs, "stayed"), 1)} | {f(med(rs, "apv"), 1)} | '
                 f'{f(med(rs, "subs_per_1k"), 2)} |')
    L += ['', 'Signals compare each video with this channel\'s own medians (hook: stayed to watch +/-5 points; '
          'retention: average % viewed +/-10 points; conversion: 1.5x median subs per 1k views). '
          'Judge series on 5+ videos, not single uploads.']
    out.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('\n'.join(L))
    print(f'\nWrote {out}')


if __name__ == '__main__':
    main()
