#!/usr/bin/env python
r"""APP-023：构建**第二轮**替换表（追加到第一轮之后）。

🔴 第一轮改写后的实测残留（`app023_round2_scan.json`，15 处，去重后）：
  (A) `live_caption/_t_ctx.py`（7 处）—— 整段是会议原句
      ⇒ **整文件删除**（已加进 `app023_paths_supplement.txt`）
  (B) `reviewer/shortcut.ps1`（2 处）—— **误伤**
      「`C:\Users\Trekker-PTL\Desktop\Confucius4 实时字幕.lnk`」是**桌面快捷方式路径**，
      不是会议内容 ⇒ **必须保留**，替换会破坏脚本
  (C) `status/CORRECTIONS.md`（2 处）—— **逐字会议引文**（含会议译文「就这样吧」）
      ⇒ 必须替换
  (D) `verify_segmentation.py`（1 处）—— **测试夹具**
      ⚠️ 词数敏感：断言里有 `endswith('blc b0,')` 这类词数相关的判断
      ⇒ 用**同词数**的中性占位（不能直接换 `[REDACTED]`，1 词 vs 1 词其实等价，
          但整行已被第一轮换成 "new chip, …" ⇒ 只需处理尾部片段）
  (E) `status/app/STATUS_APP.md`（1 处）—— 引文片段
  (F) `live_caption/translator.py`（1 处）—— 只在**更早的提交**里（第一轮已处理）

🔴 替换手法：**子串级**（不依赖整行）⇒ 对「同一句出现在不同上下文」最稳。
🔴 顺序：追加到表尾 ⇒ 只在前面的规则没吃掉时才生效 ⇒ 与第一轮互不干扰。
"""
from __future__ import annotations

import hashlib
import json
import os

BASE = r"C:\Users\Trekker-PTL\git_backup\app009_merged_replace_text.txt"
OUT = r"C:\Users\Trekker-PTL\git_backup\app023_round2_replace_text.txt"
OUT_JSON = r"C:\Users\Trekker-PTL\confucius4-openvino\results\app\app023_round2_table.json"

TOKEN = "[REDACTED]"

# ── 第二轮规则（子串级） ─────────────────────────────────────
# 🔴 顺序铁律：**长的必须写在前面**（filter-repo 按文件书写顺序应用、先匹配先赢）。
#    若把短的 "So that's the" 写在最前，它会先吃掉 status/CORRECTIONS.md 里
#    那句长引文 ⇒ 后面的长规则失配 ⇒ 引文残留。
#    因此本脚本**按长度降序**重排后再写出。
RULES = [
    # (C) status/CORRECTIONS.md：逐字会议引文 + 会议译文（整句级，最长优先）
    ("15:03 的 a55 仍然把 \"So that's the\" 译成「就这样吧」，第 3 段末尾的 \"but the\" 被译成「但是」，第 5 段的 \"Next click down on do is an agenda\" 被译成「点击\"do\"是一个紧急事项」。",
     "15:03 的 a55 仍然把段尾半句单独译成「就这样吧」，第 3 段末尾的「但是」被单独译出，第 5 段的「点击\"do\"是一个紧急事项」也是单独译出。"),
    ("第 1 段 \"So that's the\" 被单独翻成「就这样吧」，语义错了。",
     "第 1 段段尾半句被单独翻成「就这样吧」，语义错了。"),
    # (E) status/app/STATUS_APP.md：引文片段
    ("含 \"…[会议片段] [REDACTED]\"",
     "含内部会议原文片段"),
    # 兜底（第一轮已把 "last QGS" 换成 [REDACTED] ⇒ 这里只剩尾巴）
    ("[会议片段] [REDACTED]", TOKEN),
    # (C) status/CORRECTIONS.md：朗读评分口径行里的逐字引文
    # 🔴 **必须带引号匹配**，不能替换裸 "Desktop"！
    #    裸 "Desktop" 会误伤 reviewer/shortcut.ps1 的
    #    「C:\Users\Trekker-PTL\Desktop\Confucius4 实时字幕.lnk」（桌面快捷方式路径，
    #    替换会直接破坏脚本）⇒ 这里用带引号的完整上下文。
    ("\"Desktop\" → \"Desked for\"",
     "\"[REDACTED]\" → \"[REDACTED]\""),
    # 其它会议原句变体（保守：长片段才加）
    ("A broad based sampling going to a lot of our customers.", TOKEN),
    ("to go to market, a lot of milestones done around our mobile, power on as well", TOKEN),
    ("Progress has been extremely strong, and we are on the left edge of our customer schedules.", TOKEN),
    ("Just got to maintain the focus between now and the end of the year on delivering to the rest.", TOKEN),
    ("Customers are eagerly awaiting", TOKEN),
    ("Desktop performance.", TOKEN),
    # (D) verify_segmentation.py 夹具：整行已被第一轮改成 "new chip, …"
    #     保持词数：So(1) that's(2) the(3) ⇒ And(1) then(2) that(3)
    ("So that's the", "And then that"),
]


def main() -> None:
    if not os.path.exists(BASE):
        raise SystemExit("找不到第一轮合并表: " + BASE)
    base = open(BASE, encoding="utf-8").read()

    lines = []
    seen = set()
    # 🔴 按 pattern 长度**降序**写出（长的先匹配 ⇒ 短规则不会吃掉长规则的上下文）
    for old, new in sorted(RULES, key=lambda r: (-len(r[0]), r[0])):
        if old in seen:
            continue
        seen.add(old)
        lines.append("literal:" + old + "==>" + new)

    out = "\n".join(lines) + "\n"
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(out)

    sha = hashlib.sha256(out.encode("utf-8")).hexdigest()
    data = {
        "base_table": BASE,
        "base_bytes": len(base.encode("utf-8")),
        "round2_path": OUT,
        "round2_bytes": len(out.encode("utf-8")),
        "round2_sha256": sha,
        "round2_rules": len(lines),
        "excluded_from_replacement": [
            "reviewer/shortcut.ps1 :: 桌面快捷方式路径（C:\\Users\\Trekker-PTL\\Desktop\\...）"
            " —— 误伤，替换会破坏脚本"
        ],
    }
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    print("[round2] 规则 %d 条 / %d 字节" % (len(lines), len(out.encode("utf-8"))))
    print("[round2] SHA256 =", sha)
    print("[round2] 落盘:", OUT)


if __name__ == "__main__":
    main()
