#!/usr/bin/env python3
"""V3.1 acceptance tests (work order P0, sections A to D). Run: python3 news-reel/tests/test_v31.py  (exit 0 = all pass)."""
import datetime as dt, json, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import memory_guard as mg, look_guard as lg, dedupe

FAILS, EVIDENCE = [], {}
def raises(fn, exc=ValueError):
    try: fn()
    except exc: return True
    return False
def ok(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{detail}]' if detail and not cond else ''))
    if not cond: FAILS.append(name)
UTC = dt.timezone.utc
BK = REPO / 'meshkani-pro' / 'backups' / 'pre-v3.1_2026-12-17'
HIST = json.loads((BK / 'motion_history.json').read_text())
H = {h['reel']: h for h in HIST}


# ---------------------------------------------------------------- A. AI label recovery
print('--- A. AI label recovery (meshkani-pro/workbench/ig_publish.py)')
ns = {'proxy_execute': lambda *a, **k: ({'data': {'id': 'X'}}, None)}
exec(compile((REPO / 'meshkani-pro' / 'workbench' / 'ig_publish.py').read_text(), 'ig_publish.py', 'exec'), ns)
publish_once = ns['publish_once']

class Rig:
    """Counts container, publish and read-back calls; read-back answers come from a script."""
    def __init__(self, publish_answer=None, reads=(), live=None, crash_on_save_after_publish=False):
        self.n = {'create': 0, 'publish': 0, 'read': 0, 'find_live': 0}; self.reads = list(reads); self.item = {}
        self.publish_answer, self.live, self.crash = publish_answer, live, crash_on_save_after_publish
    def create(self, kind, fields): self.n['create'] += 1; return {'container_id': 'C1', 'error': None}
    def publish(self, cid):
        self.n['publish'] += 1
        if isinstance(self.publish_answer, Exception): raise self.publish_answer
        return self.publish_answer
    def find(self, item): self.n['find_live'] += 1; return self.live
    def read(self, mid):
        self.n['read'] += 1; r = self.reads.pop(0) if self.reads else {'media_id': mid, 'is_ai_generated': True, 'error': None}
        if isinstance(r, Exception): raise r
        return r
    def save(self):
        if self.crash and self.item.get('status') == 'PUBLISHED' and 'ai_label' in self.item and 'state' not in self.item['ai_label']:
            self.crash = False; raise SystemExit('process stopped after the media id was saved')
    def run(self, kind='reel'):
        try:
            return publish_once(self.item, kind, {'caption': 'c'}, self.save, self.create, self.publish, self.find, self.read)
        except SystemExit:
            return self.item
    def counts(self): return dict(self.n)

r = Rig({'id': 'M1'}, reads=[ConnectionError('read cut')])
r.run(); c1 = r.counts(); inc1 = list(r.item['incidents']); r.run(); c2 = r.counts()
ok('A1 publish ok, read cut: one publish, the id is saved, an incident is open', c1 == {'create': 1, 'publish': 1, 'read': 1, 'find_live': 0} and r.item['media_id'] == 'M1' and inc1 == ['AI_LABEL_INCIDENT'], f'{c1} {inc1}')
ok('A1 next run records a second read of the same id and closes the incident', c2 == {'create': 1, 'publish': 1, 'read': 2, 'find_live': 0} and r.item['ai_label']['state'] == 'VERIFIED' and r.item['incidents'] == [] and r.item['incident_log'][0]['closed_utc'], str(c2))
EVIDENCE['A1 publish ok then read cut'] = {'after_run_1': c1, 'after_run_2': c2}

r = Rig({'id': 'M2'}, crash_on_save_after_publish=True)
r.item['ai_label'] = {}
r.run(); c1 = r.counts(); st1 = dict(status=r.item.get('status'), media_id=r.item.get('media_id'))
r.run(); c2 = r.counts()
ok('A2 process stopped between saving the id and the read: the id survives', st1 == {'status': 'PUBLISHED', 'media_id': 'M2'} and c1['read'] == 0, f'{st1} {c1}')
ok('A2 next run only reads that id: no container, no publish', c2 == {'create': 1, 'publish': 1, 'read': 1, 'find_live': 0} and r.item['ai_label']['state'] == 'VERIFIED', str(c2))
EVIDENCE['A2 stop between id save and read'] = {'after_run_1': c1, 'after_run_2': c2}

r = Rig({'id': 'M3'}, reads=[{'media_id': 'M3', 'is_ai_generated': False, 'error': None}])
r.run(); c1 = r.counts(); log1 = list(r.item['incident_log'])
r.run(); c2 = r.counts()
ok('A3 label read as false opens an incident with its reason', c1['read'] == 1 and r.item['incident_log'][0]['detail'] == 'label read as false' and log1, str(log1))
ok('A3 a later true read closes it and keeps the history of both reads', c2 == {'create': 1, 'publish': 1, 'read': 2, 'find_live': 0} and [h['is_ai_generated'] for h in r.item['ai_label']['history']] == [False, True] and r.item['incident_log'][0].get('closed_by') == 'read-back true')
EVIDENCE['A3 read false then true'] = {'after_run_1': c1, 'after_run_2': c2}

r.run(); r.run(); c3 = r.counts()
ok('A4 runs after verification make no call at all', c3 == c2, str(c3))
EVIDENCE['A4 reruns after verification'] = {'after_run_4': c3}

r = Rig({'id': 'M5'}, reads=[{'media_id': 'M5', 'is_ai_generated': None, 'error': 'HTTP 500'}] * 10)
for _ in range(8): r.run()
c = r.counts()
ok('A5 an answer that never comes stops at the read limit as UNVERIFIED with the incident open', c['publish'] == 1 and c['read'] == ns['MAX_READBACKS'] and r.item['ai_label']['state'] == 'UNVERIFIED' and r.item['incidents'] == ['AI_LABEL_INCIDENT'], str(c))
EVIDENCE['A5 read never answers'] = {'after_run_8': c}

r = Rig(None, live='M6')
r.run(); c = r.counts()
ok('A6 unknown publish answer: the live feed is checked first, then the label of the found id', c == {'create': 1, 'publish': 1, 'read': 1, 'find_live': 1} and r.item['reconciled'] is True, str(c))
r2 = Rig(TimeoutError('lost'), live=None); r2.run(); r2.run(); r2.run(); c2 = r2.counts()
ok('A6 not found on the feed: NEEDS_RECONCILIATION, no second publish, no read of an unknown id', c2 == {'create': 1, 'publish': 1, 'read': 0, 'find_live': 3} and r2.item['status'] == 'NEEDS_RECONCILIATION', str(c2))
EVIDENCE['A6 unknown publish answer'] = {'found_on_feed': c, 'not_found_3_runs': c2}

calls = []
ns2 = {'proxy_execute': lambda m, e, t, body=None, query_params=None: (calls.append(dict(body or {})), ({'data': {'id': 'C'}}, None))[1]}
exec(compile((REPO / 'meshkani-pro' / 'workbench' / 'ig_publish.py').read_text(), 'ig_publish.py', 'exec'), ns2)
for k in ('reel', 'story', 'carousel_parent', 'carousel_child'): ns2['create_container'](k, {'caption': 'c', 'is_ai_generated': True})
ok('A7 the label field is set on reel, story and carousel parent, never on a carousel child', [c.get('is_ai_generated') for c in calls] == [True, True, True, None])


# ---------------------------------------------------------------- B. no renewal on repeated evidence
print('--- B. look guard: one decision per evidence set (news-reel/look_guard.py)')
def hrow(i, day, **kw): return dict({'reel': f'REEL-{500 + i}', 'date': day.isoformat(), 'category': 'UI', 'visual_mode': 'image', 'prompt': '145-x', 'field': f'topic {i}'}, **kw)
D0 = dt.date(2026, 12, 1)
hist = [hrow(i, D0 + dt.timedelta(days=i)) for i in range(4)]
wins = [{'content_id': h['reel'], 'window_h': 48, 'age_h': 48.2, 'views': 200} for h in hist]
day1 = dt.date(2026, 12, 6); end = day1 + dt.timedelta(days=14)
with tempfile.TemporaryDirectory() as t:
    b = Path(t) / 'blocked.json'; b.write_text(json.dumps({'blocked': []}))
    logs = {}
    for label, d in (('day 1', day1), ('day 2', day1 + dt.timedelta(days=1)), ('last day', end), ('day after', end + dt.timedelta(days=1))):
        res = lg.evaluate(hist, wins, baseline_median=1400, today=d); logs[label] = lg.apply(res, b, today=d)
    entries = [x for x in json.loads(b.read_text())['blocked'] if x['key'] == 'category:UI']
    ok('B1 four runs on the same evidence give one block and one end date', len(entries) == 1 and entries[0]['until'] == end.isoformat(), json.dumps(entries)[:300])
    ok('B2 the block id is stable and does not contain the run date', entries[0]['action_id'] == lg.action_id({'key': 'category:UI', 'action': 'block', 'evidence': [{'reel': h['reel']} for h in hist]}) and day1.isoformat() not in entries[0]['action_id'])
    ok('B3 start and end are stored as Tehran times', entries[0]['tz'] == 'Asia/Tehran' and entries[0]['starts'].endswith('+03:30') and entries[0]['ends'] == end.isoformat() + 'T23:59:59+03:30')
    ok('B4 the block is in force on its last day and not the day after', lg.in_force(entries[0], end) and not lg.in_force(entries[0], end + dt.timedelta(days=1)))
    ok('B5 the day after expiry the same evidence does not revive it', not any(lg.in_force(x, end + dt.timedelta(days=1)) for x in json.loads(b.read_text())['blocked'] if x['key'] == 'category:UI'), str(logs['day after']))
    EVIDENCE['B same evidence on four days'] = {k: v for k, v in logs.items()}
    hist2 = hist + [hrow(10, end + dt.timedelta(days=2))]
    wins2 = wins + [{'content_id': 'REEL-510', 'window_h': 48, 'age_h': 48.1, 'views': 150}]
    cur = lambda: json.loads(b.read_text())['blocked']
    d = end + dt.timedelta(days=4); res = lg.evaluate(hist2, wins2, baseline_median=1400, today=d, blocked=cur()); lg1 = lg.apply(res, b, today=d)
    n1 = len([x for x in json.loads(b.read_text())['blocked'] if x['key'] == 'category:UI'])
    ok('B6 one fresh failure after the block is not enough for a new decision', n1 == 1, str(lg1))
    hist3 = hist2 + [hrow(11, end + dt.timedelta(days=5))]
    wins3 = wins2 + [{'content_id': 'REEL-511', 'window_h': 48, 'age_h': 48.0, 'views': 160}]
    d = end + dt.timedelta(days=7); res = lg.evaluate(hist3, wins3, baseline_median=1400, today=d, blocked=cur()); lg2 = lg.apply(res, b, today=d)
    new = [x for x in json.loads(b.read_text())['blocked'] if x['key'] == 'category:UI'][1:]
    ok('B7 a second fresh failure records a new hold with only the fresh evidence and a new id', len(new) == 1 and new[0]['kind'] == 'hold' and new[0]['evidence_ids'] == ['REEL-510', 'REEL-511'] and new[0]['action_id'] != entries[0]['action_id'], json.dumps(new)[:300])
    EVIDENCE['B fresh evidence'] = {'one_fresh_failure': lg1, 'two_fresh_failures': lg2}
    b.write_text(json.dumps({'blocked': json.loads((BK / 'blocked_looks.json').read_text())['blocked']}))
    real = [H[f'REEL-{n:03d}'] for n in range(90, 104)]
    rw = [{'content_id': h['reel'], 'window_h': 48, 'age_h': 48.0, 'views': (1245 if h['reel'] == 'REEL-099' else 210)} for h in real]
    before = json.loads(b.read_text())['blocked']
    for d in (dt.date(2026, 12, 18), dt.date(2026, 12, 30), dt.date(2026, 12, 31)):
        lg.apply(lg.evaluate(real, rw, baseline_median=1400, today=d, blocked=json.loads(b.read_text())['blocked']), b, today=d)
    ok('B8 the live blocks of 16 Dec are not renewed by the reels they were based on', json.loads(b.read_text())['blocked'] == before)


# ---------------------------------------------------------------- C. hypothesis versus look
print('--- C. content hypothesis versus visual look')
NOW = dt.datetime(2026, 12, 17, 6, 0, tzinfo=UTC)
def two_runs(base, n, pattern='question headline on money stories'):
    recs = []
    for i, v in enumerate((90, 80)):
        x = mg.rec_new(recs, ['REEL-090'], 'a direct money question lifts 48 h views', 'views at 48 h', 'same-age reels, 14 days', 'ANALYTICS', NOW + dt.timedelta(hours=i), pattern=pattern)
        mg.rec_decide(recs, x['id'], 'accepted', 'fits the day', 'PREPARE', NOW + dt.timedelta(hours=i), f'REEL-60{i}')
        mg.rec_outcome(recs, x['id'], 48, v, base, n, NOW + dt.timedelta(days=2, hours=i))
    return recs
recs = two_runs(400, 8); stopped = mg.auto_stop(recs, NOW + dt.timedelta(days=3))
ok('C1 two accepted runs in a row under half a valid same-age baseline stop the hypothesis', stopped == ['question headline on money stories'])
blocked_until = mg.blocked_patterns(recs, NOW + dt.timedelta(days=3))['question headline on money stories']
ok('C2 the stop lasts 14 days and refuses a new recommendation of that pattern meanwhile',
   (mg.parse(blocked_until) - (NOW + dt.timedelta(days=3))).days in (13, 14) and raises(lambda: mg.rec_new(recs, ['REEL-090'], 'h', 'k', 'g', 'A', NOW + dt.timedelta(days=5), pattern='question headline on money stories')))
ok('C3 after 14 days the pattern may be tried again', 'question headline on money stories' not in mg.blocked_patterns(recs, NOW + dt.timedelta(days=18)))
ok('C4 a zero baseline is not judgeable and stops nothing', mg.auto_stop(two_runs(0, 8), NOW + dt.timedelta(days=3)) == [])
ok('C5 a missing baseline is not judgeable and is not read as zero', mg.auto_stop(two_runs(None, 8), NOW + dt.timedelta(days=3)) == [] and two_runs(None, 8)[0]['outcomes']['48']['result'] == 'unknown')
ok('C6 a baseline of only two reels is not judgeable', mg.auto_stop(two_runs(400, 2), NOW + dt.timedelta(days=3)) == [])
with tempfile.TemporaryDirectory() as t:
    b = Path(t) / 'blocked.json'; b.write_text((BK / 'blocked_looks.json').read_text()); before = b.read_text()
    mg.auto_stop(two_runs(400, 8), NOW + dt.timedelta(days=3))
    ok('C7 a hypothesis stop never writes to the blocked looks', b.read_text() == before)
style = [hrow(i, dt.date(2026, 12, 1) + dt.timedelta(days=i), category='PHOTO', visual_mode='image') for i in range(4)]
sw = [{'content_id': h['reel'], 'window_h': 48, 'age_h': 48.0, 'views': 210, 'avg_watch_s': 4, 'duration_s': 40, 'skip_rate': 70} for h in style]
acts = lambda n: {(a['action'], a['key']) for a in lg.evaluate(style[:n], sw[:n], baseline_median=1400, today=dt.date(2026, 12, 8))['actions']}
ok('C8 look: two failures in a row hold the key', ('hold', 'category:PHOTO') in acts(2) and not any(a == 'block' for a, _ in acts(2)))
ok('C9 look: three failures ask for a diagnosis before the next prepare', ('diagnose', 'category:PHOTO') in acts(3))
ok('C10 look: four valid failures block the key for 14 days', ('block', 'category:PHOTO') in acts(4))
ok('C11 a look block leaves the content hypothesis ledger untouched', mg.blocked_patterns(two_runs(900, 8), NOW + dt.timedelta(days=3)) == {})
res = lg.evaluate(style[:1], [dict(sw[0], views=None)], baseline_median=None, today=dt.date(2026, 12, 8))
ok('C12 a missing 48 h value stays missing, never zero', res['rows'][0]['status'] == 'missing' and res['rows'][0]['views_48h'] is None)

print('--- C. analytic memory with the real inventory shape')
items = [{'media_id': f'IG{n}', 'content_id': f'REEL-{n:03d}', 'type': 'reel', 'published_tehran': (dt.date(2026, 10, 23) + dt.timedelta(days=(n - 1) * 54 // 103)).isoformat() + 'T12:00',
          'views': (300 if n <= 101 else None), 'reach': 250, 'age_h': 40} for n in range(1, 104)]
legacy = json.loads((BK / 'insights.json').read_text())
u = mg.usable(legacy, items, NOW)
ok('C13 the live file (reels_latest to REEL-040, inventory to REEL-103) is refused with both reasons', not u['recommendations_available'] and any('REEL-040' in x and 'REEL-103' in x for x in u['reasons']), str(u['reasons']))
ok('C14 the old recommendations are set aside and live research is the way on', u['recommendations'] == [] and u['pivot'] is None and 'live research' in u['continue_with'])
recs = []
old = mg.rec_new(recs, ['REEL-040'], 'old idea', 'views at 48 h', 'same-age', 'ANALYTICS', NOW - dt.timedelta(days=3))
wins = [{'content_id': 'REEL-090', 'window_h': 24, 'age_h': 24.1, 'views': 26000, 'reach': 20000}, {'content_id': 'REEL-095', 'window_h': 24, 'age_h': 23.9, 'views': 22000, 'reach': 15000}]
snap = mg.build(items, wins, [], recs, NOW, consumed=['REEL-090'])
ok('C15 the test rebuild records the newest published and the newest measured id separately',
   snap['inventory']['newest_published']['reel'] == 'REEL-103' and snap['inventory']['newest_measured']['reel'] == 'REEL-101', str(snap['inventory']))
ok('C16 an expired recommendation is not in the active list', snap['recommendations'] == [] and old['id'])
ok('C17 a consumed sequel nomination does not return to the queue', [c['content_id'] for c in snap['part2_candidates']] == ['REEL-095'], str(snap['part2_candidates']))
pv_old = dict(snap, pivot={'date': '2026-12-12', 'diagnosis': 'x'}); pv_new = dict(snap, pivot={'date': '2026-12-16', 'diagnosis': 'y'})
ok('C18 a pivot block older than 4 days is withheld, a fresh one is handed out', mg.pivot_view(pv_old, NOW)[0] is None and mg.pivot_view(pv_new, NOW)[0]['diagnosis'] == 'y')


# ---------------------------------------------------------------- D. repeat check
print('--- D. repeat check (news-reel/dedupe.py, used by concept_gate.py)')
def as_story(h, **kw):
    ents = {'REEL-078': ['Apple', 'OpenAI', 'Tang Tan'], 'REEL-099': ['OpenAI'], 'REEL-102': ['OpenAI'], 'REEL-080': ['Warren Buffett'], 'REEL-086': ['Warren Buffett']}[h['reel']]
    return dict({'entities': ents, 'event': h['theme'].replace('-', ' '), 'claim': h.get('field', ''), 'theme': h['theme'], 'ai_anchor': h['ai_anchor'], 'date': h['date']}, **kw)
r = dedupe.assess(as_story(H['REEL-099']), [H['REEL-078']], today='2026-12-13')
ok('D1 078 against 099: two different events, no rejection', r['verdict'] == 'new', json.dumps(r['matches'])[:300])
s102 = as_story(H['REEL-102'], theme='riemann-claim-second-look', event='math proof claims second look', ai_anchor='https://example.org/other-copy')
r = dedupe.assess(s102, [H['REEL-078'], H['REEL-099']], today='2026-12-15')
ok('D2 099 against 102 under another title and id, no new evidence: repeat, referred to 099', r['verdict'] == 'repeat' and r['strongest']['reel'] == 'REEL-099', json.dumps(r['matches'])[:300])
r = dedupe.assess(as_story(H['REEL-086']), [H['REEL-080']], today='2026-12-05')
ok('D3 080 against 086, the same news rewritten: rejected, referred to 080', r['verdict'] == 'repeat' and r['strongest']['reel'] == 'REEL-080')
r = dedupe.assess({'entities': ['OpenAI'], 'event': 'earbuds device launch', 'claim': 'OpenAI sells its first earbuds', 'theme': 'openai-earbuds-launch', 'date': '2026-12-17'},
                  [H['REEL-078'], H['REEL-099'], H['REEL-102']], today='2026-12-17')
ok('D4 the same company with an independent event passes', r['verdict'] == 'new', json.dumps(r['matches'])[:300])
r = dedupe.assess({'entities': ['Warren Buffett'], 'event': 'letter auction charity', 'claim': 'his annual letters are auctioned', 'theme': 'buffett-letters-auction', 'date': '2027-01-20'},
                  [H['REEL-080']], today='2027-01-20')
ok('D5 the same person with an independent event weeks later passes', r['verdict'] == 'new', json.dumps(r['matches'])[:300])
maths = {'entities': ['OpenAI', 'Michael Rubinstein'], 'event': 'math proof update independent check', 'theme': 'openai-math-proof-update', 'date': '2026-12-17',
         'claim': 'An independent mathematician checked the formal proof: all 1083 files compiled; experts have not confirmed the statements yet.'}
r = dedupe.assess(maths, [H['REEL-078'], H['REEL-099']], today='2026-12-17')
ok('D6 main test, 078 and 099 both in the history: the maths story is referred to 099 and 078 is not a reason at all',
   r['verdict'] == 'repeat' and r['strongest']['reel'] == 'REEL-099' and 'REEL-078' not in [m['reel'] for m in r['matches']], json.dumps(r['matches'])[:400])
ok('D6 the shared word "files" is never evidence', all('files' not in m.get('shared_claim_words', []) + m.get('shared_event_words', []) for m in r['matches']))
EVIDENCE['D6 main test'] = r
upd = dict(maths, update={'previous_fact': 'REEL-102: the formal proof passed software checks', 'new_fact': 'a named mathematician signed a written review on 2026-12-16', 'source': 'https://example.org/review'})
r = dedupe.assess(upd, [H['REEL-078'], H['REEL-099']], today='2026-12-17')
ok('D7 a past story with a documented new fact: both statements and the source are recorded and the angle and cover go to review',
   r['verdict'] == 'update' and r['update']['previous_fact'] and r['update']['new_fact'] and r['update']['source'] and 'cover' in r['update']['next'])
r = dedupe.assess({'entities': ['OpenAI'], 'event': 'proof checker tool', 'claim': 'a new checker tool', 'theme': 'openai-proof-checker', 'date': '2026-12-17'}, [H['REEL-099']], today='2026-12-17')
ok('D8 one shared organisation and one shared event word is ambiguous: sent to review, not rejected or passed', r['verdict'] == 'review', json.dumps(r['matches'])[:300])

out = REPO / 'work' / 'v31' / 'tests'; out.mkdir(parents=True, exist_ok=True)
(out / 'test_v31_evidence.json').write_text(json.dumps(EVIDENCE, ensure_ascii=False, indent=1, default=str))
print('\n%d failed' % len(FAILS) if FAILS else '\nall passed')
sys.exit(1 if FAILS else 0)
