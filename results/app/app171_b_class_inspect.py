#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**B 类文件的命中明细**（判断是真片段还是误报）。

🔴 RULES §0：**不打印会议原句** ⇒ 只打印：
  · 命中键的 **长度** 与 **首 4 字符 / 末 4 字符**（不足以还原原句的指纹）
  · 命中所在的 **行号**
  · 该行的**字符数**
⇒ 足以让 reviewer 判断「命中落在代码/文档的哪一行」，又不泄露原句。
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
PHRASE_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'
OUT = os.path.join(REPO, 'results', 'app', 'app171_b_class_detail.json')

B_FILES = [
    'status/STATUS_ARCHIVE_2026-10.md',
    'c046_loop_guard.py',
    'status/status_history.md',
    'status/CORRECTIONS.md',
    'README.md',
]
MIN_LEN = 8


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def load_keys():
    ks = set()
    for ln in io.open(PHRASE_FILE, encoding='utf-8', errors='replace'):
        k = ln.strip('\r\n')
        if not k.strip():
            continue
        lk = letters(k)
        if len(lk) >= MIN_LEN:
            ks.add(lk)
    return sorted(ks, key=len, reverse=True)


def fingerprint(k):
    """键的指纹：长度 + 首 4 + 末 4（**不还原原句**）。"""
    return {'len': len(k), 'head': k[:4], 'tail': k[-4:]}


def main():
    keys = load_keys()
    doc = {'suite': 'APP-171 s1: B-class hit detail (no raw sentences)',
           'n_keys': len(keys), 'files': {}}
    for p in B_FILES:
        b = subprocess.run(['git', 'show', 'HEAD:' + p], cwd=REPO,
                           capture_output=True).stdout
        if not b:
            print('MISS %s' % p)
            continue
        t = b.decode('utf-8', 'replace')
        hits = []
        for i, line in enumerate(t.split('\n'), 1):
            vl = letters(line)
            for k in keys:
                if k in vl:
                    hits.append({'line': i, 'line_len': len(line),
                                 'key': fingerprint(k),
                                 'n_occurrences': vl.count(k)})
        # 同一行可能被多个键命中 ⇒ 按 (line, len, head, tail) 去重
        seen = set()
        uniq = []
        for h in hits:
            sig = (h['line'], h['key']['len'], h['key']['head'], h['key']['tail'])
            if sig in seen:
                continue
            seen.add(sig)
            uniq.append(h)
        doc['files'][p] = {'n_bytes': len(b), 'n_lines': len(t.split('\n')),
                           'n_hits': len(uniq), 'hits': uniq}
        print('%-34s bytes=%-8d lines=%-6d hits=%d'
              % (p, len(b), len(t.split('\n')), len(uniq)))
        for h in uniq[:12]:
            print('     line %-6d len=%-6d key(len=%d, %s…%s) occ=%d'
                  % (h['line'], h['line_len'], h['key']['len'], h['key']['head'],
                     h['key']['tail'], h['n_occurrences']))
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
