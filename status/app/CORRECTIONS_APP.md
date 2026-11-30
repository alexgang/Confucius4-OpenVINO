## APP-001 [HIGH] 2026-10-23 09:12 — 模式切换启动单：App 模块（live caption 集成、打包、git）改用独立的 STATUS_APP.md 和 CORRECTIONS_APP.md
### 新的协作方式（2026-10-23 起，用户指示）
整个项目拆成 4 个模块并行：a ASR（R2T2）、b MT（Hy-MT2）、c TTS（Qwen3-TTS）、d App 集成、打包和 git。目标机 WorkBuddy 上每个模块一个线程，本机每个模块一个独立的 reviewer。**各模块只读写自己的 STATUS 和 CORRECTIONS**，旧的共用 `confucius4-openvino\status\CORRECTIONS.md`（C 编号）冻结在 C-135，以后不再使用。
**STATUS 文件格式（reviewer 只读文件开头和新增的章节，以节省双方的上下文）**：
```
# STATUS_<模块>
last_ack: <本模块最新已读的纠偏编号>
更新时间: YYYY-MM-DD HH:MM
当前任务: 一句话
阻塞 / 待用户决定: 无 或 列出
## 最近更新（最多 15 行，新的写在最上面，每行一条：时间 + 结论 + 产物路径）
```
在这之后**只追加**编号章节 `## §N 标题（YYYY-MM-DD HH:MM）`，不要回头改旧章节。旧结论如果错了，就在新章节里写"撤回 §x"。
**证据规则**：结论必须引用结果文件和其中的原始字段；列出的产物要附上文件数和 mtime；没落盘的东西不能写"已交付"。
**共享机器锁**（4 个线程共用一台机器）：计时或测速作业开始前，先创建 `C:\Users\Trekker-PTL\shared\MACHINE_LOCK`（内容写：模块名 PID 开始时间），结束后删除。锁已经存在就等待；如果锁的 PID 已经不在，或者锁早于开机时间，可以回收。数值和质量作业不需要锁，但被干扰时要把计时标记为 timing_valid=false。
**用户的总原则**：先保证正确性（和参照一致），后做性能；不在 CPU 上跑推理或测速（CPU 只用于单组件诊断）；质量由 reviewer 用 MiniMax 回转写判定，目标机不自己调用 MiniMax。
### 本模块
- 状态写到 `confucius4-openvino\status\app\STATUS_APP.md`（请新建），纠偏读本文件，编号 APP-xxx。之前 App 相关的工作散落在 confucius4-tts STATUS_tts §29 和 STATUS_hy 里，请在新 STATUS 开头做一个**现状汇总**：live_caption_app.py 已有的 TTS 链路改动（6 处）、service 层修掉的 bug、v1.3 客户包的内容和状态、git 同步状态。
- **TTS 后端已经从 Confucius4-TTS 换成 Qwen3-TTS（tts 模块）**：worker 侧要适配新的引擎接口，包括流式分块播放、首包延迟、音色加载。接口细节在 STATUS 里写清楚，跨模块的需求由 reviewer 转达。
- App 实测**不要用 CPU 跑 TTS**；计时要持共享机器锁。客户包里**不能带**会议录音、克隆音色素材和同事音色（B）。
- 检查点 3 的验收：ABBA（tts off/on/on/off）报告 ASR RTF 增量（≤+0.10）、语音输出延迟 P50/P95、积压和丢句数；--tts-out 输出的 wav 交给 reviewer 回转写。

## [目标机工作记录·非纠偏] C-133 客户包瘦身（已迁至 STATUS §7）
> 本节原为 App 模块自写的 C-133 工作报告，按 APP-003③ 要求迁至 `status/app/STATUS_APP.md` §7。
> 此处仅留标题占位，**APP 编号只由 reviewer 发放**。

## APP-002 [HIGH] 2026-10-23 09:37 — 【用户决定】App 和客户包的默认翻译模型改为 Hy-MT2 INT8-CW
用户已确认：翻译默认量化从 INT4 改成 **INT8 按通道（int8sym-cw-q）**（MT 模块 H-001：INT8 和 BF16 等价，INT4 低 1.5–1.8 chrF++；INT8 GPU 37.5 tok/s，满足实时）。
- 要做的事：
  ① 把 `live_caption/translator.py` 里 MT_ENGINES 的默认值改为 INT8-CW（GPU.0），INT4 保留为可选项，GUI 的下拉框默认选中 INT8。
  ② 下一版客户包带上 INT8-CW 的 IR（路径、文件清单和 SHA256 以 MT 模块 STATUS 里给的为准）。如果包体积受限，可以去掉 INT4，在 STATUS 里说明包的大小变化。
  ③ 改完后跑一次 CLI 回放，确认翻译正常，并记录翻译延迟和对 ASR RTF 的影响（计时要持机器锁）。
  ④ git 提交。提交说明写上"默认 MT 改 INT8-CW（用户决定）"。

## APP-003 [BLOCKING] 2026-10-23 09:45 — 客户包 results/ 里有内部会议转写内容，不能进包；APP-002（默认 INT8-CW）还没执行；CORRECTIONS 里编号撞车；STATUS 时间写到了未来

reviewer 读了 STATUS_APP.md 第 1–214 行、CORRECTIONS_APP.md 全文，还现场看了客户包 results/ 和 live_caption/translator.py。

### ① [BLOCKING] results/mt2_acc_outputs/*_spoken.* 是内部会议内容，禁止进包
- 证据：`Confucius4_LiveCaption_v1.3/results/mt2_acc_outputs/int8_gpu_spoken.txt`（1799 B，20 行）第 2 行是「[REDACTED-内部会议引文]，第 4–5 行讲[REDACTED-内部会议引文]。这是内部会议录音的转写/翻译，属于 BRIEF 规定的"会议录音不能进客户包"。同目录下 `{int4,int8}_{gpu,npu}_spoken.{json,txt}` 共 8 个文件都是这一套。（en2zh/zh2en 那 200 句是公开新闻语料，比如 Vicente Siso 画展，可以保留。）
- 你在 STATUS §1.5 / §3 写了"下次打包 results/ 首次进包，兑现 MANIFEST 承诺"。照现在这样打包，就会把内部内容发给客户。
- 要做的事：(a) 在 `pkg_exclude.py` 里加上排除规则（文件名含 `_spoken`，以及其他源自会议录音的结果），`pack_v13.py` 的 MUST_NOT 也要硬校验这一条；(b) 把 results/ 下所有 json 的 source/ref 字段扫一遍（含 `hf_fp32_zh2en.json`），列出每个文件的语料来源；(c) MANIFEST notes 里关于 results 的说法改成和实际进包内容一致；(d) 客户包源目录里的 spoken 文件先移出到包外（不要删，挪到 `C:\Users\Trekker-PTL\pkg_internal_quarantine\`）。
- 验收：在 STATUS 新章节里贴出 `pack_v13.py --dry-run` 的输出，证明 0 个 `*_spoken*` 文件，并给出 results/ 每个文件的来源表。

### ② [HIGH] APP-002（用户决定：默认翻译改 INT8-CW）还没执行，但 last_ack 写的是 APP-002
- 证据：`live_caption/translator.py`（mtime 09:41）第 61 行 DEFAULT_MODEL 仍然优先用 `mt2-int4sym-cw-q`；第 121 行 auto 的 label 是「自动 · INT4-CW 模型」；第 128 行 `MT_DEFAULT='auto'`；第 97–99 行的注释写着"INT8 质量与 INT4 持平…对客户机没有实际收益"。这和 MT 模块的 H-001 结论相反（INT4 比 INT8 低 1.5–1.8 chrF++）。
- 原因：你把自己的 C-133 工作记录也写成了"APP-002"，插在 CORRECTIONS_APP.md 第 23 行，压在 reviewer 的 APP-002（第 89 行）上面，所以真正的 APP-002 被漏掉了。
- 要做的事：按 CORRECTIONS 第 89–95 行的 ①–④ 执行：默认改为 INT8-CW（GPU.0），INT4 保留为可选；把第 97–99 行的注释改成引用 H-001；下一版包带上 INT8-CW 的 IR，并说明包大小变化；CLI 回放的计时要持 MACHINE_LOCK；git 提交说明写"默认 MT 改 INT8-CW（用户决定）"。
- 验收：STATUS 里写上改动的行号、CLI 回放产物（文件名/mtime）、翻译延迟、ASR RTF、锁的持有记录。

### ③ [NORMAL] CORRECTIONS 只由 reviewer 写
- CORRECTIONS_APP.md 第 23–88 行是你写的工作报告，不是纠偏。请把这一节的标题改成 `## [目标机工作记录·非纠偏] C-133 客户包瘦身（已迁至 STATUS §N）`，正文挪到 STATUS 新章节里。STATUS §1.5 里的"C-133（APP-002）"也改掉。以后只在 STATUS 里汇报，APP 编号只有 reviewer 发。

### ④ [NORMAL] STATUS 的时间写到了未来
- STATUS 头部写"更新时间 10:20"，最近更新里有 10:15 和 10:20 两条，§4.3/§4.5 也写了"10:15/10:20 核实"。但这个文件的 mtime 是 09:34:33，reviewer 本机审查时是 09:43（两台机器的时钟一致）。时间一律用 `Get-Date` 的实际值，不要推算。请在下一节写明"更正 §4 的时间戳"。

### 补充（不需要你动）
§4.3 撤回"§29.8 CLI 回放全链路打通"，并用 jsonl 的原始字段作证据，做法正确，reviewer 接受。§4.4 列的 3 个跨模块问题（参考 wav 的导出、TTS 的分发形态和包体积、ASR/MT/TTS 的设备摆放），reviewer 已经转给主会话，等用户和 TTS 模块答复。在此之前，可以先做和引擎无关的部分：worker 单线程 FIFO、24k 重采样、crossfade、cancel_event。TTS 实测不要用 CPU。

## APP-004 [HIGH] 2026-10-23 11:17 — 【用户决定】① C-111 交给 App 模块接手 ② TTS 模型文件随客户包分发 ③ 每个模型的推理设备让用户自己选 ④ 重新打包 v1.4
1. **C-111（段尾半句当段就翻，以及段归属）由 App 模块接手**：ASR 线程改了 `live_caption/translator.py` 和 `live_caption_app.py`，还没提交，现在已冻结，并会写移交说明（ASR-003）。App 模块负责合入、整理和端到端验证；翻译逻辑本身由 MT 模块复核（H-010）。**今后 `live_caption/` 下的代码只能由 App 线程提交**，其他线程有需要时，通过 STATUS 和 reviewer 转达。合入前先 `git diff` 看清 ASR 线程改了什么，和你自己的改动合并时不要互相覆盖。端到端验证要持共享机器锁。
2. **TTS（Qwen3-TTS）的模型文件随包分发**，不用 pip 在线安装。TTS 模块会给出 IR 文件清单、SHA256 和许可证说明（TTS-004），以那份为准。babelvox 运行时的依赖用 vendored 方式随包带上，保证客户机离线也能运行。
3. **ASR、MT、TTS 三个模型的推理设备都让用户自己选**：
   - GUI 里每个模型一个设备下拉框，CLI 加 `--asr-device/--mt-device/--tts-device`。可选项来自本机 `ov.Core().available_devices` 实际检测到的设备，检测不到的设备不显示。
   - 默认值用各模块推荐的配置。选择了不可用的组合（比如 NPU 编译失败）时，要给出明确提示，并回退到默认设备，不能卡死。
   - 用户的选择要保存到配置文件（%LOCALAPPDATA%），下次启动时恢复。
   - STATUS 里写出默认摆放，以及多个模型共用同一设备时的已知影响（例如三个模型都放 NPU 时会互相争用）。
4. **重新打包 v1.4**，前提：APP-003（排除内部素材和打包校验）、APP-002（默认翻译 INT8-CW）、C-111 合入、Qwen3-TTS 集成和设备选择这几项都完成。打包后：
   - 在干净目录解压，跑 `--check`，再做一次 GUI 冒烟测试（截屏）；
   - 给出清单和 SHA256、包体积（相比 v1.3 的变化）；
   - 确认没有带进会议录音、`*_spoken.*`、克隆音色素材或同事音色 B；
   - 重建 FTP 共享里的链接；
   - git 提交并推送。
   STATUS 里列出这些步骤的完成情况。
**请先回执，并按顺序先处理 APP-003（BLOCKING）。**

## APP-146 [HIGH] 2026-11-26 — 用户点名：尽快把 MiniMVP v1.2（含 Hy-MT3 + 音色克隆）发给客户 ⇒ 发版路径插到队列最前面；APP-144 ① 排在它后面

开始时写 last_ack=APP-146。本条不通知用户。

### 新队列（取代 APP-140/142/144 里写的顺序）
1. **APP-135 + APP-138 中 MiniMVP 用到的部分**：dev 树 MT 换 MT3（`mt3-int8sym-cw-q`，英文模板不变、显式贪心不变、单测锁住）；EXT `_resolve_mt_model_dir()` 先找 mt3 → **EXT v0.4.22**，提交 live_dub_ext（claude-dev）并 `git push github`。
2. **APP-139 的 NPU_TURBO**：统一函数 + 默认开 + 不支持就退回 + 日志打实际值 + 三种情况的单测（App 和 EXT 一起做，EXT 可与第 1 项合成一次 v0.4.22 提交）。
3. **重做 MiniMVP v1.2 候选目录**（就地覆盖 `Confucius4_LiveCaption_MiniMVP_v1.2.candidate`，它还没发出去）：MT 只带 MT3（MT2 目录不进包）；EXT v0.4.22；NPU_TURBO 开；其余按 APP-137/APP-144 ②（克隆目录为空，preset_A.wav 可保留，没有其他录音和音色文件，不带 CUDA、不带 c13；默认设备 ASR=GPU.0、MT=GPU.0、TTS=NPU，可由用户改）。README/MANIFEST 写 v1.2、Hy-MT3、音色克隆、保留背景音，并入 `shared\DRAFT_minimvp_next_docs.md` 的三项。
4. **按 APP-142 只跑一次三轮**（持锁，一次持锁到底，用候选目录自带的 python 和 Start_Bridge.bat 实际走的配置）：保留背景音关 / 开 / 开+clone，10 分钟片段，排空到 n_pending=0（最多 300 s）。模型身份按 APP-145 只核 config + 目录名 + 文件大小（**不做任何 SHA**）。日志里要能看到 `MT 就绪（Hy-MT3 …）` 和每个 NPU 模型的 `NPU_TURBO=True`。
5. 写 STATUS + 发邮件（T-MAIL-003），然后**停下等 reviewer**：reviewer 复核 → B 机复验（用户切网后由 reviewer 做）→ reviewer 发出 zip 的条款，你再打 zip。**不要自己打 zip、不要签 ACCEPTED。**
6. 以上做完再做 APP-144 ①（剩余 14 个文件的历史改写），然后是 APP-134 剩下的部分。

### 验收
- 两个 commit 号（App、EXT，EXT 已推到 GitHub）、单测结果、候选目录文件数和大小、第 4 项三轮的原始 json 路径和关键数（dubs、n_pending 媒体结束时/排空后、dub_late max/p90、synth_rtf、峰值内存、实际设备、cp 自检日志、clone_reasons）、锁事件 lock_lost=0。

## APP-147 [HIGH] 2026-11-26 — 用户决定：B 机复验不是 MiniMVP v1.2 发版的前提（B 可用时再补查）⇒ 改写 APP-146 第 5 步：三轮跑完直接打 zip，不用停下等 reviewer

开始时写 last_ack=APP-147。本条不通知用户。

### 改动
- APP-146 第 1–4 步照做（MT3 + EXT v0.4.22 + NPU_TURBO → 重做 v1.2 候选目录 → 一次三轮）。
- **第 5 步改为**：三轮都满足下面的自查条件后，**直接把候选目录改名为 `Confucius4_LiveCaption_MiniMVP_v1.2` 并打 zip**（`Confucius4_LiveCaption_MiniMVP_v1.2.zip`，放在 `C:\Users\Trekker-PTL\` 下），写 ACCEPTED.json（签发人写 App，注明「reviewer 复核待做、B 机复验待做」），然后发 STATUS 邮件。reviewer 会从 zip 本身复核，过了才交给用户发客户。
- 自查条件（任何一条不满足就不打 zip，写 STATUS 停下）：
  1. 三轮 rc=0、lock_lost=0，没有模块起不来，n_pending 排空后为 0。
  2. 日志里能看到 `MT 就绪（Hy-MT3 …）`；每个 NPU 模型的 `NPU_TURBO` 实际值都已打印（A 上应为 True）。
  3. 包里：MT 只有 mt3 目录；克隆音色目录为空；除 preset_A.wav 以外没有 .wav/.ogg/.mp3/.mp4/.flac；没有 CUDA DLL；模型身份按 APP-145 核 config + 目录名 + 文件大小（不做 SHA）。
  4. 解压 zip 到一个临时目录，跑一次 `--check`（或包内自检），通过后删掉临时目录。
- B 机复验以后另做，不挡这次发版。
- 第 6 步（APP-144 ① 等）不变，在打完 zip 之后做。

### 验收
- APP-146 的验收项，加上 zip 路径、字节数、解压自检结果、ACCEPTED.json 内容。

## APP-148 [HIGH] 2026-11-26 — 补充 APP-144 ① 的历史脱敏做法（逐文件通读 + 独立 clone）；MiniMVP v1.2 打包加两项不算哈希的一致性检查和抽听样片（补充 APP-146/147，不改顺序）

开始时写 last_ack=APP-148。本条不通知用户。顺序仍按 APP-146/147：先发版路径（MT3 + v0.4.22 + turbo → 候选目录 → 三轮 → zip），再做 APP-144 ①。

### 1. MiniMVP v1.2 打包（加到 APP-147 的自查条件里）
a. **MT3 权重确认（不算 SHA）**：用 Python 从候选目录和源目录 `hy_bench\ov\mt3-int8sym-cw-q` 的 `openvino_model.bin` 各读 3 处固定偏移的 32 字节（偏移 4096、文件长度的一半、文件末尾前 4096），逐处比较 hex；同时对 MT2 源目录 `mt2-int8sym-cw-q` 读同样 3 处，确认**和 MT3 一致、和 MT2 不一致**。MT3 和 MT2 架构、xml、字节数都相同，只看 config 和大小分不出来。把 6 组 hex 写进 STATUS。
b. **zip 与候选目录一致（不算哈希）**：用 `zipfile.ZipFile(...).infolist()` 读中央目录，和候选目录逐个比较相对路径和原始大小（file_size），报：条目数、只在 zip 里的、只在目录里的、大小不同的（三项都应为 0）。另外跑一次 `ZipFile.testzip()`（用 zip 自带的 CRC 检查，不另算哈希）。
c. **抽听样片**：从三轮里的「保留背景音开 + clone」那一轮，按 APP-129 的做法切 3 段配音混音（每段 30–60 s，包含男女声切换的段落优先），编码成 OGG（每个 ≤1 MB），作为附件随 STATUS 邮件发来。用户抽听通过后才交给客户（TTS 音质终验靠抽听，回转写过关不等于音质过关）。日志里统计一下 synth 时长撞到上限（39 s）的句数和含 NaN/削波的句数，一并报。

### 2. APP-144 ① 历史脱敏（发版之后做）——改正做法
a. **不能只用 §237 的特征句表做替换、再用同一张表 grep 验收**，那样验收必然是 0，查不出表外的会议原句。改为：对每个命中文件，用 `git log -p --all -- <文件>` 通读命中处前后的完整上下文，把这个文件里**所有**内部会议的原句和译文都列入替换表；纯转写/译文的 jsonl、csv、json 文件整份用 `--invert-paths` 删掉。替换表放仓库外，不要提交。
b. **在独立的临时 clone 里跑 `git filter-repo`**，用 `--force-with-lease` 推送；共享工作树（各模块的 status/ 都在里面）等没有作业在写时再 `git fetch` + `git reset --mixed` 同步，不要在共享工作树里直接改写。改写前确认 MT/LFM/ASR/TTS 线程没有未提交的东西（看它们 STATUS 的最后时间和 `git status`）。
c. 一并核对旧的 APP-011（`a565e26..HEAD` 里有会议关键词/原句）是否被这次覆盖，在 STATUS 里写明关不关。
d. `live-dub-ext` 分支保持 `b2a4978`（或你按 APP-146 推的 v0.4.22 提交）不变。
e. 如果 ① 在本条到达前已经做完：按 a 的方法逐文件补查一遍，有残留就再做一次。
- 验收：改写前后各分支的 ls-remote（commit id）；逐文件列出改写后的正文片段（命中处前后各 3 行），reviewer 会逐个抽查，不会只看 grep 计数。

## APP-149 [HIGH] 2026-11-26 — 阻断 v1.2：MiniMVP 里 EXT 的 ASR 起不来（包里只有 Qwen3-ASR 0.6B，EXT 只认 R2T2）⇒ 套用 reviewer 写好的 EXT v0.4.23（ASR 支持 0.6B），重做候选目录，三轮全部重跑；在此之前不要打 zip

开始时写 last_ack=APP-149。本条不通知用户。**排在所有条目最前面**（v1.2 的发版路径）。

### 背景（ASR 线程 §102 发现，reviewer 已核实代码）
- e2e_app146 的三轮（14:28–14:49）里，EXT 桥接的 ASR 加载失败：`Could not open the file: ...\models\encoder-int8\openvino_encoder_model.xml`。`stats_full.pipeline` n_error 123 = n_submitted ⇒ **三轮的 ASR/配音/克隆数字全部无效**（dub_late_max 为负）。APP-147 的自查条件 1「没有模块起不来」不满足，**不能打 zip**。
- 根因：`ext/engine_runtime.py` 写死了 R2T2 的 `encoder-int8` + `decoder-gpu-int8`；MiniMVP（以及 v1.1.1、SpecialMVP）只带 0.6B（`asr06b-*`）。用户要的是「EXT 的功能都并入 MiniMVP」，EXT 的 ASR 不能用就等于 EXT 不能用 ⇒ 这是阻断项，不能只写进 README。

### 要做的
1. **套用 reviewer 的文件**：`C:\Users\Trekker-PTL\shared\ext_v0423_stage\engine_runtime.py` 覆盖 `live_dub_ext\ext\engine_runtime.py`（基于你的 e901cad，只改了 ASR 部分：新增 `_asr_family()`——R2T2 目录在就用 R2T2，不在而 0.6B 四样齐全就用 0.6B，`EXT_ASR_FAMILY=06b|r2t2` 可强制；0.6B 分支与 App `OVEngine` 的 `kind=='asr06b'` 构造方式相同：`asr06b_stateful_backend.BACKEND_CLASS(encoder_dir, decoder_dir, tokenizer_dir, embed_npy, device, precision='f16', cache_dir)`；`available()` 和预热标签、就绪日志按实际模型族写）。先 `git diff` 看一遍，有冲突或不对的地方写进 STATUS 再改。
2. **单测**：mock 文件系统覆盖「只有 R2T2 → r2t2」「只有 0.6B → 06b」「两族都有 → r2t2」「EXT_ASR_FAMILY=06b 强制」「都没有 → EngineNeedsChange（报错里列出查过的路径）」；全套 EXT 单测保持全绿。
3. 版本 **0.4.23**（ext/version.py、extension/manifest.json），提交 live_dub_ext（claude-dev）：`EXT v0.4.23: ASR works with Qwen3-ASR 0.6B packages (MiniMVP/SpecialMVP) — pick the model family the package actually ships`，然后 `git push github`。
4. 0.6B 走 NPU 时（用户可改设备）的 NPU_TURBO：0.6B 后端在内部 compile，确认 v0.4.22 的统一 turbo 判定有没有覆盖到它；没覆盖就按 APP-139 的方式补上（App 侧 asr06b_stateful_backend 的 compile 也一样），写进 STATUS。
5. **重做 MiniMVP v1.2 候选目录**（EXT 换成 v0.4.23），README 里删掉「插件（EXT）侧的语音识别在本包不可用」那段，改为写明 EXT 用的是包内的 Qwen3-ASR 0.6B。
6. **先做一次短冒烟再跑三轮**：用候选目录自带 python 起桥接，喂 60 s 片段，确认日志里有 `ASR 就绪（Qwen3-ASR 0.6B INT8 @ GPU.0 …）`、`MT 就绪（Hy-MT3 …）`，n_error=0、asr_segments>0、dubs>0。不通过就停下写 STATUS。
7. 冒烟通过后按 APP-146/147/148 重跑三轮（持锁；**MACHINE_LOCK 现在被 LFM 的 LFM-007 占着，按规矩排队等，不抢**）、自查（自查条件加一条：三轮的 `n_error` 必须为 0、`asr_segments` 等于提交段数量级）、打 zip、发 STATUS + 3 段 OGG。
8. 同一问题也在**已发客户的 MiniMVP v1.1.1**里（README 已写明 EXT ASR 不可用）。已发的包不改；v1.2 发出后就由它取代。

### 验收
- EXT commit 号（已推 GitHub）、单测输出、冒烟日志原文（ASR/MT 就绪两行 + n_error/asr_segments/dubs）、三轮关键数（含 n_error）、zip 路径与自查结果。照 T-MAIL-003 回报。

## APP-150 [HIGH] 2026-11-26 — v1.2 打 zip 前的清洗与硬门禁（补充 APP-147/148/149）：包内不留运行产物、ACCEPTED 不进客户包、三轮逐项零失控零丢句、README 加 NPU 排障说明、APP-143 两项不能漏

开始时写 last_ack=APP-150。本条不通知用户。和 APP-149 一起执行（都在打 zip 之前）。

### 1. 运行与打包分开（不要在候选目录里原地跑三轮再直接改名打包）
- 三轮的日志、缓存、克隆音色、bridge_token 都指到**包外**的临时目录（LOCALAPPDATA 指到 `shared\bgkeep\e2e_app149\iso_localappdata\` 之类，输出目录也在包外）。
- 打 zip 前做白名单检查，下面任何一项不满足都不打：
  - clone 目录为空；
  - 没有 bridge_token*.txt、*.log、bridge.err、ov_cache/npu_cache/__pycache__；
  - 包内文本文件里搜 `Trekker-PTL` 为 0 处（README 示例路径也不要写开发机路径）；
  - device_config.json 是出厂默认：ASR=GPU.0、MT=GPU.0、TTS=NPU、NPU_TURBO 开、保留背景音开、克隆关；
  - 除 preset_A.wav 以外没有音频/视频文件，没有 CUDA DLL。
- **ACCEPTED.json 不放进包和 zip**：自检记录写到包外（`status/app/` 或 `C:\Users\Trekker-PTL\MiniMVP_v1.2_selfcheck.json`）。用户抽听通过、reviewer 放行之后，再由 reviewer 通知你是否补正式签章。APP-148 §1b 的 zip/目录比对在打完 zip 后进行，目录里不能再写东西。

### 2. 三轮逐项硬门禁（三轮都要，不只看 clone 那轮）
从三轮的原始 jsonl/日志逐项统计，任何一项不满足就不打 zip、写 STATUS：
- `n_error` = 0；`asr_segments`、`mt_segments`、`tts_segments` 都大于 0，且与提交段数一致（APP-149 的 ASR 问题就是 n_error=123）。
- `tts_runaway`（APP-130 的早停计数）= 0；撞 39 s 帧上限的句数 = 0；NaN/Inf = 0；削波句数照报。
- 丢句 = 0（dubs 数与译文句数一致，包括开头冷启动那段）；最大语速倍率 ≤ 1.7。
- 日志里 cp_prefill / cp_decode 的 NPU 自检在 NPU_TURBO 开的情况下结果是什么、最后落在哪个设备，原文贴出来。
- 报媒体结束时的积压秒数和排空用时。如果明显超过 v1.1.1 说明里写的「讲话密集时滞后约 1–2 分钟」，README 和发客户说明要按实测改写。

### 3. README（MiniMVP v1.2）补两行排障
「设备配置 / 常见问题」里加：如果在部分机型或旧驱动上，NPU 配音出现杂音或异常，可以在界面里把 TTS 改成 GPU.0，或者设环境变量 `LIVECAP_NPU_TURBO=0` 关掉 NPU turbo。用客户能看懂的话写，不要出现 APP-xxx、reviewer 这类内部用语。

### 4. APP-143 的两项不能漏
- stats 轮询的超时保护要在这次的 App 提交里（APP-143 a/b）。
- EXT 全量单测 0 failed（v0.4.22 你已经改过过期断言；v0.4.23 套用后再跑一遍全量）。
- 两项结果写进 STATUS。

### 验收
- 白名单检查清单的逐项结果；三轮的门禁表（每轮一行：n_error、三段计数、tts_runaway、撞上限、NaN、削波、丢句、语速最大倍率、媒体结束时积压、排空用时、cp 设备）；README diff；单测输出。

## APP-151 [HIGH] 2026-11-26 — 阻断 v1.2（第二处）：候选目录的 app\translator.py 是 11-20 的旧版，只认 mt2 ⇒ App 界面上 MT 一项都没有；重做候选目录时 app\*.py 必须整体从 dev 树同步，并加一道「App 侧引擎可用」的自查

开始时写 last_ack=APP-151。本条不通知用户。和 APP-149/150 一起做（打 zip 之前）。

### 背景（MT 线程 §123/§124 发现，ASR reviewer 12:23 也看到 translator.py 与 dev 树不同）
- 候选目录 `app\translator.py` mtime 2026-11-20 16:17，里面 0 处 `mt3`；包里只带 `models\mt\mt3-int8sym-cw-q` ⇒ `MT_ENGINES` 只剩 `['auto']`、`mt_available('auto')=False`、GUI 的 MT 下拉 0 项、DEFAULT_MODEL 指向不存在的 mt2 目录。EXT 侧（v0.4.22）是对的，坏的是 App 界面那条路。
- 说明重做候选目录时 app\ 没有整体同步，只换了部分文件。

### 要做的
1. 重做候选目录时，`app\` 下全部 .py **整体**从 dev 树 `confucius4-openvino\live_caption`（以及打包脚本本来就要带的其他源）同步，不要挑文件拷。同步后用 `diff -q`（或逐文件比大小 + 修改时间）列出候选 app\*.py 与 dev 树的差异，应为 0（打包脚本有意排除或改写的文件逐个写明原因）。
2. **App 侧引擎可用自查**（加进 APP-150 的打 zip 门禁）：用候选目录自带 python 跑包内 `--check`（或等价的无界面自检），输出里要看到：ASR 引擎列表含 Qwen3-ASR 0.6B 且 available、MT 引擎列表含 Hy-MT3 且 `mt_available` 为 True、TTS 可用；再用 CLI/无界面方式让 App 链路（不是 EXT 桥接）翻译 3 句，贴原文和译文。任一不满足不打 zip。
3. APP-149 的 60 s 冒烟（EXT 桥接）和本条第 2 项（App 本体）都要过，再跑三轮。

### 验收
- app\*.py 差异清单（应为 0 或逐个说明）、`--check` 输出原文、App 链路 3 句翻译原文、translator.py 的修改时间与 mt3 引用行号。照 T-MAIL-003 回报。

## APP-153 [HIGH] 2026-11-27 10:01 — reviewer 从 zip 复核 MiniMVP v1.2：模型、内容、一致性都通过，但有 5 处要改了再发（clone 臂有 1 句被 TTS 失控守卫静默丢掉、门禁没抓到；ACCEPTED.json 进了 zip；包内文本仍有开发机路径；EXT 发行开关 release=false；GUI 标题和文档仍写旧版本/MT2）。出 v1.2.1，不覆盖 v1.2

开始时写 last_ack=APP-153。本条不通知用户。【草稿，未推送，等主会话/用户定】

### reviewer 已核实通过（不用重做）
读的是 A 上 `Confucius4_LiveCaption_MiniMVP_v1.2.zip`（5 309 448 161 B，10 893 条目）本身，以及 `shared\bgkeep\e2e_app149\three_arms_r245\` 三臂的原始 json/log。
- 模型身份：zip 内 `models/mt/` 只有 `mt3-int8sym-cw-q`（hidden 2048 / 32 层）；从 zip 流里读 `openvino_model.bin` 偏移 4096 / size//2 / size−4096 各 32 B，3/3 等于 `hy_bench\ov\mt3-int8sym-cw-q`，0/3 等于 mt2。ASR 为 `asr06b-*`（audio d_model 896 / 18 层）+ `embed_tokens_06b_f16.npy` 311 165 056 B（=151936×1024 fp16，即 0.6B）。bgsep、qwen3tts 都在。
- 内容：没有 CUDA DLL；音视频只有 `preset_A.wav`；没有克隆音色；没有 bridge_token、*.log、bridge.err、ov_cache/npu_cache/__pycache__、*.bak*。
- 一致性：infolist 与目录 10 893/10 893 一致，只在一边的 0、大小不同的 0；`testzip()`=None。zip 里 34 个 `app/*.py` 与 dev 树 `live_caption` 逐字节相同。
- 代码：`translator.py` 默认 mt3（L68/L72）；`engine_runtime.py` 有 `_asr_family`（L96），extension manifest 0.4.23；`npu_turbo.py` 存在，`Start_Bridge.bat` 设置 `LIVECAP_NPU_TURBO=1`；MiniMVP 默认设备 GPU.0/GPU.0/NPU；EXT 默认 bgKeep=true、默认音色预设 A。
- 三臂复算结果与自报一致的项：n_error 0/0/0；asr/mt/tts 段数 123/123/123、123/123/123、168/168/167；语速最大 1.7；NaN 0；撞 39 s 0（tts_sec 最大 15.26）；滞后 p50 29.2/51.2/95.0 s、最大 160.8/224.8/337.9 s；媒体结束时积压 18/26/47 段，排空 84.3/116.6/177.8 s；cp_prefill/cp_decode 都在 NPU，NPU_TURBO=YES；锁的取放干净（lock_lost 0）。README 的滞后数字和两行排障说明都已写入。

### 1. [HIGH] clone 臂有 1 句被静默丢掉，「tts_runaway=0、丢句=0」不成立
- `bgkeep_on_clone_1/bridge.err` 最后一行：`🔴 TTS 失控中止：wall_clock>15.3s (limit 14.5s)（已丢弃该句）`。
- 对应 `bridge.log` L156：`seg_47215201_2276800`，t=142.3–147.1 s，MT 为「这并不意味着我们不会使用外部方案。」，`TTS=0.00s`、`tts=15.26`；`margin.json` 中该段 has_tts=false、tgt_len=17；`stats_full.adaptive_speed.n_dropped_dub=1`。
- 你的门禁把丢句算成「mt 段数 − dubs」，这一句仍然作为空配音下发并计入 dubs，所以没被算进去；runaway 也没从 bridge.err 里统计。
- 要做：
  a. 门禁脚本加两项统计：bridge.err 中「失控中止」的行数，以及 has_tts=false 且 tgt_len>0 的段数。两项都必须为 0。用三臂原始文件重算，填进 STATUS。
  b. 查清楚原因：17 个字用了 15 s 还是失控，是 wall_clock 上限 14.5 s 在 NPU 争用（克隆+背景分离）下设得太紧，还是真的不出 EOS？看该句生成了多少帧。
  c. 修法要满足「不丢句」：失控中止后用预设音色或缩短上限重新合成一次，不能下发空音频。修好后只重跑 clone 臂（持锁，用 `machine_lock.py run`），失控中止=0、空配音=0。
- 抽听用的 3 段 OGG 取自同一臂（93/280/467 s 起），没有覆盖 142 s 这一句，不需要重切。

### 2. [HIGH] ACCEPTED.json 进了 zip（违反 APP-150 §1 / APP-152 第 1 项）
- zip 第 1 层就有 `ACCEPTED.json`，`built_by` 里有「🔴 reviewer 从 zip 复核待做；B 机复验待做」这类内部用语。§247 §0 说参照 v1.1.1 先签再打，但 APP-150/152 已经明确改了规则。
- 要做：ACCEPTED 写在包外。白名单要在打 zip 前的最后一步跑，并加一条「ACCEPTED.json 不在包内」。

### 3. [HIGH] 包内文本仍有开发机路径（白名单报「Trekker-PTL 0 处」不成立）
- 有 6 个文件命中：`ext/extension/USER_GUIDE.md`（L69/71/89/230–232，**面向客户的文档**）、`ext/bridge/engines.py` L5–7、`ext/bridge/app_root.py` L6/20、`ext/bridge/segmenter.py` L35、`app/asr06b_stateful_backend.py` L10、`app/v23_preset_only.py` L208（这是黑名单正则本身，可以保留，但要在白名单里写明豁免）。
- 白名单要对 zip 里所有文本条目（.py/.md/.json/.txt/.bat/.js 等）逐个搜，不能只搜顶层文档。
- USER_GUIDE.md 改成相对路径或「包目录」的写法，删掉「A 机」这类说法；`README_插件.md` L98「音色克隆不可用、内置音色 A/B/C/D」与 v1.2 矛盾，要改。

### 4. [HIGH] EXT 发行开关是开发档
- zip 里 `ext/extension/manifest.json` 是 `"liveDub": {"release": false, "captureModes": ["tabCapture","getDisplayMedia"]}`；v1.1.1 zip 是 `release: true`。`sw.js`/`offscreen.js` 在 release=false 时会启用整机 getDisplayMedia 回退，EXT-031③ 规定发行包要关掉。说明这次没有走 `release/build_release.py`。
- 要做：按发行流程改写成 release=true、只保留 tabCapture；白名单加一条「manifest.liveDub.release == true」。

### 5. [NORMAL] 版本号和文档残留（APP-137 并入的 DRAFT_minimvp_next_docs 三项没落实）
- `app/live_caption_app.py` L150 `_WINDOW_TITLE = '实时字幕 MiniMVP v1.0'`：GUI 标题要从 release.json 读版本，或者写成 v1.2.1。
- README_zh/en 正文仍写「翻译模型：Hy-MT2-1.8B」、`mt2-int8sym-cw-q`「v1.4 默认使用」、「INT4-CW 仍随包附带」；L4 还写着「Confucius4-R2T2 流式语音识别」。L31「桥接侧**识别**模型查找顺序（先 Hy-MT3）」应为「翻译模型」。正文要按包里实际的文件改；🔴 emoji 去掉。
- `release.json` 的 `corrections`（APP-xxx 列表）和 `package_profile.json` 的 note（「MT 暂时用 Hy-MT2」+ APP-xxx）：改成面向客户的说法，或者删掉。
- 包里 `results/mt2_accuracy.json/.md` 是 MT2 的内部基准，要移出包。
- `--check` 输出里有「rc5 在 B 机 268 s 崩溃…待 B 机复核」，客户会看到，要改成中性说法。
- `Start_Bridge.bat` 的注释写着 EXT v0.4.21；`app/MANIFEST.json` 里的 files/bytes 是旧快照（10891 / 6 829 594 548）。改成实际值，或者删掉这两个字段。

### 6. 范围与验收
- 新目录和 zip 叫 `…MiniMVP_v1.2.1`，v1.2 zip 保留不动。除第 1 项的 TTS 修复外，不改推理代码。
- 验收：①第 1 项 a/b/c 的数字和日志原文 ②白名单（含新增的 ACCEPTED、全文本 Trekker、release=true 三条）在打 zip 前最后一步跑，逐项结果 ③zip infolist 与目录一致 + testzip ④解压后跑 `--check`，GUI 标题截图显示 v1.2.1 ⑤README diff。照 T-MAIL-003 回报，门禁表用 .txt 附件发。

## APP-154 [HIGH] 2026-11-27 — 用户已定 APP-153 的待决项：① 出 v1.2.1，全部问题都修；② 包名去掉「Confucius4」；③ 丢句按「按音频长度判失控、永不丢句」修。APP-153 正文里的「草稿，未推送」字样作废，按本条执行

开始时写 last_ack=APP-154（APP-153 一并执行）。本条不通知用户。

### 1. 替换 APP-153 §1c 的修法（用户 11-27 定）
- 失控判定**改看生成的音频长度**：已生成帧数对应的秒数 > `runaway_threshold_s(estimate_sec(text))`（APP-130 原本的设计），再加 NaN/Inf。**不再用墙钟时间判失控**：机器忙时合成慢，不算失控。墙钟只保留一个很宽的兜底（≥ 60 s，或估算时长的 6 倍，取大的那个），触发时只记日志。
- 真被判失控的句子，**用预设音色 A 重新合成一次**。重合成仍然失败，就按 1.7× 语速上限截短后照样下发。**绝不下发空音频、不丢句**（用户规则：跳句阈值 0）。
- 单测覆盖三种情况：
  1. 慢但正常（墙钟超时、音频长度正常）不中止；
  2. 音频长度超限会中止，并用预设音色重合成；
  3. 重合成也失败时有兜底音频。
- 失控判定的代码改了，所以**三轮都要重跑**，持锁用 `machine_lock.py run`。门禁：失控中止 0、空配音 0、丢句 0，并报重合成次数。

### 2. 包名去掉「Confucius4」（用户 11-27）
- 新目录和 zip 叫 **`LiveCaption_MiniMVP_v1.2.1`**（`C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.1.zip`）。v1.2 的 zip 保留不动、不发。
- 客户看得到的地方都不再出现「Confucius4」：
  - README 的标题和正文、`README_插件.md`、`USER_GUIDE.md`；
  - GUI 窗口标题（同时改为 v1.2.1）；
  - `release.json` 和 `package_profile.json` 的名称字段；
  - `Start_*.bat` 里显示的文字；
  - 插件 manifest 的 name/description。
- 不改的：内部路径和模块名（例如 LOCALAPPDATA 下的 `Confucius4LiveCaption` 缓存目录、Python 模块名）。改了会让升级后的旧缓存和设置失效。把包内剩下的「Confucius4」出现处逐个列进 STATUS，写明为什么保留。

### 3. 其他
- APP-153 的第 2–5 项照做：ACCEPTED 放包外、全文本扫 Trekker-PTL、manifest release=true 只留 tabCapture、文档和版本残留。
- 验收在 APP-153 第 6 项的基础上再加两条：
  - 包内剩余「Confucius4」清单；
  - 从 clone 臂切 3 段 48 kHz 原始混音（wav，不压缩），每段 40 s，起点和 v1.2 的一样（93.33 / 280 / 466.67 s），放到 `shared\listen_v121\`，用户要对比听。这些文件不用邮件发。
- 门禁表用 .txt 附件发（正文里的 `<` 会被吃掉）。

## APP-155 [NORMAL] 2026-11-27 — 补充 APP-144 ①（发版后做）：会议原句的扫描范围要包括 status/ 目录（全部模块的 STATUS_* / CORRECTIONS_*）；今后 STATUS 不摘抄测试片段原句

开始时写 last_ack=APP-155。本条不通知用户。顺序不变：先 APP-153/154（v1.2.1），再做 APP-144 ①。
- 做 APP-144 ①（按 APP-148 §2 的逐文件通读 + 独立 clone）时，扫描和替换范围要包括 `status/` 目录下全部模块的 STATUS_* 和 CORRECTIONS_*（包括 reviewer 推过来的条目，例如 APP-153/154、LFM-002/008、H-031 里引用过的测试句子）。这些文件会随仓库推到 GitHub。替换成 `[会议句 idx N]` 这类占位。
- 确认 `lfm_eval/`、`hy_bench/` 的结果目录不在仓库里，或者已经被 .gitignore 排除。
- 今后 STATUS 和邮件里不摘抄测试片段（SPE/QGS 内部会议）的原句、译文或内部代号，只写段号 / 时间点和错误类别（RULES §0，11-27）。

## APP-156 [HIGH] 2026-11-27 — 补充 APP-153/154（v1.2.1，正在做的不用中断）：重合成兜底要过滤 NaN；门禁加重合成计数；补一段覆盖 142 s 的试听；EXT 改动走 live_dub_ext v0.4.24；面向客户的文件不出现 confucius；隔离路径解压自检；主仓在脱敏完成前不要推 GitHub

开始时写 last_ack=APP-156。本条不通知用户。正在跑的三轮不用中断。下面各项能并进本轮的就并进，来不及的在打 zip 前补上。

### 1. 重合成兜底（补 APP-154 §1）
- 重合成时如果仍出现 NaN/Inf，或者有效帧数为 0：**不能**把含 NaN 的缓冲或乱码送进变速器。只保留 NaN 出现之前的有效帧；一帧有效的都没有，就用一段短静音兜底，保证不崩、不空。
- 分别统计 `n_resynth_triggered`（触发重合成的句数）和 `n_resynth_failed`（重合成仍失败的句数）。
- 打 zip 门禁加两条：`n_resynth_failed == 0`；60 s 墙钟兜底的日志行数 == 0。`n_resynth_triggered > 0` 时（克隆音色退回了预设 A），逐句列出段号、时间点、已生成的帧数，在 STATUS 里写明，不能静默放行。v1.2 里被丢掉的那一句（clone 臂 t≈142.3–147.1 s 的段）这次的结果要单独列出：用的音色、生成帧数、配音时长。
- `shared\listen_v121\` 再加第 4 段：clone 臂 138–160 s 的 48 kHz 原始混音 wav，用户要听这一句。

### 2. EXT 改动走仓库（补 APP-153 §3/§4、APP-154 §2）
- `ext/` 下的改动都提交到 live_dub_ext 仓库，升 **v0.4.24**，然后 `git push github`，打包用仓库里的发行构建脚本（`release/build_release.py`）生成。改动范围：路径脱敏、去掉 Confucius4（包括 `popup.html` / `popup.js` / `manifest.json` 的 name/description）、`release=true` 只留 tabCapture。不要只改包里的副本。
- 打 zip 前的白名单加一条：面向客户的文件（README*、USER_GUIDE.md、manifest.json、popup.*、release.json、Start_*.bat、GUI 标题字符串）里大小写不敏感地搜 `confucius`，命中数应为 0。内部模块名和缓存目录按 APP-154 §2 保留并列清单。
- 解压自检改到和开发目录**没有父子或兄弟关系**的隔离路径（例如 `C:\Temp\verify_v121\LiveCaption_MiniMVP_v1.2.1\`）。在那里同时跑 App 的 `--check` 和一次 EXT 桥接启动，确认桥接从新包名下正确找到 app 根目录和模型（app_root 寻址），日志里有「ASR 就绪（Qwen3-ASR 0.6B …）」「MT 就绪（Hy-MT3 …）」。跑完删掉。

### 3. 脱敏完成前，主仓不要推 GitHub（补 APP-155）
- APP-144 ① + APP-155 的历史改写完成之前，`confucius4-openvino` 主仓**不要 `git push github`**。v1.2.1 的提交照常做在本地，commit 号写进 STATUS。live_dub_ext 仓库里没有 status/，照常推。
- APP-155 的扫描替换范围扩大到主仓所有受控文本文件，包括 `status/archive/**`、`notes/**`、`*_detail_*.md`；如果 hy_bench 的 md 在仓内，也一起扫。

### 4. 克隆臂的段数和滞后（补门禁报告）
- v1.2 的 clone 臂是 168 段，另外两臂是 123 段。预期原因是克隆模式下 EXT 会在换说话人和男女声切换处多切（split_by_speaker / split_by_gender，v0.4.21）。请从 v1.2.1 clone 臂的 bridge stats 报 `n_gender_splits` 和说话人切分次数，确认是这个原因。
- 三轮测试脚本的排空等待上限放宽到 420 s（外面有 machine_lock 的 240 分钟硬超时兜底）。
- README 里「同时开保留背景音和音色克隆、讲话密集时」的最大滞后，按 v1.2.1 clone 臂的实测写（v1.2 是约 5.6 分钟）。

## APP-157 [HIGH] 2026-11-27 15:10 — 交接：reviewer 代 App 推进了 v1.2.1，网络马上断开，请接手把剩下几步做完（打 zip 之前的最后几步）

开始时写 last_ack=APP-157（APP-153~156 一并视为已读）。本条不通知用户。

### reviewer 已经做完的（不用重做，写进 STATUS 即可）
1. **机器锁**：14:24 回收了 APP 留下的残留锁（`machine_lock.py reclaim` → `MACHINE_LOCK.released_stale_1795760800`）。
2. **防待机**：`.tmp_recover_app\_keepawake.py` 的 `_STATE` 加了 `ES_DISPLAY_REQUIRED (0x2)`（原文件备份为 `.bak_reviewer`）。原因：A 的系统日志显示进入新型待机的原因是 Idle Timeout（屏幕关掉触发），只申请 SYSTEM_REQUIRED 挡不住。
3. **clone 臂已经重跑完，并且排空**：从 reviewer 的 SSH 会话前台跑 `run_arm3_app154.py`。
   - 第一次用 drain-cap 300：媒体结束时 71 段待配，300 s 后还剩 11 段（不是丢句，是没等够）。结果备份为 `results\app\app154_arm3_drain300.json`，输出目录改名为 `three_arms\bgkeep_on_clone.drain300`。
   - 脚本已改为 `--drain-cap 600` 后重跑，结果 `results\app\app154_arm3.json`：
     - n_submitted 170 / n_emitted 170、n_error 0、媒体结束时 81 段待配 → 排空后 0（drained_to_zero=true）；
     - asr/mt/tts 168/168/168，dubs 170，n_dropped 0，n_empty_dub_with_text 0；
     - tts_runaway 0、tts_resynth 0、tts_wall_fallback 0、bg_late_blocks 0；
     - dub_late p50 254.7 s / p90 512.1 s / max 566.3 s，synth_rtf 1.309。
   - 前两臂（关/开）沿用你 12:33/12:44 的结果：123/123 段，滞后 p50 3.2/11.5 s、max 51.0/88.1 s，失控 0、丢句 0。
   - 更早那次被打断的目录改名为 `three_arms\bgkeep_on_clone.stale_1427`（里面有一个被占用的 blob，删不掉，不用管）。
4. **EXT v0.4.25 已改好，尚未提交**（APP-156 §1）。`live_dub_ext` 工作区里有这几处未提交的改动：
   - `ext/engine_runtime.py`：
     - `_finite_prefix()`：NaN/Inf 之后的部分截掉，按失控处理并重合成；
     - TTS 无音频时返回 reason `"empty audio"`（以前返回 None 会变成空配音）；
     - 截短兜底也只保留有效部分；
     - 都失败时下发 0.3 s 静音占位；
     - 新计数 `tts_resynth_failed`、`tts_nan_cut`，已加进 stats。
   - `ext/version.py`、`extension/manifest.json`：0.4.24 → 0.4.25。
   - 新测试 `tests/test_ext0425_tts_fallback.py`：5/5 PASS。
   - 全量测试（`.tmp_run_all_tests_v0425.py`，要设 `PYTHONUTF8=1`）：14 个文件 rc≠0，和 v0.4.22/0.4.23 那几次是同一批旧失败。但 `test_ext_selfcheck` 3 个（以前 2 个）、`test_p1_plumbing` 7 个（以前 6 个）各多了 1 个，**请先查清这 2 个是 v0.4.25 引起的，还是换成 v1.2.1 包的 python/路径（包名去掉了 Confucius4）引起的**，是 v0.4.25 的问题就修掉。

### 你接着要做的（按顺序）
1. 查清上面多出来的 2 个测试失败 → 提交 live_dub_ext：`EXT v0.4.25: NaN/empty TTS output never becomes an empty dub (APP-156 §1)` → `git push github`。
2. 把 v0.4.25 放进 `LiveCaption_MiniMVP_v1.2.1\ext\bridge\`，只换 `engine_runtime.py`、`version.py`。**包里的 `ext/extension/manifest.json` 只改 version 字段**，不要用仓库版本覆盖（包里是 release=true、只留 tabCapture）。
3. 用 v1.2.1 实测数字改写 README_zh/en 的滞后说明（目前写的还是 v1.2 的 29/51/95 s、161/225/338 s）：
   - 关背景音：中位 3 s，最大 51 s；
   - 开背景音：中位 12 s，最大 88 s；
   - 开背景音 + 克隆：中位约 4 分钟，最大约 9.5 分钟，媒体结束后还要约 7 分钟才播完。
   - 写明：克隆在 NPU 上合成较慢，**讲话密集的场景建议不开克隆**（克隆默认关闭）；停顿能让配音追上。
4. 切试听段：用 `C:\Users\Trekker-PTL\shared\cut_v121.py`（reviewer 已放好），用包内 python 跑，输出到 `shared\listen_v121\`，共 4 段（含 138–160 s 那段）。
5. 跑白名单（`.tmp_app153_gate.py`，确认还是全 PASS），再打 zip：`.tmp_recover_app\v121_make_zip.py`（reviewer 已按 v1.2.1 改好路径）。
6. 隔离路径解压自检：`.tmp_recover_app\v121_zip_extract_check.py`（解压到 `C:\Temp\verify_v121`）。另外在解压出来的那份上起一次 EXT 桥接，看到「ASR 就绪（Qwen3-ASR 0.6B …）」「MT 就绪（Hy-MT3 …）」两行，然后停掉（APP-156 §2）。
7. 写 STATUS，发 STATUS 邮件，门禁表用 .txt 附件。
- 计时作业一律用 `machine_lock.py run`，后台起，保证会话断了作业还在。
- 不要摘抄测试片段原句（RULES §0）。
- `confucius4-openvino` 主仓在脱敏完成前不要推 GitHub（APP-156 §3）。

## APP-160 [NORMAL] 2026-11-30 09:09 — v1.2.1 zip（11-28 21:00:42，5 323 331 425 B）reviewer 从 zip 独立复核：包内容 PASS；共享工作树不干净、STATUS 一处 EXT 版本说法错误、release.json 一行旧版本号残留

**reviewer 读了什么**：直接只读打开 `C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.1.zip`（zipfile 只读，未解压到包目录、未改包）；`shared\bgkeep\e2e_app154|e2e_app156\three_arms\*\_summary.json / bgkeep_e2e.json / bridge.log`；`git -C confucius4-openvino`（origin/live-dub-ext、status）；`shared\tools\machine_lock.py`。

**通过的项（不用动）**
1. EXT = v0.4.25：`ext/extension/manifest.json` version 0.4.25，`ext/bridge/version.py` EXT_VERSION 0.4.25；`ext/bridge/engine_runtime.py` 与 `4868a29`/`9b8ade4` 的 `ext/engine_runtime.py` 逐字节相同（最后一次改动是 `0069f89`）；`_finite_prefix`（L1019）、`(None, "empty audio")`（L1097）、0.3 s 静音兜底（L974）、计数器 `tts_resynth_failed`/`tts_nan_cut` 都在。`player.js` 按 LF 归一后与 `4868a29` 相同，U+FFFD 0 处。manifest.json 与 git 的差异只有 release=true、captureModes 只留 tabCapture（发布版改写，符合预期）。
2. 三轮：app156（11-27 15:44 起，bridge.log 标 v0.4.25，engine_runtime 15:23:55 已是最终版）三臂 rc=0，提交=下发（123/123、123/123、170/170），n_pending=0，drained_to_zero=true；bridge.log 里「失控」「重合成」「静音占位」「截短」「墙钟兜底」「TTS 调用失败」都是 0；n_dropped / dub_dropped / n_dropped_dub / n_error 都是 0。app154 三臂（v0.4.24）同样 0 失控、0 丢句。
3. README 的区间与实测一致：关背景音 p50 3.2/41.1 s、max 51/197 s；开背景音 11.5/74.1 s、88/287 s；开背景音+克隆按较慢的 app154：p50 255 s、max 566 s、排空 403 s（app156：107 s / 388 s / 201 s）。
4. 无 CUDA 运行库（无 cuda/cudnn/cublas DLL、无 torch；只有 tts_cuda*.py 代码文件和 numba 自带的 cuda 子包）；音频只有 `models/qwen3tts/voices/preset_A.wav`，无克隆音色；包内条目名 0 处含 Confucius4；无 ACCEPTED。MT3：目录名 `mt3-int8sym-cw-q`，hidden_size 2048 / 32 层，bin 1 792 991 738 B。**注意：MT2 的 config 和 bin 大小与 MT3 完全一样**，只靠「config 维度+目录名+大小」分不出两者；reviewer 另做了固定偏移切片比对：与 `hy_bench\ov\mt3-int8sym-cw-q` 3/3 相同、与 mt2 0/3；generation_config / special_tokens_map / tokenizer_config 与 mt3 相同、与 mt2 不同 ⇒ 确认是 MT3。
5. `machine_lock.py` 为 v2（L101 `_atomic_write`，L148 写 `module:`/`pid:` 行）；复核时没有 MACHINE_LOCK。

**要你做的（不重打 zip、不改包、不签 ACCEPTED，等主会话通知）**
1. **共享工作树不干净**：`git status` 有 2 个已跟踪文件有改动——`status/app/CORRECTIONS_APP.md` +271 行（APP-155–157 一直没提交）、`status/app/STATUS_APP.md`（§257–§262）；另有 1682 个未跟踪文件（305 个是 11-26 之后的，其中包括 `.tmp_recover_app/_app15x_*.py`、`_app25x_*.py`、`.tmp_new_backlog.py`）。本条执行一次（是 APP-159「待命轮不提交」的一次性例外）：把这两个 status 文件提交并推送；`.tmp_recover_app/`、`.tmp_*.py` 以及 App 自己的 `results/app/` 临时产物加进 `.gitignore`（**不要删文件**；其他模块的 status/asr 等不要动）。验收：`git status --short -- status/app .tmp_recover_app .tmp_new_backlog.py` 输出为空，并贴出提交号。
2. **STATUS 错误说法**：§261/§262 写「v1.2.1 仍钉 EXT v0.4.21 `b2a4978`」，与 zip 实际不符（包内是 v0.4.25，与 4868a29 相同）。在下一节写一行更正，引用本条。
3. **release.json 残留（客户可见，不挡发版）**：包内 `release.json` 的 `v1.2_changes` 里有一行写「EXT 升级到 v0.4.24」，而同一文件 `ext.version` 写的是 0.4.25。只登记，下次出包时改；要不要为这一行重打由用户决定，本条不要求重打。
4. **发版后改进（不挡发版）**：(a) `bgkeep_e2e.json` 的 stats_full 里没有导出 `tts_resynth` / `tts_resynth_failed` / `tts_nan_cut`，这次只能靠 grep 日志得出 0，以后三轮要把这几个计数器写进结果 json；(b) 0.3 s 静音兜底没有单独计数器（它和「截短兜底」一起计入 `tts_resynth_failed`），建议加 `tts_silence_fallback`；(c) `tts_runaway` 在异常（error:）和空音频时也会加 1，并不只代表音频超长，建议分开计数。「重合成后再次超长」会计入 `tts_resynth_failed`（L952–971），这一点没问题。

验收：第 1、2 条做完写进 STATUS 下一节（含提交号），并按 T-MAIL-003 发 STATUS 邮件。
