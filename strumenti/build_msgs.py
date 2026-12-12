#!/usr/bin/env python3
"""Merge translations into Italian message patches: build/msg/<n>.msg and it/<n>.json"""
import json, glob, os, sys, copy
sys.argv = ['x']
exec(open('/home/aitus/antara-ita/tools/sci.py').read())
W = '/home/aitus/antara-ita'

tr = {}
for p in glob.glob(f'{W}/work/out/*.jsonl'):
    for l in open(p, encoding='utf-8'):
        if l.strip():
            e = json.loads(l); tr[e['id']] = e['it']
uniq = json.load(open(f'{W}/work/uniq_map.json'))   # english text -> id of first occurrence

# Lever chest puzzles whose answer is translated: answer + 12 sorted keytabs
LEVER = {
    9516: ('SMERALDO', ['S', 'ME', 'RA', 'L', 'DO', 'Z', 'AN', 'I', 'BU', 'E', 'R', 'T']),
    9523: ('SCIABOLA', ['S', 'CI', 'A', 'BO', 'LA', 'E', 'R', 'T', 'U', 'PE', 'N', 'GI']),
    9536: ('BICCHIERE', ['B', 'IC', 'CH', 'IE', 'RE', 'A', 'O', 'S', 'T', 'L', 'N', 'ME']),
    9590: ('OMBRE', ['OM', 'B', 'RE', 'A', 'S', 'T', 'IL', 'CO', 'N', 'U', 'VE', 'D']),
    9592: ('CONSOLE', ['CO', 'N', 'SO', 'LE', 'A', 'I', 'R', 'T', 'U', 'PR', 'ST', 'B']),
    9604: ('CALDER', ['CA', 'L', 'DE', 'R', 'A', 'BO', 'E', 'F', 'I', 'NG', 'SK', 'T']),
    9612: ('MANO', ['MA', 'N', 'O', 'E', 'I', 'S', 'T', 'BE', 'RE', 'DI', 'L', 'V']),
    9634: ('ONICE', ['O', 'NI', 'CE', 'A', 'R', 'T', 'L', 'MO', 'QU', 'EN', 'S', 'Z']),
}
# visible upper-case strings
CAPS = {'[ EMPTY ]': '[ VUOTO ]', "HALDER'S TALE": 'LA STORIA DI HALDER',
        "THIS ITEM SHOULDN'T BE IN THE GAME!": 'QUESTO OGGETTO NON DOVREBBE ESSERE NEL GIOCO!'}

def check_lever(ans, tiles):
    # answer must be spellable from tiles (each used at most once)
    def rec(s, used):
        if not s: return True
        return any(s.startswith(t) and i not in used and rec(s[len(t):], used | {i}) for i, t in enumerate(tiles))
    assert len(tiles) == 12 and len(set(tiles)) == 12 and rec(ans, frozenset()), ans

os.makedirs(f'{W}/build/msg', exist_ok=True); os.makedirs(f'{W}/it', exist_ok=True)
missing = 0; changed = 0
for p in sorted(glob.glob(f'{W}/en/*.json'), key=lambda p: int(os.path.basename(p)[:-5])):
    n = int(os.path.basename(p)[:-5]); j = json.load(open(p)); jo = copy.deepcopy(j)
    for i, r in enumerate(jo['records']):
        t = r['text']
        if t in CAPS: r['text'] = CAPS[t]; continue
        fid = uniq.get(t)
        if fid is None: continue                       # script / code / untranslated by design
        it = tr.get(fid)
        if it is None: missing += 1; continue
        r['text'] = it
    if n == 10110:   # pronoun table: noun2 = gender ending, noun3/4 = lui/lei
        for r in jo['records']:
            if r['noun'] == 2: r['text'] = 'o' if r['cond'] == 1 else 'a'
            if r['noun'] in (3, 4): r['text'] = 'lui' if r['cond'] == 1 else 'lei'
    if n in LEVER:
        ans, tiles = LEVER[n]; check_lever(ans, tiles); tiles = sorted(tiles)
        for r in jo['records']:
            if r['noun'] == 2: r['text'] = ans
            elif 3 <= r['noun'] <= 14: r['text'] = tiles[r['noun'] - 3]
    if jo['records'] != j['records']: changed += 1
    json.dump(jo, open(f'{W}/it/{n}.json', 'w'), ensure_ascii=False, indent=0)
    write_patch(f'{W}/build/msg/{n}.msg', jo)
print('files', len(glob.glob(f'{W}/build/msg/*.msg')), 'changed', changed, 'missing translations', missing)
