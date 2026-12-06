# -*- coding: utf-8 -*-
"""APP-171 §1：找出能**同时**复现 reviewer 的「54 路径 / 12 个 ≥20」的口径组合。

reviewer 12-02 实查：**54 个路径命中，其中 12 个路径命中 ≥20 个片段**。
本脚本在 (词表 × n-gram 阶数 × 计数单位 × 扫描范围) 的网格上穷举，
打印**同时**满足 hit_paths==54 且 ge20==12 的组合；若无解则打印最接近的。

🔴 只输出计数，不打印会议原句。
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
REDACT = r'C:\Users\Trekker-PTL\shared\redact'
OUT = os.path.join(REPO, 'results', 'app', 'app171_matrix.json')

TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')
TARGET_HIT = 54
TARGET_GE20 = 12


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


def corpus_tokens(name):
    p = os.path.join(REDACT, name)
    out = []
    if not os.path.isfile(p):
        return out
    for ln in io.open(p, encoding='utf-8', errors='replace'):
        s = ln.strip('\r\n')
        if s.strip():
            out.append(tokens(s))
    return out


def build_grams(lines, n):
    g = set()
    for toks in lines:
        L = len(toks)
        for i in range(L - n + 1):
            g.add(' '.join(toks[i:i + n]))
    return g


def head_texts():
    out = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                         cwd=REPO, capture_output=True, text=True).stdout.split('\n')
    texts = {}
    for f in [x for x in out if x.strip()]:
        b = subprocess.run(['git', 'show', 'HEAD:' + f], cwd=REPO,
                           capture_output=True).stdout
        if b'\0' in b[:8192]:
            continue
        try:
            texts[f] = b.decode('utf-8')
        except UnicodeDecodeError:
            pass
    return texts


def count(text, grams, unit):
    if unit == 'distinct_file':
        t = tokens(text)
        g = set(' '.join(t[i:i + len(next(iter(grams))) - 1])
                for i in range(max(0, len(t) - (len(next(iter(grams))) - 1) + 1)))
        return len(g & grams)
    if unit == 'occ_file':
        t = tokens(text)
        n = len(next(iter(grams))) - 1
        return sum(1 for i in range(len(t) - n + 1)
                   if ' '.join(t[i:i + n]) in grams)
    if unit == 'distinct_line':
        n = 0
        for ln in text.split('\n'):
            t = tokens(ln)
            if len(t) < (len(next(iter(grams))) - 1):
                continue
            g = set(' '.join(t[i:i + len(next(iter(grams))) - 1])
                    for i in range(len(t) - (len(next(iter(grams))) - 1) + 1))
            n += len(g & grams)
        return n
    if unit == 'occ_line':
        n = 0
        for ln in text.split('\n'):
            t = tokens(ln)
            if len(t) < (len(next(iter(grams))) - 1):
                continue
            n += sum(1 for i in range(len(t) - (len(next(iter(grams))) - 1) + 1)
                     if ' '.join(t[i:i + len(next(iter(grams))) - 1]) in grams)
        return n
    raise ValueError(unit)


def main():
    texts = head_texts()
    print('n_head_texts', len(texts))
    corpora = {
        'phrases': corpus_tokens('meeting_phrases.txt'),
        'sentences': corpus_tokens('meeting_sentences.txt'),
    }
    corpora['union'] = corpora['phrases'] + corpora['sentences']
    results = []
    for cname, lines in corpora.items():
        for n in (4, 5, 6, 7, 8):
            grams = build_grams(lines, n)
            if not grams:
                continue
            for unit in ('distinct_file', 'occ_file', 'distinct_line', 'occ_line'):
                hits = []
                for f, t in texts.items():
                    c = count(t, grams, unit)
                    if c:
                        hits.append((c, f))
                ge20 = [f for c, f in hits if c >= 20]
                rec = {'corpus': cname, 'n': n, 'unit': unit,
                       'n_hit_paths': len(hits), 'n_ge20': len(ge20)}
                results.append(rec)
                flag = ''
                if len(hits) == TARGET_HIT and len(ge20) == TARGET_GE20:
                    flag = '  <<<< EXACT MATCH'
                elif abs(len(hits) - TARGET_HIT) <= 3 and len(ge20) == TARGET_GE20:
                    flag = '  << near'
                print('corpus=%-10s n=%d unit=%-13s hit_paths=%-4d ge20=%-3d%s'
                      % (cname, n, unit, len(hits), len(ge20), flag))
    doc = {'suite': 'APP-171 s1 reconciliation matrix',
           'target_hit_paths': TARGET_HIT, 'target_ge20': TARGET_GE20,
           'results': results}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
