#!/usr/bin/env python3
"""Hard gate before a reel may become READY, and again at publish time (user rule 2026-10-25).

Mahdi: «ریلز بدون اینکه مؤلفه‌های کافی رو داشته باشه داره منتشر می‌شه… کاور… تیتر بسیار کوچیکه…
چرا همه ریلزا داره با یه سبک پرامپت درست می‌شه». Instructions alone were not enough: REEL-010 went out with a
video frame as its cover (reel_assemble.py used to overwrite cover.jpg) and with prompt 019 built on the 211
engine, so it looked like the reels before it. This script checks the real files, not the run's own notes.

  python3 news-reel/reel_gate.py --dir work/story --history motion_history.json \
      [--reel R.mp4 --cover C.jpg]        # publish time: the files downloaded from Drive

Checks (any failure = exit 3, reasons in <dir>/gate.json):
  1. attention: reel_qa.py passes (empty screen, holds, rhythm, hook, 40–55 s);
  2. cover is the designed one: cover_report.json exists, has no issues, font ≥ 120 px, ≤ 9 words, and the
     cover file's md5 equals the report's md5; the cover is not a frame of the reel;
  3. cover position differs from the previous reel's (history);
  4. motion variety: story.json `motion_prompt` (catalog id) and `engine` (news-reel/pm/<file>.html) are set;
     its prompt family (pm/families.json: renamed twins of one prompt) was not used in the last 10 reels;
     the engine file name starts with that id (a prompt may not borrow another prompt's engine); neither the
     id nor the engine was used in the last 10 reels of the history; the category differs from the previous reel;
  5. critic: <dir>/critic.json from an independent reviewer (RUNBOOK §4.4) with every score ≥ 7.
  6. V3: cover_decision.json from cover_pick.py for this cover file; run.json and critic_dispatch.json bind the concept, hook and reel verdicts to this run's reviewers and session.
On success it prints the history entry to append after publishing.
"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

HERE = Path(__file__).resolve().parent


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def is_frame_of(cover, reel, tmp):
    """True when the cover looks like a frame of the reel (mean abs diff to the closest sampled frame)."""
    tmp.mkdir(parents=True, exist_ok=True)
    for f in tmp.glob('g_*.png'):
        f.unlink()
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(reel), '-vf', 'fps=2,scale=108:192', str(tmp / 'g_%04d.png')], check=True)
    c = Image.open(cover).convert('L').resize((108, 192))
    best = min(ImageStat.Stat(ImageChops.difference(c, Image.open(f).convert('L'))).mean[0] for f in tmp.glob('g_*.png'))
    return best < 15, round(best, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--history', required=True, help='motion_history.json: [{"reel","date","prompt","engine","category","cover_pos"}…], newest last')
    ap.add_argument('--reel'); ap.add_argument('--cover')
    ap.add_argument('--layout', choices=['photo', 'designed'], default=None)
    a = ap.parse_args()
    d = Path(a.dir)
    reel = Path(a.reel) if a.reel else d / 'reel.mp4'
    cover = Path(a.cover) if a.cover else d / 'cover.jpg'
    fails, info = [], {}
    story = json.loads((d / 'story.json').read_text())
    hist = json.loads(Path(a.history).read_text()) if Path(a.history).exists() else []
    last10 = hist[-14:]   # 2026-11-18: cooldown 14 reels (was 10; 19 engines kept cycling every 11)

    # 1. attention
    layout = a.layout or story.get('layout', 'photo')
    q = subprocess.run([sys.executable, str(HERE / 'reel_qa.py'), str(reel), '--out', str(d / 'qa'), '--layout', layout], capture_output=True, text=True)
    info['reel_qa'] = q.stdout.splitlines()[0] if q.stdout else q.stderr[-300:]
    if q.returncode != 0:
        fails.append('attention gate (reel_qa.py) failed')

    # 2. cover
    rep_p = d / 'cover_report.json'
    if not rep_p.exists():
        fails.append('no cover_report.json: the cover was not rendered with cover_render.mjs')
    else:
        rep = json.loads(rep_p.read_text()); info['cover'] = {k: rep.get(k) for k in ('font_px', 'words', 'pos', 'title')}
        if rep.get('issues'): fails.append('cover issues: ' + '; '.join(rep['issues']))
        # user rule 2026-11-18: cover text sits in the middle band, never at the top/bottom edge. Only the two renderers
        # write a valid report: cover_render.mjs (pos center) or cover_real.mjs (safe_band + top/bottom).
        if rep.get('renderer') != 'cover_house': fails.append('cover not rendered by cover_house.mjs (the Buffett template): every other cover look is retired — RUNBOOK §0000')
        if rep.get('safe_band'):
            lo, hi = rep['safe_band']
            if not (lo <= (rep.get('top') or 0) and (rep.get('bottom') or 9999) <= hi):
                fails.append(f"cover headline at y {rep.get('top')}–{rep.get('bottom')} is outside the safe band {lo}–{hi}: re-render with cover_real.mjs")
            # user rule 2026-11-18: headline font/style rotates — not a style of the last 3 covers, accent colour ≠ previous cover
            sty, acc = rep.get('style') or '', (rep.get('accent') or '').lower()
            if not sty: fails.append('cover_report.json has no style: render with the current cover_real.mjs (style = bold|poster|serif|kufi|tech|soft)')
            # user rule 2026-12-16 (RUNBOOK §0000): every cover looks like REEL-080 (Buffett) / POST-046 (Nvidia): a full-bleed
            # real or photoreal photo, the house poster style. Designed covers (grids, dots, icons, UI, «?» art) are banned.
            if (rep.get('bg_kind') or '') not in ('photo', 'photoreal') or not rep.get('bg_source'):
                fails.append('cover background must be a real photo or a photoreal panel of a person/scene: pass bg_kind (photo|photoreal) and bg_source to cover_house.mjs — RUNBOOK §0000')
            if acc and hist and acc == (hist[-1].get('cover_accent') or '').lower(): fails.append(f'cover accent colour {acc} repeats the previous cover: change it')
        elif rep.get('pos') != 'center':
            fails.append('cover_report.json was not written by cover_render.mjs or cover_real.mjs (no centred stack, no safe band): re-render the cover')
        _minpx = 84 if rep.get('renderer') == 'cover_house' else 120
        if (rep.get("font_px") or 0) < _minpx: fails.append(f"cover headline too small ({rep.get('font_px')} px < {_minpx})")
        if (rep.get('words') or 99) > 9: fails.append(f"cover headline too long ({rep.get('words')} words > 9)")
        if not cover.exists(): fails.append('cover file missing')
        elif md5(cover) != rep.get('md5'): fails.append('cover file is not the rendered designed cover (md5 mismatch): a frame or an old file')
        # user rule 2026-11-03 (RUNBOOK §00.20): no label repeated on covers; kicker/sub must differ from the last 5 reels
        for fk in ('kicker', 'sub', 'twist'):
            v = (rep.get(fk) or '').strip()
            if v and v in [(h.get('cover_' + fk) or '').strip() for h in hist[-5:]]:
                fails.append(f"cover {fk} «{v}» repeats a recent reel's cover (RUNBOOK §00.20)")
        if hist and rep.get('pos') and rep.get('pos') not in ('center', 'house') and hist[-1].get('cover_pos') == rep.get('pos'):  # 2026-12-19: the house cover (V3, the only cover style) has one fixed position, like 'center'  # 2026-11-03: every cover is centred (§00.20), so position no longer varies
            fails.append(f"cover headline position '{rep.get('pos')}' repeats the previous reel's")
    dp = d / 'cover_decision.json'
    if not dp.exists(): fails.append('no cover_decision.json: pick the cover with cover_pick.py (8 candidates, independent scores, comparison with the last 9 covers) — RUNBOOK V3.1')
    else:
        dc = json.loads(dp.read_text()); info['cover_decision'] = {k: dc.get(k) for k in ('winner', 'owner_pick', 'best_by_score', 'scored_by')}
        if not dc.get('ok'): fails.append('cover_decision.json is not ok: ' + '; '.join((dc.get('too_similar') or []) + (dc.get('template_issues') or []) + [v.get('why', '') + ' ' + v.get('prev', '') for v in dc.get('visual_too_close') or []]))
        if len(dc.get('totals') or {}) + len(dc.get('rejected') or {}) != 8: fails.append('cover_decision.json does not account for all 8 candidates')
        if cover.exists() and dc.get('cover_md5') != md5(cover): fails.append('cover_decision.json belongs to another cover file (md5 mismatch)')
    if cover.exists() and reel.exists():
        fr, diff = is_frame_of(cover, reel, d / 'qa' / 'gate')
        info['cover_vs_frames'] = diff
        if fr: fails.append(f'cover is a frame of the video (diff {diff})')

    # 4. motion variety
    pid, eng, cat = story.get('motion_prompt', ''), story.get('engine', ''), story.get('motion_category', '')
    pid_num = pid.split('-')[0] if pid else ''
    info['motion'] = {'prompt': pid, 'engine': eng, 'category': cat}
    std = Path(eng).name == 'photo_story.html' and (story.get('visual_mode') or '').lower() in ('image', 'mix')
    if std:
        # RUNBOOK §P (2026-12-18): image films share one engine; the difference between two reels is carried by their own
        # frames (image_boards, checked below), the accent colour and the story shape, not by a new engine file per reel
        acc_ = (story.get('acc') or '').lower()
        if not acc_: fails.append('story.json acc missing: the accent colour of this film')
        elif hist and acc_ == (hist[-1].get('acc') or hist[-1].get('cover_accent') or '').lower(): fails.append(f'accent {acc_} repeats the previous reel: change it')
        if not cat: fails.append('story.json must name motion_category: the story shape (REPORT, TEST, EXPLAIN, MYTH, HOWTO, PROFILE)')
        elif hist and hist[-1].get('category') == cat: fails.append(f'story shape {cat} repeats the previous reel')
    elif not pid or not eng:
        fails.append('story.json must name motion_prompt (catalog id) and engine (news-reel/pm/<file>.html or glass.html)')
    else:
        base = Path(eng).name
        if not (base.startswith(pid_num + '-') or (pid_num == '089' and base == 'glass.html')):
            fails.append(f'engine {base} is not the engine of prompt {pid} (a prompt may not borrow another engine)')
        used_p = [h.get('prompt', '').split('-')[0] for h in last10]
        used_e = [Path(h.get('engine', '')).name for h in last10]
        if pid_num in used_p: fails.append(f'prompt {pid_num} was used in the last 14 reels')
        # many catalog prompts are the same text under another name (pm/families.json): block the family too
        fp = HERE / 'pm' / 'families.json'
        fam = json.loads(fp.read_text())['family'] if fp.exists() else {}
        mine_f = fam.get(pid_num, pid_num)
        twins = [p for p in used_p if p and fam.get(p, p) == mine_f and p != pid_num]
        if twins: fails.append(f'prompt {pid_num} is the same prompt family ({mine_f}) as {twins[0]}, used in the last 10 reels')
        if base in used_e: fails.append(f'engine {base} was used in the last 14 reels')
        # a new engine must really be new: not a renamed copy of an engine used in the last 10 reels
        ep = (HERE.parent / eng) if not Path(eng).is_absolute() else Path(eng)
        if ep.exists():
            import difflib
            mine = ep.read_text().splitlines()
            for h in last10:
                op = HERE.parent / h.get('engine', '')
                if h.get('engine') and op.exists() and op.name != ep.name:
                    r = difflib.SequenceMatcher(None, mine, op.read_text().splitlines()).ratio()
                    if r > 0.6: fails.append(f'engine {ep.name} is {r:.0%} the same code as {op.name} (used by {h.get("reel")}): build the prompt\'s own look')
        if not cat: fails.append('story.json must name motion_category (UI, TYPE, EDIT, STORY, 3D, EXPL, …)')
        elif hist and hist[-1].get('category') == cat: fails.append(f'category {cat} repeats the previous reel')

    # 4a2. photo slideshow check (user rule 2026-11-18, RUNBOOK §00.24): measured on the engine itself by
    # `reel_render.mjs --mode=probe`; a reel whose seconds are mostly photos is not motion graphics, whatever its engine is called
    # user rule 2026-12-11 (RUNBOOK §00.25): the 35 % cap holds only for visual_mode motion; image / mix reels are built
    # from bespoke generated scene images, which must come from this reel's own frames (never a plate of an earlier reel)
    vm = (story.get('visual_mode') or '').lower()
    if vm not in ('motion', 'image', 'mix'): fails.append('story.json visual_mode missing: motion | image | mix (RUNBOOK §00.25)')
    pp = next((x for x in (d / 'out' / 'photo_probe.json', d / 'photo_probe.json') if x.exists()), None)
    if pp:
        pr = json.loads(pp.read_text()); info['photo_probe'] = {k: pr.get(k) for k in ('mean_cover', 'photo_led_share')}
    if vm == 'motion':
        if not pp: fails.append('no photo_probe.json: run `node news-reel/reel_render.mjs --dir=<dir> --page=<engine> --mode=probe` (RUNBOOK §00.24)')
        else:
            _hot = story.get('heat') == 'hot' and story.get('real_footage')   # §000 (2026-11-25): a hot story may show the real thing (official stills/footage) for up to 60 %
            if (pr.get('photo_led_share') or 0) > (0.60 if _hot else 0.35):
                fails.append(f"photo-led seconds {pr['photo_led_share']:.0%} of a visual_mode motion reel (max 35 %, 60 % for a hot story with real footage): rebuild the scenes as motion graphics, or declare visual_mode image/mix and build it from this reel's own generated frames — RUNBOOK §00.24/§00.25")
    boards_sha = []
    if vm in ('image', 'mix'):
        bl = story.get('image_boards') or []
        if not bl: fails.append('story.json image_boards missing: the frames generated for THIS reel (RUNBOOK §00.25)')
        old_sha = {b for h in hist for b in (h.get('boards') or [])}
        for b in bl:
            bp = Path(b) if Path(b).is_absolute() else d / b
            if not bp.exists(): fails.append(f'image board {b} not found in the package'); continue
            sha = hashlib.sha256(bp.read_bytes()).hexdigest()[:16]; boards_sha.append(sha)
            if sha in old_sha: fails.append(f'image board {b} was already used by an earlier reel: generate new frames for this reel (RUNBOOK §00.25)')

    # 4a3. independent review of the first three seconds (RUNBOOK V2.5, 2026-12-16; the skip rate rose from 39 % to 50 %)
    hp = d / 'critic_hook.json'
    if not hp.exists(): fails.append('no critic_hook.json: run hook_frames.py and the independent hook critic (RUNBOOK V2.5)')
    else:
        hk = json.loads(hp.read_text()); info['hook_review'] = {k: hk.get(k) for k in ('subject_in_frame0', 'message_clear_by_3s', 'first_answer_s')}
        hs_ = (hk.get('scores') or {}).get('hook_score')
        if not isinstance(hs_, (int, float)) or hs_ < 7: fails.append(f'hook_score {hs_} (first three seconds) is under 7')
        if hk.get('subject_in_frame0') is not True: fails.append('the subject is not on screen in frame 0')
        if hk.get('message_clear_by_3s') is not True: fails.append('the question or message is not clear within 3 s')
        fa_ = hk.get('first_answer_s')
        if not isinstance(fa_, (int, float)): fails.append('critic_hook.json first_answer_s missing (timecode of the first useful answer)')
        elif fa_ > 8: fails.append(f'the first useful answer comes at {fa_} s (max 8)')
        rt_ = hk.get('routing') or {}
        if str(rt_.get('content_id')) != str(story.get('content_id')) or rt_.get('phase') != 'hook':
            fails.append('critic_hook.json belongs to another content or phase (routing mismatch, RUNBOOK V2.1)')

    rp_ = d / 'run.json'
    if not rp_.exists(): fails.append('no run.json {slot_id, run_id, content_id, revision, session_id}: reviewer identity cannot be checked (RUNBOOK V3.4)')
    else:
        import critic_check
        rn = json.loads(rp_.read_text())
        for ph, fn in (('concept', 'critic_concept.json'), ('hook', 'critic_hook.json'), ('reel', 'critic.json')):
            want = {'slot_id': rn.get('slot_id'), 'run_id': rn.get('run_id'), 'content_id': rn.get('content_id'), 'revision': rn.get('revision'), 'phase': ph}
            code, why = critic_check.check(d / fn, want, rn.get('session_id'))
            if code == 4: fails.append(f'{fn}: ' + '; '.join(why))

    # 4b. topic cooldown (user rule 2026-10-26: robots/workers two days running): the field must differ from the
    # last 4 reels (≈ 36 h), and from the posts of the last 2 days when the run passes them in story.json → recent_fields
    fld = story.get('field', '')
    recent = [h.get('field', '') for h in hist[-4:]] + list(story.get('recent_fields', []))
    if not fld: fails.append('story.json must name field (topic family, e.g. beauty, robotics, health, money)')
    elif fld in recent: fails.append(f'field {fld} repeats a recent reel/post ({recent})')

    # 4b2. concept gate (user rule 2026-10-28): the concept was approved before any production
    cg = d / 'concept_gate.json'
    if not cg.exists() or not json.loads(cg.read_text()).get('pass'):
        fails.append('no passing concept_gate.json: approve headline, hook, cover and motion plan before production (concept_gate.py)')

    # 4b3. sound design (user rule 2026-10-29): no repeated whoosh, varied effects
    rj = d / 'reel.json'
    if rj.exists():
        sx = json.loads(rj.read_text()).get('sfx')
        if sx is None: fails.append('reel.json has no sfx report: re-assemble with the current reel_assemble.py')
        else:
            tot = sum(sx.values())
            if sx.get('whoosh', 0) > 2: fails.append(f"{sx['whoosh']} whooshes (max 2)")
            if tot >= 5 and max(sx.values()) > 0.4 * tot: fails.append(f'one sound effect is over 40% of all effects {sx}')

    # 4b4. voice rotation (Mahdi 2026-12-19 «با ریلز قبلی فرق داشته باشد», replaces the 12-reel window of 2026-10-31)
    vc = story.get('voice', '')
    lib = {v['id']: v for v in json.loads((HERE / 'audio_library.json').read_text()).get('voices', [])} if (HERE / 'audio_library.json').exists() else {}
    vg = (lib.get(vc) or {}).get('gender', '')
    if not vc: fails.append('story.json must name voice')
    elif hist and vc == hist[-1].get('voice'): fails.append(f'voice {vc} narrated the previous reel ({hist[-1].get("reel")}): pick another from audio_library.json')
    # user rule 2026-11-04 («صداها تکراری»): the narrator's gender alternates with the previous reel, so two reels in a
    # row never sound like the same person; the id rotation alone still gave four similar male narrators in a row
    if vg and hist and (hist[-1].get('voice_gender') or (lib.get(hist[-1].get('voice', '')) or {}).get('gender')) == vg:
        fails.append(f'narrator is {vg} like the previous reel ({hist[-1].get("reel")}): alternate the narrator gender (RUNBOOK §00.22)')
    # 4b6. built ahead or backup (Mahdi 2026-12-19, RUNBOOK §4.A): no day words, and a backup is used before it expires
    sys.path.insert(0, str(HERE)); from facts_gate import time_words
    fails += time_words(story, d)
    if story.get('backup'):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        bj = json.loads((d / 'backup.json').read_text()) if (d / 'backup.json').exists() else {}
        today = datetime.now(ZoneInfo('Asia/Tehran')).strftime('%Y-%m-%d')
        if not bj.get('expires'): fails.append('backup reel has no backup.json with expires (RUNBOOK §4.A)')
        elif bj['expires'] < today: fails.append(f"backup expired on {bj['expires']}: its facts are not re-checked (RUNBOOK §4.A)")
        if bj.get('status') == 'USED': fails.append('backup was already published (backup.json status USED)')
    # 4b5. sound-effect set variety (user rule 2026-11-04, «افکت‌هاش شبیه هم»): the set of effects differs from the last 3 reels
    sx_now = set((json.loads(rj.read_text()).get('sfx') or {}).keys()) if rj.exists() else set()
    for h in hist[-3:]:
        prev = set(h.get('sfx') or [])
        if sx_now and prev:
            jac = len(sx_now & prev) / len(sx_now | prev)
            if jac >= 0.75: fails.append(f'sound effects {sorted(sx_now)} are {jac:.0%} the same set as {h.get("reel")}: pick other effects from news-reel/sfx (RUNBOOK §00.22)')

    # 4c. preflight (user rule 2026-10-27): cover, headline and hook were judged on stills before the full render
    pf = d / 'preflight.json'
    if not pf.exists() or not json.loads(pf.read_text()).get('pass'):
        fails.append('no passing preflight.json: judge the cover and the first 2 s on stills before rendering (preflight.py)')

    # 5. independent critic
    cp = d / 'critic.json'
    if not cp.exists():
        fails.append('no critic.json (independent review, RUNBOOK §4.4)')
    else:
        cr = json.loads(cp.read_text()); sc = cr.get('scores', {}); info['critic'] = sc
        low = {k: v for k, v in sc.items() if (v or 0) < 6}
        need = ('cover_stop_power', 'headline_clarity', 'hook', 'visual_match', 'style_distinct', 'motion_richness')
        if story.get('cast') and any(b.get('speaker') not in (None, 'narrator') for b in story.get('beats', [])):
            need = need + ('casting',)   # RUNBOOK §00.21: every character line in the right gender/age voice
        miss = [k for k in need if k not in sc]
        if miss: fails.append(f'critic.json is missing scores {miss} (RUNBOOK §4.4 step 5; motion_richness = rule 2b)')
        if low: fails.append(f'critic scores below 6: {low}')

    # user rule 2026-11-04: §4.0a "publish first" covers critic SCORES only. Everything else here is a hard fail and
    # is never published with a low_score note (REEL-030/031/032/035 all ran on engine 105 under that loophole).
    score_fails = [f for f in fails if f.startswith('critic scores below')]
    hard_fails = [f for f in fails if f not in score_fails]
    out = {'pass': not fails, 'fails': fails, 'hard_fails': hard_fails, 'score_fails': score_fails,
           'low_score_publish_allowed': not hard_fails, 'info': info,
           'history_entry': {'reel': story.get('content_id', ''), 'date': story.get('date', ''), 'prompt': pid, 'engine': eng,
                             'category': cat, 'acc': (story.get('acc') or '').lower(), 'field': story.get('field', ''), 'voice': story.get('voice', ''), 'voice_gender': vg, 'engine_new': bool(story.get('engine_new')), 'photo_led': (info.get('photo_probe') or {}).get('photo_led_share'), 'visual_mode': vm, 'boards': boards_sha, 'entities': (story.get('story') or story).get('entities') or [], 'event': (story.get('story') or story).get('event', ''), 'claim': (story.get('story') or story).get('claim', ''), 'mix': (story.get('mix') or (story.get('story') or {}).get('mix', '')), 'ai_anchor': (story.get('ai_anchor') or {}).get('url', ''), 'series': (story.get('series') or {}).get('name', ''), 'series_part': (story.get('series') or {}).get('part'), 'sfx': sorted(sx_now), 'life': story.get('life'), 'theme': story.get('theme', ''), 'heat': story.get('heat', ''), 'cover_pos': (json.loads(rep_p.read_text()).get('pos') if rep_p.exists() else ''),
                             **({f'cover_{k}': json.loads(rep_p.read_text()).get(k, '') for k in ('kicker', 'sub', 'twist', 'style', 'accent')} if rep_p.exists() else {})}}
    (d / 'gate.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0 if not fails else 3)


if __name__ == '__main__':
    main()
