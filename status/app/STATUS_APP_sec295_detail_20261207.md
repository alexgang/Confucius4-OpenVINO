# §295 正文归档（2026-12-07）

> 本文件是 `status/app/STATUS_APP.md` 中 **§295** 一节的**原文逐字副本**（一个字未改、未删）。
> 活文档原处只留指针行（APP-052④ 压缩口径）。

---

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
