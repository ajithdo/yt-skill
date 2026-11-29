#!/usr/bin/env python3
"""Generate the voiceover WAV for a Short from script.md's ```narration block, using Kokoro.

Kokoro is a free, local, Apache-2.0 text-to-speech model (https://github.com/hexgrad/kokoro).
Install once:  python -m pip install "kokoro>=0.9.4" soundfile
Also install espeak-ng (used for unusual words): Windows MSI from the espeak-ng GitHub releases,
macOS `brew install espeak-ng`, Linux `apt install espeak-ng`.
The model (~330 MB) and voices download from Hugging Face on first use.

Usage:
  python tts.py production/001-slug/script.md                    -> production/001-slug/voice.wav
  python tts.py script.md --voice am_michael --speed 1.05 --lang a
Voices: e.g. am_michael, am_adam (US male), af_heart, af_bella (US female), bm_george (UK male).
See the VOICES list on the Kokoro-82M Hugging Face page. lang: a = US English, b = UK English, h = Hindi.
"""
import argparse
import re
import sys
from pathlib import Path

SAMPLE_RATE = 24000


def narration_lines(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    m = re.search(r'```narration\s*\n(.*?)```', text, flags=re.S)
    body = (m.group(1) if m else text).strip()
    return [ln.strip() for ln in body.splitlines() if ln.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script', help='script.md with a ```narration block')
    ap.add_argument('--out', help='output WAV (default: voice.wav beside the script)')
    ap.add_argument('--voice', default='am_michael')
    ap.add_argument('--lang', default='a', help='Kokoro language code (a=US English, b=UK English, h=Hindi)')
    ap.add_argument('--speed', type=float, default=1.0, help='1.0 = normal; 1.05-1.1 for a brisker read')
    ap.add_argument('--pause', type=float, default=0.12, help='seconds of silence between lines (default 0.12)')
    a = ap.parse_args()

    try:
        import numpy as np
        import soundfile as sf
        from kokoro import KPipeline
    except ImportError as exc:
        sys.exit(f'Missing package ({exc.name}). Install with:  python -m pip install "kokoro>=0.9.4" soundfile\n'
                 'If pip fails on a very new Python, install Python 3.12 and use it for this step.')

    lines = narration_lines(a.script)
    if not lines:
        sys.exit('No narration text found.')
    out = Path(a.out) if a.out else Path(a.script).with_name('voice.wav')

    pipeline = KPipeline(lang_code=a.lang)
    gap = np.zeros(int(SAMPLE_RATE * a.pause), dtype=np.float32)
    parts = []
    for i, line in enumerate(lines, 1):
        print(f'  [{i}/{len(lines)}] {line[:70]}', flush=True)
        for _, _, audio in pipeline(line, voice=a.voice, speed=a.speed):
            if audio is None:
                continue
            arr = audio.detach().cpu().numpy() if hasattr(audio, 'detach') else np.asarray(audio)
            parts.append(arr.astype(np.float32).reshape(-1))
        parts.append(gap)
    if not parts:
        sys.exit('Kokoro returned no audio.')
    voice = np.concatenate(parts)
    peak = float(np.max(np.abs(voice))) or 1.0
    voice = voice / peak * 0.89  # about -1 dBFS peak
    sf.write(str(out), voice, SAMPLE_RATE)
    words = sum(len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-]*", ln)) for ln in lines)
    dur = len(voice) / SAMPLE_RATE
    print(f'\nWrote {out}  ({dur:.1f} s, {words} words, {words / dur * 60:.0f} wpm, voice {a.voice}, speed {a.speed})')
    print('Next: python captions.py', out, '--script', a.script)


if __name__ == '__main__':
    main()
