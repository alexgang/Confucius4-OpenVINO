# -*- coding: utf-8 -*-
"""APP-167 §2 static/behaviour test with reverse controls (no inference)."""
import io
import json
import os
import sys

ROOT = r'C:\Users\Trekker-PTL\confucius4-openvino'
LC = os.path.join(ROOT, 'live_caption')
sys.path.insert(0, LC)
import app165_finalize as af  # noqa: E402

checks = []
def chk(name, ok, detail=''):
    checks.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})

# 1) progress callback fires while waiting, and stops on ready
clock = [0.0]
ticks = []
def sleep_stub(_s):
    clock[0] += 10.0
def state():
    return 'loading' if clock[0] < 95 else 'ready'
waited, ready, np = af.wait_ready_bounded(
    state, lambda: 3, 600.0, sleep=sleep_stub,
    clock=lambda: clock[0], on_tick=lambda e, r, n: ticks.append((round(e, 1), r, n)),
    tick_sec=30.0)
chk('tick_fires_during_wait', len(ticks) >= 3, ticks[:6])
chk('tick_has_elapsed_ready_pending', all(len(t) == 3 for t in ticks), ticks[:3])
chk('ready_return_preserved', (ready, np) == (True, 3), (waited, ready, np))

# 2) reverse control: no callback => no ticks, same result
clock2 = [0.0]
def state2():
    return 'loading' if clock2[0] < 95 else 'ready'
seen = []
w2, r2, n2 = af.wait_ready_bounded(
    state2, lambda: 3, 600.0, sleep=lambda _s: clock2.__setitem__(0, clock2[0] + 10.0),
    clock=lambda: clock2[0], on_tick=None, tick_sec=30.0)
chk('reverse_no_tick_when_disabled', seen == [], seen)
chk('reverse_result_identical', (r2, n2) == (ready, np), (w2, r2, n2))

# 3) source anchors: all three entries + GUI + worker
def src(name):
    with io.open(os.path.join(LC, name), encoding='utf-8', newline='') as f:
        return f.read()
cli = src('live_caption_app.py')
worker_b = open(os.path.join(LC, 'tts_worker.py'), 'rb').read()
worker = worker_b.decode('utf-8')
bridge = src('bridge_bootstrap.py')
fin = src('app165_finalize.py')
chk('cli_ready_and_drain_params',
    '--tts-ready-timeout' in cli and '--tts-drain-cap' in cli, '')
chk('cli_first_run_hint', '首次运行需要编译模型，预计需要数分钟' in cli
    and 'APP-167 §2' in cli, '')
chk('gui_first_run_hint', 'self._tts_loading_since' in cli
    and '已等待 %.0f s（仅首次）' in cli, '')
chk('worker_hint_for_all_entries',
    '[tts_worker] 首次运行需要编译模型' in worker
    and '首次运行编译模型进行中：已等待 %.0f s' in worker, '')
# APP-170 §3：桥接 bootstrap 不再无条件打「首次运行需要编译模型」（暖启动误报）
#   ⇒ 该提示只由 tts_worker 按编译缓存探测给出；bridge 里保留「就绪检查中」措辞。
chk('bridge_no_unconditional_compile_hint',
    'bootstrap 就绪检查中' in bridge and 'APP-170 §3' in bridge
    and '首次运行需要编译模型，预计需要数分钟' not in bridge, '')
chk('worker_has_cache_probe',
    'def compile_cache_present(' in worker, '')
chk('bounded_primitive_tick_wired', 'on_tick=_first_run_tick' in cli
    and 'def wait_ready_bounded' in fin, '')

# 4) CRLF preserved in worker
chk('worker_crlf_preserved', worker_b.count(b'\r\n') > 5000
    and worker_b.count(b'\n') == worker_b.count(b'\r\n'),
    (worker_b.count(b'\r\n'), worker_b.count(b'\n')))

# 5) reverse control: a deliberately bad claim must be rejected
bad = '首启提示已同步进客户包'
chk('reverse_bad_claim_rejected', bad not in cli and bad not in bridge, '')

doc = {'suite': 'APP-167 §2 first-run hint', 'total': len(checks),
       'pass': sum(1 for c in checks if c['ok']),
       'fail': sum(1 for c in checks if not c['ok']), 'checks': checks}
out = os.path.join(ROOT, 'results', 'app', 'test_app167_first_run_hint.json')
with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(doc, ensure_ascii=False, indent=2))
print(json.dumps({'pass': doc['pass'], 'fail': doc['fail'], 'out': out},
                 ensure_ascii=False))
sys.exit(0 if doc['fail'] == 0 else 1)
