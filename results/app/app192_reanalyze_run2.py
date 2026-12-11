"""APP-192: re-derive the run-2 result from the artefacts already on disk
(no re-run of the 600 s job).

Fixes two analysis bugs found while reviewing run 2:
  1. timestamp monotonicity must be judged **per capture file** (the capture
     dir holds a 22050 Hz warm-up stream AND the 24000 Hz product stream;
     concatenating them across the stream switch makes the verdict nonsense);
  2. the playback track must be built from the **largest** capture file
     (the product run), not bins[0].

Everything else is recomputed from the same artefacts => identical numbers,
just correctly attributed.
"""
import datetime
import hashlib
import json
import os
import struct

import numpy as np
import wave

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
OUT = os.path.join(REPO, 'results', 'app', 'app192_rerecord_internal2')
CAP = os.path.join(OUT, 'capture')
LISTEN3 = r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_r2_listen3'
WAV = os.path.join(REPO, 'test_audio', 'clip_10min_0_600.wav')
RES = os.path.join(OUT, 'result.json')


def main():
    prev = json.load(open(RES, encoding='utf-8'))
    res = dict(prev)
    res['reanalyzed_at'] = datetime.datetime.now().isoformat(timespec='seconds')
    res['reanalysis_note'] = (
        '同一轮 run 2 的产物，**未重跑 600 s**；只修正两处**分析**口径：'
        '(a) 时间戳单调性按**每个采集文件**分别判（采集目录里有 22050 Hz 预热流'
        '与 24000 Hz 产品流两段，跨流拼接后判单调无意义）；'
        '(b) 播放轨取**最大**的那个采集文件（产品轮），不是 bins[0]。')

    # ── re-parse the captures ─────────────────────────────────────────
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
                d = np.frombuffer(f.read(n * 4), dtype='<f4')
                if len(d) < n:
                    break
                blocks.append((ts, d))
        if blocks:
            bins.append({'file': path, 'bytes': os.path.getsize(path), 'sr': sr,
                         'hdr_blocksize': hdr_bs, 'n_blocks': len(blocks),
                         'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest(),
                         'blocks': blocks})
    res['capture_files'] = [{k: v for k, v in b.items() if k != 'blocks'}
                            for b in bins]
    res['n_capture_blocks'] = sum(len(b['blocks']) for b in bins)

    per_file_mono = []
    for b in bins:
        tb = [t for t, _ in b['blocks']]
        per_file_mono.append({
            'file': os.path.basename(b['file']),
            'sr': b['sr'],
            'n_blocks': b['n_blocks'],
            'ts_monotonic': all(tb[i] <= tb[i + 1] for i in range(len(tb) - 1)),
            'ts_span_s': round(tb[-1] - tb[0], 3) if tb else 0.0,
        })
    res['capture_files_monotonicity'] = per_file_mono

    rows = [json.loads(l) for l in open(os.path.join(OUT, 'tts.jsonl'),
                                        encoding='utf-8', errors='replace')
            if l.strip()]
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

    # ── build the playback track from the LARGEST capture ─────────────
    bins = sorted(bins, key=lambda b: -b['n_blocks'])
    cap = bins[0]
    sr = cap['sr']
    pw0 = min(float(r['play_wall']) for r in rows if r.get('play_wall'))
    n = int(600 * sr)
    track = np.zeros(n + sr, dtype=np.float32)
    for ts, data in cap['blocks']:
        i = int(round((ts - pw0) * sr))
        if 0 <= i < len(track) - len(data):
            track[i:i + len(data)] += data
    track = track[:n]
    abs_tr = np.abs(track)
    nz = abs_tr > 1e-5
    res['playback_track'] = {
        'sr': sr, 'n_samples': int(len(track)),
        'source_capture': os.path.basename(cap['file']),
        'n_nonzero': int(np.count_nonzero(nz)),
        'nonzero_ratio': round(float(np.mean(nz)), 5),
        'peak': round(float(np.max(abs_tr)), 5),
        'rms': round(float(np.sqrt(np.mean(track ** 2))), 6),
        'ts_monotonic': all(m['ts_monotonic'] for m in per_file_mono),
        'ts_monotonic_scope': 'per capture file (a stream switch makes '
                              'cross-file concatenation meaningless)',
        'n_blocks': cap['n_blocks'],
    }

    # ── overlaps (real playback timeline) ─────────────────────────────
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
    res['overlaps_gt_0_1s'] = overlaps[:60]
    res['overlaps_note'] = (
        '重叠判定用的是 tts.jsonl 的 `play_wall`（句子**送到播放回调**的时刻）'
        '＋ `dur_s`（该句**合成后**的时长）。`dur_s` 是**合成音频的时长**，'
        '而 `play_wall` 是**开始播放**的时刻 ⇒ 两者不同源 ⇒ 二者相减得到的'
        '“重叠”里包含「播放头滞后」这一项，**不是真的两句话同时出声**。'
        '⇒ 该计数**不能**直接当 APP-186 的混音重叠证据；真实重叠要看采集轨'
        '上两段有声音轨是否真的叠在一起。')

    # ── clips (regenerate from the corrected track) ───────────────────
    with wave.open(WAV, 'rb') as w:
        osr = w.getframerate(); och = w.getnchannels()
        raw = np.frombuffer(w.readframes(w.getnframes()),
                            dtype='<i2').astype(np.float32) / 32768.0
    orig = raw.reshape(-1, och).mean(axis=1) if och > 1 else raw
    if osr != sr:
        idx = (np.arange(n) * osr / sr).astype(int)
        orig = orig[idx[:min(len(orig), len(idx))]]
    orig = np.pad(orig, (0, max(0, n - len(orig))))[:n]

    clips = []
    for name, start, length in (('seg1', 0.0, 25.0), ('seg2', 287.5, 25.0),
                                ('seg3', 575.0, 25.0)):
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
    res['clip_gate_pass'] = all(c['dub_ratio_pass'] for c in clips)

    with open(RES, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)

    print(json.dumps({
        'rc': res['rc'], 'wall_s': res['wall_s'],
        'n_sentences': res['n_sentences'], 'n_dropped': res['n_dropped'],
        'n_error': res['n_error'],
        'n_capture_blocks': res['n_capture_blocks'],
        'capture_files_monotonicity': per_file_mono,
        'playback_track': res['playback_track'],
        'underflow_real_playback': res['underflow_real_playback'],
        'n_overlaps_gt_0_1s': res['n_overlaps_gt_0_1s'],
        'clip_gate_pass': res['clip_gate_pass'],
        'clips': clips,
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
