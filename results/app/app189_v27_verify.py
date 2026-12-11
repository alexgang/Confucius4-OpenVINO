"""APP-189 v2.7 upgrade verification (read-only to package, writes results only)."""
import datetime
import json
import os
import subprocess
import time

PKG = r'C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7'
PY = os.path.join(PKG, 'python', 'python.exe')
APP = os.path.join(PKG, 'app', 'live_caption_app.py')
WAV = r'C:\Users\Trekker-PTL\confucius4-openvino\test_audio\tts_replay_30s.wav'
OUT = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app189_v27_verify'
os.makedirs(OUT, exist_ok=True)

result = {
    'generated_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'pkg': PKG,
    'python': PY,
    'wav': WAV,
    'steps': [],
}


def run_step(name, args, timeout):
    t0 = time.time()
    rec = {'name': name, 'args': args, 'start': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    try:
        p = subprocess.run([PY, '-s', APP] + args, cwd=PKG, capture_output=True,
                           timeout=timeout)
        rec['rc'] = p.returncode
        rec['out'] = p.stdout.decode('utf-8', errors='replace')
        rec['err'] = p.stderr.decode('utf-8', errors='replace')
    except subprocess.TimeoutExpired as e:
        rec['rc'] = None
        rec['timeout'] = timeout
        out = e.stdout or b''
        err = e.stderr or b''
        rec['out'] = out.decode('utf-8', errors='replace') if isinstance(out, bytes) else out
        rec['err'] = err.decode('utf-8', errors='replace') if isinstance(err, bytes) else err
    rec['wall_s'] = round(time.time() - t0, 2)
    log = os.path.join(OUT, name + '.log')
    with open(log, 'w', encoding='utf-8', newline='\n') as f:
        f.write('STDOUT\n' + rec['out'] + '\nSTDERR\n' + rec['err'])
    rec['log'] = log
    rec['log_bytes'] = os.path.getsize(log)
    result['steps'].append(rec)
    with open(os.path.join(OUT, 'progress.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    return rec


run_step('check', ['--check'], 600)
for dev in ('CUDA', 'NPU'):
    tag = 'tts_' + dev.lower()
    tts_out = os.path.join(OUT, tag + '_mix')
    tts_jsonl = os.path.join(OUT, tag + '.jsonl')
    cli_out = os.path.join(OUT, tag + '_cli.txt')
    args = ['--cli', '--file', WAV, '--engine', 'gpu_int8',
            '--translate', 'zh', '--mt-engine', 'gpu_int8cw',
            '--tts', 'on', '--tts-device', dev,
            '--asr-device', 'GPU.0', '--mt-device', 'GPU.0',
            '--tts-ready-timeout', '900', '--tts-drain-cap', '60',
            '--max-seconds', '12.0',
            '--tts-out', tts_out, '--tts-jsonl', tts_jsonl, '--out', cli_out]
    rec = run_step(tag, args, 1200)
    rec['tts_jsonl'] = tts_jsonl
    rec['tts_jsonl_exists'] = os.path.exists(tts_jsonl)
    rec['n_sentences'] = 0
    if os.path.exists(tts_jsonl):
        with open(tts_jsonl, encoding='utf-8', errors='replace') as f:
            rec['n_sentences'] = sum(1 for line in f if line.strip())
        rec['tts_jsonl_bytes'] = os.path.getsize(tts_jsonl)
    rec['tts_out_wav'] = tts_out + '.wav'
    rec['tts_out_wav_exists'] = os.path.exists(tts_out + '.wav')
    if rec['tts_out_wav_exists']:
        rec['tts_out_wav_bytes'] = os.path.getsize(tts_out + '.wav')

result['finished'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
with open(os.path.join(OUT, 'result.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
print(json.dumps({'steps': [(s['name'], s.get('rc'), s['wall_s']) for s in result['steps']],
                  'finished': result['finished']}, ensure_ascii=False))
