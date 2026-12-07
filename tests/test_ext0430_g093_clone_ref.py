"""test_ext0430_g093_clone_ref.py — G-093 clone reference quality (no models, no browser).

  1. ref_stats / is_clean (relative SNR gate, G-101): clean ⇒ clean; -28 dBFS voice over a -50 dBFS noise
     bed (SNR ~22 dB) ⇒ rejected with the SNR named; -28 dBFS voice with its floor at -57 dBFS (SNR >= 25)
     passes by default and fails only when the optional absolute floor gate is set; too little sound ⇒ not clean
  2. normalize: a -28 dBFS reference ⇒ active level at EXT_CLONE_REF_TARGET_DBFS (±0.5 dB), peak never
     above EXT_CLONE_REF_PEAK_DBFS; boost capped at EXT_CLONE_REF_MAX_GAIN_DB; env switches GATE=0 / NORM=0
  3. CloneVoices: a noisy labelled sentence never becomes a reference candidate, a clean one does; the
     written reference is normalised; self_ref refuses a noisy sentence (self_ref_noisy) and prefers the
     separated vocals over the original mix; with 24 kHz vocals the references are written at 24 kHz (16 kHz
     only when the high-rate vocals are missing); the voice guard embeds 24 kHz references; the separator's
     44.1 -> 24 kHz block resampler is exact (4410 -> 2400)
  4. session hygiene: at session start only stale / 16 kHz / gate-failing references are deleted, clean recent
     24 kHz ones are kept as prev_*.wav known voices; the NPU x-vector cache notices a rewritten reference
     with the same name (S1_1.wav of the previous session)
Run: python tests/test_ext0430_g093_clone_ref.py   (RESULT: PASS / FAIL, exit 1 on failure)
"""
import inspect
import os
import sys
import tempfile
import threading
import types
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
for _k in [k for k in os.environ if k.startswith("EXT_CLONE_REF_")]:
    del os.environ[_k]
from ext import clone_ref_quality as RQ  # noqa: E402
from ext import clone_voice as CV  # noqa: E402

SR = 16000
RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok or not detail else f" — {detail}"))


def voice(sec=4.0, level_dbfs=-28.0, noise_dbfs=None, seed=0, f0=130.0):
    """Syllable-like voiced bursts (harmonics, 0.25 s on / 0.1 s off) at `level_dbfs` active level."""
    t = np.arange(int(sec * SR)) / SR
    ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.03 * np.sin(2 * np.pi * 3 * t))) / SR
    x = sum(a * np.sin((k + 1) * ph) for k, a in enumerate([1, .6, .4, .3, .2]))
    env = ((t % 0.35) < 0.25).astype(np.float64)
    x = x * env
    on = x[env > 0]
    x = x / np.sqrt((on ** 2).mean()) * 10 ** (level_dbfs / 20)
    rng = np.random.default_rng(seed)
    x = x + 1e-4 * rng.standard_normal(x.size)                       # ≈ -80 dBFS: "clean" (survives int16)
    if noise_dbfs is not None:
        x = x + 10 ** (noise_dbfs / 20) * rng.standard_normal(x.size)
    return x.astype(np.float32)


def read_wav(p):
    with wave.open(p, "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768.0


print("1. floor / SNR gate")
clean, noisy = voice(), voice(noise_dbfs=-50.0, seed=1)
sc, sn = RQ.ref_stats(clean), RQ.ref_stats(noisy)
check(f"clean: floor {sc['floor']} dBFS, snr {sc['snr']} dB ⇒ clean", RQ.is_clean(sc))
check(f"clean: active level ≈ -28 dBFS ({sc['active']})", abs(sc["active"] + 28.0) < 1.5)
check(f"noise bed -50 dBFS: floor {sn['floor']} ⇒ rejected", not RQ.is_clean(sn))
check("rejection names the SNR", "SNR" in RQ.why_noisy(sn), RQ.why_noisy(sn))
quiet = voice(noise_dbfs=-59.0, seed=4)
sq = RQ.ref_stats(quiet)
check(f"-28 dBFS voice, floor {sq['floor']} dBFS, SNR {sq['snr']} dB ⇒ passes (no absolute floor gate by default)",
      RQ.is_clean(sq) and RQ.floor_max() is None)
os.environ["EXT_CLONE_REF_FLOOR_MAX_DBFS"] = "-60"
check("optional EXT_CLONE_REF_FLOOR_MAX_DBFS=-60 rejects it", not RQ.is_clean(sq) and "底噪" in RQ.why_noisy(sq))
del os.environ["EXT_CLONE_REF_FLOOR_MAX_DBFS"]
check("0.2 s of sound ⇒ no stats, not clean", RQ.ref_stats(clean[:int(0.2 * SR)]) is None and not RQ.is_clean(None))
check("digital silence (gap padding) is not the floor",
      RQ.ref_stats(np.concatenate([clean, np.zeros(SR, np.float32)]))["floor"] == sc["floor"])
os.environ["EXT_CLONE_REF_SNR_MIN_DB"] = "15"
check("EXT_CLONE_REF_SNR_MIN_DB retunes the gate", RQ.is_clean(sn))
del os.environ["EXT_CLONE_REF_SNR_MIN_DB"]
os.environ["EXT_CLONE_REF_GATE"] = "0"
check("EXT_CLONE_REF_GATE=0 ⇒ everything passes", RQ.is_clean(sn))
del os.environ["EXT_CLONE_REF_GATE"]

print("2. loudness normalisation")
y, g = RQ.normalize(clean)
sy = RQ.ref_stats(y)
check(f"-28 dBFS ⇒ active {sy['active']} dBFS (target {RQ.target_dbfs()}), gain {g:+.1f} dB",
      abs(sy["active"] - RQ.target_dbfs()) < 0.5)
os.environ["EXT_CLONE_REF_TARGET_DBFS"] = "-3"               # push the peaks well past the ceiling
yl, gl = RQ.normalize(voice(level_dbfs=-20.0))
del os.environ["EXT_CLONE_REF_TARGET_DBFS"]
check(f"peaks soft-limited to ≤ {RQ.peak_dbfs()} dBFS (got {20 * np.log10(np.abs(yl).max()):.2f})",
      np.abs(yl).max() <= 10 ** (RQ.peak_dbfs() / 20) + 1e-6)
hot = voice(level_dbfs=-20.0)
hot[1000] = 0.99
yh, _ = RQ.normalize(hot)
check("a single hot sample is limited, not clipped", np.abs(yh).max() <= 10 ** (RQ.peak_dbfs() / 20) + 1e-6)
_, gq = RQ.normalize(voice(level_dbfs=-70.0))
check(f"boost capped at {RQ.max_gain_db()} dB (got {gq})", gq <= RQ.max_gain_db() + 1e-9)
os.environ["EXT_CLONE_REF_NORM"] = "0"
y0, g0 = RQ.normalize(clean)
check("EXT_CLONE_REF_NORM=0 ⇒ unchanged", g0 == 0.0 and np.array_equal(y0, clean))
del os.environ["EXT_CLONE_REF_NORM"]
os.environ["EXT_CLONE_REF_TARGET_DBFS"] = "-20"
check("EXT_CLONE_REF_TARGET_DBFS moves the target",
      abs(RQ.ref_stats(RQ.normalize(clean)[0])["active"] + 20.0) < 0.5)
del os.environ["EXT_CLONE_REF_TARGET_DBFS"]

print("3. CloneVoices integration")
tmp = tempfile.mkdtemp()


class _Tab:
    def __init__(self):
        self.embedded = []

    def mark_embedded(self, spk, refined=False):
        self.embedded.append(spk)


def manager():
    m = CV.CloneVoices.__new__(CV.CloneVoices)
    m._lock = threading.Lock()
    m._buf, m._buf_t0 = np.zeros(0, np.float32), 0.0
    m._span, m._seg_pcm, m._reasons = {}, {}, {}
    m._cands, m._ref_dur, m._upgraded = {}, {}, {}
    m.paths, m._latest, m.n_reg = {}, None, 0
    m.dir = tmp
    m.tab = _Tab()
    m.logs = []
    m._log = m.logs.append
    return m


m = manager()
for seg, x in ((1, noisy), (2, clean)):
    m._span[seg] = (seg * 10.0, seg * 10.0 + 4.0)
    m._seg_pcm[seg] = (x, "x")
    m._candidate(seg, {"spk": "S1", "spk_conf": 0.9, "clean_ranges": [(seg * 10.0, seg * 10.0 + 4.0)]})
cands = [c[0] for c in m._cands.get("S1", [])]
check(f"noisy sentence not a candidate, clean one is (cands={cands})", cands == [2])
check("rejection counted + logged", m._reasons.get("ref_noisy") == 1 and any("参考不登记" in s for s in m.logs))
m._register_sentences()
p = m.paths.get("S1")
check("S1 registered from the clean sentence", bool(p) and os.path.exists(p))
if p:
    st = RQ.ref_stats(read_wav(p))
    check(f"written reference normalised: active {st['active']} dBFS", abs(st["active"] - RQ.target_dbfs()) < 0.7)
    check("reference quality logged", any("参考质量 register S1" in s for s in m.logs))
check("ref_log keeps both decisions", [r["ok"] for r in m.ref_log] == [False, True])

very_noisy = voice(noise_dbfs=-40.0, seed=3)            # ~12 dB: below the temporary-voice gate too
m2 = manager()
m2._span[5] = (50.0, 54.0)
m2._seg_pcm[5] = (very_noisy, "x")
check("self_ref refuses a very noisy sentence", m2.self_ref("seg_5") is None)
check("self_ref_noisy counted", m2._reasons.get("self_ref_noisy") == 1)
asked = []
m2.set_vocals_source(lambda a, b: (asked.append((a, b)), clean)[1])
sp = m2.self_ref("seg_5")
check("self_ref uses the separated vocals when available (mix noisy, vocals clean)",
      bool(sp) and asked == [(50.0, 54.0)])
if sp:
    check("self_ref reference normalised", abs(RQ.ref_stats(read_wav(sp))["active"] - RQ.target_dbfs()) < 0.7)
m2.set_vocals_source(lambda a, b: None)
m2._seg_pcm[6] = (clean, "x")
m2._span[6] = (60.0, 64.0)
check("vocals not there yet ⇒ falls back to the sentence audio", bool(m2.self_ref("seg_6")))

print("3b. 24 kHz references")
SR24 = 24000


def voice24(sec=4.0, noise_dbfs=None, seed=7):
    return CV._resample(voice(sec, noise_dbfs=noise_dbfs, seed=seed), SR, SR24)


def wav_sr(p):
    with wave.open(p, "rb") as w:
        return w.getframerate()


m3 = manager()
m3._span[7] = (70.0, 74.0)
m3._seg_pcm[7] = (noisy, "x")
m3.set_vocals_source(lambda a, b: clean, lambda a, b: voice24(b - a), SR24)
p7 = m3.self_ref("seg_7")
check("self_ref with 24 kHz vocals ⇒ 24 kHz reference", bool(p7) and wav_sr(p7) == SR24)
if p7:
    check("24 kHz reference normalised", abs(RQ.ref_stats(read_wav(p7), SR24)["active"] - RQ.target_dbfs()) < 0.7)
m3.set_vocals_source(lambda a, b: clean, lambda a, b: voice24(b - a, noise_dbfs=-40.0), SR24)
m3._span[8] = (80.0, 84.0)
check("very noisy 24 kHz vocals ⇒ refused", m3.self_ref("seg_8") is None)
m3.set_vocals_source(lambda a, b: clean, lambda a, b: voice24(b - a, noise_dbfs=-50.0), SR24)
m3._span[9] = (90.0, 94.0)
check("20-25 dB vocals ⇒ accepted as a temporary self reference (user 12-07)", bool(m3.self_ref("seg_9")))
m4 = manager()
m4.set_vocals_source(lambda a, b: clean, lambda a, b: voice24(b - a), SR24)
for seg in (2, 3):
    m4._span[seg] = (seg * 10.0, seg * 10.0 + 4.0)
    m4._seg_pcm[seg] = (clean, "x")
    m4._candidate(seg, {"spk": "S2", "spk_conf": 0.9, "clean_ranges": [(seg * 10.0, seg * 10.0 + 4.0)]})
m4._register_sentences()
check("registration with 24 kHz vocals ⇒ 24 kHz reference", wav_sr(m4.paths["S2"]) == SR24)
m5 = manager()
m5.set_vocals_source(lambda a, b: clean, lambda a, b: None, SR24)
m5._span[2] = (20.0, 24.0)
m5._seg_pcm[2] = (clean, "x")
m5._candidate(2, {"spk": "S3", "spk_conf": 0.9, "clean_ranges": [(20.0, 24.0)]})
m5._register_sentences()
check("24 kHz vocals missing ⇒ 16 kHz reference (fallback)", wav_sr(m5.paths["S3"]) == SR)
m5._embed = lambda pcm: (None if pcm is None or len(pcm) < SR else np.ones(3) / np.sqrt(3))
check("voice guard embeds a 24 kHz reference", m5._voice_emb(m4.paths["S2"]) is not None)
from ext import bg_separator as BS  # noqa: E402
rs = BS.BlockResampler(BS.SR_MODEL, BS.SR_VOC_HI, 1, block_in=4410)
check("separator 44.1 -> 24 kHz resampler: 4410 -> 2400 per block", rs.block_out == 2400 and BS.SR_VOC_HI == 24000)

print("4. session hygiene")
import time as _time  # noqa: E402
pd = tempfile.mkdtemp()


def put(name, x, sr, age_s=0.0):
    q = os.path.join(pd, name)
    with wave.open(q, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    if age_s:
        t = _time.time() - age_s
        os.utime(q, (t, t))
    return q


put("S1_1.wav", voice24(), SR24)
open(os.path.join(pd, "S1_1.wav.txt"), "w").write("t")
put("self_5.wav", voice(), SR)                                  # legacy 16 kHz
put("guard_9.wav", voice24(noise_dbfs=-45.0), SR24)            # fails the gate
put("S2_2.wav", voice24(), SR24, age_s=3600)                   # stale
open(os.path.join(pd, "orphan.wav.txt"), "w").write("t")
mp = manager()
mp.dir = pd
mp._prune_old_refs()
left = sorted(os.listdir(pd))
check(f"only the clean recent 24 kHz reference survives, as prev_ (left={left})",
      left == ["prev_S1_1.wav", "prev_S1_1.wav.txt"])
check("kept reference offered as a known voice", [os.path.basename(x) for x in mp._guard_voices] == ["prev_S1_1.wav"])
mp2 = manager()
mp2.dir = pd
mp2._prune_old_refs()
check("next session keeps prev_S1_1.wav as is", sorted(os.listdir(pd)) == left)
src = inspect.getsource(CV.CloneVoices.__init__)
check("CloneVoices.__init__ prunes instead of wiping", "_prune_old_refs()" in src and "os.remove" not in src)
from ext import engine_runtime as ER  # noqa: E402
calls = []
fake = types.ModuleType("tts_engine")


def speaker_embedding(eng, ref_wav=None, on_log=None):
    calls.append(ref_wav)
    return np.full(4, float(len(read_wav(ref_wav))), np.float32)


fake.speaker_embedding = speaker_embedding
sys.modules["tts_engine"] = fake
e = ER.RuntimeEngine.__new__(ER.RuntimeEngine)
e._tts_eng = object()
e._tts_spk_embed = np.zeros(4, np.float32)
e.on_log = lambda *_: None
ref = os.path.join(tmp, "S1_1.wav")
with wave.open(ref, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.zeros(SR, "<i2").tobytes())
a1 = e._apply_voice(ref)
a1b = e._apply_voice(ref)
n_first = len(calls)
with wave.open(ref, "wb") as w:                         # next session: same name, other speaker
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.zeros(2 * SR, "<i2").tobytes())
os.utime(ref, ns=(os.stat(ref).st_atime_ns, os.stat(ref).st_mtime_ns + 10_000_000))
a2 = e._apply_voice(ref)
check("same file ⇒ cached (one x-vector)", n_first == 1 and float(a1[0]) == float(a1b[0]))
check(f"rewritten S1_1.wav ⇒ new x-vector ({float(a1[0]):.0f} → {float(a2[0]):.0f})",
      float(a2[0]) == 2 * SR and float(a1[0]) == SR)
check("old cache entry dropped", len([k for k in e._clone_embeds if k[0] == ref]) == 1)

print("5. interim voice: lower SNR gate (user 12-07), replaced by the first clean sentence reference")
check("interim gate default 20 dB, main gate 25 dB", RQ.interim_snr_min() == 20.0 and RQ.snr_min() == 25.0)
os.environ["EXT_CLONE_REF_INTERIM_SNR_MIN_DB"] = "30"
check("interim gate never above the main gate", RQ.interim_snr_min() == 25.0)
del os.environ["EXT_CLONE_REF_INTERIM_SNR_MIN_DB"]


class _TabI(_Tab):
    def __init__(self, ticket):
        super().__init__()
        self.ticket, self.registered = ticket, []

    def registration_ticket(self, spk):
        return self.ticket, None

    def mark_registered(self, spk, a, b):
        self.registered.append(spk)


def interim_mgr(pcm):
    mi = manager()
    mi._spks = {"S1"}
    mi.tab = _TabI([(0.0, 4.0)])
    mi.br = types.SimpleNamespace(pcm_for_ranges=lambda rngs, keep=None, max_s=10.0, keep_t0=0.0: pcm)
    mi.sv = types.SimpleNamespace(MIN_S=1.0)
    mi.dir = tempfile.mkdtemp()
    return mi


mid = voice(4.0, noise_dbfs=-50.0, seed=11)               # SNR between 20 and 25 dB
st_mid = RQ.ref_stats(mid)
check(f"test signal SNR {st_mid['snr']} dB sits between the gates", 20.0 <= st_mid["snr"] < 25.0, st_mid)
mi = interim_mgr(mid)
mi._register_interim()
pi = mi.paths.get("S1")
check("20-25 dB audio becomes the interim voice", bool(pi) and os.path.exists(pi), mi.logs[-2:])
check("the same audio is still not a sentence reference", not RQ.is_clean(st_mid))
check("interim decision logged with its own gate", mi.ref_log and mi.ref_log[-1].get("snr_min") == 20.0)
mi._cands["S1"] = [(9, 4.0, clean, "x")]
mi._register_sentences()
check("first clean sentence reference replaces the interim voice",
      mi.paths.get("S1") not in (None, pi) and os.path.exists(mi.paths["S1"]), mi.logs[-2:])
bad = voice(4.0, noise_dbfs=-40.0, seed=12)               # ~12 dB: still refused
mb = interim_mgr(bad)
mb._register_interim()
check(f"very noisy audio (SNR {RQ.ref_stats(bad)['snr']} dB) is refused even as interim", "S1" not in mb.paths)

ok = all(RES)
print(f"\nRESULT: {'PASS' if ok else 'FAIL'} ({sum(RES)}/{len(RES)})")
sys.exit(0 if ok else 1)
