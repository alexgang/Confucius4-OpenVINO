# -*- coding: utf-8 -*-
"""APP-175 §2 (G-128) counter-evidence: the new criteria must have discriminating power.

CE-A: restore the VULNERABLE guard (APP-173 fallback `--not --remotes`) in an isolated
      sandbox => the "remote_sha unknown => rc=2" case must FAIL (it would be rc=0).
CE-B: delete the `raise PushRangeError` branch => the same case must FAIL.

The real repository files are never modified: the sandbox is a `--shared` clone and the
guard under test is the sandbox copy.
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
GUARD_REL = os.path.join('results', 'app', 'app163_commit_guard.py')
# 🔴 APP-175 §2：长期回归测试已落在 `results/app/app175_g128_hook_tests.py`
#   （死会话把测试从 live_caption/ 挪到 results/app/ 供白名单登记，
#     但本反证脚本的路径没跟着改 ⇒ 2026-12-07 15:0x 实测 FileNotFoundError）。
TESTS = os.path.join(REPO, 'results', 'app', 'app175_g128_hook_tests.py')

OUT = os.path.join(REPO, 'status', 'app', 'app175_g128_counter_evidence.json')

results = []


def sh(cmd, cwd, stdin=None):
    r = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True)
    return r.returncode, r.stdout.decode('utf-8', 'replace'), \
        r.stderr.decode('utf-8', 'replace')


def build_sandbox(tmp):
    clone = os.path.join(tmp, 'clone')
    rc, out, err = sh(['git', 'clone', '--shared', REPO, clone], REPO)
    if rc != 0:
        raise RuntimeError('clone failed: %s' % err[:300])
    for h in ('pre-commit', 'pre-push', 'commit-msg'):
        dst = os.path.join(clone, '.git', 'hooks', h)
        shutil.copy2(os.path.join(REPO, 'git_hooks', h), dst)
        os.chmod(dst, 0o755)
    dst_guard = os.path.join(clone, GUARD_REL)
    os.makedirs(os.path.dirname(dst_guard), exist_ok=True)
    shutil.copy2(os.path.join(REPO, GUARD_REL), dst_guard)
    sh(['git', 'config', 'user.email', 'a@b.c'], clone)
    sh(['git', 'config', 'user.name', 'app175'], clone)
    return clone


NEW_ANCHOR = """        raise PushRangeError(
            'rev-list %s 失败（rc=%d）：本地不存在 remote_sha %s'
            % (' '.join(rng_args), rc, remote_sha))
"""

VULN_ANCHOR = """        rng_args = [local_sha, '--not', '--remotes']
        rc, out = run(['git', 'rev-list'] + rng_args)
        if rc != 0:
            raise PushRangeError(
                'rev-list 降级也失败（rc=%d）' % rc)
"""

NO_RAISE_ANCHOR = """        out = b''
"""


def _replace_guard(clone, new_text, old_text):
    p = os.path.join(clone, GUARD_REL)
    src = io.open(p, encoding='utf-8').read()
    if new_text not in src:
        raise RuntimeError('anchor not found in guard: %r' % new_text[:60])
    src = src.replace(new_text, old_text, 1)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(src)
    return True


def make_vulnerable(clone):
    """Put the guard back into the APP-173 form: fall back to `--not --remotes`."""
    return _replace_guard(clone, NEW_ANCHOR, VULN_ANCHOR)


def make_no_raise(clone):
    """Delete the raise => the error is swallowed and 0 commits are scanned."""
    return _replace_guard(clone, NEW_ANCHOR, NO_RAISE_ANCHOR)


def run_case(name, mutate, expect_rc):
    """Run the g128 test suite inside a sandbox clone, report the rc of case [1]."""
    tmp = tempfile.mkdtemp(prefix='app175_ce_')
    try:
        clone = build_sandbox(tmp)
        if mutate:
            mutate(clone)
        # run the test suite with REPO pointed at the sandbox clone
        src = io.open(TESTS, encoding='utf-8').read()
        src = src.replace("REPO = r'C:\\Users\\Trekker-PTL\\confucius4-openvino'",
                          "REPO = r'%s'" % clone)
        # the suite copies the guard from REPO -> sandbox; but the sandbox guard is
        # already the mutated one, so copy it over the suite's install step
        tpath = os.path.join(tmp, 'suite.py')
        io.open(tpath, 'w', encoding='utf-8', newline='\n').write(src)
        p = subprocess.run([sys.executable, tpath], capture_output=True, text=True,
                           cwd=tmp)
        out = p.stdout + p.stderr
        m = re.search(r"g128\. \[1\] remote_sha unknown locally => rc=2\s+rc=(\d+)", out)
        got = int(m.group(1)) if m else None
        ok = (got == expect_rc)
        results.append({'case': name, 'rc_of_case_1': got,
                        'expected_rc': expect_rc, 'ok': ok,
                        'suite_rc': p.returncode})
        print(('PASS ' if ok else 'FAIL ') + name +
              ' => case[1] rc=%s (expected %s)' % (got, expect_rc))
        for line in out.splitlines():
            if line.startswith('[FAIL]') or line.startswith('[PASS]'):
                print('     ' + line)
        return ok
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


print('=== baseline (fixed guard) ===')
run_case('CE0 基线：修复后的守卫 ⇒ case[1] rc=2', None, 2)
print()
print('=== counter-evidence ===')
run_case('CE-A 还原漏洞版（--not --remotes 兜底）⇒ case[1] rc≠2', make_vulnerable, 0)
run_case('CE-B 删掉 raise（吞掉错误）⇒ case[1] rc≠2', make_no_raise, 0)

with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps({'cases': results}, ensure_ascii=False, indent=2))

print()
bad = [r['case'] for r in results if not r['ok']]
if bad:
    print('*** GROUPS WITHOUT DISCRIMINATING POWER: %s ***' % bad)
    sys.exit(1)
print('ALL %d GROUPS HAVE DISCRIMINATING POWER' % len(results))
print('evidence ->', OUT)
