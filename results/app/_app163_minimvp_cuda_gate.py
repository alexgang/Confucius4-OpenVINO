# -*- coding: utf-8 -*-
"""APP-162 §4b：MiniMVP 出包闸门（**不带 CUDA** ＋ README 克隆档改区间）。

reviewer 原话（APP-162 §4 b）：
  「下一版 MiniMVP 打包排除 `tts_cuda*.py`（MiniMVP 不带 CUDA）；
    README 克隆档改为区间，见 APP-161 §2d（G-061）。」

## 背景（实测事实）

  MiniMVP **v1.2.1** 包内 `app/` **确实带** `tts_cuda.py` 与
  `tts_cuda_sidecar.py`（36 个 .py 里的 2 个）
  ⇒ 与「MiniMVP 不带 CUDA」矛盾（APP-066 也明确不带 CUDA/torch）。

## 本脚本做什么

  ① 查 `<包>/app/tts_cuda*.py` ⇒ **必须不存在**；
     存在 ⇒ 从包里**移除**（这两个模块 MiniMVP 不用：APP-066 + 构建脚本
     的 `optional={'tts_cuda','tts_cuda_sidecar'}` 已确认它们是**可选**依赖）
     ⇒ 移除前先记文件大小，移除后复核。
  ② README 克隆档必须是**区间**写法（app154/app156 两次实测）：
     「中位约 1.8–4.3 分钟，最坏约 6.5–9.5 分钟」
     ⇒ 查得到即 PASS；查不到 ⇒ 指出该用 `results/app/app158_readme_patch.py`
        重跑（不擅自改客户包 README）。

## 用法

    python results/app/_app163_minimvp_cuda_gate.py --pkg <MiniMVP 包目录>

**只读优先**：默认只**检查**并报错；加 `--fix` 才真的移除
（移除的是 App 侧模块文件，不是用户数据）。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys

# 本文件在 `<repo>/results/app/` ⇒ 往上三层才是仓库根
REPO = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
OUT_JSON = os.path.join(REPO, 'results', 'app',
                        'app163_minimvp_cuda_gate.json')
CUDA_MODULES = ('tts_cuda.py', 'tts_cuda_sidecar.py')
# README 克隆档区间口径（app154/app156 两次实测；见 app161_readme_clone_range.json）
RANGE_MARKERS = ('1.8–4.3', '6.5–9.5')

checks = []


def ck(name, ok, detail=''):
    checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('  [%s] %s %s' % ('PASS' if ok else 'FAIL', name, detail))
    return bool(ok)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pkg', required=True, help='MiniMVP 包目录')
    ap.add_argument('--fix', action='store_true',
                    help='真的移除包内的 tts_cuda*.py（默认只检查）')
    a = ap.parse_args()
    pkg = os.path.abspath(a.pkg)
    app_dir = os.path.join(pkg, 'app')
    if not os.path.isdir(app_dir):
        print('包内无 app/：%s' % pkg)
        return 2

    print('── ① tts_cuda*.py 不得进 MiniMVP 包 ──')
    found = []
    for m in CUDA_MODULES:
        p = os.path.join(app_dir, m)
        if os.path.isfile(p):
            found.append({'file': 'app/' + m,
                          'bytes': os.path.getsize(p)})
    if found:
        print('  发现 %d 个 CUDA 模块：%s'
              % (len(found), [f['file'] for f in found]))
        if a.fix:
            for m in CUDA_MODULES:
                p = os.path.join(app_dir, m)
                if os.path.isfile(p):
                    # 🔴 只删 App 侧模块文件（不是用户数据）⇒ 精确点名删除
                    os.remove(p)
                    print('  已移除 app/%s' % m)
            left = [m for m in CUDA_MODULES
                    if os.path.isfile(os.path.join(app_dir, m))]
            ck('① MiniMVP 包内已无 tts_cuda*.py（已移除）', not left, str(left))
        else:
            ck('① MiniMVP 包内**必须**无 tts_cuda*.py', False,
               '发现 %s（加 --fix 才移除；或下次出包时排除）'
               % [f['file'] for f in found])
    else:
        ck('① MiniMVP 包内已无 tts_cuda*.py', True, '')

    print('── ② README 克隆档必须是区间写法 ──')
    for rel in ('README_zh.md', 'README_en.md'):
        p = os.path.join(pkg, rel)
        if not os.path.isfile(p):
            continue
        txt = io.open(p, encoding='utf-8', newline='').read()
        hit = [m for m in RANGE_MARKERS if m in txt]
        ck('② %s 的克隆档是区间写法（含 %s）' % (rel, '/'.join(RANGE_MARKERS)),
           len(hit) == len(RANGE_MARKERS), 'found=%s' % hit)

    n_pass = sum(1 for c in checks if c['pass'])
    n_fail = len(checks) - n_pass
    out = {'pkg': pkg, 'fix': a.fix, 'checks': checks,
           'n_pass': n_pass, 'n_fail': n_fail,
           'found_cuda_modules': found}
    with io.open(OUT_JSON, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1))
    print('MINIMVP CUDA GATE: PASS %d / FAIL %d  ⇒ %s'
          % (n_pass, n_fail, OUT_JSON))
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    print('PID=' + str(os.getpid()), flush=True)
    sys.exit(main())
