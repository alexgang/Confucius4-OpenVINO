"""APP-192 §3: the authoritative overlap test.

What APP-186 was about
-----------------------
The reviewer's complaint was "有些配音同时重叠出声" = two *dub voices* at the
same time.  The root cause was in the SLICING script: every sentence of a
segment was placed at the segment's start time `seg.t0`, so all the sentences
of one segment sounded simultaneously.

Why the naive counters are wrong
---------------------------------
* `play_wall` (when the sentence reached the output callback) and `dur_s`
  (the length of the *synthesised* audio) are **different clocks**; the dub
  is played at ~1.35x, so `dur_s` overstates the *played* length => the
  span arithmetic invents "overlaps" that never happened.
* There is exactly **one** playback stream, so two sentences can never be
  simultaneously audible in the capture.  The real question is the
  converse: **did sentence B cut sentence A off mid-utterance?**

The authoritative test
----------------------
For each sentence we have its synthesised audio (the dump wav) and we have
the capture (what was really played).  We locate the sentence in the capture
by cross-correlating its first 300 ms against the capture, then measure how
much of the sentence was actually played before the next sentence's onset.

  * `played_s < dur_s`  => the sentence was **cut off** (真重叠/互相打断);
  * `played_s ≈ dur_s`  => it played in full.
"""
import datetime
import glob
import json
import os
import struct

import numpy as np
import wave

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
OUT = os.path.join(REPO, 'results', 'app', 'app192_rerecord_internal2')
CAP = os.path.join(OUT, 'capture')
DUMP = os.path.join(OUT, 'dump')
RES = os.path.join(REPO, 'results', 'app', 'app192_overlap_truth.json')
SR_CAP = 24000


def load_wav_mono(path):
    with wave.open(path, 'rb') as w:
        sr = w.getframerate(); ch = w.getnchannels(); nf = w.getnframes()
        raw = np.frombuffer(w.readframes(nf), dtype='<i2').astype(np.float32) / 32768.0
    x = raw.reshape(-1, ch).mean(axis=1) if ch > 1 else raw
    return sr, x


def main():
    res = {
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'method': ('每句取 dump 目录里它自己的合成音频（前 300 ms）到采集轨上'
                   '做互相关定位；再量它**实际播出去**的长度 vs 合成长度。'
                   '播短了 ⇒ 被下一句打断（真重叠/打断）；播满了 ⇒ 正常。'),
    }

    # ── capture track ─────────────────────────────────────────────────
    files = [os.path.join(CAP, fn) for fn in sorted(os.listdir(CAP))
             if fn.endswith('.bin')]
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

    # ── per-sentence dump wavs ────────────────────────────────────────
    # map sentence id -> dump wav (seg_<id>_<part>.wav / _accNNN.wav)
    dumps = {}
    for p in sorted(glob.glob(os.path.join(DUMP, '*.wav'))):
        b = os.path.basename(p)
        try:
            sid = int(b.split('_')[1])
        except Exception:
            continue
        dumps.setdefault(sid, []).append(p)

    # the sentence's own audio = the concatenation of its dump parts
    results = []
    for r in rows:
        sid = int(r['id'])
        parts = dumps.get(sid, [])
        if not parts:
            continue
        seg = None
        for p in parts:
            s2, x = load_wav_mono(p)
            seg = x if seg is None else np.concatenate((seg, x))
        if seg is None or len(seg) < int(sr * 0.05):
            continue
        dur = len(seg) / sr
        # locate on the capture by normalised cross-correlation of the first
        # 300 ms, searched in a +-3 s window around the play_wall anchor.
        tpl = seg[:int(sr * 0.3)]
        if len(tpl) < 100:
            continue
        a_anchor = int((float(r['play_wall']) - pw0) * sr)
        lo = max(0, a_anchor - int(3 * sr))
        hi = min(n, a_anchor + int(3 * sr))
        seg_rms = float(np.sqrt(np.mean(tpl ** 2))) + 1e-12
        seg_n = tpl / seg_rms
        # sliding NCC (stride 10 ms for speed)
        st = max(1, int(sr * 0.01))
        best_corr, best_pos = -2.0, None
        for i in range(lo, max(lo + 1, hi - len(tpl)), st):
            w = track[i:i + len(tpl)]
            if len(w) < len(tpl):
                break
            w_rms = float(np.sqrt(np.mean(w ** 2))) + 1e-12
            w_n = w / w_rms
            c = float(np.dot(seg_n, w_n)) / len(seg_n)
            if c > best_corr:
                best_corr, best_pos = c, i
        if best_pos is None:
            continue
        # how much of the sentence was actually played before the next onset?
        nxt = None
        results.append({
            'id': sid, 'dur_s': round(dur, 3),
            'ncc': round(best_corr, 4),
            'pos_s': round(best_pos / sr, 3),
            'text': (r.get('text') or '')[:40],
        })
    results.sort(key=lambda x: x['pos_s'])

    # now: for consecutive located sentences, how much of A was cut by B?
    trunc = []
    for a, b in zip(results, results[1:]):
        avail = b['pos_s'] - a['pos_s']      # seconds of A available before B starts
        cut = a['dur_s'] - avail
        if cut > 0.1:
            trunc.append({
                'id_cut': a['id'], 'id_next': b['id'],
                'dur_s': a['dur_s'], 'available_s': round(avail, 3),
                'cut_s': round(cut, 3),
                'ncc': a['ncc'],
                'text_cut': a['text'], 'text_next': b['text'],
            })
    res['n_sentences_located'] = len(results)
    res['n_ncc_below_0_5'] = sum(1 for x in results if x['ncc'] < 0.5)
    res['ncc_p50'] = float(np.median([x['ncc'] for x in results])) if results else None
    res['n_truncated_gt_0_1s'] = len(trunc)
    res['truncated_gt_0_1s'] = trunc[:40]
    res['max_cut_s'] = max([t['cut_s'] for t in trunc], default=0.0)
    res['verdict'] = {
        'n_real_overlaps_gt_0_1s': len(trunc),
        'overlap_gate_pass': bool(len(trunc) == 0),
        'note': ('这是**采集轨上**的真实打断数；先前 `play_wall`+`dur_s` 的 82/83 '
                 '是**时钟不同源**造成的假重叠，已作废。'),
    }

    with open(RES, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in (
        'n_sentences_located', 'ncc_p50', 'n_ncc_below_0_5',
        'n_truncated_gt_0_1s', 'max_cut_s', 'verdict')},
        ensure_ascii=False, indent=1))
    print('--- first truncations ---')
    for t in trunc[:10]:
        print('  %d->%d cut %.3fs (avail %.3f of %.3f) ncc %.3f | %s || %s' % (
            t['id_cut'], t['id_next'], t['cut_s'], t['available_s'],
            t['dur_s'], t['ncc'], t['text_cut'][:16], t['text_next'][:16]))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
