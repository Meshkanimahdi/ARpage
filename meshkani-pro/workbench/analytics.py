# Analytics + Performance-tab helpers for the Composio workbench (RUNBOOK §6 and §5.x).
# Load AFTER drive_bridge.py (needs _BACKEND, _data, read_text, write_text) in one workbench call:
#   exec(<this file>); then  perf_refresh(label, extra_stories)  or  daily_measure()
# Saved in the repo 2026-11-03 because a sandbox restart lost the in-memory versions.
import json, time, statistics, calendar, datetime as dt, requests
from concurrent.futures import ThreadPoolExecutor

SHEET_ID = "1V6PkoiYAprKCEvsfT1ThGkKTouldAVWG7SoM1Ejrfyo"
ACC = "instagram_beath-billow"
IG_USER_ID = "17841471767180096"
FOLLOWERS_FILE = "1hIW9CVHtBI5WlvgSyeMmTmcHalO77P_j"
INSIGHTS_FILE = "1J2dBDhtfdyQrc2ey_i75IGlEcTEJTQcZ"
SLOTS = "1jQHn346k1fcbGRKktMSH0NrCh_HsR54x"
LOCKS = "15mTVnfp8b6qCXHGfJNhyDiZyqiFLMBMI"
_BASE = f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}"
RM = 'views,reach,likes,comments,shares,saved,total_interactions,ig_reels_avg_watch_time,ig_reels_video_view_total_time'
CM = 'views,reach,likes,comments,shares,saved,total_interactions'
SM = 'views,reach,replies,shares,navigation,follows,profile_visits,total_interactions'


def _sx(method, endpoint, body=None, params=None):
    p = [{"name": k, "value": str(v), "type": "query"} for k, v in (params or {}).items()]
    payload = {"toolkit_slug": "googlesheets", "endpoint": endpoint, "method": method}
    if p: payload["parameters"] = p
    if body is not None: payload["body"] = body
    for attempt in range(6):
        r = requests.post(_BACKEND + "/api/v3/tool_router/internal/proxy_execute", json=payload,
                          headers={"Content-Type": "application/json"}, timeout=120)
        r.raise_for_status(); d = r.json(); st = d.get("status") or 200
        if st == 429: time.sleep(6 * (attempt + 1)); continue
        if st >= 400: raise RuntimeError(f"Sheets API {st}: {str(d.get('data'))[:300]}")
        return d
    raise RuntimeError("Sheets API: rate limited")


def vals(rng):
    from urllib.parse import quote
    return _data(_sx("GET", f"{_BASE}/values/{quote(rng)}")).get("values", [])


def put(rng, rows):
    from urllib.parse import quote
    rows = [[("" if c is None else c) for c in r] for r in rows]
    return _sx("PUT", f"{_BASE}/values/{quote(rng)}", params={"valueInputOption": "RAW"}, body={"values": rows})


def append_row(tab, row):
    n = len(vals(f"'{tab}'!A1:A3000")) + 1
    put(f"'{tab}'!A{n}", [row]); return n


def tnow():
    return (dt.datetime.utcnow() + dt.timedelta(hours=3, minutes=30)).strftime('%Y-%m-%d %H:%M:%S')


def teh(ts):
    t = dt.datetime.strptime(ts[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=dt.timezone.utc)
    return t, (t + dt.timedelta(hours=3, minutes=30)).strftime('%Y-%m-%dT%H:%M')


def f(v):
    try: return float(v)
    except Exception: return 0.0


def med(xs):
    v = [a for a in xs if a > 0]; return statistics.median(v) if v else 1


def per1k(a, b):
    try: return round(float(a) / float(b) * 1000, 1) if b else ''
    except Exception: return ''


def _ins(mid, metrics):
    res, err = run_composio_tool('INSTAGRAM_GET_IG_MEDIA_INSIGHTS', {'ig_media_id': mid, 'metric': metrics}, account=ACC)
    if err: return None
    return {it['name']: (it.get('values', [{}])[0].get('value') if it.get('values') else (it.get('total_value') or {}).get('value'))
            for it in (res.get('data') or {}).get('data', [])}


def ins_of(m):
    mt = RM if m.get('media_product_type') == 'REELS' else CM
    return _ins(m['id'], mt) or _ins(m['id'], 'reach,likes,comments,shares,saved') or {'_err': 1}


def list_media(days=30):
    cut = (dt.datetime.utcnow() - dt.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%S'); out, after = [], None
    while True:
        a = {'ig_user_id': 'me', 'fields': 'id,media_type,media_product_type,timestamp,permalink,caption,like_count,comments_count', 'limit': 50}
        if after: a['after'] = after
        res, err = run_composio_tool('INSTAGRAM_GET_IG_USER_MEDIA', a, account=ACC)
        if err: break
        d = res['data']; items = d.get('data', []); out += items
        after = (d.get('paging') or {}).get('cursors', {}).get('after')
        if not items or not after or items[-1]['timestamp'][:19] < cut or not (d.get('paging') or {}).get('next'): break
    return [m for m in out if m['timestamp'][:19] >= cut]


def slot_index():
    """media id -> (content_id, duration) and the stories of the last 24 h, from the slot files."""
    with ThreadPoolExecutor(8) as ex:
        sl = [x for x in children(SLOTS) if x['name'].endswith('.json')]
        docs = list(ex.map(lambda x: (lambda t: json.loads(t) if t else None)(read_text(x['id'])), sl))
    cid, dur, sto = {}, {}, []
    lim = (dt.datetime.utcnow() - dt.timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%S')
    for d in docs:
        if not d: continue
        r = d.get('reel') or {}
        if r.get('media_id'): cid[str(r['media_id'])] = d.get('content_id'); dur[str(r['media_id'])] = (d.get('video') or {}).get('duration')
        tr = d.get('trial') or {}
        if tr.get('media_id'): cid[str(tr['media_id'])] = f"{d.get('content_id')}-TRIAL"; dur[str(tr['media_id'])] = (d.get('video') or {}).get('duration')
        p = d.get('post') or {}
        if isinstance(p, dict) and p.get('media_id'): cid[str(p['media_id'])] = d.get('content_id')
        cands = ([d['story']] if isinstance(d.get('story'), dict) else []) + [x for x in (d.get('stories') or []) if isinstance(x, dict)]
        for s in cands:
            if s.get('media_id') and (s.get('published_at') or '') >= lim:
                sto.append((d.get('content_id'), s['media_id'], s['published_at'], s.get('permalink'), s.get('duration')))
    return cid, dur, sto


def media_type_of(m, cid=''):
    """reel, trial, carousel or the raw type; a trial reel is never counted with the reels."""
    if str(cid or '').endswith('-TRIAL'): return 'trial'
    if m.get('media_product_type') == 'REELS': return 'reel'
    return 'carousel' if m.get('media_type') == 'CAROUSEL_ALBUM' else (m.get('media_type') or '').lower()


def with_trials(media, CID, days):
    """Add the trial reels of the slot files that the media list does not show."""
    have = {str(m['id']) for m in media}; miss = [i for i, c in CID.items() if str(c).endswith('-TRIAL') and i not in have]
    cut = (dt.datetime.utcnow() - dt.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%S'); out = list(media)
    for i in miss:
        g, e = run_composio_tool('INSTAGRAM_GET_IG_MEDIA', {'ig_media_id': i, 'fields': 'id,media_type,media_product_type,timestamp,permalink,caption,like_count,comments_count'}, account=ACC)
        m = (g or {}).get('data') or {}
        if not e and m.get('timestamp') and m['timestamp'][:19] >= cut: out.append(m)
    return out


def followers():
    res, err = run_composio_tool('INSTAGRAM_GET_USER_INFO', {'ig_user_id': 'me', 'fields': 'followers_count'}, account=ACC)
    return res['data']['followers_count']


def perf_refresh(label, extra_stories=()):
    """Rewrite the whole Performance tab (RUNBOOK §5.x). Returns (rows, followers, rows_list)."""
    now = dt.datetime.now(dt.timezone.utc)
    CID, DUR, STO = slot_index()
    media = with_trials(list_media(30), CID, 30)
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(ins_of, media))
    MI = {m['id']: x for m, x in zip(media, res)}
    seen = set(); STO = [t for t in list(STO) + list(extra_stories) if not (t[1] in seen or seen.add(t[1]))]
    SI = {t[1]: (_ins(t[1], SM) or {}) for t in STO}
    P = vals("'Performance'!A1:AA400"); old = {x[0]: x + [''] * (27 - len(x)) for x in P[1:]}
    fc = followers(); rows = []
    for m in media:
        x = MI[m['id']]; t, tt = teh(m['timestamp']); o = old.get(m['id'])
        typ = media_type_of(m, CID.get(str(m['id'])))
        aw = (x.get('ig_reels_avg_watch_time') or 0) / 1000 if typ in ('reel', 'trial') else None
        du = DUR.get(m['id']) or (f(o[21]) / f(o[22]) * 100 if o and f(o[21]) and f(o[22]) else None)
        ret = round(aw / du * 100, 1) if aw and du else (o[22] if o else '')
        meta_ = o[5:13] if o else [''] * 7 + [(m.get('caption') or '').split('\n')[0][:120]]
        rows.append(dict(id=m['id'], cid=(o[1] if o and o[1] else CID.get(m['id'], 'manual')), type=typ, pub=tt, t=t, link=m.get('permalink'), meta=meta_,
                         age=round((now - t).total_seconds() / 3600, 1), views=x.get('views') or 0, reach=x.get('reach') or 0, likes=x.get('likes') or 0,
                         comments=x.get('comments') or 0, shares=x.get('shares') or 0, saves=x.get('saved') or 0, inter=x.get('total_interactions') or 0,
                         aw=round(aw, 1) if aw else '', ret=ret, fp=(o[23] if o else '')))
    for c, mid, pa, pl, du in STO:
        s = SI.get(mid, {}); t, tt = teh(pa)
        rows.append(dict(id=mid, cid=c, type='story', pub=tt, t=t, link=pl, meta=[''] * 7 + [f'Story of {c}'], age=round((now - t).total_seconds() / 3600, 1),
                         views=s.get('views', 0), reach=s.get('reach', 0), likes='', comments=s.get('replies', 0), shares=s.get('shares', 0), saves='',
                         inter=s.get('total_interactions', 0), aw='', ret='', fp=f"{s.get('follows', 0)}/{s.get('profile_visits', 0)}", nav=s.get('navigation', 0)))
    cut = now - dt.timedelta(days=14)
    for typ in ['reel', 'carousel', 'story']:
        R = [q for q in rows if q['type'] == typ]; W = [q for q in R if q['t'] >= cut] or R
        if not R: continue
        if typ == 'reel':
            mr = med([f(q['ret']) for q in W]); mre = med([q['reach'] for q in W]); mss = med([(q['shares'] + q['saves']) / max(q['reach'], 1) for q in W])
            for q in R: q['score'] = round(50 * (0.35 * min(f(q['ret']) / mr, 3) + 0.25 * min(q['reach'] / mre, 3) + 0.25 * min(((q['shares'] + q['saves']) / max(q['reach'], 1)) / mss, 3) + 0.15), 1)
        elif typ == 'carousel':
            mre = med([q['reach'] for q in W]); mss = med([(q['shares'] + q['saves']) / max(q['reach'], 1) for q in W]); mlc = med([q['likes'] + q['comments'] for q in W])
            for q in R: q['score'] = round(50 * (0.4 * min(q['reach'] / mre, 3) + 0.4 * min(((q['shares'] + q['saves']) / max(q['reach'], 1)) / mss, 3) + 0.2 * min((q['likes'] + q['comments']) / mlc, 3)), 1)
        else:
            for q in R: q['score'] = round(100 * (0.5 * min(q['reach'] / max(fc, 1) * 20, 1) + 0.3 * (1 - min(q.get('nav', 0) / max(q['views'], 1), 1)) + 0.2 * min((f(q['comments']) + q['shares']) / 3, 1)), 1)
    for q in rows: q.setdefault('score', '')
    rows.sort(key=lambda q: q['t'], reverse=True)
    out = [P[0][:27]]; sn = set()
    for q in rows:
        sn.add(q['id'])
        out.append([q['id'], q['cid'], q['type'], q['pub'], q['link']] + list(q['meta']) + [q['age'], q['views'], q['reach'], q['likes'], q['comments'], q['shares'],
                   q['saves'], q['inter'], q['aw'], q['ret'], q['fp'], q['score'], per1k(q['shares'], q['reach']), per1k(q['saves'], q['reach']) if q['saves'] != '' else ''])
    for k, o in old.items():
        if k not in sn: out.append(o[:27])
    out = [[('' if c is None else c) for c in r] for r in out]
    _sx("POST", f"{_BASE}/values/'Performance'!A1:AA500:clear", body={})
    _sx("PUT", f"{_BASE}/values/'Performance'!A1", params={"valueInputOption": "RAW"}, body={"values": out})
    nT = (now + dt.timedelta(hours=3, minutes=30)).strftime('%Y-%m-%d %H:%M')
    _sx("PUT", f"{_BASE}/values/'Performance'!AC1", params={"valueInputOption": "RAW"}, body={"values": [["Last refreshed (Tehran)"], [nT + f" ({label})"]]})
    fj = json.loads(read_text(FOLLOWERS_FILE)); fj.setdefault('snapshots', []).append({'at': nT, 'followers': fc, 'after': label})
    write_text(FOLLOWERS_FILE, json.dumps(fj, ensure_ascii=False, indent=1))
    return len(out) - 1, fc, rows


def account_day(day_utc_start):
    """Account insights for one Tehran day; day_utc_start = (y,m,d,20,30,0) of the previous UTC day."""
    since = calendar.timegm(day_utc_start); until = since + 86400
    res, err = run_composio_tool('INSTAGRAM_GET_USER_INSIGHTS', {'ig_user_id': 'me', 'metric': ['reach', 'views', 'accounts_engaged', 'total_interactions', 'profile_views'],
                                 'period': 'day', 'metric_type': 'total_value', 'since': since, 'until': until}, account=ACC)
    if err: return {}
    return {it['name']: (it.get('total_value') or {}).get('value') for it in res['data'].get('data', [])}


# ---- 24 / 48 / 72 hour observations (RUNBOOK V2.4, 2026-12-16) ------------------------------------------------------
WIN_TAB = 'Windows'
WIN_HEAD = ['Day', 'Content ID', 'Slot Tehran', 'Media ID (prefix IG-)', 'Window h', 'Actual age h', 'Views', 'Reach', 'Nonfollower reach',
            'Avg watch s', 'Duration s', 'Shares', 'Saves', 'AI readback', 'Cover evidence', 'Run ID', 'Critic run ID', 'Notes',
            'Skip rate %', 'Type', 'Collected (Tehran)']


def _win_tab():
    meta = _data(_sx("GET", _BASE, params={'fields': 'sheets.properties.title'}))
    if WIN_TAB not in [s['properties']['title'] for s in meta.get('sheets', [])]:
        _sx("POST", _BASE + ":batchUpdate", body={'requests': [{'addSheet': {'properties': {'title': WIN_TAB}}}]})
    if not vals(f"'{WIN_TAB}'!A1:U1"): put(f"'{WIN_TAB}'!A1", [WIN_HEAD])


def record_windows(run_id='', tol=2.0, days=4):
    """Append one row per item and window (24, 48, 72 h) when the item's real age is within `tol` hours of the window
    and that (media, window) is not recorded yet. A window that was missed is never filled in later. Per-item
    non-follower reach is not in the API (NA); null stays empty, never 0. Returns the rows added."""
    _win_tab()
    have = {(r[3], str(r[4])) for r in vals(f"'{WIN_TAB}'!A2:E5000") if len(r) >= 5}
    CID, DUR, _ = slot_index(); now = dt.datetime.now(dt.timezone.utc); add = []
    for m in with_trials(list_media(days), CID, days):
        t0, teh_s = teh(m['timestamp']); age = (now - t0).total_seconds() / 3600
        w = next((x for x in (24, 48, 72) if abs(age - x) <= tol), None)
        mid = 'IG-' + str(m['id'])
        if not w or (mid, str(w)) in have: continue
        reel = m.get('media_product_type') == 'REELS'
        ins = _ins(m['id'], (RM + ',reels_skip_rate') if reel else CM) or _ins(m['id'], RM if reel else CM) or {}
        g, e = run_composio_tool('INSTAGRAM_GET_IG_MEDIA', {'ig_media_id': m['id'], 'fields': 'id,is_ai_generated'}, account=ACC)
        ai = ((g or {}).get('data') or {}).get('is_ai_generated') if not e else None
        num = lambda k: ins.get(k) if ins.get(k) is not None else ''
        aw = ins.get('ig_reels_avg_watch_time')
        add.append([teh_s[:10], CID.get(str(m['id']), 'manual'), teh_s[11:16], mid, w, round(age, 2), num('views'), num('reach'), 'NA',
                    (round(aw / 1000, 2) if aw is not None else ''), (DUR.get(str(m['id'])) or ''), num('shares'), num('saved'),
                    ('' if ai is None else str(bool(ai)).lower()), '', run_id, '', '', num('reels_skip_rate'),
                    media_type_of(m, CID.get(str(m['id']))) if reel else 'carousel', tnow()])
    if add:
        now_rows = vals(f"'{WIN_TAB}'!A1:E5000")
        seen = {(r[3], str(r[4])) for r in now_rows[1:] if len(r) >= 5}
        add = [r for r in add if (r[3], str(r[4])) not in seen]
    if add:
        put(f"'{WIN_TAB}'!A{len(now_rows) + 1}", add)
    return add


def windows_json():
    """The Windows tab as the list look_guard.py reads (--windows)."""
    out = []
    for r in vals(f"'{WIN_TAB}'!A2:U5000"):
        r = r + [''] * (21 - len(r))
        if r[19] != 'reel' or r[6] == '': continue
        out.append({'content_id': r[1], 'media_id': r[3], 'window_h': r[4], 'age_h': r[5], 'views': r[6], 'reach': r[7], 'avg_watch_s': r[9], 'duration_s': r[10], 'skip_rate': r[18]})
    return out


# ---- analytic memory (RUNBOOK V3.3, 2026-12-17) ----------------------------------------------------------------------
def memory_items(days=30):
    """Feed items in the shape memory_guard.build() reads: one per media id, latest values, an unknown value stays None."""
    now = dt.datetime.now(dt.timezone.utc); CID, DUR, _ = slot_index(); media = with_trials(list_media(days), CID, days)
    known = {x[0]: x[1] for x in vals("'Performance'!A2:B400") if len(x) > 1 and x[1]}
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(ins_of, media))
    out = []
    for m, x in zip(media, res):
        t, tt = teh(m['timestamp']); mid = str(m['id']); aw = x.get('ig_reels_avg_watch_time')
        typ = media_type_of(m, CID.get(mid))
        out.append({'media_id': mid, 'content_id': CID.get(mid) or known.get(mid) or '', 'type': typ, 'published_tehran': tt,
                    'age_h': round((now - t).total_seconds() / 3600, 1), 'views': x.get('views'), 'reach': x.get('reach'), 'shares': x.get('shares'),
                    'saves': x.get('saved'), 'avg_watch_s': (aw / 1000 if aw is not None else None), 'duration_s': DUR.get(mid)})
    return out


def memory_windows():
    out = []
    for r in vals(f"'{WIN_TAB}'!A2:U5000"):
        r = r + [''] * (21 - len(r))
        out.append({'content_id': r[1], 'media_id': r[3], 'window_h': r[4], 'age_h': r[5], 'views': r[6], 'reach': r[7], 'shares': r[11], 'saves': r[12],
                    'skip_rate': r[18], 'run_id': r[15], 'type': r[19]})
    return out


def refresh_memory(mg, history, recs, consumed=(), account_days_utc=(), daily=None, workdir='/tmp', good_file=None):
    """Rebuild insights.json with memory_guard (mg = its namespace) and replace the Drive file only when the staged view validates
    and reads back identically. Blocks of the old format move to audit_history unchanged; blocks added to a schema 3 file by other runs (pivot) stay. Returns the status."""
    import os
    now = dt.datetime.now(dt.timezone.utc); items = memory_items()
    doc = mg['build'](items, memory_windows(), history, recs, now, account_days_utc, consumed)
    old_text = read_text(INSIGHTS_FILE)
    try: old = json.loads(old_text)
    except ValueError: old = {}
    same = old.get('schema') == doc['schema']
    audit = dict(old.get('audit_history') or {}) if same else dict(old)
    if daily: audit.update(daily)
    if same: doc.update({k: v for k, v in old.items() if k not in doc})
    doc['audit_history'] = audit
    staged, live, good = (os.path.join(workdir, n) for n in ('insights.staged.json', 'insights.json', 'insights.good.json'))
    open(staged, 'w').write(json.dumps(doc, ensure_ascii=False, indent=1)); open(live, 'w').write(old_text)
    ok, why = mg['commit'](staged, live, good, items, now)
    out = {'recommendations_available': ok, 'reasons': why, 'measured_at': doc['measured_at'], 'newest': doc['inventory'], 'drive_updated': False}
    if not ok: return out
    if good_file and mg['validate'](old, items, now)[0]: write_text(good_file, old_text)
    write_text(INSIGHTS_FILE, open(live).read())
    try: back = json.loads(read_text(INSIGHTS_FILE))
    except ValueError: back = None
    out['drive_updated'] = back == json.loads(open(live).read())
    if not out['drive_updated']: out.update(recommendations_available=False, reasons=['the Drive copy read back differs from the validated view'])
    return out
