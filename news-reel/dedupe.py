#!/usr/bin/env python3
"""Same story again? Compare a new story with past reels by entity, event and claim, not by title (RUNBOOK V2.2).

Used by concept_gate.py. A past reel is a history entry (motion_history.json): new entries carry `entities`, `event`
and `claim`; older ones only `theme` (slug), `field` and `ai_anchor` (URL), which are tokenised instead.
A repeat = at least one shared entity AND (a shared event/claim word OR a second shared entity), or the same source URL.
"""
import re

STOP = set('a an the of for in on to and or with by from is are was were be as at it its this that new news update updates '
           'claims claim says said report reports ai tech story reel about after before over into how why what your you '
           'launch launches launched release released announce announced 2025 2026 2027'.split())
ALIAS = {'chatgpt': 'openai', 'gpt': 'openai', 'gemini': 'google', 'claude': 'anthropic', 'iphone': 'apple', 'ios': 'apple',
         'galaxy': 'samsung', 'whatsapp': 'meta', 'instagram': 'meta', 'facebook': 'meta', 'berkshire': 'buffett'}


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
    """-> [(reel, reason)] for past reels that tell the same story.
    strong: a specific name of 2+ words (Warren Buffett, Galaxy S27) appears in the past reel;
    weak:   a one-word subject (OpenAI) or its family appears AND an event/claim word is shared, or two different
            subjects of the new story both appear."""
    new = profile(story); out = []
    for h in history[-last:]:
        old = past_profile(h)
        if new['url'] and new['url'] == old['url']:
            out.append((h.get('reel'), 'same source URL')); continue
        strong = [core for core, fam in new['ents'] if len(core) >= 2 and core <= old['words']]
        weak = {fam for core, fam in new['ents'] if core <= old['words'] or fam in old['words']}
        ent_words = set().union(*[core for core, _ in new['ents']]) | set(ALIAS) | set(ALIAS.values()) if new['ents'] else set()
        shared = (new['words'] & old['words']) - ent_words
        if strong:
            out.append((h.get('reel'), 'same subject: ' + ', '.join(' '.join(sorted(c)) for c in strong)))
        elif weak and (shared or len(weak) >= 2):
            out.append((h.get('reel'), 'same subject (' + ', '.join(sorted(weak)) + ')' + (' and shared event words: ' + ', '.join(sorted(shared)) if shared else ' twice')))
    return out
