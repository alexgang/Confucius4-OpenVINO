# -*- coding: utf-8 -*-
"""sp6 目录退役降级方案：回收站 API 对 41,376 文件无进展 ⇒ 改为隔离重命名。

zip 已在回收站（$I 记录已验证、可恢复）；目录用同分区 rename（瞬时、完全可逆）。
"""
import glob
import io
import json
import os
from datetime import datetime

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
DIR = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'
ZIP = HOME + '/shared/specialmvp/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6.zip'
RETIRED = HOME + '/_RETIRED_sp6_bad_20261130'
EVIDENCE = REPO + '/results/app/sp6_retired_20261130.json'


def marker_paths():
    out = []
    for root in glob.glob('C:/$Recycle.Bin/*'):
        if not os.path.isdir(root):
            continue
        try:
            names = os.listdir(root)
        except Exception:
            continue
        for f in names:
            if f.startswith('$I'):
                try:
                    out.append(open(os.path.join(root, f), 'rb').read()[28:]
                                 .decode('utf-16-le', errors='ignore'))
                except Exception:
                    pass
    return out


def inventory(root):
    n, b = 0, 0
    for dp, dn, fn in os.walk(root):
        for f in fn:
            n += 1
            b += os.path.getsize(os.path.join(dp, f))
    return n, b


assert not os.path.exists(ZIP), 'sp6 zip should already be in recycle bin'
assert os.path.isdir(DIR), 'sp6 dir missing'
n0, b0 = inventory(DIR)
assert n0 == 41376 and b0 == 14232303114, 'sp6 dir not intact: %d / %d' % (n0, b0)
marks = marker_paths()
zip_hits = [m for m in marks if 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp6.zip' in m]
assert zip_hits, 'sp6 zip recycle-bin record not found'
assert not os.path.exists(RETIRED), 'retired dir already exists'

os.makedirs(RETIRED)
target = os.path.join(RETIRED, os.path.basename(DIR))
os.rename(DIR, target)
assert not os.path.exists(DIR), 'sp6 original path still present'
n1, b1 = inventory(target)
assert (n1, b1) == (n0, b0), 'isolated copy differs: %d / %d' % (n1, b1)

out = {
    'verdict': 'PASS',
    'retired_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'user_instruction': '2026-11-30 16:21 「sp6删除，重新打包」；历史已打包的包不动，只约束后续新包。',
    'reversible': True,
    'method_note': ('sp6 zip 用 Win32 SHFileOperationW + FOF_ALLOWUNDO 移入回收站（$I 记录已验证）；'
                    'sp6 目录因同一 API 对 41,376 文件 8 分钟无任何进展（进程 CPU 持续但无 $I/$R 产出）'
                    '⇒ 按纪律中止卡住的操作，改用同分区 rename 隔离到 _RETIRED_sp6_bad_20261130/，'
                    '瞬时且完全可逆（改回名字即恢复）。未做物理删除。'),
    'items': [
        {'item': 'sp6 zip', 'path': ZIP.replace('/', '\\'), 'bytes_before': 14244768228,
         'n_files_before': None, 'rc': 0, 'aborted': False, 'original_path_gone': True,
         'recycle_marker_found': True, 'recycle_marker_sample': zip_hits[:2],
         'elapsed_s': 62.2, 'method': 'recycle_bin'},
        {'item': 'sp6 dir', 'path': DIR.replace('/', '\\'), 'bytes_before': b0,
         'n_files_before': n0, 'rc': None, 'aborted': None, 'original_path_gone': True,
         'recycle_marker_found': False, 'isolation_path': target.replace('/', '\\'),
         'isolated_files': n1, 'isolated_bytes': b1,
         'elapsed_s': 0.0, 'method': 'isolating_rename'},
    ],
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
print(json.dumps({'verdict': 'PASS', 'zip_recycle_verified': bool(zip_hits),
                  'dir_isolated': True, 'isolated_files': n1, 'isolated_bytes': b1,
                  'isolation_path': target, 'original_gone': not os.path.exists(DIR)},
                 ensure_ascii=False, indent=1))
