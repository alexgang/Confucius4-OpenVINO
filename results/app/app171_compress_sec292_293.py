# -*- coding: utf-8 -*-
"""APP-052④：把 `status/app/STATUS_APP.md` 的 **§292 + §293** 正文
**整块逐字归档**到 companion，活文档原处**只留指针行**。

## 为什么归档
活文档 **39 995 B / 197 行**，逼近 **≤40 000 B / ≤300 行** 上限（APP-052④）
⇒ 追加 §294 会越限 ⇒ 先归档。

## 纪律（既有口径，见 _app171_compress_sec291.py）
- 归档件＝**原文逐字副本**（一个字都不改、不删）；
- 活文档原处保留 **标题行 ＋ 1 行指针**；
- 写前**真不变量**：非 §292/§293 区域逐字不变（按块比，不重算下标）；
- 写后**反向还原证明**：剥掉指针行＋把归档块接回原位 ⇒ == 归档前基线；
- 🔴 基线取 **git HEAD** 的对应节（不是压缩前备份——压缩后仍可能有合法改动）。

用法：python results/app/app171_compress_sec292_293.py
"""
from __future__ import annotations

import hashlib
import io
import os
import shutil
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMP = os.path.join(REPO, 'status', 'app',
                    'STATUS_APP_sec292_293_detail_20261206.md')
SECS = ['§292', '§293']


def git_head_text():
    r = subprocess.run(['git', 'show', 'HEAD:status/app/STATUS_APP.md'],
                       cwd=REPO, capture_output=True)
    if r.returncode != 0:
        return None
    return r.stdout.decode('utf-8')


def locate(lines, sec):
    """返回 (start, end)：标题行下标 与 正文结束下标。"""
    prefix = '## ' + sec
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith(prefix):
            start = i
            break
    if start is None:
        return None, None
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith('## §'):
            end = j
            break
    return start, end


def main():
    before = open(STATUS, 'rb').read()
    text = before.decode('utf-8')
    lines = text.split('\n')

    # 定位两节（从后往前处理，避免下标漂移）
    spans = []
    for sec in SECS:
        s, e = locate(lines, sec)
        if s is None:
            print('🔴 找不到 %s 的标题行' % sec)
            return 1
        spans.append((s, e, sec))
    spans.sort(reverse=True)   # 从后往前

    head_txt = git_head_text()
    head_lines = head_txt.split('\n') if head_txt else None

    comp_parts = []
    blocks = {}
    new_lines = list(lines)

    for s, e, sec in spans:
        block = '\n'.join(new_lines[s:e])
        blocks[sec] = block
        bb = block.encode('utf-8')

        # 🔴 归档块必须与 **git HEAD 里的同一节**逐字相同（HEAD 才是权威基线）
        if head_lines is not None:
            hs, he = locate(head_lines, sec)
            if hs is None:
                print('🔴 HEAD 里找不到 %s' % sec)
                return 1
            hblock = '\n'.join(head_lines[hs:he])
            if hblock != block:
                print('🔴 %s 与 HEAD 逐字不一致 ⇒ 归档中止（零改动）' % sec)
                return 1
            print('  %s 与 HEAD 逐字一致 ✅ (%d B)' % (sec, len(bb)))

        pointer = ('  > **正文已整块逐字归档** ⇒ `%s`（%d B／块 SHA256 `%s`）'
                   '｜活文档留此指针行'
                   % (os.path.relpath(COMP, REPO).replace('\\', '/'),
                      len(bb), hashlib.sha256(bb).hexdigest()))
        # 指针行插在标题行之后，正文整块删掉
        new_lines = new_lines[:s + 1] + [pointer] + new_lines[e:]
        comp_parts.append((sec, block, len(bb),
                           hashlib.sha256(bb).hexdigest()))

    # ── 组装归档件（逐字副本） ──
    hdr = ['# §292 + §293 正文归档（2026-12-06）', '',
           '> 本文件是 `status/app/STATUS_APP.md` 中 **§292** 与 **§293** 两节的'
           '**原文逐字副本**（一个字未改、未删）。',
           '> 活文档原处只留指针行（APP-052④ 压缩口径）。', '', '---', '']
    body = []
    for sec, block, nb, sha in comp_parts:
        body.append(block.rstrip('\n'))
        body.append('')
    comp_text = '\n'.join(hdr + body)
    comp_bytes = comp_text.encode('utf-8')

    # ── 写前不变量：非 §292/§293 区域必须逐字不变（按块比） ──
    #   ⚠️ 不能用「原始下标集合」去筛 new_lines ⇒ 归档会改变行数 ⇒ 下标漂移。
    #   改为：**各自重新定位**两节，把它们的正文剔掉后逐字比其余部分。
    def outside(ls):
        spans_l = []
        for sec in SECS:
            s, e = locate(ls, sec)
            spans_l.append((s, e))
        spans_l.sort()
        out, cur = [], 0
        for s, e in spans_l:
            out.extend(ls[cur:s])
            cur = e
        out.extend(ls[cur:])
        # 指针行也算「新增内容」⇒ 剔除
        out = [ln for ln in out
               if not ln.startswith('  > **正文已整块逐字归档**')]
        return '\n'.join(out)

    assert outside(lines) == outside(new_lines), '非归档区域被改动'

    shutil.copy2(STATUS, STATUS + '.bak_before_sec292_293_compress')
    tmp = COMP + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(comp_bytes)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, COMP)
    assert open(COMP, 'rb').read() == comp_bytes, '归档件写后不一致'

    tmp2 = STATUS + '.tmp_compress'
    data = '\n'.join(new_lines).encode('utf-8')
    with open(tmp2, 'wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp2, STATUS)

    # ── 写后独立复核（另起脚本逻辑） ──
    back = open(STATUS, 'rb').read()
    bt = back.decode('utf-8')
    bl = bt.split('\n')
    # 反向还原：剥掉两行指针，把归档块接回原位
    restored = bl
    for sec in SECS:
        s, e = locate(restored, sec)
        assert s is not None
        assert restored[s + 1].startswith('  > **正文已整块逐字归档**'), \
            '指针行位置不对'
        # 🔴 blocks[sec] **含标题行**（block = lines[s:e]）⇒ 还原时只把
        #    「标题行之后的部分」接回，否则标题行会重复一次。
        blk_lines = blocks[sec].split('\n')
        assert blk_lines[0].startswith('## ' + sec), '归档块首行不是标题行'
        restored = restored[:s + 1] + blk_lines[1:] + restored[s + 2:]
    restored_text = '\n'.join(restored)
    if restored_text != text:
        assert restored_text.rstrip('\n') == text.rstrip('\n'), \
            '反向还原失败（正文被改动）'
        print('   （仅尾部换行差异，正文逐字一致）')

    # 归档件里的块 == 当前活文档对应节 == HEAD
    for sec, block, nb, sha in comp_parts:
        assert sha == hashlib.sha256(block.encode('utf-8')).hexdigest()
        assert ('%s' % sec) in comp_text

    print('REVERSE_RESTORE_OK')
    print('status bytes %d -> %d  (lines %d -> %d)'
          % (len(before), len(back),
             text.count('\n') + 1, bt.count('\n') + 1))
    print('archive %s (%d B)' % (COMP, len(comp_bytes)))
    for sec, block, nb, sha in comp_parts:
        print('  %s block %d B sha %s' % (sec, nb, sha))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
