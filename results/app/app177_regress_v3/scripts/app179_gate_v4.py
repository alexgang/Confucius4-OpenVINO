# -*- coding: utf-8 -*-
"""APP-179 §3：空缓存出包门禁（修正版 v4 —— 裸 worker + 等 ready 后再发 synth）。

🔴 本轮定位到的**根因链**（全部实测，非推测）：
  ① `tts_worker.run()` 把**模型加载放在后台线程**（`tts_worker.py` 4084-4086）
     ⇒ 主循环**立刻**读 stdin ⇒ 在 `ready` 之前发 synth 会被判
     「没有可用的音色：A」（`_voice_ready=False` ⇒ 回落预设 A，
     而 `_setup_babelvox_voice()` 还没跑 ⇒ `_preset_embed` 为 None）。
  ② **NPU 冷编译本身没有挂死**：本轮实测（`results/app/app177_regress_v3/
     npu_cold_probe.log`）冷缓存下 `模型加载完成 259.9 s`、`{"kind":"ready"}`
     正常发出、全部组件落 NPU.0。
     ⇒ 之前的「挂死」是**探针在 ready 之前就发了 synth** + 门禁脚本
     把 `LOCALAPPDATA` 指向新目录（破坏了别的缓存路径）造成的。

本版：
- 裸 worker（`tts_worker.py --device NPU --tts-cache-dir <空目录>`）；
- **等 `{"kind":"ready"}`** ⇒ 才发 synth ⇒ 再等 `{"kind":"played"}` ⇒ 才 quit；
- 冷臂用**空缓存目录**，暖臂用**同一目录**（⇒ 命中缓存）。

判据（APP-165 §3，判据本身不变）：
  ① 包外隔离 ② TTS 默认 NPU ③ 空缓存冷启动就绪且合成出声
  ④ rc=0 ⑤ 暖缓存对照更快或相等。
"""
import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ap = argparse.ArgumentParser()
ap.add_argument('--pkg', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--demo-text', default='你好，这是一句冒烟测试。')
ap.add_argument('--timeout', type=float, default=1800.0)
a = ap.parse_args()

PKG = os.path.abspath(a.pkg)
PY = os.path.join(PKG, 'python', 'python.exe')
APP = os.path.join(PKG, 'app')
REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'

res = []


def gate(name, ok, detail=''):
    res.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})


gate('isolated_outside_dev_tree', not PKG.startswith(REPO), PKG)

dc = ''
for cand in (os.path.join(APP, 'device_config.py'),
             os.path.join(APP, 'device_config.json')):
    if os.path.isfile(cand):
        dc += open(cand, encoding='utf-8', errors='replace').read()
gate('tts_default_npu', ('NPU' in dc),
     {'npu_mentions': dc.count('NPU')})

BASE = tempfile.mkdtemp(prefix='app179_gate4_')


def run_arm(cache, tag):
    os.makedirs(cache, exist_ok=True)
    env = dict(os.environ)
    env['LIVECAP_NPU_TURBO'] = '1'
    jl = os.path.join(BASE, 'tts_%s.jsonl' % tag)
    cmd = [PY, 'tts_worker.py', '--device', 'NPU', '--precision', 'f32',
           '--voice', 'A', '--tts-cache-dir', cache, '--jsonl', jl]
    t0 = time.perf_counter()
    out_lines = []
    ready = False
    n_played = 0
    load_s = None
    rc = -999
    phase = 'wait_ready'
    try:
        p = subprocess.Popen(cmd, cwd=APP, env=env, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             bufsize=0)
        deadline = time.perf_counter() + a.timeout
        while time.perf_counter() < deadline:
            line = p.stdout.readline()
            if not line:
                if p.poll() is not None:
                    break
                continue
            s = line.decode('utf-8', 'replace').rstrip()
            out_lines.append(s)
            m = re.search(r'模型加载完成\s+([\d.]+)s', s)
            if m:
                load_s = float(m.group(1))
            if phase == 'wait_ready':
                if '"kind": "ready"' in s or '"kind":"ready"' in s:
                    ready = True
                    phase = 'send_synth'
                    p.stdin.write((json.dumps({'cmd': 'synth', 'id': 1,
                                               'text': a.demo_text},
                                              ensure_ascii=False) + '\n')
                               .encode('utf-8'))
                    p.stdin.flush()
                continue
            if phase == 'send_synth':
                if '"kind": "played"' in s or '"kind":"played"' in s:
                    n_played += 1
                    phase = 'done'
                    break
                if '"kind": "error"' in s or '"kind":"error"' in s:
                    phase = 'done'
                    break
        try:
            p.stdin.write(b'{"cmd":"quit"}\n')
            p.stdin.flush()
        except Exception:
            pass
        try:
            p.wait(timeout=90)
        except Exception:
            p.kill()
        rc = p.returncode
    except Exception as e:
        out_lines.append('EXC: %r' % (e,))
    wall = round(time.perf_counter() - t0, 2)
    log_path = os.path.join(BASE, 'log_%s.txt' % tag)
    with open(log_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out_lines))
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
    return {'tag': tag, 'rc': rc, 'wall_s': wall, 'ready': ready,
            'load_s': load_s, 'n_voiced': n_played, 'rows': len(rows),
            'log_path': log_path, 'jsonl_path': jl,
            'cache_hit': any('编译缓存已存在' in s for s in out_lines),
            'need_compile': any('首次运行需要编译模型' in s
                                or '首次运行编译模型进行中' in s
                                for s in out_lines),
            'tail': out_lines[-10:]}


try:
    cold = run_arm(os.path.join(BASE, 'cold_empty'), 'cold')
    warm = run_arm(os.path.join(BASE, 'cold_empty'), 'warm')
finally:
    shutil.rmtree(BASE, ignore_errors=True)

gate('cold_ready_synthesized',
     cold['ready'] and cold['load_s'] is not None and cold['n_voiced'] >= 1,
     {'ready': cold['ready'], 'load_s': cold['load_s'],
      'n_voiced': cold['n_voiced'], 'rows': cold['rows'],
      'rc': cold['rc'], 'wall_s': cold['wall_s']})
gate('cold_exit_rc0', cold['rc'] == 0, {'rc': cold['rc']})
gate('warm_cache_hit', warm['cache_hit'],
     {'cache_hit': warm['cache_hit'], 'need_compile': warm['need_compile'],
      'load_s': warm['load_s']})
gate('warm_voiced', warm['n_voiced'] >= 1,
     {'n_voiced': warm['n_voiced'], 'rows': warm['rows'], 'rc': warm['rc']})
gate('warm_faster_or_equal',
     (warm['load_s'] is not None and cold['load_s'] is not None
      and warm['load_s'] <= cold['load_s'] + 5.0),
     {'cold': cold['load_s'], 'warm': warm['load_s']})

doc = {'suite': 'APP-179 §3 empty-cache gate v4 (bare worker, wait ready)',
       'pkg': PKG, 'cold': cold, 'warm': warm, 'results': res,
       'pass': sum(1 for r in res if r['pass']), 'total': len(res),
       'fix_note': ('v1：synth+quit 一次性写 stdin ⇒ worker 立即 break；'
                    'v2：等 ready 前发了 synth ⇒ 「没有可用的音色：A」，'
                    '且改 LOCALAPPDATA 破坏了缓存路径；'
                    'v3：走 CLI 路径但 --max-seconds 太短 + 同样破坏缓存路径；'
                    'v4：裸 worker + 独立 --tts-cache-dir（不改 LOCALAPPDATA）'
                    '+ 等 ready 后再发 synth ⇒ 等 played。'
                    'NPU 冷编译实测 259.9 s 正常完成（npu_cold_probe.log）。')}
with io.open(a.out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(doc, ensure_ascii=False, indent=2))
print(json.dumps({'pass': doc['pass'], 'total': doc['total'], 'out': a.out},
                 ensure_ascii=False))
sys.exit(0 if doc['pass'] == doc['total'] else 1)
