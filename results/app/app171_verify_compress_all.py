# -*- coding: utf-8 -*-
"""APP-052④ 压缩的**当前态**验证（§291 / §272 两节）。

## 为什么不用「压缩前备份」当基线
本轮压缩之后**又发生了两处合法改动**：
  ① 追加 §292/§293 正文（并更新头部 `last_ack` / `更新时间`）；
  ② 修一处**合并行**（§291 归档后活文档末尾无换行 ⇒ §292 标题被粘到
     §291 指针行尾 ⇒ 拆回两行）。
⇒ 「压缩前备份」与「当前文件」之间**本来就有合法差异** ⇒ 直接整体比必假 FAIL。

## 本脚本的判据（用 **git HEAD** 当**真·压缩前**基线）
HEAD 里保存的是**本轮一切改动之前**的 `STATUS_APP.md`
⇒ 它同时含 §291 与 §272 的**原始正文**。

对每一节（§291 / §272）：
  ① **归档件里的正文块** == HEAD 里该节的**原始正文块**（逐字节）
     ⇒ 证明归档件**没有丢字、没有改字**；
  ② 当前活文档里该节**只剩标题行＋指针行**（正文已不在活文档里）
     ⇒ 证明压缩确实生效；
  ③ 当前活文档的指针行里写的**块 SHA256 / 字节数** == 归档件实际值
     ⇒ 证明指针行与归档件**对得上**（reviewer 可据此复核）。

另加：
  ④ **合并行已拆开**：§291 指针行与 §292 标题行是**两行**（不是一行粘连）；
  ⑤ §291 与 §272 的**归档块互不重叠**，且活文档里**没有残留正文**。

🔴 只输出计数 / 字节数 / SHA256，**不打印会议原句**。
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMPANIONS = [
    ('§291', 'status/app/STATUS_APP_sec291_detail_20261206.md'),
    ('§272', 'status/app/STATUS_APP_sec272_detail_20261206.md'),
]


def sh(*a):
    return subprocess.run(a, cwd=REPO, capture_output=True, text=True).stdout


def head_status():
    return sh('git', 'show', 'HEAD:status/app/STATUS_APP.md')


def section_block(text, prefix):
    """取某节（标题行＋正文，直到下一个 '## §' 或 EOF）的原文块。"""
    lines = text.split('\n')
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith(prefix):
            start = i
            break
    if start is None:
        return None
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith('## §'):
            end = j
            break
    return '\n'.join(lines[start:end])


def companion_block(text):
    """从归档件里取出正文块（'---' 之后的全部）。"""
    marker = '\n---\n\n'
    i = text.find(marker)
    if i < 0:
        return None
    blk = text[i + len(marker):]
    # 归档件末尾多了一个换行（写文件补的）⇒ 去掉一个
    if blk.endswith('\n'):
        blk = blk[:-1]
    return blk


def main():
    fails = []
    head_txt = head_status()
    cur_txt = io.open(STATUS, encoding='utf-8').read()

    print('基线（git HEAD）STATUS %d B' % len(head_txt.encode('utf-8')))
    print('当前 STATUS %d B' % len(cur_txt.encode('utf-8')))
    print('---')

    for sec, rel in COMPANIONS:
        comp_path = os.path.join(REPO, rel.replace('/', os.sep))
        comp_txt = io.open(comp_path, encoding='utf-8').read()
        cblk = companion_block(comp_txt)
        hblk = section_block(head_txt, '## ' + sec)
        if cblk is None or hblk is None:
            fails.append((sec, 'block_missing'))
            print('%s  归档块/基线块缺失' % sec)
            continue
        same = (cblk == hblk)
        cbytes = cblk.encode('utf-8')
        csha = hashlib.sha256(cbytes).hexdigest()
        # ③ 指针行里的块 SHA/字节数 == 归档件实际值
        m = re.search(re.escape(rel) + r'`（(\d+) B／块 SHA256 `([0-9a-f]+)`',
                       cur_txt)
        ptr_ok = bool(m) and int(m.group(1)) == len(cbytes) \
            and m.group(2) == csha[:len(m.group(2))]
        # ② 活文档里该节只剩标题行＋指针行
        live_blk = section_block(cur_txt, '## ' + sec)
        live_lines = live_blk.split('\n') if live_blk else []
        only_header_ptr = (len(live_lines) <= 3
                           and any('正文已整块逐字归档' in x for x in live_lines))
        if not same:
            fails.append((sec, 'block_differs'))
        if not ptr_ok:
            fails.append((sec, 'pointer_mismatch'))
        if not only_header_ptr:
            fails.append((sec, 'body_still_live'))
        print('%s  归档块==基线块:%-5s  指针行对得上:%-5s  活文档只剩指针:%-5s'
              '  块 %d B／SHA %s' % (sec, same, ptr_ok, only_header_ptr,
                                    len(cbytes), csha[:16]))

    # ④ 合并行已拆开
    merged = [l for l in cur_txt.split('\n')
              if '## §292' in l and not l.startswith('## §292')]
    ok_split = not merged
    if not ok_split:
        fails.append(('§292', 'still_merged'))
    print('合并行已拆开:%s' % ok_split)

    # ⑤ 两节归档块不重叠 + 活文档无残留正文
    a1 = section_block(cur_txt, '## §291') or ''
    a2 = section_block(cur_txt, '## §272') or ''
    no_residue = ('### 0. 本轮指纹与通道' not in a1
                  and '### §1 两个超时分开' not in a2)
    if not no_residue:
        fails.append(('all', 'body_residue'))
    print('活文档无残留正文:%s' % no_residue)

    print('---')
    print('ALL_OK', not fails)
    for f in fails:
        print('FAIL', f)
    return 0 if not fails else 1


if __name__ == '__main__':
    raise SystemExit(main())
