# §252 · APP-158（2026-11-29 01:10–02:10）· App 模块（live caption 集成 / 客户包打包 / git）

> 🔴 **本文件是 §252 的正文全文**；`status/app/STATUS_APP.md` 里只留**标题行 ＋ 1 行指针**（§9 触顶处置）。
> 🔴 RULES §0：**不写会议原句**（只写 len ＋ sha256 前 8 位）。

---

## §0 本轮性质与执行顺序

- **本轮性质**：**待命轮 → 变为「有新纠偏」执行轮**。六通道复核在 **QQ 邮箱**发现 **APP-158**（`last_ack` 当时仍是 **APP-157**）⇒ 本轮**执行 APP-158 的两项**。
- **接续性质**：🔴 **TAKEOVER**。`session_lease.py acquire app` 返回
  `TAKEOVER stale lease: token=a1928714 started=11-28 20:40:14 last_beat=11-28 22:04:20(66min前) note='历史改写完成(main d531bb2);复核扫描中' live_pids=[] alive=False`
  ⇒ 上一会话（token `a1928714`）**已死** ⇒ 本轮从其断点继续，**未从头重做**。
  🔴 上一会话登记的 3 个后台 PID（15736 / 23992 / 28956）经 **ctypes `OpenProcess` 探测 ⇒ err==87 ⇒ 确认已死**（不是"探测失败按存活处理"）；`machine_lock.py status` = **FREE** ⇒ 本轮**未取 MACHINE_LOCK**（未跑推理/计时）。
- **APP-158 的顺序要求**：reviewer 原文「**顺序：先做第 1 项（v1.2.1 重打），再做本项**（APP-144 ①）」⇒ 本轮**先 §1 后 §2**。

| 步骤 | 内容 | 状态 |
|---|---|---|
| 0 | 模块租约（APP-056） | 🟢 TAKEOVER 接手，token `e9bfb0a8`，收尾已 release |
| 1 | 六通道复核 | 🟢 找到 **APP-158**（QQ 邮箱） |
| 2 | 闭合死会话断点 | 🟢 §1 已由死会话做完（**本轮独立复核通过**） |
| 3 | APP-158 §1 README 区间 ＋ 重打 v1.2.1 zip | 🟢 **本条已完成** |
| 4 | APP-158 §2 APP-144 ① 历史改写（39 个 GT ＋ 提交信息） | 🟢 **本条已完成**（独立复核 PASS） |
| 5 | 收尾：STATUS / 提交 / 推送 / 发信 | 🟢 已做 |

---

## §1 六通道复核（`last_ack` APP-157 → **APP-158**）

| 通道 | 结果 | 证据 |
|---|---|---|
| 🟢 局域网 `status/app/CORRECTIONS_APP.md` | **15 条 / max APP-157 ⇒ 无新条目** | **46 642 B**／sha256 `cc1067b7c4908e1583d7b6537f4f1c6e01b8a3831f1996f7272c0682f517ebae`／mtime **2026-11-27 15:08:17**（**收尾四项指纹与开工时逐字一致**） |
| 🟢 **QQ 邮箱收件箱** | 🔴 **发现 APP-158（2 封）** | `msg_wmwcEgGYd6z3UJo336p11YI9eU8_xdBbsDOOAsr3E5FBeg`（2026-11-28 **12:17:35Z**＝20:17:35 本地，正文含 APP-158 全条）／`msg_bW2t37izqWTNg3KT5P15Ff6DDMG_3MtQ8wH-tAIGz0UYEA`（**12:46:46Z**＝20:46:46，同一编号的「start now」⇒ **按同一编号只执行一次**） |
| 🟢 QQ 垃圾箱 | 0 | `ListMessages dir=spam` |
| 🟢 QQ 回收站 | 1（与 App 无关） | `ListMessages dir=trash` |
| 🔴 agent-mail | **not_bound**（实测，**不信连接器顶部的 connected 标签**） | `ListMessages` 返回 `{"status":"not_bound"}` ⇒ 该通道不可用 ⇒ 只靠局域网 ＋ QQ |
| 🟢 全库检索 | 无 APP-159 及以上 | `grep -rn "APP-15[89]\|APP-1[6-9][0-9]" status/` 无新编号 |

🔴 **因此**：`last_ack` 由 **APP-157** 更新为 **APP-158**（含 LOCK-002，不另占编号）。

---

## §2 APP-158 §1：v1.2.1 README 滞后数字改区间 ＋ **同名重打 zip**

> reviewer 原文要点：README 的滞后数字**不能只写较快的那次**（app154 vs app156 同一配置差好几倍）⇒ 改成**区间**，**以较慢的那次为上限**；改完按同样流程**重打同名 zip**（v1.2.1 还没发客户，可以重打）；**旧 zip 照例改名移开，不要覆盖**；跑 45 项门禁 / zip-目录一致性 / 隔离解压后 `--check`；**不用重跑三轮**。

### §2.1 README（死会话已改，本轮**逐字复核**）

| 文件 | 字节 | mtime | 内容复核 |
|---|---|---|---|
| `LiveCaption_MiniMVP_v1.2.1/README_zh.md` | **31 812 B** | 2026-11-28 20:49:07 | 中位约 **3–41 s**（关背景音）／**12–74 s**（开背景音）／约 **4 分钟**（开背景音＋克隆）；最坏约 **1–3.5 分钟**／**1.5–5 分钟**／**9.5 分钟**；开克隆时媒体结束后还要约 **7 分钟**播完；**讲话密集建议不开克隆**；**其他程序占用 GPU/NPU 时滞后会明显变大**；**讲话中的停顿能让配音追上**；**建议关掉「保留背景音」** |
| `LiveCaption_MiniMVP_v1.2.1/README_en.md` | **34 843 B** | 2026-11-28 20:49:20 | 同上（英文） |

- 🟢 **两版都写进了 zip**（从 zip 内读取复核：`3–41`／`12–74`／`1–3.5`／`1.5–5`／`9.5`／`7 minutes` 各命中 1 次）。
- 🟢 **措辞检查**：README 里 **APP-xxx 内部编号 = 0 处**、**开发机路径 = 0 处**（`grep "APP-[0-9]\|Trekker-PTL"` = 0）。
- 🟢 **写 README 的时间早于门禁（20:52）与打包（20:54）** ⇒ 打进包的就是改后的版本。

### §2.2 zip（同名重打，旧 zip 移开不覆盖）

| 产物 | 字节 | mtime | 说明 |
|---|---|---|---|
| `LiveCaption_MiniMVP_v1.2.1.pre_app158_20261128_205446.zip` | **5 323 331 317 B** | 2026-11-27 18:45:56 | 🟢 **旧 zip 改名移开**（未覆盖、未删除） |
| `LiveCaption_MiniMVP_v1.2.1.zip` | **5 323 331 425 B** | **2026-11-28 21:00:42** | 🟢 **本轮重打**（12 448 条目；压缩率 77.5 %；耗时 352.3 s） |
| `LiveCaption_MiniMVP_v1.2.1.defective_20261127_1634.zip` | 5 322 697 359 B | 2026-11-27 16:34:56 | 🟢 历史留存，未动 |

### §2.3 三项验收（本轮**独立复核**，不采信死会话自证）

| 项 | 证据 | 结果 |
|---|---|---|
| **45 项白名单门禁** | `results/app/app158_zip_whitelist.json`（死会话）／**`results/app/_app252_zip_whitelist.json`（本轮独立重跑）** | 🟢 **45 PASS / 0 FAIL**；两份表的 **46 行（name/pass/detail）逐项完全相同** |
| **zip ↔ 目录一致性** | `results/app/app158_zip_consistency.json` | 🟢 zip 条目 **12 448** ＝ 目录文件 **12 448**；`only_in_zip`/`only_in_dir`/`size_differs` **各 0**；顶层前缀 `LiveCaption_MiniMVP_v1.2.1/` 齐备（无前缀条目 **0**）；**CRC 全过**（`testzip()` = None）；无 `.bak` 条目 |
| **隔离解压 ＋ `--check`** | `results/app/app158_zip_extract_check.json` | 🟢 解压到 `C:\Temp\verify_v121_app158` ⇒ **12 448/12 448** 文件一致；`--check` **rc=0**（**43.4 s**）：依赖 8 项全 OK、**ASR 2 个后端可用**、**MT（Hy-MT3-1.8B）GPU.0/NPU 可用**、音频设备可用、**结论「环境正常」** |
| 附：EXT 桥接启动 | `results/app/app158_bridge_check.json` | 🟢 rc=124（**超时属预期**，脚本主动停）＋ 地标全中（ASR 就绪／MT 就绪／Qwen3-ASR 0.6B／Hy-MT3）＋ **无 Traceback** |

### §2.4 🔴 **闸门反证组**（本轮新增，证明 45 项闸门**承重**）

- 做法：在**影子包** `C:\Temp\app252_negctl_pkg`（app/docs/ext/tools/根文件＝真拷贝，models/python＝junction）注入 **3 处缺陷** ⇒
  ① `README_zh.md` 注入开发机路径 `Trekker-PTL`；② `README_en.md` 注入 `Confucius4`；③ `release.json` 注入 `APP-158`。
- 结果：`_app252_negctl_whitelist.json` ⇒ **42 PASS / 3 FAIL**，且**逐条点名**了注入的 3 处（② `README_zh.md`／⑤ `README_en.md`／⑦ `release.json`）⇒ 🟢 **判据有鉴别力**（45/45 不是恒真的假绿）。
- 🔴 **真包零改动**：影子包注入后，真包 `README_zh.md`/`README_en.md`/`release.json` 的 mtime 与命中数**全部未变**（0 处注入字符串）。

### §2.5 🟢 **v1.2.1 仍不签 `ACCEPTED`**（与 §248 一致）

§248 第 189 行原文：「🔴 **v1.2.1 的 zip 已打，但**未签 `ACCEPTED.json`（签章写**包外**，待 reviewer 从 zip 复核后再签）」⇒ 本轮**不签**；门禁第 ① 项「包内无 ACCEPTED.json（签章写包外）」实测 **0 个**。

---

## §3 APP-158 §2：APP-144 ① 历史改写（**放行**）

> reviewer 原文：「用户 11-25 已经同意改写历史，把剩下含会议译文的文件抹掉。§250 查出的 **39 个 GT 源文件**（`.transcript.txt` / `.mt.txt` / `.tts.jsonl` 等，25 个仍含原句）一并纳入……纯转写/译文文件整份 `--invert-paths`；在**独立 clone** 里改写；`--force-with-lease`；**live-dub-ext 分支不动**。」

### §3.1 做法与最终产物

| 项 | 值 |
|---|---|
| 独立 clone | `C:\Users\Trekker-PTL\app158_rewrite_clone`（`git clone --no-hardlinks --no-local` ⇒ **不与共享工作树共用对象**） |
| 改写前 `main` | `16c3a3748cf38e1b35de426ea291af906ed40caf` |
| **改写后 `main`** | **`9ebd3a88c140260abe94e0fe55b9a044de579546`** |
| `--invert-paths` | **39 个**（`*.tts.jsonl` / `*.mt.txt` / `*.transcript.txt` ⇒ 整份从历史里删掉） |
| `--blob-callback` | `results/app/app158_blob_callback.py` ⇒ `app158_desen_lib.apply()` |
| `--commit-callback` | `results/app/app158_commit_callback.py` ⇒ `app158_desen_lib.scrub_commit()`（🔴 **本轮新增**，见 §3.3 ⑤） |
| `--refs` | **`refs/heads/main` only** ⇒ **`live-dub-ext` 分支逐字未动**（远端仍是 `4868a29`） |
| commit 数 | **568 → 568**（守恒） |
| HEAD 文件数 | 2 979 → **2 940**（＝ 39 删除 ＋ 其余就地脱敏） |

### §3.2 🔴 **独立复核**（`results/app/app158_rewrite_verify.json`，脚本 `app158_rewrite_verify.py`）

| 判据 | 结果 |
|---|---|
| **主判据：逐行「词序匹配」**（独立于脱敏算法实现） | 🟢 **残留 1 个** ＝ **§250 决定的 func-guard**（`results/app/app053_draft_prefix_boundary_probe.py`，其断言比较操作数**故意不改**，否则 `ok_wrong` 恒 False ⇒ 判据失去鉴别力） |
| **辅判据：整篇「归一化（保留词边界）」命中** | 🟢 **0** ⇒ **没有任何一行含完整会议句** |
| **39 个 invert-path** | 🟢 可达对象里**仍出现 0 个**；`git log main -- <39 路径>` **命中 0 条** |
| commit 数守恒 | 🟢 568 → 568 |
| JSON 合法性 | 🟢 **749/749 可解析**，0 失败（改了 JSON 收尾引号是已知坑） |
| **.py 可解析**（本轮新增） | 🟢 **1 505/1 505 可解析**，0 失败 ⇒ **脱敏没把代码改坏** |
| **反证组** | 🟢 把 func-guard 从名单去掉 ⇒ 立刻命中 ⇒ **判据有鉴别力**（不是恒 0 的假绿） |

🔴 **口径说明（不隐藏）**：还有一个**更宽口径**「无标点形态（忽略词边界）」命中 **12 个** blob。逐词比对证明：整篇归一化（保留词边界）命中 **0** ⇒ 这 12 个是**词切分不同但字母序列相同**的口径产物，**不是完整会议句** ⇒ **不作为判据**，但已如实登记。

### §3.3 🔴 **本轮查出并修掉的 5 个真缺陷**（死会话那版会**假绿**或**死锁**）

| # | 缺陷 | 现象 | 修法 |
|---|---|---|---|
| ① | 🔴 **复核脚本管道死锁** | 死会话 21:59 起跑、22:04 死，日志 **0 B**；本轮复现：**22 分钟 CPU 仅 0.2 s**（挂死） | 把 7198 个 SHA **先落临时文件**、用 `stdin=<file>` 喂 `git cat-file --batch` ⇒ 父进程不再有「写 stdin」动作 ⇒ **结构性消除死锁**；并加**带 flush 的心跳**。修完 **28–117 s** 跑完 |
| ② | 🔴 复核脚本第二个 bug | `run()` 返回 **str**，脚本却写 `out.decode(...)` ⇒ `AttributeError` ⇒ 复核**跑到 ⑦ 就崩**、从不落 JSON | 改为按 str 处理 |
| ③ | 🔴 **复核判据口径不一致** | 拿**原句**撞**归一化文本** ⇒ 比脱敏算法**弱** ⇒ 报「残留 0」 | 判据与脱敏算法**同口径**，并**另加一条独立判据**（原文上的词序模糊匹配，不用任何归一化）⇒ 两者必须同时为 1（func-guard）才算过 |
| ④ | 🔴 **脱敏库口径**（最深的一个） | 编号表的 key 是**一次归一化**的结果 ⇒ **已丢掉原始标点**；而原文同一句话的标点形态可能完全不同（原文用 **连接号 –**、编号表里是被删掉的**逗号**；原文用 **ASCII 撇号**、编号表用 **U+2019**）⇒ **任何单一归一化都无法对齐** ⇒ 精确匹配**永远匹配不上** ⇒ 原句留在历史里 | ① 归一化前先做 **Unicode 变体折叠**（撇号/引号/连接号 → ASCII 基准）；② 搜索集取**并集**（{key 原样} ∪ {norm(key)}）；③ 主判据改用**无标点形态**（只留字母数字）＋ **词边界检查**（防误伤更长的词） |
| ⑤ | 🔴 **提交信息不在 `--blob-callback` 覆盖范围** | `--blob-callback` **只处理 blob**；实测 **ASR §23** 那条 commit 的 **message 里有 2 句**会议原句 ⇒ 只做 blob 回调会**漏** | 补 `--commit-callback`（`app158_commit_callback.py` ⇒ `scrub_commit()`） |

🔴 **与「假绿」直接相关的一条**：死会话那版复核用**弱口径** ⇒ 报「残留 0」⇒ **它自己的改写其实不完整**（漏了 12 个文件 ＋ 1 条提交信息）。本轮共跑了 **v1→v6 六版改写**，每版都由**独立判据**重新判定，证据链留在 `results/app/app158_rewrite_v1_incomplete.json`（v1 假绿版）与 `results/app/app158_rewrite.json`（最终版）。

### §3.4 🟢 **脱敏库自检 9/9 PASS**（`results/app/_app252_desen_lib_selftest.py`）

① 无标点搜索集覆盖全部编号句（编号冲突 0）｜② **双空格形态**可搜（v1 漏项）｜③ **单空格形态**可搜｜④ **标点变体形态**可搜（v4 漏项）｜⑤ 真替换（占位符出现 ⇒ 原句消失）｜⑥ **反证组**（从表里去掉该句 ⇒ 不再替换 ⇒ 判据有鉴别力）｜⑦ **词边界安全**（整句塞进更长的词里 ⇒ **不得**替换）｜⑦bis **中文嵌入**（中文句夹在中文里 ⇒ 必须替换；🔴 词边界检查曾把中文句误判越界 ⇒ 相对 §249/§250 的回归，已修）｜⑧ **提交信息通道**真的通。

### §3.5 🔴 **范围扩大一条（需 reviewer 裁定）**

APP-158 §2 字面只列了 **39 个文件**。本轮**额外**做了**提交信息脱敏**（§3.3 ⑤）——理由：提交信息里的会议原句与文件里的**同一类泄漏**，而 `--force-with-lease` 本来就要做一次 ⇒ 顺带做掉成本最低。**已在 §3.3/本节明确登记，请 reviewer 裁定是否接受这一条扩大。**

### §3.6 🟢 推送（`--force-with-lease`）

- 推的是**改写后的 `main`**：`16c3a37` → `9ebd3a8`。
- **`live-dub-ext` 分支未动**（远端仍是 `4868a29`）｜远端**只有 `main` 与 `live-dub-ext` 两个分支**（本地 `claude-clone` 分支**不在远端**）。
- 🔴 **强推的授权依据**：APP-158 §2 明确写「`--force-with-lease`」并引用**用户 11-25 已同意改写历史**；与 **APP-136 ①**（§237，已执行过的同类改写）同一模式。**用显式 lease**（`--force-with-lease=refs/heads/main:16c3a37…`）⇒ 远端若已被别人推进，**推不动**。
- 🟢 **旧历史仍可恢复**：本地 `app158_rewrite_clone` 与本地 `claude-clone` 分支都保留着改写前的 commit。

---

## §4 本轮**未做**／**待裁定**（如实登记）

1. 🔴 **APP-158 §3「额度」**：reviewer 说「Token Plan 本周额度已用完，11-30 0 点重置；没有额度时不要硬跑」⇒ 但随后 **12:46:46Z 的邮件说「用户已续费，额度已恢复，请立即开始 APP-158」** ⇒ 本轮**按后一封执行**。
2. 🔴 **`LiveCaption_MiniMVP_v1.2.1.zip` 未签 `ACCEPTED.json`** ⇒ 等 reviewer 从 zip 复核后再签（§2.5）。
3. 🔴 **客户手上若已有旧的 v1.2.1 zip**（带 `ext/extension/player.js` 的 3×U+FFFD，§251 已登记）⇒ 本轮重打的这一版**已含修复** ⇒ 是否重发给客户**等 reviewer／用户决定**（本轮**未主动发**）。
4. 🔴 **APP-144 ① 的历史改写已推**（见 §3.6）⇒ **GitHub 网页缓存/旧 SHA 是否仍可访问＝未验证**（不臆造）。
5. 🔴 **无标点形态更宽口径仍有 12 个 blob 命中**（§3.2 末尾）⇒ 已按「保留词边界的归一化口径 = 0」判定为口径产物，**但如 reviewer 认为应按更宽口径处理，本轮可再跑一版**。

---

## §5 纪律自查（本轮）

| 项 | 结果 |
|---|---|
| `status/app/CORRECTIONS_APP.md` | 🟢 **零改动**：收尾四项指纹与开工时**逐字一致**（46 642 B／sha256 `cc1067b7…`／2026-11-27 15:08:17／15 条） |
| 是否提交 `CORRECTIONS_APP.md` | 🟢 **没有**（`git status` 里的 ` M` 是**HEAD 里的旧版本** vs 工作树的 reviewer 新版本 ⇒ 常态，**不 add**） |
| 客户包目录 | 🟢 **除 `LiveCaption_MiniMVP_v1.2.1`（APP-158 §1 明确要求）外，全部未动**（v1.1／v1.1.1／v1.2／v2.x 各目录 mtime 仍是 11-21～11-24） |
| 旧 zip | 🟢 **一律不覆盖、不删除**（`v1.2.1.defective_…` 与 `v1.2.1.pre_app158_…` 均在） |
| 推理 / 计时 | 🟢 **零推理、零 GPU/NPU** ⇒ **未取 MACHINE_LOCK**（终态 FREE） |
| MiniMax | 🟢 **未调用** |
| B 机 | 🟢 **未连接** |
| 机器锁 / 租约 | 🟢 全程持租约（每步 `beat`）⇒ 收尾 `release` |
| 提交 | 🟢 **逐文件 `git add`**（未用 `-A`）；**只提交 App 模块自己的文件**；未吞 ASR/MT/TTS 其它模块的未提交改动 |
| 推送 | 🟢 **一次** `--force-with-lease`（历史改写，见 §3.6）＋ 之后的普通 fast-forward；**无其它 force** |
| RULES §0 | 🟢 本轮入库的 **55 个文件全部过「入库前安全扫描」**（库口径 0 ＋ 独立模糊口径 0，**含反证组**：注入一句必命中）⇒ **0 处会议原句入库**；🔴 扫描过程中**查出并修掉了我自己写进库的两处原句引用**（脱敏库 docstring 里的一处中文原句 ＋ 一处英文原句引用） |

---

## §6 证据文件索引

| 文件 | 内容 |
|---|---|
| `results/app/app158_rewrite.py` / `.json` / `.log` | 历史改写**生产脚本 ＋ 证据**（最终版：`new_head=9ebd3a8…`、`n_invert_paths=39`） |
| `results/app/app158_rewrite_v1_incomplete.json` / `.log` | 🔴 **死会话那版（假绿）**的证据，保留作审计对照 |
| `results/app/app158_rewrite_verify.py` / `.json` / `.log` | **独立复核**脚本 ＋ 证据（含 5 项判据与反证组） |
| `results/app/app158_desen_lib.py` | 脱敏算法库（🔴 本轮修掉 4 处口径缺陷） |
| `results/app/app158_blob_callback.py` / `app158_commit_callback.py` | filter-repo 的 blob / commit 回调 |
| `results/app/_app252_desen_lib_selftest.py` | 脱敏库自检 **9/9**（含反证组） |
| `results/app/_app252_zip_gate_rerun.py` / `_app252_zip_whitelist.json` / `.txt` | **本轮独立重跑**的 45 项门禁 |
| `results/app/_app252_negctl_gate.py` / `_app252_negctl_whitelist.json` / `.txt` | 🔴 **门禁反证组**（42 PASS / 3 FAIL） |
| `results/app/app158_zip_consistency.py` / `.json` | zip ↔ 目录一致性 |
| `results/app/app158_zip_extract_check.py` / `.json` | 隔离解压 ＋ `--check` |
| `results/app/_app252_commit_safety_scan.py` | **入库前安全扫描**（55 个文件 ＋ 反证组） |
| `results/app/_app252_residual_diag.py` / `_app252_rootcause.py` / `_app252_weakvsstrong.py` / `_app252_divergence.py` / `_app252_fuzzy_shape.py` / `_app252_residual12_probe.py` / `_app252_probe_idx54.py` | 本轮**逐个定位**残留根因的诊断脚本（🔴 只报形状/长度/sha8，**不打印原句**） |
| `status/archive/STATUS_APP_sec237_block_20261129.md` | §237 的 6 行指针行**整块逐字归档**（§9 触顶处置） |

🔴 **不入库**（含会议原句，按 RULES §0）：
`results/app/app158_idxmap.json`（571 条编号表的**原样键**）｜`results/app/app155_desens_ground_truth.json`（既有 GT 表）｜`results/app/app158_removed_bak/`（包内文件备份）｜`results/app/app158_desen_lib.py.bak_pre_app252` 与 `_app252_desen_lib_selftest_v{1,2}.py`（旧版备份）。
🔴 编号表与替换表的**权威副本在仓库外** ⇒ `shared/app158_desen/`（`base_sentences.txt` / `replace_literal.tsv` / `replace_norm.json` / `gt_source_files.txt` / `scope_detail.json` / `table_summary.json`），按 APP-148 §2a 不入库。
