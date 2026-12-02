# ASR-070 执行明细（§105）

时间：2026-12-02 11:40–11:56（token 4a352b48）

## 1. 纠偏与邮件通道
- `CORRECTIONS_ASR.md`：121 706 B / md5 `1fabe70a845a55db4da269ed24e6aa85` / mtime 2026-12-02 11:16:56.996622900 +0800。
- `^## ASR-` 共 39 条；新增仅 ASR-070 [HIGH] 2026-12-02；`last_ack` ASR-069 → ASR-070。
- QQ 邮箱：inbox after 2026-12-02T00:00:00Z 共 2 封（均 NAS T-008，00:35:36Z / 00:43:39Z，发自 alexchen7694@agent.qq.com）；主题/正文搜 `ASR`（after 12-01）0 命中、`ASR-070` 0 命中 ⇒ 无 reviewer 邮件动作项。
- 结论：ASR-070 由纠偏文件下发，非邮件。

## 2. 越权作业真相（会话日志取证）
- 作业 `asr-int4-npu-full` 不是本 ASR 纠偏自动化线程启动的。
- 来源：WorkBuddy 会话 `64511c8f-8111-4995-abf1-84df1e3c044b`，工作区 `c-Users-Trekker-PTL-WorkBuddy-2026-12-01-15-07-03`，cwd `C:\Users\Trekker-PTL\WorkBuddy\2026-12-01-15-07-03\asr_eval`；模型 MiniMax-M3.1-Flash。
- 时间戳 1796180420864（≈2026-12-02 11:00:20 +0800）Bash 调用参数：`python scripts/run_with_machine_lock.py --task "asr-int4-npu-full" -- "/c/Users/Trekker-PTL/qwen3asr_06b/.venv/Scripts/python.exe" -u scripts/infer_int4_ov.py --meta eval_set/meta/all.tsv --audio-root ./eval_set --variant int4 --device NPU --out results/intel-ov-int4-npu.jsonl --env-out results/intel-ov-int4-npu.env.json`。
- 用户在该会话的直接指令链（原文摘录）：
  1. 从开源的 Wenetsppech 数据集抽 200 条（net/meeting 各 100）做 ASR 准确率数据集，对齐 Qwen3 ASR 0.6B 不同平台/量化 WER；
  2. 测试集增加到 500 条 net + 500 条 meeting；
  3. nv 加 8bit 量化、Intel 加 4bit；
  4. 本机已有 openvino 转好的 int4 模型直接重用；
  5. npu 的 int4 能跑吗；
  6. 继续 ×3；
  7. 机器目前在测试其他性能，现在暂停，等机器空闲，你拿到锁再进行测试；
  8. 好，挂上自动化，跑完自动汇报。
- 判定：这是**用户在该会话直接要求的评测**，不是 ASR 待命轮自行开实验。但包装脚本用自写文本锁（带 `wrapper_pid`）且未持有系统级 `MACHINE_LOCK.os`，确属 reviewer 指出的绕过规范锁问题。
- 包装器 `run_with_machine_lock.py`（8 836 B）关键行：L211 追加 `wrapper_pid` 行；L213 `write_lock_exclusive(...)`；L217 `release_lock_if_owner(...)`；L218 `[lock] 已放锁`。

## 3. 处置（第 1 条）
- PID 18604 与父 14804：Get-CimInstance 均 GONE ⇒ 无需 kill。
- 全机 python 进程搜 `infer_int4_ov|run_with_machine_lock`：0 命中。
- 作业自结束记录（会话日志 line 1487，timestamp 1796182601601 ≈ 11:36:41）：`Status: completed`、`Duration: 36m 20s`、`[lock] 子进程退出 rc=0`、`[lock] 已放锁`、`1000/1000 (1.82s/条)`、`用时 1821.2s`。
- IR 编译 323.0 s，`device=NPU variant=int4 enc=ov-encoder-06b-fp16-static.xml`。
- 当前 `shared\MACHINE_LOCK` 首行：`ext 14668 2026-12-02 11:38:24 machine_lock.py exp-stream-asr offline text equivalence (R2T2 1.7B, 150 s)`；字段 `module: ext` / `pid: 14668` / `started: 2026-12-02 11:38:24` / `host: LAPTOP-0GDQGD3I` / `job_pid: 15160` / `timeout_min: 30`。
- `machine_lock.py status`：HELD (live job) age 2 min。
- ⇒ 首行不是 `asr PID 18604`，按 ASR-070「不是你的就不要动」⇒ 未删、未改、未碰系统锁 MACHINE_LOCK.os。

## 4. 产物（第 2 条：保留，不作结论）
目录 `C:\Users\Trekker-PTL\WorkBuddy\2026-12-01-15-07-03\asr_eval\results\`：
| 文件 | 大小 | mtime | 行数 |
|---|---|---|---|
| intel-ov-int4-npu.jsonl | 136 508 B | 2026-12-02 11:36:39 | 1000 |
| intel-ov-int4-npu.env.json | 847 B | 2026-12-02 11:36:40 | — |
| intel-ov-int4-npu.per_utt.tsv | 250 275 B | 2026-12-02 11:36:46 | — |
| intel-ov-int4-npu.score.json | 943 B | 2026-12-02 11:36:46 | — |
另 `comparison.md` 10 364 B / 11:36:49（另一会话的对比汇总，不属本模块）。
全部保留、**不进「当前有效结论」表**、无 WER/RTF 结论。

## 5. 后续纪律（第 3/4 条）
- 计时/推理/测速只用 `C:\Users\Trekker-PTL\AppData\Local\Programs\Python\Python312\python.exe C:\Users\Trekker-PTL\shared\tools\machine_lock.py run --module asr --note 说明 -- 命令`；禁止自写包装脚本写锁文件。
- 回到 ASR-069 待命规则；本模块不申请 INT4 NPU 全量测试，若 reviewer 认为需纳入结论请下纠偏。

## 6. 纪律
- 全程只读；未 kill 进程、未删锁、未取机器锁、未跑推理/计时/WER/分离器、未改交付文件、未动 live_caption/、未改 EXT 源码、未打包、未调 MiniMax。
- 已发 STATUS 邮件（T-MAIL-003）：`msg_--0oQXzRWos7m7diBIiLPZRan3W0rlGYQSFNaK26wdpRmg`（2026-12-02 03:51:33Z），正文留档 `status/asr/_asr105_email_body.txt`。
- 产物：本文件（LF）、`status/asr/STATUS_ASR.md` §105、`status/archive/STATUS_ASR_sec105_upto_20261202.md`。
