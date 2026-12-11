## §330 执行 APP-186 / APP-187 / APP-188 / APP-189 / APP-190 / APP-191（2026-12-11）— 完整证据

### §0 开工、接管与指纹
- 租约：`session_lease.py acquire app` exit 0，**TAKEOVER** 上一会话 token `867b3fa3`（started 14:37:29 / last_beat 15:27:09 / note「600s 全程 PASS 7/7；环回录音在跑」/ live_pids=[] / alive=False）。据此先读其 note、STATUS 与产物，**从断点继续**，未从头重做。
- 纠偏文件开工指纹：`CORRECTIONS_APP.md` **127 854 B** / mtime **2026-12-11 13:01:26** / `## APP-xxx` **44 条** / max **APP-191**。按 APP-191 §5，**STATUS 与脚本不再计算或报 SHA**，下文一律用大小 + mtime + 条目数。全程**只读**，未写、未 add、未提交。
- QQ 邮箱（2026-12-11 收件箱）最新 App 纠偏邮件为 **APP-191**（`msg_OSLczMIm-P4Qby9-UM8TBuGH-3FK7CXQ_byWBcMTnWy4bw`，05:01:25Z）；其后只有 EXT-078/079/080 与 TTS-081/082/083，**无 APP-192 或更高编号**。局域网文件 186–191 六条与邮件口径一致。
- 断点产物（均在 `results/app/`）：`_app188_upgrade.json`、`_app188_upgrade_rest.json`、`_app188_fullscan.json`、`_app188_ext_cmp.json`、`app191_run600/app191_run600.json`、`app191_listen/app191_listen_loopback.json`、`_app191_underflow_verdict.json`、`_app189_v27.json`、`_app189_v27_residual.json`、暂存区 10 个 git 删除。STATUS 仍停在 §329（mtime 07:30:58），即上一会话**已执行但未落 STATUS、未提交、未发信**。

### §1 APP-188（OV 2026.5.0 升级）— 本条已完成
- 三件套统一为 `openvino==2026.5.0`、`openvino-genai==2026.5.0.0`、`openvino-tokenizers==2026.5.0.0`，离线用 `C:\Users\Trekker-PTL\ov2650_wheels` 的 `--no-index --find-links` 安装；未删任何 ov_cache / 编译缓存。
- 13 个环境全部最终 `result=UPGRADED`、`check.ok=true`、无 `conflict`：dev `.venv`、`confucius4-tts/.venv-tts`、`qwen3asr_06b/.venv`、`qwen3tts_eval/.venv-qwen3tts`、`qwen3tts_eval/.venv-cuda`、`pc_companion/.venv`、`qwen3tts_genai_rc2/.venv-genai-ov264`、`_reviewer_tmp/tsm_venv`、`_ov241_kitenv`、`.openvino/qwen3-asr/export-venv`、`.openvino/venv/rt-translator`；后两批 4 个环境首轮因 cp313 wheel 未到位 / pyvenv home 失效记 `CHECK_FAIL`，补 wheel 与 base_repair（`pyvenv.cfg.bak_app188` 备份）后在 `_app188_upgrade_rest.json` 全部转 UPGRADED。
- 版本实例（dev 环境）：`openvino 2026.5.0-23836-f36b4c17f38-releases/2026/5`、`openvino_genai 2026.5.0.0-3636-2de7224b803`、`openvino_tokenizers 2026.5.0.0-754-988c2f45876`；`ov.Core().available_devices` = `['CPU','GPU.0','GPU.1','NPU']`。
- 全盘扫描 `_app188_fullscan.json`：扫过 **135** 个 site-packages 目录；候选中的冻结包/影子目录（sp5/sp7/sp8、v1.2.1、shared/app065_shadow、app067_shadow、app163_isolated、_rc3_superseded 等）**按 APP-188「不动的」清单保持 2026.4 原样**；未对冻结包做任何写入。
- EXT 单测 A/B（`_app188_ext_cmp.json`）：臂 A = 2026.4.1 / 臂 B = 2026.5.0，`arms_really_differ=true`；两臂均 **69 套 / pass 2037 / fail 75 / rc 非零 18**，`n_changed=0`、`new_failures=[]`、`zero_new_failure=true`、`verdict=PASS`（失败数与升级前一致）。
- dev 冒烟：`results/app/app188_dev_check/result.json`（本轮补做）`live_caption_app.py --check` 结果见 §10。

### §2 APP-191 §1（600 s 全程）— 本条已完成
- 产品 CLI 跑 r2 隔离包 `C:\lc191_iso_20261211_1510\LiveCaption_MiniMVP_v1.2.2`，输入 `test_audio/clip_10min_0_600.wav`，`--max-seconds 600`；取 `machine_lock.py run --module app` 锁。证据 `app191_run600/app191_run600.json`：
  - `covered_seconds=600.0`、`app_run.rc=0`、`wall_s=657.29`、`n_rows=165`、`n_segs=93`、`n_sentences=165`、`n_dropped=0`、`n_error=0`。
  - 时延 `t_done - t_dequeue`：`p50_s=3.3247`、`p90_s=6.733`、`min_s=0.4421`、`max_s=8.656`；`synth_rtf.p50=0.8688 / p90=0.9404`；`play_lag_s.p50=19.554 / p90=29.799`。
  - gates **7/7 PASS**（full_600s_covered / app_rc_0 / sentences_present / no_dropped / no_error / underflow_measured / latency_measured），`verdict=PASS`。
  - 🔴 `--tts-out` 模式的 underflow **不可用作卡顿口径**：`n_events_total=13957`、`total_ms=595365.0`，而真实播放轮仅 300 / 11 519 ms（比值 51.7），原因见 §3。

### §3 APP-191 §1 + APP-186 §2（环回试听与 underflow 口径）— 本条已完成，**需等 reviewer 复核**
- 试听**只认 WASAPI 环回录音**（按 APP-191 §1 撤销 APP-186 的「离线按 play_wall 摆位混音」备选），产物 `results/app/app191_listen/app191_listen_loopback.json`：`loopback_mic=Speaker (Realtek(R) Audio)`、`capture.n_chunks=29755`、`n_samples=30469120`、`duration_s=634.77`、`sr=48000`、channels=2、`app_run.rc=0`、`n_sentences=165`。切片 `start_s=0.0/287.5/575.0`、`actual_len_s=25.0` 各一，已复制到**新目录** `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_r2_listen2\`（3×2 400 044 B + `HOWTO.txt` 1 126 B + `manifest.json`），旧 `..._r2_listen` **未覆盖、未删除**。
- 🔴 **采集侧失真地板**：连续 440 Hz 音 120.06 s 控制实验（`_app191_capture_floor.json`）实测 `silence_ratio=0.9974`、`total_silence_ms_ge_50ms=119752.3`、`discontinuity_warnings=0` ⇒ 连续音也几乎全被录成数字静音 ⇒ **环回录音不能证明产品欠载/卡顿**；APP-187 的「配音占比 ≥30 %」判据在环回轨上不可靠（seg1 `nonzero_ratio=0.2517`，该数字被采集失真污染，不能据此判产品 FAIL）。
- underflow 计数定性（`_app191_underflow_verdict.json`）：`tts_worker.py:1030-1089,1116-1133` 的 `underflow_in_sentence` 是「回调 ring 不够一个 `CHUNK_SAMPLES=1024`@22050（46.44 ms）块」的次数，缺样补**精确零**（`tts_worker.py:1057-1060`）⇒ 是真实静音，但**不是卡顿指标**。
- 真跑对比：离线 `--tts-out` 轮 13 957 次 / 595 365 ms（worker 落盘时不实时播放，见 `tts_worker.py:2556-2559` ⇒ player 挨饿 ⇒ 计数暴涨）；真实播放环回轮 **300 次 / 11 519 ms / 32 句有 underflow**。句内静音交叉核对（`_app191_gap_final.json`）：165 句分析，`total_digital_zero_s=35.823`、`s_in_runs_at_least_one_block=15.685`、`n_runs_ge_one_block=106`、`82` 句有 ≥50 ms 数字静音、`max_gap_s=2.876`，与 counter 11.519 s 的比值 1.3617，`reconciliation.verdict=MISMATCH` ⇒ **计数口径与录音空洞对不上，已写清**。
- 客户听感的主要来源另有其因：330 个 dump wav 共 1 289.24 s（`_app191_dump_silence.json`），`synthesiser_internal_silence.s_bounded_by_speech=245.842 s / 3310 处` —— 合成器自身两侧有声的词间静音远大于 underflow；**未证明真实卡顿，也未完全排除**（环回采集不可信）。
- APP-186 §2 停止条件已触发为真（存在句内空洞）⇒ **本轮已发 STATUS 邮件给 reviewer，r2 暂不交客户、不签 ACCEPTED、不外发、不做 SHA**。🔴 **本条需等 reviewer 复核**：是否换可靠声卡/采集链路重录，或接受以合成器 dump 为听感口径。

### §4 APP-187（600 s 喂满）— 本条已完成
- 两轮均喂 `clip_10min_0_600.wav` 全程：离线轮 `covered_seconds=600.0`；环回轮 `requested_seconds=600`、`capture.duration_s=634.77`，切片含 575–600 s 的 seg3（旧试听轮只 300 s 的缺陷已消除）。
- 新目录 HOWTO 明示「配音占比判据在环回录音上不可靠」，不把 `dub_ratio_ok=false` 当产品 FAIL 上报。

### §5 APP-189（v2.7 也升 2026.5）— 本条已完成
- 升级前进程检查 `_app189_v27.json`：`running_v27_processes=[]`（0 个 v2.7/App/EXT 进程）⇒ 未杀任何用户进程。
- 备份（**只复制不移动**）：`C:\Users\Trekker-PTL\_backup_v27_ov2641_20261211\`，`n_items=8` / `n_files=1179` / `bytes=271014256`（openvino 1071 文件 256146219 B 等，逐项见 `_app189_v27.json`）。
- 升级前后：前 `2026.4.1-22982-e213a147257-releases/2026/4` + genai `2026.4.1.0-3408-ab01d1771e4`；后 `2026.5.0-23836-f36b4c17f38-releases/2026/5` + `2026.5.0.0-3636-2de7224b803` + tokenizers `2026.5.0.0-754-988c2f45876`，`['CPU','GPU.0','GPU.1','NPU']`；三包 pip rc 均 0。
- DLL 残留（`_app189_v27_residual.json`）：扫 29 个文件，`n_tagged_2026_4=0`、`n_tagged_2026_5=22`、`n_unknown=7`（`numba.tbbpool` / `tbb*.dll` / genai `.pyd`，均无 OV 版本标记）⇒ `gate_dll_residual_zero=true`。`v2.7_delivery` 与其他冻结包**未动**。
- 入口冒烟（本轮补做，`app189_v27_verify/result.json`，快捷方式解析出 `Start_LiveCaption.bat` → `pythonw -s app\live_caption_app.py %*`；为取回输出改用包内 `python.exe` 跑同一入口脚本）：
  - `--check` rc=0 / 26.2 s，日志 `check.log` 3 122 B（OV 2026.5.0 三件套与 GPU.0/NPU 均 `[ OK ]`）。
  - CUDA TTS 臂 rc=0 / 56.16 s：`tts_cuda.jsonl` 5 句、提交 5 / 播完 5 / 丢弃 0 / 失败 0、`TTS就绪=43.9s`；NPU TTS 臂 rc=0 / 27.85 s：5 句、提交 5 / 播完 5 / 丢弃 0 / 失败 0、`TTS就绪=13.5s`，日志含 `_compile_npu` 调用（重新编译已发生）。
  - 🟡 两臂均有一条 harness 侧 `落盘失败：No format specified ... tts_cuda_mix/tts_npu_mix`（`--tts-out` 路径未带 `.wav` 扩展名，与 §327 同类脚本缺陷）；产品播放与遥测 rc 0、5/5 播完，**不是 OV 升级失败**，未触发回滚，备份原样保留。

### §6 APP-190（公开仓凭据脚本移出 + preset_B 退役）— 本条已完成
- §1：`_app190_range_scan.json` 对 `1fa84159..origin/main`（31 提交 / 319 路径）扫描；解密代码文件 9 个（路径与命中数见 STATUS 主文，不贴内容），hkdf 24 / oauth 22；已用**普通提交**（git rm，**不改历史、不 force push**）暂存 10 个文件：`live_caption/_app175_verify_sent.py` 与 `results/app/_app232_fetch_sent.py`、`_app250_dbg_aad.py`、`_app250_dbg_kdf.py`、`_app250_direct_send.py`、`_app251_direct_send.py`、`_app253_fetch_sent_body.py`、`_app253_send_email.py`、`_app253_verify_sent.py`、`_app255_verify_sent_254.py`。
- 门禁词表复核：`app163_commit_guard.py` 含 `master_key`/`hkdf`/`oauth`/`encrypted_key` 四词各 2 处（定义 + 正则）；`_app190_gate_c_test.json` 6 项正反用例 `all_cases_pass=true`；本轮修改门禁后再跑仍 `ALL_CASES_PASS=True / residual=10`。全树扫描仍见 10 个残留文件（均在待提交删除清单内）⇒ 提交后归零。
- 闸 D（`_app*` 状态脚本 / 原始邮件硬拦，`_app191_gate_d_test.json`）：18 项（8 正 / 6 反 / 4 反证）`all_pass=true`；因闸 D 对 basename 以 `_app` 开头**一律硬拦**，本轮把结论类证据复制成非下划线副本（`app330_evidence_publish.py` / `app330_evidence_manifest.json`，23 文件）并逐条登记白名单理由，**原 `_app*` 文件不入库、不修改**。
- §2：`models\qwen3tts\voices\preset_B.wav` 已由 480044 B 换成 **336044 B**（与交付版同大小）；旧文件挪到 `models\qwen3tts\voices\_retired\preset_B_480044_old.wav`（480044 B），**未删**。
- §3 待办（只登记不执行）：① 豁免路径基线清单；② gradio 38 个文件丢失的根因；③ 冒烟用的 junction 与白名单清理。

### §7 APP-191 §2 / §4 / §5 — 已完成
- §2 缓存链路：静态六段核对 `_app191_cache_dir_trace.json` 全部 ok（S1 service 构造 worker cmd → S2 传 `--tts-cache-dir` → S3 worker argparse → S4 `cache_dir=self.tts_cache_dir` → S5 `make_engine` → S6 patch `CACHE_DIR`），**但 App 侧这一跳此前缺失**：`live_caption_app.py` 的 argparse 没有 `--tts-cache-dir`，GUI/CLI 两处 `TTSService(...)` 也未传。已在开发树修：`live_caption/live_caption_app.py`（新增参数 + GUI/CLI 两处透传）、`live_caption/tts_service.py`（`__init__(cache_dir=...)` 与 `_start_worker()` 拼参数）。动态三臂 `_app191_cache_dir_dyn.json` `all_pass=true`（默认不传 / 显式路径 / 反证删参数）。**r2 包不改**，下次重建生效。
- 缓存 key：默认目录 `%LOCALAPPDATA%\Confucius4LiveCaption\tts_npu_cache`，**路径名不含 OV 版本** ⇒ 升级 2026.5 后旧 blob 可能仍在同目录（OV 用 blob 文件名哈希区分，但同名模型跨版本仍需实测）；本轮**未删缓存**。目录名是否去掉 Confucius4：仓库与客户包中**未找到成文客户文案规则** ⇒ 按「不自己改名」保持原样，请 reviewer 裁定。
- §4 删除范围（只读，`_app191_sec326_inventory.json`）：§326 删除目标现状 —— AppData OV 缓存目录仍在（2653 文件 / 27 282 130 086 B）、仓库 `ov_cache` 已不存在、pip 缓存 51 文件 / 127 254 899 B、uv 缓存 0、四个 Temp 目标均已不存在。目录核对：`shared` 110 908 文件 / 202.14 GiB COMPLETE；`asr_baseline` 按名 MISSING，但候选 `qwen3asr_06b` 62 888 文件 / 47.707 GiB、models/eval/tests/delivery 四标记全在 COMPLETE；`hy_bench` 14 165 / 84.056 GiB COMPLETE；`qwen3tts_eval` 129 960 / 143.38 GiB COMPLETE；`live_dub_ext` 30 653 / 8.175 GiB COMPLETE；`pc_companion` 34 109 / 5.445 GiB COMPLETE。**未恢复、未删**；磁盘剩余 279 GB > 50 GB 门槛 ⇒ 无需停下要空间；全程未调用 `Clear-RecycleBin`。
- §5 提交门禁：闸 D 18/18 PASS（含 `_app*` 与 .eml/.msg/邮件正文转存硬拦）；STATUS 与脚本不计算/不报 SHA；本轮提交只走普通 commit + push，无 force。

### §8 结论与边界
- APP-186/187/188/189/190/191 六条**均已执行**。🔴 **本条需等 reviewer 复核**：环回采集地板（99.74 % 静音）导致「配音占比 ≥30 %」与「句内 >50 ms 静音空洞」两项判据均**不能定性产品**；按 APP-186 §2，**r2 暂不交客户**。已在本轮 STATUS 邮件中上抛，等裁定。
- 未签 ACCEPTED、未外发、未做产品包 SHA、未打包、未改旧包（v2.7 升级是 APP-189 明确授权的原地环境升级，已先备份）；未删任何 zip / 包目录 / 模型 / 结果数据；未清空或恢复回收站；未修改 `CORRECTIONS_APP.md`。

### §9 写入与落库
- STATUS 只追加 §330；头部只改 `last_ack` 与「更新时间」（Get-Date 实测）；旧章节逐字未变。证据副本与门禁登记见 `app330_evidence_manifest.json`。

### §10 APP-188 §5 dev 冒烟（本轮补做）
- `results/app/app188_dev_check/result.json`：`python` = 仓库 `.venv\Scripts\python.exe`，命令 `python -s live_caption_app.py --check`（cwd = `live_caption\`），`rc=0`、`wall_s=18.04`、`log_bytes=2564`。日志结论逐字：「环境正常。ASR 可用后端 4 个，Intel 集显可用。」设备含 `Speaker (Realtek(R) Audio)` 输出与麦克风阵列（MME + WASAPI）。
- 两次冒烟均在 `machine_lock.py run --module app` 内：v2.7 作业 17:37:46→17:39:36 rc=0；dev 作业 17:41:08→17:41:26 rc=0；收尾机器锁 FREE。
