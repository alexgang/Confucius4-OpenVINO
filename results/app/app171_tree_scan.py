#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §1：**扫当前 HEAD 的整棵树**（不只扫 diff）。

reviewer 原文（APP-171 §1）：
  「用 hook 的仓外词表（内容闸）扫 **当前 HEAD 的整棵树**，不只扫 diff。
    reviewer 12-02 实查过：当前 main 里有 54 个路径命中，其中 12 个路径命中
    ≥20 个片段，包括 results/app/app024_* 4 个、app252_app067_gui_arm_evidence、
    app121_asr_app_3mat_* 3 个、c046_loop_guard.py、
    reports/C046_STREAM_GAP_ROOTCAUSE.md、app249_desen_scan_full、
    app551_open1_two_arm；status/ 下的 STATUS.md、STATUS_ARCHIVE_2026-10、
    STATUS.md.c027bak、CORRECTIONS.md、STATUS_APP.md 也有少量命中。
    另外还有 .tmp_recover_app/ 下的 38 个文件。以你扫出来的为准，和这个数对一下，
    差得多就说明原因。」

🔴 **口径与 hook 完全一致**（同一套归一 + 同一套 _MIN_LEN）：
  · 词表：仓外 `shared/redact/meeting_phrases.txt`（APP-170 §2 已补中文参考译文）
  · 归一：`letters()`（只保留字母数字和下划线，转小写）——**键与被检文本同归一**
  · 下限：`_MIN_LEN = 8`（与改写侧 `residual_of()` 一致）
  · 计数：`residual_of()`（JSON 逐值；文本逐行）

🔴 **本脚本是只读的**：只读 HEAD 的 blob（`git show HEAD:<path>`），
  **不改工作树、不改 index、不提交**。
🔴 **RULES §0**：只输出**路径 + 类别 + 命中片段数**，**绝不打印会议原句**。

输出：`results/app/app171_tree_scan.json`（机器可读）
      `status/app171_cleanup_list.md`（reviewer 要的清单；只写路径/类别/命中数）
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
OUT_JSON = os.path.join(REPO, 'results', 'app', 'app171_tree_scan.json')
OUT_MD = os.path.join(REPO, 'status', 'app171_cleanup_list.md')

_MIN_LEN = 8

TEXT_EXT = ('.txt', '.json', '.jsonl', '.md', '.tsv', '.csv', '.log', '.patch',
            '.diff', '.err', '.py', '.sh', '.ps1', '.html', '.out', '.yaml',
            '.yml', '.cfg', '.ini', '.toml', '.xml', '.rst')
BINARY_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.wav', '.zip', '.pyc', '.pdf',
              '.ico', '.woff', '.woff2', '.ttf', '.onnx', '.bin', '.mp4',
              '.ogg', '.mp3', '.flac', '.pdb')

# 🔴 APP-171 §1 的 A/B/C 分类规则（按 reviewer 给的三类）
#   A 删除：results/**、reports/** 里的转写或逐句产物、.tmp_recover_app/、
#           STATUS.md.c027bak 这类备份、以及只用于实验的脚本
#   B 就地脱敏：status/STATUS_APP.md、CORRECTIONS.md、STATUS_ARCHIVE_*、
#               c046_loop_guard.py 这类代码
#   C 不处理：误报
CATEGORIES = ('A', 'B', 'C')


def run(args):
    r = subprocess.run(args, cwd=REPO, capture_output=True)
    return r.returncode, r.stdout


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


def residual_of(text, keys):
    """与 guard 的 residual_of() **逐字一致**。"""
    try:
        obj = json.loads(text)
        vals = []
        json_strings(obj, vals)
        scope = vals
    except Exception:
        scope = text.split('\n')
    n = 0
    for v in scope:
        vl = letters(v)
        for k in keys:
            if k in vl:
                n += 1
    return n


def load_corpus():
    """与 guard 的 load_corpus() **逐字一致**（含键归一 + _MIN_LEN）。"""
    if not os.path.isfile(PHRASE_FILE):
        raise RuntimeError('短语词表缺失：%s' % PHRASE_FILE)
    keys = set()
    with io.open(PHRASE_FILE, encoding='utf-8', errors='replace') as f:
        for ln in f:
            k = ln.strip('\r\n')
            if not k or not k.strip():
                continue
            lk = letters(k)
            if len(lk) >= _MIN_LEN:
                keys.add(lk)
    if not keys:
        raise RuntimeError('短语词表为空（或全部短于下限）：%s' % PHRASE_FILE)
    return sorted(keys, key=len, reverse=True)


def head_files():
    rc, out = run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'])
    assert rc == 0, 'git ls-tree failed'
    return [x for x in out.decode('utf-8', 'replace').splitlines() if x]


def classify(path, n_hit):
    """按 APP-171 §1 给三类。返回 (类别, 理由)。

    A 删除：results/**、reports/** 里的转写或逐句产物、.tmp_recover_app/、
            STATUS.md.c027bak 这类备份、以及只用于实验的脚本
    B 就地脱敏：status/STATUS_APP.md、CORRECTIONS.md、STATUS_ARCHIVE_*、
                c046_loop_guard.py 这类代码（要保留的文件）
    C 不处理：误报
    """
    p = path.replace('\\', '/')
    low = p.lower()
    base = p.rsplit('/', 1)[-1]
    ext = os.path.splitext(base)[1].lower()

    # ── A：明确的备份 / 临时目录 ──
    if '.tmp_recover_app/' in ('/' + low):
        return 'A', 'A：.tmp_recover_app/ 下的备份文件（reviewer 点名）'
    if low.endswith('.c027bak'):
        return 'A', 'A：STATUS.md.c027bak 这类备份（reviewer 点名）'
    if any(seg.startswith('.tmp') for seg in low.split('/')):
        return 'A', 'A：.tmp* 路径段（临时/备份目录）'

    # ── B：status/ 下要保留的文档 ──
    if low.startswith('status/'):
        if low.endswith(('.md', '.txt', '.json')):
            return 'B', 'B：status/ 下要保留的文档（就地脱敏）'
        return 'C', 'C：status/ 下非文本文件（按后缀判定为不可改写的二进制）'

    # ── A：results/ 与 reports/ 里的转写/逐句产物 ──
    if low.startswith('results/') or low.startswith('reports/'):
        # 结论类小文件（reviewer APP-170 §2 的白名单口径）仍可能被当作
        # 「结论类」保留，但只要命中了会议片段就不是干净结论文件 ⇒ 归 A。
        return 'A', 'A：results/ 或 reports/ 下的产物文件'

    # ── 代码：c046_loop_guard.py 这类「要保留的代码」⇒ B ──
    if ext in ('.py', '.sh', '.ps1'):
        return 'B', 'B：仓库内代码文件（就地脱敏）'

    # ── 其余文本文件 ──
    if ext in TEXT_EXT:
        return 'B', 'B：其它文本文件（就地脱敏）'
    return 'C', 'C：二进制/其它后缀（不参与内容扫描）'


def main():
    keys = load_corpus()
    files = head_files()
    doc = {
        'suite': 'APP-171 s1: full HEAD tree scan with hook wordlist',
        'phrases': PHRASE_FILE,
        'n_keys': len(keys),
        'n_head_files': len(files),
        'n_hit_paths': 0,
        'n_hit_paths_ge20': 0,
        'total_hits': 0,
        'by_category': {'A': 0, 'B': 0, 'C': 0},
        'hits': [],
    }
    for path in files:
        base = path.rsplit('/', 1)[-1]
        ext = os.path.splitext(base)[1].lower()
        if ext in BINARY_EXT:
            continue
        rc, blob = run(['git', 'show', 'HEAD:' + path])
        if rc != 0:
            continue
        data = blob
        if b'\0' in data[:8192]:
            continue
        try:
            text = data.decode('utf-8')
        except UnicodeDecodeError:
            continue
        n = residual_of(text, keys)
        if n <= 0:
            continue
        cat, why = classify(path, n)
        doc['hits'].append({'path': path, 'hits': n, 'category': cat, 'why': why})
        doc['n_hit_paths'] += 1
        doc['total_hits'] += n
        if n >= 20:
            doc['n_hit_paths_ge20'] += 1
        doc['by_category'][cat] += 1

    doc['hits'].sort(key=lambda x: (-x['hits'], x['path']))
    with io.open(OUT_JSON, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))

    # ── 清单 md（只写路径/类别/命中数，不写原句）──
    lines = []
    lines.append('# APP-171 §1 清理清单（HEAD 整棵树扫描）')
    lines.append('')
    lines.append('- 扫描对象：**当前 HEAD 的整棵树**（`git ls-tree -r HEAD`），'
                 '不是只扫 diff。')
    lines.append('- 词表：仓外 `%s`（%d 条，**键已归一 + `_MIN_LEN=%d`**）'
                 % (PHRASE_FILE, len(keys), _MIN_LEN))
    lines.append('- 扫描文件数：**%d**；命中路径数：**%d**；'
                 '命中路径中片段数 ≥20 的：**%d**；命中片段总数：**%d**'
                 % (doc['n_head_files'], doc['n_hit_paths'],
                    doc['n_hit_paths_ge20'], doc['total_hits']))
    lines.append('- 分类计数：A=**%d** ／ B=**%d** ／ C=**%d**'
                 % (doc['by_category']['A'], doc['by_category']['B'],
                    doc['by_category']['C']))
    lines.append('- 🔴 **本清单只写路径 / 类别 / 命中片段数，不写任何会议原句**。')
    lines.append('')
    for cat in CATEGORIES:
        sub = [h for h in doc['hits'] if h['category'] == cat]
        lines.append('## %s 类（%d 个路径）' % (cat, len(sub)))
        lines.append('')
        lines.append('| 路径 | 命中片段数 | 理由 |')
        lines.append('|---|---:|---|')
        for h in sub:
            lines.append('| `%s` | %d | %s |' % (h['path'], h['hits'], h['why']))
        lines.append('')
    with io.open(OUT_MD, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines))

    print('n_hit_paths=%d n_ge20=%d total=%d A=%d B=%d C=%d'
          % (doc['n_hit_paths'], doc['n_hit_paths_ge20'], doc['total_hits'],
             doc['by_category']['A'], doc['by_category']['B'],
             doc['by_category']['C']))
    print('out: %s / %s' % (OUT_JSON, OUT_MD))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
