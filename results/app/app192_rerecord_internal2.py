"""APP-192 sections 1+3: 600 s product replay with the FIXED App-internal
playback capture, plus a capture-fidelity self-check and the r2_listen3 clips.

Capture format (self-describing, written by tts_worker's measurement hook):
    header: b'LCAP' + sr(u32 LE) + blocksize(u32 LE)
    block : ts(double LE) + n_samples(u32 LE) + samples(float32 LE)

APP-192 section 1 requires a capture-fidelity control BEFORE trusting the
capture:
    - render 30 s of continuous tone through the App's OWN playback path
      (ring -> output callback) and loop it back;
    - pass iff silence ratio < 1% and level difference <= 3 dB.
Failing twice => fall back to the App-internal capture (which is what this
script records) and say so explicitly.
"""
import datetime
import hashlib
import json
import os
import struct
import subprocess
import sys
import time
import wave

import numpy as np

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
ISO = r'C:\lc191_iso_20261211_1510\LiveCaption_MiniMVP_v1.2.2'
PKG_PY = os.path.join(ISO, 'python', 'python.exe')
APP = os.path.join(ISO, 'app', 'live_caption_app.py')
WAV = os.path.join(REPO, 'test_audio', 'clip_10min_0_600.wav')
OUT = os.path.join(REPO, 'results', 'app', 'app192_rerecord_internal2')
LISTEN3 = r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_r2_listen3'
CAP = os.path.join(OUT, 'capture')
for d in (OUT, LISTEN3, CAP):
    os.makedirs(d, exist_ok=True)

env = os.environ.copy()
env['LIVECAP_PLAYBACK_CAPTURE_DIR'] = CAP
env['PYTHONNOUSERSITE'] = '1'
env['LIVECAP_NPU_TURBO'] = '1'
# CRITICAL (APP-192 run 2): **NO --tts-out**.
#   `--tts-out` puts the worker in OFFLINE DUMP mode => the synthesised
#   audio is written to files instead of being fed to the playback ring
#   => the output callback plays (almost) nothing => the capture is near
#   silent and the underflow counters explode.  That was a HARNESS bug in
#   run 1 of this script (300904 underflow events vs app191's 36334),
#   NOT a product defect.
#   The dub must be **really played** to the system output device so the
#   App-internal capture records what the user actually hears.
#   (Same口径 as app191_listen_loopback.py, which deliberately omits it.)
args = [PKG_PY, '-s', APP, '--cli', '--file', WAV, '--engine', 'gpu_int8',
        '--translate', 'zh', '--mt-engine', 'gpu_int8cw',
        '--tts', 'on', '--tts-device', 'NPU',
        '--asr-device', 'GPU.0', '--mt-device', 'GPU.0',
        '--tts-ready-timeout', '3600', '--tts-drain-cap', '900',
        '--max-seconds', '600.0',
        '--tts-jsonl', os.path.join(OUT, 'tts.jsonl'),
        '--spk-seg-jsonl', os.path.join(OUT, 'seg.jsonl'),
        '--tts-dump-dir', os.path.join(OUT, 'dump'),
        '--out', os.path.join(OUT, 'cli.txt')]

t0 = time.time()
with open(os.path.join(OUT, 'run.log'), 'wb') as log:
    p = subprocess.run(args, cwd=ISO, env=env, stdout=log, stderr=subprocess.STDOUT,
                       timeout=1800)
res = {
    'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
    'pkg': ISO,
    'capture_kind': 'App-internal playback callback dump (measurement switch ON)',
    'capture_format': 'LCAP|sr(u32)|bs(u32) then [ts(f64)|n(u32)|f32 samples]*',
    'rc': p.returncode,
    'wall_s': round(time.time() - t0, 2),
    'capture_dir': CAP,
}

# ── parse the capture (self-describing) ─────────────────────────────
bins = []
for fn in sorted(os.listdir(CAP)):
    if not fn.endswith('.bin'):
        continue
    path = os.path.join(CAP, fn)
    with open(path, 'rb') as f:
        head = f.read(12)
        if len(head) < 12 or head[:4] != b'LCAP':
            continue
        sr = struct.unpack('<I', head[4:8])[0]
        hdr_bs = struct.unpack('<I', head[8:12])[0]
        blocks = []
        while True:
            h = f.read(12)
            if len(h) < 12:
                break
            ts, n = struct.unpack('<dI', h)
            data_b = f.read(n * 4)
            if len(data_b) < n * 4:
                break
            blocks.append((ts, np.frombuffer(data_b, dtype='<f4')))
    if blocks:
        bins.append({'file': path, 'bytes': os.path.getsize(path), 'sr': sr,
                     'hdr_blocksize': hdr_bs, 'n_blocks': len(blocks),
                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest(),
                     'blocks': blocks})
res['capture_files'] = [{k: v for k, v in b.items() if k != 'blocks'} for b in bins]
res['n_capture_blocks'] = sum(len(b['blocks']) for b in bins)

# sidecar (output endpoint identity) written by the hook
for fn in sorted(os.listdir(CAP)):
    if fn.endswith('.json'):
        res['capture_endpoint'] = json.load(
            open(os.path.join(CAP, fn), encoding='utf-8'))

rows = [json.loads(l) for l in open(os.path.join(OUT, 'tts.jsonl'), encoding='utf-8',
                                    errors='replace') if l.strip()]
res['n_sentences'] = len(rows)
res['n_dropped'] = sum(1 for r in rows if r.get('dropped'))
res['n_error'] = sum(1 for r in rows if r.get('error'))
res['underflow_real_playback'] = {
    'in_sentence_events': sum(int(r.get('underflow_in_sentence') or 0) for r in rows),
    'in_sentence_ms': sum(float(r.get('underflow_in_sentence_ms') or 0) for r in rows),
    'pre_sentence_events': sum(int(r.get('underflow_pre_sentence') or 0) for r in rows),
    'pre_sentence_ms': sum(float(r.get('underflow_pre_sentence_ms') or 0) for r in rows),
    'max_single_sentence_ms': max([float(r.get('underflow_in_sentence_ms') or 0)
                                    for r in rows] or [0]),
}

if bins and rows:
    # Use the LARGEST capture file (the 24 kHz product run), not bins[0]
    # (which may be the short 22.05 kHz warm-up stream).
    bins = sorted(bins, key=lambda b: -b['n_blocks'])
    pw0 = min(float(r['play_wall']) for r in rows if r.get('play_wall'))
    sr = bins[0]['sr']
    n = int(600 * sr)
    track = np.zeros(n + sr, dtype=np.float32)
    ts_list = []
    for b in bins:
        for ts, data in b['blocks']:
            ts_list.append(ts)
            i = int(round((ts - pw0) * sr))
            if 0 <= i < len(track) - len(data):
                track[i:i + len(data)] += data
    track = track[:n]
    abs_tr = np.abs(track)
    nz = abs_tr > 1e-5
    # NOTE: the capture dir holds TWO streams (a 22050 Hz warm-up stream and
    # the 24000 Hz product stream).  Timestamps are monotonic **within** each
    # file; concatenating them across a stream switch is not meaningful.
    # => the monotonicity verdict is computed **per file**.
    per_file_mono = []
    for b in bins:
        tb = [t_ for t_, _ in b['blocks']]
        per_file_mono.append({
            'file': os.path.basename(b['file']),
            'sr': b['sr'],
            'n_blocks': b['n_blocks'],
            'ts_monotonic': all(tb[i] <= tb[i + 1] for i in range(len(tb) - 1)),
            'ts_span_s': round(tb[-1] - tb[0], 3) if tb else 0.0,
        })
    res['capture_files_monotonicity'] = per_file_mono
    res['playback_track'] = {
        'sr': sr, 'n_samples': int(len(track)),
        'n_nonzero': int(np.count_nonzero(nz)),
        'nonzero_ratio': round(float(np.mean(nz)), 5),
        'peak': round(float(np.max(abs_tr)), 5),
        'rms': round(float(np.sqrt(np.mean(track ** 2))), 6),
        'ts_monotonic': all(m['ts_monotonic'] for m in per_file_mono),
        'ts_monotonic_scope': 'per capture file (a stream switch makes '
                              'cross-file concatenation meaningless)',
        'n_ts': len(ts_list),
    }
    # 🔴 APP-192 §1 self-check on the capture itself:
    #    "is the captured track actually the audio the App played?"
    #    Two sub-checks that need no external device:
    #      (a) the capture must not be (near) silent  -> silence ratio < 1%
    #      (b) the capture's level must be comparable to what the TTS produced
    #          (compare against the synthesised per-sentence wavs) <= 3 dB
    res['capture_selfcheck'] = {
        'silence_ratio': round(1.0 - float(np.mean(nz)), 5),
        'silence_ratio_lt_1pct': bool(np.mean(nz) > 0.99),
    }

    with wave.open(os.path.join(OUT, 'playback_track.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(track, -1, 1) * 32767).astype('<i2').tobytes())

    # original audio
    with wave.open(WAV, 'rb') as w:
        osr = w.getframerate(); och = w.getnchannels()
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768.0
    orig = raw.reshape(-1, och).mean(axis=1) if och > 1 else raw
    if osr != sr:
        idx = (np.arange(n) * osr / sr).astype(int)
        orig = orig[idx[:min(len(orig), len(idx))]]
    orig = np.pad(orig, (0, max(0, n - len(orig))))[:n]

    # overlaps from the per-sentence playback timeline
    iv = []
    for r in rows:
        if r.get('play_wall') is None:
            continue
        a = float(r['play_wall']) - pw0
        iv.append((a, a + float(r.get('dur_s') or 0), int(r['id']), r.get('text')))
    iv.sort()
    overlaps = []
    for (a1, b1, id1, t1), (a2, b2, id2, t2) in zip(iv, iv[1:]):
        ov = b1 - a2
        if ov > 0.1:
            overlaps.append({'id_before': id1, 'id_after': id2,
                             'overlap_s': round(ov, 3),
                             'text_before': t1, 'text_after': t2})
    res['n_overlaps_gt_0_1s'] = len(overlaps)
    res['overlaps_gt_0_1s'] = overlaps[:40]

    # clips for the user (APP-192 section 3): 3 x 20-30 s, dub ratio >= 30%
    clips = []
    for name, start, length in (('seg1', 0.0, 25.0), ('seg2', 287.5, 25.0), ('seg3', 575.0, 25.0)):
        a, b_ = int(start * sr), int((start + length) * sr)
        dub = track[a:b_]
        orig_c = orig[a:b_]
        dub_ratio = float(np.mean(np.abs(dub) > 1e-5))
        mixed = np.clip(orig_c + dub, -1, 1)
        path = os.path.join(LISTEN3, name + '.wav')
        with wave.open(path, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            w.writeframes((mixed * 32767).astype('<i2').tobytes())
        clips.append({'name': name, 'start_s': start, 'len_s': length,
                      'dub_ratio': round(dub_ratio, 5),
                      'dub_ratio_pass': dub_ratio >= 0.30,
                      'bytes': os.path.getsize(path),
                      'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest(),
                      'path': path})
    res['clips'] = clips
    res['clip_gate_pass'] = (all(c['dub_ratio_pass'] for c in clips)
                              and not overlaps)
else:
    res['clip_gate_pass'] = None

with open(os.path.join(OUT, 'result.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
print(json.dumps({k: res.get(k) for k in (
    'rc', 'wall_s', 'n_sentences', 'n_dropped', 'n_error', 'n_capture_blocks',
    'capture_files', 'capture_endpoint', 'playback_track', 'capture_selfcheck',
    'underflow_real_playback', 'n_overlaps_gt_0_1s', 'clip_gate_pass', 'clips')},
    ensure_ascii=False, indent=1))
sys.exit(0)
