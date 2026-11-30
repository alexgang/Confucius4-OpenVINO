# -*- coding: utf-8 -*-
"""sp6 退役前轻量快照：保留缺陷反证材料与元数据指纹（不复制 14 GB 模型）。"""
import hashlib
import io
import json
import os
import shutil
from datetime import datetime

HOME = 'C:/Users/Trekker-PTL'
SP6 = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'
ZIP = HOME + '/shared/specialmvp/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6.zip'
OUT = HOME + '/confucius4-openvino/results/app/sp6_defect_snapshot_20261130'
KEEP = ['app/translator.py', 'app/MANIFEST.json', 'release.json', 'README_zh.md',
        'README_en.md', 'package_profile.json']


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


os.makedirs(OUT, exist_ok=True)
rows = []
for rel in KEEP:
    src = os.path.join(SP6, rel)
    dst = os.path.join(OUT, rel.replace('/', '__'))
    shutil.copy2(src, dst)
    rows.append({'path': rel, 'bytes': os.path.getsize(src), 'sha256': sha(src),
                 'snapshot': os.path.relpath(dst, HOME + '/confucius4-openvino').replace('\\', '/')})

mtdir = os.path.join(SP6, 'models', 'mt')
mt = []
for dp, dn, fn in os.walk(mtdir):
    for f in sorted(fn):
        p = os.path.join(dp, f)
        mt.append({'path': os.path.relpath(p, mtdir).replace('\\', '/'),
                   'bytes': os.path.getsize(p), 'sha256': sha(p)})

z = os.stat(ZIP)
out = {
    'snapshot_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'reason': '用户 2026-11-30 16:21 指令「sp6删除，重新打包」；sp6 为坏包（代码默认 mt3 但包内只有 mt2 资产）。',
    'sp6_dir': SP6.replace('/', '\\'),
    'sp6_dir_files': 41376,
    'sp6_dir_bytes': 14232303114,
    'sp6_zip': ZIP.replace('/', '\\'),
    'sp6_zip_bytes': z.st_size,
    'sp6_zip_mtime': datetime.fromtimestamp(z.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
    'sp6_zip_sha256_known': '9844cb0bc0691ff8dd8794ff624204e8b9d3aefea9fc6364eef7c20b9d165794',
    'defect': ('app/translator.py 默认 _MT_DIR=mt3-int8sym-cw-q，'
               '但 models/mt/ 只有 mt2-int8sym-cw-q ⇒ DEFAULT_MODEL 不存在、'
               'mt_available(auto)=False。参见 results/app/specialmvp_sp7_verify.json 反证组。'),
    'kept_files': rows,
    'models_mt_inventory': mt,
    'rebuild_sources': ['Confucius4_LiveCaption_SpecialMVP_v1.0-sp5/ (只读基线)',
                        'results/app/specialmvp_sp6_build.py',
                        'results/app/specialmvp_sp6_build.json'],
}
io.open(os.path.join(OUT, 'snapshot_manifest.json'), 'w', encoding='utf-8').write(
    json.dumps(out, ensure_ascii=False, indent=2))
print(json.dumps({'verdict': 'PASS', 'kept_files': len(rows), 'mt_inventory': len(mt),
                  'snapshot_dir': OUT, 'manifest_bytes': os.path.getsize(
                      os.path.join(OUT, 'snapshot_manifest.json'))}, ensure_ascii=False, indent=1))
