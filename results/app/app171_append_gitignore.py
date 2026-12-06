# -*- coding: utf-8 -*-
"""APP-171 §3：给 `.gitignore` 补上备份/临时文件的模式（**幂等**）。

reviewer 原文（APP-171 §3）：
  「.gitignore 补上 `.tmp_*/` 和 `*.c027bak` 这类备份文件的模式；
    hook 的路径闸按 APP-170 §2 改成 results/** 默认拦截加白名单，
    目录段里出现 .tmp 也要拦。」

## 边界
  ① **只追加**，不改已有任何一行；
  ② 行尾风格**沿用文件末尾**（本文件末尾是 CRLF ⇒ 新增行也用 CRLF）；
  ③ 幂等：同一段已存在 ⇒ 直接退出（不重复写）。

用法：python results/app/app171_append_gitignore.py
"""
from __future__ import annotations

import io
import os

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GITIGNORE = os.path.join(REPO, '.gitignore')

BLOCK = """
# ── APP-171 §3（2026-12-06）备份/临时文件模式 ─────────────────────
#   起因：APP-171 要清掉 main 里的会议文本与临时文件；
#   `.tmp_*` 与 `*.c027bak` 这类备份件若不在此挡，
#   以后一次 `git add -A` 就能把它们带回历史。
#   ⚠️ hook 的路径闸（APP-170 §2）已按**路径段**拦 `.tmp*`（任意层级），
#      这里是 .gitignore 侧的**第二道兜底**。
.tmp_*/
*.c027bak
*.c027bak.*
"""


def main():
    raw = open(GITIGNORE, 'rb').read()
    if b'.c027bak' in raw and b'.tmp_*/' in raw:
        print('already present => no change (idempotent)')
        return 0
    # 沿用文件末尾的行尾风格
    eol = b'\r\n' if raw.endswith(b'\r\n') else b'\n'
    add = BLOCK.replace('\n', '\r\n').encode('utf-8') if eol == b'\r\n' \
        else BLOCK.encode('utf-8')
    if not raw.endswith(eol) and raw.endswith(b'\n'):
        raw = raw[:-1] + eol
    new = raw + add

    # 写前不变量：旧内容必须是新内容的**前缀**（只追加 ⇒ 逐字节不变）
    assert new[:len(raw)] == raw, 'append-only violated'

    tmp = GITIGNORE + '.app171.tmp'
    with open(tmp, 'wb') as f:
        f.write(new)
    os.replace(tmp, GITIGNORE)

    # 写后复核
    back = open(GITIGNORE, 'rb').read()
    assert back[:len(raw)] == raw, 'post-write prefix mismatch'
    print('appended %d B (old %d -> new %d)' % (len(add), len(raw), len(back)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
