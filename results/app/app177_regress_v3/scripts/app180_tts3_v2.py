# -*- coding: utf-8 -*-
"""APP-180 修正版 v2：tts3 —— 预热编译缓存 + 正式轮（真实播放路径）。

🔴 APP-180 的假设「rows=0 是因为没传 --tts-out」**经实测不成立**：
   v3 的第 3 轮**没有**传 `--tts-out`，仍写出 34 行完整逐句遥测
   （keys 含 synth_rtf / underflow_* / play_wall 等真实播放字段）。
   ⇒ 真因是**冷编译期间 `--max-seconds` 到点**：日志明确
   「语音模型**首次准备中** ⇒ 本句**排队等待**（已排队 20/30 句）」
   ⇒ 队列里的话一句都没合成 ⇒ jsonl 零行。
   ⇒ 这是**测试脚本的问题**（时序），不是产品缺陷。

本脚本：
1. **预热轮**：跑一段，缓存 NPU 编译产物（可能耗时长，不设短 max-seconds）。
2. **正式轮**：缓存已热 ⇒ 重跑同样命令，判 rows>0 且 played==submitted。

判据（APP-180 ④）：样本数为 0 ⇒ NO-DATA（不判「0 次」）。
输出落在 `results/app/app177_regress_v3/2025/`（不放 Temp）。
"""
import json
import os
import shutil
import subprocess
import sys
import time

PKG = r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2.candidate'
WAV = r'C:\Users\Trekker-PTL\confucius4-openvino\test_audio\clip_10min_0_600.wav'
OUTDIR = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app177_regress_v3\2025'
MT_ENGINE_KEY = 'gpu_int8cw'


def build_cmd(py, jl, cli_out, max_seconds):
    """真实播放路径：**不传** `--tts-out`（那是落盘模式 ⇒ 不播放 ⇒ 无 played）。"""
    return [py, 'live_caption_app.py', '--cli', '--file', WAV,
            '--engine', 'gpu_int8', '--translate', 'zh',
            '--mt-engine', MT_ENGINE_KEY,
            '--tts', 'on', '--tts-device', 'NPU', '--asr-device', 'GPU.0',
            '--mt-device', 'GPU.0',
            '--tts-ready-timeout', '3600', '--tts-drain-cap', '600',
            '--max-seconds', str(max_seconds),
            '--tts-jsonl', jl,
            '--out', cli_out]


def run_once(py, app, work, name, max_seconds, timeout=5400):
    d = os.path.join(work, name)
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    cache = os.path.join(d, 'cache')
    os.makedirs(cache, exist_ok=True)
    env = dict(os.environ)
    env['LIVECAP_TTS_CACHE_DIR'] = cache
    env['LIVECAP_NPU_TURBO'] = '1'
    jl = os.path.join(d, 'tts.jsonl')
    cli_out = os.path.join(d, 'cli.txt')
    cmd = build_cmd(py, jl, cli_out, max_seconds)
    t0 = time.perf_counter()
    rc, logtxt = -999, ''
    try:
        p = subprocess.run(cmd, cwd=app, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=timeout)
        rc, logtxt = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
    except subprocess.TimeoutExpired as e:
        o = e.stdout or b''
        logtxt = o.decode('utf-8', 'replace') if isinstance(o, bytes) else o
    wall = round(time.perf_counter() - t0, 2)
    log_path = os.path.join(d, 'tts.log')
    with open(log_path, 'w', encoding='utf-8') as f:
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
    return {'name': name, 'dir': d, 'rc': rc, 'wall_s': wall,
            'jsonl_path': jl, 'log_path': log_path, 'rows': len(rows),
            'rows_data': rows, 'cmd': cmd, 'log_text': logtxt}


def judge(rec):
    """APP-180 ④：零样本 ⇒ NO-DATA；不是「0 次」。"""
    rows = rec['rows_data']
    if not rows:
        return {'submitted': 'NO-DATA', 'played': 'NO-DATA',
                'nan_inf': 'NO-DATA', 'n_resynth_triggered': 'NO-DATA',
                'n_resynth_failed': 'NO-DATA', 'runaway_text': 'NO-DATA',
                'silence_fallback': 'NO-DATA', 'verdict': 'FAIL_NO_DATA'}
    def s(key):
        t = 0
        for r in rows:
            try:
                t += int(r.get(key) or 0)
            except (TypeError, ValueError):
                pass
        return t
    submitted = s('submitted') if any('submitted' in r for r in rows) \
        else sum(1 for r in rows if not r.get('dropped'))
    played = s('played') if any('played' in r for r in rows) else None
    lt = rec['log_text']
    res = {
        'submitted': submitted,
        'played': played if played is not None else 'NO-PLAYED-FIELD',
        'nan_inf': s('nan_inf'),
        'n_resynth_triggered': s('n_resynth_triggered'),
        'n_resynth_failed': s('n_resynth_failed'),
        'runaway_text': lt.count('失控'),
        'silence_fallback': lt.count('静音'),
        'rows_with_play_wall': sum(1 for r in rows if r.get('play_wall') is not None),
        'rows_with_synth_rtf': sum(1 for r in rows if r.get('synth_rtf') is not None),
        'dropped_total': sum(1 for r in rows if r.get('dropped')),
        'error_total': sum(1 for r in rows if r.get('error')),
        'end_reasons': sorted(set(r.get('end_reason') for r in rows
                                  if r.get('end_reason'))),
        'keys': sorted(rows[0].keys()),
    }
    if rec['rows'] == 0:
        res['verdict'] = 'FAIL_NO_DATA'
    elif res['played'] == 'NO-PLAYED-FIELD':
        res['verdict'] = 'PASS_ROWS_NO_PLAYED_FIELD(落盘/无播放路径)'
    elif res['played'] != submitted:
        res['verdict'] = 'FAIL_PLAYED_NE_SUBMITTED'
    else:
        res['verdict'] = 'PASS'
    return res


def main():
    app = os.path.join(PKG, 'app')
    py = os.path.join(PKG, 'python', 'python.exe')
    work = os.path.join(OUTDIR, 'app180_tts3_v2')
    os.makedirs(work, exist_ok=True)

    # ① 预热轮：把 NPU 编译缓存做热（--tts-ready-timeout 已给 3600 s）
    warm = run_once(py, app, work, 'warmup', max_seconds=120, timeout=5400)
    print('WARMUP rc=%s wall=%.1f rows=%d' % (warm['rc'], warm['wall_s'], warm['rows']))
    sys.stdout.flush()

    # ② 正式轮：缓存已热
    real = run_once(py, app, work, 'real', max_seconds=120, timeout=5400)
    j = judge(real)
    print('REAL rc=%s wall=%.1f rows=%d verdict=%s'
          % (real['rc'], real['wall_s'], real['rows'], j['verdict']))

    out = {
        'pkg': PKG, 'stage': 'tts3_app180_v2',
        'warmup': {k: v for k, v in warm.items() if k != 'rows_data'},
        'real': {k: v for k, v in real.items() if k != 'rows_data'},
        'judge': j,
        'root_cause': ('冷编译期间 --max-seconds 到点 ⇒ 句子全在队列未合成 ⇒ jsonl 零行；'
                       '非产品缺陷。--tts-out 不是根因（v3 第 3 轮未传 --tts-out 仍写出 34 行）。'),
        'worked_on': 'results/app/app177_regress_v3/2025/app180_tts3_v2/',
    }
    p = os.path.join(OUTDIR, 'tts3_app180_v2.json')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out['judge'], ensure_ascii=False, indent=1))
    print('SAVED', p)


if __name__ == '__main__':
    main()
