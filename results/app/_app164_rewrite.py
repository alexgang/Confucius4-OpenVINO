# -*- coding: utf-8 -*-
"""APP-164 §2 —— 第二次**历史改写**的执行器（独立 clone 内改写 → 验收 → 强推 main）。

分步执行（每步一个子命令，便于中途核查）：
  preflight : 记录 HEAD / ls-remote（main 与 live-dub-ext）/ 分支清单
  clone     : 建独立 clone（只带 main ⇒ live-dub-ext 结构上不参与）
  filter    : 在 clone 里跑 git-filter-repo（file-info 定点脱敏 + commit 脱敏）
  verify    : 验收 13 项（命中 0 / GT 文件不存在 / 只动目标路径 / 产品代码零改动 …）
  push      : --force-with-lease 只推 refs/heads/main

🔴 纪律：
  · 只推 main，**不推 live-dub-ext**（它不在 clone 里，且用 lease 锁住 main 的旧值）；
  · 不 force-with-lease 之外的强推；
  · 验收不过 ⇒ **不推**。
"""
import io
import json
import os
import subprocess
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
CLONE = r'C:\Users\Trekker-PTL\app164_rewrite_clone'
GITHUB = 'ssh://git@ssh.github.com:443/alexgang/Confucius4-OpenVINO.git'
EVID = os.path.join(REPO, 'results', 'app', 'app164_rewrite.json')
LIB = os.path.join(REPO, 'results', 'app')
CB_FILEINFO = os.path.join(LIB, '_app164_fileinfo_callback.py')
CB_COMMIT = os.path.join(LIB, '_app164_commit_callback.py')
ALLOW_FILE = os.path.join(LIB, 'app164_scrub_paths.json')
DEL_FILE = os.path.join(LIB, 'app164_invert_paths.json')
REP_FILE = os.path.join(LIB, 'app164_scrub_only_paths.json')
CMD_FILE = os.path.join(LIB, 'app164_filter_cmd.json')

sys.path.insert(0, LIB)


def run(args, cwd, check=True, timeout=3600):
    p = subprocess.run(args, cwd=cwd, capture_output=True, check=False,
                       timeout=timeout)
    if check and p.returncode != 0:
        raise RuntimeError('命令失败 rc=%d: %s\n%s\n%s'
                           % (p.returncode, ' '.join(args),
                              p.stdout.decode('utf-8', 'replace')[-2000:],
                              p.stderr.decode('utf-8', 'replace')[-2000:]))
    return p


def git(args, cwd=REPO, check=True):
    return run(['git'] + args, cwd, check=check)


def jout(obj, path):
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1))


def load_evidence():
    if os.path.isfile(EVID):
        with io.open(EVID, encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_evidence(ev):
    jout(ev, EVID)


def cmd_preflight(ev):
    head = git(['rev-parse', 'HEAD']).stdout.decode().strip()
    branches = git(['for-each-ref', '--format=%(refname) %(objectname)',
                    'refs/heads', 'refs/remotes']).stdout.decode(
                        'utf-8', 'replace')
    ls = git(['ls-remote', 'origin', 'refs/heads/main',
              'refs/heads/live-dub-ext', 'refs/heads/claude-clone'],
             check=False).stdout.decode('utf-8', 'replace')
    ev['preflight'] = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'head': head,
        'branches': branches.splitlines(),
        'ls_remote': [x for x in ls.splitlines() if x.strip()],
        'worktree_dirty': bool(git(['status', '--porcelain'],
                                    check=False).stdout.decode(
                                        'utf-8', 'replace').strip()),
    }
    save_evidence(ev)
    print(json.dumps(ev['preflight'], ensure_ascii=False, indent=1))
    return 0


def cmd_clone(ev):
    if os.path.isdir(CLONE):
        raise RuntimeError('clone 目录已存在：%s（不覆盖，先人工确认）' % CLONE)
    p = run(['git', 'clone', '--no-hardlinks', '--single-branch',
             '--branch', 'main', REPO, CLONE], os.path.dirname(CLONE))
    refs = run(['git', 'for-each-ref', '--format=%(refname)',
                'refs/heads'], CLONE).stdout.decode('utf-8', 'replace')
    ev['clone'] = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'path': CLONE,
        'refs_heads': refs.splitlines(),
        'head': run(['git', 'rev-parse', 'HEAD'], CLONE).stdout.decode().strip(),
        'n_commits': len(run(['git', 'rev-list', 'main'], CLONE)
                         .stdout.decode().split()),
    }
    save_evidence(ev)
    print(json.dumps(ev['clone'], ensure_ascii=False, indent=1))
    return 0


def cmd_filter(ev):
    allow = json.load(io.open(ALLOW_FILE, encoding='utf-8'))
    t0 = time.time()
    # 🔴 两条腿（APP-164 §2）：
    #   ① DEL（纯原始输出）⇒ `--path ... --invert-paths` ⇒ 从历史里**整份消失**
    #   ② REP（结论/证据/STATUS/产品代码）⇒ `--file-info-callback` **就地脱敏**
    #   ③ 提交信息 ⇒ `--commit-callback` 脱敏
    cmd = json.load(io.open(CMD_FILE, encoding='utf-8'))['cmd']
    ev['filter_cmd'] = cmd
    p = run(cmd, CLONE, timeout=14400)
    ev['filter'] = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'rc': p.returncode,
        'elapsed_s': round(time.time() - t0, 1),
        'n_allow_paths': len(allow),
        'n_del_invert': len(json.load(io.open(DEL_FILE, encoding='utf-8'))),
        'n_rep_scrub': len(json.load(io.open(REP_FILE, encoding='utf-8'))),
        'head_after': run(['git', 'rev-parse', 'HEAD'], CLONE)
                      .stdout.decode().strip(),
        'stdout_tail': p.stdout.decode('utf-8', 'replace')[-1500:],
        'stderr_tail': p.stderr.decode('utf-8', 'replace')[-1500:],
    }
    save_evidence(ev)
    print(json.dumps(ev['filter'], ensure_ascii=False, indent=1)[:2000])
    return 0


def cmd_push(ev):
    lease = ev['preflight']['ls_remote']
    old_main = None
    for ln in lease:
        if ln.endswith('refs/heads/main'):
            old_main = ln.split()[0]
    if not old_main:
        raise RuntimeError('拿不到 github main 的旧 sha（lease）')
    # 重新挂 github 远端（filter-repo 会把 origin 摘掉）
    run(['git', 'remote', 'remove', 'github'], CLONE, check=False)
    run(['git', 'remote', 'add', 'github', GITHUB], CLONE)
    p = run(['git', 'push', '--force-with-lease=main:%s' % old_main,
             'github', 'refs/heads/main:refs/heads/main'], CLONE)
    after = run(['git', 'ls-remote', 'github', 'refs/heads/main',
                 'refs/heads/live-dub-ext'], CLONE).stdout.decode(
                     'utf-8', 'replace')
    ev['push'] = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'lease_main_before': old_main,
        'rc': p.returncode,
        'stdout': p.stdout.decode('utf-8', 'replace')[-800:],
        'stderr': p.stderr.decode('utf-8', 'replace')[-800:],
        'ls_remote_after': [x for x in after.splitlines() if x.strip()],
    }
    save_evidence(ev)
    print(json.dumps(ev['push'], ensure_ascii=False, indent=1)[:1500])
    return 0


def main():
    if len(sys.argv) < 2:
        print('用法：preflight|clone|filter|verify|push')
        return 2
    cmd = sys.argv[1]
    ev = load_evidence()
    if cmd == 'preflight':
        return cmd_preflight(ev)
    if cmd == 'clone':
        return cmd_clone(ev)
    if cmd == 'filter':
        return cmd_filter(ev)
    if cmd == 'push':
        return cmd_push(ev)
    if cmd == 'verify':
        import _app164_verify_rewrite as V
        return V.main(ev, save_evidence)
    raise SystemExit('未知子命令：%s' % cmd)


if __name__ == '__main__':
    sys.exit(main())
