"""v0.4.27 (user 11-30): behind the picture => use every gap to catch up; caught up => slow down gradually.

Script-style test (python tests/test_ext0426_queue_rate.py), exit 1 on any failure.
Pure-function test of ext.adaptive_speed.queue_rate + a source check that bridge.py uses it.
Counterexample: the v0.4.26 rule (lateness ignored when the player queue is empty) slows down while behind.
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ext import config as C
from ext.adaptive_speed import queue_rate

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  <- " + str(detail)))
    if not ok:
        FAILS.append(name)


def rule(*, lag_est, late0, speech_sec, avail_sec, prev_rate, base, ignore_late_when_idle=False):
    """v0.4.9 rule; with ignore_late_when_idle=True it is the v0.4.26 rule (the counterexample)."""
    if ignore_late_when_idle and lag_est < C.ADAPT_LAG_HYST_SEC:
        late0 = 0.0
    drive = max(lag_est, late0)
    raw = 1.0 + max(0.0, drive - C.ADAPT_LAG_FREE_SEC) * C.ADAPT_GAIN_PER_SEC
    if late0 > C.ADAPT_LAG_FREE_SEC and speech_sec > 0:
        raw = max(raw, speech_sec / max(0.5, avail_sec))
    raw = min(C.ADAPT_TOTAL_RATE_MAX, max(base, raw))
    r = raw if raw >= prev_rate else max(prev_rate - C.ADAPT_MAX_STEP, raw)
    return round(max(base, min(C.ADAPT_TOTAL_RATE_MAX, r)), 4)


BASE = C.ZH_BASE_SPEED
MAX = C.ADAPT_TOTAL_RATE_MAX
STEP = C.ADAPT_MAX_STEP


def t1_behind_never_slows_down():
    print("[1] behind the picture, player queue empty (the user's 11:14 test: 16 s behind) => keep catching up")
    prev = MAX; seq = []; old = []; po = MAX
    for _ in range(6):
        kw = dict(lag_est=0.0, late0=16.5, speech_sec=3.4, avail_sec=0.5, base=BASE)
        prev, cu = queue_rate(prev_rate=prev, **kw); seq.append(prev)
        po = rule(prev_rate=po, ignore_late_when_idle=True, **kw); old.append(po)
    check("not reported as caught up", not cu)
    check("stays at MAX while behind", all(abs(x - MAX) < 1e-9 for x in seq), seq)
    check("counterexample: v0.4.26 rule slowed down while behind", old[-1] < MAX - 1e-9, old)
    r, _ = queue_rate(lag_est=0.0, late0=3.0, speech_sec=2.0, avail_sec=3.0, prev_rate=BASE, base=BASE)
    check("3 s behind from base => speeds up at once", r > BASE + 1e-9, r)


def t2_caught_up_slows_down_gradually():
    print("[2] caught up with the picture and queue empty => step down to base")
    prev = MAX; seq = []
    for _ in range(6):
        prev, cu = queue_rate(lag_est=0.0, late0=0.0, speech_sec=3.0, avail_sec=4.0, prev_rate=prev, base=BASE)
        seq.append(prev)
    check("reported as caught up", cu)
    check("first step = MAX - STEP", abs(seq[0] - round(MAX - STEP, 4)) < 1e-9, seq)
    drops = [round(seq[i - 1] - seq[i], 4) for i in range(1, len(seq)) if seq[i] < seq[i - 1]]
    check("every drop <= STEP", all(d <= STEP + 1e-9 for d in drops), drops)
    check("reaches base", abs(seq[-1] - BASE) < 1e-9, seq)


def t3_queue_backed_up_catches_up():
    print("[3] queue backed up => jumps up at once")
    r, cu = queue_rate(lag_est=5.0, late0=0.0, speech_sec=3.0, avail_sec=4.0, prev_rate=BASE, base=BASE)
    check("queue lag 5 s => up in one sentence, not caught up", (not cu) and r > 1.5, r)


def t4_matches_v049_everywhere():
    print("[4] v0.4.27 == v0.4.9 rule over a grid (the v0.4.9 rule already did both directives)")
    bad = []
    for lag in (0.0, 0.2, 0.4, 1.0, 3.0, 8.0):
        for late in (0.0, 0.2, 0.6, 2.0, 16.5, 60.0):
            for prev in (BASE, 1.3, 1.5, MAX):
                for av in (0.3, 1.0, 4.0):
                    kw = dict(lag_est=lag, late0=late, speech_sec=3.2, avail_sec=av, prev_rate=prev, base=BASE)
                    if abs(queue_rate(**kw)[0] - rule(**kw)) > 1e-9:
                        bad.append(kw)
    check("432 grid points identical", not bad, bad[:3])


def t5_bridge_uses_it():
    print("[5] bridge.py applies queue_rate")
    src = open(os.path.join(ROOT, "ext", "bridge.py"), encoding="utf-8").read()
    check("bridge calls queue_rate(...)", "queue_rate(lag_est=" in src)
    check("old inline formula removed", "_drive = max(lag_est, _late0)" not in src)
    check("reason says caught up with the picture", "已追上画面" in src)


if __name__ == "__main__":
    for f in (t1_behind_never_slows_down, t2_caught_up_slows_down_gradually, t3_queue_backed_up_catches_up,
              t4_matches_v049_everywhere, t5_bridge_uses_it):
        f()
    print("\nRESULT: %s (%d failed)" % ("PASS" if not FAILS else "FAIL", len(FAILS)))
    sys.exit(1 if FAILS else 0)
