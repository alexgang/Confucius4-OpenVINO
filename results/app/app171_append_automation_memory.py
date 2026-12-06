# -*- coding: utf-8 -*-
"""app171_append_automation_memory.py —— 追加本轮巡检摘要到 automation memory。

🔴 纪律：memory.md 是**累积型**文件 ⇒ 只**追加**，**绝不 Write 覆盖**。
"""
from __future__ import annotations

import os
import sys

P = (r'C:\Users\Trekker-PTL\confucius4-openvino\.workbuddy\memory'
     r'\automations\c773e368-530e-4404-9b0d-66da2193cbf6\memory.md')

NOTE = """
- **2026-12-06 20:00-20:20 · 待命轮（承接上一会话的遗留项）**：
  - **通道复核**：QQ 收件箱 `after=2026-12-03T12:00:00Z` 全量列举 **0 封**；收件箱最新 3 封为 12-03 的 `[NAS]`/`[FQ]` 交接 + 12-02 的 ASR-070 回执（**非 App 纠偏**）；`spam`/`trash` 均空；主题检索 `APP-` 最新为 **APP-159（11-28）**。局域网 `CORRECTIONS_APP.md` = **82 500 B**／SHA256 `b239ee4b…`／mtime 2026-12-04 10:54:28／**27 条**／max **APP-171** ⇒ **与 last_ack 相等 ⇒ 无新纠偏** ⇒ 本轮**不执行任何新纠偏**，只闭合上轮遗留的 STATUS 邮件。
  - **上轮遗留项已闭合**：APP-170/171 的 STATUS 正文早已落盘（`status/app/STATUS_APP_sec292_293_email_body_20261206.txt`）但**始终没发出去**（上轮 MCP `SendMessage` 的 `to` 数组序列化不稳定报 "must be array"）。本轮**逐条核查 sent 夹**（检索 `APP-171`/`C4`/`STATUS`）确认**确实没发过** ⇒ 不是「发过没搜到」⇒ 补发：MCP 两步（42801 → `ctk_` → **原样重发** ⇒ `queued:true`），`message_id=msg_Le3DNfIcs6U3HVmOrUG0PzazBDH_lg0fhhfk4OKKrOFHtA`，`sent_at=2026-12-06T12:14:20Z`，收件人 `alexchen7694@agent.qq.com`。
  - **发信前逐条复核数字**（全部回到结果文件原始字段）：`app170_delivery_copy.json`（n_files 41 784／bytes 24 960 637 649／excluded_leftovers []／src_untouched 41 789）、`app170_bridge_cold_evidence.json`（empty_assert 0／wall_s 86.07／timing_valid true）、`app171_guard_scan.json`（n_hit_paths 0）、闸门自检**实跑 14/14**、单测**实跑 99/99**。🔴 **订正一处过期数字**：正文初稿的「3020 个文件」是发信前最后一次扫描的旧值，`8d675072` 已把验收扫描刷新为 **3071**（命中仍 0）⇒ 字节层改成 3071。🔴 **口径说明**：STATUS §292/§293 写的「闸门自检 53/53」是**当时中间态**数字 ⇒ **现行实测是 14/14（自检脚本）＋ 99/99（单测）** ⇒ 邮件写 99（可复核的那个）⇒ 在 §294 注明「§292/§293 的 53/53 以本节口径为准」，**旧章节不改**。
  - **实发件核对（两层报告）**：`app171_fetch_sent_email.py`（token **只在内存** HKDF-SHA256+AES-GCM 解密、AAD=`userId|serverKey|fieldName`、**明文不落盘**、**只读不发**）＋ `app171_verify_sent_email.py` ⇒ 服务端把 PLAIN **转成 HTML**（`&nbsp;`/`<br  />`）⇒ 反向规范化后 **正文等价 = true**（sha256 `f259095f…`，两侧各 2 555 字符）／**字节相同 = false**（HTML 化必然不同 ⇒ 不采信「实发＝入库件逐字节相同」）／**三地标全中**（按本节**参数化**地标）／**反证组有效**（把 `41784` 改 `99999` ⇒ sha 变化 ⇒ 判据有鉴别力）。
  - **压缩**：追加 §294 前活文档 39 995 B/198 行（上限 40 000 B/300 行）⇒ 把 **§292+§293 整块逐字归档**到 `status/app/STATUS_APP_sec292_293_detail_20261206.md`（13 533 B），活文档留指针行 ⇒ 归档后 **27 413 B/99 行**；归档前先验两节与 **git HEAD 逐字一致**（§292 6 781 B／§293 6 499 B）＋ **反向还原证明 == 归档前基线**。🔴 **一次假 FAIL 已修**：初版脚本还原时把**含标题行的归档块**整块接回 ⇒ 标题行重复 ⇒ 断言 FAIL ⇒ **已从备份完整还原**（39 995 B，SHA `de326e32…`）并改为「只接回标题行之后的部分」后重跑通过 ⇒ **判据失败时零改动**纪律生效。
  - **§294 已追加**：活文档 **35 199 B / 154 行**（限额内）／23 节／`last_ack` 唯一＝APP-171／`更新时间` 用实测 20:16:04／**U+FFFD 0**。
  - **提交推送**：`d00dde09`（**1 个普通提交**、10 个文件）⇒ pre-commit 两道闸 PASS（闸A 0／闸B 0）⇒ 走**正常 pre-push hook**（未用 --no-verify）⇒ 推送范围 1 提交/10 blob、两道闸 PASS ⇒ 已推 `origin/main`（`8d675072..d00dde09`）。**未 force push、未改写历史**。
  - 🔴 **新坑（发信证据放 `results/` 会被 hook 拦）**：`results/**` 下 `.json/.html` **默认拦截**（APP-170 §2 改成白名单制）⇒ 实发件证据（`app171_status_email_api.json` / `_sent.html` / `_sent.json`）**必须放 `status/app/`** ⇒ 已移过去并改脚本输出路径、重跑 fetch+verify（ALL_OK）。`.py` 脚本在 `results/` 仍可入库（沿用 `app171_*.py` 先例）。
  - 🔴 **新坑（STATUS 裸 CR 判据）**：该文件**本来就有** 1 个裸 CR + 56 CRLF + 42 LF（**HEAD 里就有**）⇒ 判据必须写成「**计数不增加**」，不能写「全文无 CR」⇒ 否则必然假 FAIL。
  - **交付副本对账**（独立复算）：源 `Confucius4_LiveCaption_v2.7` 48 836 文件 ⇒ 剔 `__pycache__`/`.tmp_*` 后 41 827 ⇒ 再剔 3 个具名排除项（`.tmp_e2e_bridge.log`/`.pid`/`ext/bridge_token.txt`）⇒ 41 824 ⇒ 再剔 38 个 `node_modules` + 2 个 `results/mt2_accuracy.*` = **41 784** = **交付副本实测值** ⇒ **零漏零多**；源 v2.7 在拷贝时刻**之后 0 个文件被改** ⇒ **用户自用目录未被触碰**。
  - **纪律**：**未改** `CORRECTIONS_APP.md`（收尾指纹逐字节一致）｜**未提交**它（reviewer 的 ` M` 原样保留）｜**未吞** `status/asr/STATUS_ASR.md` 的 ` M`｜**未打包**（用户规则）｜**未签** ACCEPTED｜**未动**用户 v2.7｜**未改** ext｜**未在客户包里跑 e2e**｜**未调** MiniMax｜**未在 CPU 上跑推理/测速**。
"""


def main() -> int:
    # 🔴🔴 **断言必须在写盘之前**（本轮自损事故的根因）：
    #    初版把断言写在落盘**之后** ⇒ 首次失败时内容**已经写进去了**；
    #    重跑又写一次 ⇒ 同一段出现 **2 份**；随后为了修重复又写了一个脚本，
    #    而那个脚本**逻辑写反** ⇒ 把**前面全部历史**当成重复段删掉（450 284 B → 5 459 B）。
    #    ⇒ 纪律：**先判后写** ＋ **幂等（已在就跳过）** ＋ **写前备份**。
    MARK = '2026-12-06 20:00-20:20'
    t0 = open(P, encoding='utf-8').read()
    if MARK in t0:
        print('ALREADY_PRESENT -> 幂等跳过（不写）')
        return 0
    # 本段自身不含 U+FFFD
    assert NOTE.count('\ufffd') == 0, '追加段自身含 U+FFFD'

    before = os.path.getsize(P)
    with open(P, 'ab') as f:
        f.write(NOTE.encode('utf-8'))
        f.flush()
        os.fsync(f.fileno())
    after = os.path.getsize(P)
    print('memory.md %d -> %d bytes' % (before, after))

    # 写后复核
    t = open(P, encoding='utf-8').read()
    assert t.count(MARK) == 1, '追加段数异常 = %d' % t.count(MARK)
    assert t.startswith(t0), '旧内容被改动'
    seg = t[t.index(MARK):]
    assert seg.count('\ufffd') == 0, '追加段含 U+FFFD'
    print('APPEND_OK (added segment U+FFFD=0)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
