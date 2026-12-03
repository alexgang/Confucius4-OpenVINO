# -*- coding: utf-8 -*-
"""APP-169 §4 单测：**results/ 下转写/逐句评测产物按路径直接拦**（正反两组）。

reviewer 原文（APP-169 §4，Gemini G-087）：
  「`results/**` 下新增的转写和逐句评测产物（含识别文本或译文的
    .json/.md/.txt）按路径直接拦，不能只靠内容闸。结论类的小文件
    （不含原文）如果要入库，在 hook 里走白名单。**做正反测试。**」

## 为什么不能只靠内容闸（真缺陷）
内容闸的语料是会议转写/译文里的**短语** ⇒ 一个**不含那些短语**的
转写文件（换了语料/语言/只有识别文本）**完全能通过内容闸**
⇒ 原始转写照样进库 ⇒ 「保留清单」等于没有闸。

## 本测试做什么
1. **正组（应被拦）**：含识别文本/译文的 `.json/.md/.txt`
   · 目录形态（`_out`/`out`/`stream`/`replay`/`segments`/`sentences`）
   · 文件名形态（`transcript`/`hypothesis`/`asr_text`/`per_sent*`…）
   ⇒ 断言 `path_violation()` 返回非 None。
2. **反组（应放行）**：**结论类**小文件（不含原文）
   ⇒ 不在转写/评测目录、文件名不含转写关键词
   ⇒ 断言 `path_violation()` 返回 None。
3. **白名单**：白名单条目（小文件）⇒ 放行；**超上限** ⇒ 白名单失效（被拦）。
4. **反证组**：把被检内容**真改坏**（把一条结论文件改成「转写文件」
   形态）⇒ 必须被判为 FAIL ⇒ 证明判据**有鉴别力**、不是恒通过。

用法：``python results/app/test_app169_hook_results_gate.py``（失败 exit 1）
"""
from __future__ import annotations

import io
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'results', 'app'))

import app163_commit_guard as G  # noqa: E402

FAILS = []


def check(name, ok, detail=''):
    print(('  PASS ' if ok else '  FAIL ') + name +
          ('' if ok else '  <- ' + str(detail)))
    if not ok:
        FAILS.append(name)


# ── 正组：转写 / 逐句评测产物（应被拦）───────────────────────────────
BLOCK_CASES = [
    # 目录形态
    ('results/asr/asr160/stream_NPU_en/transcript.txt', '目录形态 stream/'),
    ('results/app/app199_ab_out/arm_off.txt', '目录形态 _out/'),
    ('results/app/app272_crash_out/app272_crash_stats_evidence.json',
     '目录形态 _out/ 里的 .json（结论类但落在评测输出目录）'),
    ('results/app/replay_2026/result.json', '目录形态 replay/'),
    ('results/app/segments_01/data.md', '目录形态 segments/'),
    ('results/app/sentences_out/x.txt', '目录形态 sentences_out/'),
    ('results/app/out/y.json', '目录形态 out/'),
    # 文件名形态
    ('results/app/transcript.json', '文件名形态 transcript.json'),
    ('results/app/app270_transcript.md', '文件名形态 app270_transcript.md'),
    ('results/app/asr_text.txt', '文件名形态 asr_text.txt'),
    ('results/app/per_sentence_eval.json', '文件名形态 per_sentence_*.json'),
    ('results/app/utterances.md', '文件名形态 utterances.md'),
    ('results/app/mt_out_result.json', '文件名形态 mt_out_*.json'),
]

# ── 反组：结论类小文件（应放行）─────────────────────────────────────
ALLOW_CASES = [
    ('results/app/app270_build_v27_evidence.json', '结论证据 json'),
    ('results/app/app270_status_section.md', 'STATUS 段 md'),
    ('results/app/app270_gate_report.json', '闸门报告 json'),
    ('results/app/app270_summary.md', '纯汇总 md（名字不含转写关键词）'),
    ('status/app/STATUS_APP.md', 'status/ 不在 results/ 下'),
    ('live_caption/tts_engine.py', 'live_caption/ 不在 results/ 下'),
]


def main():
    print('[APP-169 §4] results/ 路径闸（正反两组 + 白名单 + 反证组）')

    # ── 正组 ────────────────────────────────────────────────────
    for path, why in BLOCK_CASES:
        v = G.path_violation(path)
        check('正：%s ⇒ 被拦（%s）' % (path, why), v is not None,
              'path_violation=%r' % v)

    # ── 反组 ────────────────────────────────────────────────────
    for path, why in ALLOW_CASES:
        v = G.path_violation(path)
        check('反：%s ⇒ 放行（%s）' % (path, why), v is None,
              'path_violation=%r' % v)

    # ── 白名单 ──────────────────────────────────────────────────
    wl = sorted(G.RESULTS_PATH_WHITELIST)
    check('白名单非空', bool(wl), 'whitelist=%r' % wl)
    for p in wl:
        v = G.path_violation(p, size=1024)
        check('白名单小文件放行：%s' % p, v is None, 'v=%r' % v)
        v2 = G.path_violation(p, size=G._WHITELIST_MAX_BYTES + 1)
        check('白名单超上限 ⇒ 失效被拦：%s' % p, v2 is not None, 'v=%r' % v2)

    # ── 反证组：真改坏被检内容 ⇒ 必须 FAIL ──────────────────────
    #   ① 把一条**放行**的结论文件**改名成转写形态** ⇒ 必须被判拦
    ok = sorted(G.RESULTS_PATH_WHITELIST)
    if ok:
        base = os.path.basename(ok[0])
        forged = os.path.join(os.path.dirname(ok[0]), 'transcript_' + base)
        v = G.path_violation(forged, size=1024)
        check('反证①：白名单文件改名成 transcript_* ⇒ 必须被拦', v is not None,
              'v=%r' % v)
    #   ② 把一条**放行**的结论文件**挪进评测输出目录** ⇒ 必须被判拦
    forged2 = 'results/app/app270_out/summary.json'
    v2 = G.path_violation(forged2, size=1024)
    check('反证②：结论文件挪进 _out/ ⇒ 必须被拦', v2 is not None, 'v=%r' % v2)
    #   ③ 改坏被检规则本身（把 `_RESULTS_RAW_NAME_RE` 换成不匹配的）
    #      ⇒ 判据应**失效**（= 判据确实在起作用，不是恒通过）
    old = G._RESULTS_RAW_NAME_RE
    try:
        G._RESULTS_RAW_NAME_RE = __import__('re').compile(r'(?!x)x')
        v3 = G.path_violation('results/app/transcript.json')
        check('反证③：改坏文件名判据 ⇒ 该用例不再被拦（证明判据在起作用）',
              v3 is None, 'v=%r' % v3)
    finally:
        G._RESULTS_RAW_NAME_RE = old

    n_pass = 13 + len(ALLOW_CASES) + 2 * len(wl) + 3
    print('[APP-169 §4] 通过 %d 项 / 失败 %d 项（共 %d 项）'
          % (n_pass - len(FAILS), len(FAILS), n_pass))
    if FAILS:
        print('[FAIL] %s' % FAILS)
        return 1
    print('[PASS] 全部通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
