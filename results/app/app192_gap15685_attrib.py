"""APP-192 section 2: attribute the 15.685 s hole.

Reviewer's ask (verbatim):
  "那个 15.685 s 的块单独说明：落在哪两句之间，对应的原片段那里是不是本来
   就没人说话，是不是在等上游（ASR/MT/TTS 哪一段）。"

Method:
  1. Take the per-sentence REAL playback timeline from the app191 run
     (`play_wall` = the wall clock at which the sentence actually reached the
     output callback, `t_submit` / `t_first_packet` / `t_done` = the upstream
     stages).  This is the authoritative "when did the App speak" timeline.
  2. Compute the **gaps between consecutive spoken sentences** on that
     timeline.  A gap > 15 s is the "hole".
  3. For the hole's window, look at the ORIGINAL audio (test_audio wav) at the
     mapped source time => is the source actually silent there?
  4. Attribute the wait to ASR / MT / TTS by comparing, for the sentence that
     ends the hole, its `t_submit` (submit time) with the previous sentence's
     `t_done` => the wait before the sentence was even submitted is ASR+MT
     (upstream); the wait after submission is TTS.

NOTE: this uses the app191 run (the 165-sentence / 634.77 s run).  The newer
APP-192 re-record supersedes it once it lands; this script is parameterised by
--tts-jsonl so it can be re-run against the re-record.
"""
import argparse
import datetime
import json
import os

import numpy as np
import wave

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'


def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding='utf-8', errors='replace')
            if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tts-jsonl', default=os.path.join(
        REPO, 'results', 'app', 'app191_listen', 'loopback', 'tts.jsonl'))
    ap.add_argument('--wav', default=os.path.join(
        REPO, 'test_audio', 'clip_10min_0_600.wav'))
    ap.add_argument('--out', default=os.path.join(
        REPO, 'results', 'app', 'app192_gap15685_attrib.json'))
    ap.add_argument('--threshold', type=float, default=15.0)
    args = ap.parse_args()

    rows = [r for r in load_jsonl(args.tts_jsonl) if r.get('play_wall')]
    rows.sort(key=lambda r: float(r['play_wall']))
    res = {
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'source_tts_jsonl': args.tts_jsonl,
        'threshold_s': args.threshold,
        'n_sentences': len(rows),
    }

    # ── gaps between consecutive spoken sentences ─────────────────────
    gaps = []
    for prev, cur in zip(rows, rows[1:]):
        p_end = float(prev['play_wall']) + float(prev.get('dur_s') or 0)
        c_start = float(cur['play_wall'])
        gap = c_start - p_end
        gaps.append({
            'gap_s': round(gap, 3),
            'prev_id': int(prev['id']), 'prev_text': (prev.get('text') or '')[:50],
            'prev_end_wall': round(p_end, 4),
            'cur_id': int(cur['id']), 'cur_text': (cur.get('text') or '')[:50],
            'cur_start_wall': round(c_start, 4),
            # upstream attribution
            'wait_before_submit_s': round(
                float(cur.get('t_submit') or 0) - float(prev.get('t_done') or 0), 3),
            'cur_t_submit': cur.get('t_submit'),
            'cur_t_first_packet': cur.get('t_first_packet'),
            'cur_t_done': cur.get('t_done'),
            'cur_label_wait_s': cur.get('label_wait_s'),
            'cur_prebuffer_s': cur.get('prebuffer_s'),
            'cur_synth_rtf': cur.get('synth_rtf'),
            'cur_queue_lag_s': cur.get('queue_lag_s'),
            'cur_play_lag_s': cur.get('play_lag_s'),
        })
    big = [g for g in gaps if g['gap_s'] >= args.threshold]
    res['n_gaps_total'] = len(gaps)
    res['n_gaps_ge_threshold'] = len(big)
    res['big_gaps'] = big[:20]
    res['top10_gaps'] = sorted(gaps, key=lambda g: -g['gap_s'])[:10]

    # ── is the ORIGINAL silent at the hole? ───────────────────────────
    with wave.open(args.wav, 'rb') as w:
        sr = w.getframerate(); ch = w.getnchannels(); nf = w.getnframes()
        raw = np.frombuffer(w.readframes(nf), dtype='<i2').astype(np.float32) / 32768.0
    orig = raw.reshape(-1, ch).mean(axis=1) if ch > 1 else raw
    total_s = len(orig) / sr

    # map wall-clock sentence timeline onto the source timeline:
    # the first sentence's play_wall corresponds to source time 0 (the CLI
    # feeds the wav from t=0).
    pw0 = float(rows[0]['play_wall'])
    for g in big:
        a_src = (g['prev_end_wall'] - pw0)
        b_src = (g['cur_start_wall'] - pw0)
        a_i = max(0, min(len(orig) - 1, int(a_src * sr)))
        b_i = max(0, min(len(orig) - 1, int(b_src * sr)))
        seg = orig[a_i:b_i] if b_i > a_i else np.array([], dtype=np.float32)
        # 2 s context either side
        ctx = 2.0
        la = max(0, int((a_src - ctx) * sr)); lb = min(len(orig), int((a_src + ctx) * sr))
        before = orig[la:lb]
        la2 = max(0, int((b_src - ctx) * sr)); lb2 = min(len(orig), int((b_src + ctx) * sr))
        after = orig[la2:lb2]
        g['source_window_s'] = [round(a_src, 3), round(b_src, 3)]
        g['source_inside_window_s'] = round(len(seg) / sr, 3)
        g['source_rms_in_window'] = round(float(np.sqrt(np.mean(seg ** 2))), 6) if len(seg) else 0.0
        g['source_rms_2s_before'] = round(float(np.sqrt(np.mean(before ** 2))), 6) if len(before) else 0.0
        g['source_rms_2s_after'] = round(float(np.sqrt(np.mean(after ** 2))), 6) if len(after) else 0.0
        # "originally nobody speaking" => the RMS inside the window is at the
        # same order as the quiet floor (compare with the 2 s contexts)
        floor = max(g['source_rms_2s_before'], g['source_rms_2s_after'])
        g['source_was_silent'] = bool(g['source_rms_in_window'] <= max(floor * 2.0, 1e-4))
        g['source_silence_ratio_in_window'] = (
            round(float(np.mean(np.abs(seg) <= 1e-3)), 4) if len(seg) else None)

    # ── verdict ───────────────────────────────────────────────────────
    res['verdict'] = {
        'n_big_gaps': len(big),
        'all_sources_silent': all(g.get('source_was_silent') for g in big) if big else None,
        'dominant_wait_stage': None,
    }
    if big:
        # ASR/MT wait = time between prev sentence's t_done and cur's t_submit.
        # TTS wait = time from cur's t_submit to cur's t_first_packet (plus
        # the playback lag up to play_wall).
        asr_mt = sum(max(0.0, g['wait_before_submit_s']) for g in big)
        tts_wait = 0.0
        for g in big:
            tts_wait += max(0.0, float(g['cur_start_wall']) - float(g['cur_t_submit']))
        res['verdict']['asr_mt_wait_total_s'] = round(asr_mt, 3)
        res['verdict']['tts_to_play_total_s'] = round(tts_wait, 3)
        res['verdict']['dominant_wait_stage'] = (
            'ASR/MT (提交前等待)' if asr_mt >= tts_wait else 'TTS (提交后到出声)')

    with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
