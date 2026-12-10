# -*- coding: utf-8 -*-
"""从三轮实跑的日志里重取「最终统计」权威数字（全角冒号 ⇒ 修正 v1 的正则漏匹配）。"""
import io
import json
import os
import re

BASE = os.path.expanduser(r'~\confucius4-openvino\results\app\app177_regress_v3'
                           r'\three_runs')
out = {}
pat = re.compile(r'最终统计（close 后）[：:](.*)')
for tag in ('run1_app', 'run2_app', 'run3_app'):
    p = os.path.join(BASE, tag, 'tts.log')
    if not os.path.isfile(p):
        continue
    s = io.open(p, encoding='utf-8', errors='replace').read()
    m = pat.search(s)
    d = {'final_stat': m.group(1).strip() if m else None}
    for key, pat2 in (('drain_wait_s', r'收尾等就绪\s+([\d.]+)s'),
                      ('drain_timeout_s', r'收尾排空超时\s+([\d.]+)s'),
                      ('lag_s', r'结尾滞后\s+([\d.]+)s'),
                      ('backlog_max_s', r'积压 最大\s+([\d.]+)s')):
        mm = re.search(pat2, s)
        d[key] = float(mm.group(1)) if mm else None
    out[tag] = d
    print(tag, json.dumps(d, ensure_ascii=False))

dest = os.path.join(BASE, 'final_stats.json')
with open(dest, 'w', encoding='utf-8') as f:
    f.write(json.dumps(out, ensure_ascii=False, indent=1))
print('SAVED', dest)
