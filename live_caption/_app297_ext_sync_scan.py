#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""App §297 待命轮：EXT 仓 HEAD 与已出 v2.7 交付副本的逐文件比对（只读扫描）。

产出 results/app/app297_ext_sync_scan.json。
不修改任何客户包、不改 EXT 仓、不提交 EXT。
"""
import subprocess
import os
import sys
import json
import hashlib
import datetime

sys.stdout.reconfigure(encoding="utf-8")

REPO = "C:/Users/Trekker-PTL/confucius4-openvino"
PKG = "C:/Users/Trekker-PTL/Confucius4_LiveCaption_v2.7_delivery"


def pkgpath(f):
    if f.startswith("ext/"):
        return os.path.join(PKG, "ext", "bridge", f[4:])
    if f.startswith("extension/"):
        return os.path.join(PKG, "ext", "extension", f[10:])
    if f.startswith("tools/"):
        return os.path.join(PKG, f.replace("/", os.sep))
    return None


def main():
    out = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "origin/live-dub-ext"],
        cwd=REPO, capture_output=True, text=True).stdout.split()
    rows = []
    missing = []
    for f in out:
        p = pkgpath(f)
        if p is None:
            continue
        head = subprocess.run(["git", "show", "origin/live-dub-ext:" + f],
                              cwd=REPO, capture_output=True).stdout
        if not os.path.exists(p):
            missing.append({
                "repo_path": f,
                "expected_pkg_path": os.path.relpath(p, PKG).replace(os.sep, "/"),
            })
            continue
        pb = open(p, "rb").read()
        rows.append({
            "repo_path": f,
            "pkg_path": os.path.relpath(p, PKG).replace(os.sep, "/"),
            "pkg_bytes": len(pb),
            "pkg_sha256": hashlib.sha256(pb).hexdigest(),
            "pkg_mtime": datetime.datetime.fromtimestamp(
                os.path.getmtime(p)).strftime("%Y-%m-%d %H:%M:%S"),
            "normalized_equal": head.replace(b"\r\n", b"\n") == pb.replace(b"\r\n", b"\n"),
        })
    same = [r for r in rows if r["normalized_equal"]]
    diff = [r for r in rows if not r["normalized_equal"]]
    head_sha = subprocess.run(["git", "rev-parse", "origin/live-dub-ext"],
                              cwd=REPO, capture_output=True, text=True).stdout.strip()
    head_meta = subprocess.run(
        ["git", "show", "-s", "--format=%H|%ci|%s", "origin/live-dub-ext"],
        cwd=REPO, capture_output=True, text=True).stdout.strip()

    mt_dirs = sorted(os.listdir(os.path.join(PKG, "models", "mt")))
    out_json = {
        "tool": "app297_ext_sync_scan",
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "purpose": ("compare EXT repo origin/live-dub-ext HEAD against the shipped "
                    "v2.7 delivery package (read-only)"),
        "ext_repo_head": head_sha,
        "ext_repo_head_meta": head_meta,
        "pkg_root": PKG,
        "compared_files": len(rows),
        "normalized_equal_count": len(same),
        "differing_count": len(diff),
        "differing": diff,
        "missing_in_pkg_count": len(missing),
        "missing_in_pkg": missing,
        "banner_fact": {
            "pkg_bridge_py_line": "ext/bridge/bridge.py:4723",
            "pkg_hardcoded_banner": ("真实引擎已接线：ASR(R2T2 INT8@...) -> "
                                     "MT(Hy-MT2 INT8@...) -> TTS(Qwen3-TTS@...)"),
            "pkg_models_mt_dirs": mt_dirs,
            "measured_asr_family": "r2t2",
            "measured_asr_label": "R2T2 INT8",
            "measured_mt_dir": "models/mt/mt3-int8sym-cw-q",
            "measured_mt_name": "Hy-MT3",
            "conclusion": ("package banner says Hy-MT2 but the package actually loads "
                           "Hy-MT3 => customer-visible wrong banner; fixed upstream in "
                           "360011bc (EXT v0.4.30); package still 0.4.29"),
        },
        "missing_sidecar_note": (
            "ext/tts_cuda_sidecar_ext.py absent from package is BENIGN: it is the EXT "
            "ICL (ref_text) variant; absence makes EXT use the App sidecar "
            "app/tts_cuda_sidecar.py (xvec_only=True), which matches APP-089 2a / "
            "TTS 80-83 policy => do NOT add it"),
    }
    p = os.path.join(REPO, "results", "app", "app297_ext_sync_scan.json")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out_json, f, ensure_ascii=False, indent=1)
    b = open(p, "rb").read()
    print("WROTE", p, len(b), "B sha", hashlib.sha256(b).hexdigest())
    print("compared", len(rows), "same", len(same), "diff", len(diff),
          "missing", len(missing))
    for d in diff:
        print("  DIFF", d["repo_path"], d["pkg_bytes"])
    for m in missing:
        print("  MISS", m["repo_path"])


if __name__ == "__main__":
    main()
