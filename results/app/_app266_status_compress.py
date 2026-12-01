# -*- coding: utf-8 -*-
"""APP-052④ 归档压缩：`status/app/STATUS_APP.md` 的 **§257–§262** 六节。

## 做法（与文件里已有的批次归档模式一致）

  §141–§160 / §162–§169 / §170+§183 / §171–§180 都是
  「**标题行＋指针行已整块逐字归档** ⇒ `status/archive/…` ｜活文档留此指针行」。

  本脚本对 **§257–§262**（6 节待命轮）做同样的事：
  ① 把这 6 节的**标题行＋正文逐字**写入 **write-once** 的 companion
     `status/app/STATUS_APP_sec257_262_detail_20261201.md`；
  ② 活文档里换成 **1 行指针行**（原文一字未删、未改，全在 companion 里）；
  ③ **反向还原**复核：把指针行换回原块 ⇒ 必须与原文件**逐字节相同**。

## 纪律

- companion **write-once**（已存在 ⇒ 拒绝覆盖）；
- 🔴 `STATUS_APP.md` 是**混合行尾**（CRLF 76 + bare LF 48）⇒ **字节层**操作；
- 写临时文件 → `os.replace` 原子落位；写后复核字节/行数/章节数/U+FFFD；
- 归档范围**只**是 §257–§262（§263 起与 §256 及以前**一字不动**）。
"""
from __future__ import annotations

import io
import os
import shutil
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMPANION = os.path.join(REPO, 'status', 'app',
                          'STATUS_APP_sec257_262_detail_20261201.md')
FIRST = '## \u00a7257 '
LAST = '## \u00a7263 '


def main():
    if os.path.exists(COMPANION):
        print('[ABORT] companion 已存在（write-once）⇒ 零改动：%s' % COMPANION)
        return 2
    orig = io.open(STATUS, 'rb').read()
    tag = time.strftime('%Y%m%d_%H%M%S')
    bak = STATUS + '.bak_app266compress_' + tag
    shutil.copy2(STATUS, bak)
    print('备份 →', bak)

    # ── 定位 §257 标题行的**行首** 与 §263 标题行的**行首** ──────────
    i0 = orig.find(FIRST.encode('utf-8'))
    i1 = orig.find(LAST.encode('utf-8'))
    if i0 < 0 or i1 < 0 or i1 <= i0:
        print('[ABORT] 定位失败（§257=%d §263=%d）⇒ 零改动' % (i0, i1))
        return 3
    # §257 标题行必须在自己的行首
    if i0 != 0 and orig[i0 - 1:i0] != b'\n':
        print('[ABORT] §257 不是行首 ⇒ 零改动')
        return 4
    block = orig[i0:i1]
    n_sections = block.count(b'\n## \xc2\xa7')
    print('块字节=%d  节数=%d' % (len(block), n_sections + 1))
    if n_sections + 1 != 6:
        print('[ABORT] 块内节数=%d（应 6）⇒ 零改动' % (n_sections + 1))
        return 5

    # ── companion（write-once）：**逐字**保存原块 ──────────────────
    os.makedirs(os.path.dirname(COMPANION), exist_ok=True)
    hdr = ('# §257–§262 正文（**逐字归档**，2026-12-01）\n\n'
           '> 本文件是 `status/app/STATUS_APP.md` 的**归档件**（write-once）。\n'
           '> 原文中这 6 节的**标题行＋正文**一字未删、未改地保存在这里；\n'
           '> 活文档里只留 1 行指针行。归档原因：APP-052④ 的 40 000 B / 300 行限额。\n\n'
           '---\n\n')
    with io.open(COMPANION, 'wb') as f:
        f.write(hdr.encode('utf-8'))
        f.write(block)
    print('companion →', COMPANION, os.path.getsize(COMPANION), 'B')

    # ── 活文档：换成 1 行指针行（沿用该块**首行**的行尾风格）──────
    nl = b'\r\n' if block.split(b'\n', 1)[0].endswith(b'\r') else b'\n'
    pointer = (b'## \xe2\x94\x80\xe2\x94\x80 \xc2\xa7257\xe2\x94\x80\xc2\xa7262'
               b'\xef\xbc\x88\xe6\x9c\xac\xe6\x89\xb9 6 \xe8\x8a\x82\xef\xbc\x8c'
               b'\xef\xbc\x8a**\xe6\xa0\x87\xe9\xa2\x98\xe8\xa1\x8c\xef\xbc\x8b'
               b'\xe6\x8c\x87\xe9\x92\x88\xe8\xa1\x8c\xe5\xb7\xb2\xe6\x95\xb4'
               b'\xe5\x9d\x97\xe9\x80\x90\xe5\xad\x97\xe5\xbd\x95\xe6\xa0\x87**'
               b' \xe2\x87\x92 `status/app/STATUS_APP_sec257_262_detail_20261201.md`'
               b'\xef\xbc\x88\xe6\xad\xa3\xe6\x96\x87\xe5\x9d\x97\xe5\xad\x97'
               b'\xef\xbc\x89\xef\xbc\x8c\xe6\xb4\xbb\xe6\x96\x87\xe6\xa1\xa3'
               b'\xe7\x95\x99\xe6\xad\xa4\xe6\x8c\x87\xe9\x92\x88\xe8\xa1\x8c')
    new = orig[:i0] + pointer + nl + orig[i1:]

    # ── 反向还原复核：把指针行换回原块 ⇒ 必须逐字节等于原文 ─────────
    back = new.replace(pointer + nl, block, 1)
    assert back == orig, 'restore != original'
    print('反向还原复核：指针行换回原块 ⇒ **逐字节等于原文** ✔')

    # ── 写前不变量 ─────────────────────────────────────────────────
    t = new.decode('utf-8')
    assert new.count(b'\xef\xbf\xbd') == 0, 'U+FFFD'
    assert new.endswith(b'\n'), '末尾换行'
    assert t.count('## \u00a7257 ') == 0, '§257 标题行仍在'
    assert t.count('## \u00a7263 ') == 1, '§263 标题行丢了'

    tmp = STATUS + '.tmp_app266c'
    with io.open(tmp, 'wb') as f:
        f.write(new)
    os.replace(tmp, STATUS)
    now = io.open(STATUS, 'rb').read()
    assert now == new, 'write-back mismatch'
    print('STATUS %d → %d B（净 %+d B）' % (len(orig), len(now),
                                          len(now) - len(orig)))
    print('章节数 %d → %d' % (orig.count(b'\n## '), now.count(b'\n## ')))
    return 0


if __name__ == '__main__':
    print('PID=' + str(os.getpid()), flush=True)
    sys.exit(main())
