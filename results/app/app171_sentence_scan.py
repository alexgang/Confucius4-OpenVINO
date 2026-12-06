#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**用「句级」语料（`meeting_sentences.txt`）复现 reviewer 的 54/12**。

reviewer 12-02 实查口径：**「路径命中 ≥20 个片段」** ⇒「片段」应是**句**级单位。
hook 用的是**短语**词表（`meeting_phrases.txt`，3357 条）⇒ 计数天然低。

仓外已有**句级**语料 `shared/redact/meeting_sentences.txt`（457 行：267 中文 + 英文）
⇒ 本脚本用它扫 HEAD 整棵树。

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
SENT_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_sentences.txt'
PHRASE_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'
OUT = os.path.join(REPO, 'results', 'app', 'app171_sentence_scan.json')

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

PUNCT_RE = re.compile(r'[,.!?;:"\'`()\[\]{}<>—–…·、，。！？；：「」『』（）]')
WS_RE = re.compile(r'[\s　]+')
#: 句级语料的行最小长度（与 §248 的 `min_len=12` 同量级）
MIN_LEN = 12


def norm(s):
    s = s.strip().lower()
    s = WS_RE.sub(' ', s)
    return PUNCT_RE.sub('', s)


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


def scope_of(text):
    try:
        obj = json.loads(text)
        vals = []
        json_strings(obj, vals)
        return vals
    except Exception:
        return text.split('\n')


def load_sentences():
    raw = []
    for ln in io.open(SENT_FILE, encoding='utf-8', errors='replace'):
        s = ln.strip('\r\n')
        if not s.strip():
            continue
        raw.append(s)
    # 两种口径：① 原样（带空格）子串；② 归一（去空白/标点）子串
    normed = sorted({norm(s) for s in raw if len(norm(s)) >= MIN_LEN},
                     key=len, reverse=True)
    return raw, normed


def main():
    raw, normed = load_sentences()
    print('sentence corpus: raw=%d normed(>=%d)=%d'
          % (len(raw), MIN_LEN, len(normed)), flush=True)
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
        scope = scope_of(t)
        n_raw = 0
        n_norm = 0
        distinct = set()
        for v in scope:
            vl = letters(v)
            vn = norm(v)
            for g in normed:
                if g and g in vn:
                    n_norm += 1
                    distinct.add(g)
        for v in scope:
            vl = letters(v)
            for g in normed:
                if g and g.replace(' ', '') in vl:
                    n_raw += 1
        if n_norm or n_raw:
            rows.append({'path': p, 'n_norm': n_norm, 'n_raw': n_raw,
                         'n_distinct': len(distinct)})
    for key, lbl in (('n_norm', '归一子串'), ('n_raw', '归一后去空白再子串')):
        hits = [r for r in rows if r[key] > 0]
        ge20 = [r for r in hits if r[key] >= 20]
        names20 = set(r['path'] for r in ge20)
        want = set(REVIEWER_GE20)
        print()
        print('%-16s hit_paths=%-4d ge20=%-4d total=%-6d match_reviewer_ge20=%d'
              % (lbl, len(hits), len(ge20), sum(r[key] for r in hits),
                 len(names20 & want)))
        print('   reviewer_only_ge20: %s' % (sorted(want - names20),))
        print('   extra_ge20        : %s' % (sorted(names20 - want),))
    rows.sort(key=lambda r: -r['n_norm'])
    print()
    print('TOP 40 by n_norm:')
    for r in rows[:40]:
        mark = ' *' if r['n_norm'] >= 20 else '  '
        print('  %s norm=%-5d raw=%-5d distinct=%-4d %s'
              % (mark, r['n_norm'], r['n_raw'], r['n_distinct'], r['path']))
    doc = {'suite': 'APP-171 s1: sentence-level corpus scan of HEAD tree',
           'sent_file': SENT_FILE, 'n_raw': len(raw), 'n_normed': len(normed),
           'min_len': MIN_LEN,
           'reviewer': {'n_hit_paths': 54, 'n_hit_paths_ge20': 12},
           'rows': rows}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print()
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
