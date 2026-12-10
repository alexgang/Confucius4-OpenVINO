# -*- coding: utf-8 -*-
"""汇总 v3 回归六 stage × 两臂结果（数字全部从 JSON 读出，不手抄）。"""
import json
import os

R = r'C:\Users\Trekker-PLT\PLACEHOLDER'
R = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app177_regress_v3'

out = {}
for arm in ('2025', '2024'):
    rec = {}
    for st in ('cold', 'npu_tts', 'mt', 'asr', 'tts3', 'bgsep'):
        p = os.path.join(R, arm, st + '.json')
        d = json.load(open(p, encoding='utf-8'))
        if st == 'cold':
            r1, r2 = d['runs']
            rec[st] = {
                'run1_rc': r1['rc'], 'run1_wall_s': r1['wall_s'],
                'run1_need_compile': d.get('run1_needed_compile'),
                'run2_rc': r2['rc'], 'run2_wall_s': r2['wall_s'],
                'run2_need_compile': d.get('run2_needed_compile'),
                'cache_hit_second_run': d.get('cache_hit_second_run'),
                'wall_delta_s': d.get('wall_delta_s'),
                'hit_evidence': r2.get('cache_hit_evidence'),
                'need_evidence_n': len(r1.get('needs_compile_evidence') or []),
                'device_lines': r1.get('device_lines'),
                'ov_version': d.get('ov_version'),
            }
        elif st == 'npu_tts':
            r = d['run']
            sc = d['selfcheck'].get('json') or {}
            rec[st] = {
                'rc': r['rc'], 'wall_s': r['wall_s'],
                'nan_inf': r['nan_inf'], 'nan_text': r['nan_text'],
                'eos': r['eos'], 'runaway': r['runaway'],
                'resynth': r['resynth'], 'turbo_accepted': r['turbo_accepted'],
                'turbo_lines_n': len(r.get('turbo_lines') or []),
                'turbo_sample': (r.get('turbo_lines') or [])[:3],
                'selfcheck_turbo_requested': sc.get('turbo_requested'),
                'selfcheck_turbo_state': sc.get('turbo_state'),
                'selfcheck_map_language': sc.get('map_language'),
                'ov_version': d.get('ov_version'),
            }
        elif st == 'mt':
            rows = d['rows']
            errs = [x for x in rows if x.get('err')]
            lat = sorted(x['lat_ms'] for x in rows)
            rec[st] = {
                'n': len(rows), 'err_count': len(errs),
                'lat_p50_ms': lat[len(lat) // 2] if lat else None,
                'lat_max_ms': lat[-1] if lat else None,
                'ov_version': d.get('ov_version'),
            }
        elif st == 'asr':
            rec[st] = {
                'rc': d['rc'], 'wall_s': d['wall_s'],
                'transcript_chars': d['transcript_chars'], 'rtf': d['rtf'],
                'ov_version': d.get('ov_version'),
            }
        elif st == 'tts3':
            rounds = d['rounds']
            rec[st] = {
                'rounds': len(rounds),
                'rcs': [x['rc'] for x in rounds],
                'rows_total': sum(x['rows'] for x in rounds),
                'nan_inf_total': sum(x['nan_inf'] for x in rounds),
                'n_resynth_triggered': sum(x['n_resynth_triggered'] for x in rounds),
                'n_resynth_failed': sum(x['n_resynth_failed'] for x in rounds),
                'silence_fallback': sum(x['silence_fallback'] for x in rounds),
                'runaway_text': sum(x['runaway_text'] for x in rounds),
                'submitted_total': sum(x.get('submitted', 0) for x in rounds),
                'played_total': sum(x.get('played', 0) for x in rounds),
                'ov_version': d.get('ov_version'),
            }
        elif st == 'bgsep':
            j = d.get('json') or {}
            rec[st] = {
                'rc': d.get('rc'),
                'module': j.get('module'),
                'model_exists': j.get('model_exists'),
                'compile_s': j.get('compile_s'),
                'device': j.get('device'),
                'sep_s': j.get('sep_s'),
                'sep_shape': j.get('sep_shape'),
                'sep_sources': j.get('sep_sources'),
                'sep_rms': j.get('sep_rms'),
                'sep_rms_nonzero': j.get('sep_rms_nonzero'),
                'sep_max_abs': j.get('sep_max_abs'),
                'sep_finite': j.get('sep_finite'),
                'ov_version': d.get('ov_version'),
            }
    out[arm] = rec

# MT / ASR 对照
rep_p = os.path.join(R, 'driver_report.json')
if os.path.exists(rep_p):
    rep = json.load(open(rep_p, encoding='utf-8'))
    out['mt_compare'] = rep.get('mt_compare')
    out['asr_compare'] = rep.get('asr_compare')
    out['started'] = rep.get('started')
    out['finished'] = rep.get('finished')

print(json.dumps(out, ensure_ascii=False, indent=1))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       'app177_v3_summary.json'), 'w', encoding='utf-8') as f:
    f.write(json.dumps(out, ensure_ascii=False, indent=1))
