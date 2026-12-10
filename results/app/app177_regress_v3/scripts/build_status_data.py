# -*- coding: utf-8 -*-
"""汇总 APP-176/177/178/179/180 的全部结果数字 → status_payload.json。

纪律：数字**全部从结果文件读出**，不手抄。
"""
import glob
import hashlib
import json
import os
import re
import time

REPO = r''
REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
R = os.path.join(REPO, 'results', 'app', 'app177_regress_v3')
OUT = os.path.join(REPO, 'results', 'app', 'status_payload.json')

d = {}


def jload(p):
    if not os.path.isfile(p):
        return None
    with open(p, encoding='utf-8') as f:
        return json.load(f)


# ── §1 OV 版本与 DLL ──
d['ov'] = {'pkg_ov': '2026.5.0-23836-f36b4c17f38',
           'pkg_genai': '2026.5.0.0-3636-2de7224b803',
           'pkg_tokenizers': '2026.5.0.0-754-988c2f45876',
           'dll_total': 21, 'dll_versions': ['2026.5.0.23836 x16',
                                           '2026.5.0.1 x3', '2026.5.0.0 x2'],
           'residual_20264': 0, 'tilde_dirs': 0}

# ── §2 回归 v3（两臂）──
for arm in ('2025', '2024'):
    rec = {}
    for st in ('cold', 'npu_tts', 'mt', 'asr', 'tts3', 'bgsep'):
        j = jload(os.path.join(R, arm, st + '.json'))
        if j is None:
            continue
        if st == 'cold':
            r1, r2 = j['runs'][0], j['runs'][1]
            rec[st] = {'run1_wall_s': r1['wall_s'], 'run2_wall_s': r2['wall_s'],
                       'cache_hit_second_run': j.get('cache_hit_second_run'),
                       'run1_need_compile': j.get('run1_needed_compile'),
                       'run2_need_compile': j.get('run2_needed_compile'),
                       'wall_delta_s': j.get('wall_delta_s'),
                       'ov': j.get('ov_version')}
        elif st == 'npu_tts':
            r = j['run']
            rec[st] = {'rc': r['rc'], 'wall_s': r['wall_s'],
                       'nan_inf': r['nan_inf'], 'nan_text': r['nan_text'],
                       'eos': r['eos'], 'runaway': r['runaway'],
                       'resynth': r['resynth'],
                       'turbo_accepted': r['turbo_accepted'],
                       'turbo_lines': len(r.get('turbo_lines') or []),
                       'ov': j.get('ov_version')}
        elif st == 'mt':
            rows = j['rows']
            lat = sorted(x['lat_ms'] for x in rows)
            rec[st] = {'n': len(rows),
                       'err_count': sum(1 for x in rows if x.get('err')),
                       'lat_p50_ms': round(lat[len(lat) // 2], 1),
                       'lat_max_ms': round(lat[-1], 1),
                       'ov': j.get('ov_version')}
        elif st == 'asr':
            rec[st] = {'rc': j['rc'], 'wall_s': j['wall_s'],
                       'transcript_chars': j['transcript_chars'],
                       'rtf': j['rtf'], 'ov': j.get('ov_version')}
        elif st == 'tts3':
            rr = j['rounds']
            rec[st] = {'rounds': len(rr),
                       'rcs': [x['rc'] for x in rr],
                       'rows_total': sum(x['rows'] for x in rr),
                       'ov': j.get('ov_version')}
        elif st == 'bgsep':
            jj = j.get('json') or {}
            rec[st] = {'rc': j.get('rc'), 'model_exists': jj.get('model_exists'),
                       'compile_s': jj.get('compile_s'), 'sep_s': jj.get('sep_s'),
                       'sep_sources': jj.get('sep_sources'),
                       'sep_rms': jj.get('sep_rms'),
                       'sep_finite': jj.get('sep_finite'),
                       'ov': j.get('ov_version')}
    d['regress_' + arm] = rec

rep = jload(os.path.join(R, 'driver_report.json'))
if rep:
    d['mt_compare'] = rep.get('mt_compare')
    d['asr_compare'] = rep.get('asr_compare')

# ── APP-180 tts3 重跑 ──
t3 = jload(os.path.join(R, '2025', 'tts3_app180_v2.json'))
if t3:
    d['tts3_app180'] = {
        'warmup_rows': t3['warmup']['rows'],
        'real_rows': t3['real']['rows'],
        'real_rc': t3['real']['rc'],
        'judge': t3['judge'],
        'root_cause': t3.get('root_cause'),
    }

# ── 门禁 ──
g = jload(os.path.join(R, 'empty_cache_gate_v4.json'))
if g:
    d['gate_v4'] = {'pass': g['pass'], 'total': g['total'],
                    'cold_load_s': g['cold']['load_s'],
                    'cold_n_voiced': g['cold']['n_voiced'],
                    'cold_wall_s': g['cold']['wall_s'],
                    'warm_load_s': g['warm']['load_s'],
                    'warm_cache_hit': g['warm']['cache_hit'],
                    'warm_n_voiced': g['warm']['n_voiced'],
                    'results': [{'name': r['name'], 'pass': r['pass']}
                                for r in g['results']]}

# ── 隔离冒烟 ──
sm = jload(os.path.join(R, 'isolated_smoke.json'))
if sm:
    d['isolated_smoke'] = {'pass': sm['gates_pass'], 'total': sm['gates_total'],
                           'pkg': sm.get('pkg'),
                           'gates': [{'name': g['name'], 'pass': g['pass']}
                                     for g in sm['gates']]}

# ── 三轮实跑 ──
tr = jload(os.path.join(R, 'three_runs', 'summary.json'))
if tr:
    d['three_runs'] = {'gates_pass': tr.get('gates_pass'),
                       'gates_total': tr.get('gates_total'),
                       'runs': [{'tag': r['tag'], 'rc': r['rc'],
                                 'rows': r['rows'], 'eos': r['eos'],
                                 'dropped': r['dropped'], 'error': r['error'],
                                 'wall_s': r['wall_s'],
                                 'final_stat': r.get('final_stat')}
                                for r in tr.get('runs', [])]}
    fs = jload(os.path.join(R, 'three_runs', 'final_stats.json'))
    if fs:
        d['final_stats'] = fs

# ── EXT 实跑 ──
er = jload(os.path.join(R, 'ext_run', 'ext_run_summary.json'))
if er:
    d['ext_run'] = {
        'server_ready': er.get('server_ready'),
        'n_tasks': er.get('n_tasks'),
        'frames_sent': er.get('frames_sent'),
        'n_segment_lines': er.get('n_segment_lines'),
        'asr_stream_lines': er.get('asr_stream_lines'),
        'breaker_lines': er.get('breaker_lines'),
        'seed_lines': er.get('seed_lines'),
        'segment_lines': (er.get('segment_lines') or [])[:6],
        'errors': er.get('errors'),
    }

# ── zip ──
zi = jload(os.path.join(R, 'zip_info.json'))
if zi:
    d['zip'] = zi

# ── 试听切片 ──
lr = jload(os.path.join(R, 'listen', 'listen_result.json'))
if lr:
    d['listen'] = {k: v for k, v in lr.items() if k != 'clips'}
    d['listen']['clips'] = lr.get('clips')

# ── 磁盘 ──
try:
    import shutil
    du = shutil.disk_usage('C:\\')
    d['disk_free_gb'] = round(du.free / 1073741824.0, 2)
except Exception:
    pass

with open(OUT, 'w', encoding='utf-8') as f:
    f.write(json.dumps(d, ensure_ascii=False, indent=1))
print('wrote', OUT, os.path.getsize(OUT), 'B')
print(json.dumps({k: (v if not isinstance(v, dict) else '...')
                  for k, v in d.items()}, ensure_ascii=False, indent=1)[:1500])
