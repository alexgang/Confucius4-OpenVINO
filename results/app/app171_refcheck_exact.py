# -*- coding: utf-8 -*-
"""APP-171 §2「被删的文件如果仍被代码或测试引用，先确认引用」—— **精确**引用检查。

上一版（app171_ref_check.py）按 **basename** 匹配 ⇒ 把大量**同名不同目录**的
文件也算成引用 ⇒ 假阳性极多。本版改为：

  ① 只匹配**完整相对路径**（`results/app/xxx.json` 形式）或
     `os.path.join(..., 'xxx.json')` 这类**以文件名结尾的路径字面量**；
  ② 只看**已跟踪**的代码/文档文件（不含 results/ reports/ .tmp_recover_app/ 自身）；
  ③ 区分两类引用：
     - **runtime**：出现在 `open(...)` / `Path(...)` / `read_text` / `json.load(open`
       等**读取调用**里 ⇒ 真依赖 ⇒ 必须处理；
     - **mention**：只是字符串里提到（注释、STATUS 引用、拼写检查）⇒ 可安全删除。

🔴 只输出路径与引用类别，**不打印会议原句**。
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
OUT = os.path.join(REPO, 'results', 'app', 'app171_refcheck_exact.json')

READ_CALL = re.compile(
    r'(open\s*\(|read_text\s*\(|read_bytes\s*\(|load\s*\(|json\.load\s*\(|'
    r'Path\s*\(|np\.load\s*\(|imread\s*\(|glob\s*\(|rglob\s*\(|iglob\s*\()',
    re.I)
SKIP_DIR = ('results/', 'reports/', '.tmp_recover_app/', 'status/archive/')


def head_files():
    out = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                         cwd=REPO, capture_output=True, text=True).stdout
    return [f for f in out.split('\n') if f.strip()]


def main():
    scan = json.load(io.open(os.path.join(REPO, 'results', 'app',
                                          'app171_final_scan.json'),
                              encoding='utf-8'))
    targets = [r['path'] for r in scan['rows']
               if r['category'] in ('A', 'B')]
    basenames = {}
    for t in targets:
        basenames.setdefault(os.path.basename(t), []).append(t)

    code = [f for f in head_files()
            if f.endswith(('.py', '.md', '.bat', '.cmd', '.ps1', '.sh', '.txt'))
            and not f.startswith(SKIP_DIR)]

    runtime_hits = {}
    mention_hits = {}
    for f in code:
        p = os.path.join(REPO, f.replace('/', os.sep))
        try:
            lines = io.open(p, encoding='utf-8', errors='replace').read().split('\n')
        except OSError:
            continue
        for i, ln in enumerate(lines, 1):
            # ① 完整相对路径
            for t in targets:
                if t in ln:
                    key = (t, f, i)
                    if READ_CALL.search(ln):
                        runtime_hits.setdefault(t, []).append((f, i))
                    else:
                        mention_hits.setdefault(t, []).append((f, i))
            # ② 仅文件名字面量（可能同名不同目录 ⇒ 需再确认该目录存在）
            for bn, ts in basenames.items():
                if len(ts) != 1:
                    continue
                if bn in ln and ts[0] not in ln:
                    key = (ts[0], f, i)
                    if READ_CALL.search(ln):
                        runtime_hits.setdefault(ts[0], []).append((f, i))
                    else:
                        mention_hits.setdefault(ts[0], []).append((f, i))

    doc = {
        'suite': 'APP-171 s2 exact reference check',
        'n_targets': len(targets),
        'n_code_files_scanned': len(code),
        'n_runtime_refs': len(runtime_hits),
        'n_mention_refs': len(mention_hits),
        'runtime': {k: v for k, v in runtime_hits.items()},
        'mention': {k: v for k, v in mention_hits.items()},
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('n_targets', len(targets), 'n_code_files', len(code))
    print('n_runtime_ref_paths', len(runtime_hits))
    for k, v in runtime_hits.items():
        print('  RUNTIME', k, '->', v[:4])
    print('n_mention_ref_paths', len(mention_hits))
    for k, v in list(mention_hits.items())[:20]:
        print('  mention', k, '->', v[:3])
    print('wrote', OUT)


if __name__ == '__main__':
    main()
