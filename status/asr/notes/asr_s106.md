# ASR-071 执行明细（§106）

> 时间：2026-12-03 10:55–11:05（租约 token `f120345a`）
> 写入器：`status/asr/_asr106_write_status.py`
> 明细文件按 LF 换行（`core.autocrlf=true`，STATUS 用 CRLF、notes 用 LF）

## 0. 本轮前置检查

### 0.1 租约（第 0 步，最先执行）
- `python C:\Users\Trekker-PTL\shared\tools\session_lease.py acquire asr` ⇒ **exit 0，TOKEN=`f120345a`**
- 无 BUSY（exit 10）、无 TAKEOVER ⇒ 上一会话已正常释放，本轮从头开始（非断点续做）。
- 中途 beat 1 次：12-03 10:57:32 OK（"已读ASR-071纠偏，核实邮件与锁，准备写STATUS"）。

### 0.2 纠偏文件
- 路径 `C:\Users\Trekker-PTL\confucius4-openvino\status\asr\CORRECTIONS_ASR.md`
- **122 387 B** / md5 `b702b4aeb6f4b9e2e676143b0868e325` / mtime **2026-12-03 08:58:56 +0800**
- 换行：全文 **LF**（crlf 0 / lf 935）—— 本模块只读该文件，不改它。
- `^## ASR-` **40 条**，最大编号 **ASR-071**（上一轮 §105 记录的是 121 706 B / md5 `1fabe70a845a55db4da269ed24e6aa85` / 11-16:56 / 39 条 ⇒ **本轮增量 = 新增 ASR-071 一条**）。
- `last_ack`（写前）= **ASR-070** ⇒ 待执行条目 = **ASR-071**（仅 1 条）。

### 0.3 QQ 邮箱（reviewer 邮件检查）
- 收件箱 after **2026-12-02T00:00:00Z** ⇒ **5 封**：
  1. `msg_W-jdZKOd0KhFxb2X63fSvvPqhb9sUDALF3stcHZHeEgdZg` 2026-12-02T00:43:39Z —— `[NAS][B][TASK][GEN] T-008`（NAS 线程）
  2. `msg_b7zWwDmu58HOh6XTUeSC-iAKcqsMGhxWmqS_3zIw1Y_3FQ` 2026-12-02T00:35:36Z —— `[NAS][B][TASK][GEN] T-008`（NAS 线程）
  3. `msg_5x5Pg57vAlK4UVrR9A7-TzSGG7ejb1Ea9Zyxq0I2nAJ2Lw` 2026-12-03T00:54:34Z —— `[NAS] 回复：NAS 项目完全交接给 Antigravity`（NAS 线程）
  4. `msg_ldml2TaTS7RvryTL7ZQVRuZ62Cgi9Bude4fzGE_9qPMZnQ` 2026-12-03T00:54:30Z —— `[FQ] 回复：FretQuest 完全交接给 Antigravity`（FQ 线程，带附件）
  5. `msg_fz-XmC8YZeSzZWv8u7_54PIHMqFW4PX97Qhzk-h8h4v_Ww` 2026-12-02T03:51:33Z —— `[ASR][STATUS] ASR-070 已执行…`（**本模块 12-02 自发件**，发件人即本模块账号）
- spam 夹：**0 封**。
- ⇒ **无 reviewer 发来的 ASR 邮件动作项**；ASR-071 来自纠偏文件，不是邮件。
- 🔴 工具备注：`mcp__qq-mail__SearchMessages` 的 `limit` 参数在当前 server 端报 schema 类型错（`schema_type: integer field_type: string`）⇒ 本轮改用 `ListMessages` 全量列举完成核对，不影响结论。

## 1. ASR-071 原文（`CORRECTIONS_ASR.md` L929–935）

```
## ASR-071 [NORMAL] 2026-12-03 — 更正 ASR-070：12-02 11:00 那个作业不是本线程启动的，撤回追责；以后遇到别人的作业一律不动

开始时写 last_ack=ASR-071。本条不需要回邮件。

- reviewer 已查明：12-02 11:00 起跑的 asr-int4-npu-full（PID 18604）是用户在另一个 WorkBuddy 会话（asr_eval）里启动的，不是本 ASR 线程。ASR-070 里「你违规自启」的认定撤回。你 §105 的处理（作业已自然结束、锁不是你的就没删、没 kill）是对的。
- 以后遇到任何不是本线程启动的进程或锁，一律不结束、不删除，只在 STATUS 里记录。
- 继续按 ASR-069 待命。
```

### 1.1 逐条拆解
| 条 | 要求 | 本轮动作 | 状态 |
|---|---|---|---|
| 0 | 开始时写 `last_ack=ASR-071` | STATUS 首行改写为 `last_ack: ASR-071` | ✅ |
| 1 | 撤回 ASR-070 的「你违规自启」追责认定 | 在 §106.1 明写**撤回**；不删 §105 原文（不回头改旧章节），改在归档指针上标注原标题含「越权」定性已被 §106.1 撤回 | ✅ |
| 2 | 确认 §105 的处理是对的 | §106.1 记 reviewer 原话「作业已自然结束、锁不是你的就没删、没 kill 是对的」 | ✅ |
| 3 | 🔴 新纪律：不是本线程启动的进程或锁，一律**不结束、不删除**，只在 STATUS 记录 | §106.2 写入纪律；§106.3 本轮实测执行（锁属 companion 模块 ⇒ 未动） | ✅ |
| 4 | 本条不需要回邮件 | **未发** STATUS 邮件 | ✅ |
| 5 | 继续按 ASR-069 待命 | §106.4 记回到待命；末尾追加一行待命标记 | ✅ |

## 2. §106.3 本轮实测：机器锁首行不是本线程

- 读 `C:\Users\Trekker-PTL\shared\MACHINE_LOCK`（213 B，mtime 2026-12-03 10:55）首行原文：
  `companion 17188 2026-12-03 10:55:10 machine_lock.py COMP-002 task03a desktop-trial verification`
- 字段：`module: companion` / `pid: 17188` / `started: 2026-12-03 10:55:10` / `host: LAPTOP-0GDQGD3I` / `job_pid: 1184` / `timeout_min: 25`
- `machine_lock.py status` ⇒ **HELD (live job) age 3 min**
- ⇒ 属**其它模块（companion）的活作业**，**不是**本线程 ⇒ 按 ASR-071 新纪律：**未删、未改、未结束，只记录**。
- 对照 §105（12-02 11:40）：那次首行是 `ext 14668 …`（EXT 模块活作业）⇒ 同样归属"不是你的就不要动"；本轮是同一原则的第 2 次适用。

## 3. STATUS 写入（§106）

### 3.1 写入器与备份
- 写入器 `status/asr/_asr106_write_status.py`（新文件，LF）。
- 备份 `status/asr/STATUS_ASR.md.bak_asr071`（写入前基线，**34 281 B / 141 行**）。
- 归档 `status/archive/STATUS_ASR_sec106_upto_20261203.md` = **5 475 B**（§105 正文逐字，16 行，LF）。

### 3.2 结构变更
- 首 4 行：last_ack ⇒ **ASR-071**；更新时间 ⇒ 2026-12-03 11:05；自指大小迭代到不动点；当前任务 / 阻塞行改写。
- 「## 最近更新」：**新行插在最上**（§106），现有 8 条（≤15 行门禁内）。
- 「## 最近章节」：新增 §105 归档指针（§102 指针移除 ⇒ 保持"只保留最近 3 节"）；追加 §106 全文。
- 待命标记：按 ≤160 行门禁裁剪，保留最近 3 条历史（12-02 10:39 / 12:55 / 13:56）＋ 新增 1 条 `待命，last_ack=ASR-071，2026-12-03 11:05`。

### 3.3 门禁结果
- 写后 `STATUS_ASR.md` = **32 778 B / 137 行**（md5 见提交记录）⇒ ≤40 000 B（ASR-036）✅、≤160 行（ASR-038）✅
- 自指大小行与实际一致（`自指大小: 32778 B / 137 行`）✅
- 换行全 CRLF（crlf 137 / lf 137）、末尾 CRLF ✅

## 4. 本轮纪律（未做的事）

- 未 kill 进程、未删锁、未取机器锁（本轮纯只读 + STATUS 写入）。
- 未跑推理 / 计时 / WER / 分离器 ⇒ 未申请 INT4 NPU 全量（ASR-069 待命轮不自行开实验；ASR-070 第 4 条的"申请理由"未触发）。
- 未改 4 个 ASR 交付文件（`asr06b_stateful_backend.py` 等由 App 线程改）、未动 `live_caption/`、未改 EXT 源码、**未打包**。
- 未调 MiniMax（目标机不自己调）。
- **未发 STATUS 邮件**（ASR-071 明写"本条不需要回邮件"）。

## 5. 提交
- 只提交本模块文件（`status/asr/` ＋ 本模块归档）；**不动** `live_caption/`、`status/app/`、`status/mt/`、`status/tts/`、其它模块文件。
- 提交内容清单见本轮 git commit（`status/asr/STATUS_ASR.md`、`status/asr/CORRECTIONS_ASR.md`、`status/asr/notes/asr_s106.md`、`status/asr/_asr106_write_status.py`、`status/archive/STATUS_ASR_sec106_upto_20261203.md`）。
- ⚠️ 工作区里另有 App 模块的未提交改动（`status/app/CORRECTIONS_APP.md`、`results/app/…`、`live_caption/_app*.py` 等）⇒ **不属于本模块，一律不碰、不提交**。
