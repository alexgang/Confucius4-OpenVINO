# §292 + §293 正文归档（2026-12-06）

> 本文件是 `status/app/STATUS_APP.md` 中 **§292** 与 **§293** 两节的**原文逐字副本**（一个字未改、未删）。
> 活文档原处只留指针行（APP-052④ 压缩口径）。

---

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
