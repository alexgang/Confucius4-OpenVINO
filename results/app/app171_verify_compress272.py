# -*- coding: utf-8 -*-
"""APP-052④：**反向还原证明**（§272 归档后的逐字校验）。

## 判据
在**已写入的活文档字节**上：
  ① 定位 §272 标题行；
  ② 剥掉它下面的**指针行**（1 行）；
  ③ 把 companion 里归档的**正文块**接回原位；
  ④ 还原后必须 **== 归档前的基线**（逐字节）。

🔴 基线要选对：用**压缩前**的备份（`STATUS_APP.md.bak_before_sec272_compress`）
—— ⚠️ 那个备份**已含**本轮压缩前的状态 ⇒ 才是正确的对照。
"""
from __future__ import annotations

import hashlib
import io
import os
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMP = os.path.join(REPO, 'status', 'app', 'STATUS_APP_sec272_detail_20261206.md')
BAK = STATUS + '.bak_before_sec272_compress'


def main():
    if not os.path.isfile(BAK):
        print('🔴 找不到压缩前备份：%s' % BAK)
        return 1
    base = open(BAK, 'rb').read()
    cur = open(STATUS, 'rb').read()
    comp = io.open(COMP, encoding='utf-8').read()
    base_txt = base.decode('utf-8')

    # 从 companion 里取出**归档块**（'---\n\n' 之后到文件末）
    marker = '\n---\n\n'
    i = comp.find(marker)
    assert i >= 0, 'companion 里找不到分隔标记'
    block = comp[i + len(marker):]
    # companion 末尾多了一个换行（写文件时补的）⇒ 去掉
    if block.endswith('\n') and not base_txt.endswith('\n\n'):
        block = block[:-1]

    # 活文档：定位 §272 标题行 + 剥掉指针行
    lines = cur.decode('utf-8').split('\n')
    start = None
    for k, ln in enumerate(lines):
        if ln.startswith('## §272'):
            start = k
            break
    assert start is not None, '活文档里找不到 §272 标题行'
    ptr = lines[start + 1]
    assert '正文已整块逐字归档' in ptr, '指针行不对：%r' % ptr[:80]

    # 🔴 还原时**不能再带上标题行**：归档块 = 标题行 ＋ 正文，
    #   而标题行在压缩后**仍留在活文档里** ⇒ 还原必须用 lines[:start]（不含标题），
    #   否则标题行会被**插入两次**（上一版就是这么错的）。
    restored = '\n'.join(lines[:start] + [block] + lines[start + 2:])
    restored_b = restored.encode('utf-8')

    ok = (restored_b == base)
    print('基线(压缩前) %d B  SHA256 %s' % (len(base),
                                            hashlib.sha256(base).hexdigest()))
    print('还原后       %d B  SHA256 %s' % (len(restored_b),
                                            hashlib.sha256(restored_b).hexdigest()))
    print('指针行       %r' % ptr[:100])
    if not ok:
        # 逐字节找第一处差异（只报位置与行号，不打印会议原句）
        n = min(len(base), len(restored_b))
        d = next((k for k in range(n) if base[k] != restored_b[k]), n)
        print('🔴 字节不同：长度 %d vs %d，第一处差异在 offset %d'
              % (len(base), len(restored_b), d))
        bl = base.decode('utf-8').split('\n')
        rl = restored_b.decode('utf-8').split('\n')
        print('   基线行数 %d / 还原行数 %d' % (len(bl), len(rl)))
        for k in range(min(len(bl), len(rl))):
            if bl[k] != rl[k]:
                print('   首行差异 @%d：基线 %d B / 还原 %d B'
                      % (k + 1, len(bl[k]), len(rl[k])))
                break
        return 1
    print('REVERSE_RESTORE_BYTE_IDENTICAL OK')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
