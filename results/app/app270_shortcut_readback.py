# -*- coding: utf-8 -*-
"""APP-168 §2：**独立** COM 读回桌面快捷方式（不依赖写链的脚本）。

用途：写链脚本自证不算数 ⇒ 本脚本**只读**，用 `WScript.Shell` 读回
每个 `.lnk` 的 `TargetPath` / `WorkingDirectory` / `Arguments`，
并核对「是否都在 v2.7 包根下」。

用法：``.venv/Scripts/python.exe results/app/app270_shortcut_readback.py``
"""
from __future__ import annotations

import json
import os
import sys

DESK = r'C:\Users\Trekker-PTL\Desktop'
PKG = r'C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7'
OUT = sys.argv[1] if len(sys.argv) > 1 else ''

res = {'desktop': DESK, 'pkg': PKG, 'links': [], 'errors': []}

try:
    import win32com.client as wc
    shell = wc.Dispatch('WScript.Shell')
except Exception as e:
    print('COM 不可用：%r' % e)
    sys.exit(2)

for fn in sorted(os.listdir(DESK)):
    if not fn.lower().endswith('.lnk'):
        continue
    full = os.path.join(DESK, fn)
    try:
        sc = shell.CreateShortcut(full)
        t = str(sc.TargetPath or '')
        wd = str(sc.WorkingDirectory or '')
        ar = str(sc.Arguments or '')
    except Exception as e:
        res['errors'].append('%s 读回失败：%r' % (fn, e))
        continue
    rec = {'lnk': fn, 'target': t, 'working_dir': wd, 'arguments': ar,
           'target_exists': bool(t) and os.path.isfile(t),
           'in_v27': os.path.normcase(t).startswith(os.path.normcase(PKG))
           if t else False}
    if t and ('Confucius4_LiveCaption' in t or 'live_dub_ext' in t
              or 'LiveCaption' in t):
        res['links'].append(rec)
        print('%s' % fn)
        print('   Target  = %s' % t)
        print('   WorkDir = %s' % wd)
        print('   Args    = %r' % ar)
        print('   Exists  = %s ｜ 在 v2.7 下 = %s'
              % (rec['target_exists'], rec['in_v27']))

n_in = sum(1 for r in res['links'] if r['in_v27'])
print('\n指向 v2.7 的快捷方式：%d / %d' % (n_in, len(res['links'])))
if OUT:
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print('证据：%s' % OUT)
sys.exit(0 if res['links'] and n_in == len(res['links']) else 1)
