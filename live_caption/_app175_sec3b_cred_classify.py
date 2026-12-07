# -*- coding: utf-8 -*-
"""APP-175 §3 (G-127) part 2: classify the §3 scan hits into REAL credential patterns
vs benign keyword noise.

The §3 scan flagged:
  * 'token'  -> mostly the WORD "token" in ordinary JSON keys (e.g. bridge_token.txt,
                token_gate). Those are not credentials.
  * 'long_base64' -> mostly 64-hex sha256 digests (our own fingerprints) and long
                python import paths, not base64 secrets.

This script re-scans the same blobs with TIGHTER, credential-shaped patterns and
classifies each hit into a category. It reports COUNTS, PATHS and TYPES only.
It never prints a matched value.
"""
import json
import io
import os
import re
import subprocess
import sys
import collections

REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
RANGE = "d00dde09..514dcff7"
OUT = os.path.join(REPO, "status", "app", "app175_g127_cred_scan.json")

# credential-SHAPED patterns (a keyword alone is not a credential)
CRED_PATTERNS = [
    # a keyword immediately followed by an assignment of a non-trivial secret value
    ("secret_assignment", re.compile(
        rb"(?i)\b(?:api[_-]?key|secret|password|passwd|pwd|auth[_-]?token|access[_-]?token|refresh[_-]?token)"
        rb"\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{12,}[\"']?")),
    # Authorization header with a value
    ("authorization_header", re.compile(
        rb"(?i)\bauthorization\s*[:=]\s*[\"']?(?:bearer|basic|token)?\s*[A-Za-z0-9_\-\.]{12,}")),
    # a cookie assignment carrying a value
    ("cookie_value", re.compile(
        rb"(?i)\b(?:set[_-]?cookie|cookie)\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{16,}")),
    # provider-style keys
    ("sk_style_key", re.compile(rb"\bsk-[A-Za-z0-9]{16,}")),
    ("gh_style_token", re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{16,}")),
    ("xoxb_style", re.compile(rb"\bxox[baprs]-[A-Za-z0-9\-]{10,}")),
    # long base64 that is NOT a pure hex digest (sha256/md5 fingerprints)
    ("base64_blob", re.compile(
        rb"(?<![0-9a-fA-F])[A-Za-z0-9+/]{40,}={0,2}(?![0-9a-fA-F])")),
    # a URL carrying a token parameter
    ("url_token_param", re.compile(rb"\?(?:[A-Za-z_]*[Tt]oken|access_token|api_key|key|secret)=[^&\s\"'<>]{8,}")),
    # JWT shape
    ("jwt", re.compile(rb"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}")),
]

HEX64 = re.compile(rb"^[0-9a-f]{40,128}$")


def run(args):
    p = subprocess.run(args, cwd=REPO, capture_output=True)
    return p.returncode, p.stdout


def main():
    rc, commits_out = run(["git", "rev-list", RANGE])
    commits = [c.strip() for c in commits_out.decode().splitlines() if c.strip()]

    # collect candidate paths per commit
    hits = collections.defaultdict(lambda: collections.Counter())
    path_commits = collections.defaultdict(set)
    scanned = 0
    for c in commits:
        rc, names_out = run(["git", "ls-tree", "-r", "--name-only", c])
        for n in names_out.decode("utf-8", "replace").splitlines():
            n = n.strip()
            if not n:
                continue
            low = n.lower()
            keep = (low.endswith(".json") or low.endswith(".html")
                    or "verify_sent_email" in low or "build_email_body" in low)
            if not keep:
                continue
            rc2, blob = run(["git", "show", "%s:%s" % (c, n)])
            if rc2 != 0:
                continue
            scanned += 1
            for name, pat in CRED_PATTERNS:
                for m in pat.finditer(blob):
                    val = m.group(0)
                    if name == "base64_blob":
                        # a pure-hex digest is our own fingerprint, not a secret
                        core = val.rstrip(b"=")
                        if HEX64.match(core):
                            continue
                        if b"\\" in val or b"/" not in val and b"+" not in val:
                            # a long word with no base64 alphabet mix => import path
                            if not re.search(rb"[+/]", core):
                                continue
                    hits[n][name] += 1
                    path_commits[n].add(c)

    totals = collections.Counter()
    for c in hits.values():
        for t, n in c.items():
            totals[t] += n
    report = {
        "range": RANGE,
        "n_commits_in_range": len(commits),
        "n_blobs_scanned": scanned,
        "patterns": [n for n, _ in CRED_PATTERNS],
        "n_paths_with_credential_shaped_hits": len(hits),
        "totals_by_type": dict(totals),
        "by_path": {p: {"n_hits_by_type": dict(c),
                        "n_commits": len(path_commits[p]),
                        "commits": sorted(path_commits[p])}
                    for p, c in sorted(hits.items())},
    }
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=2))

    print("blobs scanned:", scanned)
    print("paths with credential-shaped hits:", len(hits))
    print("totals by type:", report["totals_by_type"])
    print()
    for p, d in sorted(hits.items(), key=lambda kv: -sum(kv[1].values()))[:40]:
        print("  %-70s %s (in %d commits)" % (p[:70], dict(d), len(path_commits[p])))
    print()
    print("report ->", OUT, os.path.getsize(OUT), "B")


if __name__ == "__main__":
    main()
