# -*- coding: utf-8 -*-
"""APP-175 §4.1 (precise): the INT4 guard in the shipped packages.

Question: the package ships NO MT2 (models/mt has only mt3-int8sym-cw-q). If a user
picks the INT4 MT option in the GUI or passes it on the CLI, does it crash?

We answer with the package's OWN code, executed with the package's OWN interpreter:
  * MT_ALL_CANDIDATES: which entries are `available` (i.e. offered in the GUI dropdown)
  * MT_ENGINES: which backends the CLI can actually use
  * what happens if an INT4 key is requested explicitly (the guard path)

No model is loaded (we only import the module and inspect tables / call the guard).
"""
import json
import os
import subprocess
import sys

PKG_ROOT = r"C:\Users\Trekker-PTL"
REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
OUT = os.path.join(REPO, "status", "app", "app175_sec4_1_mt_guard.json")

PROBE = r'''
import json, os, sys
sys.path.insert(0, @PKGDIR@)
import translator as T

out = {}
cands = T.MT_ALL_CANDIDATES
rows = []
for k, v in cands.items():
    model = v.get('model')
    rows.append({
        'key': k,
        'label': v.get('label'),
        'device': v.get('device'),
        'model_dir': model,
        'model_dir_exists': bool(model) and os.path.isdir(model),
        'available': v.get('available'),
        'bundled': v.get('bundled'),
    })
out['all_candidates'] = rows
out['n_all_candidates'] = len(rows)
out['n_available_true'] = sum(1 for r in rows if r['available'] is True)
out['n_available_false'] = sum(1 for r in rows if r['available'] is False)
out['int4_candidates'] = [r for r in rows if 'int4' in (r['key'] or '')]
out['MT_ENGINES_keys'] = sorted(T.MT_ENGINES.keys())
out['MT_ENGINES_has_int4'] = [k for k in T.MT_ENGINES if 'int4' in k]

# what the GUI dropdown would show (available == True)
out['gui_offered'] = [r['key'] for r in rows if r['available'] is True]

# ---- explicit INT4 request: does the guard reject it, or crash? ----
guard = {}
try:
    import inspect
    fn = None
    for name in dir(T):
        if 'resolve' in name.lower() and 'mt' in name.lower() and callable(getattr(T, name)):
            fn = getattr(T, name)
            guard['resolver_fn'] = name
            guard['resolver_sig'] = str(inspect.signature(fn))
            break
    # try the CLI-ish entry point
    for name in ('MT_ENGINES', 'MT_ALL_CANDIDATES', 'make_translator', 'build_translator'):
        guard['has_' + name] = hasattr(T, name)
except Exception as e:
    guard['introspect_error'] = '%s: %s' % (type(e).__name__, e)
out['guard_introspection'] = guard

# simulate the CLI asking for an int4 backend by key
try:
    eng = T.MT_ENGINES
    out['cli_int4_in_engines'] = 'gpu_int4cw' in eng
except Exception as e:
    out['cli_int4_error'] = '%s: %s' % (type(e).__name__, e)

print(json.dumps(out, ensure_ascii=False))
'''


def run_probe(pkg, env_extra=None):
    pkg_dir = os.path.join(PKG_ROOT, pkg, "app")
    py = os.path.join(PKG_ROOT, pkg, "python", "python.exe")
    if not os.path.exists(py):
        py = sys.executable
    code = PROBE.replace("@PKGDIR@", repr(pkg_dir))
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([py, "-c", code], capture_output=True, env=env, cwd=pkg_dir)
    so = p.stdout.decode("utf-8", "replace").strip()
    se = p.stderr.decode("utf-8", "replace").strip()
    try:
        return json.loads(so.splitlines()[-1]), p.returncode, se
    except Exception:
        return {"stdout": so[:800], "stderr": se[:800]}, p.returncode, se


report = {}
for pkg in ("Confucius4_LiveCaption_v2.7", "Confucius4_LiveCaption_v2.7_delivery"):
    for label, env in (("variant_mt3_default", None),
                       ("variant_mt2_forced", {"LIVECAP_MT_VARIANT": "mt2"})):
        data, rc, err = run_probe(pkg, env)
        report["%s|%s" % (pkg, label)] = {"rc": rc, "stderr": err[:300], "data": data}
        print("==", pkg, label, "rc=", rc)
        if err:
            print("   stderr:", err[:200])
        d = data
        print("   candidates:", d.get("n_all_candidates"),
              "| available True:", d.get("n_available_true"),
              "| available False:", d.get("n_available_false"))
        print("   GUI offered:", d.get("gui_offered"))
        print("   MT_ENGINES keys:", d.get("MT_ENGINES_keys"))
        print("   INT4 candidates:", [(r["key"], r["available"], r["model_dir_exists"])
                                      for r in d.get("int4_candidates", [])])

with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(report, ensure_ascii=False, indent=2))
print("\nreport ->", OUT, os.path.getsize(OUT), "B")
