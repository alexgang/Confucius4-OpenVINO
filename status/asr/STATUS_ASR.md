last_ack: ASR-070
更新时间: 2026-12-02 11:56
自指大小: 34189 B / 139 行
当前任务: 🔴 **ASR-070 [HIGH] 执行轮**：reviewer 11:15 指出的 asr-int4-npu-full（11:00 起，锁首行 asr PID 18604、带 wrapper_pid、系统级锁未持有）⇒ 本线程 11:40 核实：两 PID 已自然结束（11:36:41 rc=0、1000/1000、1821.2 s、自放锁），当前 MACHINE_LOCK 首行是 ext 14668（EXT 活作业、status=HELD）⇒ 按纠偏「不是你的就不要动」**未删锁**；取证确认作业由**另一用户会话**（2026-12-01-15-07-03）按用户直接指令启动、用自写 run_with_machine_lock.py 包装器，非本模块待命轮自开实验；产物 4 件保留、**不作为结论**。已记牢第 3 条：计时/推理/测速只用 machine_lock.py run 加锁；回到 ASR-069 待命，不申请 INT4 NPU 全量。
阻塞 / 待用户决定: 🟢 **本模块无阻塞**（last_ack=ASR-070）。🟡 **待 reviewer 知悉**：越权作业的包装器脚本与用户指令在另一会话（非本模块），本模块不改它；若要把 INT4 NPU 结果纳入结论请下纠偏。沿用未闭项（不变）：README 四后端表（v1.2.1）；§101.3 旁路失败归因缺口；修前 v0.4.18/5121d99 对照臂；分离人声 16 kHz wav；RTF 0.067 口径；LOCK-001 acquired/released 验收；配音迟到 App/TTS 口径；NPU 前缀截断处置。
已压缩: 原文见 `status/archive/STATUS_ASR_upto_20261030.md`；纠偏归档见 `status/archive/CORRECTIONS_ASR_closed_upto_20261030.md`（全量原文备份 `CORRECTIONS_ASR_full_before_compress_20261030.md`）。 §80 全文归档见 `status/archive/STATUS_ASR_sec80_upto_20261115.md`。

## 最近更新
- 2026-12-02 11:56 **§105（ASR-070 [HIGH] 越权 INT4-NPU 作业已自然结束、非本线程启动；锁非 asr 文本故未删；来源/脚本/产物取证）**：11:40 查 PID 18604/14804 均已 GONE（作业 11:36:41 自行 rc=0、1000/1000、1821.2 s、自放锁），当前 MACHINE_LOCK 首行 ext 14668（EXT 活作业、status=HELD）⇒ 按纠偏「不是你的就不要动」未删锁。取证：由另一用户会话 64511c8f 按用户直接指令启动、自写 run_with_machine_lock.py（带 wrapper_pid、系统锁未持有）；产物 4 件保留不作结论。已记牢只用 machine_lock.py run、回到待命。产物：`notes/asr_s105.md` ＋ `status/archive/STATUS_ASR_sec105_upto_20261202.md`。
- 2026-11-27 15:05 **§104（巡检（无新 ASR 纠偏，`last_ack` 仍 ASR-068）＋ EXT v0.4.23 修好 §102 的 06B 错配、七臂 ASR 全部跑通 ＋ README「四种 ASR 后端」表已进最终 zip ＋ LOCK-001/002 已登记落地）**：纠偏通道无新 ASR 编号条目 ⇒ `last_ack` 保持 **ASR-068**；本轮追加的只有跨模块编号 LOCK-001/002（不占 ASR 编号）。🟢🟢 EXT **v0.4.23**（`c955411`）正面修掉 §102.1 根因（`_asr_family()` 按包内实际模型族选）⇒ `e2e_app149/` 七臂复算：`asr_segments`=13/123/95/120/123/123/168、`n_error` 全 0、每段都有转写 ⇒ **撤回 §102.1/§103.2 在 v0.4.23 上的适用性**。🔴 README「四种 ASR 后端」表（RTF 0.70/0.73/0.86/0.75）随最终 zip（5 309 448 161 B）发出仍不符 ⇒ 建议 v1.2.1 改；RTF 是 R2T2 口径、非 §83 计分器 ⇒ 不给 06B 档对外数字。🟢 LOCK-001/002：`machine_lock.py` 9 397 B（v2 双格式）、ASR 侧 `asr_lock_common.py` 改 6 处；自证 29/29（上一会话）／本会话复跑 28/29（App 持活锁，fail-closed 预期）。🟢 本会话复核：EXT 已到 v0.4.24（`e092343`）、`machine_lock.py status`=HELD（App APP-154 持锁）。产物：`notes/asr_s104.md` ＋ `status/archive/STATUS_ASR_sec103_upto_20261127.md`。**纪律**：只读复算＋锁代码单测、未取 MACHINE_LOCK、未改交付文件、未动 `live_caption/`、未改 EXT 源码、未打包、未调 MiniMax。**未提交**。
- 2026-11-26 14:55 **§102（巡检（无新 ASR 纠偏，`last_ack` 仍 ASR-068）＋ 🔴🔴 新发现 1：MiniMVP v1.2 候选包插件侧（EXT）ASR 引擎 100% 加载失败（123/123 段全错）＋ 🔴 新发现 2：README「四种 ASR 后端」表与包内实际引擎集不符）**：纠偏通道无新 ASR 条目 ⇒ `last_ack` 保持 **ASR-068**（`CORRECTIONS_ASR.md` 109 822 B／md5 `3d25680748cf7934fe172f3bb372ec1a`／mtime 11-23 16:55:15，与 §96–§101 逐字相同；最大编号 ASR-068；搜 `ASR-069` 0 命中）；邮件 after 11-24T12:00:00Z 共 **3 封全部非 ASR 编号**（T-008／H-030／APP-140）⇒ 无 ASR 动作项。🔴🔴 **新发现 1**：`shared/bgkeep/e2e_app146/` 四臂（14:01–14:49，App 产出、本模块只读复算）**ASR 段 123/123 全部失败**（`bridge.log` 原文 `SegmentEncoderOVBackend 构造失败 … Could not open the file: …/models/encoder-int8/openvino_encoder_model.xml`）；`stats_full` 原始字段 `asr_segments`=**0**、`pipeline.n_error`=**123**＝`n_submitted`、每段 `ASR='—'`、`spk_reason_hist`={none:123}、`clone_reasons`={} ⇒ **三轮 ASR 侧数字全部无效**；根因 = EXT `ext/bridge/engine_runtime.py` L85–86 **写死** `encoder-int8`／`decoder-gpu-int8`（**只支持 R2T2 1.7B**）而 MiniMVP 包只带 **06B**（`ext/` 搜 `06b` 0 命中；`models/` 无 `encoder-int8`）⇒ **固有错配、非 EXT 新回归**（完整版 v2.6 同臂正常）；🟢 **两版 MiniMVP README 都已明写「插件侧 ASR 不可用」**（含已发客户的 `v1.1.1.zip`，zip 内实测 `models/encoder-int8/…xml` ABSENT）⇒ **不是悄悄坏了**，但 ⇒ **APP-147 自查条件 1「没有模块起不来」按字面已不满足**，建议打 zip 前补「ASR 引擎可用」的臂。🔴 **新发现 2**：v1.2 候选 `README_zh.md` L140–158 仍保留**完整版 v2.x 的「四种 ASR 后端」表**（INT4 两档、RTF 0.70/0.73/0.86/0.75、「61 分钟整体 RTF 0.77」）⇒ **与包内实际不符**（只有 06B `gpu_int8`/`npu_int8` stateful 两档；`asr06b_*_int4` 0 命中；`models/` 无 `*int4*`）且那四个 RTF 是 **R2T2 口径**、与本模块 §83／ASR-060～061 **不是同一计分器** ⇒ **本模块不给 06B 档对外数字**。🟢 **EXT 已到 v0.4.22**（HEAD **`e901cad`**）⇒ 撤回 §101「HEAD 仍 `b2a4978`」；🔴 **§101.3 归因缺口仍在**（v0.4.22 的 `speaker_bypass.py`／`_spk_reason_hist()` 逐字未改）。产物：`notes/asr_s102.md` ＋ `status/archive/STATUS_ASR_sec102_upto_20261126.md`。**待 App/reviewer**：EXT ASR 错配对发版流程的影响 ＋ README 表改法。**纪律**：全为只读复算、未取 MACHINE_LOCK（锁由 App 持有）、未改交付文件、未动 `live_caption/`、未改 EXT 源码、未打包。**未提交**。
- 2026-11-24 19:05 **§101（巡检（无新 ASR 纠偏）＋ EXT v0.4.21 已提交 `b2a4978` ＋ e2e_v26_r2 三臂复算（旁路全开）＋ 撤回 §100「`spk_reason_hist` 零缺口」）：纠偏通道无新 ASR 条目 ⇒ `last_ack` 保持 **ASR-068**；邮件新增 **5 封全部非 ASR 编号** ⇒ 无 ASR 动作项。🟢 **EXT v0.4.21 已提交**（HEAD `b2a4978`）⇒ §100「未提交」句**已过时、撤回**。🟢 **新三臂 `shared/bgkeep/e2e_v26_r2`**（只读复算）：三臂旁路**全 true** ⇒ **§100 遗留「开旁路臂」已闭**；`bg_clone_from_vocals` 只在 clone 臂=**167**；丢块计数全 0；段数 94/89/111；🔴 `dub_late_vs_play_s.max`=115.42/139.22/**182.62** s ⇒ 配音仍严重迟到（App/TTS 口径）。🔴🔴 **撤回 §100.1「零缺口 / 100% 覆盖」**：r2 直方图合计=**119/118/159** 而 `asr_segments`=**94/89/111**；机理 = 段级表两个写入点 ＋ **旁路失败原因结构上进不了该表**；🔴 clone 臂 **24 段「为什么没标签」被丢掉**、`label`=156 > `n_label`=139；🟡 §100 的 89=89 **是巧合**（那个臂旁路关着）⇒ **§97/§98 原始诉求仍开口**。🟡 r2 clone 臂 `clone_reasons` **12 键**：APP-131 三字段 = `tts_nearest_voice`=**1**、`gender_switch`/`gender_selfref` **键不存在**。产物：`notes/asr_s101.md` ＋ `status/archive/STATUS_ASR_sec101_upto_20261124.md`。**待 reviewer**：旁路失败原因归因缺口（新）＋ 修前对照臂；**待 App/reviewer**：分离人声 16 kHz wav；**待 reviewer 拍板**：对外 NPU 报告「RTF 0.067 / WER 0」口径。**纪律**：全为只读复算、未取 MACHINE_LOCK、未改交付文件、未动 `live_caption/`、未改 EXT 源码、未打包。**未提交**。
- 2026-11-24 13:50 **§100（巡检（无新 ASR 纠偏）＋ ASR-099 归因缺口已闭（reviewer 落地 v0.4.21 导出）＋ e2e_v26 三臂独立复算）：纠偏通道无新 ASR 条目 ⇒ `last_ack` 保持 **ASR-068**；邮件通道 after 02:47:13Z **0 封**（最新 APP-131 已在 §99 处理）⇒ 本轮无 reviewer ASR 动作项。🟢 **§97/§98/§99 归因缺口已闭**：reviewer 在 v0.4.21 落地 `clone_reasons` / `spk_reason_hist` / `n_gender_splits`（`shared/bgkeep/v0421_stage/ext/bridge.py` **290 855 B** / 11:48:43，注释直书「ASR-099」）＋ `EXT_BG_DUMP_VOCALS`；独立复算 `shared/bgkeep/gender_ab2/v0421/bgkeep_e2e.json`（**26 543 B** / 13:45:39）：`stats_full` 顶层 **42 → 45** key，`clone_reasons` **18 键全在**，APP-131 要的 `tts_nearest_voice`=**9** / `gender_switch`=**3** / `gender_selfref`=**1**（v0420 臂**字段不存在**），`spk_reason_hist` 合计 **89** = `asr_segments` **89** ⇒ 零缺口。🟡 **v0.4.21 未提交**（HEAD 仍 `4740b06`、工作区干净）⇒ 本模块只读。🟡 **e2e_v26 三臂复算**（`shared/bgkeep/e2e_v26/*/bgkeep_e2e.json`，600 s，EXT v0.4.20）：三臂 `spk_bypass.enabled` 全 true、`n_dropped`=0、`spk_queue_drop`=0；`bg_clone_from_vocals` 只在 clone 臂 = **163**；🔴 `dub_late_vs_play_s.max` 三臂 = 149.92 / 230.82 / **235.0** s ⇒ 配音严重迟到（属 App/TTS 排队时延口径，本模块只记录不归因）。产物：`status/asr/notes/asr_s100.md` ＋ `status/archive/STATUS_ASR_sec100_upto_20261124.md`。**待 reviewer**：v0.4.21 提交 ＋ 开旁路臂 ＋ 修前对照臂；**待 App/reviewer**：分离人声 16 kHz wav（`EXT_BG_DUMP_VOCALS` 已实现但本轮 0 产出）。**纪律**：本轮全为只读复算、未取 MACHINE_LOCK（锁由 reviewer 持有）、未改交付文件、未动 `live_caption/`、未改 EXT 源码、未打包。**未提交**。
- 2026-11-24 11:45 **§99（巡检（无新 ASR 纠偏）＋ EXT v0.4.20 只读复核 ＋ 新发现「克隆计数未进 stats_full」）：纠偏通道无新 ASR 条目 ⇒ `last_ack` 保持 **ASR-068**；邮件通道新增 3 封（APP-129/130/131）**均为 App 编号**，不进本模块 `last_ack`、无 ASR 动作项。**EXT 已推进到 v0.4.20**：HEAD = **`4740b06`**（10:34:48），另有未提交的 v0.4.21 草稿（非本模块产物 ⇒ 只读）。🔴 **§97/§98 的开口项仍开口**：v0.4.20 `ext/bridge.py` L2514 `spk_reason` 仍只进段级表 ⇒ 未进 `stats_full`。🔴 **新发现同型缺口（影响 APP-131 验收）**：`ext/clone_voice.py` 的 `_reasons`（`tts_nearest_voice`/`gender_switch`/`gender_selfref` 等）**只写日志、不进 `stats_full`** ⇒ **APP-131 第 2 项要的三个字段当前取不到数（字段不存在，不是值为 0）** ⇒ 建议 reviewer 两者合并改。🟢 **佐证**：`gender_ab/v0420/bgkeep_e2e.json` 的 `stats_full` 顶层 **38** key，无 `spk_reason`、无 clone/gender 字段；`gender_ab/v0420/bridge.log`「性别守门」**4** 行（v0.4.19 对照臂 **0** 行 ⇒ v0.4.20 新增），但「[spk] 标签来源统计」**0** 行 ⇒ **日志口径本身也不可靠**。🟡 **克隆模式 e2e 两臂复算**（v0.4.19 vs v0.4.20）：87/87 段、`dub_dropped`=0、`sep_rtf_p50` 0.267→0.258、`bg_clone_from_vocals` 78→83、两臂 `speaker.n_speakers`=0、两臂 `spk_bypass.enabled`=false。🟡 **新澄清**：克隆模式的标签来自 `clone_voice` 的 `SpeakerVoiceTable`、**不是 `bridge.tracker`** ⇒ `speaker.n_speakers` **不能**当「旁路有没有标签」的判据（旁路仍看 `spk_bypass.n_label`）。🟡 **其它开口项无变化**：仍缺 v0.4.18 对照臂（`shared/bgkeep/` 无该臂产物）；`shared/bgkeep/vocals/` **仍不存在**（`ov_demucs.py` 只落 bg、不落人声）。🔴 **纪律**：未跑推理/计时/WER/分离器（`shared/MACHINE_LOCK` 被 App 模块持有 ⇒ 本轮不取锁）、未改 4 个 ASR 交付文件、未改 `live_caption/`、未改 EXT 源码（只读）、未改纠偏文件内容、未打包。**产物** `status/asr/notes/asr_s99.md` ＋ `status/asr/STATUS_ASR.md` §99 ＋ `status/archive/STATUS_ASR_sec98_upto_20261124.md`（§98 全文逐字归档）
- 2026-11-23 22:20 **§98（巡检 ＋ reviewer 对 §97「clone_s2 零标签」裁定的独立复核）**：纠偏通道无新 ASR 条目 ⇒ `last_ack` 保持 **ASR-068**；🟡 裁定「判为正常不用处理」方向站得住，🔴 **但其所引 3 s 登记门槛机制与 `ext/speaker.py` 不符**（`n_speakers`=0 的真因是「一条标签都没到」），🔴 `reason` 归因缺口仍开口。**全文已归档** ⇒ `status/archive/STATUS_ASR_sec98_upto_20261124.md` ＋ `status/asr/notes/asr_s98.md`

## 当前有效结论

> 🔴 **每个数字都注明来源产物**；被推翻的旧结论**不在此表**（见归档）。

### 交付配置

| 项 | 结论 | 来源 |
|---|---|---|
| ASR 主模型 | R2T2（Qwen3-ASR-Flash-Realtime 路线），**默认 GPU.0** | ASR-018 用户决定 |
| 语音输出模型 | TTS 走 NPU（**不属本模块**） | ASR-018 |
| 线程 | **限线程是交付默认**：`OMP/MKL/OPENBLAS/NUMEXPR/VECLIB_MAXIMUM_THREADS=1`，**必须在 import numpy/torch 之前** | `asr073_thread_limit_delivery_default.json`（AST 级守卫 + 6/6 反证）；单一事实来源 `scripts/asr_thread_defaults.py` |
| 说话人编码器 | **wespeaker resnet34 OV IR，FP16 交付**（ASR-025 已关闭） | `asr067_fp16_vs_fp32_cluster.json` |
| 说话人聚类阈值 | `thr = 0.35` | ASR-013 ③ |
| 切段 | 规则1（段长 ≥MIN_SEG 且近 3 s 内有 ≥300 ms 静音）+ 规则2（静音超时 0.8 s 优先）+ 空段守卫 | C-108 / C-109（MIN_SEG = 6 s） |
| 强制断句 | **已停用**（pyannote 只做说话人识别，不产生断点） | ASR-021 用户决定 |
| TTS 音色策略 | 方案 A：**TTS 不等说话人标签** | ASR-024 用户决定 |

### 关键数字

| 指标 | 值 | 来源产物 / 字段 |
|---|---|---|
| CPU 占用（不限线程 / 限线程） | 7.8074 核 / **0.9981 核** | `asr049_cpu_attribution_rerun_{base,ovthreads}.json` → `avg_cores` |
| RTF（不限线程 / 限线程） | 0.6444 / **0.5302** | 同上 → `rtf`（🔴 单次测量 ⇒ 只能写「**不变或略好**」，不得写提速 18%） |
| 定稿段数（两臂） | 45 / 45 | 同上 → `n_segs` |
| 锁自检次数（两臂） | 88 / 73 | 同上 → `lock_probe.lock_probe_checks`（stolen 均 0） |
| 说话人聚类：FP16 vs FP32 不一致段数 | **0 / 196**（diff_rate 0.0） | `asr067_fp16_vs_fp32_cluster.json` → `arm_consistency.n_diff_segments` |
| 说话人：段级纯度 vs 伪真值 | 0.9147（n=183 段） | 同上 → `per_arm_vs_pseudo_truth.A_fp16.purity_and_fragmentation.segment_purity_vs_pseudo_truth` |
| 说话人：换人点 F1（±0.5 s / ±3.2 s） | 0.2025 / 0.6582 | 同上 → `per_arm_vs_pseudo_truth.A_fp16.switch_points_vs_pseudo_truth.tol_0p5s.f1` / `per_arm_vs_pseudo_truth.A_fp16.switch_points_vs_pseudo_truth.tol_3p2s.f1` |
| 说话人：识别人数 | 5（伪真值 6 人） | `asr055_spk_qa_reference_eval.json` → `asr_side_report.n_speakers` / `ref_meta.n_speakers` |
| 嵌入 RTF 增量（改法① 落地前 / 后） | 0.0494 / **0.0315** | `asr081_range_hi_coverage.json` → `arms.embed_dynamic.rtf_increment_vs_asr_only` / `arms.embed_range_2048.rtf_increment_vs_asr_only` |
| 嵌入墙钟（落地前 / 后） | 5.921 s / **0.551 s** | 同上 → `arms.embed_dynamic.embed_wall_s` / `arms.embed_range_2048.embed_wall_s` |
| 嵌入向量一致性（落地后 vs 动态） | 43 段逐段，cos 最小 1.0、rel 最大 0.0 | 同上 → `consistency_vs_dynamic.embed_range_2048.n` / `.cos_min` / `per_segment[].rel_max_abs_diff` |
| 生产段帧数上界 | 1998 帧（= MAX_SEG_SEC 20.0 s）；落地取 EMBED_RANGE_HI **2048** | 同上 → `offline_segment_length.prod_frame_upper_bound` / `.app_MAX_SEG_SEC` / `.landed_EMBED_RANGE_HI` |
| FP16 嵌入保真（余弦 / rel） | 0.999998775537715 / 0.001432037985732332（**不过** 1e-3 门槛） | `asr060_wespeaker_precision_attrib.json` → `experiments.ov_fp16_vs_torch_fp32.cos` / `.rel_max_abs_diff` |
| FP32 对照 rel | 1.1163879303042469e-06（**过**门槛）⇒ 归因 = FP16 格式固有精度，非 IR 缺陷 | 同上 → `experiments.ov_fp32_vs_torch_fp32.rel_max_abs_diff` |
| `SpeakerTracker` 接口自检 | 19/19 全过 | `asr054_speaker_tracker_selftest.json` → `n_pass`/`n_checks` |
| 交付集合闸门（3 文件） | 关键字 0、运行时链越界 0、隔离自洽 True、反证 4/4 | `asr079_delivery_set_gate.json` |
| NOTICE 关键字闸门 | 命中 0、反证 4/4 | `asr085_notice_keyword_gate.json` |
| 说话人旁路窗口 10 s vs 5 s：召回（10 s / 5 s） | 10/12 / **10/12** | `asr105_spk_window_5s_vs_10s.json` → `arms[].evaluation.analysis_raw.n_hit`（`n_ref_switches` = 12） |
| 说话人旁路窗口 10 s vs 5 s：误报（10 s / 5 s） | **0 / 0** | 同上 → `arms[].evaluation.analysis_raw.n_false_positive` |
| 标签到达延迟 P50（10 s / 5 s） | 10.0003 s / **5.0002 s** | 同上 → `arms[].evaluation.label_lag.all_pending.p50_s` |
| 标签到达延迟 P95（10 s / 5 s） | 10.0013 s / **5.0008 s** | 同上 → `arms[].evaluation.label_lag.all_pending.p95_s` |
| 每窗口耗时：旁路分段 P50（10 s / 5 s，GPU.0） | 0.04159 s / **0.021128 s** | `asr105_window_bench.json` → `seg_bench[].infer_p50_s` |
| 每窗口耗时：旁路分段 P50（10 s / 5 s，CPU 对照） | 0.054432 s / **0.027677 s** | 同上 |
| 旁路分段 RTF（10 s / 5 s，GPU.0） | 0.004159 / **0.004226** | `asr105_window_bench.json` → `summary[].rtf_seg`（窗口数翻倍 ⇒ RTF 略升）|
| 旁路+嵌入 RTF（10 s / 5 s，GPU.0） | 0.004807 / **0.005521** | 同上 → `summary[].rtf_total` |
| 300 s 总成本（10 s / 5 s，GPU.0） | 1.248 s / **1.268 s** | 同上 → `summary[].projected_300s_cost_s`（基本持平）|
| stateful vs mask2（**同脚本同口径**，10 分钟）RTF：GPU.0 / NPU | **0.2479 / 0.3998**（1.6×）与 **0.384 / 0.5696**（1.5×） | `asr138_10min_{stateful,stateless}_{GPU0,NPU}/summary.json` → `rtf`（🔴 **不再用 10-25 旧 runner 的 0.6827/1.0684** ⇒ §79④ 已撤回）|
| stateful vs mask2 每 token 解码 p50：GPU.0 / NPU | **14.5565 / 56.7728 ms**（3.9×）与 **18.7421 / 91.6198 ms**（4.9×） | 同上 → `probe.decode_ms_p50` |
| stateful vs mask2 出字延迟 p50：GPU.0 / NPU | **0.0928 / 0.0949 s**（持平）与 **0.1518 / 0.1296 s**（NPU 反而慢 17%） | 同上 → `first_tok_latency_p50` |
| mask2 18 s 端到端（GPU.0 / NPU） | **3.7929 s / rtf 0.2107** 与 **4.6038 s / rtf 0.2558** | `asr147_bench_mask2_{GPU0,NPU}.json` → `B3_e2e_18s.wall_s` / `.rtf`（**带 `lock_record`**、`timing_valid=true`）|
| mask2 300 s 流式（GPU.0 / NPU） | **rtf 0.5397 / 46 段 / 829 词** 与 **rtf 0.5259 / 46 段 / 831 词** | 同上 → `B4_stream_300s.rtf` / `.n_segs` / `.total_words` |
| stateful vs mask2 **同 runner 300 s / 18 s 并排**（GPU.0 / NPU） | **300 s RTF** GPU **0.2627 / 0.5397**（**0.49×**）、NPU **0.3496 / 0.5259**（**0.66×**）；**18 s wall** GPU **1.4541 / 3.7929 s**（**0.38×**）、NPU **1.706 / 4.6038 s**（**0.37×**）；**每 token p50** GPU **16.4051 / 81.0881 ms**（**0.2×**）、NPU **17.7664 / 89.6434 ms**（**0.2×**）；**300 s 出字 p50** GPU **0.0951 / 0.1317 s**、NPU **0.1451 / 0.1264 s**（**NPU stateful 慢 15%**）🔴 **GPU 提速只能写区间：RTF 口径约 1.6–2.1×**（10 分钟跑 **1.6×**、300 s 跑 **2.1×**）—— mask2 GPU 每 token p50 在 10 分钟跑是 **56.7728 ms**、300 s 跑是 **81.0881 ms**，**相差 43%**，两次各只跑 1 遍 ⇒ **不报单点、不要求补跑**；🔴 **NPU 首字归因（stateful vs mask2 同在 NPU）**：mask2 首 token 是**一次 512 静态前向**、B1 p50 **89.6434 ms**，stateful prefill p50 **94.7818 ms** ⇒ **量级相同** ⇒ 持平或略慢**预期内** | `asr135_bench_{GPU0,NPU}.json` → `B1_per_token.decode_ms_p50` / `B3_e2e_18s.wall_s` / `B4_stream_300s.rtf` / `B4_stream_300s.first_tok_latency_p50` ＋ `asr147_bench_mask2_{GPU0,NPU}.json`（**同字段**）＋ `asr138_10min_stateless_GPU0/summary.json` → `rtf` / `probe.decode_ms_p50` |
| NPU prefill p50（stateful） | **94.7818 ms**（GPU.0 60.2073 ms ⇒ 慢 **34.5745 ms**（差值，由两字段相减）） | `asr135_bench_{NPU,GPU0}.json` → `B2_prefill.prefill_ms_p50`（⇒ NPU 出字延迟变差的主因）|
| **按段配对 WER**（stateful NPU vs mask2 GPU0） | **Δ +0.2251 pp，CI [-0.2906, 0.776]，`significant_worse=false`** | `asr146_wer_seg_paired.json` → `comparisons[2].delta_pp` / `.ci95` / `.significant_worse`（`mode`=`segment_paired`，`n_blocks`=93，`scorer`=`reviewer_minimax_global`）|
| 按段配对 WER：stateful GPU0 vs mask2 GPU0 | **Δ -0.0563 pp，CI [-0.5775, 0.4638]，不显著** | 同上 → `comparisons[0]` |
| B 机套件 `b_kit_stateful` | **65 文件（磁盘实际）/ 63 进哈希 / 2348478744 B**（assets 356067863/11、models 1884374957/6、ref_A 15391/8、scripts 121679/12、wheels 107868519/23）⇒ **文件数 == MANIFEST `n_files`**；`--check` **0 处不符** | `b_kit_stateful/MANIFEST.json` → `n_files` / `n_hashed_files` / `total_bytes` / `dir_sizes`；`SHA256SUMS.txt` 同源；`bk_sha256.py --check` |
| B 机套件 A 机自测（`--mel torch`） | **46/46 段文本逐位同、词数 831=831、词级差 0、RTF 差 6.43% ⇒ 7/7 PASS** | `b_kit_stateful/results/bk_cmp_selftest_torchmel.json` → `txt_same` / `total_words_new` / `word_diff_count` / `rtf_rel_diff` / `verdict` |
| B 机套件 A 机自测（`--mel fft`，免 torch） | **43/46 段同、词数 831=831、词级差 6 词（0.72%）、RTF 差 8.22%** | `b_kit_stateful/results/bk_cmp_selftest_numpymel.json` |
| mel 数值差归因 | 填充/窗/帧化**逐位同**；谱差 **1.3487e-06**（相对 8.04e-08）⇒ 差异**双来源**：FFT 实现（**不可消除**）＋ dtype/log10（**可消除**）；`--mel torch` 与 transformers **逐位同（maxdiff 0.0）** | `b_kit_stateful/results/bk_mel_bench.json` → `cases[].pad_bitwise_same` / `.window_bitwise_same` / `.frames_bitwise_same` / `.spec_diff_numpy_vs_torch` / `.torch_mode_all_bitwise_same` |
| 扫描产物 | **131** 个 JSON | `asr096_legacy_consistency_gate.json` → `n_json_scanned`（**动态量**，随产物增加而变 ⇒ 数值每次从产物读） |

### 已撤回的旧结论（**不作为结论**，仅备查）

- 🔴 **§88④/⑤ 的「App 侧接入在 NPU 上逐字节复现参照」「对 GPU.0 零回归」已撤回** ⇒ **APP-121 §2 复核成立**：`_app120_asr_3mat.py` 用的是 **ASR 模块**的 `bk_run.run_stream` ＋ `asr065_backend.Asr065Runner`，**没经过 App 的 `ASR06BStatefulBackend`** ⇒ 只能证明「包里的模型文件与 ASR 模块用同一份」。🔴 **补充**：即便改用 App 代码，**交付版**（`dfb225e` 引入的「`allowed_prefix` 减 `reserve`」）在 NPU 档会把前缀**多砍 32–64 token**⇒ 口径本就与 ASR 参照不同 ⇒ **大概率仍不会逐字节相同**。🟡 **§88「GPU.0 与 ASR 模块 11-19 基准逐字节相同」本身仍成立**（ASR 模块**内部**前后自比）；**撤回**的是把它当作「**App 接入**零回归」的证据。详见 §89。
- 🔴 **§85⑦ 的「4 档全带 ≈ +1.9 GB RSS / +1.19 GB 私有」已撤回** ⇒ §86 fresh 进程实测：**分档相对 base = +1127.61 MB RSS / +1121.70 MB Private**（reviewer 指出：那是 4 个**单档**相加、含 base 里本来就有的 2400 档 ⇒ 真实增量只算 400+800+1600 三档）
- 🔴 **§85 反推的「① 单独（仅降 pml）= −19.76%」已撤回** ⇒ §86 **直接实测**：**−13.72% / −22.34% / −17.94%**（SPE/英/中，配对 bootstrap）⇒ 反推值偏高约 6 pp（分档收益被算进残差）
- §84④ 的「①+② 组合降幅 **−31.6% / −53.2% / −42.2%**」⇒ **已撤回**（base 臂受干扰 ＋ 四臂**按臂顺序**跑、未交错）⇒ **§85 交错重测 18 臂**：both vs base = -20.41% / -27.00% / -26.00%（SPE/英/中）。
- §84④ 的「② 分档单独降幅 **−2.0% / −41.7% / −2.8%**」⇒ **已撤回**（`tier_spe`/`tier_zh` 的 wall **含懒编译**）⇒ **§85（计时前全编译好）**：-5.62% / -9.04% / -6.66%（SPE/英/中）。
- §84⑨ 的「① 与 ② 有正交互（组合优于线性叠加 3.1–6.7%）」⇒ **已撤回**（tier 懒编译伪影把 ② 高估）⇒ **§85 正确口径下二者收益可叠加、无正交互**。
- §84⑥ 的「prefill 耗时与真实长度无关 ⇒ **不是**补齐到 `MAX_PROMPT_LEN`」⇒ **已撤回**（该反驳推理不成立：真实长度 26–285 **不能**否定静态补齐）⇒ **§85 实测按 T//32 分桶的 prefill p50 是平的** ⇒ **NPUW 确实按 `MAX_PROMPT_LEN` 静态补齐后计算**（reviewer 原推断正确）。
- §47 的「TTS speaker encoder 几乎无区分度 / margin 高 22× / 纯度 1.0」⇒ ASR-023 已撤回（比较口径不一致）。
- §42.1/§42.3 的「forced 的词内切点确实更好」⇒ ASR-020 已撤回（差距全来自分母）。
- §40 的「ASR 走 NPU 也占集显 74–82%」⇒ §60 更正为「需重判」（正则丢 LUID）。
- ASR-031 §2 的 `rel_max_abs_diff ≤ 1e-3` 作为 ASR-025 验收门槛 ⇒ reviewer 撤回，改按「**聚类结果一致**」。
- §79② 的「旧 `ov-dec-06b-past-int8` 在 NPUW 下即编过 ⇒ **判断成立**」⇒ **ASR-055 已撤回**（`asr130…json` → `verdict.reviewer_hypothesis_npuw_only` = **`"REFUTED"`**；真条件 = `inputs_embeds`-only 端口形态 ＋ `NPUW_LLM` 缺一不可）。
- §79④ 的「**RTF 降到 mask2 的 0.38×（≈2.6× 加速）、出字延迟降到 0.39×**」⇒ **ASR-055 已撤回**（mask2 基线取自 10-25 旧 runner ⇒ **跨脚本**；同脚本同口径见关键数字表，**NPU 出字延迟反而慢 15%**）。
- §79⑥ 的「stateful NPU 对 mask2 GPU **显著变差 True**」⇒ **ASR-055 已撤回**（配对 bootstrap 只分 5 块 ⇒ 假象；改**按段配对** null 块后 6 组**全部不显著**，`asr146_wer_seg_paired.json`）。

## 未完成纠偏
| 编号 | 一句话 | 状态 |
|---|---|---|
| ASR-042 | VAD 门控 / 降频 / ASR+MT+TTS 并发 TTS RTF | ✅ **① VAD 门控已落盘**（§72.⑧-1；只给数据、不改默认值）；✅ **② 降频/合并窗口已落盘**（§72.⑧-2）；🟡 **③ 第 3 步（ASR+MT+TTS 同跑对比 TTS RTF）**⇒ **需与 TTS 线程协调 + 共用 TTS-044 负载脚本** ⇒ **本模块单方无法完成** |
| ASR-036 | 压缩 STATUS 与 CORRECTIONS（索引表每个编号一行 + ≤40 KB） | 🟡 **压缩本体已完成**（STATUS ≤160 行；CORRECTIONS 25.7 KB ≤ 40 KB）；🔴 **索引表已由 reviewer 补到 ASR-046 ⇒ 只缺 ASR-047/048 共 2 行** ⇒ CORRECTIONS 由 reviewer 维护且不提交 ⇒ **待 reviewer 补齐**（本模块不改不提交） |

> 🟡 **本模块已把可独立完成的部分做完**；ASR-042 第 3 步是**跨模块协作项**，等待 TTS 线程配合。

## 最近章节

> 只保留最近 3 节；更早的章节见 `status/archive/STATUS_ASR_upto_20261030.md`。
> 🔴 **§66–§68 的全文已归档**（`status/archive/STATUS_ASR_upto_20261030.md`）⇒ 正文只留摘要；明细在 `status/asr/notes/asr_s6*.md`（**已提交**）。
> 🔴 **§70 / §71 / §72 已移入归档**（ASR-036「只保留最近 3 节」门禁）⇒ 明细见 `status/asr/notes/asr_s40.md` / `asr_s41.md` / `asr_s72.md`。



- ✅ **§102 巡检（无新 ASR 纠偏）＋ MiniMVP v1.2 候选包插件侧 ASR 引擎 100% 加载失败 ＋ README「四种 ASR 后端」表与包内实际引擎集不符（2026-11-26 14:40–14:55）**：**全文已归档** ⇒ `status/archive/STATUS_ASR_sec103_upto_20261127.md`




- ✅ **§104 巡检（无新 ASR 纠偏，last_ack 仍 ASR-068）＋ EXT v0.4.23 修好 §102 的 06B 错配、七臂全跑通 ＋ README 四后端表已随最终 zip 发出 ＋ LOCK-001/002 登记落地（2026-11-27 11:20–15:05）**：**全文已归档** ⇒ `status/archive/STATUS_ASR_sec105_upto_20261202.md`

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
待命，last_ack=ASR-069，2026-12-01 19:19
待命，last_ack=ASR-069，2026-12-01 20:21
待命，last_ack=ASR-069，2026-12-01 21:22
待命，last_ack=ASR-069，2026-12-01 22:24
待命，last_ack=ASR-069，2026-12-02 10:39
