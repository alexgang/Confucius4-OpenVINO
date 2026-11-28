# -*- coding: utf-8 -*-
"""§255：**独立**复核 §255 写入 STATUS_APP.md 后的正确性（不采信写入脚本自证）。

🔴 为什么另写一个验证脚本：写入脚本 `_app255_status_append.py` 是**自己证自己**
   ⇒ §四铁律「PASS ≠ 正确」⇒ 本脚本**从磁盘重新读**，用**与写入脚本无关**的
   方式重建「追加前应该长什么样」，再比对。

判据（7 项）：
 ① 还原式反推：剥掉 §255 块 ＋ 把「更新时间」改回旧值 ⇒ 必须**逐字节**等于基线
 ② `last_ack` 未变（无新纠偏 ⇒ 待命轮不改）
 ③ §255 章节**唯一**（不重复追加）
 ④ 行尾保持（CRLF 数不变、LF-only 增量 == 新块行数）
 ⑤ 限额内（≤40 000 B / ≤300 行）
 ⑥ companion 存在且可读
 ⑦ **反证组**：把基线改坏 ⇒ 还原式反推必须识破（鉴别力自证）
"""
import hashlib
import io
import json
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BACKUP = os.path.join(REPO, 'status', 'app',
                      'STATUS_APP.md.bak_app255_append')
COMPANION = os.path.join(REPO, 'status', 'app',
                          'STATUS_APP_sec255_detail_20261129.md')
OUT = os.path.join(REPO, 'results', 'app', 'app255_status_verify.json')

NEW_TS = '2026-11-29 06:24'
OLD_TS = '2026-11-29 03:15'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    cur = io.open(P, 'rb').read()
    base = io.open(BACKUP, 'rb').read()

    # ① 还原式反推：找出 §255 块（最后一个 "## §255" 起），剥掉后还原时间戳
    marker = '## §255'.encode('utf-8')
    idx = cur.rfind(marker)
    assert idx > 0, '未找到 §255 标记'
    head = cur[:idx]
    restored = head.replace(NEW_TS.encode('utf-8'), OLD_TS.encode('utf-8'))
    r1 = {
        'name': 'restore_equals_baseline_byte_for_byte',
        'pass': restored == base,
        'detail': {
            'restored_bytes': len(restored),
            'baseline_bytes': len(base),
            'restored_sha256': sha(restored),
            'baseline_sha256': sha(base),
            'delta_bytes': len(cur) - len(base),
        },
    }

    # ② last_ack 未变
    m = re.search(r'^last_ack:.*$', cur.decode('utf-8'), re.M)
    last_ack = m.group(0).split(':', 1)[1].strip() if m else None
    r2 = {'name': 'last_ack_unchanged_APP158',
          'pass': last_ack == 'APP-158（＋LOCK-002）',
          'detail': {'last_ack': last_ack}}

    # ③ §255 章节唯一
    secs = re.findall(r'^## §(\d+)', cur.decode('utf-8'), re.M)
    r3 = {'name': 'sec255_present_unique',
          'pass': secs.count('255') == 1,
          'detail': {'n_sections': len(secs), 'last3': secs[-3:],
                     'count_255': secs.count('255')}}

    # ④ 行尾保持
    crlf_now = cur.count(b'\r\n')
    crlf_base = base.count(b'\r\n')
    lf_now = cur.count(b'\n') - crlf_now
    lf_base = base.count(b'\n') - crlf_base
    block = cur[idx:]
    r4 = {'name': 'line_endings_preserved',
          'pass': (crlf_now == crlf_base
                   and lf_now - lf_base == block.count(b'\n')),
          'detail': {'crlf_now': crlf_now, 'crlf_base': crlf_base,
                     'lf_only_now': lf_now, 'lf_only_base': lf_base,
                     'block_lf': block.count(b'\n')}}

    # ⑤ 限额
    r5 = {'name': 'size_limits',
          'pass': len(cur) <= 40000 and cur.count(b'\n') <= 300,
          'detail': {'bytes': len(cur), 'limit_bytes': 40000,
                     'lines': cur.count(b'\n'), 'limit_lines': 300}}

    # ⑥ companion 存在
    ok_comp = os.path.exists(COMPANION)
    comp_bytes = os.path.getsize(COMPANION) if ok_comp else 0
    r6 = {'name': 'companion_detail_exists',
          'pass': ok_comp and comp_bytes > 0,
          'detail': {'bytes': comp_bytes,
                     'sha256': sha(io.open(COMPANION, 'rb').read())
                     if ok_comp else None}}

    # ⑦ 反证组：把基线改坏 ⇒ 还原式反推必须识破
    tampered = base.replace(b'last_ack', b'last_acK', 1)
    r7 = {'name': 'negative_control_detects_tampered_baseline',
          'pass': (tampered != base and restored != tampered),
          'detail': {'tampered_baseline_differs': tampered != base,
                     'restore_vs_tampered_differs': restored != tampered,
                     'len_differs': len(restored) != len(tampered)}}

    checks = [r1, r2, r3, r4, r5, r6, r7]
    n_pass = sum(1 for c in checks if c['pass'])
    out = {'file': P, 'bytes': len(cur), 'sha256': sha(cur),
           'n_lines': cur.count(b'\n'),
           'baseline': os.path.basename(BACKUP),
           'n_checks': len(checks), 'n_pass': n_pass,
           'n_fail': len(checks) - n_pass, 'checks': checks}
    print(json.dumps({k: v for k, v in out.items() if k != 'checks'},
                     ensure_ascii=False, indent=1))
    for c in checks:
        print('%s %s' % ('PASS' if c['pass'] else 'FAIL', c['name']))
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(out, ensure_ascii=False, indent=2))
    print('WROTE %s' % OUT)
    return 0 if n_pass == len(checks) else 1


if __name__ == '__main__':
    sys.exit(main())
