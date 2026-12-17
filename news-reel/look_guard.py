#!/usr/bin/env python3
"""Stop repeating a look that gets no views (RUNBOOK V2.4, §0000 rule 3).

  python3 news-reel/look_guard.py --history motion_history.json --windows windows.json --blocked news-reel/blocked_looks.json [--apply]
windows.json: [{"content_id": "REEL-104", "window_h": 48, "age_h": 47.6, "views": 231}, ...] (the sheet tab `Windows`).
Only a 48-hour observation taken at 46–50 h counts. floor = max(400, 0.5 x median 48-hour views of the 30 days before);
with no baseline, under 400 still fails and anything else is `uncertain`. A missing observation is `missing`.
Per key (visual_mode:*, category:*, prompt:*), on the key's own reels, newest last: the run of failures at the end
  2 -> hold (the next reels may not use the key, 2 days)   3 -> hold + a written diagnosis before the next prepare
  4+ -> blocked for 14 days.  A success, an uncertain or a missing observation breaks the run.
Each failure carries a diagnostic cause (V3.1): `style` (lost viewers faster than the baseline), `content` (held
viewers, did not spread) or `unclear`; the cause informs the 3-failure diagnosis and never changes the counts.
A content hypothesis is judged in memory_guard.py and never blocks a look here.
Every action has a stable id from its key, kind, evidence ids and the 48 h window (never the run date). The same
evidence never moves an end date or revives an expired entry: a new hold or block needs a failure not cited before,
and a block counts only reels published after the key's last block. Dates are Asia/Tehran calendar days; an entry
is in force through the end of its `until` day.
A visual_mode key is not blocked when that would leave no mode.
"""
import argparse, json, re, statistics, sys, datetime as dt
from pathlib import Path

MODES = ('motion', 'image', 'mix')


def _f(v):
    try:
        return None if v in (None, '', 'NA') else float(v)
    except (TypeError, ValueError):
        return None


def obs48(windows, full=False):
    out = {}
    for w in windows:
        try:
            if int(float(w.get('window_h'))) == 48 and abs(float(w.get('age_h')) - 48) <= 2 and w.get('views') not in (None, '', 'NA'):
                aw, du = _f(w.get('avg_watch_s')), _f(w.get('duration_s'))
                out[w['content_id']] = {'views': float(w['views']), 'skip_rate': _f(w.get('skip_rate')),
                                        'watch_ratio': round(aw / du, 3) if aw is not None and du else None} if full else float(w['views'])
        except (TypeError, ValueError):
            continue
    return out


def topic_of(h):
    t = str(h.get('series') or h.get('field') or h.get('theme') or '').lower()
    return ' '.join(re.findall(r'[a-z0-9]+', t)[:3]) or None


def cause_of(o, base_skip, base_wr):
    """Why a failed reel failed: style (lost viewers early), content (held viewers, did not spread), unclear."""
    sk, wr = o.get('skip_rate'), o.get('watch_ratio')
    if sk is None and wr is None: return 'unclear'
    lost = (sk is not None and base_skip is not None and sk > base_skip * 1.1) or (wr is not None and base_wr is not None and wr < base_wr * 0.8)
    if lost: return 'style'
    if (sk is None or base_skip is None) and (wr is None or base_wr is None): return 'unclear'
    return 'content'


def keys_of(h):
    ks = []
    if h.get('visual_mode'): ks.append('visual_mode:' + str(h['visual_mode']).lower())
    if h.get('category'): ks.append('category:' + str(h['category']).upper())
    pid = str(h.get('prompt') or '').split('-')[0]
    if pid: ks.append('prompt:' + pid)
    return ks


def evaluate(history, windows, baseline_median='auto', today=None, blocked=None):
    """Judge each reel at 48 h and count failure runs per key; a run restarts after the key's last block (`blocked` entries)."""
    today = today or dt.date.today()
    restart = {}
    for b in blocked or []:
        if b.get('kind', 'block') == 'block': restart[b.get('key')] = max(restart.get(b.get('key'), ''), str(b.get('since', '')))
    full = obs48(windows, True); v48 = {k: v['views'] for k, v in full.items()}; rows = []
    for h in history:
        rid, views = h.get('reel'), v48.get(h.get('reel'))
        base = baseline_median; prior_ids = []
        try:
            d0 = dt.date.fromisoformat(str(h.get('date'))[:10])
            prior_ids = [x['reel'] for x in history if x.get('reel') in v48 and 0 < (d0 - dt.date.fromisoformat(str(x.get('date'))[:10])).days <= 30]
        except ValueError:
            pass
        if base == 'auto':
            base = statistics.median([v48[x] for x in prior_ids]) if len(prior_ids) >= 5 else None
        sks = [full[x]['skip_rate'] for x in prior_ids if full[x]['skip_rate'] is not None]
        wrs = [full[x]['watch_ratio'] for x in prior_ids if full[x]['watch_ratio'] is not None]
        base_skip = statistics.median(sks) if len(sks) >= 3 else None
        base_wr = statistics.median(wrs) if len(wrs) >= 3 else None
        if views is None: st = 'missing'
        elif base is not None: st = 'fail' if views < max(400, 0.5 * base) else 'ok'
        else: st = 'fail' if views < 400 else 'uncertain'
        o = full.get(rid) or {}
        rows.append({'reel': rid, 'date': h.get('date'), 'views_48h': views, 'floor': (max(400, 0.5 * base) if base is not None else None), 'status': st,
                     'cause': cause_of(o, base_skip, base_wr) if st == 'fail' else None, 'skip_rate': o.get('skip_rate'), 'watch_ratio': o.get('watch_ratio'),
                     'baseline_skip_rate': base_skip, 'baseline_watch_ratio': base_wr, 'topic': topic_of(h), 'keys': keys_of(h)})
    judged = [r for r in rows if r['status'] in ('fail', 'ok')][-6:]
    looks = {k for r in judged for k in r['keys'] if k.startswith('visual_mode:')}
    account_wide = len(judged) >= 4 and all(r['status'] == 'fail' for r in judged) and len(looks) >= 2
    per = {}
    for r in rows:
        for k in r['keys']: per.setdefault(k, []).append(r)
    actions = []
    for k, rs in per.items():
        rs = [r for r in rs if str(r['date'] or '') > restart.get(k, '')]
        run = []
        for r in reversed(rs):
            if r['status'] != 'fail': break
            run.append(r)
        run.reverse()
        if len(run) < 2: continue
        ev = [{'reel': r['reel'], 'date': r['date'], 'views_48h': r['views_48h'], 'floor': r['floor'], 'cause': r['cause'], 'topic': r['topic']} for r in run[-4:]]
        if len(run) >= 4:
            actions.append({'action': 'block', 'key': k, 'until': (today + dt.timedelta(days=14)).isoformat(), 'evidence': ev})
        else:
            actions.append({'action': 'hold', 'key': k, 'until': (today + dt.timedelta(days=2)).isoformat(), 'evidence': ev})
            if len(run) == 3: actions.append({'action': 'diagnose', 'key': k, 'evidence': ev, 'causes': sorted({e['cause'] for e in ev})})
    for a in actions: a['action_id'] = action_id(a)
    return {'today': today.isoformat(), 'rows': rows[-12:], 'actions': actions, 'account_wide': account_wide}


def in_force(entry, day):
    """An entry holds from its `since` day through the end of its `until` day (Tehran calendar)."""
    return str(entry.get('since', '')) <= day.isoformat() <= str(entry.get('until', ''))


def action_id(a):
    """Stable id of a decision: key, kind, evidence ids and the 48 h window. The run date is not part of it."""
    import hashlib
    return hashlib.sha1('|'.join([a['key'], a['action'], ','.join(sorted(e['reel'] for e in a['evidence'])), '48h']).encode()).hexdigest()[:16]


def _cited(entry):
    return set(entry.get('evidence_ids') or []) | {'REEL-' + m for m in re.findall(r'REEL-(\d+)', entry.get('reason', ''))} | \
        {'REEL-' + m for grp in re.findall(r'REEL-\d+((?:[/,…]\d{2,3})+)', entry.get('reason', '')) for m in re.findall(r'\d{2,3}', grp)}


def apply(result, blocked_path, today=None):
    today = today or dt.date.today(); p = Path(blocked_path)
    data = json.loads(p.read_text()) if p.exists() else {'blocked': []}
    cur = data.setdefault('blocked', []); log = []
    def live(key): return [b for b in cur if b.get('key') == key and str(b.get('until', '')) >= today.isoformat()]
    for a in result['actions']:
        if a['action'] not in ('block', 'hold'): continue
        if a['key'].startswith('visual_mode:'):
            would = {b['key'].split(':')[1] for b in cur if b.get('key', '').startswith('visual_mode:') and str(b.get('until', '')) >= today.isoformat()} | {a['key'].split(':')[1]}
            if all(m in would for m in MODES):
                log.append(f"skipped {a['action']} of {a['key']}: it would leave no visual mode"); continue
        if any(b.get('action_id') == a['action_id'] for b in cur):
            log.append(f"{a['action']} {a['key']} on the same evidence is already recorded ({a['action_id']}): nothing changes"); continue
        if any(str(b['until']) >= a['until'] for b in live(a['key'])):
            log.append(f"{a['key']} already blocked until at least {a['until']}"); continue
        prior = [b for b in cur if b.get('key') == a['key']]
        cited = set().union(*[_cited(b) for b in prior]) if prior else set()
        last_block = max((str(b.get('since', '')) for b in prior if b.get('kind', 'block') == 'block'), default='')
        ev = [e for e in a['evidence'] if not last_block or str(e.get('date') or '') > last_block]
        if len(ev) < (4 if a['action'] == 'block' else 2):
            log.append(f"no renewal of {a['key']}: only {len(ev)} failures after its last block of {last_block}"); continue
        if not any(e['reel'] not in cited for e in ev):
            log.append(f"no renewal of {a['key']}: every failure ({', '.join(e['reel'] for e in ev)}) is already cited by an earlier entry"); continue
        why = ', '.join(f"{e['reel']} {int(e['views_48h'])}" for e in ev)
        cur.append({'key': a['key'], 'kind': a['action'], 'action_id': a['action_id'], 'since': today.isoformat(), 'until': a['until'], 'tz': 'Asia/Tehran',
                    'starts': today.isoformat() + 'T00:00:00+03:30', 'ends': a['until'] + 'T23:59:59+03:30', 'evidence_ids': [e['reel'] for e in ev], 'window_h': 48,
                    'reason': f"look_guard: {len(ev)} style failures in a row at 48 h ({why})"})
        log.append(f"{a['action']} {a['key']} until {a['until']} ({why})")
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n')
    return log


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--history', required=True); ap.add_argument('--windows', required=True); ap.add_argument('--blocked', required=True)
    ap.add_argument('--apply', action='store_true'); ap.add_argument('--today')
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    bl = Path(a.blocked); cur = json.loads(bl.read_text()).get('blocked', []) if bl.exists() else []
    res = evaluate(json.loads(Path(a.history).read_text()), json.loads(Path(a.windows).read_text()), today=today, blocked=cur)
    if a.apply: res['applied'] = apply(res, a.blocked, today=today)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(2 if any(x['action'] == 'diagnose' for x in res['actions']) else 0)
