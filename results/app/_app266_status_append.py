# -*- coding: utf-8 -*-
"""追加 `## §266` 到 `status/app/STATUS_APP.md`，并更新头部 `last_ack` / `更新时间`。

## 纪律

- **只追加**：旧章节一字不改（除头部两行）；撤回旧结论也只在新章节里写；
- 头部 `last_ack` 更新为**已执行完的最大 APP 编号**；`更新时间` 用**实测值**；
- 🔴 `STATUS_APP.md` 是**混合行尾**（CRLF 76 + bare LF 48）
  ⇒ **禁用 Edit 工具**（它会规整行尾）⇒ 本脚本在**字节层**定点改；
- 写前：备份 ＋ 唯一命中断言 ＋ 还原式复核（反推必须逐字节等于原文）；
- 写后：`os.replace` 原子落位 ＋ 独立复核（字节/行数/限额/章节数/U+FFFD）；
- 限额（APP-052④）：**≤ 40 000 B / ≤ 300 行** ⇒ 超限 ⇒ **零改动退出**。

## 用法

    python results/app/_app266_status_append.py \
        --companion status/app/STATUS_APP_sec266_detail_20261201.md \
        --title "执行 APP-161/APP-162/APP-163" \
        --summary "<一行摘要>"
"""
from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import sys
import time
from datetime import datetime

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
LIMIT_BYTES = 40000
LIMIT_LINES = 300


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--companion', required=True, help='companion 正文路径')
    ap.add_argument('--title', required=True)
    ap.add_argument('--summary', required=True)
    ap.add_argument('--last-ack', required=True)
    ap.add_argument('--json-out', default='')
    a = ap.parse_args()

    comp = os.path.abspath(a.companion)
    comp_rel = os.path.relpath(comp, REPO).replace('\\', '/')
    if not os.path.isfile(comp):
        print('companion 不存在：%s' % comp)
        return 2
    comp_bytes = os.path.getsize(comp)

    orig = io.open(STATUS, 'rb').read()
    print('STATUS 原始：bytes=%d CRLF=%d bareLF=%d'
          % (len(orig), orig.count(b'\r\n'),
             orig.count(b'\n') - orig.count(b'\r\n')))

    # ── 备份 ──────────────────────────────────────────────────────
    tag = time.strftime('%Y%m%d_%H%M%S')
    bak = STATUS + '.bak_app266_' + tag
    shutil.copy2(STATUS, bak)
    print('备份 →', bak)

    txt = orig.decode('utf-8')
    now = datetime.now().strftime('%Y-%m-%d %H:%M')

    # ── 头部两行（唯一命中）────────────────────────────────────────
    m1 = re.search(r'^last_ack: .*$', txt, re.M)
    if not m1:
        print('[ABORT] 找不到 last_ack 行 ⇒ 零改动')
        return 3
    old_ack = m1.group(0)
    new_ack = 'last_ack: ' + a.last_ack
    m2 = re.search(r'^更新时间: .*$', txt, re.M)
    if not m2:
        print('[ABORT] 找不到 更新时间 行 ⇒ 零改动')
        return 4
    old_time = m2.group(0)
    new_time = '更新时间: ' + now

    cur = txt
    for old, new in ((old_ack, new_ack), (old_time, new_time)):
        assert cur.count(old) == 1, 'header line not unique: %r' % old[:40]
        cur = cur.replace(old, new, 1)

    # ── 追加 §266（用**该文件既有**的行尾风格：末尾行尾）────────────
    tail_nl = '\r\n' if cur.endswith('\r\n') else '\n'
    body = (
        '\n'
        '## §266 ' + a.title + '（' + now + '）\n'
        '\n'
        '> 正文全文见 `' + comp_rel + '`（' + str(comp_bytes) + ' B）。\n'
        '> ' + a.summary + '\n'
    )
    body_b = body.replace('\n', tail_nl).encode('utf-8')
    cur_b = cur.encode('utf-8')
    new_b = cur_b + body_b

    # ── 写前不变量 ────────────────────────────────────────────────
    n_lines_new = new_b.count(b'\n')
    if len(new_b) > LIMIT_BYTES:
        print('[ABORT] 追加后 %d B > 限额 %d B ⇒ 零改动（需先按 APP-052④ 归档压缩）'
              % (len(new_b), LIMIT_BYTES))
        return 5
    if n_lines_new > LIMIT_LINES:
        print('[ABORT] 追加后 %d 行 > 限额 %d 行 ⇒ 零改动'
              % (n_lines_new, LIMIT_LINES))
        return 6

    # ── 还原式复核：把两处头部改动反推回去 ⇒ 必须逐字节等于原文 ──
    back = new_b.decode('utf-8')
    assert back.count(new_ack) == 1 and back.count(new_time) == 1
    back = back.replace(new_ack, old_ack, 1)
    back = back.replace(new_time, old_time, 1)
    assert back.encode('utf-8')[:len(orig)] == orig, 'restore != original'
    assert back.encode('utf-8')[len(orig):] == body_b, 'restore tail mismatch'

    # ── 原子落位 ──────────────────────────────────────────────────
    tmp = STATUS + '.tmp_app266'
    with io.open(tmp, 'wb') as f:
        f.write(new_b)
    os.replace(tmp, STATUS)
    now_b = io.open(STATUS, 'rb').read()
    assert now_b == new_b, 'write-back mismatch'

    # ── 写后复核 ──────────────────────────────────────────────────
    t = now_b.decode('utf-8')
    n_sections = len(re.findall(r'^## ', t, re.M))
    checks = [
        ('字节 ≤ 限额', len(now_b) <= LIMIT_BYTES,
         '%d / %d' % (len(now_b), LIMIT_BYTES)),
        ('行数 ≤ 限额', now_b.count(b'\n') <= LIMIT_LINES,
         '%d / %d' % (now_b.count(b'\n'), LIMIT_LINES)),
        ('U+FFFD = 0', now_b.count(b'\xef\xbf\xbd') == 0,
         str(now_b.count(b'\xef\xbf\xbd'))),
        ('章节数 +1', n_sections == len(re.findall(r'^## ', txt, re.M)) + 1,
         '%d' % n_sections),
        ('last_ack = %s' % a.last_ack, new_ack in t, ''),
        ('更新时间 = %s' % now, new_time in t, ''),
        ('§266 指针行在', comp_rel in t, ''),
        ('末尾仍有换行', now_b.endswith(b'\n'), ''),
        ('旧字节逐字未变', now_b[:len(orig)].replace(new_ack.encode('utf-8'),
                                                     old_ack.encode('utf-8'))
         .replace(new_time.encode('utf-8'), old_time.encode('utf-8')) == orig,
         ''),
    ]
    n_pass = sum(1 for _n, ok, _d in checks if ok)
    n_fail = len(checks) - n_pass
    for n, ok, d in checks:
        print('  [%s] %s %s' % ('PASS' if ok else 'FAIL', n, d))
    out = {'status': STATUS, 'backup': bak, 'companion': comp_rel,
           'companion_bytes': comp_bytes,
           'bytes_before': len(orig), 'bytes_after': len(now_b),
           'lines_before': orig.count(b'\n'), 'lines_after': now_b.count(b'\n'),
           'old_ack': old_ack, 'new_ack': new_ack,
           'old_time': old_time, 'new_time': new_time,
           'checks': [{'name': n, 'pass': ok, 'detail': d}
                      for n, ok, d in checks],
           'n_pass': n_pass, 'n_fail': n_fail}
    if a.json_out:
        with io.open(a.json_out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(out, ensure_ascii=False, indent=2))
        print('EVIDENCE', a.json_out)
    if n_fail:
        print('[FAIL] 写后复核不通过 ⇒ 请用备份还原')
        return 7
    print('OK：STATUS %d → %d B（+%d），行 %d → %d'
          % (len(orig), len(now_b), len(now_b) - len(orig),
             orig.count(b'\n'), now_b.count(b'\n')))
    return 0


if __name__ == '__main__':
    import json
    print('PID=' + str(os.getpid()), flush=True)
    sys.exit(main())
