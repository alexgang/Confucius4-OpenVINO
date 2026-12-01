"""v0.4.28 (user 12-01): with a 20 s delay the right cloned voice still came seconds late.

Script-style test (python tests/test_ext0428_label_wait.py), exit 1 on any failure.
1) PipelineSession._clone_label_wait: per-sentence reserve instead of the fixed 9 s, slack counted from
   when the player can start the dub, capped while TTS has a backlog.
   Counterexample: the v0.4.27 formula gives 0 s of wait for the same sentence.
2) CloneVoices.voice_for: a provisional (nearest-speaker) label no longer ends the wait; the real label
   that arrives during the wait wins; with no wait budget, or if only the guess is there when the wait
   runs out, the provisional voice is still used (old behaviour).
"""
import os, sys, threading, time
from types import SimpleNamespace
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ext import config as C
from ext.bridge import PipelineSession
from ext.clone_voice import CloneVoices

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  <- " + str(detail)))
    if not ok:
        FAILS.append(name)


class _Q:
    def __init__(self, n): self.n = n
    def qsize(self): return self.n


def session(slack_from_slot, play_end_extra=None, backlog=0, rtf=None):
    s = PipelineSession.__new__(PipelineSession)
    now = time.perf_counter()
    s.delay_sec = 20.0
    s.t0 = now + slack_from_slot - 20.0 - 100.0      # => slot = t0 + 100 + 20 = now + slack
    s._play_end_est = (now + play_end_extra) if play_end_extra is not None else 0.0
    s._pipeline = SimpleNamespace(_q_tts=_Q(backlog))
    if rtf is not None:
        s._tts_rtf_ema = rtf
    return s


job = lambda: SimpleNamespace(t_start=100.0, tgt="这是一个大约十五个字的中文句子。", text="")

print("== 1) label-wait budget")
old = lambda slack: min(3.0, max(0.0, slack - 9.0))
s = session(10.0); w = s._clone_label_wait(job())
check("slack 10 s, idle TTS => waits several seconds", 4.0 <= w <= C.CLONE_LABEL_WAIT_SEC, w)
check("counterexample: v0.4.27 formula waited 1 s at most here", old(10.0) <= 1.0, old(10.0))
s = session(30.0); w = s._clone_label_wait(job())
check("large slack => capped at CLONE_LABEL_WAIT_SEC", abs(w - C.CLONE_LABEL_WAIT_SEC) < 1e-6, w)
s = session(2.0); w = s._clone_label_wait(job())
check("slack smaller than the synthesis reserve => no wait", w == 0.0, w)
s = session(2.0, play_end_extra=14.0); w = s._clone_label_wait(job())
check("player queue ends later than the slot => that time is usable", w >= 4.0, w)
s = session(15.0, backlog=2); w = s._clone_label_wait(job())
check("TTS backlog => wait capped at CLONE_LABEL_WAIT_BUSY_SEC", w <= C.CLONE_LABEL_WAIT_BUSY_SEC + 1e-6, w)
s = session(6.0, rtf=2.0); w = s._clone_label_wait(job())
check("slow TTS (learned rtf 2.0) => larger reserve => no wait at slack 6 s", w == 0.0, w)
plan = job(); session(10.0)._clone_label_wait(plan)
check("plan recorded for the log", isinstance(getattr(plan, "label_wait_plan", None), tuple), plan)

print("== 2) provisional label does not end the wait")


class _Tab:
    def __init__(self): self.lab = {}
    def voice_for_sentence(self, seg): return self.lab.get(seg)
    def spk_of(self, seg): return self.lab.get(seg) or ""


def clone():
    c = CloneVoices.__new__(CloneVoices)
    c.tab = _Tab(); c.paths = {"S1": "S1.wav", "S2": "S2.wav"}; c._reasons = {}
    c._provisional = set()
    c._nearest = lambda seg, min_sim=0.0: None
    c._nearest_voice = lambda seg: (None, 0.0)
    return c


c = clone(); c.tab.lab[7] = "S1"; c._provisional.add(7)
def real_label():
    time.sleep(0.6); c._provisional.discard(7); c.tab.lab[7] = "S2"
threading.Thread(target=real_label, daemon=True).start()
t = time.perf_counter(); v = c.voice_for("seg_7", wait=2.0); dt = time.perf_counter() - t
check("real label arriving during the wait wins", v == "S2.wav", v)
check("returns as soon as the real label is there", dt < 1.5, dt)

c = clone(); c.tab.lab[8] = "S1"; c._provisional.add(8)
check("no wait budget => provisional voice right away (old behaviour)", c.voice_for("seg_8", wait=0.0) == "S1.wav")
t = time.perf_counter(); v = c.voice_for("seg_8", wait=0.6); dt = time.perf_counter() - t
check("wait used up with only the guess => provisional voice", v == "S1.wav", v)
check("... after waiting the budget", dt >= 0.55, dt)

c = clone(); c.tab.lab[9] = "S3"
t = time.perf_counter(); v = c.voice_for("seg_9", wait=3.0); dt = time.perf_counter() - t
check("real label of an unregistered speaker => stop waiting early", dt < 0.5 and v is None, (v, dt))

c = clone(); c.tab.lab[10] = "S2"
check("real registered label => returned at once", c.voice_for("seg_10", wait=3.0) == "S2.wav")

print("== %d failure(s)" % len(FAILS))
sys.exit(1 if FAILS else 0)
