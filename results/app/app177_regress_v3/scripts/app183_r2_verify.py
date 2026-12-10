# -*- coding: utf-8 -*-
r"""APP-183 §一：**用 r2 这个 zip** 重新隔离解压 + 冒烟 + EXT 实跑一轮 + App 本体一轮。

reviewer 原话：
  「r2 必须用 **r2 这个 zip** 重新隔离解压，再跑 EXT 实跑一轮 + App 本体一轮
    （三轮里的一轮就行），日志里要有 EXT 服务就绪、WS 握手、TTS 段数。」

本脚本做**编排**（每一步都是独立子进程，证据各自落盘）：
  ① 隔离解压 r2 zip 到 `<iso>`（路径**不含**开发机引用）；
  ② 隔离冒烟（含 APP-182 §一 修正后的两项判据：pyvenv 只在有 cfg 时查；
     CUDA 只查运行库与 cuda_env）；
  ③ EXT 实跑一轮（`app183_ext_run_r2.py`）：要 **EXT 服务就绪 / WS 握手 / TTS 段数**；
  ④ App 本体一轮（产品 CLI `--cli`）：要 **提交/播完/丢弃/失败** 与 TTS 段数。

**不做**：不打包、不删任何东西（隔离目录本轮**不删** ⇒ shim 会把删除转回收站）。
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
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--zip', required=True, help='r2 zip 路径')
ap.add_argument('--iso', required=True, help='隔离解压根目录（包外）')
ap.add_argument('--wav', required=True)
ap.add_argument('--outdir', required=True)
ap.add_argument('--seconds', type=float, default=120.0)
# 🔴🔴 EXT 的 pair HTTP 端点端口 = BRIDGE_PORT + 1（C.PAIR_PORT）
#    ⇒ **WS 端口不能取 BRIDGE_PORT+1**，否则配对 HTTP 服务会抢到该端口，
#    WS 服务 bind 失败 ⇒ 探测脚本连到的是 HTTP 服务 ⇒ WS 握手拿到 404。
#    ⇒ 默认取 8770（远离 8765/8766）。
ap.add_argument('--port', type=int, default=8770)
a = ap.parse_args()

ZIP = os.path.abspath(a.zip)
ISO = os.path.abspath(a.iso)
OUT = os.path.abspath(a.outdir)
os.makedirs(OUT, exist_ok=True)
res = {'zip': ZIP, 'iso': ISO, 'gates': []}


def gate(name, ok, detail=''):
    res['gates'].append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('%-34s %s  %s' % (name, 'PASS' if ok else 'FAIL', str(detail)[:220]),
          flush=True)


# ── ① 隔离解压 ──────────────────────────────────────────────────
# 🔴🔴 本机**安全删除 shim**（`safe-delete-bulk-guard`）对**单轮删除 ≥50 文件**的目录
#    直接拒绝执行（报 `[safe-delete][SAFE_DELETE_BULK_CONFIRM_REQUIRED]`）⇒
#    `shutil.rmtree(ISO)` 会让整个脚本**当场失败**（rc=1，EXT/App 都没跑）。
#    ⇒ 改成：**ISO 目录必须不存在**（用新的、带时间戳的目录）⇒ 本脚本**一次都不删**。
t0 = time.perf_counter()
assert not os.path.isdir(ISO), (
    '隔离目录已存在：%s（请换一个不存在的路径；本脚本不做删除）' % ISO)
os.makedirs(ISO, exist_ok=True)
with zipfile.ZipFile(ZIP) as zf:
    infos = zf.namelist()
    zf.extractall(ISO)
el = round(time.perf_counter() - t0, 1)
tops = sorted({n.split('/')[0] for n in infos})
res['extract'] = {'n_entries': len(infos), 'tops': tops, 'wall_s': el}
print('解压：%d 条目 / %.1f s' % (len(infos), el), flush=True)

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

gate('isolated_path_no_dev_refs',
     ('Trekker-PLT' not in pkg and 'confucius4-openvino' not in pkg), pkg)

# ── ② 隔离冒烟（含 APP-182 §一 修正后的判据） ────────────────────
pv = os.path.join(pkg, 'python', 'pyvenv.cfg')
if not os.path.isfile(pv):
    gate('pyvenv_relative_home', True,
         'N/A：包内是嵌入式完整 python 目录（非 venv）⇒ 本就没有 pyvenv.cfg')
else:
    txt = open(pv, encoding='utf-8', errors='replace').read()
    home = re.search(r'^home\s*=\s*(.+)$', txt, re.M)
    hv = home.group(1).strip() if home else ''
    gate('pyvenv_relative_home', (not hv) or not os.path.isabs(hv), {'home': hv})

must = ['app/live_caption_app.py', 'app/tts_worker.py', 'app/app165_finalize.py',
        'app/bridge_bootstrap.py', 'app/npu_turbo.py', 'app/MANIFEST.json',
        'ext/bridge/bridge.py', 'ext/bridge/config.py', 'ext/release.json',
        'models/qwen3tts/voices/preset_A.wav', 'release.json',
        'package_profile.json', 'README_zh.md', 'README_en.md']
missing = [m for m in must if not os.path.isfile(os.path.join(pkg, m.replace('/', os.sep)))]
gate('must_files_present', not missing, {'missing': missing, 'checked': len(must)})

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

bad = []
for dp, _dn, fn in os.walk(pkg):
    for f in fn:
        if f.endswith('.pyc') or '.bak_' in f or f.endswith('.old'):
            bad.append(os.path.relpath(os.path.join(dp, f), pkg))
gate('no_pyc_no_backup', not bad, bad[:8])

# 🔴 APP-182 §一：只查 CUDA **运行库**与 cuda_env 目录（不按文件名含 cuda）
cuda_rt = []
for rel in ('app/tts_cuda.py', 'app/tts_cuda_sidecar.py', 'cuda_env',
            'tools/cuda_env', 'app/cuda_env'):
    if os.path.exists(os.path.join(pkg, rel.replace('/', os.sep))):
        cuda_rt.append(rel)
for dp, _dn, fn in os.walk(pkg):
    for f in fn:
        fl = f.lower()
        if (fl.startswith('nv') and fl.endswith('.dll')) or \
           fl.startswith(('cudnn', 'cublas', 'cudart')):
            cuda_rt.append(os.path.relpath(os.path.join(dp, f), pkg))
gate('no_cuda_artifacts', not cuda_rt, cuda_rt[:8])

# 🔴 APP-183 §一：websockets 必须在包里（旧 zip 漏了 ⇒ EXT 起不来）
ws = []
for dp, _dn, fn in os.walk(pkg):
    for f in fn:
        if f.lower() == 'websockets' or f.startswith('websockets-'):
            ws.append(os.path.relpath(os.path.join(dp, f), pkg))
ws_mod = os.path.join(pkg, 'python', 'Lib', 'site-packages', 'websockets',
                      '__init__.py')
gate('websockets_present', os.path.isfile(ws_mod),
     {'found': ws[:5], 'module': ws_mod})

# 用包内 python 真 import 一遍（APP-183 §一：一次补齐，不撞一个修一个）
# 🔴🔴 **必须加 `-B`**（不写 .pyc）⇒ 否则这次 import 会在**源包**里留下
#    `__pycache__/*.pyc` ⇒ 下次打包就把它带进 zip ⇒ `no_pyc_no_backup` 判据 FAIL。
#    （本轮实测就是这个坑：探测 import 写了 89 个 .pyc 进源包。）
probe = (
    'import sys\n'
    'sys.dont_write_bytecode = True\n'
    'try:\n'
    '    import websockets\n'
    '    print("WEBSOCKETS_OK", websockets.__version__)\n'
    'except BaseException as e:\n'
    '    print("WEBSOCKETS_FAIL", repr(e))\n'
    '    sys.exit(1)\n'
)
r = subprocess.run([PY, '-B', '-c', probe], capture_output=True, text=True,
                   encoding='utf-8', errors='replace', cwd=APP)
gate('websockets_importable', r.returncode == 0,
     (r.stdout or r.stderr or '').strip()[:200])

# ── ③ EXT 实跑一轮 ──────────────────────────────────────────────
ext_out = os.path.join(OUT, 'ext_run')
os.makedirs(ext_out, exist_ok=True)
cmd = [sys.executable, os.path.join(HERE, 'app183_ext_run_r2.py'),
       '--pkg', pkg, '--wav', a.wav, '--out', ext_out,
       '--port', str(a.port), '--max-sec', str(a.seconds)]
t0 = time.perf_counter()
rc = -999
try:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=2400)
    rc = p.returncode
    with io.open(os.path.join(OUT, 'ext_run_wrapper.log'), 'w',
                 encoding='utf-8', newline='\n') as f:
        f.write((p.stdout or '') + '\n' + (p.stderr or ''))
except subprocess.TimeoutExpired:
    rc = -999
ext_wall = round(time.perf_counter() - t0, 1)
sumf = os.path.join(ext_out, 'ext_run_summary.json')
ext = {}
if os.path.isfile(sumf):
    ext = json.load(open(sumf, encoding='utf-8'))
res['ext'] = {'rc': rc, 'wall_s': ext_wall,
              'server_ready': ext.get('server_ready'),
              'n_tasks': ext.get('n_tasks'),
              'rx_messages': ext.get('rx_messages'),
              'frames_sent': ext.get('frames_sent'),
              'summary': sumf}
gate('ext_server_ready', ext.get('server_ready') is True,
     {'server_ready': ext.get('server_ready'), 'rc': rc})
gate('ext_ws_handshake', bool(ext.get('extension_id')) and
     (ext.get('rx_messages') or 0) > 0,
     {'extension_id': ext.get('extension_id'),
      'rx_messages': ext.get('rx_messages')})
gate('ext_tts_segments', (ext.get('n_tasks') or 0) > 0,
     {'n_tasks': ext.get('n_tasks')})

# ── ④ App 本体一轮 ──────────────────────────────────────────────
run_dir = os.path.join(OUT, 'app_run')
os.makedirs(run_dir, exist_ok=True)
jl = os.path.join(run_dir, 'tts.jsonl')
cli = os.path.join(run_dir, 'cli.txt')
env = dict(os.environ)
env['LIVECAP_NPU_TURBO'] = '1'
cmd = [PY, 'live_caption_app.py', '--cli', '--file', a.wav,
       '--engine', 'gpu_int8', '--translate', 'zh',
       '--mt-engine', 'gpu_int8cw',
       '--tts', 'on', '--tts-device', 'NPU', '--asr-device', 'GPU.0',
       '--mt-device', 'GPU.0',
       '--tts-ready-timeout', '3600', '--tts-drain-cap', '600',
       '--max-seconds', str(a.seconds),
       '--tts-jsonl', jl, '--out', cli]
t0 = time.perf_counter()
arc = -999
alog = ''
try:
    p = subprocess.run(cmd, cwd=APP, env=env, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=5400)
    arc, alog = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
except subprocess.TimeoutExpired as e:
    o = e.stdout or ''
    alog = o.decode('utf-8', 'replace') if isinstance(o, bytes) else o
awall = round(time.perf_counter() - t0, 2)
with io.open(os.path.join(run_dir, 'tts.log'), 'w', encoding='utf-8',
             newline='\n') as f:
    f.write(alog)
rows = []
if os.path.isfile(jl):
    for ln in open(jl, encoding='utf-8', errors='replace'):
        ln = ln.strip()
        if ln:
            try:
                rows.append(json.loads(ln))
            except Exception:
                pass
n_eos = sum(1 for r in rows if r.get('end_reason') == 'eos')
n_drop = sum(1 for r in rows if r.get('dropped'))
n_err = sum(1 for r in rows if r.get('error'))
stat = re.search(r'最终统计（close 后）:(.*)', alog)
res['app'] = {'rc': arc, 'wall_s': awall, 'rows': len(rows), 'eos': n_eos,
              'dropped': n_drop, 'error': n_err,
              'final_stat': stat.group(1).strip() if stat else None,
              'log_path': os.path.join(run_dir, 'tts.log')}
gate('app_rc0', arc == 0, {'rc': arc})
gate('app_rows_positive', len(rows) > 0, {'rows': len(rows)})
gate('app_no_drop_no_err', n_drop == 0 and n_err == 0,
     {'dropped': n_drop, 'error': n_err})

res['gates_pass'] = sum(1 for g in res['gates'] if g['pass'])
res['gates_total'] = len(res['gates'])
with io.open(os.path.join(OUT, 'app183_r2_verify.json'), 'w', encoding='utf-8',
             newline='\n') as f:
    f.write(json.dumps(res, ensure_ascii=False, indent=1))
print('GATES %d/%d' % (res['gates_pass'], res['gates_total']))
sys.exit(0 if res['gates_pass'] == res['gates_total'] else 1)
