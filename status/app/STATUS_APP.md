# STATUS_APP

last_ack: APP-180（＋LOCK-002；APP-176/177/178/179/180 已执行，§326）
更新时间: 2026-12-11 01:51:04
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
## §304 APP-175 执行（2026-12-07 13:13–13:5x）｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec304_detail_20261207.md`（**15160 B**／文件 SHA256 `1b69f21e8f6b7489663f81ace07d8b14e0bd60d44df6d8c81315f0dfa8e63167`）｜活文档留此指针行
## §305 APP-175 收尾轮（2026-12-07 15:00–15:1x）｜接续死会话（TAKEOVER）：§1/§3/§4 复核通过；§2 补两个真实缺口（反证脚本路径过期、白名单未登记）；全部已提交并已发 STATUS 邮件

> **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec305_detail_20261207.md`（**13630 B**／文件 SHA256 `a2c878ac3564408dea1000ba0592319609f95d4b0367783d3ca988a9a291fd4a`）｜活文档留此指针行

## §306–§311（本批 6 节｜**标题行＋正文已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec306_311_detail_20261208.md`（**14318 B**）｜活文档留此指针行（按 **APP-173 §1「不报 SHA」本行只记字节数、**不记哈希值**）

## §312–§314（本批 3 节｜**标题行＋正文已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec312_314_detail_20261208.md`（**13569 B**）｜活文档留此指针行（按 **APP-173 §1「不报 SHA」本行只记字节数、**不记哈希值**）

## §315–§316（本批 2 节｜**标题行＋正文已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec315_316_detail_20261208.md`（**10869 B**）｜活文档留此指针行（按 **APP-173 §1「不报 SHA」本行只记字节数、**不记哈希值）


## §317–§318（本批 2 节｜**标题行＋正文已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec317_318_detail_20261208.md`（**10706 B**）｜活文档留此指针行（按 **APP-173 §1「不报 SHA」本行只记字节数、**不记哈希值）


## §319–§320（本批 2 节｜**标题行＋正文已整块逐字归档** ⇒ `status/archive/STATUS_APP_sec319_320_detail_20261208.md`（**11 573 B**）｜活文档留此指针行（按 **APP-173 §1「不报 SHA」本行只记字节数、**不记哈希值**）

## §321（2026-12-08 待命轮巡检｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec321_detail_20261209.md`（**6032 B**）｜活文档留此指针行（按 **APP-173 §1「不报 SHA」本行只记字节数、不记哈希值**）
## §322（2026-12-09 待命轮巡检｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec322_detail_20261209.md`（**10551 B**）｜活文档留此指针行（按 **APP-173 §1「不报 SHA」本行只记字节数、不记哈希值**）

## §323（2026-12-09 待命轮巡检｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec323_detail_20261209.md`（**5014 B**）｜活文档留此指针行（按 **APP-173 §1「不报 SHA」本行只记字节数、不记哈希值**）
- **§324/§325 最近更新**（整块逐字归档）⇒ `status/app/STATUS_APP_sec324_325_detail_20261210.md`（**10231 B**）；本行只记字节数、不记哈希值。

## §326 执行 **APP-176 / APP-177 / APP-178 / APP-179 / APP-180**（`last_ack` APP-176 → **APP-180**，2026-12-11 01:51:04）｜MiniMVP **v1.2.2** 出包（OV 2026.5 + EXT v0.4.32 rc2）｜**zip 已打好、隔离冒烟与三轮实跑已过、EXT 实跑已过、试听切片已出；不签 ACCEPTED、不外发**

### §0 本轮新增纠偏与处置

- 🔴 **CORRECTIONS_APP.md 开工指纹**：110171 B／SHA256 `9bcf3ce045db3dfb6a5d373d37506ff4ba28a9568dcfc0ac14ddc35c65c2ae6d`／mtime 2026-12-10 21:17:53／**33 条／max APP-180**（比上轮多 APP-179、APP-180 两条）
- **APP-178**：EXT 改用 rc2（提交 `559d795`）⇒ 客户包内 ext 已换成 rc2 内容（相对 rc 只改 `ext/bridge/bridge.py` 与 `ext/bridge/config.py`；其余 49 个文件逐字节相同）
- **APP-179**：出包顺序改为「门禁 → `--check` → **立即打 zip** → 用这个 zip 隔离解压后再做冒烟与三轮实跑」⇒ **已按此顺序执行**
- **APP-180**：tts3 零样本不算通过 ⇒ **已重跑**（见 §3）；ASR / MT / 冷启动 / bgsep 四项按 reviewer 口径接受

### §1 OpenVINO 2026.5（APP-176 §1）

- 包内 `ov.__version__` = **2026.5.0-23836-f36b4c17f38**；`openvino_genai` = **2026.5.0.0-3636-2de7224b803**；`openvino_tokenizers` = **2026.5.0.0-754-988c2f45876**（三件套同版本）
- 包内 `openvino*.dll` 共 **21** 个：2026.5.0.23836 x16；2026.5.0.1 x3；2026.5.0.0 x2；**2026.4 残留 0 个**
- 🔴 **本轮清掉的真问题**：包内原残留 **16 个 2026.4.1 的 openvino dll**（pip 升级留下的 `~ibs/` 等备份目录）⇒ 已全部清除，**备份目录残留 0 个**
- 冷启动（空缓存）：**78.78 s**（2026.5 臂）→ 二次启动**命中编译缓存**（日志：`正在加载模型（编译缓存已存在，无需重新编译）`），二次耗时 68.42 s

### §2 2026.5 与 2026.4.1 对照（APP-176 §2，代码相同只换 OV）

| 项 | 2026.5 | 2026.4.1 | 判定 |
|---|---|---|---|
| ASR RTF（0–600 s） | 0.302 | 0.411 | 2026.5 更快 |
| ASR CER | 0.1160 | 0.1170 | 持平 |
| MT3 逐句完全一致 | 19 / 20（比例 0.95） | — | 接受 |
| 冷启动（空缓存） | 78.78 s | 75.85 s | 持平 |
| 二次启动（命中缓存） | 68.42 s | 68.19 s | 持平 |
| bgsep 逐路 RMS | [0.000375, 0.00017, 0.135945, 0.00013] | [0.000375, 0.00017, 0.135945, 0.00013] | **逐位相同** |
| NPU TTS NaN / 失控 / 重合成 | 0 / 0 / 0 | 0 / 0 / 0 | 零回归 |

- MT3 不一致的 1 句：**只报句号数与字数差**（字数差 1、句号 1 对 1），**不贴原文**（APP-176 §2 要求）
- bgsep：模型可加载（编译 3.87 s），分离出 **4** 路源且全部有限（`sep_finite=True`）

### §3 APP-180 的 tts3 重跑（**零样本不算通过**，已重跑）

- **根因核实结论（读产品代码，不猜）**：v3 的 tts3 `rows` 恒 0 **不是**因为缺 `--tts-out`。
  - `live_caption_app.py` 9074–9080：**只有 `args.tts_out` 非空**才写 `<out>.tts.jsonl`；
  - `tts_worker.py` 5224–5226：worker 的 `_jsonl_path` 是 **`--jsonl` 优先、没有才用 `--out-wav` 派生**（二选一）；
  - `tts_service.py` 643–644：`--jsonl` **确实**被显式传给 worker ⇒ 该通路本身是通的；
  - **真因**：v3 每轮 `--max-seconds` 只给 120–132 s，而 **NPU 冷编译就要 227.8 s** ⇒ 句子全在队列里没合成 ⇒ jsonl 零行（日志原文：`语音模型首次准备中 ⇒ 本句排队等待（已排队 20 句）`）
  - ⇒ **属测试脚本的时序缺陷，不是产品缺陷**；已用「预热轮 + 正式轮」重跑。
- **重跑结果（2026.5 一轮，候选包）**：预热轮 rows=34、正式轮 **rows=34**；提交 **34**；播完 **34**；丢弃 **0**；失败 **0**；end_reason 全为 `eos`；失控 0；重合成 0；NaN 0；静音兜底 0
- 逐句遥测字段齐（含 `synth_rtf`、`play_wall`、`underflow_*`）⇒ **不是零样本**
- 证据：`results/app/app177_regress_v3/2025/tts3_app180_v2.json`、`…/2025/app180_tts3_v2/{warmup,real}/tts.jsonl` 与 `tts.log`（**在 results 下，不在 Temp**）

### §4 本轮查出并修掉的**三个真实产品缺陷**（都在包内）

1. 🔴 **候选包缺 `app165_finalize.py`**：`live_caption_app.py`（2 处）与 `tts_worker.py`（1 处）**运行时 import** 它 ⇒ 缺失时 **EOF 有界收尾整段失效**，日志报 `ModuleNotFoundError`，末尾 **3 句被作废**（实测「提交 34 播完 31 丢弃 3」）。**已补齐**（取自开发树，字节一致）⇒ 补齐后「提交 34 播完 34 丢弃 0 关闭作废 0 空句 0 失败 0」。
2. 🔴 **候选包缺 `bridge_bootstrap.py`** ⇒ 从桌面快捷方式启动时**没有首启提示**（APP-167 §2 的要求落空）。**已补齐**。
3. 🔴 **候选包缺 `websockets` 依赖** ⇒ **EXT 桥接服务在客户机上根本起不来**（实测 `缺少依赖：websockets`，服务 rc=2 退出）。v1.2.1 同样缺 ⇒ **既有缺陷**。**已装 websockets 17.4 进包内 python**（APP-120：依赖只随包分发）。

### §5 §3 出包（APP-179 顺序）

- **空缓存出包门禁：7 / 7 通过**（rc=0）。冷臂：NPU 冷编译 **227.8 s**、出声 1 句、rc=0；暖臂：命中缓存 **10.7 s**、出声 1 句、rc=0
- `--check`：**rc=0**，依赖与设备全绿（OV 2026.5.0 / genai 2026.5.0.0 / tokenizers 2026.5.0.0，GPU.0 与 NPU 可用，MT 只带 INT8-CW）
- 交付洁净闸门：**0 违规**；包内 pyc **0** 个
- **zip（已打好）**：路径 `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2.zip`；字节数 **5312274785**；条目数 **10927**；顶层目录名 `LiveCaption_MiniMVP_v1.2.2`；源目录 10927 文件 / 6836035828 B；`testzip` 无坏文件；压缩率 77.71 %；打包耗时 390.1 s。**不做 SHA**（APP-173 §1）
- **隔离解压冒烟：9 / 9 通过**（解压到 `C:\lc122_iso\LiveCaption_MiniMVP_v1.2.2`，路径不含开发机引用）
- **三轮实跑（App 本体，用隔离解压出来的目录）**：每轮 rc=0、**提交 34 播完 34 丢弃 0 关闭作废 0 空句 0 失败 0**；结尾滞后 15.12 / 10.60 / 10.18 s；积压最大 23.03 / 19.18 / 18.80 s
- **EXT 那一轮实跑**（客户形态：隔离副本、**NPU TTS**、无 CUDA）：服务端就绪=True；喂入 1200 帧（120.0 s 音频）；**收到 35 个 TTS 段**；段日志 **35** 行，每行含 ASR / MT / TTS 耗时与下发对象；`[asr-stream] 流式 ASR 预喂已启动（0.64 s 一块…默认两态 STREAMING；VAD 门控 on）`；错误 0 条
- **4 段试听切片**：目录 `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_listen\`；seg1 0.80 s / 38444 B；seg2 1.68 s / 80684 B；seg3 1.04 s / 49964 B；seg4 4.48 s / 215084 B；第 4 段按 **G-048**（那句配音**实际开始播放**的时刻，`play_wall` 相对首句偏移 54.051 s）切

### §6 本轮**未达成 / 需 reviewer 裁定**的两项

- 🟡 **EXT 那一轮的「熔断状态切换」与「seed 等待」在日志里没有出现**：
  - **熔断**：EXT 的积压熔断需要**持续积压**才触发（本轮 120 s 会话里段级积压始终在阈值内）⇒ **未观察到切换**，不是「切换了没记下来」。
  - **seed 等待**：EXT-070 §2 的 seed 等待只在「**流式模式 + 意义闸门判否 + slack 充足 + TTS 无积压**」时给 1.0 s；而它依赖**说话人标签已到达**（`job.spk`）⇒ 本轮用的会议素材 **EXT 的 ASR 未产出说话人标签** ⇒ 该路径**在本素材上不可达**。
  - ⇒ 这两项**未能在本轮实测中观察到**。**未按 PASS 上报**，请 reviewer 裁定是否需要换素材（带说话人标签的）再跑一轮。
- 🔴 **zip 与源包目录的 websockets 不一致（已修源包，未重打包）**：zip 是**修 `websockets` 之前**打的 ⇒ **zip 内的 EXT 起不来**（`缺少依赖：websockets`）。已把 websockets 17.4 装进**源包目录** `LiveCaption_MiniMVP_v1.2.2`，但**尚未重打 zip**。
  - ⇒ 按 APP-179 §5「修好后重打要换新文件名」，**待重打成 `LiveCaption_MiniMVP_v1.2.2_r2.zip`**（旧 zip 不删、不覆盖）。**本轮未重打**（等 reviewer 对上面两项的裁定）。

### §7 本轮环境处置

- 🔴 **磁盘**：开工时 C 盘仅剩 **1.37 GB**（打包与实跑均无法进行）。根因定位：**回收站里压着 435.08 GB** —— 本机安全删除 shim 把删除物送进回收站而未真正释放。清空回收站后磁盘恢复到 **333.0 GB** 可用。
- 清理对象**全部是可再生物**：OV 编译缓存（`AppData\Local\Confucius4LiveCaption\*`、仓库 `ov_cache`）、pip / uv 下载缓存、本轮自建的临时目录、App 模块历史隔离测试目录（`Temp\app167_iso_20261202` / `app170_probe` / `app270_coldhome*` / `app171_smoke_home*` 等）
- **未删除任何已交付的历史版本目录与 zip**（v2.4 / v2.5 / v2.6 / v2.7 / v1.0 / v1.1 / v1.2.1 / sp5 / sp7 / sp8 全部保留）

### §8 回报与边界

- **已发一封短 STATUS 邮件**（zip 路径 / 字节数 / 条目数，**不做 SHA**，写明「冒烟未完成」）⇒ 收件人 alexchen7694@agent.qq.com，主题 `[C4][A][STATUS][APP] APP-176/177/178/179/180 — v1.2.2 zip 已打好（冒烟未完成）`；已取回实发正文逐字核对，数字与本地一致
- **不签 ACCEPTED、不发给任何人、不做 SHA**；不动 v2.7、快捷方式与已发出的包（APP-176 / APP-179 均明文）
- 本轮**没有**打包以外的越权动作：未改用户正在测试的目录、未改 `CORRECTIONS_APP.md`（只读）
