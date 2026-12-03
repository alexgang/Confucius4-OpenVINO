## §273 执行 **APP-168 + APP-169**（`last_ack` APP-167 → **APP-169**，2026-12-03 13:25）｜v2.7 完整版目录（只出目录，不打 zip）＋ 桌面快捷方式改指 v2.7 ＋ SoX 入包 ＋ hook 按路径拦 results 产物

**通道**：QQ 邮箱 `[APP]` 最新仍 **APP-159**、检索 `APP-16x/17x` **0 命中**（收件箱最新为 12-03 00:54 的 `[NAS]` 交接信、12-02 11:51 的 `[ASR-070]` 自报；垃圾箱/回收站无 APP 条目）⇒ **本轮无邮件纠偏**；LAN `status/app/CORRECTIONS_APP.md` 新增 **APP-168 / APP-169** ⇒ 本条执行。

**开工基线（只读记录）**：`CORRECTIONS_APP.md` SHA256 `0cd7afbb95d9c74de56e8f7570d948f597df2136e8827008822535f52874d328` / **76 985 B** / mtime 2026-12-03 09:33:33 / **25 条** / max APP-169。

### §0 承接：上一会话（token `2f20cab3`）中途死亡，本轮**从断点继续**、未从头重做

12:08 acquire 返回 **TAKEOVER**（`2f20cab3` 09:37:47 起、last_beat 11:04:59、note「验证重跑中（CLI 已跑完，桥接待跑）」、登记的 6 个 live_pid **全部 GONE**）⇒ 按 APP-056 读其 note／STATUS／产物后**从断点继续**。上一会话已提交 `69078f8b`（v2.7 构建工具 ＋ SoX 边车 PATH ＋ hook 路径闸），**但 STATUS 未写、`last_ack` 未更新、验证未跑完** ⇒ 本轮补齐。**本轮新增提交 `e3343def`**（普通提交，普通 push；pre-commit 与 pre-push 两闸均 PASS）。

### §1 APP-168 §1：v2.7 完整版目录（**只出目录，不打 zip**）

- 目录 `C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7`（**新建**）；v2.4 / v2.5 / v2.6 / MiniMVP / SpecialMVP **一律未动、未覆盖、未删**。
- 构建脚本 `live_caption/_app270_build_v27.py`（682 行，已入库）；构建证据 `results/app/app270_build_v27_evidence.json`（6 517 B / mtime 12-03 10:47:17 / SHA256 `251f4170da0fe649…`）：`ext_version=0.4.29`、`ext_commit=4d5bf12`、`errors=[]`、`banned_found=[]`、`removed=[]`、`runtime_deps_missing={}`。
- **文件数与大小**：**构建时** 41 824 文件 / 24 960 947 103 B；**收尾实测**（12-03 13:22）**48 834 文件 / 25 122 689 021 B（23.40 GiB）**。差额 **+7 010 文件 / +161 741 918 B** 已**逐项对账，100 % 被解释**：`__pycache__` **7 007 文件 / 161 726 808 B**（运行后生成）＋ 3 个测试产物（`.tmp_e2e_bridge.log` 9 318 B、`.tmp_e2e_bridge.pid` 4 B、`ext/bridge_token.txt` 32 B）⇒ **无不明文件**。
- **MT 只带 MT3**：`models/mt/` 目录清单 = **仅 `mt3-int8sym-cw-q`**（12 文件 / 1 812 128 076 B，与源 `hy_bench/ov/mt3-int8sym-cw-q` **12/12 逐字节一致**，`mt_dropped=[]`）⇒ **零 MT2**。
- ASR 带 R2T2 1.7B ＋ Qwen3-ASR 0.6B；TTS 带 OV ＋ CUDA；**带 `models/bgsep`**（背景音可用）；10 个语种；`cuda_env` 已迁入（APP-163 §2 修法）。
- **不带**：克隆音色 / `ACCEPTED.json`（包内 `find` 命中 **0**）/ 日志 / 缓存 / `bridge_token.txt` ⇒ **未签 ACCEPTED、未打 zip**（按用户规则：**用户不通知 ⇒ 不打包**）。

### §2 APP-168 §2：桌面快捷方式（已改 ＋ **COM 读回**核对，不自证）

- 旧 `.lnk` 先备份到 `C:\Users\Trekker-PTL\_backup\lnk_20261203\`（**5 个**文件，含两个目标快捷方式的改前副本）。
- 改完后由**独立只读脚本** `results/app/app270_shortcut_readback.py` 用 `WScript.Shell` **读回**核对：

| 快捷方式 | Target | WorkingDir | 存在 | 在 v2.7 下 |
|---|---|---|---|---|
| `Confucius4 实时字幕 v2.4.lnk` | `…\Confucius4_LiveCaption_v2.7\Start_LiveCaption.bat` | `…\Confucius4_LiveCaption_v2.7` | True | **True** |
| `实时配音桥接 v0.3.9（可局域网）.lnk` | `…\Confucius4_LiveCaption_v2.7\Start_Bridge.bat` | `…\Confucius4_LiveCaption_v2.7` | True | **True** |

- **指向 v2.7 的快捷方式 = 2 / 2**，`Args` 均为空（走 .bat 默认参数）。
- 桌面其余快捷方式**只列不删**（`results/app/_app270_lnk_scan.py` COM 读回全量）：共 **5** 个 .lnk，`Marvis.lnk` / `MiniCPM-DeskPet.lnk` / `TraeWork CN.lnk` 与 App 无关 ⇒ **无其他指向旧版本 App 包的快捷方式**（`others_old_version=[]`）。

### §3 APP-168 §4：浏览器扩展（**只读查看，未替用户改浏览器设置**）

- 用户机器上是 **Edge**（不是 Chrome）：`Secure Preferences` ⇒ 扩展 id `kekgmfkijphpfndbbpakjaokamkeooib` 的 `path` = **`C:\Users\Trekker-PTL\live_dub_ext\extension`**（`location=4` ＝ 已解压的扩展）。
- **v2.7 里的扩展目录完整路径** = `C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7\ext\extension`。
- 两处 `manifest.json` 的 `version` **都是 `0.4.29`**（与 v2.7 的 EXT 版本一致）；逐字段比对**仅 `liveDub._comment` 一处不同**（发行版开关说明文字）⇒ **当前 Edge 加载的目录，代码版本已与 v2.7 相同**，但**路径仍指向 `live_dub_ext\extension`**。
- ⇒ **需要用户在 `edge://extensions` 把「已解压的扩展」改到 `C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7\ext\extension` 并重新加载**（本轮**不代改浏览器设置**）。

### §4 APP-169 §1：EXT 版本 = **v0.4.29**（`live_dub_ext` 提交 `4d5bf12`）

- 包内 EXT 由 **`release/build_release.py` 从提交内容生成**（不是工作树）⇒ `ext_commit=4d5bf12`、`ext_version=0.4.29`。
- **版本三处一致（实测）**：① `ext/bridge/version.py` → `EXT_VERSION = "0.4.29"`；② `ext/extension/manifest.json` → `"version": "0.4.29"`；③ 运行期标题 → 桥接日志原文「实时配音桥接 **v0.4.29**（2026-12-03）」（冷/暖两臂 ＋ 真包会话共 **5 次** v0.4.29 启动，版本串全部为 v0.4.29）。
  - 🔴 **判据修正**：构建脚本 `ext_version_three` 的第三项查的是 `ext/release.json` 的 `release=true` ⇒ **恒真 ⇒ 空判据**；本轮改用**真实第三处**（运行期日志标题）复核，并如实登记该缺陷。
- `tools/start_bridge_dev.cmd`（工作树，**未提交**）已指向 v2.7 ⇒ **按 APP-169 §1 交 reviewer 提交**，本轮**不提交**。

### §5 APP-169 §2：SoX 入包 ＋ CUDA 边车 PATH（**不改正系统 PATH**）

- 包内 `tools/sox-14.4.2/`（**24 文件 / 5 726 900 B**，`sox.exe` 213 624 B）⇒ 由 `shared/tools/sox-14.4.2/` 复制。
- **App 自己的 CUDA 边车**（`app/tts_cuda.py`）：新增 `_pkg_root()` / `_find_sox_dir()` / `_child_env(on_log=)` ⇒ 启动 `tts_cuda_sidecar` **子进程前**把「包根目录下的 `tools\sox*`」**前置**到**子进程** PATH；**系统 PATH 与本进程 PATH 不变**；无 SoX 目录 ⇒ 不注入并**如实记日志**。
- 单测 `results/app/test_app169_sox_path.py`：**10/10 PASS**（含正例与反证：目录存在但无 `sox.exe` ⇒ 不注入；多个 `sox*` ⇒ 取含 `sox.exe` 的那个；开发树 `_pkg_root` 返回空串不误认仓库根）。
- **验收（真包实跑）**：v2.7 桥接日志原文 ⇒ `[ext-engine] SoX：C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7\tools\sox-14.4.2` ＋ `[ext-engine] [tts_cuda] SoX 目录已加入子进程 PATH：…\tools\sox-14.4.2`。
- 🔴 **强证据（回归对照）**：`LiveDubEXT\bridge.log` 全文 7.8 MB 里「SoX could not be found」共 **63** 处，**最后一次属 pid 19656（EXT v0.4.28）**；而 **v0.4.29 的 3 个会话（pid 22076 / 7888 / 25188）各 0 处** ⇒ **SoX 入包 ＋ 边车 PATH 修复在真机上生效**。

### §6 APP-169 §3：EXT 代码只由 reviewer 改（**§272 有没有改 ext/？**）

- **§272（提交 `711bae0b`）没有改 `ext/` 下的任何文件**：该提交共 20 个文件（`live_caption/app165_finalize.py`、`bridge_bootstrap.py`、`live_caption_app.py`、`tts_worker.py` ＋ `results/app/app167_*` ＋ `status/app/STATUS_APP.md`），**无 `ext/` 条目**；且**本仓库 `git ls-files | grep "^ext/"` = 0**（仓库根本不含 `ext/`）⇒ §272 的「首启编译提示」只落在 **App 侧 `live_caption/*`**，**不需要 reviewer 改 ext/**。
- 🔴 **但上一会话（`d1fe48ef`，非本轮）改了 EXT 仓库工作树**：`C:\Users\Trekker-PTL\live_dub_ext\tools\ext_launcher.py` **未提交改动 +115 行**，并于 **11:44:54 用 `cp` 覆盖了 v2.7 包内的同名文件**（取证：会话 JSONL `function_call.arguments` 原文 `cp "…\live_dub_ext\tools\ext_launcher.py" /c/Users/Trekker-PTL/Confucius4_LiveCaption_v2.7/tools/ext_launcher.py`）。**本轮未改 EXT 任何文件**，如实登记。
- **该改动是必需的**（只读取证 `results/app/_app270_check_launcher_commit.py` → `results/app/app270_launcher_layout_evidence.json`）：EXT 提交版 `4d5bf12:tools/ext_launcher.py`（**43 742 B**）在**包布局**（`ext/` 下是 `ext/bridge/` 子包，**没有** `ext/utf8_io.py`）下 **import 即崩** ⇒ 实测 `IMPORT_FAIL ModuleNotFoundError No module named 'ext.utf8_io'`；带 `_bootstrap_bridge_layout()` 的工作树版（**50 452 B**）在同一布局下 ⇒ `IMPORT_OK layout= …\Confucius4_LiveCaption_v2.7\ext\bridge`。
  ⇒ **包内 `tools/ext_launcher.py` 现为工作树版（SHA256 `79c8a206e93d0a21…`，与 `live_dub_ext` 工作树**逐字节相同**），**与构建证据记录的提交版（SHA256 `006df4d9cb3c7acd…` / 44 696 B）不一致** ⇒ 🔴 **交 reviewer 裁定**：EXT 提交版需带上 `_bootstrap_bridge_layout`（否则**客户双击快捷方式起不来**，pythonw 无控制台 ⇒ 静默失败），由 reviewer 提交并重出包。

### §7 APP-168 §3：验证（**真包、隔离副本、客户包只读**）—— 全部 PASS

方法：`results/app/app270_verify_v27.py`（隔离副本用 **junction**（models/python/cuda_env/.runtime_deps）＋ **copytree**（app/tools/ext/docs/results）⇒ **客户包只读**）；用**包内 python**（APP-120：外部 python 是假 FAIL）；全部计时/测量走 **共享机器锁**（`results/app/app270_lock_run.py` 排队包装器 → `shared/tools/machine_lock.py run`，PID 836，13:11:02–13:19:58，rc=0，env 采样 `shared/env_watch/app_20261203_131102_836.jsonl`）⇒ **未手工建/删 MACHINE_LOCK**。

| 臂 | rc | 就绪秒数 | 句数 | 失败 | 静音 | SoX 未找到 | 判定 |
|---|---|---|---|---|---|---|---|
| `--check` | **0** | — | — | — | — | — | **PASS** |
| CLI 冷（空缓存） | **0** | **TTS 277.8 s** | 15 | **0** | **0** | **False** | **PASS** |
| CLI 暖（第 2 次） | **0** | **TTS 11.0 s** | 15 | **0** | **0** | **False** | **PASS** |
| 桥接 冷 | **-10**（就绪地标齐备后主动结束） | 引擎 56.54 s | — | — | — | **False** | **PASS** |
| 桥接 暖 | **-10** | 引擎 17.57 s | — | — | — | **False** | **PASS** |

- **冷启动测法**（APP-169 §3：**不设** `OV_CACHE_DIR` / `LIVECAP_*` / `OV_*` / `EXT_SOX_DIR`，只把 `LOCALAPPDATA` 与 `USERPROFILE` 指向**同一个新建的空目录**，连续启动两次）：本轮冷启动目录 = `C:\Users\Trekker-PTL\Temp\app270_coldhome_20261203_131102`（**带轮次时间戳 ⇒ 必为空目录**；🔴 上一轮用的 `app270_coldhome` 里已有 **6.45 GB** 缓存 ⇒ **不是空目录、不是真冷启动**，已修）。
- **该临时目录里实际生成的缓存（收尾实测）**：**580 文件 / 6 785 883 470 B（6.32 GiB）**，其中 `Confucius4LiveCaption\tts_npu_cache` 11 文件 / 2 846 884 058 B、`Confucius4LiveCaption\ov_cache` 426 文件 / 2 126 680 052 B、`Confucius4LiveCaption\mt_cache` 99 文件 / 1 805 295 144 B、`AppData\Local\NEO\neo_compiler_cache` 39 文件 / 6 980 584 B、其余 5 文件 / 43 632 B。
- **CLI 原始末行**（冷）：`[APP-113] 就绪前排队=15 溢出丢弃=0 已补发=15 ｜ worker失败丢弃=0 ｜ TTS就绪=279.1s …｜ ASR就绪=15.9s MT就绪=26.2s 进程已运行=342.8s`；`[TTS] 最终统计（close 后）：提交 15 播完 15 丢弃 0 关闭作废 0 空句 0 失败 0 结尾滞后 266.31s 积压 最大 41.84s`。
- **输出不是静音**：`tts.jsonl` **15 行 / 失败 0 / 静音 0**（判据：前 4096 个采样**绝对值全小于 8** 记静音）；遥测原文 `peak=0.526708 rms_dbfs=-18.98`。
- **「日志里的 MT 是 MT3」** ⇒ 🔴 **不能靠日志**：CLI 与 `--check` **只打印「翻译模型就绪（… · GPU.0，加载 10.0 s）」，不打印模型目录名** ⇒ 验证脚本里的 `mt3_line` / `mt2_line` / `mt3_in_check` / `mt2_in_check` **恒为空/恒 false ⇒ 空判据**。改用**产品自己的解析路径**核对（`results/app/_app270_verify_mt_variant.py` → `app270_mt_variant_evidence.json`）：`translator.DEFAULT_MODEL` = `…\Confucius4_LiveCaption_v2.7\models\mt\mt3-int8sym-cw-q`（`is_mt3=True`、`is_mt2=False`、目录存在）⇒ **MT3 确认**；隔离副本同解。
- 🔴 **上一会话桥接臂判据无效并已修**：隔离副本缺 `.runtime_deps`（websockets / psutil，`tools/ext_launcher.py` 要把它加进子进程 PYTHONPATH）⇒ 桥接臂报「缺少依赖：websockets」⇒ **是隔离副本缺件、不是产品缺陷**；已在 `prepare()` 里补 junction。**本轮桥接两臂均正常起桥**（日志首行「实时配音桥接 v0.4.29」）⇒ 修复有效。
- **不抢用户的设备**：12:11–13:10 用户**正在 v2.7 上真人试听**（桌面快捷方式起桥接 ＋ Edge 扩展 ＋ 克隆音色）⇒ 本轮用 `results/app/app270_wait_and_run.py` **排队等待**（判据：无包内进程 **且** `LiveDubEXT\bridge.log` 不再增长），13:11:01 确认空闲后才起锁内作业 ⇒ **未打断用户、未污染计时**。

### §8 桥接端到端（**真包**，快捷方式实际目标命令）

- 用户 12-03 **11:57 通过新快捷方式**启动 v2.7 桥接（`ext_launcher.py` → `ext.bridge`，PID 25188）⇒ **真包 ＋ 真人试听**持续到 13:1x。
- **EXT 版本**：日志原文「实时配音桥接 **v0.4.29**（2026-12-03）」⇒ **v0.4.29 确认**。
- **翻译模型是 MT3**：原文「(2/3) 正在加载 MT（**Hy-MT3 INT8**） @ AUTO」→「MT 就绪（**Hy-MT3 INT8 @ NPU**，1.8s）」⇒ **MT3 确认**（**无 MT2**）。
- **SoX 已在边车 PATH**（原文见 §5）⇒ **无 SoX 报错**。
- **背景分离可用**：`models/bgsep` 在包内；日志有 `[spk] 说话人旁路窗口`、`[spk] 说话人切分`、`[spk] 标签来源统计` ⇒ 说话人链路实跑（克隆音色 `S2_2.wav` / `self_*.wav`）。
- **n_error = 0 ＋ 有声配音段数 = 非空译文段数**：本会话「段」行 1 752 条中，**非空译文段 804 条**，**TTS=0.00s 的段 49 条全部落在空/`—` 译文上**（非错误）⇒ **非空译文段 100 % 有声**；**未忽略的错误行 = 0**（仅「下发到连接 cN 失败（忽略）：no close frame received or sent」＝浏览器端断连噪声）。
- **TTS 设备**：CUDA 边车 `NVIDIA GeForce RTX 5050 Laptop GPU`（冷 37.9 s / 暖 14.0 s / 8.5 s），ASR `R2T2 INT8 @ GPU.0`，MT `Hy-MT3 INT8 @ NPU`。

### §9 APP-169 §4：hook 补缺口（G-087）

- **按路径拦**（不只靠内容闸）：`results/app/app163_commit_guard.py` 新增 `results_raw_violation()` ⇒ 两层（**原始输出目录形态**：`_out/_outs/out/stream/replay/segments/sentences`；**文件名形态**：`transcript/hypothesis/asr_text/per_sent*/utterance*`）。
- **结论类小文件走白名单**，白名单**上限 64 KB 由代码强制**（「小文件」不靠自觉）⇒ 白名单**只豁免路径闸**，**内容闸仍然生效**。
- **正反测试** `results/app/test_app169_hook_results_gate.py`：**24/24 PASS**（正例、白名单放行、白名单超上限失效、反证①白名单文件改名成 `transcript_*` ⇒ 必须被拦、反证②结论文件挪进 `_out/` ⇒ 必须被拦、反证③**改坏文件名判据** ⇒ 该用例不再被拦 ⇒ 证明判据在起作用）。原 hook 自检 **13/13** 仍通过。
- **新闸对已跟踪的 923 个 `results/**.json/.md` 命中 0** ⇒ 不误伤既有入库件。
- 🟢 **实战生效**：本轮首次提交时 `.txt` 形式的待删清单被**闸A 拦下**（`[PATH-BLOCK] results/app/app270_pending_deletions.txt`）⇒ 改成 `.json` 结论文件后通过 ⇒ 闸门**有鉴别力**。

### §10 待 reviewer 转达用户确认后才执行（本轮**只列不删**）

`git rm` 清单 **39 个**（`results/app/app270_pending_deletions.json`）：`.tmp_recover_app/` 下 **38 个**（`_app249_*` 9、`_app250_*` 18、`app245_*` 9、`app246_*` / `app247_*` 等）＋ `status/STATUS.md.c027bak` 1 个。**本轮未执行任何删除**（APP-169 §4 要求「先等 reviewer 转达用户确认」）。

### §11 纪律与产物

- `status/app/CORRECTIONS_APP.md` **只读未改**（开工与收尾复核：SHA256 `0cd7afbb…d328` / 76 985 B / 25 条 / max APP-169 **完全一致**；本轮**未发生 reviewer 追加**，故如实记「零改动」）。
- **未打包 zip**（用户不通知 ⇒ 不打包）；**未签 ACCEPTED**；**未改 v2.4 / v2.5 / v2.6 / MiniMVP / SpecialMVP 任何目录**；**未 force push、未改写历史**；**未提交 `CORRECTIONS_APP.md`**；**未吞 ASR 改动**（`status/asr/STATUS_ASR.md` 的 ` M` 保持原样未 add）。
- **客户包唯一源码偏差** = `tools/ext_launcher.py`（见 §6，已如实登记并交 reviewer 裁定）。
- 证据文件（附 mtime / 字节 / SHA256 前 16 位）：

| 文件 | 字节 | mtime | SHA256 |
|---|---|---|---|
| `results/app/app270_build_v27_evidence.json` | 6 517 | 12-03 10:47:17 | `251f4170da0fe649…` |
| `results/app/app270_shortcut_v27_evidence.json` | 2 316 | 12-03 10:18:26 | `9549f7657d3cc68e…` |
| `results/app/app270_shortcut_readback.json` | 789 | 12-03 12:29:11 | `213550a7495033a5…` |
| `results/app/app270_launcher_layout_evidence.json` | 1 102 | 12-03 12:32:10 | `48ca6c9541cc128f…` |
| `results/app/app270_pending_deletions.json` | 2 043 | 12-03 12:41:18 | `976317cea915a92f…` |
| `results/app/app270_wait_run.json` | 798 | 12-03 13:19:58 | `f0a27e0db6a36ca0…` |
| `results/app/app270_verify_v27_evidence.json` | 82 929 | 12-03 13:19:57 | `5d97dece891dc641…` |
| `results/app/app270_mt_variant_evidence.json` | 812 | 12-03 13:21:06 | `b6ce73f82fbbc7d7…` |
| `results/app/app170_version_identity_gate_evidence.json` | 742 | 12-03 10:17:38 | `fca20a8be3d5e668…`（v2.7 复跑 **20/20 PASS、0 fail、0 advisory**） |

### §12 本条状态

**APP-168 §1/§2/§3/§4 ＋ APP-169 §1/§2/§3/§4 已全部完成**（含冷/暖启动两次就绪秒数与缓存位置、桥接真包 e2e、hook 正反测试）。
**本条需要 reviewer 复核/裁定的三件事**：
1. **§6 EXT 提交版缺 `_bootstrap_bridge_layout`** ⇒ 客户双击快捷方式起不来（pythonw 静默失败）⇒ 请 reviewer 在 EXT 仓库提交该修复并重出包（App 侧不越权改 EXT）。
2. **§10 待删 39 个文件**（`.tmp_recover_app/` ＋ `STATUS.md.c027bak`）——请 reviewer 转达用户确认后再 `git rm`。
3. **§3 浏览器扩展路径**：请用户在 `edge://extensions` 把「已解压的扩展」改到 `C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7\ext\extension` 并重新加载（**App 不代改浏览器设置**）。
