# -*- coding: utf-8 -*-
"""sp6 退役：把坏包目录与 zip 移入 Windows 回收站（可逆），逐项验证。

每批只处理 1 个对象；验证回收站 $I 记录出现后才继续下一项。
若 $I 记录未出现（说明被永久删除或 API 失败）⇒ 立即停止，绝不继续删第二项。
"""
import ctypes
import glob
import io
import json
import os
import time
from ctypes import wintypes
from datetime import datetime

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
DIR = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'
ZIP = HOME + '/shared/specialmvp/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6.zip'
EVIDENCE = REPO + '/results/app/sp6_retired_20261130.json'


class SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ('hwnd', wintypes.HWND),
        ('wFunc', wintypes.UINT),
        ('pFrom', wintypes.LPCWSTR),
        ('pTo', wintypes.LPCWSTR),
        ('fFlags', ctypes.c_uint16),
        ('fAnyOperationsAborted', wintypes.BOOL),
        ('hNameMappings', ctypes.c_void_p),
        ('lpszProgressTitle', wintypes.LPCWSTR),
    ]


FO_DELETE = 3
FOF_SILENT = 0x0004
FOF_NOCONFIRMATION = 0x0010
FOF_ALLOWUNDO = 0x0040
FOF_NOERRORUI = 0x0400


def to_recycle(path):
    op = SHFILEOPSTRUCTW()
    op.hwnd = None
    op.wFunc = FO_DELETE
    op.pFrom = path.replace('/', '\\') + '\0'
    op.pTo = None
    op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    return rc, bool(op.fAnyOperationsAborted)


def recycle_markers():
    """枚举回收站 $I 记录里的原始路径（UTF-16LE，从 offset 28 起）。"""
    out = []
    for root in glob.glob('C:/$Recycle.Bin/*'):
        if not os.path.isdir(root):
            continue
        try:
            names = os.listdir(root)
        except Exception:
            continue
        for f in names:
            if not f.startswith('$I'):
                continue
            try:
                raw = open(os.path.join(root, f), 'rb').read()
                out.append(raw[28:].decode('utf-16-le', errors='ignore'))
            except Exception:
                pass
    return out


def size_of(path):
    if os.path.isfile(path):
        return os.path.getsize(path)
    n = 0
    for dp, dn, fn in os.walk(path):
        for f in fn:
            n += os.path.getsize(os.path.join(dp, f))
    return n


def main():
    assert os.path.isdir(DIR) and os.path.isfile(ZIP), 'sp6 dir/zip missing'
    assert os.path.isdir(HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp7'), 'sp7 not built'
    assert os.path.isfile(REPO + '/results/app/sp6_defect_snapshot_20261130/snapshot_manifest.json'), 'snapshot missing'

    items = []
    for label, path, needle in [
        ('sp6 zip', ZIP, 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp6.zip'),
        ('sp6 dir', DIR, 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'),
    ]:
        before = size_of(path)
        n_files = None
        if os.path.isdir(path):
            n_files = sum(len(fn) for dp, dn, fn in os.walk(path))
        t0 = time.time()
        rc, aborted = to_recycle(path)
        removed = not os.path.exists(path)
        marks = recycle_markers()
        hit = [m for m in marks if needle.lower() in m.lower()]
        rec = {'item': label, 'path': path.replace('/', '\\'), 'bytes_before': before,
               'n_files_before': n_files, 'rc': rc, 'aborted': aborted,
               'original_path_gone': removed, 'recycle_marker_found': bool(hit),
               'recycle_marker_sample': hit[:2], 'elapsed_s': round(time.time() - t0, 1)}
        items.append(rec)
        print(json.dumps(rec, ensure_ascii=False), flush=True)
        if not (removed and hit and rc == 0 and not aborted):
            raise RuntimeError('recycle verification failed for %s ⇒ STOP, do not touch the other item' % label)

    out = {
        'verdict': 'PASS',
        'retired_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'user_instruction': '2026-11-30 16:21 「sp6删除，重新打包」；历史已打包的包不动，只约束后续新包。',
        'method': 'Win32 SHFileOperationW FO_DELETE + FOF_ALLOWUNDO ⇒ 移入 Windows 回收站（可还原）',
        'reversible': True,
        'items': items,
        'lightweight_snapshot': 'results/app/sp6_defect_snapshot_20261130/snapshot_manifest.json',
        'rebuild_sources': [
            'Confucius4_LiveCaption_SpecialMVP_v1.0-sp7/ (sp6 的全部代码与资产，除 MT2 目录)',
            'hy_bench/ov/mt2-int8sym-cw-q/ (MT2 源，12 文件)',
            'Confucius4_LiveCaption_SpecialMVP_v1.0-sp5/ (只读基线)',
            'results/app/specialmvp_sp6_build.py + specialmvp_sp6_build.json',
        ],
        'sp7_replaces_sp6': True,
    }
    io.open(EVIDENCE, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=2))
    print('VERDICT PASS; evidence', EVIDENCE, flush=True)


if __name__ == '__main__':
    main()
