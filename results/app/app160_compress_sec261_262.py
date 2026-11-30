#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §263 前置：按 **APP-052④** 把 §261/§262 正文整块逐字归档（压缩 STATUS）。

写前真不变量（在内存里跑，改不动就零改动退出）：
  I1 旧文件字节数 == 39 115、行数 == 115、末段为空（以 \\n 结尾）
  I2 头部第 3 行 == `last_ack: APP-159（＋LOCK-002）`（LF）、第 4 行以 `更新时间: ` 开头
  I3 §261 正文行以 `> 巡检 2026-11-30 06:13` 开头、§262 正文行以 `> 巡检 2026-11-30 07:52` 开头
  I4 **除 §261/§262 两行正文外，其余每一行的字节完全不变**（逐行等长比对）
  I5 新文件 ≤ 40 000 B 且 ≤ 300 行（APP-052④ 限额）

写后复核（另起脚本 `_app160_verify_compress.py` 跑）：
  R1 还原式反推：把两行指针换回原正文 ⇒ **逐字节 == 旧基线**
  R2 companion 内含 §261/§262 标题行＋正文行**逐字**（原文一字未删、未改）
  R3 companion 文件为 write-once：已存在则**拒绝覆盖**
"""
import hashlib
import os
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMP = os.path.join(REPO, 'status', 'app', 'STATUS_APP_sec261_262_detail_20261130.md')
BACKUP_DIR = os.path.join(REPO, '.tmp_recover_app')

IDX_261_BODY = 111   # 0-based：第 112 行
IDX_262_BODY = 113   # 0-based：第 114 行

PTR_261 = ('> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec261_262_detail_20261130.md`**'
           '（§261 段；本批 §261–§262 两节正文已整块逐字归档，**原文一字未删、未改**）').encode('utf-8')
PTR_262 = ('> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec261_262_detail_20261130.md`**'
           '（§262 段；本批 §261–§262 两节正文已整块逐字归档，**原文一字未删、未改**）').encode('utf-8')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    old = open(STATUS, 'rb').read()
    lines = old.split(b'\n')

    # ── 写前真不变量 ────────────────────────────────────────────────
    fails = []
    if len(old) != 39115:
        fails.append('I1a bytes != 39115 (%d)' % len(old))
    if len(lines) != 115:
        fails.append('I1b segments != 115 (%d)' % len(lines))
    if lines[-1] != b'':
        fails.append('I1c file must end with newline')
    if lines[2] != 'last_ack: APP-159（＋LOCK-002）'.encode('utf-8'):
        fails.append('I2a header last_ack mismatch')
    if not lines[3].startswith('更新时间: '.encode('utf-8')):
        fails.append('I2b header 更新时间 mismatch')
    if not lines[IDX_261_BODY].startswith('> 巡检 2026-11-30 06:13'.encode('utf-8')):
        fails.append('I3a §261 body prefix mismatch')
    if not lines[IDX_262_BODY].startswith('> 巡检 2026-11-30 07:52'.encode('utf-8')):
        fails.append('I3b §262 body prefix mismatch')
    body261, body262 = lines[IDX_261_BODY], lines[IDX_262_BODY]
    title261, title262 = lines[IDX_261_BODY - 1], lines[IDX_262_BODY - 1]

    # I4：除两行正文外逐行等长比对
    new_lines = list(lines)
    new_lines[IDX_261_BODY] = PTR_261
    new_lines[IDX_262_BODY] = PTR_262
    for i, (a, b_) in enumerate(zip(lines, new_lines)):
        if i in (IDX_261_BODY, IDX_262_BODY):
            continue
        if a != b_:
            fails.append('I4 line %d changed' % (i + 1))

    new = b'\n'.join(new_lines)

    # I5：限额
    if len(new) > 40000:
        fails.append('I5a bytes %d > 40000' % len(new))
    if len(new.split(b'\n')) > 300:
        fails.append('I5b lines %d > 300' % len(new.split(b'\n')))

    # R3：companion write-once
    if os.path.exists(COMP):
        fails.append('R3 companion already exists ⇒ refusing to overwrite (write-once)')

    if fails:
        print('❌ 写前真不变量未通过 ⇒ 零改动：')
        for f in fails:
            print('   -', f)
        return 2

    # ── companion（write-once 新建）────────────────────────────────
    comp_txt = (
        '# §261–§262 两节正文整块逐字归档（2026-11-30，App 纠偏轮 §263 按 APP-052④ 归档压缩）\n'
        '> 🔴 本文件为 **write-once 归档件**：以下两节正文**逐字**取自压缩前的 '
        '`status/app/STATUS_APP.md`，**一字未删、未改**；'
        '活文档保留各节**标题行**并各换 1 行指针行。\n'
        '\n'
        + title261.decode('utf-8') + '\n'
        + body261.decode('utf-8') + '\n'
        '\n'
        + title262.decode('utf-8') + '\n'
        + body262.decode('utf-8') + '\n'
    ).encode('utf-8')

    # ── 备份 + 原子替换 ───────────────────────────────────────────
    os.makedirs(BACKUP_DIR, exist_ok=True)
    bk = os.path.join(BACKUP_DIR, 'STATUS_APP.md.bak_app160_sec261_262')
    shutil.copy2(STATUS, bk)
    assert sha(open(bk, 'rb').read()) == sha(old), 'backup mismatch'

    tmp_c = COMP + '.tmp'
    with open(tmp_c, 'wb') as f:
        f.write(comp_txt)
    os.replace(tmp_c, COMP)

    tmp_s = STATUS + '.tmp'
    with open(tmp_s, 'wb') as f:
        f.write(new)
    os.replace(tmp_s, STATUS)

    print('✅ 已写入')
    print('   STATUS  : %d B → %d B  (行 %d → %d)' %
          (len(old), len(new), len(lines), len(new.split(b'\n'))))
    print('   COMPANION: %d B  sha256=%s' % (len(comp_txt), sha(comp_txt)))
    print('   BACKUP   : %s' % bk)
    print('   old sha256=%s' % sha(old))
    print('   new sha256=%s' % sha(new))
    print('   §261 body %d B → 指针 %d B' % (len(body261), len(PTR_261)))
    print('   §262 body %d B → 指针 %d B' % (len(body262), len(PTR_262)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
