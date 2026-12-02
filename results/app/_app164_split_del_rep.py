# -*- coding: utf-8 -*-
"""APP-164 §2 —— 由**新扫描**结果重建 DEL / REP 两张清单（分类规则可复现）。

🔴 为什么必须重建：
   死会话的 19 DEL / 74 REP 是按**旧词表**（2209 条、含 195 条不合规的
   letters-only 整句）扫出来的；APP-164 §3 已把词表重生成（2396 条、
   **0 条不合规**）⇒ 命中集合变了 ⇒ 清单必须重算，否则会漏掉新命中
   （⇒ 改写后仍有原句 = 假绿）。

## 分类规则（**从 hook 的路径闸派生的**，不是手工挑）
   复用 `app163_commit_guard.path_violation()` ⇒ 与「入库闸」同一口径：
   · 路径闸**判违规**（纯原始输出：results/ 下 .txt/.csv/.html/.patch/.diff/
   .err/.pid/.ogg、`*_out/` 转写输出目录、*.wav、*.jsonl、.tmp* 等）
     ⇒ **DEL**：这类文件**根本不该入库** ⇒ 整份从历史里消失
       （`--invert-paths` ⇒ 满足「被抹掉的路径在全部历史上都不存在」）。
   · 路径闸**放行**（结论/证据 json·md·png、脚本 py·sh·ps1、STATUS/README、
   产品代码 live_caption/…）
     ⇒ **REP**：这些是**交付物证据**，删掉会丢证据 ⇒ 只**就地脱敏**
       （`--file-info-callback` ⇒ 文件保留、内容换成占位符）。

🔴 reviewer 独占的活文件**排除**（reviewer 会继续往里写，历史归档副本照常脱敏）：
   `status/app/CORRECTIONS_APP.md`、`status/asr/CORRECTIONS_ASR.md`、
   `status/CORRECTIONS.md`。

🔴 RULES §0：只报路径 / 条数 / 口径，不抄句子。
"""
import io
import json
import os
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
LIB = os.path.join(REPO, 'results', 'app')
sys.path.insert(0, LIB)
import app163_commit_guard as G   # noqa: E402

SCAN = os.path.join(LIB, 'app164_postscan_clone.json')
OUT_DEL = os.path.join(LIB, 'app164_invert_paths.json')
OUT_REP = os.path.join(LIB, 'app164_scrub_only_paths.json')
OUT_ALL = os.path.join(LIB, 'app164_scrub_paths.json')
OUT_DEC = os.path.join(LIB, 'app164_scrub_paths_decision.json')

EXCLUDE = {
    'status/app/CORRECTIONS_APP.md': 'reviewer 独占写入文件',
    'status/asr/CORRECTIONS_ASR.md': 'reviewer 独占（ASR 模块纠偏通道）',
    'status/CORRECTIONS.md': 'reviewer 独占（总纠偏通道）',
}


def main():
    scan = json.load(io.open(SCAN, encoding='utf-8'))
    rows = scan['paths']
    dele, rep, excluded = [], [], []
    for r in rows:
        p = r['path']
        if p in EXCLUDE:
            excluded.append({'path': p, 'n_hit_total': r['n_hit_total'],
                             'reason': EXCLUDE[p]})
            continue
        why = G.path_violation(p)
        if why:
            dele.append(p)
        else:
            rep.append(p)
    dele.sort()
    rep.sort()
    with io.open(OUT_DEL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(dele, ensure_ascii=False, indent=1))
    with io.open(OUT_REP, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(rep, ensure_ascii=False, indent=1))
    with io.open(OUT_ALL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(sorted(dele + rep), ensure_ascii=False, indent=1))
    dec = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'scan_file': SCAN,
        'scan_head': scan['head'],
        'scan_n_hit_paths': len(rows),
        'scan_n_hit_total': scan['n_hit_total'],
        'n_keys': scan['n_keys'],
        'rule': 'DEL = hook 路径闸判违规（纯原始输出 ⇒ 整份从历史消失）；'
                'REP = 路径闸放行（结论/证据/STATUS/产品代码 ⇒ 就地脱敏）',
        'n_del_invert': len(dele),
        'n_rep_scrub': len(rep),
        'n_total': len(dele) + len(rep),
        'del_paths': dele,
        'rep_paths': rep,
        'excluded': excluded,
    }
    with io.open(OUT_DEC, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(dec, ensure_ascii=False, indent=1))
    print('DEL(invert-paths)=%d  REP(scrub)=%d  合计=%d  排除=%d'
          % (len(dele), len(rep), len(dele) + len(rep), len(excluded)))
    print('DEL:')
    for p in dele:
        print('   ', p)
    print('排除:', [e['path'] for e in excluded])
    # 不变量
    assert set(dele) | set(rep) | set(e['path'] for e in excluded) == \
        set(r['path'] for r in rows), '三类并集 != 扫描命中集合'
    assert not (set(dele) & set(rep)), 'DEL/REP 有交集'
    print('不变量：三类并集 == 扫描命中集合 且 DEL∩REP=∅ ⇒ PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
