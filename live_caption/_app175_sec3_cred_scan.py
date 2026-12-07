# -*- coding: utf-8 -*-
"""APP-175 §3 (G-127): read-only credential scan over public-repo history blobs.

Scope: commits d00dde09..514dcff7 -> paths matching email .json/.html artefacts and the
verify_sent_email / build_email_body scripts. For each (commit, path) we run
`git show <commit>:<path>` and regex-scan for: token, cookie, authorization, api_key,
sk-, long base64, URLs carrying ?token=.

REPORT ONLY counts + paths + hit types. NEVER print the matched value.
"""
import json
import os
import re
import subprocess
import sys

REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
RANGE = "d00dde09..514dcff7"
OUT = os.path.join(REPO, "status", "app", "app175_g127_cred_scan.json")

PATTERNS = [
    ("token", re.compile(rb"(?i)token")),
    ("cookie", re.compile(rb"(?i)cookie")),
    ("authorization", re.compile(rb"(?i)authorization")),
    ("api_key", re.compile(rb"(?i)api[_-]?key")),
    ("sk-", re.compile(rb"\bsk-[A-Za-z0-9_\-]{8,}")),
    ("long_base64", re.compile(rb"[A-Za-z0-9+/]{40,}={0,2}")),
    ("url_token_param", re.compile(rb"\?token=")),
]


def run(args):
    p = subprocess.run(args, cwd=REPO, capture_output=True)
    return p.returncode, p.stdout


def scan_blob(blob):
    counts = {}
    for name, pat in PATTERNS:
        n = len(pat.findall(blob))
        if n:
            counts[name] = n
    return counts


def main():
    rc, out = run(["git", "rev-list", "--name-only", RANGE])
    print("rev-list rc", rc)
    paths = {}
    for line in out.decode("utf-8", "replace").splitlines():
        s = line.strip()
        if not s:
            continue
        paths.setdefault(s, [])

    # candidate paths: email artefacts + the two named script families
    cands = []
    for p in sorted(paths):
        low = p.lower()
        if low.endswith(".json") or low.endswith(".html"):
            cands.append(p)
        elif "verify_sent_email" in low or "build_email_body" in low:
            cands.append(p)
    print("candidate paths in range:", len(cands))

    # every blob version of each candidate path across the whole repo history that the
    # range touches (plus the range's own commits)
    rc, commits_out = run(["git", "rev-list", RANGE])
    commits = [c.strip() for c in commits_out.decode().splitlines() if c.strip()]
    print("commits in range:", len(commits))

    findings = []
    scanned = 0
    for c in commits:
        rc, names_out = run(["git", "ls-tree", "-r", "--name-only", c])
        names = [n.strip() for n in names_out.decode("utf-8", "replace").splitlines() if n.strip()]
        for n in names:
            low = n.lower()
            keep = (low.endswith(".json") or low.endswith(".html")
                    or "verify_sent_email" in low or "build_email_body" in low)
            if not keep:
                continue
            rc2, blob = run(["git", "show", "%s:%s" % (c, n)])
            if rc2 != 0:
                continue
            scanned += 1
            counts = scan_blob(blob)
            if counts:
                findings.append({
                    "commit": c,
                    "path": n,
                    "n_hit_by_type": counts,
                    "n_hit_total": sum(counts.values()),
                    "blob_bytes": len(blob),
                })

    report = {
        "range": RANGE,
        "n_commits_in_range": len(commits),
        "n_blobs_scanned": scanned,
        "patterns": [n for n, _ in PATTERNS],
        "n_findings": len(findings),
        "findings": findings,
        "by_path": {},
        "by_type": {},
    }
    for f in findings:
        report["by_path"].setdefault(f["path"], []).append(f["commit"])
        for t, n in f["n_hit_by_type"].items():
            report["by_type"][t] = report["by_type"].get(t, 0) + n
    with open(OUT, "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)

    print()
    print("blobs scanned:", scanned)
    print("findings (blob-level):", len(findings))
    print("hit totals by type:", report["by_type"])
    print("distinct paths with hits:", len(report["by_path"]))
    for p, cs in sorted(report["by_path"].items()):
        print("  ", p, "in", len(cs), "commit(s)")
    print("report ->", OUT, os.path.getsize(OUT), "B")


if __name__ == "__main__":
    main()
