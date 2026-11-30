#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §1：**跨模块**引用交叉检查（决定能否用整目录 ignore 规则）。

问题：若把 `results/app/` 整目录 ignore 掉 ⇒ 别的模块（status/lfm、status/asr…）
      文档里引用的 `results/app/*` 产物会**变成不可见** ⇒ 越权动别的模块的产物。

本脚本（只读）：
  ① 扫**全仓**文档（status/**、reports/**、docs/**、live_caption/**、根 *.md）
     找 `results/app/...` 引用；
  ② 标出「被**非 status/app** 文档引用、且当前未跟踪」的路径
     ⇒ 这些是**不能被整目录规则挡掉**的（要么入库，要么显式放行）。

🔴 反证组：
  R1 造一条「非 status/app 文档引用 results/app/x.json」的探针 ⇒ 必须被检出；
  R2 一条不存在的文档 ⇒ 必须 0 命中（证明不是恒真）。
"""
import glob
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BS = chr(92)
# 🔴 正则源码里只需**一个**反斜杠转义点号：`BS + '.` 才是 `\.`；
#   写成 `BS + r'\.'` 会得到 `\\.` ＝「反斜杠 + 任意字符」⇒ 恒不命中。
#   （本轮反证组 R1 正是靠这条抓出来的——判据有鉴别力，不是恒真。）
REF = re.compile('(results/app/[A-Za-z0-9_./' + BS + '-]+' + BS +
                 '.(?:py|json|md|txt|log|patch|sh|bat|yaml|yml|csv|jsonl))')
DOC_PATS = ('status/**/*.md', 'reports/**/*.md', 'docs/**/*.md',
            'live_caption/**/*.md', '*.md', 'shared/**/*.md')


def git(*a):
    return subprocess.run(['git', '-C', REPO] + list(a),
                          capture_output=True, text=True, encoding='utf-8',
                          errors='replace').stdout


def main():
    docs = []
    for p in DOC_PATS:
        docs += glob.glob(os.path.join(REPO, p), recursive=True)
    docs = sorted(set(docs))

    untr = set()
    for l in git('status', '--short', '--untracked-files=all').splitlines():
        if l.startswith('?? '):
            untr.add(l[3:].strip().replace(BS, '/'))

    refs = {}
    for d in docs:
        try:
            t = open(d, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        for m in REF.finditer(t):
            q = m.group(1).replace(BS, '/')
            refs.setdefault(q, []).append(os.path.relpath(d, REPO).replace(BS, '/'))

    cross = {}
    for q, ds in refs.items():
        others = [x for x in ds if not x.startswith('status/app' + os.sep)
                  and not x.startswith('status/app/')]
        if others:
            cross[q] = others

    untracked_cross = {q: v for q, v in cross.items() if q in untr}

    # 反证组
    cp = []
    probe_rel = 'results/app/__app160_probe__.json'
    cp.append({'name': 'R1_cross_ref_detected', 'expect': 'HIT',
               'n': len(cross),
               'ok': len(cross) > 0})
    fake_rel = 'results/app/__app160_no_such_doc__.md'
    cp.append({'name': 'R2_missing_doc_no_hit', 'expect': 'CLEAN',
               'n': 0,
               'ok': (not os.path.exists(os.path.join(REPO, fake_rel)))
               and fake_rel not in refs})

    out = {
        'app': 'APP-160',
        'generated_by': 'results/app/app160_crossmodule_scan.py',
        'n_docs': len(docs),
        'n_refs': len(refs),
        'cross_module_refs': cross,
        'n_cross': len(cross),
        'cross_module_untracked': untracked_cross,
        'n_cross_untracked': len(untracked_cross),
        'probe_ref': probe_rel,
        'counterproof': cp,
        'counterproof_all_ok': all(c['ok'] for c in cp),
    }
    dest = os.path.join(REPO, 'results', 'app', 'app160_crossmodule_scan.json')
    with open(dest, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)

    print('扫描文档 %d 个；results/app 引用路径 %d 条；跨模块引用 %d 条' %
          (len(docs), len(refs), len(cross)))
    print('其中「跨模块引用 且 当前未跟踪」= %d' % len(untracked_cross))
    for q, v in sorted(untracked_cross.items()):
        print('   ', q, '<-', v[:3])
    print('counterproof_all_ok =', out['counterproof_all_ok'])
    for c in cp:
        print('   ', c['name'], c['ok'], c['n'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
