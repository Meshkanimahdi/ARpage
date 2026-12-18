#!/usr/bin/env python3
"""Picture preparation for photo_story.html and the house cover (RUNBOOK §P), so no inline script is needed in a run.

  python3 news-reel/photo_prep.py cut   --src <pkg>/boards/board_a.png --out <pkg>/el --prefix g     # 2x2 board -> g1..g4.jpg (1080x1920)
  python3 news-reel/photo_prep.py jpg   --src <pkg>/raw/x.png --out <pkg>/el/x.jpg                     # any format -> JPG
  python3 news-reel/photo_prep.py fit   --src <pkg>/raw/x.jpg --out <pkg>/el/x_full.jpg [--wide 1.25 --fx 0.5 --cy 0.56]
  python3 news-reel/photo_prep.py cover --src <pkg>/raw/x.jpg --out <pkg>/cover/x_cover.jpg [--wide 1.45 --fx 0.5 --top 60]
fit: a wide photo over its own blurred, darkened fill. cover: the photo placed from --top with its edges continued, so the
subject sits in the upper half above the headline. --wide is the photo width as a multiple of 1080; --fx the horizontal focus.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter

W, H = 1080, 1920


def _feather(h, top=True, bottom=True, f=56):
    m = Image.new('L', (W, h), 255); px = m.load()
    for y in range(min(f, h // 2)):
        v = int(255 * y / f)
        for x in range(W):
            if top: px[x, y] = v
            if bottom: px[x, h - 1 - y] = v
    return m


def _scaled(src, wide, fx):
    im = Image.open(src).convert('RGB'); w = max(W, int(W * wide)); h = int(im.height * w / im.width)
    fg = im.resize((w, h), Image.LANCZOS); x = int(min(max(fx * w - W / 2, 0), w - W))
    return im, fg.crop((x, 0, x + W, h))


def cut(a):
    import numpy as np
    im = Image.open(a.src).convert('RGB'); pw, ph = im.width // 2, im.height // 2; out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for i, (x, y) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)], 1):
        p = im.crop((x * pw, y * ph, (x + 1) * pw, (y + 1) * ph)); white = np.asarray(p).min(axis=2) > 225
        rows = np.where(white.mean(axis=1) < .5)[0]; cols = np.where(white.mean(axis=0) < .5)[0]
        p = p.crop((cols[0] + 6, rows[0] + 6, cols[-1] - 5, rows[-1] - 5)); w, h = p.size
        if w / h > W / H: nw = int(h * W / H); p = p.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else: nh = int(w * H / W); p = p.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        p.resize((W, H), Image.LANCZOS).save(out / f'{a.prefix}{i}.jpg', quality=92); print(out / f'{a.prefix}{i}.jpg')


def fit(a):
    im, fg = _scaled(a.src, a.wide, a.fx); s = max(W / im.width, H / im.height) * 1.15
    bg = im.resize((int(im.width * s), int(im.height * s))); l, t = (bg.width - W) // 2, (bg.height - H) // 2
    bg = ImageEnhance.Brightness(bg.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(40))).enhance(.45)
    bg.paste(fg, (0, int(H * a.cy - fg.height / 2)), _feather(fg.height)); bg.save(a.out, quality=92); print(a.out)


def cover(a):
    _, fg = _scaled(a.src, a.wide, a.fx); h = fg.height; top = a.top
    cv = fg.resize((W, H)).filter(ImageFilter.GaussianBlur(60))
    if top > 0: cv.paste(fg.crop((0, 0, W, 40)).resize((W, top + 40)).filter(ImageFilter.GaussianBlur(30)), (0, 0))
    if top + h < H: cv.paste(fg.crop((0, h - 40, W, h)).resize((W, H - top - h + 40)).filter(ImageFilter.GaussianBlur(30)), (0, top + h - 40))
    cv.paste(fg, (0, top), _feather(h, top > 0, top + h < H, 50)); cv.save(a.out, quality=93); print(a.out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['cut', 'jpg', 'fit', 'cover']); ap.add_argument('--src', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--prefix', default='g'); ap.add_argument('--wide', type=float, default=None); ap.add_argument('--fx', type=float, default=.5)
    ap.add_argument('--cy', type=float, default=.56); ap.add_argument('--top', type=int, default=60)
    a = ap.parse_args(); a.wide = a.wide or (1.45 if a.mode == 'cover' else 1.25)
    if a.mode != 'cut': Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if a.mode == 'jpg': Image.open(a.src).convert('RGB').save(a.out, quality=93); print(a.out)
    else: {'cut': cut, 'fit': fit, 'cover': cover}[a.mode](a)
