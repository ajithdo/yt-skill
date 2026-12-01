#!/usr/bin/env python3
"""ElevenLabs voiceover for a Short: reads the ```narration block of script.md and writes voice.wav.

The API key is read from the ELEVENLABS_API_KEY environment variable, or from the Windows user
environment (set once with [Environment]::SetEnvironmentVariable(..., 'User')). The key is never
printed or written anywhere.

Usage:
  python elevenlabs_tts.py --list-voices
  python elevenlabs_tts.py production/001-slug/script.md [--voice ookcfIYgQDpBT5ueX6gr] [--speed 1.05]
      [--model eleven_multilingual_v2] [--stability 0.5] [--similarity 0.75] [--style 0.0]

Default voice: ElevenLabs "Matthew" (ookcfIYgQDpBT5ueX6gr), model eleven_multilingual_v2, speed 1.05
(about 170 wpm). --voice takes another voice ID or a voice name from your account.

Output, next to script.md: voice_elevenlabs.mp3 (as delivered) and voice.wav (mono 44.1 kHz,
what captions.py and assemble.py read), plus voice_settings.json. It reports the length and words
per minute (playbook target: 160-180 wpm). Existing takes are moved to _old/<date>/ first, never deleted.

Commercial use: ElevenLabs' free plan does not include a commercial licence. Publish only with
audio generated on a paid plan, and note the voice in production/<slug>/licences.md.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = 'https://api.elevenlabs.io/v1'
DEFAULT_VOICE = 'ookcfIYgQDpBT5ueX6gr'  # ElevenLabs "Matthew", the default narrator for every Short


def api_key():
    key = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if not key and sys.platform == 'win32':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as k:
                key = str(winreg.QueryValueEx(k, 'ELEVENLABS_API_KEY')[0]).strip()
        except OSError:
            key = ''
    if not key:
        sys.exit('No ElevenLabs API key found. Set ELEVENLABS_API_KEY in your own terminal first '
                 '(see the instructions Claude gave you); never paste the key into the chat.')
    return key


def request(method, path, key, body=None, accept='application/json'):
    data = json.dumps(body).encode('utf-8') if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={'xi-api-key': key, 'Accept': accept,
                                          'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode('utf-8', 'replace')[:400]
        sys.exit(f'ElevenLabs API error {e.code}: {detail}')


def voices(key):
    return json.loads(request('GET', '/voices', key)).get('voices', [])


def resolve_voice(key, wanted):
    if re.fullmatch(r'[A-Za-z0-9]{20}', wanted):
        return wanted, wanted
    for v in voices(key):
        if v.get('name', '').lower() == wanted.lower() or v.get('name', '').lower().startswith(wanted.lower() + ' '):
            return v['voice_id'], v['name']
    sys.exit(f'No voice called "{wanted}" in your account. Run with --list-voices to see the names.')


def narration(script):
    text = Path(script).read_text(encoding='utf-8')
    m = re.search(r'```narration\s*\n(.*?)```', text, re.S)
    if not m:
        sys.exit(f'No ```narration block in {script}.')
    lines = [ln.strip() for ln in m.group(1).splitlines() if ln.strip()]
    return ' '.join(lines)


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                         capture_output=True, text=True)
    return float(out.stdout.strip() or 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script', nargs='?')
    ap.add_argument('--list-voices', action='store_true')
    ap.add_argument('--voice', default=DEFAULT_VOICE)
    ap.add_argument('--model', default='eleven_multilingual_v2')
    ap.add_argument('--speed', type=float, default=1.05, help='0.7-1.2; 1.0 is normal (channel default 1.05)')
    ap.add_argument('--stability', type=float, default=0.5)
    ap.add_argument('--similarity', type=float, default=0.75)
    ap.add_argument('--style', type=float, default=0.0)
    a = ap.parse_args()
    key = api_key()

    if a.list_voices:
        for v in sorted(voices(key), key=lambda v: v.get('name', '')):
            labels = ', '.join(f'{k}: {val}' for k, val in (v.get('labels') or {}).items())
            print(f"{v.get('name', '?'):<28} {v.get('voice_id')}  [{v.get('category', '')}]  {labels}")
        return
    if not a.script:
        sys.exit('Give the path to script.md, or use --list-voices.')

    text = narration(a.script)
    words = len(re.findall(r"\S+", text))
    voice_id, voice_name = resolve_voice(key, a.voice)
    body = {'text': text, 'model_id': a.model,
            'voice_settings': {'stability': a.stability, 'similarity_boost': a.similarity, 'style': a.style,
                               'use_speaker_boost': True, 'speed': a.speed}}
    print(f'Generating {words} words with "{voice_name}" ({a.model}, speed {a.speed}): about {len(text)} characters of credit.')
    audio = request('POST', f'/text-to-speech/{voice_id}?output_format=mp3_44100_128', key, body, accept='audio/mpeg')

    folder = Path(a.script).resolve().parent
    mp3, wav = folder / 'voice_elevenlabs.mp3', folder / 'voice.wav'
    old = [p for p in (mp3, wav, folder / 'voice_settings.json') if p.exists()]
    if old:  # never delete: keep the previous take
        keep = folder / '_old' / time.strftime('%Y-%m-%d') / time.strftime('voice_%H%M%S')
        keep.mkdir(parents=True, exist_ok=True)
        for p in old:
            p.replace(keep / p.name)
        print(f'Previous take moved to {keep}')
    mp3.write_bytes(audio)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(mp3), '-ac', '1', '-ar', '44100', '-c:a', 'pcm_s16le', str(wav)],
                   check=True)
    secs = duration(wav)
    wpm = words / (secs / 60) if secs else 0
    print(f'Wrote {wav}: {secs:.1f} s, {wpm:.0f} wpm (target 160-180).')
    if wpm and wpm < 160:
        print('  Slow: try --speed 1.05 to 1.1.')
    elif wpm > 185:
        print('  Fast: try --speed 0.95.')
    (folder / 'voice_settings.json').write_text(json.dumps({'provider': 'elevenlabs', 'voice': voice_name,
                                                            'voice_id': voice_id, **{k: v for k, v in body.items() if k != 'text'}},
                                                           indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
