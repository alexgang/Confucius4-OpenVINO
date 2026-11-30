# STATUS_APP §243 — 执行 **APP-146 / APP-147 / APP-148**（`last_ack` APP-145 → **APP-148**）

> 本节正文全文。**§242 及以前各节一字未改**。
> 头部 `last_ack` 由 `APP-145` 更新为 **`APP-148`**。
> 生成时间：2026-11-26（Asia/Shanghai）。

## §0 本轮性质

reviewer 于 **2026-11-26 12:20** 重写了 `status/app/CORRECTIONS_APP.md`
（18 308 B／7 条：`APP-001…004` ＋ **`APP-146`／`APP-147`／`APP-148`**）。
本轮按 APP-146 的**新队列**执行发版路径（MT3 ＋ EXT v0.4.22 ＋ NPU turbo
→ 重做候选目录 → 三轮实测 → 自查），并按 APP-147/148 补两项**不算哈希**的一致性检查。

🔴 **本轮有一个必须由 reviewer 裁定的阻塞点**（见 §6）：
**EXT 插件侧的 ASR 只支持 R2T2，而 MiniMVP 包只带 Qwen3-ASR-0.6B**
⇒ 三轮的每句 ASR 都失败 ⇒ **没有真实配音**（`n_segments_with_tts=0`）⇒
**APP-147 自查条件 1「没有模块起不来」不满足 ⇒ 本轮不打 zip、不签 ACCEPTED**。

## §1 APP-146 第 1 项 —— EXT v0.4.22（APP-138 第 2 项）

**两个提交，均已 push GitHub `live-dub-ext`**：

| commit | 内容 |
|---|---|
| **`d548285`** | EXT v0.4.22：MT3 优先 ＋ NPU turbo 统一判定 ＋ 过期断言改现行契约 ＋ `.gitattributes` |
| **`e901cad`** | EXT v0.4.22 补完：MT 模型名按**实际加载的目录**推导（日志不再写死 Hy-MT2） |

- `ext/engine_runtime.py` → `_resolve_mt_model_dir()` **先找 mt3**、再回退 mt2
  （`LIVECAP_MT_MODEL` 仍最高优先）；新增 `_mt_model_name()`，
  **日志/报错按实际加载的目录**写模型名（实测旧写法会写「Hy-MT2」而实际是 mt3 ⇒ **日志说谎**）。
- `ext/version.py` ＋ `extension/manifest.json` 同步为 **0.4.22**（两处必须一致）。
- `npu_turbo_props()`：**复用 App 的 `npu_turbo`**（EXT 已把 App 的 `app/` 挂到 `sys.path`）
  ⇒ 一处判定、App 与 EXT 同口径。

### §1.1 ext009 的 15 条 FAIL：**是断言过期，不是生产缺陷**

事实依据（不是"为了让测试过"）：

| 位置 | 现行值 | 旧测试写的 |
|---|---|---|
| `ext/config.py` `ADAPT_SPEED_MAX` | **1.70** | 1.30 |
| `ext/config.py` `ADAPT_TOTAL_RATE_MAX` | **1.70** | 1.30 |
| `ext/config.py` `ADAPT_LAG_FREE_SEC` | 0.5 | 3 |
| `ext/config.py` `ADAPT_GAIN_PER_SEC` | 0.15 | 0.025 |
| `ext/config.py` `ADAPT_MAX_STEP` | 0.20 | 0.10 |
| `extension/player.js` `speedMax` | **1.70** | 1.30 |

（11-16 用户决定："2.0× 听着不舒服 → 1.7×"。）
⇒ **只有测试文件还按旧值写** ⇒ 15 条 FAIL 全是断言过期。

改法：期望值**一律从 `ext/config.py` 的常量算出**（不写死数字）
⇒ 以后改契约只改 config、测试自动跟随；**区分力组保留并加强**。

### §1.2 判据的鉴别力（反证组）

- ext009：把契约上限篡改回 **1.30**（**仅临时副本**，不碰真实文件）
  ⇒ 测试 **FAIL（rc=1，2 条 FAIL）** ⇒ 断言不是恒真。
  产物：`.tmp_ext009_counterexample.py`（EXT 仓库内）。
- 全量单测 BASELINE vs AFTER（**用包内 python 3.12.10 跑**，APP-120 口径）：

| | 文件数 | rc 非零 | FAIL 用例 |
|---|---|---|---|
| BASELINE（干净 HEAD） | 39 | **15** | **62** |
| AFTER（本轮） | 40 | **14** | **47** |

⇒ **无任何测试变差**（逐文件比对：变差 0 个）；ext009 由红转绿（fail 15 → 0）；
新增 `test_ext0422_mt3_turbo.py` **17/17 PASS**（含反证组）；
其余 14 个红文件是**基线既有的环境/历史问题**（非本轮引入）。
产物：`live_dub_ext/results/ext0422_all_tests{,_BASELINE,_AFTER}.json`。

## §2 APP-146 第 2 项 —— APP-139 的 NPU turbo

新增 **`live_caption/npu_turbo.py`**（一处判定、处处复用）：

- `turbo_requested()`：未设 `LIVECAP_NPU_TURBO` ⇒ **默认开**；
  `0/false/no/off/disable` ⇒ 明确关。
- `resolve_npu_turbo()`：**先探测再注入** —— 查 `available_devices` 里有没有 NPU，
  再查 NPU 的 `SUPPORTED_PROPERTIES` 里有没有 `NPU_TURBO`；
  没有 ⇒ **退回不带 turbo** 并说明原因（**fail-closed**，绝不"以为开了其实没开"）。
- `turbo_props()`：与调用方原有的**编译期属性合并**，并把**实际值**打进日志。

🔴 **关键事实**：`NPU_TURBO` **只能**作为 `compile_model` 的**第三参数（编译期 config）**注入
⇒ **绝不能** `core.set_property()`（TTS 模块 2026-11-02 实测：
`set_property(props)` 被 **CPU 插件**拒 `Unsupported property NPU_TURBO by CPU plugin.`；
`set_property(props,"NPU")` 之后 `build()` 的全局 `INFERENCE_PRECISION_HINT`
被 **AUTO 插件**拒 ⇒ 唯一可行解是 `compile_model(model,"NPU",{**config,**props})`）。

### §2.1 接入点（4 处，只加编译期属性，不改生产逻辑）

| 文件 | 位置 |
|---|---|
| `live_caption/tts_engine.py` | cp_prefill / cp_decode 两处 NPU 编译（`_npu_compile_props()`） |
| `live_caption/npu_delivery_backend.py` | encoder / decoder 两处 NPU 编译（`_turbo_compile_props()`） |
| **候选包 `app/tts_engine_patch.py`** | ★ **真正编译 NPU 的地方**（见 §2.2） |

### §2.2 🔴🔴 真正编译 NPU 的地方在 `babelvox/pipeline.py`（实测定位）

`MultiDecoderBabelVox` 最终走 babelvox 的
`core.compile_model(model, "NPU")`（**不传任何属性**）⇒ turbo 无处可注入
⇒ **已在候选包的 `app/tts_engine_patch.py` 覆写 `_compile_npu`**：
带 turbo 编译 ⇒ 失败/不支持 ⇒ 退回 `super()._compile_npu`（**不让 turbo 拖垮 TTS**）。

🔴 **踩坑记录（3 个真缺陷，均由实测抓到）**：

1. **`from npu_turbo import ...` 静默失败** —— `tts_engine_patch.py` 是用
   `importlib.util.spec_from_file_location` 加载的 ⇒ **不在 `sys.path` 里**
   ⇒ 同目录的 `npu_turbo` **import 不到** ⇒ `_turbo_props=None` ⇒
   **整个 turbo 分支被静默跳过**（日志一条都没有）
   ⇒ 修法：按**本文件所在目录**显式加载。
2. **裸 `print` 无处可去** —— 桥接进程用 `pythonw.exe`（**无 console**）
   ⇒ 改走 babelvox 的 logger 又被**级别过滤**
   （`babelvox.pipeline.logger` 的 level=WARNING、handlers=[] ⇒ `logger.info` 一条不出）
   ⇒ 修法：加 `set_turbo_logger(on_log)`，由 `tts_engine.make_engine` 注入 **on_log 通道**。
3. **`core.available_devices` 是「属性」不是方法** —— 第一版写成
   `core.available_devices()` ⇒ 真实 OV 上抛 `TypeError` ⇒ 被单测当场抓到
   ⇒ 现兼容两种形态，且单测**两种形态都覆盖**。

### §2.3 行为级真跑（真实 `ov.Core`，不是 mock）

`results/app/app139_npu_turbo_real_ov.json` —— **9 PASS / 0 FAIL**：
本机 OV **2026.4.1-22982**，设备 `['CPU','GPU.0','GPU.1','NPU']`；
NPU 的 `SUPPORTED_PROPERTIES` **49 项、`NPU_TURBO` 在内 = True**；
真实 Core 判定 `actual=True`、注入 `{'NPU_TURBO':'YES'}`；
`LIVECAP_NPU_TURBO=0` ⇒ 不注入；
反证①无 NPU 的 Core ⇒ 退回；反证②属性表无 `NPU_TURBO` ⇒ 退回。

`results/app/app146_turbo_real_compile.json` —— **6 PASS / 0 FAIL**（**真编译**）：
用真实 IR（`speaker_encoder.xml`，298 KB）＋ 独立 `cache_dir`（**强制冷编译**）：

| | 编译 | 读回 `NPU_TURBO` | 读回 `EXECUTION_DEVICES` |
|---|---|---|---|
| 带 turbo | 成功 | **True** | **NPU** |
| 关掉（反证） | 成功 | **`<RuntimeError>`（属性不存在 ⇒ 读不到）** | NPU |

单测 `live_caption/_app139_npu_turbo_test.py` —— **35 PASS / 0 FAIL**
（三种情况 ＋ 探测失败 fail-closed ＋ 合并与日志 ＋ 反证组）。

## §3 APP-146 第 3 项 —— 重做 MiniMVP v1.2 候选目录

就地覆盖 `Confucius4_LiveCaption_MiniMVP_v1.2.candidate`（它还没发出去）。
**最终：10 909 文件 / 6 830 275 678 B（6.361 GiB）**；自检 **16/16 PASS**
（`results/app/app146_candidate_rebuild.json`）。

| 项 | 结果 |
|---|---|
| MT | **只带 `mt3-int8sym-cw-q`**；`mt2-int8sym-cw-q` **移到** `C:\Users\Trekker-PTL\pkg_internal_quarantine\app146_mt2\`（**未删**，APP-141：MT2 不进任何客户包） |
| EXT | **v0.4.22**（`ext/bridge/engine_runtime.py`／`version.py`／`extension/manifest.json`） |
| turbo | `app/npu_turbo.py` 新增；`app/tts_engine_patch.py` 覆写 `_compile_npu`；`Start_Bridge.bat` 写 `LIVECAP_NPU_TURBO=1` |
| profile | `mt_model=mt3-int8sym-cw-q`／`ext_version=0.4.22`／`npu_turbo=true`／`tts_c13=false`／`allow_cuda=false`／`allow_clone_voice=true`／`allow_bgkeep=true` |
| 克隆音色 | 目录**为空**；全包唯一的媒体文件是 `models/qwen3tts/voices/preset_A.wav` |
| CUDA | **无 CUDA DLL** |
| 洁净度闸门 | `app/assert_pkg_clean.py` ⇒ **0 违规** |

文档（`results/app/app146_docs_update.json`／`app146_readme_rewrite.json`）：
README_zh／README_en 的「改动说明」整段改成 **MiniMVP v1.2** 口径
（Hy-MT3／音色克隆／保留背景音／EXT v0.4.22／turbo 默认开），
并入 `shared\DRAFT_minimvp_next_docs.md` 的三项：
①「已知问题」第 2 条改成实测口径（「讲话密集、持续不停顿时，配音会逐渐落后…」）、
去掉「A 机实测」等内部用语；② 面向客户的文件去掉内部编号；
③ 补一条**已知限制**：插件侧 ASR 在本包不可用（v1.1.1 README 已载明的既有限制）。
`release.json`（ext 版本／mt_model／corrections／v1.2_changes）与
`app/MANIFEST.json`（version/notes）同步。

## §4 APP-146 第 4 项 —— 三轮实测（TTS=NPU 档）

🔴 **口径更正（重要）**：EXT 的 `DEVICE_TTS` 默认是 **AUTO** ⇒ 探测到本机有
CUDA 边车就**走 CUDA**（开发机有 RTX 5050）⇒ **NPU 从未被编译** ⇒ turbo 无处注入，
也测不到「出厂默认」这条路。**客户机没有 CUDA ⇒ 会回落 NPU ⇒ NPU 才是 MiniMVP 的真实出厂路径**
⇒ 三轮统一显式钉 `EXT_TTS_DEVICE=NPU|EXT_MT_DEVICE=GPU.0`（= 包的出厂默认）。

产物：`results/app/app146_three_arms.json`；原始目录
`C:\Users\Trekker-PTL\shared\bgkeep\e2e_app146\three_arms\<arm>\<arm>_1\`。

| 臂 | rc | dubs | n_emitted | n_pending 媒体结束→排空后 | drained_to_zero | timing_valid | dub_late max / p90 | bg_state | turbo 日志行数 |
|---|---|---|---|---|---|---|---|---|---|
| `bgkeep_off` | **0** | 123 | 123 | **0 → 0** | **True** | **True** | −11.890 / −12.859 | off | **16** |
| `bgkeep_on` | **0** | 123 | 123 | **0 → 0** | **True** | **True** | −11.516 / −12.848 | ok | **16** |
| `bgkeep_on_clone` | **0** | 170 | 170 | **1 → 0** | **True** | **True** | −8.114 / −9.275 | ok | **16** |

- **锁事件**：每臂 `lock_acquired → arm_done → lock_released` **配对完整**
  ⇒ **`lock_lost` = 0**；机器锁 `shared\MACHINE_LOCK` 原子创建（`O_CREAT|O_EXCL`）。
- **MT 就绪**：日志为「**正在加载 MT（Hy-MT3 INT8）**」⇒ MT3 生效 ＋ 标签修正生效。
- **turbo 实际值**：每臂 **16 行**，含
  `[npu_turbo] NPU_TURBO=True（已开启（NPU_TURBO=YES））` 与
  `[tts_engine_patch] NPU turbo 已生效：YES（speaker_encoder / talker@64 / …）`。
- **clone_reasons**（clone 臂）：`provisional 164`／`guard_keep 103`／`guard_short 64`／
  `label 61`／`self_ref_unvoiced 30`／`timeout 6`／`self_ref 2`／`guard_no_emb 2`／
  `fallback 2`／`gender_keep 2` ⇒ **克隆链路确实在跑**。

🔴 **但 `n_segments_with_tts=0`、`synth_rtf=null`、`n_error` = dubs**
⇒ **每句 ASR 都失败 ⇒ 没有一句真正合成 ⇒ `dub_late` 是负值（"提前"，不是真实配音时序）**
⇒ 根因见 §6。**本轮的三轮数据只证明「链路、锁、MT3、turbo、克隆管理」可用，
不构成「MiniMVP + EXT 端到端可用」的证据。**

## §5 APP-148 的两项一致性检查（**不算哈希**）

### §5.1 §1a MT3 权重确认（6 组 hex）

`results/app/app148_mt3_weight_check.json` —— **PASS**。
口径：读 3 处固定偏移（**4096**／**文件长度的一半**／**文件末尾前 4096**）的 **32 字节** hex。

| | off1 | off2 | off3 |
|---|---|---|---|
| 候选 `mt3` | `0000a83c0000643d0000563d0000653d0000633d0000b73c0000773d0000413d` | `1415d1ee1a17cef6e9b7fc5915fc241501eaf209eb2be9e7db0ae2d7f9f63fe9` | `2891389020140090b090e80fb80f5810e00f6890d80fe80f500f888fd80f000f` |
| 源 `mt3` | **同上（逐字节一致）** | **同上** | **同上** |
| 源 `mt2` | `0000993c0000553d0000423d0000503d00004e3d0000aa3c0000653d0000323d` | `ee03081e03df30050e1c02a0f019e8db0dfe07f61de9220c1efb241f0122b714` | `a091789008141890a8904810480f6010d00f38902810f80f181008903810480f` |

**三个文件字节数完全相同（1 792 991 738 B）**
⇒ **只看大小/config 分不出来**（正是 reviewer 说的）⇒ hex 比对区分开了：
候选 mt3 **＝** 源 mt3（3/3 一致），**≠** 源 mt2（3/3 全不同）。

### §5.2 §1b zip 与目录一致性（**本轮未执行**）

脚本已备好：`live_caption/_app148_zip_consistency.py`
（`zipfile.infolist()` 中央目录 vs 目录遍历，比**相对路径 + `file_size`**；
再跑一次 `ZipFile.testzip()` 的 CRC 检查 ⇒ **不另算哈希**）。
🔴 **本轮没有 zip ⇒ 未执行**：APP-147 自查条件 1 不满足（见 §6）⇒ 按纪律**不打 zip**。

## §6 🔴 阻塞点 —— 必须由 reviewer 裁定（**本轮停下等 reviewer**）

### §6.1 事实

1. **EXT 插件侧的 ASR 只支持 R2T2**：`ext/engine_runtime.py::_load_asr()` 硬编码
   `SegmentEncoderOVBackend` ＋ `models/encoder-int8`（R2T2）；
   **EXT 全库无 asr06b 支持**（`grep -rn asr06b ext/*.py` ⇒ 0 命中）。
2. **MiniMVP 包只带 Qwen3-ASR-0.6B**（`models/asr06b-*`）⇒ **EXT 的 ASR 必然构造失败**：
   `Could not open the file: "...\models\encoder-int8\openvino_encoder_model.xml"`。
3. 这是**既有限制、不是本轮引入**：v1.1.1 的 `README_zh.md` 第 99 行已明写
   「**本版（MiniMVP v1.1.1）里 EXT 的 ASR 不可用** —— 插件侧的引擎接线目前只支持另一种识别模型，
   而本包只有 **Qwen3-ASR-0.6B（stateful）** ⇒ … **待插件侧适配 0.6B**」。
   本轮把这条限制**写进了 v1.2 的 README（中/英）**，让客户不会误以为整条链都可用。
4. 后果：三轮里每句 ASR 都失败 ⇒ **无识别文本 ⇒ 无 MT ⇒ 无 TTS** ⇒
   `n_segments_with_tts=0`／`synth_rtf=null`／`player_mix.wav` 基本是静音
   （600 s 里 20 个 30 s 段只有 1 段 peak>1000，全局 peak 仅 1206）
   ⇒ **APP-148 §1c 的抽听样片没有可听内容**（本轮切出的 OGG 实测 peak=177、非零占比 0.000）。

### §6.2 本轮据此停下的地方（按纪律）

- 🔴 **不打 zip**（APP-147 明文「不要自己打 zip、不要签 ACCEPTED」＋ APP-146 第 5 步
  「停下等 reviewer」）⇒ 候选目录**保持 `.candidate` 形态**，未改名、未签 ACCEPTED。
- 🔴 **不发客户**。
- 🔴 **APP-148 §1b（zip 一致性）与 §1c（抽听样片）无法完成**（前者无 zip；
  后者无配音）⇒ 已如实登记，未用空数据冒充。

### §6.3 请 reviewer 裁定（三选一）

1. **给 EXT 加 asr06b 支持**（跨模块工程：EXT 需要一个 `ASR06BStatefulBackend` 适配层
   —— stateful 流式、**整段到齐才定稿**，与 R2T2 的语义不同）
   ⇒ 之后 MiniMVP + EXT 才真正端到端可用；**但这超出 APP-146 授权的「改 `_resolve_mt_model_dir()`」范围**。
2. **MiniMVP v1.2 先不带 EXT 发版**（EXT 能力留在完整版 v2.6）
   ⇒ 那本轮 §4 的三轮就不必重跑，但「保留背景音 ＋ 音色克隆」这两项 MiniMVP 就用不上
   （与 APP-146「MiniMVP 含 Hy-MT3 + 音色克隆」的用户点名有出入 ⇒ **需要用户确认**）。
3. **保留现状发版**（客户拿到的 MiniMVP v1.2 里 EXT 的 ASR 不可用，但**应用本身**
   的字幕/翻译/朗读正常 —— 已写进 README 的「已知限制」）
   ⇒ 需要 reviewer 明确「可以带着这个限制发」。

### §6.4 另外两项待 reviewer 确认（本轮已做但需复核）

- **APP-144 ①（剩余 14 个文件的历史改写）**：§241 已做（commit `bbe2a78`，
  远端 grep 0 命中）；**APP-148 §2 要求按「逐文件通读 + 独立 clone」重做一遍**
  ⇒ 本轮**未做**（排在发版之后，APP-146 第 6 步）。
- **仓库根 `.gitattributes`**：本轮在 **EXT 仓库**（`live_dub_ext/.gitattributes`）加了
  `*.py text eol=lf` 等规则 —— 起因是 `ext/engine_runtime.py` 历史上被 git **误标为二进制**
  （`-text`）⇒ 入库保留 CRLF ⇒ 每次改动都**整文件重写**
  （实测：953 增 901 删，而实际只改约 50 行 ⇒ 加规则后变成 **54 增 1 删**）。
  🔴 **主仓库根的 `.gitattributes` 仍缺**（那是跨模块根治 ⇒ 仍须 reviewer 裁定）。

## §7 纪律自查

| 纪律 | 结果 |
|---|---|
| `CORRECTIONS_APP.md` **只读、未改** | 🟢 开工指纹 sha256 `26ace49e…`／18 308 B／mtime 12:20:37／7 条；收尾复核（见 §8） |
| 只**追加** `## §N` | 🟢 §242（接上一会话）＋ §243（本节）；旧章节一字未改 |
| 头部 `last_ack` | 🟢 → **APP-148** |
| 「更新时间」用实测值 | 🟢 `datetime.now()` |
| 结论引用结果文件与原始字段 | 🟢 §1.2／§2.3／§4／§5.1 均给文件路径＋原始字段 |
| 产物给文件数/mtime/字节/SHA | 🟢 见 §8 |
| **不打 zip**（未经用户通知） | 🟢 **未打任何 zip**；候选目录保持 `.candidate` |
| **未签 ACCEPTED** | 🟢 |
| 只 add App 侧文件；**绝不** add `CORRECTIONS_APP.md` | 🟢 |
| 普通 push，**不 force push** | 🟢 App：`40f364c`／`eea625e`（普通）；EXT：`d548285`／`e901cad`（普通） |
| 机器锁：一次持锁到底、抢不到就等 | 🟢 三轮各一把锁、`lock_lost=0`；本轮还两次**被 LFM 抢锁** ⇒ 排队等待（未抢） |
| 不在 CPU 上跑推理/测速 | 🟢 TTS 走 NPU；MT 走 GPU.0 |
| 未调 MiniMax | 🟢 |
| 未连 B 机 | 🟢 |
| 未改旧客户包 | 🟢 只改 `.candidate`（还没发出去）；旧目录/zip 一律未动 |
| 交付口径：没落盘的不写「已交付」 | 🟢 zip / ACCEPTED / 抽听样片均**如实写「未完成 + 原因」** |

## §8 产物清单（mtime／字节／SHA256）

| 产物 | mtime | 字节 | SHA256 |
|---|---|---|---|
| `候选目录自检` | 2026-11-26 17:13 | 5301 | `24ed3f25c24c876019c5551331fce99c15f09b5b2a9fe3dc7b3af066e310799d` |
| `候选目录文档更新` | 2026-11-26 14:04 | 1795 | `645fc9da7f10c9b24b22d20c1ef90f083ed77f2ae1be9fab7dc7ed460ebe78a4` |
| `候选目录 README 改写` | 2026-11-26 14:04 | 686 | `d69697958f4d770d1edf2ea58c33cc28a23aa77fd8418e70edaa7c7ac32e1be1` |
| `turbo 真实 OV 探针` | 2026-11-26 13:57 | 1098 | `77bdf151a066527e135dce4221674a31f8cfed0c2dccf1fae265452ca88a3e68` |
| `turbo 真实 NPU 编译` | 2026-11-26 15:07 | 1315 | `7d93f20770783feb54966b6ef3aba3676724fe9088d4f72d64abe01af0db8430` |
| `MT3 权重 6 组 hex` | 2026-11-26 13:59 | 2738 | `5f6c294b0ed1300496ad1f379219fe1ab93758f8c3c9f89e4651af7d23e4c050` |
| `三轮实测汇总` | 2026-11-26 17:09 | 10075 | `b8b41b363cff1e934415bb93f2adb845c94742d4caf1df7d50ca686603314d0b` |
| `EXT 全量单测 AFTER` | 2026-11-26 13:55 | 8193 | `3a9a28b49741052ba8790ed25c2bd570cbfaf24a4d206bcdc44651299f9aea8c` |
| `EXT 全量单测 BASELINE` | 2026-11-26 13:53 | 7986 | `a7da713f0358e8a08a76cf79b86912cb822b017b52f3d2d121b040d1d9ae2c38` |
| `候选目录 MANIFEST` | 2026-11-26 14:04 | 1913 | `1dbdeaa6b5e006adc603dcb303f1a5b142dc32ce29541cdb4fb16f9cf45502ce` |
| `候选目录 release.json` | 2026-11-26 14:04 | 1375 | `67701db461e24867623ce3f8fd2e1ecda47252f657a2bf70139f18091bee37e6` |
| `候选目录 package_profile` | 2026-11-26 14:04 | 876 | `dff290c4df872b7a6ff578a968426fdb47e8784301aadf2933733dc5967f5f63` |
| `候选目录 app/npu_turbo.py` | 2026-11-26 13:59 | 7774 | `1df7068de5b0a6ab281f2efec12f577594c97cb9fc9879d8e992488ddbb8954a` |
| `候选目录 app/tts_engine_patch.py` | 2026-11-26 16:05 | 27099 | `3b8281ab992a9f6aba82e6e5508dfa1d8f177c7684f16d0774ea2ad8c15ebecb` |
| `候选目录 ext/bridge/engine_runtime.py` | 2026-11-26 14:07 | 46008 | `ddbb0f3c31b3ee40c1a3f045ad47eac5250acf50efc927352801374f03673936` |
| `候选目录 ext/bridge/version.py` | 2026-11-26 13:59 | 333 | `025b99b7a1f2e8c1c754af5bd20d0e3d9d94c869e3a63e619bfb6713a8f51371` |
| `候选目录 Start_Bridge.bat` | 2026-11-26 13:59 | 585 | `d704e1004018df936cae2187c94df3c377959e485654c8c8839f12487f80400c` |
| `抽听样片（静音，无可听内容）` | 2026-11-26 17:12 | 3650 | `c382005c79c30f5b95be87a4d7206ecd3c4953c4e3c3068b4f41ac90ada37a52` |

- **候选目录整体**：`Confucius4_LiveCaption_MiniMVP_v1.2.candidate` —— **10915 个文件 / 6830532422 B（6.361 GiB）**，mtime 2026-11-26 14:04
- **App 提交**（`main`，普通 push）：
  - `352680c asr: §102 补记 —— 记录已发 STATUS 邮件 msg_cwHjmlBsyrItRVZfVc9LRu_RmDpZYbRvuOdcxy3dAMRJVQ（07:00:26Z）＋ 正文留档`
  - `e9cfac8 asr: §102 —— 巡检（无新 ASR 纠偏，last_ack 仍 ASR-068）＋ 新发现 MiniMVP v1.2 候选包插件侧（EXT）ASR 引擎 100% 加载失败（123/123 段全错）＋ README「四种 ASR 后端」表与包内实际引擎集不符`
- **EXT 提交**（`live-dub-ext`，普通 push 到 GitHub）：
  - `e901cad EXT v0.4.22 补完：MT 模型名按**实际加载的目录**推导（日志不再写死 Hy-MT2）`
  - `d548285 EXT v0.4.22: MT3 优先 + NPU turbo 统一判定 + 过期断言改现行契约`

## §9 下一轮

1. **等 reviewer 裁定 §6.3 的三选一**（EXT 加 asr06b / MiniMVP 不带 EXT / 带限制发版）。
2. 若裁定「加 asr06b」⇒ 需 reviewer 明确授权 EXT 侧改动范围，再重跑三轮（本轮脚本
   `live_caption/_app146_run_three_arms.py` 可直接复用）。
3. 若裁定「发版」⇒ 执行 APP-147 第 5 步的改名 ＋ 打 zip ＋ `ACCEPTED.json`
   （签发人 App，注明「reviewer 复核待做、B 机复验待做」），
   再跑 APP-148 §1b（zip 一致性）与 §1c（抽听样片）。
4. 然后做 **APP-144 ①**（APP-148 §2 的改正做法：逐文件通读 + 独立 clone + `git filter-repo`）。
5. 然后做 APP-134 剩下的部分。
