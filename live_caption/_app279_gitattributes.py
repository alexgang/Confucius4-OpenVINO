# -*- coding: utf-8 -*-
"""APP-279: add a per-file `-text` rule for the new archive companion.

Why: §279's body cites the companion's SHA256 (computed over DISK bytes).
The repo has core.autocrlf=true, so without a `-text` rule a fresh clone
would normalize line endings and the cited SHA would not match => a false
FAIL for the reviewer.  This mirrors the existing §222/§226 convention
(per-file paths only, no wildcards).

Note: the working copy of .gitattributes had been rewritten by
`git checkout --` (autocrlf=true re-applied CRLF to a file stored with LF).
This script restores the HEAD blob bytes verbatim and THEN appends the
rule, so the only change vs HEAD is the appended block.
"""
import hashlib
import os
import subprocess

P = ".gitattributes"
RULE = "/status/app/STATUS_APP_sec275_278_detail_20261203.md -text"
COMMENT = (
    "# \u2014 APP-279 \u00a7279\uff1a\u672c\u8f6e\u65b0\u589e\u5f52\u6863\u4ef6\u540c\u6837\u6309**\u78c1\u76d8\u539f\u59cb\u5b57\u8282**\u5165\u5e93"
    "\uff08\u00a7279 \u6b63\u6587\u5f15\u7528\u5176 SHA256\uff09\n"
)


def main():
    # authoritative bytes = HEAD blob (LF, 2822 B)
    head = subprocess.check_output(["git", "cat-file", "blob", "HEAD:" + P])
    disk = open(P, "rb").read()
    print("HEAD_BLOB_BYTES", len(head), "SHA", hashlib.sha256(head).hexdigest()[:16])
    print("DISK_BEFORE_BYTES", len(disk), "SHA", hashlib.sha256(disk).hexdigest()[:16])

    base = head
    assert base.count(RULE.encode("utf-8")) == 0, "rule already present in HEAD"
    assert base.endswith(b"\n")
    assert base.count(b"\r\n") == 0, "HEAD blob should be LF-only"

    add = COMMENT.encode("utf-8") + RULE.encode("utf-8") + b"\n"
    out = base + add

    # invariants on the intended output
    t = out.decode("utf-8")
    assert out[:len(base)] == base, "HEAD bytes changed"
    assert t.count(chr(0xFFFD)) == 0
    assert out.count(b"\r\n") == 0, "no CRLF expected"
    assert out.count(RULE.encode("utf-8")) == 1
    assert out.endswith(b"\n")

    tmp = P + ".tmp_write"
    with open(tmp, "wb") as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, P)

    rb = open(P, "rb").read()
    checks = [
        ("bytes_match", rb == out),
        ("head_prefix_unchanged", rb[:len(base)] == base),
        ("rule_once", rb.count(RULE.encode("utf-8")) == 1),
        ("no_ufffd", rb.decode("utf-8").count(chr(0xFFFD)) == 0),
        ("no_crlf", rb.count(b"\r\n") == 0),
        ("utf8_ok", COMMENT.encode("utf-8") in rb),
    ]
    fails = 0
    for k, v in checks:
        print(("PASS" if v else "FAIL"), k)
        if not v:
            fails += 1
    print("NEW_BYTES", len(rb), "SHA", hashlib.sha256(rb).hexdigest()[:16])
    print("FAILS", fails)
    if fails:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
