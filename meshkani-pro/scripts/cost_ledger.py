#!/usr/bin/env python3
"""Cost ledger: one line per paid attempt, by content, model, service and stage (RUNBOOK V3.4).

  cost_ledger.py add --ledger L.jsonl --provider openrouter --model M --stage cover --run R --content C --attempt 1
                     --request-id ID --unit image --qty 1 --basis billed|estimate|credits|unknown [--amount 0.035] [--currency USD] --outcome ok|error|retry|discarded
  cost_ledger.py report --ledger L.jsonl [--account account.json] [--out report.json]
  cost_ledger.py regen-check --ledger L.jsonl --content C --reason "<why another image call>"     exit 8 = colour or type change, re-render instead
"""
import argparse, datetime as dt, json, re, sys
from collections import defaultdict
from pathlib import Path

BASES = ('billed', 'estimate', 'credits', 'unknown')
OUTCOMES = ('ok', 'error', 'retry', 'discarded')
COSMETIC = re.compile(r'colou?r|accent|palette tweak|typograph|font|headline|wording|text size|recolou?r|رنگ|فونت|تایپوگرافی|تیتر', re.I)
SECRET = re.compile(r'(sk-[A-Za-z0-9_-]{16,}|Bearer\s+\S+|X-Amz-Signature|Signature=|[?&]sig=|token=)', re.I)


def read(path):
    p = Path(path)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def add(path, provider, model, stage, run_id, content_id, attempt, request_id, unit, qty, basis, outcome, amount=None, currency='USD', note='', now=None):
    """Append one attempt; the same provider + request id is recorded once. Returns (entry, added)."""
    if basis not in BASES: raise ValueError(f'basis must be one of {BASES}')
    if outcome not in OUTCOMES: raise ValueError(f'outcome must be one of {OUTCOMES}')
    if basis in ('billed', 'estimate', 'credits') and amount is None: raise ValueError(f'basis {basis} needs an amount; use unknown when there is none')
    if basis == 'unknown' and amount is not None: raise ValueError('an unknown cost carries no amount')
    if SECRET.search(' '.join(map(str, (request_id, note, model)))): raise ValueError('a key, token or signed link must not enter the ledger')
    rows = read(path)
    if request_id:
        for r in rows:
            if r['provider'] == provider and r.get('request_id') == request_id: return r, False
    e = {'ts_utc': (now or dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)).isoformat(timespec='seconds') + 'Z', 'provider': provider, 'model': model, 'stage': stage, 'run_id': run_id,
         'content_id': content_id or 'shared', 'attempt': int(attempt), 'request_id': request_id or None, 'usage': {'unit': unit, 'qty': qty},
         'currency': 'credits' if basis == 'credits' else currency, 'amount': amount, 'cost_basis': basis, 'outcome': outcome, 'note': note}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('a') as fh: fh.write(json.dumps(e, ensure_ascii=False) + '\n')
    return e, True


def _cell():
    return {'billed_usd': 0.0, 'estimate_usd': 0.0, 'credits': 0.0, 'unknown_calls': 0, 'calls': 0, 'failed_or_rerun_calls': 0,
            'failed_or_rerun_billed_usd': 0.0, 'failed_or_rerun_estimate_usd': 0.0, 'failed_or_rerun_credits': 0.0}


def report(rows, account=None):
    """Totals per content, model, service and stage; billed, estimated, credit and unknown costs never mix."""
    dims = {k: defaultdict(_cell) for k in ('content', 'model', 'service', 'stage')}
    total = _cell()
    for r in rows:
        keys = {'content': r['content_id'], 'model': r['model'], 'service': r['provider'], 'stage': r['stage']}
        col = {'billed': 'billed_usd', 'estimate': 'estimate_usd', 'credits': 'credits'}.get(r['cost_basis'])
        bad = r['outcome'] != 'ok' or r['attempt'] > 1
        for c in [total] + [dims[d][k] for d, k in keys.items()]:
            c['calls'] += 1
            if col: c[col] = round(c[col] + (r['amount'] or 0), 6)
            else: c['unknown_calls'] += 1
            if bad:
                c['failed_or_rerun_calls'] += 1
                if col: c['failed_or_rerun_' + col] = round(c['failed_or_rerun_' + col] + (r['amount'] or 0), 6)
    out = {'total': total, 'by': {d: dict(v) for d, v in dims.items()},
           'shared_not_split': dims['content'].get('shared'), 'note': 'shared session cost is listed under "shared" and is not divided across items'}
    if account:
        rec = []
        for a in account:
            mine = [r for r in rows if r['provider'] == a['provider'] and r['cost_basis'] == a['basis'] and a['start'] <= r['ts_utc'] < a['end']]
            logged = round(sum(r['amount'] or 0 for r in mine), 6)
            rec.append({'provider': a['provider'], 'key': a.get('key', ''), 'basis': a['basis'], 'period': [a['start'], a['end']], 'account_total': a['total'],
                        'ledger_total': logged, 'unattributed': round(a['total'] - logged, 6),
                        'status': 'unattributed difference is reported, not assigned to any content, person or project'})
        out['reconciliation'] = rec
    return out


def regen_check(rows, content_id, reason):
    """A further image call for a colour, type or wording change is refused: those are re-rendered from the files in hand."""
    n = sum(1 for r in rows if r['content_id'] == content_id and r['usage']['unit'] == 'image' and r['outcome'] == 'ok')
    if n and COSMETIC.search(reason or ''):
        return False, f'{n} image call(s) already paid for {content_id}; "{reason}" is a render change: re-render with cover_house.mjs, no new image'
    if n and not (reason or '').strip():
        return False, f'{n} image call(s) already paid for {content_id}: give the reason for another one'
    return True, ''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['add', 'report', 'regen-check'])
    ap.add_argument('--ledger', required=True)
    for k in ('provider', 'model', 'stage', 'run', 'content', 'request-id', 'unit', 'basis', 'outcome', 'currency', 'note', 'account', 'out', 'reason'): ap.add_argument('--' + k)
    ap.add_argument('--attempt', type=int, default=1); ap.add_argument('--qty', type=float, default=1); ap.add_argument('--amount', type=float)
    a = ap.parse_args()
    if a.cmd == 'add':
        try:
            e, new = add(a.ledger, a.provider, a.model, a.stage, a.run, a.content, a.attempt, a.request_id, a.unit, a.qty, a.basis, a.outcome, a.amount, a.currency or 'USD', a.note or '')
        except ValueError as x:
            print(json.dumps({'ok': False, 'error': str(x)})); sys.exit(2)
        print(json.dumps({'ok': True, 'added': new, 'entry': e}, ensure_ascii=False)); return
    rows = read(a.ledger)
    if a.cmd == 'regen-check':
        ok, why = regen_check(rows, a.content, a.reason)
        print(json.dumps({'allowed': ok, 'reason': why}, ensure_ascii=False)); sys.exit(0 if ok else 8)
    rep = report(rows, json.loads(Path(a.account).read_text()) if a.account else None)
    s = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.out: Path(a.out).write_text(s)
    print(s)


if __name__ == '__main__':
    main()
