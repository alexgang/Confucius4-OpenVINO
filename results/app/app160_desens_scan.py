#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §1：**拟入库文件**的 §249 脱敏残留扫描（入库前闸门）。

背景：APP-160 §1 要求把 App 自己的产物入库（§222：被 status/app 引用的产物必须已入库）。
  其中 `results/app/app155_desens_ground_truth.json` = **580 句会议原句**（§249 脱敏的真值），
  以及 `results/app/_dead_session_think_dump.txt` = 会话转储 ⇒ **绝不入库**。

本脚本（只读，不改任何文件）：
  ① 取真值句集（`baseline_sents`，与 `results/app/app250_verify_indep3.py` 同款 `norm`）；
  ② 对**拟入库清单**逐行扫描（归一化后子串匹配，标点/空白/大小写不敏感）；
  ③ 输出命中清单（只写 len + sha8，**不写会议原句**，符合 §249「证据文件里也不写会议原句」）。

🔴 反证组：
  R1 真值文件自身 ⇒ 必须命中大量句子（证明扫描器有鉴别力，不是恒不命中）；
  R2 一个**纯 ASCII 无中文**的探针文件 ⇒ 必须 0 命中；
  R3 把真值里的一句（本地构造）放进探针 ⇒ 必须命中（证明按行归一化匹配有效）。
"""
import hashlib
import io
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'results', 'app'))

import importlib.util
_spec = importlib.util.spec_from_file_location(
    'indep3', os.path.join(REPO, 'results', 'app', 'app250_verify_indep3.py'))
# 只借用纯函数；indep3 的 main() 由 __name__ 守卫，不会自动跑
_indep3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_indep3)

GT = os.path.join(REPO, 'results', 'app', 'app155_desens_ground_truth.json')
# 🔴 绝不入库（敏感）：含会议原句 / 会话转储
FORBIDDEN = [
    'results/app/app155_desens_ground_truth.json',
    'results/app/_dead_session_think_dump.txt',
]


def sha8(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()[:8]


def scan_text(text, sents):
    hits = []
    for ln, line in enumerate(text.splitlines(), 1):
        nl, _ = _indep3.norm_with_map(line)
        if not nl:
            continue
        for s in sents:
            if s in nl:
                hits.append({'line': ln, 'len': len(s), 'sha8': sha8(s)})
                break
    return hits


def main():
    gt = json.load(open(GT, encoding='utf-8'))
    sents = _indep3.baseline_sents(gt)
    print('真值句集大小 =', len(sents))

    # ── 候选入库清单：§222 缺口（引用+在盘+未跟踪）减去已被 .gitignore 命中的 ──
    scan_json = json.load(open(os.path.join(REPO, 'results', 'app',
                                            'app160_cited_scan.json'), encoding='utf-8'))
    gaps = scan_json['gaps']
    import subprocess
    cands = []
    for p in gaps:
        r = subprocess.run(['git', 'check-ignore', '-v', '--no-index', p],
                           cwd=REPO, capture_output=True, text=True)
        if r.stdout.strip():
            continue                      # 已被既有 .gitignore 命中 ⇒ 保持不可见
        if p in FORBIDDEN:
            continue
        cands.append(p)
    print('候选入库清单 =', len(cands), '（已排除 %d 个敏感件）' % len(FORBIDDEN))

    result = {}
    n_clean = 0
    for p in cands:
        full = os.path.join(REPO, p.replace('/', os.sep))
        raw = open(full, 'rb').read()
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            result[p] = {'status': 'SKIP_BINARY', 'bytes': len(raw)}
            continue
        hits = scan_text(text, sents)
        if hits:
            result[p] = {'status': 'HIT', 'bytes': len(raw), 'hits': hits}
        else:
            result[p] = {'status': 'CLEAN', 'bytes': len(raw)}
            n_clean += 1

    # ── 反证组 ──
    cp = []
    gt_hits = scan_text(open(GT, encoding='utf-8').read(), sents)
    cp.append({'name': 'R1_gt_self_hits', 'expect': 'HIT',
               'n': len(gt_hits), 'ok': len(gt_hits) > 0})
    probe_ascii = 'The quick brown fox jumps over the lazy dog. 1234567890.\n'
    cp.append({'name': 'R2_ascii_probe_clean', 'expect': 'CLEAN',
               'n': len(scan_text(probe_ascii, sents)), 'ok': len(scan_text(probe_ascii, sents)) == 0})
    sample = sorted(sents, key=len, reverse=True)[0]
    probe_cn = '\u8fd9\u662f\u4e00\u53e5\u6d4b\u8bd5\u3002\n' + sample + '\n'
    cp.append({'name': 'R3_planted_sentence_hit', 'expect': 'HIT',
               'n': len(scan_text(probe_cn, sents)), 'ok': len(scan_text(probe_cn, sents)) > 0})

    out = {
        'app': 'APP-160',
        'generated_by': 'results/app/app160_desens_scan.py',
        'ground_truth_sha256': hashlib.sha256(open(GT, 'rb').read()).hexdigest(),
        'n_sentences': len(sents),
        'forbidden_never_commit': FORBIDDEN,
        'n_candidates': len(cands),
        'n_clean': n_clean,
        'n_hit': sum(1 for v in result.values() if v.get('status') == 'HIT'),
        'per_file': result,
        'counterproof': cp,
        'counterproof_all_ok': all(c['ok'] for c in cp),
    }
    dest = os.path.join(REPO, 'results', 'app', 'app160_desens_scan.json')
    with open(dest, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    print('CLEAN =', n_clean, ' HIT =', out['n_hit'])
    for p, v in sorted(result.items()):
        if v.get('status') == 'HIT':
            print('   HIT', p, v['hits'][:3])
    print('counterproof_all_ok =', out['counterproof_all_ok'])
    for c in cp:
        print('   ', c['name'], c['ok'], c['n'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
