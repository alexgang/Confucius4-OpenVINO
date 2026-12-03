"""ASR-071 execution round: write STATUS section 106.

Backup first, archive section 105 verbatim, fixed-point self-size, gates.
"""
import io
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
STATUS = os.path.join(HERE, "STATUS_ASR.md")
BACKUP = STATUS + ".bak_asr071"
ARCHIVE = os.path.join(os.path.dirname(HERE), "archive", "STATUS_ASR_sec106_upto_20261203.md")

MAX_BYTES = 40000
MAX_LINES = 160

HEAD = [
    "last_ack: ASR-071",
    "更新时间: 2026-12-03 11:05",
    "自指大小: __SZ__",
    "当前任务: 🟢 **ASR-071 [NORMAL] 已执行**：reviewer 更正 ASR-070 ⇒ 12-02 11:00 的 asr-int4-npu-full（PID 18604）是**用户在另一 WorkBuddy 会话（asr_eval）** 启动的、非本 ASR 线程 ⇒ **「你违规自启」的追责认定撤回**；reviewer 并确认 §105 的处理（作业已自然结束、锁非本线程故未删、未 kill）是**对的**。🔴 **新纪律入账**：凡不是本线程启动的进程或锁，一律**不结束、不删除**，只在 STATUS 里记录。本轮读到 MACHINE_LOCK 首行 = `companion 17188 2026-12-03 10:55:10 machine_lock.py COMP-002 task03a desktop-trial verification`（module=companion、pid=17188、job_pid=1184、timeout_min=25，`machine_lock.py status` = HELD live job）⇒ 非本线程 ⇒ 未动、未删、未结束，只记录。ASR-071 明写「本条不需要回邮件」⇒ 未发 STATUS 邮件。回到 ASR-069 待命。",
    "阻塞 / 待用户决定: 🟢 **本模块无阻塞**（last_ack=ASR-071）。🟡 **待 reviewer 知悉**：另一会话（asr_eval）的包装脚本与用户指令不属本模块，本模块不改、不删、不结束；若要把该 INT4 NPU 评测产物纳入本模块结论请另下纠偏。沿用未闭项（不变）：README 四后端表（v1.2.1）；§101.3 旁路失败归因缺口；修前 v0.4.18/5121d99 对照臂；分离人声 16 kHz wav；RTF 0.067 口径；LOCK-001 acquired/released 验收；配音迟到 App/TTS 口径；NPU 前缀截断处置。",
    "已压缩: 原文见 `status/archive/STATUS_ASR_upto_20261030.md`；纠偏归档见 `status/archive/CORRECTIONS_ASR_closed_upto_20261030.md`（全量原文备份 `CORRECTIONS_ASR_full_before_compress_20261030.md`）。 §80 全文归档见 `status/archive/STATUS_ASR_sec80_upto_20261115.md`。",
]

RECENT_NEW = "- 2026-12-03 11:05 **§106（ASR-071 [NORMAL] 更正 ASR-070：追责认定撤回 ＋ 新纪律「不是本线程的进程/锁一律不结束不删除，只记录」）**：reviewer 已查明 12-02 11:00 的 asr-int4-npu-full（PID 18604）是**用户在另一 WorkBuddy 会话（asr_eval）** 启动的、非本 ASR 线程 ⇒ **撤回「你违规自启」的追责认定**，reviewer 确认 §105 的处理（未删锁、未 kill）为**对的**。🔴 新纪律入账。11:00 读 MACHINE_LOCK 首行 = `companion 17188 2026-12-03 10:55:10 machine_lock.py COMP-002 task03a desktop-trial verification`（module=companion、status=HELD live job）⇒ 非本线程 ⇒ **未删、未改、未结束，只记录**。ASR-071 明写「本条不需要回邮件」⇒ 未发 STATUS 邮件；回到 ASR-069 待命。产物：`notes/asr_s106.md` ＋ `status/archive/STATUS_ASR_sec106_upto_20261203.md`。"

PTR105 = "- ✅ **§105 ASR-070 执行（2026-12-02 11:40–11:56）**：**全文已归档** ⇒ `status/archive/STATUS_ASR_sec106_upto_20261203.md`（🔴 原标题含「越权」定性，已由 §106.1 按 ASR-071 更正与撤回）"

SEC106 = """### §106 ASR-071 更正 ASR-070：12-02 11:00 的 INT4-NPU 作业非本线程启动、追责认定撤回；新纪律「不是本线程的进程与锁一律不结束不删除，只记录」（2026-12-03 10:55–11:05）
> 🔴 **ASR-071 [NORMAL] 已执行**：last_ack 改写为 ASR-071；纠偏文件 `CORRECTIONS_ASR.md` 122 387 B / md5 `b702b4aeb6f4b9e2e676143b0868e325` / mtime 2026-12-03 08:58:56 +0800，`^## ASR-` 40 条、最大号 ASR-071；QQ 邮箱 after 12-02T00:00:00Z 收件 5 封（NAS T-008 两封 12-02 00:35 与 00:43、NAS 与 FQ 交接两封 12-03 00:54、本模块 12-02 03:51:33Z 自发件一封），spam 0 封 ⇒ 无 reviewer 邮件动作项，ASR-071 来自纠偏文件。
#### §106.1 更正内容（reviewer 已查明）
- 🟢 **撤回**：ASR-070 对本线程「你违规自启」的认定 —— reviewer 已查明该作业（PID 18604）是**用户在另一 WorkBuddy 会话（asr_eval）** 启动的，不是本 ASR 线程；reviewer 并确认 **§105 的处理是对的**（作业已自然结束、锁不是本线程的就没删、没 kill）。
- 🟡 **仍成立的技术事实**：该作业确实绕过规范锁（自写包装器写 `wrapper_pid` 字段、系统级 MACHINE_LOCK.os 未持有）⇒ 但**归责对象不是本线程**；本模块不改动另一会话的脚本与指令。
#### §106.2 新纪律（入账）
- 🔴 **凡不是本线程启动的进程或锁，一律不结束、不删除，只在 STATUS 里记录** —— 先核对锁首行与字段确认归属，再只记录、不介入。
#### §106.3 本轮实测：MACHINE_LOCK 首行不是本线程 ⇒ 未动
- 🟢 本轮读 `shared/MACHINE_LOCK` 首行 = `companion 17188 2026-12-03 10:55:10 machine_lock.py COMP-002 task03a desktop-trial verification`，字段 `module: companion` / `pid: 17188` / `job_pid: 1184` / `timeout_min: 25` / `host: LAPTOP-0GDQGD3I`；`machine_lock.py status` = **HELD (live job)** ⇒ 属**其它模块的活作业**、非本线程 ⇒ 按新纪律**未删、未改、未结束**，只记录。
#### §106.4 待命与邮件
- 🟢 回到 ASR-069 待命规则：无新纠偏就只写一行待命，不自查、不改脚本、不跑测试、不占机器锁、不提交、不发 STATUS 邮件。**ASR-071 明写「本条不需要回邮件」** ⇒ 本轮**未发** STATUS 邮件。
#### §106.5 纪律与产物
- 本轮只读（纠偏/STATUS/邮件/机器锁），未 kill 进程、未删锁、未取机器锁、未跑推理/计时/WER/分离器、未改交付文件、未动 live_caption/、未改 EXT 源码、未打包、未调 MiniMax。§105 全文逐字归档 ⇒ `status/archive/STATUS_ASR_sec106_upto_20261203.md`；明细 ⇒ `notes/asr_s106.md`（LF）。ASR-069 历史待命标记行按 ≤160 行门禁裁剪，保留最近 3 条（12-02 10:39 / 12:55 / 13:56）。"""


def main():
    raw = io.open(STATUS, "rb").read()
    lines = raw.decode("utf-8").split("\r\n")
    if lines and lines[-1] == "":
        lines.pop()

    if not os.path.exists(BACKUP):
        shutil.copy2(STATUS, BACKUP)
        print("backup ->", BACKUP)

    # content-based anchors (0-based)
    i105 = next(i for i, l in enumerate(lines) if l.startswith("### §105 "))
    istandby = next(i for i, l in enumerate(lines) if l.startswith("待命，"))
    assert i105 < istandby
    sec105 = lines[i105:istandby]
    assert sec105[0].startswith("### §105 ")

    archive_body = (
        "# STATUS_ASR §106 归档（§105 全文逐字）\n\n"
        "> 归档时间 2026-12-03 11:05；来源 status/asr/STATUS_ASR.md.bak_asr071"
        "（§106 写入前的基线，%d B / %d 行）。\n"
        "> 格式与 status/archive/STATUS_ASR_sec103_upto_20261127.md 一致"
        "（全文逐字，不改一字）。\n\n"
    ) % (len(raw), len(lines))
    archive_body += "\n".join(sec105) + "\n"
    io.open(ARCHIVE, "w", encoding="utf-8", newline="\n").write(archive_body)
    print("archive ->", ARCHIVE, "|", len(archive_body.encode("utf-8")), "B |", len(sec105), "lines")

    # mid = lines[6:i105]
    mid = lines[6:i105]
    irh = next(i for i, l in enumerate(mid) if l == "## 最近更新")
    mid.insert(irh + 1, RECENT_NEW)
    # drop the oldest archived-section pointer (keep only the most recent 3 sections)
    mid = [l for l in mid if not l.startswith("- ✅ **§102")]
    mid.append(PTR105)
    mid.append("")

    standby_tail = lines[istandby:]
    keep_standby = standby_tail[-3:]
    standby_new = ["待命，last_ack=ASR-071，2026-12-03 11:05"]

    all_lines = list(HEAD) + mid + SEC106.split("\n") + keep_standby + standby_new

    def compose(sz):
        h = list(all_lines)
        h[2] = "自指大小: " + sz
        while h and h[-1] == "":
            h.pop()
        return ("\r\n".join(h) + "\r\n").encode("utf-8")

    sz = "00000 B / 000 行"
    for _ in range(25):
        out = compose(sz)
        real = len(out)
        n = out.count(b"\r\n")
        new = "%d B / %d 行" % (real, n)
        if new == sz:
            break
        sz = new
    out = compose(sz)
    real = len(out)
    n = out.count(b"\r\n")
    final = "%d B / %d 行" % (real, n)
    if final != sz:
        sz = final
        out = compose(sz)
        real = len(out)
        n = out.count(b"\r\n")

    print("self-size =", sz, "| real =", real, "B /", n, "lines")
    if real > MAX_BYTES:
        raise SystemExit("BYTE GATE FAIL: %d > %d" % (real, MAX_BYTES))
    if n > MAX_LINES:
        raise SystemExit("LINE GATE FAIL: %d > %d" % (n, MAX_LINES))
    if out.count(b"\r\n") != out.count(b"\n"):
        raise SystemExit("mixed line endings")
    if not out.endswith(b"\r\n"):
        raise SystemExit("no trailing CRLF")

    io.open(STATUS, "wb").write(out)
    chk = io.open(STATUS, "rb").read()
    c3 = chk.decode("utf-8").split("\r\n")[2]
    assert c3 == "自指大小: %d B / %d 行" % (len(chk), chk.count(b"\r\n")), "self-size mismatch: " + c3
    print("OK: STATUS written, self-size==real, CRLF clean, trailing CRLF")


if __name__ == "__main__":
    main()
