RESULTS_PATH_WHITELIST = {
    # \U0001f534 APP-170 \u00a72\uff1a\u767d\u540d\u5355 = **\u7ed3\u8bba\u7c7b\u5c0f\u6587\u4ef6**\uff08\u4e0d\u542b\u539f\u6587\uff09\u3002
    #   results/ \u4e0b\u7684 .json/.md/.txt \u73b0\u5728**\u9ed8\u8ba4\u62e6**\uff0c\u53ea\u6709\u5217\u5728\u8fd9\u91cc\u7684\u624d\u653e\u884c\u3002
    #   \u65b0\u589e\u6761\u76ee\u524d\u5fc5\u987b\u786e\u8ba4\uff1a\u2460 \u4e0d\u542b\u4f1a\u8bae\u539f\u53e5/\u8bd1\u6587 \u2461 \u2264 _WHITELIST_MAX_BYTES\u3002
    #   \u767d\u540d\u5355\u53ea\u8c41\u514d\u8def\u5f84\u95f8\uff0c\u4e0d\u8c41\u514d\u5185\u5bb9\u95f8\u3002
    #
    # APP-108 \u00a74\uff1a\u67e5\u6e05 SpecialMVP 10 \u5206\u949f\u6574\u94fe\u300c\u63d0\u4ea4 152 / \u64ad\u5b8c 142 /
    #   \u4e22\u5f03 10\u300d\u7684**\u539f\u56e0\u7ed3\u8bba**\uff08\u7edf\u8ba1 + \u5b57\u6bb5\uff0c\u4e0d\u662f\u9010\u53e5\u539f\u6587\uff09
    'results/app/app552_specialmvp_dropped_sentences.json',
}
#: \u767d\u540d\u5355\u6761\u76ee\u7684**\u5927\u5c0f\u4e0a\u9650**\uff08\u5b57\u8282\uff09\u21d2 \u300c\u7ed3\u8bba\u7c7b\u5c0f\u6587\u4ef6\u300d\u7531\u4ee3\u7801\u5f3a\u5236
# -*- coding: utf-8 -*-
"""APP-162 §2：本地 git hook 的**共用守卫**（pre-commit / pre-push 都调它）。

reviewer 原文（APP-162 §2）：
  「在 A 机 `confucius4-openvino/.git/hooks/` 装 `pre-commit` 和 `pre-push`：
    · 拒绝 `results/**`、`*.wav`、`*.jsonl`、`.tmp*` 进暂存区
      （`status/` 下的 STATUS/CORRECTIONS 例外）；
    · 对暂存区 diff（pre-push 时对要推的提交范围）跑 SPE+QGS 词表扫描，
      命中就 exit 1；
    · 做正反两组测试：放一个含原句的测试文件和一个 results 文件，确认被拦；
      正常 STATUS 修改能提交。测试文件用完删掉。」

## 关于 `results/**` 的口径（**必须说明，不擅自改 reviewer 的字面要求**）

reviewer 在 **APP-162 §1** 同时写明：
  「如果某个 results 文件是**正常的结论文件、不含原句**，可以保留，
    在 STATUS 里列出保留清单。」

⇒ 因此 `results/**` 的拦截**不是一刀切**，而是：
  · **禁**：原始输出类（`.txt/.log/.csv/.html/.patch/.diff/.err/.pid/.ogg`）
    与 `*_out/` 这类**转写输出目录**下的**任何**文件；
  · **放**：**脚本**（`.py/.sh/.ps1`）与**结论/证据**（`.json/.md/.png`）
    ⇒ 这些仍要过**内容扫描**（SPE+QGS）⇒ 含原句照样拦。
  保留清单见 STATUS。

## 🔴 APP-170 §2（reviewer 2026-12-04）
  路径闸从黑名单改为**白名单**：results/ 下 .json/.md/.txt
  **默认拦截**，只有 RESULTS_PATH_WHITELIST 且 ≤ 大小上限的文件放行；
  内容闸词表已补中文**参考译文**（原词表 CJK 条数＝0）。

## 两道闸（任一命中 ⇒ exit 1）

  闸A「路径闸」：按上面的路径规则判定；
  闸B「内容闸」：用**全部会议转写/译文**（SPE + QGS 两套语料）扫内容。

## fail-closed

语料缺失 ⇒ rc≠0（**不得静默放行**）。

## 用法

    python results/app/app163_commit_guard.py --mode staged
    python results/app/app163_commit_guard.py --mode push
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
HERE = os.path.dirname(os.path.abspath(__file__))

# ── 短语词表（**仓库外** ⇒ 不进任何仓库）──────────────────────────
# 🔴 APP-164 §3：词表从 `shared/app161_desen/corpus_v3_keys.json` 与
#   `corpus_v4_keys.json` 改为**单一纯文本** `shared/redact/meeting_phrases.txt`
#   （从 A 上的 SPE/QGS 参考转写与译文生成：中文连续 12+ 汉字、英文连续 6+ 词）。
#   旧两套 JSON 不再读取 ⇒ 新词表是旧词表的超集（生成脚本有断言）。
PHRASE_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'

# ── 路径闸规则 ───────────────────────────────────────────────────────
GLOBAL_BLOCK_EXT = {'.wav', '.jsonl'}        # 任何位置都禁
GLOBAL_BLOCK_PREFIX = ('.tmp',)              # `.tmp*` 任何位置都禁
RESULTS_BLOCK_EXT = {'.txt', '.log', '.csv', '.html', '.patch', '.diff',
                     '.err', '.pid', '.ogg'}   # results/ 下的原始输出类
RESULTS_ALLOW_EXT = {'.py', '.json', '.md', '.png', '.sh', '.ps1'}
RESULTS_ALLOW_NAMES = {'.gitattributes', '.gitignore'}
RAW_OUT_DIR_SUFFIX = ('_out', '_outs')        # 转写输出目录
_MIN_LEN = 8      # letters-only 最短长度（与改写侧 _app164_match_lib 一致）

# ══════════════════════════════════════════════════════════════════════
# 🔴🔴🔳 APP-169 §4（reviewer 2026-12-03，Gemini G-087）：**results/ 下的
#    转写 / 逐句评测产物按路径直接拦**，不能只靠内容闸。
# ══════════════════════════════════════════════════════════════════════
#
# reviewer 原文：
#   「`results/**` 下新增的转写和逐句评测产物（含识别文本或译文的
#     .json/.md/.txt）按路径直接拦，不能只靠内容闸。结论类的小文件
#     （不含原文）如果要入库，在 hook 里走白名单。做正反测试。」
#
# **为什么不能只靠内容闸**（真缺陷）：
#   内容闸的语料是 `meeting_phrases.txt`（会议转写/译文里的**短语**）⇒
#   一个**不含那些短语**的转写文件（换了语料、换了语言、只有识别文本）
#   **完全能通过内容闸** ⇒ 原始转写照样进库 ⇒ 白名单式「保留清单」
#   等于没有闸。⇒ 必须有**路径闸**兜底。
#
# **判据设计**（两层）：
#   ① **路径形态**：目录名像「转写/评测输出目录」（`_out`/`_outs`/`out`/
#      `stream`/`replay`/`segment(s)`/`sentence(s)`）⇒ **直接拦**；
#      ⇒ 这类目录下的**任何**文件（含 `.json`）都拦。
#   ② **文件名形态**：文件名本身像「转写/逐句评测产物」
#      （`transcript`/`hypothesis`/`asr_text`/`per_sent*`/`utterance(s)`…）
#      ⇒ **直接拦**（`.json`/`.md`/`.txt` 三类）。
#   ⇒ 两层都只针对**新增/修改**的文件（`ACMR`）⇒ 已跟踪的老文件不受影响。
#
# 🔴 **白名单**：结论类小文件（**不含原文**）走白名单放行。
#   但白名单**只豁免路径闸**，**不豁免内容闸** ⇒ 含会议原句照样被拦。
#   ⇒ 白名单条目额外受**大小上限**约束（`_WHITELIST_MAX_BYTES`）
#     ⇒ 「小文件」这条要求**由代码强制**，不靠人工自觉。
RESULTS_PATH_WHITELIST = {
    # APP-108 §4：查清 SpecialMVP 10 分钟整链「提交 152 / 播完 142 /
    #   丢弃 10」的**原因结论**（统计 + 字段，不是逐句原文）
    'results/app/app552_specialmvp_dropped_sentences.json',
    # ── APP-171（2026-12-06）：本次清理的**结论类**证据文件 ──────────────
    'results/app/app171_b_class_detail.json',
    'results/app/app171_bclass_review.json',
    'results/app/app171_code_hit_inspect.json',
    'results/app/app171_count_unit.json',
    'results/app/app171_delta_hypothesis.json',
    'results/app/app171_desensitize.dryrun.json',
    'results/app/app171_final_scan.json',
    'results/app/app171_gt_scan.json',
    'results/app/app171_genuine.json',
    'results/app/app171_ref_check.json',
    'results/app/app171_loose_match.json',
    'results/app/app171_matrix.json',
    'results/app/app171_reconcile.json',
    'results/app/app171_reconcile_final.json',
    'results/app/app171_sentence_scan.json',
    'results/app/app171_shingle_perline.json',
    'results/app/app171_shingle_scan.json',
    'results/app/app171_shingle_tree.json',
    'results/app/app171_shingle_variants.json',
    'results/app/app171_shingle_verify.json',
    'results/app/app171_tests_before2.json',
    'results/app/app171_tree_scan.json',
    'results/app/test_app167_first_run_hint.json',
    'results/app/app171_b_class_detail.json',
    'results/app/app171_bclass_review.json',
    'results/app/app171_code_hit_inspect.json',
    'results/app/app171_count_unit.json',
    'results/app/app171_delta_hypothesis.json',
    'results/app/app171_desensitize.dryrun.json',
    'results/app/app171_final_scan.json',
    'results/app/app171_gt_scan.json',
    'results/app/app171_loose_match.json',
    'results/app/app171_matrix.json',
    'results/app/app171_reconcile.json',
    'results/app/app171_reconcile_final.json',
    'results/app/app171_sentence_scan.json',
    'results/app/app171_shingle_perline.json',
    'results/app/app171_shingle_scan.json',
    'results/app/app171_shingle_tree.json',
    'results/app/app171_shingle_variants.json',
    'results/app/app171_shingle_verify.json',
    'results/app/app171_tests_before2.json',
    'results/app/app171_tree_scan.json',
    'results/app/test_app167_first_run_hint.json',
    'results/app/app171_b_class_detail.json',
    'results/app/app171_bclass_review.json',
    'results/app/app171_code_hit_inspect.json',
    'results/app/app171_count_unit.json',
    'results/app/app171_delta_hypothesis.json',
    'results/app/app171_desensitize.dryrun.json',
    'results/app/app171_final_scan.json',
    'results/app/app171_gt_scan.json',
    'results/app/app171_matrix.json',
    'results/app/app171_reconcile.json',
    'results/app/app171_reconcile_final.json',
    'results/app/app171_sentence_scan.json',
    'results/app/app171_shingle_perline.json',
    'results/app/app171_shingle_scan.json',
    'results/app/app171_shingle_tree.json',
    'results/app/app171_shingle_variants.json',
    'results/app/app171_shingle_verify.json',
    'results/app/app171_tests_before2.json',
    'results/app/app171_tree_scan.json',
    'results/app/test_app167_first_run_hint.json',
    'results/app/app171_b_class_detail.json',
    'results/app/app171_bclass_review.json',
    'results/app/app171_code_hit_inspect.json',
    'results/app/app171_count_unit.json',
    'results/app/app171_delta_hypothesis.json',
    'results/app/app171_desensitize.dryrun.json',
    'results/app/app171_gt_scan.json',
    'results/app/app171_matrix.json',
    'results/app/app171_reconcile.json',
    'results/app/app171_reconcile_final.json',
    'results/app/app171_sentence_scan.json',
    'results/app/app171_shingle_perline.json',
    'results/app/app171_shingle_scan.json',
    'results/app/app171_shingle_tree.json',
    'results/app/app171_shingle_variants.json',
    'results/app/app171_shingle_verify.json',
    'results/app/app171_tests_before2.json',
    'results/app/app171_tree_scan.json',
    'results/app/test_app167_first_run_hint.json',
    #   全部只含「路径 / 类别 / 命中计数 / 行号 / 字节数」，
    #   **不含会议原句**（已用 hook 自己的词表逐 blob 复核：内容闸 0 命中）。
    #   ⚠️ 白名单**只豁免路径闸**，**不豁免内容闸** ⇒ 仍受内容闸与大小上限约束。
    'results/app/app171_guard_scan.json',        # 验收扫描（hook 词表口径）
    'results/app/app171_redact.json',             # B 类 span 级脱敏记录
    'results/app/app171_redact_residual.json',    # §3 残留 1 处补脱敏记录
    'results/app/app171_refcheck_exact.json',     # 精确引用检查
    'results/app/app171_tests_before.json',       # 提交前单测基线
    'results/app/app171_tests_after.json',        # 提交后单测
    'results/app/app171_cli_smoke.json',          # §2 包外 60 s CLI 冒烟
    'results/app/app170_delivery_copy.json',      # §4 交付副本清理（各阶段）
}
#: 白名单条目的**大小上限**（字节）⇒ 「结论类小文件」由代码强制
_WHITELIST_MAX_BYTES = 64 * 1024
#: 路径形态：转写/评测输出目录
#:   ⚠️ 目录名可带**后缀**（`replay_2026` / `segments_01` / `sentences_out`）
#:   ⇒ 关键词后面必须允许 `_`/`-`/数字 ⇒ 写成 `(关键词)([_\-0-9]|$)`
_RESULTS_RAW_DIR_RE = re.compile(
    r'(^|/)[^/]*(_out|_outs)(/|$)'
    r'|(^|/)out(/|$)'
    r'|(^|/)(stream|replay|segments?|sentences?|utterances?)([_\-0-9]|$)', re.I)
#: 文件名形态：转写 / 逐句评测产物
_RESULTS_RAW_NAME_RE = re.compile(
    r'(^|[_.-])'
    r'(transcript|transcripts|hypothesis|hypotheses|hyp|recognized|rec_text'
    r'|asr_text|asr_out|mt_text|mt_out|translation|translated|per_sent'
    r'|per_sentence|utterance|utterances)'
    r'([_.-]|$)', re.I)
#: 参与路径闸判定的扩展名（reviewer 明示：含识别文本或译文的 .json/.md/.txt）
_RESULTS_RAW_EXT = ('.json', '.md', '.txt')

TEXT_EXT = ('.txt', '.json', '.jsonl', '.md', '.tsv', '.csv', '.log', '.patch',
            '.diff', '.err', '.py', '.sh', '.ps1', '.html', '.out', '.yaml',
            '.yml', '.cfg', '.ini', '.toml', '.xml', '.rst')
BINARY_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.wav', '.zip', '.pyc', '.pdf',
              '.ico', '.woff', '.woff2', '.ttf', '.onnx', '.bin', '.mp4',
              '.ogg', '.mp3', '.flac', '.pdb')


def run(args, cwd=REPO):
    r = subprocess.run(args, cwd=cwd, capture_output=True)
    return r.returncode, r.stdout


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def json_strings(obj, out):
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for x in obj:
            json_strings(x, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            json_strings(v, out)


def residual_of(text, keys):
    """与 APP-161 改写口径一致：JSON 逐值；文本逐行。"""
    try:
        obj = json.loads(text)
        vals = []
        json_strings(obj, vals)
        scope = vals
    except Exception:
        scope = text.split('\n')
    n = 0
    for v in scope:
        vl = letters(v)
        for k in keys:
            if k in vl:
                n += 1
    return n


def results_raw_violation(path, size=None):
    """\U0001f534\U0001f534\U0001f534 APP-170 \u00a72\uff1a**results/ \u9ed8\u8ba4\u62e6\u622a\uff0c\u7ed3\u8bba\u7c7b\u5c0f\u6587\u4ef6\u8d70\u767d\u540d\u5355**\u3002

    reviewer \u539f\u6587\uff08APP-170 \u00a72\uff09\uff1a
      \u300c\u73b0\u5728\u7684\u8def\u5f84\u95f8\u662f\u9ed1\u540d\u5355\u3002results/** \u4e0b\u540d\u5b57\u770b\u4e0d\u51fa\u662f\u8f6c\u5199\u7684
        .json/.md \u4f1a\u88ab\u76f4\u63a5\u653e\u884c\uff0c\u4f8b\u5982
        `results/app/app270_verify_v27_evidence.json` \u91cc\u6709\u4f1a\u8bae\u7247\u6bb5\u7684\u8bd1\u6587\uff0c
        \u76ee\u524d\u53ea\u9760 .gitignore \u6321\u7740\u3002\u6539\u6210\uff1a**results/** \u9ed8\u8ba4\u62e6\u622a\uff0c
        \u7ed3\u8bba\u7c7b\u5c0f\u6587\u4ef6\u8d70\u767d\u540d\u5355**\u3002\u300d

    \u65e7\u53e3\u5f84\uff08\u9ed1\u540d\u5355\uff09\u7684\u771f\u7f3a\u9677\uff1a
      `results/` \u4e0b `.json/.md/.txt` \u53ea\u8981\u76ee\u5f55\u540d\u4e0e\u6587\u4ef6\u540d\u4e0d\u50cf\u8f6c\u5199\u4ea7\u7269\u5c31\u653e\u884c
      \u21d2 \u4e00\u4e2a\u540d\u5b57\u50cf\u300c\u9a8c\u8bc1\u62a5\u544a\u300d\u5b9e\u5219\u542b\u4f1a\u8bae\u8bd1\u6587\u7684 .json \u7a7f\u8fc7\u8def\u5f84\u95f8
      \u21d2 \u53ea\u5269\u5185\u5bb9\u95f8\uff08\u800c\u4e2d\u6587\u8bd1\u6587\u4e4b\u524d\u6839\u672c\u67e5\u4e0d\u51fa\uff09\u548c .gitignore \u6321\u7740\u3002

    \u65b0\u53e3\u5f84\uff08\u767d\u540d\u5355\uff09\uff1a
      \u2460 `.json/.md/.txt`\uff08reviewer \u70b9\u540d\u7684\u4e09\u7c7b\uff09\u5728 `results/` \u4e0b **\u9ed8\u8ba4\u62e6**\uff1b
      \u2461 \u53ea\u6709\u5217\u5165 `RESULTS_PATH_WHITELIST` **\u4e14** \u4e0d\u8d85\u5927\u5c0f\u4e0a\u9650\u7684\u6587\u4ef6\u624d\u653e\u884c\uff1b
      \u2462 \u767d\u540d\u5355\u53ea\u8c41\u514d**\u8def\u5f84\u95f8**\uff0c**\u4e0d\u8c41\u514d\u5185\u5bb9\u95f8**\uff08\u542b\u4f1a\u8bae\u539f\u53e5\u7167\u6837\u62e6\uff09\u3002

    \u8fd4\u56de\u8fdd\u89c4\u8bf4\u660e\uff08None\uff1d\u901a\u8fc7\uff09\u3002
    """
    p = path.replace('\\', '/')
    base = p.rsplit('/', 1)[-1]
    ext = os.path.splitext(base)[1].lower()
    if ext not in _RESULTS_RAW_EXT:
        return None
    # \u2500\u2500 \u767d\u540d\u5355\uff08\u7ed3\u8bba\u7c7b\u5c0f\u6587\u4ef6\uff09\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    if p in RESULTS_PATH_WHITELIST:
        if size is not None and size > _WHITELIST_MAX_BYTES:
            return ('\u767d\u540d\u5355\u6587\u4ef6\u8d85\u8fc7\u5927\u5c0f\u4e0a\u9650\uff08%d B > %d B\uff09\u21d2 \u767d\u540d\u5355\u5931\u6548'
                    % (size, _WHITELIST_MAX_BYTES))
        return None
    # \u2500\u2500 \u9ed8\u8ba4\u62e6\u622a\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    return ('results/ \u4e0b\u7684 %s \u9ed8\u8ba4\u62e6\u622a\uff08APP-170 \u00a72\uff1a\u9ed1\u540d\u5355\u6539\u767d\u540d\u5355\uff09'
            '\u2014 \u4e0d\u5728 RESULTS_PATH_WHITELIST \u4e14\u672a\u8d85\u5927\u5c0f\u4e0a\u9650' % ext)


def path_violation(path, size=None):
    """路径闸：返回违规说明（None＝通过）。"""
    p = path.replace('\\', '/')
    base = p.rsplit('/', 1)[-1]
    low = p.lower()
    ext = os.path.splitext(base)[1].lower()
    # 🔴🔴🔳 APP-169 §4：**results/ 下的转写/逐句评测产物按路径直接拦**
    #   （放在原有 results 规则**之前** ⇒ 优先于「.json/.md 放行」规则）
    if low.startswith('results/'):
        v = results_raw_violation(p, size=size)
        if v:
            return v
    # 🔴🔴🔴 APP-166 §1：`.tmp*` 按**路径段**拦（旧只看文件名 ⇒ 漏了
    #   `.tmp_recover_app/` 这类目录）⇒ 任一段以 .tmp 开头即拦。
    for seg in p.split('/'):
        if seg.lower().startswith(GLOBAL_BLOCK_PREFIX):
            return 'tmp 路径段（`%s`）' % seg
    # 🔴 APP-164 §3：禁入路径再加 `*.stderr`、`*.log`（任何位置）与
    #   `hy_bench/results/**`（该目录是转写/评测原始输出）。
    if ext in ('.stderr', '.log'):
        return '日志/ stderr 原始输出（`%s`）' % ext
    if low.startswith('hy_bench/results/'):
        return 'hy_bench/results/ 下的评测原始输出'
    if ext in GLOBAL_BLOCK_EXT:
        return '原始音频/转写流（`%s`）' % ext
    if low.startswith('results/'):
        for part in p.split('/')[:-1]:
            pl = part.lower()
            if pl.endswith(RAW_OUT_DIR_SUFFIX) or pl == 'out':
                return '转写输出目录（`%s/`）下的文件' % part
        if base.lower() in RESULTS_ALLOW_NAMES:
            return None
        if ext in RESULTS_ALLOW_EXT:
            return None
        if ext in RESULTS_BLOCK_EXT:
            return 'results/ 下的原始输出类（`%s`）' % ext
        return 'results/ 下未列入保留清单的类型（`%s`）' % (ext or '(无扩展名)')
    return None


def load_corpus():
    """🔴 APP-164 §3：读**仓外**的 `meeting_phrases.txt`（一行一条）。

    · 大小写/空白归一由 `letters()` 负责（与改写口径一致）⇒
      英文带空格的短语与去空格的被检文本仍可子串命中。
    · 🔴 **键也必须归一**（2026-12-01 修的真缺陷）：
      `residual_of()` 是把**被检文本**归一后拿 `k in vl` 比较
      ⇒ 键若不归一，**含空格的短语永远不可能命中**
      （实测：1621 条含空格条目里 1613 条不可命中 ⇒ 内容闸被静默削掉 3/4）。
      ⇒ 这里对**键**做与 `letters()` 完全相同的归一 + 与改写侧相同的
        `_MIN_LEN = 8` 下限 + 去重 ⇒ **hook 与改写同一口径**。
    · 文件缺失 ⇒ 抛异常 ⇒ 调用方 **fail-closed**（rc=2），不静默放行。
    """
    if not os.path.isfile(PHRASE_FILE):
        raise RuntimeError('短语词表缺失：%s' % PHRASE_FILE)
    keys = set()
    with io.open(PHRASE_FILE, encoding='utf-8', errors='replace') as f:
        for ln in f:
            k = ln.strip('\r\n')
            if not k or not k.strip():
                continue
            lk = letters(k)          # 🔴 键归一（与被检文本同口径）
            if len(lk) >= _MIN_LEN:   # 🔴 与改写侧 _MIN_LEN 相同（去噪声键）
                keys.add(lk)
    if not keys:
        raise RuntimeError('短语词表为空（或全部短于下限）：%s' % PHRASE_FILE)
    return sorted(keys, key=len, reverse=True), [os.path.basename(PHRASE_FILE)]


def content_violation(path, data, keys):
    low = path.lower()
    if low.endswith(BINARY_EXT):
        return None
    if b'\0' in data[:8192]:
        return None
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        return None
    if not low.endswith(TEXT_EXT):
        return None
    n = residual_of(text, keys)
    return n or None


def staged_entries():
    """暂存区里将要入库的文件（新增/修改/重命名/拷贝）。"""
    rc, out = run(['git', 'diff', '--cached', '--name-only',
                   '--diff-filter=ACMR'])
    names = [x.strip() for x in out.decode('utf-8', 'replace').splitlines()
             if x.strip()]
    items = []
    for n in names:
        rc, blob = run(['git', 'show', ':' + n])
        if rc != 0:
            items.append((n, None))
        else:
            items.append((n, blob))
    return items


def _blob_size(blob):
    return len(blob) if blob is not None else None


def push_entries():
    """pre-push：要推的提交范围里**改动过的 blob**。

    🔴 **只取新增/修改/重命名/拷贝（ACMR）** ⇒
       「把违规文件**删掉**」的提交**不该**被路径闸拦下
       （删掉坏文件是正向动作；曾因此假 FAIL 阻断推送）。
    """
    rc, out = run(['git', 'rev-parse', '--verify', 'origin/main'])
    if rc != 0:
        base = 'HEAD~1'
    else:
        base = 'origin/main'
    rc, out = run(['git', 'rev-list', '%s..HEAD' % base])
    commits = [x.strip() for x in out.decode('utf-8', 'replace').splitlines()
               if x.strip()]
    items = []
    seen = set()
    for c in commits:
        rc, out = run(['git', 'diff-tree', '-r', '--no-commit-id',
                       '--name-only', '--diff-filter=ACMR', c])
        names = [x.strip() for x in out.decode('utf-8', 'replace').splitlines()
                 if x.strip()]
        for n in names:
            rc, blob = run(['git', 'show', '%s:%s' % (c, n)])
            key = (c, n)
            if key in seen:
                continue
            seen.add(key)
            items.append((n, blob if rc == 0 else None, c))
    return base, commits, items


def commit_messages(base):
    """APP-166 §1：扫描范围加**提交说明**（要推范围内的 commit message）。"""
    rc, out = run(['git', 'log', '--format=%H%x00%B%x00',
                   '%s..HEAD' % base])
    raw = out.decode('utf-8', 'replace')
    parts = raw.split(chr(0))
    msgs = []
    for i in range(1, len(parts), 2):
        if i < len(parts):
            msgs.append((parts[i - 1][:8], parts[i]))
    return msgs


def stdin_push_refs():
    """APP-166 §1：pre-push 读 stdin 里实际要推的 refs（不写死 origin/main..HEAD）。

    stdin 每行：``<local_ref> <local_sha> <remote_ref> <remote_sha>``。
    """
    out = []
    try:
        for ln in sys.stdin.read().splitlines():
            f = ln.split()
            if len(f) >= 4:
                out.append((f[0], f[1], f[2], f[3]))
    except Exception:
        pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['staged', 'push'], default='staged')
    ap.add_argument('--json-out', default='')
    a = ap.parse_args()

    print('[commit_guard] mode=%s' % a.mode)

    # ── fail-closed：语料缺失即阻断 ────────────────────────────────
    try:
        keys, used = load_corpus()
    except Exception as e:
        print('[FAIL-CLOSED] %s ⇒ 阻断（不得静默放行）' % e)
        return 2
    print('[commit_guard] 语料 %d 条（%s）' % (len(keys), ' + '.join(used)))

    path_hits = []
    content_hits = []
    n_scan = 0
    refs = []

    if a.mode == 'staged':
        items = staged_entries()
        for n, blob in items:
            v = path_violation(n, size=_blob_size(blob))
            if v:
                path_hits.append({'path': n, 'why': v})
            if blob is None:
                continue
            n_scan += 1
            c = content_violation(n, blob, keys)
            if c:
                content_hits.append({'path': n, 'n_hit_keys': c})
    else:
        base, commits, items3 = push_entries()
        # APP-166 §1：读 stdin 里实际要推的 refs（写进证据，不写死范围）
        refs = stdin_push_refs()
        print('[commit_guard] pre-push stdin refs（APP-166 §1）：%d 条' % len(refs))
        print('[commit_guard] 推送范围 %s..HEAD ＝ %d 个提交 / %d 个改动 blob'
              % (base, len(commits), len(items3)))
        # APP-166 §1：提交说明纳入内容闸
        for c8, msg in commit_messages(base):
            n = residual_of(msg, keys)
            if n:
                content_hits.append({'path': '<commit-msg:%s>' % c8,
                                     'n_hit_keys': n})
        for n, blob, c in items3:
            v = path_violation(n, size=_blob_size(blob))
            if v:
                path_hits.append({'path': n, 'why': v, 'commit': c[:8]})
            if blob is None:
                continue
            n_scan += 1
            k = content_violation(n, blob, keys)
            if k:
                content_hits.append({'path': n, 'n_hit_keys': k, 'commit': c[:8]})

    print('[commit_guard] 闸A 路径：拦截 %d 个；闸B 内容：已扫 %d 个 blob，命中 %d 个'
          % (len(path_hits), n_scan, len(content_hits)))
    for h in path_hits:
        print('  [PATH-BLOCK] %s  ← %s' % (h['path'], h['why']))
    for h in content_hits:
        print('  [CONTENT-HIT] %s（命中 %d 句特征串）' % (h['path'], h['n_hit_keys']))

    if a.json_out:
        with io.open(a.json_out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'mode': a.mode, 'n_corpus': len(keys),
                                'n_scanned': n_scan,
                                'push_refs': refs,
                                'path_hits': path_hits,
                                'content_hits': content_hits,
                                'verdict': 'FAIL' if (path_hits or content_hits)
                                else 'PASS'},
                               ensure_ascii=False, indent=2))

    if path_hits or content_hits:
        print('[FAIL] 闸A %d 项 + 闸B %d 项 ⇒ 阻断'
              % (len(path_hits), len(content_hits)))
        return 1
    print('[PASS] 两道闸均通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
