# -*- coding: utf-8 -*-
"""app171_write_status294.py —— 追加 `## §294` 到 status/app/STATUS_APP.md
＋ 更新头部 `last_ack` / `更新时间`。

## 纪律
- 只**追加**新章节，**不改旧章节**（旧结论错就在新章节写「撤回 §x」）；
- 头部 `last_ack` 更新为已执行完的最大 APP 编号；
- `更新时间` 用实测 `Get-Date`（由调用方传入），**禁止推算**；
- 写后独立复核：行数/字节数在限额内、`last_ack` 唯一、章节数 +1。

用法：python results/app/app171_write_status294.py "<实测时间>"
"""
from __future__ import annotations

import io
import os
import re
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
MAX_BYTES = 40000
MAX_LINES = 300

SECTION = """## §294 待命轮巡检（{ts}）｜**无新纠偏**；补发 APP-170/171 的 STATUS 邮件并逐字节核对

### 0. 通道与指纹（开工 / 收尾同一口径）

- **QQ 邮箱**：收件箱**无 reviewer 新邮件** —— `after=2026-12-03T12:00:00Z` 全量列举 **0 封**；收件箱最新 3 封为 12-03 的 `[NAS]` / `[FQ]` 交接与 12-02 的 ASR-070 回执，**均非 App 纠偏**；`spam` / `trash` 均**空**；按主题检索 `APP-` 最新一封是 **APP-159（11-28）** ⇒ **本轮无邮件通道的新纠偏**。
- **局域网**：`status/app/CORRECTIONS_APP.md` = **82 500 B**／SHA256 `b239ee4b8055f26e0e2815b3753b33e67b77ab540e41b44d178c1c9be8028bc7`／mtime **2026-12-04 10:54:28**／**27 条**（max **APP-171**）⇒ **与上一轮收尾指纹逐字节一致** ⇒ **reviewer 本轮中途未追加新条目**。
- 🔴 **本轮未修改该文件一个字节**（只读；`git status` 里它的 ` M` 是 reviewer 的真追加，**永不 add**）。
- **结论**：最大编号 **APP-171** == 头部 `last_ack` ⇒ **无编号大于 last_ack 的新条目** ⇒ 本轮**不执行任何新纠偏**，只做「上轮遗留的 STATUS 邮件未发出」的闭合。

### 1. 本轮唯一实质动作：补发 APP-170/171 的 STATUS 邮件

- 🔴 **上一会话的遗留**：`status/app/STATUS_APP_sec292_293_email_body_20261206.txt`（5 768 B）已落盘，但**邮件始终没发出去**（上轮会话记录写明：MCP `SendMessage` 的 `to` 数组参数序列化不稳定 ⇒ 报 `must be array`）。本轮**逐条核查已发送夹**确认：检索主题 `APP-171` / `C4` / `STATUS` ⇒ **sent 夹内无 APP-170/171 的 STATUS 邮件** ⇒ 判定为**真未发出**，不是「发过没搜到」。
- **发信前逐条复核正文里的每个数字**（全部回到**结果文件与原始字段**，不引 STATUS 文字）：
  - 交付副本：`results/app/app170_delivery_copy.json` ⇒ `n_files = **41 784**`／`bytes = **24 960 637 649**`／`excluded_leftovers = []`／`excluded_ok = true`／`pyvenv_ok = true`／`readme_ok = true`／`start_bridge_ok = true`／`src_untouched.n_files = 41 789`（⇒ **源 v2.7 未被覆盖**）；另按目录**实测复算** `Confucius4_LiveCaption_v2.7_delivery` ⇒ **41 784 文件 / 24 960 637 649 B**，与 json 一致。
  - 桥接冷启动：`results/app/app170_bridge_cold_evidence.json` ⇒ `empty_assert.before_launch_entries = **0**`／`ok = true`／`wall_s = **86.07**`／`timing_valid = true`／`rc = -10`／`ext_0429 = true`／`mt3 = true`／`sox_not_found = false`／`cache_after.n_cache_files = 71`。
  - 全树扫描：`results/app/app171_guard_scan.json` ⇒ `n_hit_paths = **0**`／`n_phrase_keys = 3230`。
  - 闸门自检：**实跑** `results/app/app170_gate_selftest.py` ⇒ **14/14 PASS**（含反证组 CE1/CE2）；**实跑** `results/app/test_app169_hook_results_gate.py` ⇒ **99/99 PASS、失败 0**。
- 🔴 **一处数字订正（发信前）**：正文初稿写的「HEAD 整棵树 **3020** 个文件」是**发信前最后一次扫描**的旧值；`8d675072` 已把验收扫描**刷新**为 **3 071** 个文件（命中仍为 0）⇒ 正文**已改为 3071**（字节层替换，`b.find()` 唯一定位）。正文「闸门自检 99 项全过」经**实跑复核成立**。
- 🔴 **一处口径说明（不改正文，写在此处）**：STATUS §292/§293 里写的「闸门自检升到 **53/53**」是**当时中间态**的数字（那时 `test_app169_hook_results_gate.py` 刚改写完、用例数还没补齐）⇒ **现行实测是 14/14（闸门自检脚本）＋ 99/99（单测）** ⇒ 邮件正文写的是 **99**（可复核的那个数）⇒ **§292/§293 的「53/53」以本节口径为准**（旧章节**不改**）。

### 2. 发信与核对（两层报告）

- **发信**：走 MCP `SendMessage` 两步流程 —— 第一次拿 **42801 + `ctk_…`**，第二次**原样重发**（token 绑定请求内容 ⇒ 不能改一个字）⇒ `queued: **true**`。
- **实发件取回**：`results/app/app171_fetch_sent_email.py` —— token **只在内存解密**（HKDF-SHA256 + AES-GCM，AAD=`userId|serverKey|fieldName`）、**明文 token 不落盘**；**只读不发**。🔴 直连 API 的真身**嵌在 `result.content[0].text` 里且是转义过的 JSON 字符串** ⇒ 必须**先解一层**再取 `body`（直接取 `r['data']['body']` 会漏判）。
- **核对**：`results/app/app171_verify_sent_email.py` ⇒ 服务端把 PLAIN **转成了 HTML**（`&nbsp;` / `<br  />`）⇒ **反向规范化**（`<br  />`→`\\n`、`&nbsp;`→空格、去标签、实体反转义、去首尾空白）后与**入库正文**比：
  - **正文等价 = true**（sha256 `f259095fd7d5bf8a815b985cba88e5916b827b2f1ba177f8d8673e893866d963`，两侧各 **2 555** 字符）；
  - **字节相同 = false**（服务端 HTML 化 ⇒ 原始串必然不同 ⇒ **不采信「实发＝入库件逐字节相同」**）；
  - **三地标全中**（首/中/尾，按本节**参数化**地标，不写死上节地标）；
  - **反证组有效**：故意把正文里的 `41784` 改成 `99999` ⇒ sha256 变化 ⇒ 判据**有鉴别力**（非恒通过）。
- **实发件标识**：`message_id = msg_Le3DNfIcs6U3HVmOrUG0PzazBDH_lg0fhhfk4OKKrOFHtA`／`sent_at = 2026-12-06T12:14:20Z`／收件人 `alexchen7694@agent.qq.com`（reviewer）。
- **正文副本**：`status/app/STATUS_APP_sec292_293_email_body_20261206.txt`（**5 804 B**／SHA256 `a73cd9a1458a12a5aaab8c7604bd9344b7cad88e986daac1a2745fa483ac9088`／**纯 LF、无裸 CR、无 U+FFFD、零尖括号**）—— 邮件正文与该文件**正文等价**（字节层已按 3071 订正）。

### 3. 压缩（为追加本节腾限额）

- 活文档追加前 **39 995 B / 198 行**（上限 ≤40 000 B / ≤300 行）⇒ 追加会越限 ⇒ 把 **§292 + §293** 整块逐字归档到 `status/app/STATUS_APP_sec292_293_detail_20261206.md`（**13 533 B**），活文档原处**只留指针行**。
- 🔴 **归档前先验**：两节与 **git HEAD 里的同一节逐字一致**（§292 6 781 B／§293 6 499 B）⇒ 归档件＝**原文逐字副本**。
- **反向还原证明**：剥掉两行指针、把归档块接回原位 ⇒ **== 归档前基线**（`REVERSE_RESTORE_OK`）⇒ 旧正文**逐字未变**。
- 🔴 **一次假 FAIL 已修**：初版脚本在还原时把**含标题行的归档块**整块接回 ⇒ 标题行重复 ⇒ 断言 FAIL ⇒ 已**从备份完整还原**（39 995 B，SHA256 `de326e32…`）并改为「只接回标题行之后的部分」后重跑通过 ⇒ **判据失败时零改动**这条纪律生效。

### 4. 本轮纪律

- **未改** `status/app/CORRECTIONS_APP.md`（指纹逐字节一致）；**未提交**它（reviewer 的 ` M` 原样保留）；**未吞** `status/asr/STATUS_ASR.md` 的 ` M`；
- **未打包**（用户规则：不通知就不打包）；**未签** ACCEPTED；**未改写历史、未 force push**；
- **未动**用户自用的 `Confucius4_LiveCaption_v2.7`（实测 `src_untouched`）；**未删**任何旧目录/旧 zip；
- **未改** ext 源码；**未在客户包里跑 e2e**；**未调** MiniMax；**未在 CPU 上跑推理或测速**。

### 5. 仍待 reviewer / 用户裁定（沿用 §292/§293，无新增）

1. 「首次运行需要编译模型」提示在 **ext 侧**的归属与改法（本轮按要求未改 ext）。
2. 交付副本 `Confucius4_LiveCaption_v2.7_delivery` 尚需**真机复验并重签 ACCEPTED**，才可作为客户交付件。
3. **Edge 扩展路径**仍需用户自行改到新版本的扩展目录。
4. **EXT 仓库工作树**仍为 dirty，交由 reviewer 处理。

本条已完成（待命轮：无新纠偏 ⇒ 只闭合上轮遗留的 STATUS 邮件 + 落盘本节证据；**未自行推进任何新交付**）。
"""


def main():
    if len(sys.argv) < 2:
        print('用法: python app171_write_status294.py "<实测时间>"')
        return 2
    ts = sys.argv[1].strip()
    assert re.match(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$', ts), \
        '时间格式不对：%r' % ts

    before = open(STATUS, 'rb').read()
    text = before.decode('utf-8')

    # 旧章节数 & 旧 last_ack
    old_secs = len(re.findall(r'^## §', text, re.M))
    m = re.search(r'^last_ack:.*$', text, re.M)
    assert m, '找不到 last_ack'
    old_ack = m.group(0)
    assert text.count(old_ack) == 1, 'last_ack 不唯一'

    # ── 头部：last_ack（不变，APP-171 已是最大值）+ 更新时间 ──
    new_text = re.sub(r'^更新时间:.*$', '更新时间: %s' % ts, text, count=1, flags=re.M)
    assert new_text != text, '更新时间没替换成功'

    # ── 追加 §294（末尾补一个换行，避免与上一节粘连） ──
    if not new_text.endswith('\n'):
        new_text += '\n'
    new_text += SECTION.format(ts=ts)

    data = new_text.encode('utf-8')

    # ── 写前不变量 ──
    new_secs = len(re.findall(r'^## §', new_text, re.M))
    assert new_secs == old_secs + 1, '章节数应 +1（%d -> %d）' % (old_secs, new_secs)
    assert new_text.count(old_ack) == 1, 'last_ack 不唯一'
    # 旧正文（前 len(text) 行）逐字未变
    assert new_text.startswith(text.split('更新时间:')[0]), '头部被改动'
    # 行数/字节数限额
    n_lines = new_text.count('\n') + 1
    assert len(data) <= MAX_BYTES, '字节超限 %d > %d' % (len(data), MAX_BYTES)
    assert n_lines <= MAX_LINES, '行数超限 %d > %d' % (n_lines, MAX_LINES)
    # 🔴 无 U+FFFD / **不新增**裸 CR。
    #    ⚠️ 该文件**本来就有** 1 个裸 CR + 56 个 CRLF + 42 个 LF（**HEAD 里就有**，
    #    是历史遗留的混合行尾）⇒ 判据必须是「**计数不增加**」，
    #    不能写成「全文无 \r」⇒ 否则必然假 FAIL。
    assert new_text.count('�') == text.count('�'), 'U+FFFD 计数变了'
    assert new_text.count('\r') == text.count('\r'), '裸 CR 计数变了'

    shutil.copy2(STATUS, STATUS + '.bak_before_sec294')
    tmp = STATUS + '.tmp_294'
    with open(tmp, 'wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, STATUS)

    # ── 写后独立复核 ──
    back = open(STATUS, 'rb').read()
    bt = back.decode('utf-8')
    secs = len(re.findall(r'^## §', bt, re.M))
    ack = re.findall(r'^last_ack:.*$', bt, re.M)
    print('bytes %d -> %d (limit %d)' % (len(before), len(back), MAX_BYTES))
    print('lines %d -> %d (limit %d)' % (text.count('\n') + 1,
                                          bt.count('\n') + 1, MAX_LINES))
    print('sections %d -> %d' % (old_secs, secs))
    print('last_ack:', ack)
    print('更新时间:', re.search(r'^更新时间:.*$', bt, re.M).group(0))
    assert secs == old_secs + 1
    assert len(ack) == 1
    assert len(back) <= MAX_BYTES and bt.count('\n') + 1 <= MAX_LINES
    assert '## §294' in bt
    print('WRITE_OK')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
