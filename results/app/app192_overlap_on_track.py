"""APP-192 §3: real overlap check **on the capture track**.

The `play_wall`-based overlap count is NOT valid evidence (different clocks:
`play_wall` = when the sentence reached the output callback, `dur_s` = the
synthesised audio's length).  The authoritative overlap test is on the
capture itself: two sentences overlap iff their **audible** spans on the
capture timeline overlap by > 0.1 s.

Method:
  1. build the playback track from the product capture (already done in
     app192_reanalyze_run2.py);
  2. for each sentence, find its audible span on that track by matching the
     sentence's own samples: the TTS wrote each sentence's audio into the
     ring; the callback played it in order.  We locate each sentence by
     scanning the track for the sentence's first voiced sample using the
     per-sentence wav (from the dump dir) as the template;
  3. simpler and exact enough: use the sentence's `play_wall` as the anchor
     for its START, and its `dur_s` as its LENGTH, but anchor the start on
     the capture's own voiced-onset (the first voiced sample within
     +/- 1.5 s of the anchored start).  Then overlaps are computed between
     two sentences' **capture-anchored** spans.

This yields the real "did two sentences sound at the same time" answer.
"""
import datetime
import hashlib
import json
import os
import struct

import numpy as np

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
OUT = os.path.join(REPO, 'results', 'app', 'app192_rerecord_internal2')
CAP = os.path.join(OUT, 'capture')
RES = os.path.join(REPO, 'results', 'app', 'app192_overlap_on_track.json')


def main():
    res = {
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'method': ('每句的出声起点用「采集轨上距 play_wall ±1.5 s 内的第一个有声'
                   '样本」锚定，长度用该句的 dur_s；两段的锚定区间相交 > 0.1 s '
                   '⇒ 判为真重叠。'),
    }

    # ── rebuild the track from the product capture ────────────────────
    files = []
    for fn in sorted(os.listdir(CAP)):
        if fn.endswith('.bin'):
            files.append(os.path.join(CAP, fn))
    best = None
    for p in files:
        f = open(p, 'rb'); head = f.read(12)
        if len(head) < 12 or head[:4] != b'LCAP':
            continue
        sr = struct.unpack('<I', head[4:8])[0]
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
        if blocks and (best is None or len(blocks) > best[1]):
            best = (p, len(blocks), sr, blocks)
    path, nblocks, sr, blocks = best
    res['capture_used'] = {'path': path, 'n_blocks': nblocks, 'sr': sr}

    rows = [json.loads(l) for l in open(os.path.join(OUT, 'tts.jsonl'),
                                        encoding='utf-8', errors='replace')
            if l.strip()]
    pw0 = min(float(r['play_wall']) for r in rows if r.get('play_wall'))
    n = int(600 * sr)
    track = np.zeros(n + sr, dtype=np.float32)
    for ts, d in blocks:
        i = int(round((ts - pw0) * sr))
        if 0 <= i < len(track) - len(d):
            track[i:i + len(d)] += d
    track = track[:n]
    abs_tr = np.abs(track)
    voiced = abs_tr > 5e-3
    res['track'] = {
        'sr': sr, 'n_samples': int(n),
        'nonzero_ratio': round(float(np.mean(abs_tr > 1e-5)), 5),
        'voiced_ratio': round(float(np.mean(voiced)), 5),
        'peak': round(float(np.max(abs_tr)), 5),
    }

    # ── anchor each sentence's audible span on the capture ───────────
    win = int(sr * 0.01)
    spans = []
    for r in rows:
        if not r.get('play_wall'):
            continue
        dur = float(r.get('dur_s') or 0)
        a_anchor = int((float(r['play_wall']) - pw0) * sr)
        lo = max(0, a_anchor - int(1.5 * sr))
        hi = min(n, a_anchor + int(1.5 * sr))
        # first voiced sample in the window
        onset = None
        for i in range(lo, hi):
            if voiced[i]:
                onset = i
                break
        if onset is None:
            onset = a_anchor
        start_s = onset / sr
        end_s = start_s + dur
        spans.append({'id': int(r['id']), 'start_s': round(start_s, 3),
                      'end_s': round(end_s, 3), 'dur_s': round(dur, 3),
                      'text': (r.get('text') or '')[:40]})
    spans.sort(key=lambda x: x['start_s'])
    res['n_spans'] = len(spans)

    overlaps = []
    for a, b in zip(spans, spans[1:]):
        ov = a['end_s'] - b['start_s']
        if ov > 0.1:
            overlaps.append({'id_before': a['id'], 'id_after': b['id'],
                             'overlap_s': round(ov, 3),
                             'text_before': a['text'], 'text_after': b['text']})
    res['n_overlaps_gt_0_1s_on_capture'] = len(overlaps)
    res['overlaps_gt_0_1s_on_capture'] = overlaps[:40]

    # ── the real holes on the capture timeline ────────────────────────
    step = max(1, int(sr * 0.01))
    xs = np.abs(track[::step])
    sil = xs <= 5e-3
    runs = []
    i = 0
    while i < len(sil):
        if sil[i]:
            j = i
            while j < len(sil) and sil[j]:
                j += 1
            runs.append((round(i * 0.01, 2), round((j - i) * 0.01, 3)))
            i = j
        else:
            i += 1
    runs.sort(key=lambda r: -r[1])
    res['n_silence_runs'] = len(runs)
    res['top15_silence_runs'] = runs[:15]
    res['n_runs_ge_1s'] = sum(1 for r in runs if r[1] >= 1.0)
    res['n_runs_ge_5s'] = sum(1 for r in runs if r[1] >= 5.0)
    res['n_runs_ge_15s'] = sum(1 for r in runs if r[1] >= 15.0)
    res['max_silence_run_s'] = runs[0][1] if runs else 0.0

    # ── gap between consecutive sentences ON THE CAPTURE ─────────────
    gaps = []
    for a, b in zip(spans, spans[1:]):
        gaps.append(round(b['start_s'] - a['end_s'], 3))
    res['sentence_gap_stats'] = {
        'n': len(gaps),
        'max_gap_s': max(gaps) if gaps else 0.0,
        'p50_gap_s': float(np.percentile(gaps, 50)) if gaps else 0.0,
        'p90_gap_s': float(np.percentile(gaps, 90)) if gaps else 0.0,
        'n_gaps_ge_5s': sum(1 for g in gaps if g >= 5.0),
        'n_gaps_ge_15s': sum(1 for g in gaps if g >= 15.0),
    }
    res['verdict'] = {
        'n_overlaps_gt_0_1s': len(overlaps),
        'overlap_gate_pass': bool(len(overlaps) == 0),
        'max_sentence_gap_s': res['sentence_gap_stats']['max_gap_s'],
        'any_gap_ge_15s': bool(res['sentence_gap_stats']['n_gaps_ge_15s'] > 0),
    }

    with open(RES, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
