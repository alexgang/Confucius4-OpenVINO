# -*- coding: utf-8 -*-
"""SpecialMVP **v1.0-sp8** 打 zip（两遍，收敛才落位）。

沿用 sp7 的做法（`_app537_zip_specialmvp.py`）：
  · ZIP_STORED（不压缩，IR/bin 权重压不动）＋ allowZip64（>4 GiB 必须）；
  · **两遍**：第 1 遍量体积 → 回填 README 的「包体积（实测）」行
    → 第 2 遍再打 → 两遍体积**必须收敛**；
  · 🔴 **先判收敛、再落位**（不收敛 ⇒ 临时文件保留并报清楚，**不**写到最终路径）。

纪律：
- 旧包/旧 zip 一律不覆盖、不删（APP-055）；
- 包内禁 `.pyc` / 黑名单（bridge_token*.txt / *.pid / *.log）⇒ **只断言不删**
  （本机安全删除 shim 会把删除转回收站且会失败）；
- README 只改「包体积」那一行（**不重写整份 README**）。
"""
from __future__ import annotations

import io
import json
import os
import time
import zipfile

HOME = 'C:/Users/Trekker-PTL'
PKG = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp8'
PKG_NAME = 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp8'
ZIP = HOME + '/shared/specialmvp/' + PKG_NAME + '.zip'
REPORT = (HOME + '/confucius4-openvino/results/app/specialmvp_sp8_zip.json')
NUM_WIDTH = 16

ev = {'zip': ZIP, 'pkg': PKG, 'actions': []}


def dir_stats(root):
    n = 0
    total = 0
    for dp, dn, fn in os.walk(root):
        for f in fn:
            try:
                total += os.path.getsize(os.path.join(dp, f))
                n += 1
            except OSError:
                pass
    return n, total


def fmt_num(v):
    """固定宽度数字（⇒ README 长度不随数字变化 ⇒ 两遍 zip 收敛）。"""
    return ('%*s' % (NUM_WIDTH, format(int(v), ',')))


def readme_size_line(n_files, dir_bytes, zip_bytes):
    return ('* **包体积（实测）**：解压后 **%s 个文件 / %s B（%.3f GiB）**；'
            'zip **%s B**。'
            % ('{:,}'.format(n_files), fmt_num(dir_bytes),
               dir_bytes / 1024 ** 3, fmt_num(zip_bytes)))


def patch_readme(n_files, dir_bytes, zip_bytes):
    """只改「包体积（实测）」那一行（定点替换 + 唯一命中断言）。"""
    line = readme_size_line(n_files, dir_bytes, zip_bytes)
    for rel in ('README_zh.md',):
        p = os.path.join(PKG, rel)
        if not os.path.isfile(p):
            continue
        raw = io.open(p, 'rb').read()
        txt = raw.decode('utf-8')
        hits = [ln for ln in txt.splitlines()
                if ln.startswith('* **包体积（实测）**')]
        if len(hits) != 1:
            raise RuntimeError('%s 的「包体积」行命中 %d 次（应恰好 1 次）'
                               % (rel, len(hits)))
        txt2 = txt.replace(hits[0], line)
        tmp = p + '.tmp_sp8'
        with io.open(tmp, 'wb') as f:
            f.write(txt2.encode('utf-8'))
        os.replace(tmp, p)
        assert io.open(p, 'rb').read() == txt2.encode('utf-8')
        ev['actions'].append('%s: 包体积行已回填（%s）' % (rel, line[:70]))
    return line


def count_pyc(root):
    n = 0
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.endswith('.pyc'):
                n += 1
    return n


def find_blacklist(root):
    out = []
    for dp, dn, fn in os.walk(root):
        for f in fn:
            low = f.lower()
            if ('bridge_token' in low or low.endswith('.pid')
                    or low.endswith('.log')):
                out.append(os.path.join(dp, f))
    return out


def main():
    t0 = time.time()
    assert os.path.isdir(PKG), 'sp8 目录不存在'
    assert not os.path.exists(ZIP), 'sp8 zip 已存在 ⇒ 拒绝覆盖（APP-055）'
    os.makedirs(os.path.dirname(ZIP), exist_ok=True)

    # ① 打 zip 前只**断言**（本机安全删除 shim 会把删除转回收站且会失败 ⇒ 不能删）
    n_pyc = count_pyc(PKG)
    black = find_blacklist(PKG)
    n_empty_pyc = 0
    for dp, dn, _fn in os.walk(PKG):
        for d in dn:
            if d == '__pycache__':
                try:
                    if not os.listdir(os.path.join(dp, d)):
                        n_empty_pyc += 1
                except OSError:
                    pass
    ev['pre_zip'] = {
        'n_pyc': n_pyc, 'n_blacklist': len(black),
        'n_empty_pycache_dirs': n_empty_pyc,
        'note': '🔴 本机安全删除 shim 把删除转回收站且会失败 ⇒ **不删**，只断言；'
                '空的 __pycache__ 目录**不进 zip**（zipfile 只写文件）',
    }
    if n_pyc:
        raise RuntimeError('打 zip 前仍有 %d 个 .pyc' % n_pyc)
    if black:
        raise RuntimeError('打 zip 前仍有黑名单文件：%s'
                           % [os.path.relpath(b, PKG) for b in black[:5]])

    # ② 两遍打包
    sizes = []
    n_files0, dir_bytes0 = dir_stats(PKG)
    patch_readme(n_files0, dir_bytes0, 0)
    for i in range(2):
        t1 = time.time()
        tmp = ZIP + '.tmp'
        with zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_STORED,
                             allowZip64=True) as zf:
            for dp, _dn, fn in os.walk(PKG):
                for f in fn:
                    p = os.path.join(dp, f)
                    arc = os.path.join(PKG_NAME, os.path.relpath(p, PKG))
                    zf.write(p, arc.replace('\\', '/'))
        sz = os.path.getsize(tmp)
        sizes.append(sz)
        n_files, dir_bytes = dir_stats(PKG)
        line = patch_readme(n_files, dir_bytes, sz)
        ev['actions'].append('zip pass %d: %d B (%.1f s)'
                             % (i + 1, sz, time.time() - t1))
        if i == 0:
            try:
                os.remove(tmp)
            except OSError as e:
                raise RuntimeError('第 1 遍临时 zip 删除失败（%s）⇒ 请手工处理：%s'
                                   % (e, tmp))
        else:
            # 🔴 **先判收敛、再落位**（不收敛 ⇒ 不写到最终路径）
            if len(set(sizes)) != 1:
                raise RuntimeError('zip 体积未收敛（%s）⇒ **不落位**，'
                                   '临时文件保留在：%s' % (sizes, tmp))
            os.replace(tmp, ZIP)

    # ③ 复核
    n_files, dir_bytes = dir_stats(PKG)
    with zipfile.ZipFile(ZIP, 'r') as zf:
        names = zf.namelist()
        zpyc = [n for n in names if n.endswith('.pyc') or '__pycache__/' in n]
        zblack = [n for n in names
                  if '/bridge_token' in n or n.endswith('.pid')
                  or n.endswith('.log')]
        zint4 = [n for n in names if 'int4' in n.lower()]
    ev['verify'] = {
        'n_files_dir': n_files, 'n_entries_zip': len(names),
        'n_files_match': len(names) == n_files,
        'pyc_in_zip': len(zpyc), 'blacklist_in_zip': len(zblack),
        'int4_in_zip': len(zint4),
        'zip_bytes': os.path.getsize(ZIP),
        'dir_bytes': dir_bytes,
    }
    if zpyc or zblack:
        raise RuntimeError('zip 内有 .pyc/黑名单：%s' % (zpyc[:3] + zblack[:3]))
    if len(names) != n_files:
        raise RuntimeError('zip 条目数 %d != 目录文件数 %d'
                           % (len(names), n_files))
    ev['elapsed_s'] = round(time.time() - t0, 1)
    with io.open(REPORT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(ev, ensure_ascii=False, indent=1))
    print('zip：%s' % ZIP)
    print('  bytes      : %d' % ev['verify']['zip_bytes'])
    print('  文件数     : %d（zip 条目 %d，一致=%s）'
          % (n_files, len(names), ev['verify']['n_files_match']))
    print('  .pyc/黑名单: %d / %d' % (len(zpyc), len(zblack)))
    print('  两遍体积   : %s（收敛=%s）' % (sizes, len(set(sizes)) == 1))


if __name__ == '__main__':
    print('PID=' + str(os.getpid()), flush=True)
    main()
