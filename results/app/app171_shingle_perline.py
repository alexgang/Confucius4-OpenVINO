#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**shingle 口径的修正版**（语料与被检文本都**不跨行**建 shingle）。

🔴 **为什么要修正**：上一版把语料的所有行**首尾相接**再切 shingle
   ⇒ 产生了「上一行末尾 + 下一行开头」的**跨行垃圾 shingle**
   ⇒ 会造成**假阳性**（两个无关句子因为刚好在行边界相接而命中）。
   ⇒ 修正：**语料逐行建 shingle**；**被检文本也逐行建 shingle**。

本脚本输出：
  · reviewer 的 12 个「≥20」路径在修正口径下是否仍全中（**判据是否还成立**）
  · 全树命中路径数（与 reviewer 的 54 对账）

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
SENT_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_sentences.txt'
OUT = os.path.join(REPO, 'results', 'app', 'app171_shingle_perline.json')
N = 5
TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')

REVIEWER_GE20 = [
    'results/app/app024_stopword_audit.json',
    'results/app/app024_seam_guard_design.json',
    'results/app/app024_seam_rule_design.json',
    'results/app/app024_stitch_offline.json',
    'results/app/app252_app067_gui_arm_evidence.json',
    'results/app/app121_asr_app_3mat_NPU.json',
    'results/app/app121_asr_app_3mat_GPU0.json',
    'results/app/app121_asr_app_3mat_GPU0_OLD_v11.json',
    'c046_loop_guard.py',
    'reports/C046_STREAM_GAP_ROOTCAUSE.md',
    'results/app/app249_desen_scan_full.json',
    'results/app/app551_open1_two_arm.json',
]
REVIEWER_STATUS = [
    'status/STATUS.md', 'status/STATUS_ARCHIVE_2026-10.md',
    'status/STATUS.md.c027bak', 'status/CORRECTIONS.md',
    'status/app/STATUS_APP.md',
]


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


def sh_of(tokens_):
    return set(' '.join(tokens_[i:i + N]) for i in range(len(tokens_) - N + 1))


def main():
    corp = set()
    for p in (PHRASE_FILE, SENT_FILE):
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if not s.strip():
                continue
            ts = tokens(s)
            corp |= sh_of(ts)
    print('corpus shingles (per-line, N=%d): %d' % (N, len(corp)), flush=True)
    files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                           cwd=REPO, capture_output=True).stdout \
        .decode('utf-8', 'replace').splitlines()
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
        hits = set()
        for line in t.split('\n'):
            ts = tokens(line)
            hits |= sh_of(ts) & corp
        if hits:
            rows.append({'path': p, 'hits': len(hits)})
    rows.sort(key=lambda r: (-r['hits'], r['path']))
    ge20 = [r for r in rows if r['hits'] >= 20]
    names20 = set(r['path'] for r in ge20)
    want = set(REVIEWER_GE20)
    print()
    print('per-line shingle scan on HEAD: hit_paths=%d ge20=%d total=%d'
          % (len(rows), len(ge20), sum(r['hits'] for r in rows)))
    print('  ≥20 组与 reviewer 点名重合：%d / %d'
          % (len(names20 & want), len(want)))
    print('  reviewer_only_ge20: %s' % sorted(want - names20))
    print('  extra_ge20        : %s' % sorted(names20 - want))
    byp = {r['path']: r['hits'] for r in rows}
    print('  status 组实测：')
    for p in REVIEWER_STATUS:
        print('     %-52s %s' % (p, byp.get(p, 'NO HIT')))
    print()
    print('  全部命中路径（%d 个）：' % len(rows))
    for r in rows:
        mark = ' *' if r['hits'] >= 20 else '  '
        print('   %s %-6d %s' % (mark, r['hits'], r['path']))
    doc = {'suite': 'APP-171 s1: per-line shingle scan of HEAD tree',
           'n': N, 'n_corpus_shingles': len(corp),
           'n_hit_paths': len(rows), 'n_ge20': len(ge20),
           'ge20_matching_reviewer': len(names20 & want),
           'reviewer_only_ge20': sorted(want - names20),
           'extra_ge20': sorted(names20 - want), 'rows': rows}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
