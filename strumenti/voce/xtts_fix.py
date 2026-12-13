# Avoid torchaudio/torchcodec for file loading inside XTTS (torchcodec needs libnvrtc.so.13).
import torch, soundfile as sf, librosa, numpy as np
import TTS.tts.models.xtts as _x
def _load_audio(path, sr):
    a, r = sf.read(path, dtype='float32', always_2d=True); a = a.mean(1)
    if r != sr: a = librosa.resample(a, orig_sr=r, target_sr=sr)
    return torch.from_numpy(np.clip(a, -1, 1)).unsqueeze(0)
_x.load_audio = _load_audio
