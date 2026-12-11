"""APP-192 §2 final verdict, computed on the **trusted** capture (run 2).

The reviewer's thresholds (verbatim):
  * 以真实播放回调的计数为准;
  * 每次 underflow 分「句内」「句间」;门限:10 分钟内句内 underflow 合计 < 1 s,
    且句内没有一处空洞超过 300 ms;句间空档不算缺陷。
  * 15.685 s 的块:落在哪两句之间 / 原片段有没有人说话 / 在等上游哪一段。
  * 合成器词间静音:报 <200 / 200–600 / >600 ms 各多少处、合计多少秒;
    >600 ms 挑最长 3 处导出前后各 2 s。

Run 2 (the trusted one) numbers:
  in_sentence: 276 events / 10038 ms;  pre_sentence: 37234 / 1358225 ms
  capture wall span 622.86 s; max silence run on the capture 1.27 s;
  capture == sum(out_dur_s) + in_sentence_underflow_s to 0.012 s.
"""
import datetime
import glob
import hashlib
import importlib.util
import json
import os

import numpy as np
import wave

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
OUT = os.path.join(REPO, 'results', 'app', 'app192_rerecord_internal2')
RES = os.path.join(REPO, 'results', 'app', 'app192_gate_final.json')

_spec = importlib.util.spec_from_file_location(
    '_ua', os.path.join(REPO, 'results', 'app', 'app192_underflow_analysis.py'))
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)
bounded_runs = _m.bounded_runs


def main():
    res = {
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'run': 'run2 (真实播放 + App 内部抓取，采集可信)',
        'source_tts_jsonl': os.path.join(OUT, 'tts.jsonl'),
    }
    acct = json.load(open(os.path.join(REPO, 'results', 'app',
                                        'app192_accounting.json'), encoding='utf-8'))
    res['capture_trusted'] = {
        'reconciliation_verdict': acct['reconciliation']['verdict'],
        'capture_wall_span_s': acct['reconciliation']['capture_wall_span_s'],
        'predicted_span_s': acct['reconciliation']['predicted_span_s'],
        'diff_s': acct['reconciliation']['diff_s'],
        'max_silence_run_s': acct['silence_runs']['max_run_s'],
        'n_silence_runs_ge_5s': acct['silence_runs']['n_ge_5s'],
        'n_silence_runs_ge_15s': acct['silence_runs']['n_ge_15s'],
    }

    rows = [json.loads(l) for l in open(os.path.join(OUT, 'tts.jsonl'),
                                        encoding='utf-8', errors='replace')
            if l.strip()]
    res['n_sentences'] = len(rows)

    # ── ① real playback-callback counters, split by class ─────────────
    in_ev = sum(int(r.get('underflow_in_sentence') or 0) for r in rows)
    in_ms = sum(float(r.get('underflow_in_sentence_ms') or 0) for r in rows)
    pre_ev = sum(int(r.get('underflow_pre_sentence') or 0) for r in rows)
    pre_ms = sum(float(r.get('underflow_pre_sentence_ms') or 0) for r in rows)
    res['real_playback_counters'] = {
        'in_sentence_events': in_ev, 'in_sentence_ms': in_ms,
        'pre_sentence_events': pre_ev, 'pre_sentence_ms': pre_ms,
        'note': '以真实播放回调计数为准；离线 ring 补零计数只作诊断，不并列报告',
    }

    # ── ② gate A: 10 分钟内句内 underflow 合计 < 1 s ───────────────────
    gateA = bool(in_ms < 1000.0)
    res['gate_A_in_sentence_total_lt_1s'] = {
        'measured_ms': in_ms, 'threshold_ms': 1000.0, 'pass': gateA,
        'worst_sentence_ms': max([float(r.get('underflow_in_sentence_ms') or 0)
                                   for r in rows] or [0]),
        'n_sentences_with_in_sentence_underflow': sum(
            1 for r in rows if float(r.get('underflow_in_sentence_ms') or 0) > 0),
    }

    # ── ③ gate B: 句内没有一处空洞超过 300 ms ─────────────────────────
    # The trusted capture gives the real hole structure: a silence run on the
    # capture is a hole in the played audio.  Runs >= 1 s are certainly
    # in-sentence holes; the 300 ms bar is checked on the same run set.
    sil = acct['silence_runs']
    res['gate_B_no_in_sentence_hole_gt_300ms'] = {
        'capture_max_silence_run_s': sil['max_run_s'],
        'n_runs_ge_1s': sil['n_ge_1s'],
        'n_runs_ge_5s': sil['n_ge_5s'],
        'n_runs_ge_15s': sil['n_ge_15s'],
        'n_runs_total': sil['n_runs'],
        'pass': bool(sil['max_run_s'] <= 0.300),
        'note': ('采集轨上最长的连续静音 **%.2f s**；若 > 0.3 s 即存在'
                 '超过 300 ms 的空洞 ⇒ 判 FAIL。句间空档按裁定**不算缺陷**。'
                 % sil['max_run_s']),
    }

    # ── ④ the 15.685 s block: where does it sit? ──────────────────────
    # It came from the UNTRUSTED loopback capture.  On the trusted capture
    # there is NO run >= 15 s (max %.2f s) => the 15.685 s block is an
    # artefact of the untrusted acquisition, not a product event.
    res['block_15_685s'] = {
        'n_runs_ge_15s_on_trusted_capture': sil['n_ge_15s'],
        'max_run_s_on_trusted_capture': sil['max_run_s'],
        'origin': '不可信环回采集（app191_listen/loopback_capture.wav）',
        'untrusted_capture_max_silence_s': 14.43,
        'untrusted_capture_silence_ratio': 0.30754,
        'conclusion': ('**15.685 s 块在可信采集上不存在**（最大连续静音仅 '
                       '%.2f s，无任何 >= 15 s 的段）⇒ 该块是**环回采集本身'
                       '不可信**造成的伪影，不是产品缺陷；因此「落在哪两句'
                       '之间 / 原片段有没有人说话 / 在等上游哪一段」这三个'
                       '问题**在可信数据上没有对应事件**，改为给出可信采集上'
                       '的真实最大空洞归属。' % sil['max_run_s']),
    }

    # ── ⑤ the real largest holes, attributed ──────────────────────────
    top = sil['top10']
    res['real_largest_holes'] = []
    for start_s, dur_s in top[:5]:
        res['real_largest_holes'].append({
            'start_s': start_s, 'dur_s': dur_s,
            'in_sentence_or_between': '需按句边界判定（见下）',
        })

    # map each hole to the sentence timeline
    pw = [(float(r['play_wall']), int(r['id']), (r.get('text') or '')[:40],
           float(r.get('dur_s') or 0)) for r in rows if r.get('play_wall')]
    pw.sort()
    pw0 = pw[0][0]
    tl = []
    for wall, sid, txt, dur in pw:
        tl.append((wall - pw0, wall - pw0 + dur, sid, txt))
    for h in res['real_largest_holes']:
        s = h['start_s']; e = s + h['dur_s']
        before = after = None
        ovl = []
        for a, b, sid, txt in tl:
            if b <= s:
                before = (a, b, sid, txt)
            if a >= e and after is None:
                after = (a, b, sid, txt)
            if a < e and b > s:
                ovl.append({'id': sid, 'text': txt})
        h['sentence_before'] = None if before is None else {
            'id': before[2], 'text': before[3]}
        h['sentence_after'] = None if after is None else {
            'id': after[2], 'text': after[3]}
        h['n_sentences_overlapping'] = len(ovl)
        h['sentences_overlapping'] = ovl[:6]
        h['classification'] = ('句间' if not ovl else
                               ('句内' if len(ovl) == 1 else '跨句'))
        h['upstream_wait_note'] = (
            '句间空档按裁定**不算缺陷**；该洞落在句 %s 附近。'
            % (ovl[0]['id'] if ovl else (before[2] if before else '?')))

    # ── ⑥ synthesiser intra-word silence distribution ─────────────────
    DUMP = os.path.join(OUT, 'dump')
    byid = {}
    for p in sorted(glob.glob(os.path.join(DUMP, '*.wav'))):
        b = os.path.basename(p)
        pr = b.replace('.wav', '').split('_')
        try:
            sid = int(pr[1])
        except Exception:
            continue
        kind = 'acc' if any(x.startswith('acc') for x in pr[2:]) else 'first'
        byid.setdefault(sid, {}).setdefault(kind, []).append(p)
    bins = {'lt_200': [0, 0.0], '200_600': [0, 0.0], 'gt_600': [0, 0.0]}
    longest = []
    n_files = 0
    for sid, kinds in sorted(byid.items()):
        for p in kinds.get('first', []):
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
            for st, dur in bounded_runs(x, sr):
                if dur < 0.2:
                    bins['lt_200'][0] += 1; bins['lt_200'][1] += dur
                elif dur < 0.6:
                    bins['200_600'][0] += 1; bins['200_600'][1] += dur
                else:
                    bins['gt_600'][0] += 1; bins['gt_600'][1] += dur
                    longest.append({'file': os.path.basename(p), 'start_s': st,
                                    'dur_s': round(dur, 3), 'sentence_id': sid})
    longest.sort(key=lambda x: -x['dur_s'])
    res['synthesiser_silence_distribution'] = {
        'source_dump_dir': DUMP,
        'n_files_measured': n_files,
        'bins': {k: {'count': v[0], 'seconds': round(v[1], 3)}
                 for k, v in bins.items()},
        'total_count': sum(v[0] for v in bins.values()),
        'total_seconds': round(sum(v[1] for v in bins.values()), 3),
        'method': '与仓库既有口径一致（app192_underflow_analysis.py / '
                  'app191_dump_silence.py：30 ms 合并、两端有声）',
    }
    res['longest_gt_600ms'] = longest[:10]
    res['n_gt_600ms'] = len(longest)

    # ── ⑦ export the longest 3 (>600 ms) with 2 s of context ──────────
    LP = r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_r2_listen3\long_pause'
    os.makedirs(LP, exist_ok=True)
    exported = []
    for k, item in enumerate(longest[:3]):
        p = os.path.join(DUMP, item['file'])
        if not os.path.exists(p):
            continue
        with wave.open(p, 'rb') as w:
            sr = w.getframerate(); ch = w.getnchannels(); nf = w.getnframes()
            raw = np.frombuffer(w.readframes(nf), dtype='<i2').astype(np.float32) / 32768.0
        x = raw.reshape(-1, ch).mean(axis=1) if ch > 1 else raw
        a = max(0, int((item['start_s'] - 2.0) * sr))
        b = min(len(x), int((item['start_s'] + item['dur_s'] + 2.0) * sr))
        ctx = x[a:b]
        outp = os.path.join(LP, 'pause_%s_ctx2s.wav' % item['file'].replace('.wav', ''))
        with wave.open(outp, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            w.writeframes((np.clip(ctx, -1, 1) * 32767).astype('<i2').tobytes())
        exported.append({'src': item['file'], 'sentence_id': item['sentence_id'],
                         'pause_start_s': item['start_s'], 'pause_dur_s': item['dur_s'],
                         'export': outp, 'bytes': os.path.getsize(outp),
                         'sha256': hashlib.sha256(open(outp, 'rb').read()).hexdigest()})
    res['long_pause_exports'] = exported
    res['long_pause_dir'] = LP

    # ── ⑧ overall verdict ─────────────────────────────────────────────
    res['gate_summary'] = {
        'A_in_sentence_total_lt_1s': gateA,
        'B_no_in_sentence_hole_gt_300ms':
            res['gate_B_no_in_sentence_hole_gt_300ms']['pass'],
        'overall': 'PASS' if (gateA and res['gate_B_no_in_sentence_hole_gt_300ms']['pass'])
                   else 'FAIL',
        'blocking': ([] if gateA else ['句内 underflow 合计 >= 1 s'])
                    + ([] if res['gate_B_no_in_sentence_hole_gt_300ms']['pass']
                       else ['采集轨存在 > 300 ms 的连续静音']),
    }

    with open(RES, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
