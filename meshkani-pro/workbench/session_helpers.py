# Paste after drive_bridge.py, analytics.py and ig_publish.py (in that order) at the start of every run.
# The workbench sandbox is shared with other sessions on this Composio account, and its globals can be
# overwritten (2026-12-19: `_sx`, `teh` and `perf_refresh` were redefined with other signatures and broke
# the sheet writes). Pasting the four repo files in order, then running helpers_ok(), restores a known state.
import inspect, statistics

IGU = IG = "17841471767180096"
ACC = "instagram_beath-billow"
SHEET = "1V6PkoiYAprKCEvsfT1ThGkKTouldAVWG7SoM1Ejrfyo"
MHID = "1Vo1HDhRc3O7ZR7iTsUZGX9OyarUZzGyR"          # motion_history.json on Drive
TMPF = "1QvsqpYq_xavLmKeXb2NvP3t-QUrryeLP"          # Drive temp folder
PKG_PARENT = "1W4hIeu93wrCnQgIRT7hOpg1ICl1Ng6x3"    # package folders


def ig(slug, args):
    r, e = run_composio_tool(slug, args, account=ACC)
    if e: raise RuntimeError(f"{slug}: {e}")
    return r.get('data', r)


def ks():
    """True = kill switch OFF (normal running)."""
    return vals("'Automation Control'!B2")[0][0].strip().upper() == 'OFF'


def pstat(cid):
    st = ig('INSTAGRAM_GET_POST_STATUS', {'creation_id': cid})
    return st.get('status_code') or st.get('status')


def do_publish(cid):
    r, e = proxy_execute('POST', f'/{IG}/media_publish', 'instagram', body={'creation_id': cid})
    b = _body(r)
    if e or (isinstance(b, dict) and b.get('error')): raise RuntimeError(str(e or b.get('error'))[:200])
    return b


def med(xs):
    v = [a for a in xs if a > 0]
    return statistics.median(v) if v else 1


def followers():
    return int(ig('INSTAGRAM_GET_USER_INFO', {'ig_user_id': IGU, 'fields': 'id,username,followers_count'}).get('followers_count') or 0)


_EXPECT = {'_sx': ['method', 'endpoint', 'body', 'params'], 'vals': ['rng'], 'put': ['rng', 'rows'], 'teh': ['ts'],
           'tnow': [], 'perf_refresh': ['label', 'extra_stories'], 'record_windows': ['run_id', 'tol', 'days'],
           'children': ['folder_id', 'name', 'fields'], 'read_text': ['file_id'], 'write_text': ['file_id', 'text', 'mime'],
           'create_container': ['kind', 'fields'], 'label_readback': ['media_id'], 'ks': [], 'pstat': ['cid'],
           'do_publish': ['cid'], 'ig': ['slug', 'args'], 'med': ['xs']}


def helpers_ok(live=True):
    """Signature check of every helper the runbook uses, plus one live read of Instagram and the sheet.
    Returns {} when all is well, else {name: problem}; on any problem paste the four files again."""
    bad = {}
    for n, want in _EXPECT.items():
        fn = globals().get(n)
        if not callable(fn): bad[n] = 'missing'; continue
        got = list(inspect.signature(fn).parameters)
        if got != want: bad[n] = f'signature {got} != {want}'
    if live and not bad:
        try:
            if ig('INSTAGRAM_GET_USER_INFO', {'ig_user_id': 'me', 'fields': 'username'}).get('username') != 'meshkani.pro': bad['identity'] = 'not meshkani.pro'
        except Exception as e: bad['instagram'] = str(e)[:160]
        try: vals("'Automation Control'!A1:B1")
        except Exception as e: bad['sheet'] = str(e)[:160]
    return bad
