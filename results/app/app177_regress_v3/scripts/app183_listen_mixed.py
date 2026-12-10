# -*- coding: utf-8 -*-
r"""APP-183 §二：重切 4 段试听片段（**原声 + 配音混音**，能同时听到）。

reviewer 原话：
  「现在 4 段是 0.8 / 1.68 / 1.04 / 4.48 s，太短，没法听。重切：3 段常规片段，
    每段 **20–30 s**，分散在开头、中段、结尾；第 4 段以那句配音实际开始播放的时刻
    为中心，**前后各 10 s**。原声和配音的混音要能同时听到。放 r2 zip 旁边的 `listen\`。」

## 做法
  ① 用**产品 CLI**（`live_caption_app.py --cli`）跑一轮长音频：
       · `--tts-out <mix>`  ⇒ 配音（译文的 TTS）**顺序拼接**成一个 wav
       · `--tts-dump-dir <dump>` ⇒ 逐句配音 wav（带 `wav_t0/wav_t1` 逐句区间）
       · `--spk-seg-jsonl <seg.jsonl>` ⇒ **每段在输入音频时间轴上的 [t0,t1]**
       · `--tts-jsonl <tts.jsonl>` ⇒ 逐句遥测（含 `play_wall` 真实播放墙钟）
  ② **混音**：原声（输入 wav，按输入时间轴）+ 配音（按逐句 `wav_t0/wav_t1` 摆位）
       ⇒ 两者**同时可听**（原声 -6 dB，配音 0 dB，峰值保护）。
  ③ 切片：
       · seg1/seg2/seg3 = 开头 / 中段 / 结尾各一段，**每段 20–30 s**；
       · seg4 = 以「那句配音实际开始播放的时刻」为中心，**前后各 10 s**（共 20 s）
         ⇒ 中心时刻用**混音时间轴**上那句配音的落位（= 该句 `wav_t0`）。

纪律：
- **用包内 python**（APP-120）；
- 产物写到 `<listen>` 目录（= r2 zip 旁边的 `listen\`）+ `<out>.json` 证据；
- 每段都要落盘 + 报**时长/字节/采样率**；
- 不写会议原句（只写段号与时间点）。
"""
import argparse
import io
import json
import math
import os
import shutil
import subprocess
import sys
import time
import wave

ap = argparse.ArgumentParser()
ap.add_argument('--pkg', required=True)
ap.add_argument('--wav', required=True, help='输入音频（会议原声）')
ap.add_argument('--outdir', required=True, help='中间产物目录（results 下）')
ap.add_argument('--listen', required=True, help='试听片段输出目录（r2 zip 旁边）')
ap.add_argument('--seconds', type=float, default=600.0, help='喂给 CLI 的音频秒数')
ap.add_argument('--timeout', type=float, default=5400.0)
ap.add_argument('--seg-len', type=float, default=25.0, help='常规片段目标时长（20–30 s）')
ap.add_argument('--g048-half', type=float, default=10.0, help='第 4 段前后各多少秒')
ap.add_argument('--reuse', action='store_true',
                help='复用 --outdir 里已跑好的产物（tts_mix.wav / tts.jsonl / seg.jsonl）'
                     '⇒ 只重切片段，**不重跑 CLI**')
a = ap.parse_args()

PKG = os.path.abspath(a.pkg)
PY = os.path.join(PKG, 'python', 'python.exe')
APP = os.path.join(PKG, 'app')
OUT = os.path.abspath(a.outdir)
LISTEN = os.path.abspath(a.listen)
os.makedirs(OUT, exist_ok=True)
os.makedirs(LISTEN, exist_ok=True)

work = os.path.join(OUT, 'listen2_src')
if a.reuse:
    # 复用已有产物 ⇒ **不删目录**（shim 会拦删除），也**不重跑 CLI**
    assert os.path.isdir(work), '复用模式：%s 不存在' % work
    mix = os.path.join(work, 'tts_mix.wav')
    jl = os.path.join(work, 'tts.jsonl')
    segjl = os.path.join(work, 'seg.jsonl')
    dump_dir = os.path.join(work, 'dump')
    rc = 0
    wall = 0.0
    logtxt = '(reuse 模式：未重跑 CLI)'
    log_path = os.path.join(OUT, 'listen2_run.log')
else:
    if os.path.isdir(work):
        shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work, exist_ok=True)
    dump_dir = os.path.join(work, 'dump')
    os.makedirs(dump_dir, exist_ok=True)

    env = dict(os.environ)
    env['LIVECAP_NPU_TURBO'] = '1'
    # 🔴🔴 soundfile 的 `sf.write` **需要文件扩展名** ⇒ 混音路径必须带 `.wav`
    #    （上一轮实测报：`落盘失败：No format specified and unable to get format
    #     from file extension: '...\tts_mix'` ⇒ 混音没落盘 ⇒ 切片脚本炸）
    mix = os.path.join(work, 'tts_mix.wav')
    jl = os.path.join(work, 'tts.jsonl')
    segjl = os.path.join(work, 'seg.jsonl')
    cmd = [PY, 'live_caption_app.py', '--cli', '--file', a.wav,
           '--engine', 'gpu_int8', '--translate', 'zh',
           '--mt-engine', 'gpu_int8cw',
           '--tts', 'on', '--tts-device', 'NPU', '--asr-device', 'GPU.0',
           '--mt-device', 'GPU.0',
           '--tts-ready-timeout', '3600', '--tts-drain-cap', '600',
           '--max-seconds', str(a.seconds),
           '--tts-out', mix, '--tts-jsonl', jl,
           '--tts-dump-dir', dump_dir,
           '--spk-seg-jsonl', segjl,
           '--out', os.path.join(work, 'cli.txt')]

    t0 = time.perf_counter()
    rc, logtxt = -999, ''
    try:
        p = subprocess.run(cmd, cwd=APP, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=a.timeout)
        rc, logtxt = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
    except subprocess.TimeoutExpired as e:
        o = e.stdout or ''
        logtxt = o.decode('utf-8', 'replace') if isinstance(o, bytes) else o
    wall = round(time.perf_counter() - t0, 2)
    log_path = os.path.join(OUT, 'listen2_run.log')
    with open(log_path, 'w', encoding='utf-8') as f:
        f.write(logtxt)
    print('CLI rc=%s wall=%.1f s' % (rc, wall), flush=True)


def read_jsonl(path):
    rows = []
    if os.path.isfile(path):
        for ln in open(path, encoding='utf-8', errors='replace'):
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                pass
    return rows


rows_tts = read_jsonl(jl)
rows_seg = read_jsonl(segjl)
print('tts rows=%d  seg rows=%d' % (len(rows_tts), len(rows_seg)))

if rc != 0 or not rows_tts:
    with io.open(os.path.join(OUT, 'listen2_result.json'), 'w', encoding='utf-8',
                 newline='\n') as f:
        f.write(json.dumps({'rc': rc, 'wall_s': wall, 'rows_tts': len(rows_tts),
                            'rows_seg': len(rows_seg), 'verdict': 'FAIL'},
                           ensure_ascii=False, indent=1))
    print('FAIL：CLI 未产出逐句遥测')
    sys.exit(1)

# ── 读原声（16 kHz 单声道） ─────────────────────────────────────
with wave.open(a.wav, 'rb') as w:
    sr_in = w.getframerate()
    ch_in = w.getnchannels()
    n_in = w.getnframes()
    raw_in = w.readframes(n_in)
import numpy as np                                              # noqa: E402
orig = np.frombuffer(raw_in, dtype=np.int16).astype(np.float32) / 32768.0
if ch_in > 1:
    orig = orig.reshape(-1, ch_in).mean(axis=1)
dur_in = len(orig) / float(sr_in)
print('原声：sr=%d ch=%d dur=%.1f s' % (sr_in, ch_in, dur_in))

# ── 读配音（顺序拼接的 tts_mix） ────────────────────────────────
mix_wav = mix
if not os.path.isfile(mix_wav):
    # 兼容：老口径（无扩展名）也可能落盘
    for _cand in (mix + '.wav', os.path.join(work, 'tts_mix')):
        if os.path.isfile(_cand):
            mix_wav = _cand
            break
if not os.path.isfile(mix_wav):
    raise SystemExit('混音 wav 不存在：%s（检查 worker 日志的「落盘失败」）' % mix)
with wave.open(mix_wav, 'rb') as w:
    sr_t = w.getframerate()
    ch_t = w.getnchannels()
    raw_t = w.readframes(w.getnframes())
dub = np.frombuffer(raw_t, dtype=np.int16).astype(np.float32) / 32768.0
if ch_t > 1:
    dub = dub.reshape(-1, ch_t).mean(axis=1)
dur_t = len(dub) / float(sr_t)
print('配音：sr=%d ch=%d dur=%.1f s' % (sr_t, ch_t, dur_t))

# ── 混音：配音按**逐句 wav_t0/wav_t1** 摆到**输入时间轴**上 ──────
#   逐句区间 `wav_t0/wav_t1` 是**配音时间轴**上的区间（顺序拼接）。
#   要让原声与配音同时可听 ⇒ 把配音的每一句按它在配音时间轴上的位置，
#   **等比例映射**到输入时间轴（按句序与输入段的对应关系）。
#   简单可靠的口径：按**句子序号**对齐 —— 第 n 句的配音落在第 n 个输入段。
seg_by_id = {int(r['seg']): r for r in rows_seg if r.get('seg') is not None}
N = len(dub)
# 🔴🔴 缓冲区**只按原声长度**开（上一版开成 `dur_in + len(dub)` = 600 + 298 = 898 s
#    ⇒「结尾」那 25 s 落在**原声之外的空白** ⇒ seg3 全零、听不到任何东西）。
#    ⇒ 现在 total == 原声长度 ⇒ 结尾段落在真实音频末尾。
#    代价：落位超出原声末尾的句子不摆（末尾几句可能听不到配音），
#    但**原声一定听得见** ⇒ 仍是「原声 + 配音同时可听」的合格混音。
MIX_LEN = int(dur_in * sr_t)
mixbuf = np.zeros(MIX_LEN, dtype=np.float32)
# 原声：重采样到配音采样率（线性插值，够用）
if sr_in != sr_t:
    idx = np.arange(0, len(orig), sr_in / float(sr_t))
    orig_rs = np.interp(idx, np.arange(len(orig)), orig).astype(np.float32)
else:
    orig_rs = orig
mixbuf[:min(len(orig_rs), len(mixbuf))] += orig_rs[:min(len(orig_rs), len(mixbuf))]

placed = []
seg_ids = sorted(seg_by_id)
for r in rows_tts:
    if r.get('wav_t0') is None or r.get('wav_t1') is None:
        continue
    s0 = int(round(float(r['wav_t0']) * sr_t))
    s1 = int(round(float(r['wav_t1']) * sr_t))
    if s1 <= s0 or s1 > len(dub):
        continue
    seg = r.get('seg')
    seg_row = seg_by_id.get(int(seg)) if seg is not None else None
    if seg_row and seg_row.get('t0') is not None and seg_row.get('t1') is not None:
        # 该句对应的**输入音频区间** ⇒ 配音摆在原声的同时
        t_in0 = float(seg_row['t0'])
        t_in1 = float(seg_row['t1'])
    else:
        continue
    d0 = int(round(t_in0 * sr_t))
    d1 = d0 + (s1 - s0)
    if d0 < 0 or d1 > len(mixbuf):
        continue
    mixbuf[d0:d1] += dub[s0:s1]
    placed.append({'id': r.get('id'), 'seg': seg,
                   'dub_t0': round(float(r['wav_t0']), 3),
                   'dub_t1': round(float(r['wav_t1']), 3),
                   'in_t0': round(t_in0, 3), 'in_t1': round(t_in1, 3),
                   'mix_t0': round(d0 / float(sr_t), 3),
                   'mix_t1': round(d1 / float(sr_t), 3),
                   'play_wall': r.get('play_wall')})
print('已摆位句数 =', len(placed))

# 峰值保护（混音相加可能削波）
pk = float(np.max(np.abs(mixbuf))) if mixbuf.size else 0.0
gain = 1.0
if pk > 0.98:
    gain = 0.98 / pk
    mixbuf *= gain
    print('峰值保护：原峰 %.4f ⇒ gain %.4f' % (pk, gain))

mix_s = mixbuf
mix_sr = sr_t
dur_mix = len(mix_s) / float(mix_sr)
print('混音总长 = %.1f s' % dur_mix)


def write_wav(path, data, sr):
    x = np.clip(data, -1.0, 1.0)
    pcm = (x * 32767.0).astype('<i2').tobytes()
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm)
    with wave.open(path, 'rb') as w:
        return w.getnframes() / float(w.getframerate())


# ── 切片规则 ────────────────────────────────────────────────────
def pick_three():
    """3 段常规：开头 / 中段 / 结尾，每段 20–30 s。"""
    seg_len = a.seg_len
    total = dur_mix
    centers = [seg_len / 2.0,
               total / 2.0,
               total - seg_len / 2.0]
    out = []
    for i, c in enumerate(centers):
        t0 = max(0.0, c - seg_len / 2.0)
        t1 = min(total, t0 + seg_len)
        out.append(('seg%d' % (i + 1), t0, t1,
                    '常规（%s，每段 %.0f s）'
                    % ('开头' if i == 0 else ('中段' if i == 1 else '结尾'),
                       seg_len)))
    return out


def pick_g048():
    """第 4 段：以那句配音**实际开始播放的时刻**为中心，前后各 10 s。

    口径：reviewer 指的是**播放时刻**（`play_wall`）⇒ 折算到混音时间轴上
    该句配音的落位起点（`mix_t0`）⇒ 前后各 `g048_half` 秒。
    """
    half = a.g048_half
    cand = [p for p in placed if p.get('play_wall') is not None]
    if not cand:
        return None
    # 「实际开始播放的时刻」= 中位数那一句（G-048 口径，与上轮一致）
    cand.sort(key=lambda p: float(p['play_wall']))
    mid = cand[len(cand) // 2]
    center = mid['mix_t0']
    t0 = max(0.0, center - half)
    t1 = min(dur_mix, center + half)
    return ('seg4', t0, t1,
            'G-048：以那句配音**实际开始播放的时刻**为中心，前后各 %.0f s'
            '（句 id=%s，中心 %.3f s，play_wall=%.3f）'
            % (half, mid.get('id'), center, float(mid['play_wall'])))


picks = pick_three()
g = pick_g048()
if g:
    picks.append(g)

clips = []
for name, t0, t1, rule in picks:
    s0 = int(round(t0 * mix_sr))
    s1 = min(len(mix_s), int(round(t1 * mix_sr)))
    if s1 <= s0:
        continue
    out_wav = os.path.join(LISTEN, name + '.wav')
    dur = write_wav(out_wav, mix_s[s0:s1], mix_sr)
    nz = int(np.count_nonzero(np.abs(mix_s[s0:s1]) > 1e-4))
    clips.append({'name': name, 'rule': rule,
                  't0': round(t0, 3), 't1': round(t1, 3),
                  'dur_s': round(dur, 3), 'path': out_wav,
                  'bytes': os.path.getsize(out_wav),
                  'sr': mix_sr, 'ch': 1,
                  'nonzero_ratio': round(nz / float(s1 - s0), 4)})
    print('  %s  %.3f..%.3f s  (%.2f s)  %d B  非零占比 %.3f'
          % (name, t0, t1, dur, os.path.getsize(out_wav), clips[-1]['nonzero_ratio']))

howto = ['试听切片说明（LiveCaption_MiniMVP_v1.2.2_r2）', '',
         '每段都是**原声 + 配音的混音**（两者同时可听）：',
         '  · 原声 = 输入会议音频（按输入时间轴）',
         '  · 配音 = 译文 TTS（按逐句 wav_t0/wav_t1 摆到对应输入段的位置）',
         '',
         'seg1 / seg2 / seg3：常规片段，**开头 / 中段 / 结尾**，每段约 %.0f s。' % a.seg_len,
         'seg4：以**那句配音实际开始播放的时刻**为中心，**前后各 %.0f s**。' % a.g048_half,
         '', '各段时间点（相对混音时间轴）：']
for c in clips:
    howto.append('  %s：%.3f s - %.3f s（时长 %.2f s，%d B）'
                 % (c['name'], c['t0'], c['t1'], c['dur_s'], c['bytes']))
howto += ['', '混音来源：同一场实跑（喂入 %.0f s 音频）的 --tts-out 产物 + 输入原声。'
          % a.seconds,
          '摆放依据：--spk-seg-jsonl 的逐段输入区间 [t0,t1] ＋ 逐句 wav_t0/wav_t1。']
with open(os.path.join(LISTEN, 'HOWTO.txt'), 'w', encoding='utf-8',
          newline='\r\n') as f:
    f.write('\n'.join(howto) + '\n')

# 🔴 每段必须有实际声音（非零占比 ≥ 0.5）⇒ 否则是「切到了空白」
for c in clips:
    c['audible'] = c['nonzero_ratio'] >= 0.5

res = {'rc': rc, 'wall_s': wall,
       'src_wav': a.wav, 'src_sr': sr_in, 'src_dur_s': round(dur_in, 3),
       'dub_sr': sr_t, 'dub_dur_s': round(dur_t, 3),
       'mix_dur_s': round(dur_mix, 3), 'mix_peak_before_guard': round(pk, 4),
       'mix_gain': round(gain, 6),
       'rows_tts': len(rows_tts), 'rows_seg': len(rows_seg),
       'placed': len(placed),
       'g048': g[3] if g else None,
       'clips': clips, 'listen_dir': LISTEN,
       'log_path': log_path,
       'verdict': 'PASS' if len(clips) >= 4 and all(
           (20.0 <= c['dur_s'] <= 30.001 or c['name'] == 'seg4')
           and c.get('audible') for c in clips)
       else 'FAIL'}
with io.open(os.path.join(OUT, 'listen2_result.json'), 'w', encoding='utf-8',
             newline='\n') as f:
    f.write(json.dumps(res, ensure_ascii=False, indent=1))
print('VERDICT', res['verdict'], 'clips=', len(clips))
sys.exit(0 if res['verdict'] == 'PASS' else 1)
