# STATUS_APP

last_ack: APP-175（＋LOCK-002）
更新时间: 2026-12-07 13:59:30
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
## §267 执行 **APP-164**（接续死会话，`last_ack` APP-163 → **APP-164**，2026-11-30）｜§1–§3 结果补写

  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec292_294_detail_20261206.md`（块 SHA256 `0c140ebf95cc02fe`）｜活文档留此指针行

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

  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec292_294_detail_20261206.md`（块 SHA256 `0c140ebf95cc02fe`）｜活文档留此指针行

## §275–§278（本批 4 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec275_278_detail_20261203.md`（**8505 B**／正文块 SHA256 `1325ec71b7b25c5c`））｜活文档留此指针行
## §279–§281（本批 3 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec279_281_detail_20261204.md`（**8340 B**／文件 SHA256 `b4a993443b97b063`／正文块 SHA256 `1e9d0b32c5c56452`））｜活文档留此指针行

## §282–§284（本批 3 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec282_284_detail_20261204.md`（**8149 B**／文件 SHA256 `0ef8a82a23061b94`／正文块 SHA256 `10b65e9c2a6f6733`））｜活文档留此指针行

## §285–§286（本批 2 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec285_286_detail_20261204.md`（**7886 B**／文件 SHA256 `bed42adb66c4b2db`／正文块 SHA256 `602e22371a1f6bee`））｜活文档留此指针行

## §287–§288（本批 2 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec287_288_detail_20261204.md`（**7368 B**／文件 SHA256 `13c1c0855c2db561`／正文块 SHA256 `b4025f5828e6096d`））｜活文档留此指针行
## §289–§290（本批 2 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec289_290_detail_20261204.md`（**7442 B**／文件 SHA256 `7eaa955466b499e2`／正文块 SHA256 `ea0cabe46425fbc6`））｜活文档留此指针行
## §291–§303（本批 13 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec291_303_detail_20261207.md`（块 SHA256 `282b6ddfaf95b4c9b8c2743343ae22f29ecadcb9b91814cd94c2cda4bfb915f9`／10288 B）｜活文档留此指针行；各节正文另见 `status/app/STATUS_APP_sec29x_detail_20261207.md` 等 companion）
## §304 APP-175 执行（2026-12-07 13:13–13:5x）｜§1 复核通过；§2 pre-push 收紧已落地并提交；§3 公开仓历史**未发现凭据**；§4 四项已核对（4.4 源模板已修并提交）

### 0. 本轮性质、租约与纠偏来源

- **租约**：`session_lease.py acquire app` → exit 0，token **`5250cb0d`**（**无 TAKEOVER**）；每步 `beat`；收尾 `release`。
- 🔴 **本轮一开始是「待命轮」，中途变成「执行轮」**：13:00 开工时六通道全查**无新纠偏**
  （局域网 `CORRECTIONS_APP.md` **104 360 B**／**30 条**／max **APP-174**；QQ 收件箱最新
  12-03 `[NAS]`/`[FQ]` 非 App；`APP-175` 检索 0 命中；agent-mail 实测 `not_bound`），
  按 APP-159 口径写了 §303 待命轮巡检记录；**随后 13:19:04 reviewer 在纠偏文件里追加了
  `## APP-175`**（**106 543 B**／**31 条**／max **APP-175**）⇒ 本轮转为执行轮。
  🔴 **§303 当时写的「收尾复核指纹与开工一致 / reviewer 未追加」因此不再成立**，
  **本节据实更正**：reviewer 确实在本轮中途追加了新条目，**`last_ack` 由 APP-174 升到 APP-175**。
- **收尾复核**：§303 写入后（13:18 前后）复核过指纹；**13:19:04 之后指纹已变**，
  本节记录的是**收尾时的最新指纹**（见 §5），**不声称「SHA 零改动」**。
- **纠偏文件全程只读**：`status/app/CORRECTIONS_APP.md` 本轮**一个字节未改**
  （工作树里的 ` M` 仍是 reviewer 的真追加，**永不 add**）。

### 1. §1 复核 APP-174 的横幅验收（只读）—— **通过**

- 🔴 **新出现的产物：无**。两包内 `bridge_token.txt`／`.tmp_e2e_bridge.*`／`*.log`／
  `__pycache__` 全部**早于 APP-174**：
  - v2.7：`ext\bridge_token.txt`（**12-03 11:45:36**，32 B，**12-03 既有文件**，非本轮产生）、
    `.tmp_e2e_bridge.log`（**12-03 11:48:42**，9 318 B）／`.tmp_e2e_bridge.pid`
    （**12-03 11:48:17**，4 B）、`__pycache__` **7 009** 个 pyc（**最新 12-03 15:08:20**）。
  - v2.7_delivery：以上四类**全部 0 个**（交付副本不含 `bridge_token.txt`、不含 `.log`、pyc 0）。
  - ⇒ **APP-174 那次横幅真跑没有在任一包里留下新产物**；按本条要求**列出路径与时间，未删任何东西**。
- **改动边界**：两个包在 **12-07 00:00 之后**mtime 变过的文件**恰好 6 个**，
  且**全部**落在允许清单内（`ext/bridge/bridge.py`、`ext/bridge/version.py`、
  `ext/extension/manifest.json`、`Start_Bridge.bat`、`README_zh.md`、`README_en.md`）：
  - v2.7：12:09:29 三个 ext 文件、12:12:39 三个文字文件；
  - v2.7_delivery：12:09:30 三个 ext 文件、12:12:39 三个文字文件。
- 与 **APP-174 替换前备份**（仓库外 `shared\app174_backup_20261207\<包名>\*.old`）逐文件比：
  两包**各 6 个**文件全部 `identical=False`（即确实换过），且**全部在允许清单内**；
  字节数：bridge.py 293 091→287 980、version.py 333→325、manifest.json 2 552→2 467、
  Start_Bridge.bat 486→486（v2.7）／336→336（交付）、README_zh 60 924→60 924／
  60 749→60 749、README_en 68 055→68 055／68 016→68 016。
- **文件数与 APP-173 §0 基线一致**：v2.7 **48 836**（基线 48 836）、v2.7_delivery **41 788**
  （基线 41 788）⇒ **两包 ext/ 以外零新增**。
- **证据**：`status/app/app175_sec1_verify.json`（**1 374 202 B**／sha `6a5276e0e9aa3981…`）；
  复核脚本 `live_caption/_app175_sec1_verify.py`（**全部检查 PASS**）。

### 2. §2 pre-push 收紧（G-128）—— **已落地、已提交**

- **改了什么**：`results/app/app163_commit_guard.py` 的 `push_entries_by_ref()` ——
  **删掉了 APP-173 §2 a 的 `--not --remotes` 降级兜底**。现在 `remote_sha` **非全 0**
  且**本地不存在**时 ⇒ 直接抛 `PushRangeError` ⇒ 调用方 **rc=2 阻断**，并打印
  「请先对该 remote 执行 `git fetch` 后重试；不要用 force push 绕过」。
  （`remote_sha` **全 0** 的新分支场景**仍走** `--not --remotes` —— 那是「本地没有该
  remote 跟踪分支」的正确口径，不是「未知 remote」。）
- **为什么那是漏洞**：`--not --remotes` 会把**该 remote 上别人推的提交**排除在扫描范围外
  ⇒ 远端已被别人推过、而本次要推的提交里含违规文件时，范围算错 ⇒ 仍可能 PASS。
- **真跑正反测试 6/6 PASS**（`live_caption/_app175_sec2_hook_tests.py`，隔离 `--shared` 克隆，
  用**包自带路径之外**的沙盒；测试数据不含会议文本 —— 违规夹具是自造的
  `results/app/app175_violation_probe.py`）：
  - ① `remote_sha` 本地未知 ⇒ **rc=2**（漏洞版本会是 0）；①b 提示里**含 `git fetch`**；
  - ② 正常推送（干净范围）⇒ **rc=0**；
  - ③ 含违规文件 ⇒ **rc=1**；
  - ④ pre-commit 拦违规文件 ⇒ **rc=1**；⑤ commit-msg 干净说明 ⇒ **rc=0**。
- 🟢 **反证 3/3 有鉴别力**（`live_caption/_app175_sec2_counter_evidence.py`，隔离沙盒，
  真实文件零改动）：基线 **rc=2**；**CE-A 把守卫还原成漏洞版**（`--not --remotes` 兜底）
  ⇒ case① **rc=0**（**复现 reviewer 实测的放行漏洞**）；**CE-B 删掉 `raise`**（吞掉错误）
  ⇒ case① **rc=0**。
- 🟢 **既有 hook 回归套件 32/32 PASS**（`results/app/app172_hook_tests.py`，未回退）。
- **三份 hook 与测试一起提交**：`git_hooks/{pre-commit,pre-push,commit-msg}`（三份都是调用
  守卫的壳，**内容未改** —— 守卫一改，三份同时生效）、`results/app/app163_commit_guard.py`、
  新增 `results/app/app175_g128_hook_tests.py`（长期回归测试，**已登记白名单 + 理由**）。

### 3. §3 公开仓历史凭据核查（只读，G-127）—— **未发现凭据**

- **范围**：`d00dde09..514dcff7` = **6 个提交**；候选路径 **882** 个
  （邮件 `.json`/`.html` 产物 + `verify_sent_email`/`build_email_body` 脚本）；
  实际扫描 blob **5 264** 个（`git show <提交>:<路径>` 逐个取）。
- **两轮正则**：
  - 宽口径（`token`／`cookie`／`authorization`／`api_key`／`sk-`／长 base64／`?token=`）：
    命中 **54 435** 次，分布 **458 个路径** ⇒ **绝大部分是关键词噪声**（例如
    `bridge_token.txt`、`token_gate` 这类普通 JSON 键名）。
  - 🔴 **凭据形态口径**（`secret=`／`password=`／`authorization:`／`cookie=`／
    `sk-<16+>`／`gh[pousr]_`／`xox?-`／**非纯 hex 的**长 base64／`?token=` URL／JWT）：
    **`secret_assignment` 0／`authorization_header` 0／`cookie_value` 0／`sk_style_key` 0／
    `gh_style_token` 0／`xoxb_style` 0／`url_token_param` 0／`jwt` 0**；
    只剩 `base64_blob` **14 036** 次、分布在 **19 个路径**。
- **对这 19 个路径做性质归类**（只记**键路径**与**形态**，**不记值**）：
  - `sha256_body_sent` / `checks[].detail` 等 = **`hex_digest`**（**我们自己算的 sha256 指纹**）；
  - `result.pkg`／`result.removed[]`／`hits.*.path`／`model_dir`／`ref_wav`／`export_dir` 等
    = **`path_like`**（**文件路径**）；
  - `subject`／`body`／`note`／`response_head`/`result.content[0].text` = **`other_text`**
    （**状态文本与正文**）。
  - 🔴 **逐个核过两个最像凭据的键**：`response_head`（418 B）解析后结构是
    `jsonrpc / id / result.content[0].type / result.content[0].text` ⇒ **没有 token 字段**；
    `result.content[0].text` 是**邮件 API 回显的正文**，不含令牌。
  - ⇒ **结论：该范围内公开仓历史**没有命中凭据**；**不改写历史、不提交任何东西**。
- **证据**：`status/app/app175_g127_cred_scan.json`（**404 556 B**／sha `5dc3c2753575e52b…`）；
  脚本 `live_caption/_app175_sec3_cred_scan.py`（宽口径）＋
  `live_caption/_app175_sec3b_cred_classify.py`（凭据形态口径）＋
  `live_caption/_app175_sec3d_cred_final.py`（合并口径，本节数据来源）。

### 4. §4 补漏项（G-117/G-122/G-128）

#### 4.1 包里没有 MT2 时，GUI/CLI 选 INT4 会不会崩 —— **不会，且有回退保护**（已实测）

- **包内 `models/mt/` 只有 `mt3-int8sym-cw-q`**（两个包都是，**零 MT2**）。
- 用**包自带解释器**导入**包内 `translator`**（不载模型，只读表）：
  - `MT_ALL_CANDIDATES` **5 项**，其中 `gpu_int4cw`／`npu_int4cw` 的
    `available = False`、`model_dir_exists = False` ⇒ **GUI 下拉只给**
    `['gpu_int8cw', 'npu_int8cw', 'auto']`（**3 项**），**INT4 两项根本不出现**；
  - `MT_ENGINES` 只有 **`['auto', 'gpu_int8cw', 'npu_int8cw']`** ⇒ **CLI 也没有 INT4 后端**。
- **回退保护实测**：`LIVECAP_MT_VARIANT=mt2`（强制走 MT2）时，`DEFAULT_MODEL` **仍然解析到**
  `models\mt\mt3-int8sym-cw-q`（存在）⇒ **`translator.py` 的回落链
  （当前变体 → 另一变体 → INT4）保证不会崩**；此时 `available=True` 只剩 `['auto']`
  （因为 mt2 目录不存在），**INT8 的候选也被标成不可用** ⇒ 仍**不会崩**，只是选项更少。
- ⇒ **不需要改代码**。**建议**：把 README 里「INT4 档」的说法与包内实际带的模型对齐
  （见 4.4 的同类问题），但**本轮未改**（本条 4.1 只要求核对并写现状与建议）。
- **证据**：`status/app/app175_sec4_1_mt_guard.json`（11 960 B）、
  `status/app/app175_sec4_1_mt_probe.json`（8 362 B）；
  脚本 `live_caption/_app175_sec4_1_mt_guard.py`、`_app175_sec4_1_mt_probe.py`。

#### 4.2 sp9 默认设备闸门 —— **存在，但只覆盖 SpecialMVP，且已与现役版本脱节**（未改）

- 闸门本体：`results/app/specialmvp_sp9_gate.py`（APP-166 §2 出，**14 项**）。
- 🔴 **它是 SpecialMVP 专用**（入参是 MiniMVP 包目录），**不是完整版 v2.7 的闸门**。
- **实测跑完整版交付副本**：**8 PASS / 6 FAIL**。逐项：
  - FAIL `customer_clean:README_zh.md`（`MiniMVP` ×1、`R2T2` ×4）、
    `README_en.md`（同）、`ext/USER_GUIDE.md`（文件缺失）、
    `tools/ext_launcher.py`（`reviewer` ×2、`WorkBuddy` ×1）；
  - FAIL `no_embedded_dev_interpreter`：`cuda_env\Scripts\numba` 内嵌 `C:\Users\Trekker-PTL`；
  - FAIL `ext_v0425`：闸门钉的是 **EXT v0.4.25 / 4868a29**，而包内已是 **v0.4.30 / 360011b**。
- ⇒ **这 6 项 FAIL 绝大多数是「闸门口径过期」而非「包有缺陷」**（如 `ext_v0425` 钉的是
  两个版本号之前）；**但 `tools/ext_launcher.py` 里的 `reviewer`/`WorkBuddy` 字样与
  `cuda_env\Scripts\numba` 的内嵌开发机路径是**真实**的客户可见问题**。
- **建议**（本轮**未改**，交 reviewer 裁定）：① 闸门改成**读包内 `ext/version.py` 取实际版本**
  而不是钉死 v0.4.25；② 闸门补**完整版 v2.7 的口径**（现在只跑 MiniMVP）；
  ③ `ext_launcher.py` 的 `reviewer`/`WorkBuddy` 字样与 `numba` 的内嵌路径**另开一条**处理
  （改 `ext_launcher.py` 属 ext/ 范围，**按 APP-175 §4「先不改」的口径本轮只登记**）。

#### 4.3 v2.7_delivery 的 `cuda_env\Scripts\*.exe` 内嵌 Trekker-PTL 路径 —— **交付副本 0 命中**

- **只报计数**：
  - **v2.7_delivery**：`cuda_env\Scripts` 下 **2 个** `.exe`，**内嵌用户路径命中 0** ⇒ ✅。
  - **用户自用 v2.7**：`cuda_env\Scripts` 下 **36 个** `.exe`，**34 个**命中（**每文件 1 次**），
    另有 2 个未命中。⇒ 🔴 **用户自用包里有 34 个 exe 内嵌 `C:\Users\Trekker-PTL`**。
- **本轮只登记、不改**（本条要求「只报计数」）；**交付副本本身干净**。

#### 4.4 仓库源模板是否还带 APP-173 清掉的内部注释和空洞 —— **带，已在**仓库源模板**修掉并提交**

- **现状**：仓库里**没有** `Start_Bridge.bat`／README 模板文件本体 ⇒ 它们是**构建脚本里生成的**。
  真正生产路径是 `live_caption/_app270_build_v27.py`（v2.7 构建脚本）。
- 🔴 **它写出的 `Start_Bridge.bat` 里仍带内部注释**：
  `REM (APP-104 s3: relative paths only, no developer-machine paths)` 与
  `REM (APP-105 s1: CRLF line endings + ASCII only, ...)` ⇒ **APP-173 §3 已在交付副本里
  删掉，但仓库源模板还在写** ⇒ **下一版出包会把它们带回来**。
  （用户自用 v2.7 的 `Start_Bridge.bat`（486 B）确实含这两行 —— 与源模板一致。）
- ✅ **已修**（**只在仓库源模板里改**，**交付副本与用户自用包一律不动**）：
  删掉那两行 `REM` 内部注释 ⇒ 模板现在**只有 1 行 REM**（面向客户的标题行），
  与 APP-173 清过的交付副本**逐字节一致**（忽略 EXT 版本号 token）。
  **README**：仓库里三个 README 生成脚本（`_app146_rewrite_readme.py`／
  `_app121_write_readme.py`／`_app120_write_readme.py`）**没有** APP-173 那种
  「删编号留下的空洞」（`查出的`／`带着  `／`以及  /` 之类**实测 0 命中**）⇒ **无需改**。
- **证据**：`status/app/app175_sec4_4_startbridge_verify.json`（341 B）；
  脚本 `live_caption/_app175_sec4_4_verify.py`（用 `ast` 只取 `bat = (...)` 表达式求值，
  **不跑整包构建**，全部检查 PASS）。
- 🔴 **附带发现（未修，交 reviewer 裁定）**：仓库构建脚本里 `EXT_VERSION = '0.4.29'`／
  `EXT_COMMIT = '4d5bf12'`，而**已交付的两个包是 v0.4.30 / 360011b** ⇒
  **源模板的 EXT 版本钉落后于已交付包一版**。**本轮未改**（改它等于改 v2.7 的出包口径，
  超出本条「只修内部注释和空洞」的范围）。

### 5. 纪律与收尾

- **本轮写入**：`status/app/STATUS_APP.md`（追加本节；头部 `last_ack` **APP-174 → APP-175**、
  `更新时间` 改为实测值）；仓库源文件 **2 个**
  （`results/app/app163_commit_guard.py`、`live_caption/_app270_build_v27.py`）；
  新增测试与证据若干。
- **未改** `status/app/CORRECTIONS_APP.md`（只读）；**未吞** `status/asr/STATUS_ASR.md`
  （工作树里的 ` M` 是 ASR 模块的）；**未 force push**；**未打包**（按用户长期规则
  「不通知 ⇒ 不打包」）；**未签 ACCEPTED**；**未改客户包**（两个包本轮**零改动**）。
- **未跑推理/测速、未调 MiniMax**（§4.1 只 import 模块读表，**未加载任何模型**）；
  **未在 CPU 上跑模型**。
- 🔴 **共享锁**：`shared\MACHINE_LOCK` 本轮由 **EXT 模块**持有（13:00:54 起，
  `EXT-049 s1 full unit tests rerun3`，`job_pid 31104`）⇒ **本轮未取锁、未抢锁、未删锁**；
  本轮作业**全部是静态审计与 git 操作**，不需要占设备。
- 🔴 **收尾复核**：`CORRECTIONS_APP.md` 收尾指纹 = **106 543 B**／SHA256
  `b94882d8c092782ed72e75922a12fad8b5f5e401d926d6b37a743000a83c1db5`／mtime
  **2026-12-07 13:19:04**／**31 条**／max **APP-175**
  （🔴 **与开工指纹不同 —— reviewer 在本轮中途追加了 APP-175，本节据实记录**）。

## §305 APP-175 收尾轮（2026-12-07 15:00–15:1x）｜接续死会话（TAKEOVER）：§1/§3/§4 复核通过；§2 补两个真实缺口（反证脚本路径过期、白名单未登记）；全部已提交并已发 STATUS 邮件

> **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec305_detail_20261207.md`（**11639 B**／文件 SHA256 `cf162e9f85d6ec1acbe461b77387449c1f792a2fb8bbe84a766cec13d2c455c7`）｜活文档留此指针行

