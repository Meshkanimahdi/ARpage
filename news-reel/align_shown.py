#!/usr/bin/env python3
"""One time per SHOWN word, taken from its own spoken word.

photo_story.html spreads the word times evenly when a beat has more spoken than shown words ({۶۴|شصت‌وچهار},
{۳٫۲|سه و دو دهم}), so captions and card cues drift by up to 1.3 s (REEL-131 final critic). Run after story_voice.mjs:
    python3 news-reel/align_shown.py --dir work/story
The recording's own times are kept in timeline_raw.json. Running it twice is safe; a new voice-over is picked up again."""
import argparse, json, os, re
ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); D = ap.parse_args().dir
p = lambda n: os.path.join(D, n)
S = json.load(open(p('story.json'))); T = json.load(open(p('timeline.json')))
if T.get('aligned_to_shown'): T = json.load(open(p('timeline_raw.json')))
else: json.dump(T, open(p('timeline_raw.json'), 'w'), ensure_ascii=False)

def toks(t):
    t = re.sub(r'\[[^\]]*\]', '', t).replace('*', ''); out = []
    for m in re.finditer(r'(\S*?)\{([^|}]*)\|([^}]*)\}(\S*)|(\S+)', t):
        if m.group(2) is not None: out.append(((m.group(1) + m.group(2) + m.group(4)).split(), (m.group(1) + m.group(3)).split()))
        elif m.group(5) != '|': out.append(([m.group(5)], [m.group(5)]))
    return out

for b in S['beats']:
    if b['id'] not in T['lines']: continue
    W = T['lines'][b['id']]['words']; K = toks(b['text']); n = sum(len(sp) for _, sp in K)
    if n != len(W): print(f"{b['id']}: {n} spoken words in the text, {len(W)} in the recording: left as it is"); continue
    r, i = [], 0
    for sh, sp in K:
        w = W[i:i + len(sp)]; i += len(sp)
        if len(sh) == len(sp): r += w; continue
        pos, k = [], 0
        for s in sh:                                  # words said as shown («تا») anchor the rest
            if s in sp[k:]: k = sp.index(s, k)
            pos.append(min(k, len(sp) - 1)); k += 1
        for q, a in enumerate(pos):
            e = (pos[q + 1] if q + 1 < len(pos) else len(sp)) - 1; r.append([w[a][0], w[max(a, e)][1]])
    T['lines'][b['id']]['words'] = r
T['aligned_to_shown'] = True
json.dump(T, open(p('timeline.json'), 'w'), ensure_ascii=False); print('aligned')
