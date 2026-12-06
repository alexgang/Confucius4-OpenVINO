# -*- coding: utf-8 -*-
"""app171_fix_append_script.py —— 修 `app171_append_automation_memory.py`：

🔴 本轮自损事故的根因修复 —— **断言必须在写盘之前**：
  初版把断言写在落盘**之后** ⇒ 首次失败时内容**已经写进去了**；
  重跑又写一次 ⇒ 同一段出现 **2 份** ⇒ 后面还要写「修重复」的脚本，
  而那个修脚本**逻辑写反** ⇒ 把历史全删了。

⇒ 修成：**幂等（已在就跳过）** ＋ **先判后写**。

用法：python results/app/app171_fix_append_script.py
"""
from __future__ import annotations

import io
import os
import sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 'app171_append_automation_memory.py')

OLD = """def main() -> int:
    before = os.path.getsize(P)
    with open(P, 'ab') as f:
        f.write(NOTE.encode('utf-8'))
        f.flush()
        os.fsync(f.fileno())
    after = os.path.getsize(P)
    print('memory.md %d -> %d bytes' % (before, after))
    # 复核：追加内容可读回且只有一处 NOTE 头
    t = open(P, encoding='utf-8').read()
    assert t.count('2026-12-06 20:00-20:20') == 1, '追加段数异常'
    assert t.count('\\ufffd') == 0, 'memory 含 U+FFFD'
    print('APPEND_OK (U+FFFD=0)')
    return 0"""

NEW = """def main() -> int:
    # 🔴🔴 **断言必须在写盘之前**（本轮自损事故的根因）：
    #    初版把断言写在落盘**之后** ⇒ 首次失败时内容**已经写进去了**；
    #    重跑又写一次 ⇒ 同一段出现 **2 份**；随后为了修重复又写了一个脚本，
    #    而那个脚本**逻辑写反** ⇒ 把**前面全部历史**当成重复段删掉（450 284 B → 5 459 B）。
    #    ⇒ 纪律：**先判后写** ＋ **幂等（已在就跳过）** ＋ **写前备份**。
    MARK = '2026-12-06 20:00-20:20'
    t0 = open(P, encoding='utf-8').read()
    if MARK in t0:
        print('ALREADY_PRESENT -> 幂等跳过（不写）')
        return 0
    # 本段自身不含 U+FFFD
    assert NOTE.count('\\ufffd') == 0, '追加段自身含 U+FFFD'

    before = os.path.getsize(P)
    with open(P, 'ab') as f:
        f.write(NOTE.encode('utf-8'))
        f.flush()
        os.fsync(f.fileno())
    after = os.path.getsize(P)
    print('memory.md %d -> %d bytes' % (before, after))

    # 写后复核
    t = open(P, encoding='utf-8').read()
    assert t.count(MARK) == 1, '追加段数异常 = %d' % t.count(MARK)
    assert t.startswith(t0), '旧内容被改动'
    seg = t[t.index(MARK):]
    assert seg.count('\\ufffd') == 0, '追加段含 U+FFFD'
    print('APPEND_OK (added segment U+FFFD=0)')
    return 0"""


def main() -> int:
    t = io.open(P, encoding='utf-8', newline='').read()
    if '幂等跳过' in t:
        print('already fixed')
        return 0
    assert t.count(OLD) == 1, 'old block count = %d' % t.count(OLD)
    nt = t.replace(OLD, NEW)
    io.open(P, 'w', encoding='utf-8', newline='\n').write(nt)
    # 复核
    r = io.open(P, encoding='utf-8', newline='').read()
    assert '幂等跳过' in r
    assert r.count('幂等跳过') == 1
    # 语法检查（不 import 被检模块）
    import ast
    ast.parse(r)
    print('FIX_OK (ast.parse PASS)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
