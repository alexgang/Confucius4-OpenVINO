# STATUS_APP §282–§284 整块逐字归档（2026-12-04）

归档时间：2026-12-04 03:00:44
归档原因：活文档 `status/app/STATUS_APP.md` 开工时 39947 B，逼近 **40 000 B** 上限（APP-052④），追加 §285 将越限 ⇒ 先把 §282–§284 三个待命轮**整块逐字归档**，活文档原处只留 1 行指针。
原文**一字未删、未改**；**旧结论未撤回**（三节待命轮的巡检结论仍以本归档原文为准）。

块 SHA256（正文块，含末尾换行）= 10b65e9c2a6f67330b5817173509f88135f6016cfb01797634d80f7767335bcb

---

## §282 待命轮巡检（2026-12-04 00:45:09）
2026-12-04 00:45:09 · **无新纠偏**（last_ack 仍 **APP-169**）｜六通道：LAN `CORRECTIONS_APP.md` 25 条/max APP-169/SHA `0cd7afbb95d9c74d…`/76985 B/mtime 2026-12-03 09:33:33（**开工与收尾四项指纹逐字节一致**⇒只读未改、reviewer 未追加）；QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28）、`APP-17x` 检索 0 命中、垃圾箱 0、回收站仅 11-13 一封非 App；agent-mail 实测返回 `not_bound`（会话头部标签称 connected 但实际未开通）；根 `status/CORRECTIONS.md` max C-131 无 APP 条目；ASR max ASR-071、LFM max LFM-011、EXT max EXT-045（mtime 11-20）均非本模块；全仓 `APP-17x/18x` 命中仅 `results/app/win_capture.py:49` 旧注释（10-31，别的模块编号）⇒**无新编号**。
- **只读状态**：主仓 HEAD==origin/main==`c5be5608`（分支 main）；EXT 仓 HEAD `4d5bf127`、工作树 dirty（M tools/ext_launcher.py； M tools/start_bridge_dev.cmd）；客户包 `Confucius4_LiveCaption_v2.7` 目录 mtime 2026-12-03 11:46:13（`app/` 2026-12-03 10:47:10、`ext/` 2026-12-03 11:45:36，**本轮 0 改动，只读**），**无 v2.7 zip、无 `ACCEPTED.json`**；v2.6 未动。
- **本轮附带动作（因活文档逼近 40 000 B 上限，APP-052④）**：开工时 `status/app/STATUS_APP.md` 已 **39882 B**（仅剩 118 B 余量），追加 §282 将越限 ⇒ 按既有压缩口径把 **§279–§281（本批 3 节待命轮）标题行＋正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec279_281_detail_20261204.md`（**1 个文件**／**8340 B**／文件 SHA256 `b4a993443b97b063`／正文块 SHA256 `1e9d0b32c5c56452`），活文档原处**只留 1 行指针**；归档块为**原文逐字副本**（未改一字），已做**反向还原证明**（在**已写入的字节**上剥掉新块＋指针行、把归档块接回原位、还原头部时间戳 ⇒ 还原字节 == 追加前基线）。
- **待裁定 4 项（同 §279/§280，本轮未变）**：① EXT 提交版缺 `_bootstrap_bridge_layout`（`git show HEAD:tools/ext_launcher.py` 命中 **0** 次，工作树版本命中 2 次，→ 客户双击快捷方式起不来，交 reviewer 提交）；② 39 个待删文件（`results/app/app270_pending_deletions.json` 的 `count` 字段）待用户确认后 `git rm`；③ Edge 扩展路径待用户在 `chrome://extensions` 改到 `…\Confucius4_LiveCaption_v2.7\ext\extension`；④ EXT 工作树 dirty（`tools/ext_launcher.py`、`tools/start_bridge_dev.cmd`）交 reviewer 提交。
- **包内其他只读核对**：`tools/sox-14.4.2` 存在=True（APP-169 §2 要求已入包）。
- **纪律**：按 APP-159 待命轮口径，本轮**未发信**；未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK（`shared/MACHINE_LOCK` 本轮不存在）、未碰 EXT 仓库工作树、未 force push、**未提交 `CORRECTIONS_APP.md`**（其工作树 ` M` 为 reviewer 追加，保持原样）、未吞 ASR 改动（`status/asr/STATUS_ASR.md` 的 ` M` 未 add）；未跑推理·测速、未调 MiniMax。
- **入库决策（§222：STATUS 引用的 companion 必须入库）**：本节引用了 companion 的 SHA ⇒ 无论待命轮口径如何，**本轮必须提交**这 4 个文件（`status/app/STATUS_APP.md`＋新 companion＋`.gitattributes`（新增 companion 的 `-text` 规则）＋本轮写入脚本）**并推送 main**（普通 push，不 force）；**提交号与推送结果见 §283**（写完即提交，号后补）；**不涉及产品代码、客户包、EXT 仓库**。
本条已完成（待命轮）。
## §283 待命轮收尾：§282 的提交号与推送结果（2026-12-04 00:47:37）
2026-12-04 00:47:37 · **§282 的入库决策已执行**（本节仅补写§282 里承诺的「提交号与推送结果见 §283」，**不改§282 的任何字**，且**不撤回§282 的任何结论**）。
- **提交**：`eeb503f140a4bc84903e87286fca254285aed55a`（main），已推送；`origin/main` == `HEAD` == `eeb503f1`（ahead/behind 0/0）；提交信息 = eeb503f1 App sec282: standby round (no new corrections, last_ack=APP-169) + archive sec279-281 companion |  .gitattributes                                     |   2 + |  live_caption/_app282_write_status.py               | 277 +++++++++++++++++++++ |  status/app/STATUS_APP.md                           |  23 +- |  .../app/STATUS_APP_sec279_281_detail_20261204.md   |  27 ++ |  4 files changed, 317 insertions(+), 12 deletions(-)
- **本次入库的 4 个文件（逐文件，无通配符）**：
  - `status/app/STATUS_APP.md`（36 007 B）
  - `status/app/STATUS_APP_sec279_281_detail_20261204.md`（8 340 B）
  - `.gitattributes`（3 215 B；新增 companion 的 `-text` 规则）
  - `live_caption/_app282_write_status.py`（16 785 B）
- **入库完整性（§222）**：提交前逐文件核对**入库 blob == 磁盘字节**（4/4 SAME，SHA 逐个一致）；推送后从**已提交 blob** 读回复核，`STATUS_APP.md` 36 007 B / `f1483d2b599d8181`、companion 8 340 B / `b4a993443b97b063` 均与磁盘**逐字节相同**。
- **入库守卫（本地 hook）**：pre-commit 与 pre-push 均通过：闸A 路径阻截 **0**、闸B 内容命中 **0**（提交前扫 4 个 blob；推送时扫 4 个 blob）。
- **本轮未做**：**未发信**（APP-159 待命轮口径）；未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK、未碰 EXT 仓库工作树、未 force push（普通 push）、**未提交 `CORRECTIONS_APP.md`**（其工作树 ` M` 仍为 reviewer 追加，保持原样）、未吞 ASR 改动（`status/asr/STATUS_ASR.md` 的 ` M` 仍未 add）；未跑推理·测速、未调 MiniMax。
- **收尾复核一致性**：收尾复测 `status/app/CORRECTIONS_APP.md` SHA `0cd7afbb95d9c74d…` / 76985 B / mtime 2026-12-03 09:33:33 / 25 条，**与开工时逐字节一致** ⇒ 只读未改，reviewer 本轮未追加条目。
- **本节自身的入库**：§283 的体积小，本轮以**另一个提交**存入（不引用自身提交号，避免自引用）；该提交号写入本段文件与Automation 记忆，**不再反写 §283**（避免无限递归）。
本条已完成（待命轮收尾）。

## §284 待命轮巡检（2026-12-04 01:55:13）
2026-12-04 01:55:13 · **无新纠偏**（last_ack 仍 **APP-169**）｜六通道：LAN `CORRECTIONS_APP.md` 25 条/max APP-169/SHA `0cd7afbb…d328`/76 985 B/mtime 12-03 09:33:33（开工/收尾指纹一致⇒只读未改、reviewer 未追加）｜QQ `[APP]` 最新仍 APP-159（11-28）、`APP-17x`/`APP-170` 检索 0 命中、垃圾箱 0、收件箱最新 12-03 [NAS]/[FQ]（非 App）｜agent-mail 实测 `not_bound`｜根 CORRECTIONS max C-131 无 APP 条目｜ASR-071／LFM-011／EXT-045 非本模块｜全仓 `APP-1(7[0-9]|8[0-9])` 仅 `results/app/win_capture.py:49` 旧注释「APP-178」（10-31，别模块编号）⇒**无新编号**。
- **只读**：主仓 HEAD==origin/main==`2db8e964`；EXT 仓 HEAD `4d5bf12`（dirty）；客户包 `…_v2.7` mtime 12-03 11:46（app/ 10:47、ext/ 11:45，0 改动），**无 zip、无 ACCEPTED.json**；待裁定 4 项同 §282（EXT 提交版缺 `_bootstrap_bridge_layout`／39 个待删文件待用户确认／Edge 扩展路径待用户改／EXT 工作树 dirty）。
- **纪律**：按 APP-159 待命轮口径，**未发信**、未打包、未签 ACCEPTED、未改客户包、未取 MACHINE_LOCK、未碰 EXT 工作树、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动；未跑推理·测速、未调 MiniMax。
