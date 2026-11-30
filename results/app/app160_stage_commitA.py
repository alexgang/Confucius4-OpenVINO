#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §1：**逐文件** stage（禁 `git add -A`）＋ 入库前一致性核对。

核对项：
  V1 每个待入库文件都真实存在于磁盘（不存在 ⇒ 直接失败）
  V2 `status/app/CORRECTIONS_APP.md` 与 `status/app/STATUS_APP.md`：
     **索引 blob == 磁盘原始字节**（`git rev-parse :f` == `git hash-object f`）
     ⇒ 证明 `-text` 生效、clone 出来的字节与 reviewer 公布的指纹对得上
  V3 `status/app/CORRECTIONS_APP.md` 的磁盘 SHA256 == reviewer 本轮公布的指纹
     （SHA256 `28eb4550…`／51 442 B）⇒ 证明**零改动**
  V4 待入库文件集合里**不含**任何 §249 敏感件（`app155_desens_ground_truth.json` 等）
  V5 暂存区清单 == 预期清单（多一个/少一个都失败）
"""
import hashlib
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DESENS = os.path.join(REPO, 'results', 'app', 'app160_desens_scan.json')
CROSS = os.path.join(REPO, 'results', 'app', 'app160_crossmodule_scan.json')

EXPECT_CORR_SHA = '28eb4550540d5ded3b94e7d63507b74d24dfb1acb923ddd40d1eddc7231c7c55'
EXPECT_CORR_BYTES = 51442

OWN = [
    'results/app/app160_cited_scan.py',
    'results/app/app160_cited_scan.json',
    'results/app/app160_desens_scan.py',
    'results/app/app160_desens_scan.json',
    'results/app/app160_crossmodule_scan.py',
    'results/app/app160_crossmodule_scan.json',
    'results/app/app160_compress_sec261_262.py',
    'results/app/app160_write_ignore_attrs.py',
    'results/app/app160_write_ignore_full.py',
    'results/app/app160_stage_commitA.py',
    'results/app/_app160_verify_compress.py',
    'results/app/_app160_verify_ignore.py',
]

STATUS_APP_FILES = [
    'status/app/CORRECTIONS_APP.md',
    'status/app/STATUS_APP.md',
    'status/app/STATUS_APP_sec243_detail_20261126.md',
    'status/app/STATUS_APP_sec256_detail_20261130.md',
    'status/app/STATUS_APP_sec257_260_detail_20261130.md',
    'status/app/STATUS_APP_sec261_262_detail_20261130.md',
]


def git(*a):
    r = subprocess.run(['git', '-C', REPO] + list(a), capture_output=True,
                       text=True, encoding='utf-8', errors='replace')
    return r.stdout, r.returncode, r.stderr


def sha256_file(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    desens = json.load(open(DESENS, encoding='utf-8'))
    clean = sorted(p for p, v in desens['per_file'].items() if v.get('status') == 'CLEAN')
    cross = json.load(open(CROSS, encoding='utf-8'))
    # 跨模块引用里、且**不是 ASR 模块自己**的引用目标 ⇒ App 自己的 ⇒ 一并入库
    asr_only = {'results/app/app120_asr_3mat_NPU.json'}
    cross_app = sorted(p for p in cross['cross_module_untracked'] if p not in asr_only)

    # status/archive 下 App 自己的待入库归档件：
    #   ⚠️ 不能只看 `--short` 的 "?? " 行 ⇒ **已被 stage 的**就不在 "?? " 里了
    #   ⇒ 取「本次新增(A)」∪「仍未跟踪」的并集。
    archive = set(l.strip() for l in git('diff', '--cached', '--name-only',
                                        '--diff-filter=A', '--', 'status/archive')[0].splitlines()
                  if l.strip())
    archive |= set(l.strip() for l in git('ls-files', '--others', '--exclude-standard',
                                          '--', 'status/archive')[0].splitlines() if l.strip())
    archive = sorted(archive)

    plan = (['.gitignore', '.gitattributes', 'results/app/.gitattributes']
            + STATUS_APP_FILES + archive + clean + cross_app + OWN)
    plan = sorted(set(plan))

    # V4 敏感件绝不入库
    forbidden = set(desens['forbidden_never_commit']) | set(asr_only)
    bad = [p for p in plan if p in forbidden]
    if bad:
        print('❌ V4 计划里含敏感/他模块文件 ⇒ 零改动：', bad)
        return 2

    # V1 存在性
    missing = [p for p in plan if not os.path.exists(os.path.join(REPO, p.replace('/', os.sep)))]
    if missing:
        print('❌ V1 下列文件不存在 ⇒ 零改动：')
        for m in missing:
            print('   -', m)
        return 2

    # 逐文件 git add（禁 -A；被 ignore 的用 -f）
    added, forced = [], []
    for p in plan:
        chk, rc, _ = git('check-ignore', '--no-index', '-q', p)
        args = ['add']
        if rc == 0:
            args.append('-f')
            forced.append(p)
        args.append(p)
        out, rc2, err = git(*args)
        if rc2 != 0:
            print('❌ git add 失败：', p, err.strip()[:200])
            return 2
        added.append(p)

    # V5 暂存区 == 计划
    # 🔴 `git diff --cached --name-only` 的输出**没有**状态前缀（不像 --short 的 "M  "）
    #    ⇒ 不能按 l[3:] 切，否则每个路径都会被砍掉头几个字符（假 FAIL）。
    staged = sorted(l.strip() for l in git('diff', '--cached', '--name-only')[0].splitlines() if l.strip())
    if staged != plan:
        only_stage = set(staged) - set(plan)
        only_plan = set(plan) - set(staged)
        print('❌ V5 暂存区与计划不一致：')
        print('   仅在暂存区:', sorted(only_stage))
        print('   仅在计划  :', sorted(only_plan))
        return 2

    # V2 blob == 磁盘字节（两个混合行尾的 status 文件）
    v2 = []
    for p in ('status/app/CORRECTIONS_APP.md', 'status/app/STATUS_APP.md',
              'results/app/app283_app071_diag_evidence.json'):
        idx, _, _ = git('rev-parse', ':' + p)
        raw, _, _ = git('hash-object', p)
        ok = idx.strip() == raw.strip()
        v2.append((p, ok, idx.strip()[:12], raw.strip()[:12]))

    # V3 reviewer 指纹
    corr = os.path.join(REPO, 'status', 'app', 'CORRECTIONS_APP.md')
    csha = sha256_file(corr)
    cbytes = os.path.getsize(corr)
    v3 = (csha == EXPECT_CORR_SHA and cbytes == EXPECT_CORR_BYTES)

    print('✅ 已 stage %d 个文件（其中 %d 个需 -f）' % (len(added), len(forced)))
    print('   V2 blob==磁盘字节:')
    for p, ok, a, b in v2:
        print('      %-40s %s  index=%s raw=%s' % (p, 'PASS' if ok else 'FAIL', a, b))
    print('   V3 CORRECTIONS_APP.md 指纹: %s  bytes=%d  (期望 %s / %d)'
          % ('PASS' if v3 else 'FAIL', cbytes, EXPECT_CORR_SHA[:16], EXPECT_CORR_BYTES))
    print('      实测 sha256=%s' % csha)
    print('   V4 敏感件入库数 = 0 ✔')
    print('   V5 暂存区 == 计划 ✔')
    if not all(x[1] for x in v2) or not v3:
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
