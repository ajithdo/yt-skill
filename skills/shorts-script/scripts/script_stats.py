#!/usr/bin/env python3
"""Measure a Shorts script: words, estimated length, first-line length, longest sentence, caption phrases.

Reads the ```narration block from script.md (or the whole file if there is none).
Usage: python script_stats.py production/001-slug/script.md [--wpm 170]
Standard library only.
"""
import argparse
import re
import sys
from pathlib import Path


def narration_text(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    m = re.search(r'```narration\s*\n(.*?)```', text, flags=re.S)
    return (m.group(1) if m else text).strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script')
    ap.add_argument('--wpm', type=float, default=170.0, help='speaking speed for the estimate (default 170)')
    a = ap.parse_args()

    text = narration_text(a.script)
    if not text:
        sys.exit('No narration found.')
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-]*", text)
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text) if s.strip()]
    first = sentences[0] if sentences else ''
    longest = max(sentences, key=lambda s: len(s.split())) if sentences else ''
    est = len(words) / a.wpm * 60
    print(f'Words:              {len(words)}')
    print(f'Estimated length:   {est:.0f} s at {a.wpm:.0f} wpm')
    print(f'Sentences:          {len(sentences)}')
    print(f'First line:         {len(first.split())} words -> "{first[:90]}"')
    print(f'Longest sentence:   {len(longest.split())} words')
    marker = re.search(r'\b(you see|meaning|but)\b', text, flags=re.I)
    print('Reveal marker:      ' + (f'yes ("{marker.group(1)}")' if marker else 'none found'))
    warnings = []
    if len(first.split()) > 15:
        warnings.append('First line is over 15 words; tighten the hook.')
    if len(longest.split()) > 25:
        warnings.append('A sentence is over 25 words; split it so captions and shots keep up.')
    if est < 20:
        warnings.append('Under 20 s: probably too thin for a payoff.')
    if est > 65:
        warnings.append('Over 65 s: only worth it for a strong story with a late twist.')
    if re.search(r'\b(subscribe|in this video|let\'s)\b', text, flags=re.I):
        warnings.append('Remove "subscribe" / "in this video" / "let\'s" filler.')
    for w in warnings:
        print('WARNING:', w)
    if not warnings:
        print('OK: within the playbook ranges.')


if __name__ == '__main__':
    main()
