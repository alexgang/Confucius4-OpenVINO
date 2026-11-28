# -*- coding: utf-8 -*-
"""§253：**把 §253 指针行追加到 `status/app/STATUS_APP.md` ＋ 更新头部 `last_ack`／`更新时间`**。

🔴 写法纪律（§225/§235/§236）：
  ① 写前**备份**；
  ② 写前在内存里跑**真不变量**（行尾／字节等长检查另算）＋ **还原式复核**；
  ③ 临时文件 → `os.replace`（原子落位）；
  ④ 写后**另起脚本复核** ＋ `git diff --numstat`。

🔴 本次只做两件事（**不改任何旧章节**）：
  - 头部 `last_ack: APP-158（＋LOCK-002）` ⇒ **保持不变**（无新纠偏 ⇒ 不改）
  - 头部 `更新时间:` ⇒ 改成实测 `Get-Date` 值
  - 文件末尾**追加** §253 的标题行 ＋ 1 行指针行
"""
from __future__ import annotations

import io
import os
import re
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BAK = os.path.join(REPO, 'status', 'app',
                   'STATUS_APP.md.bak_app253_append')
DETAIL = os.path.join(REPO, 'status', 'app',
                       'STATUS_APP_sec253_detail_20261129.md')
NEW_TIME = '2026-11-29 01:51'

POINTER = (
    '## §253 接续上一会话（**TAKEOVER**：租约心跳停在 68 分钟前，上一会话已死）｜'
    '**六通道复核 ⇒ 无新 App 纠偏**（`last_ack` **仍 APP-158**）｜🟢 **独立复核 §252 的 APP-158 产物全部通过**'
    '（README 区间**从交付 zip 内实测**／zip↔目录 12 448=12 448 三项 0／隔离 `--check` rc=0／'
    '历史改写 39 个 invert-path／**提交 `183ec52` 的真实 48 个文件 RULES §0 独立重扫全干净**）｜'
    '🔴 **修掉 3 处真缺陷**：① **§252 的发信证据从未入库**且判据**已不可复现**（`C:\\Temp` 被清）'
    '⇒ 从已发箱**取回落盘并入库四件套** ② **§252 判据自身有缺陷**（只处理 `<br />`，'
    '服务端实际发 `<br  />` 两个空格 ⇒ 凭空少 133 B ⇒ **假 FAIL**）已修 ③ '
    '**「实发件＝入库件逐字节相同」不成立**（9 处真实差异，**发出前**产生：'
    '反证＝§251 同路径**逐字节相同**且 emoji/带圈数字全部保留 ⇒ **服务端不做这些变换**）'
    '｜🟢 **但正文没有丢**：字形规范化后 **3385 == 3385 逐字节相同** ⇒ **reviewer 收到的内容完整**'
    '（**如实报告**：字节层 **不**相同）｜🔴 **如实登记**：§252 的 **55／51／48** 三个文件数互相矛盾 ⇒ '
    '**48 是唯一可核口径**（55/51 **无清单无落盘输出，不可复现，不采信**）｜🟢 顺手清掉陈旧追踪引用 '
    '`refs/remotes/app158/main`（**删前已验无数据丢失**）｜🟢 未打包／零推理·计时（**未取 MACHINE_LOCK**）／'
    '未调 MiniMax／未连 B 机｜🟢 **未改 `CORRECTIONS_APP.md`**（收尾四项指纹逐字一致）｜**本条需等 reviewer 复核**\n'
    '> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec253_detail_20261129.md`**'
    '（含 §0 本轮性质与顺序、§1 六通道逐通道证据、§2 独立复核 §252 产物（含 48 文件 RULES §0 重扫）、'
    '§3 三处真缺陷的根因与修法＋决定性反证、§4 三个文件数矛盾的判定、§5 未做/待裁定、§6 纪律自查、§7 证据索引）\n')


def main() -> int:
    if not os.path.isfile(STATUS):
        print('缺 STATUS 文件')
        return 1
    orig = io.open(STATUS, encoding='utf-8', newline='').read()

    # ── 备份 ──
    shutil.copy2(STATUS, BAK)
    print('备份 ⇒ %s (%d B)' % (BAK, os.path.getsize(BAK)))

    # ── 写前真不变量（在内存里跑） ──
    assert 'last_ack: APP-158' in orig, '头部 last_ack 不是 APP-158 ⇒ 中止'
    assert '## §253' not in orig, '§253 已存在 ⇒ 中止（避免重复追加）'
    assert orig.endswith('\n'), '原文件不以换行结尾 ⇒ 中止'
    n_lines_before = orig.count('\n')
    n_bytes_before = len(orig.encode('utf-8'))

    # ── 构造新内容：只改「更新时间」＋ 末尾追加 ──
    new = re.sub(r'(?m)^更新时间: .*$', '更新时间: ' + NEW_TIME, orig, count=1)
    assert new != orig, '「更新时间」替换未生效 ⇒ 中止'
    assert new.count('更新时间:') == orig.count('更新时间:'), '时间戳行数变了 ⇒ 中止'
    # 旧章节逐字未变（除头部那一行）：从「更新时间」行之后开始比
    def body_after_ts(t: str) -> str:
        m = re.search(r'(?m)^更新时间: .*$', t)
        assert m is not None, '找不到「更新时间」行 ⇒ 中止'
        return t[m.end():]

    old_body = body_after_ts(orig)
    new_body = body_after_ts(new)
    assert new_body.startswith(old_body), '旧正文被改动了 ⇒ 中止'
    # 追加
    new = new + POINTER

    # ── 还原式复核：新内容必须能用「去掉追加段 + 还原时间戳」还原成原内容 ──
    back = new[:len(new) - len(POINTER)]
    back = re.sub(r'(?m)^更新时间: .*$',
                  re.search(r'(?m)^更新时间: .*$', orig).group(0), back, count=1)
    assert back == orig, '还原式复核 FAIL ⇒ 中止'
    # 不变量：旧内容是新内容的严格前缀（除头部那一行）
    assert new.count('\n') == n_lines_before + POINTER.count('\n'), '行数增量异常 ⇒ 中止'
    print('内存复核 PASS：旧 %d 行 / %d B ⇒ 新 %d 行 / %d B'
          % (n_lines_before, n_bytes_before, new.count('\n'),
             len(new.encode('utf-8'))))

    # ── 原子落位（临时文件 → os.replace） ──
    tmp = STATUS + '.tmp_app253'
    with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new)
    # 落位前再核一次临时文件
    chk = io.open(tmp, encoding='utf-8', newline='').read()
    assert chk == new, '临时文件内容不一致 ⇒ 中止'
    os.replace(tmp, STATUS)
    print('已落位 ⇒ %s (%d B)' % (STATUS, os.path.getsize(STATUS)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
