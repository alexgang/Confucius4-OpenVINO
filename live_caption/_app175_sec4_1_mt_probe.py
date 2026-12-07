# -*- coding: utf-8 -*-
"""APP-175 §4.1: does the shipped package crash / misbehave when INT4 MT is selected
while the package contains NO MT2 at all?

Read-only + import-only (no inference, no model load): we import the package's own
translator module in a subprocess with the package's own interpreter and inspect the
resolved candidate table and the fallback chain. We never load a model.
"""
import json
import os
import re
import subprocess
import sys

PKG_ROOT = r"C:\Users\Trekker-PTL"
REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
OUT = os.path.join(REPO, "status", "app", "app175_sec4_1_mt_probe.json")

PROBE = r'''
import json, os, sys
sys.path.insert(0, @PKGDIR@)
os.environ.setdefault('LIVECAP_MT_VARIANT', 'mt3')
try:
    import translator as T
except Exception as e:
    print(json.dumps({'import_error': '%s: %s' % (type(e).__name__, e)}))
    raise SystemExit(0)

out = {}
out['DEFAULT_MODEL'] = getattr(T, 'DEFAULT_MODEL', None)
out['DEFAULT_MODEL_exists'] = os.path.isdir(str(T.DEFAULT_MODEL)) if getattr(T, 'DEFAULT_MODEL', None) else False
cands = getattr(T, 'MT_ALL_CANDIDATES', None) or getattr(T, 'MT_CANDIDATES', None)
rows = []
for c in (cands or []):
    try:
        key, label, dev, mdir, note, ship = (list(c) + [None] * 6)[:6]
    except Exception:
        continue
    rows.append({'key': key, 'label': label, 'device': dev, 'dir': mdir,
                 'shipped': ship,
                 'dir_exists': os.path.isdir(str(mdir)) if mdir else False})
out['candidates'] = rows
out['n_candidates'] = len(rows)
out['n_candidates_dir_missing'] = sum(1 for r in rows if not r['dir_exists'])
out['candidate_keys'] = [r['key'] for r in rows]
# the engines table actually offered to GUI/CLI
eng = getattr(T, 'MT_ENGINES', None)
out['MT_ENGINES_type'] = type(eng).__name__
try:
    out['MT_ENGINES'] = {k: (list(v)[:4] if isinstance(v, (list, tuple)) else str(v))
                         for k, v in (eng or {}).items()}
except Exception:
    out['MT_ENGINES'] = str(eng)
print(json.dumps(out, ensure_ascii=False))
'''


def run_probe(pkg, extra_env=None):
    pkg_dir = os.path.join(PKG_ROOT, pkg, "app")
    py = os.path.join(PKG_ROOT, pkg, "python", "python.exe")
    if not os.path.exists(py):
        py = sys.executable
    code = PROBE.replace('@PKGDIR@', repr(pkg_dir))
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if extra_env:
        env.update(extra_env)
    p = subprocess.run([py, "-c", code], capture_output=True, env=env, cwd=pkg_dir)
    out = p.stdout.decode("utf-8", "replace").strip()
    err = p.stderr.decode("utf-8", "replace").strip()
    try:
        return json.loads(out.splitlines()[-1]), p.returncode, err[:400]
    except Exception:
        return {"raw_stdout": out[:800], "raw_stderr": err[:800]}, p.returncode, err[:400]


report = {}
for pkg in ("Confucius4_LiveCaption_v2.7", "Confucius4_LiveCaption_v2.7_delivery"):
    entry = {}
    for label, env in (("default_variant_mt3", None),
                       ("variant_mt2_forced", {"LIVECAP_MT_VARIANT": "mt2"})):
        data, rc, err = run_probe(pkg, env)
        entry[label] = {"rc": rc, "stderr_head": err, "data": data}
        d = data
        print("==", pkg, label, "rc=", rc)
        if "import_error" in d:
            print("   IMPORT ERROR:", d["import_error"])
        else:
            print("   DEFAULT_MODEL:", d.get("DEFAULT_MODEL"))
            print("   DEFAULT_MODEL exists:", d.get("DEFAULT_MODEL_exists"))
            print("   candidates:", d.get("n_candidates"),
                  "missing dirs:", d.get("n_candidates_dir_missing"))
            for r in d.get("candidates", []):
                print("      %-14s %-28s dir_exists=%s" % (r["key"], r["dir"], r["dir_exists"]))
    report[pkg] = entry

# what model dirs actually ship in each package
for pkg in ("Confucius4_LiveCaption_v2.7", "Confucius4_LiveCaption_v2.7_delivery"):
    mt = os.path.join(PKG_ROOT, pkg, "models", "mt")
    dirs = sorted(os.listdir(mt)) if os.path.isdir(mt) else []
    report.setdefault("models_mt_dirs", {})[pkg] = dirs
    print("== models/mt in", pkg, ":", dirs)

with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(report, ensure_ascii=False, indent=2))
print("\nreport ->", OUT, os.path.getsize(OUT), "B")
