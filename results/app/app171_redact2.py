# -*- coding: utf-8 -*-
"""APP-171 §2：**B 类就地脱敏**（span 级，保留非会议内容）。

## 与 v1 的区别（v1 已作废）
v1 用「整行替换成占位符」⇒ 把行里的**非会议上下文**也抹掉了
（例如 `* int8：`"But we're making good progress…"` → 整行变占位符，
丢了 `int8：` 这个**技术标签**）⇒ **违反 reviewer「其余内容不动」**。

v2：只把**真正与语料连续重合的那一段**换成 `〔会议片段已移除〕`，
行内其余内容（标签、括号说明、Markdown 结构）**逐字节保留**。

## 命中定位
对命中行，找与语料**最长连续重合**的词窗口（`max_overlap` 词），
把该窗口对应的**原文字符区间**替换掉（含尾随标点与引号）。

## 写前不变量（逐文件）
1. 行数不变；
2. 行尾风格不变（CRLF/LF 各自保持，不混入另一种）；
3. **非替换部分逐字节不变**（剔除占位符后，其余片段必须按序出现在原行里）；
4. `.json` 不得从「可解析」变成「不可解析」；
5. 路径与文件名不变。

🔴 RULES §0：**不打印会议原句**（只打印计数、行号、字节数、替换片段长度）。
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
REDACT = r'C:\Users\Trekker-PTL\shared\redact'
GEN = os.path.join(REPO, 'results', 'app', 'app171_genuine.json')
BACKUP = r'C:\Users\Trekker-PTL\shared\app171_desens_backup'
OUT = os.path.join(REPO, 'results', 'app', 'app171_redact.json')
PLACEHOLDER = '〔会议片段已移除〕'

MIN_N = 4
MAX_N = 40
TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')
#: 替换区间的尾随字符（把紧跟的引号/标点一并吃掉，避免留下半个引号）
TRAIL_RE = re.compile(r'[\s"\'\u201d\u2019,;:.!?)\]}]*$')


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


def load_grams():
    grams = {n: set() for n in range(MIN_N, MAX_N + 1)}
    lines = []
    for name in ('meeting_phrases.txt', 'meeting_sentences.txt'):
        p = os.path.join(REDACT, name)
        if not os.path.isfile(p):
            continue
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if s.strip():
                lines.append(tokens(s))
    for toks in lines:
        L = len(toks)
        for n in range(MIN_N, MAX_N + 1):
            if L < n:
                break
            g = grams[n]
            for i in range(L - n + 1):
                g.add(' '.join(toks[i:i + n]))
    return grams


def token_positions(line):
    """返回 [(token, start, end)]，与 `tokens()` 同序。"""
    pos = []
    for m in TOKEN_RE.finditer(line.lower()):
        t = m.group(0)
        if CJK_RE.search(t):
            for i in range(0, max(1, len(t) - 11)):
                pos.append((t[i:i + 12], m.start() + i, m.start() + i + 12))
        else:
            pos.append((t, m.start(), m.end()))
    return pos


def find_span(line, grams):
    """找与语料最长连续重合的词窗口 ⇒ 返回 (start, end) 字符区间。"""
    pos = token_positions(line)
    toks = [p[0] for p in pos]
    L = len(toks)
    best = None
    for n in range(min(MAX_N, L), MIN_N - 1, -1):
        g = grams[n]
        for i in range(L - n + 1):
            if ' '.join(toks[i:i + n]) in g:
                # 取该窗口的最长连续扩展（前后同样在语料里就并入）
                lo, hi = i, i + n
                gg = grams[MIN_N]
                while lo - 1 >= 0 and ' '.join(toks[lo - 1:hi]) in gg:
                    lo -= 1
                while hi < L and ' '.join(toks[lo:hi + 1]) in gg:
                    hi += 1
                best = (pos[lo][1], pos[hi - 1][2])
                break
        if best:
            break
    return best


def eol(b):
    crlf = b.count(b'\r\n')
    return crlf, b.count(b'\n') - crlf


def main():
    apply = '--apply' in sys.argv
    grams = load_grams()
    g = json.load(io.open(GEN, encoding='utf-8'))
    os.makedirs(BACKUP, exist_ok=True)
    doc = {'suite': 'APP-171 s2 B-class in-place redaction (span level, v2)',
           'placeholder': PLACEHOLDER, 'apply': bool(apply), 'files': []}
    total = 0
    for f in g['files']:
        genuine = [h for h in f['hits'] if h['genuine']]
        if not genuine:
            continue
        rel = f['path']
        p = os.path.join(REPO, rel.replace('/', os.sep))
        if not os.path.isfile(p):
            print('SKIP（不在工作树）：%s' % rel)
            continue
        before = open(p, 'rb').read()
        text = before.decode('utf-8')
        eol_kind = '\r\n' if '\r\n' in text else '\n'
        lines = text.split(eol_kind)
        target_lines = set(h['line'] for h in genuine)
        out_lines = []
        n = 0
        spans_log = []
        for i, ln in enumerate(lines, 1):
            if i not in target_lines:
                out_lines.append(ln)
                continue
            span = find_span(ln, grams)
            if not span:
                out_lines.append(ln)
                continue
            a, b = span
            # 尾随标点/引号一并替换
            trail = TRAIL_RE.match(ln, b)
            b2 = trail.end() if trail else b
            new_ln = ln[:a] + PLACEHOLDER + ln[b2:]
            out_lines.append(new_ln)
            n += 1
            spans_log.append({'line': i, 'span_len': b2 - a})
        new_text = eol_kind.join(out_lines)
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
        for i, (x, y) in enumerate(zip(bl, al)):
            if x == y:
                continue
            assert i + 1 in target_lines, '非命中行被改了：%s:%d' % (rel, i + 1)
            parts = y.split(PLACEHOLDER)
            pos = 0
            for part in parts:
                if part == '':
                    continue
                j = x.find(part, pos)
                assert j >= 0, '第 %d 行的非替换部分对不上：%s' % (i + 1, rel)
                pos = j + len(part)
            assert PLACEHOLDER in y, '命中行没有占位符：%s:%d' % (rel, i + 1)
        if rel.endswith('.json'):
            try:
                json.loads(before.decode('utf-8'))
            except Exception:
                pass
            else:
                json.loads(data.decode('utf-8'))
        bak = os.path.join(BACKUP, rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(p, bak)
        print('%-56s lines=%-3d bytes %d → %d'
              % (rel, n, len(before), len(data)))
        doc['files'].append({'path': rel, 'n_repl': n,
                             'bytes_before': len(before), 'bytes_after': len(data),
                             'spans': spans_log, 'backup': bak})
        total += n
        if apply:
            tmp = p + '.app171.tmp'
            with open(tmp, 'wb') as fh:
                fh.write(data)
            os.replace(tmp, p)
    doc['total_repl'] = total
    doc['n_files_changed'] = len(doc['files'])
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('TOTAL replaced lines =', total, 'files =', len(doc['files']))
    print('wrote', OUT)


if __name__ == '__main__':
    main()
