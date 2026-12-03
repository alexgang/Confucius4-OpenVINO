# STATUS_APP §285–§286 整块逐字归档（2026-12-04）

归档时间：2026-12-04 04:05:45
归档原因：活文档 `status/app/STATUS_APP.md` 开工时 39934 B，逼近 **40 000 B** 上限（APP-052④），追加 §287 将越限 ⇒ 先把 §285–§286 两个待命轮节段**整块逐字归档**，活文档原处只留 1 行指针。
原文**一字未删、未改**；**旧结论未撤回**（两节待命轮的巡检结论仍以本归档原文为准）。

块 SHA256（正文块，含末尾换行）= 602e22371a1f6bee195e97656caacfa615913d5b226f7dbd65c7ac9c47066839

---

## §285 待命轮巡检（2026-12-04 03:00:44）
2026-12-04 03:00:44 · **无新纠偏**（last_ack 仍 **APP-169**）｜六通道：LAN `CORRECTIONS_APP.md` 25 条/max APP-169/SHA `0cd7afbb95d9c74d…`/76985 B/mtime 2026-12-03 09:33:33（**开工与收尾四项指纹逐字节一致**⇒只读未改、reviewer 未追加）；QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28）、`APP-17x`/`APP-170` 检索 0 命中、垃圾箱 0、回收站 1 封（11-13 非 App）、收件箱最新 12-03 [NAS]/[FQ]（非 App）；agent-mail 实测返回 `not_bound`（会话头部标签称 connected 但实际未开通）；根 `status/CORRECTIONS.md` max C-131 无 APP 条目；ASR max ASR-071、LFM max LFM-011、EXT max EXT-045（mtime 11-20）均非本模块；全仓 `APP-1(7[0-9]|8[0-9])` 命中仅 `results/app/win_capture.py:49` 旧注释「APP-178」（10-31，别的模块编号）⇒**无新编号**。
- **只读状态**：主仓 HEAD==origin/main==`2db8e964`（分支 main，0	0）；EXT 仓 HEAD `4d5bf127`、工作树 dirty（M tools/ext_launcher.py；M tools/start_bridge_dev.cmd）；客户包 `Confucius4_LiveCaption_v2.7` 目录 mtime 2026-12-03 11:46:13（`app/` 2026-12-03 10:47:10、`ext/` 2026-12-03 11:45:36，**本轮 0 改动，只读**），**v2.7 zip 存在=False、`ACCEPTED.json` 存在=False；v2.6 未动；`tools/sox-14.4.2` 存在=True。
- **待裁定 4 项（同 §282/§284，本轮未变）**：① EXT 提交版缺 `_bootstrap_bridge_layout`（`git show HEAD:tools/ext_launcher.py` 命中 **0** 次，工作树版本命中 2 次，→ 客户双击快捷方式起不来，交 reviewer 提交）；② 39 个待删文件（`results/app/app270_pending_deletions.json` 的 `count` 字段）待用户确认后 `git rm`；③ Edge 扩展路径待用户在 `chrome://extensions` 改到 `…\Confucius4_LiveCaption_v2.7\ext\extension`；④ EXT 工作树 dirty（`tools/ext_launcher.py`、`tools/start_bridge_dev.cmd`）交 reviewer 提交。
- **客户包内遗留文件（只读观察，本轮未动）**：`Confucius4_LiveCaption_v2.7/.tmp_e2e_bridge.pid` 内容 pid=1344，该进程存活=False（为残留的 pid 文件，**本轮不删不改**）。
- **本轮附带动作（因活文档逼近 40 000 B 上限，APP-052④）**：开工时 `status/app/STATUS_APP.md` 已 **39947 B**（仅剩 53 B 余量），追加 §285 将越限 ⇒ 按既有压缩口径把 **§282–§284（本批 3 节待命轮）标题行＋正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec282_284_detail_20261204.md`（**1 个文件**／**8149 B**／文件 SHA256 `0ef8a82a23061b94`／正文块 SHA256 `10b65e9c2a6f6733`），活文档原处**只留 1 行指针**；归档块为**原文逐字副本**（未改一字），已做**反向还原证明**（在**已写入的字节**上剥掉新块＋指针行、把归档块接回原位、还原头部时间戳 ⇒ 还原字节 == 追加前基线）。
- **入库决策（§222：STATUS 引用的 companion 必须入库）**：本节引用了 companion 的 SHA ⇒ 无论待命轮口径如何，**本轮必须提交**这几个文件（`status/app/STATUS_APP.md`＋新 companion＋`.gitattributes`（新增 companion 的 `-text` 规则）＋本轮写入脚本）**并推送 main**（普通 push，不 force）；**提交号与推送结果见 §286**（写完即提交，号后补）；**不涉及产品代码、客户包、EXT 仓库**。
- **纪律**：按 APP-159 待命轮口径，本轮**未发信**；未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK（`shared/MACHINE_LOCK` 存在=False，即存在=未取）、未碰 EXT 仓库工作树、未 force push、**未提交 `CORRECTIONS_APP.md`**（其工作树 ` M` 为 reviewer 追加，保持原样）、未吞 ASR 改动（`status/asr/STATUS_ASR.md` 的 ` M` 未 add）；未跑推理·测速、未调 MiniMax。
本条已完成（待命轮）。

## §286 待命轮收尾：§285 的提交号与推送结果（2026-12-04 03:02:39）
2026-12-04 03:02:39 · **§285 的入库决策已执行**（本节仅补写§285 里承诺的「提交号与推送结果见 §286」，**不改§285 的任何字**，且**不撤回§285 的任何结论**）。
- **提交**：`facd9af6d9abfb5f2d31e6383b7cb43964e8364c`（main），已推送；`origin/main` == `HEAD` == `facd9af6`（ahead/behind 0/0）；提交信息 = facd9af6 App sec285: standby round (no new corrections, last_ack=APP-169) + archive sec282-284 companion |  .gitattributes |  2 + |  live_caption/_app285_verify.py |  101 ++++++ |  live_caption/_app285_write_status.py |  286 +++++++++++++ |  status/app/STATUS_APP.md |  15 +- |  status/app/STATUS_APP_sec282_284_detail_20261204.md |  27 ++ | 5 files changed, 508 insertions(+), 23 deletions(-)
- **本次入库的 5 个文件（逐文件，无通配符）**：`status/app/STATUS_APP.md`（36 527 B）、`status/app/STATUS_APP_sec282_284_detail_20261204.md`（8 149 B）、`.gitattributes`（3 409 B；新增 companion 的 `-text` 规则）、`live_caption/_app285_write_status.py`、`live_caption/_app285_verify.py`。
- **入库完整性（§222）**：提交前逐文件核 **入库 blob == 磁盘字节**（`git rev-parse :f` vs `git hash-object f`）**5/5 SAME**；推送后从 **committed blob** 读回复核，`STATUS_APP.md` 36 527 B、companion 8 149 B（从提交 blob 读出仍为 8 149 B）、`.gitattributes` 均与磁盘**逐字节相同**；companion 入库 blob 为 **LF only（CRLF 0）**→ 与磁盘一致。
- **一个已修正的待交结论**（不影响本轮判定，但记下以免重复）：`git check-attr text -- status/app/STATUS_APP_sec282_284_detail_20261204.md` 首次返回 **`text: unspecified`**（刚加的 `.gitattributes` 只写了注释行、**就漏了路径规则行**）⇒ 补上 `/status/app/STATUS_APP_sec282_284_detail_20261204.md -text` 后重跑变为 **`text: unset`**（与既有 companion 一致）；当时 blob 与磁盘仍一致（因新文件未被 git 触发），但**若不补这行，跨 clone 时会被行尾转换而与磁盘 SHA 对不上**→ 已在提交前修正，最终 `.gitattributes` 相对上一个提交仅多 2 行（注释行＋规则行）。
- **入库守卫（本地 hook）**：pre-commit 与 pre-push 均通过：闸A 路径拦截 **0**、闸B 内容命中 **0**（提交前扫 5 个 blob；推送时扫 5 个 blob；推送范围 `origin/main..HEAD` ＝1 个提交）。
- **本轮未做**：**未发信**（APP-159 待命轮口径）；未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK、未碰 EXT 仓库工作树、未 force push（普通 push）、**未提交 `CORRECTIONS_APP.md`**（其工作树 ` M` 仍为 reviewer 追加，保持原样）、未吞 ASR 改动（`status/asr/STATUS_ASR.md` 的 ` M` 仍未 add）；未跑推理·测速、未调 MiniMax。
- **收尾复核一致性**：收尾复测 `status/app/CORRECTIONS_APP.md` SHA `0cd7afbb95d9c74d…` / 76 985 B / 25 条 / max APP-169，**与开工时逐字节一致** ⇒ 只读未改，本轮 reviewer 未追加条目。
- **本节自身的入库**：§286 体积小，本轮以**另一个提交**存入（不引用自身提交号，避免自引用）；该提交号写入 Automation 记忆，**不再反写 §286**（避免无限递归）。
本条已完成（待命轮收尾）。
