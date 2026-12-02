# -*- coding: utf-8 -*-
"""Fill bridge landmark fields from the captured stdout log (no fabrication)."""
import io
import json
import os
import re

P = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app167_runtime_evidence.json'
d = json.loads(io.open(P, encoding='utf-8').read())


def last(lines, pat):
    r = re.compile(pat)
    hits = [ln for ln in lines if r.search(ln)]
    return hits[-1] if hits else ''


for k in ('bridge_cold', 'bridge_warm'):
    r = d[k]
    lines = r.get('lines') or []
    for field, pat in (
        ('asr_ready_line', r'\[ext-engine\] ASR 就绪（'),
        ('mt_ready_line', r'\[ext-engine\] MT 就绪（'),
        ('first_hint_line', r'首次运行需要编译模型'),
        ('tick_line', r'首次运行编译模型进行中'),
        ('timeout_line', r'连接超时|timeout|丢句'),
    ):
        r[field] = last(lines, pat)
    m = re.search(r'总耗时\s+([\d.]+)\s*秒', ' '.join(lines))
    r['warmup_total_s'] = float(m.group(1)) if m else None

with io.open(P, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(d, ensure_ascii=False, indent=2))
for k in ('bridge_cold', 'bridge_warm'):
    r = d[k]
    print(k, 'ready', r['ready_s'], 'warmup', r.get('warmup_total_s'),
          'asr=', r['asr_ready_line'][:70], '| mt=', r['mt_ready_line'][:70],
          '| timeout=', r['timeout_line'][:40])
