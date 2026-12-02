# STATUS_ASR §105 归档（§104 全文逐字）

> 归档时间 2026-12-02 11:56；来源 status/asr/STATUS_ASR.md.bak_asr070（§105 写入前的基线，37370 B / 160 行）。
> 格式与 status/archive/STATUS_ASR_sec103_upto_20261127.md 一致（全文逐字，不改一字）。

### §104 巡检（无新 ASR 纠偏，`last_ack` 仍 **ASR-068**）＋ 🟢🟢 **EXT v0.4.23 修好 §102 的 06B 错配、§104 七臂 ASR 全部跑通** ＋ 🔴 **README「四种 ASR 后端」表已随最终 zip 发出** ＋ 🟢 **LOCK-001/002 已登记落地**（2026-11-27 11:20–15:05，跨两会话）
> 🔴 **纠偏/邮件通道均无新 ASR 编号条目** ⇒ `last_ack` 保持 **ASR-068**；本轮追加的只有跨模块编号 LOCK-001/002（不占 ASR 编号、不改 `last_ack`）。
> 🔴 **本会话（token 4012e303）TAKEOVER 上一会话（7c01780b，note「LOCK-001/002 锁代码改造完成，验收 29/29 PASS」，11-27 11:39 后无 beat、live_pids 空 ⇒ 已死）**：上一会话已完成纠偏登记、锁代码改造、§102 归档（sec103，9 696 B），但 §104 写入器有 bug 从未落盘 ⇒ 本会话从断点续做，**未从头重做**，并独立复核了上一会话的数字（均属实）。明细 ⇒ `notes/asr_s104.md`（LF）。
#### §104.1 🟢🟢 EXT v0.4.23 修掉 §102.1 根因 ⇒ `e2e_app149` 七臂 ASR 全部跑通
- 🟢 `live_dub_ext` HEAD = **`c955411`**（11-26 17:24:52，v0.4.23），提交信息直书「ASR works with Qwen3-ASR 0.6B packages」；`ext/bridge/engine_runtime.py` 新增 `_asr_family()`（按包内实际模型族自动选，06B 包走 06B 加载分支）。
- 🟢 `shared/bgkeep/e2e_app149/` 七臂逐臂复算（本会话独立复核，`stats_full` 原始字段）：
| 臂 | `asr_segments` | `n_submitted` | **`n_error`** | `spk_bypass.enabled` |
|---|---|---|---|---|
| smoke/smoke_1 | 13 | 13 | **0** | false |
| bgkeep_off | 123 | 123 | **0** | false |
| bgkeep_on | 95 | 121 | **0** | false |
| bgkeep_on_clone | 120 | 168 | **0** | false |
| r245/bgkeep_off | 123 | 123 | **0** | false |
| r245/bgkeep_on | 123 | 123 | **0** | false |
| r245/bgkeep_on_clone | 168 | 170 | **0** | false |
- 🔴 **撤回 §102.1「ASR 100% 加载失败（123/123 全错）」与 §103.2「11/11 臂全失败」在 v0.4.23 上的适用性**：那些臂全部早于 17:24:52（v0.4.22 及更早）；§104 七臂（18:33 起）是修好后的实测，`bridge.log` 每段都有转写、`fail_hits` 全空。
- 🟡 **ASR 侧 RTF（bridge.log 累计 asr 耗时 ÷ 语音时长）= 0.4377/0.6236/0.6425/0.4888/0.5865/0.6323**（GPU.0）⇒ 🔴 与 §83/ASR-060~061 非同一计分器，**不给对外**。
- 🟢 `clone_reasons` 已进 `stats_full`（§99 缺口在 v0.4.23 已闭，11 键），但 🔴 APP-131 要的 `tts_nearest_voice`/`gender_switch`/`gender_selfref` 三字段仍缺两个 ⇒ §101 挂项未闭。
- 🔴 §101.3 归因缺口仍在（v0.4.24 的 `speaker_bypass.py` L429 失败分支只 `n_no_label += 1`、不写行）；七臂旁路全 false ⇒ 不构成新证据。
- 🔴 配音迟到（只记录不归因）：七臂 `dub_late_vs_play_s.max`=13.99/54.53/108.34/159.12/160.76/224.81/337.90 s（App/TTS 口径）。
#### §104.2 🔴 README「四种 ASR 后端」表已随最终 zip 发出
- 🔴 `Confucius4_LiveCaption_MiniMVP_v1.2/README_zh.md` L141 标题 + L154–157 RTF 表（0.70/0.73/0.86/0.75）+ L314 `--engine`（含 `gpu_int4`/`npu_int4`）**仍未改**；包内实际只有 06B `gpu_int8`/`npu_int8` 两档、无 `*int4*` 资产。
- 🔴 **已随 11-26 22:39 最终 zip（5 309 448 161 B）发出** ⇒ 是已交付物里的问题，建议 v1.2.1 改（LFM-009：由 App 做）。🟢 代码侧安全：`active_asr_engines()` 按实际模型族判定，MiniMVP 只返回 06B 两档、INT4 不会被选中 ⇒ 是文档不符、非运行时错档。
- 🟢 已发客户 `v1.1.1.zip` 另属一种情况（EXT v0.4.18、`06b` 0 命中，「EXT 的 ASR 不可用」仍成立）⇒ 两版口径须分别说明。
#### §104.3 🟢 跨模块纠偏 LOCK-001/002 已登记并落地（ASR 侧）
- 🟢 LOCK-001（11-26 19:59Z，`msg_djwiubx…`）＋ LOCK-002（11-26 22:48Z，`msg_JC9_njlVE…`）⇒ 已按原文追加进 `CORRECTIONS_ASR.md`（索引两行＋全文两节，逐字引用）；**不占 ASR 编号、`last_ack` 不变**。
- 🟢 `shared/tools/machine_lock.py` 9 397 B / mtime 11-27 11:32（v2 双格式：首行＋`module:`/`pid:`/`started:`/`host:`，原子写）⇒ APP 线程已装。
- 🟢 ASR 侧 `qwen3asr_06b/scripts/asr_lock_common.py` 改 6 处：① `parse_lock()` 解析 v1 单格式首行；② 新增 `os_lock_live()`；③ `lock_is_stale()` 活 OS 锁不判陈旧；④ 新增 `inside_machine_lock_run()`、run 内不抢锁；⑤ `release_lock_if_owner()` 不删 machine_lock.py 的锁；⑥ `LockProbe.check()` 不误判外层持锁。
- 🟢 验收：`asr_lock_001_verify.py` ⇒ **29/29 PASS**（上一会话，无锁环境）；原有回归 `asr_lock_verify.py` 19/19 PASS。🟡 **本会话复跑 28/29**：FAIL 项「无活 OS 锁＋pid 已死⇒判陈旧」——因当时 App 持活 OS 锁（APP-154），且该用例未把 `CANON_LOCK` 指向临时目录，命中 LOCK-002「活 OS 锁绝不判陈旧」的 fail-closed 正确行为 ⇒ **非代码回归**（待 App 释放锁后复跑可回 29/29）。全程只在临时目录操作，未触碰真实 `shared/MACHINE_LOCK`。
- 🟡 LOCK-001 的「下一次计时作业日志有 acquired/released 两行」仍待下一轮真计时作业补。
#### §104.4 🟢 本会话独立复核的三处更新
- 🟢 EXT 已到 **v0.4.24**（`e092343`，11-27 12:09:48，APP-154 §1「runaway judged by generated audio length」）⇒ §104.1 的 v0.4.23 结论仍成立（v0.4.24 不改 ASR 加载）。
- 🟢 `machine_lock.py status` = **HELD**（App APP-154 three arms bgkeep_on_clone，pid 9644，14:44:28）⇒ 本会话未取锁、未干扰。
- 🟢 七臂 `stats_full` 核心字段（`asr_segments`/`n_submitted`/`n_error`）本会话逐臂复核，与上一会话载荷逐字一致。
#### §104.5 纪律
- 本会话全程只读复算＋锁代码单测：未跑推理/计时/WER/分离器 ⇒ 不取机器锁（App 持锁中）。未改 4 个 ASR 交付文件、未动 `live_caption/`、未改 EXT 源码（只读）、未改客户包、未打包、未调 MiniMax、未连 B 机、未自行开新实验。
- 上一会话遗留：纠偏登记/锁代码改造/§102 归档已完成；本会话补齐 STATUS §104＋notes＋邮件。
- **已发 STATUS 邮件**（T-MAIL-003）：`msg_p95QTDkVUPwRCGKt1FfM557ewJVeva0dfFsAESGxP2IZRw`（**2026-11-27 07:04:35Z**），正文留档 `_asr104_email_body.txt`。
- 产物：`notes/asr_s104.md`（LF）＋ `STATUS_ASR.md` §104 ＋ `status/archive/STATUS_ASR_sec103_upto_20261127.md`（§102 全文逐字归档）。
