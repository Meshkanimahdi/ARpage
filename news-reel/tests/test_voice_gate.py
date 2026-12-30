"""Voice gate (RUNBOOK §4.V): form checks from both voice skills, the pass record, and the stop in the generator."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(REPO / 'news-reel'))
import voice_gate as v
FAILS = []
def ok(name, cond, info=''):
    print(('ok   ' if cond else 'FAIL ') + name + ('' if cond else f'  {info}')); FAILS.append(name) if not cond else None
GOOD = [('b1', '[curious] ویسِ ده دقیقه‌ای فرستاده؟ *[playful] گوش نده!*'), ('b2', '[casual] برو Settings، بعد Chat Settings.'), ('b3', '[serious] {۲۴|بیست و چهار} ساعت صبر کن.')]
ok('a tagged spoken text passes', v.lint(GOOD) == [], v.lint(GOOD))
def bad(name, text, part):
    f = v.lint([('b1', text)] + GOOD[1:]); ok(name, any(part in x for x in f), f)
bad('no tag on the opening', 'رئیست یه اپه؟', 'opening line')
bad('English name in Persian script', '[curious] {Samsung|سامسونگ} هم گفته.', 'write Samsung in Latin')
bad('digits', '[curious] باید ۲۴ ساعت صبر کنی.', 'number or symbol')
bad('pause tag on punctuation', '[curious] صبر کن. [short pause] خب؟', 'touches punctuation')
bad('same tag twice', '[curious] صبر کن. [curious] خب؟', 'repeats')
bad('two emotion tags together', '[warm] [serious] صبر کن.', 'back to back')
bad('written register', '[curious] این کار انجام می‌شود.', 'written register')
bad('broken half space', '[curious] می خوام برم.', 'broken join')
bad('homograph', '[curious] این سم خطرناکه.', 'two ways')
bad('long sentence', '[curious] این جمله خیلی خیلی طولانیه و هیچ آدمی توی حرف زدنِ معمولی این‌جوری یه نفس نمی‌گه.', 'words in one sentence')
ok('a sound tag may precede an emotion tag; abbreviations and ezafe may be spelled in Persian', v.lint([('b1', '[light chuckle] [warm] {AI|اِی‌آی} و {iPhone|آیفونِ} تو.')] + GOOD[1:]) == [])
w = json.loads((REPO / 'news-reel/fa_respell.json').read_text())
ok('every respelling is inside "words" and in Persian script', all(k == 'words' or k.startswith('_') for k in w) and not any(c.isascii() and c.isalpha() for x in w['words'].values() for c in x))
with tempfile.TemporaryDirectory() as t:
    d = Path(t); s = {'voice': 'x', 'beats': [{'id': i, 'text': x} for i, x in GOOD]}; (d / 'story.json').write_text(json.dumps(s, ensure_ascii=False))
    run = lambda: subprocess.run([sys.executable, str(REPO / 'news-reel/voice_gate.py'), '--dir', t, 'check'], capture_output=True).returncode
    gen = lambda: subprocess.run(['node', str(REPO / 'news-reel/story_voice.mjs'), f'--dir={t}'], capture_output=True, env={**os.environ, 'Elevenlabs_API_KEY': 'none'}).returncode
    ok('no pass record: gate fails and the generator stops', run() == 3 and gen() == 7)
    (d / 'voice_pass.json').write_text(json.dumps({'text_sha': v.text_sha(GOOD), 'skills': v.skill_shas()[0], 'delivery': {i: 'feel' for i, _ in GOOD}}))
    ok('with the pass record: gate passes and the generator goes on to the facts gate', run() == 0 and gen() == 6)
    s['beats'][0]['text'] += ' [warm] خب؟'; (d / 'story.json').write_text(json.dumps(s, ensure_ascii=False))
    ok('a changed text needs a new pass', gen() == 7 and run() == 3)
print(f'\n{len(FAILS)} failed' if FAILS else '\nall passed'); sys.exit(bool(FAILS))
