#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §2：删 A 类文件前，**先确认有没有代码/测试引用它们**。

reviewer 原文（APP-171 §2）：
  「被删的文件如果仍被代码或测试引用，先确认引用；必要时改引用，
    或者把文件改成 B 类。」

🔴 只读；只输出引用关系（路径 → 引用者路径），**不打印会议原句**。
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
OUT = os.path.join(REPO, 'results', 'app', 'app171_ref_check.json')

#: A 类候选（按 APP-171 §1 的分类规则）
A_CANDIDATES = [
    'results/app/app252_app067_gui_arm_evidence.json',
    'results/app/app024_stopword_audit.json',
    'results/app/app249_desen_scan_full.json',
    'results/app/app121_asr_app_3mat_NPU.json',
    'results/app/app121_asr_app_3mat_GPU0.json',
    'results/app/app121_asr_app_3mat_GPU0_OLD_v11.json',
    'results/app/app024_seam_guard_design.json',
    'results/app/app024_seam_rule_design.json',
    'results/app/app024_stitch_offline.json',
    'results/app/app129_chain_v26_evidence.json',
    'reports/C046_STREAM_GAP_ROOTCAUSE.md',
    'results/app/app249_desen_analysis.json',
    'results/app/app551_open1_two_arm.json',
    'status/STATUS.md.c027bak',
    'results/app/app023_build_round2.py',
    'results/app/app540_teardown_abort_isolation.json',
    'results/app/app591_acceptance_sp5_cold_zh_run20261117-093348.json',
]
#: 会被扫「引用者」的代码类文件（**排除** results/ reports/ .tmp_recover_app/ 自身）
CODE_EXT = ('.py', '.sh', '.ps1', '.bat', '.cmd', '.toml', '.cfg', '.ini',
            '.yaml', '.yml', '.json')
SKIP_PREFIX = ('results/', 'reports/', '.tmp_recover_app/')


def main():
    files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                           cwd=REPO, capture_output=True).stdout \
        .decode('utf-8', 'replace').splitlines()
    code = [f for f in files
            if os.path.splitext(f)[1].lower() in CODE_EXT
            and not f.startswith(SKIP_PREFIX)]
    # A 类里本身属于代码类的（.py）也要看有没有被别人引用
    print('scanning %d code files for references' % len(code), flush=True)
    refs = {a: [] for a in A_CANDIDATES}
    basemap = {a.rsplit('/', 1)[-1]: a for a in A_CANDIDATES}
    for f in code:
        b = subprocess.run(['git', 'show', 'HEAD:' + f], cwd=REPO,
                           capture_output=True).stdout
        if not b or b'\0' in b[:8192]:
            continue
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            continue
        for a in A_CANDIDATES:
            if a in t:
                refs[a].append(f)
        for base, a in basemap.items():
            if a in refs:
                continue
            if base in t:
                refs[a].append(f)
    doc = {'suite': 'APP-171 s2: reference check before deletion',
           'n_code_files_scanned': len(code),
           'refs': {a: sorted(set(v)) for a, v in refs.items()},
           'n_a_without_ref': sum(1 for a, v in refs.items() if not v)}
    for a in A_CANDIDATES:
        v = refs[a]
        print('%-58s refs=%-3d %s' % (a, len(v), sorted(set(v))[:4]))
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
