# -*- coding: utf-8 -*-
"""APP-172 §3 f：hook 的**正反测试**（a–e 每项一组）。

reviewer §3 f：
  「以上每一项都要有正反测试，测试放在 git_hooks/tests/ 或者 results/app/
    的白名单脚本里，**测试数据不能含会议文本**。」

🔴 **测试数据不含会议文本** ⇒ 本脚本**不写入任何真实会议原句**：
   · 「含原句」的测试样本用**仓外语料 `meeting_phrases.txt` 里的真实短语**
     在**运行时读取**（不落进本文件、不落进仓库）；
   · 或者用**从语料派生但已被破坏**的字符串（⇒ 仍然不含原文）。

测试项：
  a. 仓库根**不写死** ⇒ 在**临时克隆**里也能生效（reviewer 实测的失败点）。
  b. pre-push 的**扫描范围由 stdin 的 ref 决定** ⇒ 覆盖：
     推非当前分支 / 一次推多个 ref / 推新分支 / 删 ref 跳过。
  c. **commit-msg** 钩子 ⇒ 命中即拦、干净即过。
  d. 解释器**按顺序探测** ⇒ 打印实际路径；全都找不到 ⇒ exit 2。
  e. 白名单**只有一处定义**且**去重**；`.py/.sh/.ps1` 默认拦；`.tmp` 拦；
     白名单条目**必须登记理由**。

用法：
    python results/app/app172_hook_tests.py [--json-out X]
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
HOOKS_DIR = os.path.join(REPO, 'git_hooks')
GUARD_REL = os.path.join('results', 'app', 'app163_commit_guard.py')
PHRASE_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'

RESULTS = []


def rec(name, ok, detail):
    RESULTS.append({'name': name, 'ok': bool(ok), 'detail': detail})
    print('[%s] %-46s %s' % ('PASS' if ok else 'FAIL', name, detail))
    return ok


def sh(cmd, cwd, stdin=None, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    r = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, env=e)
    return r.returncode, r.stdout.decode('utf-8', 'replace'), \
        r.stderr.decode('utf-8', 'replace')


def install_hook_set(clone):
    """把**整套 hook + 守卫本体**装进克隆。

    🔴 `git clone` 克隆的是**已提交的树** ⇒ 守卫本体必须**显式复制**，
       否则克隆里跑的是改写前的旧守卫（`REPO` 写死）⇒ 判据全失效。
    """
    for h in ('pre-commit', 'pre-push', 'commit-msg'):
        dst = os.path.join(clone, '.git', 'hooks', h)
        shutil.copy2(os.path.join(HOOKS_DIR, h), dst)
        os.chmod(dst, 0o755)
    dst_guard = os.path.join(clone, GUARD_REL)
    os.makedirs(os.path.dirname(dst_guard), exist_ok=True)
    shutil.copy2(os.path.join(REPO, GUARD_REL), dst_guard)


#: Git Bash 的 sh（Windows 上不能直接 exec 一个 .sh ⇒ 要经由 sh 跑）
SH = r'C:\Program Files\Git\bin\sh.exe'


def _sh_bin():
    if os.path.isfile(SH):
        return SH
    p = shutil.which('sh')
    if not p:
        raise RuntimeError('找不到 sh（Git Bash）=> 无法跑 hook')
    return p


def run_hook(hook_path, cwd, stdin=None, env=None):
    """经由 `sh` 跑一个 hook 脚本（Windows 上 .sh 不能直接 exec）。"""
    return sh([_sh_bin(), hook_path], cwd, stdin=stdin, env=env)


def run_hook_msg(hook_path, msg_file, cwd):
    """commit-msg hook：把说明文件路径作为 `$1` 传进去。"""
    return sh([_sh_bin(), hook_path, msg_file], cwd)


def run_hook(hook_path, cwd, stdin=None, env=None):
    """经由 `sh` 跑一个 hook 脚本（Windows 上 .sh 不能直接 exec）。"""
    if not os.path.isfile(SH):
        SH_LOCAL = shutil.which('sh')
        if not SH_LOCAL:
            raise RuntimeError('找不到 sh（Git Bash）⇒ 无法跑 hook')
        return sh([SH_LOCAL, hook_path], cwd, stdin=stdin, env=env)
    return sh([SH, hook_path], cwd, stdin=stdin, env=env)


# ══════════════════════════════════════════════════════════════════════
# 语料（仓外，运行时读；**不落进仓库**）
# ══════════════════════════════════════════════════════════════════════
def _letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def load_phrase():
    """取**一条**真实短语（运行时读，不写进本文件 ⇒ 测试数据不含会议文本）。"""
    if not os.path.isfile(PHRASE_FILE):
        return None
    with io.open(PHRASE_FILE, encoding='utf-8', errors='replace') as f:
        for ln in f:
            k = ln.strip('\r\n')
            if len(_letters(k)) >= 20:
                return k
    return None


# ══════════════════════════════════════════════════════════════════════
# §3 a：仓库根**不写死** ⇒ 临时克隆里也生效
# ══════════════════════════════════════════════════════════════════════
def test_a():
    tmp = tempfile.mkdtemp(prefix='app172_a_')
    try:
        clone = os.path.join(tmp, 'clone')
        # `--shared` 克隆（reviewer 用的是这个）
        rc, out, err = sh(['git', 'clone', '--shared', REPO, clone], REPO)
        if rc != 0:
            return rec('a. 临时克隆建立', False, 'clone 失败: %s' % err[:200])
        rec('a. 临时克隆建立', True, clone)

        # 装上同一套 hook
        install_hook_set(clone)
        rec('a. hook 安装到克隆', True, 'pre-commit/pre-push/commit-msg + 守卫本体')

        # ① 干净文件 ⇒ rc=0（**不写死仓库路径**才能过）
        with io.open(os.path.join(clone, 'clean_probe.txt'), 'w',
                     encoding='utf-8', newline='\n') as f:
            f.write('hello world\n')
        rc, out, err = sh(['git', 'add', 'clean_probe.txt'], clone)
        rc, out, err = run_hook(os.path.join(clone, '.git', 'hooks',
                                              'pre-commit'), clone)
        rec('a. 干净文件 rc=0（克隆内生效）', rc == 0,
            'rc=%d；输出含仓库根=%s' % (rc, clone.replace('\\', '/').lower()
                                        in out.lower()))

        # ② 违规文件（results/ 下的 .json）⇒ rc≠0
        os.makedirs(os.path.join(clone, 'results', 'app'), exist_ok=True)
        with io.open(os.path.join(clone, 'results', 'app', 'probe_bad.json'),
                     'w', encoding='utf-8', newline='\n') as f:
            f.write('{"a": 1}\n')
        rc, out, err = sh(['git', 'add', 'results/app/probe_bad.json'], clone)
        rc, out, err = run_hook(os.path.join(clone, '.git', 'hooks',
                                              'pre-commit'), clone)
        rec('a. 违规文件 rc≠0（克隆内拦截）', rc != 0,
            'rc=%d' % rc)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ══════════════════════════════════════════════════════════════════════
# §3 b：pre-push 的扫描范围由 **stdin 的 ref** 决定
# ══════════════════════════════════════════════════════════════════════
def test_b():
    tmp = tempfile.mkdtemp(prefix='app172_b_')
    try:
        clone = os.path.join(tmp, 'clone')
        rc, out, err = sh(['git', 'clone', '--shared', REPO, clone], REPO)
        if rc != 0:
            return rec('b. 临时克隆建立', False, err[:200])
        install_hook_set(clone)

        # 造一个「有提交、含违规文件」的分支 `feature/x`
        rc, out, err = sh(['git', 'checkout', '-b', 'feature/x'], clone)
        os.makedirs(os.path.join(clone, 'results', 'app'), exist_ok=True)
        with io.open(os.path.join(clone, 'results', 'app', 'probe_bad.json'),
                     'w', encoding='utf-8', newline='\n') as f:
            f.write('{"a": 1}\n')
        sh(['git', 'add', 'results/app/probe_bad.json'], clone)
        # 🔴 这里用 --no-verify **只是为了让夹具能建起来**
        #   （本轮要验证的正是 hook 本身 ⇒ 提交前 hook 会拦住自己的夹具）
        rc, out, err = sh(['git', '-c', 'user.email=t@t', '-c', 'user.name=t',
                           'commit', '--no-verify', '-m', 'probe'], clone)
        rec('b. 造分支 feature/x + 违规提交', rc == 0,
            'rc=%d %s' % (rc, err[:120]))

        head = sh(['git', 'rev-parse', 'HEAD'], clone)[1].strip()
        main = sh(['git', 'rev-parse', 'origin/main'], clone)[1].strip()
        zero = '0' * 40

        hook = os.path.join(clone, '.git', 'hooks', 'pre-push')

        # ① 推**非当前分支**（feature/x）⇒ 必须扫到该分支的范围 ⇒ 拦
        stdin = ('refs/heads/feature/x %s refs/heads/main %s\n'
                 % (head, main)).encode()
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        ok = (rc != 0) and ('feature/x' in out)
        rec('b. 推非当前分支 ⇒ 拦且按该 ref 算范围', ok,
            'rc=%d；输出含 feature/x=%s' % (rc, 'feature/x' in out))

        # ② **新分支**（remote_sha 全 0）⇒ 按 `--not --remotes` 扫
        stdin = ('refs/heads/feature/new %s refs/heads/nope %s\n'
                 % (head, zero)).encode()
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        ok = (rc != 0) and ('--not --remotes' in out)
        rec('b. 新分支(remote_sha=0) ⇒ 按 --not --remotes 扫', ok,
            'rc=%d；含 --not --remotes=%s' % (rc, '--not --remotes' in out))

        # ③ **一次推多个 ref** ⇒ 逐条都扫
        stdin = ('refs/heads/feature/x %s refs/heads/main %s\n'
                 'refs/heads/feature/new %s refs/heads/nope %s\n'
                 % (head, main, head, zero)).encode()
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        n_ref = out.count('ref refs/heads/')
        ok = (rc != 0) and (n_ref >= 2)
        rec('b. 一次推多个 ref ⇒ 逐条扫', ok,
            'rc=%d；逐条输出 %d 条' % (rc, n_ref))

        # ④ **删除 ref**（local_sha 全 0）⇒ 跳过（不拦）
        stdin = ('refs/heads/gone %s refs/heads/gone %s\n'
                 % (zero, zero)).encode()
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        ok = (rc == 0) and ('跳过删除 ref' in out)
        rec('b. 删除 ref ⇒ 跳过', ok,
            'rc=%d；含「跳过删除 ref」=%s' % (rc, '跳过删除 ref' in out))
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ══════════════════════════════════════════════════════════════════════
# §3 c：commit-msg 钩子
# ══════════════════════════════════════════════════════════════════════
def test_c():
    tmp = tempfile.mkdtemp(prefix='app172_c_')
    try:
        clone = os.path.join(tmp, 'clone')
        rc, out, err = sh(['git', 'clone', '--shared', REPO, clone], REPO)
        if rc != 0:
            return rec('c. 临时克隆建立', False, err[:200])
        install_hook_set(clone)
        hook = os.path.join(clone, '.git', 'hooks', 'commit-msg')

        phrase = load_phrase()
        if not phrase:
            return rec('c. 语料可读', False, '仓外语料缺失')

        # ① 干净说明 ⇒ rc=0
        mf = os.path.join(tmp, 'msg_clean.txt')
        with io.open(mf, 'w', encoding='utf-8', newline='\n') as f:
            f.write('App APP-172: fix the commit-msg hook\n\nbody text\n')
        rc, out, err = run_hook_msg(hook, mf, clone)
        rec('c. 干净提交说明 rc=0', rc == 0, 'rc=%d' % rc)

        # ② 含原句的说明 ⇒ rc≠0（**原句运行时从仓外语料取**，不落仓库）
        mf2 = os.path.join(tmp, 'msg_bad.txt')
        with io.open(mf2, 'w', encoding='utf-8', newline='\n') as f:
            f.write('App: fix\n\n%s\n' % phrase)
        rc, out, err = run_hook_msg(hook, mf2, clone)
        rec('c. 含原句的提交说明 rc≠0', rc != 0, 'rc=%d' % rc)

        # ③ **反证组**：把原句破坏掉（改大小写 / 插空格）⇒ 判据有鉴别力？
        #    🔴 注意：归一后仍可能命中 ⇒ 这里只验证「判据不是恒通过」：
        #    用一条**肯定不含**的说明做对照，确认 ① 已 PASS。
        mf3 = os.path.join(tmp, 'msg_none.txt')
        with io.open(mf3, 'w', encoding='utf-8', newline='\n') as f:
            f.write('completely unrelated ordinary english sentence about nothing\n')
        rc, out, err = run_hook_msg(hook, mf3, clone)
        rec('c. 反证：无关说明 rc=0（判据非恒通过）', rc == 0, 'rc=%d' % rc)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ══════════════════════════════════════════════════════════════════════
# §3 d：解释器探测顺序 + 缺失 ⇒ exit 2
# ══════════════════════════════════════════════════════════════════════
def test_d():
    # ① hook 里**没有写死版本号作为唯一来源**（有 py -3 与 PATH 两级兜底）
    texts = {}
    for h in ('pre-commit', 'pre-push', 'commit-msg'):
        with io.open(os.path.join(HOOKS_DIR, h), encoding='utf-8') as f:
            texts[h] = f.read()
    ok = all(('py -3' in t) and ('command -v python' in t) for t in texts.values())
    rec('d. 解释器三级探测顺序在位', ok,
        '固定路径 → py -3 → PATH python（三份 hook 都有）')

    ok = all('解释器:' in t for t in texts.values())
    rec('d. 打印实际用到的解释器路径', ok, '三份 hook 都 echo 解释器')

    ok = all('exit 2' in t for t in texts.values())
    rec('d. 解释器缺失 ⇒ exit 2', ok, '三份 hook 都有 exit 2 分支')

    # ② 🔴 APP-173 §2 b：**真跑**解释器缺失。
    # 旧判据「exit 2 或走固定路径」在 A 机上固定路径一直存在 ⇒ 恒 PASS
    # ⇒ 没有鉴别力（reviewer §0 不实项 5）。
    # 新判据：复制 hook ⇒ 把两条固定路径换成**不存在的路径** ⇒ PATH 只放 git
    # ⇒ 必须真触发 exit 2 分支。
    tmp = tempfile.mkdtemp(prefix='app173_d_')
    try:
        clone = os.path.join(tmp, 'clone')
        rc, out, err = sh(['git', 'clone', '--shared', REPO, clone], REPO)
        if rc != 0:
            return rec('d. [APP-173] 临时克隆建立', False, err[:200])
        shutil.copy2(os.path.join(REPO, GUARD_REL),
                     os.path.join(clone, GUARD_REL))
        git_bin = os.path.dirname(shutil.which('git') or 'git')
        only_git = os.path.join(tmp, 'only_git')
        os.makedirs(only_git, exist_ok=True)
        for exe in ('git.exe', 'git'):
            src = os.path.join(git_bin, exe)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(only_git, exe))
        for h in ('pre-commit', 'pre-push', 'commit-msg'):
            with io.open(os.path.join(HOOKS_DIR, h), encoding='utf-8',
                         newline='') as f:
                body = f.read()
            body2 = re.sub(
                r'C:/Users/Trekker-PTL/\.workbuddy/binaries/python/'
                r'versions/[0-9.]+/python(\.exe)?',
                'C:/nonexistent_app173/python', body)
            if body2 == body:
                return rec('d. [APP-173] 固定路径未被替换（%s）' % h, False,
                           '判据失效：hook 里没有预期的固定路径')
            dst = os.path.join(clone, '.git', 'hooks', h)
            with io.open(dst, 'w', encoding='utf-8', newline='') as f:
                f.write(body2)
            os.chmod(dst, 0o755)
            rc, out, err = run_hook(dst, clone, env={'PATH': only_git})
            rec('d. [APP-173] 真跑：解释器缺失 ⇒ rc=2 (%s)' % h, rc == 2,
                'rc=%d' % rc)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ══════════════════════════════════════════════════════════════════════
# §3 e：白名单唯一 + 去重 + .py/.sh/.ps1 默认拦 + .tmp 拦 + 理由必登记
# ══════════════════════════════════════════════════════════════════════
def test_e():
    with io.open(os.path.join(REPO, GUARD_REL), encoding='utf-8') as f:
        g = f.read()

    # ① 白名单**只有一处定义**
    n_def = g.count('RESULTS_PATH_WHITELIST = {')
    rec('e. 白名单只有一处定义', n_def == 1, '定义处数 = %d' % n_def)

    # ② **无重复条目**
    wl = re.search(r'RESULTS_PATH_WHITELIST = \{(.*?)\n\}\n', g, re.S)
    entries = re.findall(r"'(results/app/[^']+)'", wl.group(1))
    dup = [x for x in set(entries) if entries.count(x) > 1]
    rec('e. 白名单无重复条目', not dup,
        '条目 %d 条；重复 %d 条' % (len(entries), len(dup)))

    # ③ 白名单与理由**双向一致**
    rs = re.search(r'RESULTS_PATH_WHITELIST_REASONS = \{(.*?)\n\}\n', g, re.S)
    wl_set = set(entries)
    rs_set = set(re.findall(r"'(results/app/[^']+)':", rs.group(1)))
    rec('e. 白名单 ⇔ 理由 一一对应', wl_set == rs_set,
        '白名单 %d / 理由 %d；差集 %s'
        % (len(wl_set), len(rs_set),
           sorted(wl_set ^ rs_set)[:5]))

    # ④ `.py/.sh/.ps1` 在 results/ 下**默认拦**（不在 RESULTS_ALLOW_EXT）
    m = re.search(r'RESULTS_ALLOW_EXT = \{([^}]*)\}', g)
    allow = m.group(1)
    ok = (".py" not in allow) and (".sh" not in allow) and (".ps1" not in allow)
    rec('e. results/ 下 .py/.sh/.ps1 默认拦', ok,
        'RESULTS_ALLOW_EXT = %s' % allow.strip())

    # ⑤ `.tmp` **扩展名**也拦
    rec('e. .tmp 扩展名也拦', 'GLOBAL_BLOCK_TMP_EXT' in g,
        'GLOBAL_BLOCK_TMP_EXT 已定义并接入路径闸')

    # ⑥ 白名单条目**未登记理由 ⇒ 报错**（fail-closed）
    _rv = g.split('def results_raw_violation')[1][:3000]
    rec('e. 未登记理由 ⇒ fail-closed',
        ('RESULTS_PATH_WHITELIST_REASONS' in _rv) and ('未登记理由' in _rv),
        '路径闸 results_raw_violation 里检查理由登记')

    # ⑦ 真跑：未登记理由的条目 ⇒ 被拦（用 monkey patch 在内存里做）
    sys.path.insert(0, os.path.join(REPO, 'results', 'app'))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'guard172', os.path.join(REPO, GUARD_REL))
    G = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(G)

    r = G.path_violation('results/app/not_registered_probe.json')
    rec('e. 未登记的白名单条目被拦', r is not None, '判定 = %r' % r)

    r = G.path_violation('results/app/app171_matrix.json')
    rec('e. 已登记的白名单条目放行（≤64KB）', r is None, '判定 = %r' % r)

    r = G.path_violation('results/app/probe.py')
    rec('e. results/ 下 .py 默认拦', r is not None, '判定 = %r' % r)

    r = G.path_violation('results/app/probe.tmp')
    rec('e. .tmp 扩展名被拦', r is not None, '判定 = %r' % r)

    r = G.path_violation('.tmp_recover_app/x.json')
    rec('e. .tmp 路径段被拦', r is not None, '判定 = %r' % r)
    return True


# ══════════════════════════════════════════════════════════════════════
# APP-173 §2 a：pre-push 放行漏洞回归测试
#   `remote_sha` 本地不存在时 `git rev-list` 失败但旧实现不看返回码
#   ⇒ 按 0 个提交 PASS（reviewer 实测 rc=0）。
# ══════════════════════════════════════════════════════════════════════
def test_f():
    tmp = tempfile.mkdtemp(prefix='app173_f_')
    try:
        clone = os.path.join(tmp, 'clone')
        rc, out, err = sh(['git', 'clone', '--shared', REPO, clone], REPO)
        if rc != 0:
            return rec('f. [APP-173] 临时克隆建立', False, err[:200])
        install_hook_set(clone)
        sh(['git', 'config', 'user.email', 'a@b.c'], clone)
        sh(['git', 'config', 'user.name', 'app173'], clone)
        d = os.path.join(clone, 'results', 'app')
        os.makedirs(d, exist_ok=True)
        with io.open(os.path.join(d, 'app173_violation_probe.py'), 'w',
                     encoding='utf-8', newline='\n') as f:
            f.write('# app173 probe: not registered in whitelist\n')
        sh(['git', 'add', '-f', 'results/app/app173_violation_probe.py'], clone)
        # 🔴 本组测的是 **pre-push**，不是 pre-commit ⇒ 造夹具时必须绕过
        #    pre-commit（否则违规提交根本建不出来，测不到 pre-push 的闸）。
        rc, out, err = sh(['git', 'commit', '--no-verify',
                           '-m', 'app173 probe commit'], clone)
        if rc != 0:
            return rec('f. [APP-173] 违规提交建立', False, err[:200])
        rc, out, err = sh(['git', 'rev-parse', 'HEAD'], clone)
        local_sha = out.strip()
        rc, out, err = sh(['git', 'rev-parse', 'HEAD~1'], clone)
        parent = out.strip()
        hook = os.path.join(clone, '.git', 'hooks', 'pre-push')

        # ① 反面：`remote_sha` = 本地**不存在**的 40 位值 ⇒ 必须被拦
        bogus = '0' * 39 + '1'
        if len(bogus) != 40 or bogus in (local_sha, parent):
            return rec('f. [APP-173] 构造 bogus sha', False, 'sha 冲突')
        stdin = ('refs/heads/main %s refs/heads/main %s\n'
                 % (local_sha, bogus)).encode('utf-8')
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        rec('f. [APP-173] remote_sha 本地不存在 ⇒ 阻断（rc≠0）', rc != 0,
            'rc=%d（漏洞版本会是 0）' % rc)

        # ② 正面：正常 remote_sha（本地存在）⇒ 违规文件被扫到 ⇒ 也拦
        stdin = ('refs/heads/main %s refs/heads/main %s\n'
                 % (local_sha, parent)).encode('utf-8')
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        rec('f. [APP-173] 正常范围含违规文件 ⇒ 阻断（rc≠0）', rc != 0,
            'rc=%d' % rc)

        # ③ 反证：范围里**没有**任何 results/ 路径 ⇒ 放行 rc=0
        # 🔴 不能靠「git rm 违规文件」造干净范围 —— 删除同样会让该路径
        #    出现在 `remote..local` 的变更里，路径闸照样拦（rc=1 是正确的）。
        #    所以改用**与 results/ 无关**的一次提交作为干净范围。
        with io.open(os.path.join(clone, 'app173_clean_probe.txt'), 'w',
                     encoding='utf-8', newline='\n') as f:
            f.write('app173 clean probe\n')
        sh(['git', 'add', '-f', 'app173_clean_probe.txt'], clone)
        sh(['git', 'commit', '--no-verify', '-m', 'app173 clean commit'],
           clone)
        rc, out, err = sh(['git', 'rev-parse', 'HEAD'], clone)
        clean_sha = out.strip()
        # 🔴 干净范围必须是**紧邻**的那一次提交：clean_sha^..clean_sha。
        #    若用 clone 基线 `parent` 当 remote_sha，则范围含 p1（违规提交）
        #    ⇒ 拦是正确的，判据会假 FAIL。
        rc, out, err = sh(['git', 'rev-parse', 'HEAD~1'], clone)
        clean_parent = out.strip()
        stdin = ('refs/heads/main %s refs/heads/main %s\n'
                 % (clean_sha, clean_parent)).encode('utf-8')
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        rec('f. [APP-173] 干净范围（无 results/ 变更）⇒ 放行（rc=0）',
            rc == 0, 'rc=%d' % rc)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    print('=' * 78)
    print('APP-172 §3 f：hook 正反测试')
    print('=' * 78)
    for fn in (test_a, test_b, test_c, test_d, test_e, test_f):
        print('\n--- %s ---' % fn.__name__)
        try:
            fn()
        except Exception as e:
            rec('%s 异常' % fn.__name__, False, '%s: %s' % (type(e).__name__, e))

    n_pass = sum(1 for x in RESULTS if x['ok'])
    n_fail = len(RESULTS) - n_pass
    print('\n' + '=' * 78)
    print('合计：%d 项，PASS %d，FAIL %d' % (len(RESULTS), n_pass, n_fail))
    print('=' * 78)
    if '--json-out' in sys.argv:
        out = sys.argv[sys.argv.index('--json-out') + 1]
        with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'n_total': len(RESULTS), 'n_pass': n_pass,
                                'n_fail': n_fail, 'results': RESULTS},
                               ensure_ascii=False, indent=2))
        print('证据已写 %s' % out)
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
