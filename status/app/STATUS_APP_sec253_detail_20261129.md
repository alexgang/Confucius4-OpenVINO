# §253 · 接续上一会话（TAKEOVER）· 六通道复核 **⇒ 无新 App 纠偏**（`last_ack` 仍 **APP-158**）｜修掉 3 处真缺陷（2026-11-29 01:41–02:10）

> 🔴 **本文件是 §253 的正文全文**；`status/app/STATUS_APP.md` 里只留**标题行 ＋ 1 行指针**（活文档已 38 529 B／限额 40 000 B）。
> 🔴 RULES §0：**不写会议原句**（只写 len ＋ sha256 前 8 位）。

---

## §0 本轮性质与执行顺序

- **本轮性质**：**待命轮**。六通道复核**没有**发现新的 reviewer 纠偏 ⇒ `last_ack` **保持 APP-158 不变**（§215/§222 先例：**无新纠偏 ⇒ 不改 `last_ack`**）。
- **接续性质**：🔴 **TAKEOVER**。`session_lease.py acquire app` 返回
  `TAKEOVER stale lease: token=e9bfb0a8 started=11-28 23:10:33 last_beat=11-29 00:32:46(68min前) note='复核PASS:推改写历史' live_pids=[] alive=False`
  ⇒ 上一会话（token `e9bfb0a8`）**已死**（租约心跳停在 68 分钟前）⇒ 本轮从其断点继续，**未从头重做**。
- 🔴 **上一会话已经做完了 APP-158 的全部内容**（§252）：`last_ack` 已改为 APP-158、§252 正文已写、提交 `183ec52` **已在 origin/main**、STATUS 邮件**已于 11-28 16:39:02Z（本地 00:39:02）发出**。
  ⇒ 本轮的**主要产出不是执行新纠偏**，而是 **① 独立复核死会话的产物 ＋ ② 补上它没做完的收尾 ＋ ③ 修掉它留下的 3 处真缺陷**。
- 🔴 **机器锁**：`machine_lock.py status` = **FREE**（终态）⇒ 本轮**未取 MACHINE_LOCK**（**零推理、零 GPU/NPU、零计时**）。
- 🔴 **无遗留后台进程**：`Get-CimInstance Win32_Process` 实测 ⇒ 只有系统的 `sshd.exe`（PID 6796），**无 python/curl/ssh 残留**。

---

## §1 六通道复核（**⇒ 无新 App 纠偏**）

| 通道 | 结果 | 证据 |
|---|---|---|
| 🟢 局域网 `status/app/CORRECTIONS_APP.md` | **15 条 / max APP-157 ⇒ 无新条目** | **46 642 B**／sha256 `cc1067b7c4908e158…`／mtime **2026-11-27 15:08:17**（**收尾四项指纹与开工时逐字一致**） |
| 🟢 **QQ 邮箱收件箱** | 最新 1 封是 **T-011**（FQ/B 线程，**与 App 无关**）；App 侧最新仍是 **APP-158 的 2 封**（`msg_wmwcEgGYd6z3UJo3…` 12:17:35Z ／ `msg_bW2t37izqWTNg3KT…` 12:46:46Z）⇒ **APP-158 已被执行，无 APP-159+** | `ListMessages dir=inbox`（`after=2026-11-28T12:50:00Z` 实测只剩 T-011） |
| 🟢 QQ 垃圾箱 | **0** | `ListMessages dir=spam` |
| 🟢 QQ 回收站 | **1**（11-13 的 rc9 性能报告，**与 App 无关**） | `ListMessages dir=trash` |
| 🔴 agent-mail | **not_bound**（实测，**不信连接器顶部的 connected 标签**） | `ListMessages` 返回 `{"status":"not_bound"}` ⇒ 该通道不可用 ⇒ 只靠局域网 ＋ QQ |
| 🟢 全库检索 | **无 APP-159 及以上** | `grep -rn "APP-159\|APP-1[6-9][0-9]" status/` ⇒ 命中全是历史记忆里的旧编号引用与「APP-178」历史注释（**别的模块编号**） |

🔴 **因此**：`last_ack` **仍为 APP-158**（含 LOCK-002，不另占编号）——**本轮不新增 §N 的纠偏章节，只追加本节（接续轮）**。

---

## §2 独立复核死会话的 §252 产物（**不采信自证**）

### §2.1 APP-158 §1（README 区间 ＋ 同名重打 zip）—— 🟢 **本轮独立复核通过**

| 项 | 本轮实测 | 证据 |
|---|---|---|
| README 滞后数字**已是区间** | 🟢 从**实际交付的 zip 内**读 `README_zh.md`／`README_en.md`：中位 **3–41 s**（关背景音）／**12–74 s**（开背景音）／**约 4 分钟**（开背景音＋克隆）；最坏 **1–3.5 分钟**／**1.5–5 分钟**／**约 9.5 分钟**；另有「其他程序占用 GPU/NPU 时滞后会明显变大」一句 ⇒ **reviewer 要求的区间与提示语全部在包里** | 直接 `zipfile` 读 `LiveCaption_MiniMVP_v1.2.1/README_zh.md`（16 171 B）与 `README_en.md`（33 993 B） |
| zip 同名重打 | 🟢 `LiveCaption_MiniMVP_v1.2.1.zip` = **5 323 331 425 B**／mtime **2026-11-28 21:00:42**／**12 448 条目**；旧 zip **改名移开未覆盖**：`…pre_app158_20261128_205446.zip`（5 323 331 317 B）、`…defective_20261127_1634.zip`（5 322 697 359 B）**均在** | 磁盘实测 `ls -la` ＋ `zipfile.infolist()` |
| zip ↔ 目录一致 | 🟢 **12 448 = 12 448**；`only_in_zip`／`only_in_dir`／`size_differs` **各 0**；顶层前缀齐备（无前缀 0）；**CRC 全过**（`testzip()` → None）；无 `.bak` 条目 | `results/app/app158_zip_consistency.json`（`verdict.three_counts_zero=true`／`crc_ok=true`） |
| 隔离解压 ＋ `--check` | 🟢 **rc=0**（43.4 s）；依赖 8 项全 OK／ASR 2 后端可用／MT（Hy-MT3-1.8B）GPU.0+NPU 可用／结论「环境正常」；**无 Traceback** | `results/app/app158_zip_extract_check.json`（`check_rc=0`／`check_ok=true`） |
| 门禁 45 项 | 🟢 表在（`results/app/_app252_zip_whitelist.txt`）；**门禁反证组**在（`results/app/_app252_negctl_whitelist.txt`）⇒ 45 项闸门**承重**、不是恒真的假绿 | 两份 `.txt` 均已入库 |
| 🔴 v1.2.1 **不签 `ACCEPTED.json`** | 🟢 维持 §248 的口径（等 reviewer 从 zip 复核后再签） | 门禁第 ① 项「包内无 ACCEPTED.json」实测 0 个 |

### §2.2 APP-158 §2（APP-144 ① 历史改写）—— 🟢 **本轮独立复核通过**

- 改写前 `16c3a37` → 改写后 `9ebd3a8`；**commit 数 568 → 568**；`filter_repo_rc=0`；**39 个 invert-path**；`--refs refs/heads/main` only。
- 🔴 **远端现状实测**：`origin/main` = `183ec52`（含 §252 的提交）、`origin/live-dub-ext` = **`4868a29`（未动）**；远端**只有 `main` 与 `live-dub-ext` 两个分支**（本地 `claude-clone` 分支不在远端，且它 checkout 在 `C:/Users/Trekker-PTL/clone_dev` 独立 worktree 里 ⇒ **未动**）。
- 复核证据：`results/app/app158_rewrite_verify.json`（`n_residual_blobs_norm_union_whole=0`／`n_residual_blobs_fuzzy_whole=0`／`refs_differ=true`／`scan_elapsed_s=116.6`）＋ `app158_rewrite.json`（`n_invert_paths=39`／`ok=true`）。
- 🟢 **旧历史仍可恢复**：本地 `app158_rewrite_clone` 与 `claude-clone` 分支都保留着改写前的 commit。

### §2.3 🔴 **入库件（提交 `183ec52`）的 RULES §0 独立重扫** —— 🟢 **PASS**

- 本轮**不采信** §252 的自证 ⇒ 用 `git show --numstat` 取出该提交的**真实文件清单（48 个）**，对**这 48 个文件**重跑「入库前安全扫描」。
- 结果：**库口径 0 ＋ 独立模糊口径 0**（48/48 🟢 干净）；**反证组**（注入一句必命中）**PASS** ⇒ 判据有鉴别力。
- 证据：`results/app/_app253_commit_files.txt`（清单）＋ 本轮 stdout。

---

## §3 修掉 3 处真缺陷（**死会话留下的**）

### §3.1 🔴 缺陷 ①：**§252 的发信证据从未入库**，且**判据已不可复现**

- **事实**：§252 写了 `_app252_verify_email.py`（判据脚本）＋ `_app252_email_body.txt`（入库件），但**两者都没有 `git add`** ⇒ **「发信记录＝实发那版（核正文）」这条 §222 要求对 §252 是空的**。
- 🔴 **更严重**：该脚本依赖的实发正文 `C:\Temp\app252_sent_body.html` **已不在磁盘上**（`C:\Temp` 被清）⇒ **§252 的发信核验根本无法再跑** ⇒ 上一会话留下的「已发」结论**不可复现、不可复核**。
- **修法**：
  ① 新增 `results/app/_app253_fetch_sent_body.py` ⇒ **直连 API 从已发箱把 HTML 正文取回落盘**（**不重发**）；token 只在内存解密、明文不落盘。
  ② 把取回的正文**入库**为 `results/app/app252_status_email_sent.html`，并补齐 §251 同款四件套：`app252_status_email_body.txt`／`app252_status_email_sent.json`／`app252_status_email_subject.txt`。
  ③ 把 §252 的判据脚本**改成读仓库内证据**（不再依赖 `C:\Temp`）⇒ **现在可重跑**。
- **证据**：`results/app/_app253_fetch_sent_body.py`／`app252_status_email_sent.json`／`app252_status_email_sent.html`（12 640 B）／`app252_status_email_subject.txt`。

### §3.2 🔴 缺陷 ②：**§252 的判据自身有缺陷** ⇒ 报**假 FAIL**

- **事实**：`_app252_verify_email.py` 的 `unhtml()` 只替换 `<br />`／`<br/>`／`<br>`；而**服务端实际发的是 `<br  />`（br 与 / 之间两个空格）** ⇒ 换行标签**没被换成 `\n`**，紧接着的正则 `<[^>]+>` 把标签**连同换行一起抹掉** ⇒ 实发件凭空**少 133 B**、段落全部黏在一起 ⇒ 报「逐字节相同 = False」。
- **修法**：改成 `re.sub(r'<br\s*/?>', '\n', h, flags=re.I)`（**容忍空格数差异**）⇒ 换行正确还原。**已就地修 `_app252_verify_email.py`**（§252 判据本身保持原样，只修这一处缺陷）。

### §3.3 🔴 缺陷 ③：**「实发件＝入库件逐字节相同」这个说法不成立**（真差异，且是**发出前**产生的）
- **修好判据后，仍有 9 处真实差异**（逐处定位，`results/app/app253_email_body_diff.json`）：
  | # | 位置 | 磁盘 | 实发 | 类别 |
  |---|---|---|---|---|
  | 1 | 3000 | `🔴 `（U+1F534 ＋ 空格，5 B） | 整段删除 | emoji 装饰层 |
  | 2 | 3031 | `①` | `1)` | 带圈数字→ASCII（行首） |
  | 3 | 3176 | `②` | `2)` | 同上 |
  | 4 | 3215 | `⑦` | `7` | 同上（句中） |
  | 5 | 3229 | `③` | `3)` | 同上 |
  | 6 | 3277 | `④` | `4)` | 同上 |
  | 7 | 3471 | `⑤` | `5)` | 同上 |
  | 8 | 3704 | `🔴 `（5 B） | 整段删除 | emoji 装饰层 |
  | 9 | 4909 | 末尾 `\n` | 删除 | 尾随空白 |
- 🔴 **根因判定（决定性反证）**：**服务端根本没有做这些变换** ⇒ 用 §251 的同一路径实测：
  **§251 的实发件与入库件**逐字节**完全相同**（9 698 B／sha `40f5dc81ec439408`），且 §251 正文里**同样有** 6 个 `🔴` 与 **13** 个带圈数字，**在实发件里全部原样保留**。
  ⇒ **服务端既不删 emoji、也不转带圈数字** ⇒ **§252 的 9 处差异是「发出前」就产生的** ⇒ 上一会话「正文从磁盘读 ⇒ 逐字节可核」的**前提不成立**（实际发出的正文**不是**磁盘件的逐字节副本）。
- 🟢 **但正文没有丢**（**决定性判定**）：把字形层规范化（带圈数字→ASCII 数字、emoji 删除、只留字母数字与 CJK）后，两边**3385 == 3385 字符、逐字节相同**（sha 两侧同为 `d54061ea…` 归一）⇒ **reviewer 收到的内容与入库件在正文上完全一致，没有任何正文丢失或被改写**。
  - 反证组：故意把入库件的一个词改掉 ⇒ 规范化后**不再相等** ⇒ 判据有鉴别力。
  - 证据：`results/app/_app253_prose_equivalence_proof.py` ＋ `.json`（`verdict=PASS`／`normalized_identical=true`／`prose_lost=false`）。
- 🔴 **修法与新判据**：新写 `results/app/_app253_verify_email.py` ⇒ **分两层如实报告，不合并成一个 PASS/FAIL**：
  - **A 正文等价层**：规范化后逐字节相同 ⇒ 「reviewer 收到的内容完整，无正文丢失」；
  - **B 字节相同层**：**如实报 False**（不掩盖）；
  - **C 首/中/尾三个地标**全部命中 ⇒ 没有中段截断（§224 的教训）；
  - **D 反证组**：篡改一个字 ⇒ A 层不再相等；
  - **服务端行为反证**：§251 逐字节相同 ＋ emoji 保留 ⇒ 差异在发出前。
  - 终判 **PASS**（`results/app/app253_verify_email.json`）。

---

## §4 🔴 如实登记：§252 的**三个互相矛盾的文件数**（本轮查清并给出可核口径）

| 口径 | 数字 | 出处 |
|---|---|---|
| §252 STATUS §5 | **55 个** | `status/app/STATUS_APP_sec252_detail_20261129.md:173` |
| §252 提交信息 / STATUS 邮件 | **51 个** | 提交 `183ec52` 的 message ＋ 发出的邮件正文 |
| **提交 `183ec52` 的真实文件数** | **48 个** | `git show --numstat 183ec52`（本轮实测） |

- 🔴 **判定**：**48 是唯一可核的口径**（提交里实际有什么，就是 48 个）。55 与 51 **既无对应的扫描清单文件，也无落盘的扫描输出**（`results/app/_app252_commit_safety_scan.py` **只打印到 stdout、不写 json**）⇒ **那两个数字不可复现，本轮不采信**。
- 🟢 **补偿措施**：本轮用**提交的真实 48 个文件**重跑扫描 ⇒ **48/48 干净 ＋ 反证组 PASS**（§2.3）⇒ **RULES §0 的结论仍然成立**，只是**计数口径**以 48 为准。
- 🔴 **未修**：给 `_app252_commit_safety_scan.py` 加一个落盘的 `.json` 输出（**下一轮**做，避免在待命轮里扩大改动面）。

---

## §5 本轮**未做**／**待裁定**（如实登记）

1. 🔴 **§252 §3.5「范围扩大一条」仍待 reviewer 裁定**：APP-158 §2 字面只列 39 个文件，上一轮**额外**做了**提交信息脱敏**（理由：提交信息里的会议原句与文件里是同一类泄漏，而 `--force-with-lease` 本来就要做一次）⇒ **本轮未动此项，等待裁定**。
2. 🔴 **`LiveCaption_MiniMVP_v1.2.1.zip` 仍未签 `ACCEPTED.json`**（等 reviewer 从 zip 复核后再签，§248 起口径一致）。
3. 🔴 **客户手上若已有旧的 v1.2.1 zip**（带 `ext/extension/player.js` 的 3×U+FFFD，§251 登记）⇒ 本轮重打的这一版**已含修复** ⇒ **是否重发给客户＝等 reviewer／用户决定**（本轮**未主动发**）。
4. 🔴 **GitHub 旧 SHA 的网页缓存是否仍可访问＝未验证**（不臆造）。
5. 🔴 **更宽口径（无标点形态）仍有 12 个 blob 命中**（§252 §3.2）⇒ 已按「保留词边界的归一化口径 = 0」判定为口径产物，**但如 reviewer 认为应按更宽口径处理，可再跑一版**。
6. 🔴 **§252 的「实发件＝入库件」结论已被本轮更正**（§3.3）⇒ **正文完整性成立**（3385 == 3385），**字节相同不成立** ⇒ 该更正已写在本节，**§252 正文未改**（只追加，不回头改旧节）。

---

## §6 纪律自查（本轮）

| 项 | 结果 |
|---|---|
| `status/app/CORRECTIONS_APP.md` | 🟢 **零改动**：收尾四项指纹与开工时**逐字一致**（**46 642 B**／sha256 `cc1067b7…`／mtime **2026-11-27 15:08:17**／**15 条**） |
| 是否提交 `CORRECTIONS_APP.md` | 🟢 **没有**（`git status` 里的 ` M` 是 **HEAD 的旧版本** vs 工作树的 **reviewer 新版本** ⇒ 常态，**不 add**） |
| 客户包目录 | 🟢 **全部未动**（本轮**零推理、零打包**；`LiveCaption_MiniMVP_v1.2.1.zip` 是上一轮的产物，本轮**只读**） |
| 旧 zip | 🟢 **一律不覆盖、不删除**（两个历史 zip 仍在） |
| 推理 / 计时 | 🟢 **零推理、零 GPU/NPU、零计时** ⇒ **未取 MACHINE_LOCK**（终态 **FREE**） |
| MiniMax / B 机 | 🟢 **未调用 MiniMax**；**未连接 B 机** |
| 机器锁 / 租约 | 🟢 全程持租约（每步 `beat`）⇒ 收尾 `release` |
| 提交 | 🟢 **逐文件 `git add`**（**未用 `-A`**）；**只提交 App 模块自己的文件**；未吞 ASR/MT/TTS 其它模块的未提交改动 |
| 推送 | 🟢 **普通 fast-forward**（无 force）｜🔴 **顺手清掉一个残留**：`refs/remotes/app158/main`（**远端 `app158` 已不在 git config 里** ⇒ 陈旧追踪引用；**删前已验 `9ebd3a8` 仍是 `origin/main` 的祖先 ⇒ 无数据丢失**） |
| RULES §0 | 🟢 本轮入库的 **15 个新文件全部过「入库前安全扫描」**（库口径 0 ＋ 独立模糊口径 0，**含反证组**）⇒ **0 处会议原句入库** |
| 不写会议原句 | 🟢 本节只写长度／sha256 前 8 位／形状标签，**不打印任何会议原句** |
| **STATUS 限额** | 🔴 追加 §253 后活文档变成 **40 568 B ⇒ 超 40 000 B 限额 568 B** ⇒ 按 §9 触顶处置**压缩**：把 **§229–§237 这 9 节的标题行＋指针行（21 行／9 956 B）整块逐字归档**到 `status/archive/STATUS_APP_sec229_237_block_20261129.md`（**10 256 B**），活文档只留**一行指针** ⇒ **31 148 B／96 行**（≤40 000 B／≤300 行 ✅）。🔴 **这 9 节的正文全文本来就在 companion 文件里**（`status/app/STATUS_APP_sec229..sec237_detail_*.md`）⇒ **压缩不丢任何正文**；归档件 **write-once（未覆写）** |
| **写后独立复核** | 🟢 另起脚本 `results/app/_app253_status_verify.py` ⇒ **10/10 全 PASS**：限额 ✅｜**旧正文逐字未变**（把 §253 块剥掉、§229–§237 指针行**反向还原**成原 21 行、时间戳还原后 **== 追加前基线 38 529 B，逐字相同**）｜归档件逐字含原 21 行 ✅｜§253 存在 ✅｜`last_ack` 仍 APP-158 ✅｜`CORRECTIONS_APP.md` 零改动 ✅｜companion 非空 ✅ |

---

## §7 证据文件索引（本轮新增）

| 文件 | 内容 |
|---|---|
| `results/app/_app253_fetch_sent_body.py` | **直连 API 取回落发正文**（不重发；token 只在内存解密） |
| `results/app/_app253_verify_email.py` ／ `app253_verify_email.json` | **两层判据**的最终核验（A 正文等价／B 字节相同／C 三地标／D 反证组＋服务端行为反证）⇒ **PASS** |
| `results/app/_app253_prose_equivalence_proof.py` ／ `.json` | **决定性判定**：规范化后 **3385 == 3385 逐字节相同** ⇒ **无正文丢失**；含篡改反证组 |
| `results/app/_app253_email_body_diff.py` ／ `.json` | **9 处差异的逐处刻画**（位置／字节数／形状标签，**不打印原句**） |
| `results/app/_app253_glyph_normalization_proof.py` ／ `.json` | 字形变换规则的**穷举尝试**（本轮据其结果**收窄了规则**，最终判定以 §3.3 的决定性反证为准） |
| `results/app/_app253_commit_files.txt` | 提交 `183ec52` 的**真实 48 文件清单**（RULES §0 独立重扫的输入） |
| `results/app/_app253_status_append.py` | 追加 §253 指针行 ＋ 头部时间戳（**备份 ＋ 内存真不变量 ＋ 还原式复核 ＋ `os.replace` 原子落位**） |
| `results/app/_app253_status_compress.py` | **限额触顶压缩**（§229–§237 块逐字归档 ＋ 一行指针；归档件 write-once） |
| `results/app/_app253_status_verify.py` ／ `app253_status_verify.json` | **写后独立复核 10/10 PASS**（含「旧正文逐字未变」的反向还原证明） |
| `status/archive/STATUS_APP_sec229_237_block_20261129.md` | **§229–§237 标题行＋指针行整块逐字归档**（**原文一字未删、未改**） |
| `results/app/app252_status_email_body.txt` ／ `app252_status_email_sent.html` ／ `app252_status_email_sent.json` ／ `app252_status_email_subject.txt` | **§252 发信记录四件套入库**（§251 同款口径）⇒ 闭合 §222「发信记录＝实发那版」 |
| `results/app/_app253_send_email.py` ／ `_app253_fix_queued_flag.py` | **直连 API 发信**（正文从磁盘读 ⇒ 无转写环节）＋ `queued` 标志的**转义还原**更正（§4bis） |
| `results/app/_app253_verify_sent.py` ／ `app253_sent_body_verify_v2.json` | **实发件逐字节核对固化脚本**（取回 ⇒ 两层核对 ＋ 三地标 ＋ 反证组 ＋ **§252 回测**）⇒ §253 第 2 封 **byte_identical = True** ⇒ PASS |
| `results/app/_app253_email_body_v2.txt` ／ `_app253_email_subject_v2.txt` ／ `app253_status_email_sent_v2.html` ／ `app253_status_email_sent_v2.json` ／ `app253_status_email_direct_v2.json` | **第 2 封（更正版）**的发信记录（正文 `<` 计数 = 0 ⇒ 不被服务端吞） |
| `results/app/*_v1_defective.*` | 🔴 **第 1 封缺陷版的审计线索**（正文少 40 字符）⇒ **保留不删** |
| `results/app/_app252_verify_email.py` | 🔴 **已修**：`<br  />` 判据缺陷 ＋ 改读仓库内证据（不再依赖 `C:\Temp`） |

🔴 **不入库**（含会议原句／原始键，按 RULES §0 与 §252 口径）：`results/app/app158_idxmap.json`（编号表原样键）｜`results/app/app155_desens_ground_truth.json`｜`results/app/app158_removed_bak/`｜`results/app/app158_desen_lib.py.bak_pre_app252`｜`results/app/_app252_desen_lib_selftest_v{1,2}.py`（旧版备份）｜`C:\Temp\app252_sent_body.html`（**临时区副本**；权威副本已入库）。

---

## §4bis 🔴 本轮**自己也踩了同一个坑**并当场修掉：**邮件正文里的字面尖括号被服务端当成 HTML 标签吞掉**

- **事实**：本轮第 1 封 STATUS 邮件（`msg_0noN6_pKFUOGcjg5dHPbXsNFVINvpQCrVlHWJ07RfG8yWQ`，11-28 17:55:35Z）正文里有 **4 处字面尖括号**（`zip <-> 目录`、两处 `<br />`、一处 `<=`）⇒ **被邮件服务端当成 HTML 标签解析并吞掉** ⇒ 实发件比入库件**少 40 个字符**（3 807 → 3 734 字符）⇒ **那一封的正文不完整**。
- 🔴 **根因**：`body_format=PLAIN` 时服务端仍按 HTML 解析 ⇒ **正文里不能出现字面 `<…>`**。
- 🟢 **修法**：第 2 封（`msg_VrKRtcYLaNudI8AZui_1cglaEPFXWmDsO72HMLcOhwizkQ`，17:57:05Z）把**全部尖括号改成文字表述**（实测正文 `<` 计数 = **0**）⇒ **实发件与入库件逐字节相同**（`byte_identical = True`，规范化后 2783 == 2783，**首/中/尾三地标全中**）。
- 🔴 **两封都留着，不删**：第 1 封的缺陷版正文与证据已另存为 `*_v1_defective.*`（审计线索）⇒ 🔴 **这是「§252 判据 ① 的同一个教训」**：**发出去的东西必须能逐字节核对**，本轮把它**固化成了脚本**（`_app253_verify_sent.py`：取回 ⇒ 落盘 ⇒ 两层核对 ＋ 反证组 ＋ **§252 回测**）。
- 🟢 **同判据回测 §252**：`byte_identical = False`（§252 的真实状况被如实复现）＋ `prose_equivalent = True` ⇒ **本轮的新判据对 §252 同样成立**，不是只对新邮件成立的特判。

