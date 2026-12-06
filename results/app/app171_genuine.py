# -*- coding: utf-8 -*-
"""APP-171 §2：**真命中 vs 巧合 n-gram 碰撞**的可复核判别器。

## 为什么需要它
shingle(N=5) 口径下，一个**只命中 5 个词**的短窗口，既可能是
「真会议原句」，也可能只是「合成测试夹具恰好与会议语料撞了 5 个词」。
两者处理方式完全不同：
  · 真原句 ⇒ 必须就地脱敏（换 `〔会议片段已移除〕`）；
  · 巧合碰撞 ⇒ **不能改**（改了会把断言/夹具改坏，且它本来就不是会议内容）
    ⇒ 归 C 类「误报」并写明理由。

## 判据（可证伪、可复核）
对每个命中行，算它与语料**最长连续重合的词数** `max_overlap`：
  · `max_overlap` 大 ⇒ 是一整段真原句（长引用）；
  · `max_overlap` 小（只有几词）⇒ 巧合碰撞。

阈值取 **8 词**（≥8 词连续重合已足以判定为「引用了会议原句」；
≤7 词视作偶然重叠）。阈值写在常量里，可由 reviewer 调整后复跑。

🔴 只输出：路径 / 行号 / 最长重合词数 / 该行是否被引用（断言耦合）。
   **不打印会议原句**。
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
REDACT = r'C:\Users\Trekker-PTL\shared\redact'
SCAN = os.path.join(REPO, 'results', 'app', 'app171_final_scan.json')
OUT = os.path.join(REPO, 'results', 'app', 'app171_genuine.json')

MAX_N = 40
MIN_N = 4
OVERLAP_THRESHOLD = 8

TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')


def tokens(text):
    out = []
    for m in TOKEN_RE.finditer(text.lower()):
        t = m.group(0)
        if CJK_RE.search(t):
            # 中文：12 字滑窗（与语料构造同口径）
            for i in range(0, max(1, len(t) - 11)):
                out.append(t[i:i + 12])
        else:
            out.append(t)
    return out


def load_corpus_ngrams():
    """返回 {n: set(ngram)}，n 从 MIN_N..MAX_N。"""
    corpus_lines = []
    for name in ('meeting_phrases.txt', 'meeting_sentences.txt'):
        p = os.path.join(REDACT, name)
        if not os.path.isfile(p):
            continue
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if s.strip():
                corpus_lines.append(tokens(s))
    grams = {n: set() for n in range(MIN_N, MAX_N + 1)}
    for toks in corpus_lines:
        L = len(toks)
        for n in range(MIN_N, MAX_N + 1):
            if L < n:
                break
            g = grams[n]
            for i in range(L - n + 1):
                g.add(' '.join(toks[i:i + n]))
    return grams, len(corpus_lines)


def max_overlap(line_toks, grams):
    """返回与语料最长连续重合的词数。"""
    L = len(line_toks)
    best = 0
    for n in range(min(MAX_N, L), MIN_N - 1, -1):
        g = grams[n]
        hit = False
        for i in range(L - n + 1):
            if ' '.join(line_toks[i:i + n]) in g:
                hit = True
                break
        if hit:
            best = n
            break
    return best


def main():
    grams, n_corpus_lines = load_corpus_ngrams()
    print('n_corpus_lines', n_corpus_lines, 'ngram_sizes',
          {n: len(g) for n, g in grams.items() if n in (5, 8, 10, 20, 40)})
    scan = json.load(io.open(SCAN, encoding='utf-8'))
    rows = [r for r in scan['rows'] if r['category'] in ('B', 'C')]
    doc = {'suite': 'APP-171 s2 genuine-vs-collision discriminator',
           'overlap_threshold': OVERLAP_THRESHOLD,
           'min_n': MIN_N, 'max_n': MAX_N,
           'n_corpus_lines': n_corpus_lines,
           'files': []}
    n_genuine = 0
    n_collision = 0
    for r in rows:
        p = os.path.join(REPO, r['path'].replace('/', os.sep))
        if not os.path.isfile(p):
            continue
        text = io.open(p, encoding='utf-8', errors='replace').read()
        hits = []
        for i, ln in enumerate(text.split('\n'), 1):
            if not ln.strip():
                continue
            ov = max_overlap(tokens(ln), grams)
            if ov >= MIN_N:
                hits.append({'line': i, 'max_overlap': ov,
                             'genuine': ov >= OVERLAP_THRESHOLD,
                             'line_len': len(ln.encode('utf-8'))})
        n_g = sum(1 for h in hits if h['genuine'])
        n_c = len(hits) - n_g
        n_genuine += n_g
        n_collision += n_c
        doc['files'].append({'path': r['path'], 'category': r['category'],
                             'n_hit_lines': len(hits),
                             'n_genuine_lines': n_g,
                             'n_collision_lines': n_c,
                             'hits': hits})
        print('%-58s %s lines=%-3d genuine=%-3d collision=%-3d'
              % (r['path'], r['category'], len(hits), n_g, n_c))
    doc['n_genuine_lines'] = n_genuine
    doc['n_collision_lines'] = n_collision
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('TOTAL genuine_lines=%d collision_lines=%d' % (n_genuine, n_collision))
    print('wrote', OUT)


if __name__ == '__main__':
    main()
