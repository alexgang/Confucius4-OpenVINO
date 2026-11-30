#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""app529 - rc11 half-delivery + model-identity verification.

Scope (read-only, static, no model load, no device):
  A. MANIFEST internal consistency: recorded sha256 of models/mt/mt2-int8sym-cw-q
     vs the actual file bytes inside the package dir.
  B. MANIFEST vs copy source (hy_bench\\ov\\mt2-int8sym-cw-q): the APP-107 claim
     "12 files / per-file SHA256 identical to source dir".
  C. Half-delivery: zip member bytes == package dir bytes (App code + docs +
     MANIFEST + release.json + all 12 mt model files).
  D. Hygiene negatives: no .pyc in zip, no __pycache__ dir member in zip,
     no int4 model dir/file in zip or package dir.

Discrimination: every check compares CONTENT (sha256), not names only.
A "PASS" that could not be produced by a wrong/old artifact would be a bug:
  - if the zip were stale (old INT4 build), check C fails on mt file bytes
    and check D fails on int4 members;
  - if the package dir were tampered, check A fails;
  - if the copy source drifted, check B fails.

Outputs: results/app/app529_rc11_zip_pkg_halfdelivery_evidence.json
"""
import hashlib
import json
import os
import sys
import time
import zipfile

PKG = os.environ.get("APP529_PKG",
                     r"C:\Users\Trekker-PTL\Confucius4_LiveCaption_MiniMVP_v1.0-rc11")
ZIP = os.environ.get("APP529_ZIP",
                     r"C:\Users\Trekker-PTL\shared\minimvp\Confucius4_LiveCaption_MiniMVP_v1.0-rc11_perftest.zip")
SRC = os.environ.get("APP529_SRC",
                     r"C:\Users\Trekker-PTL\hy_bench\ov\mt2-int8sym-cw-q")
OUT = os.environ.get("APP529_OUT",
                     r"C:\Users\Trekker-PTL\confucius4-openvino\results\app\app529_rc11_zip_pkg_halfdelivery_evidence.json")
MT_REL = os.environ.get("APP529_MT_REL", "models/mt/mt2-int8sym-cw-q")

CODE_REL = [
    "app/tts_worker.py",
    "app/tts_service.py",
    "app/tts_engine.py",
    "app/device_config.py",
    "app/translator.py",
    "app/live_caption_app.py",
    "app/MANIFEST.json",
    "release.json",
    "package_profile.json",
    "README_zh.md",
    "README_en.md",
    "README_perftest.txt",
    "Diagnose.bat",
    "Start_LiveCaption.bat",
    "Start_Bridge.bat",
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def main():
    t0 = time.time()
    checks = []
    ev = {
        "tool": "app529_rc11_zip_pkg_halfdelivery",
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "pkg_dir": PKG,
        "zip": ZIP,
        "copy_source": SRC,
    }

    def add(name, ok, **kw):
        checks.append(dict(name=name, **{"pass": bool(ok)}, **kw))
        return bool(ok)

    # ---------- A. MANIFEST internal consistency ----------
    man_path = os.path.join(PKG, "app", "MANIFEST.json")
    man = json.load(open(man_path, encoding="utf-8"))
    # MANIFEST["models"] keys are relative to pkg_models_root (e.g. "mt/mt2-int8sym-cw-q")
    MT_KEY = os.environ.get("APP529_MT_KEY", "mt/mt2-int8sym-cw-q")
    mt_entry = man.get("models", {}).get(MT_KEY, {})
    man_files = mt_entry.get("files", [])
    mt_cfg = mt_entry.get("config", {}) or {}
    add("A0_manifest_mt_entry_present", bool(mt_entry),
        n_files=len(man_files),
        source_path=mt_entry.get("source_path"),
        source_model=mt_entry.get("source_model"),
        optional=mt_entry.get("optional"),
        pkg_exists=mt_entry.get("pkg_exists"),
        note=mt_entry.get("note"),
        config=mt_cfg)
    add("A1_manifest_mt_file_count_is_12", len(man_files) == 12, n_files=len(man_files))

    def _rel_of(rec):
        """Package-dir relative path of one manifest file record."""
        nm = rec.get("name")
        if not nm:
            return None
        return MT_REL + "/" + nm.replace("\\", "/")

    manifest_mismatch = []
    manifest_ok = 0
    for rec in man_files:
        rel = _rel_of(rec)
        if not rel:
            manifest_mismatch.append({"rel": None, "why": "no name field"})
            continue
        p = os.path.join(PKG, rel.replace("/", os.sep))
        if not os.path.isfile(p):
            manifest_mismatch.append({"rel": rel, "why": "file missing in pkg dir"})
            continue
        actual = sha256_file(p)
        rec_sha = rec.get("sha256") or rec.get("sha")
        if rec_sha and rec_sha.lower() == actual.lower():
            manifest_ok += 1
        else:
            manifest_mismatch.append({"rel": rel, "recorded": rec_sha, "actual": actual})
    add("A2_manifest_sha_matches_pkg_bytes", not manifest_mismatch and manifest_ok == 12,
        n_matched=manifest_ok, n_mismatch=len(manifest_mismatch),
        mismatches=manifest_mismatch[:12],
        manifest_all_match_field=man.get("all_match"),
        manifest_n_mismatches_field=man.get("n_mismatches"))
    add("A3_manifest_self_report_consistent",
        (man.get("all_match") is True) and (man.get("n_mismatches") == 0),
        all_match=man.get("all_match"), n_mismatches=man.get("n_mismatches"))

    # ---------- B. MANIFEST vs copy source ----------
    src_mismatch = []
    src_ok = 0
    for rec in man_files:
        sp = rec.get("source_path")
        rel = _rel_of(rec)
        if not sp or not rel:
            src_mismatch.append({"rel": rel, "why": "missing source_path/name"})
            continue
        if not os.path.isfile(sp):
            src_mismatch.append({"rel": rel, "why": "source file missing", "source_path": sp})
            continue
        s_sha = sha256_file(sp)
        p_sha = sha256_file(os.path.join(PKG, rel.replace("/", os.sep)))
        if s_sha == p_sha:
            src_ok += 1
        else:
            src_mismatch.append({"rel": rel, "source_sha": s_sha, "pkg_sha": p_sha})
    add("B1_pkg_bytes_equal_copy_source", not src_mismatch and src_ok == 12,
        n_matched=src_ok, n_mismatch=len(src_mismatch), mismatches=src_mismatch[:12])

    # B2: the MANIFEST's own recorded source_sha256 must match the real source file
    rec_mismatch = []
    rec_ok = 0
    for rec in man_files:
        sp = rec.get("source_path")
        recorded = (rec.get("source_sha256") or "").lower()
        if not sp or not os.path.isfile(sp):
            rec_mismatch.append({"name": rec.get("name"), "why": "source file missing"})
            continue
        actual = sha256_file(sp)
        if recorded and recorded == actual and rec.get("match") is True:
            rec_ok += 1
        else:
            rec_mismatch.append({"name": rec.get("name"), "recorded": recorded,
                                 "actual": actual, "match_field": rec.get("match")})
    add("B2_manifest_recorded_source_sha_true", not rec_mismatch and rec_ok == 12,
        n_matched=rec_ok, n_mismatch=len(rec_mismatch), mismatches=rec_mismatch[:12])

    # ---------- C. zip == package dir (half-delivery) ----------
    z = zipfile.ZipFile(ZIP)
    names = z.namelist()
    tops = {n.split("/")[0] for n in names if n}
    prefix = (tops.pop() + "/") if len(tops) == 1 else ""
    zip_files = [n for n in names if not n.endswith("/")]
    ev["zip_prefix"] = prefix
    ev["zip_n_entries"] = len(names)
    ev["zip_n_files"] = len(zip_files)
    ev["pkg_n_files"] = sum(len([f for f in fs if os.path.isfile(os.path.join(r, f))])
                            for r, _, fs in os.walk(PKG))
    add("C0_zip_single_top_prefix", bool(prefix), prefix=prefix)
    add("C1_zip_file_count_matches_pkg", len(zip_files) == ev["pkg_n_files"],
        zip_files=len(zip_files), pkg_files=ev["pkg_n_files"])

    code_res = []
    for rel in CODE_REL:
        zp = os.path.join(PKG, rel.replace("/", os.sep))
        member = prefix + rel.replace(os.sep, "/")
        if not os.path.isfile(zp):
            code_res.append({"rel": rel, "why": "missing in pkg dir"})
            continue
        if member not in names:
            code_res.append({"rel": rel, "why": "missing in zip"})
            continue
        d = sha256_file(zp)
        z_sha = sha256_bytes(z.read(member))
        code_res.append({"rel": rel, "pkg_sha": d, "zip_sha": z_sha,
                         "match": d == z_sha, "bytes": os.path.getsize(zp)})
    code_ok = all(r.get("match") for r in code_res)
    add("C2_app_code_and_docs_zip_eq_pkg", code_ok and len(code_res) == len(CODE_REL),
        n_checked=len(code_res), n_match=sum(1 for r in code_res if r.get("match")),
        detail=code_res)

    mt_res = []
    for rec in man_files:
        rel = _rel_of(rec)
        if not rel:
            continue
        zp = os.path.join(PKG, rel.replace("/", os.sep))
        member = prefix + rel.replace(os.sep, "/")
        if member not in names:
            mt_res.append({"rel": rel, "why": "missing in zip"})
            continue
        d = sha256_file(zp)
        z_sha = sha256_bytes(z.read(member))
        mt_res.append({"rel": rel, "match": d == z_sha, "bytes": os.path.getsize(zp)})
    add("C3_mt_model_files_zip_eq_pkg",
        bool(mt_res) and all(r.get("match") for r in mt_res),
        n_checked=len(mt_res), n_match=sum(1 for r in mt_res if r.get("match")),
        n_mismatch=sum(1 for r in mt_res if not r.get("match")))

    # ---------- D. hygiene negatives ----------
    zip_pyc = [n for n in names if n.lower().endswith(".pyc")]
    zip_pyc_cache = [n for n in names if "__pycache__" in n]
    add("D1_no_pyc_in_zip", not zip_pyc, n=len(zip_pyc), sample=zip_pyc[:5])
    add("D2_no_pycache_member_in_zip", not zip_pyc_cache, n=len(zip_pyc_cache),
        sample=zip_pyc_cache[:5])

    zip_int4 = [n for n in names if "int4" in n.lower()]
    add("D3_no_int4_member_in_zip", not zip_int4, n=len(zip_int4), sample=zip_int4[:8])
    pkg_int4 = []
    for r, dirs, fs in os.walk(os.path.join(PKG, "models")):
        for d in dirs:
            if "int4" in d.lower():
                pkg_int4.append(os.path.relpath(os.path.join(r, d), PKG).replace(os.sep, "/"))
        for f in fs:
            if "int4" in f.lower():
                pkg_int4.append(os.path.relpath(os.path.join(r, f), PKG).replace(os.sep, "/"))
    add("D4_no_int4_model_in_pkg_dir", not pkg_int4, n=len(pkg_int4), sample=pkg_int4[:8])

    dir_mt = sorted(d for d in os.listdir(os.path.join(PKG, "models", "mt")))
    add("D5_pkg_models_mt_has_only_int8cw", dir_mt == ["mt2-int8sym-cw-q"], found=dir_mt)

    z.close()

    n_pass = sum(1 for c in checks if c["pass"])
    verdict = "PASS" if n_pass == len(checks) else "FAIL"
    ev.update({
        "verdict": verdict,
        "n_checks": len(checks),
        "n_pass": n_pass,
        "n_fail": len(checks) - n_pass,
        "checks": checks,
        "elapsed_sec": round(time.time() - t0, 1),
    })
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=2)
    print(json.dumps({"verdict": verdict, "n_checks": len(checks),
                      "n_pass": n_pass, "n_fail": len(checks) - n_pass},
                     ensure_ascii=False))
    for c in checks:
        if not c["pass"]:
            print("FAIL:", c["name"], {k: v for k, v in c.items()
                                       if k not in ("name", "detail", "mismatches")})
    print("evidence:", OUT)
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
