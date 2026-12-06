# -*- coding: utf-8 -*-
"""APP-171 §2：B 类逐文件命中行盘点（**只读**）——用于决定「就地脱敏」还是「C 类不改」。

🔴 只打印：路径 / 行号 / 命中计数 / 该行是否含**功能性字符串**（会被断言引用的测试夹具）。
   **不打印会议原句**（原文用指纹代替：长度 + sha256 前 8 位）。
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import subprocess

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
SCAN = os.path.join(REPO, 'results', 'app', 'app171_final_scan.json')
OUT = os.path.join(REPO, 'results', 'app', 'app171_bclass_review.json')

TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')
N = 5
MIN_PHRASE = 8
REDACT = r'C:\Users\Trekker-PTL\shared\redact'


def tokens(text):
    out = []
    for m in TOKEN_RE.finditer(text.lower()):
        t = m.group(0)
        if CJK_RE.search(t):
            for i in range(0, max(1, len(t) - 11)):
                out.append(t[i:i + 12])
        else:
            out.append(t)
    return out


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def load_corpus():
    keys = set()
    tok = []
    for name, is_phrase in (('meeting_phrases.txt', True),
                            ('meeting_sentences.txt', False)):
        p = os.path.join(REDACT, name)
        if not os.path.isfile(p):
            continue
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if not s.strip():
                continue
            tok.extend(tokens(s))
            if is_phrase:
                lk = letters(s)
                if len(lk) >= MIN_PHRASE:
                    keys.add(lk)
    sh = set(' '.join(tok[i:i + N]) for i in range(len(tok) - N + 1))
    return keys, sh


def fp(s):
    b = s.encode('utf-8')
    return {'len': len(b), 'sha8': hashlib.sha256(b).hexdigest()[:8]}


def line_hits(line, keys, corp_sh):
    ts = tokens(line)
    n_sh = 0
    if len(ts) >= N:
        s = set(' '.join(ts[i:i + N]) for i in range(len(ts) - N + 1))
        n_sh = len(s & corp_sh)
    vl = letters(line)
    n_ph = 1 if any(k in vl for k in keys) else 0
    return n_sh, n_ph


# 🔴 命中行是否**含功能性字符串**：该行里有一个被引号包裹、且长度 >= 12 的 ASCII 片段
FUNC_RE = re.compile(r'"([^"\\]{12,})"')


def main():
    keys, corp_sh = load_corpus()
    scan = json.load(io.open(SCAN, encoding='utf-8'))
    rows = [r for r in scan['rows'] if r['category'] == 'B']
    doc = {'suite': 'APP-171 s2 B-class per-line inventory',
           'n': N, 'files': []}
    for r in rows:
        p = os.path.join(REPO, r['path'].replace('/', os.sep))
        if not os.path.isfile(p):
            continue
        text = io.open(p, encoding='utf-8', errors='replace').read()
        hits = []
        for i, ln in enumerate(text.split('\n'), 1):
            n_sh, n_ph = line_hits(ln, keys, corp_sh)
            if not (n_sh or n_ph):
                continue
            funcs = [fp(m) for m in FUNC_RE.findall(ln)]
            hits.append({'line': i, 'line_len': len(ln.encode('utf-8')),
                         'n_shingles': n_sh, 'n_phrase': n_ph,
                         'n_func_strings': len(funcs),
                         'func_fps': funcs[:3],
                         'is_comment': ln.lstrip().startswith('#'),
                         'is_docstring_ish': ln.lstrip().startswith(('"', "'"))
                         and ln.rstrip().endswith(('"', "'")),
                         })
        doc['files'].append({'path': r['path'], 'n_bytes': len(text.encode('utf-8')),
                             'n_hit_lines': len(hits), 'hits': hits})
        print('%-58s hit_lines=%d' % (r['path'], len(hits)))
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
