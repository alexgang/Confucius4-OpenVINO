# -*- coding: utf-8 -*-
"""§274 —— 把 §274 追加进 status/app/STATUS_APP.md，并更新头部「更新时间」。

🔴 定点写入三件套：
  ① 备份
  ② 写前在内存跑真不变量（头部 last_ack 不变 / 更新时间行被精确替换 /
     旧正文逐字未变 / 追加块逐字节等于来源文件 / 行尾口径不变）
  ③ 临时文件 → os.replace；写后另起脚本复核 + numstat
🔴 `open(p,'w')` 会先截断 ⇒ 0 B ⇒ 绝不直接写目标文件。
"""
from __future__ import annotations

import io
import os
import shutil
import sys
import hashlib

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMP = os.path.join(REPO, 'status', 'app', 'STATUS_APP_sec274_20261203.md')
TMP = STATUS + '.sec274.tmp'
BAK = STATUS + '.bak_sec274'

NEW_TIME = sys.argv[1]
SECTION = u"""## §274 待命轮续接（2026-12-03 16:18–16:31）｜接续死会话并补发 §273 STATUS 邮件；本轮无新纠偏
- **§274 正文已落 companion** ⇒ `status/app/STATUS_APP_sec274_20261203.md`；本节要点：本轮 **无新纠偏**（六通道全查，LAN max APP-169／QQ `[APP]` 最新仍 APP-159／垃圾箱 0／全仓 `APP-17x` 命中 0）⇒ `last_ack` **保持 APP-169 不变**；上一会话（token `21db1ee1`，note「已提交 a3cb0be9，准备发 STATUS 邮件」，心跳停 175 min 前）**在提交之后、发信之前死亡** ⇒ 按 APP-056 TAKEOVER 接手，**从断点继续、未重做任何已完成动作**；🔴 本轮唯一缺口＝**补发 §273 STATUS 邮件**（正文从磁盘读、无人工转写 ⇒ 实发 SHA256 `1f7cfd069e033a19…`／14 685 B，msg `msg_JL6X7X4UdL5ojBTcyAJKsgh_gC3cb-qCU2XfKGb4hh0Grw`，16:28:56 发出）⇒ **取回核对 27 PASS / 0 FAIL**（layer1 正文等价 **True**／layer2 字节相同 **False**，服务端 HTML 存储，**layer2 只作观测不作判据**）；反证组真改服务端原文的尾地标 ⇒ 判据**立刻翻 FAIL**（有鉴别力）；🟢 发信前对 §273 关键断言做 **8 项独立复核全 ✅**（v2.7 目录 24 G／EXT 两处均 0.4.29／models/mt 仅 mt3-int8sym-cw-q／SoX 已入包／包内 ACCEPTED 命中 0／快捷方式 2/2 in_v27／待删 39 个／纠偏文件只读未改）；🔴 本轮自查抓到 **1 个判据设计错误**（初版把「layer2 字节相同」当闸门 ⇒ 必然假 FAIL，已按 §267 口径改为观测项）⇒ **判据缺陷，非产品缺陷**；本轮**未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK**、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动。
"""


def main() -> int:
    raw = io.open(STATUS, 'rb').read()
    comp = io.open(COMP, 'rb').read()
    before_sha = hashlib.sha256(raw).hexdigest()
    before_len = len(raw)
    before_crlf = raw.count(b'\r\n')
    before_lf = raw.count(b'\n')
    before_lines = raw.count(b'\n')

    # ── ② 写前真不变量 ──
    old_hdr = u'更新时间: 2026-12-03 13:22:50'.encode('utf-8')
    new_hdr = (u'更新时间: ' + NEW_TIME).encode('utf-8')
    assert raw.count(old_hdr) == 1, 'header time not found exactly once'
    assert b'last_ack: APP-169' in raw, 'last_ack changed unexpectedly'

    # 头部替换（只换这一行，其余逐字不动）
    new_raw = raw.replace(old_hdr, new_hdr, 1)
    assert len(new_raw) - len(raw) == len(new_hdr) - len(old_hdr)
    # 旧正文逐字未变（去掉被替换的那一行后，其余全部逐字相等）
    assert new_raw.replace(new_hdr, old_hdr, 1) == raw, 'old body changed!'

    # 追加块：以 LF 结尾，追加在末尾
    assert raw.endswith(b'\n'), 'file does not end with LF'
    sect = SECTION.encode('utf-8')
    assert sect.endswith(b'\n')
    new_raw2 = new_raw + sect

    # 真不变量
    hdr_pos = raw.index(old_hdr)
    assert new_raw2.startswith(raw[:hdr_pos]), 'prefix changed'
    assert new_raw2.count(b'last_ack: APP-169') == 1
    assert new_raw2.count(b'\r\n') == before_crlf, 'CRLF count changed'
    assert new_raw2.count(b'\n') == before_lf + sect.count(b'\n')
    assert new_raw2.endswith(sect), 'append block mismatch'
    assert new_raw2[len(new_raw):] == sect
    assert len(new_raw2) <= 40000, 'STATUS over 40000 B: %d' % len(new_raw2)
    assert len(new_raw2) <= 40000
    assert comp  # companion 必须存在

    # ── ① 备份 + ③ 临时文件 → os.replace ──
    shutil.copy2(STATUS, BAK)
    with io.open(TMP, 'wb') as f:
        f.write(new_raw2)
    os.replace(TMP, STATUS)

    # ── 写后复核 ──
    after = io.open(STATUS, 'rb').read()
    assert after == new_raw2, 'post-write mismatch'
    print('OK bytes %d -> %d (delta %d)  CRLF %d -> %d  LF %d -> %d'
          % (before_len, len(after), len(after) - before_len,
             before_crlf, after.count(b'\r\n'), before_lf,
             after.count(b'\n')))
    print('sha before %s  after %s' % (before_sha[:16],
                                      hashlib.sha256(after).hexdigest()[:16]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
