#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**更灵敏的扫描口径**（防止漏清）。

本轮实测 22 路径 / 7 个 ≥20，reviewer 12-02 实查 54 路径 / 12 个 ≥20
⇒ **必须确认我的扫描没有漏掉 reviewer 检出的文件**。

本脚本在**同一批 HEAD 文件**上试 4 种**更宽松**的口径，看哪一种能复现
reviewer 的量级；并对 reviewer 点名但我**没判 ≥20** 的 5 个文件逐个对比。

口径：
  L0 现行 guard 口径（scope 级 + 键归一 + _MIN_LEN=8）—— 对照基线
  L1 **不归一**、原样子串（语料行原样，含空格）
  L2 归一但**不限 _MIN_LEN**（短句也算命中）
  L3 归一 + **片段级**（按标点切句，一句命中一个语料行算 1）

🔴 只读；只输出计数与路径，**不打印会议原句**。
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
PHRASE_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'
OUT = os.path.join(REPO, 'results', 'app', 'app171_loose_match.json')

#: reviewer 点名 ≥20 但我判 <20 的 5 个
FOCUS = [
    'c046_loop_guard.py',
    'reports/C046_STREAM_GAP_ROOTCAUSE.md',
    'results/app/app024_seam_rule_design.json',
    'results/app/app024_stitch_offline.json',
    'results/app/app551_open1_two_arm.json',
]
MIN_LEN = 8
FRAG_SPLIT = re.compile(r'[。！？；，\n\r.!?;]+')


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def json_strings(obj, out):
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for x in obj:
            json_strings(x, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            json_strings(v, out)


def scopes(text):
    try:
        obj = json.loads(text)
        vals = []
        json_strings(obj, vals)
        return vals
    except Exception:
        return text.split('\n')


def frags(text):
    out = []
    for line in text.split('\n'):
        for f in FRAG_SPLIT.split(line):
            if f and f.strip():
                out.append(f)
    return out


def load():
    raw, keys, shortkeys = [], set(), set()
    for ln in io.open(PHRASE_FILE, encoding='utf-8', errors='replace'):
        k = ln.strip('\r\n')
        if not k.strip():
            continue
        raw.append(k)
        lk = letters(k)
        if len(lk) >= MIN_LEN:
            keys.add(lk)
        if lk:
            shortkeys.add(lk)
    return (raw,
            sorted(keys, key=len, reverse=True),
            sorted(shortkeys, key=len, reverse=True))


def l0(text, keys):
    n = 0
    for v in scopes(text):
        vl = letters(v)
        for k in keys:
            if k in vl:
                n += 1
    return n


def l1(text, raw):
    """原样子串（不归一）：case-sensitive + case-insensitive 各算一遍取大者。"""
    n = 0
    for v in scopes(text):
        for k in raw:
            if k in v or k.lower() in v.lower():
                n += 1
    return n


def l2(text, shortkeys):
    n = 0
    for v in scopes(text):
        vl = letters(v)
        for k in shortkeys:
            if k in vl:
                n += 1
    return n


def l3(text, keys):
    n = 0
    for f in frags(text):
        vl = letters(f)
        for k in keys:
            if k in vl:
                n += 1
    return n


def main():
    raw, keys, shortkeys = load()
    files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                           cwd=REPO, capture_output=True).stdout \
        .decode('utf-8', 'replace').splitlines()
    doc = {'suite': 'APP-171 s1: loose matcher comparison',
           'n_raw': len(raw), 'n_keys': len(keys), 'n_shortkeys': len(shortkeys),
           'units': {}}
    rows = []
    for p in files:
        if not p.strip():
            continue
        b = subprocess.run(['git', 'show', 'HEAD:' + p], cwd=REPO,
                           capture_output=True).stdout
        if not b or b'\0' in b[:8192]:
            continue
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            continue
        rows.append({'path': p,
                     'l0': l0(t, keys), 'l1': l1(t, raw),
                     'l2': l2(t, shortkeys), 'l3': l3(t, keys)})
    for u in ('l0', 'l1', 'l2', 'l3'):
        hits = [r for r in rows if r[u] > 0]
        ge20 = [r for r in hits if r[u] >= 20]
        doc['units'][u] = {'n_hit_paths': len(hits), 'n_ge20': len(ge20),
                           'total_hits': sum(r[u] for r in hits)}
        print('%-4s hit_paths=%-4d ge20=%-4d total=%d'
              % (u, len(hits), len(ge20), doc['units'][u]['total_hits']), flush=True)
    print()
    print('FOCUS 5 文件（reviewer 判 ≥20，我判 <20）：')
    byp = {r['path']: r for r in rows}
    for p in FOCUS:
        r = byp.get(p)
        if r:
            print('   %-52s L0=%-4d L1=%-4d L2=%-4d L3=%-4d'
                  % (p, r['l0'], r['l1'], r['l2'], r['l3']))
        else:
            print('   %-52s NOT FOUND' % p)
    # L1/L2 比 L0 多出来的路径（= 我可能漏掉的）
    l0p = set(r['path'] for r in rows if r['l0'] > 0)
    l1p = set(r['path'] for r in rows if r['l1'] > 0)
    l2p = set(r['path'] for r in rows if r['l2'] > 0)
    doc['extra_paths_l1_vs_l0'] = sorted(l1p - l0p)
    doc['extra_paths_l2_vs_l0'] = sorted(l2p - l0p)
    doc['extra_paths_l2_vs_l1'] = sorted(l2p - l1p)
    print()
    print('L1 比 L0 多出的路径数：%d' % len(doc['extra_paths_l1_vs_l0']))
    for p in doc['extra_paths_l1_vs_l0'][:25]:
        print('   +', p)
    print('L2 比 L0 多出的路径数：%d' % len(doc['extra_paths_l2_vs_l0']))
    for p in doc['extra_paths_l2_vs_l0'][:25]:
        print('   +', p)
    doc['rows'] = rows
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
