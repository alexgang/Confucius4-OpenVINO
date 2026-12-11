# STATUS_APP

last_ack: APP-191
更新时间: 2026-12-11 17:42:01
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

## §326 执行 **APP-176 / APP-177 / APP-178 / APP-179 / APP-180**（`last_ack` APP-176 → **APP-180**，2026-12-11 01:51:04）｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec326_detail_20261211.md`（**9542 B**／正文块 SHA256 `8ae956a78fdc51d6461d9c87131feddcb3b91f413ee5a0631ab6e14183069fff`）

## §327 执行 **APP-181 / APP-182 / APP-183 / APP-184**（`last_ack` APP-180 → **APP-184**，2026-12-11 04:57:27）｜**APP-181 二次启动 930 s 未就绪已查清＝门禁脚本问题（非产品缺陷）**；**冒烟两项判据已按裁定改正**；**v1.2.2 zip 已作废改名 HOLD、r2 已重打并隔离实跑 14/14**；**试听 4 段已重切（25/25/25/20 s，原声+配音混音）**；**§5 关于历史 zip 的结论已按 APP-184 更正**；**回收站清单已取证（未恢复、未再清空）**｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec327_detail_20261211.md`（**21035 B**／正文块 SHA256 `f469078776d545458878cc8c16632e0b389717d463105437faa82e114e63bc41`）

> **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec327_detail_20261211.md`（**21034 B**／正文块 SHA256 `494cb733aea4c9a6e4c518f187a744178afbe0caa223d589ff6b86f6460c65c9`）
> —— 本节要点（完整口径、逐条证据、原始字段见 companion）：
>
> **§0 开工指纹**：CORRECTIONS_APP.md **115 386 B／SHA256 `6bc9a8e2…22d26`／mtime 2026-12-11 02:16:22／36 条／max APP-183**；QQ 邮箱三封 APP-181/182/183 与局域网文件**逐条一致**；**APP-184 是本轮执行中途追加的**（→ 37 条／116 918 B／SHA256 `11a12de0…49593`）⇒ §5 已按它重写。
>
> **§1 APP-181（已查清，非产品缺陷）**：v2 暖臂 `tail` 只有 3 行 ⇒ **卡在开默认音频设备**（连「播放流已启动」都没打出来），**不是编译慢、不是产品热启动慢**；另查出 v2 冷臂 `rc=None` 假 FAIL。**v5 走产品 CLI 门禁 8/8 过**：冷 **就绪 +270.5 s／加载 268.6 s／20 句／rc 0**；热 **就绪 +14.8 s／加载 12.8 s／命中 tts_npu_cache（11 个 blob）／20 句／rc 0／82.06 s**。⇒ **产品事实**：产品 CLI **从不传 `--tts-cache-dir`** ⇒ 真实缓存在 `LOCALAPPDATA\Confucius4LiveCaption\tts_npu_cache`（该参数是空转）。
>
> **§2 APP-182 §一（判据已按裁定改正）**：`pyvenv_relative_home` ⇒「**有 pyvenv.cfg 才检查**」；`no_cuda_artifacts` ⇒「**只查 CUDA 运行库与 cuda_env 目录**」；改动落 `app179_extract.py` ＋ `app179_smoke_fixed.py`。
>
> **§3 APP-183 §一（zip）**：旧 zip ⇒ **`…_v1.2.2_HOLD.zip`**（不删）；🔴 **旧 zip 的 64 个 websockets 全在 `.runtime_deps/`，site-packages 下 0 个** ⇒ EXT 必然报缺依赖；`C:\lc122_iso` 里有 websockets 是因为**上一会话打完 zip 才装进源包**⇒ **打包时序缺陷，非产品缺陷**。import 全量检查 **22 目标／14 OK／8 个「缺」逐一定性均无需补装**。**r2 = 5 312 555 309 B／10 992 条目／testzip 干净／.pyc 0**；首个 r2（混 52 个 .pyc）⇒ 改名 **`…_r2_HOLD.zip`** 保留，89 个 .pyc **改名挪到包外隔离（可还原）**。
>
> **§4 APP-183 §二（试听 4 段全 PASS）**：**25/25/25/20 s**（开头/中段/结尾 ＋ **G-048 前后各 10 s**），**原声+配音混音**，非零占比 **0.963/0.985/0.970/0.992**；落 `LiveCaption_MiniMVP_v1.2.2_r2_listen\`。修掉两个脚本口径缺陷：① **混音路径无扩展名** ⇒ soundfile 落盘失败（**顺带更正 §326 的「本形态不生成」说法**）；② **缓冲区开成 898 s** ⇒ seg3 全零 ⇒ 改「只按原声长度」＋ **新增「非零占比 ≥ 0.5」判据**。
>
> **§5 APP-184 §1（历史 zip 结论已更正）**：上一稿「从来没在本机存在过」**是错的**。按证据：**v1.1.1.zip**（5 212 403 155 B／11-23 10:31:48／**11-25 磁盘实测**／**§233 记「发客户发它」**）、**v1.1.zip**、**v1.2.zip**、**v1.2.1.zip**（12-01 后被 reviewer 改名 `*_RETIRED_BAD_20261202`）、**v2.0/v2.1/v2.2.zip**（v2.1 路径仍记在 `results/app/DELIVERY_2.1.json`）——**逐条见 companion 表**；**现在全盘 0 命中** ⇒ **很可能在 §326 清空的 435 GB 里、已不可恢复**。🔴 **顺带更正本模块旧口径**：「**v2.x 历来无 zip**」**不对**（v2.0/v2.1/v2.2 都打过）。**§326 说的「全部保留」指【目录】，目录确实都在**。**回收站现状 6.82 GiB／155 条**（含 `$I` 元数据可还原原路径），**点名 10 个 zip 全部 0 命中** ⇒ **本轮未清空、未恢复、未删任何东西**。**shim 溯源**：`…\WorkBuddy\versions\5.12.3\…\sandbox-center-runtime-kit\shim\`（`sitecustomize.py` 拦 python 删除 API ⇒ 改送回收站；`safe-delete-bulk-guard.*` 批量守卫，阈值 `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD`，本轮实测 50）⇒ **对 App/ASR/TTS/MT/EXT/LFM 全部会话生效**，**不随包分发**。
>
> **§6 r2 隔离实跑 14/14**：冒烟 9 项全过（含 **websockets 包内真 import ⇒ 17.4**）；**EXT 服务就绪=True／WS 握手成功（下行 37 条）／TTS 段数 35**；**App 本体 rc=0／rows 34／eos 34／丢弃 0／失败 0**。修掉第四个脚本缺陷：**EXT 配对 HTTP 端口 = BRIDGE_PORT+1** ⇒ 我传的 8766 被抢占 ⇒ WS 握手 404 ⇒ 改 8770。
>
> **§8 边界**：**不签 ACCEPTED、不外发、不做 SHA**；**未删任何 zip/目录/模型/结果数据**、**未清空回收站、未恢复**；**未改客户包内容**（只把 .pyc 改名挪到包外）；**未修改 CORRECTIONS_APP.md**（只读）。🟡 **本条需等 reviewer 复核**：「很可能在 §326 清空的 435 GB 里」是**推断非直接证据**；并请裁定**是否授权发邮件问用户**是否需要找回这些 zip。

## §328 执行 **APP-181 / APP-182 / APP-183 / APP-184** 的**收尾核验轮**（`last_ack` 仍 **APP-184**，2026-12-11 06:55:38）｜**§326/§327 已整块归档并落库；§327 companion 头部字节数/SHA 已更正；两处待裁定项上抛**｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec328_detail_20261211.md`（**6675 B**／正文块 SHA256 `f26238cc0c6c55c07f34b2aac9fd4be6b5b63d755b43951ae4f326bf37286b6a`）
## §329 执行 **APP-185**（`last_ack` APP-184 → **APP-185**，2026-12-11 07:26:50）｜**APP-184 的两项裁定已收下；历史 zip 口径写明是推断、不再取更强取证；不替主会话问用户；r2 不签 ACCEPTED 不外发；转入 APP-159 待命；回收站保持原样未动**｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec329_detail_20261211.md`（**11361 B**／正文块 SHA256 `5643e300fc7ce740e5c433fba9a74576c52b0aba27c1f540d67d2fc0b0b56fb5`）

> —— 本节要点（完整口径、逐条证据、原始字段见 companion）：
>
> **§0 本轮性质**：🔴 **开工时是待命轮**（六通道全查，max APP-184 ＝ `last_ack`）⇒ 按 **APP-159 §2** 本应只写一行；**但 reviewer 在本轮执行中途（07:16:01）追加了 APP-185** ⇒ 按 **APP-159 §3「有新纠偏就照常执行」**，本轮转为**执行轮**。**APP-185 两通道一致**（局域网 `## APP-185` 与 QQ 邮件 `msg_wMta9NJAQjLB8hxD9CMG0LYm81kwQwMsO2Lglv6P-dZw1g` 正文逐条相同）。
>
> **§1 四条裁定全部落地**：① 历史 zip 口径**接受**、**显式标注为推断**、**不再做更强取证**；② **不发**问用户的邮件（主会话已自行告知用户）——本轮 `sent` **0** 封新增；③ **r2 不签 ACCEPTED**（源包内实测 **0 个 `ACCEPTED.json`**）、**不外发**、**不做 SHA**，等用户试听；④ 回到 **APP-159 待命口径**，**回收站只读、155 条未动**。
>
> **§2 关键实测**：r2 zip **5 312 555 309 B**／**10992** 条目／顶层 `LiveCaption_MiniMVP_v1.2.2`／websockets **56**／压缩率 **77.7 %**／打包 **516.4 s**；隔离实跑门禁 **14/14**（EXT rc=0／就绪 True／WS 下行 **37** 条／TTS 段 **35**／App rc=0／rows **34**／丢弃 **0**／失败 **0**）；门禁 v5 冷臂就绪 **+270.5 s**（真编译）、热臂 **+14.8 s**（命中 `tts_npu_cache`，11 blob），两臂各出声 **20** 句 rc=0；试听 4 段 **25/25/25/20 s**、非零占比 **0.9634/0.9848/0.97/0.9918**、`verdict=PASS`；试听落盘 `…_v1.2.2_r2_listen`（3×1 200 044 B ＋ 960 044 B ＋ `HOWTO.txt` 934 B）；回收站 `$I` **215** 行／`$R` **163** 项／**7 323 778 513 B（6.82 GiB）**，7 个历史 zip 命中 **0**；机器锁 **FREE**。
>
> **§3 历史 zip 最终口径（=推断）**：这 7 个 zip **确实存在过**（§327 §5 表格＋`DELIVERY_2.1.json` 支撑）；**现在不在原路径、也不在回收站**；**最可能在 §326 清空的 435 GB 里、已不可恢复** —— 🔴 **此句是推断而非直接证据**（回收站元数据已随清空消失＋全盘 0 命中），按 APP-185 §1 **不再做更强取证**。**包目录全在，丢的只是 zip 形态**。
>
> **§5 本轮自查发现 2 处遗留不自洽（只登记、不自修，APP-159 §4）**：🔴 §327 在 STATUS 里有**两条数值互相矛盾的 companion 指针行**（第 122 行 21035/`f4690787` vs 第 124 行 21034/`494cb733`）—— 本轮逐窗口复算表明**两个数字各自都能命中一个真实窗口**（含尾换行 / 不含尾换行），而 §326／§328 的惯例是**含尾换行** ⇒ 上一轮称「归档时算错」**不成立**；**请 reviewer 裁定**是否统一口径。🟡 §328 companion 表格「EXT TTS 段数 = 0」与实算 **35** 不符 ⇒ 判为转写笔误，同样只登记。
>
> **§6 §328 companion 自洽复核 PASS**（6675 B / `f26238cc…` 命中；§327 正文块 `a02d4710`→当前逐字节相同）。
>
> **§7 指纹**：开工 **116 918 B／`11a12de0…`／04:46:29／37 条／max APP-184**；收尾 **117 504 B／`1988f9f6…`／07:16:01／38 条／max APP-185** ⇒ **如实记录：不是「SHA 零改动」**（reviewer 中途追加了 APP-185）；该文件**全程只读**（未写、未 add、未入库、未提交）。`last_ack` APP-184 → **APP-185**。

## §330 执行 APP-186/187/188/189/190/191（`last_ack` APP-185 → **APP-191**，2026-12-11 17:42:01）｜OV 全升 2026.5；600 s 7/7 + 环回 634.77 s；**underflow 口径未闭合、环回采集地板 99.74 % ⇒ r2 暂不交客户，已发信待裁定**｜完整证据 ⇒ `status/app/STATUS_APP_sec330_detail_20261211.md`
- **§0 指纹/接管**：开工 `CORRECTIONS_APP.md` 127 854 B / 13:01:26 / 44 条 / max APP-191（按 APP-191 §5 **不报 SHA**），全程只读；QQ 最新 App 信 = APP-191，无 APP-192。TAKEOVER 上会话（note「600 s PASS 7/7；环回录音在跑」）⇒ 从断点接手，未重跑 600 s。
- **§1 APP-188 已完成**：13 个环境最终全 `UPGRADED` / `check.ok` / 无冲突（dev = 2026.5.0 三件套，设备 CPU/GPU.0/GPU.1/NPU）；冻结包未动。EXT 单测 A/B 两臂 69 套 / 2037 pass / 75 fail 逐项相同、0 新失败；dev `--check` rc=0 / 18.04 s（`app188_dev_check/result.json`）。
- **§2 APP-191 §1 已完成**：r2 包 CLI 600 s（`app191_run600/app191_run600.json`）`covered_seconds=600.0`、rc=0、rows=165、丢 0 / 错 0、`p50=3.3247 s` / `p90=6.733 s`、gates **7/7 PASS**。
- **§3 APP-186 §2 / §187 / APP-191 §1 已完成、需 reviewer 复核**：只认环回录音（`app191_listen/app191_listen_loopback.json`，634.77 s）；新目录 `LiveCaption_MiniMVP_v1.2.2_r2_listen2`（3×2 400 044 B + HOWTO 1 126 B），旧目录未动。计数=ring 缺块补零：离线 13 957 次 / 595 365 ms ≠ 真播 300 次 / 11 519 ms；165 句里 82 句 ≥50 ms 静音、≥1 块 15.685 s（MISMATCH），合成器自身词间静音 245.842 s / 3310 处 ⇒ 主因非 underflow。🔴 连续音控制静音占比 0.9974 ⇒ 采集不可信，30 % 配音占比与空洞判据均不能定性产品；按 APP-186 §2 已发信，**r2 暂不交客户**，等裁定。
- **§4 APP-189 已完成**：v2.7 进程 0 后备份 8 项 / 1179 文件 / 271 014 256 B 到 `_backup_v27_ov2641_20261211`；三件套升 2026.5，2026.4 DLL 残留 0；`--check` rc=0 / 26.2 s，CUDA/NPU 各 5 句播完 5 丢 0（TTS 就绪 43.9 / 13.5 s）；两臂落盘失败是无 `.wav` 扩展名的 harness 缺陷，未回滚。
- **§5 APP-190 已完成**：git rm 暂存 10 个凭据解密脚本（普通提交、不 force）；四词词表 4/4、闸 C 6/6、闸 D 18/18 PASS；preset_B 480 044 → 336 044 B，旧件挪 `_retired\preset_B_480044_old.wav` 未删；三项待办只登记。
- **§6 APP-191 §2/§4/§5 已完成**：App 侧补 `--tts-cache-dir`（`live_caption_app.py` + `tts_service.py`），r2 不改、下次重建生效；缓存路径不含 OV 版本、文案规则未成文 ⇒ 不改名待裁定。§326 删除清单与六目录只读核对见 companion；未删未恢复，磁盘 279 GB > 50 GB。
- **§7 边界/收尾**：未签 ACCEPTED、未外发、未打包、未做 SHA；未改 `CORRECTIONS_APP.md`；旧包旧 zip 未覆盖；机器锁 FREE。收尾复核该文件 127 854 B / 13:01:26 / 44 条 / max APP-191，与开工一致（未追加）。
