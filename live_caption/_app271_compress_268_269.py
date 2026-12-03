# -*- coding: utf-8 -*-
"""压缩 STATUS_APP.md 的 §268 / §269 正文到 companion（APP-052④ 口径）。

🔴 纪律：
  · 只整块**逐字**归档正文，**保留 §N 标题行 ＋ 1 行指针行**（不删标题）
  · 🔴 **混合行尾**（本文件 57 CRLF / 103 LF）⇒ 必须用 `splitlines(keepends=True)`
    操作，**不能** `split('\n')` 重建（那会把 CRLF 规整成 LF ⇒ 假 FAIL）
  · 写后必做**反向还原证明**：剥掉新块＋指针行、还原旧正文 ⇒ 逐字节 == 压缩前基线
  · 临时文件 → os.replace（`open(p,'w')` 会先截断 ⇒ 0 B）
"""
from __future__ import annotations

import io
import os
import shutil
import sys
import hashlib

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMP = os.path.join(REPO, 'status', 'app',
                    'STATUS_APP_sec268_269_detail_20261203.md')
TMP = STATUS + '.compress.tmp'
BAK = STATUS + '.bak_sec274_compress'
NEW_TIME = sys.argv[1]

P268 = u'> 🔴 **§268 正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec268_269_detail_20261203.md`'
P269 = u'> 🔴 **§269 正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec268_269_detail_20261203.md`'


def find_block(lines, title_prefix):
    start = None
    for i, l in enumerate(lines):
        if l.rstrip(u'\r\n').startswith(title_prefix):
            start = i
            break
    assert start is not None, 'title not found: %s' % title_prefix
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].rstrip(u'\r\n').startswith(u'## '):
            end = j
            break
    return start, end


def crlf_count(s: str) -> int:
    return s.count(u'\r\n')


def main() -> int:
    raw = io.open(STATUS, 'rb').read()
    baseline = raw
    before_sha = hashlib.sha256(raw).hexdigest()
    before_len = len(raw)
    before_crlf = raw.count(b'\r\n')
    before_lf = raw.count(b'\n')

    text = raw.decode('utf-8')
    # 🔴 keepends=True ⇒ 每行保留自己的行尾 ⇒ 重建时逐字节可还原
    lines = text.splitlines(keepends=True)

    s268, e268 = find_block(lines, u'## §268 ')
    s269, e269 = find_block(lines, u'## §269 ')

    title268 = lines[s268]
    title269 = lines[s269]
    body268 = u''.join(lines[s268 + 1:e268])
    body269 = u''.join(lines[s269 + 1:e269])

    # 指针行沿用该节标题行的行尾风格（不引入新的行尾混用）
    term268 = u'\r\n' if title268.endswith(u'\r\n') else u'\n'
    term269 = u'\r\n' if title269.endswith(u'\r\n') else u'\n'

    comp_text = (u'# STATUS_APP §268 / §269 正文归档（2026-12-03）\n\n'
                 u'> 本文件是 `status/app/STATUS_APP.md` 中 **§268 / §269 两节正文**的'
                 u'**整块逐字归档**（APP-052④：正文放 companion，活文档留标题行＋指针行）。\n'
                 u'> **原文一字未删、未改**（仅在两节之间插入本归档说明行）。\n\n'
                 u'## §268 正文（逐字）\n\n' + body268 +
                 u'## §269 正文（逐字）\n\n' + body269)
    comp_bytes = comp_text.encode('utf-8')

    new_lines = (lines[:s268 + 1] + [P268 + term268] +
                 lines[e268:s269 + 1] + [P269 + term269] +
                 lines[e269:])
    new_text = u''.join(new_lines)

    sec274 = (u'## §274 待命轮续接（2026-12-03 16:18–16:31）｜接续死会话并补发 §273 '
              u'STATUS 邮件；本轮无新纠偏\n'
              u'- **§274 正文已落 companion** ⇒ '
              u'`status/app/STATUS_APP_sec274_20261203.md`；本节要点：本轮 **无新'
              u'纠偏**（六通道全查：LAN max APP-169／QQ `[APP]` 最新仍 APP-159／'
              u'垃圾箱 0／全仓 `APP-17x` 命中 0）⇒ `last_ack` **保持 APP-169 不变**；'
              u'上一会话（token `21db1ee1`，note「已提交 a3cb0be9，准备发 STATUS '
              u'邮件」，心跳停 175 min 前）**在提交之后、发信之前死亡** ⇒ 按 APP-056 '
              u'TAKEOVER 接手，**从断点继续、未重做任何已完成动作**；🔴 本轮唯一缺口＝'
              u'**补发 §273 STATUS 邮件**（正文从磁盘读、无人工转写 ⇒ 实发 SHA256 '
              u'`1f7cfd069e033a19…`／14 685 B，msg '
              u'`msg_JL6X7X4UdL5ojBTcyAJKsgh_gC3cb-qCU2XfKGb4hh0Grw`，16:28:56 '
              u'发出）⇒ **取回核对 27 PASS / 0 FAIL**（layer1 正文等价 **True**／'
              u'layer2 字节相同 **False**，服务端 HTML 存储 ⇒ **layer2 只作观测不作'
              u'判据**）；反证组真改服务端原文尾地标 ⇒ 判据**立刻翻 FAIL**（有鉴别力）；'
              u'🟢 发信前对 §273 关键断言做 **8 项独立复核全 ✅**（v2.7 目录 24 G／'
              u'EXT 两处均 0.4.29／models/mt 仅 mt3-int8sym-cw-q／SoX 已入包／包内 '
              u'ACCEPTED 命中 0／快捷方式 2/2 in_v27／待删 39 个／纠偏文件只读未改）；'
              u'🔴 本轮自查抓到 **1 个判据设计错误**（初版把「layer2 字节相同」当闸门 '
              u'⇒ 必然假 FAIL，已按 §267 口径改为观测项）⇒ **判据缺陷，非产品缺陷**；'
              u'本轮**未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK**、'
              u'未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动。\n')
    new_text = new_text + sec274

    old_hdr = u'更新时间: 2026-12-03 13:22:50'
    new_hdr = u'更新时间: ' + NEW_TIME
    assert new_text.count(old_hdr) == 1
    new_text = new_text.replace(old_hdr, new_hdr, 1)

    new_bytes = new_text.encode('utf-8')

    # ── 写前真不变量 ──
    assert new_text.count(title268) == 1 and new_text.count(title269) == 1
    assert new_text.count(P268) == 1 and new_text.count(P269) == 1
    assert body268.strip() not in new_text
    assert body269.strip() not in new_text
    assert body268 in comp_text and body269 in comp_text

    # 🔴 反向还原证明（**逐字节** == 压缩前基线）
    restore = new_text
    assert restore.endswith(sec274)
    restore = restore[:-len(sec274)]
    restore = restore.replace(P268 + term268, body268, 1)
    restore = restore.replace(P269 + term269, body269, 1)
    restore = restore.replace(new_hdr, old_hdr, 1)
    if restore.encode('utf-8') != baseline:
        # 打印首个差异位置，便于定位
        rb, bb = restore.encode('utf-8'), baseline
        for i in range(min(len(rb), len(bb))):
            if rb[i] != bb[i]:
                print('DIFF at byte %d' % i)
                print('restored: %r' % rb[max(0, i - 60):i + 60])
                print('baseline: %r' % bb[max(0, i - 60):i + 60])
                break
        else:
            print('len differ: restored=%d baseline=%d' % (len(rb), len(bb)))
        raise AssertionError('reverse-restoration FAILED')

    assert len(new_bytes) <= 40000, 'over limit: %d' % len(new_bytes)
    assert new_bytes.count(b'last_ack: APP-169') == 1
    removed_crlf = crlf_count(body268) + crlf_count(body269)
    added_crlf = (1 if term268 == u'\r\n' else 0) + (1 if term269 == u'\r\n' else 0)
    assert new_bytes.count(b'\r\n') == before_crlf - removed_crlf + added_crlf, \
        'CRLF accounting mismatch'

    shutil.copy2(STATUS, BAK)
    with io.open(COMP, 'wb') as f:
        f.write(comp_bytes)
    with io.open(TMP, 'wb') as f:
        f.write(new_bytes)
    os.replace(TMP, STATUS)

    after = io.open(STATUS, 'rb').read()
    assert after == new_bytes, 'post-write mismatch'
    print('STATUS bytes %d -> %d (delta %d)' % (before_len, len(after),
                                               len(after) - before_len))
    print('CRLF %d -> %d   LF %d -> %d' % (before_crlf, after.count(b'\r\n'),
                                          before_lf, after.count(b'\n')))
    print('COMP bytes %d  sha %s' % (len(comp_bytes),
                                     hashlib.sha256(
                                         comp_bytes).hexdigest()[:16]))
    print('reverse-restoration: PASS (byte-identical to baseline)')
    print('sha before %s after %s' % (before_sha[:16],
                                     hashlib.sha256(after).hexdigest()[:16]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
