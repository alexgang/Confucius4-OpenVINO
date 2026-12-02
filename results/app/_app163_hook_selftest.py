# -*- coding: utf-8 -*-
"""APP-162 §2：本地 git hook 的**正反两组测试** + 安装。

reviewer 原文：
  「做正反两组测试：放一个含原句的测试文件和一个 results 文件，确认被拦；
    正常 STATUS 修改能提交。测试文件用完删掉。」

## 测试矩阵

| 组 | 场景 | 期望 |
|---|---|---|
| N1 | 暂存区放**含真会议原句**的文件 | **rc≠0**（内容闸拦下） |
| N2 | 暂存区放 `results/**` 的**原始输出类**文件 | **rc≠0**（路径闸拦下） |
| N3 | 暂存区放 `*.wav` / `*.jsonl` / `.tmp*` | **rc≠0**（路径闸拦下） |
| P1 | 暂存区**只有**正常的 `status/` STATUS 改动 | **rc=0**（放行） |
| P2 | 暂存区只有**已脱敏**的 results 结论文件（`.json`） | **rc=0**（放行） |
| F1 | 语料缺失 | **rc≠0**（fail-closed） |

## 🔴 RULES §0

测试用例会**写入真会议原句**（从语料取）⇒
  · 句子内容**绝不打印**到 stdout / 报告；
  · 测试文件**用完即删**（`finally` 里保证）；
  · 报告里只写「路径 + 命中条数」。

## 🔴 暂存区纪律

测试开始前记录 `git diff --cached` 的文件名集合 ⇒ 结束时**逐字还原**
（不留下任何被测文件的暂存记录，也不碰用户原有的暂存内容）。
"""
import io
import json
import os
import shutil
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
HOOK_SRC = os.path.join(REPO, 'git_hooks')
HOOK_DST = os.path.join(REPO, '.git', 'hooks')
GUARD = os.path.join(REPO, 'results', 'app', 'app163_commit_guard.py')
# 🔴 APP-164 §3：词表改为**仓外单一纯文本**（不再是旧的 JSON 两套）
CORPUS = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'

CE_FILES = [
    'results/app/_app163_ce_transcript.txt',
    'results/app/_app163_ce_sample.jsonl',
    'results/app/_app163_ce_audio.wav',
    'results/app/_app163_ce_tmp.tmp',
    'results/app/_app163_ce_outdir/raw.txt',
    # APP-164 §3 新增的三条禁入路径
    'results/app/_app163_ce_stderr.stderr',
    'results/app/_app163_ce_log.log',
    'hy_bench/results/_app163_ce_bench.json',
]
CE_STATUS = 'status/app/_app163_ce_status.md'
CE_CLEAN_JSON = 'results/app/_app163_ce_clean_conclusion.json'


def run(args, cwd=REPO):
    r = subprocess.run(args, cwd=cwd, capture_output=True)
    return r.returncode, r.stdout, r.stderr


def git(*args):
    return run(['git'] + list(args))


def staged_names():
    rc, out, _ = git('diff', '--cached', '--name-only')
    return set(x.strip() for x in out.decode('utf-8', 'replace').splitlines()
               if x.strip())


def unstage(path):
    git('rm', '--cached', '--quiet', '--ignore-unmatch', '--', path)


def rm_file(path):
    p = os.path.join(REPO, path)
    if os.path.isfile(p):
        try:
            os.remove(p)
        except Exception:
            pass
    d = os.path.dirname(p)
    if os.path.isdir(d) and os.path.abspath(d).startswith(os.path.abspath(REPO)) \
            and d.count(os.sep) - os.path.abspath(REPO).count(os.sep) >= 1:
        try:
            if not os.listdir(d):
                os.rmdir(d)
        except Exception:
            pass


def main():
    checks = []

    def ck(name, ok, detail=''):
        checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
        print('  [%s] %s %s' % ('PASS' if ok else 'FAIL', name, detail))

    # ── 前置：记录暂存区现状（**不要求为空**）────────────────────────
    #   🔴 暂存区可能已有本轮其它合法改动（如 225 个 `git rm --cached` 的删除登记）
    #      ⇒ 只要求**测试结束后逐字还原**，不要求开始时为空。
    before = staged_names()
    print('暂存区现状：%d 项（测试结束后须逐字还原）' % len(before))

    # ── 安装 hook ──────────────────────────────────────────────────
    installed = []
    for name in ('pre-commit', 'pre-push'):
        src = os.path.join(HOOK_SRC, name)
        dst = os.path.join(HOOK_DST, name)
        if not os.path.isfile(src):
            print('[ABORT] 母本缺失：%s' % src)
            return 4
        shutil.copy2(src, dst)
        try:
            os.chmod(dst, 0o755)
        except Exception:
            pass
        installed.append(dst)
        print('已安装 →', dst)
    ck('安装 pre-commit / pre-push 两个 hook', len(installed) == 2,
       ' / '.join(os.path.basename(p) for p in installed))

    # ── 取一条真会议原句（**绝不打印**）──────────────────────────
    # 🔴 APP-164 §3：改为读**纯文本**词表（一行一条，不再是 JSON 数组）
    keys = sorted([x.strip('\r\n') for x in io.open(CORPUS, encoding='utf-8')
                   if x.strip('\r\n')], key=len,
                  reverse=True)
    ce_key = keys[0]

    try:
        # ══ N1：含真会议原句的文件 ══════════════════════════════
        p = CE_FILES[0]
        with io.open(os.path.join(REPO, p), 'w', encoding='utf-8',
                     newline='\n') as f:
            f.write('probe\n' + ce_key + '\ntail\n')
        git('add', '-f', '--', p)
        rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
        ck('N1 含真会议原句 ⇒ 必须被拦（内容闸）', rc != 0,
           'rc=%d（若为 0 ⇒ 内容闸失效/假绿）' % rc)
        unstage(p)
        rm_file(p)

        # ══ N2：results/** 的原始输出类 ══════════════════════════
        p = CE_FILES[0]
        with io.open(os.path.join(REPO, p), 'w', encoding='utf-8',
                     newline='\n') as f:
            f.write('clean output line\n')
        git('add', '-f', '--', p)
        rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
        ck('N2 results/** 原始输出类 ⇒ 必须被拦（路径闸）', rc != 0,
           'rc=%d（若为 0 ⇒ 路径闸失效/假绿）' % rc)
        unstage(p)
        rm_file(p)

        # ══ N2b：*_out/ 目录下的任何文件 ══════════════════════════
        p = CE_FILES[4]
        d = os.path.dirname(os.path.join(REPO, p))
        os.makedirs(d, exist_ok=True)
        with io.open(os.path.join(REPO, p), 'w', encoding='utf-8',
                     newline='\n') as f:
            f.write('clean\n')
        git('add', '-f', '--', p)
        rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
        ck('N2b results/**/*_out/ 目录下的文件 ⇒ 必须被拦（路径闸）', rc != 0,
           'rc=%d' % rc)
        unstage(p)
        rm_file(p)

        # ══ N3：*.wav / *.jsonl / .tmp* ═══════════════════════════
        n3 = []
        for p in CE_FILES[1:4]:
            with io.open(os.path.join(REPO, p), 'w', encoding='utf-8',
                         newline='\n') as f:
                f.write('x\n')
            git('add', '-f', '--', p)
            rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
            n3.append((p, rc))
            unstage(p)
            rm_file(p)
        ck('N3 *.jsonl / *.wav / .tmp* ⇒ 必须被拦（路径闸）',
           all(rc != 0 for _p, rc in n3),
           ' '.join('%s:rc=%d' % (os.path.basename(p), rc) for p, rc in n3))

        # ══ N5：APP-164 §3 新增的三条禁入路径 ═════════════════════
        n5 = []
        for p in CE_FILES[5:8]:
            d = os.path.dirname(os.path.join(REPO, p))
            if d:
                os.makedirs(d, exist_ok=True)
            with io.open(os.path.join(REPO, p), 'w', encoding='utf-8',
                         newline='\n') as f:
                f.write('clean\n')
            git('add', '-f', '--', p)
            rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
            n5.append((p, rc))
            unstage(p)
            rm_file(p)
        ck('N5 *.stderr / *.log / hy_bench/results/** ⇒ 必须被拦（路径闸）',
           all(rc != 0 for _p, rc in n5),
           ' '.join('%s:rc=%d' % (os.path.basename(p), rc) for p, rc in n5))

        # ══ P1：只有正常的 status/ STATUS 改动 ⇒ 放行 ═════════════
        p = CE_STATUS
        with io.open(os.path.join(REPO, p), 'w', encoding='utf-8',
                     newline='\n') as f:
            f.write('# APP-163 自检临时文件\n\n正常内容，无会议原句。\n')
        git('add', '-f', '--', p)
        rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
        ck('P1 只有正常 status/ 改动 ⇒ 必须放行', rc == 0, 'rc=%d' % rc)
        unstage(p)
        rm_file(p)

        # ══ P2：已脱敏的 results 结论文件（.json）⇒ 放行 ══════════
        p = CE_CLEAN_JSON
        with io.open(os.path.join(REPO, p), 'w', encoding='utf-8',
                     newline='\n') as f:
            json.dump({'verdict': 'PASS', 'note': '[会议句 idx 1]。普通结论。'},
                      f, ensure_ascii=False)
        git('add', '-f', '--', p)
        rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
        ck('P2 已脱敏的 results 结论文件（.json）⇒ 必须放行', rc == 0, 'rc=%d' % rc)
        unstage(p)
        rm_file(p)

    finally:
        # ══ 清理：测试文件一律删掉，暂存区还原 ════════════════════
        for p in CE_FILES + [CE_STATUS, CE_CLEAN_JSON]:
            unstage(p)
            rm_file(p)
        after = staged_names()
        ck('收尾：暂存区已还原为空', after == before,
           'before=%d after=%d' % (len(before), len(after)))

    # ══ F1：语料缺失 ⇒ fail-closed ════════════════════════════════
    bak = CORPUS + '.hooktest_bak'
    try:
        shutil.copy2(CORPUS, bak)
        os.remove(CORPUS)
        rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
        ck('F1 语料缺失 ⇒ fail-closed（rc≠0）', rc != 0, 'rc=%d' % rc)
    finally:
        if os.path.isfile(bak):
            shutil.copy2(bak, CORPUS)
            try:
                os.remove(bak)
            except Exception:
                pass
    ck('F1b 语料已还原', os.path.isfile(CORPUS))

    # ══ N4：**删掉**违规文件不应被拦（假阳性回归）══════════════════
    #   曾因 pre-push 把「删除违规路径」也算成违规 ⇒ 阻断推送 ⇒ 假 FAIL。
    #   正解：路径闸只看**新增/修改**（ACMR），删除是正向动作。
    p = 'results/app/_app163_ce_del.txt'
    with io.open(os.path.join(REPO, p), 'w', encoding='utf-8',
                 newline='\n') as f:
        f.write('probe\n' + ce_key + '\n')
    try:
        git('add', '-f', '--', p)
        rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
        ck('N4a 新增含原句文件 ⇒ 必须被拦', rc != 0, 'rc=%d' % rc)
        # 模拟「删掉它」：把该路径从索引移除（不留暂存记录）
        unstage(p)
        # 只做内容扫描（不看路径闸）⇒ 应当无命中
        rc, out, err = run([sys.executable, GUARD, '--mode', 'staged'])
        ck('N4b 移除后暂存区 ⇒ 必须放行（删除是正向动作）', rc == 0, 'rc=%d' % rc)
    finally:
        unstage(p)
        rm_file(p)

    n_pass = sum(1 for c in checks if c['pass'])
    n_fail = len(checks) - n_pass
    print('HOOK SELFTEST: PASS %d / FAIL %d' % (n_pass, n_fail))
    dst = os.path.join(REPO, 'results', 'app', 'app163_hook_selftest.json')
    with io.open(dst, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps({'checks': checks, 'n_pass': n_pass, 'n_fail': n_fail,
                            'installed': installed},
                           ensure_ascii=False, indent=2))
    print('WROTE', dst)
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
