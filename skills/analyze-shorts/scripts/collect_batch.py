#!/usr/bin/env python3
"""Gather metadata and Gemini notes for a batch of analysed Shorts into one dataset.

Reads <dir>/<video-id>/ folders produced by watch_batch.py and writes:
  <dir>/batch-data.csv    one row per Short: views, likes, comments, length, age, views/day,
                          like %, comments per million, dubbed caption tracks, frames,
                          Gemini model/status, transcript words, words per minute, opening line
  <dir>/batch-data.json   the same rows as JSON
  <dir>/batch-gemini.md   every Gemini answer in one file, for reading in one pass

Words per minute is calculated here from Gemini's transcript (words / video length);
Gemini's own wpm estimates have been unreliable. Standard library only.
"""
import argparse
import csv
import datetime as dt
import json
import re
from pathlib import Path

ENGINE_RE = re.compile(r'Engine:\*\* (\S+) \((\w+)\)')
FIELDS = ['video_id', 'url', 'title', 'upload_date', 'age_days', 'views', 'likes', 'comments', 'duration_s',
          'views_per_day', 'like_pct', 'comments_per_million', 'dub_tracks', 'frames', 'gemini_model',
          'gemini_status', 'transcript_words', 'words_per_min', 'opening_line']


def read_ids(args, root):
    if args.list:
        ids = []
        for line in Path(args.list).read_text(encoding='utf-8-sig').splitlines():
            line = line.strip()
            if line and not line.startswith('#'):
                m = re.search(r'(?:shorts/|youtu\.be/|[?&]v=)([A-Za-z0-9_-]{11})', line)
                ids.append(m.group(1) if m else line)
        return ids
    return sorted(p.name for p in root.iterdir() if p.is_dir() and any(p.glob('watch-*')))


def latest_info(folder):
    runs = sorted(folder.glob('watch-*'), key=lambda p: p.stat().st_mtime, reverse=True)
    for run in runs:
        hits = list(run.glob('download/*/video.info.json')) + list(run.glob('download/video.info.json'))
        if hits:
            frames = len(list((run / 'frames').glob('frame_*.jpg')))
            return json.loads(hits[0].read_text(encoding='utf-8')), frames
    return None, 0


def transcript_sentences(answer):
    """Pull the narration lines from the last '(0)' section of a Gemini answer."""
    blocks = re.findall(r'#{2,4}\s*\(0\)[^\n]*\n(.*?)(?:\n---|\n#{2,4}\s)', answer + '\n---', flags=re.S)
    if not blocks:
        return []
    out = []
    for line in blocks[-1].splitlines():
        s = line.strip()
        if not s.startswith(('*', '-', '[', '0')):
            continue
        s = re.sub(r'^[\*\-]\s*', '', s)
        s = s.replace('**', '')
        s = re.sub(r'^\[?\d{1,2}:\d{2}(?:\s*[-–]\s*\d{1,2}:\d{2})?\]?\s*[:–-]?\s*', '', s)
        s = re.sub(r'\*?\(Note:.*?\)\*?', '', s).strip().strip('"').strip()
        if s:
            out.append(s)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dir', default='research/video-analysis')
    ap.add_argument('--list', help='URL list file, to keep its order (default: every analysed sub-folder)')
    ap.add_argument('--snapshot', help='date the views were collected, YYYY-MM-DD (default: today, UTC)')
    ap.add_argument('--prefix', default='batch', help='output file prefix (default: batch)')
    a = ap.parse_args()

    root = Path(a.dir)
    snap = dt.date.fromisoformat(a.snapshot) if a.snapshot else dt.datetime.now(dt.timezone.utc).date()
    rows, notes = [], []
    for vid in read_ids(a, root):
        folder = root / vid
        info, frames = latest_info(folder)
        g_path = folder / 'gemini-audio.md'
        g = g_path.read_text(encoding='utf-8-sig', errors='replace') if g_path.is_file() else ''
        eng = ENGINE_RE.search(g)
        answer = g.split('## Answer (from Gemini)', 1)[1] if '## Answer (from Gemini)' in g else ''
        answer = re.sub(r'_These are Gemini.*?directly\._', '', answer, flags=re.S).strip()
        sents = transcript_sentences(answer)
        words = sum(len(s.split()) for s in sents) or None
        row = dict.fromkeys(FIELDS, '')
        row.update(video_id=vid, url=f'https://www.youtube.com/shorts/{vid}', frames=frames,
                   gemini_model=eng.group(1) if eng else '', gemini_status=eng.group(2) if eng else 'missing',
                   transcript_words=words or '', opening_line=(sents[0][:120] if sents else ''))
        if info:
            up = info.get('upload_date') or ''
            age = max(1, (snap - dt.datetime.strptime(up, '%Y%m%d').date()).days) if up else ''
            views, likes, comments = info.get('view_count'), info.get('like_count'), info.get('comment_count')
            dur = info.get('duration')
            row.update(title=info.get('title', ''), upload_date=f'{up[:4]}-{up[4:6]}-{up[6:]}' if up else '',
                       age_days=age, views=views, likes=likes, comments=comments, duration_s=dur,
                       views_per_day=round(views / age) if views and age else '',
                       like_pct=round(likes / views * 100, 2) if views and likes else '',
                       comments_per_million=round(comments / views * 1e6) if views and comments else '',
                       dub_tracks=sum(1 for k in (info.get('automatic_captions') or {}) if k.endswith('-orig')),
                       words_per_min=round(words / dur * 60) if words and dur else '')
        rows.append(row)
        head = f"{vid} | {row['title']} | {row['duration_s']}s | {row['views']} views | Gemini: {row['gemini_model']} ({row['gemini_status']})"
        notes.append(f'\n\n######## {head}\n\n{answer or "(no Gemini answer)"}')
        print(f"{vid:12} views={row['views']!s:>10} len={row['duration_s']!s:>3}s words={row['transcript_words']!s:>4} "
              f"wpm={row['words_per_min']!s:>4} frames={frames:>3} gemini={row['gemini_status']}")

    out_csv = root / f'{a.prefix}-data.csv'
    with out_csv.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    (root / f'{a.prefix}-data.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    (root / f'{a.prefix}-gemini.md').write_text(''.join(notes), encoding='utf-8')
    print(f'\nWrote {out_csv}, {a.prefix}-data.json and {a.prefix}-gemini.md ({len(rows)} Shorts, snapshot {snap})')
    print('Note: check transcript_words by eye for any Short whose Gemini transcript repeats or merges lines.')


if __name__ == '__main__':
    main()
