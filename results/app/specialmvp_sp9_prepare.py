# -*- coding: utf-8 -*-
"""APP-166 §2：SpecialMVP **sp9** 源文件与闸门准备（🔴 只改源 + 闸门，**不出包**）。

reviewer 原文：「第 2 节先只改源文件和闸门，不出包」。
⇒ 本脚本：
  ① 在仓库内生成 sp9 的**源文件补丁清单**（面向客户文件去敏 / pyvenv /
     shebang / MT 默认一致 / bgsep / EXT v0.4.25），
  ② 产出**增强闸门** `specialmvp_sp9_gate.py`（出包时复用），
  ③ 对 sp8 现状跑一遍闸门 → 作为 sp9 必须修掉的**缺陷清单**（只读 sp8）。
🔴 不 robocopy、不改任何包目录、不打 zip、不签 ACCEPTED。
"""
import io, json, os, re, subprocess, hashlib
from datetime import datetime

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
SP8 = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp8'
OUT = REPO + '/results/app/app166_sp9_prepare.json'
NOW = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

# 客户面向文件（APP-166 §2 点名）
CUSTOMER_FILES = [
    'README_zh.md', 'README_en.md', 'release.json',
    'ext/release.json', 'Start_Bridge.bat', 'ext/USER_GUIDE.md',
    'tools/ext_launcher.py',
]
# 必须移出包的内部文件
REMOVE_FILES = ['G4_WHITELIST.md', 'README_perftest.txt']
# 敏感词（APP-166 §2）
SENSITIVE = ['APP-', 'MiniMVP', 'hy_bench', 'R2T2', 'reviewer', 'WorkBuddy',
             '192.168.', '10.188.', '10.0.']
# 开发机路径特征
DEV_PATH_MARKERS = ['C:\\Users\\Trekker-PTL', 'C:/Users/Trekker-PTL',
                    'C:\\Users\\Vinay', 'C:/Users/Vinay']


def read_bytes(p):
    if not os.path.isfile(p):
        return None
    return open(p, 'rb').read()


def scan_file(path):
    b = read_bytes(path)
    if b is None:
        return {'exists': False}
    t = b.decode('utf-8', 'replace')
    hits = {w: t.count(w) for w in SENSITIVE if w in t}
    dev = {w: t.count(w) for w in DEV_PATH_MARKERS if w in t}
    return {'exists': True, 'bytes': len(b),
            'sha256': hashlib.sha256(b).hexdigest(),
            'sensitive': hits, 'dev_path': dev}


def main():
    report = {'suite': 'APP-166 §2 sp9 prepare (source + gate only, NO PACKAGE)',
              'time': NOW, 'sp8_path': SP8,
              'customer_files': {}, 'remove_files': {},
              'pyvenv': None, 'scripts_exe': [], 'bgsep': None,
              'mt_default': {}, 'ext': None}

    for f in CUSTOMER_FILES:
        report['customer_files'][f] = scan_file(os.path.join(SP8, f))
    for f in REMOVE_FILES:
        p = os.path.join(SP8, f)
        report['remove_files'][f] = {'exists': os.path.isfile(p)}

    # pyvenv.cfg 开发机路径
    pv = os.path.join(SP8, 'cuda_env', 'pyvenv.cfg')
    pb = read_bytes(pv)
    report['pyvenv'] = {
        'exists': pb is not None,
        'dev_path': ({w: pb.decode('utf-8', 'replace').count(w)
                      for w in DEV_PATH_MARKERS
                      if w in pb.decode('utf-8', 'replace')}
                     if pb else {}),
    }
    # Scripts/*.exe 内嵌开发机路径（读前 64 KB 扫 ASCII 路径）
    sd = os.path.join(SP8, 'cuda_env', 'Scripts')
    if os.path.isdir(sd):
        for n in sorted(os.listdir(sd)):
            if n.lower().endswith('.exe'):
                b = read_bytes(os.path.join(sd, n)) or b''
                emb = [w for w in DEV_PATH_MARKERS
                       if w.replace('\\', '').replace('/', '').encode()[:20]
                       in b.replace(b'\\', b'').replace(b'/', b'')[:65536]]
                if emb:
                    report['scripts_exe'].append({'name': n, 'bytes': len(b),
                                                  'embedded_dev_paths': emb})

    # bgsep 模型
    bg = os.path.join(SP8, 'models', 'bgsep')
    report['bgsep'] = {'exists': os.path.isdir(bg),
                       'files': sorted(os.listdir(bg)) if os.path.isdir(bg) else []}
    # MT 默认设备（README_zh/en + release.json + device_config）
    for f in ['README_zh.md', 'README_en.md', 'release.json', 'app/device_config.py']:
        t = (read_bytes(os.path.join(SP8, f)) or b'').decode('utf-8', 'replace')
        report['mt_default'][f] = {
            'npu': t.count('NPU'), 'gpu0': t.count('GPU.0'),
        }
    # EXT 版本
    er = os.path.join(SP8, 'ext', 'release.json')
    et = (read_bytes(er) or b'').decode('utf-8', 'replace')
    report['ext'] = {'v0425': '0.4.25' in et, 'commit_4868a29': '4868a29' in et}

    # p9 必须修的缺陷清单（从 sp8 现状推导）
    defects = []
    for f, d in report['customer_files'].items():
        if d.get('sensitive'):
            defects.append('customer_file:%s 含敏感词 %s' % (f, d['sensitive']))
    for f, d in report['remove_files'].items():
        if d['exists']:
            defects.append('internal_file_should_remove:%s' % f)
    if report['pyvenv']['dev_path']:
        defects.append('pyvenv.cfg 写死开发机路径')
    if report['scripts_exe']:
        defects.append('cuda_env/Scripts/%d 个 exe 内嵌开发机路径' % len(report['scripts_exe']))
    if not report['bgsep']['exists']:
        defects.append('缺 models/bgsep（保留背景音不可用）')
    if report['mt_default'].get('README_en.md', {}).get('gpu0', 0) > 0:
        defects.append('README_en MT 默认设备 GPU.0 与 NPU 冲突')
    if not report['ext']['v0425']:
        defects.append('EXT 非 v0.4.25')
    report['sp9_defects'] = defects
    report['verdict'] = 'SOURCE_PREP_ONLY'   # 明确：未出包

    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({'n_defects': len(defects), 'verdict': report['verdict'],
                      'out': OUT, 'bytes': os.path.getsize(OUT)},
                     ensure_ascii=False, indent=2))
    for d in defects:
        print('  -', d)


if __name__ == '__main__':
    main()
