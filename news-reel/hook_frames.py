#!/usr/bin/env python3
"""Contact sheet of a reel's first three seconds for the independent hook review (RUNBOOK V2.5).

  python3 news-reel/hook_frames.py --reel work/story/reel.mp4 --out work/story/hook_sheet.jpg
Frames at 0, 0.5, 1, 2 and 3 s, each labelled with its time. The critic (phase `hook`) answers in critic_hook.json:
  {"routing": {...}, "verdict": "pass"|"fail", "scores": {"hook_score": 1-10},
   "subject_in_frame0": true|false, "message_clear_by_3s": true|false, "first_answer_s": <seconds>, "notes": "..."}
"""
import argparse, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

TS = (0.0, 0.5, 1.0, 2.0, 3.0)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--reel', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as t:
        frames = []
        for i, s in enumerate(TS):
            f = Path(t) / f'f{i}.jpg'
            r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{s:.2f}', '-i', a.reel, '-frames:v', '1', '-vf', 'scale=432:768', str(f)], capture_output=True, text=True)
            if r.returncode != 0 or not f.exists(): sys.exit(f'could not read a frame at {s} s: {r.stderr[-200:]}')
            frames.append(f)
        sheet = Image.new('RGB', (432 * len(TS) + 8 * (len(TS) + 1), 768 + 60), (16, 16, 16)); d = ImageDraw.Draw(sheet)
        try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
        except Exception: font = ImageFont.load_default()
        for i, f in enumerate(frames):
            x = 8 + i * 440; sheet.paste(Image.open(f), (x, 52)); d.text((x + 6, 10), f'{TS[i]:.1f} s', fill=(255, 212, 0), font=font)
        sheet.save(a.out, quality=90); print(a.out)
