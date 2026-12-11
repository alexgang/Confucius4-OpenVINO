"""APP-188 section 5: dev-env live_caption_app.py --check smoke after OV upgrade."""
import datetime
import json
import os
import subprocess
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
PY = os.path.join(REPO, '.venv', 'Scripts', 'python.exe')
APP = os.path.join(REPO, 'live_caption', 'live_caption_app.py')
OUT = os.path.join(REPO, 'results', 'app', 'app188_dev_check')
os.makedirs(OUT, exist_ok=True)
rec = {
    'generated_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'python': PY,
    'app': APP,
}
t0 = time.time()
try:
    p = subprocess.run([PY, '-s', APP, '--check'], cwd=os.path.join(REPO, 'live_caption'),
                       capture_output=True, timeout=900)
    rec['rc'] = p.returncode
    rec['out'] = p.stdout.decode('utf-8', errors='replace')
    rec['err'] = p.stderr.decode('utf-8', errors='replace')
except subprocess.TimeoutExpired as e:
    rec['rc'] = None
    rec['timeout'] = 900
    out = e.stdout or b''
    err = e.stderr or b''
    rec['out'] = out.decode('utf-8', errors='replace') if isinstance(out, bytes) else out
    rec['err'] = err.decode('utf-8', errors='replace') if isinstance(err, bytes) else err
rec['wall_s'] = round(time.time() - t0, 2)
log = os.path.join(OUT, 'check.log')
with open(log, 'w', encoding='utf-8', newline='\n') as f:
    f.write('STDOUT\n' + rec['out'] + '\nSTDERR\n' + rec['err'])
rec['log'] = log
rec['log_bytes'] = os.path.getsize(log)
with open(os.path.join(OUT, 'result.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(rec, f, ensure_ascii=False, indent=1)
print(json.dumps({'rc': rec.get('rc'), 'wall_s': rec['wall_s'], 'log_bytes': rec['log_bytes']},
                 ensure_ascii=False))
