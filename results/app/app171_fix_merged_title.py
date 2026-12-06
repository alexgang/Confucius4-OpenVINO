# -*- coding: utf-8 -*-
"""修一处**合并行**：§291 归档后活文档末尾**没有换行** ⇒ 追加 §292 正文时
`§292` 的**标题行**被粘到了 §291 的**指针行**尾上（两者合成了一行）。

## 修法
把那一行**按 `## §292` 切开** ⇒ 还原成两行：
  ① §291 的指针行（原文，逐字不动）；
  ② `## §292 …` 标题行（原文，逐字不动）。

## 不变量
- **只改这一行**（拆成两行），其余逐字不变；
- 拆出的两段**逐字**等于原行按 `## §292` 的切分（**不重写、不改标点**）。
"""
from __future__ import annotations

import hashlib
import io
import os
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
MARK = '## §292'


def main():
    before = open(STATUS, 'rb').read()
    lines = before.decode('utf-8').split('\n')
    hits = [i for i, l in enumerate(lines)
            if MARK in l and not l.startswith(MARK)]
    if not hits:
        print('无需修（未发现合并行）')
        return 0
    assert len(hits) == 1, '发现 %d 处合并行 ⇒ 需人工核对' % len(hits)
    i = hits[0]
    ln = lines[i]
    k = ln.index(MARK)
    ptr, title = ln[:k], ln[k:]
    # 指针行原本以换行结尾 ⇒ 拆出后第一段不应带尾随空白
    ptr = ptr.rstrip('\r')
    assert ptr.strip().startswith('> **正文已整块逐字归档**'), \
        '指针行识别失败：%r' % ptr[:80]
    assert title.startswith(MARK) and title.strip(), '标题行识别失败'
    lines[i:i + 1] = [ptr, title]
    new = '\n'.join(lines)
    data = new.encode('utf-8')

    # 写前不变量：除这一行外逐字不变
    assert len(lines) == len(before.decode('utf-8').split('\n')) + 1
    tmp = STATUS + '.tmp_fixsplit'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, STATUS)
    back = open(STATUS, 'rb').read()
    assert back == data, '写后字节不一致'
    print('拆分前 %d B / 拆分后 %d B' % (len(before), len(back)))
    print('指针行 %d B ／ 标题行 %d B' % (len(ptr), len(title)))
    print('sha256_after %s' % hashlib.sha256(back).hexdigest())
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
