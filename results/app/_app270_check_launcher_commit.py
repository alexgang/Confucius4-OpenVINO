# -*- coding: utf-8 -*-
"""APP-270 §273：**只读**取证——证明

  (a) EXT 提交版 `4d5bf12:tools/ext_launcher.py`（44 696 B）在 **v2.7 包布局**下
      **import 即崩**（`ModuleNotFoundError: No module named 'ext.utf8_io'`）；
  (b) 现在的包内版（50 452 B，含 `_bootstrap_bridge_layout`）在**同一布局**下 import 成功。

**不改任何文件**：提交版先落到一个**临时目录**再 import；包内版用 importlib
按文件路径加载（不写入包）。
"""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = r'C:\Users\Trekker-PTL'
PKG = os.path.join(ROOT, 'Confucius4_LiveCaption_v2.7')
EXT_REPO = os.path.join(ROOT, 'live_dub_ext')
OUT = os.path.join(ROOT, 'confucius4-openvino', 'results', 'app',
                   'app270_launcher_layout_evidence.json')

COMMIT = '4d5bf12'
REL = 'tools/ext_launcher.py'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    doc = {'pkg': PKG, 'ext_repo': EXT_REPO, 'commit': COMMIT, 'rel': REL}

    # ① 提交版内容（git show，不碰工作树）
    txt = subprocess.check_output(
        ['git', '-C', EXT_REPO, 'show', '%s:%s' % (COMMIT, REL)],
        text=True, encoding='utf-8', errors='replace')
    commit_sha = hashlib.sha256(txt.encode('utf-8')).hexdigest()
    doc['commit_version'] = {'bytes': len(txt.encode('utf-8')),
                             'sha256': commit_sha,
                             'has_bootstrap': '_bootstrap_bridge_layout' in txt}

    # ② 包内版
    pkg_launcher = os.path.join(PKG, REL)
    doc['pkg_version'] = {'bytes': os.path.getsize(pkg_launcher),
                          'sha256': sha(pkg_launcher),
                          'has_bootstrap': '_bootstrap_bridge_layout'
                          in io.open(pkg_launcher, encoding='utf-8').read()}

    # ③ 工作树版
    wt = os.path.join(EXT_REPO, REL.replace('/', os.sep))
    doc['worktree_version'] = {'bytes': os.path.getsize(wt),
                               'sha256': sha(wt),
                               'same_as_pkg': sha(wt) == doc['pkg_version']['sha256']}

    # ④ 在**包布局**下 import 提交版 ⇒ 期望失败
    tmp = tempfile.mkdtemp(prefix='app270_layout_')
    with io.open(os.path.join(tmp, 'ext_launcher.py'), 'w',
                 encoding='utf-8', newline='\n') as f:
        f.write(txt)
    probe = (
        "import sys, os, importlib.util\n"
        "ROOT = r'%s'\n"
        "sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT,'tools'))\n"
        "spec = importlib.util.spec_from_file_location('el_probe', r'%s')\n"
        "m = importlib.util.module_from_spec(spec)\n"
        "try:\n"
        "    spec.loader.exec_module(m)\n"
        "    print('IMPORT_OK layout=', getattr(m,'_BOOTSTRAP_LAYOUT', getattr(m,'_BRIDGE_PKG_DIR','?')))\n"
        "except Exception as e:\n"
        "    print('IMPORT_FAIL', type(e).__name__, e)\n"
        % (PKG, os.path.join(tmp, 'ext_launcher.py')))
    r = subprocess.run([os.path.join(PKG, 'python', 'python.exe'), '-c', probe],
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', cwd=PKG)
    doc['commit_version_in_pkg_layout'] = {
        'rc': r.returncode,
        'stdout': r.stdout.strip()[:400],
        'stderr': r.stderr.strip()[:400]}

    # ⑤ 同一布局下 import 包内版 ⇒ 期望成功（**只读**，不写包）
    r2 = subprocess.run(
        [os.path.join(PKG, 'python', 'python.exe'), '-c', probe.replace(
            os.path.join(tmp, 'ext_launcher.py'), pkg_launcher)],
        capture_output=True, text=True, encoding='utf-8',
        errors='replace', cwd=PKG)
    doc['pkg_version_in_pkg_layout'] = {
        'rc': r2.returncode,
        'stdout': r2.stdout.strip()[:400],
        'stderr': r2.stderr.strip()[:400]}

    doc['verdict'] = {
        'commit_version_breaks_in_pkg': 'IMPORT_FAIL' in
        doc['commit_version_in_pkg_layout']['stdout'],
        'pkg_version_works_in_pkg': 'IMPORT_OK' in
        doc['pkg_version_in_pkg_layout']['stdout'],
        'pkg_matches_worktree_not_commit':
            doc['pkg_version']['sha256'] == doc['worktree_version']['sha256']
            and doc['pkg_version']['sha256'] != doc['commit_version']['sha256'],
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print(json.dumps(doc, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
