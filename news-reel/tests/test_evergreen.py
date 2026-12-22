#!/usr/bin/env python3
"""Evergreen path of concept_gate.py (Mahdi 2026-12-20, «اصلاح گیت را بساز»): backup reels (RUNBOOK §4.A.3) and reels
built from a `Mahdi` Week Plan row may use heat=evergreen; ordinary news reels keep the hot/fresh rules.
Run: python3 news-reel/tests/test_evergreen.py  (exit 0 = all pass)."""
import copy, json, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NR = HERE.parent
REPO = NR.parent
sys.path.insert(0, str(NR))
import concept_gate as cg

BASE = json.loads((HERE / 'fixtures' / 'concept_reel108.json').read_text())
HIST = json.loads((REPO / 'meshkani-pro' / 'backups' / 'pre-v3.1_2026-12-17' / 'motion_history.json').read_text())
FAILS = []


def ok(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{detail}]' if detail and not cond else ''))
    if not cond: FAILS.append(name)


def run(story_patch, prev_heat='fresh', concept_patch=None, kind='reel'):
    """Lint a copy of the fixture concept; returns the lint fails that concern heat, anchor age or evergreen."""
    c = copy.deepcopy(BASE)
    c['story'].update(story_patch)
    for k, v in (concept_patch or {}).items(): c[k] = v
    h = copy.deepcopy(HIST)
    h.append(dict(h[-1], reel='REEL-PREV', theme='previous-reel-theme', heat=prev_heat))
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / 'concept.json').write_text(json.dumps(c, ensure_ascii=False))
        (d / 'hist.json').write_text(json.dumps(h, ensure_ascii=False))
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            cg.lint(d, kind, str(d / 'hist.json'))
        fails = json.loads((d / 'concept_gate.json').read_text())['lint_fails']
    return [x for x in fails if 'heat' in x or 'ai_anchor is' in x or 'evergreen' in x or 'previous reel was not a hot' in x]


OLD = {'what': 'Microsoft occupation study v7', 'who': 'Microsoft Research', 'date': '2026-10-23', 'url': 'https://arxiv.org/abs/2507.07935'}
SRC = {'url': 'https://arxiv.org/abs/2507.07935', 'date_checked': '2026-12-20'}
ROW = {'date': '2026-12-21', 'slot': '12:00', 'owner': 'Mahdi 12-20 (top reels + occasions)', 'text': 'JOB family: least AI-exposed hands-on trades'}

print('--- ordinary news reels keep the hot/fresh rules')
r = run({'heat': 'fresh', 'date': '2026-12-21'}, prev_heat='fresh')
ok('fresh after a fresh reel still fails', any('previous reel was not a hot' in x for x in r), r)
r = run({'heat': 'hot', 'date': '2026-12-21', 'ai_anchor': dict(OLD, date='2026-12-11')})
ok('hot with a 10-day anchor still fails', any('heat=hot but the anchor' in x for x in r), r)
r = run({'heat': 'fresh', 'date': '2026-12-21', 'ai_anchor': OLD}, prev_heat='hot')
ok('news reel with a 59-day anchor still fails the anchor age', any('ai_anchor is' in x for x in r), r)
r = run({'heat': 'hot', 'date': '2026-12-21'})
ok('the REEL-108 concept (hot, 3-day anchor) still passes the heat rules', r == [], r)

print('--- evergreen is only for backups and Mahdi rows')
r = run({'heat': 'evergreen', 'date': '2026-12-21', 'ai_anchor': OLD, 'evergreen_source': SRC})
ok('evergreen without backup or plan_row fails', any('story.backup: true' in x for x in r), r)
r = run({'heat': 'evergreen', 'date': '2026-12-21', 'ai_anchor': OLD, 'evergreen_source': SRC,
         'plan_row': dict(ROW, owner='PIVOT 12-19')})
ok('a plan row not owned by Mahdi does not unlock evergreen', any('story.backup: true' in x for x in r), r)
r = run({'heat': 'evergreen', 'date': '2026-12-21', 'ai_anchor': OLD, 'evergreen_source': SRC, 'plan_row': dict(ROW, text='')})
ok('a Mahdi plan row without its text does not unlock evergreen', any('story.backup: true' in x for x in r), r)

print('--- evergreen backup / Mahdi row passes without a recent anchor')
r = run({'heat': 'evergreen', 'date': '2026-12-21', 'ai_anchor': OLD, 'evergreen_source': SRC, 'backup': True}, prev_heat='fresh')
ok('backup reel, old anchor, after a fresh reel: no heat or age fails', r == [], r)
r = run({'heat': 'evergreen', 'date': '2026-12-21', 'ai_anchor': OLD, 'evergreen_source': SRC}, prev_heat='fresh',
        concept_patch={'backup': True})
ok('backup flag at concept level also counts', r == [], r)
r = run({'heat': 'evergreen', 'date': '2026-12-21', 'ai_anchor': OLD, 'evergreen_source': SRC, 'plan_row': ROW}, prev_heat='fresh')
ok('Mahdi plan row, old anchor, after a fresh reel: no heat or age fails', r == [], r)

print('--- evergreen still needs a live-checked source')
r = run({'heat': 'evergreen', 'date': '2026-12-21', 'ai_anchor': OLD, 'backup': True})
ok('evergreen without evergreen_source fails', any('evergreen_source {url, date_checked}' in x for x in r), r)
r = run({'heat': 'evergreen', 'date': '2026-12-21', 'ai_anchor': OLD, 'backup': True, 'evergreen_source': dict(SRC, date_checked='2026-12-10')})
ok('a source checked 11 days before the build fails', any('date_checked is 11 days' in x for x in r), r)
r = run({'heat': 'evergreen', 'date': '2026-12-21', 'ai_anchor': OLD, 'backup': True, 'evergreen_source': dict(SRC, date_checked='last week')})
ok('a malformed date_checked fails', any('must be YYYY-MM-DD' in x for x in r), r)

print('--- the 09:00 carousel of a Mahdi row may be evergreen; a backup post may not')
r = run({'heat': 'evergreen', 'date': '2026-12-22', 'ai_anchor': OLD, 'evergreen_source': SRC, 'plan_row': dict(ROW, date='2026-12-22', slot='09:00')}, kind='post')
ok('Mahdi carousel row (post), old anchor: no heat or age fails', r == [], r)
r = run({'heat': 'evergreen', 'date': '2026-12-22', 'ai_anchor': OLD, 'evergreen_source': SRC, 'backup': True}, kind='post')
ok('backup flag alone does not unlock evergreen for a post', any('backups are reels only' in x for x in r), r)
r = run({'heat': 'fresh', 'date': '2026-12-22', 'ai_anchor': OLD}, kind='post')
ok('ordinary post with a 60-day anchor still fails the anchor age', any('ai_anchor is' in x for x in r), r)

print('--- an evergreen reel never counts as hot for the next one')
r = run({'heat': 'fresh', 'date': '2026-12-21'}, prev_heat='evergreen')
ok('fresh right after an evergreen reel fails (must be hot)', any('previous reel was not a hot' in x for x in r), r)

print(f'\n{len(FAILS)} failed' if FAILS else '\nall passed')
sys.exit(1 if FAILS else 0)
