# -*- coding: utf-8 -*-
"""APP-171 §1：reviewer 54 路径 / 12 个 >=20 与本线程扫描 22 路径 / 7 个 >=20 的差异定位。

只做只读探测：多口径 x 多词表 x 多树，逐一打印命中路径数与 ge20 数。
**本脚本不写任何会议原句**，只打印路径与计数。
"""
import os
import subprocess
import sys

BASE = r'C:\Users\Trekker-PTL\shared\redact'
REV = '56d71d0b'


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def load_keys(name, min_len=8):
    p = os.path.join(BASE, name)
    raw = [l.strip() for l in open(p, encoding='utf-8').read().split('\n')]
    raw = [l for l in raw if l and not l.startswith('#')]
    return sorted({letters(l) for l in raw if len(letters(l)) >= min_len})


def tree_files(rev):
    out = subprocess.run(['git', 'ls-tree', '-r', '--name-only', rev],
                         capture_output=True, text=True).stdout.split('\n')
    return [f for f in out if f.strip()]


def tree_texts(rev):
    d = {}
    for f in tree_files(rev):
        b = subprocess.run(['git', 'show', rev + ':' + f],
                           capture_output=True).stdout
        if b'\0' in b[:8192]:
            continue
        try:
            d[f] = b.decode('utf-8')
        except UnicodeDecodeError:
            pass
    return d


def count(t, keys, unit):
    if unit == 'distinct':
        tn = letters(t)
        return sum(1 for k in keys if k in tn)
    if unit == 'occ':
        tn = letters(t)
        return sum(tn.count(k) for k in keys)
    if unit == 'lines':
        n = 0
        for ln in t.split('\n'):
            vl = letters(ln)
            if any(k in vl for k in keys):
                n += 1
        return n
    if unit == 'occ_per_line':
        n = 0
        for ln in t.split('\n'):
            vl = letters(ln)
            n += sum(1 for k in keys if k in vl)
        return n
    raise ValueError(unit)


def scan(texts, keys, unit):
    hits = []
    for f, t in texts.items():
        n = count(t, keys, unit)
        if n:
            hits.append((n, f))
    ge20 = [f for n, f in hits if n >= 20]
    return hits, ge20


def main():
    print('=== tree at %s ===' % REV)
    files = tree_files(REV)
    print('n_files', len(files))
    print('n_tmp_recover', len([f for f in files if f.startswith('.tmp_recover_app')]))
    print('n_c027bak', len([f for f in files if f.endswith('.c027bak')]))
    texts = tree_texts(REV)
    print('n_decodable', len(texts))
    for name in ('meeting_phrases.txt', 'meeting_phrases.txt.app170.bak',
                 'meeting_phrases.txt.app165.bak'):
        for min_len in (4, 8):
            keys = load_keys(name, min_len)
            for unit in ('distinct', 'occ', 'lines', 'occ_per_line'):
                hits, ge20 = scan(texts, keys, unit)
                print('WL=%-30s minlen=%-3d unit=%-12s hit_paths=%-5d ge20=%-4d'
                      % (name, min_len, unit, len(hits), len(ge20)))


if __name__ == '__main__':
    main()
