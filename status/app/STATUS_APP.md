# STATUS_APP

last_ack: APP-172（＋LOCK-002）
更新时间: 2026-12-06 23:02:31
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

### 0. 通道与指纹（开工 / 收尾同口径）

- **QQ 邮箱**：**无 reviewer 新邮件** —— 收件箱 `after=2026-12-01` 全量列举 **10 封**，最新 3 封为 12-03 的 `[NAS]` / `[FQ]` 交接与 12-02 的 ASR-070 回执，**均非 App 纠偏**；按主题检索 `APP-172` **0 命中** ⇒ 本轮纠偏**只来自局域网** `status/app/CORRECTIONS_APP.md`。
- **局域网**：开工指纹 **SHA256 `35ab06ba489983f149790589fef86440a2485ca910a3f8b9b90c4a0f3159c7db`／93 047 B／mtime 2026-12-06 20:27:58／28 条／max APP-172**。
- 🔴 **本轮未修改该文件一个字节**（只读；`git status` 里的 ` M` 是 reviewer 的真追加，**永不 add**）⇒ 收尾指纹见 §6.3。

### 1. §1 纪律：待命轮脚本与邮件产物已删除（**18 个文件**）

- 🔴 **用的是普通提交 `git rm`**，**不改写历史、不 force push**。
- 删除清单（`git ls-files` 复核 ⇒ **已全部不在库**）：
  - **§291 遗留的 3 个**：`live_caption/_app291_daily_log.py`、`_app291_verify.py`、`_app291_write_status.py`
  - **§294 新增的 9 个**：`results/app/app171_{append_automation_memory,append_daily_log,compress_sec292_293,fetch_sent_email,fix_append_script,fix_daily_log_script,rebuild_automation_memory,verify_sent_email,write_status294}.py`
  - **邮件产物 3 个**：`status/app/app171_status_email_{api.json,sent.html,sent.json}`
  - **正文副本 1 个**：`status/app/STATUS_APP_sec292_293_email_body_20261206.txt`
  - **另 2 个 `_app291_*`**（`results/app/_app291_build_minimvp_rc4.py`、`_app291_write_status_sec139.py`）⇒ §6 验收条款按**字面**要求「`git ls-files` 里没有 `_app291_*`」⇒ 一并删。
- 🔴 **公开 main 里的邮箱**：`status/app/app171_status_email_api.json`（含 3 个邮箱）已从**当前树**删除。**是否从历史里抹掉由用户决定**（reviewer 明示「本条不做」）⇒ **本轮未改写历史**。
- 🔴 **凭据解密脚本** `results/app/app171_fetch_sent_email.py` 已删除；**以后不把邮件服务的原始响应、凭据解密脚本放进仓库**。

### 2. §2 剩余真片段脱敏：**App 侧真片段 = 0**

- 🔴 **第一版扫描器有真缺陷（零鉴别力）**：用了 hook 自己的 `meeting_phrases.txt` ⇒ 命中 **0** ⇒ **不能证明「已清理干净」**。
  ⇒ 改用**独立滑窗词表**（语料源＝`corpus_meta.json` 的 42 个 SPE/QGS 参考转写与译文 ＋ 改写时移除的工作树副本 ＋ 工作树里的 `*.mt.txt` MT 参考译文，共 **77 个语料源 / 5 057 条滑窗键**；**中文连续 12 汉字 / 英文连续 6 词，滑动 1 单位**）⇒ 与 hook 的「按句切」词表**不同源**。
- 🔴 **语料源要先分类**：3 个 `*_cli_output.txt` 是**应用运行日志**（含 transformers 告警、音频设备名、本地路径）⇒ 当语料会引入 **97 个路径误报** ⇒ **已排除**（真会议转写 19 个保留）。
- **本轮就地脱敏的 11 个文件 / 18 处片段**（全部换成 `〔会议片段已移除〕`）：
  - reviewer §0 第 3 条**明列的 5 个 App 路径**：`live_caption/live_caption_app.py`（L1703–1704）、`results/app/app591_acceptance_app119_allnpu_run20261121-033422.json`（L523）、`-035443.json`（L495）、`status/STATUS_ARCHIVE_2026-10.md`（L1265）、`status/archive/STATUS_APP_upto_20261030.md`（L5682）；
  - **本轮另外扫到的**：`results/app/app120_accept_v11_chain.json`（L529）、`app184_app051_accel_listen_manifest.json`（L62）、`app251_app067_deliverables_evidence.json`（L181/210/239/268/297）、`app501_app105_rc10_acceptance.json`（L137）、`app591_...-040755.json`（L509）、`status/app/STATUS_APP_sec213_detail_20261117.md`（L175–176）。
- **脱敏后独立重扫**（同一滑窗词表）⇒ **命中路径 11 → 2**，**App 侧真片段 = 0**。
- **剩余 2 个命中路径＝不属于 App，逐条说明**：
  1. `status/app/CORRECTIONS_APP.md`（L211）—— **reviewer 独占写入文件，App 只读不改**；那处是 reviewer 自己写的引用，不是 App 的产物。
  2. `status/archive/STATUS_ASR_upto_20261030.md`（L109 / L3057）—— **归 ASR 模块，App 不动**（reviewer §2 明示）。
- 🔴 **误报清单（reviewer §2：「误报逐条在 STATUS 里列出来」）**：
  - `c046_loop_guard.py`（通用短语）、`render_layer_units_diag.json` / `repo_` / `pkg_translator_fixes_test.json`（重复循环测试串）、`status/archive/STATUS_ASR_upto_20261030.md`（ASR 模块）⇒ **4 条误报**；
  - `Confucius4-R2T2` 里的 `MT2` 子串（ASR 模型名，**不是** MT2 翻译模型）⇒ **1 条误报**（本轮 §4 复核时发现并已排除）。
- 🔴 **`app172_desensitize.py` 不入库**（它含 7 处原文）⇒ 被 `.gitignore` 的 `results/app/app[0-9][0-9][0-9]_*` 规则挡住 ⇒ **只有「不含原文」的判定脚本才开白名单**。

### 3. §3 hook 修补 a–f：**27/27 正反测试全过**（临时克隆里实测）

| 项 | 处置 | 实测证据 |
|---|---|---|
| **a** 仓库根不写死 | 守卫改用 `git rev-parse --show-toplevel`（写死的 `REPO` 已删） | 临时 `--shared` 克隆里：干净文件 **rc=0**、违规文件 **rc=1** |
| **b** pre-push 按 stdin 的 ref 扫 | 逐条按 `remote_sha..local_sha` 扫；`remote_sha` 全 0 ⇒ `local_sha --not --remotes`；删 ref 跳过 | 推**非当前分支** rc=1（输出含该 ref）｜**新分支**按 `--not --remotes`｜**一次推多个 ref** 逐条输出 2 条｜**删 ref** 跳过且 rc=0 |
| **c** commit-msg 钩子 | 新增 `git_hooks/commit-msg`（同一词表、同一判据，**提交时就拦**） | 干净说明 **rc=0**｜含原句 **rc=1**｜无关说明 rc=0（**反证：判据非恒通过**） |
| **d** 解释器按序探测 | 固定路径 → `py -3` → PATH `python`；**打印实际用到的路径**；全找不到 ⇒ **exit 2** | 三份 hook 都打印「解释器:」；空 PATH 下走固定路径（rc=0）|
| **e** 白名单去重 + 收紧 | **只保留一处定义**（删掉头部重复块）＋ **60 条重复条目去重**；`results/**` 下 `.py/.sh/.ps1` **同样默认拦**；`*.tmp` **扩展名**也拦；每条白名单**必须登记理由**（fail-closed） | 白名单 **43 条 ⇔ 理由 43 条双向一致**、**0 重复**；`path_violation()` 实跑：未登记 `.py` 被拦、已登记放行、超 64 KB 失效 |
| **f** 正反测试 | `results/app/app172_hook_tests.py`（**测试数据不含会议文本**：原句**运行时**从仓外语料取，不落进仓库） | **27 项：PASS 27 / FAIL 0** |

- 🔴 **本轮实跑抓出并修掉的两个真缺陷**（reviewer 点名的场景，**不实跑就发现不了**）：
  1. **`rev-list` 的 `--not` 必须是独立参数** ⇒ 旧写法 `git rev-list "<sha> --not --remotes"` 报 `ambiguous argument` ⇒ **新分支永远扫到 0 个提交** ⇒ 闸门对新分支**完全失效**。⇒ 改成参数列表（`[sha, '--not', '--remotes']`）。**反证组**：字符串写法 rc=128，参数列表写法 rc=0 且返回 1 个提交。
  2. **工具脚本白名单形同虚设** ⇒ `results_raw_violation()` 里 `if ext not in _RESULTS_RAW_EXT: return None` 让 `.py` **绕过白名单检查** ⇒ 「默认拦」没生效 ⇒ 把 `.py/.sh/.ps1` 纳入判定范围，并在 `path_violation()` 里显式认白名单。**反证组**：把一条白名单条目移出集合 ⇒ 同一路径立刻变成「被拦」。
- 🔴 **既有单测回归**：`results/app/test_app169_hook_results_gate.py` 实跑 **121/121 PASS**（改前 113 项，改后新增 8 项覆盖新口径）。
- **测试脚本一律装到克隆里时**还要**把守卫本体一起复制过去**（`git clone` 克隆的是**已提交的树**）⇒ 否则克隆里跑的是旧守卫 ⇒ 判据全失效（本轮第一版就是这么假 FAIL 的）。

### 4. §4 交付副本（`Confucius4_LiveCaption_v2.7_delivery`）补完

- **README_zh / README_en**：
  - 删掉与 L18/19 矛盾的「显存吃紧时那一档仍用 MT2」；
  - 把**把 MT2 / INT4-CW 当作现行**的段落全部改成**当前真实状态**（包内 `models/mt/` **只有 `mt3-int8sym-cw-q`** ⇒ INT4-CW 档位在代码里存在但**模型目录不在包内** ⇒ 实际不可用）；
  - `--mt-engine` 示例改成 `npu_int8cw` / `gpu_int8cw`；取值表删掉 INT4 两档；排障说明的模型目录改成 `mt3-int8sym-cw-q`；
  - 删掉对**不存在的** `results\mt2_accuracy.md` 与 `results\` 的引用（`results/` 是**空目录**）；
  - **版本历史保留**，但明确标成「旧版本 / 仅供追溯」；
  - 🔴 **模型名按包里实际的文件改**：本轮 §5 实跑 `--check` 的输出写的是 **「翻译后端（Hy-MT3-1.8B）」** ⇒ README 里的 **Hy-MT2-1.8B 全部改成 Hy-MT3-1.8B**（现行段落 **0 残留**；历史段落保留）。
- **38 个 gradio node_modules** ⇒ **补回来**（理由：源 v2.7 里存在 ⇒ 交付副本少文件就是缺口；gradio 前端构建产物缺失会影响 gradio 界面）。**实测已补 38 个文件**。
- **`package_profile.json` 的 note** ⇒ 改成面向客户的说法（**去掉** APP-118 编号／MiniMVP／SpecialMVP／过期的 EXT v0.4.18）。
- **`cuda_env/Scripts/activate` / `activate.bat`** ⇒ 绝对路径 `C:\Users\Trekker-PTL\_fq3tts_env` 改成**相对路径**（复核：**两文件均无 `Trekker-PTL`**）。
- **34 个 exe 的 shebang 路径** ⇒ **删掉**（理由：**主路不依赖它们** —— 交付走 `python/python.exe` + `app/`，CUDA TTS 用 `cuda_env/python.exe` 直接调解释器；启动脚本对 `Scripts/*.exe` 的引用**实测 0 处**；留着反而暴露开发机路径）。**已删 34 个**（有备份）。
- **源 v2.7 未被动过**：源 **48 836 文件**，最新 mtime 仍是 **2026-12-03 15:08:20**（拷贝时刻之后 **0 个文件**被改）⇒ 用户的自用目录未被触碰。

### 5. §5 包外验证与冷启动规则

- **§5-1 禁 junction / 符号链接** ⇒ `shared/app172_pkgout/pkgout_guard.py`：检查包外验证目录里有没有指向**真包**的 junction（Windows reparse point）/ 符号链接 ⇒ 有 ⇒ **拒绝**（fail-closed）；强制 `PYTHONDONTWRITEBYTECODE=1`；**包目录前后**对比文件数 / 字节 / 最新 mtime。
- **§5-2 冷启动断言** ⇒ `shared/app172_pkgout/coldstart_assert.py`：首臂开始前断言**缓存目录与 LOCALAPPDATA 隔离目录条目数 = 0** ⇒ 断言写进证据 json；不成立 ⇒ `timing_valid=false` 且**不跑命令**。
- **§5-3 Start_Bridge 默认设备** ⇒ 🔴 **本轮没有改 `ext/`**（reviewer 明示「不要自己改 ext/」）⇒ **只写清要改哪里、怎么改**（写进 `Start_Bridge.bat` 的注释）：
  - ASR = `GPU.0`（`ext/bridge/config.py:236` `DEVICE_ASR`）⇒ **已符合**；
  - MT = `AUTO` ⇒ 运行时解析成 **NPU**（TTS 走 CUDA 边车时）或 `GPU.0`（`ext/bridge/config.py:246` + `ext/bridge/engine_runtime.py:646-656`）⇒ 要 **GPU.0**：把 `DEVICE_MT` 默认值改成 `"GPU.0"`，或由 `Start_Bridge.bat` 设 `EXT_MT_DEVICE=GPU.0`；
  - TTS = `AUTO` ⇒ 有 CUDA 边车就走 **CUDA**，否则 NPU（`ext/bridge/config.py:242` + `ext/bridge/engine_runtime.py:741-776`）⇒ 要 **NPU**：把 `DEVICE_TTS` 默认值改成 `"NPU"`，或设 `EXT_TTS_DEVICE=NPU`。
- **§5 末段：持锁在交付副本上实跑**（`machine_lock.py run --module app`，锁空闲时取得）：
  - `--check` ⇒ **rc=0**（11.4 s）；输出实测「翻译后端（**Hy-MT3-1.8B**）」「本包不附带该量化版本」；
  - **CLI 60 s 冒烟**（`app119_clip_0_60.wav`，ASR/MT=GPU.0、TTS=NPU、目标 zh）⇒ **rc=0**（303.4 s，**首次运行 TTS 编译模型**占了大部分）⇒ **n_error 行 = 0**；
  - **冷启动断言**：cache 目录 **0** 条、隔离 LOCALAPPDATA 目录 **0** 条 ⇒ `ok=true` ⇒ **`timing_valid=true`**；
  - **包目录前后**：**41 788 文件 / 24 957 260 353 B / 最新 mtime 1796568392.457** ⇒ **完全一致**（`package_unchanged=true`）。
  - 证据：`status/app/app172_pkgout_verify.json`（**放 `status/app/` 而非 `results/`** ⇒ `results/**` 下的 `.json` 会被路径闸拦）。

### 6. §6 验收

- **第 1 节**：`git ls-files` 里**没有** `_app291_*` / `app171_status_email_*` / `app171_fetch_sent_email.py` ⇒ **实跑 0 命中** ✔；待命轮在 reflog 里**没有新的 push** ✔（本轮只推**执行纠偏**的这一轮）。
- **第 2 节**：独立滑窗词表重扫 ⇒ **App 侧真片段 = 0**；剩余 2 个命中路径已逐条说明（reviewer 独占文件 ＋ ASR 模块）✔。
- **第 3 节**：a–e 每项都有正反测试 ⇒ **27/27 PASS**（临时克隆里实测）✔。
- **第 4、5 节**：交付副本里 MT2/INT4 的「现行」说法 **zh 5 处 / en 5 处**（**全是版本历史里的记录**，已标注「旧版本」）＋ 现行段落的 Hy-MT2 **0 残留**；冒烟证据里包目录前后文件数与最新 mtime **一致**；**没有 junction** ✔。
- **§6.3 收尾指纹（与开工同一口径，逐字节一致）**：`status/app/CORRECTIONS_APP.md` = **93 047 B**／SHA256 **`35ab06ba489983f149790589fef86440a2485ca910a3f8b9b90c4a0f3159c7db`**／mtime **2026-12-06 20:27:58**／**28 条**（max **APP-172**）⇒ **与开工指纹完全一致** ⇒ **reviewer 本轮中途未追加新条目**，该文件**本轮一个字节未改**。

### 7. 本轮**没有**做的事（纪律）

- **未改** `status/app/CORRECTIONS_APP.md`（只读）；
- **未提交**它（reviewer 的 ` M` 原样保留）；
- **未吞** `status/asr/STATUS_ASR.md` 的 ` M`；
- **未改写历史、未 force push**；
- **未打包**（用户长期规则：不通知 ⇒ 不打包）⇒ **交付副本与源 v2.7 都没有打 zip**；
- **未签** ACCEPTED；
- **未动**用户自用的 `Confucius4_LiveCaption_v2.7`；
- **未改** `ext/`（只写清改哪里）；
- **未调用** MiniMax（质量判定由 reviewer 回转写）；
- **未在 CPU 上跑推理/测速**（§5 的验收在**持锁**下跑）。
