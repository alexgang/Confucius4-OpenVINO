# -*- coding: utf-8 -*-
"""APP-175 §4: the four gap items (read-only audit + the one allowed fix).

4.1  package has no MT2 -> does GUI/CLI selecting INT4 crash? is there a fallback guard?
4.2  sp9 default-device gate
4.3  v2.7_delivery cuda_env\\Scripts\\*.exe -> embedded Trekker-PTL paths (count only)
4.4  repo Start_Bridge.bat / README source templates / export scripts -> do they still
     carry the internal comments and holes APP-173 removed?  If yes: fix them in the
     REPO source templates and commit; the delivery copy is NOT touched.
"""
import json
import io
import os
import re
import subprocess
import sys

REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
PKG_ROOT = r"C:\Users\Trekker-PTL"
OUT = os.path.join(REPO, "status", "app", "app175_sec4_audit.json")

report = {}


def scan_exe_paths(pkg):
    """4.3: count exe files under cuda_env\\Scripts that embed an absolute user path."""
    base = os.path.join(PKG_ROOT, pkg, "cuda_env", "Scripts")
    pat = re.compile(rb"Trekker-PTL")
    pat2 = re.compile(rb"C:\\\\Users\\\\[A-Za-z0-9_.-]+")
    pat3 = re.compile(rb"[A-Z]:\\\\Users\\\\[A-Za-z0-9_.-]+")
    if not os.path.isdir(base):
        return {"exists": False}
    exes = sorted(f for f in os.listdir(base) if f.lower().endswith(".exe"))
    hit_files = []
    n_hits = 0
    for f in exes:
        p = os.path.join(base, f)
        try:
            b = open(p, "rb").read()
        except OSError:
            continue
        n = len(pat.findall(b)) + len(pat2.findall(b)) + len(pat3.findall(b))
        if n:
            hit_files.append({"file": f, "n_hits": n})
            n_hits += n
    return {"exists": True, "n_exe": len(exes), "n_files_with_hits": len(hit_files),
            "n_hits_total": n_hits, "files": hit_files}


# ---------------------------------------------------------------- 4.3
report["4.3_cuda_env_exe_embedded_paths"] = {}
for pkg in ("Confucius4_LiveCaption_v2.7", "Confucius4_LiveCaption_v2.7_delivery"):
    report["4.3_cuda_env_exe_embedded_paths"][pkg] = scan_exe_paths(pkg)

# ---------------------------------------------------------------- 4.1
# Where does the MT variant get chosen, and is INT4 selectable when MT2 is absent?
MT_VARIANT_PAT = re.compile(r"LIVECAP_MT_VARIANT|mt2|mt3-int8|MT_VARIANT|mt_variant", re.I)


def grep_repo(pattern, roots):
    hits = []
    rx = re.compile(pattern)
    for root in roots:
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in (".git", "__pycache__", ".runtime_deps",
                                               "models", "cuda_env", "python")]
            for f in fn:
                if not f.endswith((".py", ".bat", ".ps1", ".md", ".json", ".txt")):
                    continue
                p = os.path.join(dp, f)
                try:
                    if os.path.getsize(p) > 4_000_000:
                        continue
                    b = open(p, "rb").read()
                except OSError:
                    continue
                try:
                    t = b.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                for i, line in enumerate(t.splitlines(), 1):
                    if rx.search(line):
                        hits.append({"path": p, "line": i, "text": line.strip()[:200]})
    return hits


report["4.1_mt_variant_references_in_repo"] = grep_repo(
    r"LIVECAP_MT_VARIANT", [os.path.join(REPO, "live_caption")])[:40]

# the shipped device_config / engine: how is the MT variant resolved, and is there a
# fallback when the requested variant is missing?
dev = os.path.join(REPO, "live_caption", "device_config.py")
res = {}
if os.path.exists(dev):
    t = open(dev, encoding="utf-8", errors="replace").read()
    res["device_config_bytes"] = len(t.encode("utf-8"))
    res["has_mt_variant_symbol"] = "LIVECAP_MT_VARIANT" in t
    res["has_mt2_literal"] = bool(re.search(r"mt2", t, re.I))
    res["has_mt3_literal"] = bool(re.search(r"mt3", t, re.I))
report["4.1_device_config"] = res

# the package's own device_config + the MT resolution helper
for pkg in ("Confucius4_LiveCaption_v2.7", "Confucius4_LiveCaption_v2.7_delivery"):
    d = {}
    for rel in ("app/device_config.py", "app/tts_worker.py", "ext/bridge/engine_runtime.py"):
        p = os.path.join(PKG_ROOT, pkg, rel)
        if not os.path.exists(p):
            d[rel] = {"exists": False}
            continue
        t = open(p, encoding="utf-8", errors="replace").read()
        d[rel] = {
            "exists": True,
            "bytes": os.path.getsize(p),
            "has_mt_variant_symbol": "LIVECAP_MT_VARIANT" in t,
            "n_mt2_mentions": len(re.findall(r"mt2", t, re.I)),
            "n_mt3_mentions": len(re.findall(r"mt3", t, re.I)),
            "n_int4_mentions": len(re.findall(r"int4", t, re.I)),
        }
    report.setdefault("4.1_package_code", {})[pkg] = d

# ---------------------------------------------------------------- 4.2 sp9 gate
sp9 = []
for root, dirs, files in os.walk(REPO):
    dirs[:] = [x for x in dirs if x not in (".git", "__pycache__", "models",
                                            "cuda_env", "python", ".runtime_deps",
                                            "reports", "results")]
    for f in files:
        if "sp9" in f.lower() or "sp9" in root.lower():
            sp9.append(os.path.join(root, f))
report["4.2_sp9_files"] = sorted(sp9)[:40]
report["4.2_sp9_gate_refs"] = grep_repo(r"sp9", [os.path.join(REPO, "live_caption")])[:40]

# ---------------------------------------------------------------- 4.4 repo templates
tpl = {}
for rel in ("live_caption/Start_Bridge.bat",
            "live_caption/tools/ext_launcher.py"):
    p = os.path.join(REPO, rel)
    if not os.path.exists(p):
        tpl[rel] = {"exists": False}
        continue
    b = open(p, "rb").read()
    t = b.decode("utf-8", errors="replace")
    tpl[rel] = {
        "exists": True,
        "bytes": len(b),
        "n_lines": t.count("\n"),
        "n_app_refs": len(re.findall(r"APP-\d+", t)),
        "app_refs": sorted(set(re.findall(r"APP-\d+", t))),
        "n_reviewer_refs": len(re.findall(r"reviewer", t, re.I)),
        "n_for_reviewer": len(re.findall(r"for reviewer", t, re.I)),
        "crlf": b.count(b"\r\n"),
    }
report["4.4_repo_start_bridge_and_launcher"] = tpl

# README templates in the repo
rd = {}
for dp, dn, fn in os.walk(os.path.join(REPO, "live_caption")):
    dn[:] = [x for x in dn if x not in ("__pycache__", ".runtime_deps", "models")]
    for f in fn:
        if f.lower().startswith("readme") and f.lower().endswith(".md"):
            p = os.path.join(dp, f)
            t = open(p, encoding="utf-8", errors="replace").read()
            rd[os.path.relpath(p, REPO)] = {
                "bytes": os.path.getsize(p),
                "n_app_refs": len(re.findall(r"APP-\d+", t)),
                "app_refs": sorted(set(re.findall(r"APP-\d+", t))),
                "n_reviewer_refs": len(re.findall(r"reviewer", t, re.I)),
            }
report["4.4_repo_readmes"] = rd

# export scripts that build Start_Bridge / README into the package
exp = []
for dp, dn, fn in os.walk(os.path.join(REPO, "live_caption")):
    dn[:] = [x for x in dn if x not in ("__pycache__", ".runtime_deps", "models", "cuda_env", "python")]
    for f in fn:
        if re.search(r"(export|build|package|pack|sync)", f, re.I) and f.endswith((".py", ".ps1", ".bat")):
            p = os.path.join(dp, f)
            try:
                if os.path.getsize(p) > 4_000_000:
                    continue
                t = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if "Start_Bridge" in t or "README" in t:
                exp.append({"path": os.path.relpath(p, REPO),
                            "n_app_refs": len(re.findall(r"APP-\d+", t)),
                            "app_refs": sorted(set(re.findall(r"APP-\d+", t))),
                            "n_reviewer_refs": len(re.findall(r"reviewer", t, re.I))})
report["4.4_export_scripts_touching_bridge_or_readme"] = exp

with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(report, ensure_ascii=False, indent=2))

print(json.dumps(report, ensure_ascii=False, indent=2)[:12000])
print()
print("report ->", OUT, os.path.getsize(OUT), "B")
