# §265 全文 · 用户决定：后续所有新包统一 Hy-MT3；sp6 退役并出 sp7（2026-11-30 16:21）

## §265.1 用户两条决定（原文）

1. 「**所有包指的是后续的所有包，历史已经打包的不用管它**」⇒ 范围口径：**只约束后续新出的包**；已打包的历史包（完整版 v2.6、MiniMVP v1.1.1 及更早、SpecialMVP sp1/sp5 等）**不改、不重打、不标注**。
2. 「**sp6删除，重新打包**」⇒ 覆盖本轮早先「不通知不打包」的默认；sp6 目录与 sp6 zip 退役，重新打一个正确的新版本包。

🔴 长期口径（后续所有轮次必须遵守）：**新出的客户包一律只用 Hy-MT3（`mt3-int8sym-cw-q`）**；**MT2 不再作为交付模型、不再为 MT2 调试/测速/重跑基准**。dev 树保留 `LIVECAP_MT_VARIANT=mt2` 切回开关但**冻结为废弃**（APP-135 由 reviewer 要求保留，不在本轮越权删除）。

## §265.2 为什么 sp6 是坏包（上一轮出包引入，已如实登记）

sp6 把 dev 的 **MT3 版 `app/translator.py`**（99,732 B）同步进包，却保留了 `models/mt/mt2-int8sym-cw-q`。`translator.py` 里 `_MT_VARIANT` 默认 `mt3`、`_MT_DIR='mt3-int8sym-cw-q'` ⇒ `DEFAULT_MODEL` 指向包内**不存在**的目录、`mt_available('auto')=False`、GUI 的 MT 项不可用。这是 APP-151 缺陷的**镜像**（当时是代码旧认 mt2、包里给 mt3）。

上一轮 17/17 静态验收只查 MANIFEST 哈希、AST 常量与 zip 一致性，**没有「代码期望的 MT 变体 ↔ 包内实际模型目录」这道交叉判据** ⇒ 漏检。本轮已补进 `specialmvp_sp7_verify.py`，并用 sp6 作真实有缺陷旧产物反证：同一闸门在 sp6 上 **8 项 FAIL**（`bin_sha_is_mt3、bin_sha_not_old、chosen_dir_exists、manifest_12_files_sha_match、manifest_mt_key_matches、manifest_n_models_is_7、mt_subdirs_exactly_one、no_old_variant_dir`）。

## §265.3 SpecialMVP v1.0-sp7 的改动边界

- 基线：`sp6` **只读**复制成全新目录 `Confucius4_LiveCaption_SpecialMVP_v1.0-sp7/`（41,376 文件 / 14,232,310,246 B），不覆盖、不原地改任何旧包。
- 模型：`models/mt/` 下 **`mt2-int8sym-cw-q` → `mt3-int8sym-cw-q`**（12 文件 / 1,812,128,076 B，拷自 `hy_bench/ov/mt3-int8sym-cw-q`）。INT4 档只有 MT2 产物（仓库无 MT3 INT4）⇒ 随 MT2 停用一并移除；MANIFEST `n_models` 8→7。
- 🔴 MT3 与 MT2 的 IR bin **字节数完全相同（1,792,991,738 B）**，xml/tokenizer 逐字节相同 ⇒ **只能按 SHA256 区分**：MT3 `ce1911275929d30612cddbde27f707aac8498f58df9f1c47dcf38d2ca5db1285` / MT2 `a9956484ceba…`。按目录名/大小判为空判据，本轮不采用。
- 元数据与文档：`app/MANIFEST.json`（MT 键改名、12 文件 SHA/体积逐条重算、`pkg_models_root` 重定位）、`release.json`（version 1.0-sp7、`sp7_changes` 7 条、`source_repo_head`）、README_zh/en/perftest、THIRD_PARTY、package_profile 全部按包内实际文件改成 Hy-MT3。
- **未改**：`app/*.py` 与 `ext/*` 与 dev / EXT v0.4.25 保持同源（不制造 dev⇄包不一致）；出厂设备 `ASR=GPU.0 / MT=NPU / TTS=CUDA`、CUDA PyTorch TTS 后端、模型资产中的 ASR/TTS 部分全部不变。

## §265.4 sp6 退役（用户明确授权，可逆）

- 方式（**两种，均可逆，未做物理删除**）：① sp6 zip 用 Win32 `SHFileOperationW` + `FOF_ALLOWUNDO` **移入 Windows 回收站**，已验证 `$I` 记录；② sp6 目录因同一 API 对 41,376 文件 **8 分钟无任何进展**（进程 CPU 持续但无 `$I`/`$R` 产出）⇒ 按纪律中止卡住的操作，改用**同分区 rename 隔离**到 `_RETIRED_sp6_bad_20261130/`（瞬时、41,376 文件 / 14,232,303,114 B 完整，改回名字即恢复）。
- 两项：`sp6 zip［recycle_bin］（14,244,768,228 B）；sp6 dir［isolating_rename］（14,232,303,114 B）`（原路径均已消失；zip 在回收站、目录在隔离区）。
- 轻量快照：`results/app/sp6_defect_snapshot_20261130/`（6 个关键文件 + 12 个 MT 文件清单 + 指纹，4625 B 证据），保留坏包反证材料；sp6 全文可从 **sp7 目录 + `hy_bench/ov/mt2-int8sym-cw-q` + sp5 基线 + `specialmvp_sp6_build.py`** 完整重建。

## §265.5 验收与交付物

| 项 | 结果 |
|---|---|
| 独立验收 | **33/33 PASS**（`results/app/specialmvp_sp7_verify.json`） |
| 反证组 | sp6 被识破（8 项 FAIL）／错期望 SHA 被拒／内存篡改 MANIFEST SHA 被拒 |
| 出包闸门 `--check-only` | PASS：证据属于 sp7、`release.json.version=1.0-sp7`、内容绑定 173 文件、模型绑定 7 模型 / 96 文件逐条重算一致 |
| zip 两遍体积 | 14,244,775,360 B（收敛） |
| zip | `shared/specialmvp/Confucius4_LiveCaption_SpecialMVP_v1.0-sp7.zip`：**14,244,775,360 B / 41,376 条目** |
| zip SHA256 | `0994db34a0175661effee62d48e97299309b4314dd5f4a645d78a3a3985e7ff4` |
| 独立验包 | **25/25 PASS**（`results/app/specialmvp_sp7_zip_verify.json`） |

## §265.6 纪律与留项

- `last_ack` 保持 **APP-160**（本轮无新 reviewer 纠偏编号）；STATUS 只追加 §265，旧章节正文逐字未变（还原式反推 + 限额断言）。
- 未取 `MACHINE_LOCK`、未跑设备推理/计时/整链冒烟、未签 `ACCEPTED.json`；`NO_RUNTIME_SMOKE` 与 `ACCEPTED_NOT_SIGNED` 已随验收证据带入 zip 报告。
- 未调 MiniMax、未 force push、未改 `CORRECTIONS_APP.md`（只读）、未动历史已打包的包。
- 本轮按用户明确授权重打 zip；**后续新包仍默认「不通知不打包」**，只是模型口径改为一律 MT3。
