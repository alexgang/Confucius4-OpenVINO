#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-133：把本轮的可复用知识写进**项目记忆**（当日日志 ＋ 活文档指针）。

## 纪律

- 🔴 **`.workbuddy/memory/automations/*/memory.md` 只许追加、禁覆盖**；
- `.workbuddy/memory/YYYY-MM-DD.md` **append-only**（不回头改旧段）；
- `MEMORY.md`（活文档）**已在其自声明上限（9 700 字符）** ⇒
  本轮**只加一行指针**，**不抄状态行**（抄一遍＝重复⇒又超限）；
- 判据「**行数/章节数不变**」＋「**编号存活**」＋「**每行 🔴/🟢 标记数不减少**」
  ⇒ 写后**另起脚本**独立复核。
"""
from __future__ import annotations

import hashlib
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEM = os.path.join(REPO, '.workbuddy', 'memory')
MEM_MD = os.path.join(MEM, 'MEMORY.md')
LOG_MD = os.path.join(MEM, '2026-11-24.md')
MODULES = os.path.join(MEM, 'MEMORY_MODULES.md')
TMP = os.environ.get('TEMP', '/tmp')


def read(p):
    if not os.path.isfile(p):
        return None
    with open(p, 'r', encoding='utf-8', newline='') as f:
        return f.read()


def write_atomic(p, text):
    tmp = p + '.tmp_app133'
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    os.replace(tmp, p)


# ── 本轮进 MEMORY.md 的一行（**判据/指针**，不抄状态）────────────────
MEM_LINE = (
    '-🔴**机器锁必须原子创建**（`O_CREAT|O_EXCL`）＋**看门狗要记「丢锁」事件**：'
    '`os.replace` 写锁 ⇒ **别人 CreateNew 能同时成功** ⇒ 我方其实没在持锁（APP-132 实测）；'
    '看门狗「被抢即放弃写回」⇒ 链**继续跑但不再持锁** ⇒ 计时作废且无人知晓。'
    '⇒ **判据**＝锁文件内容**含起止时刻** ＋ 事件 jsonl 记 `lock_lost`。\n'
)

# ── 当日日志段（append-only）─────────────────────────────────────
LOG_ENTRY = """
### 第 126 轮巡检（2026-11-24 17:0x–18:3x）— **执行 APP-131 / APP-132 / APP-133**（`last_ack` APP-128 → **APP-133**）
- **租约**：`acquire app` ⇒ exit 0 / **TAKEOVER**（上一会话 token `863fcebb`，12:20:29 起、last_beat 13:10:11＝**237 min 前** ⇒ 死会话；note=`整链三臂完成；发现 reviewer 并发占用（12:44:18 起）…off_nb 臂排队等锁`；live_pids=[] alive=False）⇒ 本轮 token **`47796b43`**，beats ×N ⇒ 收尾 `release`。
- **纠偏（六通道）**：**APP-129 / APP-130 / APP-131 / APP-132 / APP-133 五条**（局域网 `status/app/CORRECTIONS_APP.md` **130 条／max APP-133**／SHA `2db65bf13f23a701…`／**440 181 B**／mtime **2026-11-24 13:56:42**；QQ 收件箱同批 5 封：APP-129 `msg_q0jVtk6…`、APP-130 `msg_Yyrg-pvM…`、APP-131 `msg_ikwZH3h…`、APP-132 `msg_WCFDSHfl…`、APP-133 `msg_HbiVRXlg…`）⇒ **同一编号两通道都到 ⇒ 各只执行一次**。收尾复核四项指纹**逐字一致 ⇒ SHA 零改动**。
- **🟢 APP-133：v2.6 的 EXT = `b2a4978`（v0.4.21）**：版本链 3573b2d(v0.4.19)→4740b06(v0.4.20)→**b2a4978(v0.4.21)**；包内 EXT **44 文件与 commit 逐字节独立复核 0 错**（`_app133_verify_pkg.py`，**反证组改坏一文件⇒判据报错⇒承重**）；`manifest.json` 的 `liveDub.release` 是**白名单例外**（成包脚本故意 `false→true`，逐字段核对只许此 1 处不同）。
- **🟢 离线一致性（包内 python / 包内 EXT）**：**14/14 + 18/18 + 16/16**（APP-133 口径；APP-131 的 12/12 已被覆盖 ⇒ runner 分母同步改）。**16/16 的由来**＝b2a4978 的测试多了「4. split at gender changes」4 条 ⇒ 运行时断言 12→16（源码调用点 12，分母取**运行时 PASS+FAIL**）。
- **🟢 APP-132 机器锁**：修掉**两处真缺陷** —— ① `_app116_build_v25.acquire_lock()` 用 `os.replace(tmp, LOCK)` ⇒ **不是原子创建** ⇒ reviewer 的 CreateNew 在 **12:44:18** 成功 ⇒ 我方**实际没在持锁**；② 看门狗只在「锁是我的或锁没了」时写回 ⇒ **一旦被抢就彻底放弃** ⇒ 链继续跑但不再持锁。⇒ 新写 `results/app/_app132_lock.py`：**`O_CREAT|O_EXCL` 原子创建 + 每 10 s 复核 + 丢锁即记 `lock_lost` 事件（`results/app/app132_lock_events.jsonl`）+ 锁内容写明起止 + 只删自己的锁**；**自测**：竞争者 CreateNew ⇒ **BLOCKED**、外部删锁 ⇒ 12 s 内记 `lock_lost` ⇒ 判据承重。**本轮一次持锁到底 17:45:04→18:25:10（40 min）**，`lock_lost` **0 条**，三臂后/默认值检查后/抽听后**复核持锁均 True**。
- **🟢 整链重跑三臂**（10 分钟固定片段、每臂单独起桥接、ASR/MT **GPU.0** ＋ TTS **NPU** ＋ 分离 **GPU.0**）：dubs **95/90/114**、**丢句 0/0/0**、语速 max **1.7/1.7/1.7**、dub_late max 115.42/139.22/182.62 s、bg_blocks 0/600/600、bg_late_blocks 0/0/0、fallback 600.0/0.0/0.0、**synth_rtf 1.0511/1.1081/1.1273**、积压峰值 123.49/143.77/200.54 s、收尾积压 0.0/0.0/0.0、桥接峰值工作集 **9468.8/11470.2/11894.5 MB**（开关差值 ≈ **+2.0 GB**，对照 reviewer 的 +1.9 GB）。
- **🟢 APP-133 clone 计数**：`stats_full.clone_reasons`（12 类：label 61／provisional 159／guard_keep 66／guard_short 45／timeout 6／self_ref 1／self_ref_unvoiced 2／guard_no_emb 2／fallback 2／gender_keep 2／tts_nearest 1／tts_nearest_voice 1）、`spk_reason_hist` {none 3, label 156}、**`n_gender_splits` 4**。🔴 `tts_nearest_voice`/`gender_switch`/`gender_selfref` 在**顶层没有**（EXT v0.4.21 只在 `clone_reasons` 里导出）⇒ **如实写「顶层无此字段」，不谎称在顶层**。
- **🟢 §3.3 默认值检查 4/4**（fresh_install / upgrade_from_v0418 / manual_off_restart / manual_on_restart，popup 显示「正常（GPU.0）」/「已关闭（原声压低）」）＋ **§3.4 不可用降级**（`models\\bgsep` 改名 ⇒ `bg.state=unavailable`、reason=「背景分离模型缺失（models/bgsep/htdemucs_core.xml）」、恢复=True）＋ **§3.5 抽听样片 3 个 ≤1 MB OGG**（s2 328 411／cs2 852 817／tuffy 580 867 B）。
- **🟢 已签 v2.6 ACCEPTED**（`version=2.6`、`ext.version=0.4.21`/`commit=b2a4978`、33 个生产模块、聚合指纹 `1a3a849f…`、Demucs 模型清单 2 条逐条 OK、**10 个闸门全 PASS**、闸门⑤ `check_acceptance_binding` True）；包内**污染扫描 0 项**。
- **🔴 本轮踩到并修掉的 4 处真缺陷**：① **桥接就绪判据假 PASS** —— 用「日志出现『引擎预热完成』」当就绪 ⇒ 横幅**在开始监听之前**就打出 ⇒ e2e 立刻 `ConnectionRefusedError (WinError 1225)` ⇒ 三臂全废 ⇒ 改「**日志出现 `ws://` 监听地址 ＋ 端口真能建连**」；② **OGG 编码器不可用** —— 包内 PyAV **19.0.1** 的 `add_stream("vorbis", …)` 直接抛 `ExperimentalError(avcodec_open2("vorbis", {}))` ⇒ 上一轮**四个样片的 OGG 一个都没生成** ⇒ 改**按优先级逐个真开一次**（vorbis→libopus→opus）且**成功判据＝回读产出文件并能重新解码**（⇒ 「编码器列表里有」**≠**「能开」）；③ **降级探针被拒** —— §3.4 的 hello 探针**没发 Origin** ⇒ 桥接 `check_origin()` 判空 ⇒ `close(1008,"bad origin")` ⇒ 拿不到 `hello_ack` ⇒ 按 EXT 官方 e2e 口径补 Origin；④ **包测试分母过期** —— runner 还写 12 ⇒ 实测 16/16 PASS 却被判 FAIL ⇒ **判据过期不是产品缺陷**。
- **🔴 另 1 处发信事故**：第一版「整链数字」邮件的**积压峰值一行打印成「（未取到）」** ⇒ 邮件生成器取的字段名 `peak_lag_sec` 与 `margin.json` 实际的 **`max_lag_sec`** 不一致（与 §4 表格同源）⇒ **改正并重发**。
- **🟢 STATUS**：`status/app/STATUS_APP.md` **38 937 → 36 359 B／112 → 111 行**（限额 ≤40 000 B/≤300 行）；追加 **§228 / §229 / §230**（**只追加在文末**，§227 及更早逐字未变；「最近更新」11 行旧条目**整块逐字归档** ⇒ `status/archive/STATUS_APP_recent_updates_20261124d.md` 8 609 B）⇒ **另起脚本独立复核 ALL PASS**（`_app133_verify_status.py`，含反证组）。`last_ack` **APP-128 → APP-133**，`更新时间` 用实测值。
- **🟢 邮件（T-MAIL-003 必须发）**：① `msg_IUZ_i57L-QSU-4X21TzQc1A1xybSAzOWCrCQhGemKQzpUA`（正文 4 769 B，附件 0）；② `msg_cG7Lu6ZZSV85Tiz4Z4OdnCjoasES2jOXtt5qc8t8VswKXw`（正文 **3 999 B**，附件 **3 个 OGG**；sha1 由发送脚本**从磁盘现算** ⇒ 无人工转写）⇒ 已发箱**逐行回读**首/中/尾**全在 ⇒ 未截断**。
- **🔴 提交 `19d9369`**（52 个文件，**只 App 侧**；**未 add** `status/app/CORRECTIONS_APP.md`）⇒ **推送 `origin/main` 成功（0/0）**。
- **纪律**：🟢 **未打包 zip**（用户级纪律「不通知 ⇒ 不打包」；完整版 v2.x 历来无 zip ⇒ 只出目录 ＋ 签 ACCEPTED）｜🟢 **未覆盖/未删除任何旧版本目录与 zip**｜🟢 **未通知用户**｜🟢 **未连 B 机**｜🟢 **未调 MiniMax**｜🟢 **未改 `status/app/CORRECTIONS_APP.md`**（收尾四项指纹逐字一致 ⇒ SHA 零改动）｜🟢 **未进 MiniMVP 包**。
- **下一轮**：last_ack **APP-133**；⏭ 等 reviewer 复核 §228/§229/§230（**尤其**：① 16/16 与 v0.4.21 口径是否认可；② 三臂计时数字（一次持锁到底、`lock_lost` 0 条）；③ `clone_reasons` 的 12 类与 `n_gender_splits=4`；④ v2.6 是否要出 zip ＋ v2.5 重签）；⑤ **B 机复现**（APP-130 期望：自检失败 ⇒ cp 留 CPU ⇒ 句长正常）；⑥ §3.3 的**浏览器端 UI 交互**由 reviewer 复核）；🔴 **待裁定**：仓库根 `.gitattributes` 根治（跨模块）／默认分离设备／`n_speakers=0` 口径／v2.6 交接。
"""


def main():
    os.makedirs(MEM, exist_ok=True)
    out = []

    # ── ① 当日日志（append-only）──────────────────────────────
    old = read(LOG_MD)
    if old is None:
        old = ''
    if '第 126 轮巡检（2026-11-24 17:0x–18:3x）' in old:
        out.append('当日日志：已存在 ⇒ 零改动')
    else:
        new = old.rstrip('\n') + '\n' + LOG_ENTRY
        write_atomic(LOG_MD, new)
        out.append('当日日志：%d B → %d B（append-only）'
                   % (len(old.encode('utf-8')), len(new.encode('utf-8'))))

    # ── ② MEMORY.md（活文档）：只加一行指针 ────────────────────
    m = read(MEM_MD)
    if m is None:
        out.append('MEMORY.md 不存在 ⇒ 零改动')
        return 0
    if '机器锁必须原子创建' in m:
        out.append('MEMORY.md：已含本轮指针 ⇒ 零改动')
    else:
        before_lines = m.count('\n')
        before_marks = m.count('🔴') + m.count('🟢')
        # 插到「## 二、机器锁」那一段后面（**不删任何东西**）
        anchor = '## 二、机器锁（`shared/MACHINE_LOCK`）＋ 模块租约\n'
        if anchor not in m:
            out.append('🔴 MEMORY.md 锚点未找到 ⇒ 零改动')
            return 2
        i = m.index(anchor) + len(anchor)
        # 插到该小节的**最后一行 bullet 之后**
        j = m.find('\n## ', i)
        if j < 0:
            j = len(m)
        new = m[:j].rstrip('\n') + '\n' + MEM_LINE.rstrip('\n') + m[j:]
        # 真不变量
        assert new.count('\n') == before_lines + 1, '行数增量不对'
        assert (new.count('🔴') + new.count('🟢')) >= before_marks, '标记数减少'
        write_atomic(MEM_MD, new)
        out.append('MEMORY.md：%d → %d 字符（+1 行指针）'
                   % (len(m), len(new)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
