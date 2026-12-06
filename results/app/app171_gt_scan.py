#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**用 APP-155 的 ground truth（GT 句集）复现 reviewer 的 54/12**。

线索：reviewer 12-02 实查用的是**会议原句级**的口径，而 hook 的**短语词表**
（`meeting_phrases.txt`）是「短语」级 ⇒ 两者计数天然不同。

仓库里已有 §249 用的 GT 文件 `results/app/app155_desens_ground_truth.json`
（**n_gt_sentences = 580**：372 中文 + 208 英文），它记录的是**原句**。

本脚本用**同一套 GT 原句**扫 HEAD 整棵树，看能否复现 reviewer 的
「54 个路径命中 / 12 个路径命中 ≥20 个片段」。

🔴 只读；只输出计数与路径，**不打印会议原句**。
🔴 GT 文件在 `results/app/` 且被 .gitignore 挡住 ⇒ **不在 HEAD 里** ⇒
   「HEAD 整棵树」这个范围里不含 GT 文件本身（reviewer 也是这么算的）。
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GT_JSON = os.path.join(REPO, 'results', 'app', 'app155_desens_ground_truth.json')
OUT = os.path.join(REPO, 'results', 'app', 'app171_gt_scan.json')

PUNCT_RE = re.compile(r'[,.!?;:"\'`()\[\]{}<>—–…·、，。！？；：「」『』（）]')
WS_RE = re.compile(r'[\s　]+')


def norm(s):
    """与 §248/§249 完全同口径：strip → lower → 合并空白 → 去标点。"""
    s = s.strip().lower()
    s = WS_RE.sub(' ', s)
    return PUNCT_RE.sub('', s)


def sentences(text):
    return [p.strip() for p in re.split(r'[。！？\n]+|(?<=[.!?])\s+', text)
            if p and p.strip()]


def json_strings(obj, out):
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for x in obj:
            json_strings(x, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            json_strings(v, out)


def load_gt():
    d = json.load(io.open(GT_JSON, encoding='utf-8'))
    hits = d.get('hits', {})
    sents = set()
    per_file = {}
    for path, lines in hits.items():
        got = set()
        for item in (lines if isinstance(lines, list) else []):
            s = item if isinstance(item, str) else (
                item.get('sentence') or item.get('text') or '')
            if not s:
                continue
            sents.add(s)
            got.add(s)
        per_file[path] = got
    return d, sents, per_file


def main():
    d, sents, per_file = load_gt()
    print('GT file: n_gt_files=%s n_gt_sentences=%s n_files_with_hits=%s'
          % (d.get('n_gt_files'), d.get('n_gt_sentences'),
             d.get('n_files_with_hits')), flush=True)
    print('collected distinct GT sentences from hits: %d' % len(sents),
          flush=True)
    # §249 的口径：GT 句按 norm() 归一后作为子串，在**每一行**里判命中
    gtnorm = {}
    for s in sents:
        n = norm(s)
        if n:
            gtnorm[n] = s
    gtnorm_sorted = sorted(gtnorm, key=len, reverse=True)
    print('GT norm keys: %d' % len(gtnorm_sorted), flush=True)

    files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                           cwd=REPO, capture_output=True).stdout \
        .decode('utf-8', 'replace').splitlines()
    hits = []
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
        # 文本：逐行；JSON：逐值
        try:
            obj = json.loads(t)
            vals = []
            json_strings(obj, vals)
            scope = vals
        except Exception:
            scope = t.split('\n')
        n = 0
        matched = set()
        for v in scope:
            vn = norm(v)
            if not vn:
                continue
            for g in gtnorm_sorted:
                if g in vn:
                    n += 1
                    matched.add(g)
        if n > 0:
            hits.append({'path': p, 'hits': n, 'n_distinct_gt': len(matched)})
    hits.sort(key=lambda r: (-r['hits'], r['path']))
    ge20 = [h for h in hits if h['hits'] >= 20]
    print()
    print('GT-sentence scan on HEAD: hit_paths=%d ge20=%d total=%d'
          % (len(hits), len(ge20), sum(h['hits'] for h in hits)))
    print()
    for h in hits[:40]:
        mark = ' *' if h['hits'] >= 20 else '  '
        print('  %s %-6d %s' % (mark, h['hits'], h['path']))
    doc = {'suite': 'APP-171 s1: GT-sentence scan of HEAD tree',
           'gt_file': GT_JSON,
           'n_gt_sentences_meta': d.get('n_gt_sentences'),
           'n_gt_norm_keys': len(gtnorm_sorted),
           'reviewer': {'n_hit_paths': 54, 'n_hit_paths_ge20': 12},
           'n_hit_paths': len(hits), 'n_ge20': len(ge20),
           'total_hits': sum(h['hits'] for h in hits),
           'hits': hits}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print()
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
