#!/usr/bin/env python3
"""Word-timed captions for a Short's voiceover.

1. Transcribes the voiceover locally with faster-whisper (word timestamps).
2. If --script is given, aligns the recognised words to the script's exact words, so captions
   show your spelling and the word list matches the narration one-to-one (assemble.py relies on this).
3. Groups words into 2-3 word phrases and writes:
     words.json     [{"word", "start", "end"}, ...]
     phrases.json   [{"text", "start", "end"}, ...]
     captions.ass   styled captions (white bold, dark outline, just below centre) for burning in

Install once:  python -m pip install faster-whisper     (model downloads on first use; small.en ~ 480 MB)
Usage:
  python captions.py production/001-slug/voice.wav --script production/001-slug/script.md
  python captions.py voice.wav --words words.json          # rebuild phrases/ASS without transcribing
"""
import argparse
import difflib
import json
import re
import sys
from pathlib import Path

PUNCT_END = re.compile(r'[.,!?;:—…]$')


def norm(w):
    return re.sub(r"[^a-z0-9']", '', w.lower().replace('’', "'"))


def narration_tokens(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    m = re.search(r'```narration\s*\n(.*?)```', text, flags=re.S)
    return re.findall(r'\S+', (m.group(1) if m else text))


def transcribe(audio, model_name, language):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit('faster-whisper is missing. Install with:  python -m pip install faster-whisper')
    model = WhisperModel(model_name, device='cpu', compute_type='int8')
    segments, _ = model.transcribe(str(audio), word_timestamps=True, language=language or None, beam_size=5)
    words = []
    for seg in segments:
        for w in seg.words or []:
            if w.word.strip():
                words.append({'word': w.word.strip(), 'start': round(w.start, 3), 'end': round(w.end, 3)})
    return words


def align(asr, script_tokens):
    """Return one timed entry per script token, timed from the matching recognised words."""
    a = [norm(w['word']) for w in asr]
    b = [norm(t) for t in script_tokens]
    out = [None] * len(script_tokens)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
            for k in range(j2 - j1):
                src = asr[i1 + k]
                out[j1 + k] = {'word': script_tokens[j1 + k], 'start': src['start'], 'end': src['end']}
        elif tag == 'replace':  # spread script words across the recognised span
            s, e = asr[i1]['start'], asr[i2 - 1]['end']
            n = j2 - j1
            for k in range(n):
                out[j1 + k] = {'word': script_tokens[j1 + k], 'start': round(s + (e - s) * k / n, 3),
                               'end': round(s + (e - s) * (k + 1) / n, 3)}
        # 'insert' (script words the recogniser missed) are filled below; 'delete' (extra ASR words) dropped
    for j, item in enumerate(out):
        if item is None:
            prev_end = next((out[k]['end'] for k in range(j - 1, -1, -1) if out[k]), 0.0)
            nxt = next((out[k]['start'] for k in range(j + 1, len(out)) if out[k]), prev_end + 0.3)
            out[j] = {'word': script_tokens[j], 'start': round(prev_end, 3), 'end': round(max(nxt, prev_end + 0.05), 3)}
    matched = sum(j2 - j1 for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag == 'equal')
    return out, matched


def group_phrases(words, max_words, max_chars, gap):
    phrases, cur = [], []
    for i, w in enumerate(words):
        if cur:
            text = ' '.join(x['word'] for x in cur + [w])
            pause = w['start'] - cur[-1]['end']
            if len(cur) >= max_words or len(text) > max_chars or pause > gap or PUNCT_END.search(cur[-1]['word']):
                phrases.append(cur)
                cur = []
        cur.append(w)
    if cur:
        phrases.append(cur)
    return [{'text': ' '.join(x['word'] for x in p), 'start': p[0]['start'], 'end': p[-1]['end']} for p in phrases]


def ass_time(t):
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f'{int(h)}:{int(m):02d}:{s:05.2f}'


def write_ass(phrases, path, font, size, margin_v, outline, uppercase):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00101010,&H96000000,-1,0,0,0,100,100,0,0,1,{outline},3,2,70,70,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for i, p in enumerate(phrases):
        end = phrases[i + 1]['start'] if i + 1 < len(phrases) else p['end'] + 0.4
        end = max(end, p['start'] + 0.25)
        text = p['text'].replace('\\', '').replace('{', '(').replace('}', ')')
        text = text.upper() if uppercase else text
        lines.append(f'Dialogue: 0,{ass_time(p["start"])},{ass_time(end)},Caption,,0,0,0,,{text}')
    Path(path).write_text(head + '\n'.join(lines) + '\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio', help='voiceover audio (voice.wav)')
    ap.add_argument('--script', help='script.md: align captions to its exact words (recommended)')
    ap.add_argument('--words', help='use an existing words.json instead of transcribing')
    ap.add_argument('--model', default='small.en', help='faster-whisper model (tiny.en, base.en, small.en, medium.en)')
    ap.add_argument('--language', default='en', help='language code, or "" to auto-detect')
    ap.add_argument('--out-dir', help='output folder (default: beside the audio)')
    ap.add_argument('--max-words', type=int, default=3)
    ap.add_argument('--max-chars', type=int, default=18)
    ap.add_argument('--gap', type=float, default=0.35, help='start a new caption after a pause this long (s)')
    ap.add_argument('--font', default='Arial')
    ap.add_argument('--size', type=int, default=82)
    ap.add_argument('--margin-v', type=int, default=700, help='pixels from the bottom of a 1920-high frame')
    ap.add_argument('--outline', type=int, default=5)
    ap.add_argument('--uppercase', action='store_true')
    a = ap.parse_args()

    audio = Path(a.audio)
    out_dir = Path(a.out_dir) if a.out_dir else audio.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    if a.words:
        words = json.loads(Path(a.words).read_text(encoding='utf-8'))
        print(f'Loaded {len(words)} words from {a.words}')
    else:
        print(f'Transcribing {audio} with faster-whisper ({a.model}) ...', flush=True)
        words = transcribe(audio, a.model, a.language)
        print(f'Recognised {len(words)} words')
        if a.script:
            tokens = narration_tokens(a.script)
            words, matched = align(words, tokens)
            print(f'Aligned to {len(tokens)} script words ({matched} exact matches, '
                  f'{len(tokens) - matched} adjusted). Check the voice if many were adjusted.')
        (out_dir / 'words.json').write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding='utf-8')

    phrases = group_phrases(words, a.max_words, a.max_chars, a.gap)
    (out_dir / 'phrases.json').write_text(json.dumps(phrases, ensure_ascii=False, indent=1), encoding='utf-8')
    write_ass(phrases, out_dir / 'captions.ass', a.font, a.size, a.margin_v, a.outline, a.uppercase)
    dur = words[-1]['end'] - words[0]['start'] if words else 0
    print(f'Wrote words.json, phrases.json and captions.ass in {out_dir} '
          f'({len(phrases)} captions, {len(words)} words over {dur:.1f} s'
          + (f', {len(words) / dur * 60:.0f} wpm)' if dur else ')'))


if __name__ == '__main__':
    main()
