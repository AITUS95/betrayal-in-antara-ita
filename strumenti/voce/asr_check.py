#!/usr/bin/env python3
"""Whisper large-v3 check of synthesized Italian speech: transcribe and diff against the expected text."""
import re, difflib, unicodedata
_m = None
def model():
    global _m
    if _m is None:
        from faster_whisper import WhisperModel
        _m = WhisperModel("large-v3", device="cuda", compute_type="float16")
    return _m
def transcribe(path_or_array):
    seg, _ = model().transcribe(path_or_array, language="it", beam_size=5, condition_on_previous_text=False)
    return ' '.join(s.text.strip() for s in seg)
def words(t):
    t = unicodedata.normalize('NFC', t.lower()).replace("’", "'")
    t = re.sub(r"[^\w'àèéìòóùí ]+", ' ', t)
    ws = [w for w in re.split(r"[\s']+", t) if w]
    # lenient spelling for proper names: double letters, y/i, k/c, h, accents
    def soft(w):
        w = unicodedata.normalize('NFD', w); w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
        w = w.replace('y', 'i').replace('k', 'c').replace('h', '').replace('ae', 'e').replace('ai', 'e').replace('ei', 'e')
        return re.sub(r'(.)\1+', r'\1', w)
    return [soft(w) for w in ws]
def diff(expected, heard):
    a, b = words(expected), words(heard); out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != 'equal': out.append((op, ' '.join(a[i1:i2]), ' '.join(b[j1:j2])))
    errs = sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != 'equal')
    return out, errs / max(1, len(a))
