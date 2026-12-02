# -*- coding: utf-8 -*-
"""APP-165/166：追加 STATUS §268/§269（字节层，混合行尾保真）。"""
import io, os, hashlib, shutil

P = 'status/app/STATUS_APP.md'
b = open(P, 'rb').read()
shutil.copy2(P, P + '.app166.bak')
assert b.count(b'\r\n') == 57 and b.count(b'\n') == 67, (b.count(b'\r\n'), b.count(b'\n'))

s = b.decode('utf-8')
ops = []
def rep(old, new, tag):
    global s
    c = s.count(old)
    assert c == 1, (tag, c)
    s = s.replace(old, new, 1)
    ops.append(tag)

# 头部：last_ack + 更新时间（实测 2026-12-02 10:59:41）
rep('last_ack: APP-164（＋LOCK-002）\n更新时间: 2026-12-02 09:21',
    'last_ack: APP-166（＋LOCK-002）\n更新时间: 2026-12-02 10:59:41', 'header')

SEC268 = r"""
## §268 执行 **APP-165**（`last_ack` APP-164 → **APP-165**，2026-12-02 10:59）｜CLI 冷启动收尾与计数漏洞修复（§1）＋ 门禁脚本（§3）＋ 命名 v1.2.2（§4）｜🟡 §2 NPU 冷编译测量**脚本就绪但未启动**：机器锁 HELD（companion COMP-001）⇒ 按 APP-165 §5「排队即可」不抢锁

**通道**：QQ 邮箱 `[APP]` 最新仍是 APP-159 ⇒ 无新邮件纠偏；LAN `CORRECTIONS_APP.md` 有 **APP-165 / APP-166** 两条 ⇒ 本条执行 APP-165，下条 §269 执行 APP-166。开工基线 `CORRECTIONS_APP.md` SHA256 `f4f777a2…dcafc7` / 68 794 B / mtime 10:34:37 / 22 条。

### §1 冷启动收尾与计数（🔴 reviewer 实测漏洞 → 已修 dev）
- **卡点定性**（只读代码探查，未跑真机）：
  - 60 s 臂丢 21 句：`live_caption_app.run_cli()` 收尾「等 TTS ready」硬编码 **120 s** < 空缓存 NPU 冷编译实测 **~430 s** ⇒ 超时后 pending 未就绪 ⇒ `_cli_flush_pending()` 不补发 ⇒ 句子静默丢弃（既有 dropped/failed 账本都落不到）。
  - 480 s 臂 900 s 不退出：`_drain_to = max(120, 1.5×积压)` **无上界** ⇒ 积压大时 drain 可拖数百秒，叠加 `s.ended.wait(120)` / `mt.wait_idle(180)` / spk flush(30) ⇒ 900 s 不退出。
  - `tts_worker.run()` EOF 直接 `self._stop.set()` ⇒ 冷编译期排队句既没合成也没计数；三线程 daemon 无 join/哨兵。
  - `_telemetry_snapshot`（`tts_worker.py:3101`）3 处调用（2630 无播放器错误分支 / 2693 正常 / 2946 看门狗）**全部显式传 `limiter`** ⇒ APP-163 要求已满足，**无需改动**。
- **修法（dev 源码，不碰包）**：
  - 新增 `live_caption/app165_finalize.py`：`wait_ready_bounded(state_fn, pending_count_fn, timeout_s)` 与 `drain_timeout_cap(backlog, cap)` 两个**有界**原语（纯逻辑，可单测）。
  - `live_caption/live_caption_app.py`：新增 `--tts-ready-timeout`（默认 600 s，覆盖冷编译 ~430 s）/ `--tts-drain-cap`（默认 300 s）；收尾等待改走有界原语并打日志；超时未就绪 ⇒ `clear_on_worker_failure()` **计入丢弃**（不再静默）；drain 超时加上界；`run_cli()` **返回 rc**（有丢弃 ⇒ rc=2），`main()` 用 `sys.exit(run_cli(args) or 0)` 传播。numstat **+45 / −7**，CRLF/LF 原样（0 CRLF）。
  - `live_caption/tts_worker.py`（CRLF 全文件，字节层重建保真）：新增 `--eof-ready-timeout` / `--eof-drain-cap`；`load()` 完设 `_model_ready=True`；EOF/quit 后**等就绪（有界）→ 排空队列（有界）→ 超时未合成 emit `dropped` 事件**（主进程计入 n_dropped）+ `_eof_lost` ⇒ `main()` 返回 **rc=2**。numstat 见 git；CRLF **5173 未变**。
- **单测**：`results/app/test_app165_finalize.py` ⇒ **21/21 PASS**（含反证 3 组：上限 120 s 必超时 / cap 改动改变结果 / 零超时单次轮询；接入点 AST 校验 12 项）。证据 `results/app/app165_finalize_test.json`。**反证组曾 1 项 FAIL，定位为测试脚本自身闭包绑定 bug（绑错时钟），修正后全过——非产品缺陷**。

### §2 NPU TTS 冷编译 +430 s 原因（🟡 脚本就绪，真跑待锁）
- 测量脚本 `results/app/app165_npu_cold_compile_measure.py`（已 `py_compile` 通过）：ABBA 顺序 `turbo=1,0,0,1` 各两次、**每臂独立空缓存**、只发 quit 测编译/加载不跑素材推理、包内 python（APP-120）、解析每子模型/静态桶编译日志与 `模型加载完成 X s`。
- 🔴 **本轮未启动**：开工前后两次 `machine_lock.py status` 均为 **HELD (live job)**，companion 模块 `COMP-001 step3 final desktop run`（PID 23352 / job_pid 20476，10:57:56 起，timeout 60 min）⇒ 按 APP-165 §5「现在 reviewer 的实验占着锁，排队即可」**不抢锁、不手工建/删 MACHINE_LOCK**。锁空闲后按脚本 docstring 的命令排队执行。**只报数字和原因，不改出厂设置**——承诺未违反。

### §3 出包门禁（脚本就绪，真跑待锁）
- `results/app/app165_empty_cache_gate.py`（`py_compile` 通过）：判据＝包外隔离（不在 dev 树）/ TTS 默认 NPU / 空缓存冷启动就绪且合成出声 / rc=0 / 暖缓存对照更快或相等。真跑同样需机器锁（与 §2 一并排队）。

### §4 命名（已记录，不动旧包）
- 下一版 MiniMVP 定名 **LiveCaption_MiniMVP_v1.2.2**；`v1.2.1`/sp7 的 `*_RETIRED_BAD_20261202.zip` 与目录**一律不碰、不用来打包或测试**。本轮未打包、未签 ACCEPTED（打不打包等用户定，APP-165 §5）。
- **本条状态：§1 已完成（代码+单测）；§2/§3 脚本已完成、真机测量待机器锁空闲排队执行；§4 已记录。不报 SHA。**
"""

SEC269 = r"""
## §269 执行 **APP-166**（`last_ack` APP-165 → **APP-166**，2026-12-02 10:59）｜§1 hook 修补（词表只从参考源 / `.tmp` 路径段 / 提交说明 / stdin refs / 解释器 fail-closed / 跟踪引用）＋ §2 sp9 源文件与闸门（🔴 只改源、不出包）

### §0 用户决定（已记录）
sp8 原样交客户（**不重打、不改 sp8 zip/目录**）；GitHub 历史本轮**不再改写、不强推、不动 main 历史**；SpecialMVP sp9 要带 `models/bgsep`（保留背景音）。本轮全程遵守：未打包、未强推、未改 sp8 包。

### §1 hook 修补（🔴 6 项缺口 + 正反测试，全部完成）
- **词表改只从参考源**：`results/app/_app166_make_reference_phrases.py` 从 reviewer 指定源生成 `shared/redact/meeting_phrases.txt`（仓外）：SPE `reports/c026_minimax_raw.json`（22 156 文本）+ `reports/spe_61min_transcript.txt`（226）+ `reports/c026_minimax_transcript.txt`；QGS `C:/Users/Trekker-PTL/video_subs/out/*_Q3_26_Earnings_2.txt`（179）。hy_bench 本机为空 ⇒ 无可用 SPE 参考译文，**如实登记**。**不再并入任何 `results/app/**` App 自己输出**。规则按 APP-164 §3：中文连续 ≥12 汉字 / 英文 ≥6 词、按句切片段（≤200 字符），逐条合规断言。新词表 **2 973 条 / 归一 2 846 条**，证据 `results/app/app166_reference_phrases.json`（含各源条数、SHA256、与旧 App 输出词表的新增/移除计数，不抄原句）。
- **`.tmp*` 按路径段拦**：`app163_commit_guard.path_violation()` 改为遍历路径每段，`x/.tmp_recover_app/y` 也被拦（旧只看文件名）。
- **提交说明纳入扫描**：guard 新增 `commit_messages(base)`（`git log --format=%H%x00%B%x00`），push 模式下逐条过内容闸，命中记 `<commit-msg:xxxxxxxx>`。
- **pre-push 读 stdin refs**：guard 新增 `stdin_push_refs()` 解析 `<local_ref> <local_sha> <remote_ref> <remote_sha>`，写进 `--json-out` 的 `push_refs`；**不写死** `origin/main..HEAD`。实测喂一行 refs ⇒ `push_refs` 正确落盘 1 条。
- **解释器 fail-closed**：`git_hooks/{pre-commit,pre-push}` 与 `.git/hooks/` 两个安装件**共 4 份**同步改：先探 3.13.12 两路径 → 再 `command -v python` → **全找不到 ⇒ `exit 2` 阻断**（不再静默放行）。
- **跟踪引用修正**：本地 `refs/remotes/github/main` 与 `github/HEAD` 由 `56d71d0b` → **`0416c3fa`**（＝远端实际 HEAD），用 `git update-ref` 只改本地引用，**未强推、未改 main 历史**。
- **正反测试**：`results/app/test_app166_hook.py` ⇒ **17/17 PASS**（正：路径段拦/源合规/内容命中/两函数存在/4 hook fail-closed；反：旧实现漏 `.tmp` 目录/词表缺失 fail-closed/无命中不误报/正常 STATUS 放行）。guard push 模式实测 1989 条旧词表→新 2846 条已生效。
- **§267 说法更正**：§267 的「19 PASS / 0 FAIL」「22 PASS / 0 FAIL」是**按旧（App 输出）词表**得出的验收数字；按 reviewer 词表复核，**main 上仍有 54 个路径含片段，用户 12-02 决定暂不改写历史**（本条 §0）。故 §267 这些数字**仅为当时旧词表口径下的判据结果**，不代表「main 已无片段」。
- **本条状态：§1 已完成（含正反测试 + 发信）；§2 见下。不报 SHA。**

### §2 sp9 源文件与闸门（🔴 只改源与闸门，不出包）
- `results/app/specialmvp_sp9_prepare.py`（只读 sp8）⇒ `results/app/app166_sp9_prepare.json`：列出 sp9 必须修的 **12 项缺陷**（7 个客户文件敏感词、2 个内部文件需移出、pyvenv 写死开发机路径、Scripts exe 内嵌开发机路径、缺 `models/bgsep`、README_en MT 默认 GPU.0 冲突）。
- `results/app/specialmvp_sp9_gate.py`（**增强出包闸门**，`py_compile` 通过）：14 项判据（客户文件去敏 / 移出 G4_WHITELIST+README_perftest / pyvenv 无开发机路径 / 二进制 shebang 与内嵌解释器扫描 / MT 默认一致 NPU / `models/bgsep` 非空 / EXT v0.4.25+4868a29）。**双向验证**：对 sp8 ⇒ **1 PASS / 13 FAIL**（判据有鉴别力）；对构造的干净包 ⇒ **14/14 PASS**。证据 `results/app/app166_sp9_gate_selftest.json`。
- 🔴 **未出包、未改 sp8/任何客户包**；EXT 固定 v0.4.25（`4868a29`）；出包留待用户明确指示（用户级纪律：不通知不打包）。
"""

s = s.rstrip('\n') + '\n' + SEC268 + SEC269
# 字节层写回（保留原有混合行尾：新块用 LF）
out = s.encode('utf-8')
tmp = P + '.app166.tmp'
with open(tmp, 'wb') as f:
    f.write(out)
os.replace(tmp, P)
vb = open(P, 'rb').read()
assert vb == out
# 不变式：旧正文逐字未变（除头部两行）
oldb = open(P + '.app166.bak', 'rb').read()
assert oldb.count(b'\r\n') == vb.count(b'\r\n')   # CRLF 数不变（新块全 LF）
assert oldb.decode('utf-8').split('## §268')[0].replace(
    'last_ack: APP-166（＋LOCK-002）\n更新时间: 2026-12-02 10:59:41',
    'last_ack: APP-164（＋LOCK-002）\n更新时间: 2026-12-02 09:21'
) == vb.decode('utf-8').split('## §268')[0], '旧正文被改动'
print('OK ops=', ops, 'bytes', len(oldb), '->', len(vb),
      'CRLF', vb.count(b'\r\n'), 'lines', vb.count(b'\n') + 1)
