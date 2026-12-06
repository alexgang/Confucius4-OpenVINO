#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**与 reviewer 的 54 路径命中对账**（只读）。

reviewer 12-02 实查：「当前 main 里有 54 个路径命中，其中 12 个路径命中 ≥20 个片段」。

本脚本在**不同词表 × 不同版本**上跑同一套扫描口径，看哪个组合能复现
reviewer 的 54 / 12 ⇒ 从而解释本轮实测（22 路径 / 7 个 ≥20）的差异来源。

🔴 只读：只 `git show` blob，不改工作树 / index。
🔴 只输出计数与路径，**不打印会议原句**。
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
WORDLISTS = [
    r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt',           # 现役（APP-170 §2 补了中文译文）
    r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt.app170.bak',  # APP-170 补译文之前
    r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt.app165.bak',  # 12-02 APP-164 词表
]
REVS = ['56d71d0b', 'HEAD']   # 56d71d0b = 12-02 APP-164 改写**前**的 main

TEXT_EXT = ('.txt', '.json', '.jsonl', '.md', '.tsv', '.csv', '.log', '.patch',
            '.diff', '.err', '.py', '.sh', '.ps1', '.html', '.out', '.yaml',
            '.yml', '.cfg', '.ini', '.toml', '.xml', '.rst')
BINARY_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.wav', '.zip', '.pyc', '.pdf',
              '.ico', '.woff', '.woff2', '.ttf', '.onnx', '.bin', '.mp4',
              '.ogg', '.mp3', '.flac', '.pdb')


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def keys_of(path, minlen=8):
    ks = set()
    for ln in io.open(path, encoding='utf-8', errors='replace'):
        k = ln.strip('\r\n')
        if not k.strip():
            continue
        lk = letters(k)
        if len(lk) >= minlen:
            ks.add(lk)
    return sorted(ks, key=len, reverse=True)


def json_strings(obj, out):
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for x in obj:
            json_strings(x, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            json_strings(v, out)


def residual_of(text, keys):
    try:
        obj = json.loads(text)
        vals = []
        json_strings(obj, vals)
        scope = vals
    except Exception:
        scope = text.split('\n')
    n = 0
    for v in scope:
        vl = letters(v)
        for k in keys:
            if k in vl:
                n += 1
    return n


def scan(rev, keys):
    files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', rev],
                           cwd=REPO, capture_output=True).stdout \
        .decode('utf-8', 'replace').splitlines()
    hits = []
    for p in files:
        if not p.strip():
            continue
        ext = os.path.splitext(p)[1].lower()
        if ext in BINARY_EXT:
            continue
        b = subprocess.run(['git', 'show', rev + ':' + p], cwd=REPO,
                           capture_output=True).stdout
        if not b or b'\0' in b[:8192]:
            continue
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            continue
        n = residual_of(t, keys)
        if n > 0:
            hits.append({'path': p, 'hits': n})
    hits.sort(key=lambda x: (-x['hits'], x['path']))
    return hits


def main():
    out = {'suite': 'APP-171 s1 reconcile with reviewer 54-path figure',
           'reviewer_figure': {'n_hit_paths': 54, 'n_hit_paths_ge20': 12,
                               'reviewed_at': '2026-12-02'},
           'runs': []}
    for wl in WORDLISTS:
        if not os.path.isfile(wl):
            out['runs'].append({'wordlist': wl, 'error': 'missing'})
            continue
        keys = keys_of(wl)
        for rev in REVS:
            hits = scan(rev, keys)
            ge20 = sum(1 for h in hits if h['hits'] >= 20)
            r = {'wordlist': wl, 'wordlist_basename': os.path.basename(wl),
                 'n_keys': len(keys), 'rev': rev,
                 'n_hit_paths': len(hits), 'n_hit_paths_ge20': ge20,
                 'total_hits': sum(h['hits'] for h in hits),
                 'hits': hits[:80]}
            out['runs'].append(r)
            print('%-34s %-10s nkeys=%-5d paths=%-4d ge20=%-3d total=%d'
                  % (os.path.basename(wl), rev, len(keys), len(hits), ge20,
                     r['total_hits']), flush=True)
    op = os.path.join(REPO, 'results', 'app', 'app171_reconcile.json')
    with io.open(op, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=2))
    print('out: %s' % op)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
