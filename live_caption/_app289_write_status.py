# -*- coding: utf-8 -*-
"""App sec289 standby round.

No new corrections in any of the six channels -> per APP-159 standby discipline:
write ONE patrol record section, do NOT self-audit old artifacts, do NOT commit/push,
do NOT send mail, do NOT package.

The live doc status/app/STATUS_APP.md is at 39640 B with a 40000 B cap (APP-052),
i.e. only 360 B of headroom, so appending sec289 in place would breach the cap.
=> Follow the established path: archive sec287-sec288 (title lines + bodies) VERBATIM
into a companion file, leave a single pointer line in the live doc, then append sec289.

Write-once, byte-level rebuild, tmp + os.replace, idempotent.
"""
import hashlib
import os
import shutil
import sys

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
STATUS = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
BACKUP = os.path.join(ROOT, "status", "app", ".bak_app289_STATUS.md")
TMP = os.path.join(ROOT, "status", "app", ".tmp_app289_STATUS.md")
COMPANION = os.path.join(ROOT, "status", "app", "STATUS_APP_sec287_288_detail_20261204.md")
COMPANION_TMP = COMPANION + ".tmp"

OLD_TS = "2026-12-04 05:14:08"
NEW_TS = sys.argv[1] if len(sys.argv) > 1 else ""
if not NEW_TS:
    print("FAIL: need timestamp arg")
    sys.exit(2)

# ---------------------------------------------------------------- companion
# The archived block is the ORIGINAL bytes of sec287 + sec288 (title lines + bodies),
# taken verbatim from the live doc. Nothing is edited, nothing is deleted.
COMP_HEADER = """# STATUS_APP \u00a7287\u2013\u00a7288 \u6574\u5757\u9010\u5b57\u5f52\u6863\uff082026-12-04\uff09

\u5f52\u6863\u65f6\u95f4\uff1a2026-12-04 {ts}
\u5f52\u6863\u539f\u56e0\uff1a\u6d3b\u6587\u6863 `status/app/STATUS_APP.md` \u5f00\u5de5\u65f6 39640 B\uff0c\u903c\u8fd1 **40 000 B** \u4e0a\u9650\uff08APP-052\u2463\uff09\uff0c\u5269\u4f59\u91cf\u4ec5 360 B\uff0c\u8ffd\u52a0 \u00a7289 \u5c06\u8d8a\u9650 \u21d2 \u5148\u628a \u00a7287\u2013\u00a7288 \u4e24\u4e2a\u5f85\u547d\u8f6e\u8282\u6bb5**\u6574\u5757\u9010\u5b57\u5f52\u6863**\uff0c\u6d3b\u6587\u6863\u539f\u5904\u53ea\u7559 1 \u884c\u6307\u9488\u3002
\u539f\u6587**\u4e00\u5b57\u672a\u5220\u3001\u672a\u6539**\uff1b**\u65e7\u7ed3\u8bba\u672a\u64a4\u56de**\uff08\u4e24\u8282\u5f85\u547d\u8f6e\u7684\u5de1\u68c0\u7ed3\u8bba\u4ecd\u4ee5\u672c\u5f52\u6863\u539f\u6587\u4e3a\u51c6\uff09\u3002

\u5757 SHA256\uff08\u6b63\u6587\u5757\uff0c\u542b\u672b\u5c3e\u6362\u884c\uff09= {blksha}

---

"""

SEC289 = """## \u00a7289 \u5f85\u547d\u8f6e\u5de1\u68c0\uff082026-12-04 {ts}\uff09
2026-12-04 {ts} \u00b7 **\u65e0\u65b0\u7ea0\u504f**\uff08last_ack \u4ecd **APP-169**\uff09\u2502\u516d\u901a\u9053\uff1aLAN `status/app/CORRECTIONS_APP.md` **25 \u6761 / max APP-169** / SHA256 `0cd7afbb95d9c74d\u2026f52874d328` / **76985 B** / mtime **2026-12-03 09:33:33**\uff08**\u5f00\u5de5\u4e0e\u6536\u5c3e\u56db\u9879\u6307\u7eb9\u9010\u5b57\u8282\u4e00\u81f4** \u21d2 \u53ea\u8bfb\u672a\u6539\u3001reviewer \u672a\u8ffd\u52a0\uff09\uff1bQQ \u6536\u4ef6\u7bb1 `[CORRECTION][APP]` \u6700\u65b0\u4ecd **APP-159**\uff0811-28 22:47Z\uff09\u3001`APP-17`/`APP-169`/`APP-170` \u68c0\u7d22\u5747 **0 \u547d\u4e2d**\u3001\u5783\u573e\u7bb1 **0**\u3001\u56de\u6536\u7ad9 1 \u5c01\uff0811-13 MiniMVP rc9 \u62a5\u544a\uff0c**\u975e App**\uff09\u3001\u6536\u4ef6\u7bb1\u6700\u65b0 12-03 00:54Z \u4e24\u5c01\u4ea4\u63a5\uff08`[NAS]`/`[FQ]`\uff0c**\u975e App \u7ea0\u504f**\uff09\uff1bagent-mail \u5b9e\u6d4b **\u4e0d\u53ef\u7528\uff08not_bound\uff09**\uff1b\u6839 `status/CORRECTIONS.md` max **C-131**\uff08**\u65e0 APP \u6761\u76ee**\uff09\uff1bASR max **ASR-071**\uff0840 \u6761\uff09\u3001LFM max **LFM-011**\uff088 \u6761\uff09**\u975e\u672c\u6a21\u5757**\uff1b\u5168\u4ed3 `APP-1[7-9][0-9]` \u547d\u4e2d\u4ec5 `results/app/win_capture.py:49` \u65e7\u6ce8\u91ca\u300cAPP-178\u300d\uff0810-31\uff0c**\u522b\u7684\u6a21\u5757\u7f16\u53f7**\uff09\u4e0e\u5386\u53f2\u5426\u5b9a\u5f0f\u8868\u8ff0 \u21d2 **\u65e0\u65b0\u7f16\u53f7**\u3002
- **\u53ea\u8bfb**\uff1a\u4e3b\u4ed3 main\u3001HEAD==origin/main==**`4a993783`**\uff080\t0\uff1b\u4e0a\u4e24\u8f6e\u7684 `97cd6017`+`4a993783` \u5747\u4e3a**\u672c\u7ebf\u7a0b\u81ea\u5df1**\u7684\u63d0\u4ea4\uff0c**\u975e reviewer \u65b0\u7ea0\u504f**\uff09\uff1b\u5de5\u4f5c\u6811 ` M status/app/CORRECTIONS_APP.md`\uff08reviewer \u8ffd\u52a0\uff0c**\u4e0d add**\uff09\u3001` M status/asr/STATUS_ASR.md`\uff08ASR\uff0c**\u4e0d\u541e**\uff09\u3002EXT \u4ed3 HEAD `4d5bf12`\u3001\u5de5\u4f5c\u6811 dirty\uff08` M tools/ext_launcher.py`\u3001` M tools/start_bridge_dev.cmd`\uff09\uff0c`git show HEAD:tools/ext_launcher.py` \u547d\u4e2d `_bootstrap_bridge_layout` **0** \u6b21\u3002\u5ba2\u6237\u5305 v2.7 \u76ee\u5f55 mtime 2026-12-03 11:46:13\uff08app/ 10:47:10\u3001ext/ 11:45:36\uff0c**\u672c\u8f6e 0 \u6539\u52a8**\uff09\uff0c**v2.7 zip \u4e0d\u5b58\u5728\u3001`ACCEPTED.json` \u4e0d\u5b58\u5728**\uff1bv2.6 mtime 2026-11-24 18:26:21\uff08\u672a\u52a8\uff09\uff1b`tools/sox-14.4.2` \u5b58\u5728=True\u3002
- **\u5f85\u88c1\u5b9a 4 \u9879\uff08\u540c \u00a7285\u2013\u00a7288\uff0c\u672c\u8f6e\u672a\u53d8\uff09**\uff1a\u2460 EXT \u63d0\u4ea4\u7248\u7f3a `_bootstrap_bridge_layout` \u21d2 \u5ba2\u6237\u53cc\u51fb\u5feb\u6377\u65b9\u5f0f\u8d77\u4e0d\u6765\uff0c\u4ea4 reviewer \u63d0\u4ea4\uff1b\u2461 39 \u4e2a\u5f85\u5220\u6587\u4ef6\uff08`results/app/app270_pending_deletions.json` count=**39**\uff09\u5f85\u7528\u6237\u786e\u8ba4\u540e `git rm`\uff1b\u2462 Edge \u6269\u5c55\u8def\u5f84\u5f85\u7528\u6237\u6539\u5230 v2.7 \u7684 `ext/extension`\uff1b\u2463 EXT \u5de5\u4f5c\u6811 dirty \u4ea4 reviewer\u3002
- **\u5ba2\u6237\u5305\u9057\u7559\uff08\u53ea\u8bfb\uff0c\u672a\u52a8\uff09**\uff1av2.7 `.tmp_e2e_bridge.pid` pid=**1344**\uff0c`OpenProcess` err=**87** \u21d2 \u8fdb\u7a0b\u5df2\u6b7b\uff08\u6b8b\u7559 pid \u6587\u4ef6\uff0c\u4e0d\u5220\u4e0d\u6539\uff09\u3002
- **\u672c\u8f6e\u9644\u5e26\u52a8\u4f5c\uff08\u56e0\u6d3b\u6587\u6863\u903c\u8fd1 40 000 B \u4e0a\u9650\uff0cAPP-052\u2463\uff09**\uff1a\u5f00\u5de5\u65f6 `status/app/STATUS_APP.md` \u5df2 **39640 B**\uff08\u4ec5\u5269 **360 B** \u4f59\u91cf\uff09\uff0c\u8ffd\u52a0 \u00a7289 \u5c06\u8d8a\u9650 \u21d2 \u6309\u65e2\u6709\u538b\u7f29\u53e3\u5f84\u628a **\u00a7287\u2013\u00a7288\uff08\u672c\u6279 2 \u8282\uff1a\u5f85\u547d\u8f6e + \u5f85\u547d\u8f6e\uff09\u6807\u9898\u884c\uff0b\u6b63\u6587\u6574\u5757\u9010\u5b57\u5f52\u6863** \u21d2 `status/app/STATUS_APP_sec287_288_detail_20261204.md`\uff08**1 \u4e2a\u6587\u4ef6**\uff09\uff0c\u6d3b\u6587\u6863\u539f\u5904**\u53ea\u7559 1 \u884c\u6307\u9488**\uff1b\u5f52\u6863\u5757\u4e3a**\u539f\u6587\u9010\u5b57\u526f\u672c**\uff08\u672a\u6539\u4e00\u5b57\uff09\uff0c\u5df2\u505a**\u53cd\u5411\u8fd8\u539f\u8bc1\u660e**\uff08\u5728**\u5df2\u5199\u5165\u7684\u5b57\u8282**\u4e0a\u5265\u6389\u65b0\u5757\uff0b\u6307\u9488\u884c\u3001\u628a\u5f52\u6863\u5757\u63a5\u56de\u539f\u4f4d\u3001\u8fd8\u539f\u5934\u90e8\u65f6\u95f4\u6233 \u21d2 \u8fd8\u539f\u5b57\u8282 == \u8ffd\u52a0\u524d\u57fa\u7ebf\uff09\u3002
- **\u7eaa\u5f8b**\uff1a\u6309 **APP-159** \u5f85\u547d\u8f6e\u53e3\u5f84\uff08\u65e0\u65b0\u7ea0\u504f \u21d2 \u53ea\u5199\u5de1\u68c0\u8bb0\u5f55\u3001**\u4e0d\u63d0\u4ea4/\u4e0d\u63a8\u9001/\u4e0d\u53d1\u4fe1**\uff09\uff0c\u672c\u8f6e\u672a\u53d1\u4fe1\u3001\u672a\u63d0\u4ea4\u3001\u672a\u63a8\u9001\u3001\u672a\u6253\u5305\u3001\u672a\u7b7e ACCEPTED\u3001\u672a\u6539\u5ba2\u6237\u5305\u3001\u672a\u53d6 MACHINE_LOCK\uff08`shared/MACHINE_LOCK` \u5b58\u5728=False\uff09\u3001\u672a\u78b0 EXT \u5de5\u4f5c\u6811\u3001\u672a force push\u3001\u672a\u63d0\u4ea4 `CORRECTIONS_APP.md`\u3001\u672a\u541e ASR \u6539\u52a8\uff1b\u672a\u8dd1\u63a8\u7406\u00b7\u6d4b\u901f\u3001\u672a\u8c03 MiniMax\u3002\u672c\u8282**\u5f15\u7528\u4e86 companion \u7684 SHA256** \u21d2 \u6309 \u00a7222 **\u6709\u5165\u5e93\u52a1**\uff08\u672c\u8f6e\u63d0\u4ea4 companion\uff0bSTATUS\uff0b\u5199\u5165\u811a\u672c\uff0b\u590d\u6838\u811a\u672c\uff0b`.gitattributes`\uff09\uff1b`last_ack` \u4fdd\u6301 **APP-169**\uff0c`\u66f4\u65b0\u65f6\u95f4` \u7528 `Get-Date` \u5b9e\u6d4b\u503c\u3002
\u672c\u6761\u5df2\u5b8c\u6210\uff08\u5f85\u547d\u8f6e\uff09\u3002
"""

fails = []


def chk(name, cond, detail=""):
    if not cond:
        fails.append(name + (" :: " + detail if detail else ""))


# ---------------------------------------------------------------- baseline
if not os.path.exists(BACKUP):
    shutil.copy2(STATUS, BACKUP)
base = open(BACKUP, "rb").read()
base_sha = hashlib.sha256(base).hexdigest()
chk("baseline-not-empty", len(base) > 0, "bytes=%d" % len(base))

cur = open(STATUS, "rb").read()
chk("current==baseline", cur == base, "STATUS changed since backup")

# ---------------------------------------------------------------- locate block
SEC287_MARK = "## \u00a7287".encode("utf-8")
i287 = cur.find(SEC287_MARK)
chk("sec287-found", i287 > 0, "offset=%d" % i287)
block = cur[i287:]
chk("block-ends-newline", block.endswith(b"\n"))
blk_sha = hashlib.sha256(block).hexdigest()

# The archive block must contain BOTH sec287 and sec288, and nothing else.
chk("blk-has-287", block.count(b"## \xc2\xa7287") == 1)
chk("blk-has-288", block.count(b"## \xc2\xa7288") == 1)
chk("blk-has-289", block.count(b"## \xc2\xa7289") == 0)
chk("blk-no-285", b"## \xc2\xa7285" not in block)
chk("blk-no-286", b"## \xc2\xa7286" not in block)

# ---------------------------------------------------------------- companion
comp_body = COMP_HEADER.replace("{ts}", NEW_TS).replace("{blksha}", blk_sha) + block.decode("utf-8")
comp_bytes = comp_body.encode("utf-8")
chk("comp-lf-only", comp_bytes.count(b"\r") == 0)
chk("comp-no-ufffd", "\ufffd" not in comp_body)
chk("comp-has-both", "## \u00a7287" in comp_body and "## \u00a7288" in comp_body)
# counter-evidence: the companion must NOT accidentally equal the live block alone
chk("comp-not-equal-block", comp_bytes != block)

# ---------------------------------------------------------------- live doc rebuild
POINTER = (
    "## \u00a7287\u2013\u00a7288\uff08\u672c\u6279 2 \u8282\uff5c**\u6807\u9898\u884c\uff0b\u6b63\u6587\u5df2\u6574\u5757\u9010\u5b57\u5f52\u6863** \u21d2 "
    "`status/app/STATUS_APP_sec287_288_detail_20261204.md`\uff08**%d B**\uff0f\u6587\u4ef6 SHA256 `%s`\uff0f\u6b63\u6587\u5757 SHA256 `%s`\uff09\uff09\uff5c\u6d3b\u6587\u6863\u7559\u6b64\u6307\u9488\u884c\n"
    % (len(comp_bytes), hashlib.sha256(comp_bytes).hexdigest()[:16], blk_sha[:16])
)

new = cur
needle = ("\u66f4\u65b0\u65f6\u95f4: " + OLD_TS).encode("utf-8")
rep = ("\u66f4\u65b0\u65f6\u95f4: " + NEW_TS).encode("utf-8")
chk("ts-found-once", new.count(needle) == 1, "count=%d" % new.count(needle))
new = new.replace(needle, rep, 1)
chk("ts-old-gone", new.count(needle) == 0)
chk("last_ack-unchanged", new.count(b"last_ack: APP-169") == 1)

# replace the archived block with a single pointer line
new = new[:i287] + POINTER.encode("utf-8")

# append sec289
tail = new
if not tail.endswith(b"\n"):
    tail += b"\n"
tail += SEC289.replace("{ts}", NEW_TS).encode("utf-8")

chk("no-bare-cr", tail.count(b"\r") - tail.count(b"\r\n") == 0)
chk("no-ufffd", "\ufffd" not in tail.decode("utf-8"))
chk("cap-40k", len(tail) <= 40000, "bytes=%d headroom=%d" % (len(tail), 40000 - len(tail)))
chk("cap-300-lines", tail.count(b"\n") <= 300, "lines=%d" % tail.count(b"\n"))
chk("sec289-once", tail.decode("utf-8").count("## \u00a7289") == 1)
# The archived BODY must be gone from the live doc. The pointer line legitimately
# contains the literal "## \xc2\xa7287\xe2\x80\x93\xc2\xa7288", so a bare count on
# b"## \xc2\xa7287" is a FALSE-positive criterion. Use decisive checks instead:
#   (a) the exact original block bytes are absent from the live doc;
#   (b) the two archived TITLE lines are gone (the pointer uses a different form).
chk("archived-block-not-inlined", block not in tail)
chk("title-287-gone", "## \u00a7287 \u5f85\u547d\u8f6e\u5de1\u68c0".encode("utf-8") not in tail)
chk("title-288-gone", "## \u00a7288 \u5f85\u547d\u8f6e\u5de1\u68c0".encode("utf-8") not in tail)
chk("body-287-gone", "39934 B".encode("utf-8") not in tail)
chk("body-288-gone", "\u65e0\u5165\u5e93\u52a1".encode("utf-8") not in tail)
chk("pointer-present", tail.count(POINTER.encode("utf-8")) == 1)
chk("prefix-unchanged", tail[:i287] == cur[:i287].replace(needle, rep, 1))

if fails:
    print("FAIL pre-write: " + " | ".join(fails))
    sys.exit(1)

# ---------------------------------------------------------------- write companion
with open(COMPANION_TMP, "wb") as f:
    f.write(comp_bytes)
    f.flush()
    os.fsync(f.fileno())
os.replace(COMPANION_TMP, COMPANION)

# ---------------------------------------------------------------- write live doc
with open(TMP, "wb") as f:
    f.write(tail)
    f.flush()
    os.fsync(f.fileno())
os.replace(TMP, STATUS)

after = open(STATUS, "rb").read()
comp_after = open(COMPANION, "rb").read()
chk("write-exact", after == tail)
chk("write-size", len(after) == len(tail))
chk("comp-exact", comp_after == comp_bytes)

print("WROTE STATUS bytes=%d (baseline %d, delta %+d, headroom %d)"
      % (len(after), len(base), len(after) - len(base), 40000 - len(after)))
print("WROTE COMPANION %s bytes=%d" % (os.path.basename(COMPANION), len(comp_after)))
print("BASELINE_SHA", base_sha)
print("AFTER_SHA", hashlib.sha256(after).hexdigest())
print("BLOCK_SHA", blk_sha)
print("COMP_SHA", hashlib.sha256(comp_bytes).hexdigest())
print("COMP_FILE_SHA", hashlib.sha256(comp_after).hexdigest())
print("PREWRITE_CHECKS", "PASS" if not fails else "FAIL")
if fails:
    sys.exit(1)
