# STATUS_APP §327 归档（2026-12-11）

**本文件是 `status/app/STATUS_APP.md` §327 的整块逐字归档**（压缩腾位置，正文一字未改）。

- 节标题：`## §327 执行 **APP-181 / APP-182 / APP-183 / APP-184**（`last_ack` APP-180 → **APP-184**，2026-12-11 04:57:27）｜**APP-181 二次启动 930 s 未就绪已查清＝门禁脚本问题（非产品缺陷）**；**冒烟两项判据已按裁定改正**；**v1.2.2 zip 已作废改名 HOLD、r2 已重打并隔离实跑 14/14**；**试听 4 段已重切（25/25/25/20 s，原声+配音混音）**；**§5 关于历史 zip 的结论已按 APP-184 更正**；**回收站清单已取证（未恢复、未再清空）**`
- 归档块字节数：**21035 B**
- 归档块 SHA256：**`f469078776d545458878cc8c16632e0b389717d463105437faa82e114e63bc41`**
- 归档时间：2026-12-11 04:57:27

---
## §327 执行 **APP-181 / APP-182 / APP-183 / APP-184**（`last_ack` APP-180 → **APP-184**，2026-12-11 04:57:27）｜**APP-181 二次启动 930 s 未就绪已查清＝门禁脚本问题（非产品缺陷）**；**冒烟两项判据已按裁定改正**；**v1.2.2 zip 已作废改名 HOLD、r2 已重打并隔离实跑 14/14**；**试听 4 段已重切（25/25/25/20 s，原声+配音混音）**；**§5 关于历史 zip 的结论已按 APP-184 更正**；**回收站清单已取证（未恢复、未再清空）**

> 本节同时闭合 **APP-181 / APP-182 / APP-183 / APP-184** 四条。**APP-184 是 reviewer 在本轮执行中途追加的**（CORRECTIONS_APP.md 由 36 条 115 386 B 变为 **37 条 116 918 B**／SHA256 `11a12de00c04349117129b4a92c950e69c04225f3f2148c692560921af049593`）⇒ **本节 §5 已按它的四点要求重写**（见 §5）。

### §0 开工指纹与通道核对

- 🔴 **CORRECTIONS_APP.md 开工指纹**：**115 386 B／SHA256 `6bc9a8e2154c83cd8d7ea4eb81f3050149f0a9834d3789c7283da07408f22d26`／mtime 2026-12-11 02:16:22／36 条／max APP-183**。
- **QQ 邮箱双通道核对**：收件箱三封 `[C4][A][CORRECTION][APP] APP-181/182/183`（`alexchen7694@agent.qq.com`）⇒ **正文与局域网文件逐条一致**（同编号同内容）。
- **执行顺序按 APP-183 末句**：先做**一（zip）**与**二（试听）**，**四（回收站）只取证回报**；**APP-184 追加后**按它的四点补做。

### §1 APP-181：二次启动 930.5 s 未就绪 —— **根因＝门禁脚本问题，不是产品缺陷**

- **v2 的真因（本轮实测定位，不猜）**：`empty_cache_gate_v2.json` 的 **warm 臂 `tail` 只有 3 行**（`启动参数`／`输出设备解析`／`无法打开「None」`）⇒ **连「播放流已启动」都没打出来** ⇒ 卡在 `sd.OutputStream(...)` 开默认音频设备（Windows MME 默认设备被占／上一进程未退）⇒ **不是 TTS 编译慢、也不是产品热启动慢**。
  - 附带查出 v2 第二个判据缺陷：冷臂 `rc=None`（脚本自己没取 returncode）⇒ `cold_exit_rc0` **假 FAIL**。
  - ⇒ v2 直接跑**裸 `tts_worker.py`**（不经产品 CLI）这个判据口径本身不成立。
- **v5（按 reviewer 要求「走产品 CLI」）重做，门禁 8/8 通过**（`results/app/app177_regress_v3/empty_cache_gate_v5.json` ＋ 同批日志后处理 `empty_cache_gate_v5_final.json`）：

| 项 | 冷臂 | 热臂（**同一缓存目录 + 同一 LOCALAPPDATA**） |
|---|---|---|
| TTS 就绪时刻（相对启动） | **+270.5 s** | **+14.8 s** |
| 模型加载耗时 | **268.6 s** | **12.8 s** |
| 命中 `tts_npu_cache` | 否（`首次运行需要编译模型`） | **是**（`编译缓存已存在，无需重新编译`；缓存目录实测 **11 个 `.blob`**） |
| 出声句数 | **20**（eos 20／丢弃 0／失败 0） | **20**（eos 20／丢弃 0／失败 0） |
| rc／墙钟 | **0**／335.1 s | **0**／**82.06 s** |

- ⇒ **判定（APP-181 原文「热启动 ready 且至少配出 1 句、rc=0」）⇒ 门禁通过**。
- 🔴 **顺带查清的产品事实（避免下轮再查）**：**产品 CLI 从不传 `--tts-cache-dir`** ⇒ 真实 NPU 编译缓存恒在 `LOCALAPPDATA\Confucius4LiveCaption\tts_npu_cache`；门禁脚本传 `--tts-cache-dir` 是**空转** ⇒ v5 改用**独立 `LOCALAPPDATA`** 隔离，冷/热两臂才真正可比。
- 🔴 **如实记录一处**：v5 首跑 json 里 `ready_rel_s`／`cache_blobs` 两字段解析失败（我的正则抓错行、且数的是空转目录）⇒ **不掩盖**：原 json **原样保留**，另出 `…_final.json`（**同一批日志/产物重新解析**，未重跑未重编译）并以它为准。

### §2 APP-182 §一：冒烟两项 FAIL 的裁定 —— **门禁脚本已按裁定改正**

- `pyvenv_relative_home` ⇒「**有 pyvenv.cfg 才检查**；无则判 N/A」（旧实现初值 False ⇒ 无 cfg 时**恒 FAIL**＝假 FAIL）。
- `no_cuda_artifacts` ⇒「**只查 CUDA 运行库（`nv*.dll`／`cudnn*`／`cublas*`／`cudart*`）与 `cuda_env` 目录**」（旧实现按「文件名含 cuda」⇒ 误命中 numba/transformers 纯源码）。
- 改动落点（**两个脚本都改**）：`results/app/app177_regress_v3/scripts/app179_extract.py`、`app179_smoke_fixed.py`。
- **App 本体三轮 34/34、0 丢、0 err**（reviewer 已接受）；**熔断与 seed 等待**按 APP-183 §三接受「本素材上不可达」，**不再补跑**。

### §3 APP-183 §一：zip —— 旧 zip 作废改名 HOLD，r2 已重打并**用 r2** 隔离实跑

- **旧 zip 改名（不删）**：`LiveCaption_MiniMVP_v1.2.2.zip` → **`LiveCaption_MiniMVP_v1.2.2_HOLD.zip`**（5 312 274 785 B／mtime 2026-12-10 23:09／**原字节未动**）。
- 🔴 **「旧 zip 为什么 0 个 websockets」已查清（reviewer 的最后一个问题）**：旧 zip 里 websockets 条目共 **64 个，但全部在 `.runtime_deps/websockets/`**（一个静态拷贝），**`python/Lib/site-packages/websockets/` 下 0 个** ⇒ EXT 实际 import 的是 site-packages ⇒ **客户机必然报「缺少依赖：websockets」**。
  - ⇒ **§326 说「EXT 实跑已过」用的是 `C:\lc122_iso` 里的 python，那里为什么有 websockets**：因为**上一会话把 websockets 17.4 装进了源包目录**（`install_ws.py` 直解 wheel 覆盖 site-packages），**打完旧 zip 之后**才装的 ⇒ **zip 里没有、解压目录里有**。**不是产品缺陷，是打包时序缺陷**。
- **重打前的 import 全量检查**（reviewer：「一次补齐，不撞一个修一个」）⇒ `app183_import_check.py`，用**包内 python** 扫 `app/`＋`ext/` 全部 `.py` 的 import 目标并逐个真 import：**22 个第三方顶层名，14 个 OK**（`websockets 17.4`／`openvino 2026.5.0-23836-f36b4c17f38`／`openvino_genai 2026.5.0.0-3636-2de7224b803`／`transformers 4.57.6`／`numpy 2.4.6`／`scipy 1.18.1`／`sounddevice 0.5.6`／`soundcard 0.4.6`／`soundfile 0.14.0`／`safetensors 0.8.0`／`babelvox 1.7.1`／`av 19.0.1`／`librosa 1.0.0`／`Pillow 12.3.0`）。
  - **8 个「缺」的逐个定性（都不是真缺、无一需补装）**：`backends_torch`（**开发用模块，按设计不进客户包**）／`torch`＋`faster_qwen3_tts`（**只在 CUDA 边车里 import，本包无 CUDA ⇒ 不走**）／`fitz`＋`pypdf`（`offline_reader.py` 内 **`except ImportError` 兜底**，无则给「客户包里没有 PDF 解析库」人话）／`qwen_asr`（`backends.py` 的 **Whisper 旧后端**，本包走 Qwen3 后端）／`tts_ov`（**旧 OV TTS 运行时包，已被 BabelVox 取代**）／`ext`（**包自身模块**，非第三方）。
- **r2 已重打**（`app183_make_zip_r2.py`，与 APP-179 同一套排除规则，`ZIP.tmp` → 校验 → 原子改名）：路径 `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_r2.zip`；**5 312 555 309 B**；**10 992 条目**；顶层目录名 `LiveCaption_MiniMVP_v1.2.2`；`testzip` **无坏文件**；压缩率 77.7 %；打包 529.5 s；**websockets 在 site-packages 下 56 条目 ＋ dist-info 8 条目**；**`.pyc` 0 个**。
  - 🔴 **r2 打过一次又重打一次（不覆盖、不删旧产物）**：第一个 r2（5 312 924 679 B／11 044 条目）混进 **52 个 `.pyc`** ⇒ 触犯 `no_pyc_no_backup` ⇒ 按「失败就在文件名后加 `_HOLD`」规则**改名为 `LiveCaption_MiniMVP_v1.2.2_r2_HOLD.zip`（保留）**，并把源包目录里 **89 个 `.pyc` 全部「改名挪到包外」隔离**（`AppData\Local\Temp\app183_pyc_quarantine_*`，**未删除、可还原**）⇒ 重打出上面的 10 992 条目版本。
  - ⇒ **本轮共有两个 HOLD**：`LiveCaption_MiniMVP_v1.2.2_HOLD.zip`（旧 zip）＋ `LiveCaption_MiniMVP_v1.2.2_r2_HOLD.zip`（首个 r2），**都保留不删**。

### §4 APP-183 §二：试听片段重切（**原声 + 配音混音**，能同时听到）—— **4 段全 PASS**

- 脚本 `app183_listen_mixed.py`（`--tts-out` 出配音顺序拼接 wav ＋ `--spk-seg-jsonl` 出**每段在输入音频时间轴上的 [t0,t1]** ＋ `--tts-dump-dir` 出逐句 wav ＋ `--tts-jsonl` 出逐句 `play_wall`）；**混音口径**：原声按输入时间轴铺底，**每句配音按该句对应的输入段区间摆位** ⇒ 两者同时可听（峰值保护：>0.98 时降 gain）。

| 段 | 位置 | 时长 | 字节 | 非零占比 |
|---|---|---|---|---|
| seg1 | 0.000–25.000 s（**开头**） | **25.00 s** | 1 200 044 B | **0.963** |
| seg2 | 287.500–312.500 s（**中段**） | **25.00 s** | 1 200 044 B | **0.985** |
| seg3 | 575.000–600.000 s（**结尾**） | **25.00 s** | 1 200 044 B | **0.970** |
| seg4 | 136.000–156.000 s（**G-048：那句配音实际开始播放的时刻，前后各 10 s**） | **20.00 s** | 960 044 B | **0.992** |

- 混音总长 **600.0 s**（＝原声长度）；**81 句全部摆位**；峰值保护：原峰 **1.0140** ⇒ gain **0.9665**。产物落 r2 zip 旁边 `LiveCaption_MiniMVP_v1.2.2_r2_listen\`（含 `HOWTO.txt`）。
- 🔴 **本轮查出的两个脚本口径缺陷（不动产品，已修）**：
  ① **混音路径无扩展名** ⇒ `soundfile.sf.write()` 报 `落盘失败：No format specified and unable to get format from file extension: '…\tts_mix'` ⇒ 混音没落盘 ⇒ 切片脚本 `FileNotFoundError` ⇒ 已改 `tts_mix.wav`。**⇒ 顺带更正 §326 的说法**：那次的真实报错是**路径无扩展名**，不是「本形态不生成」。
  ② **混音缓冲区开成 `原声 600 s + 配音 298 s = 898 s`** ⇒ 「结尾」那 25 s 落在**原声之外的空白** ⇒ **seg3 全零（0% 非零，听不到任何东西）** ⇒ 已改成「**只按原声长度**」并**新增判据「每段非零占比 ≥ 0.5」**（防再切出静音段）⇒ 复跑 seg3 非零 **0.970**。

### §5 APP-182 §二 / APP-183 §四 / **APP-184 §1**：磁盘清理与历史 zip —— **按证据更正**

> 🔴 **本小节已按 APP-184 重写**：上一稿写的「这些 zip 从来没在本机存在过」**与本模块自己的记录矛盾，是错的**（reviewer 指出正确）。下表逐个给出**最后一次有记录的位置与时间**。

- 🔴 **本轮（本次 App 会话）删除清单＝空**：**没有删除任何 zip／包目录／模型／结果数据**。本轮只做三件**可逆**动作：① 旧 zip **改名** HOLD（不删）；② 89 个 `.pyc` **改名挪到包外**隔离（不删）；③ 隔离解压目录**不删**（用新目录名）。
- **历史 zip 的最后记录（按证据）**：

| zip | 最后一次有记录的位置 / 时间 | 记录出处 | 现在盘上 |
|---|---|---|---|
| `Confucius4_LiveCaption_MiniMVP_v1.1.1.zip`（**5 212 403 155 B**／mtime **2026-11-23 10:31:48**） | `C:\Users\Trekker-PTL\Confucius4_LiveCaption_MiniMVP_v1.1.1.zip`；**11-25 01:5x 磁盘实测**；§233 记「**发客户发 `v1.1.1.zip`**」（旧 `v1.1.zip` 5 212 356 737 B／11-22 16:51 不自证） | `status/app/STATUS_APP_sec222_detail_20261123.md`、**`status/app/STATUS_APP_sec233_detail_20261125.md`**、`status/app/STATUS_APP.md` 交付配置表 | ❌ 不在 |
| `Confucius4_LiveCaption_MiniMVP_v1.1.zip`（**5 212 356 737 B**／11-22 16:51） | 同上目录，**11-23 前** | §222／§233 | ❌ 不在 |
| `Confucius4_LiveCaption_MiniMVP_v1.2.zip`（**5 309 448 161 B**／10 893 条目） | A 机 `Confucius4_LiveCaption_MiniMVP_v1.2.zip`，reviewer 从 **zip 本身**复核过 | `CORRECTIONS_APP.md` APP-141 段 | ❌ 不在 |
| `Confucius4_LiveCaption_MiniMVP_v1.2.1.zip` | **12-01 APP-163 之后在 A 上被 reviewer 改名为 `*_RETIRED_BAD`**（CORRECTIONS 原文：`v1.2.1 的 zip 已由 reviewer 改名为 *_RETIRED_BAD_20261202.zip`，**「这三样都不要动」**） | `CORRECTIONS_APP.md` 第 495 行附近 ＋ `status/app/STATUS_APP_sec268_269_detail_20261203.md` | ❌ 不在（**改名后的名字也搜不到**） |
| `Confucius4_LiveCaption_v2.0.zip`（**11-16 首包 17:49**／SHA `8198924f…`） | `C:\Users\Trekker-PTL\` 下 | `status/app/STATUS_APP.md` 交付配置表 | ❌ 不在 |
| `Confucius4_LiveCaption_v2.1.zip`（**11 233 135 359 B**／mtime **2026-11-01 20:38:13**／SHA256 `835803a7…`） | **`results/app/DELIVERY_2.1.json`** 记的路径 `C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.1.zip`（本轮**实测该 json 仍记此路径**，`delivery_decided_at` 2026-11-01 21:13:39） | `results/app/DELIVERY_2.1.json` ＋ STATUS 交付配置表 | ❌ 不在（**json 记录仍在、文件已不在**） |
| `Confucius4_LiveCaption_v2.2.zip`（**11 233 149 299 B**／SHA `ea5c5c85…`／2026-11-02 01:54:03／14 317 文件） | 同上目录（带 APP-086·2a 缺陷，**不得再当候选交付**） | STATUS 交付配置表 | ❌ 不在 |

  - ⇒ 🔴 **更正结论**：**这些 zip 确实在本机存在过**（有逐条记录支撑）；**现在既不在原路径、也不在回收站** ⇒ **最可能在 §326 那个会话清空的 435 GB 里，已不可恢复**（§326 原话「清空回收站后磁盘恢复到 333.0 GB」＝**清空动作是 §326 那个会话做的，不是本轮**）。
  - 🔴 **顺带更正本模块自己的旧口径**：「**v2.x 历来无 zip**」**这句不对** —— **v2.0／v2.1／v2.2 都打过 zip**（v2.1 见 `DELIVERY_2.1.json`；v2.2 见交付配置表）⇒ 正确说法是「**完整版 v2.6 及之后的 v2.x 未再打包**（用户规则「不通知 ⇒ 不打包」）」。
  - 🔴 **「§326 说 v1.1/v1.2.1 等『全部保留』，那说的是目录还是 zip？」—— 说的是【目录】，且目录确实都在**：实测 `Confucius4_LiveCaption_MiniMVP_v1.1`（6.3 G）／`_v1.1.1`（6.3 G）／`_v1.2`／`_v1.0-rc11`／`Confucius4_LiveCaption_v2.5`／`_v2.7` **全部存在**。
- **APP-184 §2：全盘搜残留／副本（只列不动）** —— 搜 `C:\`（含 `Users/Trekker-PTL`）、`$Recycle.Bin`、`shared/`、`FTP_Share/`、`Downloads/`、`_reviewer_tmp/`、各盘根目录（含 `minimvp_cleantest`／`v20_cleantest*`／`v23_cleantest`）：
  - 🔴 **上述 7 个历史 zip：全盘 0 命中**（**无残留、无副本**）。
  - **仍在盘上的相关 zip（列出来供对照）**：`shared/minimvp/Confucius4_LiveCaption_MiniMVP_v1.0-rc{3,3_rev2,4,5,7,8,9,10,11}_perftest.zip`（9 个）／`shared/specialmvp/…_sp7_RETIRED_BAD_20261202.zip`（**14 244 775 360 B**／11-30 16:49）／`…_sp8.zip`／`FTP_Share/Confucius4_LiveCaption_v1.4.zip`／`…_v1.5.zip`／`LiveCaption_MiniMVP_v1.2.2.zip`（本轮已改名 `_HOLD`）＋ `…_r2.zip`／`…_r2_HOLD.zip`。
  - ⇒ **如实结论：很可能在 §326 清空的 435 GB 里，已不可恢复。**
- **回收站现状（只读取证，`app183_recycle_inventory.py` ⇒ `app183_recycle_inventory.json` ＋ `.txt`）**：当前 `C:\$Recycle.Bin` 实占 **7 323 784 367 B（6.82 GiB）／155 条 `$I` 元数据**（SID `S-1-5-21-3596433078-3420442427-1014397441-1001`；其余 SID 全 0）。
  - **逐日分布**：2026-10-22（1 条／74 696 B）｜2026-10-23（2 条／86 341 B）｜2026-11-04（49 条／593 325 B）｜2026-12-10（52 条／133 977 B）｜**2026-12-11（51 条／7 323 624 277 B）**。
  - **当天最大的两条**：`C:\lc122_iso` 6 836 867 183 B／2026-12-11 01:56｜`shared\bgkeep\e2e_ext062_cuda2` 486 681 470 B／02:46。⇒ **§326 说的 435 GB 在本轮开工时已不在**（元数据已随清空消失 ⇒ **无法从回收站还原出清单**）。
  - **reviewer 点名的 10 个 zip 在回收站逐个点名：全部 0 命中** ⇒ 与「不在盘上」一致（**本轮一条都没删**）。
  - **回收站里有 155 条可恢复项，但**没有一条是上面那些历史 zip ⇒ **本轮不恢复任何东西**（只列清单，等用户决定）。
- 🔴 **APP-184 §3：安全删除 shim 是什么、在哪、哪些线程在用**：
  - **是什么**：**WorkBuddy 本机沙箱的「安全删除」层** —— 把 `os.remove`／`os.rmdir`／`shutil.rmtree`／pathlib 的删除 API **拦截下来**，改成**移入操作系统回收站**而不是真删（macOS 用 `FSMoveObjectToTrashSync`、Windows 用 `shell32.SHFileOperationW`）；另有**批量删除守卫**：单轮删除**文件数 ≥ 阈值**（默认 20，本轮实测阈值 **50**）就**拒绝执行**并报 `[safe-delete][SAFE_DELETE_BULK_CONFIRM_REQUIRED]`。
  - **在哪**：`C:\Program Files\WorkBuddy\versions\<版本>\resources\app.asar.unpacked\cli\vendor\sandbox-center-runtime-kit\shim\`（本机 **5.12.3**）⇒ 关键文件 `sitecustomize.py`（**python 层拦截**，自动注入 `sitecustomize`）、`node-safe-delete-shim.cjs`（**node 层**）、`safe-delete-bulk-guard.cjs`／`.py`（**批量守卫**）、`genie-safe-delete.cjs`（**broker 裁决**）；阈值环境变量 **`CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD`**。
  - **哪些线程在用**：**WorkBuddy 环境内置 ⇒ 对本机所有会话（App／ASR／TTS／MT／EXT／LFM）一律生效**，**不是**客户包的一部分、**不随包分发** ⇒ **客户机上没有它**。
  - **本轮实测撞到它一次**：`shutil.rmtree('C:\lc122_r2_iso')` 被拒（`count=9999 threshold=50`）⇒ 脚本当场 rc=1 ⇒ 已改成「**ISO 目录必须不存在、本脚本一次都不删**」⇒ 复跑通过。
  - **以后的纪律（reviewer 要求，已执行）**：**删 zip／包目录／清空回收站，一律先发邮件问用户**；打包脚本一律**不删**（拷贝时排除／改名挪到包外／闸门只断言不 purge）。

### §6 r2 隔离实跑（**用 r2 这个 zip**）—— **门禁 14/14 全过**

- 脚本 `app183_r2_verify.py`；证据 `results/app/app177_regress_v3/r2_verify_b/app183_r2_verify.json`。
- **隔离解压**：**10 992 条目／47.1 s** → `C:\lc122_r2_iso_b\LiveCaption_MiniMVP_v1.2.2`（路径不含开发机引用）。
- **冒烟 9 项全 PASS**：`isolated_path_no_dev_refs`／`pyvenv_relative_home`（**N/A＝嵌入式 python 无 pyvenv.cfg**）／`must_files_present`（14 项无缺）／`no_dev_path_leaks`／**`no_pyc_no_backup`（0）**／`no_cuda_artifacts`（0）／`websockets_present`／`websockets_importable`（**包内 python 真 import ⇒ `WEBSOCKETS_OK 17.4`**）。
- **EXT 实跑一轮**（`python -m ext.bridge --real`；客户形态：隔离副本 ＋ NPU TTS ＋ 无 CUDA）：**EXT 服务就绪 = True**（rc=0）；**WS 握手成功**（`extension_id = kekgmfkijphpfndbbpakjaokamkeooib`，下行 **37** 条）；**TTS 段数 = 35**（喂入 **1200 帧**＝120.0 s 音频；墙钟 249.6 s）。
- **App 本体一轮**（产品 CLI `--cli`，同一个 r2 解压目录）：**rc=0**、**rows=34**、**eos=34**、**丢弃 0**、**失败 0**（墙钟 146.72 s）。
- 🔴 **本轮查出的第四个真缺陷（脚本口径，不动产品）**：我给 EXT 传的 WS 端口 **8766 恰好是 EXT 的配对 HTTP 端口**（`C.PAIR_PORT = BRIDGE_PORT + 1`）⇒ **配对服务抢占 8766**、WS 服务 bind 失败 ⇒ 探测脚本连到 HTTP 服务 ⇒ **WS 握手拿到 `HTTP/1.0 404 Not Found`**（首轮 r2 验证 10/14 的原因）⇒ 已改用 **8770** 并复跑通过。

### §7 本轮交付物清单（**都落盘了才写"已交付"**）

| 产物 | 路径 | 字节 / 条目 | mtime |
|---|---|---|---|
| r2 zip | `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_r2.zip` | **5 312 555 309 B／10 992 条目** | 2026-12-11 04:28 |
| 旧 zip（改名保留） | `…\LiveCaption_MiniMVP_v1.2.2_HOLD.zip` | 5 312 274 785 B | 2026-12-10 23:09 |
| 首个 r2（改名保留） | `…\LiveCaption_MiniMVP_v1.2.2_r2_HOLD.zip` | 5 312 924 679 B | 2026-12-11 04:11 |
| 试听 4 段 ＋ HOWTO | `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_r2_listen\` | 4 段／1 200 044×3 ＋ 960 044 B | 2026-12-11 04:57 |
| APP-181 门禁 v5 | `results/app/app177_regress_v3/empty_cache_gate_v5.json` ＋ `…_final.json` | **8/8 PASS** | 04:02／04:14 |
| import 全量检查 | `results/app/app177_regress_v3/app183_import_check.json` | 22 目标／14 OK | 03:53 |
| 回收站清单 | `results/app/app177_regress_v3/app183_recycle_inventory.json` ＋ `.txt` | 155 条／6.82 GiB | 03:59 |
| r2 实跑证据 | `results/app/app177_regress_v3/r2_verify_b/` | **14/14 PASS** | 04:39 |

### §8 本轮边界

- **不签 ACCEPTED、不外发、不做 SHA**（APP-173 §1）；**不动 v2.7、快捷方式与已发出的包**（APP-176／APP-179 明文）。
- **未改客户包内容**（只在源包目录把 89 个 `.pyc` **改名挪到包外**）；**未删任何 zip／目录／模型／结果数据**；**未清空回收站、未恢复任何东西**。
- **未修改** `status/app/CORRECTIONS_APP.md`（**只读**）；本轮只在 STATUS **追加** §327，旧节一字未改（§326 已整块归档到 companion 并做**反向还原证明**）。
- 🟡 **本条需等 reviewer 复核**：§5 的历史 zip 结论已按 APP-184 更正，但**「很可能在 §326 清空的 435 GB 里、已不可恢复」是推断而非直接证据**（回收站元数据已随清空消失）⇒ 请 reviewer 裁定是否接受该口径，以及**是否授权发邮件问用户**是否需要找回这些 zip。
