# -*- coding: utf-8 -*-
"""§254：向 status/app/STATUS_APP.md 字节层追加 §254 章节 ＋ 更新头部「更新时间」。

🔴 为什么不用 Edit/Write 直接改 STATUS：STATUS_APP.md 是混合行尾（76 CRLF + 20 LF）
   ⇒ Edit/Write 会规整行尾 ⇒ 必须二进制读写（§236 坑⑥）。

🔴 定点写入三件套：① 备份 ② 写前在内存跑真不变量 ③ 临时文件 → os.replace ④ 写后复核。
"""
import os
import io
import hashlib
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BACKUP = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md.bak_app254_append')
TMP = P + '.tmp_app254'

# 🔴「更新时间」用 Get-Date 实测值（PowerShell 工具实测 2026-11-29 03:15），禁止推算
NEW_TS = '2026-11-29 03:15'
OLD_TS = '2026-11-29 01:51'
TS_KEY = '更新时间'

SECTION = (
    '## §254 App 巡检轮（**待命轮**：六通道复核**无新 reviewer 纠偏**，`last_ack` **仍 APP-158**）'
    '｜🟢 **独立复核交付件 7/7 PASS**（含反证组 5/5 鉴别力）'
    '｜🔴 **定位 §251 系统性缺口仍未闭合**：45 项出包闸门**不查 U+FFFD**，'
    '且 §251 缺陷文件 `ext/extension/player.js` **恰在闸门逐字节比对范围之外**'
    ' ⇒ 建议加第 46 项（**本轮未擅自改出包流程**）\n'
    '> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec254_detail_20261129.md`**'
    '（含 §0 本轮性质与顺序、§1 六通道逐通道证据、§2 独立复核交付件 7/7'
    '（12 448=12 448／区间／乱码／反证组 5/5）、'
    '§3 新事实：交付 zip 内 player.js 与 EXT 修复提交 `4868a29` **逐字节相同**'
    ' ⇒ §251 乱码缺陷**不在客户件里**、'
    '§4 系统性缺口（闸门不查 U+FFFD ＋ ⑰ 只覆盖 `ext/bridge`）与建议、'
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
    assert '§254'.encode('utf-8') not in orig, '§254 已存在（防重复追加）'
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
    # 真不变量：旧正文除「更新时间」那一处外逐字未变
    assert out[:len(new)].replace(NEW_TS.encode('utf-8'),
                                  OLD_TS.encode('utf-8')) == orig, '旧正文被改动！'
    assert out.count(b'\r\n') == n_crlf_before, 'CRLF 数变了'
    assert (out.count(b'\n') - out.count(b'\r\n')) == n_lf_before + block.count(b'\n')
    assert out.endswith(b'\n') and not out.endswith(b'\r\n')

    # ── ③ 临时文件 → os.replace ──
    with io.open(TMP, 'wb') as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(TMP, P)

    final = io.open(P, 'rb').read()
    print('写后 %d B  sha256 %s  CRLF %d  LF %d' %
          (len(final), sha(final), final.count(b'\r\n'),
           final.count(b'\n') - final.count(b'\r\n')))
    assert final == out, '落盘字节与内存不一致'
    assert final.count('§254'.encode('utf-8')) >= 1
    print('OK：字节层追加完成；旧正文除更新时间外逐字未变')
    return 0


if __name__ == '__main__':
    sys.exit(main())
