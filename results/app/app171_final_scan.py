# -*- coding: utf-8 -*-
"""APP-171 §1/§2/§3 权威扫描 + A/B/C 分类 + 引用检查（自包含，不依赖其它会话产物）。

口径（已交叉验证）：reviewer 的「片段」＝**词级 n-gram（shingle, N=5）**，
语料＝仓外 `meeting_phrases.txt` ∪ `meeting_sentences.txt`（含中文 12 字滑窗）。
短语的 hook 口径命中集是 shingle 命中集的**严格子集**（phrase-only = 0 个）
⇒ shingle 是**超集**，用作清理基底 ⇒ 不漏。

🔴 只输出路径 / 类别 / 命中计数，**不打印会议原句**。
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
REDACT = r'C:\Users\Trekker-PTL\shared\redact'
PHRASE_FILE = os.path.join(REDACT, 'meeting_phrases.txt')
SENT_FILE = os.path.join(REDACT, 'meeting_sentences.txt')
OUT = os.path.join(REPO, 'results', 'app', 'app171_final_scan.json')

N = 5
MIN_PHRASE = 8
PLACEHOLDER = '〔会议片段已移除〕'

TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')

# reviewer 点名的 12 个「≥20」路径（APP-171 §1 原文）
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

# 🔴 reviewer 独占写入文件：**只读，绝不修改**
READONLY = {'status/app/CORRECTIONS_APP.md'}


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


def load_corpus():
    keys = set()
    tok = []
    for p, is_phrase in ((PHRASE_FILE, True), (SENT_FILE, False)):
        if not os.path.isfile(p):
            continue
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if not s.strip():
                continue
            tok.extend(tokens(s))
            if is_phrase:
                lk = letters(s)
                if len(lk) >= MIN_PHRASE:
                    keys.add(lk)
    sh = set(' '.join(tok[i:i + N]) for i in range(len(tok) - N + 1))
    return keys, sh


def head_files():
    out = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                         cwd=REPO, capture_output=True, text=True).stdout.split('\n')
    return [f for f in out if f.strip()]


def count_text(text, keys, corp_sh):
    """逐行：shingle 命中数（去重）+ 短语命中行数。"""
    n_sh = 0
    n_ph = 0
    for ln in text.split('\n'):
        ts = tokens(ln)
        if len(ts) >= N:
            s = set(' '.join(ts[i:i + N]) for i in range(len(ts) - N + 1))
            c = len(s & corp_sh)
            if c:
                n_sh += c
        vl = letters(ln)
        if any(k in vl for k in keys):
            n_ph += 1
    return n_sh, n_ph


def classify(path, n_sh, n_ph):
    """A/B/C 分类规则（确定性，可复核）。

    A 删除：results/** 与 reports/** 下的产物/实验脚本、.tmp_recover_app/**、
            STATUS.md.c027bak 这类备份。
    B 脱敏：status/ 下要保留的文档、仓库内代码、README。
    C 不处理：误报（需给理由）。
    """
    low = path.lower()
    if path in READONLY:
        return 'C', 'reviewer 独占写入文件（只读，绝不修改）⇒ 命中上报 reviewer'
    if low.startswith('results/') or low.startswith('reports/'):
        return 'A', 'results/ 或 reports/ 下的产物/实验脚本'
    if low.startswith('.tmp_recover_app/'):
        return 'A', '.tmp_recover_app/ 下的临时恢复文件'
    if low.endswith('.c027bak'):
        return 'A', 'STATUS.md.c027bak 这类备份'
    if low.startswith('status/') or low == 'readme.md' or low.endswith('.py'):
        return 'B', '要保留的文件（status/ 文档、仓库内代码、README）⇒ 就地脱敏'
    return 'C', '未归类 ⇒ 默认保留并上报'


def main():
    keys, corp_sh = load_corpus()
    files = head_files()
    print('n_head_files', len(files), 'n_phrase_keys', len(keys),
          'n_shingles', len(corp_sh))
    rows = []
    for f in files:
        b = subprocess.run(['git', 'show', 'HEAD:' + f], cwd=REPO,
                           capture_output=True).stdout
        if b'\0' in b[:8192]:
            continue
        try:
            t = b.decode('utf-8')
        except UnicodeDecodeError:
            continue
        n_sh, n_ph = count_text(t, keys, corp_sh)
        if n_sh or n_ph:
            cat, why = classify(f, n_sh, n_ph)
            rows.append({'path': f, 'shingle_hits': n_sh, 'phrase_lines': n_ph,
                         'category': cat, 'why': why})
    rows.sort(key=lambda r: (-r['shingle_hits'], r['path']))
    n_by = {}
    for r in rows:
        n_by[r['category']] = n_by.get(r['category'], 0) + 1
    ge20 = [r['path'] for r in rows if r['shingle_hits'] >= 20]
    missing = [f for f in REVIEWER_GE20 if f not in ge20]
    print('n_hit_paths', len(rows), 'by_category', n_by)
    print('n_ge20', len(ge20), 'reviewer_ge20_all_matched', not missing)
    print('reviewer_ge20_missing', missing)

    # 引用检查：哪些**代码/文档**提到这些路径
    targets = [r['path'] for r in rows]
    code_files = [f for f in files
                  if f.endswith(('.py', '.md', '.bat', '.cmd', '.ps1', '.json'))
                  and not f.startswith(('results/', 'reports/'))
                  and not f.startswith('.tmp_recover_app/')]
    refs = {}
    for f in code_files:
        try:
            t = io.open(os.path.join(REPO, f.replace('/', os.sep)),
                        encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        base = os.path.basename(f)
        for tg in targets:
            if tg in t or base in t:
                refs.setdefault(tg, []).append(f)
    print('n_paths_with_refs', len(refs))
    for r in rows:
        r['referenced_by'] = sorted(set(refs.get(r['path'], [])))

    doc = {'suite': 'APP-171 authoritative scan + classification',
           'n': N, 'min_phrase': MIN_PHRASE,
           'n_phrase_keys': len(keys), 'n_shingles': len(corp_sh),
           'n_head_files': len(files),
           'n_hit_paths': len(rows), 'by_category': n_by,
           'n_ge20': len(ge20),
           'reviewer_ge20_all_matched': not missing,
           'reviewer_ge20_missing': missing,
           'reviewer_figure': {'n_hit_paths': 54, 'n_hit_paths_ge20': 12},
           'rows': rows}
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
