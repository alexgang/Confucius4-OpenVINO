#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""App §297 待命轮：把巡检记录写进 status/app/STATUS_APP.md。

纪律（APP-159 + 执行纪律）：
- 只追加 §297 一节，不回头改旧章节；
- 头部 last_ack 不变（无新纠偏）；
- 头部「更新时间」用实测 Get-Date 值替换（唯一定位在「更新时间: 」前缀上）；
- CORRECTIONS_APP.md 只读，绝不修改；
- 写前备份 + 写后复核（字节数/行数/旧正文逐字未变）。
"""
import os
import sys
import shutil
import datetime
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

STATUS = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md"
BAK = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/STATUS_APP.md.bak_app297_standby"
CORR = "C:/Users/Trekker-PTL/confucius4-openvino/status/app/CORRECTIONS_APP.md"
TS = "2026-12-07 01:11:19"          # Get-Date 实测值
OLD_TS = "2026-12-07 00:16:09"

SEC = """
## §297 待命轮巡检（2026-12-07 01:11:19）｜**双通道无新纠偏**（`last_ack` 仍 **APP-172**）；EXT 仓 HEAD 已到 **0.4.30**，客户包仍 **0.4.29** ⇒ 启动横幅**误报 MT2**

### 0. 通道（六条）与指纹（开工／收尾同一口径）

- **QQ 邮箱**：收件箱按 `after=2026-12-03T00:00:00Z` 全量列举 **2 封**，**均非 App 纠偏**（12-03 00:54Z 的 `[NAS]`／`[FQ]` 交接）；`from=alexchen7694@agent.qq.com` 检索（`after=2026-11-29`）最新仍是 **12-03 的两封交接**；按主题检索 `APP-` 最新一封仍是 **APP-159（11-28 22:47Z）**，**APP-160…APP-172 一律无邮件**；`spam` **0 封**；`trash` **1 封**（11-13 MiniMVP rc9 报告，**非 App**）。
- **agent-mail**：实测 **`not_bound`**（Agent 邮箱未开通）⇒ 该通道本轮**不可用**，与历史登记一致。
- **局域网**：`status/app/CORRECTIONS_APP.md` = **93 047 B**／SHA256 `35ab06ba489983f149790589fef86440a2485ca910a3f8b9b90c4a0f3159c7db`／mtime **2026-12-06 20:27:58**／**28 条**／max **APP-172** ⇒ **与上一轮收尾指纹逐字节一致** ⇒ **reviewer 本轮中途未追加新条目**。
- 🔴 **本轮未修改该文件一个字节**（只读；工作树里的 ` M` 是 reviewer 的真追加，**永不 add**）。
- **其它模块（非本模块，仅排除）**：根 `status/CORRECTIONS.md` max **C-131**（115 条，**无任何 APP 条目**）；ASR max **ASR-071**（42 条）；LFM max **LFM-011**（10 条）；`status/mt/`、`status/tts/` 的纠偏文件**不存在**。
- **全仓检索** `APP-1(7[3-9]|8[0-9])`：命中**全部**是历史引用 —— `results/app/win_capture.py:49` 的「APP-178 实测修正」旧注释（10-31，**别的模块编号**）＋ 本模块自己写的 STATUS／脚本里的**否定式表述** ⇒ **无新编号**。
- ⇒ **最大编号 APP-172 == 头部 `last_ack` ⇒ 无新纠偏** ⇒ **`last_ack` 保持 APP-172 不变**；本轮按 **APP-159** 只做巡检记录，**不执行任何新纠偏**。

### 1. 🔴 本轮新事实（客户能看到的错误）：EXT 启动横幅**把 MT3 报成 MT2**，上游已修、**客户包仍是旧版**

- 🔴 **事实（代码层，已实测）**：客户包 `Confucius4_LiveCaption_v2.7_delivery/ext/bridge/bridge.py:4723` 仍是**硬编码**：
  `真实引擎已接线：ASR(R2T2 INT8@…) → MT(Hy-MT2 INT8@…) → TTS(Qwen3-TTS@…)`。
- 🔴 **但该包实际加载的是 MT3**：实测（包内 python，只读，不跑推理）`ext.bridge.engine_runtime` ⇒ `_asr_family() = 'r2t2'`／`_asr_label = 'R2T2 INT8'`（**这行恰好是对的**，包里带完整版 R2T2）／`_resolve_mt_model_dir() = models\\mt\\mt3-int8sym-cw-q`／`_mt_model_name = 'Hy-MT3'`；包内 `models/mt/` **只有** `mt3-int8sym-cw-q`（**零 MT2**）⇒ **横幅里的「Hy-MT2」是错报**（MT2 自 v0.4.22 起就没再加载过）。
- 🟢 **上游已修**：EXT 仓 `origin/live-dub-ext` HEAD = **`360011bc`**（EXT **v0.4.30**，2026-12-06 22:06:49，`EXT v0.4.30: hotfix only - startup banner shows the real ASR/MT models`），该提交把硬编码换成 `_er._asr_label(_er._asr_family())`／`_er._mt_model_name(_er._resolve_mt_model_dir())`，并说明「MT3 since v0.4.22，但横幅一直写 Hy-MT2」。
- 🔴 **客户包未跟进**：包内 `ext/bridge/version.py` = `EXT_VERSION = "0.4.29"`／`EXT_BUILD_DATE = "2026-12-03"`；`ext/extension/manifest.json` `version` = **`0.4.29`** ⇒ **包落后 EXT HEAD 一个版本**（0.4.30 未进包）。
- 📄 **证据**：`results/app/app297_ext_sync_scan.json`（**4 824 B**／SHA256 `d1bb7ad4944e6b69d64582db9549b7137d6d14749bf0949fc5ad7f10a63ce75e`）⇒ 逐文件比对（行尾归一化）**44 个可比文件：41 相同／3 不同**（`ext/bridge.py` 293 091 B vs 287 980 B／`ext/version.py` 333 B vs 325 B／`extension/manifest.json` 2 552 B vs 2 475 B），**唯一的内容差异就是 banner 那一处**（`ext/bridge.py` 行尾归一化后 diff **仅 1 个 hunk／6 增 2 删**）。
- 🔴 **按 APP-159 纪律**：发现交付件真有问题，**只写进本节，交给 reviewer 决定要不要发纠偏** ⇒ **本轮不自行改客户包**（且用户长期规则：**不通知 ⇒ 不打包**；改客户包必须走**新版本号**，不能原地覆盖）。

### 2. 顺带核到的两点（**不构成缺陷，本轮不改**）

- 🟢 **`ext/tts_cuda_sidecar_ext.py` 不在包里 = 良性，**不要**补**：它是 EXT 的 **ICL（`ref_text`）** 变体；缺它 ⇒ EXT 回落到 App 侧 `app/tts_cuda_sidecar.py`（**`xvec_only=True`**）⇒ 正好符合 **APP-089 §2a／TTS §80–§83「不开 `ref_text`／`ref_audio`」** 的现行政策（`ext/bridge/engine_runtime.py:755` 对该文件的引用是 `os.path.isfile()` **可选**判断，缺失即跳过）。**补进去反而会违反现行铁律。**
- 🟢 **`extension/manifest.json` 的 `liveDub.release` 包内 `true` / HEAD `false`**：包内是**发布态**标记（正确），HEAD 那份是**开发树**标记 ⇒ **不是缺陷**，不得反向覆盖包内。

### 3. 只读状态快照（本轮 0 改动）

- **主仓**：分支 `main`，HEAD == `origin/main` == **`dda4f63a`**（ahead/behind **0/0**）；工作树 ` M status/app/CORRECTIONS_APP.md`（reviewer 的真追加，**不 add**）／` M status/asr/STATUS_ASR.md`（ASR，**不吞**）＋历史遗留未跟踪文件；**本轮无 App 侧代码改动**。
- **EXT 仓**（`C:\\Users\\Trekker-PTL\\live_dub_ext`，分支 `claude-dev`）：HEAD = **`360011bc`**；工作树**只有未跟踪的 `.tmp_*`／`.bak_*` 历史残留**，**无未提交改动** ⇒ §275–§291 登记的「EXT 工作树 dirty」**已解除**（reviewer 已提交 `6f40484`／`41b2e8a`／`360011bc`）。
- **客户包**：`Confucius4_LiveCaption_v2.7` = **48 836 文件 / 25 122 763 801 B**（最新 mtime 2026-12-03 15:08:20）；`Confucius4_LiveCaption_v2.7_delivery` = **41 788 文件 / 24 957 260 353 B**（最新 mtime 2026-12-07 00:08:41）；两者 `ext/bridge/` 逐文件**归一化后完全一致**（唯一差异是源多一个 `__pycache__`）⇒ **交付副本确实源自 v2.7**。
- **未打 zip、未签 ACCEPTED**：v2.7 与 v2.7_delivery **均无** `.zip`、**均无** `ACCEPTED.json` ⇒ **按 APP-055／用户长期规则不自行打包**。
- **共享锁**：`shared/MACHINE_LOCK` **本轮不存在**（`MACHINE_LOCK.os` 为 0 B 常驻文件，**存在 ≠ 被占**）⇒ 本轮未取锁、未删锁；本轮**未跑推理/测速、未调 MiniMax、未在 CPU 上跑模型**（只做静态读取与一次只读 import）。
- **本轮唯一写入**：本节（`status/app/STATUS_APP.md`）＋ 证据 `results/app/app297_ext_sync_scan.json` ＋ 采集脚本 `live_caption/_app297_ext_sync_scan.py`／`live_caption/_app297_write_status.py`。
- **未提交、未推送、未发信**（按 APP-159 待命轮口径）；**未改** `CORRECTIONS_APP.md`；**未吞** ASR 改动；**未 force push**；**未改** `ext/`；**未动**用户自用的 `Confucius4_LiveCaption_v2.7`。

本条已完成（待命轮：无新纠偏 ⇒ 只追加本节巡检记录 + 登记一条客户可见问题，不自行推进交付）。
"""


def main():
    before = open(STATUS, "rb").read()
    before_txt = before.decode("utf-8")
    corr_before = open(CORR, "rb").read()

    shutil.copy2(STATUS, BAK)

    # 1) 头部时间戳替换（唯一定位在「更新时间: 」前缀之后）
    old_line = "更新时间: " + OLD_TS
    assert before_txt.count(old_line) == 1, "更新时间锚点不唯一: %d" % before_txt.count(old_line)
    new_txt = before_txt.replace(old_line, "更新时间: " + TS)

    # 2) 追加 §297
    if not new_txt.endswith("\n"):
        new_txt += "\n"
    new_txt += SEC

    with open(STATUS, "w", encoding="utf-8", newline="") as f:
        f.write(new_txt)

    after = open(STATUS, "rb").read()
    after_txt = after.decode("utf-8")

    # 复核
    assert after_txt.count("## §297 ") == 1, "§297 出现次数异常"
    assert "更新时间: " + TS in after_txt, "新时间戳未写入"
    assert "更新时间: " + OLD_TS not in after_txt, "旧时间戳仍在"
    assert "last_ack: APP-172" in after_txt, "last_ack 被改动"
    # 旧正文逐字未变：去掉新块与新时间戳后应与基线一致
    base_txt = before_txt.replace(old_line, "更新时间: " + TS)
    restored = after_txt.replace(SEC, "", 1)
    assert restored == base_txt, "旧正文发生变化"
    # CORRECTIONS_APP.md 未被触碰
    assert open(CORR, "rb").read() == corr_before, "CORRECTIONS_APP.md 被改动"
    # 追加块末尾无裸 CR
    assert b"\r" not in SEC.encode("utf-8"), "追加块含裸 CR"

    print("OK  bytes %d -> %d (delta %d)" % (len(before), len(after), len(after) - len(before)))
    print("OK  lines %d -> %d" % (len(before_txt.splitlines()), len(after_txt.splitlines())))
    print("OK  sha256(new) =", hashlib.sha256(after).hexdigest())
    print("OK  CORRECTIONS_APP.md 未变（%d B）" % len(corr_before))
    print("OK  last_ack 仍 APP-172；旧正文逐字未变")


if __name__ == "__main__":
    main()
