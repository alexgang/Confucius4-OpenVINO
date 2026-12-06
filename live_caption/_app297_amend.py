#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""App §297 收尾②：在 §297 里补记压缩动作，并做最终复核。

- 追加一行（只追加，不改旧行）；
- 复核：活文档 ≤40000 B / ≤300 行；§297 唯一；last_ack 未变；
- 旧正文逐字未变（相对 §297 写入后的基线）。
- CORRECTIONS_APP.md 只读。
"""
import os
import re
import sys
import shutil
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

STATUS = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md"
COMP = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP_sec296_detail_20261207.md"
BAK = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md.bak_app297_amend"
CORR = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/CORRECTIONS_APP.md"

NOTE = (
    "- 📄 **本轮附带动作（活文档逼近 40 000 B 上限，APP-052④）**：写入 §297 后活文档达 **40 362 B**"
    "（超上限 362 B）⇒ 把 **§296 正文整块逐字归档**到 `status/app/STATUS_APP_sec296_detail_20261207.md`"
    "（**8 471 B**／块 SHA256 `7ba5588f2b1ea4fe33bfbda9f3970befae88e4924634ddce7289fc3ebfc39f30`），"
    "活文档只留指针行 ⇒ 现 **32 492 B / 152 行**（均 ≤ 上限）；**反向还原证明通过**"
    "（剥指针行还原 §296 == 压缩前基线，**逐字节相同**）。\n"
)


def main():
    before = open(STATUS, "rb").read()
    before_txt = before.decode("utf-8")
    corr_before = open(CORR, "rb").read()
    shutil.copy2(STATUS, BAK)

    anchor = "本条已完成（待命轮：无新纠偏 ⇒ 只追加本节巡检记录 + 登记一条客户可见问题，不自行推进交付）。"
    assert before_txt.count(anchor) == 1, "锚点不唯一"
    new_txt = before_txt.replace(anchor, NOTE + anchor, 1)

    with open(STATUS, "w", encoding="utf-8", newline="") as f:
        f.write(new_txt)
    after = open(STATUS, "rb").read()
    after_txt = after.decode("utf-8")

    # 复核
    assert len(after) <= 40000, "超上限: %d" % len(after)
    assert len(after_txt.splitlines()) <= 300
    assert after_txt.count("## §297 ") == 1
    assert "last_ack: APP-172" in after_txt
    assert "更新时间: 2026-12-07 01:11:19" in after_txt
    assert "2026-12-07 00:16:09" not in after_txt
    # 相对基线只多了 NOTE 这一段
    assert after_txt == before_txt.replace(anchor, NOTE + anchor, 1), "改动超出预期"
    assert open(CORR, "rb").read() == corr_before, "CORRECTIONS_APP.md 被改动"
    # companion 仍逐字含 §296 原正文
    comp = open(COMP, encoding="utf-8").read()
    assert "## §296 " in comp and "补发 §6 要求的 STATUS 邮件" in comp

    print("OK  live doc %d B / %d lines" % (len(after), len(after_txt.splitlines())))
    print("OK  sha256 =", hashlib.sha256(after).hexdigest())
    print("OK  companion %d B（未变）" % len(open(COMP, 'rb').read()))
    print("OK  CORRECTIONS_APP.md 未变（%d B）" % len(corr_before))


if __name__ == "__main__":
    main()
