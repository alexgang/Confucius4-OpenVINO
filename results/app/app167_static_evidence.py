# -*- coding: utf-8 -*-
"""APP-167: static evidence for dev-tree changes and package non-modification."""
import hashlib
import io
import json
import os
import time

ROOT = r'C:\Users\Trekker-PTL\confucius4-openvino'
FILES = [
    'live_caption/app165_finalize.py',
    'live_caption/live_caption_app.py',
    'live_caption/tts_worker.py',
    'live_caption/bridge_bootstrap.py',
    'results/app/app167_first_run_hint_patch.py',
    'results/app/test_app167_first_run_hint.py',
    'results/app/app167_runtime_measure.py',
    'results/app/app167_lock_wrapper.py',
]
items = []
for rel in FILES:
    p = os.path.join(ROOT, rel)
    b = open(p, 'rb').read()
    st = os.stat(p)
    items.append({'path': rel, 'bytes': len(b),
                  'mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st.st_mtime)),
                  'sha256': hashlib.sha256(b).hexdigest(),
                  'crlf': b.count(b'\r\n'), 'lf': b.count(b'\n')})

# package directories must be untouched this round (all mtimes before 14:20)
pkgs = []
for name in ('C:\\Users\\Trekker-PTL\\Confucius4_LiveCaption_MiniMVP_v1.2',
             'C:\\Users\\Trekker-PTL\\Confucius4_LiveCaption_MiniMVP_v1.1.1',
             'C:\\Users\\Trekker-PTL\\Confucius4_LiveCaption_v2.6'):
    if not os.path.isdir(name):
        continue
    n_after = 0
    for r, ds, fs in os.walk(name):
        for f in fs:
            try:
                if os.path.getmtime(os.path.join(r, f)) >= time.mktime(time.strptime('2026-12-02 14:20:00', '%Y-%m-%d %H:%M:%S')):
                    n_after += 1
            except OSError:
                pass
    pkgs.append({'path': name, 'files_modified_after_1420': n_after})

doc = {'suite': 'APP-167 static evidence', 'files': items, 'packages': pkgs,
       'generated': time.strftime('%Y-%m-%d %H:%M:%S')}
out = os.path.join(ROOT, 'results', 'app', 'app167_static_evidence.json')
with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(doc, ensure_ascii=False, indent=2))
print(json.dumps({'out': out, 'files': len(items),
                  'pkg_new_files': sum(p['files_modified_after_1420'] for p in pkgs)},
                 ensure_ascii=False))
