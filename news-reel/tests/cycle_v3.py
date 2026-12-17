#!/usr/bin/env python3
"""Staged V3 cycle for one reel and one carousel with external publishing off (RUNBOOK V3.5).

  python3 news-reel/tests/cycle_v3.py --root work/v3/cycle --reel-cover work/v3/covers/agents --post-cover work/v3/covers/maths45
      --history work/v3/cover_history.json --prev work/v3/prev9/*.jpg [--account account.json]
Each cover folder holds cands/ (cover_candidates.py), fp.json and pkg/ with the reviewer's scores.json, critic_cover.json and
critic_dispatch.json. Reviewer verdicts for concept, post, hook and reel are test data written by this script and labelled so.
Nothing is sent to Instagram, Drive or the sheet. Writes <root>/cycle_log.json; exit 0 when every step gave the expected result.
"""
import argparse, datetime as dt, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(REPO / 'meshkani-pro' / 'scripts'))
import critic_check, memory_guard as mg, evidence_pack, cost_ledger, dedupe

UTC = dt.timezone.utc
SESSION = 'session_0197hWTijk5ikgvGpcR9fYRC'
RUN = 'setup-v3-2026-12-17'
BK = REPO / 'meshkani-pro' / 'backups' / 'pre-v3_2026-12-17'
LOG = []


def step(item, name, expect, got, detail=''):
    ok = expect == got
    LOG.append({'item': item, 'step': name, 'expected': expect, 'got': got, 'ok': ok, 'detail': detail})
    print(('ok   ' if ok else 'FAIL ') + f'{item:9} {name}: {got}' + (f'  ({detail})' if detail else ''))
    return ok


def sh(*cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, cwd=REPO)
    return r.returncode, (r.stdout + r.stderr).strip()


def load_wb(name, glb):
    ns = dict(glb); exec(compile((REPO / 'meshkani-pro' / 'workbench' / name).read_text(), name, 'exec'), ns); return ns


def verdict(pkg, want, critic, verdict_, scores, **extra):
    """A reviewer answer written as test data: it carries the routing block of this run's dispatch record."""
    rec = critic_check.dispatch(pkg, want, critic, SESSION)
    name = 'critic.json' if want['phase'] == 'reel' else f"critic_{want['phase']}.json"
    v = {'routing': {k: rec[k] for k in ('slot_id', 'run_id', 'content_id', 'revision', 'phase', 'critic', 'requested_by', 'dispatch_id')},
         'verdict': verdict_, 'scores': scores, 'reviewer_kind': 'test data written by cycle_v3.py', **extra}
    (pkg / name).write_text(json.dumps(v, ensure_ascii=False, indent=1))
    return pkg / name


def run(kind, cid, slot, cover, story, weak, good, a, recs, now):
    it = 'reel' if kind == 'reel' else 'carousel'
    pkg = Path(cover) / 'pkg'; ev = Path(a.root) / 'evidence'
    for f in pkg.iterdir():
        if f.name not in ('critic_dispatch.json', 'scores.json', 'critic_cover.json'): shutil.rmtree(f) if f.is_dir() else f.unlink()
    want = lambda phase, rev: {'slot_id': slot, 'run_id': RUN, 'content_id': cid, 'revision': str(rev), 'phase': phase}
    hist = json.loads((BK / 'motion_history.json').read_text())

    inv = [{'media_id': 'M' + h['reel'], 'content_id': h['reel'], 'type': 'reel', 'published_tehran': h['date'] + 'T12:00'} for h in hist if str(h.get('reel', '')).startswith('REEL-') and h.get('date')]
    u = mg.usable(json.loads((BK / 'insights.json').read_text()), inv, now)
    step(it, 'memory check on the live file of 16 Dec: recommendations available', False, u['recommendations_available'], '; '.join(u['reasons']))
    step(it, 'production continues from live research', True, 'live research' in (u['continue_with'] or ''))

    rep = dedupe.repeats(story, hist)
    step(it, 'story already told (meaning, not title)', bool(story.get('expect_repeat')), bool(rep), '; '.join(f'{r[0]}: {r[1]}' for r in rep[:2]))

    r = mg.rec_new(recs, story['rec_evidence'], story['rec_hypothesis'], 'views at 48 h', 'reels of the previous 14 Tehran days at the same age', 'ANALYTICS', now, pattern=story['rec_pattern'])
    if story.get('expect_repeat'):
        mg.rec_decide(recs, r['id'], 'rejected', 'the story was already published (' + rep[0][0] + ') and the source gives no new fact; kept as a design sample only', 'PREPARE', now)
    else:
        mg.rec_decide(recs, r['id'], 'accepted', 'fresh story of 16 Dec with a dated source, not in the last 45 reels; a photo-led cover fits it', 'PREPARE', now, cid)
    step(it, 'recommendation decision recorded with its reason', 'rejected' if story.get('expect_repeat') else 'accepted', recs[-1]['state'], recs[-1]['decision']['reason'])

    phase = 'concept'
    concept = {'content_id': cid, 'kind': kind, 'revision': 1, 'story': {k: story[k] for k in ('entities', 'event', 'claim')}, 'headline': weak, 'sources': story['sources']}
    (pkg / 'concept.json').write_text(json.dumps(concept, ensure_ascii=False, indent=1))
    f = verdict(pkg, want(phase, 1), f'critic-{phase}-A', 'fail', {'headline_clarity': 4}, notes='the headline does not say what happened')
    step(it, f'{phase} review, revision 1 (weak headline)', 3, critic_check.check(f, want(phase, 1), SESSION)[0])
    step(it, 'old verdict offered for revision 2', 4, critic_check.check(f, want(phase, 2), SESSION)[0])
    step(it, 'right verdict checked from another session', 4, critic_check.check(f, want(phase, 1), 'session_OTHER')[0])
    concept.update(revision=2, headline=good); (pkg / 'concept.json').write_text(json.dumps(concept, ensure_ascii=False, indent=1))
    f = verdict(pkg, want(phase, 2), f'critic-{phase}-B', 'pass', {'headline_clarity': 8}, paraphrase=story['claim'])
    step(it, f'{phase} review, revision 2 (fixed headline)', 0, critic_check.check(f, want(phase, 2), SESSION)[0])

    step(it, 'cover sheet verdict from the independent reviewer is bound to its dispatch', 0, critic_check.check(pkg / 'critic_cover.json', want('cover', 1), SESSION)[0])
    shutil.copy(Path(cover) / 'cands' / 'cover_candidates.jpg', pkg / 'cover_candidates.jpg')
    (pkg / 'sources.json').write_text(json.dumps({'story': story['sources'], 'pictures': [j for j in json.loads((Path(cover) / 'fp.json').read_text())['photos']],
                                                  'licence': 'generated photoreal illustration (Seedream 5.5 through OpenRouter); not a record of the event; no real person'}, ensure_ascii=False, indent=1))
    (pkg / 'run.json').write_text(json.dumps({'slot_id': slot, 'run_id': RUN, 'content_id': cid, 'revision': '2', 'session_id': SESSION, 'environment': 'staging, external publishing off', 'code': sh('git', 'rev-parse', 'HEAD')[1]}, indent=1))
    led = [x for x in cost_ledger.read(a.ledger) if x['run_id'] == RUN]
    (pkg / 'cost_ledger.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in led))
    (pkg / 'decision.json').write_text(json.dumps({'content_id': cid, 'memory': u, 'repeat_check': rep, 'recommendation': recs[-1]}, ensure_ascii=False, indent=1, default=str))

    if kind == 'reel':
        (pkg / 'story.json').write_text(json.dumps({'content_id': cid, 'date': '2026-12-17', 'layout': 'photo'}))
        code, out = sh(sys.executable, HERE / 'reel_gate.py', '--dir', pkg, '--history', BK / 'motion_history.json')
        g = json.loads((pkg / 'gate.json').read_text()) if (pkg / 'gate.json').exists() else {'fails': [out[-300:]]}
        step(it, 'reel gate before the cover is picked: refuses for the missing cover decision', True, any('cover_decision.json' in x for x in g['fails']))

    step(it, 'decision folder before the cover is picked', 7, sh(sys.executable, HERE / 'evidence_pack.py', '--dir', pkg, '--out', ev, '--slot', slot, '--run', RUN, '--content', cid, '--revision', 2, '--phase', 'prepare', '--kind', it)[0])
    code, out = sh(sys.executable, REPO / 'meshkani-pro/scripts/cover_pick.py', '--cands', Path(cover) / 'cands', '--scores', pkg / 'scores.json', '--fingerprint', Path(cover) / 'fp.json',
                   '--history', a.history, '--out', pkg / 'cover.jpg', '--content-id', cid, '--prev', *a.prev)
    dec = json.loads((pkg / 'cover_decision.json').read_text()) if (pkg / 'cover_decision.json').exists() else {}
    step(it, 'cover picked from 8 and compared with the last 9', 0, code, f"winner {dec.get('winner')}, best by score {dec.get('best_by_score')}, min palette distance {min([v['palette_dE'] for v in dec.get('visual_compare') or [{'palette_dE': None}]], default=None)}")

    if kind == 'reel':
        pics = sorted({j['bg'] for j in json.loads((Path(cover) / 'cands' / 'jobs.json').read_text())})
        vf = "[0:v]scale=1188:2112,zoompan=z='min(zoom+0.0008,1.1)':d=150:s=1080x1920:fps=30[a];[1:v]scale=1188:2112,zoompan=z='min(zoom+0.0008,1.1)':d=150:s=1080x1920:fps=30[b];[a][b]concat=n=2:v=1[v]"
        code, out = sh('ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-t', '5', '-i', pics[0], '-loop', '1', '-t', '5', '-i', pics[1], '-filter_complex', vf, '-map', '[v]', '-t', '10', '-pix_fmt', 'yuv420p', pkg / 'reel.mp4')
        step(it, 'test clip made from the two cover pictures (no narration)', 0, code, out[-200:])
        step(it, 'first three seconds sheet', 0, sh(sys.executable, HERE / 'hook_frames.py', '--reel', pkg / 'reel.mp4', '--out', pkg / 'hook_sheet.jpg')[0])
        f = verdict(pkg, want('hook', 2), 'critic-hook-A', 'pass', {'hook_score': 6}, subject_in_frame0=True, message_clear_by_3s=False, first_answer_s=9.5)
        step(it, 'hook review: score 6 and first answer at 9.5 s', 3, critic_check.check(f, want('hook', 2), SESSION)[0])
        f = verdict(pkg, want('hook', 2), 'critic-hook-B', 'pass', {'hook_score': 8}, subject_in_frame0=True, message_clear_by_3s=True, first_answer_s=4.0)
        step(it, 'hook review after the fix: score 8, answer at 4 s', 0, critic_check.check(f, want('hook', 2), SESSION)[0])
        verdict(pkg, want('reel', 2), 'critic-reel-A', 'pass', {'cover_stop_power': 8, 'headline_clarity': 8, 'hook': 8, 'visual_match': 8, 'style_distinct': 8, 'motion_richness': 7})
        sh(sys.executable, HERE / 'reel_gate.py', '--dir', pkg, '--history', BK / 'motion_history.json')
        g = json.loads((pkg / 'gate.json').read_text())
        v3 = [x for x in g['fails'] if any(k in x for k in ('cover_decision', 'run.json', 'critic_concept.json:', 'critic_hook.json:', 'critic.json:', 'cover not rendered', 'cover background', 'hook_score', 'first useful answer'))]
        step(it, 'reel gate after the fixes: V3 cover and reviewer checks', [], v3)
        LOG.append({'item': it, 'step': 'reel gate checks not exercised by a test clip (production items: motion engine, voice, sound, boards, concept gate, preflight)', 'expected': 'listed', 'got': g['fails'], 'ok': True})

    if kind == 'carousel':
        code, out = sh(sys.executable, HERE / 'evidence_pack.py', '--dir', pkg, '--out', ev, '--slot', slot, '--run', RUN, '--content', cid, '--revision', 2, '--phase', 'prepare', '--kind', it)
        step(it, 'decision folder without the post review', 7, code, ', '.join(json.loads(out).get('missing', [])) if out.strip().startswith('{') else out[-160:])
        f = verdict(pkg, want('post', 2), 'critic-post-A', 'pass', {'headline_clarity': 8}, paraphrase=story['claim'])
        step(it, 'post review, revision 2', 0, critic_check.check(f, want('post', 2), SESSION)[0])
    code, out = sh(sys.executable, HERE / 'evidence_pack.py', '--dir', pkg, '--out', ev, '--slot', slot, '--run', RUN, '--content', cid, '--revision', 2, '--phase', 'prepare', '--kind', it)
    step(it, 'decision folder for the prepare phase is complete', 0, code, out[-160:])

    calls = {'create': 0, 'publish': 0}; state = {}
    igp = load_wb('ig_publish.py', {'proxy_execute': lambda *x, **k: (_ for _ in ()).throw(RuntimeError('external calls are off in staging'))})
    def create(k, fields): calls['create'] += 1; return {'container_id': 'SIM-CONTAINER', 'error': None, 'request_redacted': {'is_ai_generated': True}}
    def publish(c):
        calls['publish'] += 1
        raise TimeoutError('response lost (simulated)')
    live = {'id': None}
    once = lambda: igp['publish_once'](state, 'reel' if kind == 'reel' else 'carousel_parent', {'caption': 'staging'}, lambda: (pkg / 'slot.json').write_text(json.dumps(state, indent=1)), create, publish,
                                       lambda item: live['id'], lambda mid: {'media_id': mid, 'is_ai_generated': True, 'error': None})
    once()
    step(it, 'publish with a lost answer: state', 'NEEDS_RECONCILIATION', state.get('status'), 'incident ' + ','.join(state.get('incidents') or []))
    once(); once()
    step(it, 'the task fires twice more: publish calls sent in total', 1, calls['publish'])
    live['id'] = 'SIM-MEDIA-' + cid; once()
    step(it, 'the item is found on the feed at the next run: recorded without a second publish', ('PUBLISHED', 1, True), (state.get('status'), calls['publish'], state.get('reconciled')))
    step(it, 'AI label read back from the published id', True, ((state.get('ai_label') or {}).get('readback') or {}).get('is_ai_generated'))
    (pkg / 'publish_result.json').write_text(json.dumps({'simulated': True, 'external_calls': 0, 'calls': calls, 'state': state}, indent=1, default=str))
    step(it, 'decision folder for the publish phase is complete', 0, sh(sys.executable, HERE / 'evidence_pack.py', '--dir', pkg, '--out', ev, '--slot', slot, '--run', RUN, '--content', cid, '--revision', 2, '--phase', 'publish', '--kind', it)[0])

    sheet = {'rows': [['head'] * 21]}; t0 = dt.datetime.now(UTC)
    media = [{'id': '700' + str(len(cid)), 'timestamp': (t0 - dt.timedelta(hours=24.4)).strftime('%Y-%m-%dT%H:%M:%S+0000'), 'media_product_type': 'REELS' if kind == 'reel' else 'FEED', 'media_type': 'VIDEO' if kind == 'reel' else 'CAROUSEL_ALBUM'}]
    an = load_wb('analytics.py', {'_BACKEND': '', '_data': lambda x: x, 'read_text': None, 'write_text': None, 'children': None, 'run_composio_tool': lambda tool, x, account=None: ({'data': {'is_ai_generated': True}}, None)})
    an.update(vals=lambda rng: [r[:5] if rng.endswith('E5000') else r for r in (sheet['rows'][1:] if 'A2' in rng else sheet['rows'])], put=lambda rng, rows: sheet['rows'].extend(rows), _win_tab=lambda: None,
              list_media=lambda days=4: media, slot_index=lambda: ({media[0]['id']: cid}, {media[0]['id']: 10.0}, []), _ins=lambda mid, metrics: {'views': 420, 'reach': 380, 'shares': 3, 'saved': 2})
    first = an['record_windows'](RUN); again = an['record_windows'](RUN)
    step(it, '24 h observation written once, repeated task adds nothing', (1, 0), (len(first), len(again)))
    if not story.get('expect_repeat'):
        rid = recs[-1]['id']
        mg.rec_outcome(recs, rid, 24, 420, 600, 9, now); mg.rec_outcome(recs, rid, 48, None, 900, 9, now); mg.rec_outcome(recs, rid, 72, None, 1100, 9, now)
        mg.rec_review(recs, rid, 'insufficient_evidence', 'PIVOT_REVIEW', now, 'one run, 48 h and 72 h not measured yet (simulated values)')
        step(it, 'outcome at 24 h against same-age content; 48 h and 72 h stay unknown', ('below', 'unknown', 'unknown'), tuple(recs[-1]['outcomes'][k]['result'] for k in ('24', '48', '72')))
        (pkg / 'decision.json').write_text(json.dumps({'content_id': cid, 'memory': u, 'repeat_check': rep, 'recommendation': recs[-1]}, ensure_ascii=False, indent=1, default=str))
    return pkg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True); ap.add_argument('--reel-cover', required=True); ap.add_argument('--post-cover', required=True)
    ap.add_argument('--history', required=True); ap.add_argument('--prev', nargs='*', default=[]); ap.add_argument('--ledger', default='work/v3/cost_ledger.jsonl'); ap.add_argument('--account')
    a = ap.parse_args(); root = Path(a.root); root.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(root / 'evidence', ignore_errors=True)
    now = dt.datetime.now(UTC); recs = []
    agents = {'entities': ['Anthropic'], 'event': 'agents outnumber employees', 'claim': 'About 43,000 AI agents ran at once on the internal platform against about 5,300 employees (company figures, not independently verified).',
              'sources': ['The Independent AI · 2026-12-16 · https://theindependentai.com/news/2026-12-16'], 'rec_evidence': ['REEL-080', 'REEL-082'], 'rec_pattern': 'photo-led cover on a jobs story',
              'rec_hypothesis': 'a photo-led house cover on a jobs story lifts 48 h views over the graphic covers of the same period'}
    maths = {'entities': ['OpenAI', 'Michael Rubinstein'], 'event': 'math proof update independent check', 'claim': 'An independent mathematician checked the formal proof: all 1083 files compiled; experts have not confirmed the statements yet.', 'theme': 'openai-math-proof-update',
             'sources': ['The Neuron · 2026-12-14 · https://www.theneuron.ai/digest/everything-that-happened-in-ai-today-december-14-2026/'], 'rec_evidence': ['REEL-099', 'REEL-102'], 'rec_pattern': 'third part of the maths-proof story',
             'rec_hypothesis': 'a third item on the maths proof keeps the audience of the first two', 'expect_repeat': True}
    run('reel', 'TEST-COVER-AGENTS', 'test|cover-sheet', a.reel_cover, agents, {'l1': 'خبر عجیب از یک شرکت؛', 'l2': 'باورت نمی‌شه'}, {'l1': '۴۳ هزار ایجنت؛', 'l2': 'فقط ۵۳۰۰ کارمند'}, a, recs, now)
    run('carousel', 'TEST-COVER-MATHS45', 'test|cover-sheet', a.post_cover, maths, {'l1': 'یه اتفاق تازه در ریاضی؛', 'l2': 'حتماً ببین'}, {'l1': 'اثباتِ AI وارسی شد؛', 'l2': 'ولی هنوز تأیید نشده'}, a, recs, now)
    (root / 'recommendations.json').write_text(json.dumps(recs, ensure_ascii=False, indent=1, default=str))
    account = json.loads(Path(a.account).read_text()) if a.account else None
    rep = cost_ledger.report(cost_ledger.read(a.ledger), account)
    (root / 'cost_report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=str))
    bad = [x for x in LOG if not x['ok']]
    (root / 'cycle_log.json').write_text(json.dumps({'run_id': RUN, 'at_utc': now.isoformat(timespec='seconds'), 'external_publishing': 'off', 'steps': LOG, 'failed': len(bad)}, ensure_ascii=False, indent=1, default=str))
    print(f'{len(LOG) - len(bad)} of {len(LOG)} steps as expected; log: {root / "cycle_log.json"}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
