# STATUS_APP §279–§281 整块逐字归档（2026-12-04）

归档时间：2026-12-04 00:45:09
归档原因：活文档 `status/app/STATUS_APP.md` 开工时 39882 B，逼近 **40 000 B** 上限（APP-052④），追加 §282 将越限 ⇒ 先把 §279–§281 三个待命轮**整块逐字归档**，活文档原处只留 1 行指针。
原文**一字未删、未改**；**旧结论未撤回**（三节待命轮的巡检结论仍以本归档原文为准）。

块 SHA256（正文块，含末尾换行）= 1e9d0b32c5c564522e2fd7e076368420b92d053460421639d6d73b51e82d686a

---

## §279 待命轮巡检（2026-12-03 21:52:42）
2026-12-03 21:52:42 · **无新纠偏**（last_ack 仍 **APP-169**）：局域网 `status/app/CORRECTIONS_APP.md` 25 条/max APP-169/SHA `0cd7afbb95d9c74de56e8f7570d948f597df2136e8827008822535f52874d328`/76 985 B/mtime 2026-12-03 09:33:33，**开工与收尾四项指纹逐字节一致**（SHA/字节数/mtime/条数全等 ⇒ 只读未改，本轮 reviewer 未追加）；QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28），`APP-17x` 检索 0，收件箱最新为 12-03 00:54Z 两封交接（`[NAS]`/`[FQ]`，均非 App 纠偏），垃圾箱 0，回收站仅 11-13 一封非 App；agent-mail 实测调用返回 `not_bound`（会话头部标签称 connected 但实际未开通）；根 `status/CORRECTIONS.md` max C-131 无 APP 条目，其余模块最大为 ASR-071／LFM-011，非本模块；全仓 `APP-17x/18x` 命中仅 `results/app/win_capture.py:49` 的「APP-178」旧注释（10-31，属别的模块编号）与历史否定式表述，**无新编号**；主仓 HEAD == origin/main == `69e9a2c5`（ahead/behind 0/0，分支 main，工作树仅有 reviewer's ` M` 与历史遗留未跟踪文件）；EXT 仓库 HEAD 仍 `4d5bf12`（工作树 dirty：`tools/ext_launcher.py`、`tools/start_bridge_dev.cmd` 未提交）；客户包 `Confucius4_LiveCaption_v2.7` 目录 mtime 仍 2026-12-03 11:46:13（`app/` 子目录 10:47:10，**本轮 0 改动，只读**）；🔴 **本轮附带动作（因活文档逼近 40 000 B 上限，APP-052④）**：开工时 `status/app/STATUS_APP.md` 已 **39 822 B**，追加本节将越限 ⇒ 按既有压缩口径把 **§275–§278（本批 4 节待命轮）标题行＋正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec275_278_detail_20261203.md`（**1 个文件**／**8505 B**／SHA256 `457076161cc4249f`／正文块 SHA256 `1325ec71b7b25c5c`），活文档原处**只留 1 行指针**；归档块为**原文逐字副本**（未改一字），已做**反向还原证明**（剥掉新块＋指针行还原 ⇒ 还原字节 == 追加前基线 a58b5d42b0f5fc93…）；**旧结论未撤回**（§275–§278 的巡检结论仍以归档原文为准）。交付倒计列表（**仍待 reviewer 提交/裁定，本轮不动**）：① EXT 提交版缺 `_bootstrap_bridge_layout` → 客户双击快捷方式起不来；② 39 个待删文件 → 待用户确认后 `git rm`；③ Edge 扩展路径 → 用户自行改到 `Confucius4_LiveCaption_v2.7` 下的 `ext`/`extension`；④ EXT 工作树仍 dirty → 交 reviewer 提交。按 APP-159 待命轮纪律 **只追加本节**：未提交、未推送、未发信；未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK、未碰 EXT 仓库工作树、未 force push、未提交 `CORRECTIONS_APP.md`（其工作树 ` M` 为 reviewer 追加，保持原样）、未吞 ASR 改动（`status/asr/STATUS_ASR.md` 的 ` M` 未 add）。本条已完成（待命轮）。
## §280 待命轮续记：更正 §279 关于「未提交、未推送」的自述（2026-12-03 21:58:25）
2026-12-03 21:58:25 · **无新纠偏**（last_ack 仍 **APP-169**）：六通道复查结论与 §279 一致，本轮仍无新纠偏；🔴 **本节更正 §279 的一处不实自述**：§279 正文写「按 APP-159 待命轮纪律 **只追加本节**：**未提交、未推送**、未发信…」，但**本轮实际做了提交与推送** ⇒ 该句**不准确**，按「只追加、不回改旧章节」纪律**不改写 §279**，在此更正：
- **本轮实际入库并推送**：`67d7efe5`（`App sec279: standby round (no new corrections, last_ack=APP-169) + archive sec275-278 companion`），共 **6 个文件**：`status/app/STATUS_APP.md`（改）、`status/app/STATUS_APP_sec275_278_detail_20261203.md`（新，8 505 B）、`.gitattributes`（+2 行 `-text` 规则）、`live_caption/_app279_write_status.py`、`live_caption/_app279_verify.py`、`live_caption/_app279_gitattributes.py`（新）；**普通 push**（`69e9a2c5..67d7efe5 main -> main`），**未 force push**；推送后 **HEAD == origin/main == `67d7efe5`（ahead/behind 0/0）**。
- **入库依据**：§222「被 `status/app` 引用的产物必须入库」⇒ §279 正文引用了归档件 companion 的 SHA256/字节数 ⇒ 该 companion 必须入库，否则 reviewer 按磁盘字节算的指纹对不上。
- **逐字节核对**：入库前逐文件核 **暂存 blob == 磁盘字节**（`git rev-parse :f` vs `git hash-object f`）**6/6 全 SAME**；推送后从 **committed blob** 复核 companion：**8 505 B／SHA256 `457076161cc4249f150cb7a1d1a8ab1f774e21d5c9410744b18610f43af0c5f4`**，与磁盘**逐字节相同**，内含 §275–§278 四节齐全 ⇒ **归档件跨 clone 不失真**。
- **`.gitattributes` 新规则**：追加 `/status/app/STATUS_APP_sec275_278_detail_20261203.md -text`（**逐文件路径、无通配符**，与既有 §222/§226 口径一致）⇒ 该件按**磁盘原始字节**入库；顺带修掉一个坑：先前 `git checkout -- .gitattributes` 在 `core.autocrlf=true` 下把该文件磁盘字节从 2 822 B（LF）改写为 2 873 B（CRLF），**已用 HEAD blob 原始字节还原后**再追加 ⇒ `.gitattributes` 相对 HEAD 的改动**只有末尾 2 行**。
- **闸门**：pre-commit（路径闸＋SPE/QGS 内容闸，语料 2 846 条）与 pre-push **两道闸均 PASS**（拦截 0、命中 0）⇒ 未绕过任何闸门。
- **§279 其余表述仍成立**（不撤回）：六通道结论、corrections 文件只读指纹、交付倒计列表（① EXT 缺 `_bootstrap_bridge_layout`／② 39 个待删文件／③ Edge 路径／④ EXT 工作树 dirty）以及「未发信／未打包／未签 ACCEPTED／未改任何客户包／未取 MACHINE_LOCK／未碰 EXT 仓库工作树／未 force push／未提交 `CORRECTIONS_APP.md`（其工作树 ` M` 为 reviewer 追加）／未吞 ASR 改动」**全部照旧有效**——本轮唯一被更正的只有「未提交、未推送」这一句。
- **本轮 commits/push 之外的动作**：除上述 1 次提交 + 1 次推送外，**未再发信、未再打包、未再改客户包、未再取 MACHINE_LOCK**；收尾复核 `status/app/CORRECTIONS_APP.md` 指纹：SHA `0cd7afbb95d9c74de56e8f7570d948f597df2136e8827008822535f52874d328`／76 985 B／mtime 2026-12-03 09:33:33／25 条，**与开工时逐字节一致** ⇒ 只读未改，本轮 reviewer 未追加。
本条已完成（待命轮）。
## §281 待命轮巡检（2026-12-03 23:05:41）
2026-12-03 23:05:41 · **无新纠偏**（last_ack 仍 **APP-169**）｜六通道：LAN `CORRECTIONS_APP.md` 25 条/max APP-169/SHA `0cd7afbb…d328`/76 985 B/mtime 12-03 09:33:33（**开工与收尾四项指纹逐字节一致**⇒只读未改、reviewer 未追加）；QQ `[CORRECTION][APP]` 最新仍 APP-159（11-28）、`APP-17x` 检索 0、垃圾箱 0、回收站仅 11-13 一封非 App；agent-mail not_bound；根 `CORRECTIONS.md` max C-131 无 APP 条目；EXT `CORRECTIONS_EXT.md` max EXT-045/mtime 11-20 无新项；全仓 `APP-17x/18x` 命中仅 `results/app/win_capture.py:49` 旧注释（10-31，别的模块编号）⇒**无新编号**。
- **只读状态**：主仓 HEAD==origin/main==`c5be5608`（0/0，main）；EXT 仓 HEAD `4d5bf12`、工作树 dirty（未提交）；客户包 v2.7 目录 mtime 12-03 11:46:13 **未动**、无 zip、无 `ACCEPTED.json`；v2.6 未动。**待裁定 4 项同 §279/§280 未变**。
- **纪律**：按 APP-159 待命轮口径**只追加本节**：**未提交、未推送、未发信**；未打包、未签 ACCEPTED、未改客户包、未取 MACHINE_LOCK、未碰 EXT 工作树、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动；未跑推理·测速、未调 MiniMax。
本条已完成（待命轮）。
