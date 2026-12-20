#!/usr/bin/env python3
"""Evergreen path of concept_gate.py (RUNBOOK §4.A backup reels; Week Plan rows marked `Mahdi`, 2026-12-20).
Run: python3 news-reel/tests/test_evergreen.py  (exit 0 = all pass)."""
import contextlib, copy, io, json, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import concept_gate as cg
from facts_gate import time_words

FAILS = []
def ok(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{detail}]' if detail and not cond else ''))
    if not cond: FAILS.append(name)

# the reel before this one: a merely fresh news reel (so an ordinary fresh reel now would have to be hot)
PREV = {'reel': 'REEL-900', 'date': '2026-12-19', 'theme': 'robotaxi-launch', 'field': 'transport', 'category': 'REPORT',
        'acc': '#ff5533', 'voice': 'v_male_1', 'voice_gender': 'male', 'mix': 'news', 'heat': 'fresh', 'prompt': 'photo-story',
        'entities': ['Waymo'], 'event': 'robotaxi service opens', 'claim': 'driverless rides in a new city', 'life': 'commute'}


def base():
    """an ordinary fresh news reel that passes lint (anchor 2 days old)"""
    return {
        'headlines': [{'text': 'کدام شغل‌ها از ربات‌ها در امان‌اند'}, {'text': 'شغل‌هایی که ربات نمی‌گیرد'}, {'text': 'دست‌هایی که جایگزین ندارند'}],
        'chosen': 0,
        'first_line': 'کدام شغل‌ها از ربات‌ها در امان‌اند؟ پاسخ یک مطالعهٔ بزرگ.',
        'story': {'summary': 'A large study ranks occupations by how much of their work current assistants can do.',
                  'source': 'arXiv', 'date': '2026-12-20', 'field': 'jobs', 'mix': 'news', 'heat': 'fresh',
                  'theme': 'occupation-exposure-study',
                  'ai_anchor': {'what': 'occupation exposure study v7', 'who': 'Microsoft Research', 'date': '2026-12-18',
                                'url': 'https://arxiv.org/abs/2507.07935'},
                  'entities': ['Microsoft Research'], 'event': 'occupation exposure ranking published',
                  'claim': 'hands-on trades are least exposed', 'life_impact': 'which careers stay secure for the viewer'},
        'candidates': [{'claim': f'c{i}', 'evidence_url': f'https://example.org/{i}', 'event_date': '2026-12-18',
                        'source_date': '2026-12-18', 'why_iran': 'w', 'decision': 'selected' if i == 0 else 'rejected', 'reason': 'r'}
                       for i in range(5)],
        'hook': {'frame0': 'real photo of an electrician at work, full frame', 'motion': 'push-in', 'overlay': 'کدام شغل‌ها در امان‌اند'},
        'cover': {'subject': 'electrician hands on a panel', 'image': 'real', 'bg_kind': 'photo'},
        'visual_mode': 'image', 'acc': '#22aa88',
        'image_plan': {'boards': [{'kind': 'board4', 'shots': ['a', 'b', 'c', 'd']}]},
        'motion': {'prompt': 'photo-story', 'category': 'MYTH',
                   'scenes': [{'say': f's{i}', 'lead': 'image', 'layers': ['pic', 'words', 'overlay']} for i in range(6)]},
        'cast': {'narrator': {'gender': 'female', 'age': '30s', 'role': 'narrator', 'voice': 'v_female_2'}},
    }


def backup_concept():
    c = base(); st = c['story']
    st.update({'heat': 'evergreen', 'backup': True, 'mix': 'story', 'theme': 'rice-reheating-myth', 'field': 'food myths',
               'entities': ['WHO'], 'event': 'reheated rice myth checked', 'claim': 'reheated rice is fine if cooled fast',
               'summary': 'Is reheated rice dangerous? A myth checked against the food standards source.',
               'life_impact': 'what the viewer can do with leftovers',
               'evergreen_source': {'url': 'https://www.food.gov.uk/safety-hygiene/rice', 'date_checked': '2026-12-19'}})
    st.pop('ai_anchor')   # a myth check has no dated AI news anchor
    return c


def mahdi_concept():
    c = base(); st = c['story']
    st['ai_anchor']['date'] = '2026-10-23'   # the v7 of the study: 58 days before story.date
    st.update({'heat': 'evergreen', 'built_ahead': True, 'publish_at': '2026-12-21T12:00:00+03:30',
               'plan_row': {'date': '2026-12-21', 'slot': '12:00', 'column': 'C', 'f': 'Mahdi 2026-12-20',
                            'topic': 'least AI-exposed hands-on trades (Microsoft occupation study)'},
               'evergreen_source': {'url': 'https://arxiv.org/abs/2507.07935', 'date_checked': '2026-12-20'}})
    return c


def lint(c, hist=(PREV,), kind='reel', story_json=None):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t); (d / 'concept.json').write_text(json.dumps(c, ensure_ascii=False))
        if story_json is not None: (d / 'story.json').write_text(json.dumps(story_json, ensure_ascii=False))
        hp = d / 'motion_history.json'; hp.write_text(json.dumps(list(hist), ensure_ascii=False))
        with contextlib.redirect_stdout(io.StringIO()): passed = cg.lint(d, kind, str(hp))
        return passed, json.loads((d / 'concept_gate.json').read_text())['lint_fails']


def has(fails, *words): return any(all(w in x for w in words) for x in fails)


print('--- baseline')
p, f = lint(base(), hist=(dict(PREV, heat='hot'),)); ok('ordinary fresh news concept (anchor 2 days) after a hot reel passes', not has(f, 'heat') and not has(f, 'anchor'), f)
ok('fixture passes the whole lint', p, f)

print('--- backup concept')
p, f = lint(backup_concept()); ok('backup, evergreen, no ai_anchor, previous reel not hot: passes', p, f)
c = backup_concept(); c['story'].pop('backup')
p, f = lint(c, story_json={'backup': True}); ok('backup flag read from the package story.json also counts', p, f)
c = backup_concept(); c['story'].pop('evergreen_source')
p, f = lint(c); ok('backup without evergreen_source fails', not p and has(f, 'evergreen_source'), f)
c = backup_concept(); c['story']['evergreen_source']['date_checked'] = '2026-11-20'
p, f = lint(c); ok('evergreen_source checked 30 days ago fails (re-check the facts)', not p and has(f, 'date_checked', '30 days'), f)

print('--- Mahdi Week Plan row concept')
p, f = lint(mahdi_concept()); ok('Mahdi row C 12:00, anchor 58 days old, previous reel not hot: passes', p, f)
c = mahdi_concept(); c['story']['plan_row']['f'] = 'Claude (pivot review)'
p, f = lint(c); ok('a row whose column F does not start with Mahdi fails', not p and has(f, 'does not start with Mahdi'), f)
c = mahdi_concept(); c['story']['plan_row'].update({'column': 'B', 'slot': '09:00'})
p, f = lint(c); ok('a carousel column (B 09:00) does not cover a reel', not p and has(f, 'not a reel slot'), f)
c = mahdi_concept(); c['story']['plan_row']['date'] = '2026-12-23'
p, f = lint(c); ok("a row of another date fails", not p and has(f, "slot date"), f)

print('--- ordinary news concepts still fail with an old anchor')
c = base(); c['story']['ai_anchor']['date'] = '2026-12-10'
p, f = lint(c); ok('fresh news with a 10-day anchor fails', not p and has(f, 'heat=fresh', '10 days'), f)
c = base(); c['story']['ai_anchor']['date'] = '2026-12-10'; c['story']['heat'] = 'evergreen'
p, f = lint(c); ok('the same concept cannot call itself evergreen without backup or a Mahdi row', not p and has(f, 'heat=evergreen is only for'), f)
c = base(); c['story']['ai_anchor']['date'] = '2026-10-23'
p, f = lint(c); ok('news with a 58-day anchor still fails the anchor age (max 14)', not p and has(f, 'ai_anchor is 58 days old'), f)

print('--- alternation: evergreen does not count as hot')
p, f = lint(base(), hist=(dict(PREV, heat='evergreen', reel='REEL-901'),))
ok('a fresh reel after an evergreen reel must be hot', not p and has(f, 'previous reel was not a hot story'), f)
p, f = lint(base(), hist=(dict(PREV, heat='hot'),)); ok('a fresh reel after a hot reel passes', p, f)

print('--- other checks still apply to an evergreen concept')
c = mahdi_concept()
p, f = lint(c, hist=(dict(PREV, reel='REEL-880', date='2026-12-01', theme='occupation-exposure-study', entities=['Microsoft Research'],
                          event='occupation exposure ranking', claim='hands-on trades least exposed', field='work'), PREV))
ok('repeat check: the same story as a past reel fails', not p and has(f, 'REEL-880'), f)
c = backup_concept(); c['story']['mix'] = 'practice'
p, f = lint(c, hist=(dict(PREV, mix='practice'),)); ok('practice spacing: two practice reels in a row fail', not p and has(f, 'two teaching'), f)
with tempfile.TemporaryDirectory() as t:
    tw = time_words({'backup': True, 'beats': [{'id': 1, 'text': 'امروز یک افسانه را بررسی می‌کنیم'}]}, Path(t))
    ok('day-word ban for backup (facts_gate.time_words) still fires', len(tw) == 1, tw)
    tw = time_words({'built_ahead': True, 'beats': [{'id': 1, 'text': 'این هفته یک مطالعه'}]}, Path(t))
    ok('day-word ban for built_ahead still fires', len(tw) == 1, tw)

print(f'\n{len(FAILS)} failed' if FAILS else '\nall passed')
sys.exit(1 if FAILS else 0)
