# -*- coding: utf-8 -*-
"""APP-171 §2：**暂存区 == A 类清单**的精确核对（改前断言）。

检查四件事：
  ① 暂存区里被删（D）的路径集合 == A 类路径集合（来自 app171_final_scan.json 的 A 类）
     ＋ `.tmp_recover_app/` 下全部已跟踪文件；
  ② 暂存区里**没有**非 App 模块的文件（status/asr/、status/lfm/、live_dub_ext…）；
  ③ 暂存区里**没有** `status/app/CORRECTIONS_APP.md`（reviewer 独占）；
  ④ 暂存区里没有 `results/app/app163_commit_guard.py`（hook 本体必须活）。

🔴 只输出路径与计数。
"""
from __future__ import annotations

import io
import json
import os
import subprocess

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'


def sh(*args):
    return subprocess.run(args, cwd=REPO, capture_output=True, text=True).stdout


def main():
    scan = json.load(io.open(os.path.join(REPO, 'results', 'app',
                                          'app171_final_scan.json'),
                              encoding='utf-8'))
    a_class = {r['path'] for r in scan['rows'] if r['category'] == 'A'}

    # .tmp_recover_app 下全部已跟踪文件
    # 🔴 枚举源必须是 **HEAD 树**，不是索引：这些文件**已被暂存删除**
    #   ⇒ `git ls-files .tmp_recover_app` 已返回 0（这本身正是 §3 的验收项）。
    tmp_tracked = [f for f in sh('git', 'ls-tree', '-r', '--name-only', 'HEAD',
                                 '.tmp_recover_app').split('\n')
                   if f.strip()]

    staged = {}
    for ln in sh('git', 'diff', '--cached', '--name-status').split('\n'):
        if not ln.strip():
            continue
        parts = ln.split('\t')
        # 🔴 不能用 dict[status] = path（状态字母大量重复 ⇒ 互相覆盖）
        staged.setdefault(parts[0], []).append(parts[-1])

    staged_del = set(staged.get('D', []))
    expected_del = a_class | set(tmp_tracked)

    only_staged = sorted(staged_del - expected_del)
    only_expected = sorted(expected_del - staged_del)

    print('A 类路径数        :', len(a_class))
    print('.tmp_recover_app  :', len(tmp_tracked))
    print('预期删除集合      :', len(expected_del))
    print('暂存区删除数      :', len(staged_del))
    print('暂存多删(不该删)  :', len(only_staged), only_staged[:10])
    print('该删未删          :', len(only_expected), only_expected[:10])

    # 越权检查
    forbidden_prefix = ('status/asr/', 'status/lfm/', 'live_dub_ext/', 'qwen3')
    forbidden = [p for ps in staged.values() for p in ps
                 if p.startswith(forbidden_prefix)]
    print('越权(其它模块)    :', len(forbidden), forbidden[:10])

    all_staged_paths = [p for ps in staged.values() for p in ps]
    in_corr = 'status/app/CORRECTIONS_APP.md' in all_staged_paths
    print('CORRECTIONS_APP   :', '在暂存区(错!)' if in_corr else '不在暂存区(对)')

    guard_live = 'results/app/app163_commit_guard.py' not in all_staged_paths
    print('hook 本体活着     :', guard_live)

    ok = (not only_staged and not only_expected and not forbidden
          and not in_corr and guard_live)
    print('STAGE_SET_OK', ok)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
