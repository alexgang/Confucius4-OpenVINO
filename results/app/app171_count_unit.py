#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**定位「54 路径 / 12 个 ≥20」与本轮实测（22 / 7）的差异来源**。

reviewer 12-02 实查口径未写死 ⇒ 本脚本在**同一批文件**上试三种计数单位，
看哪一种能复现 reviewer 的分组（reviewer 点名的 12 个 ≥20 路径）：

  U1 行/值级（当前 guard 的 `residual_of()` 口径）：一个 scope 项里命中几个键算几次
  U2 出现次数级：一个 scope 项里**出现次数**总和
  U3 全文级：整篇归一后**子串出现次数**总和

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
OUT = os.path.join(REPO, 'results', 'app', 'app171_count_unit.json')

#: reviewer 在 APP-171 §1 里点名的「≥20 个片段」路径（用于对账）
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
#: reviewer 点名的「status/ 下少量命中」
REVIEWER_STATUS = [
    'status/STATUS.md',
    'status/STATUS_ARCHIVE_2026-10.md',
    'status/STATUS.md.c027bak',
    'status/CORRECTIONS.md',
    'status/app/STATUS_APP.md',
]
#: reviewer 点名的 .tmp_recover_app 文件数
REVIEWER_TMP_RECOVER_N = 38

MIN_LEN = 8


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
        return vals, 'json'
    except Exception:
        return text.split('\n'), 'text'


def load_keys():
    ks = set()
    for ln in io.open(PHRASE_FILE, encoding='utf-8', errors='replace'):
        k = ln.strip('\r\n')
        if not k.strip():
            continue
        lk = letters(k)
        if len(lk) >= MIN_LEN:
            ks.add(lk)
    return sorted(ks, key=len, reverse=True)


def count_units(text, keys):
    sc, kind = scopes(text)
    u1 = 0
    u2 = 0
    for v in sc:
        vl = letters(v)
        for k in keys:
            if k in vl:
                u1 += 1
                u2 += vl.count(k)
    # U3：整篇归一后的出现次数（JSON 归一后整篇）
    whole = letters(text)
    u3 = sum(whole.count(k) for k in keys)
    return u1, u2, u3, kind


def main():
    keys = load_keys()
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
        u1, u2, u3, kind = count_units(t, keys)
        if u1 or u2 or u3:
            rows.append({'path': p, 'u1': u1, 'u2': u2, 'u3': u3, 'kind': kind})
    doc = {'suite': 'APP-171 s1: count-unit reconciliation',
           'n_keys': len(keys), 'n_hit_any_unit': len(rows),
           'reviewer': {'n_hit_paths': 54, 'n_hit_paths_ge20': 12,
                        'ge20_paths': REVIEWER_GE20,
                        'status_paths': REVIEWER_STATUS,
                        'tmp_recover_n': REVIEWER_TMP_RECOVER_N},
           'units': {}, 'rows': sorted(rows, key=lambda r: -r['u2'])}
    for u, lbl in (('u1', 'scope-level (guard residual_of)'),
                   ('u2', 'occurrence-per-scope'),
                   ('u3', 'whole-text occurrence')):
        hits = [r for r in rows if r[u] > 0]
        ge20 = [r for r in hits if r[u] >= 20]
        names20 = set(r['path'] for r in ge20)
        want = set(REVIEWER_GE20)
        doc['units'][u] = {
            'label': lbl,
            'n_hit_paths': len(hits),
            'n_ge20': len(ge20),
            'ge20_paths': sorted(names20),
            'n_ge20_matching_reviewer': len(names20 & want),
            'reviewer_only_ge20': sorted(want - names20),
            'extra_ge20': sorted(names20 - want),
        }
        print('%-28s hit_paths=%-4d ge20=%-3d match_reviewer=%d'
              % (lbl, len(hits), len(ge20), len(names20 & want)), flush=True)
        print('   reviewer_only: %s' % (sorted(want - names20),))
        print('   extra        : %s' % (sorted(names20 - want),))
    # reviewer 点名的 status 文件当前命中情况
    print()
    print('reviewer 点名的 status 文件当前实测：')
    byp = {r['path']: r for r in rows}
    for p in REVIEWER_STATUS:
        r = byp.get(p)
        print('   %-40s %s' % (p, r if r else 'NO HIT'))
    # .tmp_recover_app
    tmp = [r for r in rows if r['path'].startswith('.tmp_recover_app/')]
    alltmp = [p for p in files if p.startswith('.tmp_recover_app/')]
    print()
    print('.tmp_recover_app: HEAD 内共 %d 个文件，其中内容命中 %d 个'
          % (len(alltmp), len(tmp)))
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
