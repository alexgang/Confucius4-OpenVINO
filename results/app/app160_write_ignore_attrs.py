#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §1：① 追加 `.gitignore` 规则 ② 新建根 `.gitattributes`（逐字节入库）。

写前真不变量：
  I1 `.gitignore` 存在且以 LF 结尾；**旧内容一字不改**（新内容纯追加）
  I2 追加块内**不含**本轮将要入库的文件路径（否则 `git add` 需要 `-f`，且语义含混）
  I3 根 `.gitattributes` **不存在**（若已存在 ⇒ 拒绝覆盖，改为人工合并）
  I4 `.gitignore` 新内容里不出现 `results/app/app160_*`（本轮证据文件必须可入库）
  I5 `.gitattributes` 只列**逐文件路径**、不用通配符 ⇒ 不波及其他文件的入库形态

写后复核（另起脚本跑）：旧前缀逐字节相等、新增规则行数、`.gitattributes` 内容。
"""
import hashlib
import os
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GI = os.path.join(REPO, '.gitignore')
GA = os.path.join(REPO, '.gitattributes')
BAK_DIR = os.path.join(REPO, '.tmp_recover_app')

BLOCK = """
# 🔴🔴🔳 **APP-160 §1（2026-11-30）共享工作树清理：App 自己的临时产物**
#   起因：reviewer 复核 `LiveCaption_MiniMVP_v1.2.1.zip` 时发现**共享工作树不干净**
#   （2 个已跟踪文件有改动 ＋ 1682 个未跟踪文件）⇒ 要求把 App 自己的临时产物
#   加进 `.gitignore`，**不要删文件**，**不要动其他模块的 status/asr 等**。
#   🔴 例外：**被 `status/app` 引用的产物必须入库**（§222：引用 ⇒ 已入库）⇒
#      本轮已把干净的那批**先入库**；.gitignore 只挡新增/未入库，不动存量。
#   🔴 敏感件**逐个列名**（不靠通配符兜底）：含会议原句（§249）/ 会话转储 ⇒ 绝不入库。

# ── 根级临时件（reviewer 点名）──────────────────────────────────────
.tmp_recover_app/
.tmp_*.py

# ── 根级恢复/备份临时件（App 自己）──────────────────────────────────
_tmp_recover*.py
_tmp_drift_list.txt
_head_*.py
_pre184_ref.md
.gitignore.overwritten_*

# ── App 自己的 `results/app/` 临时产物 ───────────────────────────────
results/app/_app*_*.py
results/app/_app*_*.md
results/app/_app*_*.txt
results/app/_app*_*.log
results/app/_app*_*.log.*
results/app/_app*_*.err
results/app/_app*_*.sh
results/app/_app*_*.patch
results/app/_app*_*.diff
results/app/_app*_*.csv
results/app/_app*_*.json
results/app/_app*_*.pid
results/app/_app*_*.prev
results/app/_app*_*.HEADblob
results/app/_app*_*.before_app111
results/app/_app*_*.failed_startproc_empty

# ── App 自己的包/阶段/备份副本目录（`results/app/` 下）────────────────
results/app/app526_app107_rc11_acceptance/
results/app/_ext_v036_stage/
results/app/_baseline/
results/app/_pkg_backup_app055_1515/
results/app/pkg_backup_app_c190/
results/app/pkg_backup_app_c190_pkg/
results/app/_app111_backup/
results/app/app089_before_snapshot/
results/app/_rc5_stage/
results/app/_cmp_c194/
results/app/_app499_recovered/

# ── §249 敏感件 / 会话转储：**绝不入库**（逐个列名）──────────────────
results/app/app155_desens_ground_truth.json
results/app/_dead_session_think_dump.txt
results/app/app120_accept_v11_devswitch.json
results/app/app155_desens_verify.json
results/app/app158_idxmap.json

# ── `status/app` 自己的压缩中间产物（§052④ 归档时留下；**不删文件**）──
status/app/_app*_*.md
status/app/_app*_*.py
status/app/_sec*_body.md
status/app/_status_backup_before_compress.md
"""

GITATTRIBUTES = """# 🔴 §222/§226 **逐字节入库**：`status/app` 的两个 status 文件（APP-160 §1，2026-11-30）。
#
# 背景：仓库 `core.autocrlf=true` 且（此前）**根目录无 .gitattributes**
#   ⇒ git 在 `add` 时把 CRLF 规整成 LF ⇒ **入库 blob 与磁盘原始字节逐字节不同**
#   ⇒ 在 `core.autocrlf=false` 的机器上 clone 出来的字节，
#     与 reviewer 公布的 SHA256（按**磁盘原始字节**算）对不上 ⇒ **假 FAIL**。
#
# 🔴 只列**逐文件路径**、**不用通配符** ⇒ 只影响下列文件，
#   其余文件的入库形态**一字未动**（与 `results/app/.gitattributes` 同一做法）。
#   `-text` = 不做行尾转换，git 按工作区字节原样入库。

# ── status/app：reviewer 公布的指纹按**磁盘原始字节（CRLF/LF 混合）**计算 ──
/status/app/CORRECTIONS_APP.md -text
/status/app/STATUS_APP.md -text
/status/app/STATUS_APP_sec261_262_detail_20261130.md -text
"""


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    fails = []
    if not os.path.exists(GI):
        fails.append('I1 .gitignore missing')
    else:
        old = open(GI, 'rb').read()
        if not old.endswith(b'\n'):
            fails.append('I1b .gitignore must end with LF')
        if b'\r\n' in old.split(b'\n')[-2] + b'\n':
            pass
        blk = BLOCK.encode('utf-8')
        # I2/I4：追加块不得含本轮入库路径
        for must in (b'results/app/app160_', b'status/app/STATUS_APP_sec2',
                     b'status/app/STATUS_APP_sec243', b'status/app/STATUS_APP_sec256',
                     b'status/app/STATUS_APP_sec257_260'):
            if must in blk:
                fails.append('I2/I4 block contains must-be-committable prefix: %r' % must)
        # I3
        if os.path.exists(GA):
            fails.append('I3 root .gitattributes already exists ⇒ refusing to overwrite')
        # I5：.gitattributes 不得含通配符
        for line in GITATTRIBUTES.splitlines():
            s = line.strip()
            if s and not s.startswith('#') and '*' in s.split()[0]:
                fails.append('I5 wildcard in .gitattributes: %r' % s)

    if fails:
        print('❌ 写前真不变量未通过 ⇒ 零改动：')
        for f in fails:
            print('   -', f)
        return 2

    os.makedirs(BAK_DIR, exist_ok=True)
    shutil.copy2(GI, os.path.join(BAK_DIR, '.gitignore.bak_app160'))
    old = open(GI, 'rb').read()
    new = old + BLOCK.encode('utf-8')
    # 追加块后缀自检：旧内容必须仍是新内容的**前缀**
    if not new.startswith(old):
        print('❌ 前缀自检失败 ⇒ 零改动')
        return 2

    tmp = GI + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(new)
    os.replace(tmp, GI)

    tmp = GA + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(GITATTRIBUTES.encode('utf-8'))
    os.replace(tmp, GA)

    print('✅ .gitignore  %d B → %d B (+%d B, +%d 行)' %
          (len(old), len(new), len(new) - len(old),
           BLOCK.count('\n')))
    print('✅ .gitattributes 新建 %d B  sha256=%s' %
          (len(GITATTRIBUTES.encode('utf-8')),
           sha(GITATTRIBUTES.encode('utf-8'))))
    print('   .gitignore sha256=%s' % sha(new))
    return 0


if __name__ == '__main__':
    sys.exit(main())
