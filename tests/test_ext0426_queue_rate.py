"""v0.4.26 (user 11-30): once the player queue has caught up, slow down gradually.

Script-style test (python tests/test_ext0426_queue_rate.py), exit 1 on any failure.
Pure-function test of ext.adaptive_speed.queue_rate + a source check that bridge.py uses it.
Each new behaviour has a counterexample: the v0.4.9 rule (idle ignored) gives the old, wrong answer.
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


def old_rule(*, lag_est, late0, speech_sec, avail_sec, prev_rate, base):
    """v0.4.9 rule as it was in bridge.py before v0.4.26 (for counterexamples)."""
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


def t1_idle_slows_down_gradually():
    print("[1] queue idle + far behind the picture (NPU case) => step down to base")
    prev = MAX; seq = []; old = []; po = MAX
    for _ in range(8):
        kw = dict(lag_est=0.0, late0=42.0, speech_sec=3.4, avail_sec=0.5, base=BASE)
        prev, idle = queue_rate(prev_rate=prev, **kw); seq.append(prev)
        po = old_rule(prev_rate=po, **kw); old.append(po)
    check("queue reported idle", idle)
    drops = [round(seq[i - 1] - seq[i], 4) for i in range(1, len(seq)) if seq[i] < seq[i - 1]]
    check("first step = MAX - STEP (gradual, not a jump)", abs(seq[0] - round(MAX - STEP, 4)) < 1e-9, seq)
    check("every drop <= STEP", all(d <= STEP + 1e-9 for d in drops), drops)
    check("reaches base", abs(seq[-1] - BASE) < 1e-9, seq)
    check("counterexample: v0.4.9 rule stays at MAX", all(abs(x - MAX) < 1e-9 for x in old), old)


def t2_queue_backed_up_still_catches_up():
    print("[2] queue backed up (lag_est >= idle threshold) => unchanged v0.4.9 behaviour")
    for lag, late, sp, av, prev in ((2.0, 40.0, 3.0, 0.5, 1.1), (4.0, 0.0, 3.0, 4.0, 1.1), (1.0, 3.0, 4.0, 2.0, 1.3)):
        kw = dict(lag_est=lag, late0=late, speech_sec=sp, avail_sec=av, prev_rate=prev, base=BASE)
        r, idle = queue_rate(**kw)
        check("lag=%.1f late=%.1f => same as v0.4.9 (%.4f)" % (lag, late, old_rule(**kw)),
              (not idle) and abs(r - old_rule(**kw)) < 1e-9, r)
    r, _ = queue_rate(lag_est=2.0, late0=40.0, speech_sec=3.0, avail_sec=0.5, prev_rate=1.1, base=BASE)
    check("backed up + late => jumps straight to MAX", abs(r - MAX) < 1e-9, r)


def t3_speeds_up_again_when_queue_builds():
    print("[3] after slowing down, a growing queue raises the rate at once")
    r, _ = queue_rate(lag_est=0.0, late0=50.0, speech_sec=3.0, avail_sec=0.5, prev_rate=BASE, base=BASE)
    check("idle => stays at base", abs(r - BASE) < 1e-9, r)
    r2, idle = queue_rate(lag_est=5.0, late0=50.0, speech_sec=3.0, avail_sec=0.5, prev_rate=r, base=BASE)
    check("queue lag 5 s => back to MAX in one sentence", (not idle) and abs(r2 - MAX) < 1e-9, r2)


def t4_on_time_case_unchanged():
    print("[4] dubs ahead of the picture (CUDA case) => same as v0.4.9")
    for lag, prev in ((0.0, BASE), (0.1, 1.3), (0.0, 1.5)):
        kw = dict(lag_est=lag, late0=0.0, speech_sec=3.0, avail_sec=5.0, prev_rate=prev, base=BASE)
        r, _ = queue_rate(**kw)
        check("lag=%.1f prev=%.2f => %.4f" % (lag, prev, old_rule(**kw)), abs(r - old_rule(**kw)) < 1e-9, r)


def t5_bridge_uses_it():
    print("[5] bridge.py applies queue_rate (not a copy of the old formula)")
    src = open(os.path.join(ROOT, "ext", "bridge.py"), encoding="utf-8").read()
    check("bridge calls queue_rate(...)", "queue_rate(lag_est=" in src)
    check("old inline formula removed", "_drive = max(lag_est, _late0)" not in src)
    check("reason written for the slow-down", "已追上（播放队列空）" in src)


if __name__ == "__main__":
    for f in (t1_idle_slows_down_gradually, t2_queue_backed_up_still_catches_up,
              t3_speeds_up_again_when_queue_builds, t4_on_time_case_unchanged, t5_bridge_uses_it):
        f()
    print("\nRESULT: %s (%d failed)" % ("PASS" if not FAILS else "FAIL", len(FAILS)))
    sys.exit(1 if FAILS else 0)
