#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-168 §2：把桌面的「实时字幕 App」与「实时配音桥接(EXT)」快捷方式改指 **v2.7**。

reviewer 原文（APP-168 §2）：
  「把现有的「实时字幕 App」和「实时配音桥接（EXT）」快捷方式都改为指向 v2.7。
    旧的 .lnk 先备份到 `C:\\Users\\Trekker-PTL\\_backup\\lnk_20261203\\`。
    用 WScript.Shell 生成，并用 COM 读回目标路径和工作目录核对，
    确认都在 v2.7 下，不是坏链接。
    桌面上其他指向旧版本的同类快捷方式列出来，不删，在 STATUS 里报告。」

## 纪律
- **先备份**（`shutil.copy2`）⇒ 备份失败 ⇒ **中止**（不写新链）。
- 用 **`WScript.Shell.CreateShortcut`** 生成（APP-052 ①：手工拼字节会造坏链）。
- **写完立刻 COM 读回**核对 `TargetPath` / `WorkingDirectory` ⇒ 不符 ⇒ 报错。
- 桌面**其他**指向旧版本的同类快捷方式**只列出、不删**。
- **不改系统 PATH、不动浏览器设置**。

用法：
    python results/app/app270_shortcut_v27.py --pkg <包目录> --out <证据.json>
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import sys

PKG_DEFAULT = r'C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7'
BACKUP_DIR = r'C:\Users\Trekker-PTL\_backup\lnk_20261203'

#: 要改指的快捷方式（桌面文件名 → 目标脚本）
#:   🔴 「实时配音桥接（EXT）」旧名是「实时配音桥接 v0.3.9（可局域网）.lnk」
#:   ⇒ **保留原文件名**（用户桌面上认这个名字），只改里面的目标。
TARGETS = [
    # (桌面 .lnk 文件名, 目标脚本, 描述)
    ('Confucius4 实时字幕 v2.4.lnk', 'Start_LiveCaption.bat',
     'Confucius4 实时字幕 v2.7 客户包'),
    ('实时配音桥接 v0.3.9（可局域网）.lnk', 'Start_Bridge.bat',
     'Confucius4 实时配音桥接（EXT）v2.7 客户包'),
]


def desktop_dir() -> str:
    home = os.path.expanduser('~')
    for env in ('OneDrive', 'OneDriveCommercial', 'OneDriveConsumer'):
        base = os.environ.get(env)
        if base:
            for sub in ('Desktop', '桌面'):
                p = os.path.join(base, sub)
                if os.path.isdir(p):
                    return p
    for sub in ('Desktop', '桌面'):
        p = os.path.join(home, sub)
        if os.path.isdir(p):
            return p
    return os.path.join(home, 'Desktop')


def com_available():
    try:
        import win32com.client as wc
    except Exception as e:
        return False, 'pywin32 未安装（%r）' % e, None
    try:
        shell = wc.Dispatch('WScript.Shell')
    except Exception as e:
        return False, 'WScript.Shell 不可用（%r）' % e, None
    return True, '', shell


def com_read_lnk(path):
    ok, reason, shell = com_available()
    if not ok:
        return dict(ok=False, reason=reason, target='', arguments='',
                    working_dir='', icon='')
    try:
        sc = shell.CreateShortcut(path)
        return dict(ok=True, reason='',
                    target=str(sc.TargetPath or ''),
                    arguments=str(sc.Arguments or ''),
                    working_dir=str(sc.WorkingDirectory or ''),
                    icon=str(sc.IconLocation or ''))
    except Exception as e:
        return dict(ok=False, reason='COM 读回失败：%r' % e, target='',
                    arguments='', working_dir='', icon='')


def lnk_linkflags(path):
    try:
        b = open(path, 'rb').read()
    except OSError:
        return -1
    if len(b) < 24:
        return -1
    return struct.unpack_from('<I', b, 20)[0]


def lnk_flags_ok(path):
    f = lnk_linkflags(path)
    if f < 0:
        return False
    return bool(f & 0x00000001) or bool(f & 0x00000002)


def write_lnk_via_com(lnk_path, target, workdir, icon, description, arguments=''):
    ok, reason, shell = com_available()
    if not ok:
        raise RuntimeError('无法生成快捷方式：%s' % reason)
    # 🔴 APP-052 ①：必须先删旧文件（CreateShortcut 会载入旧内容 ⇒ 残留 Arguments）
    if os.path.exists(lnk_path):
        try:
            os.remove(lnk_path)
        except OSError as e:
            raise RuntimeError('删除旧快捷方式失败：%r' % e)
    sc = shell.CreateShortcut(lnk_path)
    sc.TargetPath = target
    sc.WorkingDirectory = workdir
    sc.Description = description
    if icon and os.path.isfile(icon):
        sc.IconLocation = '%s,0' % icon
    sc.Arguments = arguments or ''
    sc.save()
    back = com_read_lnk(lnk_path)
    if not back['ok'] or not back['target']:
        raise RuntimeError('快捷方式写入后 COM 读回 TargetPath 为空：%r' % back)
    return back


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pkg', default=PKG_DEFAULT)
    ap.add_argument('--desktop', default='')
    ap.add_argument('--out', default='')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    pkg = os.path.abspath(a.pkg)
    desk = a.desktop or desktop_dir()
    res = {'pkg': pkg, 'desktop': desk, 'backup_dir': BACKUP_DIR,
           'results': [], 'others_old_version': [], 'errors': []}

    if not os.path.isdir(pkg):
        res['errors'].append('包目录不存在：%s' % pkg)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 2
    if not os.path.isdir(desk):
        res['errors'].append('桌面目录不存在：%s' % desk)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 2

    ok, reason, _ = com_available()
    res['com_available'] = ok
    res['com_reason'] = reason
    if not ok:
        res['errors'].append('COM 不可用：%s（fail-closed，不造坏链）' % reason)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 3

    # ── ① 备份现有 .lnk（**先备份，失败即中止**）─────────────────
    if not a.dry_run:
        os.makedirs(BACKUP_DIR, exist_ok=True)
    for fn in sorted(os.listdir(desk)):
        if not fn.lower().endswith('.lnk'):
            continue
        src = os.path.join(desk, fn)
        dst = os.path.join(BACKUP_DIR, fn)
        if os.path.exists(dst):
            res.setdefault('backup_skipped', []).append(fn)
            continue
        try:
            if a.dry_run:
                res.setdefault('backup_skipped', []).append(fn)
                continue
            shutil.copy2(src, dst)
            res.setdefault('backup', []).append(fn)
        except OSError as e:
            res['errors'].append('备份失败 %s：%r' % (fn, e))
    print('[shortcut] 已备份 %d 个 .lnk ⇒ %s'
          % (len(res.get('backup', [])), BACKUP_DIR))
    if res['errors']:
        print('[shortcut] 🔴 备份有失败 ⇒ **中止**（不写新链）')
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 4

    # ── ② 改指目标快捷方式 ──────────────────────────────────────
    for fn, script, desc in TARGETS:
        lnk = os.path.join(desk, fn)
        target = os.path.join(pkg, script)
        rec = {'lnk': lnk, 'target': target, 'script': script,
               'existed_before': os.path.isfile(lnk)}
        if not os.path.isfile(target):
            rec['ok'] = False
            rec['why'] = '目标不存在：%s' % target
            res['results'].append(rec)
            res['errors'].append(rec['why'])
            continue
        icon = os.path.join(pkg, 'python', 'pythonw.exe')
        if not os.path.isfile(icon):
            icon = target
        if a.dry_run:
            rec['ok'] = True
            rec['why'] = 'dry-run'
            res['results'].append(rec)
            continue
        try:
            back = write_lnk_via_com(lnk, target, pkg, icon, desc)
        except Exception as e:
            rec['ok'] = False
            rec['why'] = '写入失败：%r' % e
            res['results'].append(rec)
            res['errors'].append(rec['why'])
            continue
        # ── ③ COM 读回核对（**权威判据**）────────────────────
        checks = {
            'target_matches': (os.path.normcase(back['target']) ==
                               os.path.normcase(target)),
            'target_exists': os.path.isfile(back['target']),
            'target_in_pkg': (os.path.relpath(
                os.path.normcase(back['target']),
                os.path.normcase(pkg)).find('..') != 0),
            'workdir_in_pkg': (os.path.normcase(back['working_dir']) ==
                               os.path.normcase(pkg)),
            'args_empty': not (back.get('arguments') or '').strip(),
            'linkflags_has_target': lnk_flags_ok(lnk),
        }
        rec['readback'] = back
        rec['checks'] = checks
        rec['linkflags'] = lnk_linkflags(lnk)
        rec['ok'] = all(checks.values())
        if not rec['ok']:
            rec['why'] = '读回核对不通过：%r' % checks
            res['errors'].append('%s ⇒ %s' % (fn, rec['why']))
        res['results'].append(rec)
        print('[shortcut] %s ⇒ %s（ok=%s）' % (fn, back['target'], rec['ok']))

    # ── ④ 桌面**其他**指向旧版本的同类快捷方式（只列出、不删）────
    OLD_PREFIXES = ('Confucius4 实时字幕', '实时配音桥接', 'Confucius4',
                    'LiveCaption')
    for fn in sorted(os.listdir(desk)):
        if not fn.lower().endswith('.lnk'):
            continue
        if any(fn == t[0] for t in TARGETS):
            continue
        full = os.path.join(desk, fn)
        back = com_read_lnk(full)
        tgt = back.get('target') or ''
        if not tgt:
            continue
        if any(tgt.startswith(p) for p in OLD_PREFIXES) or \
                any(k in tgt for k in ('Confucius4_LiveCaption',
                                       'LiveCaption_MiniMVP',
                                       'LiveCaption_SpecialMVP',
                                       'live_dub_ext')):
            res['others_old_version'].append({
                'lnk': fn, 'target': tgt, 'working_dir': back.get('working_dir', ''),
                'flags_ok': lnk_flags_ok(full)})
    print('[shortcut] 桌面其他指向旧版本的同类快捷方式：%d 个（**不删**）'
          % len(res['others_old_version']))
    for o in res['others_old_version']:
        print('   - %s ⇒ %s' % (o['lnk'], o['target']))

    res['ok'] = (not res['errors']) and all(r.get('ok') for r in res['results'])
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        print('[shortcut] 证据：%s' % a.out)
    print(json.dumps({'ok': res['ok'], 'n_results': len(res['results']),
                      'n_others': len(res['others_old_version']),
                      'errors': res['errors']},
                     ensure_ascii=False, indent=2))
    return 0 if res['ok'] else 5


if __name__ == '__main__':
    sys.exit(main())
