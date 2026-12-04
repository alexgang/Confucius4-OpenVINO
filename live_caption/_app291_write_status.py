# -*- coding: utf-8 -*-
"""App sec291 standby round (2026-12-04).

No new corrections in any of the six channels -> per APP-159 standby discipline:
write ONE patrol record section, do NOT self-audit old artifacts, do NOT commit/push,
do NOT send mail, do NOT package.

The live doc status/app/STATUS_APP.md was 39962 B against the 40000 B cap (APP-052),
i.e. only 38 B headroom => appending sec291 in place would breach the cap.
=> Established path: archive sec289-sec290 (title lines + bodies) VERBATIM into a
   companion, leave ONE pointer line in the live doc, then append sec291.

Write-once, byte-level rebuild, tmp + os.replace, idempotent.
"""
import hashlib
import io
import os
import re
import shutil
import sys

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
STATUS = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
BACKUP = os.path.join(ROOT, "status", "app", ".bak_app291_STATUS.md")
TMP = os.path.join(ROOT, "status", "app", ".tmp_app291_STATUS.md")
COMPANION = os.path.join(ROOT, "status", "app", "STATUS_APP_sec289_290_detail_20261204.md")
COMPANION_TMP = COMPANION + ".tmp"
TSFILE = os.path.join(ROOT, "status", "app", "_app291_ts.txt")

CAP = 40000
OLD_TS = "2026-12-04 07:30:03"

# ---------- measured timestamp, read back from disk (never predicted) ----------
with io.open(TSFILE, "r", encoding="utf-8-sig") as f:
    NEW_TS = f.read().strip()
if not re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$", NEW_TS):
    print("FAIL: bad measured timestamp %r" % NEW_TS)
    sys.exit(2)
print("[ts] measured:", NEW_TS)

COMP_HEADER = """# STATUS_APP §289–§290 整块逐字归档（2026-12-04）

归档时间：2026-12-04 {ts}
归档原因：活文档 `status/app/STATUS_APP.md` 开工时 **39962 B**，逼近 **40 000 B** 上限（APP-052④），剩余量仅 **38 B**，追加 §291 将越限 ⇒ 先把 §289–§290 两个待命轮节段**整块逐字归档**，活文档原处只留 1 行指针。
原文**一字未删、未改**；**旧结论未撤回**（两节待命轮的巡检结论仍以本归档原文为准）。

块 SHA256（正文块，含末尾换行）= {blksha}

---

"""

SEC291 = """## §291 待命轮巡检（2026-12-04 {ts}）
2026-12-04 {ts} · **无新纠偏**（last_ack 仍 **APP-169**）｜六通道：LAN `status/app/CORRECTIONS_APP.md` **25 条 / max APP-169** / SHA256 `0cd7afbb95d9c74d…f52874d328` / **76985 B** / mtime **2026-12-03 09:33:33**（**开工与收尾四项指纹逐字节一致** ⇒ 只读未改、reviewer 未追加）；QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28 22:47Z）、`APP-16`/`APP-17`/`APP-169 APP-170 APP-171 APP-172` 检索 **0 命中**、垃圾箱 **0**、回收站 1 封（11-13 MiniMVP rc9 报告，**非 App**）、收件箱最新 12-03 00:54Z 两封交接（`[NAS]`/`[FQ]`，**非 App 纠偏**）；agent-mail 实测 **not_bound**；根 `status/CORRECTIONS.md` max **C-131**（115 条，**无 APP 条目**）；ASR max **ASR-071**（42 条）、LFM max **LFM-011**（10 条）、EXT `live_dub_ext/status/CORRECTIONS_EXT.md` max **EXT-045**（29 条，mtime 11-20 15:30:57）**均非本模块**；全仓 `APP-1[7-9][0-9]` 命中仅 `results/app/win_capture.py:49` 旧注释「APP-178」（10-31，**别的模块编号**）与历史否定式表述 ⇒ **无新编号**。
- **只读**：主仓 main、HEAD==origin/main==**`3fcb3e76`**（0/0，上三轮提交均为**本线程自己**的，**非 reviewer 新纠偏**）；已跟踪改动 ` M status/app/CORRECTIONS_APP.md`（reviewer 追加，**不 add**）、` M status/app/STATUS_APP.md`（本轮）、` M status/asr/STATUS_ASR.md`（ASR，**不吞**）。
- 🔴 **本轮新事实（待裁定项 ① 状态变化，reviewer 已提交）**：EXT 仓 HEAD 由 `4d5bf12` 变为 **`6f40484`**（12-04 08:20:14，`tools/ext_launcher.py: work with the packaged layout (ext/bridge/) as well as the flat dev layout`，作者自述「Written by the App thread (APP-168, 12-03), reviewed and committed by the main session. Already shipped in the v2.7 directory.」）⇒ **`git show HEAD:tools/ext_launcher.py` 命中 `_bootstrap_bridge_layout` 由 0 次变为 2 次**；且客户包 `v2.7/tools/ext_launcher.py`（50452 B / mtime 2026-12-03 11:44:54）**已含**该函数（2 次），与 EXT HEAD 版本**行尾归一化后逐字节相等**（HEAD 49385 B 纯 LF；包内 CRLF×1067；归一化 SHA256 均为 `1046d306c54e8ceee26c6bf6c590a03bb2683702d3131527d5567afe9ab3e1e9`）⇒ **§285–§290 登记的「EXT 提交版缺 `_bootstrap_bridge_layout` ⇒ 客户双击快捷方式起不来」在代码层面已解除**；**但本线程未实跑包内启动器**（不跑推理/不起服务）⇒ **不写「已验证可启动」**，仍待 reviewer/用户实机确认。EXT 工作树仍 dirty（仅 ` M tools/start_bridge_dev.cmd`：把 `EXT_APP_ROOT`/`EXT_APP_SEARCH_ROOT`/`python.exe` 由 v2.4 改指 v2.7，**本线程未动**）。
- **其余待裁定项（本轮未变）**：② 39 个待删文件（`results/app/app270_pending_deletions.json` count=**39**：`.tmp_recover_app/` 38 + `status/STATUS.md.c027bak` 1）待用户确认后 `git rm`；③ Edge 扩展路径待用户改到 v2.7 的 `ext/extension`；④ EXT 工作树 dirty 交 reviewer。
- **客户包（只读，未动）**：v2.7 目录 mtime 2026-12-03 11:46:13（app/ 10:47:10、ext/ 11:45:36，**本轮 0 改动**），**v2.7 zip 不存在、`ACCEPTED.json` 不存在**；v2.6 mtime 2026-11-24 18:26:21（未动）；`tools/sox-14.4.2` 存在=True。v2.7 `.tmp_e2e_bridge.pid` pid=**1344**，`OpenProcess` err=**87** ⇒ 进程已死（残留 pid 文件，不删不改）。
- **共享锁（只读）**：`shared/MACHINE_LOCK` **本轮存在**（218 B），持有者 `module=app-review pid=10284 job_pid=23320 started=2026-12-04 08:43:01`、备注「machine_lock.py v2.7 read-only file inventory (metadata only)」⇒ **非本线程**；按「排队不抢锁」**本轮未取锁、未删锁**（探测：`OpenProcess(0x1000)` 对 10284/23320 均 err=**5** ACCESS_DENIED ⇒ **权限不足，探测失败一律视为存活**；psutil 交叉验证两 PID 均 ALIVE）。
- **本轮附带动作（因活文档逼近 40 000 B 上限，APP-052④）**：开工时 `status/app/STATUS_APP.md` 已 **39962 B**（仅剩 **38 B** 余量），追加 §291 将越限 ⇒ 按既有压缩口径把 **§289–§290（本批 2 节：待命轮 + 待命轮）标题行＋正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec289_290_detail_20261204.md`（**1 个文件**），活文档原处**只留 1 行指针**；归档块为**原文逐字副本**（未改一字），已做**反向还原证明**（在**已写入的字节**上剥掉新块＋指针行、把归档块接回原位、还原头部时间戳 ⇒ 还原字节 == 追加前基线）。
- **纪律**：按 **APP-159** 待命轮口径（无新纠偏 ⇒ 只写巡检记录、**不提交/不推送/不发信**），本轮未发信、未提交、未推送、未打包、未签 ACCEPTED、未改客户包、**未取/未删 MACHINE_LOCK**、未碰 EXT 工作树、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动；未跑推理·测速、未调 MiniMax。本节**引用了 companion 的 SHA256** ⇒ 按 §222 **有入库务**（本轮提交 companion＋STATUS＋写入脚本＋复核脚本＋`.gitattributes`）；`last_ack` 保持 **APP-169**，`更新时间` 用 `Get-Date` 实测值（**非推算**）。
本条已完成（待命轮）。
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
chk("baseline-under-cap", len(cur) < CAP, "bytes=%d" % len(cur))

# ---------------------------------------------------------------- locate block
i289 = cur.find("## \u00a7289".encode("utf-8"))
chk("sec289-found", i289 > 0, "offset=%d" % i289)
block = cur[i289:]
chk("block-ends-newline", block.endswith(b"\n"))
blk_sha = hashlib.sha256(block).hexdigest()
print("[block] bytes=%d sha=%s" % (len(block), blk_sha))

chk("blk-has-289", block.count(b"## \xc2\xa7289") == 1)
chk("blk-has-290", block.count(b"## \xc2\xa7290") == 1)
chk("blk-no-291", block.count(b"## \xc2\xa7291") == 0)
chk("blk-no-287", b"## \xc2\xa7287" not in block)
chk("blk-no-288", b"## \xc2\xa7288" not in block)

# ---------------------------------------------------------------- companion
comp_body = COMP_HEADER.replace("{ts}", NEW_TS).replace("{blksha}", blk_sha) + block.decode("utf-8")
comp_bytes = comp_body.encode("utf-8")
chk("comp-lf-only", comp_bytes.count(b"\r") == 0)
chk("comp-no-ufffd", "\ufffd" not in comp_body)
chk("comp-has-both", "## \u00a7289" in comp_body and "## \u00a7290" in comp_body)
chk("comp-not-equal-block", comp_bytes != block)
chk("comp-expected-len", len(comp_bytes) == len(block) + len(
    (COMP_HEADER.replace("{ts}", NEW_TS).replace("{blksha}", blk_sha)).encode("utf-8")),
    "comp=%d" % len(comp_bytes))

# ---------------------------------------------------------------- live doc rebuild
POINTER = (
    "## \u00a7289\u2013\u00a7290\uff08\u672c\u6279 2 \u8282\uff5c**\u6807\u9898\u884c\uff0b\u6b63\u6587\u5df2\u6574\u5757\u9010\u5b57\u5f52\u6863** \u21d2 "
    "`status/app/STATUS_APP_sec289_290_detail_20261204.md`\uff08**%d B**\uff0f\u6587\u4ef6 SHA256 `%s`\uff0f\u6b63\u6587\u5757 SHA256 `%s`\uff09\uff09\uff5c\u6d3b\u6587\u6863\u7559\u6b64\u6307\u9488\u884c\n"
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
new = new[:i289] + POINTER.encode("utf-8")

# append sec291
tail = new
if not tail.endswith(b"\n"):
    tail += b"\n"
tail += SEC291.replace("{ts}", NEW_TS).encode("utf-8")

chk("no-bare-cr", tail.count(b"\r") - tail.count(b"\r\n") == 0)
chk("no-ufffd", "\ufffd" not in tail.decode("utf-8"))
chk("cap-40k", len(tail) <= CAP, "bytes=%d headroom=%d" % (len(tail), CAP - len(tail)))
chk("cap-300-lines", tail.count(b"\n") <= 300, "lines=%d" % tail.count(b"\n"))
chk("sec291-once", tail.decode("utf-8").count("## \u00a7291") == 1)
# Decisive checks (the pointer line legitimately contains "## §289–§290", so a bare
# count on b"## \xc2\xa7289" would be a FALSE-positive criterion).
chk("archived-block-not-inlined", block not in tail)
chk("title-289-gone", "## \u00a7289 \u5f85\u547d\u8f6e\u5de1\u68c0".encode("utf-8") not in tail)
chk("title-290-gone", "## \u00a7290 \u5f85\u547d\u8f6e\u5de1\u68c0".encode("utf-8") not in tail)
chk("body-289-gone", "\u4ec5\u5269 **360 B** \u4f59\u91cf".encode("utf-8") not in tail)
chk("body-290-gone", "\u672a\u5f15\u7528\u4efb\u4f55 companion SHA".encode("utf-8") not in tail)
chk("pointer-present", tail.count(POINTER.encode("utf-8")) == 1)
chk("prefix-unchanged", tail[:i289] == cur[:i289].replace(needle, rep, 1))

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
      % (len(after), len(base), len(after) - len(base), CAP - len(after)))
print("WROTE COMPANION %s bytes=%d" % (os.path.basename(COMPANION), len(comp_after)))
print("BASELINE_SHA", base_sha)
print("AFTER_SHA", hashlib.sha256(after).hexdigest())
print("BLOCK_SHA", blk_sha)
print("COMP_SHA", hashlib.sha256(comp_bytes).hexdigest())
print("COMP_FILE_SHA", hashlib.sha256(comp_after).hexdigest())
print("POINTER", POINTER.strip())
print("PREWRITE_CHECKS", "PASS" if not fails else "FAIL")
if fails:
    sys.exit(1)
