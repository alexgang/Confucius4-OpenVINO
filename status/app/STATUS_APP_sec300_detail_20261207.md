## §300 待命轮巡检（2026-12-07 06:06:48）｜**六通道全查无新纠偏**（`last_ack` 仍 **APP-172**）；客户包、EXT 版本、仓库 HEAD 均与 §299 一致，§297 登记的「横幅误报 MT2」仍成立（本轮未自行修）

### 0. 本轮性质与租约

- **租约**：`session_lease.py acquire app` → exit 0，token **`6368a1a5`**（**无 TAKEOVER**）；每步 `beat app 6368a1a5`；收尾 `release`。
- **性质**：**待命轮**（APP-159 口径）—— 只查有没有新纠偏；没有就只写本节巡检记录并结束，**不执行任何新纠偏、不自行推进交付、不自查旧产物、不提交、不推送、不发信**。

### 1. 通道（六条）与指纹（开工／收尾同一口径）

- **局域网** `status/app/CORRECTIONS_APP.md`：开工实测 = **93 047 B**／SHA256 `35ab06ba489983f149790589fef86440a2485ca910a3f8b9b90c4a0f3159c7db`／mtime **2026-12-06 20:27:58**／**28 条**（`## APP-xxx` 标题计数）／max **APP-172** ⇒ 与 §298／§299 收尾指纹**逐项一致**。
- 🔴 **本轮未修改该文件一个字节**（只读；工作树里的 ` M` 是 reviewer 的真追加，相对 HEAD 新增 APP-161…APP-172 共 12 条，**永不 add**）。
- **QQ 邮箱**（alias `1985197690@qq.com`）：`dir=inbox` limit 25 ⇒ 最新仍是 12-03 的 `[NAS]`／`[FQ]` 两封**交接**（**非 App 纠偏**）；全文检索 `[CORRECTION][APP]` ⇒ 命中 10 封 App 邮件，最新一封仍是 **APP-159（11-28 22:47Z）**；检索 `APP-16` ⇒ **0 命中**；检索 `APP-17` ⇒ **0 命中**；`spam` **0 封**；`trash` **1 封**（11-13 MiniMVP rc9 报告，**非 App**）。
- **agent-mail**：实测 **`not_bound`**（Agent 邮箱未开通）⇒ 该通道本轮**不可用**，与会话头部标签不一致，以实测为准。
- **根 `status/CORRECTIONS.md`**：max **C-131**（115 条，**无任何 APP 条目**）／**262 817 B**。
- **其它模块（非本模块，仅排除）**：ASR max **ASR-071**（42 条）／LFM max **LFM-011**（10 条）；`status/mt/`、`status/tts/` 的纠偏文件**不存在**。
- **全仓检索** `APP-1(7[3-9]|8[0-9]|9[0-9])`：`status/`、`live_caption/` 下命中**全部**是历史引用 —— `results/app/win_capture.py:49` 的「🔴🔴🔴 **APP-178 实测修正（2026-10-31）**」旧注释（**别的模块编号**）＋ 本模块 STATUS／脚本里的**否定式表述** ⇒ **无新编号**。
- ⇒ **最大编号 APP-172 == 头部 `last_ack` ⇒ 无新纠偏** ⇒ **`last_ack` 保持 APP-172 不变**。

### 2. 只读状态快照（本轮 0 业务改动）

- **主仓**：分支 `main`，HEAD == `origin/main` == **`514dcff7`**（ahead/behind **0/0**）；工作树 ` M status/app/CORRECTIONS_APP.md`（reviewer 真追加，**不 add**）／` M status/app/STATUS_APP.md`（本轮前的 §299）／` M status/asr/STATUS_ASR.md`（ASR 模块，**不吞**）＋ 历史遗留未跟踪文件。
- **EXT 仓**（`C:\Users\Trekker-PTL\live_dub_ext`，分支 `claude-dev`）：HEAD = **`360011bc`**（EXT **v0.4.30**，`ext/version.py` = `EXT_VERSION = "0.4.30"`，构建日期 2026-12-06）；`git status --porcelain` 中**只有未跟踪的 `.tmp_*` 历史残留**，**无未提交改动** ⇒ 与 §297／§298／§299 登记一致。
- **客户包**：`Confucius4_LiveCaption_v2.7` = **48 836 文件 / 25 122 763 801 B**（最新 mtime 2026-12-03 15:08:20）；`Confucius4_LiveCaption_v2.7_delivery` = **41 788 文件 / 24 957 260 353 B**（最新 mtime 2026-12-07 00:08:41）⇒ 与 §299 登记**逐项一致**，**客户包本轮零变化**。
- **未打 zip、未签 ACCEPTED**：v2.7 与 v2.7_delivery **均无** `.zip`、**均无** `ACCEPTED.json` ⇒ **按 APP-055／用户长期规则不自行打包**。
- **共享锁**：`shared/MACHINE_LOCK` **本轮不存在**（`MACHINE_LOCK.os` 为 0 B 常驻文件，**存在 ≠ 被占**）⇒ 本轮**未取锁、未删锁**；**未跑推理/测速、未调 MiniMax、未在 CPU 上跑模型**。
- **包内 EXT 版本未变**：两个包的 `ext/bridge/version.py` = **0.4.29**、`ext/extension/manifest.json` = **0.4.29** ⇒ §297 登记的「启动横幅误报 MT2（上游 0.4.30 已修、客户包 0.4.29 未跟进）」**仍然成立**，本轮**未自行修**（按 APP-159 交 reviewer 裁定；按 APP-055 不在原地改用户正在测试的安装目录）。

### 3. 纪律与收尾

- **本轮唯一写入**：本节（`status/app/STATUS_APP.md`，头部 `更新时间` 改为实测值 `2026-12-07 06:06:48`；**`last_ack` 未变**）＋ 备份 `status/app/STATUS_APP.md.bak_app300_standby` ＋ §299 正文整块逐字归档 companion。
- **未提交、未推送、未发信**（按 APP-159 待命轮口径）；**未改** `CORRECTIONS_APP.md`；**未吞** ASR 改动；**未 force push**；**未改** `ext/`；**未动**用户自用的 `Confucius4_LiveCaption_v2.7`；**未打包**。
- 🔴 **收尾复核**：本节写入后实测 ⇒ `CORRECTIONS_APP.md` 四项指纹与开工一致（**reviewer 本轮中途未追加新条目，该文件本轮一个字节未改**）：**93 047 B**／SHA256 `35ab06ba489983f149790589fef86440a2485ca910a3f8b9b90c4a0f3159c7db`／mtime 2026-12-06 20:27:58／**28 条**／max **APP-172**。

本条已完成（待命轮：无新纠偏 ⇒ 只追加本节巡检记录，不自行推进交付）。

### 4. 📄 写后独立复核（判据工程）

- 🟢 **写后另起独立脚本复核 30/30 PASS**（`live_caption/_app300_verify.py`，**不 import 被检对象**，纯读文件 + 字节级断言）：J1 体积/行数上限（**36 238 B / 183 行**，均 ≤ 上限）｜J2 §300／§299 标题唯一＋`last_ack` 仍 **APP-172**＋`更新时间` 实测值＋无 APP-173+ 误写｜J3 纠偏文件只读指纹五项（SHA／字节／mtime／条数／max）｜J4 companion 逐字含 §299 原正文＋活文档 §299 已压缩为 **271 B** 指针行｜J5 反向还原 == 基线**逐字节**｜J6 旧章节**零删节**（28 节全在，新增 §299）｜J7 客户包两项文件数/字节数**逐项未变**＋**均无 zip**＋**均无 ACCEPTED.json**｜J8 无 U+FFFD、**裸 CR 不新增**（基线历史遗留 1 个，cur=1 base=1）｜J9 指针里的 companion 大小/SHA256 与实际文件**相符**（7 699 B／`6682d62c…`）。
- 🟢 **反证组 7 组全部有鉴别力**（`live_caption/_app300_counter_evidence.py`，在**隔离沙盒**里对副本做真破坏，**真实文件零改动**、事后逐字节复核相同）：沙盒基线 **rc=0 / 0 FAIL**（判据基线为绿，不是恒 PASS）｜CE1 companion 被改坏 ⇒ J4a/J9c 翻 FAIL｜CE2 `last_ack` 被改 ⇒ J2c/J2e/J5b 翻 FAIL｜CE3 旧章节标题被改 ⇒ J5b 翻 FAIL｜CE4 改动区新增裸 CR ⇒ J5b/J8b 翻 FAIL｜CE5 纠偏被追加新条目 ⇒ J3a…J3d 翻 FAIL｜CE6 §300 标题缺失 ⇒ J2a/J4b 翻 FAIL｜CE7 时间戳被改成推算值 ⇒ J2d/J5b 翻 FAIL。
- 🔴 **一条判据工程注记**：反证脚本恢复沙盒文件时**必须用 `shutil.copy2` 回写原字节**（不能用普通 `write`，否则会刷新 mtime ⇒ 后续用例的 J3c「纠偏 mtime」项**假 FAIL**）；首版即踩此坑，已改正后重跑。
