#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-286: closing section for the §285 standby round (commit + push evidence).

Append-only. Touches exactly one header timestamp in place and appends one
section. Mirrors the §283 pattern (a small closing section that records the
commit id / push result without self-referencing its own commit id).

Invariants checked IN MEMORY before any write (fail => zero write).
"""
import datetime
import hashlib
import io
import os
import re
import shutil
import sys

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
STATUS = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
CORR = os.path.join(ROOT, "status", "app", "CORRECTIONS_APP.md")
BACKUP = STATUS + ".bak_app286"

OLD_TS = "2026-12-04 03:00:44"
TS = None
COMMIT = "facd9af6d9abfb5f2d31e6383b7cb43964e8364c"
PARENT = "2db8e964a56c35b75b92be9ddfe5bc85bdd39b90"

CAP_BYTES = 40000
CAP_LINES = 300


def sha(b):
    return hashlib.sha256(b).hexdigest()


def atomic_write(path, data: bytes):
    tmp = path + ".tmp_app286"
    with io.open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def fingerprint(path):
    d = open(path, "rb").read()
    st = os.stat(path)
    return {
        "sha256": sha(d),
        "bytes": len(d),
        "mtime": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
    }


def main():
    global TS
    TS = sys.argv[1]

    corr_before = fingerprint(CORR)

    base = open(STATUS, "rb").read()
    base_txt = base.decode("utf-8")
    base_lines = base_txt.split("\n")
    base_crlf = base.count(b"\r\n")
    base_bare_cr = base.count(b"\r") - base_crlf
    base_fffd = base_txt.count("\ufffd")
    base_ack = [l for l in base_lines if l.startswith("last_ack:")]
    assert len(base_ack) == 1, "last_ack line not unique"

    L = []
    A = L.append
    A(TS + " \u00b7 **\u00a7285 \u7684\u5165\u5e93\u51b3\u7b56\u5df2\u6267\u884c**\uff08\u672c\u8282\u4ec5\u8865\u5199\u00a7285 \u91cc\u627f\u8bfa\u7684"
      "\u300c\u63d0\u4ea4\u53f7\u4e0e\u63a8\u9001\u7ed3\u679c\u89c1 \u00a7286\u300d\uff0c**\u4e0d\u6539\u00a7285 \u7684\u4efb\u4f55\u5b57**\uff0c\u4e14"
      "**\u4e0d\u64a4\u56de\u00a7285 \u7684\u4efb\u4f55\u7ed3\u8bba**\uff09\u3002")
    A("- **\u63d0\u4ea4**\uff1a`" + COMMIT + "`\uff08main\uff09\uff0c\u5df2\u63a8\u9001\uff1b`origin/main` == `HEAD` == `" + COMMIT[:8]
      + "`\uff08ahead/behind 0/0\uff09\uff1b\u63d0\u4ea4\u4fe1\u606f = " + COMMIT[:8] + " App sec285: standby round (no new corrections, "
      "last_ack=APP-169) + archive sec282-284 companion |  .gitattributes |  2 + |  live_caption/_app285_verify.py |  101 ++++++ |  "
      "live_caption/_app285_write_status.py |  286 +++++++++++++ |  status/app/STATUS_APP.md |  15 +- |  "
      "status/app/STATUS_APP_sec282_284_detail_20261204.md |  27 ++ | 5 files changed, 508 insertions(+), 23 deletions(-)")
    A("- **\u672c\u6b21\u5165\u5e93\u7684 5 \u4e2a\u6587\u4ef6\uff08\u9010\u6587\u4ef6\uff0c\u65e0\u901a\u914d\u7b26\uff09**\uff1a"
      "`status/app/STATUS_APP.md`\uff0836 527 B\uff09\u3001`status/app/STATUS_APP_sec282_284_detail_20261204.md`\uff088 149 B\uff09\u3001"
      "`.gitattributes`\uff083 409 B\uff1b\u65b0\u589e companion \u7684 `-text` \u89c4\u5219\uff09\u3001`live_caption/_app285_write_status.py`\u3001"
      "`live_caption/_app285_verify.py`\u3002")
    A("- **\u5165\u5e93\u5b8c\u6574\u6027\uff08\u00a7222\uff09**\uff1a\u63d0\u4ea4\u524d\u9010\u6587\u4ef6\u6838 **\u5165\u5e93 blob == \u78c1\u76d8\u5b57\u8282**"
      "\uff08`git rev-parse :f` vs `git hash-object f`\uff09**5/5 SAME**\uff1b\u63a8\u9001\u540e\u4ece **committed blob** \u8bfb\u56de\u590d\u6838\uff0c"
      "`STATUS_APP.md` 36 527 B\u3001companion 8 149 B\uff08\u4ece\u63d0\u4ea4 blob \u8bfb\u51fa\u4ecd\u4e3a 8 149 B\uff09\u3001"
      "`.gitattributes` \u5747\u4e0e\u78c1\u76d8**\u9010\u5b57\u8282\u76f8\u540c**\uff1bcompanion \u5165\u5e93 blob \u4e3a **LF only\uff08CRLF 0\uff09**"
      "\u2192 \u4e0e\u78c1\u76d8\u4e00\u81f4\u3002")
    A("- **\u4e00\u4e2a\u5df2\u4fee\u6b63\u7684\u5f85\u4ea4\u7ed3\u8bba**\uff08\u4e0d\u5f71\u54cd\u672c\u8f6e\u5224\u5b9a\uff0c\u4f46\u8bb0\u4e0b\u4ee5\u514d\u91cd\u590d\uff09\uff1a"
      "`git check-attr text -- status/app/STATUS_APP_sec282_284_detail_20261204.md` \u9996\u6b21\u8fd4\u56de **`text: unspecified`**"
      "\uff08\u521a\u52a0\u7684 `.gitattributes` \u53ea\u5199\u4e86\u6ce8\u91ca\u884c\u3001**\u5c31\u6f0f\u4e86\u8def\u5f84\u89c4\u5219\u884c**\uff09"
      "\u21d2 \u8865\u4e0a `/status/app/STATUS_APP_sec282_284_detail_20261204.md -text` \u540e\u91cd\u8dd1\u53d8\u4e3a **`text: unset`**"
      "\uff08\u4e0e\u65e2\u6709 companion \u4e00\u81f4\uff09\uff1b\u5f53\u65f6 blob \u4e0e\u78c1\u76d8\u4ecd\u4e00\u81f4\uff08\u56e0\u65b0\u6587\u4ef6\u672a\u88ab git \u89e6\u53d1"
      "\uff09\uff0c\u4f46**\u82e5\u4e0d\u8865\u8fd9\u884c\uff0c\u8de8 clone \u65f6\u4f1a\u88ab\u884c\u5c3e\u8f6c\u6362\u800c\u4e0e\u78c1\u76d8 SHA \u5bf9\u4e0d\u4e0a**"
      "\u2192 \u5df2\u5728\u63d0\u4ea4\u524d\u4fee\u6b63\uff0c\u6700\u7ec8 `.gitattributes` \u76f8\u5bf9\u4e0a\u4e00\u4e2a\u63d0\u4ea4\u4ec5\u591a 2 \u884c"
      "\uff08\u6ce8\u91ca\u884c\uff0b\u89c4\u5219\u884c\uff09\u3002")
    A("- **\u5165\u5e93\u5b88\u536b\uff08\u672c\u5730 hook\uff09**\uff1apre-commit \u4e0e pre-push \u5747\u901a\u8fc7\uff1a\u95f8A \u8def\u5f84\u62e6\u622a **0**\u3001"
      "\u95f8B \u5185\u5bb9\u547d\u4e2d **0**\uff08\u63d0\u4ea4\u524d\u626b 5 \u4e2a blob\uff1b\u63a8\u9001\u65f6\u626b 5 \u4e2a blob\uff1b\u63a8\u9001\u8303\u56f4 "
      "`origin/main..HEAD` \uff1d1 \u4e2a\u63d0\u4ea4\uff09\u3002")
    A("- **\u672c\u8f6e\u672a\u505a**\uff1a**\u672a\u53d1\u4fe1**\uff08APP-159 \u5f85\u547d\u8f6e\u53e3\u5f84\uff09\uff1b\u672a\u6253\u5305\u3001\u672a\u7b7e ACCEPTED\u3001"
      "\u672a\u6539\u4efb\u4f55\u5ba2\u6237\u5305\u3001\u672a\u53d6 MACHINE_LOCK\u3001\u672a\u78b0 EXT \u4ed3\u5e93\u5de5\u4f5c\u6811\u3001\u672a force push\uff08\u666e\u901a push\uff09\u3001"
      "**\u672a\u63d0\u4ea4 `CORRECTIONS_APP.md`**\uff08\u5176\u5de5\u4f5c\u6811 ` M` \u4ecd\u4e3a reviewer \u8ffd\u52a0\uff0c\u4fdd\u6301\u539f\u6837\uff09\u3001"
      "\u672a\u541e ASR \u6539\u52a8\uff08`status/asr/STATUS_ASR.md` \u7684 ` M` \u4ecd\u672a add\uff09\uff1b\u672a\u8dd1\u63a8\u7406\u00b7\u6d4b\u901f\u3001\u672a\u8c03 MiniMax\u3002")
    A("- **\u6536\u5c3e\u590d\u6838\u4e00\u81f4\u6027**\uff1a\u6536\u5c3e\u590d\u6d4b `status/app/CORRECTIONS_APP.md` SHA `0cd7afbb95d9c74d\u2026` / 76 985 B / "
      "25 \u6761 / max APP-169\uff0c**\u4e0e\u5f00\u5de5\u65f6\u9010\u5b57\u8282\u4e00\u81f4** \u21d2 \u53ea\u8bfb\u672a\u6539\uff0c\u672c\u8f6e reviewer \u672a\u8ffd\u52a0\u6761\u76ee\u3002")
    A("- **\u672c\u8282\u81ea\u8eab\u7684\u5165\u5e93**\uff1a\u00a7286 \u4f53\u79ef\u5c0f\uff0c\u672c\u8f6e\u4ee5**\u53e6\u4e00\u4e2a\u63d0\u4ea4**\u5b58\u5165"
      "\uff08\u4e0d\u5f15\u7528\u81ea\u8eab\u63d0\u4ea4\u53f7\uff0c\u907f\u514d\u81ea\u5f15\u7528\uff09\uff1b\u8be5\u63d0\u4ea4\u53f7\u5199\u5165 Automation \u8bb0\u5fc6\uff0c"
      "**\u4e0d\u518d\u53cd\u5199 \u00a7286**\uff08\u907f\u514d\u65e0\u9650\u9012\u5f52\uff09\u3002")
    A("\u672c\u6761\u5df2\u5b8c\u6210\uff08\u5f85\u547d\u8f6e\u6536\u5c3e\uff09\u3002")

    new_block = "## \u00a7286 \u5f85\u547d\u8f6e\u6536\u5c3e\uff1a\u00a7285 \u7684\u63d0\u4ea4\u53f7\u4e0e\u63a8\u9001\u7ed3\u679c\uff08" + TS + "\uff09\n" \
        + "\n".join(L) + "\n"
    assert "<" not in new_block, "literal angle bracket in section body"
    assert new_block.count("\ufffd") == 0

    old_ts_line = [l for l in base_lines if l.startswith("\u66f4\u65b0\u65f6\u95f4: ")]
    assert len(old_ts_line) == 1, "\u66f4\u65b0\u65f6\u95f4 line not unique"
    new_ts_line = "\u66f4\u65b0\u65f6\u95f4: " + TS
    assert base_txt.count(old_ts_line[0]) == 1
    # base_txt already ends with "\n"; add one more so a blank line separates §285 from §286
    sep = "\n"
    new_txt = base_txt.replace(old_ts_line[0], new_ts_line) + sep + new_block
    new = new_txt.encode("utf-8")

    checks = []
    checks.append(("size<=cap", len(new) <= CAP_BYTES, len(new)))
    checks.append(("lines<=cap", new.count(b"\n") <= CAP_LINES, new.count(b"\n")))
    checks.append(("crlf_unchanged", new.count(b"\r\n") == base_crlf, (base_crlf, new.count(b"\r\n"))))
    checks.append(("no_bare_cr", (new.count(b"\r") - new.count(b"\r\n")) == base_bare_cr, base_bare_cr))
    checks.append(("no_fffd", new.decode("utf-8").count("\ufffd") == base_fffd, base_fffd))
    checks.append(("ack_unchanged",
                   [l for l in new.decode("utf-8").split("\n") if l.startswith("last_ack:")] == base_ack, base_ack))
    checks.append(("prefix_verbatim",
                   new.startswith(base_txt.replace(old_ts_line[0], new_ts_line).encode("utf-8")), len(base)))
    # §286 cites §285's commit id (the §283 pattern) -- that is allowed.
    # It must NOT cite its own commit id, which does not exist yet.
    checks.append(("records_sec285_commit", COMMIT in new_block, True))
    checks.append(("sec285_still_present", "## \u00a7285 " in new_txt, True))
    checks.append(("pointer_still_present", "## \u00a7282\u2013\u00a7284" in new_txt, True))

    for name, ok, info in checks:
        print(("PASS " if ok else "FAIL ") + name + " -> " + repr(info))
    if not all(c[1] for c in checks):
        print("ABORT: invariant failed, no write performed")
        return 2

    shutil.copy2(STATUS, BACKUP)
    atomic_write(STATUS, new)

    disk = open(STATUS, "rb").read()
    dt = disk.decode("utf-8")
    # strip exactly what we appended: the separator newline + the new block
    restored = dt.replace(new_ts_line, old_ts_line[0])
    assert restored.endswith(sep + new_block), "appended tail not found verbatim"
    restored = restored[:-(len(sep) + len(new_block))]
    restored_b = restored.encode("utf-8")

    post = []
    post.append(("status_bytes", len(disk), len(disk) == len(new)))
    post.append(("status_sha", sha(disk)[:16], sha(disk) == sha(new)))
    post.append(("reverse_restore", (len(restored_b), len(base)), restored_b == base))
    post.append(("corrections_untouched", fingerprint(CORR)["sha256"], fingerprint(CORR) == corr_before))
    post.append(("no_tmp_left", os.path.exists(STATUS + ".tmp_app286"), not os.path.exists(STATUS + ".tmp_app286")))
    for name, info, ok in post:
        print(("PASS " if ok else "FAIL ") + name + " -> " + repr(info))
    if not all(p[2] for p in post):
        return 3

    print("STATUS_BYTES=" + str(len(disk)))
    print("STATUS_SHA=" + sha(disk))
    print("CORR_SHA=" + corr_before["sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
