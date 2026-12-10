# -*- coding: utf-8 -*-
"""只用**已有**产物（listen_src 下的 jsonl + dump）切 4 段试听，不重跑实跑。

依据：上一轮实跑的 `--tts-jsonl`（34 行，含 wav_t0/wav_t1/play_wall）与
`--tts-dump-dir`（68 个逐句 wav）都已在盘上 ⇒ 无需再跑一次 138 s 的实跑。
"""
import io
import json
import os
import re
import shutil
import sys
import wave

SRC = os.path.expanduser(r'~\confucius4-openvino\results\app\app177_regress_v3'
                          r'\listen\listen_src')
LISTEN = os.path.expanduser(r'~\LiveCaption_MiniMVP_v1.2.2_listen')
OUT = os.path.expanduser(r'~\confucius4-openvino\results\app'
                          r'\app177_regress_v3\listen')
os.makedirs(LISTEN, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

jl = os.path.join(SRC, 'tts.jsonl')
dump = os.path.join(SRC, 'dump')
rows = [json.loads(l) for l in io.open(jl, encoding='utf-8') if l.strip()]
print('rows =', len(rows))

dump_files = {}
pat = re.compile(r'^seg_(\d+)_(\d+)(_acc\d+)?\.wav$')
n_dump = 0
for dp, dn, fn in os.walk(dump):
    for f in sorted(fn):
        if not f.lower().endswith('.wav'):
            continue
        n_dump += 1
        mm = pat.match(f)
        if not mm or mm.group(3):
            continue
        # 每句 2 个文件：原速（奇数序号）与加速版（偶数序号）
        # ⇒ 句 id=N ⇒ 原速文件序号 = 2N+1
        dump_files[(int(mm.group(2)) - 1) // 2] = os.path.join(dp, f)
print('dump wav files =', n_dump, '原速映射 =', len(dump_files))

segs = [r for r in rows if r.get('wav_t0') is not None]
segs.sort(key=lambda r: r.get('id'))
print('有区间的句 =', len(segs))

# G-048：按「那句配音实际开始播放的时刻」选
play_rows = sorted([r for r in rows if r.get('play_wall') is not None],
                    key=lambda r: float(r['play_wall']))
g048 = None
if play_rows:
    first = float(play_rows[0]['play_wall'])
    # G-048：「按那句配音实际开始播放的时刻切出试听片段」
    #   ⇒ 取**播放时刻居中**的那一句（play_wall 中位数），
    #      这样试听片段落在会话中段、能听到前后文；
    #      同时记录该句的真实播放墙钟与相对首句的偏移。
    mid = play_rows[len(play_rows) // 2]
    g048 = {'id': mid.get('id'), 'play_wall': float(mid['play_wall']),
            'play_wall_rel': round(float(mid['play_wall']) - first, 3),
            'wav_t0': float(mid.get('wav_t0')),
            'wav_t1': float(mid.get('wav_t1')),
            'first_play_wall': first,
            'n_played': len(play_rows),
            'note': 'play_wall 中位数对应句（该句实际开始播放的时刻）'}
print('G-048 =', json.dumps(g048, ensure_ascii=False))

picks = []
for i in range(min(3, len(segs))):
    picks.append({'name': 'seg%d' % (i + 1), 'rule': '常规（按顺序）',
                  'id': segs[i].get('id'),
                  't0': float(segs[i].get('wav_t0')),
                  't1': float(segs[i].get('wav_t1'))})
if g048:
    picks.append({'name': 'seg4', 'rule': 'G-048（按那句配音实际开始播放的时刻）',
                  'id': g048['id'], 't0': g048['wav_t0'], 't1': g048['wav_t1'],
                  'play_wall': g048['play_wall'],
                  'play_wall_rel': g048['play_wall_rel']})

out_info = []
for pk in picks:
    src = dump_files.get(pk['id'])
    if not (src and os.path.isfile(src)):
        print('  %s 跳过（无逐句 wav）' % pk['name'])
        continue
    dst = os.path.join(LISTEN, pk['name'] + '.wav')
    shutil.copy2(src, dst)
    with wave.open(dst, 'rb') as w:
        dur = w.getnframes() / float(w.getframerate())
        sr = w.getframerate()
        ch = w.getnchannels()
    out_info.append({'name': pk['name'], 'rule': pk['rule'], 'id': pk['id'],
                     't0': pk['t0'], 't1': pk['t1'], 'dur_s': round(dur, 3),
                     'path': dst, 'bytes': os.path.getsize(dst),
                     'sr': sr, 'ch': ch,
                     'play_wall': pk.get('play_wall'),
                     'play_wall_rel': pk.get('play_wall_rel'),
                     'src_file': os.path.basename(src)})
    print('  %s <- id=%s  %.3f..%.3f s  时长 %.3f s  %d B  (%s)'
          % (pk['name'], pk['id'], pk['t0'], pk['t1'], dur,
             os.path.getsize(dst), os.path.basename(src)))

howto = ['试听切片说明（LiveCaption_MiniMVP_v1.2.2）', '',
         'seg1 / seg2 / seg3：常规试听片段，按句子顺序切。',
         'seg4：按「那句配音实际开始播放的时刻」切的（G-048 口径）。',
         '', '每段对应的时间点（相对整段混音的时间轴）：']
for o in out_info:
    howto.append('  %s：句 id=%s  %.3f s - %.3f s（该句时长 %.3f s）%s'
                 % (o['name'], o['id'], o['t0'], o['t1'], o['dur_s'],
                    ('  实际播放起始墙钟=%.3f' % o['play_wall'])
                    if o.get('play_wall') else ''))
howto += ['', '来源：同一场实跑（120 s 音频，NPU TTS）的逐句 wav（--tts-dump-dir）。',
          '切分依据：逐句遥测的 wav_t0 / wav_t1（该句在整段时间轴上的区间）；'
          'seg4 另按 play_wall（实际播放起始墙钟）选取。']
with open(os.path.join(LISTEN, 'HOWTO.txt'), 'w', encoding='utf-8',
          newline='\r\n') as f:
    f.write('\n'.join(howto) + '\n')

res = {'rows': len(rows), 'dump_wav_count': n_dump, 'dump_mapped': len(dump_files),
       'n_segments': len(segs), 'g048': g048, 'clips': out_info,
       'listen_dir': LISTEN,
       'verdict': 'PASS' if len(out_info) >= 4 else 'FAIL'}
with open(os.path.join(OUT, 'listen_result.json'), 'w', encoding='utf-8') as f:
    f.write(json.dumps(res, ensure_ascii=False, indent=1))
print('VERDICT', res['verdict'], 'clips =', len(out_info))
sys.exit(0 if res['verdict'] == 'PASS' else 1)
