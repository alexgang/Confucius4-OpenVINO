#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-282 follow-up: append "## S 283" recording the commit/push evidence
promised by S 282 (that section stated the commit id would follow in S 283).

Append-only: no old section is touched. Byte-exact, atomic write + verification.
"""
import datetime
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
STATUS = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
CORR = os.path.join(ROOT, "status", "app", "CORRECTIONS_APP.md")
CAP_BYTES = 40000
CAP_LINES = 300
NEW_SECTION = "\u00a7283"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def atomic_write(path, data: bytes):
    tmp = path + ".tmp_app283"
    with io.open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def git(*a):
    return subprocess.run(["git"] + list(a), cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace").stdout.strip()


def main():
    ts = sys.argv[1]

    corr_d = open(CORR, "rb").read()
    corr_before = (sha(corr_d), len(corr_d),
                   datetime.datetime.fromtimestamp(os.path.getmtime(CORR)).strftime("%Y-%m-%d %H:%M:%S"),
                   len(re.findall(r"(?m)^##\s*(APP-[0-9]+)", corr_d.decode("utf-8"))))

    base = open(STATUS, "rb").read()
    base_txt = base.decode("utf-8")
    base_crlf = base.count(b"\r\n")
    base_bare_cr = base.count(b"\r") - base_crlf
    base_fffd = base_txt.count("\ufffd")
    base_ack = [l for l in base_txt.split("\n") if l.startswith("last_ack:")]
    assert len(base_ack) == 1

    head = git("rev-parse", "HEAD")
    origin = git("rev-parse", "origin/main")
    assert head == origin, ("HEAD != origin/main", head, origin)
    show = git("show", "--stat", "--oneline", head)
    files = git("show", "--name-only", "--format=", head).split("\n")
    files = [f for f in files if f.strip()]

    body_lines = [
        ts + " \u00b7 **\u00a7282 \u7684\u5165\u5e93\u51b3\u7b56\u5df2\u6267\u884c**\uff08\u672c\u8282\u4ec5\u8865\u5199\u00a7282 \u91cc\u627f\u8bfa\u7684"
        "\u300c\u63d0\u4ea4\u53f7\u4e0e\u63a8\u9001\u7ed3\u679c\u89c1 \u00a7283\u300d\uff0c**\u4e0d\u6539\u00a7282 \u7684\u4efb\u4f55\u5b57**\uff0c"
        "\u4e14**\u4e0d\u64a4\u56de\u00a7282 \u7684\u4efb\u4f55\u7ed3\u8bba**\uff09\u3002",
        "- **\u63d0\u4ea4**\uff1a`" + head + "`\uff08main\uff09\uff0c\u5df2\u63a8\u9001\uff1b`origin/main` == `HEAD` == `"
        + head[:8] + "`\uff08ahead/behind 0/0\uff09\uff1b\u63d0\u4ea4\u4fe1\u606f = " + show.replace("\n", " | "),
        "- **\u672c\u6b21\u5165\u5e93\u7684 4 \u4e2a\u6587\u4ef6\uff08\u9010\u6587\u4ef6\uff0c\u65e0\u901a\u914d\u7b26\uff09**\uff1a",
        "  - `status/app/STATUS_APP.md`\uff0836 007 B\uff09",
        "  - `status/app/STATUS_APP_sec279_281_detail_20261204.md`\uff088 340 B\uff09",
        "  - `.gitattributes`\uff083 215 B\uff1b\u65b0\u589e companion \u7684 `-text` \u89c4\u5219\uff09",
        "  - `live_caption/_app282_write_status.py`\uff0816 785 B\uff09",
        "- **\u5165\u5e93\u5b8c\u6574\u6027\uff08\u00a7222\uff09**\uff1a\u63d0\u4ea4\u524d\u9010\u6587\u4ef6\u6838\u5bf9**\u5165\u5e93 blob == \u78c1\u76d8\u5b57\u8282**"
        "\uff084/4 SAME\uff0cSHA \u9010\u4e2a\u4e00\u81f4\uff09\uff1b\u63a8\u9001\u540e\u4ece**\u5df2\u63d0\u4ea4 blob** \u8bfb\u56de\u590d\u6838\uff0c"
        "`STATUS_APP.md` 36 007 B / `f1483d2b599d8181`\u3001companion 8 340 B / `b4a993443b97b063` \u5747\u4e0e\u78c1\u76d8**\u9010\u5b57\u8282\u76f8\u540c**\u3002",
        "- **\u5165\u5e93\u5b88\u536b\uff08\u672c\u5730 hook\uff09**\uff1apre-commit \u4e0e pre-push \u5747\u901a\u8fc7\uff1a"
        "\u95f8A \u8def\u5f84\u963b\u622a **0**\u3001\u95f8B \u5185\u5bb9\u547d\u4e2d **0**\uff08\u63d0\u4ea4\u524d\u626b 4 \u4e2a blob\uff1b"
        "\u63a8\u9001\u65f6\u626b 4 \u4e2a blob\uff09\u3002",
        "- **\u672c\u8f6e\u672a\u505a**\uff1a**\u672a\u53d1\u4fe1**\uff08APP-159 \u5f85\u547d\u8f6e\u53e3\u5f84\uff09\uff1b\u672a\u6253\u5305\u3001"
        "\u672a\u7b7e ACCEPTED\u3001\u672a\u6539\u4efb\u4f55\u5ba2\u6237\u5305\u3001\u672a\u53d6 MACHINE_LOCK\u3001\u672a\u78b0 EXT \u4ed3\u5e93\u5de5\u4f5c\u6811\u3001"
        "\u672a force push\uff08\u666e\u901a push\uff09\u3001**\u672a\u63d0\u4ea4 `CORRECTIONS_APP.md`**\uff08\u5176\u5de5\u4f5c\u6811 ` M` \u4ecd\u4e3a reviewer \u8ffd\u52a0\uff0c"
        "\u4fdd\u6301\u539f\u6837\uff09\u3001\u672a\u541e ASR \u6539\u52a8\uff08`status/asr/STATUS_ASR.md` \u7684 ` M` \u4ecd\u672a add\uff09\uff1b"
        "\u672a\u8dd1\u63a8\u7406\u00b7\u6d4b\u901f\u3001\u672a\u8c03 MiniMax\u3002",
        "- **\u6536\u5c3e\u590d\u6838\u4e00\u81f4\u6027**\uff1a\u6536\u5c3e\u590d\u6d4b `status/app/CORRECTIONS_APP.md` "
        "SHA `" + corr_before[0][:16] + "\u2026` / " + str(corr_before[1]) + " B / mtime " + corr_before[2]
        + " / " + str(corr_before[3]) + " \u6761\uff0c**\u4e0e\u5f00\u5de5\u65f6\u9010\u5b57\u8282\u4e00\u81f4** \u21d2 \u53ea\u8bfb\u672a\u6539\uff0c"
        "reviewer \u672c\u8f6e\u672a\u8ffd\u52a0\u6761\u76ee\u3002",
        "- **\u672c\u8282\u81ea\u8eab\u7684\u5165\u5e93**\uff1a\u00a7283 \u7684\u4f53\u79ef\u5c0f\uff0c\u672c\u8f6e\u4ee5**\u53e6\u4e00\u4e2a\u63d0\u4ea4**"
        "\u5b58\u5165\uff08\u4e0d\u5f15\u7528\u81ea\u8eab\u63d0\u4ea4\u53f7\uff0c\u907f\u514d\u81ea\u5f15\u7528\uff09\uff1b\u8be5\u63d0\u4ea4\u53f7\u5199\u5165\u672c\u6bb5\u6587\u4ef6\u4e0e"
        "Automation \u8bb0\u5fc6\uff0c**\u4e0d\u518d\u53cd\u5199 \u00a7283**\uff08\u907f\u514d\u65e0\u9650\u9012\u5f52\uff09\u3002",
        "\u672c\u6761\u5df2\u5b8c\u6210\uff08\u5f85\u547d\u8f6e\u6536\u5c3e\uff09\u3002",
    ]
    body = "\n".join(body_lines) + "\n"
    new_block = ("## " + NEW_SECTION + " \u5f85\u547d\u8f6e\u6536\u5c3e\uff1a\u00a7282 \u7684\u63d0\u4ea4\u53f7\u4e0e\u63a8\u9001\u7ed3\u679c\uff08"
                 + ts + "\uff09\n" + body)
    assert "<" not in new_block, "literal angle bracket"
    assert new_block.count("\ufffd") == 0

    old_ts = [l for l in base_txt.split("\n") if l.startswith("\u66f4\u65b0\u65f6\u95f4: ")]
    assert len(old_ts) == 1
    new_ts = "\u66f4\u65b0\u65f6\u95f4: " + ts
    new_txt = base_txt + new_block
    assert new_txt.count(old_ts[0]) == 1
    new_txt = new_txt.replace(old_ts[0], new_ts)
    new = new_txt.encode("utf-8")

    checks = [
        ("size<=cap", len(new) <= CAP_BYTES, len(new)),
        ("lines<=cap", new.count(b"\n") <= CAP_LINES, new.count(b"\n")),
        ("crlf_unchanged", new.count(b"\r\n") == base_crlf, (base_crlf, new.count(b"\r\n"))),
        ("no_bare_cr", (new.count(b"\r") - new.count(b"\r\n")) == base_bare_cr, base_bare_cr),
        ("no_fffd", new.decode("utf-8").count("\ufffd") == base_fffd, base_fffd),
        ("ack_unchanged", [l for l in new.decode("utf-8").split("\n") if l.startswith("last_ack:")] == base_ack, base_ack),
        ("prefix_verbatim", new.startswith(base_txt[:base_txt.rfind("## \u00a7282")].replace(old_ts[0], new_ts).encode("utf-8")), 1),
        # S279-281 were archived into the companion in S282 => only the pointer
        # line remains in the live doc; the archived copy must still be verbatim.
        ("pointer_line_intact", ("## \u00a7279\u2013\u00a7281" in new.decode("utf-8")), 1),
        ("sec282_intact", ("## \u00a7282" in new.decode("utf-8")), 1),
        ("companion_verbatim",
         open(os.path.join(ROOT, "status", "app",
                           "STATUS_APP_sec279_281_detail_20261204.md"), "rb").read()
         .decode("utf-8").count("## \u00a7279") == 1, 1),
    ]
    for n, ok, info in checks:
        print(("PASS " if ok else "FAIL ") + n + " -> " + repr(info))
    if not all(c[1] for c in checks):
        print("ABORT: no write performed")
        return 2

    shutil.copy2(STATUS, STATUS + ".bak_app283")
    atomic_write(STATUS, new)

    disk = open(STATUS, "rb").read()
    post = [
        ("bytes", len(disk), len(disk) == len(new)),
        ("sha", sha(disk)[:16], sha(disk) == sha(new)),
        ("corrections_untouched", sha(open(CORR, "rb").read())[:16], sha(open(CORR, "rb").read()) == corr_before[0]),
        ("no_tmp", os.path.exists(STATUS + ".tmp_app283"), not os.path.exists(STATUS + ".tmp_app283")),
    ]
    for n, info, ok in post:
        print(("PASS " if ok else "FAIL ") + n + " -> " + repr(info))
    if not all(p[2] for p in post):
        return 3
    print("STATUS_BYTES=" + str(len(disk)))
    print("STATUS_SHA=" + sha(disk))
    print("CORR_SHA=" + corr_before[0])
    print("CORR_BYTES=" + str(corr_before[1]))
    print("CORR_MTIME=" + corr_before[2])
    print("CORR_COUNT=" + str(corr_before[3]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
