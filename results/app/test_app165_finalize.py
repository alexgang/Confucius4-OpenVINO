# -*- coding: utf-8 -*-
"""APP-165 §1 单测（纯静态 + 桩时钟，不加载模型、不跑推理）。

用法：PYTHONPATH=live_caption python results/app/test_app165_finalize.py
"""
import io, os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'live_caption'))
import app165_finalize as af

R = []
def ck(name, cond, detail=''):
    R.append((name, bool(cond), detail))

class FakeClock:
    def __init__(self): self.t = 0.0; self.sleeps = []
    def __call__(self): return self.t
    def sleep(self, s): self.sleeps.append(s); self.t += s

# ── 正组 1：等就绪 —— 冷编译 430 s 在第 N 拍 ready，上限 600 s ⇒ ready=True
c = FakeClock()
def state_late(): return 'ready' if c.t >= 430.0 else 'loading'
w, ready, np = af.wait_ready_bounded(state_late, lambda: 21, 600.0,
                                     sleep=c.sleep, clock=c)
ck('P1_ready_within_cap', ready is True and w >= 430.0 and w <= 600.0,
   'waited=%.1f ready=%s' % (w, ready))
ck('P1_timed_out_flag_false', c.t < 600.0)

# ── 正组 2：队列先清空（无 pending）⇒ 立即返回，不等 600 s
c2 = FakeClock()
w2, r2, np2 = af.wait_ready_bounded(lambda: 'loading', lambda: 0, 600.0,
                                    sleep=c2.sleep, clock=c2)
ck('P2_no_pending_returns_now', w2 == 0.0 and np2 == 0 and not c2.sleeps)

# ── 正组 3：drain cap 生效 —— 积压 480 s ⇒ 旧 max(120,720)=720 无界；新 cap=300
d = af.drain_timeout_cap(480.0, 300.0)
ck('P3_drain_cap_bounded', d == 300.0, 'cap result=%s' % d)
ck('P3_old_would_be_unbounded', 1.5 * 480.0 > 300.0)

# ── 正组 4：积压小时用 floor 120 s
d2 = af.drain_timeout_cap(10.0, 300.0)
ck('P4_drain_floor', d2 == 120.0, 'result=%s' % d2)

# ── 反证 1：上限降到 120 s（旧行为）⇒ 冷编译 430 s 必然超时 ⇒ ready=False
c3 = FakeClock()
def state_late3(): return 'ready' if c3.t >= 430.0 else 'loading'
w3, r3, np3 = af.wait_ready_bounded(state_late3, lambda: 21, 120.0,
                                    sleep=c3.sleep, clock=c3)
ck('N1_old_120s_times_out', r3 is False and np3 == 21 and w3 >= 120.0,
   'waited=%.1f ready=%s np=%s' % (w3, r3, np3))

# ── 反证 2：把 cap 抬到很大（模拟旧无上界）⇒ drain_timeout_cap 不再等于 300
d3 = af.drain_timeout_cap(480.0, 1000.0)
ck('N2_cap_change_changes_result', d3 == 720.0, 'result=%s' % d3)

# ── 反证 3：改成不等待（timeout<=0）⇒ 只轮询一次
c4 = FakeClock()
w4, r4, np4 = af.wait_ready_bounded(lambda: 'loading', lambda: 5, 0.0,
                                    sleep=c4.sleep, clock=c4)
ck('N3_zero_timeout_single_poll', w4 == 0.0 and not c4.sleeps and np4 == 5)

# ── 接入点校验：AST 读产品文件确认调用新原语、rc 传播、参数存在
import ast
for path, needles in [
    ('live_caption/live_caption_app.py',
     ['app165_finalize', 'wait_ready_bounded', 'drain_timeout_cap',
      'tts_ready_timeout', 'tts_drain_cap', 'return 2',
      'sys.exit(run_cli(args) or 0)']),
    ('live_caption/tts_worker.py',
     ['app165_finalize', '_eof_ready_timeout', '_eof_drain_cap',
      '_eof_lost', "kind': 'dropped'"]),
]:
    p = os.path.join(os.path.dirname(__file__), '..', '..', path)
    src = io.open(p, encoding='utf-8', newline='').read()
    ast.parse(src)   # 语法闸
    for nd in needles:
        ck('WIRE:%s:%s' % (os.path.basename(path), nd[:24]), nd in src, path)

npass = sum(1 for _, ok, _ in R if ok)
out = {'suite': 'APP-165 §1', 'total': len(R), 'pass': npass,
       'fail': len(R) - npass,
       'results': [{'name': n, 'ok': ok, 'detail': d} for n, ok, d in R]}
print(json.dumps(out, ensure_ascii=False, indent=2))
sys.exit(0 if npass == len(R) else 1)
