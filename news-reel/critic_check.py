#!/usr/bin/env python3
"""Accept a critic verdict only when it belongs to this slot, run, content and revision (RUNBOOK V2.1).

  python3 news-reel/critic_check.py --dir <pkg> --phase concept|post|reel|hook|preflight --slot <slot_id> --run <run_id>
      --content <content_id> --revision <n>
The verdict file is <dir>/critic_<phase>.json and must carry
  {"routing": {"slot_id", "run_id", "content_id", "revision", "phase", "critic"}, "verdict": "pass"|"fail", "scores": {...}}
Exit 0 = the matching verdict exists and says pass; 3 = verdict says fail; 4 = missing, incomplete, stale or misrouted
(never a pass). A critic never sends its verdict with send_message; it writes this file and returns to its caller.
"""
import argparse, json, sys
from pathlib import Path

KEYS = ('slot_id', 'run_id', 'content_id', 'revision', 'phase')


def check(path, want):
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
    if v.get('verdict') not in ('pass', 'fail'): bad.append('verdict must be "pass" or "fail"')
    sc = v.get('scores')
    if not isinstance(sc, dict) or not sc or any(not isinstance(x, (int, float)) for x in sc.values()):
        bad.append('scores missing or incomplete')
    if bad:
        return 4, ['misrouted or incomplete verdict, rejected: ' + '; '.join(bad)]
    return (0, []) if v['verdict'] == 'pass' else (3, ['critic verdict: fail'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True); ap.add_argument('--phase', required=True)
    for k in ('slot', 'run', 'content', 'revision'): ap.add_argument('--' + k, required=True)
    a = ap.parse_args()
    want = {'slot_id': a.slot, 'run_id': a.run, 'content_id': a.content, 'revision': a.revision, 'phase': a.phase}
    code, why = check(Path(a.dir) / f'critic_{a.phase}.json', want)
    print(json.dumps({'accepted': code == 0, 'exit': code, 'reasons': why, 'expected': want}, ensure_ascii=False))
    sys.exit(code)
