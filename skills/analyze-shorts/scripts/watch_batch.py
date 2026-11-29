#!/usr/bin/env python3
"""Collect research evidence from YouTube Shorts.

For each Short, writes to <out>/<video-id>/:
  frames-report.md   frame list with timestamps + caption transcript (local engine)
  watch-*/frames/    frame images for the agent to view
  gemini-audio.md    Gemini's timestamped notes on narration, music, sound effects, pacing
  gemini-errors.log  why each Gemini model failed, if any did
and appends a row to <out>/index.csv.

The downloaded video copy is deleted as soon as frames are extracted.
Uses the vendored claude-video scripts (../vendor/claude-video/scripts/watch.py).
Standard library only.
"""
import argparse
import csv
import datetime as dt
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WATCH = HERE.parent / 'vendor' / 'claude-video' / 'scripts' / 'watch.py'

DEFAULT_MODELS = ['gemini-3.8-flash', 'gemini-3.6-flash', 'gemini-3.7-flash', 'gemini-3.5-flash-lite']

AUDIO_QUESTION = (
    'Analyse the AUDIO and pacing of this YouTube Short for a creator studying its craft. With MM:SS timestamps, report: '
    '(0) the full narration word for word, one line per sentence, each with its timestamp; '
    '(1) narration: voice impression (gender, age range, accent), tone, energy, speaking speed in words per minute; '
    '(2) background music: present or not, mood/genre, tempo, where it starts, changes or stops; '
    '(3) every sound effect: when, what it sounds like, and what on-screen action it accompanies; '
    '(4) silences or audio drops used for emphasis; (5) whether cuts land on beats or on spoken words; '
    '(6) how it ends: last line, last sound, and whether the end flows back into the start for a loop; '
    '(7) your count of distinct shots. Mark anything you are unsure of as uncertain.'
)

MEDIA_EXT = {'.mp4', '.webm', '.mkv', '.m4a', '.part', '.mov', '.opus'}
ID_RE = re.compile(r'(?:shorts/|youtu\.be/|[?&]v=|live/)([A-Za-z0-9_-]{11})')


def video_id(text):
    text = text.strip()
    if re.fullmatch(r'[A-Za-z0-9_-]{11}', text):
        return text
    m = ID_RE.search(text)
    return m.group(1) if m else None


def read_list(path):
    items = []
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            items.append(line)
    return items


def run_watch(args, env, out_file, dry_run):
    cmd = [sys.executable, str(WATCH), *args]
    if dry_run:
        print('  [dry-run]', ' '.join(f'"{a}"' if ' ' in a else a for a in cmd))
        return 0
    proc = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=None)
    out_file.write_bytes(proc.stdout)
    return proc.returncode


def delete_media(folder):
    removed = 0
    for p in folder.rglob('*'):
        if p.is_file() and p.suffix.lower() in MEDIA_EXT and 'download' in p.relative_to(folder).parts:
            try:
                p.unlink()
                removed += 1
            except OSError as exc:
                print(f'  could not delete {p}: {exc}', file=sys.stderr)
    return removed


def latest_run(folder):
    runs = sorted((p for p in folder.glob('watch-*') if p.is_dir()), key=lambda p: p.stat().st_mtime)
    return runs[-1] if runs else None


def gemini_reason(report):
    try:
        for line in report.read_text(encoding='utf-8-sig', errors='replace').splitlines():
            if line.startswith('- Gemini '):
                return line
    except OSError:
        pass
    return ''


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('urls', nargs='*', help='Shorts URLs or 11-character video IDs')
    ap.add_argument('--list', help='text file with one URL per line (# lines are skipped)')
    ap.add_argument('--out', default='research/video-analysis', help='output folder (default: research/video-analysis)')
    ap.add_argument('--no-frames', action='store_true', help='skip frames + captions')
    ap.add_argument('--no-audio', action='store_true', help='skip the Gemini audio report')
    ap.add_argument('--resolution', type=int, default=512, help='frame width in pixels (default 512)')
    ap.add_argument('--sub-lang', default='en', help='caption language (default en; dubbed channels need this)')
    ap.add_argument('--models', default=','.join(DEFAULT_MODELS), help='Gemini models to try in order, comma-separated')
    ap.add_argument('--delay', type=int, default=20, help='seconds to pause between videos (default 20)')
    ap.add_argument('--dry-run', action='store_true', help='print the commands without running them')
    a = ap.parse_args()

    items = list(a.urls)
    if a.list:
        items += read_list(a.list)
    if not items:
        ap.error('give one or more URLs, or --list FILE')
    if not WATCH.is_file():
        sys.exit(f'watch.py not found at {WATCH}')

    out_root = Path(a.out)
    out_root.mkdir(parents=True, exist_ok=True)
    index = out_root / 'index.csv'
    if not index.exists():
        with index.open('w', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow(['video_id', 'url', 'collected_at', 'frames', 'frames_ok', 'audio_ok', 'audio_model'])

    base_env = dict(os.environ, PYTHONIOENCODING='utf-8')
    models = [m.strip() for m in a.models.split(',') if m.strip()]

    for n, raw in enumerate(items, 1):
        vid = video_id(raw)
        if not vid:
            print(f'Skipping (not a YouTube link): {raw}', file=sys.stderr)
            continue
        folder = out_root / vid
        folder.mkdir(parents=True, exist_ok=True)
        print(f'\n[{n}/{len(items)}] {vid}', flush=True)
        frames_ok, audio_ok, frame_count, audio_model = 'skipped', 'skipped', 0, ''

        if not a.no_frames:
            print('  frames + captions (local) ...', flush=True)
            rc = run_watch([f'https://www.youtube.com/shorts/{vid}', '--engine', 'local', '--detail', 'balanced',
                            '--resolution', str(a.resolution), '--sub-lang', a.sub_lang, '--out-dir', str(folder)],
                           base_env, folder / 'frames-report.md', a.dry_run)
            frames_ok = rc == 0
            if not a.dry_run:
                removed = delete_media(folder)
                run = latest_run(folder)
                frame_count = len(list((run / 'frames').glob('frame_*.jpg'))) if run else 0
                print(f'  frames saved: {frame_count} (deleted {removed} downloaded media file(s))', flush=True)

        if not a.no_audio:
            report = folder / 'gemini-audio.md'
            audio_ok = False
            for i, model in enumerate(models):
                print(f'  audio + pacing (Gemini: {model}) ...', flush=True)
                env = dict(base_env, WATCH_GEMINI_MODEL=model)
                rc = run_watch([f'https://www.youtube.com/watch?v={vid}', '--engine', 'gemini', '--question', AUDIO_QUESTION],
                               env, report, a.dry_run)
                if rc == 0:
                    audio_ok, audio_model = True, model
                    break
                reason = gemini_reason(report)
                with (folder / 'gemini-errors.log').open('a', encoding='utf-8') as log:
                    log.write(f'{dt.datetime.now().isoformat(timespec="seconds")} {model} : {reason}\n')
                if 'Gemini auth' in reason:
                    print('  Gemini rejected the API key; check ~/.config/watch/.env', file=sys.stderr)
                    break
                why = ('is out of quota for today (HTTP 429)' if 'HTTP 429' in reason
                       else 'is overloaded (HTTP 503)' if 'HTTP 503' in reason else 'failed (see gemini-errors.log)')
                if i < len(models) - 1:
                    print(f'  {model} {why}; trying the next model in 15 seconds ...', flush=True)
                    time.sleep(15)
            if not audio_ok and not a.dry_run:
                print('  Gemini audio failed on every model; rerun later with --no-frames.', flush=True)

        if not a.dry_run:
            with index.open('a', newline='', encoding='utf-8') as f:
                csv.writer(f).writerow([vid, f'https://www.youtube.com/shorts/{vid}',
                                        dt.datetime.now().isoformat(timespec='seconds'),
                                        frame_count, frames_ok, audio_ok, audio_model])
        if n < len(items) and not a.dry_run:
            time.sleep(a.delay)

    print(f'\nDone. Results are in {out_root.resolve()}')


if __name__ == '__main__':
    main()
