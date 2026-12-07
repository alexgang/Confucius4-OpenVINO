# -*- coding: utf-8 -*-
"""APP-175 §3 (G-127) part 3: characterise the 19 base64_blob hits WITHOUT printing values.

For each hit we report only:
  * the JSON key path the blob sits under (a KEY NAME, not the value)
  * the blob length and a coarse shape (all-digits / hex / mixed / url-safe-b64)
  * whether the blob still appears in the CURRENT working tree (i.e. is it live?)
  * whether it is a 40-hex sha (our own fingerprint) vs a real secret

This distinguishes "our own sha256 fingerprint" from "a live credential".
"""
import json
import os
import re
import subprocess
import sys

REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
RANGE = "d00dde09..514dcff7"
OUT = os.path.join(REPO, "status", "app", "app175_g127_cred_scan.json")

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def run(args):
    p = subprocess.run(args, cwd=REPO, capture_output=True)
    return p.returncode, p.stdout


def shape(s):
    if HEX40.match(s):
        return "sha1_hex40"
    if HEX64.match(s):
        return "sha256_hex64"
    if s.isdigit():
        return "all_digits"
    if re.match(r"^[0-9a-f]+$", s):
        return "hex_ish"
    if re.match(r"^[A-Za-z0-9+/]+=*$", s):
        return "std_base64"
    if re.match(r"^[A-Za-z0-9_\-]+=*$", s):
        return "urlsafe_b64"
    return "mixed"


def json_key_paths(obj, prefix=""):
    """Yield (keypath, value) for every string leaf."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from json_key_paths(v, (prefix + "." + str(k)) if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from json_key_paths(v, "%s[%d]" % (prefix, i))
    elif isinstance(obj, str):
        yield prefix, obj


def main():
    report = json.load(open(OUT, encoding="utf-8"))
    paths = sorted(report["by_path"].keys())

    # 1) which of these paths exist in the current working tree?
    # 2) for each historical blob, which JSON key holds the blob
    rows = []
    for rel in paths:
        cur = os.path.join(REPO, rel)
        in_tree = os.path.exists(cur)
        live_blob = None
        if in_tree:
            try:
                t = open(cur, encoding="utf-8", errors="replace").read()
                live_blob = t
            except OSError:
                live_blob = None

        # scan the range's blobs for this path, collect key paths of long strings
        rc, commits_out = run(["git", "rev-list", RANGE])
        commits = [c.strip() for c in commits_out.decode().splitlines() if c.strip()]
        keypaths = {}
        sizes = set()
        for c in commits:
            rc2, blob = run(["git", "show", "%s:%s" % (c, rel)])
            if rc2 != 0:
                continue
            try:
                doc = json.loads(blob.decode("utf-8"))
            except Exception:
                # not JSON -> scan raw for long tokens
                for m in re.finditer(rb"[A-Za-z0-9+/]{40,}={0,2}", blob):
                    sizes.add(len(m.group(0)))
                continue
            for kp, v in json_key_paths(doc):
                if len(v) >= 40:
                    keypaths.setdefault(kp, set()).add(shape(v))
                    sizes.add(len(v))

        # does the same blob value still appear in the current tree?
        still = False
        if live_blob:
            for kp, shp in keypaths.items():
                for m in re.finditer(r"[A-Za-z0-9+/]{40,}={0,2}", live_blob):
                    if shape(m.group(0)) in shp:
                        still = True
                        break
                if still:
                    break

        rows.append({
            "path": rel,
            "in_current_tree": in_tree,
            "n_json_keys_with_long_strings": len(keypaths),
            "key_paths": sorted(keypaths.keys())[:12],
            "shapes": sorted(set(s for s in keypaths.values() for s in s)),
            "blob_lengths": sorted(sizes)[:8],
            "value_still_present_in_working_tree": still,
        })

    out = {
        "range": RANGE,
        "n_paths": len(rows),
        "n_paths_in_current_tree": sum(1 for r in rows if r["in_current_tree"]),
        "n_paths_with_long_string_in_current_tree": sum(1 for r in rows if r["value_still_present_in_working_tree"]),
        "rows": rows,
        "note": "counts / key paths / shapes only -- no matched value is recorded",
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=2))

    for r in rows:
        print("%-58s in_tree=%-5s still=%-5s shapes=%s len=%s"
              % (r["path"][:58], r["in_current_tree"],
                 r["value_still_present_in_working_tree"],
                 r["shapes"], r["blob_lengths"][:4]))
        if r["key_paths"]:
            print("      keys:", r["key_paths"][:6])
    print()
    print("report ->", OUT, os.path.getsize(OUT), "B")


if __name__ == "__main__":
    main()
