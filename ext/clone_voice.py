"""EXT 克隆说话人音色（reviewer 2026-11-08，用户要求接入）。

复用 v2.4 App 的同一套实现（只读引用 APP_DIR）：
  * speaker_tracker.SpeakerBridge —— ASR 侧说话人旁路（cluster v2），不阻塞定稿；
  * speaker_voice.SpeakerVoiceTable —— 按句绑定 spk、登记门槛（连续 ≥2.5 s、conf≥0.5）。
登记到的参考音频写成 wav（用户 11-08：克隆音色允许落盘），路径交给 TTS：
CUDA 边车用 set_ref_audio(path)，NPU 用 speaker x-vector。
标签/音色没到 ⇒ 返回 None ⇒ 调用方用预设 A（10-28 方案 A：TTS 不等说话人）。
"""
from __future__ import annotations

import os
import threading
import time
import wave
from typing import Optional

import numpy as np

from . import clone_ref_quality as RQ

SR = 16000
KEEP_S = 90.0
# 11-09 A/B: ICL reference = ONE whole sentence of 4.0-7.0 s. >= 8.7 s or 2 concatenated sentences
#   (6.9 s) => the model speaks English / pinyin-accented Chinese (CER 0.34-0.87);
#   < 4 s => similarity only at x-vector level.
REF_FIRST_S = 4.0      # shortest sentence accepted as ICL reference
REF_MAX_S = 7.0        # longest sentence accepted as ICL reference
REF_UPGRADE_GAIN = 1.0 # one upgrade to a sentence >= cur + 1.0 s, then frozen
# 11-09 user run: ICL references from real audio hit the frame cap in 22/60 calls (noise, garbled,
#   backlog) => x-vector clone by default; ICL only with EXT_CLONE_ICL=1.
CLONE_ICL = os.environ.get("EXT_CLONE_ICL", "0").strip() == "1"
XV_FIRST_S = 3.0       # x-vector speaker reference: first at >= 3 s of clean labelled sentences
XV_UPGRADE_S = 8.0     # one upgrade at >= 8 s, then frozen
XV_MAX_S = 10.0
XV_UPGRADE = os.environ.get("EXT_CLONE_XV_UPGRADE", "0").strip() == "1"   # 11-10: 0 = keep the first reference
# 11-09 user: "timbre keeps adjusting; the first one was closest" => anchor on the first good dub
CLONE_ANCHOR = os.environ.get("EXT_CLONE_ANCHOR", "0").strip() == "1"   # off until measured
ANCHOR_MIN_S, ANCHOR_MAX_S = 4.0, 7.0
ANCHOR_MIN_CHARS = 12
ANCHOR_SEC_PER_CHAR = (0.17, 0.32)      # natural Chinese speaking rate (rejects runaway / clipped)
SELF_REF_MIN_S = 1.5   # sentence-own-audio x-vector clone (before the speaker has a voice)
SELF_REF_MIN_VOICED_S = 1.5   # v0.4.17: was 1.0 - user 11-17 run: self_0 (3.5 s, ~1.2 s voiced, mostly music/noise,
                              #   cos 0.12 to the real speaker) became the voice for every sentence


def _resample(x, sr_in: int, sr_out: int):
    if sr_in == sr_out:
        return np.asarray(x, dtype=np.float32)
    try:
        from math import gcd
        from scipy.signal import resample_poly
        g = gcd(int(sr_in), int(sr_out))
        return resample_poly(x, int(sr_out) // g, int(sr_in) // g).astype(np.float32)
    except Exception:
        n = int(round(len(x) * sr_out / float(sr_in)))
        return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def voiced_seconds(pcm, sr: int = SR) -> float:
    """v0.4.12: seconds of pitched (voiced) frames, 40 ms window / 10 ms hop, F0 70-400 Hz,
    RMS > 0.02 and autocorrelation peak > 0.35. Silence / music / noise => ~0."""
    x = np.asarray(pcm, dtype=np.float32).reshape(-1)
    fr, hop = int(0.04 * sr), int(0.01 * sr)
    lo, hi = int(sr / 400), int(sr / 70)
    n = 0
    for i in range(0, max(0, x.size - fr), hop):
        f = x[i:i + fr] - x[i:i + fr].mean()
        e = float(np.dot(f, f))
        if e < fr * 0.0004:
            continue
        ac = np.correlate(f, f, "full")[fr - 1:]
        if float(ac[lo:hi].max()) > 0.35 * e:
            n += 1
    return n * hop / float(sr)
# 11-09 speaker-change split (calibrated on dialog3 tight/normal: 24/32 change segments cut, 0/66 false)
def f0_median(pcm, sr: int = SR) -> Optional[float]:
    """v0.4.20: median F0 (Hz) of the pitched frames of a sentence, or None.
    40 ms frames, 10 ms hop, 70-400 Hz, frame RMS > 0.1 x the sentence's loudest frame, normalized
    autocorrelation peak > 0.5. Octave-safe: the SMALLEST lag whose peak is within 90 % of the best is
    taken (a female voice must not read as half its pitch)."""
    x = np.asarray(pcm, dtype=np.float64).reshape(-1)
    fr, hop = int(0.04 * sr), int(0.01 * sr)
    lo, hi = int(sr / 400), int(sr / 70)
    if x.size < fr + hi:
        return None
    n = (x.size - fr - hi) // hop
    if n <= 0:
        return None
    idx = np.arange(fr + hi)[None, :] + hop * np.arange(n)[:, None]
    seg = x[idx]
    seg = seg - seg.mean(axis=1, keepdims=True)
    rms = np.sqrt(np.mean(seg[:, :fr] ** 2, axis=1))
    keep = rms > 0.1 * float(rms.max() + 1e-12)
    f0s = []
    nfft = 1
    while nfft < 2 * (fr + hi):
        nfft *= 2
    for k in np.where(keep)[0]:
        w = seg[k]
        sp = np.fft.rfft(w, nfft)
        ac = np.fft.irfft(sp * np.conj(sp), nfft)[:hi + 1]
        if ac[0] <= 0:
            continue
        r = ac[lo:hi + 1] / ac[0]
        best = float(r.max())
        if best < 0.5:
            continue
        cand = np.where(r >= 0.9 * best)[0]
        f0s.append(sr / float(lo + int(cand[0])))
    if len(f0s) < GENDER_MIN_VOICED_FRAMES:
        return None
    return float(np.median(f0s))


def gender_of(f0) -> Optional[str]:
    if f0 is None:
        return None
    if f0 <= GENDER_MALE_MAX_HZ:
        return "m"
    if f0 >= GENDER_FEMALE_MIN_HZ:
        return "f"
    return None


def split_by_gender(buf, segs, sr: int = SR, min_piece_s: float = 1.0, hold_s: float = 1.0):
    """v0.4.21 (user 11-24: short sentences of the other gender inside one segment kept the wrong voice).
    With music under the speech the cutter often has no silence and makes fixed-length segments that span a
    speaker turn (one segment = one dub = one voice). Split a segment where the pitch gender flips and the new
    gender holds for >= hold_s (after >= hold_s of the old one); cut at the quietest 20 ms within +-0.3 s.
    Pieces stay >= min_piece_s. Unclear gender (between thresholds / unvoiced) never causes a split."""
    out = []
    win, hop = int(1.0 * sr), int(0.5 * sr)
    need = int(round(hold_s / 0.5))
    for s0, s1 in segs:
        if s1 - s0 < 2 * int(min_piece_s * sr) + win:
            out.append((s0, s1))
            continue
        x = np.asarray(buf[s0:s1], dtype=np.float32)
        gs = []
        for i in range(0, max(1, x.size - win + 1), hop):
            gs.append(gender_of(f0_median(x[i:i + win], sr)))
        cuts, cur, run_old, k = [], None, 0, 0
        while k < len(gs):
            g = gs[k]
            if g is None:
                k += 1
                continue
            if cur is None or g == cur:
                run_old = run_old + 1 if g == cur else 1
                cur = g
                k += 1
                continue
            j = k                                  # g != cur: does the new gender hold?
            while j < len(gs) and gs[j] in (g, None):
                j += 1
            held = sum(1 for q in gs[k:j] if q == g)
            if run_old >= need and held >= need:
                c = k * hop + win // 2             # centre of the first window of the new gender ~ change
                c = max(int(min_piece_s * sr), min(x.size - int(min_piece_s * sr), c - win // 4))
                lo, hi = max(0, c - int(0.3 * sr)), min(x.size, c + int(0.3 * sr))
                fr = int(0.02 * sr)
                if hi - lo > 2 * fr:
                    e = [float(np.mean(x[t:t + fr] ** 2)) for t in range(lo, hi - fr, fr // 2)]
                    c = lo + int(np.argmin(e)) * (fr // 2) + fr // 2
                if not cuts or c - cuts[-1] >= int(min_piece_s * sr):
                    cuts.append(c)
                cur, run_old = g, held
                k = j
            else:
                k += 1
        prev = s0
        for c in cuts:
            if (s0 + c) - prev >= int(min_piece_s * sr) and s1 - (s0 + c) >= int(min_piece_s * sr):
                out.append((prev, s0 + c))
                prev = s0 + c
        out.append((prev, s1))
    return out


SPLIT_MIN_SEG_S = 3.2
SPLIT_WIN_S = (1.6, 2.0, 2.5)
SPLIT_MIN_SIM = 0.30
SPLIT_MIN_MARGIN = 0.10
# v0.4.15 (user 11-15: a new speaker was dubbed with the previous speaker's voice for ~10 s, and in a
#   second run the diarizer never opened S2 at all): voice guard. Before a sentence is dubbed, its own
#   audio is embedded and compared with the chosen voice's reference. Calibrated 11-15 with the EXT
#   wespeaker encoder on CC/Mike/Lisa 2-4.5 s chunks: same speaker cos min 0.51 (p5 0.59), different
#   speakers max 0.26 (p95 0.20) => 0.40 sits in the gap. Only sentences >= 2 s (>= 1 s voiced) decide.
GUARD = os.environ.get("EXT_CLONE_GUARD", "1").strip() != "0"
GUARD_SAME_SIM = 0.40
GUARD_MIN_S = 2.0          # sentence length that may decide (calibration chunks were 2-4.5 s)
GUARD_MIN_VOICED_S = 1.0
GUARD_MAX_VOICES = 8
GUARD_MAX_PENDING = 4         # v0.4.18: unconfirmed one-sentence candidates kept
GENDER_GATE = os.environ.get("EXT_CLONE_GENDER_GATE", "1").strip() != "0"
GENDER_MALE_MAX_HZ = 155.0      # median F0 ≤ ⇒ male; ≥ GENDER_FEMALE_MIN_HZ ⇒ female; between ⇒ unknown (no action)
GENDER_FEMALE_MIN_HZ = 190.0      # calibrated 11-24: session refs male 122/125 Hz, female 250 Hz; male preset B 136/162 Hz
GENDER_MIN_VOICED_FRAMES = 15   # ≥ 0.15 s of pitched frames to judge at all
NEAREST_MIN_SIM = 0.40      # v0.4.15: was 0.25 (different speakers reach 0.26 => a man matched the only woman)


def _seg_int(seg_id) -> int:
    return int(str(seg_id).rsplit("_", 1)[-1])


class CloneVoices:
    def __init__(self, on_log=print):
        from .engine_runtime import _ensure_app_on_path
        _ensure_app_on_path()
        import speaker_tracker
        import speaker_voice
        self._log = on_log
        self.sv = speaker_voice
        # 12-06 (user): speaker models may run on the CPU (EXT_SPK_DEVICE), ASR/Demucs stay on GPU.0
        from .config import spk_device, spk_seg_device
        self.spk_device, self.spk_seg_device = spk_device(), spk_seg_device()
        self.br = speaker_tracker.SpeakerBridge(
            on_log=lambda m: on_log("[spk] %s" % m), enabled=True,
            device=self.spk_device, seg_device=self.spk_seg_device)
        on_log("[spk] 说话人模型设备：嵌入 %s、分段 %s" % (self.spk_device, self.spk_seg_device))
        self._fin_t = {}               # seg -> time.monotonic() when handed to the bypass (label latency)
        self.label_lat = {}            # seg -> seconds from hand-over to the first real bypass label
        self.first_label = None        # (seg, spk, latency_s, monotonic) of the session's first real label
        self.tab = speaker_voice.SpeakerVoiceTable(
            on_event=lambda k, p: on_log("[spk] %s %s" % (k, p)))
        self._lock = threading.Lock()
        self._pump_lock = threading.Lock()
        self._buf = np.zeros(0, dtype=np.float32)
        self._buf_t0 = 0.0
        self._spks = set()
        self._reg_key = {}
        self.paths = {}
        self._latest = None
        self._span = {}
        self._reasons = {}
        self._seg_pcm = {}       # seg -> (pcm16k float32, ASR text), last 80 sentences
        self._cands = {}         # spk -> [(seg, dur, pcm, text)] reference-quality sentences
        self._ref_dur = {}
        self._upgraded = {}
        self.dir = os.path.join(os.environ.get("LOCALAPPDATA", "."),
                                "LiveDubEXT", "clone_voices")
        os.makedirs(self.dir, exist_ok=True)
        self._log = on_log
        self._reasons = {}
        # G-093 (G-101 3): no longer wipe everything at session start - a page reload / bridge reconnect
        #   lost the clean voices it had just built. Only stale (> EXT_CLONE_REF_KEEP_MIN), legacy 16 kHz or
        #   gate-failing references are removed; the rest come back as known voices (prev_*.wav).
        self._prune_old_refs()
        self.n_reg = 0
        self._vocals_fn = None         # G-093: bridge.vocals_slice (separated vocals) when bg-keep is on
        self.ref_log = []              # G-093: quality of every reference considered (floor / SNR / gain)
        try:
            self.br.ensure_started()
        except Exception as e:
            on_log("[spk] 旁路启动失败（克隆回落预设 A）：%s" % e)
        # 11-08 test 5: all clone work on its own thread (never in the ASR stage / GPU lock)
        import queue as _queue
        self._q = _queue.Queue()
        self._unlabelled = {}          # seg -> time.monotonic() when finalized by ASR
        self._provisional = set()      # v0.4.28: segs whose label is only the provisional nearest guess
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._worker, name="clone-voices", daemon=True)
        self._th.start()

    # ── ASR 线程：每段定稿后调用 ──────────────────────────────
    def on_segment(self, seg_id, audio, t_start: float, t_end: float, text: str = "") -> None:
        a = np.asarray(audio)
        if a.dtype == np.int16:
            a = a.astype(np.float32) / 32768.0
        a = a.astype(np.float32).reshape(-1)
        with self._lock:
            self._buf = np.concatenate((self._buf, a))[-int(KEEP_S * SR):]
            self._buf_t0 = float(t_end) - self._buf.size / float(SR)
        # v0.4.15: span/audio known right away - the TTS stage (voice guard) can reach this
        #   sentence before the clone thread has dequeued it (acceptance 11-15: guard saw no audio)
        _s = _seg_int(seg_id)
        self._span[_s] = (float(t_start), float(t_end))
        self._seg_pcm[_s] = (a, str(text or ""))
        self._q.put((_seg_int(seg_id), a, float(t_start), float(t_end), str(text or "")))

    def _worker(self) -> None:
        import queue as _queue, time as _t
        while not self._stop.is_set():
            try:
                seg, a, t_start, t_end, text = self._q.get(timeout=0.25)
            except _queue.Empty:
                seg = None
            try:
                if seg is not None:
                    self._span[seg] = (t_start, t_end)
                    self.br.feed(a, t_end)
                    self._unlabelled[seg] = _t.monotonic()
                    self._fin_t[seg] = self._unlabelled[seg]
                    if len(self._fin_t) > 400:
                        self._fin_t.pop(next(iter(self._fin_t)))
                    self._seg_pcm[seg] = (a, text)
                    if len(self._seg_pcm) > 80:
                        self._seg_pcm.pop(next(iter(self._seg_pcm)))
                    self._handle(seg, self.br.on_final(seg, t_start, t_end))
                    # 11-08 test 6: provisional label right away (bypass label arrives 2-8 s later
                    #   and overrides it); stricter threshold than the final fallback.
                    if not self.tab.spk_of(seg):
                        _p = self._nearest(seg, min_sim=0.4)
                        if _p:
                            self.tab.note_final(seg, _p, [], spk_conf=0.2)
                            self.__dict__.setdefault("_provisional", set()).add(seg)
                            self._reasons["provisional"] = self._reasons.get("provisional", 0) + 1
                self._pump()
                if self.__dict__.get("_split_enc") is None:
                    self._split_encoder()          # compile here, never on the receive thread
                # still unlabelled 6 s after ASR (bypass pending / refused) => nearest speaker
                now = _t.monotonic()
                for sg, ts in list(self._unlabelled.items()):
                    if self.tab.spk_of(sg):
                        self._unlabelled.pop(sg, None)
                    elif now - ts > 6.0:
                        self._unlabelled.pop(sg, None)
                        self._fallback(sg, "timeout")
            except Exception as e:
                self._log("[spk] 克隆线程异常：%s" % e)

    def _handle(self, seg, r) -> None:
        if not r:
            return
        if r.get("spk"):
            self._note(seg, r["spk"], r.get("spk_conf"), r.get("clean_ranges"))
            self._reasons["label"] = self._reasons.get("label", 0) + 1
            self._candidate(seg, r)
            return
        if r.get("pending"):
            return
        self._unlabelled.pop(seg, None)
        self._fallback(seg, str(r.get("reason") or "none"))

    def _fallback(self, seg, why) -> None:
        self.__dict__.setdefault("_provisional", set()).discard(seg)      # v0.4.28: final answer, no real label is coming
        self._reasons[why] = self._reasons.get(why, 0) + 1
        spk = self._nearest(seg)
        if spk:
            self._reasons["fallback"] = self._reasons.get("fallback", 0) + 1
            # bind only (no clean ranges, low conf) => never seeds/refines a voice registration
            self.tab.note_final(seg, spk, [], spk_conf=0.2)
        n = sum(v for k, v in self._reasons.items() if k != "fallback")
        if n and n % 20 == 0:
            self._log("[spk] 标签来源统计：%s" % self._reasons)

    def _candidate(self, seg, r) -> None:
        """A whole sentence usable as clone reference: bypass label (not fallback), conf >= 0.5,
        clean speech covers >= 80 % of it, 1.5-12 s, and we still hold its audio + ASR text."""
        try:
            span = self._span.get(seg); item = self._seg_pcm.get(seg)
            if not span or not item or not item[1].strip():
                return
            dur = span[1] - span[0]
            cover = sum(max(0.0, float(b) - float(a))
                        for a, b in (r.get("clean_ranges") or [])) / max(dur, 1e-6)
            if float(r.get("spk_conf") or 0) < 0.5 or cover < 0.7 or not (
                    1.5 <= dur <= (REF_MAX_S if CLONE_ICL else XV_MAX_S)):
                return
            # G-093: a noisy sentence never becomes (part of) a reference - wait for a cleaner one
            if not self._ref_gate(item[0], "sentence", "%s/%d" % (r["spk"], seg)):
                return
            self._cands.setdefault(r["spk"], []).append((seg, dur, item[0], item[1].strip()))
        except Exception as e:
            self._log("[spk] 参考句记录失败：%s" % e)

    # ── G-093: reference quality ─────────────────────────────────────────────
    def set_vocals_source(self, fn, fn_hi=None, sr_hi: int = 24000) -> None:
        """fn(t0, t1) -> separated vocals (16 kHz float32) or None; fn_hi the same at sr_hi (24 kHz).
        References are written from the high-rate vocals when they are there (the TTS speaker encoder
        works on a 24 kHz mel up to 12 kHz; a 16 kHz reference has nothing above 8 kHz)."""
        self._vocals_fn = fn
        self._vocals_hi_fn = fn_hi
        self._sr_hi = int(sr_hi)

    def _hi_for(self, spans):
        """(high-rate vocals for these spans with 0.2 s gaps, sr) or None if any part is missing."""
        fn = self.__dict__.get("_vocals_hi_fn")
        if fn is None or not spans or any(sp is None for sp in spans):
            return None
        sr = self.__dict__.get("_sr_hi", 24000)
        parts = []
        for sp in spans:
            try:
                x = fn(sp[0], sp[1])
            except Exception:
                x = None
            if x is None:
                return None
            parts.append(np.asarray(x, dtype=np.float32).reshape(-1))
        gap = np.zeros(int(0.2 * sr), dtype=np.float32)
        return np.concatenate([y for x in parts for y in (x, gap)])[:-gap.size], sr

    def _prune_old_refs(self) -> None:
        """Session start: keep clean 24 kHz references younger than EXT_CLONE_REF_KEEP_MIN (renamed prev_*,
        offered as known voices to the guard), delete everything else."""
        keep_s = 60.0 * RQ.keep_min()
        now = time.time()
        kept = []
        for f in sorted(os.listdir(self.dir), key=lambda f: os.path.getmtime(os.path.join(self.dir, f))):
            p = os.path.join(self.dir, f)
            if not f.endswith(".wav"):
                continue
            ok = False
            try:
                if keep_s > 0 and now - os.path.getmtime(p) <= keep_s:
                    with wave.open(p, "rb") as w:
                        sr = w.getframerate()
                        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768.0
                    ok = sr >= 24000 and RQ.is_clean(RQ.ref_stats(x, sr))
            except Exception:
                ok = False
            if not ok:
                for q in (p, p + ".txt"):
                    try:
                        os.remove(q)
                    except OSError:
                        pass
                continue
            q = p if f.startswith("prev_") else os.path.join(self.dir, "prev_" + f)
            try:
                if q != p:
                    os.replace(p, q)
                    if os.path.exists(p + ".txt"):
                        os.replace(p + ".txt", q + ".txt")
                kept.append(q)
            except OSError:
                pass
        for f in os.listdir(self.dir):                # transcripts without their wav
            if f.endswith(".txt") and not os.path.exists(os.path.join(self.dir, f[:-4])):
                try:
                    os.remove(os.path.join(self.dir, f))
                except OSError:
                    pass
        for q in kept[:-GUARD_MAX_VOICES] if len(kept) > GUARD_MAX_VOICES else []:
            try:
                os.remove(q)
            except OSError:
                pass
        self._guard_voices = kept[-GUARD_MAX_VOICES:]
        self._reasons["ref_kept_prev"] = len(self._guard_voices)
        if self._guard_voices:
            self._log("[spk] 保留上次会话的合格参考 %d 个（%.0f 分钟内、24 kHz、过 SNR 门槛）：%s" % (
                len(self._guard_voices), keep_s / 60.0,
                ", ".join(os.path.basename(k) for k in self._guard_voices)))

    def _ref_gate(self, pcm, kind: str, who: str, sr: int = SR, snr_db=None) -> bool:
        """Relative SNR (optional floor) gate for a would-be reference. Logs and counts every decision.
        snr_db: lower limit for the interim voice (RQ.interim_snr_min, user 12-07)."""
        st = RQ.ref_stats(pcm, sr)
        ok = RQ.is_clean(st, snr_db)
        log = self.__dict__.setdefault("ref_log", [])
        log.append(dict(kind=kind, who=who, ok=bool(ok), **(st or {})))
        if snr_db is not None:
            log[-1]["snr_min"] = snr_db
        if len(log) > 2000:
            del log[:1000]
        r = self.__dict__.setdefault("_reasons", {})
        k = "ref_clean" if ok else "ref_noisy"
        r[k] = r.get(k, 0) + 1
        if not ok:
            self._log("[spk] 参考不登记（%s %s）：%s" % (kind, who, RQ.why_noisy(st, snr_db)))
        return ok

    def _write_ref(self, path, pcm, kind: str, who: str, sr: int = SR) -> dict:
        """Normalise (G-093) and write a mono reference wav (16 kHz, or 24 kHz from the vocals)."""
        x = np.asarray(pcm, dtype=np.float32).reshape(-1)
        st = RQ.ref_stats(x, sr)
        y, g = RQ.normalize(x, sr, st)
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(sr))
            w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
        st = dict(st or {}, gain=g)
        r = self.__dict__.setdefault("_reasons", {})
        r["ref_written"] = r.get("ref_written", 0) + 1
        k = "ref_%dk" % (int(sr) // 1000)
        r[k] = r.get(k, 0) + 1
        self._log("[spk] 参考质量 %s %s：底噪 %s dBFS、SNR %s dB、语音电平 %s dBFS、增益 %+.1f dB、%d Hz => %s" % (
            kind, who, st.get("floor"), st.get("snr"), st.get("active"), g, int(sr), os.path.basename(path)))
        return st

    def _register_sentences(self) -> None:
        """11-08 test 6: reference = whole clean sentences + their transcript (ICL clone).
        Frozen: first at >= REF_FIRST_S, one upgrade at >= REF_UPGRADE_S, then never changes
        (each new reference changed the timbre - user heard the same speaker drift)."""
        for spk, cands in list(self._cands.items()):
            cur = self._ref_dur.get(spk, 0.0)      # ICL reference seconds (interim = 0)
            if cur > 0 and (self._upgraded.get(spk) or
                            (CLONE_ICL and cur + REF_UPGRADE_GAIN > REF_MAX_S) or
                            (not CLONE_ICL and (cur >= XV_UPGRADE_S or not XV_UPGRADE))):
                continue
            if CLONE_ICL:
                # one sentence only (concatenated references broke the Chinese pronunciation)
                ok = [c for c in cands if REF_FIRST_S <= c[1] <= REF_MAX_S]
                if not ok:
                    continue
                best = max(ok, key=lambda c: (c[1], c[0]))
                need = REF_FIRST_S if cur <= 0 else cur + REF_UPGRADE_GAIN
                if best[1] < need:
                    continue
                pick, acc = [best], best[1]
            else:
                # x-vector: most recent clean sentences up to XV_MAX_S
                pick, acc = [], 0.0
                for c in reversed(cands):
                    if acc + c[1] > XV_MAX_S and pick:
                        break
                    pick.append(c); acc += c[1]
                pick.reverse()
                need = XV_FIRST_S if cur <= 0 else XV_UPGRADE_S
                if acc < need or (cur > 0 and acc < cur + 2.0):
                    continue
            gap = np.zeros(int(0.2 * SR), dtype=np.float32)
            pcm = np.concatenate([x for c in pick for x in (c[2], gap)])[:-gap.size]
            text = " ".join(c[3] for c in pick)
            refined = spk in self.paths
            self.n_reg += 1
            path = os.path.join(self.dir, "%s_%d.wav" % (spk, self.n_reg))
            _hi = self._hi_for([self._span.get(c[0]) for c in pick])
            if _hi is not None:
                self._write_ref(path, _hi[0], "register", spk, sr=_hi[1])
            else:
                self._write_ref(path, pcm, "register", spk)
            if CLONE_ICL:
                with open(path + ".txt", "w", encoding="utf-8") as f:
                    f.write(text)
            elif os.path.exists(path + ".txt"):
                os.remove(path + ".txt")
            if cur > 0:
                self._upgraded[spk] = True
            self._ref_dur[spk] = acc
            self.tab.mark_embedded(spk, refined=refined)
            self.paths[spk] = path
            self._latest = spk
            self._log("[spk] %s 音色%s（整句 %d 句 %.1f s%s）" % (
                spk, "升级" if refined else "已登记", len(pick), acc,
                " + 文本，ICL" if CLONE_ICL else "，x-vector"))

    def _nearest(self, seg, min_sim: float = 0.2) -> Optional[str]:
        """11-08 test 4: the bypass leaves not-clean / overlap / too-long sentences unlabelled
        (42/57 in the user run) and they inherited the previous speaker's voice (man dubbed with a
        woman's voice). Embed the sentence and take the nearest existing speaker centroid."""
        span = self._span.get(seg)
        tr = getattr(self.br, "_tracker", None)
        if not span or tr is None or getattr(tr, "_enc", None) is None or getattr(tr, "_clu", None) is None:
            return None
        with self._lock:
            buf, t0 = self._buf, self._buf_t0
        i0 = int((span[0] - t0) * SR); i1 = int((span[1] - t0) * SR)
        if i0 < 0 or i1 > buf.size or i1 - i0 < int(1.0 * SR):
            return None
        pcm = buf[i0:i1]
        if pcm.size > int(6.0 * SR):            # encoder has a compiled upper bound; middle 6 s
            m = (pcm.size - int(6.0 * SR)) // 2
            pcm = pcm[m:m + int(6.0 * SR)]
        try:
            with tr._lock:
                v = np.asarray(tr._enc.embed(pcm, SR), dtype=np.float64).reshape(-1)
                clu = tr._clu
                cents = list(clu.centroids)
                labels = [clu._label(k) for k in range(len(cents))]
        except Exception as e:
            self._log("[spk] 兜底标签失败：%s" % e)
            return None
        if not cents:
            return None
        v = v / (np.linalg.norm(v) + 1e-9)
        sims = [float(np.dot(v, np.asarray(c).reshape(-1))) for c in cents]
        k = int(np.argmax(sims))
        return labels[k] if sims[k] >= min_sim else None

    def _note(self, seg, spk, conf, ranges) -> None:
        self.__dict__.setdefault("_provisional", set()).discard(seg)      # v0.4.28: real bypass label
        self._note_label_latency(seg, spk)
        self._spks.add(spk)
        self.tab.note_final(seg, spk, ranges or [], spk_conf=conf)

    def _note_label_latency(self, seg, spk) -> None:
        """12-06: seconds from handing the sentence to the bypass until its first real label."""
        import time as _t
        t = self.__dict__.get("_fin_t", {}).get(seg)
        lat = self.__dict__.setdefault("label_lat", {})
        if t is None or seg in lat:
            return
        now = _t.monotonic()
        lat[seg] = now - t
        if len(lat) > 2000:
            lat.pop(next(iter(lat)))
        if self.__dict__.get("first_label") is None:
            self.first_label = (seg, spk, lat[seg], now)
            self._log("[spk] 首个真实标签：段 %s 标签=%s（媒体 %.1f s；交给旁路后 %.2f s）"
                      % (seg, spk, seg / float(SR), lat[seg]))

    def label_stats(self) -> dict:
        """12-06: device + real-label latency summary for the bridge stats."""
        v = sorted((self.__dict__.get("label_lat") or {}).values())
        q = (lambda p: round(v[min(len(v) - 1, int(p * (len(v) - 1) + 0.5))], 3) if v else None)
        fl = self.__dict__.get("first_label")
        return {"device": getattr(self, "spk_device", None), "seg_device": getattr(self, "spk_seg_device", None),
                "n_labels": len(v), "lat_p50": q(0.5), "lat_p90": q(0.9), "lat_max": (round(v[-1], 3) if v else None),
                "first_label_seg": (fl[0] if fl else None),
                "first_label_media_s": (round(fl[0] / float(SR), 2) if fl else None),
                "first_label_lat_s": (round(fl[2], 3) if fl else None)}

    def pump(self) -> None:
        """kept for callers; the clone thread pumps continuously."""
        return None

    def _pump(self) -> None:
        try:
            for seg, r in self.br.poll_results() or []:
                self._handle(seg, r)
            for seg, spk, conf, ranges in self.br.retry_pending() or []:
                if spk:
                    self._note(seg, spk, conf, ranges)
        except Exception as e:
            self._log("[spk] 取标签失败：%s" % e)
        try:
            self._register_sentences()
        except Exception as e:
            self._log("[spk] 登记失败（沿用已有音色）：%s" % e)

    def _register_interim(self) -> None:
        """Interim x-vector voice from the bypass clean ranges (App gate: >= 2.5 s continuous,
        conf >= 0.5) for speakers that have no voice yet; replaced once by the ICL reference."""
        for spk in list(self._spks):
            if spk in self.paths:
                continue
            rngs, key = self.tab.registration_ticket(spk)
            if not rngs:
                continue
            with self._lock:
                buf, t0 = self._buf, self._buf_t0
            pcm = self.br.pcm_for_ranges(rngs, keep=buf, max_s=10.0, keep_t0=t0)
            if pcm is None or pcm.size < int(self.sv.MIN_S * SR):
                continue
            # user 12-07: ~21 s on the preset voice is too long - the interim voice takes a reference
            #   at >= EXT_CLONE_REF_INTERIM_SNR_MIN_DB (20); _register_sentences replaces it with the
            #   first clean (>= 25 dB) sentence reference (interim _ref_dur = 0 => not frozen)
            if not self._ref_gate(pcm, "interim", spk, snr_db=RQ.interim_snr_min()):
                continue
            self.n_reg += 1
            path = os.path.join(self.dir, "%s_%d.wav" % (spk, self.n_reg))
            self._write_ref(path, pcm, "interim", spk)
            a, b = rngs[0]
            self.tab.mark_registered(spk, a, b)
            self.tab.mark_embedded(spk, refined=False)
            self.paths[spk] = path
            self._latest = spk
            self._log("[spk] %s 临时音色（x-vector，%.1f s 干净段；整句 ICL 参考就绪后替换）"
                      % (spk, pcm.size / float(SR)))

    # ── TTS 线程：合成前调用 ──────────────────────────────────
    def note_audio(self, seg_id, audio, t_start: float, t_end: float, text: str = "") -> None:
        """v0.4.20: make this sentence's audio known right away (label fallback / gender gate at TTS
        time) without feeding the bypass or registering anything. on_segment() later replaces it."""
        a = np.asarray(audio)
        if a.dtype == np.int16:
            a = a.astype(np.float32) / 32768.0
        s = _seg_int(seg_id)
        self._span.setdefault(s, (float(t_start), float(t_end)))
        if s not in self._seg_pcm:
            self._seg_pcm[s] = (a.astype(np.float32).reshape(-1), str(text or ""))

    def _voice_paths(self) -> list:
        out = [p for p in self.paths.values() if p and os.path.exists(p)]
        for p in getattr(self, "_guard_voices", []) or []:
            if p and os.path.exists(p) and p not in out:
                out.append(p)
        return out

    def _nearest_voice(self, seg: int, paths=None, min_sim: float = NEAREST_MIN_SIM):
        """v0.4.20: nearest registered voice by the sentence's own embedding (needs no bypass
        centroids — exactly the case when labels are missing). Returns (path, sim) or (None, best)."""
        e = self._embed(self._seg_audio(seg))
        if e is None:
            return None, None
        best, best_p = -1.0, None
        for p in (paths if paths is not None else self._voice_paths()):
            v = self._voice_emb(p)
            if v is None:
                continue
            sim = float(np.dot(e, v))
            if sim > best:
                best, best_p = sim, p
        return (best_p, best) if best_p is not None and best >= min_sim else (None, best)

    def _gender_of_path(self, path) -> Optional[str]:
        cache = self.__dict__.setdefault("_vgender", {})
        if path in cache:
            return cache[path]
        g = None
        try:
            with wave.open(path, "rb") as w:
                x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768.0
                sr = w.getframerate()
            g = gender_of(f0_median(x, sr))
        except Exception:
            g = None
        cache[path] = g
        return g

    def _preset_path(self) -> Optional[str]:
        try:
            import tts_engine as _te
            p = _te.preset_voice_path()
            return p if p and os.path.exists(p) else None
        except Exception:
            return None

    def gender_gate(self, seg_id, voice: Optional[str]):
        """v0.4.20 (user 11-24: male/female switches were dubbed with the previous speaker's voice).
        If the sentence clearly has the other gender than `voice`, switch to the most similar registered
        voice of the sentence's gender; none ⇒ clone from this sentence; can't ⇒ keep. Returns
        (voice, reason)."""
        if not GENDER_GATE or not voice:
            return voice, None
        seg = _seg_int(seg_id)
        pcm = self._seg_audio(seg)
        if pcm is None:
            return voice, None
        gs = gender_of(f0_median(pcm))
        if gs is None:
            return voice, None
        vpath = voice if os.path.exists(str(voice)) else (self._preset_path() if str(voice) == "A" else None)
        gv = self._gender_of_path(vpath) if vpath else None
        if gv is None or gv == gs:
            return voice, None
        r = self._reasons
        same = [p for p in self._voice_paths() if self._gender_of_path(p) == gs]
        if same:
            p, sim = self._nearest_voice(seg, paths=same, min_sim=-1.0)
            if p:
                r["gender_switch"] = r.get("gender_switch", 0) + 1
                self._log("[spk] 段 %d 性别守门：句子=%s、音色 %s=%s ⇒ 改用同性别最像的 %s（%.2f）" % (
                    seg, gs, os.path.basename(str(voice)), gv, os.path.basename(p), sim if sim is not None else -1))
                return p, "gender_switch"
        own = self.self_ref(seg_id)
        if own:
            r["gender_selfref"] = r.get("gender_selfref", 0) + 1
            self._log("[spk] 段 %d 性别守门：句子=%s、音色 %s=%s、没有同性别已登记音色 ⇒ 用本句自己克隆" % (
                seg, gs, os.path.basename(str(voice)), gv))
            return own, "gender_selfref"
        r["gender_keep"] = r.get("gender_keep", 0) + 1
        return voice, None

    def voice_for(self, seg_id, wait: float = 0.0) -> Optional[str]:
        import time as _t
        end = _t.perf_counter() + max(0.0, wait)
        _waited = wait > 0
        _pvs = self.__dict__.setdefault("_provisional", set())
        while True:
            spk = self.tab.voice_for_sentence(_seg_int(seg_id))
            # v0.4.28: a provisional label (nearest speaker, set right after ASR) is only a guess -
            #   while there is wait budget left, keep waiting for the real bypass label
            _prov = _waited and _seg_int(seg_id) in _pvs and _t.perf_counter() < end
            if spk and spk in self.paths and not _prov:
                if _waited:
                    self._reasons["wait_hit"] = self._reasons.get("wait_hit", 0) + 1
                return self.paths[spk]
            if _t.perf_counter() >= end:
                break
            # v0.4.28: a real label is here but that speaker has no registered voice yet => waiting
            #   longer does not help (the caller clones from the sentence's own audio)
            if _waited and spk and _seg_int(seg_id) not in _pvs:
                break
            _t.sleep(0.2)
        if _waited:
            self._reasons["wait_miss"] = self._reasons.get("wait_miss", 0) + 1
            # v0.4.28: wait used up while only the provisional guess was there => use it (as before)
            spk = self.tab.voice_for_sentence(_seg_int(seg_id))
            if spk and spk in self.paths:
                return self.paths[spk]
        # 11-08 self-test: still no label => embed this sentence now and take the nearest
        #   registered speaker (inheriting the previous sentence's voice gave the first sentence
        #   of every new turn the previous speaker's voice).
        if not self.tab.spk_of(_seg_int(seg_id)):
            spk = self._nearest(_seg_int(seg_id), min_sim=NEAREST_MIN_SIM)
            if spk and spk in self.paths:
                self._reasons["tts_nearest"] = self._reasons.get("tts_nearest", 0) + 1
                return self.paths[spk]
            # v0.4.20: the bypass tracker often has no centroids (no labels at all) ⇒ compare with the
            #   registered voices' own reference audio instead
            p, _sim = self._nearest_voice(_seg_int(seg_id))
            if p:
                self._reasons["tts_nearest_voice"] = self._reasons.get("tts_nearest_voice", 0) + 1
                return p
        return None

    def _seg_audio(self, seg: int):
        span = self._span.get(seg)
        with self._lock:
            buf, t0 = self._buf, self._buf_t0
        if span:
            i0 = int((span[0] - t0) * SR); i1 = int((span[1] - t0) * SR)
            if 0 <= i0 < i1 <= buf.size:
                return buf[i0:i1]
        item = self._seg_pcm.get(seg)
        return item[0] if item else None

    def _embed(self, pcm) -> Optional[np.ndarray]:
        tr = getattr(self.br, "_tracker", None)
        if tr is None or getattr(tr, "_enc", None) is None or pcm is None or pcm.size < int(1.0 * SR):
            return None
        if pcm.size > int(6.0 * SR):            # encoder has a compiled upper bound; middle 6 s
            m = (pcm.size - int(6.0 * SR)) // 2
            pcm = pcm[m:m + int(6.0 * SR)]
        try:
            with tr._lock:
                v = np.asarray(tr._enc.embed(pcm, SR), dtype=np.float64).reshape(-1)
        except Exception as e:
            self._log("[spk] 音色守门嵌入失败：%s" % e)
            return None
        return v / (np.linalg.norm(v) + 1e-9)

    def _voice_emb(self, path) -> Optional[np.ndarray]:
        try:
            st = os.stat(path)
        except OSError:
            return None
        key = (path, st.st_mtime_ns, st.st_size)
        cache = self.__dict__.setdefault("_vemb", {})
        if key not in cache:
            try:
                with wave.open(path, "rb") as w:
                    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768.0
                    sr = w.getframerate()
            except Exception:
                return None
            if sr != SR:                    # G-093: 24 kHz references => the 16 kHz speaker encoder
                x = _resample(x, sr, SR)
            for k in [k for k in cache if k[0] == path]:
                del cache[k]
            e = self._embed(x)
            if e is None:
                # v0.4.17: never cache a failed embedding - before the tracker's encoder is up
                #   this returned None, the None stayed cached and the guard was off for the
                #   whole session (user 11-17: guard_no_emb on every sentence)
                return None
            cache[key] = e
        return cache[key]

    def guard_voice(self, seg_id, voice: Optional[str]):
        """v0.4.15: keep `voice` only if this sentence sounds like its reference.
        Returns (voice, reason); reason None = unchanged."""
        if not GUARD or not voice or not os.path.exists(voice):
            return voice, None
        seg = _seg_int(seg_id)
        pcm = self._seg_audio(seg)
        _r = self._reasons
        if pcm is None:
            _r["guard_no_audio"] = _r.get("guard_no_audio", 0) + 1
            return voice, None
        if pcm.size < int(GUARD_MIN_S * SR) or voiced_seconds(pcm) < GUARD_MIN_VOICED_S:
            _r["guard_short"] = _r.get("guard_short", 0) + 1
            return voice, None
        v = self._embed(pcm)
        ve = self._voice_emb(voice)
        if v is None or ve is None:
            _r["guard_no_emb"] = _r.get("guard_no_emb", 0) + 1
            return voice, None
        s0 = float(v @ ve)
        if s0 >= GUARD_SAME_SIM:
            _r["guard_keep"] = _r.get("guard_keep", 0) + 1
            return voice, None
        guards = self.__dict__.setdefault("_guard_voices", [])
        pend = self.__dict__.setdefault("_guard_pending", [])
        best = None
        near = (s0, voice)                     # closest known voice, even below the threshold
        for p in list(dict.fromkeys(list(self.paths.values()) + guards)):
            if p == voice:
                continue
            e = self._voice_emb(p)
            if e is not None:
                s = float(v @ e)
                if s > near[0]:
                    near = (s, p)
                if s >= GUARD_SAME_SIM and (best is None or s > best[0]):
                    best = (s, p)
        if best:
            self._reasons["guard_match"] = self._reasons.get("guard_match", 0) + 1
            self._log("[spk] 段 %d 音色守门：与 %s 不像（%.2f）=> 改用 %s（%.2f）" % (
                seg, os.path.basename(voice), s0, os.path.basename(best[1]), best[0]))
            return best[1], "guard_match"
        # v0.4.18 (user 11-17: "new voices I never heard keep appearing"): a voice cloned from ONE
        #   sentence is only a candidate; it becomes a dub voice when a LATER sentence matches it.
        #   One-off sentences no longer get their own never-heard clone.
        cand = None
        for p in list(pend):
            e = self._voice_emb(p)
            if e is not None:
                s = float(v @ e)
                if s >= GUARD_SAME_SIM and (cand is None or s > cand[0]):
                    cand = (s, p)
        if cand:
            pend.remove(cand[1])
            guards.append(cand[1])
            while len(guards) > GUARD_MAX_VOICES:
                try:
                    os.remove(guards.pop(0))
                except OSError:
                    pass
            self._reasons["guard_new"] = self._reasons.get("guard_new", 0) + 1
            self._log("[spk] 段 %d 音色守门：与 %s 不像（%.2f），与候选 %s 像（%.2f）=> 确认为新音色" % (
                seg, os.path.basename(voice), s0, os.path.basename(cand[1]), cand[0]))
            return cand[1], "guard_new"
        p = self.self_ref(seg_id)
        if p:
            g = os.path.join(self.dir, "guard_%d.wav" % seg)
            try:
                os.replace(p, g)
            except OSError:
                g = p
            pend.append(g)
            while len(pend) > GUARD_MAX_PENDING:
                try:
                    os.remove(pend.pop(0))
                except OSError:
                    pass
        self._reasons["guard_pending"] = self._reasons.get("guard_pending", 0) + 1
        self._log("[spk] 段 %d 音色守门：与 %s 不像（%.2f），也不像其他已知音色 => 本句暂用最接近的 %s（%.2f），本句记为候选音色" % (
            seg, os.path.basename(voice), s0, os.path.basename(near[1]), near[0]))
        if near[1] != voice:
            return near[1], "guard_near"
        return voice, None

    def self_ref(self, seg_id) -> Optional[str]:
        """11-09: x-vector reference = THIS sentence's own audio (no transcript => x-vector mode).
        Used while the sentence's speaker has no ICL voice yet, so the clone starts with the first
        dubbed sentence instead of preset A / another speaker's voice."""
        seg = _seg_int(seg_id)
        span = self._span.get(seg)
        with self._lock:
            buf, t0 = self._buf, self._buf_t0
        pcm = None
        # G-093: the separated vocals first (at TTS time the clone queue may not have them yet and
        #   _seg_pcm still holds the original mix with music / noise)
        if span and self.__dict__.get("_vocals_fn") is not None:
            try:
                pcm = self._vocals_fn(span[0], span[1])
            except Exception:
                pcm = None
            if pcm is not None:
                pcm = np.asarray(pcm, dtype=np.float32).reshape(-1)
        if pcm is None and span:
            i0 = int((span[0] - t0) * SR); i1 = int((span[1] - t0) * SR)
            if 0 <= i0 < i1 <= buf.size:
                pcm = buf[i0:i1]
        if pcm is None:
            item = self._seg_pcm.get(seg)
            pcm = item[0] if item else None
        if pcm is None or pcm.size < int(SELF_REF_MIN_S * SR):
            return None
        _vs = voiced_seconds(pcm)
        if _vs < SELF_REF_MIN_VOICED_S:
            self._reasons["self_ref_unvoiced"] = self._reasons.get("self_ref_unvoiced", 0) + 1
            self._log("[spk] 段 %d 不做克隆参考：有声段只有 %.2f s（静音/音乐/噪声）" % (seg, _vs))
            return None
        if pcm.size > int(8.0 * SR):
            m = (pcm.size - int(8.0 * SR)) // 2
            pcm = pcm[m:m + int(8.0 * SR)]
        sr = SR
        _hi = self._hi_for([span]) if span else None
        if _hi is not None:
            pcm, sr = _hi
            if pcm.size > int(8.0 * sr):
                m = (pcm.size - int(8.0 * sr)) // 2
                pcm = pcm[m:m + int(8.0 * sr)]
        # user 12-07: temporary per-sentence reference => the lower gate (registration keeps 25 dB)
        if not self._ref_gate(pcm, "self", str(seg), sr=sr, snr_db=RQ.interim_snr_min()):
            self._reasons["self_ref_noisy"] = self._reasons.get("self_ref_noisy", 0) + 1
            return None
        path = os.path.join(self.dir, "self_%d.wav" % seg)
        self._write_ref(path, pcm, "self", str(seg), sr=sr)
        q = self.__dict__.setdefault("_self_files", [])
        q.append(path)
        while len(q) > 30:
            try:
                os.remove(q.pop(0))
            except OSError:
                pass
        self._reasons["self_ref"] = self._reasons.get("self_ref", 0) + 1
        return path

    # ── 11-09: speaker-change split (receive thread, clone mode) ─────────────────
    def _split_encoder(self):
        """Own WeSpeaker encoder instance (the bypass one sits behind the tracker lock)."""
        enc = self.__dict__.get("_split_enc")
        if enc is None and not self.__dict__.get("_split_enc_failed"):
            tr = getattr(self.br, "_tracker", None)
            src = getattr(tr, "_enc", None) if tr is not None else None
            ir = getattr(tr, "wes_ir", None) if tr is not None else None
            if src is None or not ir:
                return None
            try:
                enc = type(src)(ir, getattr(src, "device", "GPU.0"), range_lo=60)
                z = np.zeros(int(max(SPLIT_WIN_S) * SR), np.float32) + 1e-3
                for w in SPLIT_WIN_S:                 # one compile per window length
                    enc.embed(z[:int(w * SR)], SR)
                self._split_enc = enc
            except Exception as e:
                self._split_enc_failed = True
                self._log("[spk] 说话人切分不可用：%s" % e)
                return None
        return enc

    def _centroids(self):
        tr = getattr(self.br, "_tracker", None)
        clu = getattr(tr, "_clu", None) if tr is not None else None
        if clu is not None and tr._lock.acquire(timeout=0.05):
            try:
                cs = [np.asarray(c, np.float64).reshape(-1) for c in clu.centroids]
                self._cents = [c / (np.linalg.norm(c) + 1e-9) for c in cs]
            finally:
                tr._lock.release()
        return self.__dict__.get("_cents") or []

    def _ident(self, enc, cents, x):
        v = np.asarray(enc.embed(x, SR), np.float64).reshape(-1)
        v = v / (np.linalg.norm(v) + 1e-9)
        sims = sorted(((float(v @ c), k) for k, c in enumerate(cents)), reverse=True)
        if sims[0][0] >= SPLIT_MIN_SIM and sims[0][0] - sims[1][0] >= SPLIT_MIN_MARGIN:
            return sims[0][1], sims[0][0] - sims[1][0]
        return None, 0.0

    def _best_cut(self, enc, cents, x):
        L = x.size / float(SR)
        lo, hi = SPLIT_WIN_S[0], L - SPLIT_WIN_S[0]
        if hi < lo:
            return None

        def score(t):
            m = int(t * SR)
            wl = max(w for w in SPLIT_WIN_S if w <= t + 1e-6)
            wr = max(w for w in SPLIT_WIN_S if w <= L - t + 1e-6)
            kl, ml = self._ident(enc, cents, x[m - int(wl * SR):m])
            kr, mr = self._ident(enc, cents, x[m:m + int(wr * SR)])
            return min(ml, mr) if (kl is not None and kr is not None and kl != kr) else None

        best = None
        for t in np.arange(lo, hi + 1e-6, 0.5):            # coarse 0.5 s, then refine +-0.25 s
            sc = score(t)
            if sc is not None and (best is None or sc > best[0]):
                best = (sc, t)
        if best is None:
            return None
        for t in (best[1] - 0.25, best[1] + 0.25):
            if lo <= t <= hi:
                sc = score(t)
                if sc is not None and sc > best[0]:
                    best = (sc, t)
        # snap to the quietest 20 ms frame within +-0.25 s
        c = int(best[1] * SR); fr = int(0.02 * SR)
        a0 = max(int(lo * SR), c - int(0.25 * SR)); a1 = min(int(hi * SR), c + int(0.25 * SR))
        if a1 - a0 > fr:
            e = [float(np.mean(x[i:i + fr] ** 2)) for i in range(a0, a1 - fr, fr // 2)]
            c = a0 + int(np.argmin(e)) * (fr // 2) + fr // 2
        return c

    def split_by_speaker(self, buf, segs):
        """Split [(s0, s1), ...] (sample offsets into buf) at speaker changes; outer bounds unchanged."""
        if not segs or not any((b - a) >= int(SPLIT_MIN_SEG_S * SR) for a, b in segs):
            return segs
        cents = self._centroids()
        if len(cents) < 2:
            return segs
        import time as _t
        _t0 = _t.perf_counter()
        enc = self.__dict__.get("_split_enc")   # built on the clone thread
        if enc is None:
            return segs
        out = []
        for a, b in segs:
            parts = [(a, b)]
            for _round in range(2):
                nxt = []
                for p0, p1 in parts:
                    c = None
                    if p1 - p0 >= int(SPLIT_MIN_SEG_S * SR):
                        try:
                            c = self._best_cut(enc, cents, np.asarray(buf[p0:p1], np.float32))
                        except Exception as e:
                            self._log("[spk] 说话人切分失败：%s" % e)
                    if c:
                        nxt += [(p0, p0 + c), (p0 + c, p1)]
                        self._reasons["spk_split"] = self._reasons.get("spk_split", 0) + 1
                    else:
                        nxt.append((p0, p1))
                if len(nxt) == len(parts):
                    break
                parts = nxt
            out += parts
        _dt = _t.perf_counter() - _t0
        st = self.__dict__.setdefault("_split_stats", [0, 0.0, 0.0])
        st[0] += 1; st[1] += _dt; st[2] = max(st[2], _dt)
        if _dt > 0.5 or st[0] % 20 == 0:
            self._log("[spk] 说话人切分：本次 %.2f s（%d 段 -> %d 段）；累计 %d 次 平均 %.3f s 最大 %.2f s"
                      % (_dt, len(segs), len(out), st[0], st[1] / st[0], st[2]))
        return out

    def offer_dub(self, spk, voice_path, text, pcm24k, sr: int = 24000) -> None:
        """11-09 anchor: the speaker's first good Chinese dub becomes his fixed ICL reference."""
        if not CLONE_ANCHOR or not spk or not pcm24k or not voice_path:
            return
        anch = self.__dict__.setdefault("_anchored", {})
        if spk in anch or self.paths.get(spk) != voice_path:
            return                      # already anchored / dub not made with his registered voice
        import re as _re
        n = len(_re.sub(r"[\s\W_]+", "", text or ""))
        x = np.frombuffer(pcm24k, dtype="<i2")
        dur = x.size / float(sr)
        if n < ANCHOR_MIN_CHARS or not (ANCHOR_MIN_S <= dur <= ANCHOR_MAX_S):
            return
        if not (ANCHOR_SEC_PER_CHAR[0] <= dur / n <= ANCHOR_SEC_PER_CHAR[1]):
            return
        self.n_reg += 1
        path = os.path.join(self.dir, "%s_anchor_%d.wav" % (spk, self.n_reg))
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(sr))
            w.writeframes(x.tobytes())
        with open(path + ".txt", "w", encoding="utf-8") as f:
            f.write(text.strip())
        anch[spk] = path
        self._upgraded[spk] = True
        self._ref_dur[spk] = 99.0          # frozen: no further upgrades
        self.paths[spk] = path
        self._log("[spk] %s 音色锚定（首句中文配音 %.1f s / %d 字 + 文本；之后固定）" % (spk, dur, n))

    def latest_path(self) -> Optional[str]:
        """Most recently registered reference (used before any sentence has a label)."""
        return self.paths.get(self._latest) if self._latest else None

    def has_voice_label(self, seg_id) -> bool:
        """The sentence has a speaker label but that speaker has no voice yet."""
        spk = self.tab.spk_of(_seg_int(seg_id))
        return bool(spk) and spk not in self.paths

    def spk_of(self, seg_id) -> str:
        return self.tab.spk_of(_seg_int(seg_id))

    def close(self) -> None:
        self._stop.set()
        try:
            self.br.stop()
        except Exception:
            pass
