# -*- coding: utf-8 -*-
"""APP-171 §3：补脱敏 1 处**被 hook 自己的词表判为命中**的残留行。

## 背景（判据修正，不是产品缺陷）
`status/CORRECTIONS.md` L212 里有 **1 处**与仓外词表**逐字相同**的会议短语
（hook 的判据：letters-only 归一后长度 29 的键命中）。

🔴 **我方 §1 清单把它归成了「巧合碰撞」**（判据：该行与语料的最长连续重合
**词数** ≤7 ⇒ 判为巧合）。但 **hook 的口径不是词数、而是 letters-only 长度**
（`_MIN_LEN=8` 字符）⇒ 同一个 7 词 / 29 字符的短语：
  · 按**词数**判 ⇒ 巧合（我方原判）；
  · 按**字符长度**判 ⇒ 命中（hook 的判）⇒ **必须脱敏**。
reviewer §3 的验收原文是「**用同一词表**扫一次…命中数为 0」
⇒ **hook 的判据是权威判据** ⇒ 这一处按 B 类就地脱敏。

## 做法
复用 `app171_redact2.py` 的**同一套 span 级**替换与**同一套写前不变量**
（行数不变 / 行尾风格不变 / 非替换部分按序保序 / 占位符到位），
只处理这一行 ⇒ 不触碰同文件其它任何一行。

🔴 只输出计数与行号，**不打印会议原句**。
"""
from __future__ import annotations

import io
import json
import os
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
sys.path.insert(0, os.path.join(REPO, 'results', 'app'))
import app171_redact2 as R  # noqa: E402

TARGET_REL = 'status/CORRECTIONS.md'
TARGET_LINE = 212
BACKUP = r'C:\Users\Trekker-PTL\shared\app171_desens_backup'
PLACEHOLDER = R.PLACEHOLDER
PH_B = PLACEHOLDER.encode('utf-8')


def main():
    p = os.path.join(REPO, TARGET_REL.replace('/', os.sep))
    before = open(p, 'rb').read()
    text = before.decode('utf-8')
    eol_kind = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(eol_kind)

    grams = R.load_grams()
    span = R.find_span(lines[TARGET_LINE - 1], grams)
    if not span:
        print('FAIL: 找不到可替换 span（该行可能已脱敏）')
        return 1
    a, b = span
    ln = lines[TARGET_LINE - 1]
    trail = R.TRAIL_RE.match(ln, b)
    b2 = trail.end() if trail else b
    lines[TARGET_LINE - 1] = ln[:a] + PLACEHOLDER + ln[b2:]
    new_text = eol_kind.join(lines)
    data = new_text.encode('utf-8')

    # ── 写前不变量（与 redact2 同一套）──
    b_crlf = before.count(b'\r\n')
    b_lf = before.count(b'\n') - b_crlf
    a_crlf = data.count(b'\r\n')
    a_lf = data.count(b'\n') - a_crlf
    assert (b_crlf > 0) == (a_crlf > 0), '行尾风格变了'
    assert (b_lf > 0) == (a_lf > 0), '行尾风格变了'
    assert a_crlf == 0 or a_lf == 0, '混入另一种行尾'
    bl = before.decode('utf-8').splitlines(keepends=True)
    al = data.decode('utf-8').splitlines(keepends=True)
    assert len(bl) == len(al), '行数变了'
    for i, (x, y) in enumerate(zip(bl, al)):
        if x == y:
            continue
        assert i + 1 == TARGET_LINE, '非目标行被改了：%d' % (i + 1)
        pos = 0
        for part in y.split(PLACEHOLDER):
            if part == '':
                continue
            j = x.find(part, pos)
            assert j >= 0, '第 %d 行非替换部分对不上' % (i + 1)
            pos = j + len(part)
        assert PLACEHOLDER in y, '目标行没有占位符'

    bak = os.path.join(BACKUP, TARGET_REL.replace('/', os.sep))
    os.makedirs(os.path.dirname(bak), exist_ok=True)
    shutil.copy2(p, bak)
    tmp = p + '.app171.tmp'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, p)

    # 写后复核
    back = open(p, 'rb').read()
    assert back == data, '写后字节不一致'
    doc = {'suite': 'APP-171 s3 residual redaction (hook-wordlist criterion)',
           'path': TARGET_REL, 'line': TARGET_LINE,
           'n_repl': 1, 'bytes_before': len(before), 'bytes_after': len(data),
           'span_len': b2 - a, 'backup': bak}
    out = os.path.join(REPO, 'results', 'app', 'app171_redact_residual.json')
    with io.open(out, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('OK %s line=%d span_len=%d bytes %d -> %d'
          % (TARGET_REL, TARGET_LINE, b2 - a, len(before), len(data)))
    print('wrote', out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
