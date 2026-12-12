#!/usr/bin/env python3
"""Validate translated chunk(s): python3 validate.py NN [NN...]  (or 'all')"""
import json, glob, re, sys, os
W = '/home/aitus/antara-ita/work'
BAD = set('“”‘’«»…—–')

def load_out(k):
    out = {}
    for p in sorted(glob.glob(f'{W}/out/chunk_{k}.part*.jsonl')):
        for ln, line in enumerate(open(p, encoding='utf-8'), 1):
            line = line.strip()
            if not line: continue
            try:
                e = json.loads(line)
            except Exception as ex:
                yield ('error', f'{os.path.basename(p)}:{ln} JSON non valido: {ex}'); continue
            out[e.get('id')] = e.get('it')
    yield ('data', out)

def check(k):
    src = [json.loads(l) for l in open(f'{W}/chunks/chunk_{k}.jsonl', encoding='utf-8')]
    errs = []; out = {}
    for kind, v in load_out(k):
        if kind == 'error': errs.append(v)
        else: out = v
    for e in src:
        i, en = e['id'], e['en']; it = out.get(i)
        if it is None: errs.append(f'{i}: MANCANTE'); continue
        if not isinstance(it, str) or not it.strip(): errs.append(f'{i}: vuoto'); continue
        try: it.encode('cp1252')
        except UnicodeEncodeError as ex: errs.append(f'{i}: carattere non cp1252 {it[ex.start:ex.end]!r}')
        b = BAD & set(it)
        if b: errs.append(f'{i}: caratteri vietati {"".join(b)}')
        for tok in ['%s', '%d', '<clang>', '\r\n', '@']:
            if en.count(tok) != it.count(tok) and not (tok == '@' and it.count('@') >= 1 and en.count('@') >= 1):
                errs.append(f'{i}: numero di {tok!r} diverso (en {en.count(tok)}, it {it.count(tok)})')
        for d in re.findall(r'\([A-Z][A-Z ,\'-]+\)', en):
            if d not in it: errs.append(f'{i}: manca indicazione {d}')
        if '\r\n' not in en and ('\n' in it.replace('\r\n', '')):
            errs.append(f'{i}: a capo non previsto')
        if len(en) >= 6 and len(it) > 2.2 * len(en) + 10:
            errs.append(f'{i}: troppo lungo ({len(it)} vs {len(en)})')
    extra = set(out) - {e['id'] for e in src}
    if extra: errs.append(f'id in più: {sorted(extra)[:5]}')
    return len(src), len([e for e in src if e['id'] in out]), errs

if __name__ == '__main__':
    ks = sys.argv[1:]
    if ks == ['all']: ks = sorted(os.path.basename(p)[6:8] for p in glob.glob(f'{W}/chunks/chunk_*.jsonl'))
    ok = True
    for k in ks:
        n, done, errs = check(k)
        print(f'chunk {k}: {done}/{n} tradotti, {len(errs)} problemi')
        for e in errs[:60]: print('  ', e)
        ok &= not errs
    sys.exit(0 if ok else 1)
