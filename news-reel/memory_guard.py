#!/usr/bin/env python3
"""Analytic memory: rebuild the active view, refuse stale data, track recommendations (RUNBOOK V3.3).

  memory_guard.py usable --insights insights.json --inventory inventory.json      exit 0 usable, 6 not usable (prepare goes on with live research)
  memory_guard.py commit --staged new.json --live insights.json --good insights.good.json --inventory inventory.json
  memory_guard.py rec <new|decide|outcome|review|expire|active> --recs recommendations.json [--json '{...}']
"""
import argparse, datetime as dt, json, shutil, statistics, sys
from pathlib import Path

SCHEMA = 3
MAX_AGE_H = 30
REC_TTL_H = 48
TEHRAN = dt.timedelta(hours=3, minutes=30)
DECISIONS = ('accepted', 'rejected', 'deferred')
REVIEWS = ('continue', 'revise', 'stop', 'insufficient_evidence')
BLOCK_DAYS = 14
MIN_BASELINE_N = 3
PIVOT_MAX_DAYS = 4


def num(v):
    if v in (None, '', 'NA') or isinstance(v, bool): return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float('inf') else None


def ratio(a, b, k=1.0, nd=2):
    a, b = num(a), num(b)
    return None if a is None or not b else round(a / b * k, nd)


def parse(ts):
    return dt.datetime.fromisoformat(str(ts).replace('Z', '+00:00')).astimezone(dt.timezone.utc)


def iso(t):
    return t.astimezone(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def cid_num(cid):
    try:
        return int(str(cid).rsplit('-', 1)[1])
    except (IndexError, ValueError):
        return -1


def clean(items):
    """Feed items the automation made, one per media id; manual posts, tests and repeats are left out and counted."""
    seen, out, skipped, unmatched = set(), [], {'manual': 0, 'test': 0, 'duplicate': 0}, []
    for it in items:
        mid, cid, typ = str(it.get('media_id') or ''), str(it.get('content_id') or ''), it.get('type')
        if typ not in ('reel', 'carousel'): continue
        if mid in seen: skipped['duplicate'] += 1; continue
        seen.add(mid)
        if not cid: unmatched.append(mid); continue
        if cid == 'manual': skipped['manual'] += 1; continue
        if cid.upper().startswith('TEST') or it.get('test'): skipped['test'] += 1; continue
        out.append(it)
    return out, skipped, unmatched


def metrics(it):
    r = {'id': it['content_id'], 'media_id': str(it['media_id']), 'published_tehran': it.get('published_tehran'), 'age_h': num(it.get('age_h'))}
    for k in ('views', 'reach', 'shares', 'saves', 'avg_watch_s', 'duration_s', 'skip_rate'):
        r[k] = num(it.get(k))
    r['shares_per_1k'] = ratio(r['shares'], r['reach'], 1000, 1)
    r['saves_per_1k'] = ratio(r['saves'], r['reach'], 1000, 1)
    r['watch_ratio'] = ratio(r['avg_watch_s'], r['duration_s'], 1, 3)
    return r


def matched(windows, h, tol=2.0):
    """content_id -> the window row taken at the right age; a late or early reading is not a match."""
    out = {}
    for w in windows:
        wh, age = num(w.get('window_h')), num(w.get('age_h'))
        if wh == h and age is not None and abs(age - h) <= tol and str(w.get('run_id', '')).find('test') < 0:
            out[w['content_id']] = w
    return out


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def build(items, windows, history, recs, now, account_days_utc=(), consumed=()):
    feed, skipped, unmatched = clean(items)
    reels = sorted((i for i in feed if i['type'] == 'reel'), key=lambda i: i['published_tehran'])
    cars = sorted((i for i in feed if i['type'] == 'carousel'), key=lambda i: i['published_tehran'])
    stamp = iso(now)
    today = (now + TEHRAN).date()
    start, end = today - dt.timedelta(days=14), today - dt.timedelta(days=1)
    in14 = [i for i in reels if start.isoformat() <= str(i['published_tehran'])[:10] <= end.isoformat()]
    w24, w48 = matched(windows, 24), matched(windows, 48)
    m48 = [(i, w48[i['content_id']]) for i in in14 if i['content_id'] in w48]
    latest = [metrics(i) for i in reels[-6:]]
    measured = [i for i in reels if num(i.get('views')) is not None]
    dec = {'n': len(m48), 'views': med(num(w.get('views')) for _, w in m48), 'reach': med(num(w.get('reach')) for _, w in m48),
           'shares_per_1k': med(ratio(w.get('shares'), w.get('reach'), 1000, 1) for _, w in m48), 'skip_rate': med(num(w.get('skip_rate')) for _, w in m48)}
    rank = sorted(m48, key=lambda t: num(t[1].get('views')) or 0, reverse=True)
    enough = len(rank) >= 3
    sequels = {str(h.get('series') or '') for h in history if (h.get('series_part') or 0) and (h.get('series_part') or 0) > 1}
    by_id = {h.get('reel'): h for h in history}
    part2 = []
    for i in reels:
        w = w24.get(i['content_id'])
        if not w or (num(w.get('views')) or 0) < 20000: continue
        if i['content_id'] in consumed: continue
        series = str((by_id.get(i['content_id']) or {}).get('series') or '')
        if series and series in sequels: continue
        part2.append({'content_id': i['content_id'], 'views_24h': num(w.get('views')), 'basis': 'matched 24 h window', 'state': 'nomination',
                      'requires': 'a sourced new fact and the V2.2 novelty check before any sequel'})
    days = []
    for d in account_days_utc:
        f, nf = num(d.get('reach_followers')), num(d.get('reach_non_followers'))
        days.append({'date_utc': d.get('date_utc'), 'reach_followers': f, 'reach_non_followers': nf,
                     'share_non_followers': None if f is None or nf is None or not (f + nf) else round(nf / (f + nf), 4)})
    return {
        'schema': SCHEMA, 'measured_at': stamp, 'recommendations_available': True,
        'built_from': {'feed_items': len(feed), 'windows_rows': len(windows), 'history_rows': len(history), 'skipped': skipped, 'unmatched_media_ids': unmatched},
        'inventory': {'newest_published': {'reel': reels[-1]['content_id'] if reels else None, 'carousel': cars[-1]['content_id'] if cars else None},
                      'newest_measured': {'reel': measured[-1]['content_id'] if measured else None}, 'n_reels': len(reels), 'n_carousels': len(cars)},
        'reels_latest': {'n': len(latest), 'start': latest[0]['published_tehran'] if latest else None, 'end': latest[-1]['published_tehran'] if latest else None,
                         'measured_at': stamp, 'age_basis': 'latest value at measured_at, not age matched', 'items': latest},
        'medians_14d': {'n': len(in14), 'start': start.isoformat(), 'end': end.isoformat(), 'tz': 'Asia/Tehran', 'measured_at': stamp,
                        'decision_48h': dec, 'descriptive_latest': {'views': med(num(i.get('views')) for i in in14), 'reach': med(num(i.get('reach')) for i in in14)}},
        'leaders': [w['content_id'] for _, w in rank[:3]] if enough else [],
        'laggards': [w['content_id'] for _, w in rank[-3:]] if enough else [],
        'ranking_note': None if enough else f'{len(rank)} matched 48 h observations: not enough to name leaders or laggards',
        'part2_candidates': part2, 'consumed_nominations': sorted(consumed),
        'account_days_utc': days, 'slots_tz': 'Asia/Tehran',
        'recommendations': active(recs, now),
    }


def validate(doc, items, now):
    """(ok, reasons). A legacy or stale file is not usable for topic choice; production still runs on live research."""
    why = []
    feed, _, _ = clean(items)
    reels = sorted((i for i in feed if i['type'] == 'reel'), key=lambda i: i['published_tehran'])
    newest = reels[-1]['content_id'] if reels else None
    ids = {i['content_id'] for i in feed}
    if not isinstance(doc, dict): return False, ['insights is not a JSON object']
    if doc.get('schema') != SCHEMA:
        why.append('no schema 3: blocks carry no n, start, end or measured_at')
        rl = doc.get('reels_latest')
        last = max((r.get('id') for r in rl if isinstance(r, dict) and r.get('id')), key=cid_num, default=None) if isinstance(rl, list) else None
        if last and newest and last != newest: why.append(f'reels_latest ends at {last} while the inventory is at {newest}')
        return False, why
    try:
        age = (now - parse(doc['measured_at'])).total_seconds() / 3600
        if age > MAX_AGE_H: why.append(f'measured {age:.1f} h ago (limit {MAX_AGE_H} h)')
        if age < -1: why.append('measured_at is in the future')
    except (KeyError, ValueError):
        why.append('measured_at missing or unreadable')
    for b in ('reels_latest', 'medians_14d'):
        blk = doc.get(b)
        if not isinstance(blk, dict) or any(k not in blk for k in ('n', 'start', 'end', 'measured_at')):
            why.append(f'{b} lacks n, start, end or measured_at')
    inv = (doc.get('inventory') or {}).get('newest_published') or {}
    if inv.get('reel') != newest: why.append(f"newest published reel in the file is {inv.get('reel')}, the inventory says {newest}")
    got = [r.get('id') for r in (doc.get('reels_latest') or {}).get('items', [])] if isinstance(doc.get('reels_latest'), dict) else []
    if newest and newest not in got: why.append(f'reels_latest does not reach {newest}')
    for name in ('leaders', 'laggards'):
        gone = [x for x in doc.get(name) or [] if x not in ids]
        if gone: why.append(f'{name} name items that are not in the inventory: {gone}')
    for c in doc.get('part2_candidates') or []:
        if c.get('content_id') not in ids: why.append(f"sequel nomination {c.get('content_id')} is not in the inventory")
        if c.get('content_id') in (doc.get('consumed_nominations') or []): why.append(f"sequel nomination {c.get('content_id')} was already used")
    if doc.get('slots_tz') != 'Asia/Tehran' or any('date_utc' not in d for d in doc.get('account_days_utc') or []):
        why.append('account days must be UTC dates and slots Tehran time, kept apart')
    for r in doc.get('recommendations') or []:
        why += [f"recommendation {r.get('id')}: {e}" for e in rec_errors(r)]
        if r.get('expires_at') and parse(r['expires_at']) <= now: why.append(f"recommendation {r.get('id')} expired")
    return not why, why


def pivot_view(doc, now):
    """The pivot block only while it is fresh (written in the last PIVOT_MAX_DAYS Tehran days), else None and the reason."""
    pv = doc.get('pivot') if isinstance(doc, dict) else None
    if not isinstance(pv, dict): return None, 'no pivot block'
    try:
        d = dt.date.fromisoformat(str(pv.get('date'))[:10])
    except ValueError:
        return None, 'pivot block has no readable date'
    age = ((now + TEHRAN).date() - d).days
    return (pv, None) if 0 <= age <= PIVOT_MAX_DAYS else (None, f'pivot block of {d} is {age} days old (limit {PIVOT_MAX_DAYS})')


def usable(doc, items, now):
    ok, why = validate(doc, items, now)
    pv, pv_why = pivot_view(doc, now)
    return {'recommendations_available': ok, 'reasons': why, 'pivot': pv if ok else None, 'pivot_reason': pv_why if ok else 'file not usable',
            'recommendations': (doc.get('recommendations') or []) if ok else [],
            'part2_candidates': (doc.get('part2_candidates') or []) if ok else [],
            'continue_with': None if ok else 'verified live research (RUNBOOK 000): no recommendation, leader or sequel nomination from this file'}


def commit(staged, live, good, items, now):
    """Replace the live file only with a staged file that validates and reloads; otherwise keep the last good one."""
    staged, live, good = Path(staged), Path(live), Path(good)
    status = live.with_suffix('.status.json')
    try:
        doc = json.loads(staged.read_text())
        ok, why = validate(doc, items, now)
    except (OSError, ValueError) as e:
        ok, why = False, [f'staged file unreadable or incomplete: {e}']
    if ok:
        tmp = live.with_suffix('.tmp')
        tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1))
        if json.loads(tmp.read_text()) != doc:
            ok, why = False, ['reload of the written file differs']
            tmp.unlink()
        else:
            tmp.replace(live); shutil.copyfile(live, good)
    status.write_text(json.dumps({'recommendations_available': ok, 'reasons': why, 'checked_at': iso(now),
                                  'last_good': str(good) if good.exists() else None}, ensure_ascii=False, indent=1))
    return ok, why


def rec_errors(r):
    e = [f'{k} missing' for k in ('id', 'evidence_ids', 'created_at', 'expires_at', 'hypothesis', 'kpi', 'comparison_group', 'owner', 'state') if not r.get(k)]
    if not e and (parse(r['expires_at']) - parse(r['created_at'])).total_seconds() > REC_TTL_H * 3600 + 1: e.append(f'expires more than {REC_TTL_H} h after creation')
    return e


def blocked_patterns(recs, now):
    out = {}
    for r in recs:
        rv = r.get('review') or {}
        if rv.get('verdict') == 'stop' and r.get('pattern') and parse(rv['at']) + dt.timedelta(days=BLOCK_DAYS) > now:
            out[r['pattern']] = iso(parse(rv['at']) + dt.timedelta(days=BLOCK_DAYS))
    return out


def rec_new(recs, evidence_ids, hypothesis, kpi, comparison_group, owner, now, pattern='', ttl_h=REC_TTL_H):
    if ttl_h > REC_TTL_H: raise ValueError(f'a recommendation expires within {REC_TTL_H} h')
    if pattern and pattern in blocked_patterns(recs, now): raise ValueError(f'pattern {pattern} is stopped until {blocked_patterns(recs, now)[pattern]}')
    day = (now + TEHRAN).strftime('%Y%m%d')
    r = {'id': f"REC-{day}-{sum(1 for x in recs if x['id'].startswith('REC-' + day)) + 1:02d}", 'evidence_ids': list(evidence_ids), 'created_at': iso(now),
         'expires_at': iso(now + dt.timedelta(hours=ttl_h)), 'hypothesis': hypothesis, 'kpi': kpi, 'comparison_group': comparison_group, 'owner': owner,
         'pattern': pattern, 'state': 'open', 'decision': None, 'outcomes': {}, 'review': None}
    bad = rec_errors(r)
    if bad: raise ValueError('; '.join(bad))
    recs.append(r)
    return r


def _get(recs, rid):
    for r in recs:
        if r['id'] == rid: return r
    raise KeyError(rid)


def rec_expire(recs, now):
    done = []
    for r in recs:
        if r['state'] in ('open', 'deferred') and parse(r['expires_at']) <= now:
            r['state'] = 'expired'; done.append(r['id'])
    return done


def rec_decide(recs, rid, decision, reason, by, now, content_id=None):
    r = _get(recs, rid); rec_expire(recs, now)
    if decision not in DECISIONS: raise ValueError(f'decision must be one of {DECISIONS}')
    if not reason: raise ValueError('a decision needs its reason')
    if r['state'] == 'expired': raise ValueError(f'{rid} expired at {r["expires_at"]}: it cannot steer a decision any more')
    if decision == 'accepted' and not content_id: raise ValueError('an accepted recommendation names the content it produced')
    r['decision'] = {'decision': decision, 'reason': reason, 'by': by, 'at': iso(now), 'content_id': content_id}
    r['state'] = decision
    return r


def rec_outcome(recs, rid, window_h, value, baseline, n_baseline, now):
    """Result of an accepted recommendation at 24, 48 or 72 h against same-age content; unknown stays unknown."""
    r = _get(recs, rid)
    if int(window_h) not in (24, 48, 72): raise ValueError('window is 24, 48 or 72')
    rel = ratio(value, baseline, 1, 2)
    judgeable = rel is not None and (num(n_baseline) or 0) >= MIN_BASELINE_N
    r['outcomes'][str(int(window_h))] = {'value': num(value), 'baseline_same_age': num(baseline), 'n_baseline': n_baseline, 'vs_baseline': rel,
                                         'judgeable': judgeable, 'result': 'unknown' if not judgeable else ('above' if rel >= 1 else 'below'), 'at': iso(now)}
    return r


def rec_review(recs, rid, verdict, by, now, note=''):
    r = _get(recs, rid)
    if verdict not in REVIEWS: raise ValueError(f'verdict must be one of {REVIEWS}')
    r['review'] = {'verdict': verdict, 'by': by, 'at': iso(now), 'note': note}
    return r


def auto_stop(recs, now, floor=0.5):
    """A pattern whose last two accepted recommendations both ended under half a valid same-age baseline at 48 h is stopped
    for BLOCK_DAYS. A zero, missing or thin baseline (n < MIN_BASELINE_N) is not judgeable. This stops the content
    hypothesis only; it never writes to blocked_looks.json (looks are judged by look_guard.py)."""
    stopped = []
    for p in sorted({r.get('pattern') for r in recs if r.get('pattern')}):
        runs = [r for r in recs if r.get('pattern') == p and r['state'] == 'accepted' and '48' in r['outcomes']]
        last = runs[-2:]
        if len(last) == 2 and all(o['outcomes']['48'].get('judgeable', o['outcomes']['48']['vs_baseline'] is not None) and o['outcomes']['48']['vs_baseline'] < floor for o in last):
            if (last[-1].get('review') or {}).get('verdict') != 'stop':
                rec_review(recs, last[-1]['id'], 'stop', 'auto', now, 'two accepted runs in a row under half the same-age baseline at 48 h')
                stopped.append(p)
    return stopped


def active(recs, now):
    return [r for r in recs or [] if r.get('state') == 'open' and parse(r['expires_at']) > now and not rec_errors(r)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['usable', 'commit', 'rec']); ap.add_argument('op', nargs='?')
    for k in ('insights', 'inventory', 'staged', 'live', 'good', 'recs', 'json', 'now'): ap.add_argument('--' + k)
    a = ap.parse_args()
    now = parse(a.now) if a.now else dt.datetime.now(dt.timezone.utc)
    if a.cmd == 'usable':
        try:
            doc = json.loads(Path(a.insights).read_text())
        except (OSError, ValueError) as e:
            doc = None; print(json.dumps({'recommendations_available': False, 'reasons': [f'insights unreadable: {e}']})); sys.exit(6)
        r = usable(doc, json.loads(Path(a.inventory).read_text()), now)
        print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(0 if r['recommendations_available'] else 6)
    if a.cmd == 'commit':
        ok, why = commit(a.staged, a.live, a.good, json.loads(Path(a.inventory).read_text()), now)
        print(json.dumps({'committed': ok, 'reasons': why}, ensure_ascii=False)); sys.exit(0 if ok else 6)
    p = Path(a.recs); recs = json.loads(p.read_text()) if p.exists() else []
    j = json.loads(a.json) if a.json else {}
    try:
        if a.op == 'new': out = rec_new(recs, now=now, **j)
        elif a.op == 'decide': out = rec_decide(recs, now=now, **j)
        elif a.op == 'outcome': out = rec_outcome(recs, now=now, **j)
        elif a.op == 'review': out = rec_review(recs, now=now, **j)
        elif a.op == 'expire': out = {'expired': rec_expire(recs, now), 'auto_stopped': auto_stop(recs, now)}
        elif a.op == 'active': out = active(recs, now)
        else: sys.exit('rec needs new | decide | outcome | review | expire | active')
    except (ValueError, KeyError, TypeError) as e:
        print(json.dumps({'ok': False, 'error': str(e)}, ensure_ascii=False)); sys.exit(2)
    p.write_text(json.dumps(recs, ensure_ascii=False, indent=1))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
