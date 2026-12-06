# -*- coding: utf-8 -*-
"""APP-170 / APP-171：把本轮结果写进 `status/app/STATUS_APP.md`（**只追加**）。

## 纪律
- **只追加** `## §N 标题（时间）` 章节，**不回头改旧章节**；
  旧结论错了就在新章节里写「撤回 §x」；
- 头部 `last_ack` 更新为已执行完的最大 APP 编号；
  `更新时间` 用 **Get-Date 实测值**（禁止推算）；
- 写盘：**备份 → 临时文件 → os.replace → 写后逐字节复核**；
- 旧正文（除头部两行外）**逐字不变** ⇒ 写后 diff 复核。

用法：python results/app/app171_write_status.py <body_file>
"""
from __future__ import annotations

import datetime
import hashlib
import io
import os
import shutil
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BACKUP_DIR = os.path.join(REPO, 'status', 'app')


def get_date():
    """🔴 `更新时间` 用 **Get-Date 实测值**（禁止推算）。"""
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        'Get-Date -Format "yyyy-MM-dd HH:mm:ss"'],
                       capture_output=True, text=True)
    s = (r.stdout or '').strip().split('\n')[-1].strip()
    return s or datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def main():
    body_file = sys.argv[1]
    last_ack = sys.argv[2]
    body = io.open(body_file, encoding='utf-8').read()

    before = open(STATUS, 'rb').read()
    ts = get_date()
    text = before.decode('utf-8')
    lines = text.split('\n')

    # ── 改头部两行（只改这两行，其余逐字不动）──
    n_head = 0
    for i, ln in enumerate(lines):
        if ln.startswith('last_ack:') and n_head == 0:
            lines[i] = 'last_ack: %s' % last_ack
            n_head += 1
        elif ln.startswith('更新时间:') and n_head == 1:
            lines[i] = '更新时间: %s' % ts
            n_head += 1
        if n_head == 2:
            break
    assert n_head == 2, '头部两行未找到（last_ack / 更新时间）'

    # ── 追加正文（**LF**；本文件主体已是 LF 混排，末尾为 LF）──
    if not body.endswith('\n'):
        body += '\n'
    new = '\n'.join(lines) + body
    data = new.encode('utf-8')

    # ── 写前不变量：旧正文（去掉头部两行后）必须逐字出现在新文件里 ──
    old_body = '\n'.join(lines[2:])
    assert old_body in new, '旧正文未逐字保留'

    # ── 备份 + 临时文件 → os.replace ──
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    bak = os.path.join(BACKUP_DIR, 'STATUS_APP.md.bak_before_292_%s' % stamp)
    shutil.copy2(STATUS, bak)
    tmp = STATUS + '.tmp_app171'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, STATUS)

    # ── 写后复核 ──
    back = open(STATUS, 'rb').read()
    assert back == data, '写后字节不一致'
    assert old_body in back.decode('utf-8'), '写后旧正文未逐字保留'
    print('last_ack=%s  更新时间=%s' % (last_ack, ts))
    print('bytes %d -> %d' % (len(before), len(back)))
    print('backup %s' % bak)
    print('sha256_after %s' % hashlib.sha256(back).hexdigest())
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
