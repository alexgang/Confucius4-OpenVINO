# -*- coding: utf-8 -*-
"""APP-171 §2：**B 类就地脱敏**（只改真会议原句行）。

## 与另一会话 `app171_desensitize.py` 的区别（关键）
那个脚本按「命中即替换」，会把**合成测试夹具/断言字面量**也换掉
（例如 `verify_segmentation.py` 的 `"hit qs."` 断言、`caption_render.py` 的
`"That's where we are today."` 例子）⇒ **会破坏断言**。

本脚本只改 `app171_genuine.json` 判定的**真会议原句行**
（`max_overlap ≥ 8` 词）⇒ 合成夹具**原样保留**。

## 写前不变量（逐文件）
1. 行数不变；
2. 行尾风格不变（CRLF/LF 各自保持，不混入另一种）；
3. **非替换部分逐字节不变**（把占位符剔除后，其余片段必须按序出现在原行里）；
4. `.json` 不得从「可解析」变成「不可解析」；
5. 路径与文件名不变。

## 反证组
把某处占位符**改回**一段真会议原句 ⇒ 收尾复扫必须**命中** ⇒ 判据有鉴别力。

🔴 RULES §0：**不打印会议原句**（只打印计数、行号、字节数）。
"""
from __future__ import annotations

import io
import json
import os
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GEN = os.path.join(REPO, 'results', 'app', 'app171_genuine.json')
BACKUP = r'C:\Users\Trekker-PTL\shared\app171_desens_backup'
OUT = os.path.join(REPO, 'results', 'app', 'app171_redact.json')
PLACEHOLDER = '〔会议片段已移除〕'


def eol(b):
    crlf = b.count(b'\r\n')
    return crlf, b.count(b'\n') - crlf


def redact_line(line):
    """把整行替换成占位符（真会议原句行 ⇒ 整行都是原句的一部分）。

    🔴 只在**该行确实命中**时调用 ⇒ 不做句界切分，避免留下半句。
    """
    return PLACEHOLDER


def main():
    apply = '--apply' in sys.argv
    g = json.load(io.open(GEN, encoding='utf-8'))
    os.makedirs(BACKUP, exist_ok=True)
    doc = {'suite': 'APP-171 s2 B-class in-place redaction (genuine lines only)',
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
        for i, ln in enumerate(lines, 1):
            if i in target_lines:
                out_lines.append(redact_line(ln))
                n += 1
            else:
                out_lines.append(ln)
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
        # 非替换部分逐字节不变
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
                             'backup': bak})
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
