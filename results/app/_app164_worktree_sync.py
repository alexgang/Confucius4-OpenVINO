#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""APP-164 §1 —— **替换 APP-162 §3**：正确的共享工作树同步顺序。

reviewer 明确要求（APP-164 §1，APP-162 §3 作废）：
  1. 只处理本模块：`git stash push -- status/app/`
  2. `git fetch github` + `git reset --hard github/main`
     ⇒ reset 前列出**所有已跟踪且被修改的文件**；其它模块（status/asr 等）
       的未提交改动**不要动**：先复制到仓外备份目录，reset 后原样拷回。
  3. reset 后检查被 `--invert-paths` 抹掉的路径（results/app/app253_minimvp_out/ 等）
     是否还在磁盘上；还在就移到仓外备份目录。
  4. `git stash pop`，在**新 HEAD** 上只提交 status/app/。
  5. 验收：HEAD == github/main；`git log github/main..HEAD` 为空；
     `git status --porcelain` 里只剩其它模块各自的未提交行。

🔴 本脚本**不代提其它模块**，也**绝不写 CORRECTIONS_APP.md**（reviewer 独占）。
🔴 提交只由后面单独的 `git add` + `git commit` 完成（本脚本只做同步与备份）。
"""
import io
import json
import os
import shutil
import subprocess
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
BACKUP = r'C:\Users\Trekker-PTL\_backup\sync_' + time.strftime('%Y%m%d_%H%M%S')
OUT = os.path.join(REPO, 'results', 'app', 'app164_worktree_sync.json')
# 🔴 被本轮改写从历史里抹掉（`--invert-paths`）的路径：
#   · 上一轮（APP-161/162）已抹掉的三个目录（磁盘上可能还有残留副本）
#   · 本轮（APP-164 §2）新抹掉的 19 个纯原始输出文件
#   ⇒ reset 后若还在磁盘上 ⇒ 移到仓外备份目录（reviewer §1 第 3 条）。
_DEL_FILE = os.path.join(REPO, 'results', 'app', 'app164_invert_paths.json')
INVERT_PATHS = [
    'results/app/app253_minimvp_out',
    'results/app/app294_rc4_npu_out',
    'results/app/app312_rc5_out',
]
if os.path.isfile(_DEL_FILE):
    INVERT_PATHS += json.load(io.open(_DEL_FILE, encoding='utf-8'))


def run(*args):
    return subprocess.run(args, cwd=REPO, capture_output=True, check=False)


def out(r):
    return r.stdout.decode('utf-8', 'replace').strip()


def tracked_modified():
    """所有**已跟踪且被修改**的路径（不含 untracked）。"""
    r = run('git', 'status', '--porcelain')
    paths = []
    for ln in r.stdout.decode('utf-8', 'replace').splitlines():
        if len(ln) < 4:
            continue
        st = ln[:2]
        p = ln[3:]
        if '?' in st:
            continue
        # 只关心「工作树被改」；纯暂存变更也一并记录（本轮暂存区应为空）
        paths.append((st.strip(), p))
    return paths


def main():
    checks = []

    def ck(name, ok, detail=''):
        checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
        print('  [%s] %s  %s' % ('PASS' if ok else 'FAIL', name, detail))

    # ── 0. remote 别名：本机只有 origin（URL 就是 github）──────────
    r = run('git', 'remote')
    remotes = out(r).splitlines()
    if 'github' not in remotes:
        url = out(run('git', 'remote', 'get-url', 'origin'))
        r = run('git', 'remote', 'add', 'github', url)
        ck('添加 github remote 别名（与 origin 同 URL）', r.returncode == 0, url)
    else:
        ck('github remote 已在位', True)

    os.makedirs(BACKUP, exist_ok=True)
    print('仓外备份目录：%s' % BACKUP)

    # ── 1. reset 前列出所有已跟踪且被修改的文件 ────────────────────
    before = tracked_modified()
    print('reset 前已跟踪被修改文件 %d 个：' % len(before))
    for st, p in before[:40]:
        print('    %-4s %s' % (st, p))

    # ── 2. 备份**非 status/app/** 的已跟踪改动（其它模块 + 本模块 results）─
    saved = []
    for st, p in before:
        if p.startswith('status/app/'):
            continue
        src = os.path.join(REPO, p.replace('/', os.sep))
        if not os.path.isfile(src):
            continue
        dst = os.path.join(BACKUP, p.replace('/', os.sep))
        d = os.path.dirname(dst)
        if d:
            os.makedirs(d, exist_ok=True)
        shutil.copy2(src, dst)
        saved.append({'path': p, 'backup': dst, 'status': st,
                      'bytes': os.path.getsize(src)})
    print('已备份到仓外：%d 个（status/app/ 的走 stash，不走这里）' % len(saved))

    # ── 3. stash 只暂存 status/app/ ────────────────────────────────
    r = run('git', 'stash', 'push', '--', 'status/app/')
    stash_out = out(r)
    ck('git stash push -- status/app/ 成功', r.returncode == 0,
       stash_out[:120])
    if r.returncode != 0:
        return 2

    # ── 4. fetch github + reset --hard github/main ─────────────────
    r = run('git', 'fetch', 'github')
    ck('git fetch github 成功', r.returncode == 0, out(r)[:120])
    remote_head = out(run('git', 'rev-parse', 'github/main'))
    r = run('git', 'reset', '--hard', 'github/main')
    ck('git reset --hard github/main 成功', r.returncode == 0,
       out(r)[:120])
    ck('reset 后 HEAD == github/main',
       out(run('git', 'rev-parse', 'HEAD')) == remote_head)

    # ── 5. 被 invert-paths 抹掉的路径：磁盘上还在 ⇒ 移到仓外 ───────
    moved = []
    for rel in INVERT_PATHS:
        p = os.path.join(REPO, rel.replace('/', os.sep))
        if os.path.exists(p):
            dst = os.path.join(BACKUP, rel.replace('/', os.sep))
            d = os.path.dirname(dst)
            if d:
                os.makedirs(d, exist_ok=True)
            if os.path.exists(dst):
                dst += '_' + time.strftime('%H%M%S')
            shutil.move(p, dst)
            moved.append({'path': rel, 'moved_to': dst})
    ck('invert-paths 残留目录已移出工作树', True,
       '%d 个' % len(moved))

    # ── 6. stash pop（在新 HEAD 上）────────────────────────────────
    r = run('git', 'stash', 'pop')
    pop_out = out(r)
    ck('git stash pop 成功', r.returncode == 0, pop_out[:160])
    if r.returncode != 0:
        return 3
    # 🔴 **绝不修改 CORRECTIONS_APP.md**：stash/pop 后必须**逐字节相同**
    import hashlib
    corr = os.path.join(REPO, 'status', 'app', 'CORRECTIONS_APP.md')
    sha = hashlib.sha256(io.open(corr, 'rb').read()).hexdigest()
    EXPECT = '898450964bbe240ec00766d32365275395b246f8c421ffaef34cb3150d774015'
    ck('CORRECTIONS_APP.md 逐字节未变（SHA256 一致）',
       sha == EXPECT, sha[:16])

    # ── 7. 原样拷回其它模块的未提交改动 ───────────────────────────
    restored = []
    for it in saved:
        src = it['backup']
        dst = os.path.join(REPO, it['path'].replace('/', os.sep))
        d = os.path.dirname(dst)
        if d:
            os.makedirs(d, exist_ok=True)
        shutil.copy2(src, dst)
        restored.append(it['path'])
    ck('其它模块/本模块 results 的未提交改动原样拷回',
       len(restored) == len(saved), '%d/%d' % (len(restored), len(saved)))

    # ── 8. 验收 ───────────────────────────────────────────────────
    head = out(run('git', 'rev-parse', 'HEAD'))
    ck('验收1 HEAD == github/main', head == remote_head, head[:10])
    dangling = out(run('git', 'log', '--oneline', 'github/main..HEAD'))
    ck('验收2 无悬空本地提交（github/main..HEAD 为空）',
       dangling == '', dangling[:120])
    after = tracked_modified()
    ck('验收3 CORRECTIONS_APP.md 仍是未提交状态（reviewer 独占）',
       any(p == 'status/app/CORRECTIONS_APP.md' for _s, p in after))
    ck('验收4 其它模块的行仍在（未代提）',
       all(any(p == it for _s, p in after)
           for it in ('status/asr/CORRECTIONS_ASR.md',
                      'status/asr/STATUS_ASR.md')))
    for rel in INVERT_PATHS:
        ck('验收5 %s 不在工作树' % rel,
           not os.path.exists(os.path.join(REPO, rel.replace('/', os.sep))))

    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'backup_dir': BACKUP,
        'n_before_modified': len(before),
        'backed_up': saved,
        'stash_output': stash_out,
        'remote_head': remote_head,
        'head_after': head,
        'no_dangling': dangling == '',
        'invert_paths_moved': moved,
        'stash_pop_output': pop_out,
        'n_after_modified': len(after),
        'after_modified': ['%s %s' % (s, p) for s, p in after],
        'checks': checks,
        'n_pass': sum(1 for c in checks if c['pass']),
        'n_fail': sum(1 for c in checks if not c['pass']),
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('SYNC: PASS %d / FAIL %d  ⇒ %s'
          % (res['n_pass'], res['n_fail'], OUT))
    return 0 if res['n_fail'] == 0 else 4


if __name__ == '__main__':
    sys.exit(main())
