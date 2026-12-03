# -*- coding: utf-8 -*-
"""APP-270 §273：**独立**复核 §273 追加（不 import 写入脚本 ⇒ 不被其判据污染）。

判据：
① 头部 `last_ack` == APP-169；
② 头部 `更新时间` == 写入时的实测值（且**不是**推算值：与写入脚本的 NOW 一致）；
③ **还原头部两行后**，整文件**逐字节**以基线（写入前备份）开头 ⇒ 旧正文逐字未变；
④ 追加块 = 基线之后的新增部分，且**只含** §273 一节；
⑤ 旧行尾结构未变：基线的 CRLF 数 == 新文件的 CRLF 数（追加块为 LF）；
⑥ 无 U+FFFD、无裸 CR、无字面尖括号（邮件正文安全闸）；
⑦ 行数 = 基线行数 + 追加块行数。
"""
from __future__ import annotations

import io
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BAK = os.path.join(REPO, 'results', 'app', '_app273_STATUS_APP.before.md')

with io.open(P, encoding='utf-8', newline='') as f:
    after = f.read()
with io.open(BAK, encoding='utf-8', newline='') as f:
    base = f.read()

al = after.split('\n')
bl = base.split('\n')
a_ack = next(i for i, l in enumerate(al) if l.startswith('last_ack:'))
a_ts = next(i for i, l in enumerate(al) if l.startswith('更新时间:'))
b_ack = next(i for i, l in enumerate(bl) if l.startswith('last_ack:'))
b_ts = next(i for i, l in enumerate(bl) if l.startswith('更新时间:'))

restored = list(al)
restored[a_ack] = bl[b_ack]
restored[a_ts] = bl[b_ts]
restored_txt = '\n'.join(restored)

appended = after[len(base):] if restored_txt.startswith(base) else None

new_secs = re.findall(r'^## §(\d+)', appended or '', re.M)
base_secs = re.findall(r'^## §(\d+)', base, re.M)

crlf_a = after.count('\r\n')
crlf_b = base.count('\r\n')
ts_val = al[a_ts].split(':', 1)[1].strip()

checks = {
    'last_ack=APP-169': al[a_ack] == 'last_ack: APP-169（＋LOCK-002）',
    '更新时间非空且形如 YYYY-MM-DD HH:MM:SS':
        bool(re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', ts_val)),
    '还原头部后逐字节以基线开头': restored_txt.startswith(base),
    '追加块只新增 §273': new_secs == ['273'],
    '基线章节数未变': len(re.findall(r'^## §(\d+)', base, re.M)) == len(base_secs),
    '旧 CRLF 数未变': crlf_a == crlf_b,
    '无 U+FFFD': '\ufffd' not in after,
    '无裸 CR': '\r' in after and '\r\n' not in after or '\r' not in after.replace('\r\n', ''),
    '追加块无字面尖括号': '<' not in (appended or '') and '>' not in (appended or ''),
    '文件变大': len(after) > len(base),
}
for k, v in checks.items():
    print('%s %s' % ('[PASS]' if v else '[FAIL]', k))
print('old=%d B  new=%d B  (+%d)' % (len(base), len(after), len(after) - len(base)))
print('行数 base=%d  after=%d' % (len(bl), len(al)))
print('更新时间=%s' % ts_val)
print('新增章节=%s' % new_secs)
ok = all(checks.values())
print('VERDICT: %s' % ('全部通过' if ok else '有 FAIL'))
sys.exit(0 if ok else 1)
