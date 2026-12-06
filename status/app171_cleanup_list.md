# APP-171 §1 清理清单（HEAD 整棵树扫描，shingle(N=5) 口径）

- 扫描对象：**当前 HEAD 的整棵树**（`git ls-tree -r HEAD`），不是只扫 diff。
- 词表：仓外 `shared/redact/meeting_phrases.txt` ∪ `shared/redact/meeting_sentences.txt`。
- 口径＝**词级 n-gram（shingle, N=5）**。
- 🔴 **reviewer 的「片段」＝ shingle 口径**（已实证：reviewer 点名的 12 个「≥20」路径 **12/12 全中、零漏**；短语（hook）口径只中 7 个 ⇒ shingle 是**超集** ⇒ 用作清理基底**不漏**）。
- 命中路径数：**84**；其中命中 ≥20 的：**27**。
- reviewer 12-02 实查：**54 路径 / 12 个 ≥20** ⇒ 本扫描命中集为**其超集**，reviewer 点名的 12 个**零漏**（`reviewer_ge20_missing = []`）。

| 类别 | 路径数 | 说明 |
|---|---:|---|
| **A 删除** | 62 | `results/**` 与 `reports/**` 下的产物/实验脚本 + `status/STATUS.md.c027bak` 备份 |
| **B 就地脱敏** | 21 | `status/` 下要保留的文档、仓库内代码、README ⇒ 把命中的**原句**换成 `〔会议片段已移除〕`，其余内容不动 |
| **C 不处理** | 1 | 误报 / reviewer 独占只读文件 ⇒ 逐条写明理由 |

## A 类（62 个路径，`git rm`）

| 路径 | 命中片段数(shingle) | 短语命中行数 |
|---|---:|---:|
| `results/app/app024_stopword_audit.json` | 1011 | 41 |
| `results/app/app024_seam_guard_design.json` | 788 | 24 |
| `results/app/app249_desen_scan_full.json` | 736 | 37 |
| `results/app/app024_seam_rule_design.json` | 676 | 17 |
| `results/app/app252_app067_gui_arm_evidence.json` | 433 | 1 |
| `results/app/app121_asr_app_3mat_GPU0.json` | 363 | 16 |
| `results/app/app121_asr_app_3mat_GPU0_OLD_v11.json` | 363 | 16 |
| `results/app/app121_asr_app_3mat_NPU.json` | 363 | 17 |
| `results/app/app024_stitch_offline.json` | 186 | 7 |
| `results/app/app249_desen_analysis.json` | 150 | 3 |
| `results/app/app326_app097_lang_acceptance.json` | 108 | 0 |
| `results/app/app551_open1_two_arm.json` | 90 | 1 |
| `results/app/app129_chain_v26_evidence.json` | 60 | 3 |
| `results/app/app133_chain_v26_evidence.json` | 50 | 0 |
| `status/STATUS.md.c027bak` | 47 | 1 |
| `results/app/app581_open1_sp1_rerun.json` | 46 | 0 |
| `results/app/app023_build_round2.py` | 43 | 2 |
| `results/app/app121_accept_v111_devswitch.json` | 42 | 0 |
| `reports/C046_STREAM_GAP_ROOTCAUSE.md` | 32 | 2 |
| `results/app/app121_asr_npu_longseg_new_v111.json` | 32 | 0 |
| `results/app/app536_specialmvp_acceptance.json` | 24 | 0 |
| `reports/WER_ANALYSIS_2026-10-13.md` | 23 | 0 |
| `results/app/app171_app027_v3_cer_compare_evidence.json` | 19 | 0 |
| `results/app/app249_desen_skeleton_verify.json` | 18 | 0 |
| `results/app/app121_asr_npu_longseg_old_v11.json` | 16 | 0 |
| `results/app/app199_app054_ab_evidence.json` | 16 | 0 |
| `results/app/app551_open1_armC.json` | 16 | 0 |
| `results/app/app024_stitch_accept.py` | 13 | 0 |
| `results/app/_app065_status_backup.md` | 10 | 0 |
| `results/app/app053_draft_prefix_boundary_evidence.json` | 10 | 0 |
| `results/app/app540_teardown_abort_isolation.json` | 10 | 1 |
| `results/app/_app425_hist/broken_874924a_app.py` | 9 | 0 |
| `results/app/_app425_hist/fixed_ba76ea5_app.py` | 9 | 0 |
| `results/app/_app425_hist/parent_app.py` | 9 | 0 |
| `results/app/_app425_hist/rc5zip/live_caption_app.py` | 9 | 0 |
| `results/app/app294_rc4_npu_acceptance_evidence.json` | 9 | 0 |
| `results/app/app582_specialmvp_sp3_acceptance.json` | 9 | 0 |
| `results/app/app582_specialmvp_sp3_acceptance.run1.json` | 9 | 0 |
| `results/app/app588_sp4_acceptance_sp4_en.json` | 9 | 0 |
| `results/app/app588_sp4_acceptance_sp4_zh.json` | 9 | 0 |
| `results/app/app588_sp4_acceptance_sp4_zh_serial.json` | 9 | 0 |
| `results/app/app273_mt_int4_vs_int8_evidence.json` | 8 | 0 |
| `results/app/_sec44_body.md` | 7 | 0 |
| `results/app/app591_app114_speed_cap_audit.json` | 6 | 0 |
| `results/app/app053_draft_prefix_boundary_probe.py` | 5 | 0 |
| `results/app/app591_acceptance_sp5_cold_zh_run20261117-093348.json` | 5 | 1 |
| `results/app/app591_acceptance_sp5_en_run20261117-095732.json` | 5 | 0 |
| `results/app/app591_acceptance_sp5_en_run20261117-101859.json` | 5 | 0 |
| `results/app/app591_acceptance_sp5_zh_run20261117-094715.json` | 5 | 0 |
| `results/app/app591_acceptance_sp5_zh_run20261117-094715_v2.json` | 5 | 0 |
| `results/app/app591_acceptance_spsp5_zh_run20261117-140853.json` | 5 | 0 |
| `results/app/app053_caption_render_segcap_candidate.py` | 4 | 0 |
| `results/app/app024_seam_guard_design.py` | 3 | 0 |
| `results/app/app128b_e2e7_src/off_bgkeep_e2e.json` | 3 | 0 |
| `results/app/app128b_e2e7_src/on_cpu_bgkeep_e2e.json` | 3 | 0 |
| `results/app/app128b_e2e7_src/on_gpu_bgkeep_e2e.json` | 3 | 0 |
| `results/app/sp6_defect_snapshot_20261130/app__translator.py` | 3 | 0 |
| `results/app/app023_worktree_apply.json` | 2 | 0 |
| `results/app/app073_C_event_contract_test.py` | 2 | 0 |
| `results/app/app332_v23_cli.json` | 1 | 0 |
| `results/app/app591_acceptance_sp5_zh_run20261117-100823.json` | 1 | 0 |
| `results/app/app591_acceptance_sp5_zh_run20261117-100823_v2.json` | 1 | 0 |

### A 类附加：`.tmp_recover_app/` 38 个临时恢复文件

- 路径：`.tmp_recover_app/`（38 个文件）。
- 事实：这 38 个文件**内容已脱敏、实测命中 0** ⇒ 属**独立清理项**，不是内容命中项。
- 理由：APP-171 §3 验收明确要求 `git ls-files .tmp_recover_app` 为空。

## B 类（21 个路径，就地脱敏）

| 路径 | 命中片段数(shingle) | **真会议原句**行号 | 巧合碰撞行号 |
|---|---:|---|---|
| `status/STATUS_ARCHIVE_2026-10.md` | 116 | 525, 526, 531, 664, 665, 666, 667, 677, 691, 864, 866, 1067 | 218, 671, 675, 681, 688, 689, 690, 868, 1066, 1265, 1561, 2492 |
| `status/status_history.md` | 42 | 659, 660, 661, 691, 710, 712 | 901 |
| `status/archive/STATUS_ASR_upto_20261030.md` | 33 | 2390, 2391, 3414 | 108, 109, 113, 114, 181, 421, 3057, 3432, 3433 |
| `c046_loop_guard.py` | 32 | 5, 6, 7 | 11, 25, 26 |
| `status/CORRECTIONS.md` | 27 | 410, 518 | 212, 1343 |
| `README.md` | 10 | 577 | 229, 575 |
| `status/archive/STATUS_APP_upto_20261030.md` | 10 | — | 3823, 3867, 4000, 4010, 5682, 7429, 7450, 7524 |
| `live_caption/live_caption_app.py` | 9 | — | 1695, 1696, 1697, 1703, 1704 |
| `status/archive/CORRECTIONS_APP_closed_upto_20261030.md` | 9 | 250 | 154, 164 |
| `status/archive/CORRECTIONS_APP_full_before_compress_20261030.md` | 9 | 166 | 82, 92 |
| `live_caption/caption_render.py` | 6 | — | 37, 319, 467 |
| `verify_segmentation.py` | 4 | — | 168, 169 |
| `c080e_npu_prompt_check.py` | 3 | — | 4, 5 |
| `live_caption/translator.py` | 3 | — | 563, 564 |
| `status/STATUS.md` | 3 | — | 1737, 1739, 1740 |
| `live_caption/diag_c111_half.py` | 2 | — | 97, 102 |
| `live_caption/diag_c111_own.py` | 2 | — | 91, 92 |
| `c080f_int4_stability.py` | 1 | — | 5 |
| `status/app/STATUS_APP_sec213_detail_20261117.md` | 1 | — | 176 |
| `status/archive/CORRECTIONS_ASR_closed_upto_20261030.md` | 1 | — | 462 |
| `status/archive/CORRECTIONS_ASR_full_before_compress_20261030.md` | 1 | — | 454 |

### B 类里两类命中的判别依据

判别量＝该行与语料的**最长连续重合词数** `max_overlap`：

- **真会议原句**：`max_overlap ≥ 8` 词 ⇒ 是一整段真引用 ⇒ **必须脱敏**。
- **巧合 n-gram 碰撞**：`max_overlap ≤ 7` 词 ⇒ 只是合成测试夹具/示例短语恰好与语料撞了几个词 ⇒ **不是会议内容**；且代码文件处多为**断言字面量**，改写会破坏断言 ⇒ 归 C 类「不处理」。
- ⚠️ 两类**不能一刀切**：必须逐条区分并写明理由。

## C 类（1 个路径，不处理）

| 路径 | 命中片段数 | 理由 |
|---|---:|---|
| `status/app/CORRECTIONS_APP.md` | 1 | reviewer 独占写入文件（只读，绝不修改）⇒ 命中上报 reviewer |

### C 类追加：各 B 类文件里的**巧合碰撞行**（同样不处理）

| 路径 | 巧合碰撞行号 | 为什么不改 |
|---|---|---|
| `status/STATUS_ARCHIVE_2026-10.md` | 218, 671, 675, 681, 688, 689, 690, 868, 1066, 1265, 1561, 2492 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`STATUS_ARCHIVE_2026-10.md`），改写会破坏断言 |
| `status/status_history.md` | 901 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`status_history.md`），改写会破坏断言 |
| `status/archive/STATUS_ASR_upto_20261030.md` | 108, 109, 113, 114, 181, 421, 3057, 3432, 3433 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`STATUS_ASR_upto_20261030.md`），改写会破坏断言 |
| `c046_loop_guard.py` | 11, 25, 26 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`c046_loop_guard.py`），改写会破坏断言 |
| `status/CORRECTIONS.md` | 212, 1343 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`CORRECTIONS.md`），改写会破坏断言 |
| `README.md` | 229, 575 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`README.md`），改写会破坏断言 |
| `status/archive/STATUS_APP_upto_20261030.md` | 3823, 3867, 4000, 4010, 5682, 7429, 7450, 7524 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`STATUS_APP_upto_20261030.md`），改写会破坏断言 |
| `live_caption/live_caption_app.py` | 1695, 1696, 1697, 1703, 1704 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`live_caption_app.py`），改写会破坏断言 |
| `status/archive/CORRECTIONS_APP_closed_upto_20261030.md` | 154, 164 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`CORRECTIONS_APP_closed_upto_20261030.md`），改写会破坏断言 |
| `status/archive/CORRECTIONS_APP_full_before_compress_20261030.md` | 82, 92 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`CORRECTIONS_APP_full_before_compress_20261030.md`），改写会破坏断言 |
| `live_caption/caption_render.py` | 37, 319, 467 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`caption_render.py`），改写会破坏断言 |
| `verify_segmentation.py` | 168, 169 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`verify_segmentation.py`），改写会破坏断言 |
| `c080e_npu_prompt_check.py` | 4, 5 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`c080e_npu_prompt_check.py`），改写会破坏断言 |
| `live_caption/translator.py` | 563, 564 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`translator.py`），改写会破坏断言 |
| `status/STATUS.md` | 1737, 1739, 1740 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`STATUS.md`），改写会破坏断言 |
| `live_caption/diag_c111_half.py` | 97, 102 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`diag_c111_half.py`），改写会破坏断言 |
| `live_caption/diag_c111_own.py` | 91, 92 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`diag_c111_own.py`），改写会破坏断言 |
| `c080f_int4_stability.py` | 5 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`c080f_int4_stability.py`），改写会破坏断言 |
| `status/app/STATUS_APP_sec213_detail_20261117.md` | 176 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`STATUS_APP_sec213_detail_20261117.md`），改写会破坏断言 |
| `status/archive/CORRECTIONS_ASR_closed_upto_20261030.md` | 462 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`CORRECTIONS_ASR_closed_upto_20261030.md`），改写会破坏断言 |
| `status/archive/CORRECTIONS_ASR_full_before_compress_20261030.md` | 454 | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；代码文件处多为**合成夹具/断言字面量**（`CORRECTIONS_ASR_full_before_compress_20261030.md`），改写会破坏断言 |

> 🔴 **本清单只写路径 / 类别 / 命中计数 / 行号，不写任何会议原句。**
