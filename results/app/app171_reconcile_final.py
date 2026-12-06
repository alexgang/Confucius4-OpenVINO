#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**对账结论的最终核算**。

reviewer 12-02 实查：「当前 main 里有 **54 个路径命中**，其中 **12 个路径命中 ≥20 个片段**，
包括 results/app/app024_* 4 个、app252_app067_gui_arm_evidence、
app121_asr_app_3mat_* 3 个、c046_loop_guard.py、reports/C046_STREAM_GAP_ROOTCAUSE.md、
app249_desen_scan_full、app551_open1_two_arm；**status/ 下的 STATUS.md、
STATUS_ARCHIVE_2026-10、STATUS.md.c027bak、CORRECTIONS.md、STATUS_APP.md 也有少量命中**。
另外还有 **.tmp_recover_app/ 下的 38 个文件**。」

🔴 假设：reviewer 的 54 = 「38 个 .tmp_recover_app」+「16 个非 tmp 路径」
   ⇒ 16 = 12（≥20 组）+ 4（status 下的少量命中，且 STATUS.md / STATUS_APP.md
   实测不命中 ⇒ 只有 3 个真命中 ⇒ 12+3=15；差 1 ⇒ 见下）。

本脚本把 reviewer 点名的**全部**路径逐个在 HEAD 上实测命中数，
并与本轮实测的 22 个路径做**集合运算** ⇒ 给出「我漏了谁 / 我多算了谁」。

🔴 只读；只输出计数与路径，**不打印会议原句**。
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
PHRASE_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'
WL_PRE170 = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt.app170.bak'
OUT = os.path.join(REPO, 'results', 'app', 'app171_reconcile_final.json')
MIN_LEN = 8

#: reviewer 点名的「≥20 个片段」路径（12 个）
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
#: reviewer 点名的「status/ 下少量命中」（5 个）
REVIEWER_STATUS = [
    'status/STATUS.md',
    'status/STATUS_ARCHIVE_2026-10.md',
    'status/STATUS.md.c027bak',
    'status/CORRECTIONS.md',
    'status/app/STATUS_APP.md',
]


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


def load_keys(path):
    ks = set()
    for ln in io.open(path, encoding='utf-8', errors='replace'):
        k = ln.strip('\r\n')
        if not k.strip():
            continue
        lk = letters(k)
        if len(lk) >= MIN_LEN:
            ks.add(lk)
    return sorted(ks, key=len, reverse=True)


def blob(path):
    return subprocess.run(['git', 'show', 'HEAD:' + path], cwd=REPO,
                          capture_output=True).stdout


def main():
    keys = load_keys(PHRASE_FILE)
    keys_pre = load_keys(WL_PRE170)
    doc = {'suite': 'APP-171 s1: final reconciliation accounting',
           'n_keys': len(keys), 'n_keys_pre170': len(keys_pre)}
    print('=== reviewer 点名的 12 个「≥20」路径：HEAD 实测命中数 ===')
    named = []
    for p in REVIEWER_GE20:
        b = blob(p)
        if not b:
            print('   %-52s NOT IN HEAD' % p)
            named.append({'path': p, 'in_head': False})
            continue
        try:
            t = b.decode('utf-8')
        except Exception:
            t = b.decode('utf-8', 'replace')
        n = residual_of(t, keys)
        n_pre = residual_of(t, keys_pre)
        named.append({'path': p, 'in_head': True, 'hits': n, 'hits_pre170': n_pre})
        print('   %-52s hits=%-5d (12-04 前词表=%d)' % (p, n, n_pre))
    print()
    print('=== reviewer 点名的 5 个 status 路径：HEAD 实测命中数 ===')
    for p in REVIEWER_STATUS:
        b = blob(p)
        if not b:
            print('   %-52s NOT IN HEAD' % p)
            named.append({'path': p, 'in_head': False})
            continue
        t = b.decode('utf-8', 'replace')
        n = residual_of(t, keys)
        n_pre = residual_of(t, keys_pre)
        named.append({'path': p, 'in_head': True, 'hits': n, 'hits_pre170': n_pre})
        print('   %-52s hits=%-5d (12-04 前词表=%d)' % (p, n, n_pre))
    # .tmp_recover_app
    tmp = [p for p in subprocess.run(
        ['git', 'ls-tree', '-r', '--name-only', 'HEAD'], cwd=REPO,
        capture_output=True).stdout.decode('utf-8', 'replace').splitlines()
        if p.startswith('.tmp_recover_app/')]
    tmp_hit = 0
    for p in tmp:
        t = blob(p).decode('utf-8', 'replace')
        if residual_of(t, keys) > 0:
            tmp_hit += 1
    print()
    print('=== .tmp_recover_app/ ===')
    print('   HEAD 内文件数 = %d（reviewer 说 38）' % len(tmp))
    print('   其中内容命中数 = %d' % tmp_hit)
    # 集合运算
    scan = json.load(io.open(os.path.join(REPO, 'results', 'app',
                                          'app171_tree_scan.json'),
                             encoding='utf-8'))
    mine = set(h['path'] for h in scan['hits'])
    rev_named = set(REVIEWER_GE20) | set(REVIEWER_STATUS)
    print()
    print('=== 集合运算 ===')
    print('本轮实测命中路径数 = %d' % len(mine))
    print('reviewer 点名路径数 = %d' % len(rev_named))
    print('reviewer 点名但**本轮未命中**（已被脱敏/已删）= %s'
          % sorted(rev_named - mine))
    print('本轮命中但 reviewer 未点名 = %s' % sorted(mine - rev_named))
    print()
    print('--- 数字对账 ---')
    n_tmp = len(tmp)
    n_non = len(mine)
    print('若 reviewer 的 54 = %d(.tmp_recover_app) + %d(非 tmp) ⇒ 差 %d'
          % (n_tmp, 54 - n_tmp, n_non - (54 - n_tmp)))
    print('若 reviewer 的 54 = 本轮实测 %d（不含 .tmp） ⇒ 差 %d'
          % (n_non, 54 - n_non))
    doc.update({'named': named, 'n_tmp_recover': len(tmp),
                'n_tmp_recover_hit': tmp_hit,
                'mine': sorted(mine),
                'reviewer_named': sorted(rev_named),
                'reviewer_named_not_mine': sorted(rev_named - mine),
                'mine_not_reviewer_named': sorted(mine - rev_named),
                'my_hit_paths': n_non})
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print()
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
