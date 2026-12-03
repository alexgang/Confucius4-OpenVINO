# -*- coding: utf-8 -*-
"""§274 写后**独立**复核（另起脚本，不复用压缩脚本的内存状态）。

🔴 复核三纪律：
  ① 只改一行须对备份 diff + numstat
  ② UTF-8 字节串不可再 `.encode()` ⇒ 按文本比
  ③ 还原式反推按替换后长度定位 ⇒ 行数变会错位 ⇒ 假 FAIL
"""
from __future__ import annotations

import io
import os
import re
import sys
import hashlib

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BAK = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md.bak_sec274_compress')
COMP = os.path.join(REPO, 'status', 'app',
                    'STATUS_APP_sec268_269_detail_20261203.md')
CORR = os.path.join(REPO, 'status', 'app', 'CORRECTIONS_APP.md')

checks = []


def chk(name, ok, detail=''):
    checks.append((name, bool(ok), detail))


def main() -> int:
    cur = io.open(STATUS, 'rb').read()
    bak = io.open(BAK, 'rb').read()
    comp = io.open(COMP, 'rb').read()
    corr = io.open(CORR, 'rb').read()

    cur_t = cur.decode('utf-8')
    bak_t = bak.decode('utf-8')

    # ① 体积上限（APP-052④）
    chk('bytes_le_40000', len(cur) <= 40000, '%d B' % len(cur))
    chk('bytes_le_300_lines', cur.count(b'\n') <= 300,
        '%d lines' % cur.count(b'\n'))

    # ② last_ack 不变（无新纠偏 ⇒ 不变）
    chk('last_ack_APP-169', cur_t.count('last_ack: APP-169') == 1)

    # ③ 头部更新时间已换成实测值
    chk('header_time_updated', '更新时间: 2026-12-03 16:31:20' in cur_t)

    # ④ §274 已在
    chk('sec274_present', '## §274 待命轮续接' in cur_t)
    chk('sec274_companion_pointer',
        'status/app/STATUS_APP_sec274_20261203.md' in cur_t)

    # ⑤ §268 / §269 标题行保留 + 指针行各 1
    chk('sec268_title_kept', cur_t.count('## §268 执行 **APP-165**') == 1)
    chk('sec269_title_kept', cur_t.count('## §269 执行 **APP-166**') == 1)
    chk('sec268_pointer_1', cur_t.count(
        '> 🔴 **§268 正文整块逐字归档**') == 1)
    chk('sec269_pointer_1', cur_t.count(
        '> 🔴 **§269 正文整块逐字归档**') == 1)

    # ⑥ companion 逐字含旧正文 ⇒ 用备份里的旧正文做**逐字**比对
    def body_of(text, title_prefix, next_prefix):
        lines = text.splitlines(keepends=True)
        s = e = None
        for i, l in enumerate(lines):
            if l.startswith(title_prefix):
                s = i
                break
        for j in range(s + 1, len(lines)):
            if lines[j].startswith(next_prefix):
                e = j
                break
        return u''.join(lines[s + 1:e])

    b268 = body_of(bak_t, '## §268 ', '## §269 ')
    b269 = body_of(bak_t, '## §269 ', '## §270 ')
    comp_t = comp.decode('utf-8')
    chk('comp268_verbatim', b268 in comp_t, 'len=%d' % len(b268))
    chk('comp269_verbatim', b269 in comp_t, 'len=%d' % len(b269))
    chk('old268_body_removed_from_live', b268.strip() not in cur_t)
    chk('old269_body_removed_from_live', b269.strip() not in cur_t)

    # ⑦ 反向还原证明（**按替换后长度定位**，避免行数变错位）
    P268 = '> 🔴 **§268 正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec268_269_detail_20261203.md`'
    P269 = '> 🔴 **§269 正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec268_269_detail_20261203.md`'
    restore = cur_t
    m = re.search(r'## §274 待命轮续接.*\Z', restore, re.S)
    assert m, 'sec274 block not found'
    restore = restore[:m.start()]
    restore = restore.replace(P268 + '\n', b268, 1)
    restore = restore.replace(P269 + '\n', b269, 1)
    restore = restore.replace('更新时间: 2026-12-03 16:31:20',
                              '更新时间: 2026-12-03 13:22:50', 1)
    chk('reverse_restoration_byte_identical',
        restore.encode('utf-8') == bak, 'len restore=%d bak=%d'
        % (len(restore.encode('utf-8')), len(bak)))

    # ⑧ 行尾口径：CRLF 数不变（压缩的是纯 LF 段）
    chk('crlf_count_unchanged', cur.count(b'\r\n') == bak.count(b'\r\n'),
        '%d vs %d' % (cur.count(b'\r\n'), bak.count(b'\r\n')))
    chk('no_replacement_char', cur.count(b'\xef\xbf\xbd') == 0)

    # ⑨ 纠偏文件只读未改（本轮开工/收尾基线）
    corr_sha = hashlib.sha256(corr).hexdigest()
    chk('corrections_unchanged',
        corr_sha == '0cd7afbb95d9c74de56e8f7570d948f597df2136e8827008822535f52874d328',
        corr_sha[:16])
    chk('corrections_25_entries', corr.count(b'\n## APP-') == 24
        or len(re.findall(rb'(?m)^## APP-\d+', corr)) == 25,
        str(len(re.findall(rb'(?m)^## APP-\d+', corr))))
    chk('corrections_bytes', len(corr) == 76985, '%d B' % len(corr))

    # ⑩ 备份未被污染（备份应等于压缩前基线）
    chk('backup_is_baseline',
        hashlib.sha256(bak).hexdigest().startswith('4eaf9f11bd19aabd'),
        hashlib.sha256(bak).hexdigest()[:16])

    n_pass = sum(1 for _, p, _ in checks if p)
    n_fail = len(checks) - n_pass
    print('=== §274 写后独立复核 ===')
    for name, p, d in checks:
        print('  %s %-38s %s' % ('PASS' if p else 'FAIL', name, d))
    print('verdict: %d PASS / %d FAIL' % (n_pass, n_fail))
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
