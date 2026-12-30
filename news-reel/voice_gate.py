#!/usr/bin/env python3
"""Every spoken text passes Mahdi's two voice skills before any speech is generated (RUNBOOK §4.V).

  python3 news-reel/voice_gate.py --dir <pkg> sha      # text_sha and skill shas for voice_pass.json
  python3 news-reel/voice_gate.py --dir <pkg> check    # exit 0 pass, 3 rewrite the text
The text comes from story.json (beats), spec.json (news lines) or script.txt (ID|text lines) in <pkg>.
"""
import argparse, glob, hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = {'skill-elevenlabs-tts': 'elevenlabs-tts', 'persian-ai-dialogue-writing': 'persian-ai-dialogue-writing'}
TAG = re.compile(r'\[([^\]]*)\]')
PAUSE = {'pause', 'short pause', 'long pause'}
SOUND = re.compile(r'laugh|chuckl|giggl|sigh|inhal|exhal|breath|sniff|gasp|gulp|swallow|smacks|snort|crying|sob|strain|wheez|clears throat|voice breaking')
SLOW = {'slow', 'slowly', 'deliberate', 'measured'}
MARKS = '\u064b-\u0652\u0670'
SPELLED = re.compile(r'^[A-Z][A-Z0-9]{1,5}s?$|^iOS$')
FORMAL = re.compile(r'(?<![\w\u200c])(?:ن?می[\s\u200c]?باشد|ن?می[\s\u200c]?گردد|گردید|می[\s\u200c]?نماید|نمود|لذا|بدین[\s\u200c]?ترتیب|مبنی بر|می[\s\u200c]?شود|نمی[\s\u200c]?شود|می[\s\u200c]?گوید|می[\s\u200c]?خواهد|می[\s\u200c]?توانید|می[\s\u200c]?توانند)(?![\w\u200c])')
HOMOGRAPHS = {'کرم', 'سم', 'شکر', 'ملک', 'خرد', 'مسکن', 'کشتی', 'گرده'}


def lines_of(d):
    if (d / 'story.json').exists():
        return [(str(b['id']), b.get('text') or '') for b in json.loads((d / 'story.json').read_text()).get('beats', [])]
    if (d / 'spec.json').exists():
        s = json.loads((d / 'spec.json').read_text())
        rows = [(str(l['id']), l['text']) for n in s['news'] for l in n['lines']]
        return rows + ([('END', s['end_line'])] if s.get('end_line') else [])
    return [(p[0], p[-1]) for p in (l.split('|') for l in (d / 'script.txt').read_text().splitlines()) if len(p) > 1]


def text_sha(rows):
    return hashlib.sha256('\n'.join(f'{i}|{t}' for i, t in rows).encode()).hexdigest()[:16]


def skill_shas():
    """Sha of each skill, and the skills whose copy in the repo is older than Mahdi's own plugin."""
    out, stale = {}, []
    for plugin, local in SKILLS.items():
        repo = (ROOT / '.claude/skills' / local / 'SKILL.md').read_bytes()
        own = sorted(map(Path, glob.glob(str(Path.home() / f'.claude/plugins/synced/*/{plugin}*/skills/{plugin}/SKILL.md'))), key=lambda p: int((re.findall(r'~g(\d+)/', str(p)) or ['1'])[0]))
        if own and repo != own[-1].read_bytes(): stale.append((plugin, local))
        out[plugin] = hashlib.sha256(repo).hexdigest()[:16]
    return out, stale


def spoken(t):
    t = re.sub(r'\[icon:[^\]]*\]', '', t)
    return re.sub(r'\s+', ' ', re.sub(r'\{[^|}]*\|([^}]*)\}', r'\1', t).replace('*', '').replace('|', ' ')).strip()


def lint(rows):
    f, last, pauses, slow, tagged, kinds = [], None, 0, 0, 0, set()
    for i, raw in rows:
        t = spoken(raw); body = re.sub(r'\s+', ' ', TAG.sub(' ', t)).strip()
        if not body: continue
        tags = [(m.group(1), m.start(), m.end()) for m in TAG.finditer(t)]
        tagged += bool(tags)
        for n, (g, a, z) in enumerate(tags):
            if not re.fullmatch(r"[a-z][a-z'\- ]*", g): f.append(f'{i}: tag [{g}] must be English, lowercase and one descriptor'); continue
            if len(g.split()) > 2: f.append(f'{i}: tag [{g}] is too long; one word or a short pair')
            if g in PAUSE:
                pauses += 1
                if re.search(r'[.!?؟…،,:;؛\]]\s*$', t[:a]) or re.match(r'\s*[.!?؟…،,:;؛\[]', t[z:]): f.append(f'{i}: [{g}] touches punctuation or another tag, which already pauses; delete it')
                continue
            slow += g in SLOW
            if g == last: f.append(f'{i}: tag [{g}] repeats the previous tag')
            if n and not t[tags[n - 1][2]:a].strip() and not SOUND.search(tags[n - 1][0]): f.append(f'{i}: two emotion tags back to back before [{g}]')
            last = g; kinds.add(g)
        if re.search(r'<\s*(break|phoneme)', t): f.append(f'{i}: SSML does not work on eleven_v4')
        if re.search(r'[0-9۰-۹٠-٩%٪$€£]', re.sub(r'[A-Za-z][A-Za-z0-9.+\-]*(?:\s+[A-Za-z0-9.+\-]+)*', '', body)): f.append(f'{i}: a number or symbol reaches the voice; write it as Persian words ({{۲۴|بیست و چهار}})')
        if re.search(r'https?:|www\.|[#@_]|[\U0001F000-\U0001FAFF\u2600-\u27BF]', body): f.append(f'{i}: link, hashtag or emoji inside the spoken text')
        for shown, said in re.findall(r'\{([^|}]*)\|([^}]*)\}', raw):
            if re.search('[A-Za-z]', shown) and not re.search('[A-Za-z]', said) and not all(SPELLED.match(w) for w in shown.split()) and not re.search(r'\u0650(?:\s|$)', said):
                f.append(f'{i}: «{said}» is an English name in Persian script; write {shown.strip()} in Latin and let pron_test choose the sound')
        if re.search(r'(?<!\S)ن?می\s+[آ-ی]', body): f.append(f'{i}: broken join after «می»; use the half space (می‌خوام)')
        if re.search(r'[يك]', body): f.append(f'{i}: Arabic ي or ك; use Persian ی and ک')
        m = FORMAL.search(body)
        if m: f.append(f'{i}: «{m.group(0)}» is written register; use the spoken form')
        for w in re.findall(rf'[آ-ی{MARKS}\u200c]+', body):
            if w in HOMOGRAPHS: f.append(f'{i}: «{w}» can be read two ways; add the vowel mark for this meaning or replace it')
        for s in re.split(r'[.!?؟…؛:]+', TAG.sub(' ', re.sub(r'\{[^}]*\}', 'N', raw).replace('*', '').replace('|', ' '))):
            if len(s.split()) > 14: f.append(f'{i}: {len(s.split())} words in one sentence («{s.strip()[:40]}…»); the limit is 14, the target 5 to 12')
        ws = body.split(); marked = [w for w in ws if re.search(rf'[{MARKS}](?=[آ-ی\u200c])', w)]
        if len(ws) > 5 and len(marked) > .35 * len(ws): f.append(f'{i}: vowel marks on {len(marked)} of {len(ws)} words; mark only the syllable that is read wrong')
    n = sum(bool(TAG.sub('', spoken(t)).strip()) for _, t in rows)
    if n and not TAG.match(spoken(rows[0][1])): f.append('the opening line has no emotion tag')
    if tagged < .6 * n: f.append(f'only {tagged} of {n} lines carry an emotion tag; place tags where the feeling turns (at least 60% of the lines)')
    if n >= 5 and len(kinds) < 3: f.append(f'only {len(kinds)} different tags; the delivery stays flat')
    if pauses > 2: f.append(f'{pauses} pause tags; at most 2 in a script')
    if slow > 1: f.append(f'{slow} slowing tags; at most 1')
    return f


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('mode', choices=['sha', 'check'])
    a = ap.parse_args(); d = Path(a.dir); rows = lines_of(d); sha = text_sha(rows); skills, stale = skill_shas()
    if a.mode == 'sha': print(json.dumps({'text_sha': sha, 'skills': skills})); return
    f = lint(rows)
    for plugin, local in stale: f.append(f'.claude/skills/{local}/SKILL.md is older than Mahdi\'s skill {plugin}; copy his version into the repo and read it')
    p = d / 'voice_pass.json'
    if not p.exists(): f.append('no voice_pass.json: load both skills, rewrite the narration with them, then record the pass')
    else:
        v = json.loads(p.read_text())
        if v.get('text_sha') != sha: f.append(f"voice_pass.json covers another text ({v.get('text_sha')}); the narration is now {sha}")
        if v.get('skills') != skills: f.append('voice_pass.json was made with another version of the skills: read them again')
        missing = [i for i, t in rows if t.strip() and not str((v.get('delivery') or {}).get(i, '')).strip()]
        if missing: f.append('voice_pass.json delivery is empty for: ' + ', '.join(missing))
    out = {'pass': not f, 'fails': f, 'text_sha': sha}
    (d / 'voice_gate.json').write_text(json.dumps(out, ensure_ascii=False, indent=1)); print(json.dumps(out, ensure_ascii=False, indent=1))
    sys.exit(0 if not f else 3)


if __name__ == '__main__':
    main()
