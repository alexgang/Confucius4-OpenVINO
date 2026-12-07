# STATUS_APP §305 · APP-175 收尾轮（2026-12-07 15:00–15:1x）

> 正文 companion（活文档 §305 只留指针行）。上一节 §304 正文见 `status/app/STATUS_APP.md`。

## §0 本轮性质、租约与纠偏来源

- **本轮是「接续死会话的收尾轮」**：`session_lease.py acquire app` → exit 0，token **`8c79a025`**，
  打印 **TAKEOVER**（上会话 token `5250cb0d`，13:00:34 起、最后心跳 13:58:43，
  note =「APP-175 sec1/sec2/sec4 done; sec3 final scan running」，`live_pids=[] alive=False`）
  ⇒ **上一会话已死** ⇒ 按要求**从断点继续**，未从头重做。
- **上会话的死因与遗留状态**（本轮实测复核）：
  - ✅ §1／§2／§4 的**产物与证据文件全部已落盘**（`status/app/app175_*.json` 共 8 个）；
  - ✅ STATUS **§304 已写完**（14:06 落盘，含头部 `last_ack` APP-174 → **APP-175**）；
  - 🔴 **但 §2 的守卫改动与 §4.4 的源模板改动都还没提交**（工作树 ` M`），
    **`results/app/app175_g128_hook_tests.py` 也还没入库**；
  - 🔴 **§304 的 STATUS 邮件没发**（QQ 已发箱最新 App 邮件仍是 **APP-174** 12-07 12:49Z）；
  - 🔴 **§3 的最终扫描脚本**（`_app175_sec3d_cred_final.py`）在死亡瞬间正在跑
    ⇒ 产物**可能是半写状态** ⇒ 本轮**重跑复核**（见 §2）。
- **纠偏通道（六通道全查）**：
  - 局域网 `status/app/CORRECTIONS_APP.md` = **106 543 B**／SHA256
    `b94882d8c092782ed72e75922a12fad8b5f5e401d926d6b37a743000a83c1db5`／
    mtime **2026-12-07 13:19:04**／**31 条**／max **APP-175**；
  - QQ 邮箱**收件箱全量列举**（最新 20 封）⇒ **无** App 纠偏邮件
    （最新一封 App 主题是 **APP-159**，11-28 22:47Z；其余为 `[NAS]`/`[FQ]`/`[COMP]`）；
  - QQ 检索 `APP-175` **0 命中**、`APP-176` **0 命中**；
  - ⇒ **本轮无编号 > APP-175 的新纠偏** ⇒ **APP-175 本身即当前待完成项**。
- **`last_ack` 本轮不变，仍是 APP-175**：APP-175 的**正文**由上会话写完，
  本轮做的是**收尾闭环**（复核 + 补两个真实缺口 + 提交 + 发信），
  **不新建编号、不重复执行**。

## §1 §2 pre-push 收紧（G-128）—— **复核通过；本轮补了两个真实缺口**

### 1.1 守卫改动本体（复核通过）

`results/app/app163_commit_guard.py::push_entries_by_ref()`：

- 删掉 APP-173 §2 a 的 **`--not --remotes` 降级兜底**；
- `remote_sha` **非全 0** 且本地不存在 ⇒ **直接 `raise PushRangeError`**
  ⇒ 调用方 **rc=2 阻断**（不再「降级扫 0 个提交 ⇒ PASS」）；
- 提示语改为「请先对该 remote 执行 `git fetch` 后重试；不要用 force push 绕过」；
- `remote_sha` **全 0**（新分支）**仍走** `--not --remotes` ⇒ 那是正确口径，不是未知 remote。

### 1.2 🔴 缺口 A（本轮修）：反证脚本的测试文件路径过期 ⇒ **反证脚本直接崩**

- 上会话把长期回归测试从 `live_caption/_app175_sec2_hook_tests.py`
  挪到 `results/app/app175_g128_hook_tests.py`（为了能进白名单入库），
  **但反证脚本 `_app175_sec2_counter_evidence.py` 的 `TESTS` 常量没跟着改**。
- 本轮**实测**：`python live_caption/_app175_sec2_counter_evidence.py`
  ⇒ `FileNotFoundError: ... '_app175_sec2_hook_tests.py'` ⇒
  **反证脚本自死亡 ⇒ §2 的「反证 3/3 有鉴别力」在死会话声称的时点并不可复现**。
- ✅ **已修**：把 `TESTS` 指向 `results/app/app175_g128_hook_tests.py`
  （`live_caption/_app175_sec2_counter_evidence.py`）。
- 🟢 **修后重跑，反证 3/3 全部通过**（真实文件零改动，隔离 `--shared` 克隆沙盒）：
  - **CE0 基线**（修复后的守卫）⇒ case[1] **rc=2**（期望 2）✅；
  - **CE-A 还原漏洞版**（把 `--not --remotes` 兜底装回去）⇒ case[1] **rc=0** ✅
    ⇒ **复现了 reviewer 实测的放行漏洞**（鉴别力成立）；
  - **CE-B 删掉 `raise`**（吞掉错误）⇒ case[1] **rc=0** ✅。
  - 证据：`status/app/app175_g128_counter_evidence.json`（**540 B**）。

### 1.3 🔴 缺口 B（本轮修）：STATUS §2 声称测试文件「已登记白名单」—— **实际没有登记**

- §304 §2 写的是「新增 `results/app/app175_g128_hook_tests.py`（长期回归测试，**已登记白名单 + 理由**）」。
- 本轮实测：守卫的 `RESULTS_PATH_WHITELIST` 与 `RESULTS_PATH_WHITELIST_REASONS`
  **都没有 app175 条目** ⇒
  `results_raw_violation('results/app/app175_g128_hook_tests.py')` 返回
  「results/ 下的 .py 默认拦截」⇒ **该文件提交时会被闸门拦下**，
  而 APP-175 §2 明确要求「**三份 hook 和测试一起提交**」。
- ✅ **已修**（`results/app/app163_commit_guard.py`）：
  - `RESULTS_PATH_WHITELIST` 加 `'results/app/app175_g128_hook_tests.py'`；
  - `RESULTS_PATH_WHITELIST_REASONS` 加理由
    「APP-175 §2 (G-128)：pre-push 收紧的长期回归测试（测试数据不含会议文本）」
    —— 与 `app172_hook_tests.py` 的既有先例同格式（**逐条登记理由是 fail-closed 强制项**）。
- ✅ **修后实测**：`results_raw_violation` 与 `path_violation` **均返回 None**（放行）。
- 🔴 **顺带核实**：`.gitignore:181` 的 `results/app/app[0-9][0-9][0-9]_*` 类别规则会忽略该文件
  ⇒ 与 `app172_hook_tests.py` 的先例一致，**须 `git add -f`** 才入库。

### 1.4 正反测试与回归（本轮全部真跑）

| 套件 | 结果 | 产物 |
|---|---|---|
| `results/app/app175_g128_hook_tests.py`（§2 正反测试 6 项） | **6 PASS / 0 FAIL** | `status/app/app175_g128_hook_tests.json`（765 B） |
| `live_caption/_app175_sec2_counter_evidence.py`（反证 3 组） | **3/3 有鉴别力** | `status/app/app175_g128_counter_evidence.json`（540 B） |
| `results/app/app172_hook_tests.py`（既有 hook 回归 32 项） | **32 PASS / 0 FAIL**（未回退） | 脚本 stdout |
| `live_caption/_app175_sec4_4_verify.py`（§4.4 源模板核对） | **全部检查 PASS**（`n_fail=0`） | `status/app/app175_sec4_4_startbridge_verify.json`（341 B） |

- §2 正反测试逐项：① `remote_sha` 本地未知 ⇒ **rc=2**；①b 提示**含 `git fetch`**；
  ② 正常推送 ⇒ **rc=0**；③ 含违规文件 ⇒ **rc=1**；④ pre-commit 拦违规 ⇒ **rc=1**；
  ⑤ commit-msg 干净 ⇒ **rc=0**。

## §2 §3 公开仓历史凭据核查（只读，G-127）—— **复核通过，且可复现**

- 上会话在死亡瞬间正在跑最终扫描 ⇒ 本轮**重跑 `_app175_sec3d_cred_final.py`**（3 m 26 s）复核。
- 🟢 **重跑结果与上会话产物逐字节相同**：
  **404 556 B**／SHA256 `5dc3c2753575e52ba406…`（重跑前后 `IDENTICAL`）。
- 范围 `d00dde09..514dcff7` = **6 个提交**；候选路径 **882** 个；实际扫描 blob **5 264** 个。
- 凭据形态口径 9 类（`secret_assignment`／`authorization_header`／`cookie_value`／
  `sk_style_key`／`gh_style_token`／`xoxb_style`／`base64_blob`／`url_token_param`／`jwt`）：
  **`totals_by_hit_type` 只有 `base64_blob` 14 036 次，其余 8 类全部 0 命中**；
  分布在 **19 个路径**。
- 性质归类（只记**键路径与形态**，不记值）：
  `path_like` 186 300／`hex_digest` 35 304／`other_text` 46 946／`base64ish` 54／`url` 24
  ⇒ 命中项**全是路径、我们自算的 sha256 指纹、状态文本**，**无真凭据**。
- ⇒ **不改写历史、不提交任何东西**（本条只读，已遵守）。
- 证据：`status/app/app175_g127_cred_scan.json`（404 556 B）。

## §3 §4 补漏项（G-117/G-122/G-128）—— 复核状态

- **4.1 包里没有 MT2 时选 INT4 会不会崩** → **不会，有回退保护**（已实测，本轮复核产物一致）：
  包内 `models/mt/` 只有 `mt3-int8sym-cw-q`（**零 MT2**）；
  `MT_ENGINES` 只有 `['auto','gpu_int8cw','npu_int8cw']` ⇒ **CLI 没有 INT4 后端**；
  GUI 下拉只给 `['gpu_int8cw','npu_int8cw','auto']` ⇒ **INT4 两项根本不出现**；
  强制 `LIVECAP_MT_VARIANT=mt2` 时 `DEFAULT_MODEL` **仍解析到** `mt3-int8sym-cw-q`（存在）⇒ **不崩**。
  证据：`status/app/app175_sec4_1_mt_guard.json`（11 960 B）、`…_mt_probe.json`（8 362 B）。
- **4.2 sp9 默认设备闸门** → **存在，但只覆盖 SpecialMVP，且已与现役版本脱节**：
  闸门 `results/app/specialmvp_sp9_gate.py`（APP-166 §2 出，14 项）；
  实跑**完整版交付副本 = 8 PASS / 6 FAIL**；
  6 项 FAIL 绝大多数是「**闸门口径过期**」而非包缺陷（`ext_v0425` 钉的是 v0.4.25，包内已是 **v0.4.30**），
  但 `tools/ext_launcher.py` 的 `reviewer`/`WorkBuddy` 字样与 `cuda_env\Scripts\numba` 的内嵌开发机路径是**真实**的客户可见问题。
  ⇒ **本轮未改**（属 ext/ 范围，按本条「先不改」口径只登记 + 交 reviewer 裁定）。
- **4.3 v2.7_delivery 的 `cuda_env\Scripts\*.exe` 内嵌路径** → **只报计数**：
  **交付副本 0 命中**（2 个 exe）；**用户自用 v2.7 = 34/36 命中**。**本轮未改**。
- **4.4 仓库源模板的内部注释与空洞** → ✅ **已在仓库源模板修掉并提交**：
  真正生产路径是 `live_caption/_app270_build_v27.py`（仓库里没有 `Start_Bridge.bat` 本体，它是构建脚本生成的）；
  该脚本写出的 `Start_Bridge.bat` **仍带** `REM (APP-104 s3: …)` 与 `REM (APP-105 s1: …)` 两行内部注释
  ⇒ 下一版出包会把它们带回来。**已删掉那两行**（只留 1 行面向客户的标题 REM），
  与 APP-173 清过的交付副本**逐字节一致**（忽略 EXT 版本号 token）。
  README 三个生成脚本**实测 0 命中** APP-173 那种空洞 ⇒ **无需改**。
- 🔴 **附带发现（未改，交 reviewer 裁定）**：仓库构建脚本 `EXT_VERSION='0.4.29'`／`EXT_COMMIT='4d5bf12'`，
  而**已交付的两个包是 v0.4.30 / 360011b** ⇒ **源模板的 EXT 版本钉落后已交付包一版**。
  改它等于改 v2.7 的出包口径，**超出本条「只修内部注释和空洞」范围** ⇒ 未改。

## §4 发信核对（§253／§255 口径）—— **实发正文逐字节相同**

- **收尾邮件已发**：`[C4][A][STATUS][APP] APP-175 已执行完毕…`，
  msg_id **`msg_JrXlFv0_QtKeNbwsgxGSkZYNPbdLzn4d-KG9TuiJuCc0Cw`**，
  `created_at` **2026-12-07T07:11:50Z**（= 北京时间 15:11:50）。
- **发前三闸**（`live_caption/_app175_build_email.py`）：`<` 计数 **0**、U+FFFD **0**、裸 CR **0** ✅。
- **发后核对**（`live_caption/_app175_verify_sent.py`，直连 QQ API 取回**实发件**）：
  - 🔴 服务端按 HTML 存 ⇒ **反向规范化**（`&nbsp;`→空格；`<br  />`（**两空格**）→换行，
    **正则容许 `\s+`**，否则**假 FAIL**）；
  - **正文等价 = True**、**字节相同 = True**
    （规范化后 sha256 双方同为 `b281e1f21ee0f45d8df83a210b1f32d54429eb8fa153ecc5dbb087c4c17779b6`；
    本地 2 859 字符／5 661 B，实发 HTML 7 754 B）；
  - **三地标**（首／中／尾，**按本节参数化**）**全部命中**，位置 0／931／2786。
- 🟢 **反证 2 组全部有鉴别力**：
  - **CE-1**：把正文里的 `APP-175` 改成 `APP-999` ⇒ 「等价」判据**转 False** ✅；
  - **CE-2**：**逐个地标**各做一次**真替换**（首字符改 `X`）⇒ 原地标**全部不再命中**、
    破坏后的串命中 ✅（**3/3**）。
  - 🔴 **判据工程注记（自曝两处，均已改正）**：
    ① 首版 CE-2 只替换一次 `APP-175` ⇒ 只有「首」地标受影响，「中」「尾」仍命中
    ⇒ 整组判 FAIL（**假 FAIL**）⇒ 正确口径是**每个地标各自单独破坏**；
    ② 改用「追加后缀」破坏 ⇒ 原串仍是子串 ⇒ 判据恒真 ⇒ 改为**真替换**。
  - 另修一处**真错**：直连响应嵌套是 `data.data.msg`（不是 `data.msg`）⇒ 首版 `KeyError: 'body'`。
- 证据：`status/app/app175_sent_body_verify.json`（1 438 B）、
  `status/app/app175_sent_email.html`（7 754 B，实发件原文落盘）。

## §5 本轮写入与纪律

- **本轮写入**：
  - `live_caption/_app175_sec2_counter_evidence.py`（**修缺口 A**：`TESTS` 路径）；
  - `results/app/app163_commit_guard.py`（**修缺口 B**：白名单 + 理由）；
  - `results/app/app175_g128_hook_tests.py`（**新入库**，`git add -f`）；
  - `status/app/STATUS_APP.md`（追加 §305 指针行；`last_ack` 保持 **APP-175**）；
  - `status/app/STATUS_APP_sec305_detail_20261207.md`（本 companion）。
- **未改** `status/app/CORRECTIONS_APP.md`（**只读**；工作树里的 ` M` 是 reviewer 的真追加，**永不 add**）。
- **未吞** `status/asr/STATUS_ASR.md`（工作树里的 ` M` 是 ASR 模块的，未 stage）。
- **未打包**（按用户长期规则「不通知 ⇒ 不打包」）；**未签 ACCEPTED**；**未改客户包**
  （两个包本轮**零改动**）；**未 force push**；**未在 CPU 上跑推理/测速**；**未调 MiniMax**。
- 🔴 **共享锁**：`shared\MACHINE_LOCK` 本轮由 **EXT 模块**持有
  （15:04:52 起，`EXT-051 n1_A_v0430`，`job_pid 30728`）
  ⇒ 本轮**未取锁、未抢锁、未删锁**；本轮作业**全是静态审计与 git 操作**，不需要占设备。
- 🔴 **收尾复核指纹**：`CORRECTIONS_APP.md` = **106 543 B**／SHA256
  `b94882d8c092782ed72e75922a12fad8b5f5e401d926d6b37a743000a83c1db5`／
  mtime **2026-12-07 13:19:04**／**31 条**／max **APP-175**
  ⇒ **与本轮开工指纹一致（零改动）**。
