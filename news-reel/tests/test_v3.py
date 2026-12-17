#!/usr/bin/env python3
"""Positive and negative tests for the V3 controls. Run: python3 news-reel/tests/test_v3.py [--no-render]  (exit 0 = all pass)."""
import datetime as dt, hashlib, importlib.util, json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(REPO / 'meshkani-pro' / 'scripts'))
import critic_check, memory_guard as mg, evidence_pack, cost_ledger, cover_pick

FAILS, SKIPS = [], []
def ok(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{detail}]' if detail and not cond else ''))
    if not cond: FAILS.append(name)
def raises(fn, exc=ValueError):
    try: fn()
    except exc: return True
    return False
UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 17, 2, 30, tzinfo=UTC)
BK = REPO / 'meshkani-pro' / 'backups' / 'pre-v3_2026-12-17'

# ---------------------------------------------------------------- A. reviewer identity
print('--- A. reviewer identity')
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    want = {'slot_id': '2026-12-18|12:00', 'run_id': 'RUN-A', 'content_id': 'REEL-104', 'revision': '2', 'phase': 'reel'}
    d1 = critic_check.dispatch(t, dict(want, revision='1'), 'critic-reel-7f3a', 'session_PUB')
    d2 = critic_check.dispatch(t, want, 'critic-reel-7f3a', 'session_PUB')
    full = {'cover_stop_power': 8, 'headline_clarity': 8, 'hook': 7, 'visual_match': 8, 'style_distinct': 7, 'motion_richness': 7}
    good = {'routing': dict(want, critic='critic-reel-7f3a', dispatch_id=d2['dispatch_id'], requested_by='session_PUB'), 'verdict': 'pass', 'scores': full}
    def run(v, session='session_PUB', w=want):
        (t / f"critic_{w['phase']}.json").write_text(json.dumps(v)); return critic_check.check(t / f"critic_{w['phase']}.json", w, session)
    def mut(**kw):
        v = json.loads(json.dumps(good))
        for k, x in kw.items():
            if k in ('verdict', 'scores'): v[k] = x
            else: v['routing'][k] = x
        return v
    ok('correct answer from the dispatched reviewer is accepted', run(good)[0] == 0, str(run(good)))
    ok('wrong reviewer name with the right run id is rejected', run(mut(critic='critic-reel-0000'))[0] == 4)
    ok('right name but another request (dispatch id) is rejected', run(mut(dispatch_id='deadbeefdeadbeef'))[0] == 4)
    ok('verdict requested by another session is rejected', run(mut(requested_by='session_SETUP'))[0] == 4)
    ok('check run from another session is rejected', run(good, session='session_OTHER')[0] == 4)
    ok('check without a session is rejected', run(good, session=None)[0] == 4)
    old = mut(revision='1', dispatch_id=d1['dispatch_id'])
    ok('verdict of the old revision is rejected', run(old)[0] == 4)
    ok('incomplete scores for the phase are rejected', run(mut(scores={'hook': 8, 'headline_clarity': 8}))[0] == 4)
    ok('a boolean score is rejected', run(mut(scores=dict(full, hook=True)))[0] == 4)
    ok('a score above 10 is rejected', run(mut(scores=dict(full, hook=11)))[0] == 4)
    ok('a negative score is rejected', run(mut(scores=dict(full, hook=-1)))[0] == 4)
    (t / 'critic_reel.json').write_text(json.dumps(mut(scores=dict(full, hook=1))).replace('"hook": 1', '"hook": NaN'))
    ok('a non-finite score is rejected', critic_check.check(t / 'critic_reel.json', want, 'session_PUB')[0] == 4)
    ok('a text score is rejected', run(mut(scores=dict(full, hook='8')))[0] == 4)
    ok('an unknown phase is rejected', critic_check.check(t / 'critic_reel.json', dict(want, phase='final'), 'session_PUB')[0] == 4)
    ok('a matching fail stays a fail', run(mut(verdict='fail'))[0] == 3)
    hw = dict(want, phase='hook')
    dh = critic_check.dispatch(t, hw, 'critic-hook-21', 'session_PUB')
    hv = {'routing': dict(hw, critic='critic-hook-21', dispatch_id=dh['dispatch_id'], requested_by='session_PUB'), 'verdict': 'pass', 'scores': {'hook_score': 8}, 'first_answer_s': 5.5}
    ok('hook review: score 8 and answer at 5.5 s passes', run(hv, w=hw)[0] == 0)
    ok('hook review: score 6 is not a pass', run(dict(hv, scores={'hook_score': 6}), w=hw)[0] == 3)
    ok('hook review: first answer after 8 s is not a pass', run(dict(hv, first_answer_s=9.2), w=hw)[0] == 3)
    ok('hook review: missing first_answer_s is rejected', run({k: v for k, v in hv.items() if k != 'first_answer_s'}, w=hw)[0] == 4)
    cw = dict(want, phase='concept')
    cv = {'routing': dict(cw, critic='critic-c'), 'verdict': 'pass', 'scores': {'headline_clarity': 8}}
    ok('no dispatch record: the verdict is rejected', run(cv, w=cw)[0] == 4)
    (t / 'independent_verification.json').write_text(json.dumps({'run_id': 'RUN-A', 'content_id': 'REEL-104', 'revision': '2', 'phase': 'concept', 'verified_by': 'Mahdi', 'method': 'read the verdict file and the reviewer transcript'}))
    r = run(cv, w=cw)
    ok('no dispatch record but documented independent verification is accepted and labelled', r[0] == 0 and 'manual verification' in r[1][0], str(r))
    c = subprocess.run([sys.executable, str(HERE / 'critic_check.py'), '--dir', str(t), '--phase', 'reel', '--slot', want['slot_id'], '--run', 'RUN-A', '--content', 'REEL-104', '--revision', '2', '--session', 'session_OTHER'], capture_output=True, text=True)
    ok('command line: wrong session exits 4', c.returncode == 4, c.stdout[-200:])

# ---------------------------------------------------------------- B. analytic memory
print('--- B. analytic memory')
legacy = json.loads((BK / 'insights.json').read_text())
hist = json.loads((BK / 'motion_history.json').read_text())
inv_real = [{'media_id': 'M' + h['reel'], 'content_id': h['reel'], 'type': 'reel', 'published_tehran': h['date'] + 'T12:00'} for h in hist if h.get('reel', '').startswith('REEL-') and h.get('date')]
u = mg.usable(legacy, inv_real, NOW)
ok('fault reproduced: the live file of 16 Dec is refused', u['recommendations_available'] is False)
ok('fault reproduced: the warning names REEL-040 against REEL-103', any('REEL-040' in x and 'REEL-103' in x for x in u['reasons']), str(u['reasons']))
ok('stale file hands out no recommendation or sequel nomination', u['recommendations'] == [] and u['part2_candidates'] == [])
ok('stale file does not stop production: live research is named as the way on', 'live research' in (u['continue_with'] or ''))

def item(n, day, typ='reel', **kw):
    base = {'media_id': f'IG{n}', 'content_id': f"{'REEL' if typ == 'reel' else 'POST'}-{n}", 'type': typ, 'published_tehran': f'2026-12-{day:02d}T12:00', 'age_h': 40.0,
            'views': 300, 'reach': 250, 'shares': 2, 'saves': 1, 'avg_watch_s': 10.0, 'duration_s': 40.0}
    base.update(kw); return base
items = [item(200 + i, 6 + i) for i in range(10)] + [item(61, 14, 'carousel')]
items += [dict(item(300, 15), content_id='manual'), dict(item(301, 15), content_id='TEST-1'), dict(items[0]), dict(item(302, 15), content_id='')]
items[3].update(reach=0, shares=5); items[4].update(duration_s=None); items[5].update(views='', reach='NA')
wins = [{'content_id': f'REEL-{200 + i}', 'window_h': 48, 'age_h': 48.4, 'views': 400 + 100 * i, 'reach': 300 + 50 * i, 'shares': i, 'skip_rate': 40 + i} for i in range(5)]
wins += [{'content_id': 'REEL-205', 'window_h': 48, 'age_h': 60.0, 'views': 99999, 'reach': 9}, {'content_id': 'REEL-206', 'window_h': 24, 'age_h': 23.5, 'views': 25000, 'reach': 20000},
         {'content_id': 'REEL-207', 'window_h': 24, 'age_h': 24.2, 'views': 31000, 'reach': 22000}, {'content_id': 'REEL-208', 'window_h': 24, 'age_h': 24.1, 'views': 30000, 'reach': 21000},
         {'content_id': 'REEL-204', 'window_h': 48, 'age_h': 47.9, 'views': 5, 'reach': 5, 'run_id': 'setup-test-2026-12-16'}]
hist2 = [{'reel': 'REEL-207', 'series': 'readiness', 'series_part': 1}, {'reel': 'REEL-209', 'series': 'readiness', 'series_part': 2}]
days = [{'date_utc': '2026-12-15', 'reach_followers': 120, 'reach_non_followers': 1600}, {'date_utc': '2026-12-16', 'reach_followers': None, 'reach_non_followers': 900},
        {'date_utc': '2026-12-14', 'reach_followers': 0, 'reach_non_followers': 0}]
recs = []
r1 = mg.rec_new(recs, ['REEL-203', 'REEL-204'], 'a real product photo in frame 0 lifts 48 h views', 'views at 48 h', 'reels of the same slot, previous 14 Tehran days', 'ANALYTICS', NOW, pattern='photo-first')
snap = mg.build(items, wins, hist2, recs, NOW, days, consumed=['REEL-208'])
okv, why = mg.validate(snap, items, NOW)
ok('rebuilt view validates against the inventory', okv, str(why))
ok('view names the newest published and newest measured items', snap['inventory']['newest_published']['reel'] == 'REEL-209' and snap['inventory']['newest_measured']['reel'] == 'REEL-209')
ok('manual, test and duplicate rows are left out and counted', snap['built_from']['skipped'] == {'manual': 1, 'test': 1, 'duplicate': 1})
ok('a media id without a content id is logged, not guessed', snap['built_from']['unmatched_media_ids'] == ['IG302'])
ok('each block carries n, start, end and the collection time', all(k in snap[b] for b in ('reels_latest', 'medians_14d') for k in ('n', 'start', 'end', 'measured_at')))
ok('14-day window is the previous 14 complete Tehran dates', (snap['medians_14d']['start'], snap['medians_14d']['end']) == ('2026-12-03', '2026-12-16'))
ok('decision medians use matched 48 h windows only (late reading and test row ignored)', snap['medians_14d']['decision_48h']['n'] == 5 and snap['medians_14d']['decision_48h']['views'] == 600)
row = {x['id']: x for x in snap['reels_latest']['items']}
ok('zero reach gives unknown shares per 1,000, not zero', mg.metrics(items[3])['shares_per_1k'] is None and mg.metrics(items[3])['reach'] == 0 and len(row) == 6)
ok('missing duration gives unknown watch ratio', mg.metrics(items[4])['watch_ratio'] is None and mg.metrics(items[0])['watch_ratio'] == 0.25)
ok('missing values stay unknown', mg.metrics(items[5])['views'] is None and mg.metrics(items[5])['reach'] is None and mg.metrics(items[5])['shares_per_1k'] is None)
ok('shares and saves per 1,000 reach are computed', mg.metrics(items[0])['shares_per_1k'] == 8.0 and mg.metrics(items[0])['saves_per_1k'] == 4.0)
ad = {d['date_utc']: d for d in snap['account_days_utc']}
ok('account split: absolute reach and share per UTC date', ad['2026-12-15']['share_non_followers'] == round(1600 / 1720, 4) and ad['2026-12-15']['reach_non_followers'] == 1600)
ok('account split: missing side or zero total stays unknown', ad['2026-12-16']['share_non_followers'] is None and ad['2026-12-14']['share_non_followers'] is None)
p2 = [c['content_id'] for c in snap['part2_candidates']]
ok('sequel nominations: used one removed, one with a part 2 removed, fresh one kept', p2 == ['REEL-206'], str(p2))
ok('a nomination only nominates: a sourced new fact is required', 'sourced new fact' in snap['part2_candidates'][0]['requires'])
ok('active recommendation is in the view with id, evidence, expiry and owner', snap['recommendations'][0]['id'] == r1['id'] and not mg.rec_errors(snap['recommendations'][0]))
ok('view older than the limit is refused', mg.usable(snap, items, NOW + dt.timedelta(hours=31))['recommendations_available'] is False)
ok('view is refused once a newer reel is published', mg.usable(snap, items + [item(210, 16)], NOW)['recommendations_available'] is False)
mixed = json.loads(json.dumps(snap)); mixed['account_days_utc'][0] = {'date': '2026-12-15', 'reach_followers': 1}
ok('account days without a UTC date are refused (Tehran and UTC kept apart)', mg.validate(mixed, items, NOW)[0] is False)
with tempfile.TemporaryDirectory() as t:
    t = Path(t); live, good, staged = t / 'insights.json', t / 'insights.good.json', t / 'staged.json'
    staged.write_text(json.dumps(snap)); c1 = mg.commit(staged, live, good, items, NOW)
    ok('a valid staged view replaces the live file and becomes the last good one', c1[0] and json.loads(live.read_text()) == snap and good.exists())
    before = live.read_text(); staged.write_text(json.dumps(snap)[:900]); c2 = mg.commit(staged, live, good, items, NOW)
    ok('an incomplete staged file never replaces the last good output', not c2[0] and live.read_text() == before)
    st = json.loads((t / 'insights.status.json').read_text())
    ok('a failed refresh marks recommendations unavailable with the reason', st['recommendations_available'] is False and st['reasons'])
    stale = json.loads(json.dumps(snap)); stale['measured_at'] = '2026-12-10T00:00:00Z'; staged.write_text(json.dumps(stale))
    ok('a stale staged view is not committed', not mg.commit(staged, live, good, items, NOW)[0] and live.read_text() == before)
    c = subprocess.run([sys.executable, str(HERE / 'memory_guard.py'), 'usable', '--insights', str(BK / 'insights.json'), '--inventory', str(t / 'inv.json'), '--now', '2026-12-17T02:30:00Z'], capture_output=True, text=True) if (t / 'inv.json').write_text(json.dumps(inv_real)) else None
    ok('command line: stale memory exits 6 with the warning', c.returncode == 6 and 'REEL-040' in c.stdout, c.stdout[-300:] + c.stderr[-300:])
ok('recommendation without evidence is refused', raises(lambda: mg.rec_new([], [], 'h', 'k', 'g', 'o', NOW)))
ok('recommendation living longer than 48 h is refused', raises(lambda: mg.rec_new([], ['REEL-1'], 'h', 'k', 'g', 'o', NOW, ttl_h=72)))
ok('a decision without a reason is refused', raises(lambda: mg.rec_decide(recs, r1['id'], 'rejected', '', 'PREPARE', NOW)))
ok('accepting without the produced content id is refused', raises(lambda: mg.rec_decide(recs, r1['id'], 'accepted', 'fits the hot story', 'PREPARE', NOW)))
mg.rec_decide(recs, r1['id'], 'accepted', 'fits the hot story of the day', 'PREPARE', NOW + dt.timedelta(hours=3), 'REEL-210')
ok('accepted decision stores reason, owner, time and content id', recs[0]['decision']['content_id'] == 'REEL-210' and recs[0]['state'] == 'accepted')
r2 = mg.rec_new(recs, ['REEL-205'], 'question hooks lift comments', 'comments at 48 h', 'reels of the last 14 days', 'ANALYTICS', NOW)
ok('expired recommendation cannot steer a decision', raises(lambda: mg.rec_decide(recs, r2['id'], 'accepted', 'late', 'PREPARE', NOW + dt.timedelta(hours=49), 'REEL-211')) and recs[1]['state'] == 'expired')
ok('expired recommendation is not active', mg.active(recs, NOW + dt.timedelta(hours=49)) == [])
mg.rec_outcome(recs, r1['id'], 24, 180, 400, 6, NOW); mg.rec_outcome(recs, r1['id'], 48, 150, 600, 5, NOW); mg.rec_outcome(recs, r1['id'], 72, None, 700, 5, NOW)
o = recs[0]['outcomes']
ok('outcomes at 24, 48 and 72 h against same-age content', o['24']['result'] == 'below' and o['48']['vs_baseline'] == 0.25 and o['72']['result'] == 'unknown')
ok('zero baseline gives unknown, not a failure', mg.rec_outcome(recs, r1['id'], 72, 100, 0, 0, NOW)['outcomes']['72']['result'] == 'unknown')
ok('one failed run does not stop the pattern', mg.auto_stop(recs, NOW) == [])
r3 = mg.rec_new(recs, ['REEL-210'], 'photo first again', 'views at 48 h', 'same slot', 'ANALYTICS', NOW, pattern='photo-first')
mg.rec_decide(recs, r3['id'], 'accepted', 'second try', 'PREPARE', NOW, 'REEL-212'); mg.rec_outcome(recs, r3['id'], 48, None, 600, 5, NOW)
ok('an unknown outcome is not counted as a failure', mg.auto_stop(recs, NOW) == [])
mg.rec_outcome(recs, r3['id'], 48, 200, 600, 5, NOW)
ok('two failed runs in a row stop the pattern automatically', mg.auto_stop(recs, NOW) == ['photo-first'] and recs[-1]['review']['verdict'] == 'stop')
ok('a stopped pattern cannot be recommended again for 14 days', raises(lambda: mg.rec_new(recs, ['REEL-212'], 'again', 'views', 'same slot', 'ANALYTICS', NOW + dt.timedelta(days=3), pattern='photo-first')))
ok('the stop ends after 14 days', mg.rec_new(recs, ['REEL-230'], 'again', 'views', 'same slot', 'ANALYTICS', NOW + dt.timedelta(days=15), pattern='photo-first')['state'] == 'open')
ok('pivot review verdicts are limited to continue, revise, stop, insufficient evidence', raises(lambda: mg.rec_review(recs, r1['id'], 'looks fine', 'PIVOT', NOW)) and mg.rec_review(recs, r1['id'], 'insufficient_evidence', 'PIVOT', NOW)['review']['verdict'] == 'insufficient_evidence')

# ---------------------------------------------------------------- C. cover selection
print('--- C. cover selection')
five = {'clarity': 8, 'stake': 7, 'relevance': 8, 'legibility': 8, 'distinct': 7}
reps = {str(k): {'issues': []} for k in range(1, 9)}
sc = {'scored_by': 'critic-cover-11', 'candidates': {str(k): dict(five) for k in range(1, 9)}}
sc['candidates']['3'] = dict(five, clarity=10); sc['candidates']['5'] = {'rejected': 'subject cut at the chin'}
tot, rej, err, best = cover_pick.rank(sc, reps)
ok('best total wins among the 8', best == '3' and not err and rej == {'5': 'subject cut at the chin'})
reps2 = dict(reps); reps2['3'] = {'issues': ['headline too long']}
ok('a candidate that breaks the template is dropped with its reason', cover_pick.rank(sc, reps2)[1]['3'].startswith('template') and cover_pick.rank(sc, reps2)[3] != '3')
sb = json.loads(json.dumps(sc)); sb['candidates']['2']['clarity'] = True
ok('a boolean score on a cover is refused', any('candidate 2' in e for e in cover_pick.rank(sb, reps)[2]))
sm = json.loads(json.dumps(sc)); del sm['candidates']['7']
ok('all 8 must be judged', any('candidate 7' in e for e in cover_pick.rank(sm, reps)[2]))
ok('scores without a named reviewer are refused', any('scored_by' in e for e in cover_pick.rank(dict(sc, scored_by=''), reps)[2]))
H9 = [{'id': f'C{i}', 'subject': f's{i}', 'scene': f'scene {i}', 'camera': 'medium', 'angle': 'eye level', 'light': 'studio', 'setting': 'desk', 'palette': f'pal {i}', 'accent': '#111111', 'source': f'src{i}'} for i in range(9)]
fp = {'subject': 'phone storage', 'scene': 'hand holding a phone over a market stall', 'camera': 'close', 'angle': 'high', 'light': 'studio', 'setting': 'desk', 'palette': 'graphite and ice blue', 'accent': '#8EDCFF', 'source': 'board A panel 1'}
f, closest, diff = cover_pick.compare(fp, H9)
ok('new scene, palette, camera and angle pass the 9-cover comparison', f == [] and len(closest) == 3 and 'C8' in diff, str(f))
ok('same scene as the previous cover fails', any('scene repeats' in x for x in cover_pick.compare(dict(fp, scene='scene 8'), H9)[0]))
ok('same palette as the previous cover fails', any('palette repeats' in x for x in cover_pick.compare(dict(fp, palette='pal 8'), H9)[0]))
ok('same accent as the previous cover fails', any('accent' in x for x in cover_pick.compare(dict(fp, accent='#111111'), H9)[0]))
ok('only one of distance, angle, light, setting changed fails', any('at least two' in x for x in cover_pick.compare(dict(fp, angle='eye level'), H9)[0]))
ok('a picture already used in the last 9 fails (recolour is not a new cover)', any('same picture source' in x for x in cover_pick.compare(dict(fp, source='src2'), H9)[0]))
ok('an incomplete fingerprint fails', any('needs light' in x for x in cover_pick.compare({k: v for k, v in fp.items() if k != 'light'}, H9)[0]))

def render_tests():
    from PIL import Image, ImageDraw
    tmp = REPO / 'work' / 'v3_test_tmp'; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    link = REPO / 'node_modules' / 'playwright'; made = False
    if not link.exists():
        root = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()
        if not (Path(root) / 'playwright').exists(): SKIPS.append('render tests: playwright not installed'); return
        link.parent.mkdir(exist_ok=True); link.symlink_to(Path(root) / 'playwright'); made = True
    try:
        for name, (c1, c2) in {'a.jpg': ((40, 60, 90), (150, 190, 220)), 'b.jpg': ((90, 50, 30), (240, 170, 110))}.items():
            im = Image.new('RGB', (1080, 1920), c1); dr = ImageDraw.Draw(im); dr.ellipse((240, 260, 840, 860), fill=c2); im.save(tmp / name, quality=92)
        md5 = lambda p: hashlib.md5(Path(p).read_bytes()).hexdigest()
        base = {n: md5(tmp / n) for n in ('a.jpg', 'b.jpg')}
        job = lambda **kw: dict({'id': 'x', 'bg': str(tmp / 'a.jpg'), 'bg_kind': 'photoreal', 'bg_source': 'test panel A', 'l1': 'حافظه‌ی گوشی نصف شد؛', 'l2': 'قبل از خرید ببین', 'chip': '۲۵۶ ← ۱۲۸', 'out': str(tmp / 'one.jpg')}, **kw)
        def house(j):
            (tmp / 'j.json').write_text(json.dumps([j], ensure_ascii=False))
            r = subprocess.run(['node', str(HERE / 'cover_house.mjs'), str(tmp / 'j.json')], capture_output=True, text=True, cwd=REPO)
            return r.returncode, json.loads(Path(j['out'] + '.report.json').read_text())
        code, rep = house(job())
        ok('render: a cover without an explicit accent is refused (no default gold)', code == 5 and any('accent' in i for i in rep['issues']), str(rep.get('issues')))
        code, rep = house(job(a='#8EDCFF'))
        ok('render: an explicit story accent passes and is recorded', code == 0 and rep['accent'] == '#8EDCFF' and rep['renderer'] == 'cover_house', str(rep.get('issues')))
        ok('render: accent contrast is measured', rep.get('accent_contrast', 0) >= 4.5)
        code, rep = house(job(a='#1B2A4A'))
        ok('render: a low-contrast accent is refused', code == 5 and any('contrast' in i for i in rep['issues']))
        code, rep = house(job(a='#8EDCFF', l1='این تیتر خیلی خیلی طولانی است و جا نمی‌شود؛', l2='و خط دوم هم بیش از حد بلند نوشته شده است'))
        ok('render: more than nine words is refused', code == 5)
        cj = {'photos': [{'file': 'a.jpg', 'bg_kind': 'photoreal', 'bg_source': 'test panel A', 'accent': '#8EDCFF'}, {'file': 'b.jpg', 'bg_kind': 'photoreal', 'bg_source': 'test panel B', 'accent': '#FFB47E'}],
              'headlines': [{'l1': 'حافظه‌ی گوشی نصف شد؛', 'l2': 'قبل از خرید ببین'}, {'l1': 'گوشی بعدی گران‌تر شد؛', 'l2': 'حافظه‌اش را چک کن'},
                            {'l1': '۲۵۶ شد ۱۲۸؛', 'l2': 'پول همان، حافظه نصف'}, {'l1': 'حافظه کم شد؛', 'l2': 'پولت کجا می‌رود'}]}
        (tmp / 'cover.json').write_text(json.dumps(cj, ensure_ascii=False))
        cc = lambda *x: subprocess.run([sys.executable, str(REPO / 'meshkani-pro/scripts/cover_candidates.py'), '--cover-json', str(tmp / 'cover.json'), *x], capture_output=True, text=True, cwd=REPO)
        r = cc('--out', str(tmp / 'c'))
        jobs = json.loads((tmp / 'c' / 'jobs.json').read_text())
        ok('sheet: 8 candidates, 4 wordings on 2 pictures', r.returncode == 0 and len(jobs) == 8 and len({j['bg'] for j in jobs}) == 2 and len({j['l1'] for j in jobs}) == 4, r.stdout[-300:] + r.stderr[-300:])
        ok('sheet: each picture keeps its own accent in one local run', [j['a'] for j in jobs] == ['#8EDCFF', '#FFB47E'] * 4)
        ok('sheet: colour work made no new image (source pictures untouched)', base == {n: md5(tmp / n) for n in ('a.jpg', 'b.jpg')} and len(list(tmp.glob('*.jpg'))) == 3)
        ok('sheet: contact sheet written', (tmp / 'c' / 'cover_candidates.jpg').exists())
        r = cc('--out', str(tmp / 'c45'), '--h', '1350')
        ok('sheet: carousel slide 1 candidates are 1080 x 1350', r.returncode == 0 and Image.open(tmp / 'c45' / 'cand_1.jpg').size == (1080, 1350), r.stdout[-200:])
        cj2 = dict(cj, photos=[{k: v for k, v in p.items() if k != 'accent'} for p in cj['photos']]); (tmp / 'cover.json').write_text(json.dumps(cj2, ensure_ascii=False))
        ok('sheet: no accent in cover.json stops before rendering', cc('--out', str(tmp / 'cx')).returncode != 0)
        (tmp / 'scores.json').write_text(json.dumps(dict(sc, candidates=dict(sc['candidates'], **{'5': dict(five)}))))
        (tmp / 'fp.json').write_text(json.dumps(dict(fp, source='test panel A'), ensure_ascii=False)); (tmp / 'hist.json').write_text(json.dumps(H9))
        pk = lambda *x: subprocess.run([sys.executable, str(REPO / 'meshkani-pro/scripts/cover_pick.py'), '--cands', str(tmp / 'c'), '--scores', str(tmp / 'scores.json'), '--fingerprint', str(tmp / 'fp.json'),
                                        '--history', str(tmp / 'hist.json'), '--content-id', 'REEL-104', *x], capture_output=True, text=True, cwd=REPO)
        r = pk('--out', str(tmp / 'pkg' / 'cover.jpg'))
        dec = json.loads((tmp / 'pkg' / 'cover_decision.json').read_text()) if (tmp / 'pkg' / 'cover_decision.json').exists() else {}
        ok('pick: winner rendered at 1080 x 1920 with its decision record', r.returncode == 0 and dec.get('winner') == 3 and Image.open(tmp / 'pkg' / 'cover.jpg').size == (1080, 1920), r.stdout[-400:] + r.stderr[-300:])
        ok('pick: decision keeps scores, reviewer, fingerprint and the compared covers', dec.get('scored_by') == 'critic-cover-11' and len(dec['design_fingerprint']['compared_ids']) == 9 and dec['design_fingerprint']['winner_id'] == 3)
        ok('pick: 4:5 grid crop and small preview are written', Image.open(tmp / 'pkg' / 'cover_grid.jpg').size == (1080, 1350) and (tmp / 'pkg' / 'cover_small.jpg').exists())
        ok('pick: the report belongs to the winning file', json.loads((tmp / 'pkg' / 'cover_report.json').read_text())['md5'] == md5(tmp / 'pkg' / 'cover.jpg'))
        r = pk('--out', str(tmp / 'pkg2' / 'cover.jpg'), '--prev', str(tmp / 'pkg' / 'cover.jpg'))
        ok('pick: a cover with the palette of a previous cover exits 3', r.returncode == 3, r.stdout[-300:])
        r = pk('--out', str(tmp / 'pkg2' / 'cover.jpg'), '--prev', str(tmp / 'c' / 'cand_2.jpg'))
        ok('pick: the same picture in other colours is caught as re-used', r.returncode == 3 and 'recoloured' in r.stdout and 'palette too close' not in r.stdout, r.stdout[-300:])
        im = Image.new('RGB', (1080, 1920), (30, 90, 70)); dr = ImageDraw.Draw(im); dr.rectangle((0, 300, 420, 1000), fill=(200, 235, 190)); dr.polygon([(1080, 285), (1080, 900), (560, 285)], fill=(120, 200, 160)); im.save(tmp / 'other_prev.png')
        r = pk('--out', str(tmp / 'pkg2' / 'cover.jpg'), '--prev', str(tmp / 'other_prev.png'))
        d2 = json.loads((tmp / 'pkg2' / 'cover_decision.json').read_text())
        ok('pick: a different picture in different colours passes, with both measures recorded', r.returncode == 0 and d2['visual_compare'][0]['structure_diff'] >= 0.3 and d2['visual_compare'][0]['palette_dE'] >= 6, r.stdout[-300:] + str(d2.get('visual_compare')))
        r = pk('--out', str(tmp / 'pkg3' / 'cover.jpg'), '--owner-pick', '6')
        ok("pick: a fingerprint that describes the other picture is refused", r.returncode == 3 and 'accent' in r.stdout)
        (tmp / 'fp.json').write_text(json.dumps({'photos': [dict(fp, source='test panel A'), dict(fp, source='test panel B', accent='#FFB47E', palette='navy and amber', scene='a second scene')]}, ensure_ascii=False))
        r = pk('--out', str(tmp / 'pkg3' / 'cover.jpg'), '--owner-pick', '6', '--append-history')
        d3 = json.loads((tmp / 'pkg3' / 'cover_decision.json').read_text())
        ok("pick: the owner's choice overrides the top score and is recorded", r.returncode == 0 and d3['owner_pick'] == 6 and d3['best_by_score'] == 3 and d3['design_fingerprint']['accent'] == '#FFB47E', r.stdout[-300:])
        ok('pick: the chosen cover is added to the cover history', json.loads((tmp / 'hist.json').read_text())[-1]['source'] == 'test panel B')
        (tmp / 'scores.json').write_text(json.dumps(sc))
        r = pk('--out', str(tmp / 'pkg4' / 'cover.jpg'), '--owner-pick', '5')
        ok('pick: a rejected candidate cannot be the owner pick', r.returncode == 2 and not (tmp / 'pkg4' / 'cover.jpg').exists(), r.stdout[-300:])
    finally:
        if made: link.unlink()
        shutil.rmtree(tmp, ignore_errors=True)
if '--no-render' in sys.argv: SKIPS.append('render tests skipped on request')
else: render_tests()

# ---------------------------------------------------------------- D. cost ledger
print('--- D. cost ledger')
with tempfile.TemporaryDirectory() as t:
    L = Path(t) / 'cost.jsonl'; T0 = dt.datetime(2026, 12, 17, 6, 0)
    add = lambda **kw: cost_ledger.add(L, **dict(dict(provider='openrouter', model='seedream-5.5', stage='cover', run_id='RUN-A', content_id='REEL-104', attempt=1, request_id=None, unit='image', qty=1,
                                                       basis='billed', outcome='ok', amount=0.035, now=T0), **kw))
    add(request_id='gen-1')
    ok('same provider and request id is recorded once', add(request_id='gen-1')[1] is False and len(cost_ledger.read(L)) == 1)
    add(request_id='gen-2', attempt=2, outcome='retry', note='wrong subject in panel 2')
    add(request_id=None, outcome='error', basis='unknown', amount=None, attempt=3, note='HTTP 502')
    add(provider='elevenlabs', model='eleven_v4', stage='voice', unit='characters', qty=412, basis='credits', amount=412, request_id='xi-1')
    add(provider='elevenlabs', model='eleven_v4', stage='voice', unit='characters', qty=412, basis='credits', amount=412, request_id='xi-2', attempt=2, outcome='retry')
    add(provider='anthropic', model='publisher session', stage='session', content_id='', unit='session', basis='estimate', amount=9.5, request_id='sess-1')
    add(provider='higgsfield', model='video', stage='video', content_id='REEL-104', unit='clip', basis='unknown', amount=None, request_id='hf-1')
    rep = cost_ledger.report(cost_ledger.read(L))
    c = rep['by']['content']['REEL-104']
    ok('billed, estimated, credit and unknown costs are kept in separate columns', (c['billed_usd'], c['estimate_usd'], c['credits'], c['unknown_calls']) == (0.07, 0.0, 824.0, 2), str(c))
    ok('failed attempts and re-runs are counted with their cost', (c['failed_or_rerun_calls'], c['failed_or_rerun_billed_usd'], c['failed_or_rerun_credits']) == (3, 0.035, 412.0), str(c))
    ok('cost is reported by content, model, service and stage', set(rep['by']) == {'content', 'model', 'service', 'stage'} and rep['by']['stage']['voice']['credits'] == 824.0 and rep['by']['service']['openrouter']['billed_usd'] == 0.07)
    ok('shared session cost is not split across items', rep['by']['content']['shared']['estimate_usd'] == 9.5 and c['estimate_usd'] == 0.0)
    acct = [{'provider': 'openrouter', 'key': 'this key', 'basis': 'billed', 'start': '2026-12-17T00:00:00Z', 'end': '2026-12-18T00:00:00Z', 'total': 0.53},
            {'provider': 'openrouter', 'key': 'this key', 'basis': 'billed', 'start': '2026-12-10T00:00:00Z', 'end': '2026-12-11T00:00:00Z', 'total': 0.20}]
    rc = cost_ledger.report(cost_ledger.read(L), acct)['reconciliation']
    ok('account and ledger are compared for the same key and period only', rc[0]['ledger_total'] == 0.07 and rc[1]['ledger_total'] == 0)
    ok('the unattributed difference is reported and left unassigned', rc[0]['unattributed'] == 0.46 and 'not assigned' in rc[0]['status'])
    ok('an unknown cost may not carry an amount', raises(lambda: add(basis='unknown', amount=1.0, request_id='u1')))
    ok('a billed cost needs its amount', raises(lambda: add(basis='billed', amount=None, request_id='u2')))
    ok('a key or signed link is kept out of the ledger', raises(lambda: add(request_id='u3', note='https://x.example/f?X-Amz-Signature=abc')))
    ok('another image for a colour change is refused', cost_ledger.regen_check(cost_ledger.read(L), 'REEL-104', 'change the accent colour to blue')[0] is False)
    ok('another image for typography is refused', cost_ledger.regen_check(cost_ledger.read(L), 'REEL-104', 'bigger font on the headline')[0] is False)
    ok('another image without a reason is refused', cost_ledger.regen_check(cost_ledger.read(L), 'REEL-104', '')[0] is False)
    ok('another image for a wrong subject is allowed', cost_ledger.regen_check(cost_ledger.read(L), 'REEL-104', 'panel shows the wrong phone model')[0] is True)
    ok('the first image of an item needs no special reason', cost_ledger.regen_check(cost_ledger.read(L), 'REEL-999', '')[0] is True)
    r = subprocess.run([sys.executable, str(REPO / 'meshkani-pro/scripts/cost_ledger.py'), 'regen-check', '--ledger', str(L), '--content', 'REEL-104', '--reason', 'رنگ تیتر عوض شود'], capture_output=True, text=True)
    ok('command line: colour regeneration exits 8', r.returncode == 8, r.stdout)

# ---------------------------------------------------------------- E. decision folder
print('--- E. decision folder')
with tempfile.TemporaryDirectory() as t:
    t = Path(t); pkg = t / 'pkg'; pkg.mkdir()
    for n in evidence_pack.REQUIRED[('prepare', 'reel')]:
        (pkg / n).write_bytes(b'\xff\xd8jpg') if n.endswith('.jpg') else (pkg / n).write_text('{}')
    (pkg / 'critic_concept.json').write_text(json.dumps({'routing': {'phase': 'concept', 'revision': '2', 'critic': 'critic-c', 'dispatch_id': 'ab12'}, 'verdict': 'pass', 'scores': {'headline_clarity': 8}}))
    (pkg / 'run.json').write_text(json.dumps({'video_url': 'https://cdn.example.com/a/b.mp4?X-Amz-Signature=deadbeef&Expires=99', 'api_key': 'sk-or-v1-abcdefabcdefabcdef1234', 'owner': 'someone@example.com',
                                              'authorization': 'Bearer abcdefghijklmnop123456', 'note': 'plain text stays'}))
    args = dict(slot='2026-12-18|12:00', run='RUN-A', content='REEL-104', kind='reel')
    dest, man = evidence_pack.pack(pkg, t / 'ev', revision='2', phase='prepare', **args)
    body = (dest / 'run.json').read_text()
    ok('complete package gives a complete manifest with hashes', man['complete'] and all(len(f['sha256']) == 64 for f in man['files']))
    ok('verdicts are listed with their revision numbers', man['verdicts'] and man['verdicts'][0]['revision'] == '2' and man['verdicts'][0]['critic'] == 'critic-c')
    ok('signed link, key, token and e-mail are removed from stored text', all(x not in body for x in ('deadbeef', 'sk-or-v1', 'abcdefghijklmnop', 'someone@example.com')) and 'plain text stays' in body and man['redactions'] >= 4, body)
    ok('the host of a link is kept, its signature is not', 'https://cdn.example.com/a/b.mp4?<redacted>' in body)
    dest1, _ = evidence_pack.pack(pkg, t / 'ev', revision='1', phase='prepare', **args)
    ok('each revision and phase has its own folder', dest1 != dest and dest1.name == 'prepare' and dest1.parent.name == 'r1' and dest.parent.name == 'r2')
    (pkg / 'hook_sheet.jpg').unlink(); (pkg / 'critic_hook.json').unlink()
    _, man2 = evidence_pack.pack(pkg, t / 'ev', revision='3', phase='prepare', **args)
    ok('a missing item makes the package incomplete and is named', not man2['complete'] and set(man2['missing']) == {'hook_sheet.jpg', 'critic_hook.json'})
    r = subprocess.run([sys.executable, str(HERE / 'evidence_pack.py'), '--dir', str(pkg), '--out', str(t / 'ev'), '--slot', args['slot'], '--run', 'RUN-A', '--content', 'REEL-104', '--revision', '3', '--phase', 'prepare', '--kind', 'reel'], capture_output=True, text=True)
    ok('command line: incomplete package exits 7', r.returncode == 7, r.stdout)

# ---------------------------------------------------------------- F. publish once, label, windows
print('--- F. publish once, label, windows')
def load(name, glb=None):
    src = (REPO / 'meshkani-pro' / 'workbench' / name).read_text(); ns = dict(glb or {}); exec(compile(src, name, 'exec'), ns); return ns
calls = []
def proxy(method, endpoint, toolkit, body=None, query_params=None):
    calls.append((method, endpoint, dict(body or {})))
    return ({'data': {'id': 'CONT-1'}} if method == 'POST' else {'data': {'id': endpoint.strip('/'), 'is_ai_generated': True, 'permalink': 'https://www.instagram.com/p/x/'}}), None
igp = load('ig_publish.py', {'proxy_execute': proxy})
for kind in ('reel', 'story', 'carousel_parent'):
    igp['create_container'](kind, {'media_type': 'X', 'caption': 'c'})
ok('reel, story and carousel parent are created with the AI label', all(c[2].get('is_ai_generated') is True for c in calls[-3:]))
igp['create_container']('carousel_child', {'image_url': 'https://h.example/i.jpg?sig=1', 'is_ai_generated': True})
ok('a carousel child never carries the field', 'is_ai_generated' not in calls[-1][2])
ok('logged request hides media links and the caption', 'sig=' not in json.dumps(igp['create_container']('carousel_child', {'image_url': 'https://h.example/i.jpg?sig=1'})['request_redacted']))
def scenario(publish_result, live=None, rb=None):
    n = {'create': 0, 'publish': 0, 'save': 0}
    def create(kind, fields): n['create'] += 1; return {'container_id': 'CONT-9', 'error': None}
    def publish(cid):
        n['publish'] += 1
        if isinstance(publish_result, Exception): raise publish_result
        return publish_result
    item = {}
    run = lambda: igp['publish_once'](item, 'reel', {'caption': 'c'}, lambda: n.__setitem__('save', n['save'] + 1), create, publish, (lambda it: live), (lambda mid: rb or {'media_id': mid, 'is_ai_generated': True, 'error': None}))
    return item, n, run
item, n, run = scenario({'id': 'MEDIA-1'}); run()
ok('normal publish: one container, one publish call, label read back from the published id', n['create'] == 1 and n['publish'] == 1 and item['status'] == 'PUBLISHED' and item['ai_label']['readback']['is_ai_generated'] is True)
run(); run()
ok('repeated task after a publish sends nothing again', n['create'] == 1 and n['publish'] == 1)
item, n, run = scenario(TimeoutError('response lost'), live='MEDIA-2'); run()
ok('lost answer after publish: the live item is found and recorded, no second publish', n['publish'] == 1 and item['media_id'] == 'MEDIA-2' and item.get('reconciled') is True)
run()
ok('lost answer then repeated task: still one publish call', n['publish'] == 1 and n['create'] == 1)
item, n, run = scenario(None, live=None); run()
ok('unknown result: incident recorded, state needs reconciliation', item['status'] == 'NEEDS_RECONCILIATION' and 'PUBLISH_RESULT_UNKNOWN' in item['incidents'] and n['publish'] == 1)
run(); run()
ok('unknown result then repeated tasks: zero further publish or container calls', n['publish'] == 1 and n['create'] == 1 and item['incidents'].count('PUBLISH_RESULT_UNKNOWN') == 1)
def flaky(results):
    seq = list(results); got = []
    def rb(mid):
        got.append(mid); r = seq.pop(0) if seq else {'media_id': mid, 'is_ai_generated': True, 'error': None}
        if isinstance(r, Exception): raise r
        return r
    return rb, got
item, n, _ = scenario({'id': 'MEDIA-3'})
rb, got = flaky([ConnectionError('connection reset'), {'media_id': 'MEDIA-3', 'is_ai_generated': None, 'error': 'HTTP 500'}])
run = lambda: igp['publish_once'](item, 'reel', {'caption': 'c'}, lambda: None, lambda k, f: (n.__setitem__('create', n['create'] + 1), {'container_id': 'C3', 'error': None})[1],
                                  lambda cid: (n.__setitem__('publish', n['publish'] + 1), {'id': 'MEDIA-3'})[1], lambda it: None, rb)
run()
ok('label: connection lost during the read-back leaves the item published, pending, with an open incident', item['status'] == 'PUBLISHED' and item['ai_label']['state'] == 'PENDING_READBACK' and item['incidents'] == ['AI_LABEL_INCIDENT'])
run()
ok('label: the next run reads the label again without any publish or container call', n['publish'] == 1 and n['create'] == 1 and len(got) == 2 and item['ai_label']['state'] == 'PENDING_READBACK')
run()
ok('label: the third run reads it as true, closes the incident and keeps its history', item['ai_label']['state'] == 'VERIFIED' and item['ai_label']['readback_attempts'] == 3 and n['publish'] == 1 and item['incidents'] == [] and item['incident_log'][0].get('closed_utc') and len(item['ai_label']['history']) == 3)
run(); run()
ok('label: once verified, later runs read nothing and publish nothing', len(got) == 3 and n['publish'] == 1 and n['create'] == 1)
item, n, run = scenario({'id': 'MEDIA-5'}, rb={'media_id': 'MEDIA-5', 'is_ai_generated': None, 'error': 'HTTP 500'})
for _ in range(9): run()
ok('label: read-back failing six times becomes an UNVERIFIED incident for the owner, never a republish', n['publish'] == 1 and item['ai_label']['state'] == 'UNVERIFIED' and item['ai_label']['readback_attempts'] == 6 and item['incidents'] == ['AI_LABEL_INCIDENT'])
item, n, run = scenario({'id': 'MEDIA-4'}, rb={'media_id': 'MEDIA-4', 'is_ai_generated': False, 'error': None}); run(); run()
ok('label read back as false opens an incident, is read again on the next run and never republished', n['publish'] == 1 and item['incidents'] == ['AI_LABEL_INCIDENT'] and item['ai_label']['state'] == 'PENDING_READBACK' and item['ai_label']['readback_attempts'] == 2)
item = {'status': 'PUBLISHED', 'media_id': 'MEDIA-6', 'incidents': [], 'ai_label': {'request': {'container_id': 'C6'}}}
rb, got = flaky([])
igp['publish_once'](item, 'reel', {'caption': 'c'}, lambda: None, None, lambda cid: 1 / 0, lambda it: None, rb)
ok('label: an item saved as published before its read-back (old slot files) is read back on the next run', got == ['MEDIA-6'] and item['ai_label']['state'] == 'VERIFIED')
item = {'status': 'PUBLISHED', 'media_id': 'MEDIA-7', 'incidents': ['AI_LABEL_INCIDENT'], 'ai_label': {'readback': {'error': 'timeout'}}}
igp['publish_once'](item, 'reel', {'caption': 'c'}, lambda: None, None, lambda cid: 1 / 0, lambda it: None, flaky([])[0])
ok('label: a later true read resolves the old incident', item['incidents'] == [] and item['ai_label']['state'] == 'VERIFIED')
item = {'status': 'PUBLISHED', 'media_id': 'MEDIA-8', 'incidents': [], 'ai_label': {}}
igp['publish_once'](item, 'carousel_child', {}, lambda: None, None, lambda cid: 1 / 0, lambda it: None, flaky([])[0])
ok('label: a carousel child is never read back', 'state' not in item['ai_label'])
sheet = {'rows': [['head'] * 21]}
t0 = dt.datetime.now(UTC)
media = [{'id': '111', 'timestamp': (t0 - dt.timedelta(hours=24.3)).strftime('%Y-%m-%dT%H:%M:%S+0000'), 'media_product_type': 'REELS'},
         {'id': '222', 'timestamp': (t0 - dt.timedelta(hours=30)).strftime('%Y-%m-%dT%H:%M:%S+0000'), 'media_product_type': 'REELS'},
         {'id': '333', 'timestamp': (t0 - dt.timedelta(hours=47.5)).strftime('%Y-%m-%dT%H:%M:%S+0000'), 'media_product_type': 'FEED', 'media_type': 'CAROUSEL_ALBUM'}]
an = load('analytics.py', {'_BACKEND': '', '_data': lambda x: x, 'read_text': None, 'write_text': None, 'children': None,
                           'run_composio_tool': lambda tool, a, account=None: ({'data': {'is_ai_generated': True}}, None)})
an.update(vals=lambda rng: [r[:5] if rng.endswith('E5000') and 'A2' in rng else r for r in (sheet['rows'][1:] if 'A2' in rng else sheet['rows'])],
          put=lambda rng, rows: sheet['rows'].extend(rows), _win_tab=lambda: None, list_media=lambda days=4: media,
          slot_index=lambda: ({'111': 'REEL-104', '333': 'POST-065'}, {'111': 40.0}, []), _ins=lambda mid, metrics: {'views': 500, 'reach': 0, 'shares': 3})
first = an['record_windows']('RUN-A'); second = an['record_windows']('RUN-A-repeat')
ok('windows: items at 24 h and 48 h are recorded once', len(first) == 2 and {(r[1], r[4]) for r in first} == {('REEL-104', 24), ('POST-065', 48)})
ok('windows: a repeated task adds zero duplicate rows', second == [] and len(sheet['rows']) == 3)
ok('windows: a missed window (30 h) is never filled in later', all(r[3] != 'IG-222' for r in sheet['rows'][1:]))
ok('windows: per-item non-follower reach stays NA, the label is read from the published id', first[0][8] == 'NA' and first[0][13] == 'true')

drive = {'insights': (BK / 'insights.json').read_text(), 'writes': 0, 'corrupt': False}
def _write(fid, text):
    drive['writes'] += 1; drive['insights'] = text[:-40] if drive['corrupt'] else text
tm = dt.datetime.now(UTC)
mm = [{'id': str(900 + i), 'timestamp': (tm - dt.timedelta(hours=30 + 24 * i)).strftime('%Y-%m-%dT%H:%M:%S+0000'), 'media_product_type': 'REELS'} for i in range(4)] + \
     [{'id': '990', 'timestamp': (tm - dt.timedelta(hours=200)).strftime('%Y-%m-%dT%H:%M:%S+0000'), 'media_product_type': 'REELS'}]
an.update(list_media=lambda days=30: mm, slot_index=lambda: ({str(900 + i): f'REEL-{110 - i}' for i in range(4)}, {'900': 40.0}, []),
          ins_of=lambda m: {'views': 500, 'reach': 400, 'shares': 2, 'saved': 1, 'ig_reels_avg_watch_time': 9000},
          vals=lambda rng: [['990', 'manual']] if 'Performance' in rng else [], read_text=lambda fid: drive['insights'], write_text=_write)
mgns = {k: getattr(mg, k) for k in ('build', 'commit', 'validate')}
with tempfile.TemporaryDirectory() as t:
    st = an['refresh_memory'](mgns, [], [], workdir=t)
    new_doc = json.loads(drive['insights'])
    ok('memory refresh: the old-format Drive file is replaced by a valid schema 3 view', st['drive_updated'] and st['recommendations_available'] and new_doc['schema'] == 3 and new_doc['inventory']['newest_published']['reel'] == 'REEL-110', str(st))
    ok('memory refresh: old daily and pivot blocks are kept unchanged for audit', new_doc['audit_history']['daily_2026_12_16'] == legacy['daily_2026_12_16'] and new_doc['audit_history']['pivot'] == legacy['pivot'])
    ok('memory refresh: the manual item is left out of the benchmarks', new_doc['built_from']['skipped']['manual'] == 1 and new_doc['reels_latest']['n'] == 4)
    drive['insights'] = json.dumps(dict(new_doc, pivot={'date': '2026-12-17', 'verdict': 'revise'}))
    an['refresh_memory'](mgns, [], [], daily={'daily_2026_12_18': {'n': 1}}, workdir=t); d2 = json.loads(drive['insights'])
    ok('memory refresh: a pivot block written by another run survives the next refresh', d2['pivot']['verdict'] == 'revise' and d2['audit_history']['daily_2026_12_18'] == {'n': 1} and 'daily_2026_12_16' in d2['audit_history'])
    drive['corrupt'] = True; st2 = an['refresh_memory'](mgns, [], [], workdir=t)
    ok('memory refresh: a Drive copy that reads back differently marks recommendations unavailable', st2['drive_updated'] is False and st2['recommendations_available'] is False)
    drive.update(corrupt=False, writes=0); good_text = json.dumps(new_doc); drive['insights'] = good_text
    an.update(list_media=lambda days=30: [])
    mgbad = dict(mgns, build=lambda *a, **k: {'schema': 3, 'measured_at': 'x', 'inventory': {}})
    st3 = an['refresh_memory'](mgbad, [], [], workdir=t)
    ok('memory refresh: an invalid staged view never touches the Drive file', st3['drive_updated'] is False and drive['writes'] == 0 and drive['insights'] == good_text and st3['reasons'])

print()
for s in SKIPS: print('SKIP ' + s)
print('all passed' if not FAILS else f'{len(FAILS)} FAILED: {FAILS}')
sys.exit(1 if FAILS else 0)
