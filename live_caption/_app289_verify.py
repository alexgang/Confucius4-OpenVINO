# -*- coding: utf-8 -*-
"""Independent verification for the APP-289 standby STATUS write.

Separate script from the writer (no shared code path). Checks:
  1. live doc invariants (cap, encoding, section presence, pointer, last_ack);
  2. REVERSE-RESTORE PROOF: strip the sec289 block + the pointer line, put the
     archived block back at its original offset, restore the header timestamp
     -> must equal the pre-write baseline BYTE FOR BYTE;
  3. COUNTER-EVIDENCE GROUP: really corrupting the on-disk companion block DOES
     break the restore proof => the check has discriminating power (not vacuous).
"""
import hashlib
import os
import sys

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
STATUS = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
BACKUP = os.path.join(ROOT, "status", "app", ".bak_app289_STATUS.md")
COMPANION = os.path.join(ROOT, "status", "app", "STATUS_APP_sec287_288_detail_20261204.md")

OLD_TS = "2026-12-04 05:14:08"
NEW_TS = "2026-12-04 06:18:48"

fails = []
npass = 0


def chk(name, cond, detail=""):
    global npass
    if cond:
        npass += 1
    else:
        fails.append(name + (" :: " + detail if detail else ""))


cur = open(STATUS, "rb").read()
base = open(BACKUP, "rb").read()
comp = open(COMPANION, "rb").read()
cur_t = cur.decode("utf-8")
comp_t = comp.decode("utf-8")

# ---- 1. live doc invariants -------------------------------------------
chk("live-cap-40k", len(cur) <= 40000, "bytes=%d" % len(cur))
chk("live-lines-300", cur.count(b"\n") <= 300, "lines=%d" % cur.count(b"\n"))
chk("live-no-bare-cr", cur.count(b"\r") - cur.count(b"\r\n") == 0)
chk("live-no-ufffd", "\ufffd" not in cur_t)
chk("live-lastack-169", cur.count(b"last_ack: APP-169") == 1)
chk("live-ts-new", ("\u66f4\u65b0\u65f6\u95f4: " + NEW_TS).encode("utf-8") in cur)
chk("live-ts-old-gone", ("\u66f4\u65b0\u65f6\u95f4: " + OLD_TS).encode("utf-8") not in cur)
chk("live-sec289-once", cur_t.count("## \u00a7289") == 1)
# The companion filename legitimately appears TWICE in the live doc: once in the
# pointer line and once in the sec289 body ("本轮附带动作"). So counting filename
# occurrences == 1 is a FALSE criterion. Count POINTER LINES instead.
_ptr_lines = [ln for ln in cur_t.split("\n") if ln.startswith("## \u00a7287\u2013\u00a7288")]
chk("live-pointer-once", len(_ptr_lines) == 1, "ptr_lines=%d" % len(_ptr_lines))
chk("live-no-old-title-287", "## \u00a7287 \u5f85\u547d\u8f6e\u5de1\u68c0" not in cur_t)
chk("live-no-old-title-288", "## \u00a7288 \u5f85\u547d\u8f6e\u5de1\u68c0" not in cur_t)

# the pointer line must carry the companion's real fingerprints
chk("pointer-has-comp-sha", hashlib.sha256(comp).hexdigest()[:16] in cur_t)

# ---- companion invariants ----------------------------------------------
chk("comp-lf-only", comp.count(b"\r") == 0)
chk("comp-no-ufffd", "\ufffd" not in comp_t)
chk("comp-has-287", "## \u00a7287" in comp_t)
chk("comp-has-288", "## \u00a7288" in comp_t)
chk("comp-not-empty", len(comp) > 0)

# ---- 2. reverse-restore proof -----------------------------------------
# The companion's body block is the archived block; recover it from the
# ON-DISK companion (not from a variable) and restore it into the live doc.
marker = "---\n\n"
mi = comp_t.find(marker)
chk("comp-marker-found", mi > 0, "idx=%d" % mi)
archived = comp_t[mi + len(marker):].encode("utf-8")

# strip sec289 from the live doc -> tail after the pointer line
i289 = cur.find("## \u00a7289".encode("utf-8"))
chk("sec289-offset-found", i289 > 0)
stripped = cur[:i289]

# the pointer line sits right before sec289; remove it
lines = stripped.split(b"\n")
pointer_idx = None
for i, ln in enumerate(lines):
    if b"STATUS_APP_sec287_288_detail_20261204.md" in ln:
        pointer_idx = i
        break
chk("pointer-located", pointer_idx is not None)
without_pointer = b"\n".join(lines[:pointer_idx] + lines[pointer_idx + 1:])

# put the archived block back at the original offset
i287_orig = base.find("## \u00a7287".encode("utf-8"))
chk("baseline-287-offset", i287_orig > 0)
restored = without_pointer[:i287_orig] + archived + without_pointer[i287_orig:]

# restore the header timestamp
restored = restored.replace(
    ("\u66f4\u65b0\u65f6\u95f4: " + NEW_TS).encode("utf-8"),
    ("\u66f4\u65b0\u65f6\u95f4: " + OLD_TS).encode("utf-8"), 1)

chk("reverse-restore-byte-equal", restored == base,
    "restored=%d baseline=%d" % (len(restored), len(base)))
if restored != base:
    n = min(len(restored), len(base))
    for i in range(n):
        if restored[i] != base[i]:
            print("  first diff at offset %d" % i)
            break

# the first differing offset must be exactly at the appended/archived region
chk("first-diff-at-287-offset", restored[:i287_orig] == base[:i287_orig])

# ---- 3. counter-evidence group -----------------------------------------
# Really corrupt the ON-DISK companion body -> the restore proof MUST break.
CE_MARK = b"APP-169"
ce_comp = comp.replace(CE_MARK, b"APP-199", 1)
chk("ce-mutation-applied", ce_comp != comp)
ce_archived = ce_comp.decode("utf-8")
ce_mi = ce_archived.find(marker)
ce_archived_b = ce_archived[ce_mi + len(marker):].encode("utf-8")
ce_restored = without_pointer[:i287_orig] + ce_archived_b + without_pointer[i287_orig:]
ce_restored = ce_restored.replace(
    ("\u66f4\u65b0\u65f6\u95f4: " + NEW_TS).encode("utf-8"),
    ("\u66f4\u65b0\u65f6\u95f4: " + OLD_TS).encode("utf-8"), 1)
chk("ce-breaks-restore", ce_restored != base,
    "counter-evidence FAILED to break the proof => check is vacuous")

# second counter-evidence: corrupt the live doc's sec289 TITLE line.
# NB: a bytes literal does NOT interpret \u escapes -> must encode explicitly.
ce_live = cur.replace("## \u00a7289".encode("utf-8"), "## \u00a7299".encode("utf-8"), 1)
chk("ce-live-mutation-applied", ce_live != cur)
chk("ce-live-not-equal", ce_live != cur)
# and that mutation must break the section-count invariant => discriminating power
chk("ce-live-breaks-section-count",
    ce_live.decode("utf-8").count("## \u00a7289") == 0)

print("VERIFY %d PASS / %d FAIL" % (npass, len(fails)))
for f in fails:
    print("  FAIL:", f)
print("LIVE_SHA", hashlib.sha256(cur).hexdigest())
print("COMP_SHA", hashlib.sha256(comp).hexdigest())
print("BASE_SHA", hashlib.sha256(base).hexdigest())
sys.exit(1 if fails else 0)
