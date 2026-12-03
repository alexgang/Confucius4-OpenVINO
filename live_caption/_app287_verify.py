#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Independent verifier for the APP-287 standby round.

Deliberately does NOT import the writer. It re-derives every claim from the
files on disk, so a bug in the writer cannot make this pass.

Checks
  1. live STATUS: size <= 40000 B, lines <= 300, CRLF/bare-CR/U+FFFD sane
  2. header: 更新时间 == the measured TS; last_ack still APP-169
  3. §287 present exactly once; §285/§286 present only as the pointer line
  4. companion file: LF only, no U+FFFD, block SHA256 == the SHA quoted in the
     pointer line in the live doc (cross-file consistency)
  5. reverse-restore proof over the WRITTEN bytes:
        strip the §287 block + the pointer line, splice the archived block read
        FROM THE COMPANION ON DISK back, restore the header timestamp
        => bytes == the pre-write baseline (the .bak_app287 backup)
  6. counter-evidence: tamper with the archived block read from disk and prove
     the restore proof then FAILS (the check has discriminating power)
  7. corrections file: byte-identical to the fingerprint recorded at open time
  8. no temp files left behind
"""
import hashlib
import os
import re
import sys

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
STATUS = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
CORR = os.path.join(ROOT, "status", "app", "CORRECTIONS_APP.md")
COMPANION = os.path.join(ROOT, "status", "app", "STATUS_APP_sec285_286_detail_20261204.md")
BACKUP = STATUS + ".bak_app287"
TS_FILE = os.path.join(ROOT, "live_caption", "_app287_ts.txt")

TS = open(TS_FILE, encoding="utf-8").read().strip()
OLD_TS = "2026-12-04 03:02:39"
EXPECT_CORR_SHA = "0cd7afbb95d9c74de56e8f7570d948f597df2136e8827008822535f52874d328"
EXPECT_CORR_BYTES = 76985
EXPECT_CORR_ENTRIES = 25

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + " -> " + repr(detail))
    if not ok:
        fails.append(name)


def sha(b):
    return hashlib.sha256(b).hexdigest()


live = open(STATUS, "rb").read()
txt = live.decode("utf-8")
comp = open(COMPANION, "rb").read()
ctxt = comp.decode("utf-8")
base = open(BACKUP, "rb").read()
btxt = base.decode("utf-8")

# 1. size / lines / encoding hygiene
check("status size <= 40000", len(live) <= 40000, len(live))
check("status lines <= 300", live.count(b"\n") <= 300, live.count(b"\n"))
check("status CRLF == 57 (unchanged from baseline)", live.count(b"\r\n") == 57, live.count(b"\r\n"))
check("status no bare CR", live.count(b"\r") - live.count(b"\r\n") == 0,
      live.count(b"\r") - live.count(b"\r\n"))
check("status no U+FFFD", "\ufffd" not in txt, txt.count("\ufffd"))
check("companion LF only", comp.count(b"\r\n") == 0, comp.count(b"\r\n"))
check("companion no U+FFFD", "\ufffd" not in ctxt, ctxt.count("\ufffd"))

# 2. header
hdr_ts = [l for l in txt.split("\n") if l.startswith("\u66f4\u65b0\u65f6\u95f4: ")]
check("\u66f4\u65b0\u65f6\u95f4 line unique", len(hdr_ts) == 1, hdr_ts)
check("\u66f4\u65b0\u65f6\u95f4 == measured TS", hdr_ts and hdr_ts[0] == "\u66f4\u65b0\u65f6\u95f4: " + TS, hdr_ts)
ack = [l for l in txt.split("\n") if l.startswith("last_ack:")]
check("last_ack line unique", len(ack) == 1, ack)
check("last_ack still APP-169", ack and ack[0].strip() == "last_ack: APP-169\uff08\uff0bLOCK-002\uff09", ack)
check("baseline had OLD_TS header", ("\u66f4\u65b0\u65f6\u95f4: " + OLD_TS) in btxt, True)

# 3. section presence
check("\u00a7287 heading present exactly once", txt.count("## \u00a7287 ") == 1, txt.count("## \u00a7287 "))
for s in ("\u00a7285", "\u00a7286"):
    own = len(re.findall(r"(?m)^## " + s + r" ", txt))
    check("\u00a7" + s[1:] + " has no own heading in live doc", own == 0, own)
check("pointer line present once", txt.count("## \u00a7285\u2013\u00a7286") == 1, txt.count("## \u00a7285\u2013\u00a7286"))
check("pointer names the companion", "STATUS_APP_sec285_286_detail_20261204.md" in txt, True)

# 4. companion <-> live doc cross-file consistency (the quoted SHAs must match reality)
m = re.search(r"STATUS_APP_sec285_286_detail_20261204\.md`\uff08\*\*(\d+) B\*\*\uff0f\u6587\u4ef6 SHA256 `([0-9a-f]+)`\uff0f\u6b63\u6587\u5757 SHA256 `([0-9a-f]+)`", txt)
check("pointer carries bytes+sha fields", m is not None, bool(m))
if m:
    quoted_bytes = int(m.group(1))
    quoted_file_sha = m.group(2)
    quoted_block_sha = m.group(3)
    sep = b"\n---\n\n"
    check("companion separator unique", comp.count(sep) == 1, comp.count(sep))
    arch = comp[comp.index(sep) + len(sep):]
    check("quoted companion bytes == actual", quoted_bytes == len(comp), (quoted_bytes, len(comp)))
    check("quoted companion sha prefix matches actual", sha(comp).startswith(quoted_file_sha),
          (quoted_file_sha, sha(comp)[:16]))
    check("quoted block sha prefix matches archived block", sha(arch).startswith(quoted_block_sha),
          (quoted_block_sha, sha(arch)[:16]))
    check("archived block has both section headings",
          all(("## " + s) in arch.decode("utf-8") for s in ("\u00a7285", "\u00a7286")), True)
    check("archived block is a verbatim copy of the baseline tail",
          arch == btxt[btxt.find("## \u00a7285"):].encode("utf-8"), True)

    # 5. reverse-restore proof over the WRITTEN bytes
    cut = txt.find("## \u00a7287 ")
    check("\u00a7287 found in live doc", cut > 0, cut)
    head = txt[:cut]
    pointer_line = head.rstrip("\n").split("\n")[-1]
    check("head ends with the pointer line", pointer_line.startswith("## \u00a7285\u2013\u00a7286"), pointer_line[:40])
    restored = (head[:-(len(pointer_line) + 2)] + arch.decode("utf-8")).replace(
        "\u66f4\u65b0\u65f6\u95f4: " + TS, "\u66f4\u65b0\u65f6\u95f4: " + OLD_TS)
    rb = restored.encode("utf-8")
    check("reverse restore == pre-write baseline", rb == base, (len(rb), len(base)))
    check("baseline size matches recorded open size", len(base) == 39934, len(base))

    # 6. counter-evidence: tamper the archived block -> the proof must fail
    tampered = arch.replace("## \u00a7285".encode("utf-8"), "## \u00a728X".encode("utf-8"), 1)
    check("tamper actually changed the block", tampered != arch, True)
    r3 = (head[:-(len(pointer_line) + 2)] + tampered.decode("utf-8")).replace(
        "\u66f4\u65b0\u65f6\u95f4: " + TS, "\u66f4\u65b0\u65f6\u95f4: " + OLD_TS)
    check("counter-evidence: tampered restore != baseline", r3.encode("utf-8") != base, True)

# 7. corrections file untouched
corr = open(CORR, "rb").read()
check("CORRECTIONS_APP.md sha unchanged", sha(corr) == EXPECT_CORR_SHA, sha(corr)[:16])
check("CORRECTIONS_APP.md bytes unchanged", len(corr) == EXPECT_CORR_BYTES, len(corr))
check("CORRECTIONS_APP.md entry count unchanged",
      len(re.findall(r"(?m)^##\s*APP-[0-9]+", corr.decode("utf-8"))) == EXPECT_CORR_ENTRIES, True)
check("CORRECTIONS_APP.md max id still APP-169",
      re.findall(r"(?m)^##\s*(APP-[0-9]+)", corr.decode("utf-8"))[-1] == "APP-169", True)

# 8. no temp leftovers
leftovers = [p for p in (STATUS, COMPANION) if os.path.exists(p + ".tmp_app287")]
check("no .tmp_app287 leftovers", not leftovers, leftovers)

print()
if fails:
    print("VERIFIER FAILED: " + ", ".join(fails))
    sys.exit(1)
print("VERIFIER: ALL CHECKS PASS")
