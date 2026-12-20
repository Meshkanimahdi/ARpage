#!/usr/bin/env python3
"""Concept gate: quality control BEFORE any production spend (user rule 2026-10-28).

Mahdi: «یه کاری کن قبل از تولید همه چیز کنترل کیفیت بشه مخصوصا هوک کاور و تیترش». The headline, the hook, the
cover and the motion plan are written as text in <dir>/concept.json and judged by the independent critic before
any image, voice, engine or render. Nothing is generated until this passes.

  python3 news-reel/concept_gate.py --dir work/story --kind reel --history motion_history.json lint
  (independent critic reads concept.json → <dir>/critic_concept.json {"scores":{…}, "paraphrase": "…", "notes":{…}})
  python3 news-reel/concept_gate.py --dir work/story --kind reel check     # exit 0 pass, 3 fix and repeat

concept.json (reel):
  {"story": {"summary", "source", "date", "field"},
   "headlines": [{"text"}, {"text"}, {"text"}], "chosen": 0,
   "first_line": "<spoken line 1, must contain the chosen headline>",
   "hook": {"frame0": "<real photo/video of what, how big>", "motion": "push-in|whip|slam|…",
            "overlay": "<on-screen line from frame 0 = chosen headline>", "card": "<optional number/result card>"},
   "cover": {"subject": "<real face/product/place>", "image": "real|generated", "pos": "(ignored: centred stack, §00.20)",
             "kicker": "", "sub": "", "logo": "<main subject only, or empty>"},
   "motion": {"prompt": "<catalog id>", "category": "", "scenes": [{"say": "", "layers": ["…", "…", "…", "…"]}]}}
  story.heat: hot | fresh (dated ai_anchor) | evergreen (only with story.backup or a `Mahdi` story.plan_row
  {date, slot, column, f, topic}; needs story.evergreen_source {url, date_checked}; RUNBOOK §4.A).
concept.json (post): story, headlines, chosen, "format": "<prompts|checklist|before/after|…>",
   "slides": ["<slide 1 hook>", "<slide 2 useful item>", …, "<last: save/send ask>"], "cover": {subject, image}.
"""
import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AI_WORDS = ('هوش مصنوعی', 'هوش‌مصنوعی')
BARS = {'reel': {'headline_clarity': 6, 'hook_plan': 6, 'cover_plan': 6, 'story_appeal': 6, 'motion_plan': 6, 'share_value': 6},
        'post': {'headline_clarity': 6, 'cover_plan': 6, 'story_appeal': 6, 'save_value': 6, 'share_value': 6}}


sys.path.insert(0, str(HERE))


def words(s):
    return len(re.sub(r'[*|]', ' ', s or '').split())


# Week Plan columns per kind (RUNBOOK "Week Plan rows marked `Mahdi` are binding"): B 09:00 carousel, C 12:00, D 21:00
PLAN_SLOTS = {'reel': {'C': '12:00', 'D': '21:00'}, 'post': {'B': '09:00'}}


def evergreen_basis(d, st, kind):
    """Why this concept may run as heat=evergreen (RUNBOOK §4.A, Mahdi 2026-12-20) -> (basis, fails).
    basis 'backup': story.backup (or the package story.json) is true, a backup reel is evergreen by definition.
    basis 'mahdi_row': story.plan_row copies a Week Plan row whose column F starts with `Mahdi`, for this slot."""
    pkg = {}
    try: pkg = json.loads((d / 'story.json').read_text()) if (d / 'story.json').exists() else {}
    except ValueError: pass
    if st.get('backup') or pkg.get('backup'): return 'backup', []
    pr = st.get('plan_row')
    if not pr: return None, []
    if not isinstance(pr, dict): return None, ['story.plan_row must be {date, slot, column, f, topic} copied from the Week Plan row']
    f = [f'story.plan_row.{k} missing' for k in ('date', 'slot', 'column', 'f', 'topic') if not pr.get(k)]
    if pr.get('f') and not str(pr['f']).strip().startswith('Mahdi'):
        f.append(f"story.plan_row.f «{str(pr['f'])[:40]}» does not start with Mahdi: only rows marked Mahdi are binding")
    col, slot = str(pr.get('column') or '').upper(), str(pr.get('slot') or '')
    if col and slot and PLAN_SLOTS[kind].get(col) != slot:
        f.append(f"story.plan_row column {col} / slot {slot} is not a {kind} slot of the Week Plan ({', '.join(f'{k} {v}' for k, v in PLAN_SLOTS[kind].items())})")
    days = {str(st.get(k) or '')[:10] for k in ('publish_at', 'date')} - {''}
    if pr.get('date') and str(pr['date'])[:10] not in days:
        f.append(f"story.plan_row.date {pr['date']} is not this reel's slot date ({' / '.join(sorted(days)) or 'story.date missing'})")
    return (None, f) if f else ('mahdi_row', [])


def lint(d, kind, hist_path):
    c = json.loads((d / 'concept.json').read_text())
    f = []
    hs = c.get('headlines') or []
    if len(hs) < 3: f.append('give 3 headline candidates')
    try: h = hs[c.get('chosen', 0)]['text']
    except Exception: h = ''; f.append('chosen headline missing')
    n = words(h)
    if not 4 <= n <= 7: f.append(f'headline has {n} words (4–7)')
    if any(w in h for w in AI_WORDS): f.append('no «هوش مصنوعی» on the cover (HEADLINES.md)')
    for k in ('summary', 'source', 'date', 'field'):
        if not (c.get('story') or {}).get(k): f.append(f'story.{k} missing')
    # page purpose (user rule 2026-11-18, RUNBOOK §00.0, replaces the 2026-11-01 "2 of 3 life reels" rule):
    # «قرار بود اطلاع‌رسانی اخبار هوش مصنوعی باشه، یعنی نقش هوش مصنوعی در زندگی انسان‌ها، ولی الان همش توصیه‌های
    # تکراری…». Every reel stands on a real, recent AI development; the life impact is the angle, never the topic.
    st = c.get('story') or {}
    an = st.get('ai_anchor') or {}
    mix = st.get('mix')
    if mix not in ('news', 'practice', 'story'): f.append('story.mix must be news | practice | story (RUNBOOK §00.0)')
    import datetime as _dt
    heat = st.get('heat')
    if heat == 'evergreen':
        # RUNBOOK §4.A + Week Plan rule (Mahdi 2026-12-20): a backup reel or a binding Mahdi row is evergreen. It stands
        # on a checked source instead of a dated news anchor: no anchor-age limit, no hot/fresh alternation.
        basis, bf = evergreen_basis(d, st, kind)
        f += bf
        if not basis and not bf:
            f.append('heat=evergreen is only for a backup reel (story.backup: true) or a Week Plan row marked Mahdi (story.plan_row {date, slot, column, f, topic}) — RUNBOOK §4.A')
        es = st.get('evergreen_source') or {}
        if not isinstance(es, dict) or not (es.get('url') and es.get('date_checked')):
            f.append('heat=evergreen needs story.evergreen_source {url, date_checked}: the primary source the facts were checked against, and when — RUNBOOK §4.A')
        else:
            if not re.match(r'https?://', str(es['url'])): f.append('story.evergreen_source.url must be a http(s) URL')
            try:
                gap = (_dt.date.fromisoformat(str(st.get('date', ''))[:10]) - _dt.date.fromisoformat(str(es['date_checked'])[:10])).days
                if gap < 0: f.append(f"story.evergreen_source.date_checked {es['date_checked']} is after story.date")
                elif gap > 14: f.append(f"story.evergreen_source.date_checked is {gap} days old (max 14): check the facts against the source again — RUNBOOK §4.A")
            except ValueError: f.append('story.evergreen_source.date_checked / story.date must be YYYY-MM-DD')
    else:
        miss = [k for k in ('what', 'who', 'date', 'url') if not an.get(k)]
        if miss: f.append(f'story.ai_anchor {miss} missing: name the real AI development this stands on (what happened, who, date, source URL) — RUNBOOK §00.0')
        try:
            age = (_dt.date.fromisoformat(str(st.get('date', ''))[:10]) - _dt.date.fromisoformat(str(an.get('date', ''))[:10])).days
            lim = 14 if mix in ('news', 'practice') else 30
            if age > lim: f.append(f'ai_anchor is {age} days old (max {lim} for mix={mix}): find a newer AI development')
        except ValueError:
            if an.get('date'): f.append('ai_anchor.date / story.date must be YYYY-MM-DD')
    # user rule 2026-11-25 (RUNBOOK §000): cover what everyone is talking about NOW, never repeat a story, teach fresh
    # things but not back to back. «تو داغ‌ترین خبرها رو اصلاً پوشش نمی‌دی… هیچ خبری نباید دوبار تکرار بشه مگر اینکه
    # آپدیت جدید ازش اومده باشه… آموزش موارد به‌روز، ولی نه پشت سر هم».
    _h = json.loads(Path(hist_path).read_text()) if hist_path and Path(hist_path).exists() else []
    th = str(st.get('theme') or '').strip().lower()
    if not th: f.append('story.theme missing: a short slug of the story family (e.g. ai-layoffs, gta6-launch) — §000 no-repeat rule')
    else:
        # 2026-12-16: same story under a new slug (openai-math-proof-claims / -update) — match the first 3 slug words
        _k = lambda t_: tuple(str(t_ or '').lower().split('-')[:3])
        rep = [x for x in _h[-45:] if str(x.get('theme') or '').lower() == th or (len(_k(th)) == 3 and _k(x.get('theme')) == _k(th))]
        if rep and not st.get('update'):
            f.append(f"theme «{th}» was already covered in {rep[-1].get('reel')}: no story twice unless there is a real update (then say what is new in story.update) — §000")
    # RUNBOOK V2.2 (2026-12-16): the same story by meaning, not by title. entities / event / claim against the last 45
    # reels and the day's other items; a match needs a sourced update or a written reason per matched reel.
    if kind == 'reel':
        for k_ in ('entities', 'event', 'claim'):
            if not st.get(k_): f.append(f'story.{k_} missing: canonical names in Latin, what happened (3-6 words), the main claim — RUNBOOK V2.2')
        if st.get('entities'):
            import dedupe as _dd
            today_items = [dict(x, reel=x.get('content_id') or x.get('reel') or 'today') for x in (c.get('today_items') or [])]
            res = _dd.assess(st, _h[-45:] + today_items, last=45 + len(today_items), today=c.get('date') or st.get('date'))
            why = st.get('not_a_repeat') or {}
            c['_repeat_check'] = {k_: res[k_] for k_ in ('verdict', 'strongest', 'update')}
            top = res['strongest'] or {}
            if res['verdict'] == 'repeat' and not why.get(top.get('reel')):
                f.append(f"same story as {top.get('reel')} ({top.get('why')}): give story.update {{previous_fact, new_fact, source}} with a new angle and cover, or story.not_a_repeat[\"{top.get('reel')}\"] = why it is a different story — RUNBOOK V2.2")
            elif res['verdict'] == 'review' and not why.get(top.get('reel')):
                f.append(f"possible repeat of {top.get('reel')} ({top.get('why')}): an editor decides before any paid production; record the decision in story.not_a_repeat[\"{top.get('reel')}\"] — RUNBOOK V3.1")
            elif res['verdict'] == 'update':
                rv = st.get('update_review') or {}
                if not (rv.get('angle') and rv.get('cover') and rv.get('by')):
                    f.append(f"update of {top.get('reel')}: record story.update_review {{angle, cover, by}} (how the angle and the cover differ from {top.get('reel')}) — RUNBOOK V3.1")
            upd = st.get('update') or {}
            upd_ok = isinstance(upd, dict) and all(upd.get(k_) for k_ in ('previous_fact', 'new_fact', 'source'))
            if st.get('update') and not upd_ok: f.append('story.update must be {previous_fact, new_fact, source} — RUNBOOK V2.2')
        if len(st.get('nearest') or []) < 3 and len(_h) >= 3:
            f.append('story.nearest missing: the 3 closest past reels, one line each on why this is not a repeat — RUNBOOK V2.2')
        # RUNBOOK V2.6: why this topic. Five candidates from the 72-hour scan, one selected, each with its reason.
        cands = c.get('candidates') or []
        if len(cands) < 5: f.append(f'{len(cands)} candidates recorded: list at least 5 from the 72-hour live scan (claim, evidence_url, event_date, source_date, why_iran, decision, reason) — RUNBOOK V2.6')
        for i_, cd in enumerate(cands):
            miss_ = [k_ for k_ in ('claim', 'evidence_url', 'event_date', 'source_date', 'why_iran', 'decision', 'reason') if not cd.get(k_)]
            if miss_: f.append(f'candidate {i_ + 1} missing {miss_}')
        if cands and sum(1 for cd in cands if cd.get('decision') == 'selected') != 1: f.append('exactly one candidate must have decision: selected')
    if heat not in ('hot', 'fresh', 'evergreen'): f.append('story.heat must be hot (everyone is talking about it now, anchor ≤ 3 days) or fresh (anchor ≤ 7 days) — §000; evergreen only for a backup reel or a Week Plan row marked Mahdi (§4.A)')
    try:
        _age = (_dt.date.fromisoformat(str(st.get('date', ''))[:10]) - _dt.date.fromisoformat(str(an.get('date', ''))[:10])).days
        if heat == 'hot' and _age > 3: f.append(f'heat=hot but the anchor is {_age} days old (max 3)')
        if heat == 'fresh' and _age > 7: f.append(f'heat=fresh but the anchor is {_age} days old (max 7)')
    except ValueError: pass
    if heat == 'hot' and len(st.get('trend_evidence') or []) < 2:
        f.append('heat=hot needs story.trend_evidence: at least 2 URLs from the live trend scan showing it is widely discussed in the last 72 h — §000')
    if kind == 'reel' and heat == 'fresh' and _h and _h[-1].get('heat') != 'hot':
        f.append('the previous reel was not a hot story: this one must be heat=hot (at most every second reel may be merely fresh) — §000')
    if kind == 'reel' and mix == 'practice' and _h and _h[-1].get('mix') == 'practice':
        f.append('two teaching (practice) reels in a row: the page must not turn into a tutorial page — §000')
    if not st.get('life_impact'): f.append('story.life_impact missing: what this AI development changes for the viewer (the angle, not the topic)')
    # household/safety advice drift (REEL-050…059: gas, heating, freezer food, antibiotics, scams, fake photos, blackouts)
    ADVICE = r'scam|fraud|phish|otp|verification code|voice clon|deepfake|fake (photo|shop|cure)|safety|readiness|emergenc|gas|heating|blackout|power cut|water shortage|food safety|freezer|antibiotic|medicine|health myth'
    blob = ' '.join(str(st.get(k, '')) for k in ('field', 'summary', 'life_impact')).lower()
    if kind == 'reel' and re.search(ADVICE, blob):
        hist_ = json.loads(Path(hist_path).read_text()) if hist_path and Path(hist_path).exists() else []
        recent = [x for x in hist_[-14:] if re.search(ADVICE, (str(x.get('field', '')) + ' ' + str(x.get('life', ''))).lower())]
        if recent: f.append(f'safety/scam/household-advice topic: at most 1 in 14 reels, last was {recent[-1].get("reel")} (RUNBOOK §00.0)')
        if mix != 'news': f.append('a safety/scam topic is allowed only as mix=news, built on a new AI development (a new scam technique, a new detection tool), never generic advice')
    # the mix: at least 4 of every 7 reels are mix=news
    if kind == 'reel' and mix and mix != 'news' and hist_path and Path(hist_path).exists():
        last6 = [x.get('mix') for x in json.loads(Path(hist_path).read_text())[-6:]]
        if len(last6) == 6 and last6.count('news') < 4: f.append(f'only {last6.count("news")} of the last 6 reels were AI news: this one must be mix=news (RUNBOOK §00.0)')
    cv = c.get('cover') or {}
    # user rule 2026-11-03 (RUNBOOK §00.20): no AI word or «از دید…» label anywhere on the cover, no repeated label
    cov_txt = ' '.join(str(cv.get(k) or '') for k in ('kicker', 'sub', 'twist', 'logo_label')) + ' ' + h
    if re.search(r'هوش[\s\u200c]*مصنوعی|از دید', cov_txt): f.append('cover uses «هوش مصنوعی» or an «از دید…» label (banned, RUNBOOK §00.20)')
    if re.search(r'[\U0001F300-\U0001FAFF]', cov_txt): f.append('no emoji on the cover (RUNBOOK §00.20)')
    if (c.get('series') or {}).get('name') and re.search(r'هوش[\s\u200c]*مصنوعی|از دید', c['series']['name']):
        f.append('series.name may not contain «هوش مصنوعی» or «از دید» (RUNBOOK §00.20)')
    if not cv.get('subject'): f.append('cover.subject missing (a real face, product or place)')
    if kind == 'reel' and not (hist_path and Path(hist_path).exists()):
        f.append('--history motion_history.json is required for a reel (the prompt-family, category, field and voice blocks need it)')
    hist = json.loads(Path(hist_path).read_text()) if hist_path and Path(hist_path).exists() else []
    if kind == 'reel':
        if h and h.replace('*', '').replace('|', ' ').split()[0] not in (c.get('first_line') or ''):
            f.append('first_line must speak the chosen headline')
        hk = c.get('hook') or {}
        for k in ('frame0', 'motion', 'overlay'):
            if not hk.get(k): f.append(f'hook.{k} missing')
        if hk.get('overlay') and words(hk['overlay']) > 7: f.append('hook.overlay over 7 words')
        # 2026-11-03 (RUNBOOK §00.20): all cover text in one centred stack; position no longer varies or is checked
        m = c.get('motion') or {}
        # user rule 2026-12-11 (RUNBOOK §00.25): the editor chooses the look. visual_mode = motion (code-drawn motion
        # graphics) | image (bespoke generated scene images, one per beat, animated) | mix
        vm = (c.get('visual_mode') or '').lower()
        if vm not in ('motion', 'image', 'mix'): f.append('visual_mode missing: motion | image | mix (RUNBOOK §00.25)')
        # user rule 2026-12-16 (RUNBOOK §0000): looks that got no views are blocked for a while (news-reel/blocked_looks.json)
        try:
            import datetime as _dt
            _bl = json.loads((HERE / 'blocked_looks.json').read_text()).get('blocked', [])
            _today = _dt.date.today().isoformat()
            _mine = {f'visual_mode:{vm}', f"category:{(m.get('category') or '').upper()}", f"prompt:{(m.get('prompt') or '').split('-')[0]}"}
            for _b in _bl:
                if _b.get('key') in _mine and _today <= str(_b.get('until', '')):
                    f.append(f"{_b['key']} is blocked until {_b['until']} ({_b.get('reason', '')[:90]}…): pick another look — RUNBOOK §0000")
        except FileNotFoundError:
            pass
        cvb = (c.get('cover') or {})
        if (cvb.get('bg_kind') or '') not in ('photo', 'photoreal'):
            f.append('cover.bg_kind must be photo (a real photo of the subject) or photoreal (a photoreal panel of a person or scene): the house cover is the Buffett template — RUNBOOK §0000')
        if vm in ('image', 'mix'):
            ip = c.get('image_plan') or {}
            bds = ip.get('boards') or []
            if not bds: f.append('image_plan.boards missing: list the frames (kind board = 12 panels, board4 = 4 full-res panels) and the shot each panel serves (RUNBOOK §00.25)')
            if len(bds) > 3: f.append(f'{len(bds)} image frames planned: put the pictures in as few frames as possible (max 3, RUNBOOK §00.25)')
            if (ip.get('model') or 'bytedance-seed/seedream-5-5') != 'bytedance-seed/seedream-5-5' and not ip.get('model_reason'):
                f.append('image_plan.model is not Seedream 5.5: give image_plan.model_reason (RUNBOOK §00.25)')
        pid = (m.get('prompt') or '').split('-')[0]
        # RUNBOOK §P (2026-12-18): an image film runs on the shared engine photo_story.html; no engine is built per reel
        std = vm in ('image', 'mix') and (m.get('prompt') or '') == 'photo-story'
        if std:
            if not m.get('category'): f.append('motion.category missing: the story shape (REPORT, TEST, EXPLAIN, MYTH, HOWTO, PROFILE)')
            elif hist and m.get('category') == hist[-1].get('category'): f.append(f"story shape {m.get('category')} repeats the previous reel")
            if not c.get('acc'): f.append('acc missing: the accent colour of this film')
            elif hist and str(c.get('acc')).lower() == str(hist[-1].get('acc') or hist[-1].get('cover_accent') or '').lower(): f.append(f"accent {c.get('acc')} repeats the previous reel")
        elif not pid: f.append('motion.prompt missing')
        else:
            fam = json.loads((HERE / 'pm' / 'families.json').read_text())['family']
            mine = fam.get(pid, pid)
            used = [fam.get(x.get('prompt', '').split('-')[0], x.get('prompt', '').split('-')[0]) for x in hist[-14:]]
            if mine in used: f.append(f'motion prompt {pid} (family {mine}) was used in the last 14 reels')
            # user rule 2026-11-18 (RUNBOOK §00.24): plate-led looks (hand-made, story, editorial) at most 1 reel in 4;
            # and 1 reel in 4 runs on a newly built engine from an unused catalog prompt, until 40 engines exist
            PLATE = ('HAND', 'STORY', 'EDIT')
            if vm == 'motion' and (m.get('category') or '').upper() in PLATE and any((x.get('category') or '').upper() in PLATE for x in hist[-3:]):
                f.append(f"motion.category {m.get('category')} is a picture-led look and one was used in the last 3 reels: pick a data/UI/type/3D/explainer prompt")
            built = len([x for x in (HERE / 'pm').glob('[0-9]*.html') if 'cover-bg' not in x.name])
            if built < 40 and len(hist) >= 3 and not m.get('engine_new') and not any(x.get('engine_new') for x in hist[-3:]):
                f.append(f'only {built} of 85 motion prompts have an engine and the last 3 reels reused old ones: this reel builds a NEW engine from an unused prompt (motion.engine_new: true) — RUNBOOK §00.24')
            leads = [str(sc_.get('lead', '')).lower() for sc_ in (m.get('scenes') or [])]
            if leads and any(not l for l in leads): f.append('every motion scene needs `lead`: data | chart | ui | type | 3d | diagram | image | photo')
            if vm == 'motion' and leads and leads.count('photo') > (int(len(leads) * .6) if st.get('heat') == 'hot' and m.get('real_footage') else max(1, len(leads) // 4)): f.append(f"{leads.count('photo')} of {len(leads)} scenes are photo-led (max a quarter in visual_mode motion; or plan visual_mode image/mix, RUNBOOK §00.25): redesign them as data, chart, UI or type scenes")
            # user rule 2026-11-25 (RUNBOOK §000.6): real pictures are welcome, a slideshow is not. «استفاده از تصاویر
            # واقعی خوبه اما به شرطی که با ادیت‌های موشن‌گرافی خوب همراه باشه، نه فقط با یه ساند افکت ساده و اسلاید شدن»
            if m.get('real_footage'):
                TREAT = ('cutout', 'parallax', 'tracked', 'callout', 'mask', 'kinetic', 'data', 'chart', 'counter', 'ui', 'split', 'annotation', 'morph', '3d', 'compare', 'zoom-to-detail', 'outline', 'timeline')
                scs = m.get('scenes') or []
                for i, sc_ in enumerate(scs):
                    if str(sc_.get('lead', '')).lower() != 'photo': continue
                    tr = [str(t_).lower() for t_ in (sc_.get('treatment') or [])]
                    good = {k for k in TREAT for t_ in tr if k in t_}
                    if len(good) < 2: f.append(f"scene {i + 1} shows a real picture without a motion-graphics treatment: give `treatment` with at least 2 of {', '.join(TREAT[:10])}… (a push-in, slide or zoom alone is a slideshow) — §000.6")
                run = 0
                for sc_ in scs:
                    run = run + 1 if str(sc_.get('lead', '')).lower() == 'photo' else 0
                    if run > 2: f.append('more than 2 picture-led scenes in a row: put a data, chart, UI or type scene between them — §000.6'); break
            if hist and (m.get('category') or '') == hist[-1].get('category'): f.append(f"motion.category {m.get('category')} repeats the previous reel")
        sc = m.get('scenes') or []
        if len(sc) < 6: f.append('plan at least 6 scenes')
        # a generated-image scene needs 3 layers (the moving picture, the synced kinetic words, one overlay); a drawn scene 4
        thin = [i + 1 for i, s in enumerate(sc) if len(s.get('layers') or []) < (3 if str(s.get('lead', '')).lower() in ('image', 'photo') and kind == 'reel' and (c.get('visual_mode') or '') in ('image', 'mix') else 4)]
        if thin: f.append(f'scenes {thin} have too few animated layers (drawn scene 4, generated-image scene 3: RUNBOOK §4.0 rule 2b, §00.25)')
        # character casting (RUNBOOK §00.21, 2026-11-03): who speaks or is shown, with gender and age
        cast = c.get('cast') or {}
        if not cast: f.append('cast missing: list every character who speaks or is shown (gender, age, role, voice) — RUNBOOK §00.21')
        for nm, cc in cast.items():
            miss = [k for k in ('gender', 'age', 'role') if not cc.get(k)]
            if miss: f.append(f'cast «{nm}» missing {miss}')
        # the narrator rules of the final gate, asked here before any voice is paid for (2026-12-18)
        nar = cast.get('narrator') or {}
        if nar.get('voice') and hist and nar['voice'] == hist[-1].get('voice'): f.append(f"narrator voice {nar['voice']} narrated the previous reel ({hist[-1].get('reel')}): pick another from audio_library.json")
        if nar.get('gender') and hist and hist[-1].get('voice_gender') == nar['gender']: f.append(f"narrator is {nar['gender']} like the previous reel ({hist[-1].get('reel')}): alternate the narrator gender (RUNBOOK §00.22)")
        # series decision cliffhanger (RUNBOOK §00.11a, 2026-11-03): every part but the last ends on a two-option vote
        se = c.get('series')
        if se:
            for k in ('name', 'part', 'of'):
                if not se.get(k): f.append(f'series.{k} missing')
            if se.get('part') and se.get('of') and se['part'] < se['of']:
                ch = se.get('choice') or {}
                if not ch.get('question') or len(ch.get('options') or []) != 2:
                    f.append('series.choice needs a question and exactly 2 options (decision cliffhanger, RUNBOOK §00.11a)')
                if not ch.get('ai_pick'): f.append('series.choice.ai_pick missing: what the AI recommends and why')
            # one week between parts (RUNBOOK §00.11b, 2026-11-04)
            if se.get('part', 1) > 1 and se.get('name'):
                import datetime as _dt
                prev = [x for x in hist if x.get('series') == se['name'] and x.get('series_part') == se['part'] - 1]
                d0 = (c.get('story') or {}).get('date', '')
                if prev and d0:
                    try:
                        gap = (_dt.date.fromisoformat(d0[:10]) - _dt.date.fromisoformat(prev[-1]['date'][:10])).days
                        if gap < 7: f.append(f"series part {se['part']} is {gap} days after part {se['part'] - 1}: wait 7 days, same weekday and slot (RUNBOOK §00.11b)")
                    except ValueError: pass
            if se.get('part', 1) > 1 and not se.get('vote'):
                f.append('series.vote missing: the real comment count of the previous part ({"1": n, "2": n}), RUNBOOK §00.11a')
        if hist and (c.get('story') or {}).get('field') in [x.get('field') for x in hist[-4:]]:
            f.append('story.field repeats one of the last 4 reels')
    else:
        st = c.get('story') or {}
        if st.get('entities'):
            import dedupe as _dd
            res = _dd.assess(st, _h[-45:], today=c.get('date') or st.get('date'))
            c['_repeat_check'] = {k_: res[k_] for k_ in ('verdict', 'strongest', 'update')}
            top = res['strongest'] or {}
            if res['verdict'] in ('repeat', 'review') and not (st.get('not_a_repeat') or {}).get(top.get('reel')):
                f.append(f"{'same story as' if res['verdict'] == 'repeat' else 'possible repeat of'} {top.get('reel')} ({top.get('why')}): an editor decides before any paid production — RUNBOOK V3.1")
        sl = c.get('slides') or []
        if not c.get('format'): f.append('format missing (prompts, checklist, before/after, how-to, tools…)')
        if len(sl) < 5: f.append('plan the slides (at least 5)')
        elif not re.search(r'ذخیره|بفرست|سیو', sl[-1]): f.append('last slide must ask for the save or the send')
    out = {'lint_pass': not f, 'lint_fails': f, 'repeat_check': c.get('_repeat_check')}
    (d / 'concept_gate.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out, ensure_ascii=False))
    return not f


def check(d, kind):
    g = json.loads((d / 'concept_gate.json').read_text()) if (d / 'concept_gate.json').exists() else {}
    if not g.get('lint_pass'): sys.exit('run lint first and fix its fails')
    p = d / 'critic_concept.json'
    if not p.exists(): sys.exit('no critic_concept.json: give concept.json to the independent critic')
    cr = json.loads(p.read_text()); sc = cr.get('scores', {})
    low = {k: sc.get(k) for k, bar in BARS[kind].items() if (sc.get(k) or 0) < bar}
    if not (cr.get('paraphrase') or '').strip(): low['paraphrase'] = 'missing'
    g.update({'pass': not low, 'scores': sc, 'low': low, 'rounds': g.get('rounds', 0) + 1})
    (d / 'concept_gate.json').write_text(json.dumps(g, ensure_ascii=False, indent=1))
    print(json.dumps(g, ensure_ascii=False))
    sys.exit(0 if not low else 3)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True); ap.add_argument('--kind', choices=['reel', 'post'], default='reel')
    ap.add_argument('--history'); ap.add_argument('cmd', choices=['lint', 'check'])
    a = ap.parse_args(); d = Path(a.dir)
    if a.cmd == 'lint': sys.exit(0 if lint(d, a.kind, a.history) else 3)
    check(d, a.kind)
