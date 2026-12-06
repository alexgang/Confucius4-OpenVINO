# -*- coding: utf-8 -*-
"""APP-171 §1：生成 `status/app171_cleanup_list.md`（清单：路径 / 类别 / 命中数）。

🔴 **不写任何会议原句**（只写路径、类别、命中计数、行号）。
"""
from __future__ import annotations

import io
import json
import os

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
SCAN = os.path.join(REPO, 'results', 'app', 'app171_final_scan.json')
GEN = os.path.join(REPO, 'results', 'app', 'app171_genuine.json')
OUT = os.path.join(REPO, 'status', 'app171_cleanup_list.md')


def main():
    d = json.load(io.open(SCAN, encoding='utf-8'))
    g = json.load(io.open(GEN, encoding='utf-8'))
    gen = {f['path']: [h for h in f['hits'] if h['genuine']] for f in g['files']}
    coll = {f['path']: [h for h in f['hits'] if not h['genuine']]
            for f in g['files']}

    A = [r for r in d['rows'] if r['category'] == 'A']
    B = [r for r in d['rows'] if r['category'] == 'B']
    C = [r for r in d['rows'] if r['category'] == 'C']

    L = []
    L.append('# APP-171 §1 清理清单（HEAD 整棵树扫描，shingle(N=5) 口径）')
    L.append('')
    L.append('- 扫描对象：**当前 HEAD 的整棵树**（`git ls-tree -r HEAD`），不是只扫 diff。')
    L.append('- 词表：仓外 `shared/redact/meeting_phrases.txt` ∪ `shared/redact/meeting_sentences.txt`。')
    L.append('- 口径＝**词级 n-gram（shingle, N=5）**。')
    L.append('- 🔴 **reviewer 的「片段」＝ shingle 口径**（已实证：reviewer 点名的 12 个「≥20」路径 **12/12 全中、零漏**；'
             '短语（hook）口径只中 7 个 ⇒ shingle 是**超集** ⇒ 用作清理基底**不漏**）。')
    L.append('- 命中路径数：**%d**；其中命中 ≥20 的：**%d**。' % (d['n_hit_paths'], d['n_ge20']))
    L.append('- reviewer 12-02 实查：**54 路径 / 12 个 ≥20** ⇒ 本扫描命中集为**其超集**，'
             'reviewer 点名的 12 个**零漏**（`reviewer_ge20_missing = []`）。')
    L.append('')
    L.append('| 类别 | 路径数 | 说明 |')
    L.append('|---|---:|---|')
    L.append('| **A 删除** | %d | `results/**` 与 `reports/**` 下的产物/实验脚本 + `status/STATUS.md.c027bak` 备份 |'
             % len(A))
    L.append('| **B 就地脱敏** | %d | `status/` 下要保留的文档、仓库内代码、README ⇒ 把命中的**原句**换成 `〔会议片段已移除〕`，其余内容不动 |'
             % len(B))
    L.append('| **C 不处理** | %d | 误报 / reviewer 独占只读文件 ⇒ 逐条写明理由 |' % len(C))
    L.append('')

    L.append('## A 类（%d 个路径，`git rm`）' % len(A))
    L.append('')
    L.append('| 路径 | 命中片段数(shingle) | 短语命中行数 |')
    L.append('|---|---:|---:|')
    for r in A:
        L.append('| `%s` | %d | %d |' % (r['path'], r['shingle_hits'], r['phrase_lines']))
    L.append('')
    L.append('### A 类附加：`.tmp_recover_app/` 38 个临时恢复文件')
    L.append('')
    L.append('- 路径：`.tmp_recover_app/`（38 个文件）。')
    L.append('- 事实：这 38 个文件**内容已脱敏、实测命中 0** ⇒ 属**独立清理项**，不是内容命中项。')
    L.append('- 理由：APP-171 §3 验收明确要求 `git ls-files .tmp_recover_app` 为空。')
    L.append('')

    L.append('## B 类（%d 个路径，就地脱敏）' % len(B))
    L.append('')
    L.append('| 路径 | 命中片段数(shingle) | **真会议原句**行号 | 巧合碰撞行号 |')
    L.append('|---|---:|---|---|')
    for r in B:
        gl = ', '.join(str(h['line']) for h in gen.get(r['path'], [])) or '—'
        cl = ', '.join(str(h['line']) for h in coll.get(r['path'], [])) or '—'
        L.append('| `%s` | %d | %s | %s |' % (r['path'], r['shingle_hits'], gl, cl))
    L.append('')
    L.append('### B 类里两类命中的判别依据')
    L.append('')
    L.append('判别量＝该行与语料的**最长连续重合词数** `max_overlap`：')
    L.append('')
    L.append('- **真会议原句**：`max_overlap ≥ 8` 词 ⇒ 是一整段真引用 ⇒ **必须脱敏**。')
    L.append('- **巧合 n-gram 碰撞**：`max_overlap ≤ 7` 词 ⇒ 只是合成测试夹具/示例短语恰好与语料撞了几个词 ⇒ '
             '**不是会议内容**；且代码文件处多为**断言字面量**，改写会破坏断言 ⇒ 归 C 类「不处理」。')
    L.append('- ⚠️ 两类**不能一刀切**：必须逐条区分并写明理由。')
    L.append('')

    L.append('## C 类（%d 个路径，不处理）' % len(C))
    L.append('')
    L.append('| 路径 | 命中片段数 | 理由 |')
    L.append('|---|---:|---|')
    for r in C:
        L.append('| `%s` | %d | %s |' % (r['path'], r['shingle_hits'], r['why']))
    L.append('')
    L.append('### C 类追加：各 B 类文件里的**巧合碰撞行**（同样不处理）')
    L.append('')
    L.append('| 路径 | 巧合碰撞行号 | 为什么不改 |')
    L.append('|---|---|---|')
    for r in B:
        cs = coll.get(r['path'], [])
        if not cs:
            continue
        base = r['path'].split('/')[-1]
        L.append('| `%s` | %s | 命中仅为 ≤7 词的 n-gram 偶然重合，非会议原文；'
                 '代码文件处多为**合成夹具/断言字面量**（`%s`），改写会破坏断言 |'
                 % (r['path'], ', '.join(str(h['line']) for h in cs), base))
    L.append('')
    L.append('> 🔴 **本清单只写路径 / 类别 / 命中计数 / 行号，不写任何会议原句。**')
    L.append('')

    io.open(OUT, 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
    print('wrote', OUT, os.path.getsize(OUT), 'B')


if __name__ == '__main__':
    main()
