#!/usr/bin/env python3
"""Italian speech synthesis helpers (XTTS-v2) for Betrayal in Antara.
The text is cleaned and split into sentences; each sentence is synthesized without its final period
(XTTS sometimes pronounces "punto"), then the pieces are joined with natural pauses."""
import re, numpy as np
from pronuncia import respell

VOICES = {1: 'Zacharie Aimilios', 3: 'Viktor Menelaos', 4: 'Rosemary Okafor', 23: 'Damien Black', 'narratore': 'Baldur Sanjin'}
SR_TTS = 24000

def clean(text):
    t = re.sub(r'\([^)]*\)', ' ', text)                 # stage directions: (SARCASTIC), (WHISPER)...
    t = respell(t)
    t = t.replace('“', '"').replace('”', '"').replace('«', '"').replace('»', '"')
    t = re.sub(r'(^|\s)["\']+|["]+(?=\s|$|[.,!?])', ' ', t)  # quotes (keep apostrophes inside words)
    t = t.replace('. . .', '...').replace('…', '...')
    t = re.sub(r'\s+', ' ', t).strip()
    return t

def pieces(text):
    """-> list of (chunk, pause_after_seconds). Splits on . ! ? and on ellipses."""
    t = clean(text); out = []
    for m in re.finditer(r'(.+?)(\.\.\.+|[.!?]+|$)\s*', t):
        body, punct = m.group(1).strip(), m.group(2)
        if not body: continue
        if punct.startswith('...'): chunk, pause = body + ',', 0.45
        elif punct == '.' or punct == '': chunk, pause = body, 0.32
        else: chunk, pause = body + punct[0], 0.38
        chunk = chunk.strip(' ,;:') + (chunk[-1] if chunk[-1] in '?!' else '')
        chunk = re.sub(r'[?!]{2,}$', lambda x: x.group(0)[0], chunk)
        if re.search(r'\w', chunk): out.append((chunk, pause))
    # very short pieces (e.g. "Io...", "Sì.") sound bad on their own: glue them to a neighbour with a comma
    merged = []
    for chunk, pause in out:
        if merged and len(re.sub(r'\W', '', merged[-1][0])) < 10 and merged[-1][0][-1] not in '?!':
            merged[-1] = (merged[-1][0].rstrip(',') + ', ' + chunk, pause)
        elif merged and len(re.sub(r'\W', '', merged[-1][0])) < 5:     # "Ehm!", "Oh!": keep the "!" and go on
            merged[-1] = (merged[-1][0] + ' ' + chunk, pause)
        else: merged.append((chunk, pause))
    if len(merged) > 1 and len(re.sub(r'\W', '', merged[-1][0])) < 10 and merged[-2][0][-1] not in '?!':
        last = merged.pop(); merged[-1] = (merged[-1][0] + ', ' + last[0], last[1])
    return merged

_F0 = None; _FEMALE = None
def latents(tts, voice):
    """voice = name or [name, variant]. variant != 0: a new voice made by blending the speaker latents with a
    lower (variant < 0) or higher (variant > 0) voice of the same gender: no signal processing, no artifacts."""
    global _F0, _FEMALE
    import json, torch
    m = tts.synthesizer.tts_model; sp = m.speaker_manager.speakers
    name, var = (voice, 0) if isinstance(voice, str) else voice
    g, e = sp[name]['gpt_cond_latent'], sp[name]['speaker_embedding']
    if not var: return g, e
    if _F0 is None:
        _F0 = json.load(open('audio/gallery/f0.json')); _FEMALE = set(json.load(open('audio/voice_cand.json'))['female'])
    same = [n for n in sp if (n in _FEMALE) == (name in _FEMALE) and n != name and n in _F0
            and n not in ('Andrew Chipper', 'Badr Odhiambo', 'Suad Qasim')]
    side = [n for n in same if (_F0[n] < _F0[name]) == (var < 0)] or same
    partner = min(side, key=lambda n: abs(_F0[n] - _F0[name] * 2 ** (var * 2 / 12)))
    a = 0.6
    return a * g + (1 - a) * sp[partner]['gpt_cond_latent'], a * e + (1 - a) * sp[partner]['speaker_embedding']

def synth(tts, text, voice, temperature=0.65, speed=1.0):
    m = tts.synthesizer.tts_model; g, e = latents(tts, voice); parts = []
    for chunk, pause in pieces(text):
        out = m.inference(chunk, 'it', g, e, temperature=temperature, repetition_penalty=5.0, speed=speed)
        w = trim(np.asarray(out['wav'], np.float32))
        parts += [w, np.zeros(int(SR_TTS * pause / speed), np.float32)]
    if not parts: return np.zeros(int(SR_TTS * 0.3), np.float32)
    return np.concatenate(parts[:-1])

def trim(w, thr=0.01, pad=0.04):
    a = np.abs(w); idx = np.nonzero(a > thr * a.max())[0]
    if not len(idx): return w
    p = int(SR_TTS * pad); return w[max(0, idx[0] - p): idx[-1] + p]
