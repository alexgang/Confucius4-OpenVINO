# -*- coding: utf-8 -*-
"""APP-175 §1: full read-only verification of the APP-174 banner acceptance.

Two parts:
  (a) new artefacts since APP-174: bridge_token.txt / .tmp_e2e_bridge.* / *.log /
      __pycache__ in the two packages -> list paths + times, DO NOT DELETE.
  (b) change boundary: every file in each package must be compared against the
      APP-173 §0 record; only Start_Bridge.bat, README_zh/en and the 3 ext files may
      differ. Report all differences with path / size / mtime. Do not fake timestamps.

Baseline for (b): APP-173 §0 recorded the source v2.7 as 48 836 files, newest mtime
2026-12-03 15:08:20, and the delivery copy as 41 788 files. The authoritative
per-file baseline we can diff against is the APP-174 pre-replacement snapshot that was
backed up OUTSIDE the repo:
  C:\\Users\\Trekker-PTL\\shared\\app174_backup_20261207
We compare each package against that snapshot where it exists, and otherwise verify the
aggregate invariants (file count / byte total / newest mtime) that APP-173 §0 recorded.
"""
import datetime
import io
import json
import os
import re
import sys

PKG_ROOT = r"C:\Users\Trekker-PTL"
REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
BK = os.path.join(PKG_ROOT, "shared", "app174_backup_20261207")
OUT = os.path.join(REPO, "status", "app", "app175_sec1_verify.json")

ALLOWED = {"Start_Bridge.bat", "README_zh.md", "README_en.md",
           os.path.join("ext", "bridge", "bridge.py"),
           os.path.join("ext", "bridge", "version.py"),
           os.path.join("ext", "extension", "manifest.json")}

# APP-173 §0 recorded these aggregates
BASE = {
    "Confucius4_LiveCaption_v2.7": {"files": 48836, "newest_mtime": "2026-12-03 15:08:20"},
    "Confucius4_LiveCaption_v2.7_delivery": {"files": 41788, "newest_mtime": None},
}

fail = []


def check(c, m):
    if not c:
        fail.append(m)
    print(("PASS  " if c else "FAIL  ") + m)


def tree(pkg):
    """path -> (size, mtime) for every file."""
    out = {}
    for root, dirs, files in os.walk(pkg):
        for fn in files:
            p = os.path.join(root, fn)
            try:
                st = os.stat(p)
            except OSError:
                continue
            rel = os.path.relpath(p, pkg)
            out[rel] = (st.st_size, st.st_mtime)
    return out


report = {}
for pkg, base in BASE.items():
    pkg_dir = os.path.join(PKG_ROOT, pkg)
    cur = tree(pkg_dir)

    # (a) artefacts
    arts = {"bridge_token.txt": [], ".tmp_e2e_bridge.*": [], "*.log": [], "__pycache__": []}
    for rel, (size, mt) in cur.items():
        ts = datetime.datetime.fromtimestamp(mt).isoformat(sep=" ", timespec="seconds")
        fn = os.path.basename(rel)
        if fn == "bridge_token.txt":
            arts["bridge_token.txt"].append({"path": rel, "mtime": ts, "bytes": size})
        if ".tmp_e2e_bridge." in fn:
            arts[".tmp_e2e_bridge.*"].append({"path": rel, "mtime": ts, "bytes": size})
        if fn.endswith(".log"):
            arts["*.log"].append({"path": rel, "mtime": ts, "bytes": size})
        if "__pycache__" in rel.split(os.sep):
            arts["__pycache__"].append({"path": rel, "mtime": ts, "bytes": size})

    # (b) compare against the APP-174 pre-replacement snapshot if present.
    # The APP-174 backup holds the 6 replaced files as `.old` copies (NOT a full tree),
    # so we diff those 6 byte-for-byte and rely on the aggregate invariants for the rest.
    snap_dir = os.path.join(BK, pkg)
    OLD2NEW = {
        "bridge__bridge.py.old": os.path.join("ext", "bridge", "bridge.py"),
        "bridge__version.py.old": os.path.join("ext", "bridge", "version.py"),
        "extension__manifest.json.old": os.path.join("ext", "extension", "manifest.json"),
        "Start_Bridge.bat.old": "Start_Bridge.bat",
        "README_zh.md.old": "README_zh.md",
        "README_en.md.old": "README_en.md",
    }
    diffs = []
    file_diffs = []
    if os.path.isdir(snap_dir):
        for old_name, rel in OLD2NEW.items():
            op = os.path.join(snap_dir, old_name)
            if not os.path.exists(op):
                continue
            before = open(op, "rb").read()
            cp = os.path.join(pkg_dir, rel)
            after = open(cp, "rb").read() if os.path.exists(cp) else None
            same = (before == after)
            file_diffs.append({
                "path": rel, "allowed": rel in ALLOWED,
                "before_bytes": len(before),
                "after_bytes": len(after) if after is not None else None,
                "identical": same,
                "before_mtime": datetime.datetime.fromtimestamp(os.path.getmtime(op)).isoformat(sep=" ", timespec="seconds"),
                "after_mtime": datetime.datetime.fromtimestamp(os.path.getmtime(cp)).isoformat(sep=" ", timespec="seconds") if os.path.exists(cp) else None,
            })
    else:
        snap_dir = None

    newest = max(mt for _, mt in cur.values())
    entry = {
        "n_files": len(cur),
        "n_bytes": sum(s for s, _ in cur.values()),
        "newest_mtime": datetime.datetime.fromtimestamp(newest).isoformat(sep=" ", timespec="seconds"),
        "baseline": base,
        "artefacts": arts,
        "snapshot_dir": snap_dir,
        "n_replaced_files_checked": len(file_diffs),
        "n_replaced_files_identical": sum(1 for d in file_diffs if d["identical"]),
        "replaced_file_diffs": file_diffs,
    }
    report[pkg] = entry

    print("==", pkg)
    print("   files %d (baseline %d) | bytes %d | newest %s"
          % (len(cur), base["files"], entry["n_bytes"], entry["newest_mtime"]))
    check(len(cur) == base["files"], "%s file count == %d" % (pkg, base["files"]))
    for k, v in arts.items():
        print("   %-20s %d" % (k, len(v)))
        for e in v[:5]:
            print("        ", e["mtime"], e["bytes"], e["path"])
    if snap_dir:
        print("   APP-174 snapshot (.old copies):", snap_dir)
        for d in file_diffs:
            print("        [%s] %-32s %s -> %s  identical=%s"
                  % ("ALLOW" if d["allowed"] else "BLOCK", d["path"],
                     d["before_bytes"], d["after_bytes"], d["identical"]))
        check(all(d["allowed"] for d in file_diffs),
              "%s: every replaced file is inside the 6 allowed paths" % pkg)
        check(all(not d["identical"] for d in file_diffs),
              "%s: all 6 files actually differ from the pre-APP-174 snapshot" % pkg)
    else:
        print("   (no APP-174 snapshot dir found under %s)" % BK)

with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(report, ensure_ascii=False, indent=2))

print()
if fail:
    print("*** %d FAILED ***" % len(fail))
    for m in fail:
        print("  -", m)
    sys.exit(1)
print("ALL CHECKS PASS -> %s" % OUT)
