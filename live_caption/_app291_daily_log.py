# -*- coding: utf-8 -*-
"""Append the sec291 standby round to the daily log (append-only, never rewrite)."""
import hashlib
import io
import os

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
LOG = os.path.join(ROOT, ".workbuddy", "memory", "2026-12-04.md")

before = open(LOG, "rb").read()
print("BEFORE", len(before), hashlib.sha256(before).hexdigest()[:16])

ADD = """
## App §291 待命轮（2026-12-04 08:51-08:57）· 无新纠偏

- 租约 1a66e1cb（无 TAKEOVER），已 release。六通道均无新纠偏 ⇒ `last_ack` 保持 **APP-169**。
- LAN `CORRECTIONS_APP.md`：25 条 / max APP-169 / SHA `0cd7afbb…f52874d328` / 76985 B / mtime 12-03 09:33:33 —— 开工与收尾四项指纹逐字节一致（只读，reviewer 未追加）。
- QQ：最新 `[CORRECTION][APP]` 仍 APP-159（11-28 22:47Z）；`APP-16`/`APP-17`/`APP-169 APP-170 APP-171 APP-172` 检索 0 命中；垃圾箱 0；回收站 1 封（11-13 MiniMVP rc9，非 App）。agent-mail **not_bound**。根 CORRECTIONS max C-131（115 条，无 APP）、ASR-071（42）、LFM-011（10）、EXT-045（29，mtime 11-20）均非本模块。全仓 `APP-1[7-9][0-9]` 仅 `results/app/win_capture.py:49` 旧注释「APP-178」。
- 🔴 **本轮新事实**：EXT 仓 HEAD 由 `4d5bf12` → **`6f40484`**（12-04 08:20:14，main session 提交），`git show HEAD:tools/ext_launcher.py` 命中 `_bootstrap_bridge_layout` **0 → 2 次**；包内 `v2.7/tools/ext_launcher.py`（50452 B / 12-03 11:44:54）已含该函数，与 HEAD 版**行尾归一化后逐字节相等**（归一化 SHA 均为 `1046d306c54e8ceee26c6bf6c590a03bb2683702d3131527d5567afe9ab3e1e9`）⇒ §285–§290 登记的「EXT 提交版缺 bootstrap ⇒ 客户双击快捷方式起不来」**代码层面已解除**；**但本线程未实跑包内启动器** ⇒ 不写「已验证可启动」，仍待实机确认。
- 共享锁：本轮 `shared/MACHINE_LOCK` **存在**（持有者 `module=app-review pid=10284 job_pid=23320`，备注 v2.7 read-only inventory）⇒ **排队不抢锁，未取未删**。探测坑：`OpenProcess(0x1000)` 对两个 PID 均 err=**5** ACCESS_DENIED（权限不足 ⇒ 按纪律「探测失败一律视为存活」），psutil 交叉验证均 ALIVE。
- 体积陷阱（第 7 次，先算后写）：活文档 39962 B / 上限 40000 B ⇒ 仅 **38 B** 余量 ⇒ 先把 **§289–§290 整块逐字归档** ⇒ `status/app/STATUS_APP_sec289_290_detail_20261204.md`（**7442 B** / 文件 SHA `7eaa955466b499e2` / 正文块 SHA `ea0cabe46425fbc6`），活文档留 1 行指针；写后 **38730 B**（余量 1270）。
- 写入脚本 `_app291_write_status.py`（pre-write 全 PASS，tmp+os.replace）＋独立复核 `_app291_verify.py`（**40/40 PASS**）：反向还原证明（在已写字节上剥新块＋指针行、接回**磁盘上**的归档块、还原头部时间戳 ⇒ == 基线 39962 B 逐字节）＋**三组反证**（真改坏磁盘 companion 块 / 改坏指针声明值 / 改坏头部时间戳行 ⇒ 各自判据确实 FAIL）。
- 🔴 **复核脚本自身的 3 处假 FAIL（已修，均为只读脚本、零写入）**：① `first-diff` 判据忘了头部时间戳替换是**有意**改动 ⇒ 改为「中和时间戳后前缀逐字节相等」；② 拿 §291 正文做反证对象——但 §291 是**追加区、不在还原路径上** ⇒ 该判据恒真＝空判据 ⇒ 改查指针声明值并配真反证；③ 拿指针行做还原反证——指针同样不在还原路径（还原用 `after[:i_ptr] + 归档块`）⇒ 同样恒真。**教训：反证对象必须真在判据的取样范围内，否则是空判据。**
- 提交 `39ba2421`（5 文件）普通 push（无 force）；pre-commit / pre-push 两道闸均 PASS（路径拦截 0、内容命中 0）；入库前 staged blob == 磁盘字节 5/5，push 后 HEAD blob == 磁盘字节 5/5；HEAD == origin/main（0/0）。
- 纪律：未发信、未打包、未签 ACCEPTED、未改客户包、未取/未删 MACHINE_LOCK、未碰 EXT 工作树、未提交 `CORRECTIONS_APP.md`（其 ` M` 是 reviewer 自己的追加）、未吞 ASR 改动、未跑推理·测速、未调 MiniMax。
- 待裁定（未变）：39 个待删文件待用户确认 `git rm`；Edge 扩展路径待用户改到 v2.7 的 `ext/extension`；EXT 工作树 dirty（`tools/start_bridge_dev.cmd` 把 v2.4 改指 v2.7）交 reviewer；v2.7 仍无 zip / 无 ACCEPTED.json。
"""

with io.open(LOG, "a", encoding="utf-8", newline="\n") as f:
    f.write(ADD)

after = open(LOG, "rb").read()
print("AFTER", len(after), hashlib.sha256(after).hexdigest()[:16])
assert after[:len(before)] == before, "append-only violated: prefix changed"
assert len(after) > len(before)
assert after.count(b"\r") == 0
assert b"\xef\xbf\xbd" not in after
print("APPEND-ONLY OK  delta=+%d" % (len(after) - len(before)))
