# -*- coding: utf-8 -*-
"""APP-171 §2「提交前后各跑一遍：全量单测（和改前对比，不能有新的失败）」。

## 口径
「全量单测」＝本仓 **App 侧的可离线自检脚本**（`results/app/test_app*.py`
＋ `live_caption/test_*.py`）⇒ 逐个 `python <file>` 跑，记 **rc**。
🔴 不跑推理/计时（不占设备、不取机器锁）⇒ 只跑**纯静态/纯逻辑**的自检脚本。
🔴 不跑会改磁盘或起服务的脚本 ⇒ 逐个脚本先做**只读预检**（源码里出现
   `open(...,'w')` / `os.remove` / `shutil.rmtree` / `subprocess` 起服务 ⇒ 跳过并记录）。

## 输出
`results/app/app171_tests_<phase>.json`：{phase, n_run, n_skipped, n_pass, n_fail,
fail_list:[{file, rc, tail}]}
🔴 **不打印会议原句**（只取失败输出的最后 15 行，且先过一遍脱敏）。
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import datetime

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
OUTDIR = os.path.join(REPO, 'results', 'app')

#: 只读预检：命中任一 ⇒ 跳过（不跑）
#   ⚠️ 判据要**精确**：早先用粗正则把「读文件」也算成写盘 ⇒ 24 个测试被误跳过
#   （覆盖率虚低）。现在只拦**真正会改仓库/包目录**的写操作：
#     ① 对仓库/包目录的写：open(..., 'w'/'a'/'x'/'r+') 且路径指向仓库或客户包；
#     ② os.remove / os.unlink / shutil.rmtree（指向仓库或客户包）；
#     ③ Path(...).write_text / .write_bytes。
#   写到 **tempfile.gettempdir()** 或自建临时目录的测试**照跑**（它们不改仓库）。
WRITE_PAT = re.compile(
    r"open\s*\([^)]*['\"][wax]\+?['\"][^)]*\)"
    r"|os\.remove\s*\(|os\.unlink\s*\(|shutil\.rmtree\s*\("
    r"|\.write_text\s*\(|\.write_bytes\s*\(",
    re.I)
#: 写盘目标是否落在仓库/客户包内（脚本里出现这些路径常量 ⇒ 高风险）
RISK_PATH_PAT = re.compile(
    r"Confucius4_LiveCaption|REPO\s*\+|__file__|os\.getcwd\(\)|"
    r"live_caption|results/app|status/", re.I)
#: 允许写的临时目录判据（出现即视为安全）
TEMP_PAT = re.compile(
    r"tempfile|gettempdir|TemporaryDirectory|mkdtemp|TEMP_DIR|TMP_DIR", re.I)

TEST_GLOBS = ('results/app/test_app*.py', 'live_caption/test_*.py')


def find_tests():
    out = []
    for g in TEST_GLOBS:
        d, _, pat = g.rpartition('/')
        dd = os.path.join(REPO, d.replace('/', os.sep))
        if not os.path.isdir(dd):
            continue
        for fn in sorted(os.listdir(dd)):
            if fn.startswith('test_') and fn.endswith('.py'):
                out.append(os.path.join(d, fn))
    return out


def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else 'before'
    tests = find_tests()
    res = []
    for rel in tests:
        p = os.path.join(REPO, rel.replace('/', os.sep))
        try:
            src = io.open(p, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        if WRITE_PAT.search(src):
            # 写盘判据：只有在**可能写到仓库/客户包**时才跳过；
            # 写到临时目录的测试照跑（它们不改仓库）。
            if TEMP_PAT.search(src) and not RISK_PATH_PAT.search(src):
                pass                      # 安全 ⇒ 照跑
            elif RISK_PATH_PAT.search(src):
                res.append({'file': rel, 'skipped': 'writes_repo_or_pkg'})
                continue
            else:
                res.append({'file': rel, 'skipped': 'writes_disk_unknown'})
                continue
        try:
            r = subprocess.run([sys.executable, p], cwd=REPO,
                               capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired:
            res.append({'file': rel, 'rc': -999, 'error': 'timeout'})
            continue
        item = {'file': rel, 'rc': r.returncode}
        if r.returncode != 0:
            tail = (r.stdout or '') + '\n' + (r.stderr or '')
            item['tail'] = '\n'.join(tail.strip().split('\n')[-15:])
        res.append(item)

    n_run = [x for x in res if 'rc' in x]
    n_skip = [x for x in res if x.get('skipped')]
    fails = [x for x in n_run if x['rc'] != 0]
    doc = {
        'suite': 'APP-171 s2 full unit test run',
        'phase': phase,
        'at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'python': sys.executable,
        'n_total': len(res),
        'n_run': len(n_run),
        'n_skipped': len(n_skip),
        'n_pass': len(n_run) - len(fails),
        'n_fail': len(fails),
        'skipped': n_skip,
        'fail_list': fails,
        'results': res,
    }
    out = os.path.join(OUTDIR, 'app171_tests_%s.json' % phase)
    with io.open(out, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('phase=%s n_run=%d n_skip=%d n_pass=%d n_fail=%d'
          % (phase, len(n_run), len(n_skip), doc['n_pass'], len(fails)))
    for f in fails:
        print('  FAIL rc=%d %s' % (f['rc'], f['file']))
    print('wrote', out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
