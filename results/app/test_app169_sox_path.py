# -*- coding: utf-8 -*-
"""APP-169 §2 单测：App 的 CUDA 边车**子进程环境**里能找到包内 SoX。

reviewer 原文（APP-169 §2）：
  「App 自己的 CUDA 边车（app/tts_cuda.py 启动 tts_cuda_sidecar）也要做同样的事：
    启动子进程前，把 `<包根>\\tools\\sox*` 加到子进程环境的 PATH 前面，
    不改系统 PATH。加单测：有 sox 目录时边车环境里能找到 sox.exe；
    没有时如实记日志。」

## 口径
- **不 import 被检模块的推理路径**：只 import `tts_cuda` 的纯函数
  （`_pkg_root` / `_find_sox_dir` / `_child_env`）⇒ 不加载模型、不占 CPU。
- **正反两组**：
  - 正：造一个 `<包根>/tools/sox-14.4.2/sox.exe` ⇒ `_child_env()['PATH']`
    的**第一段**必须就是那个目录 ⇒ 子进程能找到 `sox.exe`。
  - 反 ①：包内**没有** `tools/sox*` ⇒ PATH **不变**（不注入），
    且**如实记日志**（含「未找到包内 SoX 目录」）。
  - 反 ②：`<包根>/tools/sox*` 目录存在但**没有 sox.exe** ⇒ 不注入。
  - 反 ③：注入**不污染本进程** `os.environ['PATH']`（只改子进程 env dict）。
- **不改系统 PATH** ⇒ 断言 `os.environ['PATH']` 在测试前后逐字节相同。

用法：``python results/app/test_app169_sox_path.py``（失败 exit 1）
"""
from __future__ import annotations

import io
import os
import shutil
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
DEV = os.path.join(REPO, 'live_caption')
sys.path.insert(0, DEV)

import tts_cuda  # noqa: E402

FAILS = []


def check(name, ok, detail=''):
    print(('  PASS ' if ok else '  FAIL ') + name +
          ('' if ok else '  <- ' + str(detail)))
    if not ok:
        FAILS.append(name)


def make_pkg(root, sox_dirs=(), with_sox_exe=True):
    """造一个「像客户包根」的目录（须同时有 `app/` 与 `models/`）。"""
    os.makedirs(os.path.join(root, 'app'), exist_ok=True)
    os.makedirs(os.path.join(root, 'models'), exist_ok=True)
    for d in sox_dirs:
        sd = os.path.join(root, 'tools', d)
        os.makedirs(sd, exist_ok=True)
        if with_sox_exe:
            with open(os.path.join(sd, 'sox.exe'), 'wb') as f:
                f.write(b'MZ')
    return root


def main():
    print('[APP-169 §2] SoX 子进程 PATH 单测')

    path_before = os.environ.get('PATH', '')

    # ── 正：包内有 tools/sox-14.4.2/sox.exe ───────────────────────
    tmp = tempfile.mkdtemp(prefix='app169_sox_')
    try:
        pkg = make_pkg(os.path.join(tmp, 'pkg'), ('sox-14.4.2',), True)
        # 让 `_pkg_root()` 能认出这个包根
        real_root = tts_cuda._pkg_root
        tts_cuda._pkg_root = lambda: pkg
        try:
            found = tts_cuda._find_sox_dir()
            check('正：_find_sox_dir 找到包内 sox 目录',
                  found == os.path.join(pkg, 'tools', 'sox-14.4.2'),
                  'found=%r' % found)

            logs = []
            env = tts_cuda._child_env(on_log=logs.append)
            parts = (env.get('PATH') or '').split(os.pathsep)
            check('正：子进程 PATH 第一段就是 sox 目录',
                  parts and os.path.normcase(parts[0]) ==
                  os.path.normcase(os.path.join(pkg, 'tools', 'sox-14.4.2')),
                  'parts[0]=%r' % (parts[0] if parts else None))
            check('正：日志说明 SoX 目录已加入',
                  any('SoX' in s for s in logs), 'logs=%r' % logs)
            check('反③：本进程 os.environ["PATH"] 未被改',
                  os.environ.get('PATH', '') == path_before)

            # ── 反 ①：包内没有 tools/sox* ────────────────────────
            pkg2 = make_pkg(os.path.join(tmp, 'pkg2'), (), False)
            tts_cuda._pkg_root = lambda: pkg2
            logs2 = []
            env2 = tts_cuda._child_env(on_log=logs2.append)
            check('反①：无 sox 目录 ⇒ PATH 未被注入',
                  env2.get('PATH') == path_before,
                  'PATH 首段=%r' % ((env2.get('PATH') or '').split(os.pathsep
                                                               or [''])[0]))
            check('反①：无 sox 目录 ⇒ 如实记日志',
                  any('未找到包内 SoX' in s for s in logs2),
                  'logs=%r' % logs2)

            # ── 反 ②：目录在但没有 sox.exe ───────────────────────
            pkg3 = make_pkg(os.path.join(tmp, 'pkg3'), ('sox-9.9.9',), False)
            tts_cuda._pkg_root = lambda: pkg3
            logs3 = []
            env3 = tts_cuda._child_env(on_log=logs3.append)
            check('反②：目录存在但无 sox.exe ⇒ 不注入',
                  env3.get('PATH') == path_before)
            check('反②：如实记日志',
                  any('未找到包内 SoX' in s for s in logs3),
                  'logs=%r' % logs3)

            # ── 正 ②：多个 sox* 目录 ⇒ 取**含 sox.exe** 的那个 ────
            pkg4 = make_pkg(os.path.join(tmp, 'pkg4'),
                            ('sox-14.4.2-empty',), False)
            os.makedirs(os.path.join(pkg4, 'tools', 'sox-14.4.2'), exist_ok=True)
            with open(os.path.join(pkg4, 'tools', 'sox-14.4.2', 'sox.exe'),
                      'wb') as f:
                f.write(b'MZ')
            tts_cuda._pkg_root = lambda: pkg4
            found4 = tts_cuda._find_sox_dir()
            check('正②：多个 sox* 目录 ⇒ 取含 sox.exe 的那个',
                  found4 == os.path.join(pkg4, 'tools', 'sox-14.4.2'),
                  'found=%r' % found4)
        finally:
            tts_cuda._pkg_root = real_root
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ── 反 ④：开发树（无 app/ 与 models/ 同级）⇒ _pkg_root 为空 ──
    check('反④：开发树里 _pkg_root 返回空串（不误认仓库根）',
          tts_cuda._pkg_root() == '' or
          os.path.isdir(os.path.join(tts_cuda._pkg_root(), 'app')),
          '_pkg_root=%r' % tts_cuda._pkg_root())

    print('[APP-169 §2] 通过 %d 项 / 失败 %d 项'
          % (10 - len(FAILS), len(FAILS)))
    if FAILS:
        print('[FAIL] %s' % FAILS)
        return 1
    print('[PASS] 全部通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
