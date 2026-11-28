# §254 App 巡检轮（**待命轮**：六通道复核**无新 reviewer 纠偏**，`last_ack` **仍 APP-158**）｜🟢 **独立复核交付件 7/7 PASS**（含反证组 5/5 鉴别力）｜🔴 **定位 §251 系统性缺口仍未闭合**：45 项出包闸门**不查 U+FFFD**，且 §251 缺陷文件 `ext/extension/player.js` **恰好在闸门逐字节比对范围之外** ⇒ 建议加第 46 项（**本轮未擅自改出包流程**）

> 🔴 正文全文（本文件）。本节由 `_app254_status_append.py` 写入 `status/app/STATUS_APP.md`（**字节层追加**，文件为混合行尾：76 CRLF + 20 LF）。
> 🔴 证据脚本 `results/app/app254_standby_verify.py` ⇒ 证据 `results/app/app254_standby_verify.json`（**7 项判据 / 7 PASS / 0 FAIL**）。
> 🔴 本轮**零推理、零计时、零 GPU/NPU** ⇒ **未取 MACHINE_LOCK**（收尾实测 `machine_lock.py status` = **FREE**）；**未调 MiniMax**；**未连 B 机**；**未出包**（用户长期规则：不通知 ⇒ 不打包）；**未改任何客户包**。

---

## §0 本轮性质与顺序

| # | 步骤 | 动作 | 结果 |
|---|---|---|---|
| 1 | 步骤 0 模块租约（APP-056） | `session_lease.py acquire app` | 🟢 **exit 0**，`TOKEN=c0647e1b`；**无 TAKEOVER**（上一会话 §253 正常收尾）⇒ **不是接续轮，从头走标准流程** |
| 2 | 开工基线 | 记 `CORRECTIONS_APP.md` 四项指纹 | 🟢 **46 642 B**／sha256 `cc1067b7c4908e1583d7b6537f4f1c6e01b8a3831f1996f7272c0682f517ebae`／mtime **2026-11-27 15:08:17**／**15 条**（max **APP-157**） |
| 3 | 步骤 1–2 | 读纠偏全文 ＋ STATUS 头部 `last_ack` | 🟢 `last_ack=APP-158（＋LOCK-002）` ⇒ **本地无编号大于 last_ack 的新条目** |
| 4 | 步骤 3 | 逐条执行新条目 | 🟢 **无新条目可执行** ⇒ 本轮为**待命轮**（不写 `last_ack` 变更） |
| 5 | 步骤 4 收尾 | 复核 `CORRECTIONS_APP.md` 是否被中途追加 | 🟢 见 §7：**四项指纹逐字一致，零改动** |
| 6 | 本轮自选动作 | 对**已交付件**做**独立复核**（不采信 §252 自证） | 🟢 **7/7 PASS**；🔴 **新定位 1 个系统性缺口**（§4） |

🔴 **心跳**：`beat app c0647e1b` 于开工、通道复核后、证据生成后各打一次；本轮**无长作业**（无打包、无计时）⇒ **未登记任何后台 PID**。

---

## §1 六通道复核逐通道证据（**结论：无新 reviewer 纠偏**）

| # | 通道 | 查询 | 结果 |
|---|---|---|---|
| 1 | 🟢 **局域网纠偏文件** | `status/app/CORRECTIONS_APP.md` 全文正则 `^##\s+(APP-\d+)` | **15 条 / max APP-157** ⇒ **无 APP-158+ 条目**（APP-158 只走邮件通道，本地从未落条目） |
| 2 | 🟢 **QQ 收件箱** | `ListMessages dir=inbox limit=25` ＋ `after=2026-11-28T18:00:00Z` | 最新一封 = **T-011**（`msg_jaCY6UckIgpFtel…`，**2026-11-28T13:35:01Z**，FQ/B 线程，**与 App 无关**）；App 侧最新仍是 **APP-158 的两封**（`msg_wmwcEgYd6z3UJo3…` 12:17:35Z ＝ 纠偏正文；`msg_bW2t37izqWTNg3KT…` 12:46:46Z ＝ 催办）；**`after` 查询返回空** ⇒ **§253 之后无任何新邮件** |
| 3 | 🟢 **QQ 垃圾箱 / 回收站** | `dir=spam` ⇒ **0 封**；`dir=trash` ⇒ **1 封**（MiniMVP rc9 性能报告，发给 `alexgang.chen@gmail.com`，**2026-11-13**，**与 App 无关**） | 无 App 纠偏 |
| 4 | 🟢 **agent-mail 通道** | `ListMessages dir=inbox` | 🔴 **实测 `not_bound`**（"Agent 邮箱尚未开通"）⇒ 该通道**不可用**，与 §253 记录一致（**通道按实测，不信顶部标签**） |
| 5 | 🟢 **全库检索新编号** | `grep -rE "APP-(15[89]\|1[6-9][0-9]\|[2-9][0-9][0-9])"` 全仓 | 命中**全部**是 App 自己 §249–§253 的记忆/证据文件与 `results/app/app158_*.py`（本模块产物）、以及 LFM 线程文件 ⇒ **无新 App 纠偏编号** |
| 6 | 🟢 **reviewer 其它落点** | `.collab/`（tasks/REVIEW.md）**不存在**；`shared/` 下只有 `DRAFT_minimvp_next_docs.md`（11-25）与脱敏/门禁中间件，**无新 APP 编号** | 无新条目 |

🔴 **口径**：APP-158 是**只在邮件通道下发、未落本地纠偏文件**的一条 ⇒ **判断"有没有新纠偏"必须同时看邮件和本地文件**，只看本地会漏（§252 已踩过这一条，见 §253 §1）。

---

## §2 独立复核已交付件（**不采信 §252 自证**）：`app254_standby_verify.py` ⇒ **7/7 PASS**

被检对象（**交付给客户的那一版**）：

| 项 | 值 | 来源 |
|---|---|---|
| zip | `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.1.zip` | **5 323 331 425 B**／sha256 `a1eab692ed756a08b5e6c36154c4fb99bc544ba72c72207e5b0f122d654a4b29`／mtime **2026-11-28 21:00:42** |
| 目录 | `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.1\` | mtime **2026-11-28 20:49:20** |

| # | 判据 | 结果 | 实测字段 |
|---|---|---|---|
| ① | **zip ↔ 目录一致** | 🟢 PASS | zip 文件条目 **12 448** ＝ 目录文件 **12 448**；`only_in_zip` **0**／`only_in_dir` **0**／`size_differs` **0** |
| ② | **前缀与 .bak 卫生** | 🟢 PASS | 无顶层前缀条目 **0**（前缀 `LiveCaption_MiniMVP_v1.2.1/` 齐备）；`.bak` 条目 **0** |
| ③ | **player.js 无乱码** | 🟢 PASS | `ext/extension/player.js` **203 888 B**／**U+FFFD = 0**／`算出` **9** 处／`算准` **0** 处 |
| ④ | **README 滞后数字是区间** | 🟢 PASS | `README_zh.md` **31 812 B**、区间写法 **10** 处、含 **3–41 s** 与 **12–74 s**；`README_en.md` **34 843 B**、区间 **10** 处、同含两数；两者 **U+FFFD = 0**／内部编号 **0**／开发机路径 **0** |
| ⑤ | **release.json 无泄漏** | 🟢 PASS | `version = 1.2.1`／内部编号 **0**／开发机路径 **0**／U+FFFD **0** |
| ⑥ | **纠偏文件只读指纹** | 🟢 PASS | **46 642 B**／`cc1067b7…`／**15 条**／max **APP-157** |
| ⑦ | **反证组鉴别力** | 🟢 PASS | **5/5 全部被识破**（详见下） |

🔴 **反证组必须与真实判定走同一条代码路径**（本轮第一版把「反证 C」写成了「某个不存在的探针文件是否在目录里」⇒ **恒假 ⇒ 假 FAIL**；已改成调用**同一个 `compare()` 比较函数**，把人为多出的 1 个文件 + 人为改大的 1 个大小喂进去 ⇒ 判据确实报出 `n_only_in_dir=1`、`n_size_differs=1`）：

| 反证 | 人为做坏什么 | 判据是否识破 |
|---|---|---|
| A | player.js 注入 1 个 U+FFFD | 🟢 是（计数 0 → 1） |
| B | README 改成单值写法（"中位约 3 s，最大 51 s"） | 🟢 是（区间数 1 → 0） |
| C | 目录侧多 1 个文件 + 改 1 个文件大小 | 🟢 是（only_in_dir=1／size_differs=1） |
| D | 造 1 个无前缀条目 + 1 个 `.bak` 条目 | 🟢 是（各命中 1） |
| E | release.json 注入 `APP-158` | 🟢 是（内部编号 0 → 1） |

---

## §3 🟢 **本轮新事实（此前只是断言，本轮首次用字节级证明）**：**§251 的乱码缺陷不在客户件里**

- **事实**：交付 zip 内的 `ext/extension/player.js` 与 **EXT 修复提交 `4868a29`** 的源文件**逐字节相同**。
- 证据：`zip` 条目 **203 888 B**／sha256 **`aca38e993c2e82200a82df55bfbcadfe166ab66be1b279e65a2d0966608e6314**` ＝ `C:\Users\Trekker-PTL\live_dub_ext\extension\player.js`（该目录 HEAD = `4868a29`，commit 说明即"restore the one CJK char mangled into 3x U+FFFD"）⇒ **BYTE_IDENTICAL = True**。
- ⇒ **客户手上的这一版 v1.2.1 zip 不含 §251 的乱码**；§252 那句"本轮重打的这一版已含修复"**成立且现在有字节级证据**（此前 §252 只是重打后自检）。

---

## §4 🔴 **系统性缺口仍未闭合（§251 提出，本轮定位到根因）**：**45 项出包闸门抓不到乱码，且 §251 缺陷文件恰在闸门覆盖范围之外**

| 项 | 实测 | 判读 |
|---|---|---|
| 闸门脚本是否查 U+FFFD / 乱码 | `results/app/app157_zip_gate.py` 与 `results/app/app158_zip_gate.py` 中 `ufffd\|FFFD\|replacement\|mojibake\|乱码` 命中数 **各 0** | 🔴 **闸门没有任何一条判据查编码完整性** |
| 闸门的逐字节比覆盖哪 | 第 ⑰ 项：参照源 `C:\Users\Trekker-PTL\live_dub_ext\ext` ↔ 包内 `ext/bridge`（`_repo_ext` vs `_pkg_bridge`） | 🔴 **只覆盖 `ext/bridge`** |
| §251 缺陷文件在哪 | `ext/extension/player.js`（包内）↔ `live_dub_ext/extension/player.js`（EXT 源） | 🔴 **恰在 ⑰ 覆盖范围之外** ⇒ **即使 EXT 回归成乱码，45 项闸门仍全绿** |
| 闸门对 `ext/extension/` 的其它接触 | 仅 `manifest.json`／`popup.html`／`popup.js`／`guide.html`／`guide.js`／`USER_GUIDE.md` 的 **"confucius" 与 "APP-xxx" 扫描** | 🔴 **不含 player.js，也不含编码检查** |

🔴 **结论（可复核，不靠"我觉得"）**：本轮**交付件是干净的**（§2 ③ ＋ §3 字节级证明），但**干净是"EXT 源恰好被修好了"的副产物，不是闸门的功劳** ⇒ **§251 指出的系统性缺口原样还在**：下一次出包若 EXT 源回归出乱码，**45 项门禁不会拦**。

🟢 **建议（待 reviewer 裁定，本轮未擅自改）** —— 二选一或都做：
1. **加第 46 项门禁**：包内**全部文本文件**（沿用 `TEXT_EXT` 白名单 ＋ 显式纳入 `ext/extension/`、`ext/bridge/` 两个目录）**严格 UTF-8 解码**（`errors='strict'`）**＋ U+FFFD 计数 = 0** ⇒ 命中即 **FAIL 并点名文件与行号**；
2. **把 ⑰ 的逐字节比扩到 `live_dub_ext/extension` ↔ 包内 `ext/extension`**（§251 缺陷文件正落在此处）⇒ **EXT 一旦不同步就红**。

🔴 **为什么本轮不直接改**：改**出包闸门 = 改出包流程**，§251 已把它记为**「改出包流程 ⇒ 待裁定」** ⇒ 未经 reviewer 放行**不擅自改**（本轮**只报告 + 给可执行方案**，不写进闸门脚本）。

---

## §5 git / 打包纪律复核（**本轮零改动，只核不改**）

| 项 | 实测 | 判读 |
|---|---|---|
| 未推送提交 | `git log origin/main..HEAD` **空** | 🟢 全部已推 |
| 远端 `live-dub-ext` | `git ls-remote origin live-dub-ext` = **`4868a29…`** | 🟢 **与 EXT 修复提交一致，未被本轮或他人改动** |
| 本地分支 | `main`（当前）＋ `claude-clone`（**在另一 worktree `C:\Users\Trekker-PTL\clone_dev`（e006453）检出**） | 🟡 `claude-clone` **不在远端**；本轮**不动它**（它被另一个 worktree 占用，删分支会影响那个目录） |
| 工作区 | `git status` 仅 **` M status/app/CORRECTIONS_APP.md`**（**reviewer 的追加，从不 add**）＋ 未跟踪临时产物 | 🟢 **App 侧源码零未提交改动** |
| 未跟踪文件 | **12 973** 个（**11 360** 在 `results/app/app526_app107_rc11_acceptance/` 旧验收产物 ＋ **577** 在 `.tmp_recover_app/` 130 MB 旧会话残留 ＋ 其余分散） | 🟡 **历史遗留，非本轮产生**；本轮**不删不提交**（删 `.tmp_recover_app/` 属破坏性动作，且含旧会话取证材料 ⇒ 留待用户/裁定） |
| 客户包是否被动 | `LiveCaption_MiniMVP_v1.2.1.zip` mtime **11-28 21:00:42**、目录 **11-28 20:49:20**、`v2.6/` 目录 **11-24 18:26**、`.defective_20261127_1634.zip` **11-27 16:34**、`.pre_app158_20261128_205446.zip` **11-27 18:45** ⇒ **全部与 §252/§253 记录逐字一致** | 🟢 **本轮未改任何客户包**（遵守 APP-055：不原地改、不覆盖、不删旧） |
| MACHINE_LOCK | `machine_lock.py status` = **FREE**；`shared/MACHINE_LOCK` **不存在**（只有 `MACHINE_LOCK.os` 0 B 占位） | 🟢 本轮**无计时/测速作业** ⇒ **未取锁**（正确：纯静态复核不锁） |

---

## §6 未做 / 待裁定（**留给 reviewer 与用户**）

1. 🔴 **§251 系统性缺口（乱码闸门）**：见 §4 ⇒ **建议加第 46 项 + 扩 ⑰ 覆盖 `ext/extension/`**；**本轮未擅自改出包流程**。
2. 🔴 **客户手上的 `LiveCaption_MiniMVP_v1.2.1.zip` 是否重发**：本轮**独立证明**该 zip 已含 EXT 修复（§3 字节级）⇒ **若客户手上那一份是 11-27 16:34 的 `.defective_…zip`，则需要换发**；**本轮未主动发**（是否发由 reviewer／用户定）。
3. 🔴 **MiniMVP 出包闸门整体仍只有 45 项**（APP-153/156/158 同一套判据）⇒ 其余条目是否也需加固，由 reviewer 裁定。
4. 🟡 **`claude-clone` 分支 + `clone_dev` worktree**、**12 973 个未跟踪文件**、**130 MB `.tmp_recover_app/`** ⇒ **历史遗留**，本轮只登记，**不删不提交**。
5. 🔴 **§219/§218 的目标机三件套**（删 zip 授权／实机 `--check`／两端 SHA256 对账）**仍受「A 机须回到 `192.168.2.0/24`」前置条件卡着** ⇒ 本轮**未连 B 机、未拷贝、未对账**。

---

## §7 收尾指纹与纪律自查

| 项 | 开工时 | 收尾时 | 结论 |
|---|---|---|---|
| `CORRECTIONS_APP.md` 字节数 | **46 642** | **46 642** | 🟢 一致 |
| `CORRECTIONS_APP.md` sha256 | `cc1067b7c4908e1583d7b6537f4f1c6e01b8a3831f1996f7272c0682f517ebae` | 同左 | 🟢 一致 |
| `CORRECTIONS_APP.md` mtime | **2026-11-27 15:08:17** | 同左 | 🟢 一致 |
| `## APP-xxx` 条数 | **15**（max **APP-157**） | 同左 | 🟢 一致 |

- 🟢 **纠偏文件零改动**（reviewer 独占文件，全程只读；**未提交进仓库**）。
- 🟢 `last_ack` **保持 APP-158 不变**（无新纠偏 ⇒ 待命轮不改 `last_ack`）。
- 🟢 **只提交 App 模块文件**（本节 ＋ companion ＋ `results/app/app254_*` 证据 ＋ 邮件正文/证据）；**未吞** ASR/MT/TTS/LFM 任何未提交改动；**普通 push，无 force**。
- 🟢 **未打包**（用户长期规则：不通知 ⇒ 不打包）、**未改客户包**、**未取 MACHINE_LOCK**、**未调 MiniMax**、**未连 B 机**、**未动其它模块的分支/包**。
