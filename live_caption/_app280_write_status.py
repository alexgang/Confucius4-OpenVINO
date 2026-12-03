# -*- coding: utf-8 -*-
"""APP-280: append a correction section to status/app/STATUS_APP.md.

Why: §279 (written this round) stated "未提交、未推送" -- but the round DID
commit and push 67d7efe5 after the STATUS write (the §222 "referenced
artifact must be in-repo" rule requires the cited companion to be committed).
So §279's self-description of the round is inaccurate.

Per the append-only discipline ("旧结论错了就在新章节里写撤回"), §279 is NOT
rewritten; §280 records the correction.  §279's other statements remain
valid.

Byte-level write (file has mixed CRLF/LF).  Never touches CORRECTIONS_APP.md.
"""
import hashlib
import os
import re

P = os.path.join("status", "app", "STATUS_APP.md")

OLD_TS = b"2026-12-03 21:52:42"
NEW_TS = b"2026-12-03 21:58:25"
# Anchor on the "更新时间: " prefix -- the bare timestamp also occurs inside
# §279's body, so the anchored form is the unique one.
OLD_ANCHOR = "更新时间: ".encode("utf-8") + OLD_TS
NEW_ANCHOR = "更新时间: ".encode("utf-8") + NEW_TS

SEC = chr(0xA7)

BLOCK = (
    "## " + SEC + "280 待命轮续记：更正 §279 关于「未提交、未推送」的自述（2026-12-03 21:58:25）\n"
    "2026-12-03 21:58:25 · **无新纠偏**（last_ack 仍 **APP-169**）：六通道复查结论与 §279 一致，本轮仍无新纠偏；"
    "🔴 **本节更正 §279 的一处不实自述**：§279 正文写「按 APP-159 待命轮纪律 **只追加本节**：**未提交、未推送**、未发信…」，"
    "但**本轮实际做了提交与推送** ⇒ 该句**不准确**，按「只追加、不回改旧章节」纪律**不改写 §279**，在此更正：\n"
    "- **本轮实际入库并推送**：`67d7efe5`（`App sec279: standby round (no new corrections, last_ack=APP-169) + archive sec275-278 companion`），"
    "共 **6 个文件**：`status/app/STATUS_APP.md`（改）、`status/app/STATUS_APP_sec275_278_detail_20261203.md`（新，8 505 B）、"
    "`.gitattributes`（+2 行 `-text` 规则）、`live_caption/_app279_write_status.py`、`live_caption/_app279_verify.py`、`live_caption/_app279_gitattributes.py`（新）；"
    "**普通 push**（`69e9a2c5..67d7efe5 main -> main`），**未 force push**；推送后 **HEAD == origin/main == `67d7efe5`（ahead/behind 0/0）**。\n"
    "- **入库依据**：§222「被 `status/app` 引用的产物必须入库」⇒ §279 正文引用了归档件 companion 的 SHA256/字节数 ⇒ 该 companion 必须入库，否则 reviewer 按磁盘字节算的指纹对不上。\n"
    "- **逐字节核对**：入库前逐文件核 **暂存 blob == 磁盘字节**（`git rev-parse :f` vs `git hash-object f`）**6/6 全 SAME**；"
    "推送后从 **committed blob** 复核 companion：**8 505 B／SHA256 `457076161cc4249f150cb7a1d1a8ab1f774e21d5c9410744b18610f43af0c5f4`**，与磁盘**逐字节相同**，"
    "内含 §275–§278 四节齐全 ⇒ **归档件跨 clone 不失真**。\n"
    "- **`.gitattributes` 新规则**：追加 `/status/app/STATUS_APP_sec275_278_detail_20261203.md -text`（**逐文件路径、无通配符**，与既有 §222/§226 口径一致）"
    "⇒ 该件按**磁盘原始字节**入库；顺带修掉一个坑：先前 `git checkout -- .gitattributes` 在 `core.autocrlf=true` 下把该文件磁盘字节从 2 822 B（LF）改写为 2 873 B（CRLF），"
    "**已用 HEAD blob 原始字节还原后**再追加 ⇒ `.gitattributes` 相对 HEAD 的改动**只有末尾 2 行**。\n"
    "- **闸门**：pre-commit（路径闸＋SPE/QGS 内容闸，语料 2 846 条）与 pre-push **两道闸均 PASS**（拦截 0、命中 0）⇒ 未绕过任何闸门。\n"
    "- **§279 其余表述仍成立**（不撤回）：六通道结论、corrections 文件只读指纹、交付倒计列表（① EXT 缺 `_bootstrap_bridge_layout`／② 39 个待删文件／③ Edge 路径／④ EXT 工作树 dirty）"
    "以及「未发信／未打包／未签 ACCEPTED／未改任何客户包／未取 MACHINE_LOCK／未碰 EXT 仓库工作树／未 force push／未提交 `CORRECTIONS_APP.md`（其工作树 ` M` 为 reviewer 追加）／未吞 ASR 改动」"
    "**全部照旧有效**——本轮唯一被更正的只有「未提交、未推送」这一句。\n"
    "- **本轮 commits/push 之外的动作**：除上述 1 次提交 + 1 次推送外，**未再发信、未再打包、未再改客户包、未再取 MACHINE_LOCK**；"
    "收尾复核 `status/app/CORRECTIONS_APP.md` 指纹：SHA `0cd7afbb95d9c74de56e8f7570d948f597df2136e8827008822535f52874d328`／76 985 B／mtime 2026-12-03 09:33:33／25 条，"
    "**与开工时逐字节一致** ⇒ 只读未改，本轮 reviewer 未追加。\n"
    "本条已完成（待命轮）。\n"
).encode("utf-8")


def main():
    with open(P, "rb") as f:
        base = f.read()
    base_len = len(base)
    base_sha = hashlib.sha256(base).hexdigest()
    base_crlf = base.count(b"\r\n")
    base_secs = len(re.findall(r"(?m)^## " + SEC + r"\d+", base.decode("utf-8")))

    # --- header timestamp replacement (byte level, unique hit) ---
    assert base.count(OLD_ANCHOR) == 1, ("anchor hit count", base.count(OLD_ANCHOR))
    assert base.count(b"last_ack: APP-169") == 1
    head_new = base.replace(OLD_ANCHOR, NEW_ANCHOR, 1)
    assert len(head_new) == base_len

    block = BLOCK
    assert chr(0xFFFD) not in block.decode("utf-8")
    out = head_new + block

    # --- invariants on the intended output ---
    t = out.decode("utf-8")
    assert out[:base_len] == head_new, "head changed beyond timestamp"
    assert out[base_len:] == block, "tail block mismatch"
    assert t.count(chr(0xFFFD)) == 0
    assert out.count(b"\r\n") == base_crlf, "CRLF count changed"
    assert out.replace(b"\r\n", b"").count(b"\r") == 0, "bare CR present"
    assert len(re.findall(r"(?m)^## " + SEC + r"\d+", t)) == base_secs + 1
    assert "last_ack: APP-169" in t
    assert len(out) <= 40000, len(out)

    tmp = P + ".tmp_write"
    with open(tmp, "wb") as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, P)

    # --- post-write verify (independent re-read) ---
    with open(P, "rb") as f:
        rb = f.read()
    rt = rb.decode("utf-8")
    checks = [
        ("bytes_match", len(rb) == len(out)),
        ("head_only_ts_changed", rb[:base_len] == head_new),
        ("tail_block_ok", rb[base_len:] == block),
        ("sha_stable", hashlib.sha256(rb).hexdigest() == hashlib.sha256(out).hexdigest()),
        ("ufffd_0", rt.count(chr(0xFFFD)) == 0),
        ("no_bare_cr", rb.replace(b"\r\n", b"").count(b"\r") == 0),
        ("crlf_same", rb.count(b"\r\n") == base_crlf),
        ("sections_plus1", len(re.findall(r"(?m)^## " + SEC + r"\d+", rt)) == base_secs + 1),
        ("last_ack_unchanged", "last_ack: APP-169" in rt),
        ("under_40k", len(rb) <= 40000),
        ("ts_updated", NEW_ANCHOR in rb and OLD_ANCHOR not in rb),
        ("sec280_present", (SEC + "280 待命轮续记") in rt),
    ]
    fails = 0
    for k, v in checks:
        print(("PASS" if v else "FAIL"), k)
        if not v:
            fails += 1
    print("BASE_BYTES", base_len, "BASE_SHA", base_sha[:16])
    print("NEW_BYTES", len(rb), "SECTIONS", base_secs, "->", base_secs + 1)
    print("FAILS", fails)
    if fails:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
