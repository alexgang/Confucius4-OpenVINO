# -*- coding: utf-8 -*-
"""APP-168 §2：列出桌面上**全部** .lnk 的目标/工作目录，
标出「指向旧版本 App 包 / live_dub_ext」的同类快捷方式（**只列不删**）。
"""
import os

import win32com.client as wc

DESK = r'C:\Users\Trekker-PTL\Desktop'

shell = wc.Dispatch('WScript.Shell')
rows = []
for fn in sorted(os.listdir(DESK)):
    if not fn.lower().endswith('.lnk'):
        continue
    full = os.path.join(DESK, fn)
    try:
        sc = shell.CreateShortcut(full)
        rows.append((fn, str(sc.TargetPath or ''),
                     str(sc.WorkingDirectory or ''), str(sc.Arguments or '')))
    except Exception as e:
        rows.append((fn, 'ERR %r' % e, '', ''))

print('Desktop .lnk total:', len(rows))
for fn, t, wd, ar in rows:
    flag = ''
    if ('Confucius4_LiveCaption' in t or 'live_dub_ext' in t
            or 'LiveCaption' in t or 'Confucius4' in t):
        flag = '   <<< App相关'
    print('- %s' % fn)
    print('    T: %s' % t[:140])
    print('    W: %s' % wd[:140])
    print('    A: %s%s' % (ar[:80], flag))
