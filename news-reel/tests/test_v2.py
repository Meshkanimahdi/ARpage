#!/usr/bin/env python3
"""Regression tests for the V2 controls. Run: python3 news-reel/tests/test_v2.py  (exit 0 = all pass)."""
import json, subprocess, sys, tempfile, datetime as dt
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import dedupe, critic_check, look_guard

FAILS = []
def ok(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{detail}]' if detail and not cond else ''))
    if not cond: FAILS.append(name)

# ---------------------------------------------------------------- 1. repeats (history as it was on 2026-12-16)
HIST = [
 {'reel': 'REEL-080', 'theme': 'warren-buffett-death', 'ai_anchor': 'https://www.cbsnews.com/news/warren-buffett-berkshire-hathaway-dies-age-96/'},
 {'reel': 'REEL-094', 'theme': 'chatgpt-iran-paid-accounts', 'ai_anchor': 'https://example.org/a'},
 {'reel': 'REEL-098', 'theme': 'chatgpt-voice-note-summary', 'ai_anchor': 'https://example.org/b'},
 {'reel': 'REEL-099', 'theme': 'openai-math-proof-claims', 'ai_anchor': 'https://example.org/riemann-claims'},
 {'reel': 'REEL-101', 'theme': 'apple-2027-iphone-roadmap', 'ai_anchor': 'https://example.org/c'},
]
def flagged(story): return {r for r, _ in dedupe.repeats(story, HIST)}
ok('080/086 under their own names', 'REEL-080' in flagged({'entities': ['Warren Buffett'], 'event': 'price is not value lesson', 'claim': 'price is what you pay', 'theme': 'warren-buffett-price-value'}))
ok('080/086 under changed names', 'REEL-080' in flagged({'entities': ['Warren Buffett', 'Berkshire Hathaway'], 'event': 'obituary and lessons', 'claim': 'the Oracle of Omaha is gone', 'theme': 'oracle-of-omaha-obituary'}))
ok('099/102 under their own names', 'REEL-099' in flagged({'entities': ['OpenAI'], 'event': 'math proof verified by computer', 'claim': 'the proof was machine checked', 'theme': 'openai-math-proof-update'}))
ok('099/102 under changed names', 'REEL-099' in flagged({'entities': ['OpenAI', 'Lean'], 'event': 'Riemann proof checked in Lean', 'claim': 'the claimed proof was formalised', 'theme': 'riemann-lean-formalisation'}))
ok('same company, different story is not flagged', flagged({'entities': ['OpenAI'], 'event': 'Sora pricing change', 'claim': 'Sora got a cheaper tier', 'theme': 'sora-cheaper-tier'}) == set())
ok('unrelated story is not flagged', flagged({'entities': ['Nintendo'], 'event': 'Switch 3 price announced', 'claim': 'Nintendo set the price', 'theme': 'nintendo-switch-3-price'}) == set())
ok('same source URL is flagged', 'REEL-098' in flagged({'entities': ['X'], 'event': 'y', 'claim': 'z', 'theme': 'q', 'ai_anchor': {'url': 'https://example.org/b?utm=1'}}))

# ---------------------------------------------------------------- 2. critic routing
with tempfile.TemporaryDirectory() as t:
    t = Path(t); want = {'slot_id': '2026-12-17|12:00', 'run_id': 'RUN-A', 'content_id': 'REEL-105', 'revision': '2', 'phase': 'concept'}
    good = {'routing': dict(want, critic='critic-concept'), 'verdict': 'pass', 'scores': {'clarity': 8, 'hook': 7}}
    (t / 'critic_concept.json').write_text(json.dumps(good))
    ok('critic: the matching verdict is accepted', critic_check.check(t / 'critic_concept.json', want)[0] == 0)
    other = json.loads(json.dumps(good)); other['routing']['run_id'] = 'RUN-B'
    (t / 'critic_concept.json').write_text(json.dumps(other))
    ok('critic: a verdict of another run is rejected', critic_check.check(t / 'critic_concept.json', want)[0] == 4)
    stale = json.loads(json.dumps(good)); stale['routing']['revision'] = '1'
    (t / 'critic_concept.json').write_text(json.dumps(stale))
    ok('critic: a verdict of an older revision is rejected', critic_check.check(t / 'critic_concept.json', want)[0] == 4)
    partial = {'routing': dict(want, critic='c'), 'verdict': 'pass'}
    (t / 'critic_concept.json').write_text(json.dumps(partial))
    ok('critic: a verdict without scores is rejected', critic_check.check(t / 'critic_concept.json', want)[0] == 4)
    ok('critic: a missing verdict is rejected, not passed', critic_check.check(t / 'nope.json', want)[0] == 4)
    bad = json.loads(json.dumps(good)); bad['verdict'] = 'fail'
    (t / 'critic_concept.json').write_text(json.dumps(bad))
    ok('critic: a matching fail stays a fail', critic_check.check(t / 'critic_concept.json', want)[0] == 3)

# ---------------------------------------------------------------- 3. look guard
def hist(n, cat='UI', vm='motion', start=1):
    return [{'reel': f'REEL-{200 + i}', 'date': (dt.date(2026, 12, start) + dt.timedelta(days=i)).isoformat(), 'category': cat, 'visual_mode': vm, 'prompt': '145-x'} for i in range(n)]
def win(views, base=None):
    w = [{'content_id': f'REEL-{200 + i}', 'window_h': 48, 'age_h': 48.3, 'views': v} for i, v in enumerate(views) if v is not None]
    return w
TODAY = dt.date(2026, 12, 20)
r = look_guard.evaluate(hist(4), win([210, 180, 250, 199]), baseline_median=1400, today=TODAY)
ok('guard: four failures in a row block the key for 14 days', any(a['action'] == 'block' and a['key'] == 'category:UI' and a['until'] == '2027-01-03' for a in r['actions']), json.dumps(r['actions'])[:300])
r = look_guard.evaluate(hist(4), win([210, 1800, 250, 199]), baseline_median=1400, today=TODAY)
ok('guard: one success among the four means no block', not any(a['action'] == 'block' for a in r['actions']))
r = look_guard.evaluate(hist(4), win([210, None, 250, 199]), baseline_median=1400, today=TODAY)
ok('guard: a missing 48 h observation is not a failure, no block', not any(a['action'] == 'block' for a in r['actions']))
ok('guard: two failures in a row put the key on hold', any(a['action'] == 'hold' and a['key'] == 'category:UI' for a in r['actions']), json.dumps(r['actions'])[:300])
r = look_guard.evaluate(hist(3), win([210, 180, 250]), baseline_median=1400, today=TODAY)
ok('guard: three failures in a row ask for a diagnosis', any(a['action'] == 'diagnose' for a in r['actions']))
r = look_guard.evaluate(hist(4), win([500, 450, 420, 410]), baseline_median=None, today=TODAY)
ok('guard: no baseline and views of 400+ are uncertain, no action', r['actions'] == [])
r = look_guard.evaluate(hist(4), win([300, 310, 320, 330]), baseline_median=None, today=TODAY)
ok('guard: no baseline but under 400 still fails', any(a['action'] == 'block' for a in r['actions']))
with tempfile.TemporaryDirectory() as t:
    b = Path(t) / 'blocked.json'; b.write_text(json.dumps({'blocked': [{'key': 'visual_mode:motion', 'since': '2026-12-16', 'until': '2026-12-30', 'reason': 'x'}]}))
    r = look_guard.evaluate(hist(4), win([210, 180, 250, 199]), baseline_median=1400, today=TODAY)
    look_guard.apply(r, b, today=TODAY)
    d = json.loads(b.read_text())['blocked']
    ok('guard: --apply adds the new block and keeps the existing one until its own expiry',
       any(x['key'] == 'category:UI' and x['until'] == '2027-01-03' for x in d) and any(x['key'] == 'visual_mode:motion' and x['until'] == '2026-12-30' for x in d), json.dumps(d)[:300])

print('\n%d failed' % len(FAILS) if FAILS else '\nall passed')
sys.exit(1 if FAILS else 0)
