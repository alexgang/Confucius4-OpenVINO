"""v0.4.29 (user 12-03): SoX is put on PATH before the CUDA sidecar starts.

Script-style test (python tests/test_ext0429_sox_path.py), exit 1 on any failure.
"""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ext import engine_runtime as er

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  <- " + str(detail)))
    if not ok:
        FAILS.append(name)


old_path = os.environ.get("PATH", "")
old_env = os.environ.pop("EXT_SOX_DIR", None)
logs = []
with tempfile.TemporaryDirectory() as d:
    sox_dir = os.path.join(d, "sox-14.4.2")
    os.makedirs(sox_dir)
    open(os.path.join(sox_dir, "sox.exe"), "wb").close()
    os.environ["EXT_SOX_DIR"] = sox_dir
    got = er._ensure_sox_on_path(logs.append)
    check("EXT_SOX_DIR with sox.exe => returned", got == sox_dir, got)
    check("... and prepended to PATH", os.environ["PATH"].split(os.pathsep)[0] == sox_dir)
    n = os.environ["PATH"].split(os.pathsep).count(sox_dir)
    er._ensure_sox_on_path(logs.append)
    check("calling twice does not duplicate the PATH entry",
          os.environ["PATH"].split(os.pathsep).count(sox_dir) == n == 1)
    check("logged the SoX dir", any(sox_dir in m for m in logs), logs)
    os.environ["PATH"] = old_path
    empty = os.path.join(d, "empty")
    os.makedirs(empty)
    os.environ["EXT_SOX_DIR"] = empty
    saved_root = er.APP_ROOT
    er.APP_ROOT = empty
    try:
        logs.clear()
        got = er._ensure_sox_on_path(logs.append)
        ext_root_has = any(os.path.isfile(os.path.join(p, "sox.exe"))
                           for p in __import__("glob").glob(os.path.join(ROOT, "tools", "sox*")))
        if not ext_root_has:
            check("no sox anywhere => empty string", got == "", got)
            check("... and an honest log line", any("未找到" in m for m in logs), logs)
            check("... PATH unchanged", os.environ["PATH"] == old_path)
    finally:
        er.APP_ROOT = saved_root
os.environ["PATH"] = old_path
os.environ.pop("EXT_SOX_DIR", None)
if old_env is not None:
    os.environ["EXT_SOX_DIR"] = old_env
src = open(os.path.join(ROOT, "ext", "engine_runtime.py"), encoding="utf-8").read()
i = src.index("_ensure_sox_on_path(self.on_log)")
j = src.index("tts_cuda.CudaTTSEngine(on_log=self.on_log)")
check("bridge calls it right before starting the CUDA sidecar", 0 < j - i < 200, (i, j))
print("== %d failure(s)" % len(FAILS))
sys.exit(1 if FAILS else 0)
