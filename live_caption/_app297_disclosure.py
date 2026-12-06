#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""App §297 收尾④：如实登记本轮复核脚本一度改动客户包 mtime 的事实（自曝，不掩盖）。

事实：`_app297_verify.py` 的**反证组 CE4**（旧版）直接改了真包
`Confucius4_LiveCaption_v2.7_delivery/ext/bridge/version.py` 的字节再还原
⇒ **内容逐字节与源 v2.7 相同（333 B / SHA256 9677c46df3118125…）**，
但该文件的 **mtime 被写成 2026-12-07 01:14:08**。
处置：已用 `os.utime()` 把 mtime 还原为源包的 **2026-12-03 10:47:11**；
交付副本全量复核回到 **41 788 文件 / 24 957 260 353 B / 最新 mtime 2026-12-07 00:08:41**
（与 §297 §3 登记一致）。复核脚本已改为**只改影子副本**。

只追加一行到 §297；不改动任何其它章节。
"""
import os
import re
import sys
import shutil
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

STATUS = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md"
BAK = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md.bak_app297_disclosure"
CORR = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/CORRECTIONS_APP.md"

ANCHOR = "本条已完成（待命轮：无新纠偏 ⇒ 只追加本节巡检记录 + 登记一条客户可见问题，不自行推进交付）。"

NOTE = (
    "- 🔴 **本轮自曝（复核脚本一度改动客户包 mtime，已完全还原）**：`_app297_verify.py` 的"
    "**反证组 CE4 旧版**直接改了真包 `ext/bridge/version.py` 的字节再还原 ⇒ "
    "**内容逐字节与源 v2.7 相同**（**333 B**／SHA256 `9677c46df3118125…`），"
    "但该文件 **mtime 被写成 2026-12-07 01:14:08** ⇒ 已用 `os.utime()` 还原为源包的 "
    "**2026-12-03 10:47:11**；交付副本全量复核回到 **41 788 文件 / 24 957 260 353 B / "
    "最新 mtime 2026-12-07 00:08:41**（与 §3 登记一致，**客户包内容零变化**）。"
    "复核脚本已改为**只改影子副本**（真包一个字节都不碰），CE4 改用**与 J7 同一个判据函数**评估影子 "
    "⇒ 反证组不再有「改了影子、判据却看真包」的**恒 PASS 死判据**。"
    "🟢 独立复核 **9/9 PASS**（J1 体积/行数、J2 §297 唯一+last_ack+时间戳、J3 纠偏文件只读指纹、"
    "J4 companion 逐字、J5 反向还原、J6 旧章节无删节、J7 客户包未被改动、J8 无裸 CR/U+FFFD、J9 证据可解析）"
    "＋ **5 个反证组全部有鉴别力**（CE1/CE2/CE3/CE4/CE5 均能把对应判据翻成 FAIL）。\n"
)


def main():
    before = open(STATUS, "rb").read()
    before_txt = before.decode("utf-8")
    corr_before = open(CORR, "rb").read()
    shutil.copy2(STATUS, BAK)

    assert before_txt.count(ANCHOR) == 1, "锚点不唯一"
    new_txt = before_txt.replace(ANCHOR, NOTE + ANCHOR, 1)

    with open(STATUS, "w", encoding="utf-8", newline="") as f:
        f.write(new_txt)
    after = open(STATUS, "rb").read()
    after_txt = after.decode("utf-8")

    assert len(after) <= 40000, "超上限: %d" % len(after)
    assert len(after_txt.splitlines()) <= 300
    assert after_txt.count("## §297 ") == 1
    assert "last_ack: APP-172" in after_txt
    assert "更新时间: 2026-12-07 01:11:19" in after_txt
    assert after_txt == before_txt.replace(ANCHOR, NOTE + ANCHOR, 1), "改动超出预期"
    assert open(CORR, "rb").read() == corr_before, "CORRECTIONS_APP.md 被改动"

    print("OK  live doc %d B / %d lines" % (len(after), len(after_txt.splitlines())))
    print("OK  sha256 =", hashlib.sha256(after).hexdigest())
    print("OK  自曝行已追加；CORRECTIONS_APP.md 未变（%d B）" % len(corr_before))


if __name__ == "__main__":
    main()
