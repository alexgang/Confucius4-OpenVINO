#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-171：**代码类文件的命中明细**（判断真片段 vs 误报）。

🔴 RULES §0：**不打印会议原句** ⇒ 只打印：命中行号、行长度、命中片段的
   **长度 + 首 4 字符 / 末 4 字符**（指纹，不足以还原原句）。

🔴 **代码文件不能按「整句替换」**（会破坏语法）⇒ 本脚本先给出明细，
   由人/规则决定「最小 span 替换」还是「归为 C 类误报」。
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
PHRASE_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'
SENT_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_sentences.txt'
OUT = os.path.join(REPO, 'results', 'app', 'app171_code_hit_inspect.json')
N = 5
TOKEN_RE = re.compile(r'[a-z0-9]+|[\u4e00-\u9fff]+')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')

#: 需要逐条判定的「代码类」文件（低命中数 ⇒ 多为误报）
CODE_FILES = [
    'live_caption/translator.py',
    'live_caption/live_caption_app.py',
    'live_caption/caption_render.py',
    'live_caption/diag_c111_half.py',
    'live_caption/diag_c111_own.py',
    'c080e_npu_prompt_check.py',
    'c080f_int4_stability.py',
    'verify_segmentation.py',
    'results/app/app023_build_round2.py',
    'results/app/_app425_hist/broken_874924a_app.py',
    'results/app/_app425_hist/fixed_ba76ea5_app.py',
    'results/app/_app425_hist/parent_app.py',
    'results/app/_app425_hist/rc5zip/live_caption_app.py',
    'results/app/sp6_defect_snapshot_20261130/app__translator.py',
    'results/app/app024_seam_guard_design.py',
    'results/app/app024_stitch_accept.py',
    'results/app/app053_caption_render_segcap_candidate.py',
    'results/app/app053_draft_prefix_boundary_probe.py',
    'results/app/app073_C_event_contract_test.py',
]


def tokens(text):
    out = []
    for m in TOKEN_RE.finditer(text.lower()):
        t = m.group(0)
        if CJK_RE.search(t):
            for i in range(0, max(1, len(t) - 11)):
                out.append(t[i:i + 12])
        else:
            out.append(t)
    return out


def main():
    corp = set()
    for p in (PHRASE_FILE, SENT_FILE):
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            s = ln.strip('\r\n')
            if s.strip():
                ts = tokens(s)
                corp |= set(' '.join(ts[i:i + N]) for i in range(len(ts) - N + 1))
    doc = {'suite': 'APP-171: code-file hit detail (fingerprints only)',
           'n': N, 'files': {}}
    for p in CODE_FILES:
        b = subprocess.run(['git', 'show', 'HEAD:' + p], cwd=REPO,
                           capture_output=True).stdout
        if not b:
            print('MISS %s' % p)
            continue
        t = b.decode('utf-8', 'replace')
        hits = []
        for i, line in enumerate(t.split('\n'), 1):
            ts = tokens(line)
            got = []
            for j in range(len(ts) - N + 1):
                g = ' '.join(ts[j:j + N])
                if g in corp:
                    got.append(g)
            if got:
                hits.append({'line': i, 'line_len': len(line),
                             'n_shingles': len(got),
                             'fp': [{'len': len(g), 'head': g[:4], 'tail': g[-4:]}
                                    for g in got[:6]]})
        if hits:
            doc['files'][p] = {'n_bytes': len(b), 'hits': hits}
        print('%-58s hits=%d' % (p, len(hits)))
        for h in hits[:8]:
            print('     line %-5d len=%-5d shingles=%-4d fp=%s'
                  % (h['line'], h['line_len'], h['n_shingles'],
                     [(x['len'], x['head'], x['tail']) for x in h['fp'][:3]]))
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print('out: %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
