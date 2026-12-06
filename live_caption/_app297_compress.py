#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""App §297 收尾：活文档逼近 40 000 B 上限 ⇒ 把 §296 正文整块逐字归档到 companion，
活文档只留指针行（APP-052④ 压缩口径）。

纪律：
- 归档件 = §296 正文**逐字副本**（一个字未改、未删）；
- 写后必须做**反向还原证明**：剥掉指针行 + 还原 companion ⇒ 与压缩前基线逐字节相同；
- CORRECTIONS_APP.md 只读；
- 写前备份。
"""
import os
import re
import sys
import shutil
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

STATUS = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md"
COMP = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP_sec296_detail_20261207.md"
BAK = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md.bak_app297_compress"
CORR = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/CORRECTIONS_APP.md"

POINTER = (
    "## §296 接 APP-172 收尾轮（2026-12-07 00:16）｜**双通道无新纠偏**；补发 §6 要求的 STATUS 邮件；独立复核并修正 §4 的一处漏改\n"
    "  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec296_detail_20261207.md`"
    "（%s B／块 SHA256 `%s`）｜活文档留此指针行\n"
)


def main():
    before = open(STATUS, "rb").read()
    before_txt = before.decode("utf-8")
    corr_before = open(CORR, "rb").read()
    shutil.copy2(STATUS, BAK)

    # 切出 §296 正文（从 §296 标题行到 §297 标题行之前）
    m296 = re.search(r"^## §296 ", before_txt, re.M)
    m297 = re.search(r"^## §297 ", before_txt, re.M)
    assert m296 and m297 and m296.start() < m297.start(), "定位失败"
    body = before_txt[m296.start():m297.start()]
    assert body.startswith("## §296 "), "切出的不是 §296"

    # 归档件 = 标题头 + 逐字正文
    header = (
        "# §296 正文归档（2026-12-07）\n\n"
        "> 本文件是 `status/app/STATUS_APP.md` 中 **§296** 一节的**原文逐字副本**"
        "（一个字未改、未删）。\n"
        "> 活文档原处只留指针行（APP-052④ 压缩口径）。\n\n"
        "---\n\n"
    )
    comp_txt = header + body
    with open(COMP, "w", encoding="utf-8", newline="") as f:
        f.write(comp_txt)
    comp_b = open(COMP, "rb").read()
    comp_sha = hashlib.sha256(comp_b).hexdigest()
    pointer = POINTER % (len(comp_b), comp_sha)

    # 活文档：把 §296 正文替换成指针行
    new_txt = before_txt[:m296.start()] + pointer + before_txt[m297.start():]
    with open(STATUS, "w", encoding="utf-8", newline="") as f:
        f.write(new_txt)
    after = open(STATUS, "rb").read()
    after_txt = after.decode("utf-8")

    # ── 复核 ──
    assert len(after) <= 40000, "仍超上限: %d" % len(after)
    assert len(after_txt.splitlines()) <= 300, "行数超上限"
    assert "## §297 " in after_txt and after_txt.count("## §297 ") == 1
    assert "last_ack: APP-172" in after_txt
    # companion 内正文 == 压缩前 §296 正文（逐字）
    assert comp_txt[len(header):] == body, "归档件正文与原文不逐字相同"
    # 反向还原证明：把指针行换回 §296 正文 ⇒ 与压缩前基线逐字节相同
    restored = after_txt.replace(pointer, body, 1)
    assert restored.encode("utf-8") == before, "反向还原失败（基线不匹配）"
    # CORRECTIONS_APP.md 未被触碰
    assert open(CORR, "rb").read() == corr_before, "CORRECTIONS_APP.md 被改动"
    # 指针行不含裸 CR
    assert b"\r" not in pointer.encode("utf-8")

    print("OK  companion %s: %d B sha256 %s" % (os.path.basename(COMP), len(comp_b), comp_sha))
    print("OK  live doc: %d B -> %d B (delta %d), lines %d" %
          (len(before), len(after), len(after) - len(before), len(after_txt.splitlines())))
    print("OK  反向还原证明通过（剥指针行还原 §296 == 压缩前基线）")
    print("OK  CORRECTIONS_APP.md 未变（%d B）" % len(corr_before))


if __name__ == "__main__":
    main()
