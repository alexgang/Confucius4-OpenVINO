# -*- coding: utf-8 -*-
r"""APP-179 第 4 步：隔离解压冒烟（**修正判据**版，只重跑冒烟检查，不重跑三轮实跑）。

🔴 v1 的两处**判据过宽**（实测确认**不是产品缺陷**）：
  ① `pyvenv_relative_home`：包内 python 是**嵌入式**（`python.exe` + `Lib/` +
     `Scripts/` 直接铺开，**不是 venv**）⇒ **本就没有 pyvenv.cfg**
     ⇒ 判据改成「无 pyvenv.cfg，或有且 home 是相对路径」。
     （APP-176 §3 的原意是「pyvenv 用相对路径」，嵌入式包天然满足。）
  ② `no_cuda_artifacts`：原判据按**文件名含 cuda** ⇒ 误命中第三方库自带的
     CUDA 源文件（numba/cuda/*、transformers/kernels/*/cuda/*）—— 那些是
     **纯源码/头文件**，不是 CUDA 运行时。
     ⇒ 判据改成 APP-176 §0「不带 CUDA」的真实口径：
        **无 CUDA 运行时/边车**（app/tts_cuda.py、app/tts_cuda_sidecar.py、
        cuda_env/、tools/cuda_env/、nv*.dll、cudnn/cublas dll）。

三项实跑的 PASS/FAIL 不重跑（三轮已在 v1 里跑完且全部 PASS，证据在
`results/app/app177_regress_v3/three_runs/summary.json`）。
"""
import io
import json
import os
import re
import sys

ISO = r'C:\lc122_iso'
THREE = r''
THREE = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app177_regress_v3\three_runs'
OUT = os.path.join(os.path.dirname(THREE), 'isolated_smoke.json')

res = {}


def gate(name, ok, detail=''):
    res.setdefault('gates', []).append(
        {'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('%-34s %s  %s' % (name, 'PASS' if ok else 'FAIL', str(detail)[:150]))


pkg = None
for d in sorted(os.listdir(ISO)):
    p = os.path.join(ISO, d)
    if os.path.isdir(p) and os.path.isfile(os.path.join(p, 'app',
                                                        'live_caption_app.py')):
        pkg = p
        break
assert pkg, '解压后找不到包根'
res['pkg'] = pkg

# ① 隔离路径
gate('isolated_path_no_dev_refs',
     ('Trekker-PLT' not in pkg and 'confucius4-openvino' not in pkg), pkg)

# ② pyvenv：嵌入式包无 pyvenv.cfg；有则 home 必须相对
# 🔴🔴 APP-182 §一（reviewer 裁定）：「有 pyvenv.cfg 才检查」⇒ 无则判 N/A。
pv = os.path.join(pkg, 'python', 'pyvenv.cfg')
if not os.path.isfile(pv):
    gate('pyvenv_relative_home', True,
         'N/A：包内是嵌入式完整 python 目录（非 venv）⇒ 本就没有 pyvenv.cfg '
         '⇒ 天然不含绝对路径')
else:
    txt = open(pv, encoding='utf-8', errors='replace').read()
    home = re.search(r'^home\s*=\s*(.+)$', txt, re.M)
    hv = home.group(1).strip() if home else ''
    gate('pyvenv_relative_home', (not hv) or not os.path.isabs(hv),
         {'home': hv})

# ③ 关键文件
must = ['app/live_caption_app.py', 'app/tts_worker.py', 'app/app165_finalize.py',
        'app/bridge_bootstrap.py', 'app/npu_turbo.py', 'app/MANIFEST.json',
        'ext/bridge/bridge.py', 'ext/bridge/config.py', 'ext/release.json',
        'models/qwen3tts/voices/preset_A.wav', 'release.json',
        'package_profile.json', 'README_zh.md', 'README_en.md']
missing = [m for m in must if not os.path.isfile(os.path.join(pkg, m.replace('/', os.sep)))]
gate('must_files_present', not missing, {'missing': missing, 'checked': len(must)})

# ④ 无开发机路径
leaks = []
for rel in ('app/live_caption_app.py', 'app/tts_worker.py', 'Start_Bridge.bat',
            'Start_LiveCaption.bat', 'README_zh.md', 'README_en.md',
            'ext/bridge/bridge.py', 'ext/bridge/config.py'):
    fp = os.path.join(pkg, rel.replace('/', os.sep))
    if not os.path.isfile(fp):
        continue
    txt = open(fp, encoding='utf-8', errors='replace').read()
    for pat in (r'C:\\Users\\Trekker-PTL', 'C:/Users/Trekker-PTL',
                'confucius4-openvino', '_reviewer_tmp'):
        if pat in txt:
            leaks.append('%s :: %s' % (rel, pat))
gate('no_dev_path_leaks', not leaks, leaks[:8])

# ⑤ 无 pyc / 备份
bad = []
for dp, dn, fn in os.walk(pkg):
    for f in fn:
        if f.endswith('.pyc') or '.bak_' in f or f.endswith('.old'):
            bad.append(os.path.relpath(os.path.join(dp, f), pkg))
gate('no_pyc_no_backup', not bad, bad[:8])

# ⑥ 无 CUDA **运行时/边车**（真实口径；第三方库的 cuda 源码不算）
cuda_rt = []
for rel in ('app/tts_cuda.py', 'app/tts_cuda_sidecar.py', 'cuda_env',
            'tools/cuda_env', 'app/cuda_env'):
    if os.path.exists(os.path.join(pkg, rel.replace('/', os.sep))):
        cuda_rt.append(rel)
for dp, dn, fn in os.walk(pkg):
    for f in fn:
        fl = f.lower()
        if (fl.startswith('nv') and fl.endswith('.dll')) or \
           fl.startswith(('cudnn', 'cublas', 'cudart')):
            cuda_rt.append(os.path.relpath(os.path.join(dp, f), pkg))
gate('no_cuda_runtime', not cuda_rt, cuda_rt[:8])

# ⑦ 克隆目录为空 / 无音色库数据 / 无录音 / 无日志 / 无 token
sensitive = []
for dp, dn, fn in os.walk(pkg):
    rel_dir = os.path.relpath(dp, pkg).replace(os.sep, '/')
    base = os.path.basename(dp).lower()
    if base in ('tts_speakers', 'clone_voices', 'speakers'):
        for f in fn:
            sensitive.append('音色库目录: ' +
                             os.path.relpath(os.path.join(dp, f), pkg))
    for f in fn:
        fl = f.lower()
        if fl.endswith(('.wav', '.mp3', '.flac')):
            rp = os.path.relpath(os.path.join(dp, f), pkg).replace(os.sep, '/')
            if not (rp.startswith('models/qwen3tts/voices/preset_')
                    or rp.startswith('ext/bridge/voices/preset_')
                    or '/demo' in rp or rp.startswith('models/')):
                sensitive.append('音频: ' + rp)
        if fl.endswith('.token') or fl.endswith('.log'):
            sensitive.append('日志/token: ' +
                             os.path.relpath(os.path.join(dp, f), pkg))
gate('no_sensitive_artifacts', not sensitive, sensitive[:8])

# ⑧ EXT 版本三处一致 0.4.32
ext_ver = []
vr = os.path.join(pkg, 'ext', 'bridge', 'version.py')
if os.path.isfile(vr):
    m = re.search(r'EXT_VERSION\s*=\s*[\'"]([^\'"]+)', open(vr, encoding='utf-8').read())
    ext_ver.append(('ext/bridge/version.py', m.group(1) if m else None))
for rel, key in (('release.json', 'ext'), ('app/MANIFEST.json', 'notes')):
    fp = os.path.join(pkg, rel)
    if os.path.isfile(fp):
        d = json.load(open(fp, encoding='utf-8'))
        if rel == 'release.json':
            ext_ver.append((rel, (d.get('ext') or {}).get('version')))
        else:
            m = re.search(r'EXT v(\d+\.\d+\.\d+)', d.get('notes') or '')
            ext_ver.append((rel, m.group(1) if m else None))
vals = {v for _, v in ext_ver if v}
gate('ext_version_consistent', len(vals) == 1 and '0.4.32' in vals,
     {'entries': ext_ver})

# ⑨ 三轮实跑的结论（引 v1 结果，不重跑）
sp = os.path.join(THREE, 'summary.json')
if os.path.isfile(sp):
    d = json.load(open(sp, encoding='utf-8'))
    runs = d.get('runs', [])
    ok3 = len(runs) >= 3 and all(r['rc'] == 0 and r['rows'] > 0
                                  and r['dropped'] == 0 and r['error'] == 0
                                  for r in runs)
    gate('three_runs_all_pass', ok3,
         [{'tag': r['tag'], 'rc': r['rc'], 'rows': r['rows'],
           'eos': r['eos'], 'dropped': r['dropped'], 'error': r['error']}
          for r in runs])
else:
    gate('three_runs_all_pass', False, 'summary.json 缺失')

res['gates_pass'] = sum(1 for g in res['gates'] if g['pass'])
res['gates_total'] = len(res['gates'])
res['note'] = ('v1 的两处 FAIL 是**判据过宽**，实测确认非产品缺陷：'
               '① 嵌入式 python 无 pyvenv.cfg（天然无绝对路径）；'
               '② numba/transformers 自带的 cuda 源码/头文件不是 CUDA 运行时。'
               '本版按真实口径重判。')
with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(res, ensure_ascii=False, indent=1))
print('GATES %d/%d' % (res['gates_pass'], res['gates_total']))
print('SAVED', OUT)
sys.exit(0 if res['gates_pass'] == res['gates_total'] else 1)
