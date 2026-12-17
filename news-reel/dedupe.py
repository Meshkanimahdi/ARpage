#!/usr/bin/env python3
"""Same story again? Compare a new story with past reels by entity, event and claim, not by title (RUNBOOK V2.2).

Used by concept_gate.py. A past reel is a history entry (motion_history.json): new entries carry `entities`, `event`
and `claim`; older ones only `theme` (slug), `field` and `ai_anchor` (URL), which are tokenised instead.
V3.1: one shared organisation plus a generic word (files, data, users) is not a repeat. assess() compares subject,
event, main claim and source per past reel, returns `new`, `review` (ambiguous: an editor decides before any paid
production), `repeat` (with the strongest past reel as the reason) or `update` (a sourced new fact on a past story).
"""
import datetime as dt
import re

STOP = set('a an the of for in on to and or with by from is are was were be as at it its this that new news update updates '
           'claims claim says said report reports ai tech story reel about after before over into how why what your you '
           'launch launches launched release released announce announced 2025 2026 2027'.split())
ALIAS = {'chatgpt': 'openai', 'gpt': 'openai', 'gemini': 'google', 'claude': 'anthropic', 'iphone': 'apple', 'ios': 'apple',
         'galaxy': 'samsung', 'whatsapp': 'meta', 'instagram': 'meta', 'facebook': 'meta', 'berkshire': 'buffett'}


GENERIC = set('files file data users user people company companies model models app apps million billion percent year years '
              'time world first big top best more less can will now just also get use used using thing things way day days week '
              'month months today yesterday tomorrow part one two three new latest official users'.split())


def toks(s):
    out = set()
    for w in re.findall(r'[a-z0-9]+', str(s or '').lower()):
        if len(w) < 3 and not w.isdigit(): continue
        if w in STOP: continue
        out.add(w)
    return out


def entities_of(story):
    """each entity -> (core tokens, family): the family is the alias owner for a product (ChatGPT -> openai)"""
    out = []
    for e in story.get('entities') or []:
        core = toks(e)
        if not core: continue
        fam = next((ALIAS[x] for x in core if x in ALIAS), None) or ' '.join(sorted(core))
        out.append((core, fam))
    return out


def profile(story):
    words = toks(story.get('event')) | toks(story.get('claim')) | toks(story.get('theme'))
    url = (story.get('ai_anchor') or {}).get('url') if isinstance(story.get('ai_anchor'), dict) else story.get('ai_anchor')
    return {'ents': entities_of(story), 'words': words, 'url': (url or '').split('?')[0].rstrip('/')}


def past_profile(h):
    words = toks(h.get('theme')) | toks(h.get('event')) | toks(h.get('claim')) | toks(' '.join(h.get('entities') or []))
    url = h.get('ai_anchor') if isinstance(h.get('ai_anchor'), str) else (h.get('ai_anchor') or {}).get('url', '')
    words |= {w for w in toks(re.sub(r'https?://[^/]+/', ' ', url or '')) if not w.isdigit()}
    return {'words': words | {ALIAS[x] for x in words if x in ALIAS}, 'url': (url or '').split('?')[0].rstrip('/')}


def repeats(story, history, last=45):
    """-> [(reel, reason)] for past reels that tell the same story or need an editor's review, strongest first (see assess)."""
    return [(m['reel'], m['why'] if m['verdict'] == 'repeat' else 'needs review: ' + m['why']) for m in assess(story, history, last)['matches']]


def _date(x):
    try:
        return dt.date.fromisoformat(str(x)[:10])
    except (TypeError, ValueError):
        return None


def assess(story, history, last=45, today=None, recent_days=7):
    """-> {verdict, strongest, matches, update}. Matches are ranked strongest first; the verdict is the most severe."""
    new = profile(story)
    ent_words = set().union(*[core for core, _ in new['ents']]) | set(ALIAS) | set(ALIAS.values()) if new['ents'] else set()
    ev_words = (toks(story.get('event')) | toks(story.get('theme'))) - ent_words - GENERIC
    cl_words = toks(story.get('claim')) - ent_words - GENERIC - ev_words
    today = _date(today or story.get('date')) or dt.date.today()
    matches = []
    for h in history[-last:]:
        old = past_profile(h)
        m = {'reel': h.get('reel'), 'date': h.get('date'), 'theme': h.get('theme')}
        if new['url'] and new['url'] == old['url']:
            matches.append(dict(m, verdict='repeat', score=100, why='same source URL')); continue
        strong = [' '.join(sorted(c)) for c, _ in new['ents'] if len(c) >= 2 and c <= old['words']]
        weak = sorted({fam for c, fam in new['ents'] if c <= old['words'] or fam in old['words']})
        if not weak and not strong: continue
        ev = sorted(ev_words & old['words']); cl = sorted(cl_words & old['words'])
        n_ev = len(ev) + len(cl) // 2
        d = _date(h.get('date')); recent = d is None or (today - d).days <= recent_days
        subj = ', '.join(strong) if strong else ', '.join(weak)
        if strong and (n_ev >= 1 or len(strong) >= 2): v = 'repeat'
        elif not strong and n_ev >= 2: v = 'repeat'
        elif n_ev == 1 or (strong and recent): v = 'review'
        else: continue
        why = f'same subject ({subj})' + (f' and the same event: {", ".join(ev + cl)}' if ev or cl else (' twice' if len(strong) >= 2 else f' within {recent_days} days, no shared event word'))
        matches.append(dict(m, verdict=v, score=10 * (len(strong) * 2 + len(weak)) + 3 * n_ev, why=why, shared_event_words=ev, shared_claim_words=cl))
    order = {'repeat': 2, 'review': 1}
    matches.sort(key=lambda x: (order[x['verdict']], x['score'], str(x.get('date') or '')), reverse=True)
    verdict = matches[0]['verdict'] if matches else 'new'
    upd = story.get('update') if isinstance(story.get('update'), dict) else None
    update = None
    if verdict in ('repeat', 'review') and upd and all(upd.get(k) for k in ('previous_fact', 'new_fact', 'source')):
        update = {'previous_reel': matches[0]['reel'], 'previous_fact': upd['previous_fact'], 'new_fact': upd['new_fact'], 'source': upd['source'],
                  'next': 'review the angle and the cover against the previous reel before production'}
        verdict = 'update'
    return {'verdict': verdict, 'strongest': matches[0] if matches else None, 'matches': matches, 'update': update}
