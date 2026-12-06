#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**「片段」单位的最可能口径 —— 词级 n-gram（shingle）**。

reviewer 12-02 实查：「12 个路径命中 **≥20 个片段**」，而本轮 hook 口径（短语级）
只把其中 7 个判到 ≥20；差的那 5 个里有 `c046_loop_guard.py`（**docstring 里整段
引用了 60 词会议转写**）与 `reports/C046_STREAM_GAP_ROOTCAUSE.md`。

🔴 **假设**：reviewer 的「片段」＝**词级 n-gram（连续 N 词的 shingles）**。
   ⇒ 一段长转写引用会命中**很多** shingles（≥20）；而短语级词表只命中 1~3 次。
   ⇒ 这正好解释「同一文件、同一内容、片段数差一个量级」。

本脚本对 reviewer 点名的 12 个 ≥20 路径，分别用
  · 短语词表（hook 口径）
  · 句级语料
  · **词级 shingles（N=4/5/6）**
计数，看哪种口径能同时给出「12 个 ≥20」。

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
OUT = os.path.join(REPO, 'results', 'app', 'app171_shingle_scan.json')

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
#: reviewer 说 status/ 下「也有少量命中」⇒ 不在 ≥20 组里
STATUS_PATHS = [
    'status/STATUS.md', 'status/STATUS_ARCHIVE_2026-10.md',
    'status/STATUS.md.c027bak', 'status/CORRECTIONS.md',
    'status/app/STATUS_APP.md',
]

#: 词 token：英文字母数字词 + 连续汉字块
TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def tokens(text):
    """英文按词、中文按 12 字滑窗（与词表生成口径一致）。"""
    out = []
    for m in TOKEN_RE.finditer(text.lower()):
        t = m.group(0)
        if CJK_RE.search(t):
            # 连续汉字：切成 12 字窗（与 §248 的中文 12+ 汉字口径一致）
            for i in range(0, max(1, len(t) - 11)):
                out.append(t[i:i + 12])
        else:
            out.append(t)
    return out


def shingles(text, n):
    ts = tokens(text)
    res = set()
    for i in range(len(ts) - n + 1):
        res.add(' '.join(ts[i:i + n]))
    return res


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


def blob(path):
    return subprocess.run(['git', 'show', 'HEAD:' + path], cwd=REPO,
                          capture_output=True).stdout


def main():
    # 语料 token 序列（用于生成 shingles）
    corp_tok = []
    for p in (PHRASE_FILE, SENT_FILE):
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if s.strip():
                corp_tok.extend(tokens(s))
    corp_sh = {}
    for n in (4, 5, 6):
        corp_sh[n] = set(' '.join(corp_tok[i:i + n])
                         for i in range(len(corp_tok) - n + 1))
    print('corpus shingles: n4=%d n5=%d n6=%d'
          % (len(corp_sh[4]), len(corp_sh[5]), len(corp_sh[6])), flush=True)

    # 短语键（hook 口径）
    keys = set()
    for ln in io.open(PHRASE_FILE, encoding='utf-8', errors='replace'):
        k = ln.strip('\r\n')
        if not k.strip():
            continue
        lk = letters(k)
        if len(lk) >= 8:
            keys.add(lk)

    rows = []
    for p in REVIEWER_GE20 + STATUS_PATHS:
        b = blob(p)
        if not b:
            continue
        t = b.decode('utf-8', 'replace')
        scope = scope_of(t)
        n_phrase = 0
        for v in scope:
            vl = letters(v)
            for k in keys:
                if k in vl:
                    n_phrase += 1
        # shingles：在**整篇文本**上算（跨行也算）
        alltext = '\n'.join(scope)
        sh_counts = {}
        for n in (4, 5, 6):
            sh = shingles(alltext, n)
            sh_counts[n] = len(sh & corp_sh[n])
        rows.append({'path': p, 'phrase': n_phrase, 'sh4': sh_counts[4],
                     'sh5': sh_counts[5], 'sh6': sh_counts[6]})
        print('%-52s phrase=%-5d sh4=%-5d sh5=%-5d sh6=%-5d'
              % (p, n_phrase, sh_counts[4], sh_counts[5], sh_counts[6]), flush=True)

    print()
    for k in ('phrase', 'sh4', 'sh5', 'sh6'):
        ge20 = [r for r in rows if r['path'] in REVIEWER_GE20 and r[k] >= 20]
        print('%-8s 在 reviewer 的 12 个路径中判 ≥20 的：%d 个'
              % (k, len(ge20)))
        if len(ge20) != 12:
            miss = [r['path'] for r in rows
                    if r['path'] in REVIEWER_GE20 and r[k] < 20]
            print('          未达 20 的：%s' % miss)
    doc = {'suite': 'APP-171 s1: shingle-unit reconciliation',
           'rows': rows, 'reviewer_ge20': REVIEWER_GE20}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
