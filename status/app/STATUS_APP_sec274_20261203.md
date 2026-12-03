## §274 待命轮续接（2026-12-03 16:18–16:31）｜接续死会话并补发 §273 STATUS 邮件；本轮无新纠偏

**通道（六路全查）**：① LAN `status/app/CORRECTIONS_APP.md` = **25 条 / max APP-169**；② QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（2026-11-29），`APP-16x/17x` 检索 **0 命中**；③ QQ 收件箱 12-03 全量 = 3 封（2 封 `[NAS]` 交接、1 封 `[FQ]` 交接），**均非 App 纠偏**；④ QQ 垃圾箱 **0 封**、回收站无 App 条目；⑤ agent-mail / 腾讯文档无 App 纠偏；⑥ 全仓 `APP-17x` 命中 **0**（`app170_version_identity_gate_evidence.json` 是 §273 的**版本身份闸门**产物，文件名含 app170 但**不是**纠偏编号）。
⇒ **本轮无编号大于 `last_ack=APP-169` 的新纠偏** ⇒ 按 APP-159「待命轮只查有没有新纠偏」的纪律，**本轮唯一实质工作 = 补做上一会话死前未完成的收尾动作**（见下），**未做任何新的产品改动**。

### §0 租约与断点

- `session_lease.py acquire app` ⇒ **TAKEOVER**：上一 token `21db1ee1`（12-03 12:08:46 起、last_beat 13:23:58，**175 min 前**），note＝「已提交 a3cb0be9，准备发 STATUS 邮件」，`live_pids=[] alive=False` ⇒ 上一会话**在提交之后、发信之前死亡**。本轮 token **`960a4a42`**，按 APP-056 读其 note / STATUS / 产物后**从断点继续**，**未从头重做**。
- 本轮每步前后均 `beat`（16:19:11 起）。

### §1 断点判定（先查清再动手，不重跑任何已完成的动作）

| 项 | 状态 | 证据 |
|---|---|---|
| APP-168/169 §1–§4 执行 | ✅ **已完成** | `status/app/STATUS_APP_sec273_20261203.md`（19 101 B / mtime 12-03 13:23）＋ 3 个提交 `69078f8b` / `e3343def` / `a3cb0be9`（`git log` 实测，**均已 push**，远端 main HEAD ＝ `a3cb0be9`） |
| `last_ack` 更新 | ✅ 已是 APP-169 | `status/app/STATUS_APP.md` 头部实测 `last_ack: APP-169（＋LOCK-002）` |
| STATUS 邮件 | 🔴 **未发**（本轮补发） | 搜 `sent` 目录 12-03 全量**无** APP-168/169 主题信；上一会话 note 明写「准备发 STATUS 邮件」 |

⇒ 本轮**唯一缺口 = 发 STATUS 邮件**。**未重跑任何计时/验证/打包动作**（避免重复消耗设备与制造新的判据噪声）。

### §2 §273 关键事实的**独立复核**（不靠上一会话自证）

本轮在发信前对 §273 的核心断言做了**独立抽查**（只读，不改包）：

| 断言 | 复核方式 | 实测 | 判定 |
|---|---|---|---|
| v2.7 目录存在 | `ls -d` ＋ `du -sh` | 存在；**24 G** | ✅ |
| EXT 版本三处一致 | `grep` `ext/bridge/version.py` ＋ `ext/extension/manifest.json` | 两处均 **`0.4.29`** | ✅ |
| MT 只带 MT3 | `ls models/mt/` | **仅 `mt3-int8sym-cw-q`**（**零 MT2**） | ✅ |
| SoX 已入包 | `ls tools/sox-14.4.2/sox.exe` | **存在**（`tools/` 下 = `ext_launcher.py` ＋ `sox-14.4.2`） | ✅ |
| 包内无 ACCEPTED.json | `find -maxdepth 2 -name ACCEPTED.json` | **命中 0** | ✅ |
| 快捷方式指向 v2.7 | 读 `app270_shortcut_readback.json` | **2/2** `in_v27=True`、`target_exists=True`、Args 空 | ✅ |
| 待删清单 39 个 | 读 `app270_pending_deletions.json` | `count=39`（`.tmp_recover_app/` 38 ＋ `status/STATUS.md.c027bak` 1） | ✅ |
| 纠偏文件只读未改 | `sha256sum` ＋ `stat` ＋ `grep -c` | SHA `0cd7afbb…d328` / **76 985 B** / mtime 12-03 09:33:33 / **25 条** | ✅ |

### §3 补发 §273 STATUS 邮件（本轮实质动作）

- **正文从磁盘读**（`results/app/_app253_send_email.py` 直连 API，**无人工转写环节**）⇒ 实发件与入库件 SHA256 **逐字节相同**：`1f7cfd069e033a194975ff0846163b4af004220b95bee41a9bc94f06eb979c17`（**14 685 B**）。
- 收件人 `alexchen7694@agent.qq.com`；主题 `[C4][A][STATUS][APP] APP-168/169 已执行完毕 — v2.7 完整版目录已出（MT3 only / EXT v0.4.29 / SoX 入包）＋ 快捷方式改指 v2.7 ＋ 验证全 PASS ＋ hook 路径闸 24/24`。
- **发信 msg id**：`msg_JL6X7X4UdL5ojBTcyAJKsgh_gC3cb-qCU2XfKGb4hh0Grw`（12-03 16:28:56 发出）。
- **发前闸**（§253）：正文 `<` 计数 **0**、`>` 计数 **0**、**U+FFFD 0**、**裸 CR 0**；主题 127 字符。
- **取回核对**（`status/app/STATUS_APP_sec273_readmail_20261203.py`，§253/§255 三条）：**27 PASS / 0 FAIL**，verdict **PASS**。
  - 🔴 **分两层如实报**：**layer1 正文等价 = True**（服务端 HTML 反向规范化后与入库件逐字相同）；**layer2 字节相同 = False**（服务端把 PLAIN 存成 HTML：`&nbsp;` ＋ `<br  />`）⇒ **layer2 只作观测，不作判据**（上一轮 §267 同此口径）。
  - 三地标**按本节参数化**（首「APP-168 + APP-169 已执行完毕」／中「mt3-int8sym-cw-q」／尾「本条状态：APP-168 §1 到 §4 加 APP-169 §1 到 §4 已全部完成」）⇒ 11 个关键计数（`277.8` / `11.0` / `56.54` / `17.57` / `0.4.29` / `24/24` / `48 834` / `25 122 689 021` / `mt3-int8sym-cw-q` / `6 785 883 470` / `39 个`）本地与服务端**计数逐项相等**。
  - **反证组真改被检部分**：把服务端落盘原文的尾地标改坏 ⇒ 判据**立刻翻 FAIL**（25 PASS / 2 FAIL，命中 `landmark_tail_in_server` ＋ `layer1_body_equivalent`）⇒ 判据有鉴别力；改完已还原并复跑 **27 PASS / 0 FAIL**。
  - 🔴 **本轮自查抓到 1 个判据设计错误（已修）**：初版把「layer2 字节相同」当**闸门** ⇒ 因服务端 HTML 存储而**必然假 FAIL**（25 PASS / 1 FAIL）。按 §267 既有口径改为**观测项**，并把「主题与入库件逐字一致」提为判据 ⇒ 修后 27/27 PASS。**这是判据缺陷，不是产品缺陷。**

### §4 纪律

- **未打包 zip**（用户不通知 ⇒ 不打包）；**未签 ACCEPTED**；**未改任何客户包**（本轮只读）；**未改 v2.4 / v2.5 / v2.6 / MiniMVP / SpecialMVP**；**未 force push、未改写历史**；**未提交 `CORRECTIONS_APP.md`**；**未吞 ASR 改动**（`status/asr/STATUS_ASR.md` 的 ` M` 保持原样未 add）。
- **未取 MACHINE_LOCK**（本轮无计时/测速作业）。
- `CORRECTIONS_APP.md` **只读未改**：开工与收尾复核 SHA256 `0cd7afbb95d9c74de56e8f7570d948f597df2136e8827008822535f52874d328` / **76 985 B** / mtime 2026-12-03 09:33:33 / **25 条** / max APP-169 ⇒ **完全一致，本轮未发生 reviewer 追加**。
- 本轮新增文件（仅 App 侧）：`status/app/STATUS_APP_sec273_email_body_20261203.txt`（14 685 B）、`status/app/STATUS_APP_sec273_email_subject_20261203.txt`（128 B）、`status/app/STATUS_APP_sec273_readmail_20261203.py`（核对脚本）、`status/app/STATUS_APP_sec273_mailcheck_20261203.json`（核对结果）、`results/app/_app273_fetch_mail.py`（取回脚本）、`results/app/app273_status_email_direct.json`（发信证据）、`results/app/app273_mailcheck_meta_20261203.json`（取回元信息）。原始取回件 `results/app/app273_mailcheck_raw_20261203.txt`（19 634 B）按 hook 路径闸**只本地保留、不入库**。

### §5 本条状态

**本轮 = 待命轮 + 补做上一会话的收尾动作。** APP-168/169 的**执行**部分在上一会话已完成（本轮未重做、只做独立复核，8 项抽查全 ✅）；本轮补齐了唯一缺口：**§273 STATUS 邮件已发并取回核对 27/27 PASS**。
**无新纠偏 ⇒ `last_ack` 保持 APP-169 不变。**
留待 reviewer 裁定的三件事（与 §273 一致，本轮未推进）：① EXT 提交版缺 `_bootstrap_bridge_layout`（客户双击快捷方式起不来）⇒ 请 reviewer 在 EXT 仓库提交并重出包；② 39 个待删文件 ⇒ 请转达用户确认后再 `git rm`；③ Edge 扩展路径 ⇒ 请用户自行改到 `…\Confucius4_LiveCaption_v2.7\ext\extension`。
