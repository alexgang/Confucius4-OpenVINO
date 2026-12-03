# -*- coding: utf-8 -*-
"""Independent verification for the APP-279 STATUS write.

Deliberately re-derives everything from disk (no shared state with the
writer script) and proves:
  1. the archived companion ends with the VERBATIM §275..§278 block;
  2. stripping the new pointer + §279 from the live document restores the
     pre-write baseline byte-for-byte;
  3. the live document satisfies the APP-052(4) limits.
"""
import hashlib
import os
import re
import sys

P = os.path.join("status", "app", "STATUS_APP.md")
ARC = os.path.join("status", "app", "STATUS_APP_sec275_278_detail_20261203.md")
BAK = os.path.join("status", "app", "STATUS_APP.md.bak_app279")

SEC = chr(0xA7)

with open(P, "rb") as f:
    live = f.read()
with open(ARC, "rb") as f:
    arc = f.read()
with open(BAK, "rb") as f:
    base = f.read()

lt = live.decode("utf-8")
at = arc.decode("utf-8")
bt = base.decode("utf-8")

checks = []
checks.append(("live_under_40k", len(live) <= 40000))
checks.append(("live_under_300_lines", live.count(b"\n") + 1 <= 300))
checks.append(("live_no_ufffd", lt.count(chr(0xFFFD)) == 0))
checks.append(("live_no_bare_cr", live.replace(b"\r\n", b"").count(b"\r") == 0))
checks.append(("arc_no_ufffd", at.count(chr(0xFFFD)) == 0))
checks.append(("last_ack_app169", lt.count("last_ack: APP-169") == 1))

# --- 1. the archived companion carries the OLD block verbatim ---
old_block = base[base.index(("## " + SEC + "275").encode("utf-8")):]
checks.append(("arc_ends_with_old_block", arc.endswith(old_block)))
old_sha = hashlib.sha256(old_block).hexdigest()
checks.append(("arc_header_has_old_sha", old_sha in at))

# --- 2. reverse restore: live minus (pointer + new section) == baseline ---
# The ONLY permitted difference between the pre-write baseline and the
# reverse-restored document is the header timestamp line.  Anchor on the
# "更新时间: " prefix -- the bare timestamp also occurs inside §278's body,
# so a bare replace would hit the wrong place.
OLD_ANCHOR = "更新时间: ".encode("utf-8") + b"2026-12-03 20:50:04"
NEW_ANCHOR = "更新时间: ".encode("utf-8") + b"2026-12-03 21:52:42"
cut = live.index(("\n## " + SEC + "275" + chr(0x2013) + SEC + "278").encode("utf-8"))
new_sec_off = live.index(("## " + SEC + "279").encode("utf-8"))
restored = live[:cut] + old_block
checks.append(("base_has_one_ts_anchor", base.count(OLD_ANCHOR) == 1))
checks.append(("live_has_one_new_ts_anchor", live.count(NEW_ANCHOR) == 1))
checks.append(("live_has_zero_old_ts_anchor", live.count(OLD_ANCHOR) == 0))
# baseline with ONLY the header timestamp swapped must equal the restore
baseline_ts_swapped = base.replace(OLD_ANCHOR, NEW_ANCHOR, 1)
checks.append(("restore_equals_baseline_modulo_ts", restored == baseline_ts_swapped))
# the restored body outside the timestamp line must be byte-identical
base_body = base.replace(OLD_ANCHOR, b"@@TS@@", 1)
rest_body = restored.replace(NEW_ANCHOR, b"@@TS@@", 1)
checks.append(("restore_body_identical", base_body == rest_body))
checks.append(("restore_only_ts_differs", restored != base))
checks.append(("restore_len_delta_is_ts",
               len(restored) - len(base) ==
               len(b"2026-12-03 21:52:42") - len(b"2026-12-03 20:50:04")))
# old sections survived inside the archive
old_secs = re.findall(r"(?m)^## " + SEC + r"(\d+)", old_block.decode("utf-8"))
checks.append(("old_secs_all_present", old_secs == ["275", "276", "277", "278"]))
# and the new section is present in the live doc
checks.append(("new_sec_279_present", new_sec_off > cut))
checks.append(("new_sec_279_body", (SEC + "279 待命轮巡检（2026-12-03 21:52:42）") in lt))

fails = 0
for k, v in checks:
    print(("PASS" if v else "FAIL"), k)
    if not v:
        fails += 1
print("LIVE_BYTES", len(live), "LIVE_LINES", live.count(b"\n") + 1)
print("BASE_BYTES", len(base), "ARC_BYTES", len(arc))
print("OLD_BLOCK_SHA", old_sha[:16])
print("LIVE_SECTIONS", len(re.findall(r"(?m)^## " + SEC + r"\d+", lt)))
print("FAILS", fails)
sys.exit(1 if fails else 0)
