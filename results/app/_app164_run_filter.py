# -*- coding: utf-8 -*-
"""APP-164 §2 —— 在**独立 clone** 里跑 git-filter-repo 改写（后台长作业入口）。

🔴 为什么单独一个入口脚本：
   · filter-repo 要跑几十分钟 ⇒ 必须能**后台**跑 + 记 PID（租约要登记）
   · 跑完必须留下**可核对的证据**（rc / 耗时 / 前后 HEAD）
   · **只跑 clone**，绝不碰共享工作树（共享工作树同步是 §1 的事，另一步做）

🔴 纪律：
   · `--force`（clone 里重跑允许；共享仓库不适用）
   · 只推 refs/heads/main（live-dub-ext 结构上不在 clone 里）
   · 跑完**不自动推** ⇒ 推送前先跑验收（`_app164_verify_rewrite.py`）
"""
import io
import json
import os
import subprocess
import sys
import time

LIB = os.path.dirname(os.path.abspath(__file__))
CLONE = r'C:\Users\Trekker-PTL\app164_rewrite_clone'
CMD_FILE = os.path.join(LIB, 'app164_filter_cmd.json')
OUT = os.path.join(LIB, 'app164_filter_run.json')


def main():
    cmd = json.load(io.open(CMD_FILE, encoding='utf-8'))['cmd']
    print('[app164] 在 clone 里跑 filter-repo（%d 参数）' % len(cmd), flush=True)
    t0 = time.time()
    p = subprocess.run(cmd, cwd=CLONE, capture_output=True, check=False)
    el = round(time.time() - t0, 1)
    head = subprocess.run(['git', '-C', CLONE, 'rev-parse', 'HEAD'],
                          capture_output=True).stdout.decode().strip()
    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'rc': p.returncode,
        'elapsed_s': el,
        'head_after': head,
        'stdout_tail': p.stdout.decode('utf-8', 'replace')[-1200:],
        'stderr_tail': p.stderr.decode('utf-8', 'replace')[-1200:],
        'n_args': len(cmd),
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('[app164] rc=%d elapsed=%.1fs head_after=%s'
          % (res['rc'], el, head[:12]), flush=True)
    if p.returncode != 0:
        print(p.stderr.decode('utf-8', 'replace')[-2000:], flush=True)
    return 0 if p.returncode == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
