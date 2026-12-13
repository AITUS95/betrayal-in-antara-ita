#!/usr/bin/env python3
"""Generate Italian speech for every line in audio/lines.json, checked with Whisper.
Output: audio/it/<key>.wav (22050 Hz, int16) and audio/it_report.json.  Resumable."""
import json, os, sys, re, time, numpy as np, soundfile as sf, librosa
sys.path.insert(0, os.path.dirname(__file__))
import xtts_fix
from tts_it import synth, pieces, SR_TTS
from asr_check import transcribe, diff
from TTS.api import TTS

L = json.load(open('audio/lines.json')); V = json.load(open('audio/voices.json'))
OUT = 'audio/it'; os.makedirs(OUT, exist_ok=True)
REP = 'audio/it_report.json'; rep = json.load(open(REP)) if os.path.exists(REP) else {}
only = set(sys.argv[1:])
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cuda")

def rms_active(a):
    a = a.astype(np.float32); fr = librosa.feature.rms(y=a, frame_length=1024, hop_length=256)[0]
    act = fr[fr > 0.1 * fr.max()] if fr.max() > 0 else fr
    return float(np.sqrt(np.mean(act ** 2))) if len(act) else 0.0

def render(text, voice, shift, rate, temp):
    w = synth(tts, text, voice, temperature=temp)
    if shift: w = librosa.effects.pitch_shift(w, sr=SR_TTS, n_steps=shift)
    w = librosa.resample(w, orig_sr=SR_TTS, target_sr=rate)
    pad = np.zeros(int(rate * 0.12), np.float32)
    return np.concatenate([pad, w, pad])

keys = [k for k, v in L.items() if not v.get('keep_orig') and (not only or k in only or k.split(':')[0] in only)]
t0 = time.time(); done = 0
for k in keys:
    v = L[k]; f = f"{OUT}/{k.replace(':', '_')}.wav"
    if k in rep and os.path.exists(f) and not only: continue
    voice, shift = V[str(v['talker'])]
    orig, rate = sf.read(f"audio/orig/{k.replace(':', '_')}.wav", dtype='float32')
    target = rms_active(orig) or 0.1
    expected = ' '.join(c for c, _ in pieces(v['it']))
    best = None
    for attempt, temp in enumerate([0.65, 0.55, 0.75, 0.5, 0.7]):
        w = render(v['it'], voice, shift, rate, temp)
        heard = transcribe(librosa.resample(w, orig_sr=rate, target_sr=16000))
        d, wer = diff(expected, heard)
        dur = len(w) / rate; rate_cps = len(expected) / max(0.1, dur)
        score = wer + (0.3 if rate_cps < 6 else 0)   # very slow speech = likely babbling/hallucination
        if best is None or score < best[0]: best = (score, w, heard, d, wer, attempt)
        if wer <= 0.05 and rate_cps >= 6: break
    score, w, heard, d, wer, attempt = best
    w = w * (target / max(1e-4, rms_active(w))); w = np.clip(w, -0.98, 0.98)
    sf.write(f, (w * 32767).astype(np.int16), rate)
    rep[k] = dict(wer=round(wer, 3), tries=attempt + 1, heard=heard, diff=d, dur=round(len(w) / rate, 2), orig_dur=round(len(orig) / rate, 2))
    done += 1
    if done % 10 == 0:
        json.dump(rep, open(REP, 'w'), ensure_ascii=False, indent=0)
        el = time.time() - t0; print(f'{len(rep)}/{len(keys)}  {el/done:.1f}s/battuta', flush=True)
json.dump(rep, open(REP, 'w'), ensure_ascii=False, indent=0)
print('fatto', len(rep))
