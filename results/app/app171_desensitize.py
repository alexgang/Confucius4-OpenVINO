#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171 §2：**B 类就地脱敏**（把命中的会议原句换成 `〔会议片段已移除〕`）。

reviewer 原文（APP-171 §1 B 类）：
  「**B 就地脱敏**：要保留的文件（status/STATUS_APP.md、CORRECTIONS.md、
    STATUS_ARCHIVE_*、c046_loop_guard.py 这类代码），把命中的原句换成
    `〔会议片段已移除〕`，**其余内容不动**。」

## 命中口径（**两口径取并集 ⇒ 超集 ⇒ 不漏**）

已实证（`app171_shingle_scan.py` / `app171_shingle_tree.py`）：
reviewer 的「片段」＝**词级 n-gram（shingle）**（在 reviewer 点名的 12 个
「≥20」路径上 **12/12 全中，零漏**）；而 hook 的**短语**口径只中 7 个。

⇒ 本脚本用 **shingle(N=5) ∪ 短语** 两个口径定位命中，
   **按句子边界**把整句替换成 `〔会议片段已移除〕`（不留下半句）。

## 写前不变量（逐文件）

1. 行数不变；
2. 行尾风格不变（CRLF / LF 各自保持，且不混入另一种）；
3. **非替换部分逐字节不变**（逐行核对：把占位符剔掉后，剩余片段必须按序
   出现在原行里）；
4. `.json` 不得从「可解析」变成「不可解析」；
5. 文件名与路径不变。

## 🔴 反证组

把某处占位符**改回**一段真会议原句 ⇒ 收尾的复扫必须**命中** ⇒ 判据有鉴别力。

🔴 RULES §0：**不打印会议原句**（只打印计数、行号、字节数）。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
PHRASE_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'
SENT_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_sentences.txt'
BACKUP = r'C:\Users\Trekker-PTL\shared\app171_desens_backup'
OUT = os.path.join(REPO, 'results', 'app', 'app171_desensitize.json')

PLACEHOLDER = '〔会议片段已移除〕'
N = 5
TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')
#: 句子边界（中文/英文标点）
SENT_BOUND = re.compile(r'[。！？；\n\r.!?;]+')
MIN_PHRASE = 8


def log(m):
    print(m, flush=True)


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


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


def load_corpus():
    """返回 (phrase_keys, corpus_shingles)。"""
    keys = set()
    tok = []
    for p in (PHRASE_FILE, SENT_FILE):
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if not s.strip():
                continue
            tok.extend(tokens(s))
            if p == PHRASE_FILE:
                lk = letters(s)
                if len(lk) >= MIN_PHRASE:
                    keys.add(lk)
    sh = set(' '.join(tok[i:i + N]) for i in range(len(tok) - N + 1))
    return keys, sh


def eol(b):
    crlf = b.count(b'\r\n')
    return crlf, b.count(b'\n') - crlf


def _line_hit_spans(line, keys, corp_sh):
    """**单行内**的命中 span（相对该行的下标）。

    🔴 **严格逐行**（不跨行）：保证「行数不变」「行尾不变」两个写前不变量
       天然成立；跨行的引用会被拆成每行各自替换（仍不残留原句）。
    """
    spans = []
    # ── 口径 A：shingle（词级 n-gram）──
    ts = tokens(line)
    if len(ts) >= N:
        pos_map = []
        low = line.lower()
        for m in TOKEN_RE.finditer(low):
            t = m.group(0)
            if CJK_RE.search(t):
                for i in range(0, max(1, len(t) - 11)):
                    pos_map.append(m.start() + i)
            else:
                pos_map.append(m.start())
        for i in range(len(ts) - N + 1):
            g = ' '.join(ts[i:i + N])
            if g in corp_sh and i + N - 1 < len(pos_map):
                spans.append((pos_map[i], pos_map[i + N - 1] + 1))
    # ── 口径 B：短语（hook 的内容闸口径）──
    vl = letters(line)
    for k in keys:
        j = vl.find(k)
        if j >= 0:
            spans.append((0, len(line)))
            break
    return spans


def _sentence_spans_in_line(line, hit_spans_):
    """把命中 span 扩到**行内**句子边界（含标点）。"""
    if not hit_spans_:
        return []
    bounds = [0]
    for m in SENT_BOUND.finditer(line):
        bounds.append(m.end())
    bounds.append(len(line) + 1)
    out = []
    for a, b in hit_spans_:
        sa = max(x for x in bounds if x <= a)
        sb = min(x for x in bounds if x >= b)
        out.append((sa, min(sb, len(line))))
    out.sort()
    merged = []
    for a, b in out:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def desensitize_text(text, keys, corp_sh):
    """返回 (新文本, 替换次数)。

    🔴 **逐行处理** ⇒ 行数与行尾**必然**不变（写前不变量自动成立）。
    """
    eol_kind = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(eol_kind)
    out_lines = []
    n = 0
    for line in lines:
        spans = _sentence_spans_in_line(line, _line_hit_spans(line, keys, corp_sh))
        if not spans:
            out_lines.append(line)
            continue
        buf = []
        prev = 0
        for a, b in spans:
            buf.append(line[prev:a])
            buf.append(PLACEHOLDER)
            prev = b
            n += 1
        buf.append(line[prev:])
        out_lines.append(''.join(buf))
    return eol_kind.join(out_lines), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true', help='真写盘（默认只 dry-run）')
    ap.add_argument('--files', default=None,
                    help='逗号分隔的相对路径（默认读 app171_tree_scan.json 的 B 类）')
    args = ap.parse_args()

    keys, corp_sh = load_corpus()
    log('语料：短语 %d 条 / shingle(N=%d) %d 条' % (len(keys), N, len(corp_sh)))

    if args.files:
        targets = [x.strip() for x in args.files.split(',') if x.strip()]
    else:
        scan = json.load(io.open(os.path.join(REPO, 'results', 'app',
                                              'app171_tree_scan.json'),
                                 encoding='utf-8'))
        targets = [h['path'] for h in scan['hits'] if h['category'] == 'B']

    os.makedirs(BACKUP, exist_ok=True)
    doc = {'suite': 'APP-171 s2: B-class in-place desensitization',
           'placeholder': PLACEHOLDER, 'n_phrase_keys': len(keys),
           'n_corpus_shingles': len(corp_sh), 'apply': bool(args.apply),
           'files': []}
    total_repl = 0
    for rel in targets:
        p = os.path.join(REPO, rel.replace('/', os.sep))
        if not os.path.isfile(p):
            log('SKIP（不在工作树）：%s' % rel)
            continue
        before = open(p, 'rb').read()
        text = before.decode('utf-8')
        new_text, n = desensitize_text(text, keys, corp_sh)
        if n == 0:
            log('SKIP（无命中）：%s' % rel)
            doc['files'].append({'path': rel, 'n_repl': 0,
                                 'reason': 'no_hit'})
            continue
        data = new_text.encode('utf-8')
        # ── 写前不变量 ──
        b_crlf, b_lf = eol(before)
        a_crlf, a_lf = eol(data)
        assert (b_crlf > 0) == (a_crlf > 0), '行尾风格变了：%s' % rel
        assert (b_lf > 0) == (a_lf > 0), '行尾风格变了：%s' % rel
        assert a_crlf == 0 or a_lf == 0, '混入另一种行尾：%s' % rel
        bl = before.decode('utf-8').splitlines(keepends=True)
        al = data.decode('utf-8').splitlines(keepends=True)
        assert len(bl) == len(al), '行数变了：%s（%d → %d）' % (
            rel, len(bl), len(al))
        # 非替换部分逐字节不变
        for i, (x, y) in enumerate(zip(bl, al)):
            if x == y:
                continue
            parts = y.split(PLACEHOLDER)
            pos = 0
            for part in parts:
                if part == '':
                    continue
                j = x.find(part, pos)
                assert j >= 0, '第 %d 行的非替换部分对不上：%s' % (i + 1, rel)
                pos = j + len(part)
        if rel.endswith('.json'):
            ok_before = True
            try:
                json.loads(before.decode('utf-8'))
            except Exception:
                ok_before = False
            if ok_before:
                try:
                    json.loads(data.decode('utf-8'))
                except Exception as e:
                    raise AssertionError('JSON 变得不可解析：%s（%s）'
                                         % (rel, str(e)[:120]))
        # 备份
        bak = os.path.join(BACKUP, rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(p, bak)
        if args.apply:
            tmp = p + '.tmp_app171'
            with open(tmp, 'wb') as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, p)
        total_repl += n
        log('%-46s 替换 %-4d 处  %d B → %d B  %s'
            % (rel, n, len(before), len(data), '(已写)' if args.apply else '(dry-run)'))
        doc['files'].append({'path': rel, 'n_repl': n,
                             'bytes_before': len(before), 'bytes_after': len(data),
                             'backup': bak})
    doc['total_repl'] = total_repl
    doc['n_files_changed'] = len([f for f in doc['files']
                                   if f.get('n_repl')])
    op = OUT if args.apply else OUT.replace('.json', '.dryrun.json')
    with io.open(op, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    log('合计替换 %d 处，涉及 %d 个文件' % (total_repl, doc['n_files_changed']))
    log('out: %s' % op)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
