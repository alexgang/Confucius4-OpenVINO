# STATUS_APP §289–§290 整块逐字归档（2026-12-04）

归档时间：2026-12-04 2026-12-04 08:51:29
归档原因：活文档 `status/app/STATUS_APP.md` 开工时 **39962 B**，逼近 **40 000 B** 上限（APP-052④），剩余量仅 **38 B**，追加 §291 将越限 ⇒ 先把 §289–§290 两个待命轮节段**整块逐字归档**，活文档原处只留 1 行指针。
原文**一字未删、未改**；**旧结论未撤回**（两节待命轮的巡检结论仍以本归档原文为准）。

块 SHA256（正文块，含末尾换行）= ea0cabe46425fbc663880dc9e52345d7ab3d36a96081d6c5920f2e1638184e86

---

## §289 待命轮巡检（2026-12-04 06:18:48）
2026-12-04 2026-12-04 06:18:48 · **无新纠偏**（last_ack 仍 **APP-169**）│六通道：LAN `status/app/CORRECTIONS_APP.md` **25 条 / max APP-169** / SHA256 `0cd7afbb95d9c74d…f52874d328` / **76985 B** / mtime **2026-12-03 09:33:33**（**开工与收尾四项指纹逐字节一致** ⇒ 只读未改、reviewer 未追加）；QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28 22:47Z）、`APP-17`/`APP-169`/`APP-170` 检索均 **0 命中**、垃圾箱 **0**、回收站 1 封（11-13 MiniMVP rc9 报告，**非 App**）、收件箱最新 12-03 00:54Z 两封交接（`[NAS]`/`[FQ]`，**非 App 纠偏**）；agent-mail 实测 **不可用（not_bound）**；根 `status/CORRECTIONS.md` max **C-131**（**无 APP 条目**）；ASR max **ASR-071**（40 条）、LFM max **LFM-011**（8 条）**非本模块**；全仓 `APP-1[7-9][0-9]` 命中仅 `results/app/win_capture.py:49` 旧注释「APP-178」（10-31，**别的模块编号**）与历史否定式表述 ⇒ **无新编号**。
- **只读**：主仓 main、HEAD==origin/main==**`4a993783`**（0	0；上两轮的 `97cd6017`+`4a993783` 均为**本线程自己**的提交，**非 reviewer 新纠偏**）；工作树 ` M status/app/CORRECTIONS_APP.md`（reviewer 追加，**不 add**）、` M status/asr/STATUS_ASR.md`（ASR，**不吞**）。EXT 仓 HEAD `4d5bf12`、工作树 dirty（` M tools/ext_launcher.py`、` M tools/start_bridge_dev.cmd`），`git show HEAD:tools/ext_launcher.py` 命中 `_bootstrap_bridge_layout` **0** 次。客户包 v2.7 目录 mtime 2026-12-03 11:46:13（app/ 10:47:10、ext/ 11:45:36，**本轮 0 改动**），**v2.7 zip 不存在、`ACCEPTED.json` 不存在**；v2.6 mtime 2026-11-24 18:26:21（未动）；`tools/sox-14.4.2` 存在=True。
- **待裁定 4 项（同 §285–§288，本轮未变）**：① EXT 提交版缺 `_bootstrap_bridge_layout` ⇒ 客户双击快捷方式起不来，交 reviewer 提交；② 39 个待删文件（`results/app/app270_pending_deletions.json` count=**39**）待用户确认后 `git rm`；③ Edge 扩展路径待用户改到 v2.7 的 `ext/extension`；④ EXT 工作树 dirty 交 reviewer。
- **客户包遗留（只读，未动）**：v2.7 `.tmp_e2e_bridge.pid` pid=**1344**，`OpenProcess` err=**87** ⇒ 进程已死（残留 pid 文件，不删不改）。
- **本轮附带动作（因活文档逼近 40 000 B 上限，APP-052④）**：开工时 `status/app/STATUS_APP.md` 已 **39640 B**（仅剩 **360 B** 余量），追加 §289 将越限 ⇒ 按既有压缩口径把 **§287–§288（本批 2 节：待命轮 + 待命轮）标题行＋正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec287_288_detail_20261204.md`（**1 个文件**），活文档原处**只留 1 行指针**；归档块为**原文逐字副本**（未改一字），已做**反向还原证明**（在**已写入的字节**上剥掉新块＋指针行、把归档块接回原位、还原头部时间戳 ⇒ 还原字节 == 追加前基线）。
- **纪律**：按 **APP-159** 待命轮口径（无新纠偏 ⇒ 只写巡检记录、**不提交/不推送/不发信**），本轮未发信、未提交、未推送、未打包、未签 ACCEPTED、未改客户包、未取 MACHINE_LOCK（`shared/MACHINE_LOCK` 存在=False）、未碰 EXT 工作树、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动；未跑推理·测速、未调 MiniMax。本节**引用了 companion 的 SHA256** ⇒ 按 §222 **有入库务**（本轮提交 companion＋STATUS＋写入脚本＋复核脚本＋`.gitattributes`）；`last_ack` 保持 **APP-169**，`更新时间` 用 `Get-Date` 实测值。
本条已完成（待命轮）。

## §290 待命轮巡检（2026-12-04 07:30:03）
2026-12-04 07:30:03 · **无新纠偏**（last_ack 仍 **APP-169**）｜六通道：LAN `status/app/CORRECTIONS_APP.md` **25 条 / max APP-169** / SHA256 `0cd7afbb95d9c74d…f52874d328` / **76985 B** / mtime **2026-12-03 09:33:33**（**开工与收尾四项指纹逐字节一致** ⇒ 只读未改、reviewer 未追加）；QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28 22:47Z）、`APP-16`/`APP-17` 检索 **0 命中**、垃圾箱 **0**、回收站 1 封（11-13 MiniMVP rc9 报告，**非 App**）、收件箱最新 12-03 00:54Z 两封交接（`[NAS]`/`[FQ]`，**非 App 纠偏**）；agent-mail 实测 **not_bound**；根 `status/CORRECTIONS.md` max **C-131**（115 条，**无 APP 条目**）；ASR max **ASR-071**（42 条）、LFM max **LFM-011**（10 条）、EXT `live_dub_ext/status/CORRECTIONS_EXT.md` max **EXT-045**（29 条，mtime 11-20 15:30:57）**均非本模块**；全仓 `APP-1[7-9][0-9]` 命中仅 `results/app/win_capture.py:49` 旧注释「APP-178」（10-31，**别的模块编号**）与历史否定式表述 ⇒ **无新编号**。
- **只读**：主仓 main、HEAD==origin/main==**`3fcb3e76`**（0/0，上三轮提交均为**本线程自己**的，**非 reviewer 新纠偏**）；已跟踪改动仅 ` M status/app/CORRECTIONS_APP.md`（reviewer 追加，**不 add**）、` M status/asr/STATUS_ASR.md`（ASR，**不吞**）。EXT 仓 HEAD `4d5bf12`、工作树 dirty（` M tools/ext_launcher.py`、` M tools/start_bridge_dev.cmd`），`git show HEAD:tools/ext_launcher.py` 命中 `_bootstrap_bridge_layout` **0** 次。客户包 v2.7 目录 mtime 2026-12-03 11:46:13（app/ 10:47:10、ext/ 11:45:36，**本轮 0 改动**），**v2.7 zip 不存在、`ACCEPTED.json` 不存在**；v2.6 mtime 2026-11-24 18:26:21（未动）；`tools/sox-14.4.2` 存在=True。
- **待裁定 4 项（同 §285–§289，本轮未变）**：① EXT 提交版缺 `_bootstrap_bridge_layout` ⇒ 客户双击快捷方式起不来，交 reviewer 提交；② 39 个待删文件（`results/app/app270_pending_deletions.json` count=**39**：`.tmp_recover_app/` 38 + `status/STATUS.md.c027bak` 1）待用户确认后 `git rm`；③ Edge 扩展路径待用户改到 v2.7 的 `ext/extension`；④ EXT 工作树 dirty 交 reviewer。
- **客户包遗留（只读，未动）**：v2.7 `.tmp_e2e_bridge.pid` pid=**1344**，`OpenProcess` err=**87** ⇒ 进程已死（残留 pid 文件，不删不改）。
- **纪律**：按 **APP-159** 待命轮口径（无新纠偏 ⇒ 只写巡检记录、**不提交/不推送/不发信**），本轮未发信、未提交、未推送、未打包、未签 ACCEPTED、未改客户包、未取 MACHINE_LOCK（`shared/MACHINE_LOCK` 存在=False）、未碰 EXT 工作树、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动；未跑推理·测速、未调 MiniMax。本节**未引用任何 companion SHA** ⇒ 按 §222 **无入库务**（故本轮不提交、不推送）；`last_ack` 保持 **APP-169**，`更新时间` 用 `Get-Date` 实测值（**非推算**）。
本条已完成（待命轮）。
