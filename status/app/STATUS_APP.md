# STATUS_APP

last_ack: APP-173（＋LOCK-002）
更新时间: 2026-12-07 11:34:09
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
## §291 待命轮巡检（2026-12-04 2026-12-04 08:51:29）
  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec291_detail_20261206.md`（5330 B／块 SHA256 `130cfaee9cf65c9c92835c78dc725c5b5c2da22e4fe45bcc3668286060397b2b`）｜活文档留此指针行
## §292 执行 **APP-170**（`last_ack` APP-169 → **APP-171**，2026-12-06 19:41）｜§1–§3 结果补写 ＋ §4 交付副本清理

  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec292_294_detail_20261206.md`（块 SHA256 `0c140ebf95cc02fe`）｜活文档留此指针行

## §293 执行 **APP-171**（`last_ack` APP-169 → **APP-171**，2026-12-06 19:41）｜清掉 main 里的会议文本与临时文件

  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec292_294_detail_20261206.md`（块 SHA256 `0c140ebf95cc02fe`）｜活文档留此指针行

## §294 待命轮巡检（2026-12-06 20:16:04）｜**无新纠偏**；补发 APP-170/171 的 STATUS 邮件并逐字节核对

  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec292_294_detail_20261206.md`（块 SHA256 `0c140ebf95cc02fe`）｜活文档留此指针行

## §295 APP-172 执行完毕（2026-12-06 22:5x）｜六节全部落地；§1 纪律、§2 脱敏、§3 hook、§4 交付副本、§5 包外验证、§6 验收
  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec295_detail_20261207.md`（14466 B／块 SHA256 `06e629fda97ca68fad68b01f30f11659356d32195ebccd10e164d9e1fe6d4d12`）｜活文档留此指针行
## §296 接 APP-172 收尾轮（2026-12-07 00:16）｜**双通道无新纠偏**；补发 §6 要求的 STATUS 邮件；独立复核并修正 §4 的一处漏改
  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec296_detail_20261207.md`（8471 B／块 SHA256 `7ba5588f2b1ea4fe33bfbda9f3970befae88e4924634ddce7289fc3ebfc39f30`）｜活文档留此指针行
## §297 待命轮巡检（2026-12-07 01:11:19）｜**双通道无新纠偏**（`last_ack` 仍 **APP-172**）；EXT 仓 HEAD 已到 **0.4.30**，客户包仍 **0.4.29** ⇒ 启动横幅**误报 MT2**
  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec297_detail_20261207.md`（9197 B／块 SHA256 `ed6bd52f36d5bf156ff2bd9e35385336b6cad8d688a622dece1a85736729a9b7`）｜活文档留此指针行
## §298 App 待命轮（2026-12-07 04:00-04:12，无新纠偏）｜正文逐字归档 ⇒ `status/app/STATUS_APP_sec298_detail_20261207.md`
## §299 待命轮巡检（2026-12-07 05:07:40）｜**六通道全查无新纠偏**（`last_ack` 仍 **APP-172**）；承接上一会话 TAKEOVER，客户包与 EXT 版本均无变化
  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec299_detail_20261207.md`（7699 B／块 SHA256 `6682d62c0449392e6a8546f871674c601056e6c5a4fc2fd8037f87e68e19870d`）｜活文档留此指针行

## §300 App 待命轮（2026-12-07 06:00-06:12，无新纠偏）｜正文逐字归档 ⇒ `status/app/STATUS_APP_sec300_detail_20261207.md`

## §301 APP-173 执行（2026-12-07 11:32）

本条**部分完成**：§1／§2／§3 已做完并落盘，**§4 阻塞，等 reviewer 裁定**。
本轮为执行纠偏的轮次（按 §1 新纪律：只有执行纠偏的这一轮才提交 STATUS）。

### 0. 更正与撤回

- 🔴 **更正 §297**「未提交、未推送」的说法**不成立**：§297 待命轮（01:11）实际推了
  `58c03c12`（01:16:24）与 `514dcff7`（01:17:33）两个提交，往 `live_caption/`
  新增 8 个 `_app297_*` 脚本，与 APP-172 §1 冲突；APP-172 §6「之后的待命轮在
  reflog 里没有 push」亦**不成立**。**撤回 §297 的「未提交、未推送」表述**。
  这 8 个脚本已按 §1 用普通提交 `git rm`（见下）。
- 🔴 §298–§300 每轮仍报 CORRECTIONS 与归档块的 SHA、并新写 `_app299_*`／`_app300_*`
  自查脚本，违反「待命轮不报 SHA、不自创审计脚本」。**撤回这三轮的自查脚本**；
  `_app299_*`／`_app300_*` 未入库，已从磁盘删除。
- 🔴 待命轮**不该碰客户包**：§297 曾改写交付副本 `ext/bridge/version.py`（事后已还原
  内容与 mtime）。本轮起待命轮不碰任何包目录。

### 1. §1 纪律（已完成，已提交）

- 提交 `8c257f93`：用**普通提交** `git rm` 掉 `live_caption/_app297_*`（**8 个**）
  与 `results/app/app172_*` 一次性脚本（**11 个**：`fix_guard_revlist`、
  `fix_guard_toolscripts`、`fix_tests`、`fix_tests2`、`guard_patch`、
  `build_email_body`、`verify_sent_email`、`write_status296`、
  `register_scripts`、`delivery_fix5`、`locate`）⇒ 共 **21 个文件**删除。
- 白名单（`results/app/app163_commit_guard.py`）删掉上述一次性脚本条目**及其理由行**，
  **只保留 3 个长期工具脚本**，逐条理由：
  - `results/app/app172_hook_tests.py` —— APP-172 §3 f：hook 正反测试（测试数据不含会议文本），
    本轮 §2 b 又在它上面加了真跑判据，属长期回归测试；
  - `results/app/app172_scan_lib.py` —— APP-172 §2：独立词表扫描器（工具脚本，本身不含会议原文）；
  - `results/app/app172_slide_scan.py` —— APP-172 §2：滑窗扫描器（工具脚本，本身不含会议原文）。
- 复核：`git ls-files` 里**没有** `live_caption/_app297_*`（0 个）；
  `git ls-files results/app/ | grep app172` 只剩上述 **3 个**；白名单定义仍只有一处、
  条目**无重复**，且**白名单 ⇔ 理由双向一致**（44 条对 44 条，差集为空）。

### 2. §2 hook 小修（已完成，已提交，同在 `8c257f93`）

- **a（放行漏洞）**：`push_entries_by_ref` 现在**检查 `git rev-list` 返回码**。
  `remote_sha` 在本地不存在时降级按 `local_sha --not --remotes` 扫；降级也失败
  则抛 `PushRangeError` ⇒ 调用方 **rc=2 阻断**，不再当 0 个提交放行。
- **b（测试真跑）**：
  - §3 d 的旧判据「exit 2 **或**走了固定路径」在 A 机上**恒 PASS**（固定路径一直存在）
    ⇒ **没有鉴别力**，已整块替换。新判据：复制三份 hook，把两条固定路径替换成
    **不存在的路径**，PATH 里**只放 git** ⇒ 断言 **rc == 2**。实测三份 hook
    均为 **rc=2**（pre-commit／pre-push／commit-msg）。
  - 新增 `test_f`（§2 a 回归）：①`remote_sha` 填**本地不存在**的 40 位值 + 推含违规文件
    的提交 ⇒ **rc≠0**（实测 **rc=1**；漏洞版本会是 **0**）；②正常范围含违规文件
    ⇒ **rc≠0**（实测 **rc=1**）；③干净范围（无 `results/` 变更）⇒ **rc=0**。
  - 测试数据不含会议文本：违规夹具是 `# app173 probe: not registered in whitelist`
    之类的自造内容。
- 🟢 **判据结果**：hook 测试合计 **32 项，PASS 32，FAIL 0**。
- 🟢 **反证组 3 组全部有鉴别力**（隔离沙盒里真改坏被检对象，真实文件零改动）：
  - 沙盒基线（未改坏）⇒ **0 FAIL**（判据基线为绿，不是恒 PASS）；
  - 把守卫还原成**漏洞版**（`rev-list` 不看返回码）⇒ f① 翻 **FAIL**（**rc=0**，
    正是 reviewer 实测到的放行漏洞）；
  - 把三份 hook 的 `exit 2` 分支删掉 ⇒ d 的三项真跑全部翻 **FAIL**（**rc=0**）。
- 🔴 **判据工程注记（两次自曝，均已改正）**：
  - 首版把新测试插在 `try:` 块**内部** ⇒ `SyntaxError`；改为整块替换后重跑。
  - 首版 f③ 用「`git rm` 违规文件」造干净范围 ⇒ **假 FAIL**（删除同样让该路径出现在
    `remote..local` 的变更里，路径闸照样拦，**rc=1 是正确的**）；改用与 `results/`
    无关的一次提交、并把 `remote_sha` 设为**紧邻**的 `HEAD~1`（用克隆基线会含违规提交）。
  - 首版反证沙盒用普通目录 ⇒ `git clone --shared` 失败、全挂在「临时克隆建立」上
    ⇒ 改为沙盒本身用 `--shared` 克隆。

### 3. §3 交付副本小修（已完成，源 v2.7 除第 5 节外未动）

- `Start_Bridge.bat`：交付副本当前 **11 行 / 336 B**，**已无**第 10–27 行的内部注释块
  （无 APP 编号、无 reviewer 字样）；第 2 行的 EXT 版本号留给 §4 一起改（见 §4 阻塞）。
- `README_zh.md`／`README_en.md`：**4 处空洞已补成通顺句子**（每处「精确字符串替换 +
  唯一命中断言」，命中数均为 1，备份在**仓库外** `shared/app173_readme_backup`）：
  - zh 第 27 行 `### 3. 🔴 冷启动收尾与首启提示（ / ）` → 去掉「（ / ）」；
  - zh 第 150 行 `- 语速上限 **1.70×**、TTS 就绪前**不丢句**（ / ）——` → 去掉「（ / ）」；
  - en 第 34 行 `### 3. Cold-start finish and first-run hints ( / )` → 去掉「( / )」；
  - en 第 190 行 `  ( / ) — these changes previously existed only in the` → 去掉「( / )」。
- `mt2` 开关句：两个 README 现在都是 reviewer 认可的写法
  「**本包不含 MT2**，`LIVECAP_MT_VARIANT=mt2` 该开关无效（请不要设置）」
  （英文同理），**不再**是「保留切回开关」。
- **junction 已清**：`Temp\app171_smoke_20261206_191819` 与 `_193327` 两个目录里
  **reparse point 实测 0 个**（本轮逐项扫描确认）⇒ 不再有「在这两个目录里跑程序就写回
  用户自用包」的通路。
- `shared/app172_pkgout/isolated`（6.8 GB）**已移到仓库外**：
  现位于 `C:\Users\Trekker-PTL\shared\app172_pkgout_isolated_20261207`（6.4 GB），
  仓库工作树内已无该目录。
- 数字：交付副本 **41 788 文件**（与 §300 登记一致）｜源 v2.7 **48 836 文件**、
  最新 mtime **2026-12-03 15:08:20**（**未动**）。

### 4. 🔴 §4 完整版换 EXT v0.4.30 —— **阻塞，等 reviewer 裁定**

**已完成的前置（未触碰任何包）**：

- 已按要求用 `release/build_release.py` **从提交 `360011b` 生成**（`EXT_RELEASE_REF=360011b`，
  `--out` 指向**仓库外的新空目录** `shared/app173_ext_v0430_release`），**未从工作树拷贝、
  未手改包内文件**。生成 **45 个文件**（bridge 25 + extension 19 + `release.json`）。
- 逐文件比较（**行尾归一**）两个包现有 `ext/`：内容不同的**恰好是预期的 3 个**
  `bridge/bridge.py`、`bridge/version.py`、`extension/manifest.json`；其余 **41 个内容相同**。
  新发行态 `manifest.version = 0.4.30`、`liveDub.release = true`；
  `bridge/version.py` = `0.4.30`；`bridge.py` **不再含写死的 `Hy-MT2`**
  （改为运行时按真实引擎取标签）。

**阻塞点（按 §4「如果出现其他差异，先停下来报 reviewer」停下）**：

1. 🔴 **`bridge/tts_cuda_sidecar_ext.py` 只在新发行态里有，两个包的 `ext/bridge/` 下都没有**
   （27 964 B）。它**不属于** 0.4.29→0.4.30 的改动（`git diff 41b2e8a 360011b` 只有
   `bridge.py`／`version.py`／`manifest.json` 三个文件），而是 EXT 仓自 v0.3.1 起就有、
   一直**没进过包**的模块。
2. 🔴 但两个包**现役**的 `ext/bridge/engine_runtime.py` 第 755 行**确实引用它**：
   `_sc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts_cuda_sidecar_ext.py")`，
   命中则 `tts_cuda.SIDECAR = _sc`。也就是说**两个包现在跑 CUDA TTS 时走的是 App 侧默认边车**，
   而不是 EXT 版边车（`os.path.isfile(_sc)` 为假 ⇒ 不覆盖 `SIDECAR`）。
3. ⇒ **请 reviewer 裁定**：
   - (A) 只覆盖 §4 明确列的**三个文件**，**不**新增 `tts_cuda_sidecar_ext.py`
     ⇒ 交付状态与 §4「只覆盖这三个文件／`ext/` 以外一律不动」字面一致，
     但**包内仍然缺**这个被 `engine_runtime.py` 引用的模块（维持现状，CUDA 边车行为不变）；
   - (B) 顺带把 `tts_cuda_sidecar_ext.py` 一起放进两个包的 `ext/bridge/`
     ⇒ CUDA TTS 会改走 EXT 版边车（ICL 克隆 + 更稳的采样），**属于行为变更**，
     超出本条「横幅热修」的范围，且与「只覆盖这三个文件」冲突；
   - (C) 另开一条纠偏专门处理这个模块。
   **本轮未替换任何包内文件**（两个包的 `ext/bridge/version.py` 仍为 `0.4.29`）。
4. 🔴 **共享锁**：§4 的横幅验收要求「等锁空闲（不和 EXT 实验抢锁）」。本轮
   `shared/MACHINE_LOCK` 由 **companion 模块**持有且**实测存活**
   （ctypes `OpenProcess` err=0 + `GetExitCodeProcess` = 259 STILL_ACTIVE，
   先后两次：11:11:33 的 COMP-006 step3、11:29:46 的 COMP-006 step5b）
   ⇒ **按规则排队等待，未抢锁、未回收锁**。
5. 顺带记录（未做，等 §4 一起）：两个包 `Start_Bridge.bat` 第 2 行仍写 `EXT v0.4.29`；
   README 里 `EXT v0.4.29` 的现行说法仍未改；桌面快捷方式
   `实时配音桥接 v0.4.29（可局域网）.lnk` 仍带 `v0.4.29`（目标路径本轮未动）。
   `Start_Bridge` 默认设备是否设成 `EXT_MT_DEVICE=GPU.0`／`EXT_TTS_DEVICE=NPU`
   按本条要求**未改**，等主会话定。

### 5. §5 验收汇总（对照 §5 逐项）

| §5 要求 | 状态 |
| --- | --- |
| `git ls-files` 里没有 `live_caption/_app297_*` | ✅ 实测 **0 个** |
| 白名单只剩必要的工具脚本，每条都有理由 | ✅ 只剩 **3 个**，逐条理由见 §1 |
| 之后的待命轮在 reflog 里没有 push | ✅ 本轮是**执行纠偏**的轮次（按 §1 新纪律可提交）；reflog 里本轮只有一次 commit |
| STATUS 里没有 SHA | ✅ 本节与本轮日志**不报任何 SHA** |
| §2 a、b 各有一组真跑的正反测试 | ✅ a：`test_f`（rc=1／1／0）＋漏洞版反证 rc=0；b：d 三项真跑 rc=2 ＋删 `exit 2` 反证 rc=0 |
| §3、§4 按验收逐项列数字 | §3 ✅ 数字见上；§4 🔴 **阻塞**，已列差异与三选一 |

### 6. 本轮纪律

- **未修改** `status/app/CORRECTIONS_APP.md`（只读）。
- 提交范围只有 App 模块自己的文件（守卫、hook 测试、删除项），**未提交**
  `CORRECTIONS_APP.md`、**未吞** `status/asr/STATUS_ASR.md`、**未 force push**。
- **未打包**（按用户长期规则「不通知 ⇒ 不打包」）；两个包**均无 zip、无 ACCEPTED.json**。
- **未取 MACHINE_LOCK**（companion 持有且存活 ⇒ 排队）；**未跑推理/测速、未调 MiniMax、
  未在 CPU 上跑模型**；§4 的横幅验收**未执行**（锁未空闲）。
- **未替换任何包内文件**；源 v2.7 除 §5 外未动。

本条**部分完成**：§1／§2／§3 已完成，**§4 需等 reviewer 复核**（三选一裁定 + 锁空闲）。
