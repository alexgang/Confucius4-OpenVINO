"""APP-192 section 2: underflow verdict under the reviewer's NEW criteria.

Reviewer's criteria (verbatim from APP-192 section 2):
  * 以**真实播放回调的计数**为准（300 次 / 11.519 s）;
    离线的 ring 补零计数（13 957 次）只作诊断，不再并列报告。
  * 每次 underflow 分成「句内」「句间」两类。
    门限：10 分钟内句内 underflow 合计 < 1 s，且句内没有一处空洞超过 300 ms；
    句间的空档不算缺陷。
  * 15.685 s 的块单独说明：落在哪两句之间，原片段那里是不是本来就没人说话，
    是不是在等上游（ASR/MT/TTS 哪一段）。
  * 合成器自身的词间静音（245.842 s / 3310 处）：报静音长度分布
    （<200 ms、200–600 ms、>600 ms 各多少处、合计多少秒）。
    >600 ms 的挑最长的 3 处，导出前后各 2 s 到 r2_listen2\\long_pause\\。

Inputs:
  A. `app191_listen/loopback/tts.jsonl`  — the 165-sentence run with REAL
     playback-callback counters (underflow_in_sentence / underflow_pre_sentence).
  B. `app191_listen/loopback/seg.jsonl`   — segment timeline.
  C. `app191_run600/run600/dump/*.wav`    — per-sentence synthesised wavs
     (for the intra-word silence distribution).
  D. `app191_listen/loopback_capture.wav` — the (untrusted) loopback capture,
     used ONLY to locate where the 15.685 s block sits.

NOTE on scope: the *authoritative* 600 s run for APP-192 is the re-record
(`app192_rerecord_internal2`); this script computes the same criteria on the
app191 run so the numbers exist before the re-record lands, and the STATUS
will cite whichever run is the newer one.
"""
import datetime
import glob
import hashlib
import json
import os
import re

import numpy as np
import wave

import importlib.util

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
_spec = importlib.util.spec_from_file_location(
    '_app192_ua', os.path.join(REPO, 'results', 'app',
                                'app192_underflow_analysis.py'))
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)
bounded_runs = _m.bounded_runs
LISTEN = os.path.join(REPO, 'results', 'app', 'app191_listen', 'loopback')
DUMP = os.path.join(REPO, 'results', 'app', 'app191_run600', 'run600', 'dump')
OUT = os.path.join(REPO, 'results', 'app', 'app192_underflow_verdict2.json')


def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding='utf-8', errors='replace')
            if l.strip()]


def sha256_file(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    res = {
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'source_tts_jsonl': os.path.join(LISTEN, 'tts.jsonl'),
        'source_seg_jsonl': os.path.join(LISTEN, 'seg.jsonl'),
        'source_dump_dir': DUMP,
    }

    rows = load_jsonl(os.path.join(LISTEN, 'tts.jsonl'))
    res['n_sentences'] = len(rows)

    # ── 1) REAL playback-callback underflow counters (authoritative) ──
    in_ev = sum(int(r.get('underflow_in_sentence') or 0) for r in rows)
    in_ms = sum(float(r.get('underflow_in_sentence_ms') or 0) for r in rows)
    pre_ev = sum(int(r.get('underflow_pre_sentence') or 0) for r in rows)
    pre_ms = sum(float(r.get('underflow_pre_sentence_ms') or 0) for r in rows)
    per_sent = []
    for r in rows:
        ms = float(r.get('underflow_in_sentence_ms') or 0)
        if ms > 0:
            per_sent.append({
                'id': int(r['id']),
                'in_sentence_events': int(r.get('underflow_in_sentence') or 0),
                'in_sentence_ms': ms,
                'pre_sentence_events': int(r.get('underflow_pre_sentence') or 0),
                'pre_sentence_ms': float(r.get('underflow_pre_sentence_ms') or 0),
                'dur_s': float(r.get('dur_s') or 0),
                'play_wall': r.get('play_wall'),
                'text': (r.get('text') or '')[:40],
            })
    res['real_playback_counters'] = {
        'in_sentence_events': in_ev,
        'in_sentence_ms': in_ms,
        'pre_sentence_events': pre_ev,
        'pre_sentence_ms': pre_ms,
        'n_sentences_with_in_sentence_underflow': len(per_sent),
        'max_single_sentence_in_ms': max([p['in_sentence_ms'] for p in per_sent] or [0]),
    }

    # ── 2) reviewer's thresholds on the IN-SENTENCE (句内) class ──────
    #    门限 A: 10 分钟内句内 underflow 合计 < 1 s
    #    门限 B: 句内没有一处空洞超过 300 ms
    #    NOTE: `underflow_in_sentence_ms` is the TOTAL silent-fill inside a
    #    sentence, not a single hole. A single hole >300 ms cannot be read
    #    off this field directly, so it is derived from the capture below.
    res['gate_in_sentence_total_lt_1s'] = {
        'measured_ms': in_ms, 'threshold_ms': 1000.0,
        'pass': bool(in_ms < 1000.0),
    }

    # ── 3) the 15.685 s block: where does it sit? ─────────────────────
    # Locate it from the *previous* gap analysis (app192_gap_attrib.json)
    # and from the loopback capture's own gap structure.
    gap_attrib = os.path.join(REPO, 'results', 'app', 'app192_gap_attrib.json')
    big = []
    if os.path.exists(gap_attrib):
        ga = json.load(open(gap_attrib, encoding='utf-8'))
        big = ga.get('top', [])
    res['gap_attrib_source'] = gap_attrib

    # Find the largest single silent run in the loopback capture, and map it
    # back to the sentence timeline.
    cap_wav = os.path.join(REPO, 'results', 'app', 'app191_listen', 'loopback_capture.wav')
    cap_info = {}
    if os.path.exists(cap_wav):
        with wave.open(cap_wav, 'rb') as w:
            sr = w.getframerate(); ch = w.getnchannels(); nf = w.getnframes()
            raw = np.frombuffer(w.readframes(nf), dtype='<i2').astype(np.float32) / 32768.0
        x = raw.reshape(-1, ch).mean(axis=1) if ch > 1 else raw
        # sample at 10 ms for the silence scan
        step = max(1, int(sr * 0.01))
        xs = x[::step]
        thr = 5e-3
        silent = np.abs(xs) <= thr
        # longest run of silence
        best_i = best_len = 0
        cur_i = -1
        for i, s in enumerate(silent):
            if s:
                if cur_i < 0:
                    cur_i = i
                if i - cur_i + 1 > best_len:
                    best_len = i - cur_i + 1
                    best_i = cur_i
            else:
                cur_i = -1
        cap_info = {
            'wav': cap_wav, 'bytes': os.path.getsize(cap_wav),
            'sha256': sha256_file(cap_wav),
            'sr': sr, 'channels': ch, 'duration_s': round(nf / sr, 3),
            'silence_threshold': thr,
            'longest_silence_s': round(best_len * 0.01, 3),
            'longest_silence_start_s': round(best_i * 0.01, 3),
            'n_silent_samples_10ms': int(silent.sum()),
            'silence_ratio': round(float(silent.mean()), 5),
            'peak': round(float(np.max(np.abs(x))), 5),
        }
        res['loopback_capture_info'] = cap_info

    # Map the longest silence window onto the sentence timeline (by play_wall).
    sent_tl = []
    pw = [float(r['play_wall']) for r in rows if r.get('play_wall')]
    if pw and cap_info:
        pw0, pw1 = min(pw), max(pw)
        cap_dur = cap_info['duration_s']
        # the capture starts before the first sentence (offset unknown) => use
        # the relative offset that was measured in app191 (capture_align_base_s)
        base = 0.529
        for r in rows:
            if not r.get('play_wall'):
                continue
            t_in_cap = float(r['play_wall']) - pw0 + base
            sent_tl.append((t_in_cap, t_in_cap + float(r.get('dur_s') or 0),
                            int(r['id']), (r.get('text') or '')[:40]))
        sent_tl.sort()
        s0 = cap_info['longest_silence_start_s']
        s1 = s0 + cap_info['longest_silence_s']
        before = after = None
        for a, b, i, t in sent_tl:
            if b <= s0:
                before = (a, b, i, t)
            if a >= s1 and after is None:
                after = (a, b, i, t)
        res['longest_silence_attribution'] = {
            'window_start_s': s0, 'window_end_s': s1,
            'window_len_s': cap_info['longest_silence_s'],
            'sentence_before': None if before is None else
                {'id': before[2], 'text': before[3], 'start_s': round(before[0], 3)},
            'sentence_after': None if after is None else
                {'id': after[2], 'text': after[3], 'start_s': round(after[0], 3)},
            'n_sentences_overlapping_window': sum(
                1 for a, b, i, t in sent_tl if a < s1 and b > s0),
        }

    # ── 4) synthesiser intra-word silence distribution ────────────────
    bins = {'lt_200': {'count': 0, 'seconds': 0.0},
            '200_600': {'count': 0, 'seconds': 0.0},
            'gt_600': {'count': 0, 'seconds': 0.0}}
    longest = []
    n_files = 0
    for p in sorted(glob.glob(os.path.join(DUMP, '*.wav'))):
        n_files += 1
        try:
            with wave.open(p, 'rb') as w:
                sr = w.getframerate(); ch = w.getnchannels(); nf = w.getnframes()
                raw = np.frombuffer(w.readframes(nf), dtype='<i2').astype(np.float32) / 32768.0
        except Exception:
            continue
        x = raw.reshape(-1, ch).mean(axis=1) if ch > 1 else raw
        if len(x) == 0:
            continue
        # SAME kaikou as the repo's app192_underflow_analysis.py /
        # app191_dump_silence.py: merge zero runs within 30 ms and keep only
        # pauses bounded by voiced audio on both sides (the established
        # repo figure 245.842 s / 3310 was produced with this method).
        runs = bounded_runs(x, sr)
        for st, dur in runs:
            if dur < 0.2:
                bins['lt_200']['count'] += 1
                bins['lt_200']['seconds'] += dur
            elif dur < 0.6:
                bins['200_600']['count'] += 1
                bins['200_600']['seconds'] += dur
            else:
                bins['gt_600']['count'] += 1
                bins['gt_600']['seconds'] += dur
                longest.append({'file': os.path.basename(p), 'start_s': st, 'dur_s': dur})
    longest.sort(key=lambda x: -x['dur_s'])
    for k in bins:
        bins[k]['seconds'] = round(bins[k]['seconds'], 3)
    res['synthesiser_silence_distribution'] = {
        'source_dump_dir': DUMP,
        'n_dump_files': n_files,
        'bins': bins,
        'total_count': sum(b['count'] for b in bins.values()),
        'total_seconds': round(sum(b['seconds'] for b in bins.values()), 3),
    }
    res['longest_gt_600ms'] = longest[:10]
    res['n_gt_600ms'] = len(longest)

    # ── 5) final gate under the new criteria ──────────────────────────
    gateA = res['gate_in_sentence_total_lt_1s']['pass']
    # gate B (no single in-sentence hole > 300 ms) needs the capture; when the
    # capture is not trusted we report it as NOT-ESTABLISHED rather than PASS.
    gateB = None
    if cap_info and cap_info.get('silence_ratio', 1.0) <= 0.01:
        gateB = True
    res['gate_summary'] = {
        'A_in_sentence_total_lt_1s': gateA,
        'B_no_in_sentence_hole_gt_300ms': gateB,
        'B_established': bool(gateB is not None),
        'B_note': ('循环采集本身不可信（静音占比 %.4f）⇒ 300 ms 单洞门限'
                   '无法用该采集判定' % cap_info.get('silence_ratio', -1)
                   ) if gateB is None else '',
        'overall': 'FAIL' if not gateA else ('PASS' if gateB else 'INCOMPLETE'),
    }

    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
