#!/usr/bin/env python3
"""Pick the winner of the 8 cover candidates, compare it with the last 9 covers, render the final cover (RUNBOOK V3.1).

  cover_pick.py --cands work/cover_cands --scores scores.json --fingerprint fp.json --history cover_history.json
                --out <pkg>/cover.jpg [--prev prev/*.jpg] [--owner-pick N] [--content-id REEL-105] [--append-history]
fp.json = one fingerprint, or {"photos": [fingerprint of picture 1, fingerprint of picture 2]} (the winner's picture is used).
Blind review (V3.1 F): --scores takes one file per shuffled order; a file with "order": n is keyed by the display number of
cover_candidates_order<n>.jpg and mapped through orders.json to the stable combo_id. Totals are averaged over the orders.
When the winner differs between orders or the top two are within 1 of 50, --close-review (a different reviewer, keyed by
combo_id, scoring only the close options) is required and decides among them.
Exit 0 = final cover and cover_decision.json written; 2 = bad input; 3 = too close to recent covers; 5 = template issue.
"""
import argparse, glob, json, math, os, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
import grid_check

CRITERIA = ('clarity', 'stake', 'relevance', 'legibility', 'distinct')
FP_KEYS = ('subject', 'scene', 'camera', 'angle', 'light', 'setting', 'palette', 'accent', 'source')
VARY = ('camera', 'angle', 'light', 'setting')


def norm(v):
    return ' '.join(str(v or '').lower().split())


def is_score(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and 0 <= x <= 10


def rank(scores, reports):
    """Totals per candidate, the rejected ones with their reason, and the best candidate id."""
    cands = scores.get('candidates') or {}
    totals, rejected, errors = {}, {}, []
    for k in map(str, range(1, 9)):
        c = cands.get(k)
        issues = (reports.get(k) or {}).get('issues')
        if issues is None:
            rejected[k] = 'no render report for this candidate'
            continue
        if issues:
            rejected[k] = 'template: ' + '; '.join(issues)
            continue
        if not isinstance(c, dict):
            errors.append(f'candidate {k} is not scored')
            continue
        if c.get('rejected'):
            rejected[k] = str(c['rejected'])
            continue
        bad = [m for m in CRITERIA if not is_score(c.get(m))]
        if bad:
            errors.append(f'candidate {k}: scores missing or not a number 0-10: {bad}')
            continue
        totals[k] = round(sum(c[m] for m in CRITERIA), 2)
    if not scores.get('scored_by'): errors.append('scores.json needs scored_by (the independent reviewer)')
    best = max(sorted(totals), key=lambda k: totals[k]) if totals else None
    return totals, rejected, errors, best


def to_canonical(sc, orders, by_combo):
    """Scores keyed by display number of a shuffled order (or by combo_id) -> keyed by canonical candidate number."""
    cands = sc.get('candidates') or {}
    if sc.get('order') is not None:
        disp = next((o['display'] for o in orders if o['order'] == sc['order']), None)
        if disp is None: return dict(sc, candidates={}, _error=f"order {sc['order']} is not in orders.json")
        cands = {by_combo[disp[d]]: v for d, v in cands.items() if d in disp}
    else:
        cands = {by_combo.get(k, k): v for k, v in cands.items()}
    return dict(sc, candidates=cands)


def merge(results, reviewers):
    """Average the totals of several blind orders; a rejection in any order rejects the candidate."""
    totals, rejected, errors = {}, {}, []
    for tot, rej, err, _ in results:
        errors += err
        for k, why in rej.items(): rejected[k] = (rejected[k] + ' | ' if k in rejected and rejected[k] != why else '') + why
    for k in map(str, range(1, 9)):
        if k in rejected: continue
        vals = [r[0][k] for r in results if k in r[0]]
        if len(vals) == len(results): totals[k] = round(sum(vals) / len(vals), 2)
    if len(results) > 1 and len(set(reviewers)) < len(reviewers): errors.append('each shuffled order needs its own reviewer (scored_by repeats)')
    best = max(sorted(totals), key=lambda k: totals[k]) if totals else None
    return totals, rejected, errors, best


def compare(fp, history):
    """Fingerprint rules against the last 9 covers; returns (fails, closest three, text of the difference)."""
    fails = [f'fingerprint needs {k}' for k in FP_KEYS if not norm(fp.get(k))]
    last9 = history[-9:]
    scored = []
    for h in last9:
        same = [k for k in ('subject', 'scene', 'palette') + VARY if norm(h.get(k)) and norm(h.get(k)) == norm(fp.get(k))]
        scored.append((len(same), h, same))
        if norm(h.get('source')) and norm(h.get('source')) == norm(fp.get('source')):
            fails.append(f"same picture source as {h.get('id')}: a recolour or a re-used image is not a new cover")
    closest = [{'id': h.get('id'), 'same': same, 'palette': h.get('palette'), 'camera': h.get('camera'), 'accent': h.get('accent')}
               for _, h, same in sorted(scored, key=lambda t: -t[0])[:3]]
    diff = 'no previous cover on record'
    if last9:
        prev = last9[-1]
        if norm(prev.get('scene')) == norm(fp.get('scene')): fails.append(f"scene repeats the previous cover ({prev.get('id')})")
        if norm(prev.get('palette')) == norm(fp.get('palette')): fails.append(f"palette repeats the previous cover ({prev.get('id')})")
        if norm(prev.get('accent')) == norm(fp.get('accent')): fails.append(f"accent {fp.get('accent')} repeats the previous cover ({prev.get('id')})")
        changed = [k for k in VARY if norm(prev.get(k)) != norm(fp.get(k))]
        if len(changed) < 2: fails.append(f"only {changed or 'nothing'} differs from {prev.get('id')}: change at least two of camera distance, angle, light, setting")
        diff = f"vs {prev.get('id')}: scene and palette changed; also {', '.join(changed)}"
    return fails, closest, diff


def picture_area(path, tmp):
    """The picture part of a cover: the upper 60 percent of its 4:5 grid crop, above the headline fade that every house cover shares."""
    im = Image.open(path).convert('RGB'); w, h = im.size; th = w * 5 // 4
    if h > th: top = (h - th) // 2; im = im.crop((0, top, w, top + th))
    im = im.crop((0, 0, im.width, int(im.height * .6)))
    out = Path(tmp) / (Path(path).stem + '_pic.jpg'); im.save(out, quality=92)
    g = im.convert('L').resize((17, 16), Image.LANCZOS).tobytes()
    m = im.transpose(Image.FLIP_LEFT_RIGHT).convert('L').resize((17, 16), Image.LANCZOS).tobytes()
    h = lambda b: [b[r * 17 + c + 1] > b[r * 17 + c] for r in range(16) for c in range(16)]
    return grid_check.profile(out, False), (h(g), h(m))


def visual(new, prevs, min_pal, min_struct):
    """Compare the picture area with each previous cover: palette distance, and structure difference that survives a recolour or a mirror."""
    rows, bad = [], []
    with tempfile.TemporaryDirectory() as t:
        N, NS = picture_area(new, t)
        for f in prevs:
            P, PS = picture_area(f, t)
            d = grid_check.pal_dist(N, P); st = min(sum(x != y for x, y in zip(n, PS[0])) / len(n) for n in NS)
            r = {'prev': Path(f).name, 'palette_dE': round(d, 1), 'structure_diff': round(st, 3)}
            why = [w for w, hit in (('same picture re-used or recoloured', st < min_struct), ('palette too close', d < min_pal)) if hit]
            if why:
                r['why'] = '; '.join(why)
                bad.append(r)
            rows.append(r)
    return rows, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cands', required=True); ap.add_argument('--scores', required=True, nargs='+'); ap.add_argument('--close-review'); ap.add_argument('--fingerprint', required=True)
    ap.add_argument('--history', required=True); ap.add_argument('--out', required=True); ap.add_argument('--prev', nargs='*', default=[])
    ap.add_argument('--owner-pick', type=int); ap.add_argument('--content-id', default=''); ap.add_argument('--min-pal', type=float, default=6.0); ap.add_argument('--min-struct', type=float, default=0.30)
    ap.add_argument('--append-history', action='store_true')
    a = ap.parse_args()
    cd = Path(a.cands); out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    jobs = {j['id'].split('_')[1]: j for j in json.loads((cd / 'jobs.json').read_text())}
    reports = {k: json.loads(Path(j['out'] + '.report.json').read_text()) for k, j in jobs.items() if Path(j['out'] + '.report.json').exists()}
    orders = json.loads((cd / 'orders.json').read_text()) if (cd / 'orders.json').exists() else []
    by_combo = {j.get('combo_id'): k for k, j in jobs.items() if j.get('combo_id')}
    files = [to_canonical(json.loads(Path(f).read_text()), orders, by_combo) for f in a.scores]
    results = [rank(f, reports) for f in files]
    reviewers = [f.get('scored_by') for f in files]
    totals, rejected, errors, best = merge(results, reviewers)
    errors += [f['_error'] for f in files if f.get('_error')]
    scores = {'scored_by': reviewers[0] if len(files) == 1 else reviewers, 'candidates': files[0].get('candidates') if len(files) == 1 else
              {f"order{f.get('order')}": f.get('candidates') for f in files}}
    order_check = None
    if len(files) > 1:
        per = [r[3] for r in results]; ranked = sorted(totals, key=lambda k: -totals[k])
        gap = round(totals[ranked[0]] - totals[ranked[1]], 2) if len(ranked) > 1 else None
        close = sorted({k for k in ranked if totals[k] >= totals[ranked[0]] - 1} | {k for k in per if k in totals})
        order_check = {'winner_by_order': {str(f.get('order')): (int(w) if w else None) for f, w in zip(files, per)}, 'top_two_gap': gap,
                       'needs_second_review': len(set(per)) > 1 or (gap is not None and gap <= 1), 'close_options': [jobs[k]['combo_id'] for k in close]}
        if order_check['needs_second_review']:
            if not a.close_review:
                errors.append(f"winner depends on the order or the top two are within 1: a second reviewer must score {order_check['close_options']} (--close-review)")
            else:
                cr = to_canonical(json.loads(Path(a.close_review).read_text()), orders, by_combo)
                if cr.get('scored_by') in reviewers: errors.append('the close review needs a reviewer who did not score the orders')
                ct = {}
                for k in close:
                    c = (cr.get('candidates') or {}).get(k)
                    if isinstance(c, dict) and c.get('rejected'): rejected[k] = 'second review: ' + str(c['rejected']); totals.pop(k, None)
                    elif isinstance(c, dict) and all(is_score(c.get(m)) for m in CRITERIA): ct[k] = round(sum(c[m] for m in CRITERIA), 2)
                    else: errors.append(f"close review has no valid scores for {jobs[k]['combo_id']}")
                order_check['close_review'] = {'scored_by': cr.get('scored_by'), 'totals': {jobs[k]['combo_id']: v for k, v in ct.items()}}
                if ct: best = max(sorted(ct), key=lambda k: (ct[k], totals.get(k, 0)))
    if len(jobs) != 8: errors.append(f'{len(jobs)} candidates in jobs.json, 8 are required')
    if len({j['bg'] for j in jobs.values()}) != 2 or len({(j['l1'], j['l2']) for j in jobs.values()}) != 4:
        errors.append('the sheet must be 4 different wordings on 2 different pictures')
    winner = best
    if a.owner_pick is not None:
        winner = str(a.owner_pick)
        if winner in rejected or winner not in jobs: errors.append(f'owner pick {winner} is rejected or missing: {rejected.get(winner, "not on the sheet")}')
    if not winner: errors.append('no candidate survived: fix the wording or the pictures')
    if errors:
        print(json.dumps({'ok': False, 'exit': 2, 'errors': errors, 'rejected': rejected}, ensure_ascii=False, indent=1)); sys.exit(2)
    fp = json.loads(Path(a.fingerprint).read_text())
    if isinstance(fp.get('photos'), list) and len(fp['photos']) == 2: fp = dict(fp['photos'][(int(winner) - 1) % 2])
    hist = json.loads(Path(a.history).read_text()) if Path(a.history).exists() else []
    job = dict(jobs[winner]); job['id'] = 'winner'; job['out'] = str(out)
    fp['accent'] = fp.get('accent') or job['a']; fp['source'] = fp.get('source') or job['bg_source']
    if norm(fp['accent']) != norm(job['a']): errors.append(f"fingerprint accent {fp['accent']} is not the winner's accent {job['a']}")
    fails, closest, diff = compare(fp, hist)
    wj = out.parent / 'winner.json'; wj.write_text(json.dumps([job], ensure_ascii=False, indent=1))
    rep_p = Path(str(out) + '.report.json')
    for stale in (rep_p, out.parent / 'cover_report.json', out):
        if stale.exists(): stale.unlink()
    env = dict(os.environ)
    if not env.get('CHROME'):
        found = sorted(glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome'))
        if found: env['CHROME'] = found[-1]
    r = subprocess.run(['node', str(REPO / 'news-reel' / 'cover_house.mjs'), str(wj)], capture_output=True, text=True, env=env)
    rep = json.loads(rep_p.read_text()) if rep_p.exists() else {'issues': ['cover_house.mjs wrote no report: ' + (r.stderr or r.stdout)[-300:]]}
    if r.returncode != 0 or not out.exists():
        rep.setdefault('issues', []).append(f'cover_house.mjs exit {r.returncode}: ' + (r.stderr or r.stdout)[-300:])
    H = job.get('h', 1920)
    if r.returncode == 0:
        im = Image.open(out)
        if im.size != (1080, H): rep.setdefault('issues', []).append(f'rendered {im.size}, expected (1080, {H})')
        if H == 1920: im.crop((0, 285, 1080, 1635)).save(out.parent / 'cover_grid.jpg', quality=92)
        Image.open(out).resize((270, int(270 * H / 1080)), Image.LANCZOS).save(out.parent / 'cover_small.jpg', quality=88)
    rows, vbad = visual(out, a.prev, a.min_pal, a.min_struct) if r.returncode == 0 and a.prev else ([], [])
    fp.update({'id': a.content_id, 'compared_ids': [h.get('id') for h in hist[-9:]], 'closest': closest, 'difference': diff, 'winner_id': int(winner)})
    code = 5 if rep.get('issues') else (3 if fails or vbad or errors else 0)
    dec = {'ok': code == 0, 'exit': code, 'content_id': a.content_id, 'winner': int(winner), 'owner_pick': a.owner_pick, 'best_by_score': int(best) if best else None,
           'scored_by': scores.get('scored_by'), 'totals': totals, 'order_check': order_check, 'winner_combo_id': jobs[winner].get('combo_id'), 'scores': scores.get('candidates'), 'rejected': rejected,
           'design_fingerprint': fp, 'too_similar': fails + errors, 'visual_compare': rows, 'visual_too_close': vbad,
           'template_issues': rep.get('issues') or [], 'cover': str(out), 'cover_md5': rep.get('md5'), 'height': H,
           'sheet': str(cd / 'cover_candidates.jpg'), 'image_calls_for_colour': 0}
    (out.parent / 'cover_decision.json').write_text(json.dumps(dec, ensure_ascii=False, indent=1))
    if code == 0 and a.append_history:
        hist.append({k: fp.get(k) for k in ('id',) + FP_KEYS}); Path(a.history).write_text(json.dumps(hist, ensure_ascii=False, indent=1))
    print(json.dumps({k: dec[k] for k in ('ok', 'exit', 'winner', 'totals', 'rejected', 'too_similar', 'visual_too_close', 'template_issues')}, ensure_ascii=False, indent=1))
    sys.exit(code)


if __name__ == '__main__':
    main()
