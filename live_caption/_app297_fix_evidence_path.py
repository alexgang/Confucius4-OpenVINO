#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""App §297 收尾③：把 §297 里的证据路径改指到可入库的位置。

理由：`results/app/app[0-9][0-9][0-9]_*` 被 .gitignore 规则拦截（.gitignore:181），
证据必须**落盘并入库**才算交付 ⇒ 证据同时放在 `status/app/app297_ext_sync_scan.json`
（未被 ignore，可入库），正文路径改指该处；`results/app/` 那份保留不动。

只做**精确字符串替换 + 唯一命中断言**，不整段重写。
"""
import os
import sys
import shutil
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

STATUS = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md"
BAK = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md.bak_app297_evidence_path"
CORR = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/CORRECTIONS_APP.md"

OLD = "**证据**：`results/app/app297_ext_sync_scan.json`（**4 824 B**／SHA256 `d1bb7ad4944e6b69d64582db9549b7137d6d14749bf0949fc5ad7f10a63ce75e`）"
NEW = "**证据（已入库）**：`status/app/app297_ext_sync_scan.json`（**4 824 B**／SHA256 `d1bb7ad4944e6b69d64582db9549b7137d6d14749bf0949fc5ad7f10a63ce75e`；`results/app/` 下同名副本因 `.gitignore:181` 规则不入库，**入库件以此路径为准**）"

OLD2 = "＋ 证据 `results/app/app297_ext_sync_scan.json` ＋"
NEW2 = "＋ 证据 `status/app/app297_ext_sync_scan.json`（可入库）＋"


def main():
    before = open(STATUS, "rb").read()
    before_txt = before.decode("utf-8")
    corr_before = open(CORR, "rb").read()
    shutil.copy2(STATUS, BAK)

    assert before_txt.count(OLD) == 1, "证据锚点1 命中 %d" % before_txt.count(OLD)
    assert before_txt.count(OLD2) == 1, "证据锚点2 命中 %d" % before_txt.count(OLD2)
    new_txt = before_txt.replace(OLD, NEW, 1).replace(OLD2, NEW2, 1)

    with open(STATUS, "w", encoding="utf-8", newline="") as f:
        f.write(new_txt)
    after = open(STATUS, "rb").read()
    after_txt = after.decode("utf-8")

    assert len(after) <= 40000, "超上限: %d" % len(after)
    assert len(after_txt.splitlines()) <= 300
    assert after_txt.count("## §297 ") == 1
    assert "last_ack: APP-172" in after_txt
    assert "更新时间: 2026-12-07 01:11:19" in after_txt
    assert after_txt == before_txt.replace(OLD, NEW, 1).replace(OLD2, NEW2, 1), "改动超出预期"
    assert open(CORR, "rb").read() == corr_before, "CORRECTIONS_APP.md 被改动"

    print("OK  live doc %d B / %d lines" % (len(after), len(after_txt.splitlines())))
    print("OK  sha256 =", hashlib.sha256(after).hexdigest())
    print("OK  证据路径已改指 status/app/（唯一命中断言通过）")


if __name__ == "__main__":
    main()
