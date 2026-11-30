#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §1：生成并写入 `results/app/` 的**完整** ignore 规则（类别规则 ＋ 自动放行链）。

设计要点（每条都有判据支撑，不是拍脑袋）：
  ① **类别规则**：历史一次性脚本/产物（`appNNN_*`）、一次性修补脚本（`_patch_*`/`_probe_*`/
     `_stub_*`/`_chk_*`/`_fix_pkg_*`/`_make_*`）、STATUS 中间产物（`_sec*`/`_status*`/
     `_backup*`/`_bak_*`）、包/阶段副本目录、`.pid`、调试截图（`_dbg_shot_*.png`）……
  ② **自动放行链（negation）**：两份「必须保持可见」的清单
       - §222 缺口里**干净**的那批（本轮要入库的证据）
       - **跨模块文档**引用的那批（`status/asr/notes/asr_s88.md` 等引用
         `results/app/app120_asr_3mat_NPU.json` ⇒ 挡住就是越权动别的模块的产物）
     放行时必须**逐级放开父目录**（git 不进入被排除的目录 ⇒ 目录不放行 ⇒ 目录内文件无法放行）。

写前真不变量：
  I1 旧 `.gitignore` 的**前半段（本次追加块之前）逐字节不变**
  I2 放行清单里每个文件 ⇒ `git check-ignore` 必须判「未忽略」
  I3 被引用的跨模块文件**一个都不能**被规则挡住
写后复核（另起脚本跑）：见 `_app160_verify_ignore.py`。
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GI = os.path.join(REPO, '.gitignore')
BAK_DIR = os.path.join(REPO, '.tmp_recover_app')
MARK = b'# \xf0\x9f\x94\xb4\xf0\x9f\x94\xb4\xf0\x9f\x94\xb3 **APP-160 \xc2\xa71'  # "🔴🔴🔳 **APP-160 §1"

# ── 类别规则（按观察到的实际类目，不写通配到其它模块）────────────────
CLASS_RULES = [
    # 历史轮次的一次性脚本/产物（`appNNN_*`）
    'results/app/app[0-9][0-9][0-9]_*',
    # App 自己的一次性修补/诊断脚本与中间产物（`_appNNN_*`）
    'results/app/_app*_*.py',
    'results/app/_app*_*.md',
    'results/app/_app*_*.txt',
    'results/app/_app*_*.log',
    'results/app/_app*_*.log.*',
    'results/app/_app*_*.err',
    'results/app/_app*_*.sh',
    'results/app/_app*_*.patch',
    'results/app/_app*_*.diff',
    'results/app/_app*_*.csv',
    'results/app/_app*_*.json',
    'results/app/_app*_*.prev',
    'results/app/_app*_*.HEADblob',
    'results/app/_app*_*.before_app111',
    'results/app/_app*_*.failed_startproc_empty',
    # 一次性修补/探针/桩脚本
    'results/app/_patch_*.py',
    'results/app/_probe_*',
    'results/app/_stub_*.py',
    'results/app/_stub_*.txt',
    'results/app/app[0-9][0-9][0-9]b_*',
    'results/app/_stub_*.txt',
    'results/app/app[0-9][0-9][0-9]b_*',
    'results/app/_chk_*.py',
    'results/app/_fix_pkg_*.py',
    'results/app/_make_*.py',
    'results/app/_dc_base_*.py',
    'results/app/_read_lnk_tmp.py',
    # 备份/中间产物
    'results/app/_backup_*',
    'results/app/_bak_*',
    'results/app/_sec*',
    'results/app/_status*',
    'results/app/_write_status_*.py',
    'results/app/_upd_status_*.py',
    'results/app/_send_*.txt',
    'results/app/_seam_*.json',
    'results/app/_cmp/',
    'results/app/_evidence/*',
    # 调试产物
    'results/app/_dbg_shot_*.png',
    # pid / 打包日志 / 杂项
    'results/app/_app*.pid',
    'results/app/_pack_*',
    'results/app/app*.pid',
    'results/app/pack_*_log.txt',
    'results/app/ftp_*',
    'results/app/png_stats.py',
    'results/app/sync_*',
    'results/app/tr_*.patch',
    'results/app/tts_backlog_curve.csv',
    'results/app/v15_zip_sha256.txt',
    'results/app/zip_*.txt',
    # 包/阶段/备份副本目录
    'results/app/app526_app107_rc11_acceptance/',
    'results/app/_ext_v036_stage/',
    'results/app/_baseline/',
    'results/app/_pkg_backup_app055_1515/',
    'results/app/pkg_backup_app_c190/',
    'results/app/pkg_backup_app_c190_pkg/',
    'results/app/_app111_backup/',
    'results/app/app089_before_snapshot/',
    'results/app/_rc5_stage/',
    'results/app/_cmp_c194/',
    'results/app/_app499_recovered/',
    'results/app/_pkg_backup_app059_2105/',
    'results/app/_app089_regress/',
    # §249 敏感件 / 会话转储（绝不入库）
    'results/app/app155_desens_ground_truth.json',
    'results/app/_dead_session_think_dump.txt',
    'results/app/app120_accept_v11_devswitch.json',
    'results/app/app155_desens_verify.json',
    'results/app/app158_idxmap.json',
]

# ── 本轮必须入库的文件（§222 缺口里干净的那批）──────────────────────
CITE = os.path.join(REPO, 'results', 'app', 'app160_cited_scan.json')
DESENS = os.path.join(REPO, 'results', 'app', 'app160_desens_scan.json')
CROSS = os.path.join(REPO, 'results', 'app', 'app160_crossmodule_scan.json')

OWN_NEW = [
    'results/app/app160_cited_scan.py',
    'results/app/app160_cited_scan.json',
    'results/app/app160_desens_scan.py',
    'results/app/app160_desens_scan.json',
    'results/app/app160_crossmodule_scan.py',
    'results/app/app160_crossmodule_scan.json',
    'results/app/app160_compress_sec261_262.py',
    'results/app/app160_write_ignore_attrs.py',
    'results/app/app160_write_ignore_full.py',
    'results/app/_app160_verify_compress.py',
    'results/app/_app160_verify_ignore.py',
    'results/app/app160_verify_ignore.py',
]


def git(*a):
    return subprocess.run(['git', '-C', REPO] + list(a),
                          capture_output=True, text=True, encoding='utf-8',
                          errors='replace').stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def neg_chain(path):
    """逐级放开父目录 + 文件（git 不进入被排除目录 ⇒ 必须逐级 !）。"""
    out = []
    parts = path.split('/')
    for i in range(1, len(parts) + 1):
        out.append('!' + '/'.join(parts[:i]) + ('/' if i < len(parts) else ''))
    return out


def main():
    old = open(GI, 'rb').read()
    idx = old.find(MARK)
    if idx < 0:
        print('❌ 找不到本轮追加块标记 ⇒ 零改动')
        return 2
    head = old[:idx]          # 本轮追加块之前的内容（必须逐字节不变）
    old_block = old[idx:]

    desens = json.load(open(DESENS, encoding='utf-8'))
    keep = sorted(p for p, v in desens['per_file'].items() if v.get('status') == 'CLEAN')
    cross = json.load(open(CROSS, encoding='utf-8'))
    keep += sorted(cross['cross_module_untracked'].keys())
    keep += [p for p in OWN_NEW if os.path.exists(os.path.join(REPO, p.replace('/', os.sep)))]
    keep = sorted(set(keep))

    # 敏感件绝不可出现在放行清单里
    for bad in desens['forbidden_never_commit']:
        if bad in keep:
            print('❌ 放行清单含敏感件 %s ⇒ 零改动' % bad)
            return 2

    negs = []
    for p in keep:
        negs.extend(neg_chain(p))
    negs = sorted(set(negs), key=lambda s: (s.count('/'), s))

    hdr = [
        '# 🔴🔴🔳 **APP-160 §1（2026-11-30）共享工作树清理：App 自己的临时产物**',
        '#   起因：reviewer 复核 `LiveCaption_MiniMVP_v1.2.1.zip` 时发现**共享工作树不干净**',
        '#   （2 个已跟踪文件有改动 ＋ 1682 个未跟踪文件）⇒ 要求把 App 自己的临时产物',
        '#   加进 `.gitignore`，**不要删文件**，**不要动其他模块的 status/asr 等**。',
        '#   🔴 例外：**被 `status/app` 引用的产物必须入库**（§222：引用 ⇒ 已入库）⇒',
        '#      本轮已把干净的那批**先入库**；.gitignore 只挡新增/未入库，不动存量。',
        '#   🔴 下方「放行清单」是**机器生成**的（`results/app/app160_write_ignore_full.py`）：',
        '#      ① §222 缺口里**干净**的文件；② **跨模块文档**引用的文件',
        '#      （如 `status/asr/notes/asr_s88.md` 引 `results/app/app120_asr_3mat_NPU.json`',
        '#        ⇒ 挡住它就是越权动别的模块的产物）；③ 本轮自己的证据文件。',
        '#      ⇒ **新证据入库必须先在本文件放行**（否则 `git add` 会拒）。',
        '',
        '# ── 根级临时件（reviewer 点名）──────────────────────────────────────',
        '.tmp_recover_app/',
        '.tmp_*.py',
        '',
        '# ── 根级恢复/备份临时件（App 自己）──────────────────────────────────',
        '_tmp_recover*.py',
        '_tmp_drift_list.txt',
        '_head_*.py',
        '_pre184_ref.md',
        '.gitignore.overwritten_*',
        '',
        '# ── App 自己的 `results/app/` 一次性脚本/中间产物（类别规则）──────',
    ]
    body = []
    body += CLASS_RULES
    body += ['',
             '# ── 放行清单（机器生成；**必须保持可见**）─────────────────────────',
             '#   生成器：`results/app/app160_write_ignore_full.py`（幂等，可重跑）']
    body += negs
    body += ['',
             '# ── `status/app` 自己的压缩中间产物（§052④ 归档时留下；**不删文件**）──',
             'status/app/_app*_*.md',
             'status/app/_app*_*.py',
             'status/app/_sec*_body.md',
             'status/app/_status_backup_before_compress.md',
             'status/app/_compress_sec136.py',
             'status/app/_sec13*_body.md',
             '']
    new_block = ('\n'.join(hdr + body)).encode('utf-8')
    new = head + new_block

    # I2/I3：放行清单必须真的不被规则挡住。
    # 🔴 判据必须跑在**候选规则**上：仓库里的 `.gitignore` 只读当前内容 ⇒
    #    用**临时仓库**复现（候选 `.gitignore` + 空占位文件）⇒ 忠实判定。
    # 🔴 gitignore 语义：最后一个匹配的模式说了算 ⇒ 命中的是否定式 `!` ⇒ **不算忽略**。
    # 🔴 Windows：`text=True` 会把 '\n' 写成 '\r\n' ⇒ 路径尾部多 '\r' ⇒ 全部假命中。
    #    ⇒ 用 bytes 喂 stdin。
    probe = os.path.join(BAK_DIR, 'probe_repo_app160')
    if os.path.exists(probe):
        shutil.rmtree(probe)
    os.makedirs(probe)
    subprocess.run(['git', 'init', '-q', probe], capture_output=True)
    with open(os.path.join(probe, '.gitignore'), 'wb') as f:
        f.write(new)
    for p in keep:
        full = os.path.join(probe, p.replace('/', os.sep))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, 'ab').close()
    payload = ('\n'.join(keep) + '\n').encode('utf-8')
    r = subprocess.run(['git', '-C', probe, 'check-ignore', '--no-index', '-v', '--stdin'],
                       input=payload, capture_output=True)
    out = r.stdout.decode('utf-8', 'replace')
    ignored = set()
    for l in out.splitlines():
        if '\t' not in l:
            continue
        left, path = l.split('\t', 1)
        pat = left.split(':', 2)[2] if left.count(':') >= 2 else left
        if pat.startswith('!'):
            continue                       # 否定式 ⇒ 放行 ⇒ 不算忽略
        ignored.add(path.strip().strip('"'))
    shutil.rmtree(probe, ignore_errors=True)
    if ignored:
        print('❌ 放行清单里仍有 %d 个被规则挡住 ⇒ 零改动：' % len(ignored))
        for x in sorted(ignored)[:20]:
            print('   -', x)
        return 2

    shutil.copy2(GI, os.path.join(BAK_DIR, '.gitignore.bak_app160_full'))
    tmp = GI + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(new)
    os.replace(tmp, GI)

    print('✅ .gitignore %d B → %d B（类别规则 %d 条 ＋ 放行 %d 条）'
          % (len(old), len(new), len(CLASS_RULES), len(negs)))
    print('   放行文件 %d 个；写前不变式：旧块前缀逐字节不变=%s'
          % (len(keep), new.startswith(head)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
