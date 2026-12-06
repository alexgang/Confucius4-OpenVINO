#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把本轮（§297 待命轮）的执行摘要**追加**到自动化记忆文件。

纪律：
- **只追加**（append 语义），绝不覆盖既有内容；
- 写前备份；
- 写后复核：旧内容逐字未变（只多了新增尾部）＋ 新增块无裸 CR ＋ 无 U+FFFD。
"""
import os
import sys
import shutil
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

MEM = ("C:/Users/Trekker-PTL/confucius4-openvino/.workbuddy/memory/automations/"
       "c773e368-530e-4404-9b0d-66da2193cbf6/memory.md")
BAK = MEM + ".overwritten_app297"

BLOCK = """
## 2026-12-07 01:00-01:18 · App 待命轮巡检（§297，无新纠偏）

- 租约 `cb4b4b22`（**无 TAKEOVER**），收尾已 release。
- **六通道全查 ⇒ 无新纠偏 ⇒ `last_ack` 保持 APP-172**：局域网 `status/app/CORRECTIONS_APP.md` = **93 047 B**／SHA256 `35ab06ba489983f149790589fef86440a2485ca910a3f8b9b90c4a0f3159c7db`／mtime 2026-12-06 20:27:58／**28 条**／max **APP-172** ⇒ **开工与收尾四项指纹逐字节一致**（只读未改）；QQ 收件箱最新 12-03 `[NAS]`/`[FQ]` 交接（**非 App**），`[CORRECTION][APP]` 最新仍 **APP-159（11-28）**、**APP-160…172 零命中**、`spam` **0**、`trash` **1**（11-13 MiniMVP rc9，非 App）；agent-mail 实测 **`not_bound`**；根 CORRECTIONS max **C-131**（无 APP 条目）／ASR-071／LFM-011 非本模块；全仓 `APP-173+` 命中仅 `results/app/win_capture.py:49` 旧注释「APP-178」与本模块自己的否定式表述。
- 🔴 **本轮新事实（客户可见，已登记未自行修）**：交付副本 `ext/bridge/bridge.py:4723` **硬编码** `MT(Hy-MT2 INT8@…)`，但该包**实际加载 MT3**（`models/mt/` 只有 `mt3-int8sym-cw-q`；实测 `_resolve_mt_model_dir()`→`mt3-int8sym-cw-q`／`_mt_model_name`→`Hy-MT3`）⇒ **启动横幅误报 MT2**。上游已修（EXT 仓 `360011bc` = **v0.4.30**，2026-12-06 22:06:49），**客户包仍 EXT 0.4.29 ⇒ 落后一个版本**。证据 `status/app/app297_ext_sync_scan.json`（**4 824 B**／SHA256 `d1bb7ad4944e6b69d64582db9549b7137d6d14749bf0949fc5ad7f10a63ce75e`）：**44 可比 / 41 同 / 3 异**，唯一内容差异＝banner 那一个 hunk。
- 🟢 核到但**不是缺陷**（不补）：`ext/tts_cuda_sidecar_ext.py` 不在包里 = **良性**（EXT 的 ICL `ref_text` 变体；缺它 ⇒ 回落 App 侧 `xvec_only=True`，正合 APP-089 §2a／TTS §80–§83 ⇒ **补进去反而违反铁律**）；`manifest.json` 的 `liveDub.release` 包内 `true` / HEAD `false` ⇒ 包内发布态正确，**不得反向覆盖**。
- 📄 **压缩（APP-052④）**：写入 §297 后活文档 **40 362 B（超上限）** ⇒ §296 正文**整块逐字归档**到 `status/app/STATUS_APP_sec296_detail_20261207.md`（**8 471 B**／SHA256 `7ba5588f2b1ea4fe33bfbda9f3970befae88e4924634ddce7289fc3ebfc39f30`），活文档留指针行 ⇒ **34 292 B / 154 行**；**反向还原证明通过**。
- 🟢 **独立复核 9/9 PASS**（`live_caption/_app297_verify.py`，不 import 被检对象）＋ **5 个反证组 CE1–CE5 全部有鉴别力**。
- 🔴 **自曝（已完全还原）**：复核脚本**初版** CE4 改了真包 `ext/bridge/version.py` 再还原 ⇒ 内容逐字节同源（333 B／`9677c46df3118125…`），但 **mtime 被写成 12-07 01:14:08** ⇒ 已 `os.utime()` 还原为源包 **2026-12-03 10:47:11**；交付副本全量回到 **41 788 文件 / 24 957 260 353 B / 最新 mtime 2026-12-07 00:08:41** ⇒ **客户包内容零变化**。脚本已改为只改**影子副本**，CE4 与 J7 **共用同一判据函数**。
- 🔴 **判据工程坑**：① 用「与基线差异行数 == 魔数」判反向还原 ⇒ 追加一行就**假 FAIL** ⇒ 改为**语义判据**（差异只能是已知改动，且每条已知改动都必须出现）；② 标题匹配写成 `## §135 ` ⇒ **批量归档标题**（`## §135–§140`）全被判成「删节」⇒ 改 `## §<号>(?![0-9])`；③ **J5/J6 首版是假 FAIL（判据自身错，不是文档缺陷）** ⇒ 改判据而非改文档。
- 🔴 **入库坑**：`results/app/app[0-9][0-9][0-9]_*` 被 **`.gitignore:181`** 拦截 ⇒ 证据放 `results/app/` **不入库** ⇒ 必须放 `status/app/` 才算交付（本轮两处都放，入库件以 `status/app/` 为准）。
- **入库**：提交 **`58c03c12`**（10 文件）⇒ **普通 push**（`dda4f63a..58c03c12`，**无 force**）；pre-commit／commit-msg／pre-push **三闸 PASS**；HEAD == origin/main（**0/0**）；逐文件 blob == 磁盘字节。
- **纪律**：按 **APP-159** ⇒ **未发信、未打包、未签 ACCEPTED、未改客户包内容、未取 MACHINE_LOCK**、**未改 `ext/`**、**未改写历史**、**未提交 `CORRECTIONS_APP.md`**、**未吞 ASR 的 ` M`**、**未跑推理/测速、未调 MiniMax**。🟢 另：EXT 独立工作树 `live_dub_ext`（分支 `claude-dev`）HEAD `360011bc`，**只剩未跟踪 `.tmp_*`／`.bak_*`**，**无未提交改动** ⇒ §275–§291 登记的「EXT 工作树 dirty」**已解除**。
"""


def main():
    before = open(MEM, "rb").read()
    shutil.copy2(MEM, BAK)

    # 追加（append 语义，绝不覆盖）
    with open(MEM, "ab") as f:
        f.write(BLOCK.encode("utf-8"))

    after = open(MEM, "rb").read()
    assert after.startswith(before), "旧内容被改动（不是纯追加）"
    added = after[len(before):]
    assert added == BLOCK.encode("utf-8"), "追加块与写入不一致"
    assert b"\r" not in added, "追加块含裸 CR"
    assert "\ufffd" not in added.decode("utf-8"), "追加块含 U+FFFD"
    print("OK  memory.md %d B -> %d B（纯追加 %d B）"
          % (len(before), len(after), len(added)))
    print("OK  旧内容逐字未变；追加块无裸 CR、无 U+FFFD")
    print("OK  sha256(new) =", hashlib.sha256(after).hexdigest())


if __name__ == "__main__":
    main()
