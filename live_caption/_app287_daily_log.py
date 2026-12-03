#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Append the §287 standby-round note to the workspace daily log.

Append-only (never overwrite). Uses io.open(..., 'a') so an existing
cumulative log is never truncated. Run from the repo root.
"""
import io
import os
import shutil

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
P = os.path.join(ROOT, ".workbuddy", "memory", "2026-12-04.md")
BAK = P + ".bak_app287"

ENTRY = """
## 2026-12-04 04:03-04:07 · App 待命轮 §287（无新纠偏，last_ack 仍 APP-169）
- 租约 `f96260c3`（无 TAKEOVER），已 release。六通道全查 ⇒ **无新纠偏**：LAN `CORRECTIONS_APP.md` 25 条/max APP-169/SHA `0cd7afbb…d328`/76985 B/mtime 12-03 09:33:33（**开工与收尾四项指纹逐字节一致** ⇒ 只读未改、reviewer 未追加）；QQ `[CORRECTION][APP]` 最新仍 **APP-159**（11-28）、`APP-16x`/`APP-17x` 检索 0 命中、垃圾箱 0、回收站 1（11-13 非 App）、收件箱最新 12-03 [NAS]/[FQ]（非 App）；agent-mail 实测 `not_bound`；根 CORRECTIONS max C-131 无 APP 条目；ASR-071／LFM-011 非本模块；全仓 `APP-1(7[0-9]|8[0-9])` 仅 `results/app/win_capture.py:49` 旧注释「APP-178」（10-31，别模块编号）⇒ **无新编号**。
- 🔴 **40 000 B 上限陷阱（第三次复发）**：开工时活文档 **39 934 B**（仅剩 66 B）⇒ 追加 §287 必越限 ⇒ 按既有口径把 **§285–§286 整块逐字归档** ⇒ `status/app/STATUS_APP_sec285_286_detail_20261204.md`（**7886 B**／文件 SHA `bed42adb66c4b2db`／正文块 SHA `602e22371a1f6bee`），活文档原处只留 1 行指针；§287 后活文档 **36 956 B**（余 3044 B）。
- 写入脚本 `live_caption/_app287_write_status.py`（**21/21 PASS**）＋ 独立复核 `live_caption/_app287_verify.py`（**37/37 PASS**）：**反向还原证明**（在已写入字节上剥新块＋指针行、把归档块从**磁盘上的 companion** 接回原位、还原头部时间戳 ⇒ == 追加前基线 39 934 B 逐字节相等）＋ **反证组**（真改坏磁盘上的归档块 ⇒ 还原证明确实 FAIL ⇒ 判据有鉴别力）。
- **入库**：单次提交 `97cd6017`（5 文件：`.gitattributes`＋新 companion 的 `-text` 规则、`status/app/STATUS_APP.md`、companion、两个脚本），**普通 push**（无 force）；pre-commit / pre-push 闸门均 PASS（路径拦截 0、内容命中 0）；提交前逐文件核 **入库 blob == 磁盘字节 5/5 SAME**，推送后 HEAD blob == 磁盘字节 5/5；HEAD == origin/main（0/0）。
- 🔴 **§287 刻意不引用自身提交号**（沿用 §283/§286 的模式，避免无限自引用）⇒ 提交号 `97cd6017` 只记在 Automation 记忆里。
- 🔴 **新坑（复现）**：在 `bash -c` 里用带反引号的 `python -c "…"` 追加含 markdown 反引号的正文 ⇒ **shell 把反引号当命令替换执行** ⇒ 报一堆 `command not found` 且追加根本没发生 ⇒ **含反引号/`\\` 的正文一律走 Write/Edit 写脚本再执行，禁 bash heredoc/`python -c`**（与 §249 同类纪律）。
- 纪律：按 APP-159 待命轮口径**未发信**、未打包、未签 ACCEPTED、未改客户包、未取 MACHINE_LOCK（`shared/MACHINE_LOCK` 本轮不存在）、未碰 EXT 工作树、未 force push、**未提交 `CORRECTIONS_APP.md`**（工作树 ` M` 仍是 reviewer 追加）、未吞 ASR 改动；未跑推理·测速、未调 MiniMax。
- 遗留未变（待 reviewer/用户裁定）：① EXT 提交版缺 `_bootstrap_bridge_layout`（HEAD 命中 0／工作树命中 2）→ 客户双击快捷方式起不来；② 39 个待删文件待用户确认后 `git rm`；③ Edge 扩展路径待用户改到 v2.7 的 `ext/extension`；④ EXT 工作树 dirty（`tools/ext_launcher.py`、`tools/start_bridge_dev.cmd`）交 reviewer 提交。
"""


def main():
    old = open(P, "rb").read()
    assert old.endswith(b"\n"), "daily log must end with a newline before append"
    if not os.path.exists(BAK):
        shutil.copy2(P, BAK)
    before = len(old)
    with io.open(P, "a", encoding="utf-8", newline="\n") as f:
        f.write(ENTRY)
    new = open(P, "rb").read()
    # invariants
    assert new.startswith(old), "existing content must be untouched (append-only)"
    assert len(new) == before + len(ENTRY.encode("utf-8")), "unexpected byte growth"
    assert new.count(b"\r\n") == old.count(b"\r\n"), "CRLF count must not change"
    assert "\ufffd".encode("utf-8") not in new[len(old):], "no U+FFFD in the appended block"
    assert new.endswith(b"\n"), "must end with newline"
    print("PASS append-only -> bytes " + str(before) + " -> " + str(len(new)))
    print("PASS no U+FFFD in appended block")
    print("PASS CRLF count unchanged -> " + str(new.count(b"\r\n")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
