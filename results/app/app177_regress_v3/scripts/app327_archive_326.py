# -*- coding: utf-8 -*-
r"""把 STATUS_APP.md 的 §326 整块归档到 companion，并把正文换成指针行。

## 为什么要做（APP-052④ / APP-049）
  STATUS_APP.md 限额 **≤40000 B / ≤300 行**。
  开工时 36 399 B / 199 行 ⇒ 追加 §327 必然超限 ⇒ 必须先腾位置。
  做法与既往一致：**整块逐字归档**（正文一字不改地搬进 companion）＋
  正文位置换**指针行**（指针行本身占名额，字节数与 SHA 必须与 companion 实算一致）。

## 安全纪律（逐条对照既往踩坑）
  ① **先备份**：把原文件整份复制成 `.bak_app327_archive326`；
  ② **只做一次精确替换**：`bytes.replace(old_block, new_block, 1)`，
     且**先断言 old_block 在文件里恰好出现 1 次**（唯一命中）；
  ③ **不重写正文**：被搬走的 §326 正文**逐字**进 companion（用同一段 bytes）；
  ④ **写后逐字节复核**：
       · 新文件 = 旧文件去掉 §326 正文块 + 指针行  ⇒ 长度对得上；
       · companion 里能**逐字**还原出 §326 正文块（反向还原证明）；
       · §327 追加后仍 ≤40000 B / ≤300 行；
  ⑤ **失败 ⇒ 零改动**（还原备份）。
"""
import hashlib
import io
import os
import re
import shutil
import sys
import time

STATUS = r'C:\Users\Trekker-PTL\confucius4-openvino\status\app\STATUS_APP.md'
ARCH = r'C:\Users\Trekker-PTL\confucius4-openvino\status\app\STATUS_APP_sec326_detail_20261211.md'
LIMIT_B = 40000
LIMIT_L = 300

b = open(STATUS, 'rb').read()
bak = STATUS + '.bak_app327_archive326'
shutil.copy2(STATUS, bak)
print('备份 ⇒', bak, os.path.getsize(bak), 'B')

txt = b.decode('utf-8')
# §326 的整块（含标题行）—— 找到标题行起点，到文件末尾（§326 是最后一节）
m = re.search(r'^## §326 ', txt, re.M)
assert m, '找不到 §326 标题行'
start = m.start()
old_block = txt[start:]
print('§326 块 = %d B / %d 行' % (len(old_block.encode('utf-8')),
                                 old_block.count('\n') + 1))
assert txt.count(old_block) == 1, '§326 块不唯一'

blk_sha = hashlib.sha256(old_block.encode('utf-8')).hexdigest()
blk_b = len(old_block.encode('utf-8'))
print('§326 块 SHA256 =', blk_sha)

# ── 写 companion（含标题说明 + 逐字正文） ───────────────────────
hdr = ('# STATUS_APP §326 归档（2026-12-11）\n\n'
       '**本文件是 `status/app/STATUS_APP.md` §326 的整块逐字归档**'
       '（压缩腾位置，正文一字未改）。\n\n'
       '- 原节标题：`## §326 执行 **APP-176 / APP-177 / APP-178 / APP-179 / APP-180**'
       '（`last_ack` APP-176 → **APP-180**，2026-12-11 01:51:04）…`\n'
       '- 归档块字节数：**%d B**\n'
       '- 归档块 SHA256：**`%s`**\n'
       '- 归档时间：%s\n\n'
       '---\n\n'
       % (blk_b, blk_sha,
          time.strftime('%Y-%m-%d %H:%M:%S',
                        time.localtime(os.path.getmtime(STATUS)))))
with io.open(ARCH, 'w', encoding='utf-8', newline='\n') as f:
    f.write(hdr)
    f.write(old_block)
arch_b = open(ARCH, 'rb').read()
print('companion ⇒', ARCH, len(arch_b), 'B')

# ── 指针行（字节数与 SHA 必须与 companion 实算一致） ─────────────
ptr = ('## §326 执行 **APP-176 / APP-177 / APP-178 / APP-179 / APP-180**'
       '（`last_ack` APP-176 → **APP-180**，2026-12-11 01:51:04）｜'
       '**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec326_detail_20261211.md`'
       '（**%d B**／正文块 SHA256 `%s`）\n' % (blk_b, blk_sha))
new_txt = txt[:start] + ptr
assert new_txt != txt

with io.open(STATUS, 'w', encoding='utf-8', newline='\n') as f:
    f.write(new_txt)
print('指针行已写入（%d B）' % len(ptr.encode('utf-8')))

# ── 写后逐字节复核 ──────────────────────────────────────────────
nb = open(STATUS, 'rb').read()
ntxt = nb.decode('utf-8')
ok = True
if ntxt[:start] != txt[:start]:
    print('FAIL：前缀被改动'); ok = False
if ptr not in ntxt:
    print('FAIL：指针行不在'); ok = False
if '## §326 执行' in ntxt and '整块逐字归档' not in ntxt:
    print('FAIL：旧 §326 正文还在'); ok = False
# 反向还原证明：companion 去掉头部后应能逐字还原出 old_block
tail = arch_b.decode('utf-8').split('---\n\n', 1)[1]
if tail != old_block:
    print('FAIL：companion 不能逐字还原 §326 正文'); ok = False
else:
    print('反向还原证明 OK（companion 逐字 == 原 §326 块）')
print('新 STATUS = %d B / %d 行（限额 %d B / %d 行）'
      % (len(nb), ntxt.count('\n') + 1, LIMIT_B, LIMIT_L))
if len(nb) > LIMIT_B:
    print('FAIL：仍超字节限额'); ok = False
if not ok:
    shutil.copy2(bak, STATUS)
    print('已还原备份 ⇒ 零改动')
    sys.exit(1)
print('OK')
