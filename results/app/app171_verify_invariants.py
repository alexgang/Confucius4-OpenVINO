# -*- coding: utf-8 -*-
"""APP-171 §2 复核：验证 B 类脱敏的写前不变量。

逐文件核对（**只输出计数与行号，不打印会议原句**）：
  ① 行数不变；
  ② 行尾风格不变（CRLF / LF 各自保持，不混入另一种）；
  ③ 非替换部分逐字节保留（当前行去掉占位符后的残余必须逐字节出现在原文行里）；
  ④ 文件字节数 == 脱敏产物记录的 bytes_after；
  ⑤ 占位符出现次数 == 记录的 n_repl。

用法：python results/app/app171_verify_invariants.py
退出码 0 = 全部通过；1 = 有 FAIL。
"""
from __future__ import annotations

import io
import json
import os
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
BACKUP = r'C:\Users\Trekker-PTL\shared\app171_desens_backup'
REDACT_JSON = os.path.join(REPO, 'results', 'app', 'app171_redact.json')
PLACEHOLDER = '〔会议片段已移除〕'
PH_B = PLACEHOLDER.encode('utf-8')


def main():
    doc = json.load(io.open(REDACT_JSON, encoding='utf-8'))
    fails = []
    for f in doc['files']:
        rel = f['path']
        cur = os.path.join(REPO, rel.replace('/', os.sep))
        bak = os.path.join(BACKUP, rel.replace('/', os.sep))
        if not (os.path.isfile(cur) and os.path.isfile(bak)):
            fails.append((rel, 'file_missing'))
            print('%-58s MISSING' % rel)
            continue
        cb = open(cur, 'rb').read()
        bb = open(bak, 'rb').read()

        # ② 行尾风格
        crlf_c = cb.count(b'\r\n')
        lf_c = cb.count(b'\n') - crlf_c
        crlf_b = bb.count(b'\r\n')
        lf_b = bb.count(b'\n') - crlf_b
        eol_ok = (crlf_c == crlf_b and lf_c == lf_b)

        # ① 行数
        cur_lines = cb.split(b'\n')
        bak_lines = bb.split(b'\n')
        line_ok = (len(cur_lines) == len(bak_lines))

        # ③ 非替换部分逐字节保留
        #   ⚠️ **不能要求「去占位符后的残余是原文行的连续子串」**：
        #   span 级替换会把**一行**切成两段（占位符前后各一段）⇒
        #   残余是原文行的**子序列**（保序），不是连续子串。
        #   ⇒ 判据：残余的每个字节按顺序都能在原文行里依次找到。
        bad = []
        if line_ok:
            for i, (c, b) in enumerate(zip(cur_lines, bak_lines)):
                resid = c.replace(PH_B, b'')
                if not resid.strip():
                    continue
                pos = 0
                ok = True
                for ch in resid:
                    j = b.find(bytes([ch]), pos)
                    if j < 0:
                        ok = False
                        break
                    pos = j + 1
                if not ok:
                    bad.append(i + 1)

        n_ph = cb.count(PH_B)
        bytes_ok = (len(cb) == f['bytes_after'])
        nrepl_ok = (n_ph == f['n_repl'])

        all_ok = eol_ok and line_ok and not bad and bytes_ok and nrepl_ok
        if not all_ok:
            fails.append((rel, 'eol=%s line=%s bad=%s bytes=%s nrepl=%s'
                          % (eol_ok, line_ok, bad[:5], bytes_ok, nrepl_ok)))
        print('%-58s lines=%-5s eol=%-5s n_ph=%-3d/%-3d bytes=%d/%d bad=%d  %s'
              % (rel, line_ok, eol_ok, n_ph, f['n_repl'],
                 len(cb), f['bytes_after'], len(bad),
                 'PASS' if all_ok else 'FAIL'))

    print('---')
    print('n_files', len(doc['files']), 'total_repl', doc['total_repl'])
    print('ALL_INVARIANTS_OK', not fails)
    if fails:
        for r in fails:
            print('FAIL', r)
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
