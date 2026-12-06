#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**收口 84 vs 54 的差异**（已定位「片段」＝词级 shingle）。

已实证：shingle(N=5) 在 reviewer 点名的 **12 个 ≥20 路径上 12/12 全中，零漏**；
而 hook 的短语口径只中 7 个 ⇒ **口径已对齐**。

剩下 84（shingle 全树命中路径）vs reviewer 的 54 的差：
本脚本测三个最可能的成因：
  V1 **版本**：reviewer 12-02 实查的是当时的 main（`56d71d0b`）⇒ 同一 shingle 口径重跑该版本
  V2 **语料**：reviewer 用的是**源转写**（SPE/QGS）本身，不是短语/句级派生表
  V3 **范围**：reviewer 排除了某些目录（status/archive/ 等）

同时输出 **shingle ⊇ phrase** 的包含关系 ⇒ 若成立 ⇒ 用 shingle 口径当**超集**清理，
              既满足 reviewer 的 12/12，又能保证 hook 的 22 个一个不漏。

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
OUT = os.path.join(REPO, 'results', 'app', 'app171_shingle_variants.json')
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


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def phrase_keys():
    ks = set()
    for ln in io.open(PHRASE_FILE, encoding='utf-8', errors='replace'):
        k = ln.strip('\r\n')
        if not k.strip():
            continue
        lk = letters(k)
        if len(lk) >= 8:
            ks.add(lk)
    return ks


def corpus_shingles():
    tok = []
    for p in (PHRASE_FILE, SENT_FILE):
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if s.strip():
                tok.extend(tokens(s))
    return set(' '.join(tok[i:i + N]) for i in range(len(tok) - N + 1))


def scan(rev, corp_sh, keys):
    files = subprocess.run(['git', 'ls-tree', '-r', '--name-only', rev],
                           cwd=REPO, capture_output=True).stdout \
        .decode('utf-8', 'replace').splitlines()
    sh_rows, ph_rows = [], []
    for p in files:
        if not p.strip():
            continue
        b = subprocess.run(['git', 'show', rev + ':' + p], cwd=REPO,
                           capture_output=True).stdout
        if not b or b'\0' in b[:8192]:
            continue
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            continue
        ts = tokens(t)
        sh = set(' '.join(ts[i:i + N]) for i in range(len(ts) - N + 1))
        nsh = len(sh & corp_sh)
        if nsh:
            sh_rows.append({'path': p, 'hits': nsh})
        try:
            obj = json.loads(t)
            vals = []

            def js(o):
                if isinstance(o, str):
                    vals.append(o)
                elif isinstance(o, list):
                    for x in o:
                        js(x)
                elif isinstance(o, dict):
                    for v in o.values():
                        js(v)
            js(obj)
            scope = vals
        except Exception:
            scope = t.split('\n')
        nph = 0
        for v in scope:
            vl = letters(v)
            for k in keys:
                if k in vl:
                    nph += 1
        if nph:
            ph_rows.append({'path': p, 'hits': nph})
    return sh_rows, ph_rows


def main():
    corp_sh = corpus_shingles()
    keys = phrase_keys()
    print('corpus shingles N=%d: %d' % (N, len(corp_sh)), flush=True)
    doc = {'suite': 'APP-171 s1: shingle variants (54 vs 84)', 'n': N}
    for rev in ('56d71d0b', 'HEAD'):
        sh_rows, ph_rows = scan(rev, corp_sh, keys)
        sh_rows.sort(key=lambda r: (-r['hits'], r['path']))
        ge20 = [r for r in sh_rows if r['hits'] >= 20]
        tmp = [r for r in sh_rows if r['path'].startswith('.tmp_recover_app/')]
        non_tmp = [r for r in sh_rows if not r['path'].startswith('.tmp_recover_app/')]
        print()
        print('rev=%-10s shingle: hit_paths=%-4d ge20=%-4d (tmp %d + 非tmp %d)'
              % (rev, len(sh_rows), len(ge20), len(tmp), len(non_tmp)))
        print('           phrase : hit_paths=%d' % len(ph_rows))
        # V3：排除 status/archive/ 等
        for excl, lbl in ((('status/archive/',), '排除 status/archive/'),
                          (('status/archive/', 'reports/'), '排除 status/archive+reports/'),
                          (('results/', 'reports/', 'status/'), '只留代码/根')):
            keep = [r for r in sh_rows
                    if not r['path'].startswith(excl)]
            k20 = [r for r in keep if r['hits'] >= 20]
            print('           %-24s hit_paths=%-4d ge20=%-4d'
                  % (lbl, len(keep), len(k20)))
        if rev == 'HEAD':
            # 包含关系：phrase ⊆ shingle ?
            shp = set(r['path'] for r in sh_rows)
            php = set(r['path'] for r in ph_rows)
            print()
            print('   phrase 命中 %d 个路径；shingle 命中 %d 个路径'
                  % (len(php), len(shp)))
            print('   phrase ⊆ shingle ? %s（phrase 独有 %d 个）'
                  % (php <= shp, len(php - shp)))
            if php - shp:
                print('     phrase 独有：%s' % sorted(php - shp))
            doc['head'] = {
                'sh_rows': sh_rows, 'ph_rows': ph_rows,
                'phrase_subset_of_shingle': bool(php <= shp),
                'phrase_only': sorted(php - shp),
            }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print()
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
