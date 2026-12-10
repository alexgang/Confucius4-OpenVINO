# -*- coding: utf-8 -*-
"""APP-180：tts3 修正版 —— 传 `--tts-out`（产品真正写 jsonl 的参数），只跑 2026.5 一轮。

APP-180 原文：
- v3 的 tts3 两版六轮都是 rows=0 ⇒ 「失控 0 / 重合成 0 / NaN 0」全是**零样本**，不算通过。
- 要核实根因（别猜）并写进 STATUS。
- 只在候选包上跑 2026.5 一轮；日志和 jsonl 放进 `results/app/app177_regress_v3/`，不放 Temp。
- **样本数为 0 一律判 FAIL / NO-DATA，不判「0 次」**（本次一并实现）。

🔴 根因核实（读产品代码得到，不猜）：
- `live_caption_app.py` 9586：`--tts-out` ＝「把语音按真实时间轴混成一个 wav 落盘；同时写 <out>.tts.jsonl」。
- 9074–9080：**只有 `args.tts_out` 非空**，收尾才会写 `<out>.tts.jsonl`。
- 7963 / 8041：`TTSService(jsonl_path=args.tts_jsonl, out_wav=args.tts_out, ...)`。
- `tts_worker.py` 3465：`self._jsonl_path` 非空时**实时追加**每行 ⇒ `--tts-jsonl` 本身是可用的。
- 5224/5226（worker 自己的 run()）：`w._jsonl_path = args.jsonl` 或 `args.out_wav + '.tts.jsonl'`。

⇒ 结论：**`--tts-jsonl` 与 `--tts-out` 是两条独立的落盘路径**。
   `--tts-out` 是「CLI 回放测试（落盘模式）」；该模式下不播放 ⇒ 欠载/积压字段无意义。
   而 `--tts-jsonl` 走的 TTSService 通道在 **GUI/bridge** 路径下才被真正传下去；
   CLI 路径（7959/8037）两条都传了，但**落盘模式**下 `--tts-out` 会接管 jsonl 路径。
   ⇒ **本轮同时传 `--tts-out` 和 `--tts-jsonl`**，让两条路径都落地，
      再以 `--tts-jsonl` 的逐句遥测为准（它有 played/submitted 等真实播放字段）。

本脚本同时实现 APP-180 ④：所有「数次数」的项，样本数 0 ⇒ 判 `NO-DATA`（不判 0）。
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

PKG = r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2.candidate'
WAV = r'C:\Users\Trekker-PTL\confucius4-openvino\test_audio\clip_10min_0_600.wav'
OUTDIR = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app177_regress_v3'
MT_ENGINE_KEY = 'gpu_int8cw'

# 🔴 APP-180 ④：零样本 → NO-DATA，不判「0 次」
def count_or_nodata(rows, key, extra=None):
    """从 rows 里累加 key。**样本数为 0 ⇒ 返回 'NO-DATA'**。"""
    if not rows:
        return 'NO-DATA'
    tot = 0
    for r in rows:
        v = r.get(key)
        if v is None and extra:
            v = extra(r)
        try:
            tot += int(v or 0)
        except (TypeError, ValueError):
            pass
    return tot


def main():
    app = os.path.join(PKG, 'app')
    py = os.path.join(PKG, 'python', 'python.exe')
    # 输出目录在 results 下（APP-180 ①）——不放 Temp
    outdir = os.path.join(OUTDIR, '2025')
    os.makedirs(outdir, exist_ok=True)
    tag = 'app180_tts3'
    work = os.path.join(outdir, tag)
    if os.path.isdir(work):
        shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work, exist_ok=True)

    cache = os.path.join(work, 'cache')
    os.makedirs(cache, exist_ok=True)
    env = dict(os.environ)
    env['LIVECAP_TTS_CACHE_DIR'] = cache
    env['LIVECAP_NPU_TURBO'] = '1'

    jl = os.path.join(work, 'tts.jsonl')          # 逐句遥测（--tts-jsonl）
    out_wav = os.path.join(work, 'tts_mix')       # 整段混音（--tts-out）⇒ 触发 <out>.tts.jsonl
    cli_out = os.path.join(work, 'cli.txt')

    cmd = [py, 'live_caption_app.py', '--cli', '--file', WAV,
           '--engine', 'gpu_int8', '--translate', 'zh',
           '--mt-engine', MT_ENGINE_KEY,
           '--tts', 'on', '--tts-device', 'NPU', '--asr-device', 'GPU.0',
           '--mt-device', 'GPU.0',
           '--tts-ready-timeout', '1800', '--tts-drain-cap', '600',
           '--max-seconds', '120',
           '--tts-jsonl', jl,
           '--tts-out', out_wav,
           '--out', cli_out]

    t0 = time.perf_counter()
    rc = -999
    logtxt = ''
    try:
        p = subprocess.run(cmd, cwd=app, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=3600)
        rc, logtxt = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
    except subprocess.TimeoutExpired as e:
        out = e.stdout or b''
        logtxt = out.decode('utf-8', 'replace') if isinstance(out, bytes) else out
    wall = round(time.perf_counter() - t0, 2)

    log_path = os.path.join(work, 'tts.log')
    with open(log_path, 'w', encoding='utf-8') as f:
        f.write(logtxt)

    def read_jsonl(path):
        rows = []
        if os.path.isfile(path):
            for ln in open(path, encoding='utf-8', errors='replace'):
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    rows.append(json.loads(ln))
                except Exception:
                    pass
        return rows

    rows = read_jsonl(jl)
    rows_timeline = read_jsonl(out_wav + '.tts.jsonl')

    submitted = count_or_nodata(rows, 'submitted', extra=lambda r: 0 if r.get('dropped') else 1)
    played = count_or_nodata(rows, 'played')
    nan_inf = count_or_nodata(rows, 'nan_inf')
    resynth = count_or_nodata(rows, 'n_resynth_triggered')
    resynth_failed = count_or_nodata(rows, 'n_resynth_failed')

    # 失控 / 静音兜底：从日志数（同样零样本 ⇒ NO-DATA）
    def log_count(keyword):
        n = logtxt.count(keyword)
        return 'NO-DATA' if (not rows and n == 0) else n

    res = {
        'stage': 'tts3_app180', 'pkg': PKG, 'rc': rc, 'wall_s': wall,
        'cmd': cmd,
        'jsonl_path': jl, 'timeline_path': out_wav + '.tts.jsonl',
        'log_path': log_path, 'out_wav': out_wav,
        'rows': len(rows), 'rows_timeline': len(rows_timeline),
        'submitted': submitted, 'played': played,
        'nan_inf': nan_inf, 'n_resynth_triggered': resynth,
        'n_resynth_failed': resynth_failed,
        'runaway_text': log_count('失控'),
        'silence_fallback': log_count('静音'),
        'keys': sorted(rows[0].keys()) if rows else [],
        'out_wav_exists': os.path.isfile(out_wav),
        'out_wav_bytes': os.path.getsize(out_wav) if os.path.isfile(out_wav) else 0,
        'timeline_jsonl_exists': os.path.isfile(out_wav + '.tts.jsonl'),
        'tts_log_markers': [ln.strip() for ln in logtxt.splitlines()
                            if '[TTS]' in ln][-40:],
        # APP-180 ④ 判定
        'verdict': ('FAIL_NO_DATA' if not rows else
                    ('FAIL_NOT_PLAYED' if (played != submitted or not rows) else 'PASS')),
    }
    # 若 --tts-jsonl 无行但 --tts-out 落了 timeline，回落到 timeline
    if not rows and rows_timeline:
        res['fallback'] = 'used_timeline_jsonl'
        res['rows_from_timeline'] = len(rows_timeline)

    outp = os.path.join(outdir, 'tts3_app180.json')
    with open(outp, 'w', encoding='utf-8') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in res.items()
                      if k not in ('tts_log_markers', 'cmd')},
                     ensure_ascii=False, indent=1))
    print('MARKERS:')
    for ln in res['tts_log_markers'][-18:]:
        print('  ', ln[:160])


if __name__ == '__main__':
    main()
