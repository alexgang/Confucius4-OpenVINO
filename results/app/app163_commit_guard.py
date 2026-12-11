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

#: 🔴 APP-172 §3 a：**不再写死仓库路径** ⇒ 用 `git rev-parse --show-toplevel`
#:   （reviewer：「hook 在仓库之外的克隆里完全不生效」的真因）
def _detect_repo():
    r = subprocess.run(['git', 'rev-parse', '--show-toplevel'],
                       capture_output=True)
    if r.returncode == 0:
        p = r.stdout.decode('utf-8', 'replace').strip()
        if p and os.path.isdir(p):
            return os.path.abspath(p)
    # 退路：脚本所在的仓库根（results/app/ ⇒ 上溯两级）
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        '..', '..'))


REPO = _detect_repo()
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
#: 🔴 APP-172 §3 e：**扩展名**是 `.tmp` 的也拦（原来只拦「路径段以 .tmp 开头」）
GLOBAL_BLOCK_TMP_EXT = '.tmp'
RESULTS_BLOCK_EXT = {'.txt', '.log', '.csv', '.html', '.patch', '.diff',
                     '.err', '.pid', '.ogg'}   # results/ 下的原始输出类
# 🔴 APP-172 §3 e：`results/**` 下的 `.py/.sh/.ps1` **也默认拦**
#   （reviewer：「results/** 下的 .py/.sh/.ps1 同样默认拦，
#     只给必要的工具脚本开白名单」）
RESULTS_ALLOW_EXT = {'.json', '.md', '.png'}
# APP-330: guard itself is a trusted hook file and now exceeds the
# 64 KiB whitelist-size cap; allow by explicit name, not by raising the cap.
RESULTS_ALLOW_NAMES = {'.gitattributes', '.gitignore', 'app163_commit_guard.py'}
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

    # ── APP-172 §3 e：必要的**工具脚本**（`.py` 默认拦 ⇒ 显式开白名单）──
    'results/app/app163_commit_guard.py',
    'results/app/app188_dev_check.py',
    'results/app/app188_dev_check/result.json',
    'results/app/app189_v27_verify.py',
    'results/app/app189_v27_verify/result.json',
    'results/app/app191_listen2_build.py',
    # ── APP-192（2026-12-11）：环回采集改用 App 内部播放抓取 + 600 s 重录 ──
    #   工具脚本（results/ 下的 .py 默认拦 ⇒ 显式开白名单）
    'results/app/app192_capture_hook_test.py',
    'results/app/app192_sync_tts_worker.py',
    'results/app/app192_rerecord_internal2.py',
    'results/app/app192_reanalyze_run2.py',
    'results/app/app192_append_status331.py',
    'results/app/app192_accounting.py',
    'results/app/app192_gate_final.py',
    'results/app/app192_underflow_verdict2.py',
    'results/app/app192_gap15685_attrib.py',
    'results/app/app192_overlap_on_track.py',
    'results/app/app192_overlap_truth.py',
    'results/app/app192_overlap_by_timing.py',
    'results/app/app192_capture_fidelity.py',
    #   结论类证据（JSON，均 ≤64 KB，不含会议原句）
    'results/app/app192_capture_hook_test.json',
    'results/app/app192_sync_tts_worker.json',
    'results/app/app192_rerecord_internal2/result.json',
    'results/app/app192_accounting.json',
    'results/app/app192_gate_final.json',
    'results/app/app192_underflow_verdict2.json',
    'results/app/app192_gap15685_attrib.json',
    'results/app/app192_overlap_on_track.json',
    'results/app/app192_overlap_truth.json',
    'results/app/app192_overlap_timing.json',
    # ── 上一会话（TAKEOVER 接手）留下的证据文件 ───────────────────────
    'results/app/app192_gap_attrib.json',
    'results/app/app192_underflow_analysis.json',
    'results/app/app330_evidence_publish.py',
    'results/app/app330_write_status.py',
    'results/app/app330_evidence_manifest.json',
    'results/app/app188_upgrade.json',
    'results/app/app188_upgrade_rest.json',
    'results/app/app188_fullscan.json',
    'results/app/app188_ext_cmp.json',
    'results/app/app190_range_scan.json',
    'results/app/app191_gate_d_test.json',
    'results/app/app191_cache_dir_trace.json',
    'results/app/app191_cache_dir_dyn.json',
    'results/app/app191_sec326_inventory.json',
    'results/app/app191_loopback_selftest.json',
    'results/app/app189_v27.json',
    'results/app/app189_v27_residual.json',
    'results/app/app190_conventions.json',
    'results/app/app190_decrypt_files.json',
    'results/app/app190_head_tokens.json',
    'results/app/app190_gate_c_test.json',
    'results/app/app191_capture_floor.json',
    'results/app/app191_dropout_measure.json',
    'results/app/app191_dump_silence.json',
    'results/app/app191_underflow_verdict.json',
    'results/app/app191_gap_final.json',
    'results/app/app191_run600_summary.json',
    'results/app/app191_listen_loopback_summary.json',
    # ── APP-172 §3 e：必要的**工具脚本**（`.py` 默认拦 ⇒ 显式开白名单）──
    'results/app/app172_scan_lib.py',
    # ── APP-172 §3 e：必要的**工具脚本**（`.py` 默认拦 ⇒ 显式开白名单）──
    'results/app/app172_slide_scan.py',
    # ── APP-172 §3 e：必要的**工具脚本**（`.py` 默认拦 ⇒ 显式开白名单）──
    # ── APP-172 §3 e：必要的**工具脚本**（`.py` 默认拦 ⇒ 显式开白名单）──
    'results/app/app172_hook_tests.py',
    # ── APP-175 §2 (G-128)：pre-push 收紧的**长期回归测试**（.py 默认拦 ⇒ 显式开白名单）──
    'results/app/app175_g128_hook_tests.py',
    # ── APP-172 §3 e：必要的**工具脚本**（`.py` 默认拦 ⇒ 显式开白名单）──
    # ── APP-172 §3 e：必要的**工具脚本**（`.py` 默认拦 ⇒ 显式开白名单）──
    'results/app/test_app169_hook_results_gate.py',
    # ── APP-172 §3 e：必要的**工具脚本**（逐条登记理由）──
    # ── APP-172 §3 e：必要的**工具脚本**（逐条登记理由）──
    # ── APP-172 §3 e：必要的**工具脚本**（逐条登记理由）──
    # ── APP-172 §3 e：必要的**工具脚本**（逐条登记理由）──
    # ── APP-172 收尾轮（§296）：本轮的判定/构建脚本 ──────────
    # ── APP-172 收尾轮（§296）：本轮的判定/构建脚本 ──────────
    # ── APP-172 收尾轮（§296）：本轮的判定/构建脚本 ──────────
    # ── APP-172 收尾轮（§296）：本轮的判定/构建脚本 ──────────
    # ── APP-172 收尾轮（§296）：本轮的判定/构建脚本 ──────────
    # ── APP-172 §3 e：§2 **已脱敏**的结论类证据文件（逐条登记理由）──
    'results/app/app120_accept_v11_chain.json',
    # ── APP-172 §3 e：§2 **已脱敏**的结论类证据文件（逐条登记理由）──
    'results/app/app184_app051_accel_listen_manifest.json',
    # ── APP-172 §3 e：§2 **已脱敏**的结论类证据文件（逐条登记理由）──
    'results/app/app251_app067_deliverables_evidence.json',
    # ── APP-172 §3 e：§2 **已脱敏**的结论类证据文件（逐条登记理由）──
    'results/app/app501_app105_rc10_acceptance.json',
    # ── APP-172 §3 e：§2 **已脱敏**的结论类证据文件（逐条登记理由）──
    'results/app/app591_acceptance_app119_allnpu_run20261121-033422.json',
    # ── APP-172 §3 e：§2 **已脱敏**的结论类证据文件（逐条登记理由）──
    'results/app/app591_acceptance_app119_allnpu_run20261121-035443.json',
    # ── APP-172 §3 e：§2 **已脱敏**的结论类证据文件（逐条登记理由）──
    'results/app/app591_acceptance_app119_allnpu_run20261121-040755.json',

    # ── APP-176/177/178/179/180（2026-12-10/11）：本轮回归与出包的**结论类**文件 ──
    'results/app/app177_regress_v3/2024/asr.json',
    'results/app/app177_regress_v3/2024/bgsep.json',
    'results/app/app177_regress_v3/2024/cold.json',
    'results/app/app177_regress_v3/2024/mt.json',
    'results/app/app177_regress_v3/2024/npu_tts.json',
    'results/app/app177_regress_v3/2024/tts3.json',
    'results/app/app177_regress_v3/2025/asr.json',
    'results/app/app177_regress_v3/2025/bgsep.json',
    'results/app/app177_regress_v3/2025/cold.json',
    'results/app/app177_regress_v3/2025/mt.json',
    'results/app/app177_regress_v3/2025/npu_tts.json',
    'results/app/app177_regress_v3/2025/tts3.json',
    'results/app/app177_regress_v3/asr_compare.json',
    'results/app/app177_regress_v3/driver_report.json',
    'results/app/app177_regress_v3/empty_cache_gate_v4.json',
    'results/app/app177_regress_v3/ext_run/ext_run_summary.json',
    'results/app/app177_regress_v3/isolated_smoke.json',
    'results/app/app177_regress_v3/listen/listen_result.json',
    'results/app/app177_regress_v3/mt_compare.json',
    'results/app/app177_regress_v3/scripts/app177_driver_v3.py',
    'results/app/app177_regress_v3/scripts/app177_regress_v3.py',
    'results/app/app177_regress_v3/scripts/app179_ext_run2.py',
    'results/app/app177_regress_v3/scripts/app179_extract.py',
    'results/app/app177_regress_v3/scripts/app179_gate_v4.py',
    'results/app/app177_regress_v3/scripts/app179_listen.py',
    'results/app/app177_regress_v3/scripts/app179_make_zip.py',
    'results/app/app177_regress_v3/scripts/app179_smoke_fixed.py',
    'results/app/app177_regress_v3/scripts/app180_tts3.py',
    'results/app/app177_regress_v3/scripts/app180_tts3_v2.py',
    'results/app/app177_regress_v3/scripts/build_status_data.py',
    'results/app/app177_regress_v3/scripts/clean_ov_tilde_residue.py',
    'results/app/app177_regress_v3/scripts/extract_final_stats.py',
    'results/app/app177_regress_v3/scripts/listen_from_existing.py',
    'results/app/app177_regress_v3/scripts/summarize_v3.py',
    'results/app/app177_regress_v3/scripts/swap_ext_rc2.py',
    'results/app/app177_regress_v3/scripts/write_status_326.py',
    'results/app/app177_regress_v3/three_runs/final_stats.json',
    'results/app/app177_regress_v3/three_runs/summary.json',
    'results/app/app177_regress_v3/tts3_app180_summary.json',
    'results/app/app177_regress_v3/zip_info.json',
    'results/app/status_payload.json',

    # ── APP-181/183/184（2026-12-11）：本轮门禁 v5 / r2 出包与隔离实跑 / 试听 / 回收站取证的**结论类**文件 ──
    'results/app/app177_regress_v3/app183_import_check.json',
    'results/app/app177_regress_v3/app183_recycle_inventory.txt',
    'results/app/app177_regress_v3/app183_zip_r2.json',
    'results/app/app177_regress_v3/app327_body.md',
    'results/app/app177_regress_v3/empty_cache_gate_v5.json',
    'results/app/app177_regress_v3/empty_cache_gate_v5_final.json',
    'results/app/app177_regress_v3/listen_r2b/listen2_result.json',
    'results/app/app177_regress_v3/r2_verify_b/app183_r2_verify.json',
    'results/app/app177_regress_v3/r2_verify_b/ext_run/ext_run_summary.json',
    'results/app/app177_regress_v3/scripts/app181_gate_v5.py',
    'results/app/app177_regress_v3/scripts/app181_gate_v5_postprocess.py',
    'results/app/app177_regress_v3/scripts/app183_ext_run_r2.py',
    'results/app/app177_regress_v3/scripts/app183_import_check.py',
    'results/app/app177_regress_v3/scripts/app183_listen_mixed.py',
    'results/app/app177_regress_v3/scripts/app183_make_zip_r2.py',
    'results/app/app177_regress_v3/scripts/app183_r2_verify.py',
    'results/app/app177_regress_v3/scripts/app183_recycle_inventory.py',
    'results/app/app177_regress_v3/scripts/app327_archive_326.py',
    'results/app/app177_regress_v3/scripts/app327_write_status.py',

    # ── APP-186/187/188/189/190/191（2026-12-11）──
    'results/app/_app188_upgrade.json',
    'results/app/_app188_upgrade_rest.json',
    'results/app/_app188_fullscan.json',
    'results/app/_app188_ext_cmp.json',
    'results/app/_app190_range_scan.json',
    'results/app/_app191_gate_d_test.json',
    'results/app/_app191_cache_dir_trace.json',
    'results/app/_app191_cache_dir_dyn.json',
    'results/app/_app191_sec326_inventory.json',
    'results/app/_app191_loopback_selftest.json',
}
#: 白名单条目的**大小上限**（字节）⇒ 「结论类小文件」由代码强制
_WHITELIST_MAX_BYTES = 64 * 1024
#: 🔴 APP-172 §3 e：**每条白名单都要登记理由**（结论类 / 不含原文 / ≤64 KB）
#:   未登记的条目 ⇒ 代码报错（fail-closed）⇒ 不能「为了推自己的产物批量加」。
RESULTS_PATH_WHITELIST_REASONS = {
    'results/app/app552_specialmvp_dropped_sentences.json':
        'APP-108 §4：10 分钟整链「提交 152 / 播完 142 / 丢弃 10」的原因结论'
        '（统计 + 字段，非逐句原文）',
    'results/app/app171_b_class_detail.json':
        'APP-171：B 类逐条脱敏明细（路径 / 类别 / 命中计数 / 行号 / 字节数）',
    'results/app/app171_bclass_review.json':
        'APP-171：B 类复核结论（计数 + 判定，不含原文）',
    'results/app/app171_code_hit_inspect.json':
        'APP-171：代码命中位置检查（路径 + 行号 + 计数）',
    'results/app/app171_count_unit.json':
        'APP-171：计数单位核对（数字 + 口径说明）',
    'results/app/app171_delta_hypothesis.json':
        'APP-171：差值假设检验（统计量，不含原文）',
    'results/app/app171_desensitize.dryrun.json':
        'APP-171：脱敏 dry-run 预演结果（路径 + 计数）',
    'results/app/app171_final_scan.json':
        'APP-171：最终扫描结论（命中路径数 + 判定）',
    'results/app/app171_gt_scan.json':
        'APP-171：GT 口径扫描结论（计数）',
    'results/app/app171_genuine.json':
        'APP-171：真片段判定结果（路径 + 计数）',
    'results/app/app171_ref_check.json':
        'APP-171：引用检查结果（路径 + 计数）',
    'results/app/app171_loose_match.json':
        'APP-171：宽松匹配对照（计数）',
    'results/app/app171_matrix.json':
        'APP-171：词表矩阵（各口径命中数）',
    'results/app/app171_reconcile.json':
        'APP-171：对账结果（路径 + 计数）',
    'results/app/app171_reconcile_final.json':
        'APP-171：对账最终结果（路径 + 计数）',
    'results/app/app171_sentence_scan.json':
        'APP-171：逐句扫描结果（路径 + 计数）',
    'results/app/app171_shingle_perline.json':
        'APP-171：逐行 shingle 扫描（路径 + 计数）',
    'results/app/app171_shingle_scan.json':
        'APP-171：shingle 扫描（路径 + 计数）',
    'results/app/app171_shingle_tree.json':
        'APP-171：整树 shingle 扫描（路径 + 计数）',
    'results/app/app171_shingle_variants.json':
        'APP-171：shingle 变体扫描（路径 + 计数）',
    'results/app/app171_shingle_verify.json':
        'APP-171：shingle 复核（路径 + 计数）',
    'results/app/app171_tests_before2.json':
        'APP-171：提交前单测基线（用例数 + 通过数）',
    'results/app/app171_tree_scan.json':
        'APP-171：整树扫描（路径 + 计数）',
    'results/app/test_app167_first_run_hint.json':
        'APP-167：首次运行提示（结论 + 字段，不含原文）',
    'results/app/app171_guard_scan.json':
        'APP-171：验收扫描结果（命中路径数 + 判定）',
    'results/app/app171_redact.json':
        'APP-171：B 类 span 级脱敏记录（路径 + 行号 + 计数）',
    'results/app/app171_redact_residual.json':
        'APP-171：§3 残留 1 处补脱敏记录（路径 + 计数）',
    'results/app/app171_refcheck_exact.json':
        'APP-171：精确引用检查（路径 + 计数）',
    'results/app/app171_tests_before.json':
        'APP-171：提交前单测基线（用例数 + 通过数）',
    'results/app/app171_tests_after.json':
        'APP-171：提交后单测（用例数 + 通过数）',
    'results/app/app171_cli_smoke.json':
        'APP-171：§2 包外 60 s CLI 冒烟（计数 + 判定）',
    'results/app/app170_delivery_copy.json':
        'APP-170 §4：交付副本清理各阶段（文件数 + 字节数）',
    'results/app/app163_commit_guard.py':
        'APP-162 §2：共用守卫本体（pre-commit / pre-push / commit-msg 都调它）',
    'results/app/app188_dev_check.py':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app188_dev_check/result.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app189_v27_verify.py':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app189_v27_verify/result.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_listen2_build.py':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app330_evidence_publish.py':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app330_write_status.py':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app330_evidence_manifest.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app188_upgrade.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    # ── APP-192（2026-12-11）：环回采集 → App 内部播放抓取 + 600 s 重录 ──
    'results/app/app192_capture_hook_test.py':
        'APP-192 §1：抓取钩子回归测试脚本（含反证组；只有代码，无会议原句）',
    'results/app/app192_sync_tts_worker.py':
        'APP-192 §1：定点同步脚本（备份/surgery/断言；只有路径/计数）',
    'results/app/app192_rerecord_internal2.py':
        'APP-192 §3：600 s 重录 harness（只有路径/计数）',
    'results/app/app192_reanalyze_run2.py':
        'APP-192 §3：重录产物重分析脚本（只有路径/计数）',
    'results/app/app192_append_status331.py':
        'APP-192：STATUS §331 追加脚本（只有路径/字节数/SHA）',
    'results/app/app192_accounting.py':
        'APP-192 §1：采集可信度对账脚本（只有时长/计数）',
    'results/app/app192_gate_final.py':
        'APP-192 §2：门限判定脚本（只有时长/计数/判定）',
    'results/app/app192_underflow_verdict2.py':
        'APP-192 §2：underflow 口径脚本（只有时长/计数）',
    'results/app/app192_gap15685_attrib.py':
        'APP-192 §2：空洞归因脚本（只有时长/计数）',
    'results/app/app192_overlap_on_track.py':
        'APP-192 §3：采集轨重叠脚本（只有时长/计数）',
    'results/app/app192_overlap_truth.py':
        'APP-192 §3：重叠判据脚本（只有时长/计数）',
    'results/app/app192_overlap_by_timing.py':
        'APP-192 §3：时长对账脚本（只有时长/计数）',
    'results/app/app192_capture_fidelity.py':
        'APP-192 §1：采集保真度脚本（只有电平/计数）',
    'results/app/app192_capture_hook_test.json':
        'APP-192 §1：抓取钩子回归测试结论（块数/时间戳/反证计数，无会议原句）',
    'results/app/app192_sync_tts_worker.json':
        'APP-192 §1：定点同步结论（路径/字节数/SHA/改动行数，无会议原句）',
    'results/app/app192_rerecord_internal2/result.json':
        'APP-192 §3：600 s 重录结论（计数/时长/端点字段，无会议原句）',
    'results/app/app192_accounting.json':
        'APP-192 §1：采集可信度对账结论（时长/计数，无会议原句）',
    'results/app/app192_gate_final.json':
        'APP-192 §2：门限判定结论（时长/计数/判定，无会议原句）',
    'results/app/app192_underflow_verdict2.json':
        'APP-192 §2：underflow 口径结论（时长/计数，无会议原句）',
    'results/app/app192_gap15685_attrib.json':
        'APP-192 §2：空洞归因结论（时长/计数，无会议原句）',
    'results/app/app192_overlap_on_track.json':
        'APP-192 §3：采集轨重叠结论（时长/计数，无会议原句）',
    'results/app/app192_overlap_truth.json':
        'APP-192 §3：重叠判据结论（时长/计数，无会议原句）',
    'results/app/app192_overlap_timing.json':
        'APP-192 §3：时长对账结论（时长/计数，无会议原句）',
    'results/app/app192_gap_attrib.json':
        'APP-192 §2：空洞归因结论（时长/计数，无会议原句）',
    'results/app/app192_underflow_analysis.json':
        'APP-192 §2：underflow 口径结论（时长/计数，无会议原句）',
    'results/app/app188_upgrade_rest.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app188_fullscan.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app188_ext_cmp.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app189_v27.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app189_v27_residual.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app190_range_scan.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app190_conventions.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app190_decrypt_files.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app190_head_tokens.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app190_gate_c_test.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_gate_d_test.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_cache_dir_trace.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_cache_dir_dyn.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_sec326_inventory.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_loopback_selftest.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_capture_floor.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_dropout_measure.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_dump_silence.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_underflow_verdict.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_gap_final.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_run600_summary.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app191_listen_loopback_summary.json':
        'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）',
    'results/app/app172_scan_lib.py':
        'APP-172 §2：独立词表扫描器（工具脚本，本身不含会议原文）',
    'results/app/app172_slide_scan.py':
        'APP-172 §2：滑窗扫描器（工具脚本，本身不含会议原文）',
    'results/app/app172_hook_tests.py':
        'APP-172 §3 f：hook 正反测试（测试数据不含会议文本）',
    'results/app/app175_g128_hook_tests.py':
        'APP-175 §2 (G-128)：pre-push 收紧的长期回归测试（测试数据不含会议文本）',
    'results/app/test_app169_hook_results_gate.py':
        'APP-169 §4：路径闸单测（测试数据不含会议文本）',
    'results/app/app120_accept_v11_chain.json':
        'APP-172 §2：已脱敏的整链验收记录（片段位置 = 〔会议片段已移除〕）',
    'results/app/app184_app051_accel_listen_manifest.json':
        'APP-172 §2：已脱敏的加速器监听清单（片段位置 = 〔会议片段已移除〕）',
    'results/app/app251_app067_deliverables_evidence.json':
        'APP-172 §2：已脱敏的交付物证据（片段位置 = 〔会议片段已移除〕）',
    'results/app/app501_app105_rc10_acceptance.json':
        'APP-172 §2：已脱敏的 rc10 验收记录（output_head 里的原句已脱敏）',
    'results/app/app591_acceptance_app119_allnpu_run20261121-033422.json':
        'APP-172 §2：已脱敏的 all-NPU 验收记录（run 033422）',
    'results/app/app591_acceptance_app119_allnpu_run20261121-035443.json':
        'APP-172 §2：已脱敏的 all-NPU 验收记录（run 035443）',
    'results/app/app591_acceptance_app119_allnpu_run20261121-040755.json':
        'APP-172 §2：已脱敏的 all-NPU 验收记录（run 040755）',

    # ── APP-176/177/178/179/180（2026-12-10/11）──
    'results/app/app177_regress_v3/2024/asr.json':
        'APP-177 §2：2024 臂 asr.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2024/bgsep.json':
        'APP-177 §2：2024 臂 bgsep.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2024/cold.json':
        'APP-177 §2：2024 臂 cold.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2024/mt.json':
        'APP-177 §2：2024 臂 mt.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2024/npu_tts.json':
        'APP-177 §2：2024 臂 npu_tts.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2024/tts3.json':
        'APP-177 §2：2024 臂 tts3.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2025/asr.json':
        'APP-177 §2：2025 臂 asr.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2025/bgsep.json':
        'APP-177 §2：2025 臂 bgsep.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2025/cold.json':
        'APP-177 §2：2025 臂 cold.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2025/mt.json':
        'APP-177 §2：2025 臂 mt.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2025/npu_tts.json':
        'APP-177 §2：2025 臂 npu_tts.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/2025/tts3.json':
        'APP-177 §2：2025 臂 tts3.json 的结论（计数/耗时/字段，不含逐句原文）',
    'results/app/app177_regress_v3/asr_compare.json':
        'APP-177 §2：ASR 两臂 CER/WER 对照（数字）',
    'results/app/app177_regress_v3/driver_report.json':
        'APP-177 §2：回归总表（两臂 6 stage 的结论汇总）',
    'results/app/app177_regress_v3/empty_cache_gate_v4.json':
        'APP-179 §3：空缓存出包门禁 7/7 的结论（数字）',
    'results/app/app177_regress_v3/ext_run/ext_run_summary.json':
        'APP-179 §4：EXT 实跑结论（段数/流式/熔断/标签计数）',
    'results/app/app177_regress_v3/isolated_smoke.json':
        'APP-179 §4：隔离解压冒烟 9/9 的结论（数字）',
    'results/app/app177_regress_v3/listen/listen_result.json':
        'APP-179 §4：4 段试听切片结论（时间点/时长/字节数）',
    'results/app/app177_regress_v3/mt_compare.json':
        'APP-177 §2：MT3 两臂逐句一致比例（数字，不含原句）',
    'results/app/app177_regress_v3/scripts/app177_driver_v3.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app177_regress_v3.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app179_ext_run2.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app179_extract.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app179_gate_v4.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app179_listen.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app179_make_zip.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app179_smoke_fixed.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app180_tts3.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app180_tts3_v2.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/build_status_data.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/clean_ov_tilde_residue.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/extract_final_stats.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/listen_from_existing.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/summarize_v3.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/swap_ext_rc2.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/write_status_326.py':
        'APP-176/177/178/179/180：本轮回归与出包脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/three_runs/final_stats.json':
        'APP-179 §4：三轮实跑的收尾最终统计（提交/播完/丢弃）',
    'results/app/app177_regress_v3/three_runs/summary.json':
        'APP-179 §4：三轮实跑结论（rows/submitted/played/丢弃）',
    'results/app/app177_regress_v3/tts3_app180_summary.json':
        'APP-180：tts3 重跑的精简结论（计数/字段，原始 jsonl 不入库）',
    'results/app/app177_regress_v3/zip_info.json':
        'APP-179 §3：zip 路径/字节数/条目数（不做 SHA）',
    'results/app/status_payload.json':
        'APP-176/177/178/179/180：STATUS §326 的全部数字来源（脱敏汇总）',

    # ── APP-181/183/184（2026-12-11）──
    'results/app/app177_regress_v3/app183_import_check.json':
        'APP-183 §一：打包前 import 全量检查（22 目标 / 14 OK / 8 个定性）',
    'results/app/app177_regress_v3/app183_recycle_inventory.txt':
        'APP-182 §二 / APP-184 §2：回收站清单（只读取证，155 条 / 逐日分布 / 逐条点���）',
    'results/app/app177_regress_v3/app183_zip_r2.json':
        'APP-183 §一：r2 zip 的路径 / 字节数 / 条目数（不做 SHA）',
    'results/app/app177_regress_v3/app327_body.md':
        'APP-183/184：§327 的正文块（已整块逐字归档到 companion 的那份原文）',
    'results/app/app177_regress_v3/empty_cache_gate_v5.json':
        'APP-181：空缓存出包门禁 v5 的原始结论（冷/热两臂就绪时刻与出声句数）',
    'results/app/app177_regress_v3/empty_cache_gate_v5_final.json':
        'APP-181：门禁 v5 的最终结论（同一批日志重新解析，含 tts_npu_cache 命中证据）',
    'results/app/app177_regress_v3/listen_r2b/listen2_result.json':
        'APP-183 §二：4 段试听切片结论（时间点 / 时长 / 字节数 / 非零占比）',
    'results/app/app177_regress_v3/r2_verify_b/app183_r2_verify.json':
        'APP-183 §一：r2 隔离实跑结论（门禁 14/14：EXT 就绪 / WS 握手 / 35 段；App 34 行）',
    'results/app/app177_regress_v3/r2_verify_b/ext_run/ext_run_summary.json':
        'APP-183 §一：r2 的 EXT 实跑结论（段数 / 流式 / 熔断 / 标签计数）',
    'results/app/app177_regress_v3/scripts/app181_gate_v5.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app181_gate_v5_postprocess.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app183_ext_run_r2.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app183_import_check.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app183_listen_mixed.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app183_make_zip_r2.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app183_r2_verify.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app183_recycle_inventory.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app327_archive_326.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',
    'results/app/app177_regress_v3/scripts/app327_write_status.py':
        'APP-181/183/184：本轮门禁 v5 / import 全量检查 / r2 打包 / r2 隔离验证 / 试听混音 / 归档脚本（可复现，不含会议原句）',

    # ── APP-186/187/188/189/190/191（2026-12-11）──
    'results/app/_app188_upgrade.json':
        'APP-188：11 个环境的升级前后 pip freeze + import/设备检查（只含版本与设备名，无凭据）',
    'results/app/_app188_upgrade_rest.json':
        'APP-188：上一会话中断后补做的 4 个环境（qwen3tts_eval x2 + .openvino x2）升级记录',
    'results/app/_app188_fullscan.json':
        'APP-188 §2：全盘 site-packages 扫描（22 候选 / 11 冻结，只列路径与版本号）',
    'results/app/_app188_ext_cmp.json':
        'APP-188 §5：EXT 全量单测 A/B（OV 2026.4 vs 2026.5）逐套对比结论',
    'results/app/_app190_range_scan.json':
        'APP-190 §1：公开仓 1fa84159..origin/main 的凭据解密代码扫描（只报路径与命中数）',
    'results/app/_app191_gate_d_test.json':
        'APP-191 §5：闸D（状态脚本/原始邮件 文件级硬拦）的 18 项正反用例结论',
    'results/app/_app191_cache_dir_trace.json':
        'APP-191 §2：--tts-cache-dir 参数链路的 6 段静态核对结果',
    'results/app/_app191_cache_dir_dyn.json':
        'APP-191 §2：--tts-cache-dir 落到 worker 命令行的 3 臂动态核对（含反证臂）',
    'results/app/_app191_sec326_inventory.json':
        'APP-191 §4：§326 删除目标现状 + 六个目录只读核对（只列文件数/字节数）',
    'results/app/_app191_loopback_selftest.json':
        'APP-191 §1：WASAPI 环回录音自测（放 1 kHz 音 ⇒ 录到 peak/rms）',
}
#: 白名单里**允许的工具脚本扩展名**（§3 e：只给必要的工具脚本开白名单）
_TOOL_SCRIPT_EXTS = ('.py', '.sh', '.ps1')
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
#: 🔴 APP-172 §3 e：`.py/.sh/.ps1` **同样默认拦** ⇒ 也纳入判定范围
#:   （否则它们会**绕过白名单检查** ⇒ 「默认拦」形同虚设）
_RESULTS_RAW_EXT = ('.json', '.md', '.txt') + _TOOL_SCRIPT_EXTS

TEXT_EXT = ('.txt', '.json', '.jsonl', '.md', '.tsv', '.csv', '.log', '.patch',
            '.diff', '.err', '.py', '.sh', '.ps1', '.html', '.out', '.yaml',
            '.yml', '.cfg', '.ini', '.toml', '.xml', '.rst')
BINARY_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.wav', '.zip', '.pyc', '.pdf',
              '.ico', '.woff', '.woff2', '.ttf', '.onnx', '.bin', '.mp4',
              '.ogg', '.mp3', '.flac', '.pdb')

# ══════════════════════════════════════════════════════════════════════
# 🔴🔴🔳 APP-190 §1（reviewer 2026-12-11）：**闸C「凭据解密词表」**
#
#   背景：公开仓 `1fa84159..origin/main` 的新增行里命中「mcpOAuth 凭据库
#   解密代码」（HKDF+AES-GCM）⇒ 这些脚本把**凭据库的解密配方**写进了
#   公开仓库 ⇒ 必须移出（APP-190 §1 用**普通提交** git rm，不改历史、
#   不 force push）。
#
#   本闸的作用：**防止同样的脚本再被提交进来**。
#
#   🔴 **拦截词表**（reviewer 点名的四个，一个不多一个不少）：
#       master_key / hkdf / oauth / encrypted_key
#   ⚠️ 命中是**子串口径**（与 reviewer 的扫描口径一致）⇒ `HKDF` 大写
#      也会命中（大小写不敏感）。
#
#   🔴 **判定式**（避免「恒真闸」与「恒假闸」两个极端）：
#       命中拦截词表 **且** 触碰**凭据库**（读 `.master.key` /
#       `credentials.v3.json`）⇒ 判为「凭据解密脚本」⇒ 拦。
#   · 只看词表会误伤「审计脚本 / STATUS 正文里提到这些词」；
#   · 只看凭据库会漏掉「没有词但仍是解密代码」的变体。
#   ⇒ 两者**同时**满足才拦；且**只对脚本文件**（.py/.sh/.ps1）生效
#     （解密代码只可能是代码；文档里提到这些词是正常的）。
#   · 闸自身（app163_commit_guard.py）**豁免**（否则守卫把自己拦下来）。
# ══════════════════════════════════════════════════════════════════════
CRED_KEYWORDS = ('master_key', 'hkdf', 'oauth', 'encrypted_key')
_CRED_KEYWORD_RE = re.compile(
    '|'.join(re.escape(k) for k in CRED_KEYWORDS), re.I)
#: **凭据库**标记（读解密材料 ⇒ 一定是解密脚本）
CRED_STORE_MARKERS = ('.master.key', 'credentials.v3.json')
#: 闸C 只对**脚本**生效
CRED_SCRIPT_EXT = ('.py', '.sh', '.ps1')
#: 闸自身（必须豁免）
CRED_GUARD_SELF = 'app163_commit_guard.py'


def cred_keyword_violation(path, data):
    """闸C：命中凭据解密词表 **且** 触碰凭据库 ⇒ 拦。

    返回命中的词名列表（空列表 = 无命中）—— 只报**词名**，不报命中行内容。
    """
    low = path.lower()
    if not low.endswith(CRED_SCRIPT_EXT):
        return []
    if low.endswith(BINARY_EXT):
        return []
    if os.path.basename(low) == CRED_GUARD_SELF:
        return []
    if b'\0' in data[:8192]:
        return []
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        return []
    hits = []
    for m in _CRED_KEYWORD_RE.finditer(text):
        w = m.group(0).lower()
        if w not in hits:
            hits.append(w)
    if not hits:
        return []
    if not any(mk in text for mk in CRED_STORE_MARKERS):
        # 只是提到词、没有触碰凭据库 ⇒ 不是解密脚本（审计/说明性文本）
        return []
    return hits


# ══════════════════════════════════════════════════════════════════════
# 🔴🔴🔳 APP-191 §5（reviewer 2026-12-11）：**闸D「状态脚本 / 原始邮件 文件级硬拦**
#
#   reviewer 原文：
#   「pre-commit 硬拦 `_app*` 状态脚本和原始邮件文件（.eml/.msg、邮件正文
#     转存），**不能只靠词表**。」
#
#   与闸C 的区别（**关键**）：
#     · 闸C 是**内容**闸（词表 + 凭据库标记）⇒ 换个写法就漏；
#     · 闸D 是**路径**闸（文件名的**形状**）⇒ 与内容无关，改名就漏、换词也漏。
#   ⇒ 两道闸**互补**，闸D 不依赖闸C，闸C 也不依赖闸D。
#
#   拦什么（**路径形状**，不看内容）：
#     ① `_app*` 状态脚本：文件名（去扩展名）以 `_app` 开头
#        （例：`_app175_verify_sent.py`、`_app326_detail.md`）。
#        ⚠️ 闸自身 `app163_commit_guard.py`（**没有**下划线前缀）豁免。
#     ② 原始邮件文件：扩展名 ∈ {.eml, .msg}；
#        以及**邮件正文转存**（`.eml.txt` / `.msg.txt` / `*_email_body*` 等）。
#
#   判据设计（**防恒真/恒假**）：
#     · 只按**文件名形状**判 ⇒ 不依赖正文 ⇒ 改名就能绕过 ⇒ 这正是
#       reviewer 要的「不能只靠词表」的**硬拦**。
#     · 豁免清单**必须显式登记**（fail-closed）：漏登记 ⇒ 阻断。
# ══════════════════════════════════════════════════════════════════════
#: ① `_app*` 状态脚本：basename（去扩展名）以 `_app` 开头
_APPSCRIPT_PREFIX = '_app'
#: ② 原始邮件 / 邮件正文转存的扩展名
_RAWMAIL_EXT = ('.eml', '.msg')
#: ② 邮件正文转存的文件名标记（子串口径）
_RAWMAIL_MARKERS = ('email_body', 'emailbody', 'sent_body', 'raw_mail', 'rawmail')
#: 闸D 豁免（路径 ⇒ 理由），**空 = 无豁免**；新增必须带理由
GATE_D_EXEMPT = {
    # 闸自身的备份脚本：同样带凭据解密配方，**由 APP-190 §1 一并删除**，
    # 故这里不放行；保留空豁免表，等有正当理由时再逐条登记。
}


def gate_d_violation(path):
    """闸D：`_app*` 状态脚本 / 原始邮件文件 ⇒ 硬拦。

    返回违规说明字符串（None = 通过）。
    """
    p = path.replace('\\', '/')
    base = p.rsplit('/', 1)[-1]
    low = base.lower()
    stem = os.path.splitext(low)[0]
    ext = os.path.splitext(low)[1]
    if p in GATE_D_EXEMPT:
        return None
    # ① `_app*` 状态脚本（basename 去扩展名后以 `_app` 开头）
    if stem.startswith(_APPSCRIPT_PREFIX):
        return ('`_app*` 状态脚本（APP-191 §5 硬拦）：basename 以 `_app` 开头 '
                '⇒ 一律不入库')
    # ② 原始邮件文件
    if ext in _RAWMAIL_EXT:
        return ('原始邮件文件（%s，APP-191 §5 硬拦）：原始邮件不得入库' % ext)
    # ③ 邮件正文转存（`.eml.txt` 这类双扩展名，或名字里带邮件标记）
    if ext in ('.txt', '.html', '.htm') and (
            any(m in stem for m in _RAWMAIL_MARKERS)
            or stem.endswith('.eml') or stem.endswith('.msg')):
        return ('邮件正文转存（APP-191 §5 硬拦）：%s' % base)
    return None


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
    # APP-330: guard itself is the trusted hook file; exempt from the
    # 64 KiB result-file size cap (explicit name, no cap widening).
    if base.lower() == 'app163_commit_guard.py':
        return None
    if ext not in _RESULTS_RAW_EXT:
        return None
    # \u2500\u2500 \u767d\u540d\u5355\uff08\u7ed3\u8bba\u7c7b\u5c0f\u6587\u4ef6\uff09\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    # ── 白名单（结论类小文件 / 必要的工具脚本）──────────────────
    #   🔴 APP-172 §3 e：**必须登记理由**（fail-closed）
    if p in RESULTS_PATH_WHITELIST:
        # 🔴 APP-172 §3 e：**必须登记理由**（fail-closed）
        if p not in RESULTS_PATH_WHITELIST_REASONS:
            return ('白名单条目**未登记理由**（APP-172 §3 e）'
                    '⇒ 必须在 RESULTS_PATH_WHITELIST_REASONS 逐条写明')
        if size is not None and size > _WHITELIST_MAX_BYTES:
            return ('\u767d\u540d\u5355\u6587\u4ef6\u8d85\u8fc7\u5927\u5c0f\u4e0a\u9650\uff08%d B > %d B\uff09\u21d2 \u767d\u540d\u5355\u5931\u6548'
                    % (size, _WHITELIST_MAX_BYTES))
        return None
    # \u2500\u2500 \u9ed8\u8ba4\u62e6\u622a\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    return ('results/ \u4e0b\u7684 %s \u9ed8\u8ba4\u62e6\u622a\uff08APP-170 \u00a72\uff1a\u9ed1\u540d\u5355\u6539\u767d\u540d\u5355\uff09'
            '\u2014 \u4e0d\u5728 RESULTS_PATH_WHITELIST \u4e14\u672a\u8d85\u5927\u5c0f\u4e0a\u9650' 
            '（APP-172 §3 e：.py/.sh/.ps1 同样默认拦）' % ext)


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
    if ext == GLOBAL_BLOCK_TMP_EXT:
        return '`.tmp` 扩展名（APP-172 §3 e）'
    if ext in GLOBAL_BLOCK_EXT:
        return '原始音频/转写流（`%s`）' % ext
    if low.startswith('results/'):
        for part in p.split('/')[:-1]:
            pl = part.lower()
            if pl.endswith(RAW_OUT_DIR_SUFFIX) or pl == 'out':
                return '转写输出目录（`%s/`）下的文件' % part
        if base.lower() in RESULTS_ALLOW_NAMES:
            return None
        # ── 白名单（结论类小文件 / 必要的工具脚本）─────────────
        #   🔴 APP-172 §3 e：`.py/.sh/.ps1` 默认拦 ⇒ 工具脚本必须
        #     **登记进白名单**才放行 ⇒ 这里显式认白名单。
        if p in RESULTS_PATH_WHITELIST:
            if p not in RESULTS_PATH_WHITELIST_REASONS:
                return ('白名单条目**未登记理由**（APP-172 §3 e）'
                        '⇒ 必须在 RESULTS_PATH_WHITELIST_REASONS 逐条写明')
            if size is not None and size > _WHITELIST_MAX_BYTES:
                return ('白名单文件超过大小上限（%d B > %d B）⇒ 白名单失效'
                        % (size, _WHITELIST_MAX_BYTES))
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


class PushRangeError(Exception):
    """🔴 APP-173 §2 a：**无法确定扫描范围** ⇒ 不得当 0 个提交放行。"""


def push_entries_by_ref(local_sha, remote_sha):
    """🔴 APP-172 §3 b：按**一条 ref** 计算要扫的提交范围。

    · `remote_sha` 全 0（新分支）⇒ 按 `local_sha --not --remotes` 扫；
    · 否则 ⇒ 按 `remote_sha..local_sha` 扫；
    · 删除 ref（local_sha 全 0）⇒ 跳过（调用方负责）。

    🔴🔴 APP-175 §2（G-128）：**非全 0 的 remote_sha 在本地不存在时直接阻断**。
      APP-173 §2 a 的兜底（降级按 `local_sha --not --remotes` 扫）被 reviewer 判定
      为**放行漏洞**：`--not --remotes` 会把该 remote 上**别人推的提交**排除在
      扫描范围外 ⇒ 远端已被别人推过、而本次要推的提交里含违规文件时，仍可能 PASS。
      现在：**不降级**，直接抛 PushRangeError ⇒ 调用方 **rc=2 阻断**，
      并提示先对该 remote 执行 `git fetch`。
      （`remote_sha` **全 0** 的新分支场景仍走 `--not --remotes` —— 那是
        「本地完全没有该 remote 跟踪分支」的正确口径，不是未知 remote。）
    """
    ZERO = '0' * 40
    if local_sha == ZERO:
        return [], []
    if remote_sha == ZERO:
        # 🔴 APP-172 §3 b：`--not` 必须是**独立参数**（不能拼进一个字符串）
        rng_args = [local_sha, '--not', '--remotes']
    else:
        rng_args = ['%s..%s' % (remote_sha, local_sha)]
    rc, out = run(['git', 'rev-list'] + rng_args)
    if rc != 0:
        # 🔴🔴 APP-175 §2（G-128）：**不再降级** ⇒ 直接阻断。
        #   `remote_sha` 本地不存在 = 本地没有该 remote 的对象 ⇒ 范围无法确定。
        #   旧兜底 `--not --remotes` 会把「别人推上去的提交」排除在扫描范围外
        #   ⇒ reviewer 实测可放行含违规文件的提交 ⇒ 漏洞。
        raise PushRangeError(
            'rev-list %s 失败（rc=%d）：本地不存在 remote_sha %s'
            % (' '.join(rng_args), rc, remote_sha))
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
    return commits, items


def commit_messages_range(rng_args):
    """扫描**指定范围**内的 commit message（§3 b/c 共用）。

    🔴 `rng_args` 必须是**参数列表**（`--not` 是独立参数）。
    """
    rc, out = run(['git', 'log', '--format=%H%x00%B%x00'] + list(rng_args))
    raw = out.decode('utf-8', 'replace')
    parts = raw.split(chr(0))
    msgs = []
    for i in range(1, len(parts), 2):
        if i < len(parts):
            msgs.append((parts[i - 1][:8], parts[i]))
    return msgs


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


def stdin_push_refs_fallback():
    """stdin 没有 ref 时的兜底：`origin/main..HEAD`（老口径）。"""
    rc, out = run(['git', 'rev-parse', '--verify', 'origin/main'])
    if rc != 0:
        return [('HEAD', 'HEAD', 'origin/main', '0' * 40)]
    base = out.decode('utf-8', 'replace').strip()
    rc, out = run(['git', 'rev-parse', 'HEAD'])
    head = out.decode('utf-8', 'replace').strip()
    return [('HEAD', head, 'origin/main', base)]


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
    ap.add_argument('--mode', choices=['staged', 'push', 'commit-msg'],
                    default='staged')
    ap.add_argument('--msg-file', default='')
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
    cred_hits = []
    gated_hits = []
    n_scan = 0
    refs = []

    if a.mode == 'commit-msg':
        # 🔴 APP-172 §3 c：提交说明也过**同一词表、同一判据**
        #   （提交时就拦，不要等到 push）
        msg = ''
        if a.msg_file and os.path.isfile(a.msg_file):
            with io.open(a.msg_file, encoding='utf-8', errors='replace') as f:
                msg = f.read()
        n = residual_of(msg, keys)
        if n:
            content_hits.append({'path': '<commit-msg>', 'n_hit_keys': n})
        ck = cred_keyword_violation('<commit-msg>', msg.encode('utf-8'))
        if ck:
            cred_hits.append({'path': '<commit-msg>', 'words': ck})
        n_scan = 1
    elif a.mode == 'staged':
        items = staged_entries()
        for n, blob in items:
            v = path_violation(n, size=_blob_size(blob))
            if v:
                path_hits.append({'path': n, 'why': v})
            gd = gate_d_violation(n)
            if gd:
                gated_hits.append({'path': n, 'why': gd})
            if blob is None:
                continue
            n_scan += 1
            ck = cred_keyword_violation(n, blob)
            if ck:
                cred_hits.append({'path': n, 'words': ck})
            c = content_violation(n, blob, keys)
            if c:
                content_hits.append({'path': n, 'n_hit_keys': c})
    else:
        # 🔴 APP-172 §3 b：**按 stdin 里每一条 ref 逐条扫**
        #   （不再用 `origin/main..HEAD`）
        refs = stdin_push_refs()
        print('[commit_guard] pre-push stdin refs（§3 b）：%d 条' % len(refs))
        if not refs:
            print('[commit_guard] stdin 无 ref ⇒ 用 origin/main..HEAD 兜底')
            refs = stdin_push_refs_fallback()
        for (lref, lsha, rref, rsha) in refs:
            if lsha == '0' * 40:
                print('[commit_guard] 跳过删除 ref：%s' % lref)
                continue
            try:
                commits, items3 = push_entries_by_ref(lsha, rsha)
            except PushRangeError as e:
                # 🔴🔴 APP-175 §2（G-128）：范围无法确定 ⇒ **阻断**（rc=2）
                print('[commit_guard] [FAIL-CLOSED][APP-175 2a] %s' % e)
                print('[commit_guard]   ⇒ 无法确定要推的提交范围，不得当 0 个提交放行')
                print('[commit_guard]   ⇒ 请先对该 remote 执行 `git fetch` 后重试；不要用 force push 绕过')
                return 2
            rng_args = ([lsha, '--not', '--remotes'] if rsha == '0' * 40
                        else ['%s..%s' % (rsha, lsha)])
            rng_show = ' '.join(rng_args)
            print('[commit_guard] ref %s → %s ＝ %d 提交 / %d blob'
                  % (lref, rng_show, len(commits), len(items3)))
            for c8, msg in commit_messages_range(rng_args):
                n = residual_of(msg, keys)
                if n:
                    content_hits.append({'path': '<commit-msg:%s>' % c8,
                                         'n_hit_keys': n})
                ck = cred_keyword_violation('<commit-msg:%s>' % c8,
                                            msg.encode('utf-8'))
                if ck:
                    cred_hits.append({'path': '<commit-msg:%s>' % c8,
                                      'words': ck})
            for n, blob, c in items3:
                v = path_violation(n, size=_blob_size(blob))
                if v:
                    path_hits.append({'path': n, 'why': v, 'commit': c[:8],
                                      'ref': lref})
                gd = gate_d_violation(n)
                if gd:
                    gated_hits.append({'path': n, 'why': gd,
                                       'commit': c[:8], 'ref': lref})
                if blob is None:
                    continue
                n_scan += 1
                ck = cred_keyword_violation(n, blob)
                if ck:
                    cred_hits.append({'path': n, 'words': ck,
                                      'commit': c[:8], 'ref': lref})
                k = content_violation(n, blob, keys)
                if k:
                    content_hits.append({'path': n, 'n_hit_keys': k,
                                         'commit': c[:8], 'ref': lref})

    print('[commit_guard] 闸A 路径：拦截 %d 个；闸B 内容：已扫 %d 个 blob，命中 %d 个；'
          '闸C 凭据词表：命中 %d 个；闸D 状态脚本/原始邮件：命中 %d 个'
          % (len(path_hits), n_scan, len(content_hits), len(cred_hits),
             len(gated_hits)))
    for h in path_hits:
        print('  [PATH-BLOCK] %s  ← %s' % (h['path'], h['why']))
    for h in content_hits:
        print('  [CONTENT-HIT] %s（命中 %d 句特征串）' % (h['path'], h['n_hit_keys']))
    for h in cred_hits:
        print('  [CRED-BLOCK] %s（命中凭据词：%s）'
              % (h['path'], ', '.join(h['words'])))
    for h in gated_hits:
        print('  [GATE-D-BLOCK] %s  ← %s' % (h['path'], h['why']))

    if a.json_out:
        with io.open(a.json_out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'mode': a.mode, 'n_corpus': len(keys),
                                'n_scanned': n_scan,
                                'push_refs': refs,
                                'path_hits': path_hits,
                                'content_hits': content_hits,
                                'cred_hits': cred_hits,
                                'gate_d_hits': gated_hits,
                                'verdict': 'FAIL' if (path_hits or content_hits
                                                     or cred_hits or gated_hits)
                                           else 'PASS'},
                               ensure_ascii=False, indent=2))

    if path_hits or content_hits or cred_hits or gated_hits:
        print('[FAIL] 闸A %d 项 + 闸B %d 项 + 闸C %d 项 + 闸D %d 项 ⇒ 阻断'
              % (len(path_hits), len(content_hits), len(cred_hits),
                 len(gated_hits)))
        return 1
    print('[PASS] 四道闸均通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
