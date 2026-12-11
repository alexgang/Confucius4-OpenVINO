## §331 执行 APP-192（2026-12-11）— 完整证据

> 🔴 **本文件是上一会话（token 8f4a8620，17:52 死亡）留下的 §331 草稿原文**，
> 逐字保留以作取证；**后续会话**（token e63f5355）重写了 §331 的 companion
> （`status/app/STATUS_APP_sec331_detail_20261211.md`），本文件**不再被引用**，
> **不修改、不删除**。

### §0 裁定接收与指纹
- reviewer 在 §330 执行中途（17:46:21）追加 **APP-192**，收尾复核发现：`CORRECTIONS_APP.md` 由开工 127 854 B / 44 条 / max APP-191 变为 **130 439 B / mtime 17:46:21 / 45 条 / max APP-192**，SHA256 `6f178bc8782832f1290d7dc84774e2c82649a5855f5d4504591cb30bfba1bc3f`（只作取证，STATUS/脚本按 APP-191 §5 不报 SHA）。**如实记录：本轮不是「SHA 零改动」**；文件全程只读，未 add / 未提交。
- 裁定照收：APP-188/189/190/191 §1/§2/§4/§5 与 r2 CLI 600 s 7/7 **验收通过、不重做**；v2.7 落盘失败判为 harness 缺 `.wav` 扩展名、不回滚；`--tts-cache-dir` 与缓存路径暂不改名；EXT/TTS 计时可从现在起排队取 `machine_lock`，本 App 作业已持锁、不抢它们。

### §1 环回采集：查端点 → 两次对照失败 → 按裁定切内部播放抓取
- App 实际输出端点来自 `app191_listen/loopback/run.log` 逐字字段：`输出设备解析：'None' ⇒ 系统默认设备`、`播放流已启动：sr=22050 device=默认设备 ⇒ **实际输出: Speaker (Realtek(R) Audio)（hostapi=MME, ch=2, 设备默认 sr=44100）**`（另有 24000 Hz 流同端点）；即 **MME hostapi、设备索引 3**。
- `sounddevice 0.5.6` 的 `WasapiSettings` 签名只有 `(exclusive, auto_convert, explicit_sample_format)`，**没有 loopback 参数**（`TypeError`）⇒ 第一次对照不可实施。
- 第二次改用 `soundcard.get_microphone(id=default_speaker.id, include_loopback=True)`，端点名与 App 输出相同（`Speaker (Realtek(R) Audio)`，GUID `{0.0.0.00000000}.{3daa2a17-3f00-427f-82e7-f4e6e6fb1716}`）。30 s 连续音由**真实 App Player 的 ring → 输出回调**播放（`player.ring.write()`，`player_n_cb≈700`、`play_read_s=30.0`）；两次对照 `app192_capture_probe/result2.json`：`silence_ratio_1e5=0.63641 / 0.64146`、`level_diff_db=5.492 / 5.588`、录音只有 3.12 / 3.10 s（MediaFoundation `data discontinuity` 94 次）⇒ **静音占比未低于 1 %、电平差未不大于 3 dB，两次均判采集不可信**。
- 按 APP-192 §1 的失败两次分支，改用 **App 内部播放抓取**：`live_caption/tts_worker.py` 的 `Player.__init__` / `_cb()` 增加环境变量门 `LIVECAP_PLAYBACK_CAPTURE_DIR`（**默认未设置即零开销、无文件 I/O**），开关打开时把**实际交给设备的每一块样本 + `time.time()` 回调时刻**写成 `LCAP` 二进制；只改开发树测量路径，不改播放语义。隔离 r2 包内 `app\tts_worker.py` 同步同一份测量副本（原件备份 `*.app192.bak`），**原始 zip / 客户包未动**。⚠️ 这份证据是 App 输出回调的样本，**不包含系统混音**。

### §2 underflow 口径与 15.685 s 块归因
- `results/app/app192_underflow_analysis.json`：以真实播放轮 `app191_listen/loopback/tts.jsonl` 为唯一口径 —— 句内 **300 次 / 11 519 ms**，句间 36 034 次 / 1 412 177 ms；离线 ring 补零 13 957 次 / 595 365 ms **只作诊断**。门限：10 分钟句内合计 **小于 1 s** ⇒ 实测 11.519 s ⇒ **FAIL**；句内任一空洞不超过 300 ms ⇒ `gap_final.max_gap_s=2.876` ⇒ **FAIL**。
- 15.685 s 块（`≥1 block` 106 处）归因（`app192_gap_attrib.json`）：最大 2.876 s 落在**句 38**「在产量、性能和功率方面达到三…」与句 39 之间，映射原声 143.23 s；原声在该窗 RMS 0.0370（前后 2 s 为 0.0160 / 0.0218）⇒ **原声当时有人说话，不是上游静音**；句 38 `t_done=212063.2933`，句 39 `t_submit=212065.3237`，**上游晚到约 2.03 s**（ASR/MT 产出下一句）。第二处 1.586 s 在句 9 与句 10 之间：原声 RMS 0.0271，`t_done=211940.5011` → 下一句 `t_submit=211941.5294`，上游晚到约 1.03 s。
- 合成器自身词间静音重算（330 个 dump wav，`app191_dump_silence.py` 同口径：30 ms 合并、两端有声）：小于 200 ms **3012 处 / 140.306 s**；200–600 ms **283 处 / 94.717 s**；超过 600 ms **15 处 / 10.820 s**。最长 3 处（句 117/0235、69/0139、69/0140_acc116）已导出前后各 2 s 到 `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_r2_listen2\long_pause\`（3 文件，208 654 / 241 388 / 234 332 B）供用户试听，判断是不是 TTS 自己停顿过长。
