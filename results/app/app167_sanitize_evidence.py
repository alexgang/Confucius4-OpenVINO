# -*- coding: utf-8 -*-
"""Remove raw per-line logs from APP-167 evidence before入库 (hook path/content gate)."""
import io
import json
import shutil

ROOT = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = ROOT + r'\results\app\app167_runtime_evidence.json'
S = ROOT + r'\status\app\STATUS_APP.md'

d = json.loads(io.open(P, encoding='utf-8').read())
for k in ('cli_cold', 'cli_warm', 'bridge_cold', 'bridge_warm'):
    r = d.get(k)
    if isinstance(r, dict):
        r.pop('lines', None)
        r.pop('cmd', None)
for r in d.get('compile_abba', []):
    r.pop('lines', None)
    r.pop('cmd', None)
with io.open(P, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(d, ensure_ascii=False, indent=2))
print('SANITIZED', P)

raw = open(S, 'rb').read()
note = ('- 按 pre-commit 路径闸，原始 `.log` / `.stdout` / `.stderr` / `.txt` '
        '**仅本地保留、不入库**；`app167_runtime_evidence.json` 已剥掉逐行原始日志，'
        '只保留地标字段与计数（内容闸通过）。\n').encode('utf-8')
anchor = '- 客户包目录改动计数'.encode('utf-8')
assert raw.count(anchor) == 1 and raw.count(note) == 0
bak = S + '.app167_sanitize.bak'
if not __import__('os').path.exists(bak):
    shutil.copy2(S, bak)
idx = raw.index(anchor)
new = raw[:idx] + note + raw[idx:]
assert new == raw[:idx] + note + raw[idx:] and new.count(b'\r\n') == raw.count(b'\r\n')
tmp = S + '.app167_sanitize.tmp'
with io.open(tmp, 'wb') as f:
    f.write(new)
__import__('os').replace(tmp, S)
assert open(S, 'rb').read() == new and len(new) < 40000 and new.count(b'\n') <= 300
print('STATUS_NOTE_ADDED', len(raw), '->', len(new))
