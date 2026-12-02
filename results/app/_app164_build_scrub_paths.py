# -*- coding: utf-8 -*-
"""APP-164 §2 —— 由全历史扫描结果生成**脱敏目标路径清单**。

🔴 输入：`results/app/app164_allblobs_scan.json`（全历史三口径扫描结果）
🔴 输出：`results/app/app164_scrub_paths.json`（要脱敏的路径数组）
        `results/app/app164_scrub_paths_decision.json`（含**排除清单**与理由）

🔴 排除规则（**只排 reviewer 独占的活文件**，历史归档副本不排除）：
   · `status/app/CORRECTIONS_APP.md`（reviewer 独占写入文件，本轮实测 0 命中）
   · `status/asr/CORRECTIONS_ASR.md`、`status/CORRECTIONS.md`（reviewer 独占）
   ⇒ 归档副本（`status/archive/CORRECTIONS_APP_*`）**照常脱敏**
     （它们是历史里的会议原句副本，留着就等于留在 GitHub 上）。

🔴 RULES §0：只写路径与计数，不写原句。
"""
import io
import json
import os

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
SCAN = os.path.join(REPO, 'results', 'app', 'app164_allblobs_scan.json')
OUT = os.path.join(REPO, 'results', 'app', 'app164_scrub_paths.json')
DEC = os.path.join(REPO, 'results', 'app', 'app164_scrub_paths_decision.json')

EXCLUDE = {
    'status/app/CORRECTIONS_APP.md': 'reviewer 独占写入文件（本轮实测 0 命中）',
    'status/asr/CORRECTIONS_ASR.md': 'reviewer 独占（ASR 模块的纠偏通道）',
    'status/CORRECTIONS.md': 'reviewer 独占（总纠偏通道）',
}


def main():
    with io.open(SCAN, encoding='utf-8') as f:
        scan = json.load(f)
    rows = scan['paths']
    scrub, excluded = [], []
    for r in rows:
        p = r['path']
        if p in EXCLUDE:
            excluded.append({'path': p, 'n_hit_total': r['n_hit_total'],
                             'by_criterion': r['by_criterion'],
                             'reason': EXCLUDE[p]})
            continue
        scrub.append(p)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(sorted(scrub), ensure_ascii=False, indent=1))
    dec = {
        'scan_file': SCAN,
        'scan_head': scan['head'],
        'n_hit_paths_in_scan': len(rows),
        'n_scrub_paths': len(scrub),
        'n_excluded': len(excluded),
        'excluded': excluded,
        'scrub_paths': sorted(scrub),
    }
    with io.open(DEC, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(dec, ensure_ascii=False, indent=1))
    print('脱敏目标路径 %d 个；排除 %d 个（%s）'
          % (len(scrub), len(excluded),
             ', '.join(e['path'] for e in excluded) or '无'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
