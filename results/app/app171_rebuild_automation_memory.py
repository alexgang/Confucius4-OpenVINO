# -*- coding: utf-8 -*-
"""app171_rebuild_automation_memory.py —— **重建** automation memory 里丢失的两轮记录。

🔴 事故经过（本轮自损，已修复）：
  ① `app171_append_automation_memory.py` 的断言**写在落盘之后** ⇒ 第一次失败时内容
     已经写进去了；② 重跑又写了一次 ⇒ 同一段出现 **2 份**；
  ③ `app171_repair_automation_memory.py` 的**逻辑写反了**（把 `starts[-1]` 当成保留起点，
     实际它算的是「最后一份的起点」却把**前面全部历史**当重复段删掉）
     ⇒ `memory.md` 从 450 284 B 掉到 **5 459 B**（历史几乎全丢）。

## 修复路径
  · 从 **`memory.md.overwritten_20261204_app291`（414 348 B）** 还原完整历史（该备份含
    到 §290 轮的全部条目）⇒ 已还原；
  · 丢失的是 **APP-170/171 那一轮（12-06 19:55）** 与 **本轮（12-06 20:20）** 两条
    ⇒ 用 `.workbuddy/memory/2026-12-06.md`（**独立 append-only 日志，完整保留了
    APP-170/171 的全部细节**）＋ 本轮已落盘的证据**重建**这两条。

## 纪律
- 本文件是**累积型** ⇒ 只**追加**，**绝不覆盖**；
- 写前**备份**（`.bak_before_app171_rebuild`）；
- 写后**独立复核**：两条记录都在、U+FFFD 计数不增、字节数合理。
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sys

D = (r'C:\Users\Trekker-PTL\confucius4-openvino\.workbuddy\memory'
     r'\automations\c773e368-530e-4404-9b0d-66da2193cbf6')
P = os.path.join(D, 'memory.md')

NOTE_ROUND_170_171 = """
- **2026-12-06 19:55 · App 轮：执行 APP-170 + APP-171**（last_ack APP-169 → APP-171）
  - 租约：`session_lease.py acquire app` ⇒ **TAKEOVER**（上轮 token `0a6c945e` 心跳停 75 min 前、已死）⇒ 本轮 token `82c4a167`，**从断点继续**（未重做上轮已提交的 §1/§2/§3a 与 §3b 证据）。
  - **通道**：QQ 收件箱**无 reviewer 新邮件**（`APP-171` 检索 0 命中；最新 12-03 为 NAS/FQ 交接，非 App 纠偏）⇒ 纠偏只来自 LAN `CORRECTIONS_APP.md`。
  - **指纹**：开工与收尾**逐字节一致**（82 500 B／SHA256 `b239ee4b…`／mtime 2026-12-04 10:54:28／27 条／max APP-171）⇒ **本轮未改该文件一字**，reviewer 未中途追加。
  - **APP-170 §1**：15 个待命轮状态脚本已 `git rm`（提交 `06b47eb4`）；🔴 **撤回 §289 的「未提交、未推送」**（实际有 3 个提交 `1fa84159`/`0fd8371c`/`3fcb3e76`）⇒ 在 §292 写明，旧章节**不回头改**。
  - **APP-170 §2**：hook 路径闸改**默认拦截＋白名单**（提交 `fa767c92`）；内容闸补中文参考译文（CJK 键 0→384）。
  - **APP-170 §3a**：暖启动「首次运行需要编译模型」误报已修（提交 `e9b63fe4`），实测 `n_false_compile_hint=0`。
  - **APP-170 §3b**：桥接冷启动**独立空目录**重测完成 ⇒ `empty_assert.before_launch_entries=0`／`wall_s=86.07`／ASR 36.9 s／MT 21.3 s／模型 78.5 s／缓存 71 文件 2 109 161 068 B。🔴 「首次运行需要编译模型」提示在 **ext/ 侧 ⇒ 按要求未改 ext**，交 reviewer。
  - **APP-170 §4**：交付副本落**新目录** `Confucius4_LiveCaption_v2.7_delivery`（**用户自用的 v2.7 一个字节未动**）⇒ 排除 `__pycache__`/`.tmp_*`/`ext/bridge_token.txt`/`results/mt2_accuracy.*`（源 v2.7 实测 905/2/1/2 ⇒ 副本内**全 0**）；`cuda_env/pyvenv.cfg` 三行改**相对包根**（不再指向 SpecialMVP）；README zh/en **APP 编号各 11 处 → 0**、删「INT4 档仍用 MT2」并写**实测结论**（`MT_ENGINES` 只有 `auto`/`gpu_int8cw`/`npu_int8cw`，**选不到 INT4 档**）、过期 INT4 表格行各 3 条已删；`Start_Bridge.bat` 去 APP-104/105 **2 行**；桌面两个快捷方式改名 **v2.7 / v0.4.29**（**TargetPath 改名前后逐字节相同**）。副本规模 **41 784 文件 / 24 960 637 649 B**。🔴 **本轮不打包**（用户规则）⇒ 无 zip、无 ACCEPTED。
  - **APP-171 §1**：清单 `status/app171_cleanup_list.md`（**只写路径/类别/计数/行号，不写会议原句**）⇒ **A 62 / B 21 / C 1**；`.tmp_recover_app/` 38 文件**内容命中 0**（独立清理项）。🔴 **与 reviewer 12-02 的 54/12 对账**：reviewer 的「片段」＝**词级 n-gram**；n-gram 口径下 reviewer 点名的 12 个 ≥20 路径 **12/12 全中、零漏**（短语口径只中 7 ⇒ 短语是 n-gram 的**严格子集**）⇒ 命中 **84 路径 / 27 个 ≥20**。
  - **APP-171 §2**：**2 个普通提交**（`0aeec0c1` 主体、`7f50f7b1` 验收证据）⇒ A 类 `git rm` **100 路径**；B 类 **span 级**脱敏 **8 文件 / 29 处**（只换与语料连续重合的那一段，行内其余逐字节保留）⇒ 写前不变量（行数/行尾/按序保序/字节数/占位符数）**8/8 PASS**。🔴 **一处判据修正**：`status/CORRECTIONS.md` L212 我方按「重合词数 ≤7 ⇒ 巧合」归为误报，但 **hook 判据是 letters-only 长度（`_MIN_LEN=8`）** ⇒ 该处**按 B 类补脱敏**（§3 原文「用同一词表」⇒ hook 判据是权威判据）⇒ 补后**全树命中 0**。**引用检查**：精确版（816 文件）只有 **1 处运行期引用**，缺文件时优雅降级（实测 rc=0）⇒ 无真依赖被破坏。
  - **APP-171 §2 验证**：**全量单测**改前改后**失败集合完全相同**（无新失败）；`test_app169_hook_results_gate.py` 是**陈旧断言**（还在断言被取代的黑名单语义）⇒ 已改写成新口径 ⇒ **53/53 PASS**（后 99/99）；`test_app130_cp_selfcheck.py` 的失败**与本轮无关**（`live_caption/tts_engine.py` 未动）。**包外 60 s CLI 冒烟**（隔离副本 `Temp/app171_smoke_*`、客户包只读、**全程持共享机器锁**）⇒ `rc=0`／`n_error=0`／`tts.jsonl` **15 行且都带文本**／TTS 终统计「提交 15 播完 15 丢弃 0 失败 0」。🔴 **两处脚本缺陷已修**（否则**假 FAIL**）：逐句时间线**必须显式给 `--tts-jsonl`**（默认 None 不写）；错误计数**必须区分「失败 0」**。
  - **APP-171 §3**：用 **hook 自己的词表+判据**重扫 ⇒ **HEAD 整树 3 020 文件命中 0**、工作树 **0**；`git ls-files .tmp_recover_app`=**0**、`c027bak`=**0**；`.gitignore` 补 `.tmp_*/`／`*.c027bak`（**只追加**、幂等）；**推送走正常 pre-push hook（未 --no-verify）** ⇒ 两闸 PASS ⇒ 已推 `origin/main`（`e9b63fe4..185ed65d`）。
  - **STATUS**：`status/app/STATUS_APP.md` 追加 **§292 / §293**，头部 `last_ack=APP-171（＋LOCK-002）`、更新时间用 **Get-Date 实测**；为守 **≤40 000 B / ≤300 行**把 **§291 / §272 整块逐字归档**到 companion（活文档只留指针行）⇒ **反向还原证明**：归档块 == git HEAD 原块**逐字节相同**、指针行与归档件对得上、合并行已拆开 ⇒ **ALL_OK**。最终 **39 995 B / 197 行**。
  - 🔴 **本轮新踩的坑（跨会话有用）**：① **压缩件末尾无换行 ⇒ 追加正文时下一节标题被粘到指针行尾** ⇒ 追加前**必须先补换行**；② **反向还原的基线不能取「压缩前备份」** ⇒ 应取 **git HEAD** 当真基线；③ **span 级脱敏的「非替换部分保留」判据不是「连续子串」而是「按序保序」**（一行被切成两段 ⇒ 连续子串判据必假 FAIL）；④ **判据冲突时以 hook 的判据为准**（词数 vs letters 长度）⇒ 否则「自己扫自己说通过、hook 却阻断」；⑤ **白名单批量加之前要先实测**（大小上限 + 内容闸 0 命中）⇒ 超限的先压成摘要；⑥ **robocopy 的 `/XD` `/XF` 已能滤干净** ⇒ 后续兜底 `rmtree` 会触发本机 **SAFE_DELETE_BULK_CONFIRM_REQUIRED** 闸（rc=1 ⇒ 整作业失败）⇒ **兜底只在真有命中时才删**。
  - **纪律**：未改用户自用客户包目录、未打包、未签 ACCEPTED、未 force push、未改写历史、**未提交 `status/app/CORRECTIONS_APP.md`**（reviewer 的 ` M` 原样保留）、**未吞** `status/asr/STATUS_ASR.md` 的 ` M`、未改 ext、未在客户包里跑 e2e、未调 MiniMax。
  - 🔴 **未完成项**：**STATUS 邮件未能发出** —— `mcp__qq-mail__SendMessage` 在该会话**参数序列化不稳定**（`to` 数组间歇性报 "must be array"；同一形状曾成功一次拿到 `42801` 确认 token）⇒ **正文已落盘** `status/app/STATUS_APP_sec292_293_email_body_20261206.txt`（5 768 B／**无 U+FFFD／无裸 CR／尖括号 0**，已过发前三闸）⇒ **待 qq-mail 工具恢复后原样发出**（正文从磁盘读 ⇒ 实发 == 入库件逐字节相同）。
"""

NOTE_ROUND_20261206_2020 = """
- **2026-12-06 20:00-20:20 · 待命轮（承接上一会话的遗留项）**：
  - **通道复核**：QQ 收件箱 `after=2026-12-03T12:00:00Z` 全量列举 **0 封**；收件箱最新 3 封为 12-03 的 `[NAS]`/`[FQ]` 交接 + 12-02 的 ASR-070 回执（**非 App 纠偏**）；`spam`/`trash` 均空；主题检索 `APP-` 最新为 **APP-159（11-28）**。局域网 `CORRECTIONS_APP.md` = **82 500 B**／SHA256 `b239ee4b…`／mtime 2026-12-04 10:54:28／**27 条**／max **APP-171** ⇒ **与 last_ack 相等 ⇒ 无新纠偏** ⇒ 本轮**不执行任何新纠偏**，只闭合上轮遗留的 STATUS 邮件。
  - **上轮遗留项已闭合**：APP-170/171 的 STATUS 正文早已落盘但**始终没发出去**。本轮**逐条核查 sent 夹**（检索 `APP-171`/`C4`/`STATUS`）确认**确实没发过** ⇒ 不是「发过没搜到」⇒ 补发：MCP 两步（42801 → `ctk_` → **原样重发** ⇒ `queued:true`），`message_id=msg_Le3DNfIcs6U3HVmOrUG0PzazBDH_lg0fhhfk4OKKrOFHtA`，`sent_at=2026-12-06T12:14:20Z`，收件人 `alexchen7694@agent.qq.com`。
  - **发信前逐条复核数字**（全部回到结果文件原始字段）：`app170_delivery_copy.json`（n_files 41 784／bytes 24 960 637 649／excluded_leftovers []／src_untouched 41 789）、`app170_bridge_cold_evidence.json`（empty_assert 0／wall_s 86.07／timing_valid true）、`app171_guard_scan.json`（n_hit_paths 0）、闸门自检**实跑 14/14**、单测**实跑 99/99**。🔴 **订正一处过期数字**：正文初稿的「3020 个文件」是发信前最后一次扫描的旧值，`8d675072` 已把验收扫描刷新为 **3071**（命中仍 0）⇒ 字节层改成 3071。🔴 **口径说明**：STATUS §292/§293 写的「闸门自检 53/53」是**当时中间态**数字 ⇒ **现行实测是 14/14（自检脚本）＋ 99/99（单测）** ⇒ 邮件写 99（可复核的那个）⇒ 在 §294 注明「§292/§293 的 53/53 以本节口径为准」，**旧章节不改**。
  - **实发件核对（两层报告）**：`app171_fetch_sent_email.py`（token **只在内存** HKDF-SHA256+AES-GCM 解密、AAD=`userId|serverKey|fieldName`、**明文不落盘**、**只读不发**）＋ `app171_verify_sent_email.py` ⇒ 服务端把 PLAIN **转成 HTML**（`&nbsp;`/`<br  />`）⇒ 反向规范化后 **正文等价 = true**（sha256 `f259095f…`，两侧各 2 555 字符）／**字节相同 = false**（HTML 化必然不同 ⇒ 不采信「实发＝入库件逐字节相同」）／**三地标全中**（按本节**参数化**地标）／**反证组有效**（把 `41784` 改 `99999` ⇒ sha 变化 ⇒ 判据有鉴别力）。
  - **压缩**：追加 §294 前活文档 39 995 B/198 行（上限 40 000 B/300 行）⇒ 把 **§292+§293 整块逐字归档**到 `status/app/STATUS_APP_sec292_293_detail_20261206.md`（13 533 B），活文档留指针行 ⇒ 归档后 **27 413 B/99 行**；归档前先验两节与 **git HEAD 逐字一致**（§292 6 781 B／§293 6 499 B）＋ **反向还原证明 == 归档前基线**。🔴 **一次假 FAIL 已修**：初版脚本还原时把**含标题行的归档块**整块接回 ⇒ 标题行重复 ⇒ 断言 FAIL ⇒ **已从备份完整还原**（39 995 B，SHA `de326e32…`）并改为「只接回标题行之后的部分」后重跑通过 ⇒ **判据失败时零改动**纪律生效。
  - **§294 已追加**：活文档 **35 199 B / 154 行**（限额内）／23 节／`last_ack` 唯一＝APP-171／`更新时间` 用实测 20:16:04／**U+FFFD 0**。
  - **提交推送**：`d00dde09`（**1 个普通提交**、10 个文件）⇒ pre-commit 两道闸 PASS（闸A 0／闸B 0）⇒ 走**正常 pre-push hook**（未用 --no-verify）⇒ 推送范围 1 提交/10 blob、两道闸 PASS ⇒ 已推 `origin/main`（`8d675072..d00dde09`）。**未 force push、未改写历史**。
  - 🔴 **新坑（发信证据放 `results/` 会被 hook 拦）**：`results/**` 下 `.json/.html` **默认拦截**（APP-170 §2 改成白名单制）⇒ 实发件证据（`app171_status_email_api.json` / `_sent.html` / `_sent.json`）**必须放 `status/app/`** ⇒ 已移过去并改脚本输出路径、重跑 fetch+verify（ALL_OK）。`.py` 脚本在 `results/` 仍可入库（沿用 `app171_*.py` 先例）。
  - 🔴 **新坑（STATUS 裸 CR 判据）**：该文件**本来就有** 1 个裸 CR + 56 CRLF + 42 LF（**HEAD 里就有**）⇒ 判据必须写成「**计数不增加**」，不能写「全文无 CR」⇒ 否则必然假 FAIL。
  - **交付副本对账**（独立复算）：源 `Confucius4_LiveCaption_v2.7` 48 836 文件 ⇒ 剔 `__pycache__`/`.tmp_*` 后 41 827 ⇒ 再剔 3 个具名排除项 ⇒ 41 824 ⇒ 再剔 38 个 `node_modules` + 2 个 `results/mt2_accuracy.*` = **41 784** = **交付副本实测值** ⇒ **零漏零多**；源 v2.7 在拷贝时刻**之后 0 个文件被改** ⇒ **用户自用目录未被触碰**。
  - **纪律**：**未改** `CORRECTIONS_APP.md`（收尾指纹逐字节一致）｜**未提交**它（reviewer 的 ` M` 原样保留）｜**未吞** `status/asr/STATUS_ASR.md` 的 ` M`｜**未打包**（用户规则）｜**未签** ACCEPTED｜**未动**用户 v2.7｜**未改** ext｜**未在客户包里跑 e2e**｜**未调** MiniMax｜**未在 CPU 上跑推理/测速**。
  - 🔴🔴 **本轮自损事故（已修复，记此备忘）**：`app171_append_automation_memory.py` 把**断言写在落盘之后** ⇒ 首次失败时内容已写入；重跑又写一次 ⇒ 同一段 **2 份**；随后 `app171_repair_automation_memory.py` **逻辑写反**（把 `starts[-1]` 当保留起点 ⇒ 把**前面全部历史**当成重复段删掉）⇒ `memory.md` 从 450 284 B 掉到 **5 459 B**。**修复**：从 `memory.md.overwritten_20261204_app291`（**414 348 B**，含到 §290 轮的全部条目）**完整还原** ⇒ 再用 `.workbuddy/memory/2026-12-06.md`（**独立 append-only 日志，APP-170/171 细节完整**）＋本轮证据**重建**丢失的两条记录。⇒ **教训**：① **断言必须在写盘之前**；② **修文件的脚本要先在副本上试跑**（本轮先备份再改，但修错方向 ⇒ 备份救回）；③ **累积型文件**的**每次写前备份 + 只追加**铁律不能破。
"""


def main() -> int:
    b = open(P, 'rb').read()
    t = b.decode('utf-8')
    before_len = len(b)
    print('before: %d bytes' % before_len)

    # 幂等：若已在，则不重复追加
    if '2026-12-06 19:55 · App 轮：执行 APP-170 + APP-171' in t:
        print('already rebuilt -> nothing to do')
        return 0

    # 备份
    shutil.copy2(P, P + '.bak_before_app171_rebuild')
    print('backup: %s' % (P + '.bak_before_app171_rebuild'))

    add = NOTE_ROUND_170_171 + NOTE_ROUND_20261206_2020
    nt = t + add
    data = nt.encode('utf-8')

    # 写前不变量：旧内容逐字不变（只追加）
    assert nt.startswith(t), '旧内容被改动'
    assert data[:len(b)] == b, '旧字节被改动'

    tmp = P + '.tmp_rebuild'
    with open(tmp, 'wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, P)

    # 写后独立复核
    after = open(P, 'rb').read()
    at = after.decode('utf-8')
    assert at.startswith(t), '旧内容被改动（复核）'
    assert at.count('2026-12-06 19:55 · App 轮：执行 APP-170 + APP-171') == 1
    assert at.count('2026-12-06 20:00-20:20 · 待命轮') == 1
    assert at.count('\ufffd') == t.count('\ufffd'), 'U+FFFD 计数变了'
    assert len(after) > before_len

    print('after: %d bytes (+%d)' % (len(after), len(after) - before_len))
    print('sha256 %s' % hashlib.sha256(after).hexdigest()[:16])
    print('U+FFFD total %d (pre-existing %d)'
          % (at.count('\ufffd'), t.count('\ufffd')))
    for m in ('APP-170', 'APP-171', '2026-12-06 19:55', '2026-12-06 20:00-20:20',
              'd00dde09', '3071'):
        print('  %-28s %d' % (m, at.count(m)))
    print('REBUILD_OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
