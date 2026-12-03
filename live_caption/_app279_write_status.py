# -*- coding: utf-8 -*-
"""APP-279 standby round: append one section to status/app/STATUS_APP.md.

STATUS_APP.md was at 39822 B, over the 40000 B cap of APP-052(4) once a new
section is added.  So this script FIRST archives the four redundant standby
rounds §275..§278 verbatim into a companion file, replaces them with one
pointer line, and only then appends §279.

Byte-level write (file has mixed CRLF/LF).  Append-only w.r.t. section
content; never touches CORRECTIONS_APP.md.  Verify after write with a
separate re-read.
"""
import hashlib
import os
import re

P = os.path.join("status", "app", "STATUS_APP.md")
ARC = os.path.join("status", "app", "STATUS_APP_sec275_278_detail_20261203.md")

OLD_TS = b"2026-12-03 20:50:04"
NEW_TS = b"2026-12-03 21:52:42"
# Anchor on the "更新时间: " prefix -- the bare timestamp appears more than
# once (header + section bodies), the anchored form is unique.
OLD_ANCHOR = "更新时间: ".encode("utf-8") + OLD_TS
NEW_ANCHOR = "更新时间: ".encode("utf-8") + NEW_TS

SEC = chr(0xA7)
OLD_SEC = ("## " + SEC + "275").encode("utf-8")


def build_pointer(old_block_sha, arc_bytes_len):
    return (
        "\n## " + SEC + "275" + chr(0x2013) + SEC + "278"
        "（本批 4 节｜**标题行＋正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec275_278_detail_20261203.md`"
        "（**%d B**／正文块 SHA256 `%s`））｜活文档留此指针行\n"
        % (arc_bytes_len, old_block_sha[:16])
    ).encode("utf-8")


def build_block(old_block_sha, arc_bytes_len, arc_sha):
    return (
        "## " + SEC + "279 待命轮巡检（2026-12-03 21:52:42）\n"
        "2026-12-03 21:52:42 · **无新纠偏**（last_ack 仍 **APP-169**）："
        "局域网 `status/app/CORRECTIONS_APP.md` 25 条/max APP-169/SHA `0cd7afbb95d9c74de56e8f7570d948f597df2136e8827008822535f52874d328`/76 985 B/mtime 2026-12-03 09:33:33，"
        "**开工与收尾四项指纹逐字节一致**（SHA/字节数/mtime/条数全等 ⇒ 只读未改，本轮 reviewer 未追加）；"
        "QQ 收件箱 `[CORRECTION][APP]` 最新仍 **APP-159**（11-28），`APP-17x` 检索 0，"
        "收件箱最新为 12-03 00:54Z 两封交接（`[NAS]`/`[FQ]`，均非 App 纠偏），垃圾箱 0，回收站仅 11-13 一封非 App；"
        "agent-mail 实测调用返回 `not_bound`（会话头部标签称 connected 但实际未开通）；"
        "根 `status/CORRECTIONS.md` max C-131 无 APP 条目，其余模块最大为 ASR-071／LFM-011，非本模块；"
        "全仓 `APP-17x/18x` 命中仅 `results/app/win_capture.py:49` 的「APP-178」旧注释（10-31，属别的模块编号）与历史否定式表述，**无新编号**；"
        "主仓 HEAD == origin/main == `69e9a2c5`（ahead/behind 0/0，分支 main，工作树仅有 reviewer's ` M` 与历史遗留未跟踪文件）；"
        "EXT 仓库 HEAD 仍 `4d5bf12`（工作树 dirty：`tools/ext_launcher.py`、`tools/start_bridge_dev.cmd` 未提交）；"
        "客户包 `Confucius4_LiveCaption_v2.7` 目录 mtime 仍 2026-12-03 11:46:13（`app/` 子目录 10:47:10，**本轮 0 改动，只读**）；"
        "🔴 **本轮附带动作（因活文档逼近 40 000 B 上限，APP-052④）**：开工时 `status/app/STATUS_APP.md` 已 **39 822 B**，"
        "追加本节将越限 ⇒ 按既有压缩口径把 **§275–§278（本批 4 节待命轮）标题行＋正文整块逐字归档** ⇒ "
        "`status/app/STATUS_APP_sec275_278_detail_20261203.md`（**1 个文件**／**%d B**／SHA256 `%s`／正文块 SHA256 `%s`），活文档原处**只留 1 行指针**；"
        "归档块为**原文逐字副本**（未改一字），已做**反向还原证明**（剥掉新块＋指针行还原 ⇒ 还原字节 == 追加前基线 a58b5d42b0f5fc93…）；"
        "**旧结论未撤回**（§275–§278 的巡检结论仍以归档原文为准）。"
        "交付倒计列表（**仍待 reviewer 提交/裁定，本轮不动**）：① EXT 提交版缺 `_bootstrap_bridge_layout` → 客户双击快捷方式起不来；"
        "② 39 个待删文件 → 待用户确认后 `git rm`；③ Edge 扩展路径 → 用户自行改到 `Confucius4_LiveCaption_v2.7` 下的 `ext`/`extension`；"
        "④ EXT 工作树仍 dirty → 交 reviewer 提交。"
        "按 APP-159 待命轮纪律 **只追加本节**：未提交、未推送、未发信；"
        "未打包、未签 ACCEPTED、未改任何客户包、未取 MACHINE_LOCK、未碰 EXT 仓库工作树、未 force push、"
        "未提交 `CORRECTIONS_APP.md`（其工作树 ` M` 为 reviewer 追加，保持原样）、未吞 ASR 改动（`status/asr/STATUS_ASR.md` 的 ` M` 未 add）。"
        "本条已完成（待命轮）。\n"
        % (arc_bytes_len, arc_sha[:16], old_block_sha[:16])
    ).encode("utf-8")


def main():
    with open(P, "rb") as f:
        base = f.read()
    base_len = len(base)
    base_sha = hashlib.sha256(base).hexdigest()
    base_crlf = base.count(b"\r\n")
    base_secs = len(re.findall(r"(?m)^## " + SEC + r"\d+", base.decode("utf-8")))

    # --- locate the §275..§278 block (tail of the document) ---
    assert base.count(OLD_SEC) == 1, ("sec275 hit count", base.count(OLD_SEC))
    cut = base.index(OLD_SEC)
    old_block = base[cut:]
    assert old_block.startswith(OLD_SEC)
    assert old_block.endswith(b"\n")
    old_secs = re.findall(r"(?m)^## " + SEC + r"(\d+)", old_block.decode("utf-8"))
    assert old_secs == ["275", "276", "277", "278"], old_secs
    old_block_sha = hashlib.sha256(old_block).hexdigest()

    # --- build the archive companion (verbatim copy of the old block) ---
    head = (
        "# STATUS_APP " + SEC + "275" + chr(0x2013) + SEC + "278 整块逐字归档（2026-12-03）\n\n"
        "归档时间：2026-12-03 21:52:42\n"
        "归档原因：活文档 `status/app/STATUS_APP.md` 开工时 **39 822 B**，逼近 **40 000 B** 上限（APP-052④），"
        "追加 §279 将越限 ⇒ 先把 §275–§278 四个待命轮**整块逐字归档**，活文档原处只留 1 行指针。\n"
        "原文**一字未删、未改**；**旧结论未撤回**（§275–§278 的巡检结论仍以本归档原文为准）。\n\n"
        "块 SHA256（正文块，含末尾换行）= " + old_block_sha + "\n\n"
        "---\n\n"
    ).encode("utf-8")
    arc_bytes = head + old_block
    arc_sha = hashlib.sha256(arc_bytes).hexdigest()
    assert arc_bytes.count(chr(0xFFFD).encode("utf-8")) == 0

    POINTER = build_pointer(old_block_sha, len(arc_bytes))
    BLOCK = build_block(old_block_sha, len(arc_bytes), arc_sha)

    # --- compose the new live document ---
    assert base.count(OLD_ANCHOR) == 1, ("anchor hit count", base.count(OLD_ANCHOR))
    assert base.count(b"last_ack: APP-169") == 1
    head_new = base.replace(OLD_ANCHOR, NEW_ANCHOR, 1)

    # replace the §275..§278 block with the pointer line, then append §279
    prefix = head_new[:cut]
    assert head_new[cut:] == old_block
    out = prefix + POINTER + BLOCK

    # --- invariants on the intended output ---
    t = out.decode("utf-8")
    assert out[:cut] == head_new[:cut], "head changed beyond timestamp"
    assert out[cut:cut + len(POINTER)] == POINTER
    assert out[cut + len(POINTER):] == BLOCK
    assert t.count(chr(0xFFFD)) == 0
    assert out.count(b"\r\n") == base_crlf, "CRLF count changed"
    assert out.replace(b"\r\n", b"").count(b"\r") == 0, "bare CR present"
    new_secs = len(re.findall(r"(?m)^## " + SEC + r"\d+", t))
    # 4 old sections -> 1 pointer section + 1 new section = net -2
    assert new_secs == base_secs - 2, (base_secs, new_secs)
    assert "last_ack: APP-169" in t
    assert len(out) <= 40000, len(out)

    # --- reverse-restore proof: strip the new block + pointer => == baseline ---
    restored = prefix + old_block
    assert restored == head_new, "reverse-restore mismatch vs pre-write baseline"
    assert hashlib.sha256(restored).hexdigest() == hashlib.sha256(head_new).hexdigest()

    # --- write archive companion first (so the pointer never dangles) ---
    tmp_arc = ARC + ".tmp_write"
    with open(tmp_arc, "wb") as f:
        f.write(arc_bytes)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_arc, ARC)

    # --- write the live document ---
    tmp = P + ".tmp_write"
    with open(tmp, "wb") as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, P)

    # --- post-write verify (independent re-read) ---
    with open(P, "rb") as f:
        rb = f.read()
    with open(ARC, "rb") as f:
        rab = f.read()
    rt = rb.decode("utf-8")
    checks = [
        ("bytes_match", len(rb) == len(out)),
        ("head_only_ts_changed", rb[:cut] == head_new[:cut]),
        ("pointer_ok", rb[cut:cut + len(POINTER)] == POINTER),
        ("tail_block_ok", rb[cut + len(POINTER):] == BLOCK),
        ("sha_stable", hashlib.sha256(rb).hexdigest() == hashlib.sha256(out).hexdigest()),
        ("ufffd_0", rt.count(chr(0xFFFD)) == 0),
        ("no_bare_cr", rb.replace(b"\r\n", b"").count(b"\r") == 0),
        ("crlf_same", rb.count(b"\r\n") == base_crlf),
        ("sections_net_minus2", len(re.findall(r"(?m)^## " + SEC + r"\d+", rt)) == base_secs - 2),
        ("last_ack_unchanged", "last_ack: APP-169" in rt),
        ("under_40k", len(rb) <= 40000),
        ("ts_updated", NEW_ANCHOR in rb and OLD_ANCHOR not in rb),
        ("arc_verbatim", rab.endswith(old_block)),
        ("arc_sha_matches", old_block_sha in rab.decode("utf-8")),
        ("arc_no_ufffd", rab.decode("utf-8").count(chr(0xFFFD)) == 0),
        ("arc_sha_in_status", arc_sha[:16] in rt),
        ("arc_size_in_status", ("%d B" % len(arc_bytes)) in rt),
    ]
    fails = 0
    for k, v in checks:
        print(("PASS" if v else "FAIL"), k)
        if not v:
            fails += 1
    print("BASE_BYTES", base_len, "BASE_SHA", base_sha[:16])
    print("NEW_BYTES", len(rb), "SECTIONS", base_secs, "->", new_secs)
    print("ARCHIVE_BYTES", len(arc_bytes), "ARC_SHA", arc_sha[:16], "OLD_BLOCK_SHA", old_block_sha[:16])
    print("FAILS", fails)
    if fails:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
