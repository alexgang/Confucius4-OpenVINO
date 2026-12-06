# §272 正文归档（2026-12-06）

> 本文件是 `status/app/STATUS_APP.md` 中 **§272** 一节的**原文逐字副本**（一个字未改、未删）。
> 活文档原处只留指针行（APP-052④ 压缩口径）。

---

## §272 执行 **APP-167**（`last_ack` APP-166 → **APP-167**，2026-12-02 15:05:25）｜补齐 APP-165 验收细则：两超时分离 + 首启提示 + CLI/桥接冷缓存对照 + 机器锁环境采样

**通道**：QQ 邮箱 `[APP]` 最新仍 APP-159、12-02 无新 `[APP]` 纠偏（收件箱最新为 ASR-070 自报；垃圾箱空）；LAN `CORRECTIONS_APP.md` 新增 **APP-167** ⇒ 本条执行。开工基线 `CORRECTIONS_APP.md` SHA256 `b45ce24d607b7da79ce318e503d1afb5a8580eac87f20a8fdaabb834c783b646` / 70 637 B / mtime 2026-12-02 13:18:58 / 23 条；收尾复核 SHA256 `b45ce24d607b7da79ce318e503d1afb5a8580eac87f20a8fdaabb834c783b646` / 70637 B / mtime 2026-12-02 13:18:58 / 23 条 / max APP-167（只读未改）。

### §1 两个超时分开（60 s 冒烟空缓存）
- 参数与日志各两条：`--tts-ready-timeout` 默认 **600 s**，日志原文末行＝`  [TTS] 收尾等就绪 190.6s（上限 600s，ready=True，待补发=17）（APP-165 §1）`；`--tts-drain-cap` 默认 **300 s**，日志原文末行＝`  [TTS] 收尾排空超时 120s（上限 300s，当前积压 39.2s）（APP-165 §1）`。二者不再合并为单一 120 s。
- 真跑（隔离包 + 包内 python + 重定向 LOCALAPPDATA 的空缓存 + 60 s 英文片段 + 出厂 NPU TTS）冷臂：**rc=0**、墙钟 **364.9 s**、TTS 就绪 **287.7 s**、JSONL **17 句**、`dropped` **0**；先等就绪 **190.6 s**，再排空（排空上限算出 **120 s**，受 **300 s** 上限约束），**未被排空上限误杀**。暖臂同目录：rc=0、墙钟 93.2 s、TTS 就绪 14.9 s、17 句。证据 `results/app/app167_runtime_evidence.json` → `cli_cold` / `cli_warm`。
- 单测 `results/app/app165_finalize_test.json` ⇒ **21/21 PASS**（含 3 组反证），新增 tick callback 后原判据未失效。

### §2 首启提示（CLI / GUI / 桥接）
- dev 树定点补丁 `results/app/app167_first_run_hint_patch.py`：① `app165_finalize.wait_ready_bounded()` 加可选 `on_tick/tick_sec`（默认关闭、向后兼容）；② CLI 收尾等待前后打「首次运行需要编译模型，预计需要数分钟」+ 每 30 s「已等待 X s」；③ GUI loading 分支写会话日志并 1 Hz 刷新状态条文案与已等待秒数；④ `tts_worker.load()` 在三个入口共用的 worker 日志里打首启提示 + 每 30 s 进度（CLI/GUI/桥接日志均能收到）；⑤ `bridge_bootstrap.py` 桌面快捷方式路径同样打首启提示与周期进度。
- 单测 `results/app/test_app167_first_run_hint.json` ⇒ **13/13 PASS**（含反证：关掉 callback 不再产生 tick、错误宣称不会误命中）；`py_compile` 4 文件全过；`py_compile` 与 git diff 见证据。冷臂日志实测首行 `  [TTS] 首次运行需要编译模型，预计需要数分钟；正在等待就绪（上限 600 s）（APP-167 §2）`、周期行 `  [TTS] 首次运行编译模型进行中：已等待 180.1s（上限 600s，ready=False，待补发=17）（APP-167 §2）`。
- 🔴 **版本纪律**：以上只改 dev 树；`Start_Bridge.bat` 在客户包里实际启动 `tools/ext_launcher.py`，其包内副本**未改**（不动用户正在测试的任何 `Confucius4_LiveCaption_v*` 目录/zip）。worker 侧日志提示随下一次新版本（v1.2.2）进包后，桥接日志即可获得同一句提示；本轮未打包、未签 ACCEPTED。

### §3 二次启动是否命中缓存（出厂默认方式）
- 同一个隔离目录连续两次启动，**只重定向 Windows 标准用户目录**（LOCALAPPDATA/USERPROFILE/HOMEPATH/APPDATA/TEMP），**未设置** `LIVECAP_TTS_CACHE_DIR` 等测试专用变量；缓存实测落到 `<隔离目录>\localappdata\Confucius4LiveCaption\tts_npu_cache`（日志原文）。CLI TTS 就绪 **287.7 s → 14.9 s**（缩短 **272.8 s / 94.8%**）⇒ 持久化缓存目录配置正确。

### §4 桥接入口（Start_Bridge 同款 `-m ext.bridge` 路径）
- 冷臂：rc=-10 / 墙钟 346.0 s / TTS 就绪 291.9s / 引擎预热总耗时 341.8s；`ASR 就绪` 原文＝`[ext-engine] ASR 就绪（Qwen3-ASR 0.6B INT8 @ GPU.0，32.8s）`；`MT 就绪` 原文＝`[ext-engine] MT 就绪（Hy-MT3 INT8 @ GPU.0，9.2s）`；超时或丢句行＝`无`。
- 暖臂：rc=-10 / 墙钟 20.7 s / TTS 就绪 6.0s / 引擎预热总耗时 17.6s；超时或丢句行＝`无`。
- 说明：桥接进程在无浏览器插件喂 60 s 音频的条件下只做「加载就绪 + 连接建立」验证；音频句数由 CLI 60 s 臂承担。rc=-10 表示就绪地标齐备后主动结束进程（桥接无 quit 协议），不是启动失败。

### §5 机器锁与环境采样
- 全部计时/编译真跑走 `machine_lock.py run --module app --wait-min 90 --timeout-min 240`（v3.1 默认 30 s 环境采样），锁记录见 `results/app/app167_lock_job.stdout`；环境采样路径＝`C:\Users\Trekker-PTL\shared\env_watch\app_20261202_145247_2916.jsonl`；未手工建/删 MACHINE_LOCK。
- APP-165 §2 冷编译 ABBA 的 4 臂已在同名持锁作业内尝试：A1 turbo=1 rc=0 wall=1.8s ready=None；B1 turbo=0 rc=0 wall=1.3s ready=None；B2 turbo=0 rc=0 wall=1.2s ready=None；A2 turbo=1 rc=0 wall=1.5s ready=None。🔴 **该 4 臂判据无效、不作为 G-080 结论**：隔离包未给独立 worker 备好音色 A ⇒ worker 1.1–1.8 s 即以「没有可用的音色：A」退出、`ready=None`，并未触发模型加载（日志 `results/app/app167_logs/app167_compile_*.log`）。有效冷编译数字来自**CLI 空缓存 287.7 s** 与**桥接 341.8 s → 17.6 s** 暖对照；补跑需给独立 worker 提供包内 `preset_A.wav` 或内置 speaker，留 reviewer 确认。

### 产物与纪律
- `live_caption/app165_finalize.py` — 2275 B / mtime 2026-12-02 14:30:09 / SHA256 `85b412783c3f4f01549336e9e8a211c6a2aee48b0edd021853bef015dbd04eca`
- `live_caption/live_caption_app.py` — 539857 B / mtime 2026-12-02 14:30:09 / SHA256 `242514f8afed297403dcf76b2e88ff7824cf825e7937b90862e27cf01482c4f4`
- `live_caption/tts_worker.py` — 296550 B / mtime 2026-12-02 14:30:09 / SHA256 `6ccfac5d695f7a47b00889b655add4ae2ef9aa333854fc62b4799641a57b01aa`
- `live_caption/bridge_bootstrap.py` — 10474 B / mtime 2026-12-02 14:30:09 / SHA256 `f85ddf71790f16ee6f9ae5a202001b04264a4d5940c2a8c21acb782ae107c8a4`
- `results/app/app167_first_run_hint_patch.py` — 7912 B / mtime 2026-12-02 14:30:04 / SHA256 `d4a2ea347b3a1f1b3ee9b6aed54ecd0d09932acdb5cee4843259da5534847dac`
- `results/app/test_app167_first_run_hint.py` — 3496 B / mtime 2026-12-02 14:30:37 / SHA256 `b756880a7b4c32e3b0386fbe8de2965d7da616f62f0a093442b035f452b70cdd`
- `results/app/app167_runtime_measure.py` — 8303 B / mtime 2026-12-02 14:34:18 / SHA256 `77ee6c5cc036b1e78bb745945a8d833fb355d5e8a0136f4156fd1e4b6185f499`
- `results/app/app167_lock_wrapper.py` — 1230 B / mtime 2026-12-02 14:33:38 / SHA256 `e20cc6a1e14997a886baaa615bda69cf79120ff7c089358d19d9850fd8c7319f`
- 按 pre-commit 路径闸，原始 `.log` / `.stdout` / `.stderr` / `.txt` **仅本地保留、不入库**；`app167_runtime_evidence.json` 已剥掉逐行原始日志，只保留地标字段与计数（内容闸通过）。
- 客户包目录改动计数（本轮 14:20 以后）= **0**；**未打包、未签 ACCEPTED、未改历史**。`CORRECTIONS_APP.md` 只读未改（reviewer 的 ` M` 未 add）。
- **本条状态：APP-167 §1–§5 已执行（§4 按上述口径、§5 的 ABBA 判据无效已如实登记），不需要停下来等 reviewer 复核；待 reviewer 用回转写复核 §1/§4 的音质与丢句，并确认 ABBA 是否补跑。不报客户包 SHA（按 reviewer）；上列证据文件 SHA256 按用户证据规则给出。**
