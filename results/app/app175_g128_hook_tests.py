# -*- coding: utf-8 -*-
"""APP-175 §2 (G-128): pre-push hardening -- real-run positive/negative tests.

Reviewer §2:
  - Non-zero remote_sha that does not exist locally => **rc=2 block** (with a
    "run git fetch for that remote first" hint). Drop the `--not --remotes` fallback.
  - Tests:
      (1) commit already on origin/main, pushed to ANOTHER remote whose remote_sha
          is unknown => rc=2;
      (2) normal push => rc=0;
      (3) contains a violating file => rc=1.

Test data contains NO meeting text: the violating fixture is a self-authored probe
file under results/ that is not on the whitelist.

The three hooks (pre-commit / pre-push / commit-msg) and the guard are installed into
an isolated `--shared` clone, so the real repository and the real hooks are untouched.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
HOOKS_DIR = os.path.join(REPO, 'git_hooks')
GUARD_REL = os.path.join('results', 'app', 'app163_commit_guard.py')

RESULTS = []


def rec(name, ok, detail):
    RESULTS.append({'name': name, 'ok': bool(ok), 'detail': detail})
    print('[%s] %-56s %s' % ('PASS' if ok else 'FAIL', name, detail))
    return ok


def sh(cmd, cwd, stdin=None, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    r = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, env=e)
    return r.returncode, r.stdout.decode('utf-8', 'replace'), \
        r.stderr.decode('utf-8', 'replace')


SH = r'C:\Program Files\Git\bin\sh.exe'


def _sh_bin():
    if os.path.isfile(SH):
        return SH
    p = shutil.which('sh')
    if not p:
        raise RuntimeError('no sh (Git Bash)')
    return p


def install_hook_set(clone):
    for h in ('pre-commit', 'pre-push', 'commit-msg'):
        dst = os.path.join(clone, '.git', 'hooks', h)
        shutil.copy2(os.path.join(HOOKS_DIR, h), dst)
        os.chmod(dst, 0o755)
    dst_guard = os.path.join(clone, GUARD_REL)
    os.makedirs(os.path.dirname(dst_guard), exist_ok=True)
    shutil.copy2(os.path.join(REPO, GUARD_REL), dst_guard)


def run_hook(hook_path, cwd, stdin=None, env=None):
    return sh([_sh_bin(), hook_path], cwd, stdin=stdin, env=env)


def test_g128():
    tmp = tempfile.mkdtemp(prefix='app175_g128_')
    try:
        clone = os.path.join(tmp, 'clone')
        rc, out, err = sh(['git', 'clone', '--shared', REPO, clone], REPO)
        if rc != 0:
            return rec('g128. clone', False, err[:200])
        install_hook_set(clone)
        sh(['git', 'config', 'user.email', 'a@b.c'], clone)
        sh(['git', 'config', 'user.name', 'app175'], clone)

        # ---- build a clean commit (no results/ path) -------------------------
        probe = os.path.join(clone, 'app175_clean_probe.txt')
        with io.open(probe, 'w', encoding='utf-8', newline='\n') as f:
            f.write('app175 clean probe\n')
        sh(['git', 'add', '-f', 'app175_clean_probe.txt'], clone)
        rc, out, err = sh(['git', 'commit', '--no-verify', '-m',
                           'app175 clean commit'], clone)
        if rc != 0:
            return rec('g128. clean commit', False, err[:200])
        rc, out, err = sh(['git', 'rev-parse', 'HEAD'], clone)
        clean_sha = out.strip()
        rc, out, err = sh(['git', 'rev-parse', 'HEAD~1'], clone)
        clean_parent = out.strip()

        # ---- simulate "already on origin/main" --------------------------------
        # The clean commit is recorded as the origin/main tip (so the commit IS on
        # origin/main), and a SECOND remote ("other") is added whose tracking ref
        # is unknown locally.
        sh(['git', 'update-ref', 'refs/remotes/origin/main', clean_sha], clone)
        sh(['git', 'remote', 'add', 'other', 'https://example.invalid/other.git'],
           clone)
        # `other/main` tracking ref is deliberately NOT created => the remote_sha
        # git reports for `other/main` is unknown locally.

        hook = os.path.join(clone, '.git', 'hooks', 'pre-push')

        # ---- (1) commit already on origin/main, pushed to another remote -----
        # remote_sha for `other/main` is the all-zero value only when the branch
        # does not exist remotely; to model "unknown remote_sha" we feed a
        # non-zero sha that does not exist locally.
        unknown_remote_sha = 'a' * 40
        stdin = ('refs/heads/main %s refs/heads/main %s\n'
                 % (clean_sha, unknown_remote_sha)).encode('utf-8')
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        rec('g128. [1] remote_sha unknown locally => rc=2', rc == 2,
            'rc=%d (漏洞版本会是 0)' % rc)
        rec('g128. [1b] 提示 git fetch', ('fetch' in out or 'fetch' in err),
            ('有提示' if ('fetch' in out or 'fetch' in err) else '无提示'))

        # ---- (2) normal push => rc=0 ----------------------------------------
        stdin = ('refs/heads/main %s refs/heads/main %s\n'
                 % (clean_sha, clean_parent)).encode('utf-8')
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        rec('g128. [2] 正常推送（干净范围）=> rc=0', rc == 0, 'rc=%d' % rc)

        # ---- (3) violating file => rc=1 --------------------------------------
        d = os.path.join(clone, 'results', 'app')
        os.makedirs(d, exist_ok=True)
        with io.open(os.path.join(d, 'app175_violation_probe.py'), 'w',
                     encoding='utf-8', newline='\n') as f:
            f.write('# app175 probe: not registered in whitelist\n')
        sh(['git', 'add', '-f', 'results/app/app175_violation_probe.py'], clone)
        rc, out, err = sh(['git', 'commit', '--no-verify', '-m',
                           'app175 probe commit'], clone)
        if rc != 0:
            return rec('g128. violation commit', False, err[:200])
        rc, out, err = sh(['git', 'rev-parse', 'HEAD'], clone)
        bad_sha = out.strip()
        rc, out, err = sh(['git', 'rev-parse', 'HEAD~1'], clone)
        bad_parent = out.strip()
        stdin = ('refs/heads/main %s refs/heads/main %s\n'
                 % (bad_sha, bad_parent)).encode('utf-8')
        rc, out, err = run_hook(hook, clone, stdin=stdin)
        rec('g128. [3] 含违规文件 => rc=1', rc == 1, 'rc=%d' % rc)

        # ---- (4) the three hooks still block/allow as before ---------------
        # pre-commit with a violating file => rc != 0
        with io.open(os.path.join(d, 'app175_violation_probe2.py'), 'w',
                     encoding='utf-8', newline='\n') as f:
            f.write('# app175 probe 2: not registered in whitelist\n')
        sh(['git', 'add', '-f', 'results/app/app175_violation_probe2.py'], clone)
        rc, out, err = sh(['git', 'commit', '-m', 'app175 probe 2'], clone)
        rec('g128. [4] pre-commit 拦违规文件 => rc≠0', rc != 0, 'rc=%d' % rc)
        sh(['git', 'reset', '--hard', 'HEAD'], clone)

        # commit-msg with a clean message => rc=0
        msgf = os.path.join(clone, 'app175_msg.txt')
        with io.open(msgf, 'w', encoding='utf-8', newline='\n') as f:
            f.write('app175 clean message\n')
        hk = os.path.join(clone, '.git', 'hooks', 'commit-msg')
        rc, out, err = sh([_sh_bin(), hk, msgf], clone)
        rec('g128. [5] commit-msg 干净说明 => rc=0', rc == 0, 'rc=%d' % rc)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    print('=' * 78)
    print('APP-175 §2 (G-128) pre-push 收紧：真跑正反测试')
    print('=' * 78)
    try:
        test_g128()
    except Exception as e:
        rec('g128 exception', False, '%s: %s' % (type(e).__name__, e))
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
