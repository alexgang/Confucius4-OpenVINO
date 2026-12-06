# -*- coding: utf-8 -*-
"""APP-172 §3 f：修正 `app172_hook_tests.py` 的三处实测缺陷。

① Windows 上**不能直接 exec 一个 .sh**（WinError 193）⇒ 所有 hook 调用
   必须经由 Git Bash 的 `sh`。
② 造夹具的提交会被**自己的 pre-commit** 拦住 ⇒ 用 `--no-verify`
   （**只用于建夹具**，本轮要验证的正是 hook 本身）。
③ commit-msg hook 的说明文件路径是 **`$1`** ⇒ 要作为参数传。
④ e 项断言切错了片段（切在函数名之前）⇒ 改切函数体。
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, 'app172_hook_tests.py')

t = io.open(P, encoding='utf-8', newline='').read()
orig = len(t)

REPL = []


def rep(old, new, label):
    REPL.append((old, new, label))


rep("""        rc, out, err = sh([os.path.join(clone, '.git', 'hooks', 'pre-commit')],
                          clone)
        rec('a. 干净文件 rc=0（克隆内生效）', rc == 0,""",
    """        rc, out, err = run_hook(os.path.join(clone, '.git', 'hooks',
                                              'pre-commit'), clone)
        rec('a. 干净文件 rc=0（克隆内生效）', rc == 0,""", 'a-clean')

rep("""        rc, out, err = sh([os.path.join(clone, '.git', 'hooks', 'pre-commit')],
                          clone)
        rec('a. 违规文件 rc≠0（克隆内拦截）', rc != 0,""",
    """        rc, out, err = run_hook(os.path.join(clone, '.git', 'hooks',
                                              'pre-commit'), clone)
        rec('a. 违规文件 rc≠0（克隆内拦截）', rc != 0,""", 'a-bad')

rep("""        rc, out, err = sh([hook], clone, stdin=stdin)
        ok = (rc != 0) and ('feature/x' in out)""",
    """        rc, out, err = run_hook(hook, clone, stdin=stdin)
        ok = (rc != 0) and ('feature/x' in out)""", 'b-branch')

rep("""        rc, out, err = sh([hook], clone, stdin=stdin)
        ok = (rc != 0) and ('--not --remotes' in out)""",
    """        rc, out, err = run_hook(hook, clone, stdin=stdin)
        ok = (rc != 0) and ('--not --remotes' in out)""", 'b-newbranch')

rep("""        rc, out, err = sh([hook], clone, stdin=stdin)
        n_ref = out.count('ref refs/heads/')""",
    """        rc, out, err = run_hook(hook, clone, stdin=stdin)
        n_ref = out.count('ref refs/heads/')""", 'b-multiref')

rep("""        rc, out, err = sh([hook], clone, stdin=stdin)
        ok = (rc == 0) and ('跳过删除 ref' in out)""",
    """        rc, out, err = run_hook(hook, clone, stdin=stdin)
        ok = (rc == 0) and ('跳过删除 ref' in out)""", 'b-delref')

rep("""        rc, out, err = sh([hook, mf], clone)""",
    """        rc, out, err = run_hook_msg(hook, mf, clone)""", 'c-clean')

rep("""        rc, out, err = sh([hook, mf2], clone)""",
    """        rc, out, err = run_hook_msg(hook, mf2, clone)""", 'c-bad')

rep("""        rc, out, err = sh([hook, mf3], clone)""",
    """        rc, out, err = run_hook_msg(hook, mf3, clone)""", 'c-counter')

rep("""        rc, out, err = sh([dst], clone, env=env)""",
    """        rc, out, err = run_hook(dst, clone, env=env)""", 'd-empty-path')

rep("""        rc, out, err = sh(['git', '-c', 'user.email=t@t', '-c', 'user.name=t',
                           'commit', '-m', 'probe'], clone)""",
    """        # 🔴 这里用 --no-verify **只是为了让夹具能建起来**
        #   （本轮要验证的正是 hook 本身 ⇒ 提交前 hook 会拦住自己的夹具）
        rc, out, err = sh(['git', '-c', 'user.email=t@t', '-c', 'user.name=t',
                           'commit', '--no-verify', '-m', 'probe'], clone)""",
    'b-fixture-commit')

rep("""    rec('e. 未登记理由 ⇒ fail-closed',
        'RESULTS_PATH_WHITELIST_REASONS' in g.split('def results_raw_violation')[1][:2000],
        '路径闸里检查理由登记')""",
    """    _rv = g.split('def results_raw_violation')[1][:3000]
    rec('e. 未登记理由 ⇒ fail-closed',
        ('RESULTS_PATH_WHITELIST_REASONS' in _rv) and ('未登记理由' in _rv),
        '路径闸 results_raw_violation 里检查理由登记')""", 'e-reason-assert')

# 插入 run_hook / run_hook_msg 辅助函数
rep("""#: Git Bash 的 sh（Windows 上不能直接 exec 一个 .sh ⇒ 要经由 sh 跑）
SH = r'C:\\Program Files\\Git\\bin\\sh.exe'""",
    """#: Git Bash 的 sh（Windows 上不能直接 exec 一个 .sh ⇒ 要经由 sh 跑）
SH = r'C:\\Program Files\\Git\\bin\\sh.exe'


def _sh_bin():
    if os.path.isfile(SH):
        return SH
    p = shutil.which('sh')
    if not p:
        raise RuntimeError('找不到 sh（Git Bash）=> 无法跑 hook')
    return p


def run_hook(hook_path, cwd, stdin=None, env=None):
    \"\"\"经由 `sh` 跑一个 hook 脚本（Windows 上 .sh 不能直接 exec）。\"\"\"
    return sh([_sh_bin(), hook_path], cwd, stdin=stdin, env=env)


def run_hook_msg(hook_path, msg_file, cwd):
    \"\"\"commit-msg hook：把说明文件路径作为 `$1` 传进去。\"\"\"
    return sh([_sh_bin(), hook_path, msg_file], cwd)""", 'helpers')

# ── 落盘前：全部锚点必须唯一命中 ─────────────────────────────
for old, new, label in REPL:
    n = t.count(old)
    if n != 1:
        print('[FAIL] 锚点 %s 命中 %d 次（应为 1）⇒ 零改动' % (label, n))
        sys.exit(1)

for old, new, _label in REPL:
    t = t.replace(old, new, 1)

assert 'def run_hook(' in t
assert 'def run_hook_msg(' in t
assert t.count('sh([hook, mf') == 0

import ast
ast.parse(t)

print('[app172_fix_tests] %d B → %d B' % (orig, len(t)))
tmp = P + '.tmp'
with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(t)
os.replace(tmp, P)
print('[app172_fix_tests] 已写 %s' % P)
