"""12-06 (user): speaker models (WeSpeaker embedding + pyannote segmentation of the clone SpeakerBridge)
can run on the CPU; ASR and Demucs stay on GPU.0; the three keep running concurrently.

Script-style test (python tests/test_ext_spk_cpu_device.py), exit 1 on any failure.
1) EXT_SPK_DEVICE=GPU.0|CPU (default GPU.0), EXT_SPK_SEG_DEVICE follows it unless set.
2) EXT_BGSEP_DEVICE=GPU.0|CPU for Demucs, EXT_BG_DEVICE still honoured, default GPU.0.
3) CloneVoices hands the devices to the App's SpeakerBridge (default = the App's own GPU.0/GPU.0).
4) Real-label latency / first real label / actual label waits are reported in the stats.
5) No serialising lock is introduced: the shared _FairLock still lets two holders in at once
   (the behaviour of claude-dev that the 12-06 measurements found to be the fastest).
"""
import os, sys, tempfile, threading, time, types
from types import SimpleNamespace
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ext import config as C

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  <- " + str(detail)))
    if not ok:
        FAILS.append(name)


ENV_KEYS = ("EXT_SPK_DEVICE", "EXT_SPK_SEG_DEVICE", "EXT_BGSEP_DEVICE", "EXT_BG_DEVICE")
saved = {k: os.environ.pop(k, None) for k in ENV_KEYS}


def env(**kw):
    for k in ENV_KEYS:
        os.environ.pop(k, None)
    for k, v in kw.items():
        os.environ[k] = v


# 1) speaker device
env()
check("default speaker device is GPU.0", C.spk_device() == "GPU.0", C.spk_device())
check("default segmentation device follows it", C.spk_seg_device() == "GPU.0", C.spk_seg_device())
env(EXT_SPK_DEVICE="CPU")
check("EXT_SPK_DEVICE=CPU", C.spk_device() == "CPU", C.spk_device())
check("... segmentation follows to CPU", C.spk_seg_device() == "CPU", C.spk_seg_device())
env(EXT_SPK_DEVICE="cpu")
check("lower case accepted", C.spk_device() == "CPU", C.spk_device())
env(EXT_SPK_DEVICE="gpu")
check("GPU means GPU.0", C.spk_device() == "GPU.0", C.spk_device())
env(EXT_SPK_DEVICE="GPU.1")
check("unsupported value => default GPU.0 (never the dGPU)", C.spk_device() == "GPU.0", C.spk_device())
env(EXT_SPK_DEVICE="CPU", EXT_SPK_SEG_DEVICE="GPU.0")
check("EXT_SPK_SEG_DEVICE overrides the segmentation device only",
      (C.spk_device(), C.spk_seg_device()) == ("CPU", "GPU.0"), (C.spk_device(), C.spk_seg_device()))

# 2) Demucs device
from ext import bg_separator as bgs
env()
check("default Demucs device GPU.0", C.bgsep_device() == "GPU.0", C.bgsep_device())
check("StreamingSeparator default device GPU.0", bgs.StreamingSeparator(lambda *a: None).device == "GPU.0")
env(EXT_BGSEP_DEVICE="CPU")
check("EXT_BGSEP_DEVICE=CPU", bgs.StreamingSeparator(lambda *a: None).device == "CPU")
env(EXT_BG_DEVICE="CPU")
check("legacy EXT_BG_DEVICE still works", bgs.StreamingSeparator(lambda *a: None).device == "CPU")
env(EXT_BGSEP_DEVICE="GPU.0", EXT_BG_DEVICE="CPU")
check("EXT_BGSEP_DEVICE wins over EXT_BG_DEVICE", C.bgsep_device() == "GPU.0", C.bgsep_device())
env(EXT_BGSEP_DEVICE="CPU")
check("explicit device argument still wins", bgs.StreamingSeparator(lambda *a: None, device="GPU.0").device == "GPU.0")

# 3) CloneVoices -> SpeakerBridge devices (fake App modules, temp LOCALAPPDATA)
seen = []


class _FakeBridge:
    def __init__(self, on_log=None, enabled=False, device="GPU.0", seg_device="GPU.0", **kw):
        seen.append((device, seg_device))
        self._tracker = None

    def ensure_started(self): return True
    def feed(self, *a, **k): return None
    def on_final(self, *a, **k): return {}
    def poll_results(self): return []
    def retry_pending(self): return []


class _FakeTable:
    def __init__(self, on_event=None): self.notes = []
    def spk_of(self, seg): return None
    def note_final(self, seg, spk, ranges, spk_conf=None): self.notes.append((seg, spk))
    def voice_for_sentence(self, seg): return None
    def registration_ticket(self, spk): return [], None


sys.modules["speaker_tracker"] = types.SimpleNamespace(SpeakerBridge=_FakeBridge)
sys.modules["speaker_voice"] = types.SimpleNamespace(SpeakerVoiceTable=_FakeTable, MIN_S=2.5)
from ext import engine_runtime as er
er._ensure_app_on_path = lambda: None
from ext.clone_voice import CloneVoices
old_lad = os.environ.get("LOCALAPPDATA")
logs = []
with tempfile.TemporaryDirectory() as d:
    os.environ["LOCALAPPDATA"] = d
    try:
        env()
        cv0 = CloneVoices(on_log=logs.append); cv0._stop.set()
        env(EXT_SPK_DEVICE="CPU")
        cv = CloneVoices(on_log=logs.append); cv._stop.set()
    finally:
        if old_lad is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = old_lad
check("default: SpeakerBridge gets GPU.0/GPU.0 (same as the App default)", seen[0] == ("GPU.0", "GPU.0"), seen)
check("EXT_SPK_DEVICE=CPU: SpeakerBridge gets CPU/CPU", seen[1] == ("CPU", "CPU"), seen)
check("device logged", any("说话人模型设备：嵌入 CPU、分段 CPU" in m for m in logs), logs)

# 4) label latency + waits in the stats
cv._fin_t[32000] = time.monotonic() - 1.5
cv._note(32000, "S1", 0.9, [])
cv._fin_t[48000] = time.monotonic() - 3.0
cv._note(48000, "S1", 0.9, [])
cv._note(48000, "S1", 0.9, [])               # a second label for the same sentence does not count again
cv._note(64000, "S2", 0.9, [])               # never handed over (no _fin_t) => not counted
st = cv.label_stats()
check("two real labels counted", st["n_labels"] == 2, st)
check("first real label = first sentence, media 2.0 s", st["first_label_seg"] == 32000 and st["first_label_media_s"] == 2.0, st)
check("first label latency ~1.5 s", abs(st["first_label_lat_s"] - 1.5) < 0.2, st)
check("max latency ~3.0 s", abs(st["lat_max"] - 3.0) < 0.2, st)
check("first real label logged", any("首个真实标签" in m for m in logs), logs)
check("labels still reach the table", ("S1" in [s for _, s in cv.tab.notes]), cv.tab.notes)

from ext.bridge import PipelineSession, Session
fake = SimpleNamespace(_clone=cv, _label_waits=[0.0, 0.5, 2.0, 0.2])
out = Session._spk_label_stats(fake)
check("stats carry device", out["device"] == "CPU" and out["bgsep_device"] == "GPU.0", out)
check("stats carry the actual waits", out["wait_n"] == 4 and out["wait_max"] == 2.0 and out["wait_sum"] == 2.7, out)
check("stats carry the label latency", out["n_labels"] == 2, out)
out2 = Session._spk_label_stats(SimpleNamespace(_clone=None))
check("no clone manager => still a dict, no waits", out2["wait_n"] == 0 and "n_labels" not in out2, out2)
src = open(os.path.join(ROOT, "ext", "bridge.py"), encoding="utf-8").read()
check("EXT-029 bypass embedding uses EXT_SPK_DEVICE", "device=C.spk_device()" in src)

# 5) no serialising lock: _FairLock keeps letting a second holder in (unchanged claude-dev behaviour)
from ext.pipeline import _FairLock
lk = _FairLock(); inside = threading.Event(); leave = threading.Event(); got2 = threading.Event()


def holder():
    with lk:
        inside.set(); leave.wait(5)


t = threading.Thread(target=holder, daemon=True); t.start(); inside.wait(5)
t2 = threading.Thread(target=lambda: (lk.acquire(), got2.set(), lk.release()), daemon=True); t2.start()
check("second holder enters while the first still holds (no serialisation added)", got2.wait(2.0))
leave.set(); t.join(5)

for k, v in saved.items():
    if v is None:
        os.environ.pop(k, None)
    else:
        os.environ[k] = v
print("== test_ext_spk_cpu_device: %d failed ==" % len(FAILS))
sys.exit(1 if FAILS else 0)
