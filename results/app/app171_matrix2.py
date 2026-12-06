# -*- coding: utf-8 -*-
"""APP-171 §1：修正版对账矩阵 —— 穷举 (词表 × n-gram 阶数 × 计数单位 × 扫描范围)，
找出能**同时**复现 reviewer 的「54 路径 / 12 个 ≥20」的口径组合。

🔴 v2 修正：v1 用 `len(next(iter(grams)))` 反推 n（那是**字符数**不是词数）
   ⇒ 全部 0 命中（**假 FAIL**，判据缺陷非事实）⇒ 改为显式传 n。

范围：
  · HEAD   ＝ 只扫 `git ls-tree -r HEAD`（提交进仓库的）
  · WORK   ＝ HEAD + 未跟踪文件（工作树全貌）
  · REV    ＝ reviewer 12-02 实查时的 main（56d71d0b）

🔴 只输出计数，不打印会议原句。
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
REDACT = r'C:\Users\Trekker-PTL\shared\redact'
OUT = os.path.join(REPO, 'results', 'app', 'app171_matrix2.json')
REV = '56d71d0b'
TARGET_HIT = 54
TARGET_GE20 = 12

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


def corpus_lines(name):
    p = os.path.join(REDACT, name)
    out = []
    if not os.path.isfile(p):
        return out
    for ln in io.open(p, encoding='utf-8', errors='replace'):
        s = ln.strip('\r\n')
        if s.strip():
            out.append(tokens(s))
    return out


def build_grams(lines, n):
    g = set()
    for toks in lines:
        L = len(toks)
        for i in range(L - n + 1):
            g.add(' '.join(toks[i:i + n]))
    return g


def git_texts(rev=None):
    """取一棵树的全部可解码文本。rev=None ⇒ 工作树（tracked + untracked）。"""
    out = {}
    if rev:
        names = subprocess.run(['git', 'ls-tree', '-r', '--name-only', rev],
                               cwd=REPO, capture_output=True,
                               text=True).stdout.split('\n')
        for f in [x for x in names if x.strip()]:
            b = subprocess.run(['git', 'show', rev + ':' + f], cwd=REPO,
                               capture_output=True).stdout
            if b'\0' in b[:8192]:
                continue
            try:
                out[f] = b.decode('utf-8')
            except UnicodeDecodeError:
                pass
        return out
    names = subprocess.run(['git', 'ls-files'], cwd=REPO,
                           capture_output=True, text=True).stdout.split('\n')
    extra = subprocess.run(['git', 'ls-files', '--others', '--exclude-standard'],
                            cwd=REPO, capture_output=True,
                            text=True).stdout.split('\n')
    for f in [x for x in sorted(set(names + extra)) if x.strip()]:
        p = os.path.join(REPO, f.replace('/', os.sep))
        if not os.path.isfile(p):
            continue
        try:
            b = open(p, 'rb').read()
        except OSError:
            continue
        if b'\0' in b[:8192]:
            continue
        try:
            out[f] = b.decode('utf-8')
        except UnicodeDecodeError:
            pass
    return out


def count(text, grams, n, unit):
    if unit == 'distinct_file':
        t = tokens(text)
        return len(set(' '.join(t[i:i + n]) for i in range(len(t) - n + 1))
                   & grams) if len(t) >= n else 0
    if unit == 'occ_file':
        t = tokens(text)
        return sum(1 for i in range(len(t) - n + 1)
                   if ' '.join(t[i:i + n]) in grams) if len(t) >= n else 0
    if unit == 'distinct_line':
        tot = 0
        for ln in text.split('\n'):
            t = tokens(ln)
            if len(t) < n:
                continue
            tot += len(set(' '.join(t[i:i + n]) for i in range(len(t) - n + 1))
                       & grams)
        return tot
    if unit == 'occ_line':
        tot = 0
        for ln in text.split('\n'):
            t = tokens(ln)
            if len(t) < n:
                continue
            tot += sum(1 for i in range(len(t) - n + 1)
                       if ' '.join(t[i:i + n]) in grams)
        return tot
    raise ValueError(unit)


def main():
    corpora = {}
    for name, key in (('meeting_phrases.txt', 'phrases'),
                       ('meeting_sentences.txt', 'sentences'),
                       ('meeting_phrases.txt.app165.bak', 'phrases_1202'),
                       ('meeting_phrases.txt.app170.bak', 'phrases_1204')):
        corpora[key] = corpus_lines(name)
    corpora['union'] = corpora['phrases'] + corpora['sentences']

    trees = {'HEAD': git_texts(None), 'REV_56d71d0b': git_texts(REV)}
    for k, v in trees.items():
        print('tree', k, 'n_texts', len(v))

    results = []
    for tname, texts in trees.items():
        for cname, lines in corpora.items():
            if not lines:
                continue
            for n in (3, 4, 5, 6, 8):
                grams = build_grams(lines, n)
                if not grams:
                    continue
                for unit in ('distinct_file', 'occ_file', 'distinct_line',
                             'occ_line'):
                    hits = []
                    for f, t in texts.items():
                        c = count(t, grams, n, unit)
                        if c:
                            hits.append((c, f))
                    ge20 = [f for c, f in hits if c >= 20]
                    rec = {'tree': tname, 'corpus': cname, 'n': n,
                           'unit': unit, 'n_hit_paths': len(hits),
                           'n_ge20': len(ge20)}
                    results.append(rec)
                    flag = ''
                    if len(hits) == TARGET_HIT and len(ge20) == TARGET_GE20:
                        flag = '   <<<< EXACT 54/12'
                    elif len(hits) == TARGET_HIT or len(ge20) == TARGET_GE20:
                        flag = '   <<< HALF'
                    print('tree=%-14s corpus=%-14s n=%d unit=%-14s hit=%-4d ge20=%-3d%s'
                          % (tname, cname, n, unit, len(hits), len(ge20), flag))
    doc = {'suite': 'APP-171 s1 reconciliation matrix v2',
           'target_hit_paths': TARGET_HIT, 'target_ge20': TARGET_GE20,
           'results': results}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
