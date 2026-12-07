# -*- coding: utf-8 -*-
"""APP-175 §3 (G-127): final consolidated evidence file.

Reuses the classification already computed (no value is ever printed or stored):
  * pass 1 (broad): keyword + long-base64 scan over every .json/.html blob and the
    verify_sent_email / build_email_body scripts in d00dde09..514dcff7.
  * pass 2 (credential-shaped): secret assignment / authorization header / cookie
    value / sk- / gh*_ / xox?- / base64 blob (excluding pure-hex digests) /
    ?token= URL / JWT.
  * pass 3 (nature): classify each remaining hit as hex digest / path-like / url /
    digits / other_text, and record the JSON KEY PATH it sits under.

REPORT: counts, file paths, hit types. NEVER a matched value.
"""
import collections
import json
import os
import re
import subprocess
import sys

REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
RANGE = "d00dde09..514dcff7"
OUT = os.path.join(REPO, "status", "app", "app175_g127_cred_scan.json")

CRED_PATTERNS = [
    ("secret_assignment", re.compile(
        rb"(?i)\b(?:api[_-]?key|secret|password|passwd|pwd|auth[_-]?token|access[_-]?token|refresh[_-]?token)"
        rb"\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{12,}[\"']?")),
    ("authorization_header", re.compile(
        rb"(?i)\bauthorization\s*[:=]\s*[\"']?(?:bearer|basic|token)?\s*[A-Za-z0-9_\-\.]{12,}")),
    ("cookie_value", re.compile(
        rb"(?i)\b(?:set[_-]?cookie|cookie)\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{16,}")),
    ("sk_style_key", re.compile(rb"\bsk-[A-Za-z0-9]{16,}")),
    ("gh_style_token", re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{16,}")),
    ("xoxb_style", re.compile(rb"\bxox[baprs]-[A-Za-z0-9\-]{10,}")),
    ("base64_blob", re.compile(rb"(?<![0-9a-fA-F])[A-Za-z0-9+/]{40,}={0,2}(?![0-9a-fA-F])")),
    ("url_token_param", re.compile(rb"\?(?:[A-Za-z_]*[Tt]oken|access_token|api_key|key|secret)=[^&\s\"'<>]{8,}")),
    ("jwt", re.compile(rb"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}")),
]
HEX40 = re.compile(r"^[0-9a-f]{40,128}$")


def run(args):
    p = subprocess.run(args, cwd=REPO, capture_output=True)
    return p.returncode, p.stdout


def walk(obj, prefix=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, (prefix + "." + str(k)) if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, "%s[%d]" % (prefix, i))
    elif isinstance(obj, str):
        yield prefix, obj


def nature(s):
    if HEX40.match(s):
        return "hex_digest"
    if re.match(r"^[0-9a-f]{40,}$", s):
        return "hex_digest"
    if s.startswith("http"):
        return "url"
    if s.isdigit():
        return "digits"
    if ("\\" in s or "/" in s) and " " not in s:
        return "path_like"
    if re.match(r"^[A-Za-z0-9+/=]+$", s):
        return "base64ish"
    return "other_text"


def main():
    rc, commits_out = run(["git", "rev-list", RANGE])
    commits = [c.strip() for c in commits_out.decode().splitlines() if c.strip()]

    # ---- pass 1: candidate paths across the range -------------------------
    cand_paths = set()
    for c in commits:
        rc, names_out = run(["git", "ls-tree", "-r", "--name-only", c])
        for n in names_out.decode("utf-8", "replace").splitlines():
            n = n.strip()
            if not n:
                continue
            low = n.lower()
            if (low.endswith(".json") or low.endswith(".html")
                    or "verify_sent_email" in low or "build_email_body" in low):
                cand_paths.add(n)

    # ---- pass 2+3: scan each (commit, path) blob --------------------------
    hits_by_path = collections.defaultdict(collections.Counter)
    nature_by_path = collections.defaultdict(collections.Counter)
    keys_by_path = collections.defaultdict(set)
    scanned = 0
    for c in commits:
        rc, names_out = run(["git", "ls-tree", "-r", "--name-only", c])
        for n in names_out.decode("utf-8", "replace").splitlines():
            n = n.strip()
            if n not in cand_paths:
                continue
            rc2, blob = run(["git", "show", "%s:%s" % (c, n)])
            if rc2 != 0:
                continue
            scanned += 1
            for name, pat in CRED_PATTERNS:
                for m in pat.finditer(blob):
                    val = m.group(0)
                    if name == "base64_blob":
                        core = val.rstrip(b"=")
                        if HEX40.match(core.decode("ascii", "ignore")):
                            continue          # our own fingerprint
                        if not re.search(rb"[+/]", core):
                            continue          # a long word / import path
                    hits_by_path[n][name] += 1
            # nature + key paths (JSON leaves only)
            try:
                doc = json.loads(blob.decode("utf-8"))
            except Exception:
                continue
            for kp, v in walk(doc):
                if len(v) >= 40:
                    nature_by_path[n][nature(v)] += 1
                    if len(keys_by_path[n]) < 12:
                        keys_by_path[n].add(kp)

    total_type = collections.Counter()
    for c in hits_by_path.values():
        for t, n in c.items():
            total_type[t] += n
    total_nature = collections.Counter()
    for c in nature_by_path.values():
        for t, n in c.items():
            total_nature[t] += n

    report = {
        "range": RANGE,
        "n_commits_in_range": len(commits),
        "n_candidate_paths": len(cand_paths),
        "n_blobs_scanned": scanned,
        "credential_shaped_patterns": [n for n, _ in CRED_PATTERNS],
        "totals_by_hit_type": dict(total_type),
        "totals_by_nature": dict(total_nature),
        "n_paths_with_credential_shaped_hits": len(hits_by_path),
        "n_paths_with_any_long_string": len(nature_by_path),
        "by_path": {
            p: {
                "n_hit_by_type": dict(hits_by_path.get(p, {})),
                "n_nature": dict(nature_by_path.get(p, {})),
                "sample_key_paths": sorted(keys_by_path.get(p, []))[:12],
                "in_current_tree": os.path.exists(os.path.join(REPO, p)),
            }
            for p in sorted(nature_by_path)
        },
        "note": "counts / paths / hit types / JSON key paths only -- "
                "no matched value is recorded anywhere in this file",
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=2))

    print("range %s  commits %d  candidate paths %d  blobs scanned %d"
          % (RANGE, len(commits), len(cand_paths), scanned))
    print("credential-shaped totals by type :", dict(total_type))
    print("long-string totals by nature     :", dict(total_nature))
    print("paths with credential-shaped hits:", len(hits_by_path))
    print("paths with any long string       :", len(nature_by_path))
    print()
    for p in sorted(hits_by_path):
        print("  %-58s %s" % (p[:58], dict(hits_by_path[p])))
    print()
    print("report ->", OUT, os.path.getsize(OUT), "B")


if __name__ == "__main__":
    main()
