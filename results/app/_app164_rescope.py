#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""APP-164 §2：对 `9ebd3a8..github/main` 的**全部改动**补扫一遍。

🔴 reviewer：就算 APP-161 已按单个目录改写完，也要补扫这一段。有新命中就再改写一次。
🔴 RULES §0：**不打印原句**；只报路径 / 命中条数 / 类别。
🔴 词表用 APP-164 §3 的仓外纯文本 `shared/redact/meeting_phrases.txt`。
"""
import io
import json
import os
import subprocess
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
BASE = '9ebd3a8'
PHRASES = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'
OUT = os.path.join(REPO, 'results', 'app', 'app164_rescope_scan.json')


def run(*args):
    # 兼容两种写法：run('git','x') 与 run(['git','x'])
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        args = tuple(args[0])
    return subprocess.run(args, cwd=REPO, capture_output=True, check=False)


def letters(s):
    """与 hook 的 `letters()` 同口径：大小写/空白归一。"""
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def load_keys():
    if not os.path.isfile(PHRASES):
        raise RuntimeError('词表缺失：%s' % PHRASES)
    ks = [x.strip('\r\n') for x in io.open(PHRASES, encoding='utf-8')
          if x.strip('\r\n')]
    norm = {}
    for k in ks:
        nk = letters(k)
        if len(nk) >= 8:
            norm[nk] = norm.get(nk, 0) + 1
    if not norm:
        raise RuntimeError('词表归一后为空')
    return sorted(norm, key=len, reverse=True)


def json_strings(o, out):
    if isinstance(o, str):
        out.append(o)
    elif isinstance(o, dict):
        for v in o.values():
            json_strings(v, out)
    elif isinstance(o, list):
        for v in o:
            json_strings(v, out)


def hits(data, keys):
    """返回命中条数（**不含内容**）。"""
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        return 0
    if b'\0' in data[:8192]:
        return 0
    try:
        vals = []
        json_strings(json.loads(text), vals)
        scope = vals
    except Exception:
        scope = [text]
    n = 0
    for v in scope:
        vl = letters(v)
        for k in keys:
            if k in vl:
                n += 1
    return n


def main():
    t0 = time.time()
    keys = load_keys()
    commits = [x.strip() for x in
               run('git', 'rev-list', '%s..HEAD' % BASE).stdout.decode(
                   'utf-8', 'ascii').splitlines() if x.strip()]
    print('补扫范围 %s..HEAD：%d 个提交；词表 %d 条（归一后）'
          % (BASE, len(commits), len(keys)))

    hit_paths = {}
    n_changed = 0
    n_blobs = 0
    seen = set()
    for ci, c in enumerate(commits, 1):
        names = [x.strip() for x in
                 run('git', 'diff-tree', '-r', '--no-commit-id',
                     '--name-only', '--diff-filter=ACMR', c).stdout.decode(
                         'utf-8', 'replace').splitlines() if x.strip()]
        n_changed += len(names)
        for p in names:
            key = (c, p)
            if key in seen:
                continue
            seen.add(key)
            _r = run('git', 'show', '%s:%s' % (c, p))
            rc, blob = _r.returncode, _r.stdout
            if rc != 0:
                continue
            n_blobs += 1
            n = hits(blob, keys)
            if n:
                d = hit_paths.setdefault(p, {'path': p, 'n_commits_hit': 0,
                                             'n_hits_total': 0})
                d['n_commits_hit'] += 1
                d['n_hits_total'] += n
        if ci % 50 == 0:
            print('  ...%d/%d 提交，已扫 %d blob' % (ci, len(commits), n_blobs))

    # 当前 HEAD 树上的命中（改写后必须为 0）
    at_head = []
    for p in sorted(hit_paths):
        _r = run('git', 'show', 'HEAD:%s' % p)
        if _r.returncode == 0 and hits(_r.stdout, keys):
            at_head.append(p)

    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'range': '%s..HEAD' % BASE,
        'head': run(['git', 'rev-parse', '--short', 'HEAD']).stdout.decode(
            'ascii').strip(),
        'n_commits': len(commits),
        'n_changed_paths': n_changed,
        'n_blobs_scanned': n_blobs,
        'n_corpus_keys_raw': sum(1 for _ in io.open(PHRASES, encoding='utf-8')),
        'n_corpus_keys_normalized': len(keys),
        'n_hit_paths': len(hit_paths),
        'n_at_head': len(at_head),
        'hit_paths': [hit_paths[k] for k in sorted(hit_paths)],
        'at_head': at_head,
        'elapsed_s': round(time.time() - t0, 1),
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('补扫完成：%d 提交 / %d 改动路径 / %d blob；命中路径 %d；HEAD 命中 %d；耗时 %.1fs'
          % (len(commits), n_changed, n_blobs, len(hit_paths), len(at_head),
             res['elapsed_s']))
    return 0 if len(at_head) == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
