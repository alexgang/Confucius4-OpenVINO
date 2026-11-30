r"""app037_cp3_abba_v15.py —— APP-017 第②项：**检查点 3**（TTS 实时性 + ABBA）

针对 v1.5 客户包（**真正要交付的那一份**）跑 APP-001 检查点 3 的验收：

    「ABBA（tts off/on/on/off）报告 ASR RTF 增量（≤+0.10）、语音输出延迟
      P50/P95、积压和丢句数；--tts-out 输出的 wav 交给 reviewer 回转写。」

🔴 与旧脚本 `live_caption/replay_abba_tts_e2e.py` 的差别
----------------------------------------------------
旧脚本的 STAGE 指向 **v1.3**（`abba_stage/app`），且硬编码 `PY = v1.3\python\python.exe`
⇒ 跑的是**三周前的包**，测不到 v1.5 的 TTS 正式版 / INT8 翻译 / 接缝去重。
本脚本改为**直接在 v1.5 干净解压目录**里跑（`--pkg` 参数）⇒ 测的就是交付物。

🔴 计时纪律
-----------
- **持共享机器锁** `C:\Users\Trekker-PTL\shared\MACHINE_LOCK`（绝对路径）
  ⇒ 用仓库根 `machine_lock_app.py`（ctypes 判活 + fail-closed + 双格式 payload）
- 锁**已存在就等待**；🔴 **回收锁前必须用 `OpenProcess` + `GetExitCodeProcess`
  确认 PID 真死**，探测失败一律视为存活。
- **计时窗口内不启动任何额外的 `python.exe`**（本脚本自身是唯一的 python 进程，
  子进程是包内 python —— 那是**被测对象**，不是干扰源）。

🔴 设备摆放（按交接单 §19 / `device_config.DEFAULTS`）
---------------------------------------------------
- ASR = GPU.0（Intel 集显）、MT = GPU.0、**TTS = NPU**（NPU 不支持 f32 ⇒ f16）

🔴 产物
------
- 全部写**仓库外** `C:\Users\Trekker-PTL\abba_out\e2e\<run>\`（APP-005①）
- 报告 `abba_report_v15.json`（含**原始字段**，不贴原文）
- `--tts-out` 的 wav + `.tts.jsonl` 逐句时间线 ⇒ 交 reviewer 回转写

用法
----
    python app037_cp3_abba_v15.py --pkg <v1.5 干净目录> --seconds 60
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO)

# 🔴 共享锁实现（仓库根）—— 不自写
import machine_lock_app as MLA   # noqa: E402

OUTROOT = r'C:\Users\Trekker-PTL\abba_out\e2e'

RE_ASR = re.compile(
    r'音频\s+(?P<audio_s>[\d.]+)s\s+墙钟\s+(?P<wall>[\d.]+)s\s+'
    r'RTF\(计算\)\s+(?P<rtf>[\d.]+)\s+出字延迟中位\s+(?P<lag>[\d]+)\s*ms\s+'
    r'最大积压\s+(?P<backlog>[\d.]+)s\s+段\s+(?P<segs>\d+)')
RE_MT = re.compile(
    r'翻译\s+target=(?P<target>\S+)\s+后端=(?P<engine>\S+)\s+设备\s+(?P<device>\S+)\s+'
    r'state=(?P<state>\S+)\s+句数\s+(?P<n>\d+)\s+延迟中位\s+(?P<lat>[\d.]+)\s*ms\s+'
    r'P95\s+(?P<p95>[\d.]+)\s*ms\s+TTFT\s+(?P<ttft>[\d.]+)\s*ms\s+(?P<tok>[\d.]+)\s+tok/s')
RE_TTS = re.compile(
    r'首包\s+(?P<first>[\d.]+)s\s+积压\s+当前\s+(?P<bl>[\d.]+)s\s*/\s*最大\s+'
    r'(?P<blmax>[\d.]+)s\s+提交\s+(?P<sub>\d+)\s+播完\s+(?P<played>\d+)\s+'
    r'丢弃\s+(?P<dropped>\d+)\s+重启\s+(?P<restart>\d+)')


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _i(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def parse_stdout(text):
    out = {}
    m = RE_ASR.search(text)
    if m:
        out.update(asr_audio_s=_f(m.group('audio_s')),
                   asr_wall_s=_f(m.group('wall')),
                   asr_rtf=_f(m.group('rtf')),
                   asr_lag_ms=_i(m.group('lag')),
                   asr_max_backlog_s=_f(m.group('backlog')),
                   asr_segs=_i(m.group('segs')))
    m = RE_MT.search(text)
    if m:
        out.update(mt_target=m.group('target'), mt_engine=m.group('engine'),
                   mt_device=m.group('device'), mt_state=m.group('state'),
                   mt_n=_i(m.group('n')), mt_lat_med_ms=_f(m.group('lat')),
                   mt_lat_p95_ms=_f(m.group('p95')), mt_ttft_ms=_f(m.group('ttft')),
                   mt_tok_s=_f(m.group('tok')))
    m = RE_TTS.search(text)
    if m:
        out.update(tts_first_packet_s=_f(m.group('first')),
                   tts_backlog_s=_f(m.group('bl')),
                   tts_max_backlog_s=_f(m.group('blmax')),
                   tts_n_submitted=_i(m.group('sub')),
                   tts_n_played=_i(m.group('played')),
                   tts_n_dropped=_i(m.group('dropped')),
                   tts_n_restart=_i(m.group('restart')))
    return out


def read_jsonl(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
    return rows


def _pct(sorted_vals, pct):
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return sorted_vals[f]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def latency_stats(rows):
    """每句「入队 → 首包」的延迟分布（ms）。"""
    fp = [r['t_first_packet'] for r in rows
          if r.get('t_first_packet') is not None]
    dropped = sum(1 for r in rows if r.get('dropped'))
    err = sum(1 for r in rows if r.get('error'))
    dur = [r['dur_s'] for r in rows if r.get('dur_s') is not None]
    out = {'n_rows': len(rows), 'n_with_first_packet': len(fp),
           'n_dropped': dropped, 'n_error': err,
           'speech_duration_s': round(sum(dur), 3) if dur else None}
    if fp:
        fp_ms = sorted(x * 1000.0 for x in fp)
        out.update(first_packet_p50_ms=round(statistics.median(fp_ms), 1),
                   first_packet_p95_ms=round(_pct(fp_ms, 95), 1),
                   first_packet_min_ms=round(fp_ms[0], 1),
                   first_packet_max_ms=round(fp_ms[-1], 1))
    return out


def count_lines(path):
    if not os.path.isfile(path):
        return None, None
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        lines = [ln.strip() for ln in f]
    return len(lines), sum(1 for ln in lines if ln)


def run_once(pkg, audio, seconds, tts_on, outdir, name, args):
    os.makedirs(outdir, exist_ok=True)
    out_txt = os.path.join(outdir, '%s.txt' % name)
    out_wav = os.path.join(outdir, '%s.tts.wav' % name)
    py = os.path.join(pkg, 'python', 'python.exe')
    app = os.path.join(pkg, 'app', 'live_caption_app.py')

    cmd = [py, app,
           '--cli', '--file', audio,
           '--engine', 'gpu_int8',
           '--asr-lang', args.asr_lang,
           '--max-seconds', str(seconds),
           '--translate', 'zh',
           '--out', out_txt,
           '--asr-device', args.asr_device,
           '--mt-device', args.mt_device,
           '--tts', 'on' if tts_on else 'off',
           '--tts-device', args.tts_device,
           '--tts-voice', args.tts_voice,
           '--tts-precision', args.tts_precision,
           '--tts-out', out_wav]
    if args.mt_engine:
        cmd += ['--mt-engine', args.mt_engine]

    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, timeout=args.timeout)
    wall = time.time() - t0
    out_txt_s = p.stdout.decode('utf-8', errors='replace')
    err_txt = p.stderr.decode('utf-8', errors='replace')

    res = parse_stdout(out_txt_s)
    res.update(name=name, tts_on=bool(tts_on), exit_code=p.returncode,
               proc_wall_s=round(wall, 2),
               cmd=' '.join(cmd))
    jsonl = out_wav + '.tts.jsonl'
    res['tts_jsonl'] = jsonl if os.path.isfile(jsonl) else None
    res['tts_jsonl_stats'] = latency_stats(read_jsonl(jsonl))
    res['tts_wav'] = out_wav if os.path.isfile(out_wav) else None
    res['tts_wav_bytes'] = (os.path.getsize(out_wav)
                            if os.path.isfile(out_wav) else None)
    n, ne = count_lines(out_txt)
    res['out_txt_lines_total'] = n
    res['out_txt_lines_nonempty'] = ne
    mt_txt = os.path.splitext(out_txt)[0] + '.mt.txt'
    res['mt_txt'] = mt_txt if os.path.isfile(mt_txt) else None
    mn, mne = count_lines(mt_txt)
    res['mt_txt_lines_total'] = mn
    res['mt_txt_lines_nonempty'] = mne
    with open(os.path.join(outdir, '%s.stdout.txt' % name), 'w',
              encoding='utf-8') as f:
        f.write(out_txt_s)
    with open(os.path.join(outdir, '%s.stderr.txt' % name), 'w',
              encoding='utf-8') as f:
        f.write(err_txt)
    res['stderr_tail'] = err_txt[-1500:]
    return res


def summarize(results):
    off = [r for r in results if not r['tts_on']]
    on = [r for r in results if r['tts_on']]

    def m(rs, key):
        vals = [r[key] for r in rs if r.get(key) is not None]
        return (sum(vals) / len(vals)) if vals else None

    def rng(rs, key):
        vals = [r[key] for r in rs if r.get(key) is not None]
        return (max(vals) - min(vals)) if vals else None

    s = {}
    for tag, rs in (('off', off), ('on', on)):
        if not rs:
            continue
        s[tag] = {'n': len(rs),
                  'asr_rtf_mean': m(rs, 'asr_rtf'),
                  'asr_rtf_range': rng(rs, 'asr_rtf'),
                  'asr_rtf_values': [r.get('asr_rtf') for r in rs],
                  'asr_lag_ms_mean': m(rs, 'asr_lag_ms'),
                  'asr_segs_mean': m(rs, 'asr_segs'),
                  'asr_wall_s_mean': m(rs, 'asr_wall_s'),
                  'mt_lat_med_ms_mean': m(rs, 'mt_lat_med_ms'),
                  'mt_lat_p95_ms_mean': m(rs, 'mt_lat_p95_ms'),
                  'mt_tok_s_mean': m(rs, 'mt_tok_s')}
    if s.get('off') and s.get('on') and s['off']['asr_rtf_mean'] is not None:
        delta = s['on']['asr_rtf_mean'] - s['off']['asr_rtf_mean']
        s['asr_rtf_delta'] = round(delta, 4)
        s['asr_rtf_delta_ok'] = (delta <= 0.10)
        s['asr_rtf_noise_off_range'] = s['off']['asr_rtf_range']
        s['asr_rtf_noise_on_range'] = s['on']['asr_rtf_range']
    drops = [r.get('tts_n_dropped') for r in on if r.get('tts_n_dropped') is not None]
    subs = [r.get('tts_n_submitted') for r in on if r.get('tts_n_submitted') is not None]
    played = [r.get('tts_n_played') for r in on if r.get('tts_n_played') is not None]
    p50 = [r['tts_jsonl_stats'].get('first_packet_p50_ms') for r in on
           if r.get('tts_jsonl_stats', {}).get('first_packet_p50_ms') is not None]
    p95 = [r['tts_jsonl_stats'].get('first_packet_p95_ms') for r in on
           if r.get('tts_jsonl_stats', {}).get('first_packet_p95_ms') is not None]
    blm = [r.get('tts_max_backlog_s') for r in on
           if r.get('tts_max_backlog_s') is not None]
    s['tts'] = {
        'n_runs': len(on),
        'n_submitted_total': sum(subs) if subs else None,
        'n_played_total': sum(played) if played else None,
        'n_dropped_total': sum(drops) if drops else None,
        'n_dropped_max': max(drops) if drops else None,
        'first_packet_p50_ms_mean': (sum(p50) / len(p50)) if p50 else None,
        'first_packet_p95_ms_mean': (sum(p95) / len(p95)) if p95 else None,
        'max_backlog_s_max': max(blm) if blm else None,
        'first_packet_p50_ms_per_run': p50,
        'first_packet_p95_ms_per_run': p95,
    }
    # 🔴 不变式：submitted = played + dropped（每句恰好算一次）
    inv = []
    for r in on:
        sub = r.get('tts_n_submitted')
        pl = r.get('tts_n_played')
        dr = r.get('tts_n_dropped')
        if None in (sub, pl, dr):
            continue
        inv.append(dict(name=r['name'], submitted=sub, played=pl, dropped=dr,
                        ok=(sub == pl + dr)))
    s['tts']['invariant_sub_eq_played_plus_dropped'] = inv
    s['tts']['invariant_all_ok'] = bool(inv) and all(x['ok'] for x in inv)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pkg', required=True,
                    help='v1.5 客户包**干净解压目录**')
    ap.add_argument('--audio', default=r'C:\Users\Trekker-PTL\abba_out\abba_input_16k.wav')
    ap.add_argument('--seconds', type=float, default=60.0)
    ap.add_argument('--asr-device', default='GPU.0')
    ap.add_argument('--mt-device', default='GPU.0')
    ap.add_argument('--tts-device', default='NPU')
    ap.add_argument('--tts-voice', default='A')
    ap.add_argument('--tts-precision', default='f16', choices=['f32', 'f16'])
    ap.add_argument('--asr-lang', default='English')
    ap.add_argument('--mt-engine', default=None)
    ap.add_argument('--module', default='app')
    ap.add_argument('--run-name', default=None)
    ap.add_argument('--timeout', type=float, default=3600)
    ap.add_argument('--lock-timeout', type=float, default=10800)
    ap.add_argument('--quiet-seconds', type=float, default=45.0,
                    help='安静窗口：外部 python 进程为空需持续多少秒')
    ap.add_argument('--quiet-timeout', type=float, default=3600.0)
    args = ap.parse_args()

    run_name = args.run_name or time.strftime('v15_%Y%m%d_%H%M%S')
    outdir = os.path.join(OUTROOT, run_name)
    os.makedirs(outdir, exist_ok=True)

    # 🔴 持共享机器锁（绝对路径；已存在则等待；回收前 ctypes 判活）
    print('[lock] 取共享机器锁（module=%s）…' % args.module, flush=True)
    ok, payload = MLA.acquire(module=args.module, timeout=args.lock_timeout,
                               poll=20.0, verbose=True)
    if not ok:
        print('🔴 未能取得锁 ⇒ 放弃本轮', flush=True)
        return 2
    print('[lock] 已持有：%s' % payload, flush=True)
    try:
        # 🔴🔴 第二层：**安静窗口**（锁挡不住「不持锁」的别的模块作业）
        # ⇒ 取锁后再等「外部 python 进程为空且持续 N 秒」
        if args.quiet_seconds > 0:
            sys.path.insert(0, HERE)
            import app037_quiet_window as QW
            print('[quiet] 等安静窗口（%.0f s）…' % args.quiet_seconds,
                  flush=True)
            rc = QW.wait_quiet(args.quiet_seconds, args.quiet_timeout)
            if rc != 0:
                print('🔴 未能进入安静窗口 ⇒ 放弃本轮（不产出污染的计时）',
                      flush=True)
                return 3
        plan = [('abba1_off', False), ('abba2_on', True),
                ('abba3_on', True), ('abba4_off', False)]
        results = []
        for name, tts_on in plan:
            print('\n===== %s（tts=%s）=====' % (name, 'on' if tts_on else 'off'),
                  flush=True)
            r = run_once(args.pkg, args.audio, args.seconds, tts_on, outdir,
                         name, args)
            results.append(r)
            print('  exit=%s rtf=%s segs=%s wall=%ss proc_wall=%ss' % (
                r['exit_code'], r.get('asr_rtf'), r.get('asr_segs'),
                r.get('asr_wall_s'), r.get('proc_wall_s')), flush=True)
            print('  MT: lat_med=%s P95=%s tok/s=%s' % (
                r.get('mt_lat_med_ms'), r.get('mt_lat_p95_ms'),
                r.get('mt_tok_s')), flush=True)
            if tts_on:
                jl = r.get('tts_jsonl_stats') or {}
                print('  TTS: 首包=%ss 积压max=%ss 提交=%s 播完=%s 丢弃=%s' % (
                    r.get('tts_first_packet_s'), r.get('tts_max_backlog_s'),
                    r.get('tts_n_submitted'), r.get('tts_n_played'),
                    r.get('tts_n_dropped')), flush=True)
                print('  TTS 首包延迟 P50=%sms P95=%sms (有首包 %s/%s)' % (
                    jl.get('first_packet_p50_ms'), jl.get('first_packet_p95_ms'),
                    jl.get('n_with_first_packet'), jl.get('n_rows')), flush=True)
            if r['exit_code'] != 0:
                print('  stderr tail:', r['stderr_tail'][-800:], flush=True)

        summary = summarize(results)
        report = {
            'run_name': run_name,
            'pkg': args.pkg,
            'outdir': outdir,
            'audio': os.path.basename(args.audio),
            'seconds': args.seconds,
            'asr_lang': args.asr_lang,
            'devices': {'asr': args.asr_device, 'mt': args.mt_device,
                        'tts': args.tts_device},
            'tts_voice': args.tts_voice,
            'tts_precision': args.tts_precision,
            'plan': [n for n, _ in plan],
            'lock_payload': payload,
            'summary': summary,
            'results': results,
        }
        rp = os.path.join(outdir, 'abba_report_v15.json')
        with open(rp, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print('\n===== ABBA 判读 =====', flush=True)
        print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
        print('\n报告已落盘: %s' % rp, flush=True)
    finally:
        MLA.release(payload)
        print('[lock] 已释放', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
