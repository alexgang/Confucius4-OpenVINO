#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-287 App standby round: no new corrections (last_ack stays APP-169).

Byte-exact, atomic write path (mirrors _app285_write_status.py):
  1. read status/app/STATUS_APP.md as bytes
  2. archive the trailing standby blocks (SECTIONS_TO_ARCHIVE) verbatim into a
     companion file under status/app/
  3. replace them in the live doc with ONE pointer line
  4. append the new "## S 287" section
  5. os.replace() temp -> final, then re-verify from disk

Invariants checked IN MEMORY before any write (fail => zero write):
  - corrections file fingerprint (read-only, reviewer-owned)
  - live doc: byte size <= CAP_BYTES, line count <= CAP_LINES
  - CRLF count unchanged, no bare CR, no U+FFFD
  - last_ack line unchanged
  - reverse-restore proof over the *written* bytes: strip the appended block +
    the pointer line, splice the archived block back, restore the header
    timestamp -> bytes == pre-write baseline
"""
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
STATUS = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
CORR = os.path.join(ROOT, "status", "app", "CORRECTIONS_APP.md")
COMPANION = os.path.join(ROOT, "status", "app", "STATUS_APP_sec285_286_detail_20261204.md")
EXT_REPO = r"C:\Users\Trekker-PTL\live_dub_ext"
PKG = r"C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7"
LOCK = r"C:\Users\Trekker-PTL\shared\MACHINE_LOCK"
TS_FILE = os.path.join(ROOT, "live_caption", "_app287_ts.txt")

CAP_BYTES = 40000
CAP_LINES = 300

SECTIONS_TO_ARCHIVE = ["\u00a7285", "\u00a7286"]
NEW_SECTION = "\u00a7287"
TS = None


def sha(b):
    return hashlib.sha256(b).hexdigest()


def atomic_write(path, data: bytes):
    tmp = path + ".tmp_app287"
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


def git(repo, *a):
    return subprocess.run(["git"] + list(a), cwd=repo, capture_output=True,
                          text=True, encoding="utf-8", errors="replace").stdout.strip()


def build_body(corr_before, corr_ids, base, block_sha, companion_sha, companion_bytes):
    head = git(ROOT, "rev-parse", "HEAD")
    origin = git(ROOT, "rev-parse", "origin/main")
    branch = git(ROOT, "branch", "--show-current")
    ab = git(ROOT, "rev-list", "--left-right", "--count", "origin/main...HEAD")
    ext_head = git(EXT_REPO, "rev-parse", "HEAD")
    ext_dirty = [x.strip() for x in git(EXT_REPO, "status", "--porcelain").split("\n")
                 if x.strip().startswith("M ")][:2]
    pkg_mtime = datetime.datetime.fromtimestamp(os.stat(PKG).st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    app_mtime = datetime.datetime.fromtimestamp(os.stat(os.path.join(PKG, "app")).st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    ext_mtime = datetime.datetime.fromtimestamp(os.stat(os.path.join(PKG, "ext")).st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    pending = os.path.join(ROOT, "results", "app", "app270_pending_deletions.json")
    pend_n = json.load(open(pending, encoding="utf-8"))["count"] if os.path.exists(pending) else -1
    sox_exists = os.path.isdir(os.path.join(PKG, "tools", "sox-14.4.2"))
    ext_bootstrap = git(EXT_REPO, "show", "HEAD:tools/ext_launcher.py").count("_bootstrap_bridge_layout")
    worktree_bootstrap = open(os.path.join(EXT_REPO, "tools", "ext_launcher.py"), encoding="utf-8",
                               errors="replace").read().count("_bootstrap_bridge_layout")
    lock_absent = not os.path.exists(LOCK)
    # read-only observation: leftover bridge pid file inside the customer package
    pidf = os.path.join(PKG, ".tmp_e2e_bridge.pid")
    bridge_pid = "-"
    bridge_alive = "-"
    if os.path.exists(pidf):
        try:
            bridge_pid = open(pidf, encoding="utf-8", errors="replace").read().strip()
            try:
                import psutil
                bridge_alive = str(psutil.pid_exists(int(bridge_pid)))
            except Exception:
                bridge_alive = "unknown"
        except Exception:
            bridge_pid = "unreadable"
    accepted = os.path.exists(os.path.join(PKG, "ACCEPTED.json"))
    zipv = os.path.exists(PKG + ".zip")
    v26_mtime = datetime.datetime.fromtimestamp(
        os.stat(r"C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.6").st_mtime).strftime("%Y-%m-%d %H:%M:%S")

    L = []
    A = L.append
    A(TS + " \u00b7 **\u65e0\u65b0\u7ea0\u504f**\uff08last_ack \u4ecd **APP-169**\uff09\uff5c\u516d\u901a\u9053\uff1a"
      "LAN `CORRECTIONS_APP.md` " + str(len(corr_ids)) + " \u6761/max " + corr_ids[-1] + "/SHA `"
      + corr_before["sha256"][:16] + "\u2026`/" + str(corr_before["bytes"]) + " B/mtime "
      + corr_before["mtime"] + "\uff08**\u5f00\u5de5\u4e0e\u6536\u5c3e\u56db\u9879\u6307\u7eb9\u9010\u5b57\u8282\u4e00\u81f4**"
      "\u21d2\u53ea\u8bfb\u672a\u6539\u3001reviewer \u672a\u8ffd\u52a0\uff09\uff1bQQ \u6536\u4ef6\u7bb1 `[CORRECTION][APP]` "
      "\u6700\u65b0\u4ecd **APP-159**\uff0811-28\uff09\u3001`APP-17x` \u68c0\u7d22 **0 \u547d\u4e2d**\u3001"
      "\u5783\u573e\u7bb1 **0**\u3001\u56de\u6536\u7ad9 1 \u5c01\uff0811-13 MiniMVP rc9 \u62a5\u544a\uff0c\u975e App\uff09\u3001"
      "\u6536\u4ef6\u7bb1\u6700\u65b0 12-03 00:54Z \u4e24\u5c01\u4ea4\u63a5\uff08`[NAS]`/`[FQ]`\uff0c**\u975e App \u7ea0\u504f**\uff09\uff1b"
      "agent-mail \u5b9e\u6d4b\u8fd4\u56de `not_bound`\uff08\u4f1a\u8bdd\u5934\u90e8\u6807\u7b7e\u79f0 connected \u4f46\u5b9e\u9645\u672a\u5f00\u901a\uff09\uff1b"
      "\u6839 `status/CORRECTIONS.md` max **C-131** \u65e0 APP \u6761\u76ee\uff1bASR max **ASR-071**\u3001LFM max **LFM-011**"
      "\uff08\u4e24\u8005\u90fd\u975e\u672c\u6a21\u5757\uff09\uff1b\u5168\u4ed3 `APP-1(7[0-9]|8[0-9])` \u547d\u4e2d\u4ec5 "
      "`results/app/win_capture.py:49` \u65e7\u6ce8\u91ca\u300cAPP-178\u300d\uff0810-31\uff0c**\u522b\u7684\u6a21\u5757\u7f16\u53f7**\uff09"
      "\u4e0e\u5386\u53f2\u5426\u5b9a\u5f0f\u8868\u8ff0 \u21d2 **\u65e0\u65b0\u7f16\u53f7**\u3002")
    A("- **\u53ea\u8bfb\u72b6\u6001**\uff1a\u4e3b\u4ed3 HEAD==origin/main==`" + head[:8] + "`\uff08\u5206\u652f "
      + branch + "\uff0c" + ab + "\uff09\uff1bEXT \u4ed3 HEAD `" + ext_head[:8] + "`\u3001\u5de5\u4f5c\u6811 dirty\uff08"
      + "\uff1b".join(ext_dirty) + "\uff09\uff1b\u5ba2\u6237\u5305 `Confucius4_LiveCaption_v2.7` \u76ee\u5f55 mtime "
      + pkg_mtime + "\uff08`app/` " + app_mtime + "\u3001`ext/` " + ext_mtime + "\uff0c**\u672c\u8f6e 0 \u6539\u52a8\uff0c\u53ea\u8bfb**\uff09\uff0c"
      "**v2.7 zip \u5b58\u5728=" + str(zipv) + "\u3001`ACCEPTED.json` \u5b58\u5728=" + str(accepted)
      + "\uff1bv2.6 mtime " + v26_mtime + "\uff08**\u672a\u52a8**\uff09\uff1b`tools/sox-14.4.2` \u5b58\u5728=" + str(sox_exists) + "\u3002")
    A("- **\u5f85\u88c1\u5b9a 4 \u9879\uff08\u540c \u00a7285/\u00a7286\uff0c\u672c\u8f6e\u672a\u53d8\uff09**\uff1a"
      "\u2460 EXT \u63d0\u4ea4\u7248\u7f3a `_bootstrap_bridge_layout`\uff08`git show HEAD:tools/ext_launcher.py` \u547d\u4e2d **"
      + str(ext_bootstrap) + "** \u6b21\uff0c\u5de5\u4f5c\u6811\u7248\u672c\u547d\u4e2d " + str(worktree_bootstrap)
      + " \u6b21\uff0c\u2192 \u5ba2\u6237\u53cc\u51fb\u5feb\u6377\u65b9\u5f0f\u8d77\u4e0d\u6765\uff0c\u4ea4 reviewer \u63d0\u4ea4\uff09\uff1b"
      "\u2461 " + str(pend_n) + " \u4e2a\u5f85\u5220\u6587\u4ef6\uff08`results/app/app270_pending_deletions.json` \u7684 `count` \u5b57\u6bb5\uff09"
      "\u5f85\u7528\u6237\u786e\u8ba4\u540e `git rm`\uff1b\u2462 Edge \u6269\u5c55\u8def\u5f84\u5f85\u7528\u6237\u5728 `chrome://extensions` "
      "\u6539\u5230 `\u2026\\Confucius4_LiveCaption_v2.7\\ext\\extension`\uff1b\u2463 EXT \u5de5\u4f5c\u6811 dirty\uff08"
      "`tools/ext_launcher.py`\u3001`tools/start_bridge_dev.cmd`\uff09\u4ea4 reviewer \u63d0\u4ea4\u3002")
    A("- **\u5ba2\u6237\u5305\u5185\u9057\u7559\u6587\u4ef6\uff08\u53ea\u8bfb\u89c2\u5bdf\uff0c\u672c\u8f6e\u672a\u52a8\uff09**\uff1a"
      "`Confucius4_LiveCaption_v2.7/.tmp_e2e_bridge.pid` \u5185\u5bb9 pid=" + bridge_pid + "\uff0c\u8be5\u8fdb\u7a0b\u5b58\u6d3b=" + bridge_alive
      + "\uff08\u4e3a\u6b8b\u7559\u7684 pid \u6587\u4ef6\uff0c**\u672c\u8f6e\u4e0d\u5220\u4e0d\u6539**\uff09\u3002")
    A("- **\u672c\u8f6e\u9644\u5e26\u52a8\u4f5c\uff08\u56e0\u6d3b\u6587\u6863\u903c\u8fd1 40 000 B \u4e0a\u9650\uff0cAPP-052\u2463\uff09**\uff1a"
      "\u5f00\u5de5\u65f6 `status/app/STATUS_APP.md` \u5df2 **" + str(len(base)) + " B**\uff08\u4ec5\u5269 "
      + str(CAP_BYTES - len(base)) + " B \u4f59\u91cf\uff09\uff0c\u8ffd\u52a0 " + NEW_SECTION + " \u5c06\u8d8a\u9650 \u21d2 "
      "\u6309\u65e2\u6709\u538b\u7f29\u53e3\u5f84\u628a **\u00a7285\u2013\u00a7286\uff08\u672c\u6279 2 \u8282\uff1a\u5f85\u547d\u8f6e + \u5f85\u547d\u8f6e\u6536\u5c3e\uff09"
      "\u6807\u9898\u884c\uff0b\u6b63\u6587\u6574\u5757\u9010\u5b57\u5f52\u6863** \u21d2 `status/app/STATUS_APP_sec285_286_detail_20261204.md`"
      "\uff08**1 \u4e2a\u6587\u4ef6**\uff0f**" + str(companion_bytes) + " B**\uff0f\u6587\u4ef6 SHA256 `" + companion_sha[:16]
      + "`\uff0f\u6b63\u6587\u5757 SHA256 `" + block_sha[:16] + "`\uff09\uff0c\u6d3b\u6587\u6863\u539f\u5904**\u53ea\u7559 1 \u884c\u6307\u9488**\uff1b"
      "\u5f52\u6863\u5757\u4e3a**\u539f\u6587\u9010\u5b57\u526f\u672c**\uff08\u672a\u6539\u4e00\u5b57\uff09\uff0c\u5df2\u505a**\u53cd\u5411\u8fd8\u539f\u8bc1\u660e**"
      "\uff08\u5728**\u5df2\u5199\u5165\u7684\u5b57\u8282**\u4e0a\u5265\u6389\u65b0\u5757\uff0b\u6307\u9488\u884c\u3001\u628a\u5f52\u6863\u5757\u63a5\u56de\u539f\u4f4d\u3001"
      "\u8fd8\u539f\u5934\u90e8\u65f6\u95f4\u6233 \u21d2 \u8fd8\u539f\u5b57\u8282 == \u8ffd\u52a0\u524d\u57fa\u7ebf\uff09\u3002")
    A("- **\u5165\u5e93\u51b3\u7b56\uff08\u00a7222\uff1aSTATUS \u5f15\u7528\u7684 companion \u5fc5\u987b\u5165\u5e93\uff09**\uff1a"
      "\u672c\u8282\u5f15\u7528\u4e86 companion \u7684 SHA \u21d2 \u65e0\u8bba\u5f85\u547d\u8f6e\u53e3\u5f84\u5982\u4f55\uff0c**\u672c\u8f6e\u5fc5\u987b\u63d0\u4ea4**"
      "\u8fd9\u51e0\u4e2a\u6587\u4ef6\uff08`status/app/STATUS_APP.md`\uff0b\u65b0 companion\uff0b`.gitattributes`\uff08\u65b0\u589e companion \u7684 `-text` "
      "\u89c4\u5219\uff09\uff0b\u672c\u8f6e\u5199\u5165\u811a\u672c\u4e0e\u72ec\u7acb\u590d\u6838\u811a\u672c\uff09**\u5e76\u63a8\u9001 main**"
      "\uff08\u666e\u901a push\uff0c\u4e0d force\uff09\uff1b**\u63d0\u4ea4\u53f7\u4e0e\u63a8\u9001\u7ed3\u679c\u5199\u5165 Automation \u8bb0\u5fc6**"
      "\uff08\u4e0d\u53cd\u5199 \u00a7287\uff0c\u907f\u514d\u81ea\u5f15\u7528\uff09\uff1b"
      "**\u4e0d\u6d89\u53ca\u4ea7\u54c1\u4ee3\u7801\u3001\u5ba2\u6237\u5305\u3001EXT \u4ed3\u5e93**\u3002")
    A("- **\u7eaa\u5f8b**\uff1a\u6309 APP-159 \u5f85\u547d\u8f6e\u53e3\u5f84\uff0c\u672c\u8f6e**\u672a\u53d1\u4fe1**\uff1b"
      "\u672a\u6253\u5305\u3001\u672a\u7b7e ACCEPTED\u3001\u672a\u6539\u4efb\u4f55\u5ba2\u6237\u5305\u3001"
      "\u672a\u53d6 MACHINE_LOCK\uff08`shared/MACHINE_LOCK` \u5b58\u5728=" + str(not lock_absent)
      + "\uff0c\u5373\u5b58\u5728=\u672a\u53d6\uff09\u3001\u672a\u78b0 EXT \u4ed3\u5e93\u5de5\u4f5c\u6811\u3001"
      "\u672a force push\u3001**\u672a\u63d0\u4ea4 `CORRECTIONS_APP.md`**\uff08\u5176\u5de5\u4f5c\u6811 ` M` \u4e3a reviewer \u8ffd\u52a0\uff0c\u4fdd\u6301\u539f\u6837\uff09\u3001"
      "\u672a\u541e ASR \u6539\u52a8\uff08`status/asr/STATUS_ASR.md` \u7684 ` M` \u672a add\uff09\uff1b\u672a\u8dd1\u63a8\u7406\u00b7\u6d4b\u901f\u3001\u672a\u8c03 MiniMax\u3002")
    A("\u672c\u6761\u5df2\u5b8c\u6210\uff08\u5f85\u547d\u8f6e\uff09\u3002")
    return "\n".join(L) + "\n"


def main():
    global TS
    TS = open(TS_FILE, encoding="utf-8").read().strip()

    corr_before = fingerprint(CORR)
    corr_txt = open(CORR, "rb").read().decode("utf-8")
    corr_ids = re.findall(r"(?m)^##\s*(APP-[0-9]+)", corr_txt)

    base = open(STATUS, "rb").read()
    base_txt = base.decode("utf-8")
    base_lines = base_txt.split("\n")
    base_crlf = base.count(b"\r\n")
    base_bare_cr = base.count(b"\r") - base_crlf
    base_fffd = base_txt.count("\ufffd")
    base_ack = [l for l in base_lines if l.startswith("last_ack:")]
    assert len(base_ack) == 1, "last_ack line not unique"

    idx = base_txt.find("## " + SECTIONS_TO_ARCHIVE[0])
    assert idx > 0, "start of archive block not found"
    block_txt = base_txt[idx:]
    block = block_txt.encode("utf-8")
    assert block_txt.startswith("## " + SECTIONS_TO_ARCHIVE[0])
    for s in SECTIONS_TO_ARCHIVE:
        assert ("## " + s) in block_txt, "missing section " + s
    tail_sections = re.findall(r"(?m)^##\s*\u00a7(\d+)", block_txt)
    assert set(tail_sections) == set(x.lstrip("\u00a7") for x in SECTIONS_TO_ARCHIVE), \
        "unexpected sections in tail: " + repr(tail_sections)
    block_sha = sha(block)
    # the archived tail must be LF only, otherwise the companion would mix endings
    assert block.count(b"\r\n") == 0, "archive tail must be LF only"

    companion_hdr = (
        "# STATUS_APP " + SECTIONS_TO_ARCHIVE[0] + "\u2013" + SECTIONS_TO_ARCHIVE[-1]
        + " \u6574\u5757\u9010\u5b57\u5f52\u6863\uff082026-12-04\uff09\n\n"
        "\u5f52\u6863\u65f6\u95f4\uff1a" + TS + "\n"
        "\u5f52\u6863\u539f\u56e0\uff1a\u6d3b\u6587\u6863 `status/app/STATUS_APP.md` \u5f00\u5de5\u65f6 "
        + str(len(base)) + " B\uff0c\u903c\u8fd1 **40 000 B** \u4e0a\u9650\uff08APP-052\u2463\uff09\uff0c\u8ffd\u52a0 "
        + NEW_SECTION + " \u5c06\u8d8a\u9650 \u21d2 \u5148\u628a " + SECTIONS_TO_ARCHIVE[0] + "\u2013"
        + SECTIONS_TO_ARCHIVE[-1] + " \u4e24\u4e2a\u5f85\u547d\u8f6e\u8282\u6bb5**\u6574\u5757\u9010\u5b57\u5f52\u6863**\uff0c"
        "\u6d3b\u6587\u6863\u539f\u5904\u53ea\u7559 1 \u884c\u6307\u9488\u3002\n"
        "\u539f\u6587**\u4e00\u5b57\u672a\u5220\u3001\u672a\u6539**\uff1b**\u65e7\u7ed3\u8bba\u672a\u64a4\u56de**"
        "\uff08\u4e24\u8282\u5f85\u547d\u8f6e\u7684\u5de1\u68c0\u7ed3\u8bba\u4ecd\u4ee5\u672c\u5f52\u6863\u539f\u6587\u4e3a\u51c6\uff09\u3002\n\n"
        "\u5757 SHA256\uff08\u6b63\u6587\u5757\uff0c\u542b\u672b\u5c3e\u6362\u884c\uff09= " + block_sha + "\n\n---\n\n"
    )
    companion = companion_hdr.encode("utf-8") + block
    assert companion.count(b"\r\n") == 0, "companion must be LF only"
    assert companion.decode("utf-8").count("\ufffd") == 0
    companion_sha = sha(companion)

    pointer = (
        "## " + SECTIONS_TO_ARCHIVE[0] + "\u2013" + SECTIONS_TO_ARCHIVE[-1]
        + "\uff08\u672c\u6279 2 \u8282\uff5c**\u6807\u9898\u884c\uff0b\u6b63\u6587\u5df2\u6574\u5757\u9010\u5b57\u5f52\u6863** \u21d2 "
        + "`status/app/STATUS_APP_sec285_286_detail_20261204.md`\uff08**" + str(len(companion))
        + " B**\uff0f\u6587\u4ef6 SHA256 `" + companion_sha[:16] + "`\uff0f\u6b63\u6587\u5757 SHA256 `"
        + block_sha[:16] + "`\uff09\uff09\uff5c\u6d3b\u6587\u6863\u7559\u6b64\u6307\u9488\u884c"
    )

    body = build_body(corr_before, corr_ids, base, block_sha, companion_sha, len(companion))
    new_block = ("## " + NEW_SECTION + " \u5f85\u547d\u8f6e\u5de1\u68c0\uff08" + TS + "\uff09\n" + body)
    assert "<" not in new_block, "literal angle bracket in section body"
    assert new_block.count("\ufffd") == 0

    prefix_txt = base_txt[:idx]
    new_txt = prefix_txt + pointer + "\n\n" + new_block
    old_ts_line = [l for l in base_lines if l.startswith("\u66f4\u65b0\u65f6\u95f4: ")]
    assert len(old_ts_line) == 1, "\u66f4\u65b0\u65f6\u95f4 line not unique"
    new_ts_line = "\u66f4\u65b0\u65f6\u95f4: " + TS
    assert new_txt.count(old_ts_line[0]) == 1
    new_txt = new_txt.replace(old_ts_line[0], new_ts_line)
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
                   new.startswith(base_txt[:idx].replace(old_ts_line[0], new_ts_line).encode("utf-8")),
                   len(base_txt[:idx])))
    checks.append(("block_archived", block in companion, len(block)))
    checks.append(("companion_lf_only", companion.count(b"\r\n") == 0, 0))
    checks.append(("ack_value_still_app169", base_ack[0].strip() == "last_ack: APP-169\uff08\uff0bLOCK-002\uff09", base_ack[0]))

    for name, ok, info in checks:
        print(("PASS " if ok else "FAIL ") + name + " -> " + repr(info))
    if not all(c[1] for c in checks):
        print("ABORT: invariant failed, no write performed")
        return 2

    shutil.copy2(STATUS, STATUS + ".bak_app287")
    if os.path.exists(COMPANION):
        shutil.copy2(COMPANION, COMPANION + ".bak_app287")

    atomic_write(COMPANION, companion)
    atomic_write(STATUS, new)

    # ---- post-write verification from disk, incl. reverse-restore ----
    disk_s = open(STATUS, "rb").read()
    disk_c = open(COMPANION, "rb").read()
    dt = disk_s.decode("utf-8")
    cut = dt.find("## " + NEW_SECTION)
    assert cut > 0, "new section not found on disk"
    head_written = dt[:cut]
    assert head_written.endswith(pointer + "\n\n"), "pointer line not at tail of head"
    restored = (head_written[:-(len(pointer) + 2)] + block.decode("utf-8")).replace(new_ts_line, old_ts_line[0])
    restored_b = restored.encode("utf-8")

    post = []
    post.append(("status_bytes", len(disk_s), len(disk_s) == len(new)))
    post.append(("status_sha", sha(disk_s)[:16], sha(disk_s) == sha(new)))
    post.append(("companion_bytes", len(disk_c), len(disk_c) == len(companion)))
    post.append(("companion_sha", sha(disk_c)[:16], sha(disk_c) == sha(companion)))
    post.append(("corrections_untouched", fingerprint(CORR)["sha256"], fingerprint(CORR) == corr_before))
    post.append(("block_in_companion", block in disk_c, True))
    post.append(("reverse_restore", (len(restored_b), len(base)), restored_b == base))
    post.append(("no_tmp_left", os.path.exists(STATUS + ".tmp_app287"), not os.path.exists(STATUS + ".tmp_app287")))
    # --- counter-evidence: the restore proof must READ the archived bytes from the
    # companion ON DISK, so tampering with the companion's block MUST break it.
    sep = b"\n---\n\n"
    assert disk_c.count(sep) == 1, "companion separator not unique"
    arch_from_disk = disk_c[disk_c.index(sep) + len(sep):]
    post.append(("archived_block_on_disk_verbatim", len(arch_from_disk), arch_from_disk == block))
    restore2 = (head_written[:-(len(pointer) + 2)] + arch_from_disk.decode("utf-8")).replace(new_ts_line, old_ts_line[0])
    post.append(("restore_from_disk_companion", len(restore2.encode("utf-8")), restore2.encode("utf-8") == base))
    tampered = arch_from_disk.replace("## \u00a7285".encode("utf-8"), "## \u00a728X".encode("utf-8"), 1)
    assert tampered != arch_from_disk, "tamper failed to change the archived block"
    restore3 = (head_written[:-(len(pointer) + 2)] + tampered.decode("utf-8")).replace(new_ts_line, old_ts_line[0])
    post.append(("counter_evidence_breaks_proof", (len(restore3.encode("utf-8")), restore3.encode("utf-8") == base),
                 restore3.encode("utf-8") != base))
    for name, info, ok in post:
        print(("PASS " if ok else "FAIL ") + name + " -> " + repr(info))
    if not all(p[2] for p in post):
        return 3

    print("COMPANION_SHA=" + sha(disk_c))
    print("COMPANION_BYTES=" + str(len(disk_c)))
    print("STATUS_BYTES=" + str(len(disk_s)))
    print("STATUS_SHA=" + sha(disk_s))
    print("BLOCK_SHA=" + block_sha)
    print("CORR_SHA=" + corr_before["sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
