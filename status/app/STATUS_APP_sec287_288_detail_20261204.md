# STATUS_APP §287–§288 整块逐字归档（2026-12-04）

归档时间：2026-12-04 2026-12-04 06:18:48
归档原因：活文档 `status/app/STATUS_APP.md` 开工时 39640 B，逼近 **40 000 B** 上限（APP-052④），剩余量仅 360 B，追加 §289 将越限 ⇒ 先把 §287–§288 两个待命轮节段**整块逐字归档**，活文档原处只留 1 行指针。
原文**一字未删、未改**；**旧结论未撤回**（两节待命轮的巡检结论仍以本归档原文为准）。

块 SHA256（正文块，含末尾换行）= b4025f5828e6096d0238777a7e3e9348b4e330177d49495e95485a119b18537e

---

## §287 待命轮巡检（2026-12-04 04:05:45）
2026-12-04 04:05:45 · **无新纠偏**（last_ack 仍 **APP-169**）｜六通道：LAN `CORRECTIONS_APP.md` 25 条/max APP-169/SHA `0cd7afbb95d9c74d…`/76985 B/mtime 2026-12-03 09:33:33（**开工与收尾四项指纹逐字节一致**⇒只读未改、reviewer 未追加）；QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28）、`APP-17x` 检索 **0 命中**、垃圾箱 **0**、回收站 1 封（11-13 MiniMVP rc9 报告，非 App）、收件箱最新 12-03 00:54Z 两封交接（`[NAS]`/`[FQ]`，**非 App 纠偏**）；agent-mail 实测返回 `not_bound`（会话头部标签称 connected 但实际未开通）；根 `status/CORRECTIONS.md` max **C-131** 无 APP 条目；ASR max **ASR-071**、LFM max **LFM-011**（两者都非本模块）；全仓 `APP-1(7[0-9]|8[0-9])` 命中仅 `results/app/win_capture.py:49` 旧注释「APP-178」（10-31，**别的模块编号**）与历史否定式表述 ⇒ **无新编号**。
- **只读状态**：主仓 HEAD==origin/main==`0f162515`（分支 main，0	0）；EXT 仓 HEAD `4d5bf127`、工作树 dirty（M tools/ext_launcher.py；M tools/start_bridge_dev.cmd）；客户包 `Confucius4_LiveCaption_v2.7` 目录 mtime 2026-12-03 11:46:13（`app/` 2026-12-03 10:47:10、`ext/` 2026-12-03 11:45:36，**本轮 0 改动，只读**），**v2.7 zip 存在=False、`ACCEPTED.json` 存在=False；v2.6 mtime 2026-11-24 18:26:21（**未动**）；`tools/sox-14.4.2` 存在=True。
- **待裁定 4 项（同 §285/§286，本轮未变）**：① EXT 提交版缺 `_bootstrap_bridge_layout`（`git show HEAD:tools/ext_launcher.py` 命中 **0** 次，工作树版本命中 2 次，→ 客户双击快捷方式起不来，交 reviewer 提交）；② 39 个待删文件（`results/app/app270_pending_deletions.json` 的 `count` 字段）待用户确认后 `git rm`；③ Edge 扩展路径待用户在 `chrome://extensions` 改到 `…\Confucius4_LiveCaption_v2.7\ext\extension`；④ EXT 工作树 dirty（`tools/ext_launcher.py`、`tools/start_bridge_dev.cmd`）交 reviewer 提交。
- **客户包内遗留文件（只读观察，本轮未动）**：`Confucius4_LiveCaption_v2.7/.tmp_e2e_bridge.pid` 内容 pid=1344，该进程存活=False（为残留的 pid 文件，**本轮不删不改**）。
- **本轮附带动作（因活文档逼近 40 000 B 上限，APP-052④）**：开工时 `status/app/STATUS_APP.md` 已 **39934 B**（仅剩 66 B 余量），追加 §287 将越限 ⇒ 按既有压缩口径把 **§285–§286（本批 2 节：待命轮 + 待命轮收尾）标题行＋正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec285_286_detail_20261204.md`（**1 个文件**／**7886 B**／文件 SHA256 `bed42adb66c4b2db`／正文块 SHA256 `602e22371a1f6bee`），活文档原处**只留 1 行指针**；归档块为**原文逐字副本**（未改一字），已做**反向还原证明**（在**已写入的字节**上剥掉新块＋指针行、把归档块接回原位、还原头部时间戳 ⇒ 还原字节 == 追加前基线）。
- **入库决策（§222：STATUS 引用的 companion 必须入库）**：本节引用了 companion 的 SHA ⇒ 无论待命轮口径如何，**本轮必须提交**这几个文件（`status/app/STATUS_APP.md`＋新 companion＋`.gitattributes`（新增 companion 的 `-text` 规则）＋本轮写入脚本与独立复核脚本）**并推送 main**（普通 push，不 force）；**提交号与推送结果写入 Automation 记忆**（不反写 §287，避免自引用）；**不涉及产品代码、客户包、EXT 仓库**。
- **纪律**：按 APP-159 待命轮口径，本轮**未发信**；未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK（`shared/MACHINE_LOCK` 存在=False，即存在=未取）、未碰 EXT 仓库工作树、未 force push、**未提交 `CORRECTIONS_APP.md`**（其工作树 ` M` 为 reviewer 追加，保持原样）、未吞 ASR 改动（`status/asr/STATUS_ASR.md` 的 ` M` 未 add）；未跑推理·测速、未调 MiniMax。
本条已完成（待命轮）。
## §288 待命轮巡检（2026-12-04 2026-12-04 05:14:08）
2026-12-04 2026-12-04 05:14:08 · **无新纠偏**（last_ack 仍 **APP-169**）｜六通道：LAN `status/app/CORRECTIONS_APP.md` **25 条 / max APP-169** / SHA256 `0cd7afbb95d9c74d…f52874d328` / **76985 B** / mtime **2026-12-03 09:33:33**（**开工与收尾四项指纹逐字节一致** ⇒ 只读未改、reviewer 未追加）；QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28 22:47Z）、`APP-17` 检索 **0 命中**、垃圾箱 **0**、回收站 1 封（11-13 非 App）、收件箱最新 12-03 [NAS]/[FQ]（**非 App 纠偏**）；agent-mail 实测 **`not_bound`**；根 `status/CORRECTIONS.md` max **C-131**（**无 APP 条目**）；ASR-071／LFM-011 **非本模块**；全仓 `APP-1(7[0-9]|8[0-9])` 仅 `results/app/win_capture.py:49` 旧注释「APP-178」（**别的模块编号**）⇒ **无新编号**。
- **只读**：主仓 main、HEAD==origin/main==**`4a993783`**（0	0；较上轮的 `97cd6017`+`4a993783` 均为本线程自己的提交，**非 reviewer 新纠偏**）；工作树 ` M status/app/CORRECTIONS_APP.md`（reviewer 追加，**不 add**）、` M status/asr/STATUS_ASR.md`（ASR，**不吞**）。EXT 仓 HEAD `4d5bf12`、工作树 dirty，`git show HEAD:tools/ext_launcher.py` 命中 `_bootstrap_bridge_layout` **0** 次。客户包 v2.7 目录 mtime 2026-12-03 11:46:13（app/ 10:47:10、ext/ 11:45:36，**本轮 0 改动**），**zip 不存在、`ACCEPTED.json` 不存在**；v2.6 mtime 2026-11-24 18:26:21（未动）；`tools/sox-14.4.2` 存在=True。
- **待裁定 4 项（同 §285–§287，本轮未变）**：① EXT 提交版缺 `_bootstrap_bridge_layout` ⇒ 客户双击起不来，交 reviewer；② 39 个待删文件（`results/app/app270_pending_deletions.json` count=**39**）待用户确认后 `git rm`；③ Edge 扩展路径待用户改到 v2.7 的 `ext/extension`；④ EXT 工作树 dirty 交 reviewer。
- **客户包遗留（只读，未动）**：v2.7 `.tmp_e2e_bridge.pid` pid=**1344**，`OpenProcess` err=**87** ⇒ 进程已死（残留 pid 文件，不删不改）。
- **纪律**：按 **APP-159** 待命轮口径（无新纠偏 ⇒ 只写巡检记录、**不提交/不推送/不发信**），本轮未发信、未提交、未推送、未打包、未签 ACCEPTED、未改客户包、未取 MACHINE_LOCK（存在=False）、未碰 EXT 工作树、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动；未跑推理·测速、未调 MiniMax。本节**未引用任何 companion 的 SHA** ⇒ 按 §222 **无入库义务**；`last_ack` 保持 **APP-169**，`更新时间` 用 `Get-Date` 实测值。
本条已完成（待命轮）。
