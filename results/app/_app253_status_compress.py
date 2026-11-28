# -*- coding: utf-8 -*-
"""§253：**压缩 `status/app/STATUS_APP.md`**（APP-052④ 限额 ≤40 000 B／≤300 行）。

🔴 为什么压缩：追加 §253 后活文档变成 **40 568 B ⇒ 超限 568 B**。
   ⇒ 按 §9 触顶处置：**老节的「标题行＋指针行」整块逐字归档**到
   `status/archive/`，活文档只留**一行指针**（**原文一字未删、未改**）。

🔴 本次压缩的对象：**§229–§237 这 9 节的标题行＋指针行**（第 67–87 行）。
   这 9 节的**正文全文**本来就**分别在 companion 文件里**
   （`status/app/STATUS_APP_sec229..sec237_detail_*.md`）⇒ 压缩**不丢任何正文**。

🔴 纪律（§225/§235/§236）：
  ① 备份；② 写前在内存跑真不变量 ＋ **还原式复核**；③ 临时文件 → `os.replace`；
  ④ 归档件 **write-once（不覆写）**；⑤ 写后另起脚本复核 ＋ `git diff --numstat`。
"""
from __future__ import annotations

import io
import os
import re
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
ARCHIVE = os.path.join(REPO, 'status', 'archive',
                        'STATUS_APP_sec229_237_block_20261129.md')
BAK = os.path.join(REPO, 'status', 'app',
                   'STATUS_APP.md.bak_app253_compress')

# 指针行（替换掉被归档的 21 行）
NEW_POINTER = (
    '> 🔴 **§229–§237（本批 9 节）的标题行＋指针行已整块逐字归档** ⇒ '
    '`status/archive/STATUS_APP_sec229_237_block_20261129.md`'
    '（**原文一字未删、未改**）；**各节正文全文仍分别在** '
    '`status/app/STATUS_APP_sec229_detail_20261124.md`／`…sec230_detail_20261124.md`／'
    '`…sec231_detail_20261124.md`／`…sec232_detail_20261124.md`／`…sec233_detail_20261125.md`／'
    '`…sec234_detail_20261125.md`／`…sec235_detail_20261125.md`／`…sec236_detail_20261125.md`／'
    '`…sec237_detail_20261125.md`\n')

# 归档块的头（**与 §237 归档件同款格式**）
ARCHIVE_HEADER = (
    '# §229–§237 标题行＋指针行 整块逐字归档（2026-11-29）\n'
    '# 下面是 STATUS_APP.md 里 §229–§237 的标题行与指针行，逐字归档'
    '（一字未删、未改）。\n'
    '# 各节正文全文仍在 status/app/STATUS_APP_sec229_detail_20261124.md ～ '
    '…sec237_detail_20261125.md。\n\n')


def main() -> int:
    orig = io.open(STATUS, encoding='utf-8', newline='').read()
    lines = orig.split('\n')

    # ── 定位被归档的块：从 §229 标题行到 §237 指针行（含） ──
    start = None
    end = None
    for i, ln in enumerate(lines):
        if ln.startswith('## §229 '):
            start = i
        if ln.startswith('## §242 '):
            end = i
            break
    assert start is not None and end is not None, '定位失败 ⇒ 中止'
    # 块尾 = §242 标题行之前的最后一行非空行（§237 的指针行）
    j = end - 1
    while j > start and lines[j].strip() == '':
        j -= 1
    block = lines[start:j + 1]
    print('待归档块：第 %d–%d 行，%d 行，%d B'
          % (start + 1, j + 1, len(block), len('\n'.join(block).encode('utf-8'))))
    assert block[0].startswith('## §229 '), '块首不对 ⇒ 中止'
    assert '§237' in block[-1] or 'sec237' in block[-1], '块尾不对 ⇒ 中止'

    # ── 归档件 write-once：不覆写 ──
    if os.path.exists(ARCHIVE):
        print('归档件已存在 ⇒ 不覆写 ⇒ 中止')
        return 2

    # ── 备份 ──
    shutil.copy2(STATUS, BAK)
    print('备份 ⇒ %s (%d B)' % (BAK, os.path.getsize(BAK)))

    # ── 构造新内容 ──
    new_lines = lines[:start] + [NEW_POINTER.rstrip('\n')] + lines[end:]
    new = '\n'.join(new_lines)

    # ── 写前真不变量 ──
    assert len(new) < len(orig), '新内容未变短 ⇒ 中止'
    assert new.endswith('\n'), '新内容不以换行结尾 ⇒ 中止'
    # 旧章节（§229–§237 之外）逐字未变
    assert new_lines[:start] == lines[:start], '块前内容被改动 ⇒ 中止'
    assert new_lines[start + 1:] == lines[end:], '块后内容被改动 ⇒ 中止'
    # 归档块内容 == 原文块（逐字）
    assert '\n'.join(block) in orig, '归档块不是原文子串 ⇒ 中止'
    # 行数不变量：净减 (len(block) - 1) 行
    assert new.count('\n') == orig.count('\n') - (len(block) - 1), '行数增量异常 ⇒ 中止'
    print('内存复核 PASS：%d B / %d 行 ⇒ %d B / %d 行'
          % (len(orig.encode('utf-8')), orig.count('\n'),
             len(new.encode('utf-8')), new.count('\n')))
    assert len(new.encode('utf-8')) <= 40000, '压缩后仍超 40 000 B ⇒ 中止'
    assert new.count('\n') <= 300, '行数仍超 300 ⇒ 中止'

    # ── 写归档件（先写 ⇒ 再落位活文档） ──
    with io.open(ARCHIVE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(ARCHIVE_HEADER + '\n'.join(block) + '\n')
    chk_a = io.open(ARCHIVE, encoding='utf-8', newline='').read()
    assert '\n'.join(block) in chk_a, '归档件内容不符 ⇒ 中止'
    print('归档件已写 ⇒ %s (%d B)' % (ARCHIVE, os.path.getsize(ARCHIVE)))

    # ── 原子落位 ──
    tmp = STATUS + '.tmp_app253c'
    with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new)
    assert io.open(tmp, encoding='utf-8', newline='').read() == new, '临时文件不符 ⇒ 中止'
    os.replace(tmp, STATUS)
    print('已落位 ⇒ %s (%d B)' % (STATUS, os.path.getsize(STATUS)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
