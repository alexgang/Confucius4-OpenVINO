# -*- coding: utf-8 -*-
"""APP-172 §2：**逐条定位**残留会议片段（把扫描命中落到「行 + 片段 + 是否真片段」）。

用法：
    python results/app/app172_locate.py                 # 扫全树，逐条列
    python results/app/app172_locate.py --path <relpath> # 只看某个文件
"""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app172_slide_scan as S   # noqa: E402

REPO = S.REPO


def hits_for(rel, keys):
    full = os.path.join(REPO, rel.replace('/', os.sep))
    if not os.path.isfile(full):
        return []
    data = open(full, 'rb').read()
    return S.scan_bytes(data, keys)


def main():
    corpus, missing = S.load_corpus_texts()
    keys = S.build_keys(corpus)
    print('[locate] 语料源 %d ⇒ 滑窗键 %d' % (len(corpus), len(keys)))

    only = None
    if '--path' in sys.argv:
        only = sys.argv[sys.argv.index('--path') + 1]

    files = S.git_ls_files()
    if only:
        files = [f for f in files if f == only or f.endswith(only)]

    n_path = 0
    n_frag = 0
    report = []
    for rel in files:
        ext = os.path.splitext(rel)[1].lower()
        if ext in S.SKIP_EXT:
            continue
        hs = hits_for(rel, keys)
        if not hs:
            continue
        n_path += 1
        n_frag += len(hs)
        # 合并同一行的多个重叠片段 → 取最长的
        byline = {}
        for h in hs:
            byline.setdefault(h['line'], []).append(h['key'])
        lines = []
        for ln in sorted(byline):
            ks = sorted(byline[ln], key=len, reverse=True)
            lines.append({'line': ln, 'n_frag': len(ks),
                          'longest_key': ks[0][:120], 'keys': ks[:5]})
        report.append({'path': rel, 'n_lines': len(lines), 'lines': lines})
        print('\n[HIT] %s  (%d 行 / %d 片段)' % (rel, len(lines), len(hs)))
        for l in lines:
            print('   L%-6d %s' % (l['line'], l['longest_key']))

    print('\n[locate] 合计：命中路径 %d / 片段 %d' % (n_path, n_frag))
    if '--json-out' in sys.argv:
        out = sys.argv[sys.argv.index('--json-out') + 1]
        with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'n_hit_paths': n_path, 'n_fragments': n_frag,
                                'n_keys': len(keys), 'report': report},
                               ensure_ascii=False, indent=2))
        print('[locate] 证据已写 %s' % out)


if __name__ == '__main__':
    main()
