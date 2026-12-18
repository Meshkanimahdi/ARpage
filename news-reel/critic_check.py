#!/usr/bin/env python3
"""Accept a critic verdict only when it answers this run's own dispatch (RUNBOOK V2.1, V3.4).

  critic_check.py dispatch --dir <pkg> --phase P --slot S --run R --content C --revision N --critic <reviewer id> --session <requesting session>
  critic_check.py --dir <pkg> --phase P --slot S --run R --content C --revision N --session <requesting session>
Exit 0 = bound verdict says pass; 3 = fail or under the phase threshold; 4 = missing, stale, misrouted, wrong reviewer or session, bad scores.
"""
import argparse, datetime as dt, json, math, secrets, sys
from pathlib import Path

KEYS = ('slot_id', 'run_id', 'content_id', 'revision', 'phase')
PHASES = {
    'concept': {'required': ('headline_clarity',), 'min': {'headline_clarity': 7}},
    'post': {'required': (), 'min': {}},
    'preflight': {'required': ('cover_stop_power', 'headline_clarity', 'hook'), 'min': {}},
    'reel': {'required': ('cover_stop_power', 'headline_clarity', 'hook', 'visual_match', 'style_distinct', 'motion_richness'), 'min': {}},
    'hook': {'required': ('hook_score',), 'min': {'hook_score': 7}},
    'cover': {'required': (), 'min': {}},
    'facts': {'required': ('accuracy',), 'min': {'accuracy': 9}},
}
DISPATCH = 'critic_dispatch.json'
MANUAL = 'independent_verification.json'


def _key(phase, revision):
    return f'{phase}#{revision}'


def dispatch(d, want, critic, session):
    """Record who is asked to review this revision and by which session; returns the routing block for the request."""
    p = Path(d) / DISPATCH
    book = json.loads(p.read_text()) if p.exists() else {}
    rec = dict(want, critic=critic, requested_by=session, dispatch_id=secrets.token_hex(8),
               issued_utc=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds') + 'Z')
    book[_key(want['phase'], want['revision'])] = rec
    p.write_text(json.dumps(book, ensure_ascii=False, indent=1))
    return rec


def _scores(v, phase):
    sc = v.get('scores')
    if not isinstance(sc, dict) or not sc:
        return ['scores missing or incomplete']
    bad = []
    for k, x in sc.items():
        if isinstance(x, bool): bad.append(f'score {k} is a boolean, not a number')
        elif not isinstance(x, (int, float)): bad.append(f'score {k} is not a number')
        elif not math.isfinite(x): bad.append(f'score {k} is not finite')
        elif not 0 <= x <= 10: bad.append(f'score {k} = {x} is outside 0-10')
    miss = [k for k in PHASES[phase]['required'] if k not in sc]
    if miss: bad.append(f'required scores missing for phase {phase}: {miss}')
    if phase == 'hook':
        fa = v.get('first_answer_s')
        if isinstance(fa, bool) or not isinstance(fa, (int, float)) or not math.isfinite(fa) or fa < 0:
            bad.append('first_answer_s missing or not a number of seconds')
    return bad


def check(path, want, session=None, book=None):
    path = Path(path)
    phase = str(want['phase'])
    if phase not in PHASES:
        return 4, [f'unrecognised phase {phase!r}']
    if not path.exists():
        return 4, [f'no {path.name}: the critic has not answered for this run']
    try:
        v = json.loads(path.read_text())
    except ValueError:
        return 4, [f'{path.name} is not valid JSON']
    r = v.get('routing') or {}
    bad = [f"{k}: verdict has {r.get(k)!r}, this run is {want[k]!r}" for k in KEYS if str(r.get(k)) != str(want[k])]
    if not r: bad = ['verdict has no routing block (slot_id, run_id, content_id, revision, phase)']
    if not r.get('critic'): bad.append('routing.critic missing (which critic answered)')
    if book is None:
        dp = path.parent / DISPATCH
        book = json.loads(dp.read_text()) if dp.exists() else {}
    rec = book.get(_key(phase, want['revision']))
    binding = 'dispatch'
    if rec:
        if any(str(rec.get(k)) != str(want[k]) for k in KEYS): bad.append('the dispatch record belongs to another slot, run or content')
        if str(r.get('critic')) != str(rec.get('critic')): bad.append(f"reviewer {r.get('critic')!r} is not the one this run dispatched ({rec.get('critic')!r})")
        if str(r.get('dispatch_id')) != str(rec.get('dispatch_id')): bad.append('dispatch_id does not match the dispatch record: the verdict answers another request')
        if str(r.get('requested_by')) != str(rec.get('requested_by')): bad.append(f"verdict was requested by {r.get('requested_by')!r}, the dispatch was issued by {rec.get('requested_by')!r}")
        if session is None: bad.append('pass --session: the requesting session must be compared with the dispatch record')
        elif str(session) != str(rec.get('requested_by')): bad.append(f'this session {session!r} did not issue the dispatch ({rec.get("requested_by")!r})')
    else:
        mp = path.parent / MANUAL
        m = json.loads(mp.read_text()) if mp.exists() else {}
        ok = all(str(m.get(k)) == str(want[k]) for k in ('run_id', 'content_id', 'revision', 'phase')) and m.get('verified_by') and m.get('method')
        if ok: binding = 'manual verification by ' + str(m['verified_by'])
        else: bad.append(f'no dispatch record for {phase} revision {want["revision"]} and no documented independent verification ({MANUAL})')
    if v.get('verdict') not in ('pass', 'fail'): bad.append('verdict must be "pass" or "fail"')
    bad += _scores(v, phase)
    if bad:
        return 4, ['misrouted or incomplete verdict, rejected: ' + '; '.join(bad)]
    if v['verdict'] != 'pass':
        return 3, ['critic verdict: fail']
    low = [f'{k} {v["scores"][k]} < {m}' for k, m in PHASES[phase]['min'].items() if v['scores'][k] < m]
    if phase == 'hook' and v['first_answer_s'] > 8: low.append(f'first useful answer at {v["first_answer_s"]} s > 8 s')
    if low:
        return 3, ['under the phase threshold: ' + '; '.join(low)]
    return 0, [] if binding == 'dispatch' else [binding]


if __name__ == '__main__':
    argv = sys.argv[1:]
    mode = 'dispatch' if argv[:1] == ['dispatch'] else 'check'
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True); ap.add_argument('--phase', required=True)
    for k in ('slot', 'run', 'content', 'revision'): ap.add_argument('--' + k, required=True)
    ap.add_argument('--critic'); ap.add_argument('--session')
    a = ap.parse_args(argv[1:] if mode == 'dispatch' else argv)
    want = {'slot_id': a.slot, 'run_id': a.run, 'content_id': a.content, 'revision': a.revision, 'phase': a.phase}
    if mode == 'dispatch':
        if a.phase not in PHASES or not a.critic or not a.session: sys.exit('dispatch needs a known --phase, --critic and --session')
        print(json.dumps({'routing': dispatch(a.dir, want, a.critic, a.session)}, ensure_ascii=False)); sys.exit(0)
    code, why = check(Path(a.dir) / f'critic_{a.phase}.json', want, a.session)
    print(json.dumps({'accepted': code == 0, 'exit': code, 'reasons': why, 'expected': want}, ensure_ascii=False))
    sys.exit(code)
