# STATUS_APP

last_ack: APP-171（＋LOCK-002）
更新时间: 2026-12-06 19:43:25
**Special MVP 已出包（§195）**，**目标机拷贝已实际完成（§197）**：用户 22:31 补的凭据 → **SSH 认证通过** → 大文件弃用 SFTP（实测 0.3 MB/s）改走 **HTTP(range)+curl（73.0 MB/s / 3 min 06 s）** → zip **14 244 490 059 B** 已落到目标机 `C:\Users\63446\Desktop\`（**大小与源逐字节相等**）⇒ 🔴 **两端 SHA256 对账被目标机 AV 独占锁挡住（ERROR_SHARING_VIOLATION）⇒ 只报「大小一致」，不报「SHA 一致」**（🔴 11-17 23:10 实测：后台重试循环**已停止**——`_app547_hash_retry.py` 上限 60 次×45 s（约 11-13 23:32 到期）且证据 json **无 `hash_retry_log`** ⇒ 未写回；当前**无 python/curl/ssh 进程、无计划任务** ⇒ **两端 SHA256 仍未对账**；且该脚本 HOST 仍写 **.194 旧地址** ⇒ 续跑须先改 **.206**）
🔴 **待用户：⓿ 目标机地址已变为 `192.168.2.206`**（用户 11-14 15:45 确认；`.194` 是旧记录）｜**APP-109 ④ 仍然有效**：**不连接 B 机、不拷贝、不做 SHA 对账**｜① 是否授权删目标机上的 zip**（目标机 C: 仅 **1.55 GiB** 可用 ⇒ zip 13.27 GiB ＋ 解压 13.25 GiB ⇒ **删 zip 才能解压运行**；删除属破坏性 ⇒ 本轮**未删**）｜② **待目标机实机 `--check`**（RTX 4050 Laptop **sm_89 / 6 GB** vs 包内验收基线 **sm_120** ⇒ 不可外推）｜③ **OPEN-1** 长跑退出码 3221226505 待定位｜🔴 **本轮新事实（§218）：A 机已离开 `192.168.2.0/24`**（现 `10.188.194.152/21`，SSID `EmployeeHotspot`，网关 `10.188.192.1`，**路由表无 `192.168.2.0/24` 条目**）⇒ **目标机三件套（①删 zip 授权／②实机 `--check`／③两端 SHA256 对账）多一道前置条件：A 机须回到可达该网段的网络**（且 `_app547_hash_retry.py` 的 HOST 仍写 **.194**，须先改 **.206**）｜沿用未变：**CUDA TTS 音质/音色**待回转写、**TTS 首启 58.7 s** 是否可接受、10 个带 APP-086·2a 缺陷包作废还是标注、完整版 v2.5 何时打、EXT 换嵌通知
已压缩: 压缩索引（旧正文逐字归档）⇒ `status/archive/STATUS_APP_compress_index_upto_20261107.md`；限额 ≤40000 B / ≤300 行（APP-052④）｜**§166／§135–§140 摘要／关键数字表／§167／§168／§178–§180／§141–§160／§171–§180／§170+§183／§186+§187／「最近更新」5 条／§188／§189／§190 压缩条目已整块逐字归档** ⇒ `status/archive/STATUS_APP_compress_index_upto_20261113.md`（块 SHA256 `819c951a0203811670403e34140fb239a59cd98d6bb262399af0ff4ef9485dbb`／2517 B）｜**§135–§140 标题块压缩**：标题行＋指针行整块逐字归档 ⇒ `status/archive/STATUS_APP_sec135_140_headers_20261113.md`（块 SHA256 `7a3e4ba75f5c030e339ae131ca06d2b7027a91086fda9113ed060dad6f29be75`）｜**「最近更新」较旧 1 条（2026-11-12 16:51:46「APP-105 执行完（rc10）」）整块逐字归档** ⇒ `status/archive/STATUS_APP_recent_updates_upto_20261112.md`（块 SHA256 `1d58e96d85cc862067351ba99bfb5bed3d9c0e3b9854c78a08d77e25aa58558b`）｜**§191 压缩**（2026-11-13）：§191 正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec191_20261113.md`（7823 B／正文块 SHA256 `7d9337297a92c7a99be00aaf2e4db862486eb31dc0d8172fe20f78189ea40161`）；活文档保留 §191 标题行 ＋ 1 行指针｜**§192 + §193 压缩**（2026-11-13）：两节正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec192_193_20261113.md`（**13729 B**／块 SHA256 `09efa039662f7c27a7812ab514d72895e634018458067c6b463ebbcad1b7b864`）；活文档保留 §192／§193 标题行 ＋ 1 行指针｜**§194 压缩**（2026-11-13）：正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec194_20261113.md`（**9087 B**／块 SHA256 `ed87dafbfaae247f94a69f535b5d297f3d62b1df99d06b380a239f98dcf811c7`）；活文档保留 §194 标题行 ＋ 1 行指针｜**§195 压缩**（2026-11-13）：正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec195_20261113.md`（正文块 7650 B／SHA256 `66d0b44c805585ba65ec73450d21e473b5472e41b39c70be7161edb6929396b1`）｜**§197+§198 压缩**（2026-11-13）：两节正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec197_198_20261113.md`（8717 B／块 SHA256 `ce563357566997e4482dcdf3daf6764c0a2fc30ea805962dd6367bc7f3d47f97`）；活文档保留 §197／§198 标题行 ＋ 1 行指针｜**§209+§210 压缩**（2026-11-16）：两节正文整块逐字归档 ⇒ `status/archive/STATUS_APP_sec209_210_20261116.md`（块 SHA256 `6bcc0223a8cf0637b2450ebe84cc6811e3d872d93861e015b4110fe9f430da3e`／7163 B）｜**§162–§169 标题行＋指针行已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec162_169_headers_20261120.md`（块 SHA256 `cc67a74c771917fe6be8044cc9375a75122463fb738c8ffe1eac4f7b236274ca`／3243 B）｜**§218 正文落 companion** ⇒ `status/app/STATUS_APP_sec218_detail_20261120.md`（17580 B／SHA `b942d07e…`）｜**§219 正文落 companion** ⇒ `status/app/STATUS_APP_sec219_detail_20261121.md`（17418 B／SHA `9c8c0bb0…`）｜**§291/§272 归档**（2026-12-06）⇒ `status/app/STATUS_APP_sec291_detail_20261206.md`（5561 B）＋ `status/app/STATUS_APP_sec272_detail_20261206.md`（7849 B）（**整块逐字归档**；**反向还原**＝与基线**逐字节相同**）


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
  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec272_detail_20261206.md`（7618 B／块 SHA256 `bf1365c20fd528376d7e689b337691e466a21051c911af839cf2851f37cdfeef`）｜活文档留此指针行
## §273 执行 **APP-168 + APP-169**（`last_ack` APP-167 → **APP-169**，2026-12-03 13:25）｜v2.7 完整版目录（只出目录，不打 zip）＋ 桌面快捷方式改指 v2.7 ＋ SoX 入包 ＋ hook 按路径拦 results 产物
- **§273 正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec273_20261203.md`（19101 B／块 SHA256 `61961b8e5fc7d71e8d98b574724c050d5f992d19384cf95ebcbb4dc346c4d496`）；本节要点：v2.7 完整版目录已出（只出目录未打 zip、MT 只带 MT3、EXT v0.4.29、SoX 已入包）、桌面两个快捷方式已改指 v2.7（COM 读回 2/2）、Edge 扩展路径需用户自行改到 `…\v2.7\ext\extension`、App `--check` 与 CLI 冷/暖（277.8 s／11.0 s，15 句 0 失败 0 静音）与桥接冷/暖（56.54 s／17.57 s，EXT v0.4.29、MT3、无 SoX 报错）**全部 PASS**、hook 路径闸 24/24、待删 39 个文件**只列不删**；🔴 三件待 reviewer 裁定：EXT 提交版缺 `_bootstrap_bridge_layout`（客户双击起不来）、39 个待删文件待用户确认、Edge 扩展路径待用户改。
## §274 待命轮续接（2026-12-03 16:18–16:31）｜接续死会话并补发 §273 STATUS 邮件；本轮无新纠偏
- **§274 正文已落 companion** ⇒ `status/app/STATUS_APP_sec274_20261203.md`；本节要点：本轮 **无新纠偏**（六通道全查：LAN max APP-169／QQ `[APP]` 最新仍 APP-159／垃圾箱 0／全仓 `APP-17x` 命中 0）⇒ `last_ack` **保持 APP-169 不变**；上一会话（token `21db1ee1`，note「已提交 a3cb0be9，准备发 STATUS 邮件」，心跳停 175 min 前）**在提交之后、发信之前死亡** ⇒ 按 APP-056 TAKEOVER 接手，**从断点继续、未重做任何已完成动作**；🔴 本轮唯一缺口＝**补发 §273 STATUS 邮件**（正文从磁盘读、无人工转写 ⇒ 实发 SHA256 `1f7cfd069e033a19…`／14 685 B，msg `msg_JL6X7X4UdL5ojBTcyAJKsgh_gC3cb-qCU2XfKGb4hh0Grw`，16:28:56 发出）⇒ **取回核对 27 PASS / 0 FAIL**（layer1 正文等价 **True**／layer2 字节相同 **False**，服务端 HTML 存储 ⇒ **layer2 只作观测不作判据**）；反证组真改服务端原文尾地标 ⇒ 判据**立刻翻 FAIL**（有鉴别力）；🟢 发信前对 §273 关键断言做 **8 项独立复核全 ✅**（v2.7 目录 24 G／EXT 两处均 0.4.29／models/mt 仅 mt3-int8sym-cw-q／SoX 已入包／包内 ACCEPTED 命中 0／快捷方式 2/2 in_v27／待删 39 个／纠偏文件只读未改）；🔴 本轮自查抓到 **1 个判据设计错误**（初版把「layer2 字节相同」当闸门 ⇒ 必然假 FAIL，已按 §267 口径改为观测项）⇒ **判据缺陷，非产品缺陷**；本轮**未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK**、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动。

## §275–§278（本批 4 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec275_278_detail_20261203.md`（**8505 B**／正文块 SHA256 `1325ec71b7b25c5c`））｜活文档留此指针行
## §279–§281（本批 3 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec279_281_detail_20261204.md`（**8340 B**／文件 SHA256 `b4a993443b97b063`／正文块 SHA256 `1e9d0b32c5c56452`））｜活文档留此指针行

## §282–§284（本批 3 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec282_284_detail_20261204.md`（**8149 B**／文件 SHA256 `0ef8a82a23061b94`／正文块 SHA256 `10b65e9c2a6f6733`））｜活文档留此指针行

## §285–§286（本批 2 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec285_286_detail_20261204.md`（**7886 B**／文件 SHA256 `bed42adb66c4b2db`／正文块 SHA256 `602e22371a1f6bee`））｜活文档留此指针行

## §287–§288（本批 2 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec287_288_detail_20261204.md`（**7368 B**／文件 SHA256 `13c1c0855c2db561`／正文块 SHA256 `b4025f5828e6096d`））｜活文档留此指针行
## §289–§290（本批 2 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec289_290_detail_20261204.md`（**7442 B**／文件 SHA256 `7eaa955466b499e2`／正文块 SHA256 `ea0cabe46425fbc6`））｜活文档留此指针行
## §291 待命轮巡检（2026-12-04 2026-12-04 08:51:29）
  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec291_detail_20261206.md`（5330 B／块 SHA256 `130cfaee9cf65c9c92835c78dc725c5b5c2da22e4fe45bcc3668286060397b2b`）｜活文档留此指针行
## §292 执行 **APP-170**（`last_ack` APP-169 → **APP-171**，2026-12-06 19:41）｜§1–§3 结果补写 ＋ §4 交付副本清理

### 0. 本轮指纹与通道

- **开工指纹**：`status/app/CORRECTIONS_APP.md` = **82 500 B**／SHA256 `b239ee4b8055f26e0e2815b3753b33e67b77ab540e41b44d178c1c9be8028bc7`／mtime **2026-12-04 10:54:28**／**27 条**（max **APP-171**）⇒ 逐字只读，**本轮未改一字**。
- **收尾复核**（见 §293 §0）：同口径重取 ⇒ 若有变化如实记录。
- **通道**：QQ 收件箱**无 reviewer 新邮件**（`APP-171` 检索 **0 命中**；收件箱最新 12-03 00:54Z 两封为 `[NAS]`/`[FQ]` 交接，**非 App 纠偏**）⇒ 纠偏只来自 LAN `CORRECTIONS_APP.md`（**APP-170 / APP-171**）。
- **租约**：`session_lease.py acquire app` ⇒ **TAKEOVER**（上轮 token `0a6c945e` 心跳停 75 min 前、进程已死）⇒ 本轮 token `82c4a167`，**从断点继续**（上轮已提交的 §1/§2/§3a 与 §3b 证据**未重做**）。

### 1. APP-170 §1（待命轮纪律）— ✅ 已完成

- **15 个待命轮状态脚本**已用**普通提交** `git rm` 删除（提交 `06b47eb4`，**未改写历史、未强推**）⇒ `git ls-files` 中已无这 15 个文件。
- 🔴 **撤回 §289 的错误结论**：§289 写的是「本轮**未提交、未推送**」，但实际有 **3 个提交**（`1fa84159` / `0fd8371c` / `3fcb3e76`）⇒ **该结论不成立，本条予以撤回**（§289 原正文逐字归档在 `status/app/STATUS_APP_sec289_290_detail_20261204.md`，**不改旧章节**）。
- **待命轮新纪律已入账**：无新纠偏 ⇒ **不提交、不推送、不报 SHA**、不跑测试、不占机器锁（APP-159）。

### 2. APP-170 §2（hook 路径闸改白名单）— ✅ 已完成（上一会话提交，本轮复核）

- 提交 `fa767c92`：`results/**` 下 `.json/.md/.txt` **默认拦截**，只有 `RESULTS_PATH_WHITELIST` 且 ≤ 64 KB 才放行（**白名单只豁免路径闸，不豁免内容闸**）；内容闸词表补**中文参考译文**（CJK 键 **0 → 384**）。
- **本轮复核**：闸门自检 14/14 PASS（含反证组）；本轮又把 8 个**结论类证据文件**按同一白名单机制放行（**内容闸仍逐 blob 扫**）⇒ 闸门自检升到 **53/53 PASS**。

### 3. APP-170 §3（冷启动重测）— ✅ 已完成

- **§3a 暖启动误报已修**（提交 `e9b63fe4`）：暖启动不再打「首次运行需要编译模型」⇒ 本轮实测 `n_false_compile_hint = **0**`。
- **§3b 独立空目录桥接冷启动已重测**（上一会话完成，本轮复核证据）：`results/app/app170_bridge_cold_evidence.json`
  - **空目录断言**：`empty_assert.before_launch_entries = **0**`／`ok = true` ⇒ **确属真冷启动**（对照 §273 的 56.54 s 是共用目录、**非冷启动**）；
  - `wall_s = **86.07**`／`timing_valid = true`／`rc = -10`（就绪地标齐备后主动结束）；
  - 就绪地标：ASR 就绪 **36.9 s**（R2T2 INT8 @ GPU.0）／MT 就绪 **21.3 s**（Hy-MT3 INT8 @ NPU）／模型加载完成 **78.5 s**；
  - 缓存：`cache_after.n_cache_files = 71`／`total_bytes = 2 109 161 068`；
  - `ext_0429 = true`／`mt3 = true`／`sox_not_found = false`。
  - 🔴 **「首次运行需要编译模型」提示的出处**：`ext/` 侧代码**本轮未改**（APP-170 §3 明写「不要自己改 ext/」）⇒ 该提示的归属与改法**留给 reviewer**。

### 4. APP-170 §4（出交付副本时的清理）— ✅ 已完成（**用户自用的 v2.7 目录一个字节未动**）

🔴 **版本纪律（APP-055）**：交付副本落**新目录** `Confucius4_LiveCaption_v2.7_delivery`（**不覆盖 v2.7、不删任何旧目录/旧 zip**）。产出：`results/app/app170_delivery_copy.json`。

| 项 | 结果 |
|---|---|
| 排除 `__pycache__` | 交付副本 **0 个**（源 v2.7 实测 **905 个**）⇒ **§273「无 token/日志」不成立**已更正 |
| 排除 `.tmp_*` | 交付副本 **0 个**（源 v2.7 有 `.tmp_e2e_bridge.log` / `.tmp_e2e_bridge.pid`） |
| 排除 `ext/bridge_token.txt` | 交付副本 **0 个**（源 v2.7 有 1 个） |
| 排除 `results/mt2_accuracy.*` | 交付副本 **0 个**（源 v2.7 有 `.json` + `.md`） |
| `cuda_env/pyvenv.cfg` | home / executable / command **三行**全部改成**相对包根**（`.\python` / `.\python\python.exe` / `.\python\python.exe -m venv .\cuda_env`）⇒ **不再指向 SpecialMVP_v1.0-sp5**（`no_specialmvp = true`）；401 B → 153 B |
| README_zh / README_en | 内部 APP 编号 **各 11 处 → 0**；「INT4 档仍用 MT2」**已删并换成实测结论**（zh/en 各 1 处）；过期 INT4-CW **表格行各 3 条已删** ⇒ 交付副本里**不再有「包里已无 MT2 却仍宣传 INT4 档」的矛盾** |
| `Start_Bridge.bat` | APP-104 / APP-105 的 **2 条 REM 行已删** ⇒ 引用数 **0**；486 B → 336 B |
| 桌面快捷方式 | `Confucius4 实时字幕 v2.4.lnk` ⇒ **`Confucius4 实时字幕 v2.7.lnk`**；`实时配音桥接 v0.3.9（可局域网）.lnk` ⇒ **`实时配音桥接 v0.4.29（可局域网）.lnk`**；**两个 TargetPath 改名前后逐字节相同**（COM 读回验证 `target_unchanged = true`）⇒ **只改名、不改指向** |

- **实测（选 INT4 时会发生什么）**：交付副本 `models/mt/` 下**只有** `mt3-int8sym-cw-q` 一个目录 ⇒ 启动时 `MT_ENGINES` 只列出 `auto` / `gpu_int8cw` / `npu_int8cw` **三档**，**选不到任何 INT4 档** ⇒ **不会出现「选了 INT4 却加载 MT2」**（`DEFAULT_MODEL` = `mt3-int8sym-cw-q`，存在=True）。
- **交付副本规模**：**41 784 文件 / 24 960 637 649 B**；**排除项残留 0 项**（`excluded_leftovers = []`）；**源 v2.7 未被改动**（41 789 文件 / 24 960 656 747 B，与复制前一致）。
- 🔴 **本轮不打包**（用户规则：**不通知 ⇒ 不打包**）⇒ **无 zip、无 ACCEPTED.json**；交付副本**尚不可直接发客户**（待 §4 六项真机复验 + 重新签 ACCEPTED）。

### 5. 本轮纪律

- **未改客户自用目录**（v2.7 一个字节未动）；**未打包**；**未签 ACCEPTED**；**未 force push**；**未提交** `status/app/CORRECTIONS_APP.md`（reviewer 的 ` M` 原样保留）；**未吞** ASR/MT/TTS 其它模块的未提交改动（`status/asr/STATUS_ASR.md` 的 ` M` 原样保留）；**未改 ext/**；**未跑推理/测速**（只跑静态自检与一次持锁的 CLI 冒烟）；**未调 MiniMax**；**未在 CPU 上跑测速**。
- **e2e 在包外跑**（APP-170 §4）：本轮 CLI 冒烟在 `C:\Users\Trekker-PTL\Temp\app171_smoke_*` 隔离副本里跑，**客户包只读**，**全程持共享机器锁**（`machine_lock.py run`，锁记录在 `shared/job_logs/`）。

本条已完成（§1/§2/§3/§4 全部落地）。

## §293 执行 **APP-171**（`last_ack` APP-169 → **APP-171**，2026-12-06 19:41）｜清掉 main 里的会议文本与临时文件

### 0. 收尾指纹复核（对照 §292 §0 的开工指纹）

- `status/app/CORRECTIONS_APP.md` 收尾重取：**82 500 B**／SHA256 `b239ee4b8055f26e0e2815b3753b33e67b77ab540e41b44d178c1c9be8028bc7`／mtime **2026-12-04 10:54:28**／**27 条**（max APP-171）⇒ **与开工指纹逐字节一致** ⇒ **reviewer 本轮中途未追加新条目**，且**本轮未修改该文件一个字**。

### 1. §1 清单（`status/app171_cleanup_list.md`）

- **扫描对象**：**当前 HEAD 的整棵树**（`git ls-tree -r HEAD`），不是只扫 diff；词表＝仓外 `shared/redact/meeting_phrases.txt` ∪ `meeting_sentences.txt`。
- 🔴 **与 reviewer 12-02 实查的 54 路径 / 12 个 ≥20 对账**：reviewer 的「片段」＝ **词级 n-gram（shingle）**，不是 hook 的短语单位 ⇒ 用 shingle 口径（hook 短语的**严格超集**，phrase-only = **0** 个）重扫 ⇒ **命中 84 路径 / 27 个 ≥20**；reviewer 点名的 12 个「≥20」路径 **12/12 全中、零漏**（`reviewer_ge20_missing = []`）⇒ **差得多是口径不同，不是漏扫**。
- **分类**：**A 删除 62**（`results/**`、`reports/**` 的产物与实验脚本 ＋ `status/STATUS.md.c027bak`）／**B 就地脱敏 21**（`status/` 文档、仓库内代码、README）／**C 不处理 1**（`status/app/CORRECTIONS_APP.md` —— **reviewer 独占只读文件，命中只上报、不修改**）。
- **`.tmp_recover_app/` 的 38 个文件**：实测**内容命中 0**（它们是 §249 的脱敏脚本）⇒ 属**独立清理项**（§3 验收明确要求 `git ls-files .tmp_recover_app` 为空），**不是**内容命中项。
- **清单只写路径 / 类别 / 命中计数 / 行号**，**不写任何会议原句**。

### 2. §2 执行（**一次普通提交**）

- **A 类**：`git rm` 共 **100 个路径**（A 类 62 ＋ `.tmp_recover_app/` 38）。
- **B 类**：**span 级就地脱敏**（只把与语料连续重合的**那一段**换成 `〔会议片段已移除〕`，行内其余文字逐字节保留）⇒ **8 个文件 / 29 处**。
  - **写前不变量逐文件复核**（`results/app/app171_verify_invariants.py`）：行数不变 ✅／行尾风格不变 ✅／非替换部分**按序保序** ✅／字节数 == 记录值 ✅／占位符数 == 记录数 ✅ ⇒ **8/8 PASS**。
  - 🔴 **一处判据修正（不是产品缺陷）**：`status/CORRECTIONS.md` L212 我方 §1 清单按「**重合词数 ≤7 ⇒ 巧合**」归为误报，但 **hook 的判据是 letters-only 长度（`_MIN_LEN=8` 字符）** ⇒ 同一处 7 词 / 29 字符的短语**被 hook 判为命中** ⇒ **§3 验收原文是「用同一词表」⇒ hook 的判据是权威判据** ⇒ 该处**已按 B 类补脱敏**（`results/app/app171_redact_residual.json`，1 处，262 825 B → 262 817 B）⇒ 补脱敏后**全树命中 0**。
- **引用确认**：**精确**引用检查（`results/app/app171_refcheck_exact.py`，816 个已跟踪代码/文档文件）⇒ 只有 **1 处运行期引用**（`live_caption/_app129_email_body.py` 读 `app129_chain_v26_evidence.json`），已实测**缺文件时优雅降级**（`load()` 返回 None，脚本 rc=0）⇒ **无真依赖被破坏**；其余全是**文本提及**（STATUS 里的引用、docstring）。
- **提交前验证**：
  - **全量单测**（`results/app/app171_run_tests.py`）：**改前 3 PASS / 2 FAIL** ⇒ **改后 3 PASS / 2 FAIL**，**失败集合完全相同**（`test_app130_cp_selfcheck.py`、`test_app169_hook_results_gate.py`）⇒ **无新失败**。
    - 🔴 其中 `test_app169_hook_results_gate.py` 的失败是**陈旧断言**（它还在断言 APP-169 的**黑名单**语义，被 APP-170 §2 的**默认拦截**取代）⇒ **本轮已改写成新口径并补了正反两组** ⇒ 现 **53/53 PASS**。
    - `test_app130_cp_selfcheck.py` 的失败**与本轮无关**（`live_caption/tts_engine.py` 本轮**未改动**；失败点在其 cp_prefill 搬运自检）⇒ **属既有失败，未在本轮扩大**。
  - **包外 60 s CLI 冒烟**（`results/app/app171_cli_smoke.py`）：隔离副本在 `C:\Users\Trekker-PTL\Temp\app171_smoke_20261206_193327`（**客户包只读**），**全程持共享机器锁**；`rc = **0**`／`wall_s = 339.4`／**`n_error = 0`**／`tts.jsonl` **1 个文件 / 15 行 / 15 行都带文本**；TTS 终统计「提交 15 播完 15 丢弃 0 失败 0」。
    - 🔴 **两处脚本缺陷已修**（否则会**假 FAIL**）：① 逐句时间线**必须显式给 `--tts-jsonl` 路径**（默认 None ⇒ 不写）；② 错误计数**必须区分「失败 0」**（成功统计行）与真错误。
- **提交**：**2 个普通提交**，**未改写历史、未强推**：
  - `0aeec0c1` —— A 类删除 ＋ B 类脱敏 ＋ `.gitignore` 补备份/临时件模式 ＋ hook 白名单 ＋ 陈旧单测改写 ＋ 清单与证据入库；
  - `7f50f7b1` —— 提交后验收扫描 ＋ 包外 CLI 冒烟证据。
  - **提交说明只写类别与数量，不含会议原句、不报 SHA**。

### 3. §3 验收

- **同词表同判据重扫**（`results/app/app171_guard_scan.py`，直接调用 hook 的 `load_corpus()` / `residual_of()`）：**HEAD 整棵树 3 020 个文件 → 命中路径数 = 0**；工作树同样 **0** ⇒ **无 C 类残留需说明**。
- `git ls-files .tmp_recover_app` ⇒ **0**；`git ls-files | grep c027bak` ⇒ **0**。
- `.gitignore` 已补 `.tmp_*/`、`*.c027bak`、`*.c027bak.*`（**只追加**，旧内容逐字未变；脚本幂等，重跑输出「already present」）。
- **hook 路径闸**：`.tmp*` **按路径段**拦（任意层级），`results/**` 默认拦截 ＋ 白名单 ⇒ **目录段里出现 .tmp 也会拦**。
- **推送**：走**正常 pre-push hook**（**未用 --no-verify**）⇒ 推送范围 2 个提交 / 37 个 blob，**两道闸均通过** ⇒ 已推到 `origin/main`（`e9b63fe4..7f50f7b1`）。

### 4. 本轮纪律

- **绝不修改** `status/app/CORRECTIONS_APP.md`（收尾指纹逐字节一致）；**未吞**其它模块改动（`status/asr/STATUS_ASR.md` 的 ` M` 原样保留）；**未 force push**；**未改写历史**；**未动 live_dub_ext**；**未在客户包里跑 e2e**；**未调 MiniMax**；**未打包**。

本条已完成（APP-171 §1/§2/§3 全部落地；§1 清单、提交号、推送结果、扫描命中数、单测与冒烟结果均已写明）。
