#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §263 前置：**另起脚本**复核 §052④ 归档压缩（不 import 写入脚本 ⇒ 独立取证）。

R1 还原式反推：把活文档里的两行指针换回压缩前的原正文 ⇒ **逐字节 == 旧基线**
   （旧基线取自 `.tmp_recover_app/STATUS_APP.md.bak_app160_sec261_262`，即压缩前的备份）
   ⇒ 证明「除那两行外，旧正文逐字未变」。
R2 companion 内含 §261/§262 的**标题行＋正文行**（逐字）；且正文行与旧基线逐字节相同。
R3 companion 为 write-once：内容哈希与写入脚本打印的 9c62c7fa… 一致。
R4 活文档限额：≤ 40 000 B 且 ≤ 300 行；并留出写 §263 的余量。
"""
import hashlib
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMP = os.path.join(REPO, 'status', 'app', 'STATUS_APP_sec261_262_detail_20261130.md')
BAK = os.path.join(REPO, '.tmp_recover_app', 'STATUS_APP.md.bak_app160_sec261_262')
EXP_COMP_SHA = '9c62c7faee74f976a7ef6a2fe28be342494593a71ec04b80f0c5c30f00f1ca05'
IDX_261_BODY, IDX_262_BODY = 111, 113


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    old = open(BAK, 'rb').read()
    new = open(STATUS, 'rb').read()
    comp = open(COMP, 'rb').read()
    ol, nl = old.split(b'\n'), new.split(b'\n')

    res = []

    # R1 还原式反推（按行索引等长替换 ⇒ 无 off-by-one）
    restored = list(nl)
    restored[IDX_261_BODY] = ol[IDX_261_BODY]
    restored[IDX_262_BODY] = ol[IDX_262_BODY]
    r1 = (b'\n'.join(restored) == old)
    res.append(('R1_restore_equals_old_baseline', r1,
                'restored_sha=%s old_sha=%s' % (sha(b'\n'.join(restored))[:16], sha(old)[:16])))

    # R2 companion 逐字含 §261/§262 标题＋正文
    ct = comp.decode('utf-8')
    t261 = ol[IDX_261_BODY - 1].decode('utf-8')
    t262 = ol[IDX_262_BODY - 1].decode('utf-8')
    b261 = ol[IDX_261_BODY].decode('utf-8')
    b262 = ol[IDX_262_BODY].decode('utf-8')
    r2 = all(x in ct for x in (t261, t262, b261, b262))
    res.append(('R2_companion_verbatim', r2,
                'title261=%s title262=%s body261=%s body262=%s' %
                (t261 in ct, t262 in ct, b261 in ct, b262 in ct)))

    # R3 write-once 哈希一致
    r3 = (sha(comp) == EXP_COMP_SHA)
    res.append(('R3_companion_write_once_hash', r3, sha(comp)))

    # R4 限额 + 余量
    nb, nl_n = len(new), len(nl)
    r4 = (nb <= 40000 and nl_n <= 300)
    res.append(('R4_limits', r4, 'bytes=%d/40000 lines=%d/300 headroom=%dB'
                % (nb, nl_n, 40000 - nb)))

    ok = all(r[1] for r in res)
    for n, o, d in res:
        print('  %-32s %s  %s' % (n, 'PASS' if o else 'FAIL', d))
    print('ALL =', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
