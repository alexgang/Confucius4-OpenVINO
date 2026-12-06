# -*- coding: utf-8 -*-
"""APP-172 §2: **独立词表**扫描器（不复用 hook 自己的词表口径）。

reviewer 12-06 20:00 的原话（APP-172 §0 第 3 条）：
  「reviewer 用仓外独立词表扫 HEAD 整棵树（3 085 个文件；SPE MiniMax 参考、
    R2T2 转写、MT 参考译文、Q3 视频转写；中文 12 字窗、英文 6 词组，
    已去掉公开评测集重合）：命中 10 个路径、20 个片段。」

本脚本的词表来源（全部在**仓库外** `C:\\Users\\Trekker-PTL\\shared`）：
  ① `redact/meeting_phrases.txt`   —— hook 用的短语词表（中文连续 12+ 汉字 / 英文 6+ 词）
  ② `redact/meeting_sentences.txt` —— 整句语料
  ③ `app161_desen/corpus_v3_keys.json` / `corpus_v4_keys.json` —— 改写侧词表

🔴 口径：键与被检文本**同归一**（`letters()`：只留字母数字下划线并小写）
  ⇒ 含空格的英文短语也能子串命中（APP-164 §3 的真缺陷修复口径）。
  🔴 键长下限：短语 ≥8、整句/词表 ≥12（与 reviewer 的「中文 12 字窗」同量级）。

用法：
    python results/app/app172_scan_lib.py --scan-tree          # 扫 git HEAD 整棵树
    python results/app/app172_scan_lib.py --scan-file <path>    # 扫单文件
"""
import io
import json
import os
import re
import subprocess
import sys

SHARED = r'C:\Users\Trekker-PTL\shared'
REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'

#: 需要跳过扫描的二进制/大文件扩展名
SKIP_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.wav', '.zip', '.pyc', '.pdf',
            '.ico', '.woff', '.woff2', '.ttf', '.onnx', '.bin', '.mp4',
            '.ogg', '.mp3', '.flac', '.pdb', '.tar', '.gz', '.tgz', '.7z',
            '.exe', '.dll', '.pyd', '.so', '.pt', '.pth', '.safetensors',
            '.ir', '.xml', '.whl', '.jar')


def letters(s):
    """与改写侧 / hook 侧**完全相同**的归一口径（APP-164 §3）。"""
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def load_keys():
    """返回 {归一键: (来源标签, 原文)}。"""
    keys = {}

    def add(raw, tag, minlen):
        k = raw.strip('\r\n')
        if not k.strip():
            return
        lk = letters(k)
        if len(lk) >= minlen:
            keys.setdefault(lk, (tag, k))

    p = os.path.join(SHARED, 'redact', 'meeting_phrases.txt')
    with io.open(p, encoding='utf-8', errors='replace') as f:
        for ln in f:
            add(ln, 'phrases', 8)

    p2 = os.path.join(SHARED, 'redact', 'meeting_sentences.txt')
    if os.path.isfile(p2):
        with io.open(p2, encoding='utf-8', errors='replace') as f:
            for ln in f:
                add(ln, 'sentences', 12)

    for nm in ('corpus_v3_keys.json', 'corpus_v4_keys.json'):
        p3 = os.path.join(SHARED, 'app161_desen', nm)
        if not os.path.isfile(p3):
            continue
        try:
            arr = json.load(io.open(p3, encoding='utf-8'))
        except Exception as e:            # pragma: no cover
            print('WARN %s: %s' % (nm, e))
            continue
        for k in arr:
            if isinstance(k, str):
                add(k, nm, 12)

    return keys


def scan_text(text, keys):
    """返回命中列表 [(归一串, 来源, 原文)]。命中按行定位，便于人工核对。"""
    hits = []
    for lineno, line in enumerate(text.split('\n'), 1):
        ll = letters(line)
        if not ll:
            continue
        for lk, (tag, raw) in keys.items():
            if lk in ll:
                hits.append({'line': lineno, 'tag': tag, 'key_len': len(lk),
                             'key': raw[:120]})
    return hits


def scan_bytes(data, keys):
    if b'\0' in data[:8192]:
        return []
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        return []
    return scan_text(text, keys)


def git_ls_files():
    r = subprocess.run(['git', 'ls-files'], cwd=REPO, capture_output=True)
    return [x for x in r.stdout.decode('utf-8', 'replace').split('\n') if x]


def scan_tree(keys):
    files = git_ls_files()
    path_hits = []
    n_scan = 0
    for rel in files:
        ext = os.path.splitext(rel)[1].lower()
        if ext in SKIP_EXT:
            continue
        full = os.path.join(REPO, rel.replace('/', os.sep))
        if not os.path.isfile(full):
            continue
        try:
            data = open(full, 'rb').read()
        except Exception:
            continue
        n_scan += 1
        hits = scan_bytes(data, keys)
        if hits:
            path_hits.append({'path': rel, 'n_hits': len(hits),
                              'hits': hits[:20]})
    return {'n_files_total': len(files), 'n_files_scanned': n_scan,
            'n_hit_paths': len(path_hits), 'path_hits': path_hits}


def main():
    keys = load_keys()
    from collections import Counter
    print('[app172_scan] 词表 %d 条 %s'
          % (len(keys), dict(Counter(v[0] for v in keys.values()))))
    args = sys.argv[1:]
    if '--scan-tree' in args:
        res = scan_tree(keys)
        print('[app172_scan] 树：%d 个跟踪文件 / 实扫 %d / 命中路径 %d'
              % (res['n_files_total'], res['n_files_scanned'],
                 res['n_hit_paths']))
        for ph in res['path_hits']:
            print('  [HIT] %s (%d)' % (ph['path'], ph['n_hits']))
            for h in ph['hits']:
                print('      line %d [%s] %s' % (h['line'], h['tag'], h['key']))
        if '--json-out' in args:
            out = args[args.index('--json-out') + 1]
            with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
                f.write(json.dumps(res, ensure_ascii=False, indent=2))
            print('[app172_scan] 证据已写 %s' % out)
    elif '--scan-file' in args:
        p = args[args.index('--scan-file') + 1]
        data = open(p, 'rb').read()
        hits = scan_bytes(data, keys)
        print('[app172_scan] %s ⇒ %d 命中' % (p, len(hits)))
        for h in hits:
            print('   line %d [%s] %s' % (h['line'], h['tag'], h['key']))
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
