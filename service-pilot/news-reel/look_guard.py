#!/usr/bin/env python3
"""Stop repeating a look that gets no views (RUNBOOK V2.4, §0000 rule 3).

  python3 news-reel/look_guard.py --history motion_history.json --windows windows.json --blocked news-reel/blocked_looks.json [--apply]
windows.json: [{"content_id": "REEL-104", "window_h": 48, "age_h": 47.6, "views": 231}, ...] (the sheet tab `Windows`).
Only a 48-hour observation taken at 46–50 h counts. floor = max(400, 0.5 x median 48-hour views of the 30 days before);
with no baseline, under 400 still fails and anything else is `uncertain`. A missing observation is `missing`.
Per key (visual_mode:*, category:*, prompt:*), on the key's own reels, newest last: the run of failures at the end
  2 -> hold (the next reels may not use the key, 2 days)   3 -> hold + a written diagnosis before the next prepare
  4+ -> blocked for 14 days.  A success, an uncertain or a missing observation breaks the run.
Existing blocks are never removed or shortened. A visual_mode key is not blocked when that would leave no mode.
"""
import argparse, json, statistics, sys, datetime as dt
from pathlib import Path

MODES = ('motion', 'image', 'mix')


def obs48(windows):
    out = {}
    for w in windows:
        try:
            if int(float(w.get('window_h'))) == 48 and abs(float(w.get('age_h')) - 48) <= 2 and w.get('views') not in (None, '', 'NA'):
                out[w['content_id']] = float(w['views'])
        except (TypeError, ValueError):
            continue
    return out


def keys_of(h):
    ks = []
    if h.get('visual_mode'): ks.append('visual_mode:' + str(h['visual_mode']).lower())
    if h.get('category'): ks.append('category:' + str(h['category']).upper())
    pid = str(h.get('prompt') or '').split('-')[0]
    if pid: ks.append('prompt:' + pid)
    return ks


def evaluate(history, windows, baseline_median='auto', today=None):
    today = today or dt.date.today()
    v48 = obs48(windows); rows = []
    for h in history:
        rid, views = h.get('reel'), v48.get(h.get('reel'))
        base = baseline_median
        if base == 'auto':
            try:
                d0 = dt.date.fromisoformat(str(h.get('date'))[:10])
                prior = [v48[x['reel']] for x in history if x.get('reel') in v48 and 0 < (d0 - dt.date.fromisoformat(str(x.get('date'))[:10])).days <= 30]
            except ValueError:
                prior = []
            base = statistics.median(prior) if len(prior) >= 5 else None
        if views is None: st = 'missing'
        elif base is not None: st = 'fail' if views < max(400, 0.5 * base) else 'ok'
        else: st = 'fail' if views < 400 else 'uncertain'
        rows.append({'reel': rid, 'date': h.get('date'), 'views_48h': views, 'floor': (max(400, 0.5 * base) if base is not None else None), 'status': st, 'keys': keys_of(h)})
    per = {}
    for r in rows:
        for k in r['keys']: per.setdefault(k, []).append(r)
    actions = []
    for k, rs in per.items():
        run = []
        for r in reversed(rs):
            if r['status'] != 'fail': break
            run.append(r)
        run.reverse()
        if len(run) < 2: continue
        ev = [{'reel': r['reel'], 'views_48h': r['views_48h'], 'floor': r['floor']} for r in run[-4:]]
        if len(run) >= 4:
            actions.append({'action': 'block', 'key': k, 'until': (today + dt.timedelta(days=14)).isoformat(), 'evidence': ev})
        else:
            actions.append({'action': 'hold', 'key': k, 'until': (today + dt.timedelta(days=2)).isoformat(), 'evidence': ev})
            if len(run) == 3: actions.append({'action': 'diagnose', 'key': k, 'evidence': ev})
    judged = [r for r in rows if r['status'] in ('fail', 'ok')][-6:]
    looks = {k for r in judged for k in r['keys'] if k.startswith('visual_mode:')}
    account_wide = len(judged) >= 4 and all(r['status'] == 'fail' for r in judged) and (len(looks) >= 2 or len({k for r in judged for k in r['keys'] if k.startswith('category:')}) >= 3)
    return {'today': today.isoformat(), 'rows': rows[-12:], 'actions': actions, 'account_wide': account_wide}


def apply(result, blocked_path, today=None):
    today = today or dt.date.today(); p = Path(blocked_path)
    data = json.loads(p.read_text()) if p.exists() else {'blocked': []}
    cur = data.setdefault('blocked', []); log = []
    def live(key): return [b for b in cur if b.get('key') == key and str(b.get('until', '')) >= today.isoformat()]
    for a in result['actions']:
        if a['action'] not in ('block', 'hold'): continue
        ids = sorted(e['reel'] for e in a['evidence'])
        if not ids or any(b.get('key')==a['key'] and b.get('kind')==a['action'] and b.get('evidence_ids')==ids for b in cur):
            continue
        if a['key'].startswith('visual_mode:'):
            would = {b['key'].split(':')[1] for b in cur if b.get('key', '').startswith('visual_mode:') and str(b.get('until', '')) >= today.isoformat()} | {a['key'].split(':')[1]}
            if all(m in would for m in MODES):
                log.append(f"skipped {a['action']} of {a['key']}: it would leave no visual mode"); continue
        if any(str(b['until']) >= a['until'] for b in live(a['key'])):
            log.append(f"{a['key']} already blocked until at least {a['until']}"); continue
        why = ', '.join(f"{e['reel']} {int(e['views_48h'])}" for e in a['evidence'])
        cur.append({'evidence_ids':ids, 'key': a['key'], 'kind': a['action'], 'since': today.isoformat(), 'until': a['until'],
                    'reason': f"look_guard: {len(a['evidence'])} failures in a row at 48 h ({why})" + ('; account-wide decline at the same time' if result.get('account_wide') else '')})
        log.append(f"{a['action']} {a['key']} until {a['until']} ({why})")
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n')
    return log


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--history', required=True); ap.add_argument('--windows', required=True); ap.add_argument('--blocked', required=True)
    ap.add_argument('--apply', action='store_true'); ap.add_argument('--today')
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    res = evaluate(json.loads(Path(a.history).read_text()), json.loads(Path(a.windows).read_text()), today=today)
    if a.apply: res['applied'] = apply(res, a.blocked, today=today)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(2 if any(x['action'] == 'diagnose' for x in res['actions']) else 0)
