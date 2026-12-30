"""Trial copy of a published reel: request fields, publish-once behaviour and analytics separation."""
import datetime as dt, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
BAD = []


def ok(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  {extra}' if extra and not cond else ''))
    if not cond: BAD.append(name)


def load(name, **glb):
    ns = dict(glb); exec(compile((REPO / 'meshkani-pro' / 'workbench' / name).read_text(), name, 'exec'), ns); return ns


bodies = []
def proxy(method, endpoint, toolkit, body=None, query_params=None):
    if method == 'POST': bodies.append(dict(body)); return {'data': {'id': f'C{len(bodies)}'}}, None
    return {'data': {'id': endpoint.strip('/'), 'is_ai_generated': True}}, None


igp = load('ig_publish.py', proxy_execute=proxy)
F = {'media_type': 'REELS', 'video_url': 'https://h.example/v.mp4', 'caption': 'same caption', 'share_to_feed': True}
igp['create_container']('reel', {**F, 'trial_params': {'graduation_strategy': 'SS_PERFORMANCE'}})
ok('a normal reel never carries trial_params', 'trial_params' not in bodies[-1])

sent = []
def slot(): return {'content_id': 'REEL-900', 'reel': {'status': 'PUBLISHED', 'media_id': 'N1'}}
feed = [{'id': 'N1', 'media_product_type': 'REELS', 'caption': 'same caption'}]
s = slot(); pub = lambda cid: (sent.append(cid), {'id': 'T1'})[1]
igp['publish_trial'](s, F, lambda: None, pub, lambda: feed)
ok('the trial is manual and labelled', bodies[-1].get('trial_params') == {'graduation_strategy': 'MANUAL'} and bodies[-1].get('is_ai_generated') is True, str(bodies[-1]))
ok('the trial is saved beside the normal reel', s['trial']['media_id'] == 'T1' and s['trial']['status'] == 'PUBLISHED' and s['reel'] == slot()['reel'])
igp['publish_trial'](s, F, lambda: None, pub, lambda: feed)
ok('a repeated task publishes no second trial', len(sent) == 1)

for name, sl in (('missing', {}), ('not published', {'reel': {'status': 'READY'}})):
    try: igp['publish_trial'](sl, F, lambda: None, pub, lambda: feed); hit = False
    except RuntimeError: hit = True
    ok(f'no trial when the normal reel is {name}', hit and len(sent) == 1)

def lost(cid): sent.append(cid); raise TimeoutError('lost')
s = slot(); n = len(sent)
for _ in range(3): igp['publish_trial'](s, F, lambda: None, lost, lambda: feed)
ok('a lost answer is not mistaken for the normal reel and is never resent', s['trial']['status'] == 'NEEDS_RECONCILIATION' and len(sent) == n + 1, str(s['trial']))
s = slot(); igp['publish_trial'](s, F, lambda: None, lost, lambda: [{'id': 'T2', 'media_product_type': 'REELS', 'caption': 'same caption'}] + feed)
ok('a lost answer finds the live trial', s['trial'].get('media_id') == 'T2')

import types
sys.modules.setdefault('requests', types.ModuleType('requests'))
now = dt.datetime.now(dt.timezone.utc); ts = lambda h: (now - dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%S+0000')
M = lambda i, h: {'id': i, 'media_type': 'VIDEO', 'media_product_type': 'REELS', 'timestamp': ts(h), 'permalink': 'p', 'caption': 'c'}
an = load('analytics.py', _BACKEND='', _data=lambda d: d, write_text=lambda *a, **k: None,
          children=lambda f: [{'name': 'slot_a.json', 'id': 'S'}],
          read_text=lambda i: '{"content_id":"REEL-900","video":{"duration":40},"reel":{"media_id":"N1"},"trial":{"media_id":"T1"}}' if i == 'S' else '{}',
          run_composio_tool=lambda slug, a, account=None: ({'data': M(a['ig_media_id'], 24) | {'is_ai_generated': True}}, None))
CID, DUR, _ = an['slot_index']()
ok('the slot index names the trial', CID == {'N1': 'REEL-900', 'T1': 'REEL-900-TRIAL'} and DUR['T1'] == 40)
got = {}
an.update(list_media=lambda days=30: [M('N1', 24)], ins_of=lambda m: {'reach': 100, 'views': 120, 'shares': 1, 'saved': 1, 'ig_reels_avg_watch_time': 9000},
          _ins=lambda mid, x: {'reach': 100, 'views': 120}, followers=lambda: 6000, _win_tab=lambda: None,
          vals=lambda rng: [['h'] * 27] if 'Performance' in rng and 'A1' in rng else [],
          put=lambda rng, rows: None, _sx=lambda *a, **k: got.setdefault('calls', []).append(k.get('body')) or {})
_, _, rows = an['perf_refresh']('test')
T = {r['id']: r for r in rows}
ok('Performance lists the unlisted trial under its own type', T['T1']['type'] == 'trial' and T['T1']['cid'] == 'REEL-900-TRIAL' and T['N1']['type'] == 'reel')
ok('a trial gets no reel score', T['T1']['score'] == '' and T['N1']['score'] != '')
an['vals'] = lambda rng: [['h'] * 5] if 'A1:' in rng else []
W = {r[3]: r[19] for r in an['record_windows']('t')}
ok('Windows keeps the types apart', W == {'IG-N1': 'reel', 'IG-T1': 'trial'}, str(W))
ok('the memory sees the trial as its own type', {i['media_id']: i['type'] for i in an['memory_items']()} == {'N1': 'reel', 'T1': 'trial'})
print('ALL PASS' if not BAD else f'{len(BAD)} FAILED'); sys.exit(bool(BAD))
