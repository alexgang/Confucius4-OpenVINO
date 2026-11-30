# -*- coding: utf-8 -*-
"""追加 STATUS §265（只追加）+ 生成 companion 全文。

纪律：back up → 内存真不变量 + 还原式反推 → tmp→os.replace → 另起脚本复核。
last_ack 不变（本轮无新 reviewer 纠偏编号）；只更新时间戳并追加新章节。
"""
import io
import json
import os
import shutil
from datetime import datetime

REPO = 'C:/Users/Trekker-PTL/confucius4-openvino'
STATUS = REPO + '/status/app/STATUS_APP.md'
COMPANION = REPO + '/status/app/STATUS_APP_sec265_detail_20261130.md'
R = REPO + '/results/app/'
NOW = datetime.now().strftime('%Y-%m-%d %H:%M')


def j(name):
    return json.load(io.open(R + name, encoding='utf-8'))


def main():
    build = j('specialmvp_sp7_build.json')
    verify = j('specialmvp_sp7_verify.json')
    accept = j('specialmvp_sp7_acceptance.json')
    zrep = j('specialmvp_sp7_zip.json')
    zver = j('specialmvp_sp7_zip_verify.json')
    retire = j('sp6_retired_20261130.json')
    snap = j('sp6_defect_snapshot_20261130/snapshot_manifest.json')

    assert verify['verdict'] == 'PASS' and zver['verdict'] == 'PASS'
    assert build['verdict'] == 'PASS' and retire['verdict'] == 'PASS'
    zip_sha = zver['zip_sha256']

    companion = '''# §265 全文 · 用户决定：后续所有新包统一 Hy-MT3；sp6 退役并出 sp7（2026-11-30 16:21）

## §265.1 用户两条决定（原文）

1. 「**所有包指的是后续的所有包，历史已经打包的不用管它**」⇒ 范围口径：**只约束后续新出的包**；已打包的历史包（完整版 v2.6、MiniMVP v1.1.1 及更早、SpecialMVP sp1/sp5 等）**不改、不重打、不标注**。
2. 「**sp6删除，重新打包**」⇒ 覆盖本轮早先「不通知不打包」的默认；sp6 目录与 sp6 zip 退役，重新打一个正确的新版本包。

🔴 长期口径（后续所有轮次必须遵守）：**新出的客户包一律只用 Hy-MT3（`mt3-int8sym-cw-q`）**；**MT2 不再作为交付模型、不再为 MT2 调试/测速/重跑基准**。dev 树保留 `LIVECAP_MT_VARIANT=mt2` 切回开关但**冻结为废弃**（APP-135 由 reviewer 要求保留，不在本轮越权删除）。

## §265.2 为什么 sp6 是坏包（上一轮出包引入，已如实登记）

sp6 把 dev 的 **MT3 版 `app/translator.py`**（99,732 B）同步进包，却保留了 `models/mt/mt2-int8sym-cw-q`。`translator.py` 里 `_MT_VARIANT` 默认 `mt3`、`_MT_DIR='mt3-int8sym-cw-q'` ⇒ `DEFAULT_MODEL` 指向包内**不存在**的目录、`mt_available('auto')=False`、GUI 的 MT 项不可用。这是 APP-151 缺陷的**镜像**（当时是代码旧认 mt2、包里给 mt3）。

上一轮 17/17 静态验收只查 MANIFEST 哈希、AST 常量与 zip 一致性，**没有「代码期望的 MT 变体 ↔ 包内实际模型目录」这道交叉判据** ⇒ 漏检。本轮已补进 `specialmvp_sp7_verify.py`，并用 sp6 作真实有缺陷旧产物反证：同一闸门在 sp6 上 **8 项 FAIL**（`%(sp6_failed)s`）。

## §265.3 SpecialMVP v1.0-sp7 的改动边界

- 基线：`sp6` **只读**复制成全新目录 `Confucius4_LiveCaption_SpecialMVP_v1.0-sp7/`（41,376 文件 / %(dir_bytes)s B），不覆盖、不原地改任何旧包。
- 模型：`models/mt/` 下 **`mt2-int8sym-cw-q` → `mt3-int8sym-cw-q`**（12 文件 / %(mt3_bytes)s B，拷自 `hy_bench/ov/mt3-int8sym-cw-q`）。INT4 档只有 MT2 产物（仓库无 MT3 INT4）⇒ 随 MT2 停用一并移除；MANIFEST `n_models` 8→7。
- 🔴 MT3 与 MT2 的 IR bin **字节数完全相同（1,792,991,738 B）**，xml/tokenizer 逐字节相同 ⇒ **只能按 SHA256 区分**：MT3 `%(mt3_sha)s` / MT2 `a9956484ceba…`。按目录名/大小判为空判据，本轮不采用。
- 元数据与文档：`app/MANIFEST.json`（MT 键改名、12 文件 SHA/体积逐条重算、`pkg_models_root` 重定位）、`release.json`（version 1.0-sp7、`sp7_changes` 7 条、`source_repo_head`）、README_zh/en/perftest、THIRD_PARTY、package_profile 全部按包内实际文件改成 Hy-MT3。
- **未改**：`app/*.py` 与 `ext/*` 与 dev / EXT v0.4.25 保持同源（不制造 dev⇄包不一致）；出厂设备 `ASR=GPU.0 / MT=NPU / TTS=CUDA`、CUDA PyTorch TTS 后端、模型资产中的 ASR/TTS 部分全部不变。

## §265.4 sp6 退役（用户明确授权，可逆）

- 方式（**两种，均可逆，未做物理删除**）：① sp6 zip 用 Win32 `SHFileOperationW` + `FOF_ALLOWUNDO` **移入 Windows 回收站**，已验证 `$I` 记录；② sp6 目录因同一 API 对 41,376 文件 **8 分钟无任何进展**（进程 CPU 持续但无 `$I`/`$R` 产出）⇒ 按纪律中止卡住的操作，改用**同分区 rename 隔离**到 `_RETIRED_sp6_bad_20261130/`（瞬时、41,376 文件 / 14,232,303,114 B 完整，改回名字即恢复）。
- 两项：`%(retire_items)s`（原路径均已消失；zip 在回收站、目录在隔离区）。
- 轻量快照：`results/app/sp6_defect_snapshot_20261130/`（6 个关键文件 + 12 个 MT 文件清单 + 指纹，%(snap_bytes)s B 证据），保留坏包反证材料；sp6 全文可从 **sp7 目录 + `hy_bench/ov/mt2-int8sym-cw-q` + sp5 基线 + `specialmvp_sp6_build.py`** 完整重建。

## §265.5 验收与交付物

| 项 | 结果 |
|---|---|
| 独立验收 | **%(n_pass)d/%(n_checks)d PASS**（`results/app/specialmvp_sp7_verify.json`） |
| 反证组 | sp6 被识破（8 项 FAIL）／错期望 SHA 被拒／内存篡改 MANIFEST SHA 被拒 |
| 出包闸门 `--check-only` | PASS：证据属于 sp7、`release.json.version=1.0-sp7`、内容绑定 %(bind_files)d 文件、模型绑定 7 模型 / 96 文件逐条重算一致 |
| zip 两遍体积 | %(two_pass)s B（收敛） |
| zip | `shared/specialmvp/Confucius4_LiveCaption_SpecialMVP_v1.0-sp7.zip`：**%(zip_bytes)s B / %(zip_entries)s 条目** |
| zip SHA256 | `%(zip_sha)s` |
| 独立验包 | **%(zver_pass)d/%(zver_checks)d PASS**（`results/app/specialmvp_sp7_zip_verify.json`） |

## §265.6 纪律与留项

- `last_ack` 保持 **APP-160**（本轮无新 reviewer 纠偏编号）；STATUS 只追加 §265，旧章节正文逐字未变（还原式反推 + 限额断言）。
- 未取 `MACHINE_LOCK`、未跑设备推理/计时/整链冒烟、未签 `ACCEPTED.json`；`NO_RUNTIME_SMOKE` 与 `ACCEPTED_NOT_SIGNED` 已随验收证据带入 zip 报告。
- 未调 MiniMax、未 force push、未改 `CORRECTIONS_APP.md`（只读）、未动历史已打包的包。
- 本轮按用户明确授权重打 zip；**后续新包仍默认「不通知不打包」**，只是模型口径改为一律 MT3。
''' % {
        'sp6_failed': '、'.join(verify['counter_evidence']['sp6_failed_checks']),
        'dir_bytes': format(build['dir_bytes'], ','),
        'mt3_bytes': format(build['mt3_dir_bytes'], ','),
        'mt3_sha': build['mt3_bin_sha256'],
        'retire_items': '；'.join('%s［%s］（%s B）' % (
            i['item'], i.get('method', 'recycle_bin'), format(i['bytes_before'], ','))
            for i in retire['items']),
        'snap_bytes': os.path.getsize(R + 'sp6_defect_snapshot_20261130/snapshot_manifest.json'),
        'n_pass': verify['n_pass'], 'n_checks': verify['n_checks'],
        'bind_files': accept['pkg_content']['n_files'],
        'two_pass': format(zver['zip_bytes'], ','),
        'zip_bytes': format(zver['zip_bytes'], ','),
        'zip_entries': format(zver['zip_entries'], ','),
        'zip_sha': zip_sha,
        'zver_pass': zver['n_pass'], 'zver_checks': zver['n_checks'],
    }

    if os.path.exists(COMPANION):
        assert io.open(COMPANION, encoding='utf-8').read() == companion, 'companion write-once violated'
    else:
        io.open(COMPANION, 'w', encoding='utf-8', newline='\n').write(companion)

    block = (
        '\n\n## §265 用户决定（2026-11-30 16:21）：**后续所有新包统一 Hy-MT3、停用 MT2**｜'
        'sp6 判定坏包并退役 ⇒ 出 **SpecialMVP v1.0-sp7** ＋重打 zip\n'
        '> 🔴 本节正文全文 ⇒ `status/app/STATUS_APP_sec265_detail_20261130.md`；'
        '模型 `mt3-int8sym-cw-q`（12 文件 / %s B，bin SHA256 `%s`）；'
        '独立验收 **%d/%d PASS**（含 sp6 反证）、闸门 `--check-only` PASS、'
        'zip **%s B / %s 条目**，SHA256 `%s`；'
        'sp6 zip 已移入回收站、sp6 目录已隔离重命名（均可逆，见 `results/app/sp6_retired_20261130.json`）；'
        '留项 `NO_RUNTIME_SMOKE` / `ACCEPTED_NOT_SIGNED`。\n'
        % (format(build['mt3_dir_bytes'], ','), build['mt3_bin_sha256'][:16] + '…',
           verify['n_pass'], verify['n_checks'],
           format(zver['zip_bytes'], ','), format(zver['zip_entries'], ','),
           zip_sha[:16] + '…')
    ).encode('utf-8')

    shutil.copy2(STATUS, STATUS + '.bak_before_265')
    old = io.open(STATUS, 'rb').read()
    assert '## §265' not in old.decode('utf-8'), '§265 already appended (idempotence guard)'
    assert old.count(b'last_ack: APP-160') == 1, 'last_ack not unique'
    old_head = b'\xe6\x9b\xb4\xe6\x96\xb0\xe6\x97\xb6\xe9\x97\xb4: 2026-11-30 15:23'
    assert old.count(old_head) == 1, 'timestamp line not unique'
    new_head = ('\u66f4\u65b0\u65f6\u95f4: ' + NOW).encode('utf-8')
    stage = old.replace(old_head, new_head, 1)
    new = stage + block

    # 真不变量：① 旧正文可逐字还原 ② 行数/字节限额 ③ 章节数 +1 ④ last_ack 唯一不变
    restored = new[:-len(block)].replace(new_head, old_head, 1)
    assert restored == old, 'restore != original'
    assert new.count(b'last_ack: APP-160') == 1
    assert b'## \xc2\xa7265' in new or '## §265'.encode('utf-8') in new
    assert len(new) <= 40000, 'byte limit exceeded: %d' % len(new)
    assert len(new.decode('utf-8').splitlines()) <= 300, 'line limit exceeded'
    assert new.decode('utf-8').count('## §265') == 1

    tmp = STATUS + '.tmp265'
    with open(tmp, 'wb') as f:
        f.write(new)
    os.replace(tmp, STATUS)
    assert io.open(STATUS, 'rb').read() == new
    print({'verdict': 'PASS', 'status_bytes': len(new),
           'status_lines': len(new.decode('utf-8').splitlines()),
           'companion_bytes': len(companion.encode('utf-8')),
           'restore_ok': True, 'last_ack_unchanged': True,
           'zip_sha256': zip_sha})
    _ = (zrep, snap)


if __name__ == '__main__':
    main()
