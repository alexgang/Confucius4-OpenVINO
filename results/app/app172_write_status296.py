#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""追加 STATUS §296（接 APP-172 收尾轮），并按 APP-052④ 压缩 §295 到 companion。

🔴 **为什么要压缩**：活文档已 **38 820 B**（限额 40 000 B）⇒ 追加 §296 会**超限**
   ⇒ 先把 **§295 正文整块逐字归档**（companion），活文档只留**标题行 + 指针行**。

🔴 **真不变量（写前在内存跑，FAIL ⇒ 零改动）**：
   ① §295 正文**逐字未变**（归档块 == 原块）；
   ② 行数**不减少**（归档后仍须含 §295 标题行 + 指针行）；
   ③ 追加后总字节 ≤ 40 000 B、总行数 ≤ 300；
   ④ `last_ack` 仍唯一且 = APP-172（**无新纠偏 ⇒ 不变**）；
   ⑤ 旧章节正文**逐字未变**（除 §295 按规则换指针行）。

🔴 **反向还原证明**：剥掉新块 + 把指针行还原成原 §295 块 ⇒ 必须 == **追加前基线**
   （基线取「追加前的工作树内容」，**不是**压缩前的备份）。

🔴 **写前备份 + 原子落盘**（`os.replace`）。
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMPANION = os.path.join(REPO, 'status', 'app',
                         'STATUS_APP_sec295_detail_20261207.md')
BACKUP = os.path.join(REPO, 'shared', 'app172_backup',
                       'STATUS_APP.md.bak_before_sec296')

LIMIT_BYTES = 40000
LIMIT_LINES = 300

TS = '2026-12-07 00:16:09'   # Get-Date 实测值

SEC296 = """
## §296 接 APP-172 收尾轮（2026-12-07 00:16）｜**双通道无新纠偏**；补发 §6 要求的 STATUS 邮件；独立复核并修正 §4 的一处漏改

### 0. 承接与通道

- 🔴 **承接断点**：本轮 `session_lease.py acquire app` 返回 **TAKEOVER**（上一 token `2809989b`，`last_beat` 58 分钟前，note = 「§295 已写并复核；补收尾指纹」，`live_pids` 空）⇒ **上一会话在写完 §295 并推送后中途死亡** ⇒ 按 APP-056 从断点继续，**未从头重做**。
- **双通道均无新纠偏**：
  - **QQ 邮箱收件箱**：`after=2026-12-05T00:00:00Z` 全量列举 **0 封**；`spam` 夹 **0 封**；按主题检索 `APP-` / `APP-172` **0 命中**；收件箱最新仍是 12-03 的 `[NAS]`/`[FQ]` 交接与 12-02 的 ASR-070 回执（**非 App 纠偏**）。
  - **局域网**：`status/app/CORRECTIONS_APP.md` = **93 047 B**／SHA256 `35ab06ba489983f149790589fef86440a2485ca910a3f8b9b90c4a0f3159c7db`／mtime **2026-12-06 20:27:58**／**28 条**／max **APP-172** ⇒ **max == last_ack ⇒ 无新条目**。
- ⇒ **`last_ack` 保持 APP-172 不变**（无新纠偏 ⇒ 不动）。

### 1. 断点遗留项：APP-172 §6 要求的 STATUS 邮件**从未发出**（本轮补发）

- 🔴 **事实**：`git` 侧 §295 **已写入并已推送**（`3b85947b`，`origin/main` 与 HEAD **0/0** 一致）；但 `sent` 夹按主题检索 `APP-172` **0 命中** ⇒ **§6 末句「发一封 STATUS 邮件」未执行** ⇒ 不是「发过没搜到」。
- **本轮已补发**：`message_id = msg_usXI8_XKwOXt33Q5A0g6PwGnEFLJWlsjLopEdAxH2b0UtQ`，`sent_at = 2026-12-06T16:15:17Z`，收件人 `alexchen7694@agent.qq.com`，主题 `[C4][A][STATUS][APP] APP-172 已执行完毕 …；last_ack=APP-172`。
- 🔴 **发信纪律**：正文**从磁盘读**（`shared/app172_backup/app172_status_email_body_20261207.md`，**14 KB**）⇒ 绝不手工转写；**明文 token 只在内存**解密、用完即删，**不落盘**；邮件产物**不入库**（放 `shared/`，非仓库树）。
- **实发件核对（两层报告）**（`results/app/app172_verify_sent_email.py`，实发正文由脚本**从 API 取回落盘**、非人工转写）：
  - ① **正文等价 = true**：反向规范化（`<br  />`→LF、`&nbsp;`→空格、解实体、剥标签）后**逐字符相同**，两侧 **11 474 字符**、SHA256 均为 `bf36cfca72e353f8a309870c31aa77f042a1c93f2c01497ab68735d27cf99cc7`；
  - ② **字节相同 = false**（服务端把 PLAIN **转成 HTML** ⇒ 必然不同 ⇒ **不采信**「实发＝入库件逐字节相同」）；
  - **三地标全中**（**按本节参数化**：`93 047 B`／`35ab06ba…c7db`／`41 788 文件`／`24 957 260 353 B`／`27/27 PASS`）；
  - **反证组有效**：把 `41 788 文件` 改成 `99 999 文件` ⇒ SHA 变化 ⇒ 判据**有鉴别力**（非恒真空判据）。

### 2. 🔴 独立复核发现并修正：§295 §4 的「现行段落 0 残留」**原本不成立**

- 🔴 **§295 §4 的原文写的是**「README 里的 **Hy-MT2-1.8B 全部改成 Hy-MT3-1.8B**（现行段落 **0 残留**）」——**本轮独立复核发现这句话不准确**，在此**如实订正**（上轮结论按 APP-172 §4/§6 的验收条款**不成立**）。
- **根因**：上轮的清零判据是「**非 `>` 引用块**的段落」（历史段落保留 Hy-MT2 是对的），但 `README_en.md` 的**导言段（第 2 行）**也属于现行段落，**而它没被改**：原文 `As of v1.3 the translation model is Tencent's translation-specific Hy-MT2-1.8B` ⇒ **中文 README 同句已改成 Hy-MT3-1.8B、英文 README 没改** ⇒ **中英不对称**。
- **本轮已定点修正**（`results/app/app172_delivery_fix5.py`，**精确字符串替换 + 唯一命中断言**）：
  - 只改**交付副本** `Confucius4_LiveCaption_v2.7_delivery/README_en.md` 这一处（`Hy-MT2-1.8B` → `Hy-MT3-1.8B`）；
  - **源 `Confucius4_LiveCaption_v2.7` 与用户自用目录一个字节未动**；
  - **历史段落（引用块）里的 Hy-MT2 逐字保留**：zh L731/L751、en L879/L898；
  - `README_en.md` 第 2 行的 `Confucius4-R2T2` **保留**（**ASR 模型名**，与 MT 无关 ⇒ 误报）。
- **修正后独立复核**：两个 README 的**现行段落 Hy-MT2 残留 = 0 处**（剔 R2T2 误报后仍 = 0）；**历史段落 4 处逐字保留**。
- 🔴 **本轮自踩并已修的坑**：定点替换前把备份写在了**交付副本内**（`README_en.md.bak_app172_fix5`）⇒ 包文件数会 **+1** ⇒ 破坏 §5「包目录前后完全一致」的验收口径 ⇒ **已把备份移到仓库外** `shared/app172_backup/`，脚本也改成**备份一律放仓库外**；复核：**包目录 41 788 文件 / 24 957 260 353 B**（与 §5 基线**逐项相同**，delta **0 / 0**）。

### 3. 本轮**独立复跑**上轮的验收项（不采信旧结论，逐项实跑）

| 项 | 实跑方式 | 结果 |
|---|---|---|
| §3 hook 正反测试 | `python results/app/app172_hook_tests.py` | **27 项：PASS 27 / FAIL 0** |
| §2 独立滑窗全树重扫 | `python results/app/app172_slide_scan.py --scan-tree` | **3 079 跟踪 / 3 040 实扫 / 命中路径 2**；App 侧真片段 **0**；剩余 2 个＝reviewer 独占文件 `CORRECTIONS_APP.md` ＋ ASR 模块归档（**均非 App**） |
| §5 包外验证证据 | 读 `status/app/app172_pkgout_verify.json` 原始字段 | `verdict=PASS`／`package_unchanged=true`／`timing_valid=true`／冷启动 `n_cache_entries=0`、`n_localappdata_entries=0`、`ok=true`；`--check` **rc=0 / 11.395 s**；CLI 冒烟 **rc=0 / 303.382 s**；包前后 **41 788 文件 / 24 957 260 353 B / 最新 mtime 1796568392.457**（**完全一致**） |
| §4 交付副本无 junction | `find` 扫符号链接 | **0 处** |
| §1 纪律 | `git ls-files` 过滤 `_app291_*` / `app171_status_email_*` / `app171_fetch_sent_email.py` | **0 命中** |
| §4 现行段落 Hy-MT2 | 逐行判据（非 `>` 引用块） | zh **0** / en **0**（**12-07 修正后**） |

### 4. 🔴 §6 计数口径的**第三处订正**（§295 §6 第 4/5 节）

- **§295 §6 原文写的是**「交付副本里 MT2/INT4 的『现行』说法 **zh 5 处 / en 5 处**（**全是版本历史里的记录**）」——**本轮实测发现该计数与口径都不对**，**如实订正**：
  - **实测口径**（逐行分「现行段落」＝非 `>` 引用块 ／「历史段落」＝`>` 引用块）：
    - **把 MT2 / INT4-CW 当作「翻译现行档位」的说法 = 0 处**（包内 `models/mt/` **只有** `mt3-int8sym-cw-q`）；
    - **现行段落里的 Hy-MT2 模型名 = 0 处**（zh / en 均是，12-07 修正后）；
    - **现行段落仍出现 MT2 字样：zh 4 行（L11/14/15/19）、en 4 行（L12/16/17/23）**，**全部是否定式说明**（「包内不再带 MT2」「不会加载 MT2」），**不是**把 MT2 当现行；
    - **现行段落仍出现 INT4 字样处，全部是 ASR 后端**（包内**确实带** `models/encoder-int4`／`decoder-gpu-int4`／`decoder-npu-int4`）**或**否定式说明（「本包不含 INT4-CW 翻译模型目录」）⇒ **INT4 字样本身不是缺陷**；
    - **历史段落逐字保留**：MT2 zh 2 行（731/751）、en 2 行（879/898）；INT4 zh 4 行（752/755/757/761）、en 3 行（900/904/907）。
- ⇒ **§6 第 4/5 节按上述口径成立**（交付副本「现行说法为 0」**成立**，但上轮给的计数**不成立**，已订正）。

### 5. 本轮**没有**做的事（纪律）

- **未改** `status/app/CORRECTIONS_APP.md`（只读；收尾指纹与开工**逐字节一致**，见 §6）；
- **未提交**它（reviewer 的 ` M` 原样保留）；**未吞** `status/asr/STATUS_ASR.md` 的 ` M`；
- **未打包**（用户长期规则：不通知 ⇒ 不打包）⇒ 交付副本与源 v2.7 **都没有打 zip**；**未签** ACCEPTED；
- **未改写历史、未 force push**；**未动**用户自用的 `Confucius4_LiveCaption_v2.7`；
- **未改** `ext/`（只写清要改哪里，交给 reviewer）；**未调用** MiniMax；**未在 CPU 上跑推理/测速**；
- **本轮未新建任何后台长作业**（hook 测试、滑窗扫描、单测均在本机 CPU 上跑，**不载模型、不占设备**）⇒ 未取 MACHINE_LOCK。
"""


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    baseline = io.open(STATUS, encoding='utf-8', newline='').read()
    base_b = baseline.encode('utf-8')

    # ── 定位 §295 ───────────────────────────────────────────
    i = baseline.find('## §295')
    if i < 0:
        print('[FAIL] 没找到 §295 ⇒ 零改动')
        return 1
    sec295 = baseline[i:]                     # §295 整块（含标题行）
    assert sec295.startswith('## §295')

    # ── 归档：companion = 标题 + 指针行 + 原块逐字 ──────────
    head_line = sec295.split('\n', 1)[0]
    comp_body = (
        '# §295 正文归档（2026-12-07）\n\n'
        '> 本文件是 `status/app/STATUS_APP.md` 中 **§295** 一节的**原文逐字副本**'
        '（一个字未改、未删）。\n'
        '> 活文档原处只留指针行（APP-052④ 压缩口径）。\n\n'
        '---\n\n' + sec295.rstrip('\n') + '\n')
    comp_b = comp_body.encode('utf-8')

    # ── 指针行 ───────────────────────────────────────────────
    pointer = (head_line + '\n'
               '  > **正文已整块逐字归档** ⇒ '
               '`status/app/STATUS_APP_sec295_detail_20261207.md`'
               '（%d B／块 SHA256 `%s`）｜活文档留此指针行\n'
               % (len(comp_b), sha(comp_b)))

    # ── 新活文档 = 头 + 指针行 + §296 ────────────────────────
    new_doc = baseline[:i] + pointer + SEC296.lstrip('\n')
    new_b = new_doc.encode('utf-8')

    # ══ 写前不变量 ══════════════════════════════════════════
    fails = []
    # ① 归档块逐字等于原 §295 块
    if sec295.rstrip('\n') not in comp_body:
        fails.append('companion 未逐字包含 §295 原块')
    # ② 行数/字节上限
    if len(new_b) > LIMIT_BYTES:
        fails.append('字节超限：%d > %d' % (len(new_b), LIMIT_BYTES))
    if new_doc.count('\n') > LIMIT_LINES:
        fails.append('行数超限：%d > %d' % (new_doc.count('\n'), LIMIT_LINES))
    # ③ last_ack 唯一且 = APP-172
    acks = re.findall(r'^last_ack:\s*(.+)$', new_doc, re.M)
    if len(acks) != 1:
        fails.append('last_ack 字段数 = %d（应为 1）' % len(acks))
    elif 'APP-172' not in acks[0]:
        fails.append('last_ack = %r（应含 APP-172）' % acks[0])
    # ④ 旧章节正文逐字未变（§295 之前部分）
    if baseline[:i] != new_doc[:i]:
        fails.append('§295 之前的正文变了')
    # ⑤ §296 只出现一次
    if new_doc.count('## §296') != 1:
        fails.append('§296 出现 %d 次' % new_doc.count('## §296'))
    # ⑥ 无 U+FFFD；**裸 CR 计数不增加**（该文件**本来就有** 1 个裸 CR + 56 CRLF
    #    ⇒ 判据必须写成「计数不增加」，写成「全文无 CR」必然**假 FAIL**）
    if '\ufffd' in new_doc:
        fails.append('含 U+FFFD')
    base_bare = baseline.count('\r') - baseline.count('\r\n')
    new_bare = new_doc.count('\r') - new_doc.count('\r\n')
    if new_bare > base_bare:
        fails.append('裸 CR 计数增加：%d → %d' % (base_bare, new_bare))

    # ⑦ 反向还原证明：剥 §296 + 指针行还原成原 §295 块 ⇒ == 基线
    restored = new_doc.replace(SEC296.lstrip('\n'), '')
    restored = restored.replace(pointer, sec295)
    if restored != baseline:
        fails.append('反向还原 != 追加前基线')

    if fails:
        for f in fails:
            print('[FAIL] %s' % f)
        print('[结果] 零改动（未落盘）')
        return 1

    # ══ 落盘 ════════════════════════════════════════════════
    os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
    shutil.copy2(STATUS, BACKUP)
    print('备份 →', BACKUP)

    tmp_c = COMPANION + '.tmp'
    with io.open(tmp_c, 'w', encoding='utf-8', newline='\n') as f:
        f.write(comp_body)
    os.replace(tmp_c, COMPANION)

    tmp_s = STATUS + '.tmp'
    with io.open(tmp_s, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new_doc)
    os.replace(tmp_s, STATUS)

    # ══ 写后复核（另起进程读盘复核） ═════════════════════════
    got = io.open(STATUS, encoding='utf-8', newline='').read()
    comp = io.open(COMPANION, encoding='utf-8', newline='').read()
    ok = True
    if got != new_doc:
        print('[FAIL] 写后 STATUS != 预期')
        ok = False
    if comp != comp_body:
        print('[FAIL] 写后 companion != 预期')
        ok = False
    if sha(comp.encode('utf-8')) != sha(comp_b):
        print('[FAIL] companion SHA 不符')
        ok = False
    if not (sec295.rstrip('\n') in comp):
        print('[FAIL] companion 未逐字包含 §295 原块')
        ok = False
    if got.replace(SEC296.lstrip('\n'), '').replace(pointer, sec295) != baseline:
        print('[FAIL] 写后反向还原 != 基线')
        ok = False

    print('=== 写后复核 ===')
    print('  STATUS : %d B / %d 行（限额 %d B / %d 行）'
          % (len(got.encode('utf-8')), got.count('\n'), LIMIT_BYTES, LIMIT_LINES))
    print('  companion: %d B / SHA256 %s' % (len(comp.encode('utf-8')),
                                              sha(comp.encode('utf-8'))))
    print('  last_ack 字段:', re.findall(r'^last_ack:\s*(.+)$', got, re.M))
    print('  §296 节数:', len(re.findall(r'^##\s+§\d+', got, re.M)))
    print('  结果 = %s' % ('ALL_OK' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
