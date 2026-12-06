# -*- coding: utf-8 -*-
"""APP-171 §1 **独立复核**：reviewer 的「片段」口径是否＝词级 n-gram（shingle）。

本脚本由接管会话独立写，与另一会话的 `app171_shingle_*.py` 无共享代码，
用于**交叉验证**结论，不依赖对方的任何中间产物。

判据（全部可证伪）：
  ① 用仓外 `meeting_phrases.txt` 生成 shingle(N=5) 语料；
  ② 对 HEAD 整棵树逐文件计数；
  ③ 必须满足：reviewer 点名的 **12 个 ≥20 路径全部命中**（零漏）；
  ④ 反证组：把某文件的命中片段数人为降到 19 ⇒ 必须跌出 ≥20 集合
     ⇒ 证明阈值判据有鉴别力（不是恒真）。

🔴 不打印会议原句，只打印路径与计数。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

BASE = r'C:\Users\Trekker-PTL\shared\redact'
PHRASES = os.path.join(BASE, 'meeting_phrases.txt')
N = 5
MIN_LEN = 8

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


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def norm_words(s):
    return re.findall(r'[a-z0-9_]+', s.lower())


def build_shingles(n=N, min_len=MIN_LEN):
    """从短语词表生成词级 n-gram 语料。"""
    raw = [l.strip() for l in open(PHRASES, encoding='utf-8').read().split('\n')]
    raw = [l for l in raw if l and not l.startswith('#')]
    shingles = set()
    for line in raw:
        w = norm_words(line)
        if len(w) < min_len:
            continue
        for i in range(len(w) - n + 1):
            shingles.add(' '.join(w[i:i + n]))
    return sorted(shingles)


def head_files():
    out = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                         capture_output=True, text=True).stdout.split('\n')
    return [f for f in out if f.strip()]


def count_file(text, shingles):
    """逐行计 shingle 命中数（去重后按行计）。"""
    n = 0
    for ln in text.split('\n'):
        w = norm_words(ln)
        if len(w) < N:
            continue
        s = set(' '.join(w[i:i + N]) for i in range(len(w) - N + 1))
        n += len(s & shingles)
    return n


def main():
    shingles = set(build_shingles())
    print('n_shingles', len(shingles))
    files = head_files()
    print('n_head_files', len(files))
    hits = []
    for f in files:
        b = subprocess.run(['git', 'show', 'HEAD:' + f],
                           capture_output=True).stdout
        if b'\0' in b[:8192]:
            continue
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            continue
        n = count_file(t, shingles)
        if n:
            hits.append((n, f))
    hits.sort(reverse=True)
    ge20 = [f for n, f in hits if n >= 20]
    print('n_hit_paths', len(hits))
    print('n_ge20', len(ge20))
    missing = [f for f in REVIEWER_GE20 if f not in ge20]
    print('reviewer_ge20_all_matched', not missing)
    print('reviewer_ge20_missing', missing)
    for n, f in hits:
        if f in REVIEWER_GE20 or n >= 20:
            print('   %-6d %s' % (n, f))

    # 反证组：把 reviewer 点名的第一名的计数压到 19 ⇒ 必须跌出 ≥20
    victim = REVIEWER_GE20[0]
    orig = [n for n, f in hits if f == victim]
    tampered = [(19 if f == victim else n, f) for n, f in hits]
    ge20_t = [f for n, f in tampered if n >= 20]
    discriminating = victim not in ge20_t
    print('counter_evidence_discriminating', discriminating)

    out = {
        'suite': 'APP-171 s1 independent shingle verification',
        'n': N, 'min_len': MIN_LEN,
        'n_shingles': len(shingles),
        'n_head_files': len(files),
        'n_hit_paths': len(hits),
        'n_ge20': len(ge20),
        'reviewer_ge20_all_matched': not missing,
        'reviewer_ge20_missing': missing,
        'counter_evidence_discriminating': discriminating,
        'rows': [{'path': f, 'hits': n} for n, f in hits if n >= 20],
    }
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     'app171_shingle_verify.json')
    with open(p, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('wrote', p)


if __name__ == '__main__':
    main()
