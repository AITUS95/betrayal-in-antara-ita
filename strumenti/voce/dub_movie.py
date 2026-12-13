#!/usr/bin/env python3
"""Dub movie N: Italian TTS per caption, placed at the original speech time, mixed over music/effects.
Usage: dub_movie.py N [N ...] -> audio/movdub/N.wav, audio/movdub/N.json, game/ita/N.VMD"""
import json, os, sys, re, numpy as np, soundfile as sf, librosa
sys.path.insert(0, os.path.dirname(__file__))
import xtts_fix
from tts_it import synth, pieces, SR_TTS
from asr_check import transcribe, diff
from vmdaudio import VMD, decode, replace, info, insert_holds
from TTS.api import TTS
V = json.load(open('audio/voices.json')); NARR = ['Baldur Sanjin', 0]
OVR = json.load(open('audio/movoverride.json'))  # speaker fixes from story context
TXT = json.load(open('audio/movtext.json'))      # spoken-text fixes (drop-cap letters); null = keep the original voice
TIM = json.load(open('audio/movtime.json'))      # manual speech times for captions the aligner missed
os.makedirs('audio/movdub', exist_ok=True)
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cuda")

def interj(w):
    t = re.sub(r'[^A-Za-zÀ-ÿ]', '', w)
    return not t or re.search(r'(?i)(.)\1{2,}', t) is not None or t.lower() in ('hmm', 'mm', 'uh', 'um', 'hm')
def is_noise(it): return all(interj(w) for w in it.split())
def strip_interj(it):
    ws = it.split(); i = 0
    while i < len(ws) - 1 and interj(ws[i]): i += 1
    out = ' '.join(ws[i:]); return (('"' + out.lstrip('"')) if it.startswith('"') and not out.startswith('"') else out)

def render(text, voice, shift, rate):
    exp = ' '.join(c for c, _ in pieces(text)); best = None
    for temp in (0.65, 0.55, 0.75):
        w = synth(tts, text, [voice, shift], temperature=temp)
        w = librosa.resample(w, orig_sr=SR_TTS, target_sr=rate)
        heard = transcribe(librosa.resample(w, orig_sr=rate, target_sr=16000)); d, wer = diff(exp, heard)
        if best is None or wer < best[0]: best = (wer, w, heard)
        if wer <= 0.05: break
    return best

def splice(x, holds, slc, rate):
    """insert holds[hb]*slc samples after block hb: the sound just before is repeated, with 40 ms cross-fades"""
    xf = int(0.04 * rate); up = np.linspace(0, 1, xf, dtype=np.float32); out = []; pos = 0
    x = x.astype(np.float32).copy()
    for hb in sorted(holds):
        cut = (hb + 1) * slc; n = holds[hb] * slc
        src = x[max(0, cut - max(n + 2 * xf, int(rate * 1.5))):cut]
        fill = np.resize(src, n + 2 * xf).astype(np.float32)
        seg = x[pos:cut].copy()
        seg[-xf:] = seg[-xf:] * (1 - up) + fill[:xf] * up             # fade into the repeated sound
        nxt = x[cut:cut + xf]; m = len(nxt)
        x[cut:cut + m] = fill[n + xf:n + xf + m] * (1 - up[:m]) + nxt * up[:m]   # and back into the movie
        out += [seg, fill[xf:n + xf]]; pos = cut
    out.append(x[pos:]); return np.concatenate(out)

def rms(a): return float(np.sqrt(np.mean(a ** 2))) if len(a) else 0.0

for n in sys.argv[1:]:
    P = json.load(open(f'audio/movplan/{n}.json'))
    voc, rate = sf.read(f'audio/vmdsep/{n}_voc.wav', dtype='float32'); bg, _ = sf.read(f'audio/vmdsep/{n}_bg.wav', dtype='float32')
    for c in P['caps']:
        if f"{n}:{c['id']}" in TIM: c['s'], c['e'] = TIM[f"{n}:{c['id']}"]
    keep_orig = [c for c in P['caps'] if TXT.get(f"{n}:{c['id']}", 0) is None]
    caps = [c for c in P['caps'] if c['s'] is not None and c['it'].strip() and c not in keep_orig]
    # merge duplicates (same Italian text, overlapping speech)
    caps.sort(key=lambda c: c['s']); M = []
    for c in caps:
        if M and M[-1]['it'] == c['it'] and c['s'] <= M[-1]['e'] + 0.5:
            M[-1]['e'] = max(M[-1]['e'], c['e']); M[-1]['t1'] = max(M[-1]['t1'], c['t1']); continue
        M.append(dict(c))
    lines = []
    for c in M:
        it = c['it'].replace('\n', ' ').replace('--', ', ').strip()
        if c.get('keep') and it and it[0].islower() and c['spoken']:
            it = c['spoken'].strip()[0].upper() + it          # drop-cap letter (same as the English one)
        it = TXT.get(f"{n}:{c['id']}", it)
        if is_noise(it): continue
        it = strip_interj(it)
        narr = '"' not in it
        if narr: voice = NARR; who = 'narr'
        else:
            near = [k for k, s in c.get('near', []) if k != '99'] or ['1']
            who = OVR.get(f"{n}:{c['id']}", near[0]); voice = V[who]
        lines.append(dict(id=c['id'], it=it, s=c['s'], e=c['e'], t0=c['t0'], t1=c['t1'], who=who, voice=voice))
    # synthesize
    for L in lines:
        wer, w, heard = render(L['it'], L['voice'][0], L['voice'][1], rate)
        seg = voc[int(L['s'] * rate):int(L['e'] * rate)]
        L['w'] = w * (rms(seg[np.abs(seg) > 0.02]) or 0.1) / max(1e-4, rms(w[np.abs(w) > 0.02]))
        L.update(wer=round(wer, 3), heard=heard)
    # placement at natural speed. When an Italian line is longer than the original one, the movie WAITS for it:
    # the picture (with its caption) is held still for whole blocks, music and effects are extended meanwhile.
    v = VMD(open(f'v10/pkg/ITA/{n}.VMD', 'rb').read()); orig, _ = decode(v); assert len(orig) == len(voc)
    freq, slc, _, _ = info(v); d = slc / rate; T = len(voc) / rate; nb = v.nblocks
    holds = {}; off = 0.0; t_free = 0.0; keep = np.ones_like(voc)
    for i, L in enumerate(lines):
        nxt = lines[i + 1]['s'] if i + 1 < len(lines) else T
        dur = len(L['w']) / rate
        start = max(L['s'] + off, t_free + 0.12)
        lim = min(nxt - 0.12, max(L['t1'], L['e']) - 0.1) if i + 1 < len(lines) else T - 0.15
        lim = max(lim, L['s'] + 0.3)
        over = start + dur - (lim + off)
        if over > 0.1:
            hb = min(nb - 1, max(int(lim / d), max(holds) if holds else 0))
            k = int(np.ceil((over + 0.1) / d)); holds[hb] = holds.get(hb, 0) + k; off += k * d
        L.update(start=round(start, 2), dur=round(dur, 2), hold=round(over, 2) if over > 0.1 else 0)
        t_free = start + dur
        m0, m1 = int((L['s'] - 0.05) * rate), int((L['e'] + 0.2) * rate); keep[max(0, m0):m1] = 0
    # the original English voice is also silenced over the whole time every caption is on screen (speech the
    # recogniser missed), except captions kept in the original language
    for c in P['caps']:
        if c['it'].strip() and c not in keep_orig and not is_noise(c['it'].replace('\n', ' ')):
            keep[max(0, int((c['t0'] - 0.2) * rate)):int((c['t1'] + 0.3) * rate)] = 0
    for c in keep_orig:
        if c['s'] is not None: keep[max(0, int((c['s'] - 0.1) * rate)):int((c['e'] + 0.2) * rate)] = 1
    keep = np.convolve(keep, np.ones(int(rate * 0.03)) / int(rate * 0.03), mode='same')   # soft edges
    orig_mix = bg + voc * keep
    base = splice(orig_mix, holds, slc, rate)
    out_voc = np.zeros_like(base)
    for L in lines:
        a = int(L['start'] * rate); b = min(len(base), a + len(L['w'])); out_voc[a:b] += L['w'][:b - a]
    mix = base + out_voc
    peak = np.abs(mix).max()
    if peak > 0.99: mix *= 0.99 / peak
    sf.write(f'audio/movdub/{n}.wav', mix, rate)
    json.dump([{k: v for k, v in L.items() if k != 'w'} for L in lines], open(f'audio/movdub/{n}.json', 'w'), ensure_ascii=False, indent=1)
    v2 = insert_holds(v, holds)
    replace(v2, mix, f'game/ita/{n}.VMD')
    chk, _ = decode(VMD(open(f'game/ita/{n}.VMD', 'rb').read()))
    print(n, 'battute', len(lines), 'pause', len(holds), 'secondi aggiunti', round(off, 1), 'di', round(T, 1),
          'wer>10%', sum(L['wer'] > 0.1 for L in lines), 'verifica', len(chk) == len(mix) and float(np.abs(chk - np.clip(np.round(mix * 128) / 128, -1, 127 / 128)).max()) < 0.01, flush=True)
