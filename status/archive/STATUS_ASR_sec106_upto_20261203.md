# STATUS_ASR §106 归档（§105 全文逐字）

> 归档时间 2026-12-03 11:05；来源 status/asr/STATUS_ASR.md.bak_asr071（§106 写入前的基线，34281 B / 141 行）。
> 格式与 status/archive/STATUS_ASR_sec103_upto_20261127.md 一致（全文逐字，不改一字）。

### §105 ASR-070 执行：越权 INT4-NPU 全量作业已自然结束（非本线程启动），锁非 asr 文本故未删；来源/脚本/产物取证（2026-12-02 11:40–11:56）
> 🔴 **ASR-070 [HIGH] 已执行**：last_ack 改写为 ASR-070；纠偏文件 `CORRECTIONS_ASR.md` 121 706 B / md5 `1fabe70a845a55db4da269ed24e6aa85` / mtime 2026-12-02 11:16:56 +0800，`^## ASR-` 39 条、最大号 ASR-070；QQ 邮箱 after 12-02T00:00:00Z 收件 2 封均 NAS T-008，主题/正文搜 ASR、ASR-070 各 0 命中 ⇒ 无 reviewer 新邮件动作项。
#### §105.1 第 1 条：停止作业 + 删锁 ⇒ 均无须动作（已自然完成 / 锁不是那份）
- 🔴 **未删任何锁**：本轮 11:40 读 `shared\MACHINE_LOCK` 首行 = `ext 14668 2026-12-02 11:38:24 machine_lock.py exp-stream-asr offline text equivalence (R2T2 1.7B, 150 s)`，字段 `module: ext` / `pid: 14668` / `job_pid: 15160` / `timeout_min: 30` / `host: LAPTOP-0GDQGD3I`；`machine_lock.py status` = **HELD (live job) age 2 min** ⇒ 是 EXT 模块持锁的活作业，**不是** asr PID 18604 那份文本 ⇒ 按 ASR-070 第 1 条「不是你的就不要动」⇒ 未删、未改、未碰系统锁。
- 🟢 **进程已不在**：Get-CimInstance 查 18604 与 14804 均 GONE；全机 python 进程搜 infer_int4_ov / run_with_machine_lock 0 命中 ⇒ 无需 kill。作业其实已于 **11:36:41 自行跑完**：日志原文 `[lock] 子进程退出 rc=0` / `[lock] 已放锁`，用时 36m20s，**1000/1000 条、1821.2 s**，IR 编译 323.0 s（device=NPU、variant=int4、enc=ov-encoder-06b-fp16-static.xml）；进度 50→1000 条、1.59→1.82 s/条。即 reviewer 11:15 看到时仍在跑，本线程 11:40 接手时已结束。
#### §105.2 第 2 条：是谁、哪条指令、哪个脚本、跑了多少、产物在哪
- 🟢 **不是本 ASR 纠偏线程启动**：会话日志取证 = WorkBuddy 会话 `64511c8f-8111-4995-abf1-84df1e3c044b`（工作区 2026-12-01-15-07-03，cwd 下的 asr_eval，模型 MiniMax-M3.1-Flash），11:00:20 的 Bash 调用原文参数含 `asr-int4-npu-full` 与 `infer_int4_ov.py --variant int4 --device NPU`；该会话此前用户直接指令依次为「从开源的 Wenetsppech 数据集抽 200 条…组成 ASR 准确率数据集」「增加到 500 条 net + 500 条 meeting」「nv 加 8bit / Intel 加 4bit」「本机已有 openvino 转好的 int4 模型直接重用」「npu 的 int4 能跑吗」「继续」「机器目前在测试其他性能，现在暂停，等机器空闲，你拿到锁再进行测试」「好，挂上自动化，跑完自动汇报」⇒ **是用户在另一会话直接要求的评测**，非本模块待命轮自行开实验；但其包装脚本在 MACHINE_LOCK 写了 wrapper_pid 字段且系统级 MACHINE_LOCK.os 未持有 ⇒ 确属 reviewer 指出的绕过规范锁（别的模块会误判陈旧接管）。
- 脚本路径（按纠偏要求只写路径、不写命令行参数）：包装器 `C:\Users\Trekker-PTL\WorkBuddy\2026-12-01-15-07-03\asr_eval\scripts\run_with_machine_lock.py`（8 836 B）；推理 `C:\Users\Trekker-PTL\qwen3asr_06b\scripts\infer_int4_ov.py`（11 793 B）。包装器 L211 写 `wrapper_pid` 行、L213 `write_lock_exclusive(...)`、L217 `release_lock_if_owner(...)` ⇒ 自证非 machine_lock.py run 路径。
- 产物 **4 件，全部保留、不作为任何结论使用**（目录 `C:\Users\Trekker-PTL\WorkBuddy\2026-12-01-15-07-03\asr_eval\results\`）：`intel-ov-int4-npu.jsonl` 136 508 B / 1000 行 / mtime 11:36:39；`intel-ov-int4-npu.env.json` 847 B / mtime 11:36:40；`intel-ov-int4-npu.per_utt.tsv` 250 275 B / mtime 11:36:46；`intel-ov-int4-npu.score.json` 943 B / mtime 11:36:46。⇒ 无 WER/RTF 结论、不进「当前有效结论」表。
#### §105.3 第 3 条：以后加锁方式（纪律）
- 🔴 凡计时/推理/测速只用 `C:\Users\Trekker-PTL\AppData\Local\Programs\Python\Python312\python.exe C:\Users\Trekker-PTL\shared\tools\machine_lock.py run --module asr --note 说明 -- 命令`；**禁止**自写包装脚本写锁文件。本轮未计时/未推理 ⇒ 未取 MACHINE_LOCK。
#### §105.4 第 4 条：回到待命 + 是否申请 INT4 NPU 全量
- 🟢 回到 ASR-069 待命规则：无新纠偏就只写一行待命，不自查、不改脚本、不跑测试、不占机器锁、不提交、不发 STATUS 邮件。**本模块不申请** INT4 NPU 全量测试：该评测已由用户在另一会话完成且产物保留，但不作为本模块结论；若 reviewer 认为需纳入结论请下纠偏。
#### §105.5 纪律与产物
- 本轮只读（纠偏/STATUS/邮件/锁/进程/会话日志），未 kill 进程（已自然结束）、未删锁（首行非 asr PID 18604）、未取机器锁、未跑推理/计时/WER/分离器、未改交付文件、未动 live_caption/、未改 EXT 源码、未打包、未调 MiniMax。§104 全文逐字归档 ⇒ `status/archive/STATUS_ASR_sec105_upto_20261202.md`；明细 ⇒ `notes/asr_s105.md`（LF）；ASR-069 待命标记 5 行保留（历史）。
- **已发 STATUS 邮件**（T-MAIL-003）：`msg_--0oQXzRWos7m7diBIiLPZRan3W0rlGYQSFNaK26wdpRmg`（**2026-12-02 03:51:33Z**），正文留档 `_asr105_email_body.txt`。
