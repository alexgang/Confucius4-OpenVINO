"""APP-158 §1：README 改了 + EXT 同步了 ⇒ 包内 MANIFEST 的 n_files/bytes 必须与包实际一致。

APP-153 §5：MANIFEST 的 n_files/bytes 必须在打 zip 时与包一致。
本脚本是 app157_manifest_fix.py 的**幂等版**（APP-157 那版 `assert old != (n_files, n_bytes)`
⇒ 已经是正确值时会直接 assert 失败 ⇒ 本轮必须先修这个坑）。

纪律：写前备份；临时文件 → `os.replace`；写后逐字节复核 + 重新解析 JSON。
"""
import io
import json
import os
import shutil
from pathlib import Path

PKG = Path(r'C:\Users\Trekker-PLT')
PKG = Path(r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.1')
MF = PKG / 'app' / 'MANIFEST.json'
BAKDIR = Path(r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app158_removed_bak')
BAK = BAKDIR / 'MANIFEST.json.bak_app158_counts'
TAG = '.tmp_app158_counts'

files = [p for p in PKG.rglob('*') if p.is_file()]
n_files = len(files)
n_bytes = sum(p.stat().st_size for p in files)
raw = MF.read_bytes()
d = json.loads(raw.decode('utf-8'))
old = (d['n_files'], d['bytes'])
print('包实际：n_files=%d bytes=%d' % (n_files, n_bytes))
print('MANIFEST 原值：%s' % (old,))

if old == (n_files, n_bytes):
    print('已是正确值 ⇒ 无需改（幂等跳过）；MANIFEST 逐字节未动')
    raise SystemExit(0)

d['n_files'], d['bytes'] = n_files, n_bytes
new_raw = (json.dumps(d, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
BAKDIR.mkdir(parents=True, exist_ok=True)
if not BAK.exists():
    shutil.copy2(MF, BAK)
tmp = MF.with_name(MF.name + TAG)
tmp.write_bytes(new_raw)
os.replace(tmp, MF)
assert MF.read_bytes() == new_raw, '写后逐字节复核失败'
d2 = json.loads(MF.read_bytes().decode('utf-8'))
assert (d2['n_files'], d2['bytes']) == (n_files, n_bytes), '写后值不符'
assert not list(PKG.glob('MANIFEST.json.tmp_*')), '残留临时文件'
print('MANIFEST %s -> (%d, %d)；bytes %d -> %d；备份 %s'
      % (old, n_files, n_bytes, len(raw), len(new_raw), BAK.name))
