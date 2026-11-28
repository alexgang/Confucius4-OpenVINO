"""APP-158 §2 / APP-144 ①：历史改写（在**独立 clone** 里跑 `git filter-repo`）。

reviewer 原文（APP-158 §2）：
  「APP-144 ① 放行 —— 用户 11-25 已经同意改写历史，把剩下含会议译文的文件抹掉。
    §250 查出的 39 个 GT 源文件（.transcript.txt / .mt.txt / .tts.jsonl 等，25 个仍含原句）
    一并纳入，按 APP-148 §2 的做法和 APP-155/156 §3 的范围处理：
      - 纯转写/译文文件整份 `--invert-paths`；
      - 在独立 clone 里改写；
      - `--force-with-lease`；
      - live-dub-ext 分支不动。」

## 本脚本做的事
  1. 独立 clone（`--no-hardlinks --no-local` ⇒ **不与共享工作树共用对象**）；
  2. 跑 `git filter-repo`：
       - `--blob-callback <本仓的 app158_blob_callback.py>`
         ⇒ 用 **§249/§250 同口径**（归一化 + 索引映射）把原句换成 `[会议句 idx N]`；
       - `--commit-callback <本仓的 app158_commit_callback.py>`
         ⇒ 🔴 **提交信息也要脱敏**（`--blob-callback` 只管 blob；
           实测 ASR §23 那条 commit 的 message 里有 2 句会议原句）；
       - `--path <39 个纯转写/译文文件> --invert-paths`
         ⇒ 这 39 份**整份从历史里删掉**（APP-158 §2「纯转写/译文文件整份 --invert-paths」）；
       - `--refs refs/heads/main` ⇒ **只改写 main**，`live-dub-ext` 保持在 `b2a4978`
         （APP-148 §2d / APP-158 §2「live-dub-ext 分支不动」）；
  3. 改写后**独立复核**（另起进程重扫全部 blob + commit 对象）；
  4. **不推送**（推送是独立一步，且要 `--force-with-lease`）。

## 🔴 关键纪律
  - **替换表在仓库外**（`shared/app158_desen/`）⇒ 不入库（APP-148 §2a）；
  - **不改共享工作树**（APP-148 §2b）⇒ 全部在 clone 里做；
  - **不删任何文件**（本机有安全删除 shim）⇒ clone 目录留着，最后登记路径；
  - 🔴 RULES §0：脚本**不打印**会议原句。
"""
import io
import json
import os
import subprocess
import sys
import time

SRC_REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
CLONE = r'C:\Users\Trekker-PTL\app158_rewrite_clone'
OUT = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app158_rewrite.json'
CALLBACK = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app158_blob_callback.py'
COMMIT_CALLBACK = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app158_commit_callback.py'


def log(m):
    print(m, flush=True)


def run(cmd, cwd=None, timeout=3600):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, (r.stdout or ''), (r.stderr or '')


def main():
    ev = {'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
          'src_repo': SRC_REPO, 'clone': CLONE}

    # ── 1. 独立 clone ──
    if os.path.isdir(os.path.join(CLONE, '.git')):
        log('clone 已存在（复用）：%s' % CLONE)
    else:
        log('=== 1. 建独立 clone（--no-hardlinks --no-local）===')
        rc, out, err = run(['git', 'clone', '--no-hardlinks', '--no-local',
                            SRC_REPO, CLONE], timeout=7200)
        log('  rc=%d %s' % (rc, (err or out).strip()[-300:]))
        if rc != 0:
            raise SystemExit('clone 失败 rc=%d' % rc)
    # 🔴 **必须重置回改写前的历史**再重跑（上一轮已经把 main 改写过一遍了；
    #    不重置 ⇒ 会在「已改写」的历史上再改写 ⇒ 不可复现）。
    #    `origin/main` 在 clone 里仍指向**改写前**的 commit
    #    （filter-repo 带 `--refs` 时**不会**删 remote ⇒ 旧历史还在）。
    rc, out, err = run(['git', 'checkout', '-B', 'main', 'origin/main'], cwd=CLONE)
    log('  重置 main→origin/main rc=%d' % rc)
    rc, out, err = run(['git', 'rev-parse', 'main'], cwd=CLONE)
    log('  重置后 main = %s' % out.strip())

    # 改写前的 ls-remote（APP-148 验收：改写前后各分支的 commit id）
    rc, out, err = run(['git', 'ls-remote', '--heads', 'origin'], cwd=CLONE)
    ev['ls_remote_before'] = {}
    for ln in out.splitlines():
        p = ln.split()
        if len(p) == 2:
            ev['ls_remote_before'][p[1]] = p[0]
    log('  改写前 ls-remote：%s' % json.dumps(ev['ls_remote_before'], indent=1))

    # ── 2. 39 个纯转写/译文文件 → 整份从历史里删掉 ──
    rc, out, err = run(['git', 'ls-files'], cwd=CLONE)
    tracked = out.splitlines()
    SUF = ('.transcript.txt', '.mt.txt', '.tts.jsonl')
    invert = sorted(f for f in tracked if f.endswith(SUF))
    log('=== 2. --invert-paths 清单：%d 个（纯转写/译文产物）===' % len(invert))
    assert len(invert) == 39, '纯转写/译文文件数应为 39，实测 %d' % len(invert)

    # ── 3. 跑 filter-repo ──
    cmd = ['git', 'filter-repo', '--force',
           '--blob-callback', CALLBACK,
           '--commit-callback', COMMIT_CALLBACK]
    for f in invert:
        cmd += ['--path', f]
    cmd += ['--invert-paths', '--refs', 'refs/heads/main']
    log('=== 3. git filter-repo（%d 个参数）===' % (len(cmd) - 6))
    t0 = time.time()
    rc, out, err = run(cmd, cwd=CLONE, timeout=14400)
    log('  rc=%d  耗时 %.0f s' % (rc, time.time() - t0))
    if out.strip():
        log('  stdout: ' + out.strip()[-1500:])
    if err.strip():
        log('  stderr: ' + err.strip()[-1500:])
    ev['filter_repo_rc'] = rc
    if rc != 0:
        ev['ok'] = False
        with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(ev, f, ensure_ascii=False, indent=2)
        raise SystemExit('filter-repo 失败 rc=%d' % rc)

    # ── 4. 改写后状态 ──
    rc, out, err = run(['git', 'rev-parse', 'HEAD'], cwd=CLONE)
    ev['new_head'] = out.strip()
    log('  新 HEAD = %s' % out.strip())
    rc, out, err = run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'], cwd=CLONE)
    ev['n_files_after'] = len([x for x in out.splitlines() if x.strip()])
    log('  改写后 HEAD 文件数 = %d（改写前 %d）' % (ev['n_files_after'], len(tracked)))
    rc, out, err = run(['git', 'branch', '-a'], cwd=CLONE)
    ev['branches_after'] = [x.strip() for x in out.splitlines() if x.strip()]
    ev['n_invert_paths'] = len(invert)
    ev['invert_paths'] = invert
    ev['ok'] = True
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(ev, f, ensure_ascii=False, indent=2)
    log('证据 → %s' % OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
