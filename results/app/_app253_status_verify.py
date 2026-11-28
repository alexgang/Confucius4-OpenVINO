# -*- coding: utf-8 -*-
"""§253：**写后独立复核**（另起脚本，不复用写入脚本的内存态）。

核验 6 条：
  ① 限额：≤40 000 B 且 ≤300 行；
  ② **旧正文逐字未变**：把「备份 → 现文件」之间的差异限定在
     ①「更新时间」那一行 ②被归档的 §229–§237 块 ③ 新增的 §253 块
     ⇒ 其余字节必须**逐字相同**；
  ③ 归档件里 §229–§237 的 21 行**逐字**等于备份里的那 21 行；
  ④ §253 章节存在且 `last_ack` 仍是 **APP-158**；
  ⑤ `CORRECTIONS_APP.md` **零改动**（指纹 vs 开工基线）；
  ⑥ §253 正文 companion 存在且非空。
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BAK = os.path.join(REPO, 'status', 'app',
                   'STATUS_APP.md.bak_app253_compress')
# 🔴 真正的「旧正文」基线＝**追加 §253 之前**那一份（38 529 B）
BAK_ORIG = os.path.join(REPO, 'status', 'app',
                        'STATUS_APP.md.bak_app253_append')
ARCHIVE = os.path.join(REPO, 'status', 'archive',
                        'status_archive_placeholder.md')
ARCHIVE = os.path.join(REPO, 'status', 'archive',
                        'STATUS_APP_sec229_237_block_20261129.md')
NEW_POINTER_HEAD = '> 🔴 **§229–§237（本批 9 节）的标题行＋指针行已整块逐字归档**'
DETAIL = os.path.join(REPO, 'status', 'app',
                       'STATUS_APP_sec253_detail_20261129.md')
CORR = os.path.join(REPO, 'status', 'app', 'CORRECTIONS_APP.md')

# 开工基线（§253 开工时实测）
CORR_BASELINE = {
    'bytes': 46642,
    'sha256': 'cc1067b7c4908e1583d7b6537f4f1c6e01b8a3831f1996f7272c0682f517ebae',
    'n_entries': 15,
}
LIMIT_BYTES = 40000
LIMIT_LINES = 300


def sha(p: str) -> str:
    return hashlib.sha256(io.open(p, 'rb').read()).hexdigest()


def main() -> int:
    cur = io.open(STATUS, encoding='utf-8', newline='').read()
    bak = io.open(BAK, encoding='utf-8', newline='').read()
    checks = []

    # ① 限额
    nb, nl = len(cur.encode('utf-8')), cur.count('\n')
    checks.append(('limit_bytes', nb <= LIMIT_BYTES,
                   '%d B (limit %d)' % (nb, LIMIT_BYTES)))
    checks.append(('limit_lines', nl <= LIMIT_LINES,
                   '%d 行 (limit %d)' % (nl, LIMIT_LINES)))

    # ② 旧正文逐字未变。
    #    🔴 基线要选对：`.bak_app253_compress` 是**压缩前**的状态，**它已经含 §253**
    #    ⇒ 不能拿它当「旧正文」基线。真正的「旧正文」基线是
    #    `.bak_app253_append`（追加 §253 **之前**的 38 529 B 那份）。
    #    核验方式：现文件 ＝ 基线 ＋（§229–§237 块换指针行）＋（追加 §253 块）
    #    ⇒ 把这两处**反向还原**后，必须与基线**逐字相同**。
    orig = io.open(BAK_ORIG, encoding='utf-8', newline='').read()
    stripped = cur
    m = re.search(r'(?m)^## §253 ', stripped)
    assert m is not None, '找不到 §253 章节 ⇒ FAIL'
    stripped = stripped[:m.start()]          # 剥掉 §253 块及其后内容
    # 把新指针行反向还原成原来的 §229–§237 块
    bl_o = orig.split('\n')
    s_o = next(i for i, l in enumerate(bl_o) if l.startswith('## §229 '))
    e_o = next(i for i, l in enumerate(bl_o) if l.startswith('## §242 '))
    j_o = e_o - 1
    while j_o > s_o and bl_o[j_o].strip() == '':
        j_o -= 1
    block_o = '\n'.join(bl_o[s_o:j_o + 1])
    m_ptr = re.search(
        r'(?m)^> 🔴 \*\*§229–§237（本批 9 节）的标题行＋指针行已整块逐字归档\*\*.*$',
        stripped)
    assert m_ptr is not None, '找不到新指针行 ⇒ FAIL'
    stripped = (stripped[:m_ptr.start()] + block_o
                + stripped[m_ptr.end():])
    # 还原「更新时间」
    stripped = re.sub(r'(?m)^更新时间: .*$',
                      re.search(r'(?m)^更新时间: .*$', orig).group(0),
                      stripped, count=1)
    checks.append(('old_body_verbatim', stripped == orig,
                   '反向还原（§253 块＋§229–§237 指针行→原块）＋还原时间戳后 '
                   '== 追加前基线：%s' % (stripped == orig)))

    # ③ 归档件逐字
    arc = io.open(ARCHIVE, encoding='utf-8', newline='').read()
    bl = bak.split('\n')
    s = next(i for i, l in enumerate(bl) if l.startswith('## §229 '))
    e = next(i for i, l in enumerate(bl) if l.startswith('## §242 '))
    j = e - 1
    while j > s and bl[j].strip() == '':
        j -= 1
    block = '\n'.join(bl[s:j + 1])
    checks.append(('archive_verbatim', block in arc,
                   '归档件逐字含备份里的 %d 行 ⇒ %s' % (j + 1 - s, block in arc)))
    checks.append(('archive_write_once_size',
                   os.path.getsize(ARCHIVE) > len(block),
                   '归档件 %d B > 块 %d B（含头）'
                   % (os.path.getsize(ARCHIVE), len(block.encode()))))

    # ④ §253 存在 + last_ack 不变
    checks.append(('sec253_present', '## §253 ' in cur, '§253 标题行存在'))
    checks.append(('last_ack_unchanged', 'last_ack: APP-158' in cur,
                   'last_ack 仍为 APP-158（无新纠偏 ⇒ 不改）'))
    checks.append(('sec253_detail_ref',
                   'STATUS_APP_sec253_detail_20261129.md' in cur,
                   '§253 指针行指向 companion'))

    # ⑤ CORRECTIONS 零改动
    cb = os.path.getsize(CORR)
    cs = sha(CORR)
    n = sum(1 for l in io.open(CORR, encoding='utf-8', newline='')
            if l.startswith('## APP-'))
    checks.append(('corrections_zero_change',
                   cb == CORR_BASELINE['bytes']
                   and cs == CORR_BASELINE['sha256']
                   and n == CORR_BASELINE['n_entries'],
                   '%d B / %s / %d 条' % (cb, cs[:16], n)))

    # ⑥ companion 非空
    checks.append(('sec253_detail_nonempty',
                   os.path.isfile(DETAIL) and os.path.getsize(DETAIL) > 2000,
                   '%d B' % (os.path.getsize(DETAIL)
                             if os.path.isfile(DETAIL) else 0)))

    ok = all(c[1] for c in checks)
    print('=== §253 写后独立复核 ===')
    for name, passed, detail in checks:
        print('  [%s] %-24s %s' % ('PASS' if passed else 'FAIL', name, detail))
    print('结论：%s' % ('PASS' if ok else 'FAIL'))
    io.open(os.path.join(REPO, 'results', 'app',
                         'app253_status_verify.json'), 'w',
            encoding='utf-8', newline='\n').write(
        json.dumps({'checks': [{'name': n, 'pass': bool(p), 'detail': d}
                               for n, p, d in checks],
                    'verdict': 'PASS' if ok else 'FAIL'},
                   ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
