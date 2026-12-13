#!/usr/bin/env python3
"""Italian speech synthesis helpers (XTTS-v2) for Betrayal in Antara.
The text is cleaned and split into sentences; each sentence is synthesized without its final period
(XTTS sometimes pronounces "punto"), then the pieces are joined with natural pauses."""
import re, numpy as np

VOICES = {1: 'Zacharie Aimilios', 3: 'Viktor Menelaos', 4: 'Rosemary Okafor', 23: 'Damien Black', 'narratore': 'Baldur Sanjin'}
SR_TTS = 24000

def clean(text):
    t = re.sub(r'\([^)]*\)', ' ', text)                 # stage directions: (SARCASTIC), (WHISPER)...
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
        else: merged.append((chunk, pause))
    if len(merged) > 1 and len(re.sub(r'\W', '', merged[-1][0])) < 10 and merged[-2][0][-1] not in '?!':
        last = merged.pop(); merged[-1] = (merged[-1][0] + ', ' + last[0], last[1])
    return merged

def synth(tts, text, voice, temperature=0.65):
    parts = []
    for chunk, pause in pieces(text):
        w = np.asarray(tts.tts(text=chunk, speaker=voice, language='it', temperature=temperature,
                                repetition_penalty=5.0, split_sentences=False), np.float32)
        w = trim(w)
        parts += [w, np.zeros(int(SR_TTS * pause), np.float32)]
    if not parts: return np.zeros(int(SR_TTS * 0.3), np.float32)
    return np.concatenate(parts[:-1])

def trim(w, thr=0.01, pad=0.04):
    a = np.abs(w); idx = np.nonzero(a > thr * a.max())[0]
    if not len(idx): return w
    p = int(SR_TTS * pad); return w[max(0, idx[0] - p): idx[-1] + p]
