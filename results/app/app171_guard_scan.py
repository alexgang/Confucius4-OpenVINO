# -*- coding: utf-8 -*-
"""APP-171 §3 验收扫描：**用 hook 自己的词表与判据**扫 HEAD 整棵树 / 工作树。

## 为什么不用 shingle 口径做验收
reviewer §3 的验收原文是「**用同一词表**扫一次 HEAD 整棵树：命中数为 0，
或者只剩 C 类」⇒「同一词表」＝ **hook 的仓外词表**（`meeting_phrases.txt`），
且 hook 的判据是 **letters-only 归一 + `_MIN_LEN=8`**（与改写侧同口径）。
⇒ 验收必须直接调用 `app163_commit_guard` 的 `load_corpus()` / `residual_of()`，
不能自造口径（否则会出现「自己扫自己说通过、hook 却阻断」的矛盾）。

## 两种扫描对象
  `--mode head`  ⇒ 扫 `HEAD` 树的每个 blob（提交后的验收用）；
  `--mode work`  ⇒ 扫工作树的每个**已跟踪**文件（提交前的预验收用）。

🔴 只输出路径 / 行号 / 命中数，**不打印会议原句**。
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
sys.path.insert(0, os.path.join(REPO, 'results', 'app'))
import app163_commit_guard as G  # noqa: E402

OUT = os.path.join(REPO, 'results', 'app', 'app171_guard_scan.json')


def sh(*a):
    return subprocess.run(a, cwd=REPO, capture_output=True, text=True).stdout


def tracked():
    return [f for f in sh('git', 'ls-files').split('\n') if f.strip()]


def scan_text(text, keys):
    """逐行找 hook 命中行（JSON 文件按值扫，与 hook 的 residual_of 同口径）。"""
    hits = []
    try:
        obj = json.loads(text)
        vals = []
        G.json_strings(obj, vals)
        scope = vals
    except Exception:
        scope = text.split('\n')
    for i, v in enumerate(scope, 1):
        vl = G.letters(v)
        for k in keys:
            if k in vl:
                hits.append((i, len(k)))
                break
    return hits


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'work'
    keys, _ = G.load_corpus()
    rows = []
    if mode == 'head':
        files = [f for f in sh('git', 'ls-tree', '-r', '--name-only', 'HEAD').split('\n')
                 if f.strip()]
    else:
        files = tracked()

    for f in files:
        if mode == 'head':
            b = subprocess.run(['git', 'show', 'HEAD:' + f], cwd=REPO,
                               capture_output=True).stdout
            if b'\0' in b[:8192]:
                continue
            try:
                text = b.decode('utf-8')
            except UnicodeDecodeError:
                continue
        else:
            p = os.path.join(REPO, f.replace('/', os.sep))
            if not os.path.isfile(p):
                continue
            try:
                text = io.open(p, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
        hits = scan_text(text, keys)
        if hits:
            rows.append({'path': f, 'n_hit_lines': len(hits),
                         'lines': [h[0] for h in hits][:20]})

    rows.sort(key=lambda r: (-r['n_hit_lines'], r['path']))
    doc = {'suite': 'APP-171 s3 acceptance scan (hook wordlist + hook criterion)',
           'mode': mode, 'n_phrase_keys': len(keys),
           'n_files_scanned': len(files),
           'n_hit_paths': len(rows),
           'rows': rows}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('mode=%s n_keys=%d n_files=%d n_hit_paths=%d'
          % (mode, len(keys), len(files), len(rows)))
    for r in rows:
        print('  %-60s n_lines=%-3d %s' % (r['path'], r['n_hit_lines'],
                                            r['lines'][:8]))
    print('wrote', OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
