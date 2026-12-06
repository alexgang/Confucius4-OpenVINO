#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**差异来源定位（第二轮）**。

已确认：三种计数单位（scope 级 / 出现次数级 / 全文出现次数级）在 HEAD 上
都得到 **22 路径 / 7 个 ≥20** ⇒ 差异**不是**计数单位造成的。

本轮测两个更可能的来源：
  H1 **扫描对象**：HEAD（已提交树） vs **工作树**（含未跟踪的 results/、reports/ 产物）
  H2 **命中粒度**：scope（JSON 逐值 / 文本逐行） vs **片段级**
     （片段 = 按中文/英文标点切出的子句 ⇒ 更接近 reviewer 说的「片段」）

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
OUT = os.path.join(REPO, 'results', 'app', 'app171_delta_hypothesis.json')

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

TEXT_EXT = ('.txt', '.json', '.jsonl', '.md', '.tsv', '.csv', '.log', '.patch',
            '.diff', '.err', '.py', '.sh', '.ps1', '.html', '.out', '.yaml',
            '.yml', '.cfg', '.ini', '.toml', '.xml', '.rst')
BINARY_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.wav', '.zip', '.pyc', '.pdf',
              '.ico', '.woff', '.woff2', '.ttf', '.onnx', '.bin', '.mp4',
              '.ogg', '.mp3', '.flac', '.pdb')

MIN_LEN = 8
#: 片段切分：中文/英文标点 + 换行
FRAG_SPLIT = re.compile(r'[。！？；，\n\r.!?;]+')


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


def scope_units(text):
    try:
        obj = json.loads(text)
        vals = []
        json_strings(obj, vals)
        return vals
    except Exception:
        return text.split('\n')


def frag_units(text):
    """片段级：整篇按标点切句 ⇒ 一句话算一个「片段」。"""
    out = []
    for line in text.split('\n'):
        for f in FRAG_SPLIT.split(line):
            if f and f.strip():
                out.append(f)
    return out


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


def count(text, keys, units):
    n = 0
    for v in units(text):
        vl = letters(v)
        for k in keys:
            if k in vl:
                n += 1
    return n


def scan_tree(keys, worktree: bool):
    """worktree=True ⇒ 扫磁盘上的工作树（**排除 .git**）；否则扫 HEAD。"""
    hits = {}
    if worktree:
        for root, dirs, files in os.walk(REPO):
            dirs[:] = [d for d in dirs if d != '.git'
                       and not d.startswith('.workbuddy')]
            for f in files:
                p = os.path.join(root, f)
                rel = os.path.relpath(p, REPO).replace('\\', '/')
                ext = os.path.splitext(f)[1].lower()
                if ext in BINARY_EXT:
                    continue
                try:
                    if os.path.getsize(p) > 8 * 1024 * 1024:
                        continue
                    b = open(p, 'rb').read()
                except OSError:
                    continue
                if b'\0' in b[:8192]:
                    continue
                try:
                    t = b.decode('utf-8')
                except UnicodeDecodeError:
                    continue
                hits[rel] = t
    else:
        files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                               cwd=REPO, capture_output=True).stdout \
            .decode('utf-8', 'replace').splitlines()
        for p in files:
            if not p.strip():
                continue
            ext = os.path.splitext(p)[1].lower()
            if ext in BINARY_EXT:
                continue
            b = subprocess.run(['git', 'show', 'HEAD:' + p], cwd=REPO,
                               capture_output=True).stdout
            if not b or b'\0' in b[:8192]:
                continue
            try:
                t = b.decode('utf-8')
            except UnicodeDecodeError:
                continue
            hits[p] = t
    return hits


def main():
    keys = load_keys()
    doc = {'suite': 'APP-171 s1 delta hypothesis round 2',
           'n_keys': len(keys),
           'reviewer': {'n_hit_paths': 54, 'n_hit_paths_ge20': 12,
                        'ge20_paths': REVIEWER_GE20},
           'runs': []}
    for worktree in (False, True):
        tree = scan_tree(keys, worktree)
        for unit_name, unit_fn in (('scope', scope_units), ('fragment', frag_units)):
            rows = []
            for p, t in tree.items():
                n = count(t, keys, unit_fn)
                if n > 0:
                    rows.append({'path': p, 'hits': n})
            rows.sort(key=lambda r: (-r['hits'], r['path']))
            names20 = set(r['path'] for r in rows if r['hits'] >= 20)
            want = set(REVIEWER_GE20)
            r = {'source': 'worktree' if worktree else 'HEAD',
                 'unit': unit_name,
                 'n_files_scanned': len(tree),
                 'n_hit_paths': len(rows),
                 'n_ge20': len(names20),
                 'n_ge20_matching_reviewer': len(names20 & want),
                 'reviewer_only_ge20': sorted(want - names20),
                 'total_hits': sum(r['hits'] for r in rows),
                 'rows': rows[:120]}
            doc['runs'].append(r)
            print('%-9s %-9s files=%-6d hit_paths=%-4d ge20=%-3d match=%-3d'
                  % (r['source'], r['unit'], r['n_files_scanned'],
                     r['n_hit_paths'], r['n_ge20'], r['n_ge20_matching_reviewer']),
                  flush=True)
            if r['reviewer_only_ge20']:
                print('    reviewer_only_ge20: %s' % (r['reviewer_only_ge20'],))
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
