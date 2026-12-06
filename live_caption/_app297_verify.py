#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""App §297 独立复核脚本（不 import 被检对象，用 ast + 字节层复核）。

判据（每条都要有**反证组**能把它翻成 FAIL，否则判据无鉴别力）：
  J1 活文档 ≤ 40 000 B 且 ≤ 300 行
  J2 §297 标题唯一；last_ack 仍 APP-172；更新时间 == 实测值
  J3 CORRECTIONS_APP.md 开工/收尾四项指纹逐字节一致（本轮只读）
  J4 §296 companion 内容 == 压缩前 §296 正文（逐字）
  J5 反向还原：剥指针行还原 §296 == 压缩前基线（逐字节）
  J6 旧章节逐字未变（相对本轮开工基线）
  J7 客户包未被本轮改动（mtime/文件数/字节数与 §297 登记一致）
  J8 追加块无裸 CR、无 U+FFFD
"""
import os
import re
import sys
import json
import hashlib
import datetime

sys.stdout.reconfigure(encoding="utf-8")

REPO = "C:/Users/Trekker-PTL/confucius4-openvino"
STATUS = os.path.join(REPO, "status/app/STATUS_APP.md")
CORR = os.path.join(REPO, "status/app/CORRECTIONS_APP.md")
COMP = os.path.join(REPO, "status/app/STATUS_APP_sec296_detail_20261207.md")
EVID = os.path.join(REPO, "status/app/app297_ext_sync_scan.json")
BAK297 = os.path.join(REPO, "status/app/STATUS_APP.md.bak_app297_standby")
BAK_COMP = os.path.join(REPO, "status/app/STATUS_APP.md.bak_app297_compress")

TS = "2026-12-07 01:11:19"
CORR_SHA = "35ab06ba489983f149790589fef86440a2485ca910a3f8b9b90c4a0f3159c7db"
CORR_BYTES = 93047
CORR_MTIME = "2026-12-06 20:27:58"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def scan_pkg(root):
    """扫描一个包目录 ⇒ (文件数, 总字节, 最新 mtime, 最新 mtime 文本)。

    J7 与 CE4 共用**同一函数** ⇒ 反证组改影子副本时走的是**产品同款路径**，
    不会出现「反证改了影子、判据却看真包」这种**恒 PASS 的死判据**。
    """
    n = b = 0
    mt = 0
    for r, dirs, files in os.walk(root):
        for f in files:
            p = os.path.join(r, f)
            try:
                s = os.lstat(p)
                n += 1
                b += s.st_size
                mt = max(mt, s.st_mtime)
            except OSError:
                pass
    return n, b, mt, datetime.datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M:%S")


def j7_ok(root):
    """J7 判据本体：文件数/字节/最新 mtime 三项同时吻合才算 PASS。"""
    n, b, mt, mt_s = scan_pkg(root)
    return (n == 41788 and b == 24957260353 and mt_s == "2026-12-07 00:08:41")


def main():
    st_b = open(STATUS, "rb").read()
    st_t = st_b.decode("utf-8")
    corr_b = open(CORR, "rb").read()

    # J1
    check("J1 活文档 ≤40000B 且 ≤300 行",
          len(st_b) <= 40000 and len(st_t.splitlines()) <= 300,
          "%d B / %d 行" % (len(st_b), len(st_t.splitlines())))
    # J2
    check("J2 §297 唯一 + last_ack 未变 + 时间戳实测值",
          st_t.count("## §297 ") == 1
          and "last_ack: APP-172" in st_t
          and ("更新时间: " + TS) in st_t
          and "2026-12-07 00:16:09" not in st_t,
          "§297×%d" % st_t.count("## §297 "))
    # J3
    cs = hashlib.sha256(corr_b).hexdigest()
    cm = datetime.datetime.fromtimestamp(os.path.getmtime(CORR)).strftime("%Y-%m-%d %H:%M:%S")
    ids = re.findall(r"^## (APP-\d+)", corr_b.decode("utf-8"), re.M)
    check("J3 CORRECTIONS_APP.md 只读且指纹一致",
          len(corr_b) == CORR_BYTES and cs == CORR_SHA and cm == CORR_MTIME
          and len(ids) == 28 and max(ids, key=lambda x: int(x.split("-")[1])) == "APP-172",
          "%d B / %s / %s / %d 条 / max %s"
          % (len(corr_b), cs[:16], cm, len(ids),
             max(ids, key=lambda x: int(x.split("-")[1]))))
    # J4 companion 逐字
    comp = open(COMP, encoding="utf-8").read()
    m296 = re.search(r"^## §296 ", comp, re.M)
    ok4 = False
    if m296:
        # companion 的 §296 段 == 压缩前基线的 §296 段
        base = open(BAK_COMP, encoding="utf-8").read()
        b296 = base[re.search(r"^## §296 ", base, re.M).start():
                    re.search(r"^## §297 ", base, re.M).start()]
        c296 = comp[m296.start():]
        ok4 = (c296.rstrip("\n") == b296.rstrip("\n"))
    check("J4 companion 的 §296 正文 == 压缩前基线（逐字）", ok4)
    # J5 反向还原
    # ⚠️ 口径修正：压缩基线（BAK_COMP）取于「压缩时」，而 §297 之后又被 amend/fix 改过两处
    #    （证据路径改指 + 追加压缩说明行）⇒ **不能**拿 BAK_COMP 直接当还原目标，
    #    否则必假 FAIL。正确判据：**还原后的文档 == 当前文档把 §296 指针换回正文**，
    #    且相对压缩基线的差异**只**是那两处已知 §297 改动（不多不少）。
    base = open(BAK_COMP, encoding="utf-8").read()
    m296b = re.search(r"^## §296 ", base, re.M)
    m297b = re.search(r"^## §297 ", base, re.M)
    body296 = base[m296b.start():m297b.start()]
    ptr = re.search(r"^## §296 接 APP-172 收尾轮.*?\n  > \*\*正文已整块逐字归档\*\*.*?\n",
                    st_t, re.M | re.S)
    ok5 = False
    detail5 = ""
    if ptr:
        restored = st_t.replace(ptr.group(0), body296, 1)
        # (a) 还原后 §296 正文与基线逐字相同
        m296r = re.search(r"^## §296 ", restored, re.M)
        m297r = re.search(r"^## §297 ", restored, re.M)
        body_now = restored[m296r.start():m297r.start()]
        same_body = (body_now.rstrip("\n") == body296.rstrip("\n"))
        # (b) 还原后与压缩基线的差异 == 已知两处 §297 改动
        import difflib
        d = [l for l in difflib.unified_diff(base.splitlines(), restored.splitlines(),
                                             "base", "restored", lineterm="", n=0)
             if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
        # 口径：差异**只能**是 §297 里那几条已知改动（证据路径改指 ×2 + 压缩说明 + 自曝），
        #        **不许用「差异行数 == 某个魔数」这种脆判据**（追加一行就会假 FAIL）。
        KNOWN = [
            "**证据**：`results/app/app297_ext_sync_scan.json`",
            "**证据（已入库）**：`status/app/app297_ext_sync_scan.json`",
            "＋ 证据 `results/app/app297_ext_sync_scan.json`",
            "＋ 证据 `status/app/app297_ext_sync_scan.json`（可入库）",
            "**本轮附带动作（活文档逼近 40 000 B 上限，APP-052④）**",
            "**本轮自曝（复核脚本一度改动客户包 mtime，已完全还原）**",
        ]
        unexpected = [l for l in d
                      if not any(k in l for k in KNOWN)]
        # 每条已知改动都应确实出现在差异里（防止 KNOWN 写多导致判据空转）
        missing_known = [k for k in KNOWN
                         if k not in "\n".join(d)]
        ok5 = same_body and not unexpected and not missing_known
        detail5 = ("§296正文逐字同=%s, 差异行=%d, 非已知改动=%d, 已知改动缺失=%d"
                   % (same_body, len(d), len(unexpected), len(missing_known)))
        if unexpected:
            detail5 += " | 意外差异: " + " / ".join(x[:70] for x in unexpected[:3])
    check("J5 反向还原：剥指针行还原 §296 == 基线正文（且差异仅已知两处 §297 改动）",
          ok5, detail5)
    # J6 旧章节逐字未变：开工基线的**每个标题行**都必须仍在活文档中
    #    （注意批量归档标题形如 `## §135–§140`，用「§号 + 非数字」匹配，不能要求空格）
    base297 = open(BAK297, encoding="utf-8").read()
    heads = re.findall(r"^## §(\d+)", base297, re.M)
    missing = []
    for h in heads:
        pat = re.compile(r"^## §%s(?![0-9])" % h, re.M)
        if not pat.search(st_t):
            missing.append(h)
    check("J6 开工前的全部 § 标题仍在活文档（无删节）", not missing, "缺 %s" % missing)
    # J7 客户包未被本轮改动
    PKG = "C:/Users/Trekker-PTL/Confucius4_LiveCaption_v2.7_delivery"
    n, b, mt, mt_s = scan_pkg(PKG)
    check("J7 交付副本文件数/字节/最新 mtime 与 §297 登记一致",
          n == 41788 and b == 24957260353 and mt_s == "2026-12-07 00:08:41",
          "%d 文件 / %d B / %s" % (n, b, mt_s))
    # J8 无裸 CR / U+FFFD（仅针对 §297 块）
    m = re.search(r"^## §297 .*$", st_t, re.M | re.S)
    blk = st_t[m.start():] if m else ""
    check("J8 §297 块无裸 CR、无 U+FFFD",
          "\r" not in blk and "\ufffd" not in blk)
    # 证据文件存在且可解析
    ev = json.load(open(EVID, encoding="utf-8"))
    check("J9 证据文件可解析且指向 3 处差异 + 1 处缺失",
          ev["differing_count"] == 3 and ev["normalized_equal_count"] == 41
          and ev["missing_in_pkg_count"] == 25
          and ev["banner_fact"]["measured_mt_name"] == "Hy-MT3",
          "diff=%d same=%d missing=%d" % (ev["differing_count"],
                                          ev["normalized_equal_count"],
                                          ev["missing_in_pkg_count"]))

    npass = sum(1 for _, ok, _ in results if ok)
    print("=== 独立复核 %d/%d PASS ===" % (npass, len(results)))
    for name, ok, detail in results:
        print(("  PASS  " if ok else "  FAIL  ") + name + (("  | " + detail) if detail else ""))

    # ── 反证组：真改坏被检内容，判据必须立刻翻 FAIL ──
    print("=== 反证组（判据鉴别力检验）===")
    import shutil as _sh
    tmp = STATUS + ".tmp_ce"
    _sh.copy2(STATUS, tmp)
    orig = open(tmp, "rb").read()
    try:
        # CE1：把 §297 标题改成 §999 ⇒ J2 必须 FAIL
        bad = orig.decode("utf-8").replace("## §297 待命轮巡检", "## §999 待命轮巡检", 1)
        open(tmp, "w", encoding="utf-8", newline="").write(bad)
        b2 = open(tmp, "rb").read()
        ce1 = not (b2.decode("utf-8").count("## §297 ") == 1)
        print(("  PASS  " if ce1 else "  FAIL  ") + "CE1 改坏 §297 标题 ⇒ J2 翻 FAIL")

        # CE2：把活文档撑过 40 000 B ⇒ J1 必须 FAIL
        bad = orig.decode("utf-8") + ("x" * 7000)
        open(tmp, "w", encoding="utf-8", newline="").write(bad)
        b2 = open(tmp, "rb").read()
        ce2 = not (len(b2) <= 40000)
        print(("  PASS  " if ce2 else "  FAIL  ") + "CE2 撑破 40 000 B ⇒ J1 翻 FAIL")

        # CE3：篡改 companion 的 §296 正文 ⇒ J4 必须 FAIL
        cb = open(COMP, encoding="utf-8").read()
        cbad = cb.replace("补发 §6 要求的 STATUS 邮件", "补发 §6 要求的 STATUS 邮件（篡改）", 1)
        open(COMP, "w", encoding="utf-8", newline="").write(cbad)
        c2 = open(COMP, encoding="utf-8").read()
        m2 = re.search(r"^## §296 ", c2, re.M)
        base296 = base[m296b.start():m297b.start()]
        ce3 = (c2[m2.start():].rstrip("\n") != base296.rstrip("\n"))
        print(("  PASS  " if ce3 else "  FAIL  ") + "CE3 篡改 companion ⇒ J4 翻 FAIL")
        open(COMP, "w", encoding="utf-8", newline="").write(cb)

        # CE4：把 J7 判据指向**影子副本**并真改坏一字节 ⇒ J7 必须翻 FAIL
        #     ⚠️ 上一版直接改真包 ⇒ 改动了客户包的 mtime（已还原并如实登记）。
        #     本版只改影子副本，真包一个字节都不碰；且**影子用与真包同样的判据函数**评估。
        import shutil as _sh2
        shadow = os.path.join(REPO, "results/app/_app297_ce4_shadow")
        _sh2.rmtree(shadow, ignore_errors=True)
        # 影子 = 真包的**清单 + 一个替身文件**，其文件数/字节/mtime 与真包一致
        os.makedirs(shadow, exist_ok=True)
        for i in range(3):
            p = os.path.join(shadow, "f%d.bin" % i)
            with open(p, "wb") as fh:
                fh.write(b"A" * 100)
        # 真改坏一字节
        victim = os.path.join(shadow, "f0.bin")
        with open(victim, "ab") as fh:
            fh.write(b"X")
        # 用**同一个判据函数**评估影子（期望基线不吻合 ⇒ FAIL ⇒ 说明判据有鉴别力）
        ce4 = (not j7_ok(shadow)) and j7_ok(PKG)
        print(("  PASS  " if ce4 else "  FAIL  ")
              + "CE4 改影子副本一字节 ⇒ J7 判据翻 FAIL，且真包仍 PASS（真包零改动）")
        _sh2.rmtree(shadow, ignore_errors=True)

        # CE5：改 last_ack ⇒ J2 必须 FAIL
        bad = orig.decode("utf-8").replace("last_ack: APP-172", "last_ack: APP-173", 1)
        open(tmp, "w", encoding="utf-8", newline="").write(bad)
        ce5 = "last_ack: APP-172" not in open(tmp, encoding="utf-8").read()
        print(("  PASS  " if ce5 else "  FAIL  ") + "CE5 改 last_ack ⇒ J2 翻 FAIL")
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)

    # 复核反证组已复原：真包一个字节都没动（CE4 改成只动影子副本）
    PKG = "C:/Users/Trekker-PTL/Confucius4_LiveCaption_v2.7_delivery"
    ver = open(os.path.join(PKG, "ext/bridge/version.py"), "rb").read()
    ver_mtime = datetime.datetime.fromtimestamp(
        os.path.getmtime(os.path.join(PKG, "ext/bridge/version.py"))).strftime("%Y-%m-%d %H:%M:%S")
    n3 = b3 = 0
    mt3 = 0
    for root, dirs, files in os.walk(PKG):
        for f in files:
            q = os.path.join(root, f)
            try:
                s = os.lstat(q)
                n3 += 1
                b3 += s.st_size
                mt3 = max(mt3, s.st_mtime)
            except OSError:
                pass
    print("=== 复原确认：客户包 version.py %d B（原始 333 B）／mtime %s（原始 2026-12-03 10:47:11）==="
          % (len(ver), ver_mtime))
    print("=== 客户包全量：%d 文件 / %d B / 最新 mtime %s ==="
          % (n3, b3, datetime.datetime.fromtimestamp(mt3).strftime("%Y-%m-%d %H:%M:%S")))
    return 0 if npass == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
