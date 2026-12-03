# -*- coding: utf-8 -*-
"""Append-only daily-log append for the APP-289 standby round.

Uses a Python helper (not bash heredoc) to avoid backtick substitution in the
Chinese text, and appends ONLY (never rewrites) the daily log.
"""
import hashlib
import os

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
LOG = os.path.join(ROOT, ".workbuddy", "memory", "2026-12-04.md")

ENTRY = """
## 2026-12-04 06:15-06:22 · App \u00a7289 \u5f85\u547d\u8f6e\uff08\u65e0\u65b0\u7ea0\u504f\uff0clast_ack \u4ecd APP-169\uff09
- \u79df\u7ea6 token `4f07aec6`\uff08acquire exit 0\uff0c\u65e0 TAKEOVER\uff09\uff0c\u6536\u5c3e\u5df2 release\u3002
- \u516d\u901a\u9053\u5168\u67e5\uff1a**\u65e0\u65b0\u7ea0\u504f**\u3002LAN `status/app/CORRECTIONS_APP.md` 25 \u6761 / max APP-169 / SHA `0cd7afbb95d9c74d\u2026f52874d328` / 76985 B / mtime 2026-12-03 09:33:33\uff08**\u5f00\u5de5\u4e0e\u6536\u5c3e\u6307\u7eb9\u9010\u5b57\u8282\u4e00\u81f4**\uff09\uff1bQQ \u6536\u4ef6\u7bb1\u6700\u65b0\u4ecd APP-159\uff0811-28 22:47Z\uff09\u3001APP-17/169/170 \u68c0\u7d22 0 \u547d\u4e2d\u3001\u5783\u573e\u7bb1 0\u3001\u56de\u6536\u7ad9 1 \u5c01\uff0811-13 MiniMVP rc9\uff0c\u975e App\uff09\uff1bagent-mail `not_bound`\uff1b\u6839 `status/CORRECTIONS.md` max C-131\uff08\u65e0 APP\uff09\uff1bASR-071 / LFM-011 \u975e\u672c\u6a21\u5757\uff1b\u5168\u4ed3 APP-1[7-9][0-9] \u4ec5 `results/app/win_capture.py:49` \u65e7\u6ce8\u91ca\u300cAPP-178\u300d\uff08\u522b\u7684\u6a21\u5757\u7f16\u53f7\uff09\u3002
- \u5ba2\u6237\u5305 v2.7 \u76ee\u5f55 mtime 2026-12-03 11:46:13\uff08app/ 10:47:10\u3001ext/ 11:45:36\uff0c**0 \u6539\u52a8**\uff09\uff0c**zip \u4e0d\u5b58\u5728\u3001ACCEPTED.json \u4e0d\u5b58\u5728**\uff1bv2.6 \u672a\u52a8\uff1bEXT \u4ed3 HEAD `4d5bf12` \u5de5\u4f5c\u6811 dirty\uff0c`git show HEAD:tools/ext_launcher.py` \u547d\u4e2d `_bootstrap_bridge_layout` **0** \u6b21\u3002v2.7 `.tmp_e2e_bridge.pid` pid=1344 \u2192 `OpenProcess` err=87 \u21d2 \u6b8b\u7559\u6587\u4ef6\uff08\u4e0d\u5220\u4e0d\u6539\uff09\u3002
- **\u6d3b\u6587\u6863\u538b\u7f29**\uff08APP-052\u2463\uff09\uff1a\u5f00\u5de5\u65f6 STATUS \u5df2 **39640 B**\uff08\u4ec5\u5269 360 B\uff09\u21d2 \u6309\u65e2\u6709\u53e3\u5f84\u628a **\u00a7287\u2013\u00a7288 \u6574\u5757\u9010\u5b57\u5f52\u6863** \u21d2 `status/app/STATUS_APP_sec287_288_detail_20261204.md`\uff087368 B\uff09\uff0c\u6d3b\u6587\u6863\u539f\u5904\u53ea\u7559 1 \u884c\u6307\u9488\uff1b\u8ffd\u52a0 \u00a7289 \u540e\u6d3b\u6587\u6863 **36857 B**\uff08\u4f59 3143 B\uff09\u3002
- \u5199\u5165\u811a\u672c `live_caption/_app289_write_status.py` + \u72ec\u7acb\u590d\u6838 `live_caption/_app289_verify.py` **28 PASS / 0 FAIL**\uff08\u542b**\u53cd\u5411\u8fd8\u539f\u8bc1\u660e**\uff1a\u5265\u6389 \u00a7289+\u6307\u9488\u884c\u3001\u5f52\u6863\u5757\u63a5\u56de\u3001\u8fd8\u539f\u5934\u90e8\u65f6\u95f4\u6233 \u21d2 \u9010\u5b57\u8282 == \u8ffd\u52a0\u524d\u57fa\u7ebf 39640 B\uff09+ **\u53cd\u8bc1\u7ec4**\uff08\u771f\u6539\u574f\u78c1\u76d8 companion \u5757 \u21d2 \u8fd8\u539f\u8bc1\u660e\u5fc5\u7136\u7834\u574f\uff09\u3002
- \u5199\u5165\u524d\u95e8\u7981\u771f\u63d0\u8f9e\u4e86\u672c\u8f6e\u811a\u672c\u81ea\u5df1 **2 \u5904\u5224\u636e\u7f3a\u9677**\uff08\u6307\u9488\u884c\u672c\u8eab\u542b\u300c\u00a7287\u2013\u00a7288\u300d\u21d4\u201c\u8868\u73b0\u5b57\u8282\u6570 == 1\u201d\u5047 FAIL\uff1bbytes \u5b57\u9762\u91cf\u4e0d\u652f\u6301 `\\u` \u8f6c\u4e49\uff09\u21d2 \u6539\u4e3a\u53ef\u88c1\u5b9a\u5224\u636e\uff08\u6307\u9488\u884c\u6570\u91cf\u3001\u539f\u59cb\u5757\u5b57\u8282\u4e0d\u5728\u6d3b\u6587\u6863\u5185\uff09**\uff0c**\u96f6\u6539\u52a8**\uff08\u524d\u4e24\u6b21 FAIL \u5747\u5728\u5199\u5165\u524d\u95e8\u7981\u62e6\u4e0b\uff0c\u672a\u5199\u5165\u4efb\u4f55\u6587\u4ef6\uff09\u3002
- **\u63d0\u4ea4\u5e76\u63a8\u9001**\uff08\u672c\u8282\u5f15\u7528 companion SHA \u21d2 \u6309 \u00a7222 \u6709\u5165\u5e93\u52a1\uff09\uff1a**1fa84159**\uff08\u666e\u901a push\uff0c\u65e0 force\uff09\uff1bpre-commit / pre-push \u4e24\u9053\u95f8\u5747 PASS\uff08\u8def\u5f84\u62e6\u622a 0\u3001\u5185\u5bb9\u547d\u4e2d 0\uff09\uff1b5 \u4e2a\u6587\u4ef6\u7684 staged blob == \u78c1\u76d8\u5b57\u8282\uff08`.gitattributes` \u65b0\u589e companion \u7684 `-text` \u89c4\u5219\uff09\uff1bHEAD == origin/main == `1fa84159`\uff080\t0\uff09\u3002
- \u7eaa\u5f8b\uff1a\u6309 APP-159 \u5f85\u547d\u8f6e\u53e3\u5f84 **\u672a\u53d1\u4fe1\u3001\u672a\u6253\u5305\u3001\u672a\u7b7e ACCEPTED\u3001\u672a\u6539\u5ba2\u6237\u5305\u3001\u672a\u53d6 MACHINE_LOCK\uff08\u5b58\u5728=False\uff09\u3001\u672a\u78b0 EXT \u5de5\u4f5c\u6811**\uff1b**\u672a\u63d0\u4ea4 `CORRECTIONS_APP.md`**\uff08\u5176 ` M` \u662f reviewer \u8ffd\u52a0\uff09\u3001**\u672a\u541e ASR \u6539\u52a8**\uff08`status/asr/STATUS_ASR.md` \u7684 ` M` \u672a add\uff09\uff1b\u672a\u8dd1\u63a8\u7406\u00b7\u6d4b\u901f\u3001\u672a\u8c03 MiniMax\u3002
- \u5f85 reviewer/\u7528\u6237\uff08\u540c\u524d\u8f6e\uff0c\u672c\u8f6e\u672a\u53d8\uff09\uff1a\u2460 EXT \u63d0\u4ea4\u7248\u7f3a `_bootstrap_bridge_layout` \u21d2 \u5ba2\u6237\u53cc\u51fb\u5feb\u6377\u65b9\u5f0f\u8d77\u4e0d\u6765\uff1b\u2461 39 \u4e2a\u5f85\u5220\u6587\u4ef6\u5f85\u7528\u6237\u786e\u8ba4\u540e `git rm`\uff1b\u2462 Edge \u6269\u5c55\u8def\u5f84\u5f85\u7528\u6237\u6539\u5230 v2.7 \u7684 `ext/extension`\uff1b\u2463 EXT \u5de5\u4f5c\u6811 dirty \u4ea4 reviewer\u3002
"""

b = open(LOG, "rb").read()
assert b.endswith(b"\n"), "daily log must end with newline"
assert b"\r" not in b, "daily log must be LF-only"
before = len(b)
with open(LOG, "ab") as f:
    f.write(ENTRY.encode("utf-8"))
    f.flush()
    os.fsync(f.fileno())
after = open(LOG, "rb").read()
assert after[:before] == b, "append-only violated: prefix changed"
assert len(after) > before
assert after.endswith(b"\n")
assert b"\r" not in after
assert "\ufffd" not in after.decode("utf-8")
print("APPENDED bytes %d -> %d (+%d)" % (before, len(after), len(after) - before))
print("SHA", hashlib.sha256(after).hexdigest())
