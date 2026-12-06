# -*- coding: utf-8 -*-
"""APP-172 §3 b：**修掉 `rev-list` 的参数拼接真缺陷**。

## 实测根因（本轮真的跑出来的）

`git rev-list` 的 revision 列表里，`--not` 是一个**独立参数**，
不能和前面的 revision 粘成一个字符串：

    git rev-list "SHA --not --remotes"     ❌ fatal: ambiguous argument
    git rev-list SHA --not --remotes       ✅

⇒ `push_entries_by_ref()` 里
  `rng = '%s --not --remotes' % local_sha`
  拼成了一个字符串 ⇒ `subprocess.run(['git','rev-list', rng])`
  ⇒ **新分支永远扫到 0 个提交** ⇒ 闸门对新分支**完全失效**。

🔴 这正是 reviewer §3 b 点名的场景（「推新分支」）⇒ **必须实跑验证**。

本脚本：
  ① 把 `push_entries_by_ref()` 改成**传参数列表**（`[local_sha, '--not',
     '--remotes']`），而不是拼字符串；
  ② 把 `commit_messages_range()` 同样改成参数列表（`git log` 也一样）；
  ③ `main()` 里打印的 `rng` 字符串**只用于显示**，不影响实际调用；
  ④ 落盘前跑**真不变量**：`git rev-list <sha> --not --remotes` 在临时克隆里
     真的能返回提交 ⇒ 判据有鉴别力；
  ⑤ 落盘用临时文件 + `os.replace`。
"""
import io
import os
import subprocess
import sys
import tempfile

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GUARD = os.path.join(REPO, 'results', 'app', 'app163_commit_guard.py')

src = io.open(GUARD, encoding='utf-8', newline='').read()
orig = len(src)
assert '\r\n' not in src

REPL = [
    # ── push_entries_by_ref：参数列表 ────────────────────────
    ("""    if remote_sha == ZERO:
        rng = '%s --not --remotes' % local_sha
    else:
        rng = '%s..%s' % (remote_sha, local_sha)
    rc, out = run(['git', 'rev-list', rng])""",
     """    if remote_sha == ZERO:
        # 🔴 APP-172 §3 b：`--not` 必须是**独立参数**（不能拼进一个字符串）
        rng_args = [local_sha, '--not', '--remotes']
    else:
        rng_args = ['%s..%s' % (remote_sha, local_sha)]
    rc, out = run(['git', 'rev-list'] + rng_args)""",
     'push_entries_by_ref'),

    # ── commit_messages_range：参数列表 ───────────────────────
    ("""def commit_messages_range(rng):
    \"\"\"扫描**指定范围**内的 commit message（§3 b/c 共用）。\"\"\"
    rc, out = run(['git', 'log', '--format=%H%x00%B%x00', rng])""",
     """def commit_messages_range(rng_args):
    \"\"\"扫描**指定范围**内的 commit message（§3 b/c 共用）。

    🔴 `rng_args` 必须是**参数列表**（`--not` 是独立参数）。
    \"\"\"
    rc, out = run(['git', 'log', '--format=%H%x00%B%x00'] + list(rng_args))""",
     'commit_messages_range'),

    # ── main()：把 rng 字符串改成 rng_args 列表 ─────────────
    ("""            commits, items3 = push_entries_by_ref(lsha, rsha)
            rng = ('%s --not --remotes' % lsha) if rsha == '0' * 40 \\
                else ('%s..%s' % (rsha, lsha))
            print('[commit_guard] ref %s → %s ＝ %d 提交 / %d blob'
                  % (lref, rng, len(commits), len(items3)))
            for c8, msg in commit_messages_range(rng):""",
     """            commits, items3 = push_entries_by_ref(lsha, rsha)
            rng_args = ([lsha, '--not', '--remotes'] if rsha == '0' * 40
                        else ['%s..%s' % (rsha, lsha)])
            rng_show = ' '.join(rng_args)
            print('[commit_guard] ref %s → %s ＝ %d 提交 / %d blob'
                  % (lref, rng_show, len(commits), len(items3)))
            for c8, msg in commit_messages_range(rng_args):""",
     'main-rng'),
]

for old, new, label in REPL:
    n = src.count(old)
    if n != 1:
        print('[FAIL] 锚点 %s 命中 %d 次（应为 1）⇒ 零改动' % (label, n))
        sys.exit(1)

for old, new, _label in REPL:
    src = src.replace(old, new, 1)

assert "'git', 'rev-list'] + rng_args" in src
assert "'git', 'log', '--format=%H%x00%B%x00'] + list(rng_args)" in src
assert '\r\n' not in src

import ast
ast.parse(src)

# ── 真不变量：参数列表写法在真 git 上有效，字符串写法无效 ──────────
tmp = tempfile.mkdtemp(prefix='app172_rl_')
try:
    clone = os.path.join(tmp, 'clone')
    r = subprocess.run(['git', 'clone', '--shared', REPO, clone],
                       capture_output=True)
    assert r.returncode == 0, r.stderr[:300]
    subprocess.run(['git', 'checkout', '-b', 'feature/probe'], cwd=clone,
                   capture_output=True)
    os.makedirs(os.path.join(clone, 'results', 'app'), exist_ok=True)
    with io.open(os.path.join(clone, 'results', 'app', 'p.json'), 'w',
                 encoding='utf-8') as f:
        f.write('{"x":1}\n')
    subprocess.run(['git', 'add', '-A'], cwd=clone, capture_output=True)
    subprocess.run(['git', '-c', 'user.email=t@t', '-c', 'user.name=t',
                    'commit', '--no-verify', '-m', 'p'], cwd=clone,
                   capture_output=True)
    sha = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=clone,
                         capture_output=True).stdout.decode().strip()

    r_ok = subprocess.run(['git', 'rev-list', sha, '--not', '--remotes'],
                          cwd=clone, capture_output=True)
    n_ok = len([x for x in r_ok.stdout.decode().split('\n') if x.strip()])
    r_bad = subprocess.run(['git', 'rev-list', '%s --not --remotes' % sha],
                           cwd=clone, capture_output=True)
    print('[app172_fix_guard] rev-list 参数列表 ⇒ %d 个提交（rc=%d）'
          % (n_ok, r_ok.returncode))
    print('[app172_fix_guard] rev-list 字符串写法 ⇒ rc=%d（预期非 0）'
          % r_bad.returncode)
    assert r_ok.returncode == 0 and n_ok >= 1, '参数列表写法无效'
    assert r_bad.returncode != 0, '字符串写法竟然有效 ⇒ 前提不成立'
finally:
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)

print('[app172_fix_guard] 原 %d B → 新 %d B' % (orig, len(src)))
tmpf = GUARD + '.app172.tmp'
with io.open(tmpf, 'w', encoding='utf-8', newline='\n') as f:
    f.write(src)
os.replace(tmpf, GUARD)
print('[app172_fix_guard] 已写 %s' % GUARD)
