#!/usr/bin/env python
r"""APP-023：把**改写用的替换表**应用到**共享工作区**的现存文件。

🔴 为什么要这一步：
   git 历史改写只处理了「已被 git 追踪的历史快照」。
   共享工作区里**当前的文件内容**（以及未提交的改动）仍可能含逐字会议引文
   ⇒ 下一次任何模块 `git commit` 都会把它**带回历史** ⇒ 改写白做。
   ⇒ 必须用**同一张替换表**把工作区里的现存文本也改掉。

🔴 只改**文字内容**，不碰其它模块的逻辑。
🔴 排除项：`reviewer/shortcut.ps1` 的桌面快捷方式路径（误伤）。
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
TABLE = r"C:\Users\Trekker-PTL\git_backup\app009_merged_replace_text_v3.txt"
OUT_JSON = os.path.join(REPO, "results", "app", "app023_worktree_apply.json")

# 🔴 误伤排除：这些文件里命中的可能是**正常业务路径**，不是会议素材
SKIP_FILES = {
    "reviewer/shortcut.ps1",
}

# 🔴🔴 范围必须**窄**：只处理「会议引文载体」。
#    - 其它模块的 *.py 是**活代码**（ASR/MT/TTS 各有自己的 CORRECTIONS 边界），
#      绝不能因为表里有宽泛子串就批量改写。
#    - `status/**/CORRECTIONS_*.md` 是 **reviewer 独占写**的文件 ⇒ 默认不改，
#      只在 --include-corrections 显式打开时才动。
SCAN_GLOBS = ["status"]
EXTRA_FILES = []
# 🔴🔴 **模块边界铁律**（ASR-002）：只改 **App 模块管辖** + 通用总表，
#    绝不动其它模块的 STATUS（ASR/MT/TTS 各自管辖）。
#    - `status/asr/STATUS_ASR.md` 的 `260902_SPE_audio.wav` = **真实存在的测试音频文件名**
#      （仓库里有这个 wav）⇒ 改了会让 STATUS 指向不存在的文件 ⇒ 必须排除。
#    - `verify_segmentation.py` 的 `"...So that's the"` = **ASR 的词数敏感测试夹具**
#      ⇒ 改词数会破坏断言 ⇒ 排除（它在 git 历史里已被替换表处理，工作区保持原样）。
EXCLUDE_FILES = {
    "status/asr/STATUS_ASR.md",
    "status/asr/CORRECTIONS_ASR.md",
    "status/mt/STATUS_MT.md",
    "status/mt/CORRECTIONS_HY.md",
    "status/tts/STATUS_TTS.md",
    "status/tts/CORRECTIONS_TTS.md",
    "verify_segmentation.py",
}
INCLUDE_CORRECTIONS = "--include-corrections" in sys.argv
DRY_RUN = "--dry-run" in sys.argv


def load_table(path):
    """读 filter-repo 的 --replace-text 表（literal:PATTERN==>REPLACEMENT）。"""
    rules = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            if not line.startswith("literal:"):
                continue
            body = line[len("literal:"):]
            if "==>" not in body:
                continue
            pat, rep = body.split("==>", 1)
            if not pat:
                continue
            rules.append((pat, rep))
    return rules


def main() -> None:
    if not os.path.exists(TABLE):
        raise SystemExit("找不到替换表: " + TABLE)
    rules = load_table(TABLE)
    print("规则数:", len(rules))

    # 收集候选文件
    out = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True,
                         text=True).stdout.splitlines()
    candidates = []
    for p in out:
        if p in SKIP_FILES:
            continue
        norm = p.replace("\\", "/")
        if norm in EXCLUDE_FILES:
            continue
        if norm in EXTRA_FILES:
            candidates.append(norm)
            continue
        hit = False
        for g in SCAN_GLOBS:
            if norm == g or norm.startswith(g + "/"):
                hit = True
        if not hit:
            continue
        # 🔴 CORRECTIONS_*.md = reviewer 独占写 ⇒ 默认排除
        base = norm.split("/")[-1]
        if base.startswith("CORRECTIONS") and not INCLUDE_CORRECTIONS:
            continue
        candidates.append(norm)

    # 只保留**文本文件**
    changed = []
    skipped_binary = 0
    for rel in candidates:
        full = os.path.join(REPO, rel.replace("/", os.sep))
        if not os.path.isfile(full):
            continue
        try:
            with open(full, "rb") as fh:
                raw = fh.read()
        except OSError:
            continue
        if b"\x00" in raw[:4096]:
            skipped_binary += 1
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            skipped_binary += 1
            continue

        orig = text
        hits = []
        for pat, rep in rules:
            n = text.count(pat)
            if n:
                hits.append((pat[:60], n))
                text = text.replace(pat, rep)
        if text != orig:
            if not DRY_RUN:
                with open(full, "w", encoding="utf-8", newline="") as fh:
                    fh.write(text)
            changed.append({
                "file": rel,
                "rules_applied": len(hits),
                "hits": hits,
                "bytes_before": len(raw),
                "bytes_after": len(text.encode("utf-8")),
                "sha256_after": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            })

    data = {
        "table": TABLE,
        "table_bytes": os.path.getsize(TABLE),
        "table_sha256": hashlib.sha256(open(TABLE, "rb").read()).hexdigest(),
        "rules": len(rules),
        "candidates_scanned": len(candidates),
        "skipped_binary": skipped_binary,
        "changed_files": changed,
        "skipped_files": sorted(SKIP_FILES),
    }
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

    print("扫描候选 %d 个 / 跳过二进制 %d 个" % (len(candidates), skipped_binary))
    print("实际改写 %d 个文件：" % len(changed))
    for c in changed:
        print("  %-42s 规则 %2d 处  %d → %d B" % (
            c["file"], c["rules_applied"], c["bytes_before"], c["bytes_after"]))
    print("落盘:", OUT_JSON)


if __name__ == "__main__":
    main()
