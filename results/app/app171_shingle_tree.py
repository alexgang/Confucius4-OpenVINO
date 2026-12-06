#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**用「词级 n-gram（shingle）」口径扫 HEAD 整棵树**。

**已定位 reviewer 的口径**（`app171_shingle_scan.py` 实证）：
  reviewer 的「片段」＝**词级 n-gram**（N=4/5/6 均在 reviewer 点名的 12 个路径上
  全部判 ≥20）⇒ 而 hook 的**短语**口径只判 7 个 ⇒ **两者差一个量级**。

本脚本用 N=5 在**整棵树**上扫，核对 reviewer 的「54 个路径命中」。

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
OUT = os.path.join(REPO, 'results', 'app', 'app171_shingle_tree.json')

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
N = 5
TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')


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


def main():
    corp_tok = []
    for p in (PHRASE_FILE, SENT_FILE):
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if s.strip():
                corp_tok.extend(tokens(s))
    corp_sh = set(' '.join(corp_tok[i:i + N])
                  for i in range(len(corp_tok) - N + 1))
    print('corpus shingles (N=%d): %d' % (N, len(corp_sh)), flush=True)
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
        ts = tokens(t)
        sh = set(' '.join(ts[i:i + N]) for i in range(len(ts) - N + 1))
        n = len(sh & corp_sh)
        if n > 0:
            rows.append({'path': p, 'hits': n})
    rows.sort(key=lambda r: (-r['hits'], r['path']))
    ge20 = [r for r in rows if r['hits'] >= 20]
    names20 = set(r['path'] for r in ge20)
    want = set(REVIEWER_GE20)
    tmp = [r for r in rows if r['path'].startswith('.tmp_recover_app/')]
    tmp_all = [p for p in files if p.startswith('.tmp_recover_app/')]
    print()
    print('shingle(N=%d) scan on HEAD: hit_paths=%d ge20=%d total=%d'
          % (N, len(rows), len(ge20), sum(r['hits'] for r in rows)))
    print('  ≥20 组与 reviewer 点名重合：%d / %d'
          % (len(names20 & want), len(want)))
    print('  reviewer_only_ge20: %s' % sorted(want - names20))
    print('  extra_ge20        : %s' % sorted(names20 - want))
    print('  status 组实测：')
    byp = {r['path']: r['hits'] for r in rows}
    for p in REVIEWER_STATUS:
        print('     %-52s %s' % (p, byp.get(p, 'NO HIT')))
    print('  .tmp_recover_app/: HEAD 共 %d 个文件，其中命中 %d 个'
          % (len(tmp_all), len(tmp)))
    print()
    print('--- 数字对账 ---')
    n_nontmp = len([r for r in rows if not r['path'].startswith('.tmp_recover_app/')])
    print('全部命中路径 = %d（其中 .tmp_recover_app %d + 非 tmp %d）'
          % (len(rows), len(tmp), n_nontmp))
    print('reviewer 说 54 个路径命中、另有 .tmp_recover_app 38 个文件')
    doc = {'suite': 'APP-171 s1: shingle(N=%d) full HEAD tree scan' % N,
           'n': N, 'n_corpus_shingles': len(corp_sh),
           'n_hit_paths': len(rows), 'n_ge20': len(ge20),
           'n_tmp_hit': len(tmp), 'n_tmp_all': len(tmp_all),
           'n_non_tmp_hit': n_nontmp,
           'ge20_matching_reviewer': len(names20 & want),
           'reviewer_only_ge20': sorted(want - names20),
           'extra_ge20': sorted(names20 - want),
           'rows': rows}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
