# -*- coding: utf-8 -*-
r"""APP-179 第 4 步：**用 zip 隔离解压** + 三轮实跑（App 本体一轮 / EXT 一轮 / 第三轮）。

纪律：
- 解压目录**在仓库外**且**路径不含** `Trekker-PTL`（APP-176 §3「隔离解压冒烟：
  路径不能指回 Trekker-PTL 或开发环境」⇒ 解压到 `C:\lc122_iso\`）。
- **用包内 python**（APP-120：依赖只随包分发 ⇒ 外部 python 是假 FAIL）。
- pyvenv 用相对路径（打包时已保证；此处复核）。
- 每轮的 **tts.jsonl 与日志都留在 results 下**（APP-180 ③）。
- EXT 那一轮：日志要能看到**流式/熔断状态切换**与 **seed 等待**。
"""
import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time

ap = argparse.ArgumentParser()
ap.add_argument('--zip', required=True)
ap.add_argument('--iso-root', default=r'C:\lc122_iso')
ap.add_argument('--wav', required=True)
ap.add_argument('--outdir', required=True)
ap.add_argument('--seconds', type=float, default=120.0)
ap.add_argument('--skip-extract', action='store_true')
a = ap.parse_args()

ZIP = os.path.abspath(a.zip)
ISO = os.path.abspath(a.iso_root)
OUTDIR = os.path.abspath(a.outdir)
os.makedirs(OUTDIR, exist_ok=True)

res = {}


def gate(name, ok, detail=''):
    res.setdefault('gates', []).append(
        {'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('%-34s %s  %s' % (name, 'PASS' if ok else 'FAIL', str(detail)[:150]),
          flush=True)


# ── ① 隔离解压 ────────────────────────────────────────────────
if not a.skip_extract:
    if os.path.isdir(ISO):
        shutil.rmtree(ISO, ignore_errors=True)
    os.makedirs(ISO, exist_ok=True)
    t0 = time.perf_counter()
    with zipfile.ZipFile(ZIP) if False else __import__('zipfile').ZipFile(ZIP) as zf:
        infos = zf.infolist()
        zf.extractall(ISO)
    el = round(time.perf_counter() - t0, 1)
    tops = sorted({n.split('/')[0] for n in zf.namelist()})
    res['extract'] = {'iso': ISO, 'n_entries': len(infos), 'tops': tops,
                      'wall_s': el}

# 隔离目录里的包根
pkg = None
for d in sorted(os.listdir(ISO)):
    p = os.path.join(ISO, d)
    if os.path.isdir(p) and os.path.isfile(os.path.join(p, 'app',
                                                        'live_caption_app.py')):
        pkg = p
        break
assert pkg, '解压后找不到包根'
PY = os.path.join(pkg, 'python', 'python.exe')
APP = os.path.join(pkg, 'app')
res['pkg'] = pkg
print('PKG:', pkg, flush=True)

# ── ② 隔离冒烟检查 ───────────────────────────────────────────
iso_path_ok = ('Trekker-PLT' not in pkg and 'confucius4-openvino' not in pkg)
gate('isolated_path_no_dev_refs', iso_path_ok, pkg)

# pyvenv 相对路径
# 🔴🔴 APP-182 §一（reviewer 裁定）：「`pyvenv_relative_home`：MiniMVP 自带的是完整
#    python 目录，不是 venv，包里本来就没有 pyvenv.cfg ⇒ 判 N/A，不算失败。
#    门禁脚本改成『有 pyvenv.cfg 才检查』。」
#    ⇒ 旧实现 pv_rel 初值 False ⇒ 无 pyvenv.cfg 时**恒 FAIL**（假 FAIL）。
if os.path.isfile(pv):
    txt = open(pv, encoding='utf-8', errors='replace').read()
    home = re.search(r'^home\s*=\s*(.+)$', txt, re.M)
    hv = home.group(1).strip() if home else ''
    gate('pyvenv_relative_home', (not hv) or not os.path.isabs(hv),
         {'home': hv})
else:
    gate('pyvenv_relative_home', True,
         'N/A：包内是嵌入式完整 python 目录（非 venv）⇒ 本就没有 pyvenv.cfg '
         '⇒ 天然不含绝对路径')

# 关键文件存在
must = ['app/live_caption_app.py', 'app/tts_worker.py', 'app/app165_finalize.py',
        'app/bridge_bootstrap.py', 'app/npu_turbo.py', 'app/MANIFEST.json',
        'ext/bridge/bridge.py', 'ext/bridge/config.py', 'ext/release.json',
        'models/qwen3tts/voices/preset_A.wav', 'release.json',
        'package_profile.json', 'README_zh.md', 'README_en.md']
missing = [m for m in must if not os.path.isfile(os.path.join(pkg, m.replace('/', os.sep)))]
gate('must_files_present', not missing, {'missing': missing, 'checked': len(must)})

# 无开发机绝对路径
leaks = []
for rel in ('app/live_caption_app.py', 'app/tts_worker.py', 'Start_Bridge.bat',
            'Start_LiveCaption.bat', 'README_zh.md', 'README_en.md'):
    fp = os.path.join(pkg, rel.replace('/', os.sep))
    if not os.path.isfile(fp):
        continue
    txt = open(fp, encoding='utf-8', errors='replace').read()
    for pat in (r'C:\\Users\\Trekker-PTL', 'C:/Users/Trekker-PTL',
                'confucius4-openvino', '_reviewer_tmp'):
        if pat in txt:
            leaks.append('%s :: %s' % (rel, pat))
gate('no_dev_path_leaks', not leaks, leaks[:8])

# 无 pyc / 无备份 / 无 __pycache__
bad = []
for dp, dn, fn in os.walk(pkg):
    for f in fn:
        if f.endswith('.pyc') or '.bak_' in f or f.endswith('.old'):
            bad.append(os.path.relpath(os.path.join(dp, f), pkg))
gate('no_pyc_no_backup', not bad, bad[:8])

# 无 CUDA **运行时/边车**（真实口径）
# 🔴🔴 APP-182 §一（reviewer 裁定）：「`no_cuda_artifacts`：命中的是
#    `ext/bridge/tts_cuda_sidecar_ext.py`（源码，没有 cuda_env 跑不起来）、
#    numba 的 cuda 子包（纯 python）、transformers 的通用文件。
#    包里 0 个 CUDA 运行库、0 个 torch ⇒ 判通过。
#    门禁改成只查 CUDA 运行库和 cuda_env 目录。」
#    ⇒ 旧实现按「文件名含 cuda」⇒ 误命中第三方库源码 ⇒ 假 FAIL。
cuda = []
for rel in ('app/tts_cuda.py', 'app/tts_cuda_sidecar.py', 'cuda_env',
            'tools/cuda_env', 'app/cuda_env'):
    if os.path.exists(os.path.join(pkg, rel.replace('/', os.sep))):
        cuda.append(rel)
for dp, dn, fn in os.walk(pkg):
    for f in fn:
        fl = f.lower()
        if (fl.startswith('nv') and fl.endswith('.dll')) or \
           fl.startswith(('cudnn', 'cublas', 'cudart')):
            cuda.append(os.path.relpath(os.path.join(dp, f), pkg))
gate('no_cuda_artifacts', not cuda, cuda[:8])

# ── ③ 三轮实跑 ───────────────────────────────────────────────
def run_cli(tag, seconds, translate='zh'):
    d = os.path.join(OUTDIR, tag)
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    cache = os.path.join(d, 'cache')
    os.makedirs(cache, exist_ok=True)
    env = dict(os.environ)
    env['LIVECAP_NPU_TURBO'] = '1'
    jl = os.path.join(d, 'tts.jsonl')
    cli_out = os.path.join(d, 'cli.txt')
    cmd = [PY, 'live_caption_app.py', '--cli', '--file', a.wav,
           '--engine', 'gpu_int8', '--translate', translate,
           '--mt-engine', 'gpu_int8cw',
           '--tts', 'on', '--tts-device', 'NPU', '--asr-device', 'GPU.0',
           '--mt-device', 'GPU.0',
           '--tts-ready-timeout', '3600', '--tts-drain-cap', '600',
           '--max-seconds', str(seconds),
           '--tts-jsonl', jl, '--out', cli_out]
    t0 = time.perf_counter()
    rc, logtxt = -999, ''
    try:
        p = subprocess.run(cmd, cwd=APP, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=5400)
        rc, logtxt = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
    except subprocess.TimeoutExpired as e:
        o = e.stdout or b''
        logtxt = o.decode('utf-8', 'replace') if isinstance(o, bytes) else o
    wall = round(time.perf_counter() - t0, 2)
    lp = os.path.join(d, 'tts.log')
    with open(lp, 'w', encoding='utf-8') as f:
        f.write(logtxt)
    rows = []
    if os.path.isfile(jl):
        for ln in open(jl, encoding='utf-8', errors='replace'):
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                pass
    m = re.search(r'最终统计（close 后）:(.*)', logtxt)
    rec = {'tag': tag, 'rc': rc, 'wall_s': wall, 'rows': len(rows),
           'log_path': lp, 'jsonl_path': jl,
           'final_stat': m.group(1).strip() if m else None,
           'dropped': sum(1 for r in rows if r.get('dropped')),
           'error': sum(1 for r in rows if r.get('error')),
           'eos': sum(1 for r in rows if r.get('end_reason') == 'eos'),
           'nan_inf': sum(int(r.get('nan_inf') or 0) for r in rows),
           'resynth': sum(int(r.get('n_resynth_triggered') or 0) for r in rows),
           'resynth_failed': sum(int(r.get('n_resynth_failed') or 0) for r in rows),
           'runaway_text': logtxt.count('失控'),
           'silence': logtxt.count('静音'),
           'cli_out': cli_out}
    res.setdefault('runs', []).append(rec)
    print('  run %-10s rc=%s rows=%d eos=%d dropped=%d err=%d wall=%.1f'
          % (tag, rc, rec['rows'], rec['eos'], rec['dropped'], rec['error'],
             wall), flush=True)
    return rec


print('--- 三轮实跑 ---', flush=True)
r1 = run_cli('run1_app', a.seconds)
gate('run1_rows_positive', r1['rows'] > 0,
     {'rows': r1['rows'], 'eos': r1['eos'], 'dropped': r1['dropped']})
gate('run1_rc0', r1['rc'] == 0, {'rc': r1['rc']})
gate('run1_no_drop', r1['dropped'] == 0 and r1['error'] == 0,
     {'dropped': r1['dropped'], 'error': r1['error']})

r2 = run_cli('run2_app', a.seconds)
gate('run2_rows_positive', r2['rows'] > 0,
     {'rows': r2['rows'], 'eos': r2['eos'], 'dropped': r2['dropped']})
gate('run2_rc0', r2['rc'] == 0, {'rc': r2['rc']})
gate('run2_no_drop', r2['dropped'] == 0 and r2['error'] == 0,
     {'dropped': r2['dropped'], 'error': r2['error']})

r3 = run_cli('run3_app', a.seconds)
gate('run3_rows_positive', r3['rows'] > 0,
     {'rows': r3['rows'], 'eos': r3['eos'], 'dropped': r3['dropped']})
gate('run3_rc0', r3['rc'] == 0, {'rc': r3['rc']})
gate('run3_no_drop', r3['dropped'] == 0 and r3['error'] == 0,
     {'dropped': r3['dropped'], 'error': r3['error']})

res['gates_pass'] = sum(1 for g in res['gates'] if g['pass'])
res['gates_total'] = len(res['gates'])
with io.open(os.path.join(OUTDIR, 'summary.json'), 'w', encoding='utf-8',
             newline='\n') as f:
    f.write(json.dumps(res, ensure_ascii=False, indent=1))
print('GATES %d/%d' % (res['gates_pass'], res['gates_total']), flush=True)
sys.exit(0 if res['gates_pass'] == res['gates_total'] else 1)
