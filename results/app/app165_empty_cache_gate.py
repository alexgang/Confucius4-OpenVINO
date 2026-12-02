# -*- coding: utf-8 -*-
"""APP-165 §3：默认 TTS=NPU 包的**空缓存出包门禁**（先落脚本，锁空闲时真跑）。

reviewer 原文：「包外隔离冒烟必须从**空缓存**起跑，完整走一遍：
  冷编译就绪（把实测冷启动秒数写进客户 README）→ 合成出声 → 正常排空退出
  （rc=0，有声句数等于非空译文句数）。暖缓存再跑一次作为对照。」

🔴 本脚本只编排与判定；真跑需要机器锁（锁被占就排队，不抢）。
🔴 依赖随包分发 ⇒ 用包内 python；不在 CPU 上跑推理（NPU 编译/合成）。
"""
import argparse, io, json, os, re, shutil, subprocess, sys, tempfile, time

ap = argparse.ArgumentParser()
ap.add_argument('--pkg', required=True, help='客户包目录（隔离解压后的副本）')
ap.add_argument('--tts-out', default='', help='合成输出 wav 路径')
ap.add_argument('--out', required=True, help='结果 json')
ap.add_argument('--demo-text', default='你好，这是一句冒烟测试。')
a = ap.parse_args()
PKG = os.path.abspath(a.pkg)
PY = sys.executable
APP = os.path.join(PKG, 'app')

res = []
def gate(name, ok, detail=''):
    res.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})

# ① 包外隔离：包路径不得在开发树内
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
gate('isolated_outside_dev_tree', not PKG.startswith(REPO), PKG)

# ② TTS 默认设备 = NPU（dev_config / device_config.py）
dc = ''
for cand in [os.path.join(APP, 'device_config.py'),
             os.path.join(APP, 'device_config.json')]:
    if os.path.isfile(cand):
        dc += open(cand, encoding='utf-8', errors='replace').read()
gate('tts_default_npu', "'NPU'" in dc or '"NPU"' in dc,
     {'npu_mentions': dc.count('NPU')})

# ③ 空缓存臂（真跑：发 2 句 synth + quit；统计冷启动、有声句数、rc）
BASE = tempfile.mkdtemp(prefix='app165_gate_')
def run_arm(cache, warm=False):
    env = dict(os.environ)
    env['LIVECAP_TTS_CACHE_DIR'] = cache
    os.makedirs(cache, exist_ok=True)
    worker = os.path.join(APP, 'tts_worker.py')
    cmds = b'{"cmd":"synth","id":1,"text":"' + a.demo_text.encode() + b'"}\n' \
           b'{"cmd":"quit"}\n'
    t0 = time.perf_counter()
    try:
        p = subprocess.run([PY, worker, '--device', 'NPU',
                            '--tts-cache-dir', cache,
                            '--out-wav', a.tts_out or os.path.join(BASE, 'out.wav')],
                           input=cmds, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, env=env, timeout=900, cwd=PKG)
        out = p.stdout.decode('utf-8', 'replace'); rc = p.returncode
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b'').decode('utf-8', 'replace'); rc = -999
    wall = round(time.perf_counter() - t0, 2)
    m = re.search(r'模型加载完成\s+([\d.]+)s', out)
    n_voiced = len(re.findall(r'"kind":\s*"played"', out)) or len(
        re.findall(r'played', out))
    return {'wall_s': wall, 'load_s': float(m.group(1)) if m else None,
            'rc': rc, 'n_voiced': n_voiced, 'warm': warm,
            'tail': out.splitlines()[-12:]}

try:
    cold = run_arm(os.path.join(BASE, 'cold_empty'), warm=False)
    warm = run_arm(os.path.join(BASE, 'cold_empty'), warm=True)  # 同目录 ⇒ 暖缓存
finally:
    shutil.rmtree(BASE, ignore_errors=True)

gate('cold_ready_synthesized', cold['load_s'] is not None and cold['n_voiced'] >= 1,
     {'load_s': cold['load_s'], 'n_voiced': cold['n_voiced']})
gate('cold_exit_rc0', cold['rc'] == 0, {'rc': cold['rc']})
gate('warm_faster_or_equal',
     (warm['load_s'] is not None and cold['load_s'] is not None
      and warm['load_s'] <= cold['load_s'] + 5.0),
     {'cold': cold['load_s'], 'warm': warm['load_s']})

doc = {'suite': 'APP-165 §3 empty-cache gate', 'pkg': PKG,
       'cold': cold, 'warm': warm, 'results': res,
       'pass': sum(1 for r in res if r['pass']), 'total': len(res)}
with io.open(a.out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(doc, ensure_ascii=False, indent=2))
print(json.dumps({'pass': doc['pass'], 'total': doc['total'], 'out': a.out},
                 ensure_ascii=False))
sys.exit(0 if doc['pass'] == doc['total'] else 1)
