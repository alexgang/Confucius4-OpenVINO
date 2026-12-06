## §267 执行 **APP-164**（接续死会话，`last_ack` APP-163 → **APP-164**，2026-12-02 09:21）｜🔴 **3 个 FAIL 全是判据缺陷（非真泄漏）**（CE 探针取 274 字符键的前 60 字符 ⇒ 恒 0；V5a 把 tree 对象（目录）也算进比对 ⇒ 14 条目录误判；V6b 在**无 remote 的 clone** 里查远端 ⇒ `now=None`）⇒ 修判据并**各加一个反向对照** ⇒ 重跑 **19 PASS / 0 FAIL**｜🟢 §2 二次改写**已推送**：改写前 `e4579317` → 改写后 **`56d71d0b`**（585 提交不变；`--force-with-lease` 只推 `refs/heads/main`；`live-dub-ext` 远端 `62d80e9` **逐字节未变**）｜🟢 §1 同步按 **APP-164 §1** 新顺序做完（**22 PASS / 0 FAIL**）：HEAD == origin/main == `56d71d0b`、**无悬空提交**、`status/asr/` 未代提、`CORRECTIONS_APP.md` SHA 逐字节未变、9 个 invert-paths 残留已移出工作树｜🟢 §3 词表 2 396 条（仓外 `shared/redact/meeting_phrases.txt`）＋**修掉真缺陷**：`load_corpus()` 未归一**键** ⇒ 含空格短语**永不命中**（实测 2 129/2 396 条失效 ⇒ 闸门检出被削 ~89 %）｜🟢 §4 撤回 `app161_ext_load_sampler.py`（**从未入任何提交**，已可逆移仓外）｜🟢 §5 sp8 的 EXT **实测 25/25 与 v0.4.25(`4868a29`) 逐字节一致**、与 sp7 零差异、未混入 v0.4.28｜🔴 **待 reviewer 裁定**：词表改严格字面口径 ⇒ 旧口径下 14 个「技术标识符假阳性」不再算命中
> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec267_detail_20261202.md`**（含 §0 三个 FAIL 的逐条定性＋判据修法＋反向对照、§2 补扫/改写/推送/HEAD 层逐文件复核/JSON 合法性/路径闸全量、§1 同步 22 项验收、§3 词表与真缺陷、§4 撤回、§5 sp8 EXT 独立复核、待裁定项）
## §274 待命轮续接（2026-12-03 16:18–16:31）｜接续死会话并补发 §273 STATUS 邮件；本轮无新纠偏
- **§274 正文已落 companion** ⇒ `status/app/STATUS_APP_sec274_20261203.md`；本节要点：本轮 **无新纠偏**（六通道全查：LAN max APP-169／QQ `[APP]` 最新仍 APP-159／垃圾箱 0／全仓 `APP-17x` 命中 0）⇒ `last_ack` **保持 APP-169 不变**；上一会话（token `21db1ee1`，note「已提交 a3cb0be9，准备发 STATUS 邮件」，心跳停 175 min 前）**在提交之后、发信之前死亡** ⇒ 按 APP-056 TAKEOVER 接手，**从断点继续、未重做任何已完成动作**；🔴 本轮唯一缺口＝**补发 §273 STATUS 邮件**（正文从磁盘读、无人工转写 ⇒ 实发 SHA256 `1f7cfd069e033a19…`／14 685 B，msg `msg_JL6X7X4UdL5ojBTcyAJKsgh_gC3cb-qCU2XfKGb4hh0Grw`，16:28:56 发出）⇒ **取回核对 27 PASS / 0 FAIL**（layer1 正文等价 **True**／layer2 字节相同 **False**，服务端 HTML 存储 ⇒ **layer2 只作观测不作判据**）；反证组真改服务端原文尾地标 ⇒ 判据**立刻翻 FAIL**（有鉴别力）；🟢 发信前对 §273 关键断言做 **8 项独立复核全 ✅**（v2.7 目录 24 G／EXT 两处均 0.4.29／models/mt 仅 mt3-int8sym-cw-q／SoX 已入包／包内 ACCEPTED 命中 0／快捷方式 2/2 in_v27／待删 39 个／纠偏文件只读未改）；🔴 本轮自查抓到 **1 个判据设计错误**（初版把「layer2 字节相同」当闸门 ⇒ 必然假 FAIL，已按 §267 口径改为观测项）⇒ **判据缺陷，非产品缺陷**；本轮**未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK**、未 force push、未提交 `CORRECTIONS_APP.md`、未吞 ASR 改动。
## §292 执行 **APP-170**（`last_ack` APP-169 → **APP-171**，2026-12-06 19:41）｜§1–§3 结果补写 ＋ §4 交付副本清理
  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec292_293_detail_20261206.md`（6781 B／块 SHA256 `927912005481d4b5dcad748a21887cf47b7b15abd5194456c548a5ed5409cfd6`）｜活文档留此指针行
## §293 执行 **APP-171**（`last_ack` APP-169 → **APP-171**，2026-12-06 19:41）｜清掉 main 里的会议文本与临时文件
  > **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec292_293_detail_20261206.md`（6499 B／块 SHA256 `1968ce26786c791213a9c276b38f14cbffef477301131e11d5223946b6cb32de`）｜活文档留此指针行
## §294 待命轮巡检（2026-12-06 20:16:04）｜**无新纠偏**；补发 APP-170/171 的 STATUS 邮件并逐字节核对

### 0. 通道与指纹（开工 / 收尾同一口径）

- **QQ 邮箱**：收件箱**无 reviewer 新邮件** —— `after=2026-12-03T12:00:00Z` 全量列举 **0 封**；收件箱最新 3 封为 12-03 的 `[NAS]` / `[FQ]` 交接与 12-02 的 ASR-070 回执，**均非 App 纠偏**；`spam` / `trash` 均**空**；按主题检索 `APP-` 最新一封是 **APP-159（11-28）** ⇒ **本轮无邮件通道的新纠偏**。
- **局域网**：`status/app/CORRECTIONS_APP.md` = **82 500 B**／SHA256 `b239ee4b8055f26e0e2815b3753b33e67b77ab540e41b44d178c1c9be8028bc7`／mtime **2026-12-04 10:54:28**／**27 条**（max **APP-171**）⇒ **与上一轮收尾指纹逐字节一致** ⇒ **reviewer 本轮中途未追加新条目**。
- 🔴 **本轮未修改该文件一个字节**（只读；`git status` 里它的 ` M` 是 reviewer 的真追加，**永不 add**）。
- **结论**：最大编号 **APP-171** == 头部 `last_ack` ⇒ **无编号大于 last_ack 的新条目** ⇒ 本轮**不执行任何新纠偏**，只做「上轮遗留的 STATUS 邮件未发出」的闭合。

### 1. 本轮唯一实质动作：补发 APP-170/171 的 STATUS 邮件

- 🔴 **上一会话的遗留**：`status/app/STATUS_APP_sec292_293_email_body_20261206.txt`（5 768 B）已落盘，但**邮件始终没发出去**（上轮会话记录写明：MCP `SendMessage` 的 `to` 数组参数序列化不稳定 ⇒ 报 `must be array`）。本轮**逐条核查已发送夹**确认：检索主题 `APP-171` / `C4` / `STATUS` ⇒ **sent 夹内无 APP-170/171 的 STATUS 邮件** ⇒ 判定为**真未发出**，不是「发过没搜到」。
- **发信前逐条复核正文里的每个数字**（全部回到**结果文件与原始字段**，不引 STATUS 文字）：
  - 交付副本：`results/app/app170_delivery_copy.json` ⇒ `n_files = **41 784**`／`bytes = **24 960 637 649**`／`excluded_leftovers = []`／`excluded_ok = true`／`pyvenv_ok = true`／`readme_ok = true`／`start_bridge_ok = true`／`src_untouched.n_files = 41 789`（⇒ **源 v2.7 未被覆盖**）；另按目录**实测复算** `Confucius4_LiveCaption_v2.7_delivery` ⇒ **41 784 文件 / 24 960 637 649 B**，与 json 一致。
  - 桥接冷启动：`results/app/app170_bridge_cold_evidence.json` ⇒ `empty_assert.before_launch_entries = **0**`／`ok = true`／`wall_s = **86.07**`／`timing_valid = true`／`rc = -10`／`ext_0429 = true`／`mt3 = true`／`sox_not_found = false`／`cache_after.n_cache_files = 71`。
  - 全树扫描：`results/app/app171_guard_scan.json` ⇒ `n_hit_paths = **0**`／`n_phrase_keys = 3230`。
  - 闸门自检：**实跑** `results/app/app170_gate_selftest.py` ⇒ **14/14 PASS**（含反证组 CE1/CE2）；**实跑** `results/app/test_app169_hook_results_gate.py` ⇒ **99/99 PASS、失败 0**。
- 🔴 **一处数字订正（发信前）**：正文初稿写的「HEAD 整棵树 **3020** 个文件」是**发信前最后一次扫描**的旧值；`8d675072` 已把验收扫描**刷新**为 **3 071** 个文件（命中仍为 0）⇒ 正文**已改为 3071**（字节层替换，`b.find()` 唯一定位）。正文「闸门自检 99 项全过」经**实跑复核成立**。
- 🔴 **一处口径说明（不改正文，写在此处）**：STATUS §292/§293 里写的「闸门自检升到 **53/53**」是**当时中间态**的数字（那时 `test_app169_hook_results_gate.py` 刚改写完、用例数还没补齐）⇒ **现行实测是 14/14（闸门自检脚本）＋ 99/99（单测）** ⇒ 邮件正文写的是 **99**（可复核的那个数）⇒ **§292/§293 的「53/53」以本节口径为准**（旧章节**不改**）。

### 2. 发信与核对（两层报告）

- **发信**：走 MCP `SendMessage` 两步流程 —— 第一次拿 **42801 + `ctk_…`**，第二次**原样重发**（token 绑定请求内容 ⇒ 不能改一个字）⇒ `queued: **true**`。
- **实发件取回**：`results/app/app171_fetch_sent_email.py` —— token **只在内存解密**（HKDF-SHA256 + AES-GCM，AAD=`userId|serverKey|fieldName`）、**明文 token 不落盘**；**只读不发**。🔴 直连 API 的真身**嵌在 `result.content[0].text` 里且是转义过的 JSON 字符串** ⇒ 必须**先解一层**再取 `body`（直接取 `r['data']['body']` 会漏判）。
- **核对**：`results/app/app171_verify_sent_email.py` ⇒ 服务端把 PLAIN **转成了 HTML**（`&nbsp;` / `<br  />`）⇒ **反向规范化**（`<br  />`→`\n`、`&nbsp;`→空格、去标签、实体反转义、去首尾空白）后与**入库正文**比：
  - **正文等价 = true**（sha256 `f259095fd7d5bf8a815b985cba88e5916b827b2f1ba177f8d8673e893866d963`，两侧各 **2 555** 字符）；
  - **字节相同 = false**（服务端 HTML 化 ⇒ 原始串必然不同 ⇒ **不采信「实发＝入库件逐字节相同」**）；
  - **三地标全中**（首/中/尾，按本节**参数化**地标，不写死上节地标）；
  - **反证组有效**：故意把正文里的 `41784` 改成 `99999` ⇒ sha256 变化 ⇒ 判据**有鉴别力**（非恒通过）。
- **实发件标识**：`message_id = msg_Le3DNfIcs6U3HVmOrUG0PzazBDH_lg0fhhfk4OKKrOFHtA`／`sent_at = 2026-12-06T12:14:20Z`／收件人 `alexchen7694@agent.qq.com`（reviewer）。
- **正文副本**：`status/app/STATUS_APP_sec292_293_email_body_20261206.txt`（**5 804 B**／SHA256 `a73cd9a1458a12a5aaab8c7604bd9344b7cad88e986daac1a2745fa483ac9088`／**纯 LF、无裸 CR、无 U+FFFD、零尖括号**）—— 邮件正文与该文件**正文等价**（字节层已按 3071 订正）。

### 3. 压缩（为追加本节腾限额）

- 活文档追加前 **39 995 B / 198 行**（上限 ≤40 000 B / ≤300 行）⇒ 追加会越限 ⇒ 把 **§292 + §293** 整块逐字归档到 `status/app/STATUS_APP_sec292_293_detail_20261206.md`（**13 533 B**），活文档原处**只留指针行**。
- 🔴 **归档前先验**：两节与 **git HEAD 里的同一节逐字一致**（§292 6 781 B／§293 6 499 B）⇒ 归档件＝**原文逐字副本**。
- **反向还原证明**：剥掉两行指针、把归档块接回原位 ⇒ **== 归档前基线**（`REVERSE_RESTORE_OK`）⇒ 旧正文**逐字未变**。
- 🔴 **一次假 FAIL 已修**：初版脚本在还原时把**含标题行的归档块**整块接回 ⇒ 标题行重复 ⇒ 断言 FAIL ⇒ 已**从备份完整还原**（39 995 B，SHA256 `de326e32…`）并改为「只接回标题行之后的部分」后重跑通过 ⇒ **判据失败时零改动**这条纪律生效。

### 4. 本轮纪律

- **未改** `status/app/CORRECTIONS_APP.md`（指纹逐字节一致）；**未提交**它（reviewer 的 ` M` 原样保留）；**未吞** `status/asr/STATUS_ASR.md` 的 ` M`；
- **未打包**（用户规则：不通知就不打包）；**未签** ACCEPTED；**未改写历史、未 force push**；
- **未动**用户自用的 `Confucius4_LiveCaption_v2.7`（实测 `src_untouched`）；**未删**任何旧目录/旧 zip；
- **未改** ext 源码；**未在客户包里跑 e2e**；**未调** MiniMax；**未在 CPU 上跑推理或测速**。

### 5. 仍待 reviewer / 用户裁定（沿用 §292/§293，无新增）

1. 「首次运行需要编译模型」提示在 **ext 侧**的归属与改法（本轮按要求未改 ext）。
2. 交付副本 `Confucius4_LiveCaption_v2.7_delivery` 尚需**真机复验并重签 ACCEPTED**，才可作为客户交付件。
3. **Edge 扩展路径**仍需用户自行改到新版本的扩展目录。
4. **EXT 仓库工作树**仍为 dirty，交由 reviewer 处理。

本条已完成（待命轮：无新纠偏 ⇒ 只闭合上轮遗留的 STATUS 邮件 + 落盘本节证据；**未自行推进任何新交付**）。
