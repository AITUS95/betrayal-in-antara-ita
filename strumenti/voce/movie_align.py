#!/usr/bin/env python3
"""Align spoken words of each movie with its captions -> audio/movplan/<N>.json"""
import json, os, re, sys, struct, difflib, numpy as np
W = json.load(open('audio/vmd_words.json')); os.makedirs('audio/movplan', exist_ok=True)
REPO = '/home/aitus/betrayal-in-antara-ita/traduzione/filmati'
def norm(s): return re.sub(r'[^a-z ]', ' ', s.lower()).split()
def sim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b: return 0
    m = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(x.size for x in m.get_matching_blocks()) / len(a)   # fraction of utterance words found in caption
def disc_of(n):
    for d in (1, 2, 3):
        if os.path.exists(f'discs/disc{d}/RESOURCE/{n}.VMD'): return d
for n in sorted(W, key=int):
    vm = open(f'discs/disc{disc_of(n)}/RESOURCE/{n}.VMD', 'rb').read(8192)
    freq, slc = struct.unpack_from('<hh', vm, 804); bt = slc / freq
    caps = json.load(open(f'movies/{n}/captions.json')); bis = np.load(f'movies/{n}/frames.npz')['bis']
    it = json.load(open(f'{REPO}/{n}.json'))
    C = []
    for c in caps:
        k = str(c['id']); v = it.get(k)
        if v is None: continue
        v = v['it'] if isinstance(v, dict) else v
        fr = sorted(map(int, c['frames'])); t0 = bis[fr[0]] * bt; t1 = (bis[min(fr[-1] + 1, len(bis) - 1)]) * bt
        C.append(dict(id=k, it=v, en=c['ocr'], t0=round(t0, 2), t1=round(t1, 2), keep=bool(isinstance(it[k], dict) and it[k].get('keep')), words=[]))
    words = W[n]; WN = [(norm(w['w']) or [''])[0] for w in words]
    def wsim(a, b): return difflib.SequenceMatcher(None, a, b).ratio()
    claims = {}   # word index -> (score, caption)
    for c in C:
        cap = norm(c['en']); idx = [i for i, w in enumerate(words) if c['t0'] - 3 <= w['s'] <= c['t1'] + 3]
        if not cap or not idx: continue
        win = [WN[i] for i in idx]
        cap2 = [max(win, key=lambda x: wsim(t, x)) if max(wsim(t, x) for x in win) >= 0.7 else t for t in cap]
        blocks = [b for b in difflib.SequenceMatcher(None, cap2, win, autojunk=False).get_matching_blocks() if b.size]
        if not blocks: continue
        # keep the densest cluster of blocks
        best = None
        for a in range(len(blocks)):
            for b in range(a, len(blocks)):
                lo, hi = blocks[a].b, blocks[b].b + blocks[b].size
                if hi - lo > len(cap) * 1.6 + 3: break
                m = sum(x.size for x in blocks[a:b + 1])
                if best is None or m > best[0]: best = (m, lo, hi)
        m, lo, hi = best; score = m / len(cap)
        if score < 0.4 and not (len(cap) <= 2 and m >= 1): continue
        for i in idx[lo:hi]:
            if i not in claims or claims[i][0] < score: claims[i] = (score, c)
    # short captions still without speech: take unclaimed words inside their window
    for c in C:
        cap = norm(c['en'])
        if any(v[1] is c for v in claims.values()) or not cap: continue
        idx = [i for i, w in enumerate(words) if c['t0'] - 1 <= w['s'] <= c['t1'] + 0.5 and i not in claims]
        if idx and len(idx) <= len(cap) + 2:
            for i in idx: claims[i] = (0.3, c)
    # unclaimed words between/next to claimed ones: give them to the nearest caption in time (<= 1.5 s)
    for i, w in enumerate(words):
        if i in claims: continue
        near = None
        for d in range(1, 8):
            for j in (i - d, i + d):
                if j in claims and abs(words[j]['s'] - w['s']) <= 1.5: near = claims[j][1]; break
            if near: break
        if near: claims[i] = (0.1, near)
    for i, (sc, c) in claims.items(): c['words'].append(words[i])
    unassigned = []; cur = []
    for i, w in enumerate(words):
        if i in claims:
            if cur: unassigned.append(dict(t=cur[0]['s'], e=cur[-1]['e'], en=' '.join(x['w'] for x in cur))); cur = []
        else: cur.append(w)
    if cur: unassigned.append(dict(t=cur[0]['s'], e=cur[-1]['e'], en=' '.join(x['w'] for x in cur)))
    for c in C:
        c['words'].sort(key=lambda w: w['s'])
        c['s'] = c['words'][0]['s'] if c['words'] else None; c['e'] = c['words'][-1]['e'] if c['words'] else None
        c['spoken'] = ' '.join(w['w'] for w in c['words']); del c['words']
    json.dump(dict(caps=C, unassigned=unassigned), open(f'audio/movplan/{n}.json', 'w'), ensure_ascii=False, indent=1)
    print(n, 'didascalie', len(C), 'parlate', sum(1 for c in C if c['s'] is not None), 'frasi senza didascalia', len(unassigned))
