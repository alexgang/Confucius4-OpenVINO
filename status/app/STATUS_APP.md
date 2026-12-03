# STATUS_APP

last_ack: APP-169（＋LOCK-002）
更新时间: 2026-12-04 03:02:39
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
## ── §228─§266（本批 20 节（含 §257─§262 批量指针行）｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec228_266_detail_20261201.md`）
## §267 执行 **APP-164**（接续死会话，`last_ack` APP-163 → **APP-164**，2026-12-02 09:21）｜🔴 **3 个 FAIL 全是判据缺陷（非真泄漏）**（CE 探针取 274 字符键的前 60 字符 ⇒ 恒 0；V5a 把 tree 对象（目录）也算进比对 ⇒ 14 条目录误判；V6b 在**无 remote 的 clone** 里查远端 ⇒ `now=None`）⇒ 修判据并**各加一个反向对照** ⇒ 重跑 **19 PASS / 0 FAIL**｜🟢 §2 二次改写**已推送**：改写前 `e4579317` → 改写后 **`56d71d0b`**（585 提交不变；`--force-with-lease` 只推 `refs/heads/main`；`live-dub-ext` 远端 `62d80e9` **逐字节未变**）｜🟢 §1 同步按 **APP-164 §1** 新顺序做完（**22 PASS / 0 FAIL**）：HEAD == origin/main == `56d71d0b`、**无悬空提交**、`status/asr/` 未代提、`CORRECTIONS_APP.md` SHA 逐字节未变、9 个 invert-paths 残留已移出工作树｜🟢 §3 词表 2 396 条（仓外 `shared/redact/meeting_phrases.txt`）＋**修掉真缺陷**：`load_corpus()` 未归一**键** ⇒ 含空格短语**永不命中**（实测 2 129/2 396 条失效 ⇒ 闸门检出被削 ~89 %）｜🟢 §4 撤回 `app161_ext_load_sampler.py`（**从未入任何提交**，已可逆移仓外）｜🟢 §5 sp8 的 EXT **实测 25/25 与 v0.4.25(`4868a29`) 逐字节一致**、与 sp7 零差异、未混入 v0.4.28｜🔴 **待 reviewer 裁定**：词表改严格字面口径 ⇒ 旧口径下 14 个「技术标识符假阳性」不再算命中
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec267_detail_20261202.md`**（含 §0 三个 FAIL 的逐条定性＋判据修法＋反向对照、§2 补扫/改写/推送/HEAD 层逐文件复核/JSON 合法性/路径闸全量、§1 同步 22 项验收、§3 词表与真缺陷、§4 撤回、§5 sp8 EXT 独立复核、待裁定项）

## §268 执行 **APP-165**（`last_ack` APP-164 → **APP-165**，2026-12-02 10:59）｜CLI 冷启动收尾与计数漏洞修复（§1）＋ 门禁脚本（§3）＋ 命名 v1.2.2（§4）｜🟡 §2 NPU 冷编译测量**脚本就绪但未启动**：机器锁 HELD（companion COMP-001）⇒ 按 APP-165 §5「排队即可」不抢锁
> 🔴 **§268 正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec268_269_detail_20261203.md`
## §269 执行 **APP-166**（`last_ack` APP-165 → **APP-166**，2026-12-02 10:59）｜§1 hook 修补（词表只从参考源 / `.tmp` 路径段 / 提交说明 / stdin refs / 解释器 fail-closed / 跟踪引用）＋ §2 sp9 源文件与闸门（🔴 只改源、不出包）
> 🔴 **§269 正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec268_269_detail_20261203.md`
## §270 待命轮巡检（2026-12-02 12:07:51）
2026-12-02 12:07:51 · **无新纠偏**（last_ack 仍 APP-166）：局域网 CORRECTIONS_APP.md 22 条/max APP-166/SHA f4f777a2…dcafc7/68 794 B/mtime 12-02 10:34:37，与开工基线逐字一致；QQ 收件箱 [CORRECTION][APP] 最新仍 APP-159、APP-16x 检索 0、垃圾箱与回收站 0；agent-mail not_bound；根 CORRECTIONS.md max C-131 且无 APP 条目；全仓无 APP-167+。按 APP-159 只追加本行：未提交、未推送、未发信；未打包、未改客户包、未取 MACHINE_LOCK。本条已完成（待命轮）。

## §271 待命轮巡检（2026-12-02 13:10:17）
2026-12-02 13:10:17 · **无新纠偏**（last_ack 仍 APP-166）：局域网 CORRECTIONS_APP.md 22 条/max APP-166/SHA f4f777a2…dcafc7/68 794 B/mtime 12-02 10:34:37，开工与收尾一致（只读未改）；QQ 收件箱 [CORRECTION][APP] 最新仍 APP-159，APP-16x 检索 0、垃圾箱 0、回收站 1（11-13 无关），最新 11:51 来信为 ASR-070 自报、非 App 纠偏；agent-mail not_bound；根 CORRECTIONS.md max C-131 无 APP 条目；全仓 APP-167+ 命中均为历史否定式表述与 win_capture.py 旧注释。按 APP-159 只追加本行：未提交、未推送、未发信；未打包、未改客户包、未取 MACHINE_LOCK。本条已完成（待命轮）。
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
## §273 执行 **APP-168 + APP-169**（`last_ack` APP-167 → **APP-169**，2026-12-03 13:25）｜v2.7 完整版目录（只出目录，不打 zip）＋ 桌面快捷方式改指 v2.7 ＋ SoX 入包 ＋ hook 按路径拦 results 产物
- **§273 正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec273_20261203.md`（19101 B／块 SHA256 `61961b8e5fc7d71e8d98b574724c050d5f992d19384cf95ebcbb4dc346c4d496`）；本节要点：v2.7 完整版目录已出（只出目录未打 zip、MT 只带 MT3、EXT v0.4.29、SoX 已入包）、桌面两个快捷方式已改指 v2.7（COM 读回 2/2）、Edge 扩展路径需用户自行改到 `…\v2.7\ext\extension`、App `--check` 与 CLI 冷/暖（277.8 s／11.0 s，15 句 0 失败 0 静音）与桥接冷/暖（56.54 s／17.57 s，EXT v0.4.29、MT3、无 SoX 报错）**全部 PASS**、hook 路径闸 24/24、待删 39 个文件**只列不删**；🔴 三件待 reviewer 裁定：EXT 提交版缺 `_bootstrap_bridge_layout`（客户双击起不来）、39 个待删文件待用户确认、Edge 扩展路径待用户改。
## §274 待命轮续接（2026-12-03 16:18–16:31）｜接续死会话并补发 §273 STATUS 邮件；本轮无新纠偏
- **§274 正文已落 companion** ⇒ `status/app/STATUS_APP_sec274_20261203.md`；本节要点：本轮 **无新纠偏**（六通道全查：LAN max APP-169／QQ `[APP]` 最新仍 APP-159／垃圾箱 0／全仓 `APP-17x` 命中 0）⇒ `last_ack` **保持 APP-169 不变**；上一会话（token `21db1ee1`，note「已提交 a3cb0be9，准备发 STATUS 邮件」，心跳停 175 min 前）**在提交之后、发信之前死亡** ⇒ 按 APP-056 TAKEOVER 接手，**从断点继续、未重做任何已完成动作**；🔴 本轮唯一缺口＝**补发 §273 STATUS 邮件**（正文从磁盘读、无人工转写 ⇒ 实发 SHA256 `1f7cfd069e033a19…`／14 685 B，msg `msg_JL6X7X4UdL5ojBTcyAJKsgh_gC3cb-qCU2XfKGb4hh0Grw`，16:28:56 发出）⇒ **取回核对 27 PASS / 0 FAIL**（layer1 正文等价 **True**／layer2 字节相同 **False**，服务端 HTML 存储 ⇒ **layer2 只作观测不作判据**）；反证组真改服务端原文尾地标 ⇒ 判据**立刻翻 FAIL**（有鉴别力）；🟢 发信前对 §273 关键断言做 **8 项独立复核全 ✅**（v2.7 目录 24 G／EXT 两处均 0.4.29／models/mt 仅 mt3-int8sym-cw-q／SoX 已入包／包内 ACCEPTED 命中 0／快捷方式 2/2 in_v27／待删 39 个／纠偏文件只读未改）；🔴 本轮自查抓到 **1 个判据设计错误**（初版把「layer2 字节相同」当闸门 ⇒ 必然假 FAIL，已按 §267 口径改为观测项）⇒ **判据缺陷，非产品缺陷**；本轮**未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK**、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动。

## §275–§278（本批 4 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec275_278_detail_20261203.md`（**8505 B**／正文块 SHA256 `1325ec71b7b25c5c`））｜活文档留此指针行
## §279–§281（本批 3 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec279_281_detail_20261204.md`（**8340 B**／文件 SHA256 `b4a993443b97b063`／正文块 SHA256 `1e9d0b32c5c56452`））｜活文档留此指针行

## §282–§284（本批 3 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec282_284_detail_20261204.md`（**8149 B**／文件 SHA256 `0ef8a82a23061b94`／正文块 SHA256 `10b65e9c2a6f6733`））｜活文档留此指针行

## §285 待命轮巡检（2026-12-04 03:00:44）
2026-12-04 03:00:44 · **无新纠偏**（last_ack 仍 **APP-169**）｜六通道：LAN `CORRECTIONS_APP.md` 25 条/max APP-169/SHA `0cd7afbb95d9c74d…`/76985 B/mtime 2026-12-03 09:33:33（**开工与收尾四项指纹逐字节一致**⇒只读未改、reviewer 未追加）；QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28）、`APP-17x`/`APP-170` 检索 0 命中、垃圾箱 0、回收站 1 封（11-13 非 App）、收件箱最新 12-03 [NAS]/[FQ]（非 App）；agent-mail 实测返回 `not_bound`（会话头部标签称 connected 但实际未开通）；根 `status/CORRECTIONS.md` max C-131 无 APP 条目；ASR max ASR-071、LFM max LFM-011、EXT max EXT-045（mtime 11-20）均非本模块；全仓 `APP-1(7[0-9]|8[0-9])` 命中仅 `results/app/win_capture.py:49` 旧注释「APP-178」（10-31，别的模块编号）⇒**无新编号**。
- **只读状态**：主仓 HEAD==origin/main==`2db8e964`（分支 main，0	0）；EXT 仓 HEAD `4d5bf127`、工作树 dirty（M tools/ext_launcher.py；M tools/start_bridge_dev.cmd）；客户包 `Confucius4_LiveCaption_v2.7` 目录 mtime 2026-12-03 11:46:13（`app/` 2026-12-03 10:47:10、`ext/` 2026-12-03 11:45:36，**本轮 0 改动，只读**），**v2.7 zip 存在=False、`ACCEPTED.json` 存在=False；v2.6 未动；`tools/sox-14.4.2` 存在=True。
- **待裁定 4 项（同 §282/§284，本轮未变）**：① EXT 提交版缺 `_bootstrap_bridge_layout`（`git show HEAD:tools/ext_launcher.py` 命中 **0** 次，工作树版本命中 2 次，→ 客户双击快捷方式起不来，交 reviewer 提交）；② 39 个待删文件（`results/app/app270_pending_deletions.json` 的 `count` 字段）待用户确认后 `git rm`；③ Edge 扩展路径待用户在 `chrome://extensions` 改到 `…\Confucius4_LiveCaption_v2.7\ext\extension`；④ EXT 工作树 dirty（`tools/ext_launcher.py`、`tools/start_bridge_dev.cmd`）交 reviewer 提交。
- **客户包内遗留文件（只读观察，本轮未动）**：`Confucius4_LiveCaption_v2.7/.tmp_e2e_bridge.pid` 内容 pid=1344，该进程存活=False（为残留的 pid 文件，**本轮不删不改**）。
- **本轮附带动作（因活文档逼近 40 000 B 上限，APP-052④）**：开工时 `status/app/STATUS_APP.md` 已 **39947 B**（仅剩 53 B 余量），追加 §285 将越限 ⇒ 按既有压缩口径把 **§282–§284（本批 3 节待命轮）标题行＋正文整块逐字归档** ⇒ `status/app/STATUS_APP_sec282_284_detail_20261204.md`（**1 个文件**／**8149 B**／文件 SHA256 `0ef8a82a23061b94`／正文块 SHA256 `10b65e9c2a6f6733`），活文档原处**只留 1 行指针**；归档块为**原文逐字副本**（未改一字），已做**反向还原证明**（在**已写入的字节**上剥掉新块＋指针行、把归档块接回原位、还原头部时间戳 ⇒ 还原字节 == 追加前基线）。
- **入库决策（§222：STATUS 引用的 companion 必须入库）**：本节引用了 companion 的 SHA ⇒ 无论待命轮口径如何，**本轮必须提交**这几个文件（`status/app/STATUS_APP.md`＋新 companion＋`.gitattributes`（新增 companion 的 `-text` 规则）＋本轮写入脚本）**并推送 main**（普通 push，不 force）；**提交号与推送结果见 §286**（写完即提交，号后补）；**不涉及产品代码、客户包、EXT 仓库**。
- **纪律**：按 APP-159 待命轮口径，本轮**未发信**；未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK（`shared/MACHINE_LOCK` 存在=False，即存在=未取）、未碰 EXT 仓库工作树、未 force push、**未提交 `CORRECTIONS_APP.md`**（其工作树 ` M` 为 reviewer 追加，保持原样）、未吞 ASR 改动（`status/asr/STATUS_ASR.md` 的 ` M` 未 add）；未跑推理·测速、未调 MiniMax。
本条已完成（待命轮）。

## §286 待命轮收尾：§285 的提交号与推送结果（2026-12-04 03:02:39）
2026-12-04 03:02:39 · **§285 的入库决策已执行**（本节仅补写§285 里承诺的「提交号与推送结果见 §286」，**不改§285 的任何字**，且**不撤回§285 的任何结论**）。
- **提交**：`facd9af6d9abfb5f2d31e6383b7cb43964e8364c`（main），已推送；`origin/main` == `HEAD` == `facd9af6`（ahead/behind 0/0）；提交信息 = facd9af6 App sec285: standby round (no new corrections, last_ack=APP-169) + archive sec282-284 companion |  .gitattributes |  2 + |  live_caption/_app285_verify.py |  101 ++++++ |  live_caption/_app285_write_status.py |  286 +++++++++++++ |  status/app/STATUS_APP.md |  15 +- |  status/app/STATUS_APP_sec282_284_detail_20261204.md |  27 ++ | 5 files changed, 508 insertions(+), 23 deletions(-)
- **本次入库的 5 个文件（逐文件，无通配符）**：`status/app/STATUS_APP.md`（36 527 B）、`status/app/STATUS_APP_sec282_284_detail_20261204.md`（8 149 B）、`.gitattributes`（3 409 B；新增 companion 的 `-text` 规则）、`live_caption/_app285_write_status.py`、`live_caption/_app285_verify.py`。
- **入库完整性（§222）**：提交前逐文件核 **入库 blob == 磁盘字节**（`git rev-parse :f` vs `git hash-object f`）**5/5 SAME**；推送后从 **committed blob** 读回复核，`STATUS_APP.md` 36 527 B、companion 8 149 B（从提交 blob 读出仍为 8 149 B）、`.gitattributes` 均与磁盘**逐字节相同**；companion 入库 blob 为 **LF only（CRLF 0）**→ 与磁盘一致。
- **一个已修正的待交结论**（不影响本轮判定，但记下以免重复）：`git check-attr text -- status/app/STATUS_APP_sec282_284_detail_20261204.md` 首次返回 **`text: unspecified`**（刚加的 `.gitattributes` 只写了注释行、**就漏了路径规则行**）⇒ 补上 `/status/app/STATUS_APP_sec282_284_detail_20261204.md -text` 后重跑变为 **`text: unset`**（与既有 companion 一致）；当时 blob 与磁盘仍一致（因新文件未被 git 触发），但**若不补这行，跨 clone 时会被行尾转换而与磁盘 SHA 对不上**→ 已在提交前修正，最终 `.gitattributes` 相对上一个提交仅多 2 行（注释行＋规则行）。
- **入库守卫（本地 hook）**：pre-commit 与 pre-push 均通过：闸A 路径拦截 **0**、闸B 内容命中 **0**（提交前扫 5 个 blob；推送时扫 5 个 blob；推送范围 `origin/main..HEAD` ＝1 个提交）。
- **本轮未做**：**未发信**（APP-159 待命轮口径）；未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK、未碰 EXT 仓库工作树、未 force push（普通 push）、**未提交 `CORRECTIONS_APP.md`**（其工作树 ` M` 仍为 reviewer 追加，保持原样）、未吞 ASR 改动（`status/asr/STATUS_ASR.md` 的 ` M` 仍未 add）；未跑推理·测速、未调 MiniMax。
- **收尾复核一致性**：收尾复测 `status/app/CORRECTIONS_APP.md` SHA `0cd7afbb95d9c74d…` / 76 985 B / 25 条 / max APP-169，**与开工时逐字节一致** ⇒ 只读未改，本轮 reviewer 未追加条目。
- **本节自身的入库**：§286 体积小，本轮以**另一个提交**存入（不引用自身提交号，避免自引用）；该提交号写入 Automation 记忆，**不再反写 §286**（避免无限递归）。
本条已完成（待命轮收尾）。
