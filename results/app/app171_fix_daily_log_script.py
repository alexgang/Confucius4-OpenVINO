# -*- coding: utf-8 -*-
"""app171_fix_daily_log_script.py —— 修 `app171_append_daily_log.py` 的 U+FFFD 基线判据。

🔴 初版把基线 U+FFFD 数**写死成 2** ⇒ 但**daily log 的基线其实是 0**
   （那 2 个历史遗留 U+FFFD 在 **automation memory** 里，不在 daily log）⇒ 假 FAIL。
   ⇒ 判据改成「**追加后计数不变**」（基线实测取值），不写死具体数字。

⇒ 同时修掉「写死数字」这一类缺陷的通用教训。

用法：python results/app/app171_fix_daily_log_script.py
"""
from __future__ import annotations

import ast
import io
import os
import sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 'app171_append_daily_log.py')

OLD = ("    assert t0.count('\\ufffd') == 2, "
       "'基线 U+FFFD 数不对（应仍为 2 个历史遗留）'")

NEW = ("    # 🔴 基线的 U+FFFD 数**实测取值**（daily log 基线是 0；\n"
       "    #    那 2 个历史遗留 U+FFFD 在 **automation memory** 里，不在 daily log）\n"
       "    #    ⇒ 判据是「追加后计数不变」，**不写死具体数字**。\n"
       "    n_fffd_before = t0.count('\\ufffd')")

OLD2 = "    assert at.count('\\ufffd') == 2, 'U+FFFD 计数变了'"
NEW2 = ("    assert at.count('\\ufffd') == n_fffd_before, "
        "'U+FFFD 计数变了（%d -> %d）' % (n_fffd_before, at.count('\\ufffd'))")


def main() -> int:
    t = io.open(P, encoding='utf-8', newline='').read()
    if 'n_fffd_before' in t:
        print('already fixed')
        return 0
    assert t.count(OLD) == 1, 'old1 count=%d' % t.count(OLD)
    assert t.count(OLD2) == 1, 'old2 count=%d' % t.count(OLD2)
    nt = t.replace(OLD, NEW).replace(OLD2, NEW2)
    io.open(P, 'w', encoding='utf-8', newline='\n').write(nt)
    r = io.open(P, encoding='utf-8', newline='').read()
    assert 'n_fffd_before' in r
    ast.parse(r)
    print('FIX_OK (ast.parse PASS)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
