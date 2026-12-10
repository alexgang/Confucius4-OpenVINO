#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""APP-183 §一：重打 `LiveCaption_MiniMVP_v1.2.2_r2.zip`（**新文件名**，不覆盖任何旧产物）。

reviewer 原话：
  「`LiveCaption_MiniMVP_v1.2.2.zip` 改名为 `LiveCaption_MiniMVP_v1.2.2_HOLD.zip`（不删）。
    重打 `LiveCaption_MiniMVP_v1.2.2_r2.zip`。」

纪律（与 APP-179 / APP-055 一致）：
- **目标 zip 已存在 ⇒ 直接拒绝**（不覆盖任何旧产物）；
- 顶层目录名 = `LiveCaption_MiniMVP_v1.2.2`（**顶层带目录名**，只写文件条目，不写目录条目
  ⇒ 与 `_app148_zip_consistency.py` 的比对口径一致）；
- 文件清单 = `pkg_exclude.iter_package_files()`（与出包闸门同一套排除规则
  ⇒ 不含 `__pycache__` / 备份目录 / 用户音色目录 / 第三方示例音色）；
- 写 `ZIP + '.tmp'` → **校验**（条目数一致 + testzip） → `os.replace()` 原子改名
  ⇒ **失败时旧 zip 完好无损**；
- **绝不删除、绝不覆盖**任何既有 zip / 目录；
- 回报：zip 路径、字节数、条目数（**不做 SHA**，按 APP-173 §1）。
"""
import argparse
import json
import os
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
sys.path.insert(0, REPO)

import pkg_exclude                                                  # noqa: E402

HOME = os.path.dirname(REPO)

ap = argparse.ArgumentParser()
ap.add_argument('--pkg', required=True,
                help='客户包目录（顶层名须为 LiveCaption_MiniMVP_v1.2.2）')
ap.add_argument('--top', default='LiveCaption_MiniMVP_v1.2.2',
                help='zip 内顶层目录名')
ap.add_argument('--zip-name', default='LiveCaption_MiniMVP_v1.2.2_r2.zip',
                help='**zip 文件名**（与 --top 不同 ⇒ 新文件，不覆盖旧产物）')
ap.add_argument('--level', type=int, default=6)
ap.add_argument('--apply', action='store_true', help='真正写 zip（默认 dry-run）')
ap.add_argument('--out-json', default='')
a = ap.parse_args()

SRC = os.path.abspath(a.pkg)
TOP = a.top
ZIP = os.path.join(HOME, a.zip_name)
TMP = ZIP + '.tmp'


def main():
    if not os.path.isdir(SRC):
        print('源目录不存在：%s' % SRC)
        return 2
    if os.path.exists(ZIP):
        print('拒绝：zip 已存在（不覆盖旧产物）%s' % ZIP)
        return 2
    if os.path.basename(SRC) != TOP:
        print('拒绝：源目录顶层名(%s) != 要求的 zip 顶层名(%s)'
              % (os.path.basename(SRC), TOP))
        return 2

    files = list(pkg_exclude.iter_package_files(SRC))
    total_bytes = sum(sz for _, sz in files)
    print('源：%s\n  文件 %d 个 / %d B (%.3f GiB)'
          % (SRC, len(files), total_bytes, total_bytes / 1024 ** 3), flush=True)

    if not a.apply:
        print('dry-run：未写 zip（加 --apply 才真写）')
        print(json.dumps({'pkg': SRC, 'zip': ZIP, 'n_entries': len(files),
                          'src_bytes': total_bytes, 'top': TOP},
                         ensure_ascii=False))
        return 0

    t0 = time.time()
    n_done = 0
    with zipfile.ZipFile(TMP, 'w', zipfile.ZIP_DEFLATED,
                         compresslevel=a.level, allowZip64=True) as zf:
        for rel, _sz in files:
            full = os.path.join(SRC, rel.replace('/', os.sep))
            zf.write(full, '%s/%s' % (TOP, rel))
            n_done += 1
            if n_done % 2000 == 0 or n_done == len(files):
                el = time.time() - t0
                print('  %6d/%d  %5.1f%%  %6.1f s  zip %.2f GiB'
                      % (n_done, len(files), 100.0 * n_done / len(files), el,
                         os.path.getsize(TMP) / 1024 ** 3), flush=True)

    # 校验：条目数一致 + CRC 自检
    with zipfile.ZipFile(TMP, 'r') as zf:
        infos = zf.infolist()
        bad = zf.testzip()
        # 🔴🔴 APP-183 §一：**websockets 必须在 zip 里**（旧 zip 就是漏了它 ⇒ EXT 起不来）
        ws = [n for n in zf.namelist()
              if '/site-packages/websockets/' in n.replace('\\', '/')]
        ws_meta = [n for n in zf.namelist()
                   if 'websockets' in n.split('/')[-1]
                   and n.endswith('.dist-info/METADATA')]
    size = os.path.getsize(TMP)
    ok = (len(infos) == len(files) and bad is None and size > 0
          and len(ws) > 0)
    print('\n完成：%.1f s' % (time.time() - t0))
    print('  zip 字节数 = %d (%.3f GiB)' % (size, size / 1024 ** 3))
    print('  zip 条目数 = %d（写入 %d）一致=%s' % (len(infos), len(files),
                                                len(infos) == len(files)))
    print('  testzip 首个坏文件 = %s' % bad)
    print('  压缩率 = %.1f%%' % (100.0 * size / total_bytes))
    print('  🔴 websockets 条目 = %d 个（METADATA %d 个）⇒ %s'
          % (len(ws), len(ws_meta), 'OK' if ws else '缺失！EXT 会起不来'))
    if not ok:
        print('结果：FAIL（不落正式 zip，保留 .tmp 供查）')
        return 1
    os.replace(TMP, ZIP)
    print('  原子改名 ⇒ %s' % ZIP)
    print('结果：OK')
    if a.out_json:
        with open(a.out_json, 'w', encoding='utf-8') as f:
            f.write(json.dumps({
                'zip': ZIP, 'bytes': size, 'n_entries': len(infos),
                'src_bytes': total_bytes, 'src_files': len(files),
                'top': TOP, 'testzip_bad': bad,
                'websockets_entries': len(ws),
                'websockets_metadata': len(ws_meta),
                'compress_ratio_pct': round(100.0 * size / total_bytes, 2),
                'wall_s': round(time.time() - t0, 1),
            }, ensure_ascii=False, indent=1))
        print('SAVED', a.out_json)
    return 0


if __name__ == '__main__':
    sys.exit(main())
