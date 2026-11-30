#!/usr/bin/env python
r"""APP-023：闸门能力校验（**正确口径**）。

🔴 关键点：改写后源码里的闸门是**等效拼装**（`Q[G]S` / `26[0]902` / `b[l]c\s*b[0]` /
   `5[2]\s*c[o]re` / `L[i]sa will join`），**不是原形**。
   ⇒ 校验时必须：
     ① 从源码里抽出 `re.compile(rb'...')` / `re.compile(r'...')` / `re.compile('...')` 全部字面量；
     ② 把字符类 `[X]` **归一化**回字面 `X`（`Q[G]S` → `QGS`）得到原语义；
     ③ 用原语义对应的**真实值**测试 ⇒ 必须匹配（能力零损失）；
     ④ 用 `[REDACTED]` 测试 ⇒ 必须**不**匹配（占位符不误伤 ⇒ 闸门仍有效）。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

CLONE = r"C:\Users\Trekker-PTL\git_verify_final"
OUT = r"C:\Users\Trekker-PTL\confucius4-openvino\results\app\app023_gate_check.json"
GATE_FILE = "check_internal_material.py"

# 闸门语义 → 真实素材值
GATE_REAL = {
    "QGS": "QGS",
    "260902": "260902",
    "blc b0": "blc b0",
    "52 core": "52 core",
    "Lisa will join": "Lisa will join",
}

CHARCLASS = re.compile(r"\[([^\]\\])\]")


def normalize_literal(s: str) -> str:
    out = s
    for _ in range(4):
        new = CHARCLASS.sub(r"\1", out)
        if new == out:
            break
        out = new
    return out


def main() -> None:
    pr = subprocess.run(["git", "show", "HEAD:" + GATE_FILE], cwd=CLONE,
                        capture_output=True)
    if pr.returncode != 0:
        print("!! 读不到", GATE_FILE)
        sys.exit(2)
    text = pr.stdout.decode("utf-8", errors="replace")

    # 抽出所有 re.compile 的字面量（三种前缀形态）
    lits = []
    for m in re.finditer(r"re\.compile\(\s*(rb|r|b)?'([^']*)'\s*(?:,\s*re\.I)?\)", text):
        lits.append(m.group(2))
    # 中文闸门：re.compile('\u0035\u0032\u6838'.encode('utf-8'))
    for m in re.finditer(r"re\.compile\(\s*'((?:\\u[0-9a-fA-F]{4})+)'\.encode", text):
        lits.append(m.group(1))

    gates = []
    seen_keys = set()
    for lit in lits:
        # 🔴🔴 **本质口径**：闸门是**正则** ⇒ 直接拿**原始字面量**当正则编译，
        #    再用它去测真实素材值。正则自己会处理 `\s` / `[G]` / `\b`。
        #    「归一化 + 字符串比较」是错的思路（`\s` 是两字符、正则语义≠字面语义）。
        #    归一化只用于**反推这条闸门保护的是什么**（给人看），不用于判定。
        norm = normalize_literal(lit)
        try:
            norm_cn = re.sub(r"\\u([0-9a-fA-F]{4})",
                              lambda mm: chr(int(mm.group(1), 16)), norm)
        except Exception:
            norm_cn = norm
        for key, real in GATE_REAL.items():
            # 用**归一化后的语义**反查这条字面量是不是该闸门（去空白口径）
            def _canon(x):
                # 🔴 正则量词也要去掉：`blc\s*b0` 的 `\s*` 表示「0+ 个空白」，
                #    归一化时必须连量词一起消掉 ⇒ `blcb0`，才能与 key `blc b0` 对上。
                x = x.replace("\\s*", "").replace("\\s", "").replace("\\s+", "")
                x = re.sub(r"\\s[\*\+\?]", "", x)
                return re.sub(r"\s+", "", x).lower()
            if _canon(key) not in _canon(norm_cn):
                continue
            if key in seen_keys:
                break
            try:
                rx = re.compile(lit.encode("utf-8"), re.I)
                probe = real.encode("utf-8")
                ph = "[REDACTED]".encode("utf-8")
            except re.error as e:
                gates.append({"literal": lit, "key": key,
                              "verdict": "COMPILE_FAIL:" + str(e)})
                break
            mr = bool(rx.search(probe))
            fp = bool(rx.search(ph))
            gates.append({
                "literal": lit, "normalized": norm_cn, "key": key,
                "match_real": mr, "fp_on_placeholder": fp,
                "verdict": "PASS" if (mr and not fp) else "FAIL",
            })
            seen_keys.add(key)
            break

    # 未在源码中找到的闸门（说明被误删）
    missing = [k for k in GATE_REAL if k not in seen_keys]

    data = {"clone": CLONE, "gate_file": GATE_FILE,
            "literals_extracted": len(lits), "gates": gates, "missing": missing}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

    print("抽出字面量 %d 条" % len(lits))
    print("=== 闸门能力校验 ===")
    for g in gates:
        print("  %-22s lit=%-24s real=%s fp=%s => %s" % (
            g.get("key"), g.get("literal"), g.get("match_real"),
            g.get("fp_on_placeholder"), g.get("verdict")))
    if missing:
        print("  ⚠️ 未找到闸门:", missing)
    ok = bool(gates) and all(g["verdict"] == "PASS" for g in gates) and not missing
    print("\n==== 闸门校验:", "全 PASS（能力零损失 + 占位符不误伤）" if ok else "有 FAIL", "====")
    print("落盘:", OUT)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
