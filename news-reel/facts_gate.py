#!/usr/bin/env python3
"""Facts before voice: the narration is checked against its sources before any speech is generated (RUNBOOK §P).

  python3 news-reel/facts_gate.py --dir <pkg> sha      # hash of the narration as written in story.json
  python3 news-reel/facts_gate.py --dir <pkg> check    # exit 0 pass, 3 fix the text and ask the critic again
"""
import argparse, hashlib, json, sys
from pathlib import Path


def text_sha(story):
    return hashlib.sha256('\n'.join(f"{b.get('id')}|{b.get('text', '')}" for b in story.get('beats', [])).encode()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('mode', choices=['sha', 'check'])
    a = ap.parse_args(); d = Path(a.dir); s = json.loads((d / 'story.json').read_text()); sha = text_sha(s)
    if a.mode == 'sha': print(sha); return
    f = []
    claims = s.get('allowed_claims') or []
    if not s.get('sources'): f.append('story.json sources missing: the pages the narration stands on')
    if len(claims) < 3: f.append('story.json allowed_claims missing: every factual statement as {id, claim, source, beats}')
    for c in claims:
        if not (isinstance(c, dict) and c.get('claim') and c.get('source') and c.get('beats')): f.append(f'claim {c.get("id") if isinstance(c, dict) else c!r} needs claim, source and beats')
    covered = {b for c in claims if isinstance(c, dict) for b in (c.get('beats') or [])}
    free = set(s.get('claim_free_beats') or [])
    for b in s.get('beats', []):
        if b['id'] not in covered and b['id'] not in free: f.append(f"beat {b['id']} has no claim: map it in allowed_claims or list it in claim_free_beats (a pure call to action)")
    p = d / 'critic_facts.json'
    if not p.exists(): f.append('no critic_facts.json: an independent reviewer compares every sentence with the source text before voice')
    else:
        v = json.loads(p.read_text())
        if v.get('text_sha') != sha: f.append(f"critic_facts.json reviewed another text ({v.get('text_sha')}), the narration is now {sha}: review again")
        if v.get('verdict') != 'pass': f.append('facts critic verdict: fail')
        if v.get('errors'): f.append('facts critic lists errors: ' + '; '.join(str(e) for e in v['errors'])[:400])
        acc = (v.get('scores') or {}).get('accuracy')
        if not isinstance(acc, (int, float)) or acc < 9: f.append(f'accuracy {acc} is under 9')
        if not (v.get('routing') or {}).get('critic'): f.append('critic_facts.json has no routing.critic')
    out = {'pass': not f, 'fails': f, 'text_sha': sha}
    (d / 'facts_gate.json').write_text(json.dumps(out, ensure_ascii=False, indent=1)); print(json.dumps(out, ensure_ascii=False))
    sys.exit(0 if not f else 3)


if __name__ == '__main__':
    main()
