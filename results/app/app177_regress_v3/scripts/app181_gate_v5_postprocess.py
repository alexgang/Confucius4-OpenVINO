# -*- coding: utf-8 -*-
r"""APP-181 v5 门禁的**结果后处理**：把 `empty_cache_gate_v5.json` 里两个解析不到的字段补齐。

## 为什么需要后处理（不是重跑）
  v5 第一次跑出来 8/8 PASS，但两个字段解析失败：
    ① `ready_rel_s` = None —— 就绪行前 200 B 里**没有** `[ NNN.Ns]` 形式的 elapsed 标记
       （产品 CLI 的就绪行不带这种标记）⇒ 只能从**产品自己打的那行**取：
         `[TTS] 语音模型就绪（相对启动 +14.8 s）（APP-170 §3）`
    ② `cache_blobs` = 0 —— 我数的是 `--tts-cache-dir` 传进去的**空转目录**
       （产品 CLI **不传** `--tts-cache-dir` ⇒ 真实缓存恒在
        `LOCALAPPDATA\Confucius4LiveCaption\tts_npu_cache`）。

  ⇒ **同一批日志与同一批产物**重新解析（不重跑、不重编译）⇒ 数字与首跑逐字同源。

纪律：**只读**原始日志与 jsonl，**只写**一个新的后处理 json；
      原 `empty_cache_gate_v5.json` **不动**（保留首跑原样）。
"""
import argparse
import io
import json
import os
import re
import sys

ap = argparse.ArgumentParser()
ap.add_argument('--gate', required=True, help='首跑的 empty_cache_gate_v5.json')
ap.add_argument('--out', required=True, help='后处理结果 json')
a = ap.parse_args()

doc = json.load(open(a.gate, encoding='utf-8'))


def cache_blobs(d):
    n = 0
    try:
        for f in os.listdir(d):
            lf = f.lower()
            if lf.endswith('.blob') or lf.endswith('.cl_cache'):
                n += 1
    except Exception:
        pass
    return n


def patch(arm):
    lp = arm.get('log_path')
    if not lp or not os.path.isfile(lp):
        return {'ready_rel_s': None, 'cache_blobs': None,
                'note': 'log 不存在：%s' % lp}
    t = open(lp, encoding='utf-8', errors='replace').read()
    # ① 就绪时刻：产品自己打的那行（相对启动 +N.N s）
    rel = None
    m = re.search(r'语音模型就绪（相对启动\s*\+\s*([\d.]+)\s*s）', t)
    if m:
        rel = float(m.group(1))
    # ② 就绪行（确认真的就绪）
    ready_hit = None
    for _m in re.finditer(r'\[TTS\]\s*就绪：', t):
        seg = t[max(0, _m.start() - 60):_m.start()]
        if '等待' in seg:
            continue
        ready_hit = t[_m.start():_m.start() + 40].split('\n')[0]
        break
    # ③ 真实缓存目录的 blob 计数
    la = arm.get('localappdata')
    real_dir = (os.path.join(la, 'Confucius4LiveCaption', 'tts_npu_cache')
                if la else None)
    blobs = cache_blobs(real_dir) if real_dir else None
    return {
        'ready_rel_s': rel,
        'ready_line': ready_hit,
        'cache_blobs': blobs,
        'real_cache_dir': real_dir,
        'cache_hit_log': arm.get('cache_hit_log'),
        'need_compile_log': arm.get('need_compile_log'),
    }


out = {'suite': 'APP-181 empty-cache gate v5 post-process (same run, re-parsed)',
       'source': a.gate, 'arms': {}}
for tag in ('cold', 'warm'):
    arm = doc.get(tag) or {}
    out['arms'][tag] = patch(arm)

# ── 判据复核（用补齐后的字段重新判一次） ────────────────────────
gates = []
for tag in ('cold', 'warm'):
    arm = doc[tag]
    p = out['arms'][tag]
    gates.append({'name': '%s_ready' % tag,
                  'pass': bool(arm.get('ready') and p['ready_line']),
                  'detail': {'ready_line': p['ready_line'],
                             'ready_rel_s': p['ready_rel_s'],
                             'load_s': arm.get('load_s')}})
    gates.append({'name': '%s_voiced' % tag,
                  'pass': (arm.get('n_played') or 0) >= 1,
                  'detail': {'n_played': arm.get('n_played'),
                             'rows': arm.get('rows'), 'rc': arm.get('rc')}})
    gates.append({'name': '%s_exit_rc0' % tag,
                  'pass': arm.get('rc') == 0, 'detail': {'rc': arm.get('rc')}})
gates.append({'name': 'warm_cache_hit',
              'pass': bool(out['arms']['warm']['cache_hit_log']
                           and not out['arms']['warm']['need_compile_log']),
              'detail': {'cache_hit_log': out['arms']['warm']['cache_hit_log'],
                         'need_compile_log':
                             out['arms']['warm']['need_compile_log'],
                         'cache_blobs': out['arms']['warm']['cache_blobs'],
                         'real_cache_dir': out['arms']['warm']['real_cache_dir']}})
c, w = doc['cold'].get('load_s'), doc['warm'].get('load_s')
gates.append({'name': 'warm_not_slower',
              'pass': bool(c is not None and w is not None and w <= c + 5.0),
              'detail': {'cold_load_s': c, 'warm_load_s': w}})

out['results'] = gates
out['pass'] = sum(1 for g in gates if g['pass'])
out['total'] = len(gates)
out['cold'] = doc['cold']
out['warm'] = doc['warm']
out['note'] = ('与首跑**同一批日志/产物**重新解析（未重跑、未重编译）；'
               '修正两处解析口径：① 就绪时刻取产品自打的那行'
               '「语音模型就绪（相对启动 +N s）」；② blob 计数查**产品真实缓存目录**'
               '`LOCALAPPDATA\\Confucius4LiveCaption\\tts_npu_cache`'
               '（产品 CLI 不传 --tts-cache-dir ⇒ 那个参数是空转的）。')

with io.open(a.out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(out, ensure_ascii=False, indent=2))
for g in gates:
    print('%-22s %s  %s' % (g['name'], 'PASS' if g['pass'] else 'FAIL',
                             json.dumps(g['detail'], ensure_ascii=False)[:200]))
print(json.dumps({'pass': out['pass'], 'total': out['total'], 'out': a.out},
                 ensure_ascii=False))
sys.exit(0 if out['pass'] == out['total'] else 1)
