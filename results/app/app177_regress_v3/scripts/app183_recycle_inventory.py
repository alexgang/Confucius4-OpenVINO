# -*- coding: utf-8 -*-
r"""APP-182 §2 / APP-183 §四：**回收站清单取证**（只读，绝不恢复、绝不删除）。

产出（写到 `<out>.json` + `<out>.txt`）：
  ① 当前 `$Recycle.Bin` 每个 SID 子目录的**总字节数**（含 $I 元数据 + $R 实体的实际占用）；
  ② 全部 `$I*` 元数据条目：原路径 / 原大小 / 删除时刻（FILETIME → 本地时间）
     ⇒ **这就是「清空前回收站里有什么」的还原清单**；
  ③ 逐条回答 reviewer 的三问：
     · 本次（本轮 App 模块）清理删了哪些？—— 按**删除时刻 + 路径归属**分组；
     · v1.1 / v1.1.1 / v1.2 / v1.2.1 / v2.0 / v2.1 / v2.2 这些 **zip**
       在不在回收站里？—— 在不在，逐个点名；
     · 「删除 shim」是什么、谁在用？—— 见报告正文（本脚本不推断，只列事实）。

口径（**不猜、不改**）：
  - `$I` 文件是回收站元数据：头 24 B = `version(8) + size(8) + FILETIME(8)`，
    之后是 UTF-16LE 的原路径（长度 = size 字节）；
  - `FILETIME` = 100 ns 自 1601-01-01 ⇒ Unix 秒 = ft/1e7 − 11644473600；
  - **只读**：本脚本不调 `os.remove` / `shutil.rmtree` / 任何清空 API。
"""
import argparse
import datetime
import glob
import io
import json
import os
import struct

ap = argparse.ArgumentParser()
ap.add_argument('--rb', default=r'C:\$Recycle.Bin', help='回收站根目录')
ap.add_argument('--out', required=True, help='结果 json 路径')
a = ap.parse_args()

RB = a.rb
FT_EPOCH = 11644473600


def dir_size(path):
    total = 0
    n = 0
    for dp, _dn, fn in os.walk(path):
        for f in fn:
            try:
                total += os.path.getsize(os.path.join(dp, f))
                n += 1
            except OSError:
                pass
    return total, n


def read_i(fp):
    try:
        b = open(fp, 'rb').read()
    except OSError:
        return None
    if len(b) < 24:
        return None
    ver, size, ft = struct.unpack('<qqq', b[:24])
    path = ''
    if ver == 2 and size > 0:
        n = min(size // 2, (len(b) - 24) // 2)
        try:
            path = b[24:24 + n * 2].decode('utf-16-le', errors='replace')
        except Exception:
            path = ''
    elif size > 0:
        path = b[24:24 + size].decode('utf-8', errors='replace')
    return {'meta': os.path.basename(fp), 'ver': ver, 'size': size,
            'ft': ft, 'path': path.rstrip('\x00')}


sids = []
for d in sorted(glob.glob(os.path.join(RB, '*'))):
    if not os.path.isdir(d):
        continue
    tot, n = dir_size(d)
    entries = []
    for f in sorted(glob.glob(os.path.join(d, '$I*'))):
        e = read_i(f)
        if e:
            entries.append(e)
    # 实体目录：$R<same-id> 与元数据配对
    ents = {}
    for e in entries:
        rid = '$R' + e['meta'][2:]
        rp = os.path.join(d, rid)
        e['r_exists'] = os.path.isdir(rp)
        e['r_bytes'] = dir_size(rp)[0] if e['r_exists'] else 0
        ents[e['meta']] = e
    for e in entries:
        ts = ''
        if e['ft']:
            ts = datetime.datetime.fromtimestamp(
                e['ft'] / 1e7 - FT_EPOCH).strftime('%Y-%m-%d %H:%M:%S')
        e['deleted_at'] = ts
        e['ts_epoch'] = e['ft'] / 1e7 - FT_EPOCH if e['ft'] else None
    entries.sort(key=lambda e: -(e['ts_epoch'] or 0))
    sids.append({'sid': os.path.basename(d), 'dir': d,
                 'total_bytes': tot, 'n_files': n,
                 'n_entries': len(entries), 'entries': entries})

# ── reviewer 点名的 zip：逐个点名（在哪 / 不在） ─────────────────
NAMED = ['Confucius4_LiveCaption_MiniMVP_v1.1.1.zip',
         'Confucius4_LiveCaption_MiniMVP_v1.1.zip',
         'MiniMVP_v1.1.zip',
         'Confucius4_LiveCaption_MiniMVP_v1.2.zip',
         'MiniMVP_v1.2.zip',
         'Confucius4_LiveCaption_MiniMVP_v1.2.1.zip',
         'Confucius4_LiveCaption_v2.0.zip',
         'Confucius4_LiveCaption_v2.1.zip',
         'Confucius4_LiveCaption_v2.2.zip',
         'LiveCaption_MiniMVP_v1.2.2.zip']
all_entries = [e for s in sids for e in s['entries']]
named_hits = {}
for nm in NAMED:
    hits = [e for e in all_entries if nm.lower() in e['path'].lower()]
    named_hits[nm] = [{'path': h['path'], 'size': h['size'],
                       'deleted_at': h['deleted_at'],
                       'r_exists': h['r_exists'], 'r_bytes': h['r_bytes']}
                      for h in hits]

# ── 按天分组（谁在什么时候删了什么） ───────────────────────────
by_day = {}
for e in all_entries:
    d = (e['deleted_at'] or '')[:10] or 'unknown'
    by_day.setdefault(d, []).append(e)

doc = {
    'suite': 'APP-182 §2 / APP-183 §四 recycle-bin forensic inventory (READ-ONLY)',
    'rb_root': RB,
    'total_bytes': sum(s['total_bytes'] for s in sids),
    'n_entries': len(all_entries),
    'sids': sids,
    'named_zips': named_hits,
    'by_day': {k: [{'path': e['path'], 'size': e['size'],
                    'deleted_at': e['deleted_at'], 'r_bytes': e['r_bytes']}
                   for e in sorted(v, key=lambda x: -(x['size'] or 0))]
               for k, v in sorted(by_day.items())},
    'note': ('只读取证：未调用任何删除/清空/恢复 API。'
             '$I = 元数据（version/size/FILETIME + UTF-16LE 原路径），'
             '$R<id> = 实���。'),
}
with io.open(a.out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(doc, ensure_ascii=False, indent=1))

# 文本版（人读）
lines = ['# 回收站清单（只读取证，生成于 %s）'
         % datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
         '', '总占用 = %d B (%.2f GiB)；条目数 = %d'
         % (doc['total_bytes'], doc['total_bytes'] / 1024 ** 3, doc['n_entries']),
         '']
for s in sids:
    if not s['n_entries'] and not s['total_bytes']:
        continue
    lines.append('## SID %s  总 %d B / %d 文件 / %d 条元数据'
                 % (s['sid'], s['total_bytes'], s['n_files'], s['n_entries']))
    for e in s['entries']:
        lines.append('  %-16s %14d B  实体 %14d B  %s  %s'
                     % (e['meta'], e['size'], e['r_bytes'],
                        e['deleted_at'], e['path']))
    lines.append('')
lines.append('## reviewer 点名的 zip（是否在回收站内）')
for nm, hits in named_hits.items():
    if hits:
        lines.append('  命中 %s：%s' % (nm, json.dumps(hits, ensure_ascii=False)))
    else:
        lines.append('  未命中 %s' % nm)
with io.open(a.out.replace('.json', '.txt'), 'w', encoding='utf-8',
             newline='\r\n') as f:
    f.write('\n'.join(lines) + '\n')

print(json.dumps({'total_bytes': doc['total_bytes'],
                  'n_entries': doc['n_entries'],
                  'named_hits': {k: len(v) for k, v in named_hits.items()},
                  'out': a.out}, ensure_ascii=False))
