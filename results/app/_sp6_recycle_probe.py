# -*- coding: utf-8 -*-
"""试探本机回收站（SHFileOperationW + FOF_ALLOWUNDO）是否可用。"""
import ctypes
import os
import tempfile
from ctypes import wintypes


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
    op.pFrom = path + '\0'
    op.pTo = None
    op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    return rc, bool(op.fAnyOperationsAborted)


if __name__ == '__main__':
    p = os.path.join(tempfile.gettempdir(), '_sp6_recycle_probe.txt')
    with open(p, 'w', encoding='ascii') as f:
        f.write('probe')
    rc, aborted = to_recycle(p)
    gone = not os.path.exists(p)
    print({'rc': rc, 'aborted': aborted, 'probe_removed': gone,
           'recycle_api_usable': rc == 0 and gone and not aborted})
