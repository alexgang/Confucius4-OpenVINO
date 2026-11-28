# STATUS_APP

last_ack: APP-159（＋LOCK-002）
更新时间: 2026-11-29 07:28
**Special MVP 已出包（§195）**，**目标机拷贝已实际完成（§197）**：用户 22:31 补的凭据 → **SSH 认证通过** → 大文件弃用 SFTP（实测 0.3 MB/s）改走 **HTTP(range)+curl（73.0 MB/s / 3 min 06 s）** → zip **14 244 490 059 B** 已落到目标机 `C:\Users\63446\Desktop\`（**大小与源逐字节相等**）⇒ 🔴 **两端 SHA256 对账被目标机 AV 独占锁挡住（ERROR_SHARING_VIOLATION）⇒ 只报「大小一致」，不报「SHA 一致」**（🔴 11-17 23:10 实测：后台重试循环**已停止**——`_app547_hash_retry.py` 上限 60 次×45 s（约 11-13 23:32 到期）且证据 json **无 `hash_retry_log`** ⇒ 未写回；当前**无 python/curl/ssh 进程、无计划任务** ⇒ **两端 SHA256 仍未对账**；且该脚本 HOST 仍写 **.194 旧地址** ⇒ 续跑须先改 **.206**）
🔴 **待用户：⓿ 目标机地址已变为 `192.168.2.206`**（用户 11-14 15:45 确认；`.194` 是旧记录）｜**APP-109 ④ 仍然有效**：**不连接 B 机、不拷贝、不做 SHA 对账**｜① 是否授权删目标机上的 zip**（目标机 C: 仅 **1.55 GiB** 可用 ⇒ zip 13.27 GiB ＋ 解压 13.25 GiB ⇒ **删 zip 才能解压运行**；删除属破坏性 ⇒ 本轮**未删**）｜② **待目标机实机 `--check`**（RTX 4050 Laptop **sm_89 / 6 GB** vs 包内验收基线 **sm_120** ⇒ 不可外推）｜③ **OPEN-1** 长跑退出码 3221226505 待定位｜🔴 **本轮新事实（§218）：A 机已离开 `192.168.2.0/24`**（现 `10.188.194.152/21`，SSID `EmployeeHotspot`，网关 `10.188.192.1`，**路由表无 `192.168.2.0/24` 条目**）⇒ **目标机三件套（①删 zip 授权／②实机 `--check`／③两端 SHA256 对账）多一道前置条件：A 机须回到可达该网段的网络**（且 `_app547_hash_retry.py` 的 HOST 仍写 **.194**，须先改 **.206**）｜沿用未变：**CUDA TTS 音质/音色**待回转写、**TTS 首启 58.7 s** 是否可接受、10 个带 APP-086·2a 缺陷包作废还是标注、完整版 v2.5 何时打、EXT 换嵌通知
已压缩: 压缩索引（旧正文逐字归档）⇒ `status/archive/STATUS_APP_compress_index_upto_20261107.md`；限额 ≤40000 B / ≤300 行（APP-052④）｜**§166／§135–§140 摘要／关键数字表／§167／§168／§178–§180／§141–§160／§171–§180／§170+§183／§186+§187／「最近更新」5 条／§188／§189／§190 压缩条目已整块逐字归档** ⇒ `status/archive/STATUS_APP_compress_index_upto_20261113.md`（块 SHA256 `819c951a0203811670403e34140fb239a59cd98d6bb262399af0ff4ef9485dbb`／2517 B）｜**§135–§140 标题块压缩**：标题行＋指针行整块逐字归档 ⇒ `status/archive/STATUS_APP_sec135_140_headers_20261113.md`（块 SHA256 `7a3e4ba75f5c030e339ae131ca06d2b7027a91086fda9113ed060dad6f29be75`）｜**「最近更新」较旧 1 条（2026-11-12 16:51:46「APP-105 执行完（rc10）」）整块逐字归档** ⇒ `status/archive/STATUS_APP_recent_updates_upto_20261112.md`（块 SHA256 `1d58e96d85cc862067351ba99bfb5bed3d9c0e3b9854c78a08d77e25aa58558b`）｜**§191 压缩**（2026-11-13）：§191 正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec191_20261113.md`（7823 B／正文块 SHA256 `7d9337297a92c7a99be00aaf2e4db862486eb31dc0d8172fe20f78189ea40161`）；活文档保留 §191 标题行 ＋ 1 行指针｜**§192 + §193 压缩**（2026-11-13）：两节正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec192_193_20261113.md`（**13729 B**／块 SHA256 `09efa039662f7c27a7812ab514d72895e634018458067c6b463ebbcad1b7b864`）；活文档保留 §192／§193 标题行 ＋ 1 行指针｜**§194 压缩**（2026-11-13）：正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec194_20261113.md`（**9087 B**／块 SHA256 `ed87dafbfaae247f94a69f535b5d297f3d62b1df99d06b380a239f98dcf811c7`）；活文档保留 §194 标题行 ＋ 1 行指针｜**§195 压缩**（2026-11-13）：正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec195_20261113.md`（正文块 7650 B／SHA256 `66d0b44c805585ba65ec73450d21e473b5472e41b39c70be7161edb6929396b1`）｜**§197+§198 压缩**（2026-11-13）：两节正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec197_198_20261113.md`（8717 B／块 SHA256 `ce563357566997e4482dcdf3daf6764c0a2fc30ea805962dd6367bc7f3d47f97`）；活文档保留 §197／§198 标题行 ＋ 1 行指针｜**§209+§210 压缩**（2026-11-16）：两节正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec209_210_20261116.md`（块 SHA256 `6bcc0223a8cf0637b2450ebe84cc6811e3d872d93861e015b4110fe9f430da3e`／7163 B）｜**§162–§169 标题行＋指针行已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec162_169_headers_20261120.md`（块 SHA256 `cc67a74c771917fe6be8044cc9375a75122463fb738c8ffe1eac4f7b236274ca`／3243 B）｜**§218 正文落 companion** ⇒ `status/app/STATUS_APP_sec218_detail_20261120.md`（17580 B／SHA `b942d07e…`）｜**§219 正文落 companion** ⇒ `status/app/STATUS_APP_sec219_detail_20261121.md`（17418 B／SHA `9c8c0bb0…`）


## 最近更新
> 🔴 本节较旧「最近更新」条目与历次指针行原文均已**整块逐字归档** ⇒ `status/archive/STATUS_APP_recent_updates_20261124d.md`、`…_20261125.md`、`…_20261125b.md`、`…_20261125c.md`、`…_20261126.md`（**原文一字未删、未改**；§245 起合并为**本行**）
## 当前有效结论

> 🔴 **每个数字都注明来源产物**；**被推翻的旧结论不在此表**（见归档）。

### 交付配置

| 项 | 结论 | 来源 |
|---|---|---|
| 客户包目录 | 🟢 **当前交付版 = `Confucius4_LiveCaption_v2.6`**（**已签 `ACCEPTED.json`**：`version=2.6`／`accepted_at=2026-11-24 18:26:21`／`corrections=[APP-129,130,131,132,133,123]`／`ext=v0.4.21(b2a4978)`／`n_production_modules=33`／`code_fingerprint=1a3a849f…`）｜ 🔴 **v2.2 = 带 APP-086·2a 缺陷、不能交付**（reviewer 11-13 grep 复核 `Confucius4_LiveCaption_v2.4\app\tts_worker.py:1741` = `elif self._has_clone_voice():`，**缺 `and not _bound`** ⇒ 按句绑定 + 标签晚到会**沿用上一句克隆音色（串音）**；**目录保留不删**，作废还是标注**等用户决定**）｜ 🔴 **带缺陷的包共 10 个**：完整版 **v2.2／v2.3／v2.3_aborted／v2.4** ＋ MiniMVP **v1.0／rc1／rc2／rc3／rc4／rc5**（**目录一律保留不删**；本轮已**独立复核** v2.1／v2.5／v2.6 **不含**该 elif 行 ⇒ 判定成立）｜ 🔴 **v2.6 本轮如实登记 2 处包内缺陷（均已修开发树，未改包）**：① README 双标题（`## v2.6 改动说明` 出现 2 次）② `app/MANIFEST.json` 的 `version=2.5`（与目录名不符）⇒ 见本文件 §233 | `Confucius4_LiveCaption_v2.6/ACCEPTED.json` → `version` / `accepted_at` / `corrections` / `ext` / `n_production_modules`；缺陷判定见本文件 §191 ⑤（`results/app/app522_gate4_fallback_scope_evidence.json`）；v2.6 包内缺陷见本文件 §233 §3 |
| **完整版 v2.6（当前交付，「全集」形态）** | 🟢 **目录已出、已签 `ACCEPTED.json`、**未打 zip**（用户长期规则：**不通知 ⇒ 不打包**）：ASR＝R2T2 1.7B **＋** Qwen3-ASR 0.6B stateful INT8（可选）｜MT＝Hy-MT2 **INT8-CW**（默认，INT4 保留可选）｜TTS＝**OV（出厂默认，未改）＋ NVIDIA CUDA（手动选）**｜**10 语种**｜EXT **v0.4.21（`b2a4978`）**｜**保留背景音（bgkeep）＋ Demucs 分离模型**进完整版（默认分离设备 **GPU.0(FP32)**）｜`preset_A.wav` **在包**、**`preset_B.wav` 不在包**（等用户抽听点头，APP-116 §2；回转写 CER 0.0048／WER 0.0，与预设 A 逐项相等）｜**26 156 520 495 B / 48 792 文件**（本轮 python walk 实测）｜**不含**录音/同事音色/克隆音色/babelvox 样本｜🔴 **【§238 已更正】**「出厂默认（ASR+MT+TTS 全 GPU.0）的 10 分钟整链 FAIL」**这句已过时**：v2.6 的 `_DEFAULT_DEVICES_FULL` 实为 **GPU.0/GPU.0/NPU**（不是全 GPU.0）⇒ 该 FAIL 结论**不适用 v2.6**；**v2.6 的真实排空口径见 §238 §1.2–§1.5**（TTS=NPU 臂收尾积压 **292.77 s**／AUTO 臂 **4.01 s**）｜🔴 **等用户裁定**默认摆放（两档对照数据见 §238 §1.5） | `Confucius4_LiveCaption_v2.6/ACCEPTED.json` → `version=2.6` / `accepted_at` / `corrections` / `ext`；包规模＝本轮 python walk 实测（48 792 文件 / 26 156 520 495 B）；`results/app/app118_pkg_size.json`（v2.5 规模）；`app118_lang10_evidence.json` → `pass=10 fail=0`；`app118_ext_smoke_evidence.json` → `pass=7 fail=0`；本文件 §228 |
| 客户包 zip | 🔴 **完整版 v2.x 历来无 zip**（用户规则「不通知 ⇒ 不打包」）⇒ **v2.6 目录已签 ACCEPTED 但没有 zip**；**发客户的是 MiniMVP `v1.1.1.zip`**（**5 212 403 155 B**／2026-11-23 10:31／10 881 文件）（🔴 **旧 `v1.1.zip`（5 212 356 737 B／11-22 16:51）不自证** ⇒ **不要发旧的那个**）｜ 🔴 **v2.2 zip 不得再当候选交付**（**11 233 149 299 B**／SHA `ea5c5c85…`／2026-11-02 01:54:03／14 317 文件 ⇒ **带 APP-086·2a 缺陷**，见上行「客户包目录」）｜ **v2.1 zip 保留不删**（**2026-11-01 20:38:13** / **11 233 135 359 B** / SHA256 `835803a7246470faf0725a3f429b0339ccb6dac8ba7e1d1854176775e6cbaaa4`）；**v2.0 首包（17:49 / SHA `8198924f…`）保留不删**｜ MiniMVP **rc10** zip `shared\minimvp\…rc10_perftest.zip` **5 926 048 165 B**（11-12 16:49:06）（reviewer 11-13 09:00–09:05 已独立复核通过 ⇒ 直接交 B 机） | v1.1.1 zip 磁盘实测（11-25 01:5x，`Confucius4_LiveCaption_MiniMVP_v1.1.1.zip`）；`results/app/DELIVERY_2.1.json` → `sha256` / `bytes` / `mtime`；rc10 zip 磁盘实测（11-13 09:29:32）；本文件 §191 ⑧ |
| 默认翻译模型 | Hy-MT2 INT8-CW，设备 GPU.0（Intel 集显） | `status/app/CORRECTIONS_APP.md` → APP-002（用户决定）；设备实测见 `app048_layout_1920x1080.png` |
| ASR 模型 | Qwen3-ASR 路线，精度 INT8，设备 GPU.0 | `app048_layout_1920x1080.png`（ASR 区实测「Intel GPU（集显）· INT8」） |
| 语音输出设备 | 🔴 **APP-101 §0.3 / APP-102 §0（用户 11-12 决定）**：完整版 TTS 与克隆（说话人编码器／x-vector）→ **GPU.0**；MiniMVP **rc10** TTS → **NPU**（克隆置灰）｜**MiniMVP rc10 已进包**（出厂默认实测 `GPU.0/GPU.0/NPU`）；**完整版 v2.5 未打包** | `live_caption/device_config.py:69-74`；`app486_app102_rc8_smoke.json` → `factory_default_probe.default_devices`；本文件 §191 ⑧ |
| 说话人 IR 精度 | **FP16**（ASR 聚类结果与 FP32 **0 段不一致**） | `asr067_fp16_vs_fp32_cluster.json` → `n_diff_segments=0`（APP-047） |
| 说话人资产（随包） | **恰好 3 个文件**（`asr052_speaker_tracker_api.py` / `asr052_spk_runtime.py` / `asr_thread_defaults.py`） | `app164_app047_spk_resync_evidence.json` → `pass_=30` |
| 音色策略 | **按句绑定原说话人**（APP-039/040 核心已实施） | `status/archive/STATUS_APP_upto_20261030.md` → §99 / §100 |
| GUI 状态布局 | **三分区状态条**（ASR / 翻译 / 语音输出） | `app185_app048_gui_layout_pkg_evidence.json` → `verdict=PASS` / `n_pass=64` / `n_fail=0`（**在客户包内代码上跑**） |
| 桌面快捷方式 | **v2.1 两个**（`Confucius4 实时字幕 v2.1.lnk` ＋ `实时配音桥接服务 v2.1.lnk`，均由 `WScript.Shell.CreateShortcut` 生成 ＋ COM 读回验证 ⇒ 非坏链）；⚠️ 桌面仍残留 `实时配音桥接服务 v2.0.lnk`（**未删**，待用户/reviewer 决定） | `results/app/app212_app057_v21_shortcuts_evidence.json` → `checks`（**9 PASS / 0 FAIL**，含 3 条反证） |
| 说话人识别旁路 | **默认关闭**（`--speaker off` 是默认；GUI 有「说话人识别」勾选框）⇒ v1.13 的阻断级回归已止血 | `results/app/app199_app054_ab_evidence.json` → `checks`（4 PASS / 0 FAIL）；`app197` → T7 |
| MiniMVP 默认设备（rc10 代次） | 🔴 **rc10 出厂默认 = ASR **GPU.0** / MT **GPU.0** / TTS **NPU**（第 2 代，`CONFIG_DEFAULTS_VERSION=9`）（**取代** rc8 的「ASR NPU / MT GPU.0 / TTS GPU.0」）；`device_config.DEFAULT_DEVICES` 为唯一事实来源，GUI `_dev_selected` 与 CLI `get_devices()` 同源（无第二份字面量）｜ **dev 树与 rc10 包内 `app/device_config.py` 逐字节同 SHA**（`ea470419…`／35 189 B） | `live_caption/device_config.py` → `_DEFAULT_DEVICES_MINIMVP`（注释：APP-105 §7「用户 2026-11-12 14:30 决定」）；包内 `Confucius4_LiveCaption_MiniMVP_v1.0-rc10/app/device_config.py`（磁盘实测 11-13 09:29） |
| 磁盘最新完整版包 | `Confucius4_LiveCaption_v2.4/` 与 `Confucius4_LiveCaption_v2.4.zip`（**11 235 954 241 B** / 2026-11-07 23:04）在位；**v2.5 未打包**；v1.5 / v1.13 / v2.0–v2.3 / `v2.3_aborted_20261107_1517` 均保留未删 | 磁盘实测 `ls -d` / `ls -la`（2026-11-12 09:47） |
| 磁盘最新 MiniMVP 包 | 🔴 **rc11 已打**（APP-107）：`Confucius4_LiveCaption_MiniMVP_v1.0-rc11/`（**10 629 文件**／**6.28 GiB**；`models/mt/` 只带 **INT8-CW** `mt2-int8sym-cw-q`）＋ `~/shared/minimvp/…rc11_perftest.zip`（**6,697,683,352 B**）｜**包上验收 PASS**（静态 7 项 + `--check` + 10 分钟整链 + 10 语种 MT/TTS 30/30 + GUI）｜**rc10 及更早目录/zip 全部保留未删**（rc6 已按 APP-099 移入回收站，可逆） | `results/app/app524_minimvp_rc11_build_evidence.json`；`results/app/app526_app107_rc11_acceptance.json` → `verdict`；`results/app/app528_app107_rc11_10lang_smoke.json`；本文件 §192 |

### 关键数字

> 🔴 本表已**整表逐字归档** ⇒ `status/archive/STATUS_APP_key_numbers_20261110.md`（块 SHA256 `0b1e0843e6192300fe8d72fbeb1965d2464d1df93e15ab1e3b2c4cca15131d0a`）。
> 🔴 表内每行均注明「来源产物 / 字段」⇒ 可按文件名完整追回；**本轮（APP-093 §3 / APP-097 §2）的关键数字见 §167**。

### 已撤回的旧结论（**不作为结论**，仅备查）

> 本块已原样归档 ⇒ 见 `status/archive/STATUS_APP_sec124_upto_20261101.md`（逐字保留，内容一字未删）。

## 未完成纠偏

> 🔴 本表（APP-043..APP-054 与 3 行关键指标）已**整块逐字归档** ⇒ `status/archive/STATUS_APP_unfinished_corrections_upto_20261106.md`；正文一字未删。
> 🔴 **速查**：APP-045/047/048/049/050 已闭合；APP-043/051/052/053/054 均「已完成、待 reviewer 复核」；🔴 APP-048 仍缺「运行中」截图、APP-053 仍缺转写区 `[Sx]` 前缀截图、APP-043 仍需用户实听 3 段素材。
## 最近章节

> 按 APP-052 ④：**每节最多 3 行的索引**；**§109–§124 正文已原样归档**到 `status/archive/STATUS_APP_sec124_upto_20261101.md`（内含 §124 正文 ＋ 旧「最近更新」条目）与 `status/archive/STATUS_APP_sec109_122_upto_20261101.md`（**逐字保留，内容一字未删**）；更早的章节见 `status/archive/STATUS_APP_upto_20261030.md`。

> 🔴 **§109–§139 的「最近章节」索引表已整表逐字归档** ⇒ `status/archive/STATUS_APP_sec109_139_index_20261113.md`（块 SHA256 `5937553dc219a9d689d3ca4b85442a81d22b83fb592f0c4d424c044cd0168463`）；活文档本处留此指针行。
## §135–§140（本批 6 节｜**标题行＋指针行已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec135_140_headers_20261113.md`（块 SHA256 `7a3e4ba75f5c030e339ae131ca06d2b7027a91086fda9113ed060dad6f29be75`）｜活文档留此指针行

## §141–§160（本批 20 节｜注意**无 §161**）｜**正文已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec141_160_20261112.md`（块 SHA256 `444da45055a7a2c8d95bf89aca691d6bdb4241bb26f987123e16f58751174fe5`）｜活文档留此指针行

## §162–§169（本批 8 节｜**标题行＋指针行已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec162_169_headers_20261120.md`（块 SHA256 `cc67a74c…`／3243 B）｜各节**正文**早已分别归档在 `status/archive/STATUS_APP_sec162_20261110.md`～`…sec169_20261110.md`）

## §170 与 §183｜**正文已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec170_183_20261113.md`（4713 B／块 SHA256 `ded2cae481bf6ca175f7a1a71255ad508e12318edc862bf413737f180cd345a8`）｜活文档留此指针行
## §171–§180（本批 10 节）｜**正文已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec171_180_20261112.md`（块 SHA256 `d99afb9af214f84d64d4da021101f743a2ee405e51114034c554d65119fd55d2`）｜活文档留此指针行

> 🔴 **§181–§210（本批 30 节）的标题行＋指针行已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec181_210_headers_20261123.md`（15240 B／块 SHA256 `609dfff6d1844f0ebb1c70e5ce17e5595b8329efdfb242d7933e20baacae205b`）；**原文一字未删、未改**。活文档本处只留本行。
> 🔴 **§211–§227 标题行＋指针行已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec211_227_headers_20261125.md`（归档块 SHA256 `5ffe7d1749d37efa60485cd06a8399a90a9d1c3f76bbbf6e53806f0c10afa9c8`／15115 B；**各节正文原位置不变**，仍在各自 companion／archive 文件中）
## §228 执行 **APP-129**（`last_ack=APP-128 → APP-129`，2026-11-24）｜全文逐字归档 ⇒ `status/archive/STATUS_APP_sec228_block_20261126.md`（bgkeep 交接 v2.6、EXT 按 commit 取、离线一致性 14/14+18/18+16/16、两轮整链、降级与样片、签 ACCEPTED、留白、事故登记）

> 🔴 **§229–§237（本批 9 节）的标题行＋指针行已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec229_237_block_20261129.md`（**原文一字未删、未改**）；**各节正文全文仍分别在** `status/app/STATUS_APP_sec229_detail_20261124.md`／`…sec230_detail_20261124.md`／`…sec231_detail_20261124.md`／`…sec232_detail_20261124.md`／`…sec233_detail_20261125.md`／`…sec234_detail_20261125.md`／`…sec235_detail_20261125.md`／`…sec236_detail_20261125.md`／`…sec237_detail_20261125.md`
## §242 接续上一会话（**TAKEOVER**：上一会话已被中止，租约 906 min 未心跳、后台 PID 已退出）｜🟢 **闭合上一会话遗留**：§241（执行 **APP-143 ＋ APP-144**，`last_ack` APP-137 → **APP-145**）的正文**上一会话已写好 companion 但未并入本文件、未更新头部、未提交** ⇒ 本轮补齐：① 本节为 §241 的**指针行**，正文全文见 `status/app/STATUS_APP_sec241_detail_20261125.md`（**§241 及以前各节一字未改**；唯一例外＝§239 §1.3 的**归因**按 **APP-143 b** 的明确要求就地更正，已在该节内注明）；② 头部 `last_ack` 由 `APP-137` 更新为 **`APP-145`**；③ 上一会话的提交 `8e075d6`（APP-143 c 补发 §237–§239 邮件）**已在 origin/main**（`git ls-remote` 复核一致）｜🔴 **本轮新事实：reviewer 于 11-26 12:20 重写了 `CORRECTIONS_APP.md`**（18 308 B／7 条：`APP-001…004` ＋ **`APP-146`／`APP-147`／`APP-148`**）⇒ **本节只闭合断点，不执行新纠偏**；APP-146/147/148 走**下一节 §243**
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec241_detail_20261125.md`**（含 §0 本轮性质、§1 **APP-144 ①** 历史改写（14 个文件／分类判据／改写前后 SHA／远端 grep 0 命中）、§2 APP-143 a（队列与候选目录）、§3 APP-143 b（stats 超时 ＋ 墙钟硬上限 ＋ `timing_valid` ＋ **超时反证**）、§4 APP-143 c（补发邮件 `msg_O1lwRCO7ikKE4FdsNTlrClho_rFjQwPCaHSKfvqg8W4aDA`）、§5 APP-143 第 5 项的三个小问题、§6 **未完成/下一轮**（APP-135＋138 → APP-139 → 候选目录换 MT3 → 三轮）、§7 纪律自查）


> 🔴 **§243 (APP-146/147/148) header archived verbatim** ⇒ `status/archive/STATUS_APP_sec243_header_20261126.md`（no char deleted）; full text: `status/app/STATUS_APP_sec243_detail_20261126.md` (EXT v0.4.22 x2 commits pushed; candidate rebuilt 10,909 files/6.361 GiB; turbo verified on real NPU compile; three arms rc=0/lock_lost=0; MT3 weight 6 hex groups; BLOCKER: EXT ASR only supports R2T2 => no real dub => no zip, no ACCEPTED; later fixed by APP-149).
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec243_detail_20261126.md`**（含 §0 本轮性质、§1 APP-146 第 1 项（EXT v0.4.22 两提交＋ext009 过期断言的**事实依据**＋**反证组**＋全量单测 BASELINE/AFTER 对照）、§2 APP-139 turbo（**真正编译点在 `babelvox/pipeline.py`**＋**3 个真缺陷的踩坑记录**＋真实 OV 真编译 6/6）、§3 候选目录重做、§4 三轮实测（**TTS=NPU 档的口径更正**＋逐臂数据）、§5 APP-148 两项一致性检查、§6 **阻塞点与请 reviewer 裁定的三选一**、§7 纪律自查、§9 下一轮）


## §244 执行 **APP-149 / APP-150 / APP-151**（`last_ack` APP-148 → **APP-151**）
> 🔴 **本节原正文（一整行，含 EXT v0.4.23 / turbo 落 `_compile_npu` / 候选 `app\*.py` 差异清零 / `--check` 原文 / App 链真翻译 3/3）**整块逐字归档** ⇒ `status/archive/STATUS_APP_sec244_headline_20261126.md`；全文另见 `status/app/STATUS_APP_sec244_detail_20261126.md`。结论：EXT 已推 GitHub `c955411`，单测 16/16；APP-139 turbo 真编译 6/6；APP-151 同步后差异 0；🔴 当时未做的 60 s 冒烟已由 §245 完成
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec244_detail_20261126.md`**（含 §0 本轮性质、§1 APP-149 第 1/2/3 项（v0.4.23 套用＋**接口兼容性核对**＋**16 用例单测**＋全量单测 BASELINE/AFTER 对照）、§2 **turbo 落到真正的编译点**（含**3 个真缺陷**）、§3 APP-151 第 1 项（`app\*.py` 整体同步）、§4 APP-151 第 2 项（`--check` 原文 ＋ **3 句翻译原文/译文**）、§5 APP-149 第 5 项、§6 本轮的提交、§7 **未完成/下一步**、§8 纪律自查）
## §245 接续上一会话（**TAKEOVER**）｜闭合 §244 断点：**排空判据缺陷** → **三轮全 PASS** → 抽听样片 ＋ 交付面清洗（2026-11-26 20:55）｜🔴 **未打 zip、未签 ACCEPTED**（等用户一句话）｜`last_ack` 仍 **APP-151**
> 🔴 **本节六行要点整块逐字归档** ⇒ `status/archive/STATUS_APP_sec245_block_20261126.md`（全文见 `status/app/STATUS_APP_sec245_detail_20261126.md`）；结论：`drain` 把一次 stats 超时当断连（**已修，5/5 含反证**）⇒ 三轮全 PASS（dubs 123/123/170、`n_error` 0、排空 True）；滞后 p50 **29/51/95 s** 超说明书 ⇒ README 已改；样片 3 段 OGG；白名单 **19/19**
## §246 **LOCK-001**（机器锁死锁修复）APP 侧安装完成｜`last_ack` **APP-151**（＋LOCK-001，不占模块编号）
> 🔴 **§246 正文（4 行）已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec246_block_20261128.md`（**原文一字未删、未改**）；要点：`machine_lock.py`（LOCK-001）已装并 **5/5 行为验证**（含整树被杀 ⇒ 系统锁自释放）｜🔴 **未做**：既有取锁代码（`write_lock_atomic` / CreateNew+finally 删锁）**尚未改成套 `machine_lock.py run`** ⇒ 下次计时作业起法改为 `run --module app --note … -- <命令>`｜🟢 STATUS 邮件 **2 封**已发并已发箱回读核对。
## §247 打包（用户 22:27 放行）｜🟢 **MiniMVP v1.2 已出 zip**：`Confucius4_LiveCaption_MiniMVP_v1.2.zip` **5 309 448 161 B / 10 893 条目**（mtime 22:39:16，压缩率 77.7%≈v1.1.1）｜🟢 **ACCEPTED 已签**（version 1.2 / 34 生产模块 / 聚合指纹 `d51d4d67…` / 闸门⑤ OK）｜🟢 打包前修掉包内 `EXT v0.4.22` 过时文案（4 处 → 0.4.23）｜🟢 白名单 **19/19**（签 ACCEPTED 之前跑）｜🟢 APP-148 §1a MT3 权重 3 处 hex：候选=源、与 MT2 全不同（三份字节数相同 1 792 991 738）｜🔴 **§1b 判据自身缺陷**（zip 条目带顶层前缀 vs 目录无前缀 ⇒ 10 893 全不匹配＝假 FAIL）⇒ 修判据＋反证 **6/6** ⇒ 真跑 **10 893/10 893、三项 0、CRC 全过**｜🟢 解压自检：10 893 文件 / 44.0 s，包内 python `--check` **rc=0（42.3 s，Hy-MT3-1.8B、GPU.0+NPU 可用）**，临时目录已删｜🔴 **留白**：reviewer 从 zip 复核、B 机复验（不挡发版）、APP-144 ① 脱敏、LOCK-001 取锁改法｜🟢 未连 B 机／未调 MiniMax／未改纠偏文件
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec247_detail_20261126.md`**（含 §0 顺序与理由、§1 版本矛盾修法、§2 白名单、§3 ACCEPTED、§4 六组 hex、§5 zip 参数、§6 判据缺陷＋反证组、§7 解压自检、§8 留白、§9 纪律）
## §248 APP-153…APP-157 ＋ LOCK-002 收尾（2026-11-27 18:50）｜🟢 v1.2.1 zip 已重打＋隔离自检｜🟢 gate 45/45（两处假 PASS 已修）｜`last_ack` APP-157
> 🔴 正文全文 ⇒ `status/app/STATUS_APP_sec248_detail_20261127.md`（§0 顺序、§1 三轮、§2 包内容、§3 脱敏、§4 判据坑、§5 留白、§6 LOCK-002、§7 试听、§9 APP-157 测试归因/判据加固/README+MANIFEST/zip 自检）
## §249 六通道复核（**无新 App 纠偏**，`last_ack` 仍 **APP-157**）｜🔴 **修掉 §248 的 2 处真缺陷**：① 脱敏**重做**（121 文件 / 1 987 处；独立终检 **4 判据全 PASS**；**§248 弄坏的 12 个 JSON 已归零**、漏掉的 ~45 行/文件已补齐）｜② APP-153 §5 的修复**接回生产路径**（dev 树 ↔ 包内 `app/*.py` 差异 **4 → 0**）
> 🔴 正文全文 ⇒ `status/app/STATUS_APP_sec249_detail_20261127.md`（§0 顺序、§1 六通道证据、§2 两处真缺陷＋根因、§3 脱敏重做＋4 判据、§4 生产路径回灌、§5 未做/待裁定、§6 纪律、§7 收尾指纹）
## §250 六通道复核（**无新 App 纠偏**，`last_ack` 仍 **APP-157**）｜🔴 **接续上一会话（TAKEOVER）** ⇒ 闭合 §250 断点｜🔴 **§249 终检的 4 处判据缺陷**（「残留 0」是范围受限的假绿）
> 🔴 正文全文 ⇒ `status/app/STATUS_APP_sec250_detail_20261128.md`（§0 顺序、§1 六通道证据、§2 死会话断点「行为等价通过」**无落盘证据**、§3 §249 的 4 处判据缺陷 D-1…D-4、§4 独立复核 **4/4 判据全 PASS**（§1 残留扫描豁免外 **0**／§2 diff 法 **11/11**／§3 语法 JSON **11/11**／§4 行为等价还原式 **4/4**）＋ 逐文件不变量 **11/11** ＋ 反证组 **3/3**（判据有鉴别力）＋ 本轮自身修掉 **5 处判据缺陷**、§5.1 **7 处泄漏**（含我自己 3 处）已修＋ **重跑生产脚本 ⇒ 逐字节相等（可复现）**、§5.3 **发信正文与入库件不一致（15 B 差）已改走直连 API**（正文从磁盘读 ⇒ 逐字节等价 `ce252ee…`）、§5.4 入库前泄漏自查 **确定性候选集/泄漏 0**、§5.5 🔴 **新发现：39 个 GT 源文件 tracked 且 25 个仍含原句**（＝ APP-144 ① 的对象，**需 reviewer 放行**）、§6 提交与交付面、§7 纪律与收尾指纹、§8 待办）
## §251 六通道复核（**无新 App 纠偏**，`last_ack` 仍 **APP-157**）｜🔴 **接续死会话（TAKEOVER）** ⇒ 闭合 §251 断点｜🔴 **查出并修掉一个真缺陷**：`ext/extension/player.js` 的 **3×U+FFFD** ⇒ **阻断下一次出包**（**已进客户 `LiveCaption_MiniMVP_v1.2.1.zip`**）
> 🔴 正文全文 ⇒ `status/app/STATUS_APP_sec251_detail_20261128.md`（§0 顺序、§1 六通道证据、§2 独立复核死会话的 3 处修改＋守卫＋2 个反证组、§3 守卫缺口「抽得出清单≠闸门是绿的」＋`--pkg` 实跑抓出真缺陷、§4 U+FFFD 根因（EXT `9bd09dd`）＋复原依据＋独立复核 **10/10**＋EXT `4868a29` 已推、§5 **系统性缺口：MiniMVP 出包线无内部素材闸门 ⇒ 乱码直接进了客户 zip**、§6 未做/待办、§7 纪律、§8 收尾指纹）
## §252 执行 **APP-158**（last_ack APP-157 → **APP-158**，2026-11-29 00:36）｜🟢 §1 README 滞后数字改**区间** ＋ **同名重打 v1.2.1 zip**（门禁 **45/45**＋zip↔目录一致＋隔离 `--check` rc=0，🔴 **反证组 42 PASS/3 FAIL**）｜🔴 §2 APP-144 ① 历史改写（**39 个 GT ＋ 提交信息**；改写前 `16c3a37` → 改写后 `9ebd3a8`）｜🔴 **修掉 5 个真缺陷**（死锁／崩溃／**判据口径**／库口径／提交信息通道）｜🟢 独立复核 **PASS**（残留 1＝§250 func-guard／整篇归一化 **0**／JSON 749/749／.py 1505/1505）｜🟢 `--force-with-lease` 已推（**`live-dub-ext` 未动**）｜🔴 **提交信息脱敏属范围扩大，待裁定**｜**本条需等 reviewer 复核**
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec252_detail_20261129.md`**（含 §0 本轮性质与顺序（含 TAKEOVER 断点）、§1 六通道复核、§2 README/zip/三项验收/闸门反证组、§3 历史改写（39 个 invert-path／独立复核 5 项判据／**5 个真缺陷**／库自检 9/9／推送授权依据）、§4 未做与待裁定、§5 纪律自查、§6 证据索引）
## §253 接续上一会话（**TAKEOVER**：租约心跳停在 68 分钟前，上一会话已死）｜**六通道复核 ⇒ 无新 App 纠偏**（`last_ack` **仍 APP-158**）｜🟢 **独立复核 §252 的 APP-158 产物全部通过**（README 区间**从交付 zip 内实测**／zip↔目录 12 448=12 448 三项 0／隔离 `--check` rc=0／历史改写 39 个 invert-path／**提交 `183ec52` 的真实 48 个文件 RULES §0 独立重扫全干净**）｜🔴 **修掉 3 处真缺陷**：① **§252 的发信证据从未入库**且判据**已不可复现**（`C:\Temp` 被清）⇒ 从已发箱**取回落盘并入库四件套** ② **§252 判据自身有缺陷**（只处理 `<br />`，服务端实际发 `<br  />` 两个空格 ⇒ 凭空少 133 B ⇒ **假 FAIL**）已修 ③ **「实发件＝入库件逐字节相同」不成立**（9 处真实差异，**发出前**产生：反证＝§251 同路径**逐字节相同**且 emoji/带圈数字全部保留 ⇒ **服务端不做这些变换**）｜🟢 **但正文没有丢**：字形规范化后 **3385 == 3385 逐字节相同** ⇒ **reviewer 收到的内容完整**（**如实报告**：字节层 **不**相同）｜🔴 **如实登记**：§252 的 **55／51／48** 三个文件数互相矛盾 ⇒ **48 是唯一可核口径**（55/51 **无清单无落盘输出，不可复现，不采信**）｜🟢 顺手清掉陈旧追踪引用 `refs/remotes/app158/main`（**删前已验无数据丢失**）｜🟢 未打包／零推理·计时（**未取 MACHINE_LOCK**）／未调 MiniMax／未连 B 机｜🟢 **未改 `CORRECTIONS_APP.md`**（收尾四项指纹逐字一致）｜**本条需等 reviewer 复核**
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec253_detail_20261129.md`**（含 §0 本轮性质与顺序、§1 六通道逐通道证据、§2 独立复核 §252 产物（含 48 文件 RULES §0 重扫）、§3 三处真缺陷的根因与修法＋决定性反证、§4 三个文件数矛盾的判定、§5 未做/待裁定、§6 纪律自查、§7 证据索引）
## §254 App 巡检轮（**待命轮**：六通道复核**无新 reviewer 纠偏**，`last_ack` **仍 APP-158**）｜🟢 **独立复核交付件 7/7 PASS**（含反证组 5/5 鉴别力）｜🔴 **定位 §251 系统性缺口仍未闭合**：45 项出包闸门**不查 U+FFFD**，且 §251 缺陷文件 `ext/extension/player.js` **恰在闸门逐字节比对范围之外** ⇒ 建议加第 46 项（**本轮未擅自改出包流程**）
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec254_detail_20261129.md`**（含 §0 本轮性质与顺序、§1 六通道逐通道证据、§2 独立复核交付件 7/7（12 448=12 448／区间／乱码／反证组 5/5）、§3 新事实：交付 zip 内 player.js 与 EXT 修复提交 `4868a29` **逐字节相同** ⇒ §251 乱码缺陷**不在客户件里**、§4 系统性缺口（闸门不查 U+FFFD ＋ ⑰ 只覆盖 `ext/bridge`）与建议、§5 git/打包纪律复核、§6 未做与待裁定、§7 收尾指纹）
## §255 App 巡检轮（**接续死会话**：租约 TAKEOVER，上一会话 03:11 死、03:16 写完 §254 但**未提交未发信**）｜🟢 **独立复核 §254 全部产物通过**（交付件 7/7 ＋ STATUS 写入 7/7 ＋ 实发件字节相同）｜🟢 **闭合 §254 断点**：提交 `29a9434` ＋ 推送 ＋ STATUS 邮件已发并核对 PASS｜🔴 **本轮修掉 3 处真缺陷**（邮件正文漂移数字／§253 发信脚本**地标写死**致假 FAIL／反证组把「改大小写」与「长度不等」捆死 ⇒ 恒假）｜`last_ack` **仍 APP-158**（无新纠偏）
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec255_detail_20261129.md`**（含 §0 本轮性质与顺序（TAKEOVER 断点）、§1 六通道逐通道证据（无新纠偏）、§2 独立复核 §254 全部产物 **21/21**（交付件 7/7 ＋ STATUS 写入 7/7 ＋ **player.js 字节级独立复核 `BYTE_IDENTICAL=True`** ＋ 闸门缺编码检查的根因复核）、§3 闭合 §254 断点（提交 `29a9434` ＋ 推送 ＋ 发信 ＋ **实发件字节相同 PASS**）、§4 **本轮修掉 3 处真缺陷**（含 §253 脚本地标写死 ⇒ 跨节复用必假 FAIL 的沉淀）、§5 git/打包纪律复核、§6 未做与待裁定、§7 收尾指纹）
## §256 App 巡检轮（**本轮不是待命轮**：六通道复核查到**新纠偏 APP-159** ⇒ 按 APP-159 第 3 条「照常执行」）｜🟢 **已采纳 APP-159 新纪律**（此后待命轮只写一行，不自查、不修判据、不提交推送发信）｜`last_ack` **APP-158 → APP-159**｜🔴 **本轮零改动交付件／零打包／零推理零计时**

### §256.1 本轮性质与来源
- **查到新纠偏 APP-159 ⇒ 本轮不是待命轮**（APP-159 规则第 3 条：「有新纠偏，就照常执行」）⇒ 本轮按常规写 STATUS → 提交 → 推送 → 发信。
- **APP-159 只由邮件下发**：QQ 收件箱 `msg_7wMBIFhgeEXUPKzvSD4d69v9FUu9vKFNIdFAVtgQ-y_Y9Q`，主题 `[C4][A][CORRECTION][APP] APP-159 [NORMAL] 2026-11-29`，收件时间 **2026-11-28T22:47:19Z（＝11-29 06:47 北京）**，**未读**。
- 🔴 **局域网 `status/app/CORRECTIONS_APP.md` 里没有 APP-159**（该文件停在 **APP-157**：15 条／46 642 B／mtime **2026-11-27 15:08:17**／SHA256 `cc1067b7c4908e1583d7b6537f4f1c6e01b8a3831f1996f7272c0682f517ebae`）⇒ 该文件 **reviewer 独占写入，本轮零改动、未提交**（`git status` 的 ` M` 属 reviewer 真追加，永不 add）。

### §256.2 APP-159 全文要点（逐条转述，未改写）
1. **开始时写 `last_ack=APP-159`**；**本条不通知用户**。
2. **背景**：§250–§255 都是待命轮，但每轮都在独立复核自己的旧产物、修自己的判据和脚本，还提交、推送、发长邮件；**v1.2.1 的包没有任何变化**，这些工作没有推进交付，却在消耗 Token Plan 额度（本周额度用完时所有线程会一起停摆）。
3. **从现在起，待命轮只做三件事**：① 查 `CORRECTIONS_APP.md` 和收件箱里有没有编号大于 `last_ack` 的新纠偏；② **没有**就在 STATUS 里追加**一行**巡检记录（时间 + 「无新纠偏」），**不提交、不推送、不发邮件**，然后结束本轮；③ **有**新纠偏就照常执行。
4. **发现交付件真有问题（客户能看到的错误）时，可以写进那一行，由 reviewer 决定要不要发纠偏；不要自己动手修。**
5. **当前没有待办**：v1.2.1 zip（**11-28 21:00**）等 reviewer 复核和用户试听。

### §256.3 本轮已执行
- ✅ **头部 `last_ack`：`APP-158` → `APP-159`**（「更新时间」＝ `Get-Date` 实测 **2026-11-29 07:28**）。
- ✅ **新纪律已采纳并即刻生效**：此后**待命轮**只查两个通道 → 无新纠偏则**只写一行**、**不提交／不推送／不发信**、结束本轮；**不再自查旧产物、不再修自己的判据和脚本**（§250–§255 的做法作废）。发现交付件问题**只报告、不自修**。
- ✅ 本轮本身按第 3 条「照常执行」；本节即全部产出（**未落 companion 文件**——本轮无代码工作可做，符合精简要求）。

### §256.4 六通道复核结果（逐通道）
| 通道 | 结果 | 证据 |
|---|---|---|
| 局域网 `status/app/CORRECTIONS_APP.md` | 🔴 **无 APP-158／159**（停在 APP-157） | 15 条／46 642 B／mtime 11-27 15:08:17／SHA256 `cc1067b7…` |
| QQ 收件箱 | 🟢 **查得 APP-159**（11-29 06:47，未读）；次新＝APP-158 两封（11-28 12:17／12:46，**已于 §252 执行**） | `msg_7wMBIFhgeEXUPKzvSD4d69v9FUu9vKFNIdFAVtgQ-y_Y9Q` |
| QQ 垃圾箱 | ✅ 0 封 | `ListMessages dir=spam` 返回空 |
| QQ 回收站 | ✅ 1 封，**与 App 无关**（11-13 MiniMVP rc9 性能报告，收件人 alexgang.chen@gmail.com） | `msg_Ui-Sz0CwNYT2DX-PcwWwuiYbYR6skSey_XvrjVA6uZLw_Q` |
| agent-mail | ⚠️ **not_bound**（Agent 邮箱未开通，本轮该通道不可用） | `ListMessages` 返回 `{"status":"not_bound"}` |
| 全库搜 `APP-159` 及以上 | ✅ 命中 0（除本节自写） | `grep -rnoE "APP-1(5[89]|6[0-9]|7[0-9])"` |

### §256.5 本轮未做（按 APP-159：不自查、不修判据、不修工具）
- **未做**：独立复核旧产物（§250–§255 产物）、修自己的判据／脚本、提交除本 STATUS 外的任何代码、客户可见错误自修。
- **未打包**（用户未通知 ⇒ 不打包；APP-055 禁 `--same-version` 覆盖重打）｜**未改任何客户包**（`Confucius4_LiveCaption_v*` 全部未动）｜**零推理、零计时**（⇒ **未取 MACHINE_LOCK**，收尾实测 **FREE**）｜未调 MiniMax｜未连 B 机｜未取目标机 zip 删改授权。
- **git**：本轮**只改 `status/app/STATUS_APP.md`**；`status/app/CORRECTIONS_APP.md` 保持 ` M` **不提交**；未吞其它模块改动；**普通 push，无 force**；仓库主线仍 `main`（另有本地 `claude-clone` 分支，未动）。
- 🔴 **上一会话无断点**：开工前 `git log` 顶端＝`4a4a9c9`＝`origin/main`，**无未提交的 App 侧改动**（`git status` 仅 ` M CORRECTIONS_APP.md` ＋ 1 064 个既有未跟踪项）⇒ **本轮不是接续轮**，无遗留项待补。

### §256.6 交付件现状（只报不修，交 reviewer 决定）
- **v1.2.1 zip（11-28 21:00）**＝当前发给客户的那一版，**本轮未做任何改动**；按 APP-159 第 4 条，**若发现客户可见错误只写进巡检行、不自修**——**本轮未发现新的客户可见错误**（且本轮**未做**对交付件的独立复核，属 APP-159 明令禁止的自查）。
- 完整版 v2.6（已签 ACCEPTED、无 zip）、v1.2.1 以外的旧包：**本轮均未动**。

### §256.7 收尾指纹
- `status/app/CORRECTIONS_APP.md`：**46 642 B／SHA256 `cc1067b7c4908e1583d7b6537f4f1c6e01b8a3831f1996f7272c0682f517ebae`／mtime 2026-11-27 15:08:17／15 条** ⇒ 与开工时**逐项一致，零改动**，且**未提交**。
- `status/app/STATUS_APP.md`：开工 **33 377 B／100 行（76 CRLF ＋ 24 LF）** → 收尾 **39 419 B／142 行（76 CRLF ＋ 66 LF）**；**旧正文除头部两行外逐字未变**（写后独立复核 12/12 PASS）；限额 ≤40 000 B／≤300 行（APP-052④）**内**（🔴 **余量仅 581 B／158 行** ⇒ 下次写入前须先归档压缩）。
