#!/usr/bin/env python3
"""Eight house-cover candidates: 4 wordings on 2 photos (RUNBOOK V3.1).

  python3 meshkani-pro/scripts/cover_candidates.py --cover-json cover.json --out work/story/cover_cands [--h 1350]
cover.json:
  {"photos":    [{"file": "raw/buffett.jpg", "bg_kind": "photo", "bg_source": "https://commons.wikimedia.org/…",
                  "credit": "Photo: Mark Hirschey · CC BY-SA 2.0 · Wikimedia Commons", "fy": 30}, {…second photo…}],
   "headlines": [{"l1": "وارن بافت درگذشت؛", "l2": "سه درسش برای تو", "chip": "۱۹۳۰ – ۲۰۲۶"}, ×4 different angles],
   "accent": "#8EDCFF"}
accent is required and chosen for the story; a photo may carry its own "accent" when the two pictures need two colours
(same render run, no new image). bg_kind = photo (a real photo with its licence or press source) | photoreal (a photoreal panel; never shown as a
record of the event). Renders news-reel/cover_house.html through cover_house.mjs: candidate k uses headline (k-1)//2
on photo (k-1)%2. Writes <out>/cand_N.jpg (+ .report.json) and <out>/cover_candidates.jpg (4 x 2, numbered).
Exit 5 when any candidate breaks the template (too long, a label, a missing credit or source).
"""
import argparse, json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent.parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cover-json', required=True); ap.add_argument('--out', required=True); ap.add_argument('--h', type=int, default=1920)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cj = json.loads(Path(a.cover_json).read_text()); base = Path(a.cover_json).resolve().parent
    photos, heads = cj.get('photos') or [], cj.get('headlines') or []
    if len(photos) != 2: sys.exit('cover.json needs "photos": exactly 2 (file, bg_kind, bg_source, credit)')
    if len(heads) != 4: sys.exit('cover.json needs "headlines": 4 different {l1, l2, chip}')
    if len({(h.get('l1'), h.get('l2')) for h in heads}) < 4: sys.exit('the 4 headlines must differ')
    if len({str(Path(p['file']).resolve()) for p in photos}) < 2: sys.exit('the 2 photos must be different files')
    for p in photos:
        if not (p.get('accent') or cj.get('accent')): sys.exit('cover.json needs an explicit "accent" for the story (or one per photo)')
    jobs = []
    for k in range(8):
        h, p = heads[k // 2], photos[k % 2]
        f = Path(p['file']); f = f if f.is_absolute() else base / f
        jobs.append({'id': f'cand_{k + 1}', 'bg': str(f), 'bg_kind': p.get('bg_kind', ''), 'bg_source': p.get('bg_source', ''), 'credit': p.get('credit', ''),
                     'fy': p.get('fy', 35), 'l1': h.get('l1', ''), 'l2': h.get('l2', ''), 'chip': h.get('chip', ''), 'a': p.get('accent') or cj.get('accent', ''), 'h': a.h,
                     'out': str(out / f'cand_{k + 1}.jpg')})
    (out / 'jobs.json').write_text(json.dumps(jobs, ensure_ascii=False, indent=1))
    r = subprocess.run(['node', str(HERE / 'news-reel' / 'cover_house.mjs'), str(out / 'jobs.json')], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr[-400:])
    tw, th = 432, int(432 * a.h / 1080); cols = 4
    sheet = Image.new('RGB', (cols * tw + (cols + 1) * 12, 2 * th + 3 * 12 + 2 * 40), (18, 18, 18)); dr = ImageDraw.Draw(sheet)
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
    except Exception: font = ImageFont.load_default()
    for i, j in enumerate(jobs):
        if not Path(j['out']).exists(): continue
        x = 12 + (i % cols) * (tw + 12); y = 12 + (i // cols) * (th + 12 + 40)
        sheet.paste(Image.open(j['out']).resize((tw, th), Image.LANCZOS), (x, y + 40)); dr.text((x + 8, y + 4), str(i + 1), fill=(255, 212, 0), font=font)
    sheet.save(out / 'cover_candidates.jpg', quality=90); print(out / 'cover_candidates.jpg')
    sys.exit(5 if r.returncode != 0 else 0)


if __name__ == '__main__':
    main()
