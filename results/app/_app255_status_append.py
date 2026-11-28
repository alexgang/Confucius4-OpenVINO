# -*- coding: utf-8 -*-
"""§255：向 status/app/STATUS_APP.md 字节层追加 §255 章节 ＋ 更新头部「更新时间」。

🔴 为什么不用 Edit/Write 直接改 STATUS：STATUS_APP.md 是混合行尾（76 CRLF + 22 LF）
   ⇒ Edit/Write 会规整行尾 ⇒ 必须二进制读写（§236 坑⑥）。

🔴 定点写入三件套：① 备份 ② 写前在内存跑真不变量 ③ 临时文件 → os.replace ④ 写后复核。
🔴 真不变量：旧正文除「更新时间」那一处外**逐字未变**（还原式反推 == 原件）。
"""
import hashlib
import io
import os
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BACKUP = os.path.join(REPO, 'status', 'app',
                      'STATUS_APP.md.bak_app255_append')
TMP = P + '.tmp_app255'

# 🔴「更新时间」用 Get-Date 实测值（PowerShell 工具实测 2026-11-29 06:24），禁止推算
NEW_TS = '2026-11-29 06:24'
OLD_TS = '2026-11-29 03:15'
TS_KEY = '更新时间'

SECTION = (
    '## §255 App 巡检轮（**接续死会话**：租约 TAKEOVER，上一会话 03:11 死、03:16 写完 §254 但**未提交未发信**）'
    '｜🟢 **独立复核 §254 全部产物通过**（交付件 7/7 ＋ STATUS 写入 7/7 ＋ 实发件字节相同）'
    '｜🟢 **闭合 §254 断点**：提交 `29a9434` ＋ 推送 ＋ STATUS 邮件已发并核对 PASS'
    '｜🔴 **本轮修掉 3 处真缺陷**（邮件正文漂移数字／§253 发信脚本**地标写死**致假 FAIL／'
    '反证组把「改大小写」与「长度不等」捆死 ⇒ 恒假）'
    '｜`last_ack` **仍 APP-158**（无新纠偏）\n'
    '> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec255_detail_20261129.md`**'
    '（含 §0 本轮性质与顺序（TAKEOVER 断点）、§1 六通道逐通道证据（无新纠偏）、'
    '§2 独立复核 §254 全部产物 **21/21**（交付件 7/7 ＋ STATUS 写入 7/7 ＋ '
    '**player.js 字节级独立复核 `BYTE_IDENTICAL=True`** ＋ 闸门缺编码检查的根因复核）、'
    '§3 闭合 §254 断点（提交 `29a9434` ＋ 推送 ＋ 发信 ＋ **实发件字节相同 PASS**）、'
    '§4 **本轮修掉 3 处真缺陷**（含 §253 脚本地标写死 ⇒ 跨节复用必假 FAIL 的沉淀）、'
    '§5 git/打包纪律复核、§6 未做与待裁定、§7 收尾指纹）\n'
)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    orig = io.open(P, 'rb').read()
    print('基线 %d B  sha256 %s  CRLF %d  LF %d' %
          (len(orig), sha(orig), orig.count(b'\r\n'),
           orig.count(b'\n') - orig.count(b'\r\n')))
    shutil.copy2(P, BACKUP)
    print('备份 → %s' % BACKUP)

    # ── ② 写前在内存跑真不变量 ──
    assert orig.count(OLD_TS.encode('utf-8')) == 1, '更新时间旧值命中数 != 1'
    assert orig.count(TS_KEY.encode('utf-8')) == 1, '更新时间键命中数 != 1'
    assert '§255'.encode('utf-8') not in orig, '§255 已存在（防重复追加）'
    n_crlf_before = orig.count(b'\r\n')
    n_lf_before = orig.count(b'\n') - n_crlf_before

    new = orig.replace(OLD_TS.encode('utf-8'), NEW_TS.encode('utf-8'))
    assert new.count(NEW_TS.encode('utf-8')) == 1
    assert new.count(OLD_TS.encode('utf-8')) == 0
    # 头部替换不得动行尾
    assert new.count(b'\r\n') == n_crlf_before
    assert (new.count(b'\n') - new.count(b'\r\n')) == n_lf_before

    block = SECTION.encode('utf-8')
    out = new + block
    # 真不变量：旧正文除「更新时间」那一处外逐字未变（还原式反推）
    assert out[:len(new)].replace(NEW_TS.encode('utf-8'),
                                  OLD_TS.encode('utf-8')) == orig, '旧正文被改动！'
    assert out.count(b'\r\n') == n_crlf_before, 'CRLF 数变了'
    assert (out.count(b'\n') - out.count(b'\r\n')) == \
        n_lf_before + block.count(b'\n'), 'LF 数不符'
    assert out.endswith(b'\n') and not out.endswith(b'\r\n')

    # 限额（APP-052④）：≤40 000 B / ≤300 行
    assert len(out) <= 40000, '超出字节限额：%d' % len(out)
    assert out.count(b'\n') <= 300, '超出行数限额：%d' % out.count(b'\n')

    # ── ③ 临时文件 → os.replace ──
    with io.open(TMP, 'wb') as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(TMP, P)

    final = io.open(P, 'rb').read()
    print('写后 %d B  sha256 %s  CRLF %d  LF %d  行 %d' %
          (len(final), sha(final), final.count(b'\r\n'),
           final.count(b'\n') - final.count(b'\r\n'), final.count(b'\n')))
    assert final == out, '落盘字节与内存不一致'
    assert final.count('§255'.encode('utf-8')) >= 1
    print('OK：字节层追加完成；旧正文除更新时间外逐字未变；限额内')
    return 0


if __name__ == '__main__':
    sys.exit(main())
