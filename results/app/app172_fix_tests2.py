# -*- coding: utf-8 -*-
"""APP-172 §3 f：修正 `app172_hook_tests.py` 的**第二处实测缺陷**。

🔴 **实测根因**：`git clone --shared` 克隆的是**已提交的树**（不是工作树）
⇒ 克隆里的 `results/app/app163_commit_guard.py` 是**改写前的旧版**
   （`REPO` 仍写死）⇒ 克隆里 hook 调的是旧守卫 ⇒ 判据全失效。

⇒ 修法：装 hook 时**把守卫本体也装进克隆**（这才是 reviewer 说的
   「在临时克隆里装上同一套 hook」的完整含义：hook + 守卫本体）。

（本文件只改这一处；其余测试逻辑不动。）
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, 'app172_hook_tests.py')

t = io.open(P, encoding='utf-8', newline='').read()
orig = len(t)

OLD = """        for h in ('pre-commit', 'pre-push', 'commit-msg'):
            src = os.path.join(HOOKS_DIR, h)
            dst = os.path.join(clone, '.git', 'hooks', h)
            shutil.copy2(src, dst)
            os.chmod(dst, 0o755)
        rec('a. hook 安装到克隆', True, 'pre-commit/pre-push/commit-msg')"""
NEW = """        install_hook_set(clone)
        rec('a. hook 安装到克隆', True, 'pre-commit/pre-push/commit-msg + 守卫本体')"""

OLD2 = """        for h in ('pre-commit', 'pre-push', 'commit-msg'):
            dst = os.path.join(clone, '.git', 'hooks', h)
            shutil.copy2(os.path.join(HOOKS_DIR, h), dst)
            os.chmod(dst, 0o755)

        # 造一个「有提交、含违规文件」的分支 `feature/x`"""
NEW2 = """        install_hook_set(clone)

        # 造一个「有提交、含违规文件」的分支 `feature/x`"""

OLD3 = """        for h in ('pre-commit', 'pre-push', 'commit-msg'):
            dst = os.path.join(clone, '.git', 'hooks', h)
            shutil.copy2(os.path.join(HOOKS_DIR, h), dst)
            os.chmod(dst, 0o755)
        hook = os.path.join(clone, '.git', 'hooks', 'commit-msg')"""
NEW3 = """        install_hook_set(clone)
        hook = os.path.join(clone, '.git', 'hooks', 'commit-msg')"""

OLD4 = """        dst = os.path.join(clone, '.git', 'hooks', 'pre-commit')
        shutil.copy2(os.path.join(HOOKS_DIR, 'pre-commit'), dst)
        os.chmod(dst, 0o755)"""
NEW4 = """        dst = os.path.join(clone, '.git', 'hooks', 'pre-commit')
        shutil.copy2(os.path.join(HOOKS_DIR, 'pre-commit'), dst)
        os.chmod(dst, 0o755)
        # 守卫本体也要装（§3 a 的真判据：克隆里不能写死仓库路径）
        shutil.copy2(os.path.join(REPO, GUARD_REL),
                     os.path.join(clone, GUARD_REL))"""

HELPER = """def install_hook_set(clone):
    \"\"\"把**整套 hook + 守卫本体**装进克隆。

    🔴 `git clone` 克隆的是**已提交的树** ⇒ 守卫本体必须**显式复制**，
       否则克隆里跑的是改写前的旧守卫（`REPO` 写死）⇒ 判据全失效。
    \"\"\"
    for h in ('pre-commit', 'pre-push', 'commit-msg'):
        dst = os.path.join(clone, '.git', 'hooks', h)
        shutil.copy2(os.path.join(HOOKS_DIR, h), dst)
        os.chmod(dst, 0o755)
    dst_guard = os.path.join(clone, GUARD_REL)
    os.makedirs(os.path.dirname(dst_guard), exist_ok=True)
    shutil.copy2(os.path.join(REPO, GUARD_REL), dst_guard)


#: Git Bash 的 sh（Windows 上不能直接 exec 一个 .sh ⇒ 要经由 sh 跑）"""

REPL = [(OLD, NEW, 'a-install'),
        (OLD2, NEW2, 'b-install'),
        (OLD3, NEW3, 'c-install'),
        (OLD4, NEW4, 'd-guard'),
        ("""#: Git Bash 的 sh（Windows 上不能直接 exec 一个 .sh ⇒ 要经由 sh 跑）""",
         HELPER, 'helper')]

for old, new, label in REPL:
    n = t.count(old)
    if n != 1:
        print('[FAIL] 锚点 %s 命中 %d 次（应为 1）⇒ 零改动' % (label, n))
        sys.exit(1)

for old, new, _label in REPL:
    t = t.replace(old, new, 1)

assert 'def install_hook_set(' in t
assert 'install_hook_set(clone)' in t

import ast
ast.parse(t)

print('[app172_fix_tests2] %d B → %d B' % (orig, len(t)))
tmp = P + '.tmp'
with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(t)
os.replace(tmp, P)
print('[app172_fix_tests2] 已写 %s' % P)
