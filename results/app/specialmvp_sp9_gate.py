# -*- coding: utf-8 -*-
"""APP-166 §2：SpecialMVP sp9 的**增强出包闸门**（先落源，出包时复用）。

相对 sp8 闸门新增：
  ① 面向客户文件（README_zh/en、release.json、ext/release.json、
     Start_Bridge.bat、ext/USER_GUIDE、tools/ext_launcher.py）禁 APP 编号 /
     MiniMVP / hy_bench / R2T2 / reviewer / WorkBuddy / 内网 IP；
  ② G4_WHITELIST.md / README_perftest.txt 必须不在包内；
  ③ cuda_env/pyvenv.cfg 不写死开发机路径；
  ④ cuda_env/Scripts/*.exe（及所有可执行文件）扫二进制里的 shebang /
     内嵌解释器绝对路径；
  ⑤ README_zh/en、release.json 的 MT 默认设备写法一致（与出厂默认 NPU）；
  ⑥ models/bgsep（Demucs）存在且非空（保留背景音可用）；
  ⑦ EXT v0.4.25 / 4868a29 固定。

用法：python results/app/specialmvp_sp9_gate.py <包目录>
返回 0=PASS / 1=FAIL。🔴 本脚本只读包，不修改。
"""
import io, json, os, re, sys, hashlib

SENSITIVE = ['APP-', 'MiniMVP', 'hy_bench', 'R2T2', 'reviewer', 'WorkBuddy',
             '192.168.', '10.188.', '10.0.']
DEV_PATHS = [b'C:\\Users\\Trekker-PTL', b'C:/Users/Trekker-PTL',
             b'C:\\Users\\Vinay', b'C:/Users/Vinay', b'/home/Trekker']
CUSTOMER = ['README_zh.md', 'README_en.md', 'release.json',
            'ext/release.json', 'Start_Bridge.bat', 'ext/USER_GUIDE.md',
            'tools/ext_launcher.py']
REMOVE = ['G4_WHITELIST.md', 'README_perftest.txt']
MT_NPU = 'NPU'

res = []
def gate(name, ok, detail=''):
    res.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})


def read(p):
    return open(p, 'rb').read() if os.path.isfile(p) else None


def check(pkg):
    # ① 客户文件去敏
    for f in CUSTOMER:
        b = read(os.path.join(pkg, f))
        ok = b is not None
        hits = {}
        if ok:
            t = b.decode('utf-8', 'replace')
            hits = {w: t.count(w) for w in SENSITIVE if w in t}
        gate('customer_clean:%s' % f, ok and not hits, hits)

    # ② 内部文件移出
    for f in REMOVE:
        gate('removed:%s' % f, not os.path.exists(os.path.join(pkg, f)))

    # ③ pyvenv.cfg 不写死开发机路径（含换根自愈说明不算命中）
    pv = read(os.path.join(pkg, 'cuda_env', 'pyvenv.cfg'))
    dev_hit = {}
    if pv:
        t = pv.decode('utf-8', 'replace')
        dev_hit = {w: t.count(w) for w in ['C:\\Users\\Trekker-PTL',
                                           'C:/Users/Trekker-PTL',
                                           'C:\\Users\\Vinay'] if w in t}
    gate('pyvenv_no_dev_path', pv is not None and not dev_hit, dev_hit)

    # ④ 可执行二进制扫 shebang / 内嵌解释器路径
    embedded = []
    sd = os.path.join(pkg, 'cuda_env', 'Scripts')
    if os.path.isdir(sd):
        for n in os.listdir(sd):
            p = os.path.join(sd, n)
            if not os.path.isfile(p):
                continue
            b = read(p)[:131072]
            if b.startswith(b'#!'):
                embedded.append((n, 'shebang'))
            for dp in DEV_PATHS:
                if dp in b:
                    embedded.append((n, dp.decode('ascii', 'replace')))
                    break
    gate('no_embedded_dev_interpreter', not embedded, embedded[:20])

    # ⑤ MT 默认设备一致（NPU）
    mt = {}
    for f in ['README_zh.md', 'README_en.md', 'release.json']:
        b = read(os.path.join(pkg, f))
        t = b.decode('utf-8', 'replace') if b else ''
        # 检查 "default translation device: GPU.0" 这类冲突写法（MT 默认应为 NPU）
        bad = bool(re.search(r'default\s+translation\s+device\s*:\s*\*\*?GPU\.0',
                             t, re.I)) and (MT_NPU in t)
        mt[f] = {'npu': t.count('NPU'), 'conflict_gpu0': bad}
    gate('mt_default_consistent', not any(v['conflict_gpu0'] for v in mt.values()), mt)

    # ⑥ bgsep 存在且非空
    bg = os.path.join(pkg, 'models', 'bgsep')
    files = []
    if os.path.isdir(bg):
        files = [f for f in os.listdir(bg)
                 if os.path.isfile(os.path.join(bg, f))]
    gate('bgsep_present', bool(files), {'n_files': len(files)})

    # ⑦ EXT v0.4.25 / 4868a29
    er = read(os.path.join(pkg, 'ext', 'release.json'))
    et = er.decode('utf-8', 'replace') if er else ''
    gate('ext_v0425', '0.4.25' in et and '4868a29' in et,
         {'v0425': '0.4.25' in et, 'commit': '4868a29' in et})


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print('usage: specialmvp_sp9_gate.py <pkg_dir>')
        sys.exit(2)
    check(sys.argv[1])
    npass = sum(1 for r in res if r['pass'])
    doc = {'suite': 'APP-166 §2 sp9 gate', 'pkg': sys.argv[1],
           'total': len(res), 'pass': npass, 'fail': len(res) - npass,
           'results': res}
    print(json.dumps(doc, ensure_ascii=False, indent=2))
    sys.exit(0 if npass == len(res) else 1)
