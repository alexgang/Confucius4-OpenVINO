"""G-093: clone reference quality - pick clean references first, then normalise their loudness.

Measured 12-03 (CUDA and NPU TTS alike): clone dubs were ~9.5 dB quieter than the preset voice and had
an SNR of 27-29 dB (preset 44-49 dB). The registered references were ~-28 dBFS, 16 kHz, some noisy, and
the model copies the reference's loudness AND its noise floor. Normalising alone raises the floor with
the speech, so a reference is first checked for its noise floor / SNR (too noisy => not registered,
the caller keeps looking for a cleaner sentence), and only a clean one is normalised.

Metric (same as the dub measurement, 20 ms frames, digital silence ignored):
  floor  = 10th percentile of the frame levels (dBFS)
  snr    = 90th - 10th percentile (dB)
  active = mean power of the frames at or above the median (dBFS) - the speech level

Gate = RELATIVE SNR only (G-101): real references sit at -27..-29 dBFS, so an absolute floor of -60 dBFS
would reject most of them even at 30 dB SNR. 12-04 offline on the 10-min clip (Demucs vocals, 159-163
sentences of the main speaker S1): SNR p10/p25/p50/p75 = 27.0/28.6/31.5/35.4 dB; at >= 25 dB 98 % of S1's
sentences pass and S1 has 3 s of clean sentences by t = 9.6 s (>= 22 dB: 100 %, >= 30 dB: 62 %).
preset_A.wav itself: SNR 32.3 dB, active -15.8 dBFS. The 12-03 session registered ONE reference (SNR 20.3 dB,
taken at 1.7 s from the original mix before the separator was up) and used it for every dub.

All thresholds come from the environment so they can be retuned without a release:
  EXT_CLONE_REF_GATE=0               no gate
  EXT_CLONE_REF_SNR_MIN_DB           reject when snr is below this (default 25)
  EXT_CLONE_REF_INTERIM_SNR_MIN_DB   gate for the TEMPORARY voices only - the per-sentence self reference
                                     and the interim voice (default 20). User 12-07: ~21 s on the preset
                                     voice is too long (EXT-046: the first self references were 20.3 and
                                     23.4 dB). The registered speaker reference keeps the 25 dB gate and
                                     replaces them as soon as it exists.
  EXT_CLONE_REF_FLOOR_MAX_DBFS       optional absolute floor gate (default: off)
  EXT_CLONE_REF_KEEP_MIN             clean 24 kHz references younger than this survive a new session (10)
  EXT_CLONE_REF_NORM=0               no loudness normalisation
  EXT_CLONE_REF_TARGET_DBFS          active level after normalisation (default -16, preset_A.wav = -15.8)
  EXT_CLONE_REF_PEAK_DBFS            peak ceiling (soft limiter, default -1)
  EXT_CLONE_REF_MAX_GAIN_DB          largest boost (default 24)
"""
from __future__ import annotations

import os
from typing import Optional

import numpy as np

FRAME_S = 0.02
SILENT_POWER = 1e-10          # frames this quiet are digital silence (gaps / padding), not the noise floor


def _envf(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "").strip() or default)
    except ValueError:
        return default


def gate_on() -> bool:
    return os.environ.get("EXT_CLONE_REF_GATE", "1").strip() != "0"


def norm_on() -> bool:
    return os.environ.get("EXT_CLONE_REF_NORM", "1").strip() != "0"


def floor_max() -> Optional[float]:
    """Absolute floor gate - OFF unless EXT_CLONE_REF_FLOOR_MAX_DBFS is set (G-101: real references sit at
    -27..-29 dBFS, so even a 30 dB SNR puts the floor at -57..-59 dBFS; an absolute -60 rejects most of them)."""
    v = os.environ.get("EXT_CLONE_REF_FLOOR_MAX_DBFS", "").strip()
    try:
        return float(v) if v else None
    except ValueError:
        return None


def snr_min() -> float:
    return _envf("EXT_CLONE_REF_SNR_MIN_DB", 25.0)


def interim_snr_min() -> float:
    """Lower SNR gate for the temporary voices (self reference, interim voice; user 12-07).
    Never above the main gate."""
    return min(_envf("EXT_CLONE_REF_INTERIM_SNR_MIN_DB", 20.0), snr_min())


def keep_min() -> float:
    """Clean references younger than this (minutes) survive a new session (page reload / reconnect)."""
    return _envf("EXT_CLONE_REF_KEEP_MIN", 10.0)


def target_dbfs() -> float:
    return _envf("EXT_CLONE_REF_TARGET_DBFS", -16.0)


def peak_dbfs() -> float:
    return _envf("EXT_CLONE_REF_PEAK_DBFS", -1.0)


def max_gain_db() -> float:
    return _envf("EXT_CLONE_REF_MAX_GAIN_DB", 24.0)


def ref_stats(pcm, sr: int = 16000) -> Optional[dict]:
    """Level / floor / SNR of a reference (float32 -1..1). None if shorter than 0.5 s of sound."""
    x = np.asarray(pcm, dtype=np.float32).reshape(-1)
    f = max(1, int(FRAME_S * sr))
    n = x.size // f
    if n <= 0:
        return None
    e = (x[:n * f].astype(np.float64).reshape(n, f) ** 2).mean(1)
    e = e[e > SILENT_POWER]
    if e.size < int(0.5 / FRAME_S):
        return None
    db = 10.0 * np.log10(e)
    p10, p50, p90 = (float(v) for v in np.percentile(db, [10, 50, 90]))
    active = float(10.0 * np.log10(e[db >= p50].mean()))
    peak = float(np.abs(x).max())
    return {"floor": round(p10, 1), "snr": round(p90 - p10, 1), "active": round(active, 1),
            "rms": round(float(10.0 * np.log10(e.mean())), 1),
            "peak": round(20.0 * np.log10(peak), 1) if peak > 0 else -120.0}


def is_clean(st: Optional[dict], snr_db: Optional[float] = None) -> bool:
    """Floor / SNR gate (snr_db overrides EXT_CLONE_REF_SNR_MIN_DB). No stats => not clean.
    Gate off => always clean."""
    if not gate_on():
        return True
    if not st:
        return False
    fm = floor_max()
    return (fm is None or st["floor"] <= fm) and st["snr"] >= (snr_min() if snr_db is None else snr_db)


def why_noisy(st: Optional[dict], snr_db: Optional[float] = None) -> str:
    if not st:
        return "声音太少"
    out = []
    fm = floor_max()
    if fm is not None and st["floor"] > fm:
        out.append("底噪 %.1f dBFS > %.1f" % (st["floor"], fm))
    lim = snr_min() if snr_db is None else snr_db
    if st["snr"] < lim:
        out.append("SNR %.1f dB < %.1f" % (st["snr"], lim))
    return "，".join(out) or "-"


def _soft_limit(x: np.ndarray, ceil: float) -> np.ndarray:
    """Identity below 0.8*ceil, smooth (tanh) knee above, never beyond ceil."""
    knee = 0.8 * ceil
    a = np.abs(x)
    over = a > knee
    if not over.any():
        return x
    y = x.copy()
    room = ceil - knee
    y[over] = np.sign(x[over]) * (knee + room * np.tanh((a[over] - knee) / room))
    return y


def normalize(pcm, sr: int = 16000, st: Optional[dict] = None):
    """Gain to EXT_CLONE_REF_TARGET_DBFS (active speech level), boost capped at
    EXT_CLONE_REF_MAX_GAIN_DB, peaks soft-limited to EXT_CLONE_REF_PEAK_DBFS.
    Returns (pcm float32, gain_db). Normalisation off / no stats => unchanged, 0.0."""
    x = np.asarray(pcm, dtype=np.float32).reshape(-1)
    if not norm_on():
        return x, 0.0
    st = st or ref_stats(x, sr)
    if not st:
        return x, 0.0
    g_db = min(target_dbfs() - st["active"], max_gain_db())
    y = x * np.float32(10.0 ** (g_db / 20.0))
    y = _soft_limit(y, float(10.0 ** (peak_dbfs() / 20.0)))
    return y.astype(np.float32), round(float(g_db), 1)
