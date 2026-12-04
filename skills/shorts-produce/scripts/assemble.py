#!/usr/bin/env python3
"""Render a Short (animatic or final) from a production folder with FFmpeg.

Reads from <folder> (production/<slug>/):
  shots.csv      shot,narration,asset,motion,start,end,notes[,keyframe,clip_start,...]  (shorts-storyboard)
  voice.wav      voiceover (tts.py or your own recording)
  words.json     word timings aligned to the script (captions.py --script)
  captions.ass   burned-in captions (captions.py)
Optional: --music track.mp3 (looped, ducked under the voice, faded out).

Each shot starts when its first narration word is spoken, so pictures change on the words.
Each shot shows the first file that exists: its asset (often a video clip), else its keyframe
(a still), else a labelled placeholder card. So you can render an animatic before any visuals
exist, again once the keyframes are made, and finally with the clips.
Still images get a gentle zoom or pan ("motion" column). Video clips start at clip_start seconds;
when clip_start is blank, a shot continues from where the previous use of the same clip stopped,
so one 8 s clip can feed several shots. motion "punch-in" on a clip crops in 1.25x for a closer framing.
Writes animatic.mp4 if any planned file is missing, otherwise final.mp4, plus timeline.csv.

Requires ffmpeg/ffprobe (with libass) and Pillow.
Usage:  python assemble.py production/001-slug [--music music/track.mp3] [--out final.mp4]
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

W, H = 1080, 1920
IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.webp', '.bmp'}


def run(cmd, cwd=None):
    proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                          encoding='utf-8', errors='replace')
    if proc.returncode != 0:
        sys.exit(f'ffmpeg failed:\n  {" ".join(cmd)}\n{proc.stderr[-2000:]}')
    return proc.stdout


def duration(path):
    out = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', str(path)])
    return float(out.strip())


def norm(w):
    return re.sub(r"[^a-z0-9']", '', w.lower().replace('’', "'"))


def placeholder(path, number, notes, narration):
    from PIL import Image, ImageDraw, ImageFont

    def font(size):
        for name in ('arialbd.ttf', 'Arial Bold.ttf', 'DejaVuSans-Bold.ttf',
                     '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf'):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    img = Image.new('RGB', (W, H), (34, 52, 60))
    d = ImageDraw.Draw(img)
    d.rectangle([40, 40, W - 40, H - 40], outline=(80, 200, 200), width=6)
    d.text((90, 110), f'SHOT {number}', fill=(255, 196, 0), font=font(110))
    y = 300
    for line in textwrap.wrap(notes or '(no description)', 26)[:12]:
        d.text((90, y), line, fill=(235, 235, 235), font=font(64))
        y += 82
    y = max(y + 60, 1480)
    for line in textwrap.wrap(f'"{narration}"' if narration else '(no narration: hold)', 30)[:6]:
        d.text((90, y), line, fill=(120, 220, 150), font=font(52))
        y += 68
    img.save(path)


def zoompan_filter(motion, frames, fps):
    n = max(frames - 1, 1)
    center_x, center_y = 'iw/2-(iw/zoom/2)', 'ih/2-(ih/zoom/2)'
    m = (motion or 'none').strip().lower()
    if m == 'zoom-in':
        z, x, y = f'1+0.10*on/{n}', center_x, center_y
    elif m == 'zoom-out':
        z, x, y = f'1.10-0.10*on/{n}', center_x, center_y
    elif m == 'pan-left':
        z, x, y = '1.10', f'(iw-iw/zoom)*(1-on/{n})', center_y
    elif m == 'pan-right':
        z, x, y = '1.10', f'(iw-iw/zoom)*on/{n}', center_y
    elif m == 'pan-up':
        z, x, y = '1.10', center_x, f'(ih-ih/zoom)*(1-on/{n})'
    elif m == 'pan-down':
        z, x, y = '1.10', center_x, f'(ih-ih/zoom)*on/{n}'
    else:
        z, x, y = '1', '0', '0'
    return (f"scale={2 * W}:{2 * H}:force_original_aspect_ratio=increase,crop={2 * W}:{2 * H},"
            f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={fps},setsar=1")


def cleaned(path):
    """Prefer the copy clean_marks.py wrote next to it in clean/ (visible AI marks removed), if there is one."""
    alt = path.parent / 'clean' / path.name
    return alt if path.parent.name != 'clean' and alt.is_file() else path


def plan_timing(shots, words, voice_dur, tail):
    """Return [[start, end], ...] per shot and the method used.

    Shot k starts when its first narration word is spoken. With words.json aligned to the script
    (captions.py --script), word counts map shots to words exactly; otherwise fall back to fuzzy
    matching, or to an even split when there are no word timings at all.
    """
    n = len(shots)
    counts = [len(re.findall(r'\S+', s.get('narration') or '')) for s in shots]
    starts = [None] * n
    if words and sum(counts) == len(words):
        method, idx = 'word index', 0
        for i, c in enumerate(counts):
            if c:
                starts[i] = words[idx]['start']
            idx += c
    elif words:
        method, ptr = 'fuzzy match', 0
        for i, (s, c) in enumerate(zip(shots, counts)):
            if not c:
                continue
            first = norm(re.findall(r'\S+', s['narration'])[0])
            hit = next((j for j in range(ptr, min(len(words), ptr + c + 8)) if norm(words[j]['word']) == first), None)
            j = hit if hit is not None else min(ptr, len(words) - 1)
            starts[i] = words[j]['start']
            ptr = j + c
    else:
        method = 'even split (no words.json)'
        speaking = [i for i, c in enumerate(counts) if c]
        span = voice_dur / max(1, len(speaking))
        for k, i in enumerate(speaking):
            starts[i] = k * span
    for i, s in enumerate(shots):  # explicit overrides
        if (s.get('start') or '').strip():
            starts[i] = float(s['start'])
    if not (shots[0].get('start') or '').strip():
        starts[0] = 0.0
    end_voice = words[-1]['end'] if words else voice_dur
    # silent shots: mid-video ones split the gap; trailing ones play after the last word
    for i in range(n):
        if starts[i] is None:
            nxt = next((starts[j] for j in range(i + 1, n) if starts[j] is not None), None)
            prev = starts[i - 1] if i else 0.0
            starts[i] = (prev + nxt) / 2 if nxt is not None else max(prev + 0.5, end_voice + 0.2)
    timeline = []
    for i in range(n):
        st = starts[i]
        if i + 1 < n:
            en = starts[i + 1]
        else:
            en = st + 1.5 if not counts[i] else end_voice + tail
        if (shots[i].get('end') or '').strip():
            en = float(shots[i]['end'])
        timeline.append([st, max(en, st + 0.3)])
    return timeline, method


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder', help='production/<slug> folder')
    ap.add_argument('--shots', default='shots.csv')
    ap.add_argument('--voice', default='voice.wav')
    ap.add_argument('--words', default='words.json')
    ap.add_argument('--captions', default='captions.ass')
    ap.add_argument('--no-captions', action='store_true')
    ap.add_argument('--music', help='music file to loop under the voice (licensed for your use)')
    ap.add_argument('--music-db', type=float, default=-20.0, help='music level before ducking (default -20 dB)')
    ap.add_argument('--tail', type=float, default=1.2, help='seconds to hold the last shot after the last word')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--crf', type=int, default=20)
    ap.add_argument('--preset', default='veryfast')
    ap.add_argument('--out', help='output file name (default animatic.mp4 or final.mp4)')
    ap.add_argument('--keep-temp', action='store_true')
    a = ap.parse_args()

    for tool in ('ffmpeg', 'ffprobe'):
        if not shutil.which(tool):
            sys.exit(f'{tool} not found on PATH.')
    folder = Path(a.folder).resolve()
    shots = list(csv.DictReader((folder / a.shots).open(encoding='utf-8-sig')))
    if not shots:
        sys.exit('shots.csv has no rows.')
    voice = folder / a.voice
    if not voice.is_file():
        sys.exit(f'Missing {voice}. Make it with tts.py or record your own.')
    voice_dur = duration(voice)
    words = json.loads((folder / a.words).read_text(encoding='utf-8')) if (folder / a.words).is_file() else []
    timeline, method = plan_timing(shots, words, voice_dur, a.tail)

    tmp = Path(tempfile.mkdtemp(prefix='assemble-'))
    parts, placeholders, fallbacks, sources = [], 0, 0, []
    clip_pos = {}  # video file -> where its previous use stopped (s)
    try:
        for i, (s, (st, en)) in enumerate(zip(shots, timeline), 1):
            dur = max(0.3, en - st)
            frames = max(1, round(dur * a.fps))
            cell = lambda k: (s.get(k) or '').strip()  # noqa: E731
            asset = cleaned((folder / cell('asset')).resolve()) if cell('asset') else None
            keyframe = cleaned((folder / cell('keyframe')).resolve()) if cell('keyframe') else None
            out = tmp / f'shot{i:03d}.mp4'
            enc = ['-c:v', 'libx264', '-preset', a.preset, '-crf', str(a.crf), '-pix_fmt', 'yuv420p', '-an']
            motion, offset = cell('motion') or 'none', None
            if asset and asset.is_file():
                source = 'asset'
            elif keyframe and keyframe.is_file():
                source, asset = 'keyframe', keyframe
                fallbacks += bool(cell('asset'))
                if motion.lower() == 'punch-in':
                    motion = 'zoom-in'
            else:
                source = 'placeholder'
                placeholders += 1
                img = tmp / f'placeholder{i:03d}.png'
                placeholder(img, s.get('shot') or i, s.get('notes', ''), s.get('narration', ''))
                asset, motion = img, 'none'
            if asset.suffix.lower() in IMAGE_EXT:
                run(['ffmpeg', '-y', '-v', 'error', '-i', str(asset), '-vf', zoompan_filter(motion, frames, a.fps),
                     '-frames:v', str(frames), *enc, str(out)])
            else:
                offset = float(cell('clip_start')) if cell('clip_start') else clip_pos.get(asset, 0.0)
                clip_pos[asset] = offset + dur
                length = duration(asset)
                if offset > length - 0.1:
                    print(f'  ! shot {i}: clip_start {offset:.2f}s is past the end of {asset.name} '
                          f'({length:.2f}s); using its last frame.', flush=True)
                    offset = max(0.0, length - 0.1)
                crop = 'crop=iw/1.25:ih/1.25,' if motion.lower() == 'punch-in' else ''
                vf = (f'{crop}scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={a.fps},setsar=1,'
                      f'tpad=stop_mode=clone:stop_duration={dur:.3f}')
                run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{offset:.3f}', '-i', str(asset), '-vf', vf,
                     '-frames:v', str(frames), *enc, str(out)])
            parts.append(out)
            used = {'asset': cell('asset'), 'keyframe': cell('keyframe')}.get(source, '')
            sources.append((source, used, offset))
            at = f' @{offset:.2f}s' if offset is not None else ''
            mark = ' (clean)' if asset.parent.name == 'clean' else ''
            print(f'  shot {i:>2}: {st:6.2f}-{en:6.2f}s  {source:<11} {asset.name}{at}{mark}', flush=True)

        listing = tmp / 'list.txt'
        listing.write_text(''.join(f"file '{p.as_posix()}'\n" for p in parts), encoding='utf-8')
        video = tmp / 'video.mp4'
        run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(listing), '-c', 'copy', str(video)])
        total = duration(video)

        name = a.out or ('animatic.mp4' if placeholders or fallbacks else 'final.mp4')
        cmd = ['ffmpeg', '-y', '-v', 'error', '-i', str(video), '-i', str(voice)]
        use_caps = not a.no_captions and (folder / a.captions).is_file()
        vchain = f'[0:v]ass={a.captions}[v]' if use_caps else '[0:v]null[v]'
        fade_at = max(0.0, total - 1.5)
        # Audio-gap fix (v0.4.4): pad the voice so the mix always runs to the end of the video, and re-stamp the
        # audio after loudnorm (async=1, first_pts=0) so no 3-4 s hole or timestamp jump appears when the voice ends.
        if a.music:
            cmd += ['-stream_loop', '-1', '-i', str(Path(a.music).resolve())]
            achain = (f'[1:a]aresample=48000,apad,asplit=2[vo][sc];'
                      f'[2:a]aresample=48000,volume={a.music_db}dB,afade=t=out:st={fade_at:.2f}:d=1.5[mu];'
                      f'[mu][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[duck];'
                      f'[vo][duck]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5,aresample=48000:async=1:first_pts=0[a]')
        else:
            achain = '[1:a]aresample=48000,apad,loudnorm=I=-14:TP=-1.5,aresample=48000:async=1:first_pts=0[a]'
        cmd += ['-filter_complex', f'{vchain};{achain}', '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-preset', a.preset, '-crf', str(a.crf), '-pix_fmt', 'yuv420p', '-r', str(a.fps),
                '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', f'{total:.3f}', '-movflags', '+faststart', name]
        run(cmd, cwd=str(folder))  # cwd = folder so the ASS path needs no escaping on Windows

        with (folder / 'timeline.csv').open('w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['shot', 'start', 'end', 'duration', 'asset', 'source', 'clip_start', 'narration'])
            for s, (st, en), (src, used, off) in zip(shots, timeline, sources):
                w.writerow([s.get('shot'), f'{st:.2f}', f'{en:.2f}', f'{en - st:.2f}', used, src,
                            '' if off is None else f'{off:.2f}', s.get('narration')])
        avg = total / len(shots)
        print(f'\nWrote {folder / name}: {total:.1f} s, {len(shots)} shots (avg {avg:.2f} s/shot), '
              f'{placeholders} placeholder(s), {fallbacks} keyframe(s) standing in for missing clips, '
              f'timing by {method}, captions {"on" if use_caps else "off"}, '
              f'music {"on" if a.music else "off"}. Timeline saved to timeline.csv.')
    finally:
        if a.keep_temp:
            print('Temp files kept in', tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
