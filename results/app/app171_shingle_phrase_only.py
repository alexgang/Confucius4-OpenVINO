#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**用 hook 词表单独建 shingle**（reviewer 原话：「用 hook 的仓外词表
（内容闸）扫当前 HEAD 的整棵树」）⇒ 语料**只有** `meeting_phrases.txt`。

前一轮把 `meeting_sentences.txt` 也并进了语料 ⇒ 命中面偏大（84 路径）。
本轮只用 **hook 的词表** 建 shingle ⇒ 看能否复现 reviewer 的 **54 路径 / 12 个 ≥20**。

同时测 N=3/4/5/6/8 ⇒ 找出能同时对上「54」与「12」的组合。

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
OUT = os.path.join(REPO, 'results', 'app', 'app171_shingle_phrase_only.json')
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
NS = (3, 4, 5, 6, 8)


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
    corp_by_n = {}
    lines = []
    for ln in io.open(PHRASE_FILE, encoding='utf-8', errors='replace'):
        s = ln.strip('\r\n')
        if s.strip():
            lines.append(s)
    toks = []
    for s in lines:
        toks.extend(tokens(s))
    for n in NS:
        corp_by_n[n] = set(' '.join(toks[i:i + n])
                           for i in range(len(toks) - n + 1))
    print('hook wordlist: %d lines; shingles %s'
          % (len(lines), {n: len(corp_by_n[n]) for n in NS}), flush=True)

    files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                           cwd=REPO, capture_output=True).stdout \
        .decode('utf-8', 'replace').splitlines()
    texts = {}
    for p in files:
        if not p.strip():
            continue
        b = subprocess.run(['git', 'show', 'HEAD:' + p], cwd=REPO,
                           capture_output=True).stdout
        if not b or b'\0' in b[:8192]:
            continue
        try:
            texts[p] = b.decode('utf-8')
        except UnicodeDecodeError:
            continue
    print('texts: %d' % len(texts), flush=True)

    doc = {'suite': 'APP-171 s1: hook-wordlist-only shingle scan',
           'n_wordlist_lines': len(lines), 'runs': {}}
    want = set(REVIEWER_GE20)
    for n in NS:
        corp = corp_by_n[n]
        rows = []
        for p, t in texts.items():
            hits = set()
            for line in t.split('\n'):
                ts = tokens(line)
                for j in range(len(ts) - n + 1):
                    g = ' '.join(ts[j:j + n])
                    if g in corp:
                        hits.add(g)
            if hits:
                rows.append({'path': p, 'hits': len(hits)})
        rows.sort(key=lambda r: (-r['hits'], r['path']))
        ge20 = [r for r in rows if r['hits'] >= 20]
        names20 = set(r['path'] for r in ge20)
        print()
        print('N=%-2d hit_paths=%-4d ge20=%-4d total=%-7d match_reviewer_ge20=%d/%d'
              % (n, len(rows), len(ge20), sum(r['hits'] for r in rows),
                 len(names20 & want), len(want)), flush=True)
        print('     reviewer_only_ge20: %s' % sorted(want - names20))
        print('     extra_ge20        : %s' % sorted(names20 - want))
        # 哪个阈值能给 54
        thr54 = [th for th in range(1, 60)
                 if sum(1 for r in rows if r['hits'] >= th) == 54]
        print('     命中路径数==54 的阈值：%s' % thr54[:8])
        doc['runs'][str(n)] = {'n_hit_paths': len(rows), 'n_ge20': len(ge20),
                               'match_ge20': len(names20 & want),
                               'reviewer_only_ge20': sorted(want - names20),
                               'extra_ge20': sorted(names20 - want),
                               'thr_for_54': thr54[:12], 'rows': rows}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
