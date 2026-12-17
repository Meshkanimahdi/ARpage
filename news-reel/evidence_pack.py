#!/usr/bin/env python3
"""Build the private decision folder of one content item (RUNBOOK V3.4).

  evidence_pack.py --dir <pkg> --out <evidence root> --slot S --run R --content C --revision N --phase prepare|publish --kind reel|carousel
Writes <out>/<slot>/<run>/<content>/r<N>/<phase>/ with the files, redacted where needed, and manifest.json.
Exit 0 = complete; 7 = a required item is missing (listed, never READY); 9 = a secret was found and could not be removed.
"""
import argparse, datetime as dt, hashlib, json, re, shutil, sys
from pathlib import Path

REQUIRED = {
    ('prepare', 'reel'): ['concept.json', 'cover_candidates.jpg', 'cover_decision.json', 'cover_report.json', 'critic_dispatch.json', 'critic_concept.json',
                          'critic_hook.json', 'hook_sheet.jpg', 'sources.json', 'run.json', 'cost_ledger.jsonl'],
    ('prepare', 'carousel'): ['concept.json', 'cover_candidates.jpg', 'cover_decision.json', 'cover_report.json', 'critic_dispatch.json', 'critic_concept.json',
                              'critic_post.json', 'sources.json', 'run.json', 'cost_ledger.jsonl'],
    ('publish', 'reel'): ['publish_result.json', 'run.json'],
    ('publish', 'carousel'): ['publish_result.json', 'run.json'],
}
OPTIONAL = ['critic_preflight.json', 'critic_reel.json', 'critic.json', 'critic_cover.json', 'gate.json', 'concept_gate.json', 'preflight.json', 'reel.json',
            'reel_qa.json', 'cover_grid.jpg', 'cover.jpg', 'slide_report.json', 'decision.json', 'recommendations.json', 'independent_verification.json']
TEXT = ('.json', '.jsonl', '.md', '.txt', '.csv')
PATTERNS = [
    (re.compile(r'(https?://[^\s"\'<>?]+)\?[^\s"\'<>]*(?:X-Amz-|Signature=|sig=|token=|access_token=|Expires=|key=)[^\s"\'<>]*', re.I), r'\1?<redacted>'),
    (re.compile(r'sk-[A-Za-z0-9_-]{16,}'), '<redacted-key>'),
    (re.compile(r'(?i)(bearer\s+)[A-Za-z0-9._-]{12,}'), r'\1<redacted>'),
    (re.compile(r'(?i)("?(?:xi-api-key|api[_-]?key|access_token|authorization|cookie|password)"?\s*[:=]\s*"?)[^",\s}]{6,}'), r'\1<redacted>'),
    (re.compile(r'EAA[A-Za-z0-9]{40,}'), '<redacted-token>'),
    (re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+'), '<redacted-email>'),
]


def redact(text):
    n = 0
    for rx, rep in PATTERNS:
        text, k = rx.subn(rep, text)
        n += k
    return text, n


def leaks(text):
    text = re.sub(r'<redacted[^>]*>', '', text)
    return any(rx.search(text) for rx, _ in PATTERNS)


def pack(src, out, slot, run, content, revision, phase, kind):
    src = Path(src)
    dest = Path(out) / slot.replace('|', '_').replace(':', '') / run / content / f'r{revision}' / phase
    dest.mkdir(parents=True, exist_ok=True)
    need = REQUIRED[(phase, kind)]
    files, missing, redactions, leaked = [], [], 0, []
    for name in need + OPTIONAL:
        f = src / name
        if not f.exists():
            if name in need: missing.append(name)
            continue
        t = dest / name
        if f.suffix in TEXT:
            text, n = redact(f.read_text(errors='replace'))
            redactions += n
            if leaks(text): leaked.append(name); continue
            t.write_text(text)
        else:
            shutil.copyfile(f, t)
        files.append({'name': name, 'bytes': t.stat().st_size, 'sha256': hashlib.sha256(t.read_bytes()).hexdigest(), 'required': name in need})
    verdicts = []
    for f in sorted(dest.glob('critic_*.json')):
        if f.name == 'critic_dispatch.json': continue
        r = (json.loads(f.read_text()).get('routing') or {})
        verdicts.append({'file': f.name, 'phase': r.get('phase'), 'revision': r.get('revision'), 'critic': r.get('critic'), 'dispatch_id': r.get('dispatch_id')})
    man = {'slot_id': slot, 'run_id': run, 'content_id': content, 'revision': revision, 'phase': phase, 'kind': kind,
           'packed_utc': dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec='seconds') + 'Z', 'complete': not missing and not leaked, 'missing': missing,
           'withheld_for_secrets': leaked, 'redactions': redactions, 'verdicts': verdicts, 'files': files}
    (dest / 'manifest.json').write_text(json.dumps(man, ensure_ascii=False, indent=1))
    return dest, man


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for k in ('dir', 'out', 'slot', 'run', 'content', 'revision'): ap.add_argument('--' + k, required=True)
    ap.add_argument('--phase', choices=['prepare', 'publish'], required=True); ap.add_argument('--kind', choices=['reel', 'carousel'], required=True)
    a = ap.parse_args()
    dest, man = pack(a.dir, a.out, a.slot, a.run, a.content, a.revision, a.phase, a.kind)
    print(json.dumps({'folder': str(dest), 'complete': man['complete'], 'missing': man['missing'], 'withheld_for_secrets': man['withheld_for_secrets'],
                      'redactions': man['redactions'], 'files': len(man['files'])}, ensure_ascii=False))
    sys.exit(9 if man['withheld_for_secrets'] else (0 if man['complete'] else 7))
