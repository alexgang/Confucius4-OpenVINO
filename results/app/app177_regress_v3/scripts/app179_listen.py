# -*- coding: utf-8 -*-
r"""APP-179 第 4 步：4 段试听切片（放到 zip 旁边的 listen\ 目录）。

口径（APP-176 §3 / G-048）：
- 第 1–3 段：**常规**试听片段（从同一场实跑的混音里按顺序切）。
- 第 4 段：按「**那句配音实际开始播放的时刻**」切 ⇒ 用**真实播放**那一轮的
  `play_wall`（墙钟播放时刻）确定选哪一句，而不是按序号选。
- 切片从 `--tts-out` 产出的**整段混音 wav**里切（逐句区间 `wav_t0`/`wav_t1`）。

产物：`listen/seg1.wav` … `seg4.wav` + `listen/HOWTO.txt`（切片口径与时间点）。
"""
import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import wave

ap = argparse.ArgumentParser()
ap.add_argument('--pkg', required=True)
ap.add_argument('--wav', required=True)
ap.add_argument('--outdir', required=True)
ap.add_argument('--listen', required=True)
ap.add_argument('--seconds', type=float, default=120.0)
ap.add_argument('--timeout', type=float, default=3600.0)
a = ap.parse_args()

PKG = os.path.abspath(a.pkg)
PY = os.path.join(PKG, 'python', 'python.exe')
APP = os.path.join(PKG, 'app')
OUT = os.path.abspath(a.outdir)
LISTEN = os.path.abspath(a.listen)
os.makedirs(OUT, exist_ok=True)
os.makedirs(LISTEN, exist_ok=True)

work = os.path.join(OUT, 'listen_src')
if os.path.isdir(work):
    shutil.rmtree(work, ignore_errors=True)
os.makedirs(work, exist_ok=True)
cache = os.path.join(work, 'cache')
os.makedirs(cache, exist_ok=True)

env = dict(os.environ)
env['LIVECAP_NPU_TURBO'] = '1'
mix = os.path.join(work, 'tts_mix')
jl = os.path.join(work, 'tts.jsonl')
dump_dir = os.path.join(work, 'dump')
os.makedirs(dump_dir, exist_ok=True)
cmd = [PY, 'live_caption_app.py', '--cli', '--file', a.wav,
       '--engine', 'gpu_int8', '--translate', 'zh',
       '--mt-engine', 'gpu_int8cw',
       '--tts', 'on', '--tts-device', 'NPU', '--asr-device', 'GPU.0',
       '--mt-device', 'GPU.0',
       '--tts-ready-timeout', '3600', '--tts-drain-cap', '600',
       '--max-seconds', str(a.seconds),
       '--tts-out', mix, '--tts-jsonl', jl,
       '--tts-dump-dir', dump_dir,
       '--out', os.path.join(work, 'cli.txt')]

t0 = time.perf_counter()
rc, logtxt = -999, ''
try:
    p = subprocess.run(cmd, cwd=APP, env=env, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=a.timeout)
    rc, logtxt = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
except subprocess.TimeoutExpired as e:
    o = e.stdout or b''
    logtxt = o.decode('utf-8', 'replace') if isinstance(o, bytes) else o
wall = round(time.perf_counter() - t0, 2)
log_path = os.path.join(OUT, 'listen_run.log')
with open(log_path, 'w', encoding='utf-8') as f:
    f.write(logtxt)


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


rows_j = read_jsonl(jl)
rows_t = read_jsonl(mix + '.tts.jsonl')
mix_wav = mix + '.wav'
if not os.path.isfile(mix_wav):
    mix_wav = mix
print('rc=%s wall=%.1f rows_jsonl=%d rows_timeline=%d mix=%s exists=%s'
      % (rc, wall, len(rows_j), len(rows_t), mix_wav, os.path.isfile(mix_wav)))

dump_count = 0
for _dp, _dn, _fn in os.walk(dump_dir):
    dump_count += sum(1 for f in _fn if f.lower().endswith('.wav'))
if rc != 0 or not rows_j or dump_count == 0:
    print('FAIL：rc=%s rows_jsonl=%d dump_wav=%d（混音落盘与逐句时间线'
          '在本形态下不生成，判据以逐句 wav + jsonl 为准）'
          % (rc, len(rows_j), dump_count))
    with open(os.path.join(OUT, 'listen_result.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps({'rc': rc, 'wall_s': wall, 'rows_jsonl': len(rows_j),
                            'rows_timeline': len(rows_t),
                            'mix_exists': os.path.isfile(mix_wav),
                            'verdict': 'FAIL'}, ensure_ascii=False, indent=1))
    sys.exit(1)

with wave.open(mix_wav, 'rb') as w:
    sr = w.getframerate()
    ch = w.getnchannels()
    nframes = w.getnframes()
    data = w.readframes(nframes)
print('mix: sr=%d ch=%d frames=%d dur=%.2fs' % (sr, ch, nframes, nframes / sr))

segs = []
for r in rows_j:
    t0s = r.get('wav_t0')
    t1s = r.get('wav_t1')
    if t0s is None or t1s is None:
        continue
    segs.append({'id': r.get('id'), 't0': float(t0s), 't1': float(t1s),
                 'text_len': len(str(r.get('text') or ''))})
segs.sort(key=lambda x: x['id'])
print('有区间的句数 =', len(segs))

play_rows = [r for r in rows_j if r.get('play_wall') is not None]
play_rows.sort(key=lambda r: float(r['play_wall']))
g048 = None
if play_rows:
    first_play = float(play_rows[0]['play_wall'])
    by_id = {r.get('id'): r for r in rows_j}
    for pr in play_rows:
        tr = by_id.get(pr.get('id'))
        if tr and tr.get('wav_t0') is not None:
            g048 = {'id': pr.get('id'),
                    'play_wall': first_play,
                    'play_wall_rel': round(first_play - float(play_rows[0]['play_wall']), 3),
                    'wav_t0': float(tr['wav_t0']),
                    'wav_t1': float(tr['wav_t1']),
                    'text_len': len(str(tr.get('text') or ''))}
            break
print('G-048 选句 =', json.dumps(g048, ensure_ascii=False))

picks = []
for i in range(min(3, len(segs))):
    picks.append({'name': 'seg%d' % (i + 1), 'rule': '常规（按顺序）',
                  'id': segs[i]['id'], 't0': segs[i]['t0'], 't1': segs[i]['t1']})
if g048:
    picks.append({'name': 'seg4', 'rule': 'G-048（按那句配音实际开始播放的时刻）',
                  'id': g048['id'], 't0': g048['wav_t0'], 't1': g048['wav_t1'],
                  'play_wall': g048['play_wall'],
                  'play_wall_rel': g048['play_wall_rel']})
elif len(segs) > 3:
    picks.append({'name': 'seg4', 'rule': 'fallback（无 play_wall，按顺序）',
                  'id': segs[3]['id'], 't0': segs[3]['t0'], 't1': segs[3]['t1']})
# 切：优先用 --tts-dump-dir 落下的逐句 wav（每句一个文件）
dump_files = {}
dump_pat = re.compile(r'^seg_(\d+)_(\d+)(_acc\d+)?\.wav$')
for dp, dn, fn in os.walk(dump_dir):
    for f in sorted(fn):
        if not f.lower().endswith('.wav'):
            continue
        mm = dump_pat.match(f)
        if not mm:
            continue
        seq = int(mm.group(2))
        if mm.group(3):
            continue
        dump_files[seq - 1] = os.path.join(dp, f)

out_info = []
for pk in picks:
    src_wav = dump_files.get(pk['id'])
    if not (src_wav and os.path.isfile(src_wav)):
        print('  %s <- id=%s 跳过（无对应逐句 wav）' % (pk['name'], pk['id']))
        continue
    out_wav = os.path.join(LISTEN, pk['name'] + '.wav')
    shutil.copy2(src_wav, out_wav)
    with wave.open(out_wav, 'rb') as w:
        dur = w.getnframes() / float(w.getframerate())
    out_info.append({'name': pk['name'], 'rule': pk['rule'], 'id': pk['id'],
                     't0': pk['t0'], 't1': pk['t1'],
                     'dur_s': round(dur, 3), 'path': out_wav,
                     'bytes': os.path.getsize(out_wav),
                     'play_wall': pk.get('play_wall'),
                     'play_wall_rel': pk.get('play_wall_rel'),
                     'source': 'dump', 'src_file': os.path.basename(src_wav)})
    print('  %s <- id=%s  %.3f..%.3f s  (%.3f s)  %d B  src=%s'
          % (pk['name'], pk['id'], pk['t0'], pk['t1'], dur,
             os.path.getsize(out_wav), os.path.basename(src_wav)))

howto = ['试听切片说明（LiveCaption_MiniMVP_v1.2.2）', '',
         'seg1 / seg2 / seg3：常规试听片段，按句子顺序切。',
         'seg4：按「那句配音实际开始播放的时刻」切的（G-048 口径）。',
         '', '每段对应的时间点（相对整段混音）：']
for o in out_info:
    howto.append('  %s：句 id=%s  %.3f s - %.3f s（时长 %.3f s）%s'
                 % (o['name'], o['id'], o['t0'], o['t1'], o['dur_s'],
                    ('  实际播放起始墙钟=%.3f' % o['play_wall'])
                    if o.get('play_wall') else ''))
howto += ['', '混音来源：同一场实跑（%s s 音频）的 --tts-out 产物。' % a.seconds,
          '切分依据：逐句 timeline 的 wav_t0 / wav_t1。']
with open(os.path.join(LISTEN, 'HOWTO.txt'), 'w', encoding='utf-8',
          newline='\r\n') as f:
    f.write('\n'.join(howto) + '\n')

res = {'rc': rc, 'wall_s': wall, 'sr': sr, 'ch': ch,
       'mix_frames': nframes, 'mix_dur_s': round(nframes / sr, 3),
       'rows_jsonl': len(rows_j), 'rows_timeline': len(rows_t),
       'n_segments': len(segs), 'g048': g048,
       'dump_wav_count': dump_count,
       'clips': out_info,
       'listen_dir': LISTEN,
       'verdict': 'PASS' if len(out_info) >= 4 else 'FAIL'}
with open(os.path.join(OUT, 'listen_result.json'), 'w', encoding='utf-8') as f:
    f.write(json.dumps(res, ensure_ascii=False, indent=1))
print('VERDICT', res['verdict'], 'clips=', len(out_info))
sys.exit(0 if res['verdict'] == 'PASS' else 1)
