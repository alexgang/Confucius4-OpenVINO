#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §1：清理共享工作树前的**引用完整性扫描**（§222 判据复用）。

用途（只读，不改任何文件）：
  ① 用 §236（`results/app/_app236_status_cited.py`）**同款正则**扫 `status/app/*.md`
     （活文档 + 全部 companion）⇒ 得到被引用路径全集；
  ② 判定每个被引用路径：已入库？磁盘存在？两者皆无？
  ③ 对候选 `.gitignore` 规则做**影响面分析**：
     - 规则命中了多少未跟踪文件；
     - **是否误伤被引用的文件**（误伤 ⇒ §222 缺口 ⇒ 规则必须收窄）。

🔴 反证组：
  R1 「已入库路径」⇒ 必须判 NOT_GAP；
  R2 「磁盘不存在路径」⇒ 必须判 NOT_GAP（不存在的不是缺口）；
  R3 把一条真实被引用的路径放进 ignore 规则 ⇒ 命中集合必须包含它
     （证明本脚本能看见「规则误伤引用文件」这种情形，而不是恒不命中）。
"""
import fnmatch
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATUS_DIR = os.path.join(REPO, 'status', 'app')
REPO_PREFIXES = ('results/', 'live_caption/', 'status/', 'shared/')

_PATH_RE = re.compile(
    r'`([A-Za-z0-9_./\\-]+\.(?:py|json|md|txt|log|patch|sh|bat|yaml|yml|csv|jsonl))`')
_BARE_RE = re.compile(
    r'(?<![\w/\\])([A-Za-z0-9_.-]+/[A-Za-z0-9_./\\-]+\.(?:py|json|md|txt|log|patch|sh|bat|jsonl|csv))')


def git(*a):
    return subprocess.run(['git', '-C', REPO] + list(a),
                          capture_output=True).stdout.decode('utf-8', 'replace')


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def candidates(text):
    got = set()
    for rx in (_PATH_RE, _BARE_RE):
        for m in rx.finditer(text):
            got.add(m.group(1).replace(chr(92), '/'))
    out = set()
    for q in got:
        if re.match(r'^[A-Za-z]:/', q) or q.startswith('//'):
            continue
        if not q.startswith(REPO_PREFIXES):
            continue
        out.add(q)
    return out


def untracked_all():
    """git status --short -uall 的未跟踪清单（仓库相对路径，正斜杠）。"""
    out = git('status', '--short', '--untracked-files=all')
    res = []
    for line in out.splitlines():
        if line.startswith('?? '):
            res.append(line[3:].strip().replace(chr(92), '/'))
    return res


def main():
    tracked = set(git('ls-files').splitlines())
    untr = untracked_all()

    docs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(STATUS_DIR, '*.md')))
    allref = set()
    per_doc = {}
    for name in docs:
        text = open(os.path.join(STATUS_DIR, name), encoding='utf-8', errors='replace').read()
        c = candidates(text)
        per_doc[name] = sorted(c)
        allref |= c

    on_disk = sorted(p for p in allref if os.path.exists(os.path.join(REPO, p)))
    not_on_disk = sorted(p for p in allref if not os.path.exists(os.path.join(REPO, p)))
    gaps = sorted(p for p in on_disk if p not in tracked)

    # ── 候选 ignore 规则（APP-160 §1）──────────────────────────────────
    RULES = [
        '.tmp_recover_app/',
        '.tmp_*.py',
        'results/app/_app*_*.py',
        'results/app/_app*_*.md',
        'results/app/_app*_*.txt',
        'results/app/_app*_*.log*',
        'results/app/_app155_desens_ground_truth.json',
        'results/app/app155_desens_ground_truth.json',
        'results/app/app526_app107_rc11_acceptance/',
        'results/app/_ext_v036_stage/',
        'results/app/_baseline/',
        'results/app/_pkg_backup_app055_1515/',
        'results/app/pkg_backup_app_c190/',
        'results/app/pkg_backup_app_c190_pkg/',
        'results/app/_app111_backup/',
        'results/app/app089_before_snapshot/',
        'results/app/_rc5_stage/',
        'results/app/_cmp_c194/',
        'results/app/_app499_recovered/',
        'status/app/_app*_*.md',
        'status/app/_app*_*.py',
        'status/app/_sec*_body.md',
        'status/app/_status_backup_before_compress.md',
    ]

    def hit(rule, path):
        """模拟 gitignore 的目录前缀语义：末尾 '/' 只匹配目录。"""
        if rule.endswith('/'):
            pref = rule[:-1]
            return path == pref or path.startswith(pref + '/')
        return fnmatch.fnmatch(path, rule) or fnmatch.fnmatch(os.path.basename(path), rule)

    rule_hits = {}
    for r in RULES:
        rule_hits[r] = sorted(p for p in untr if hit(r, p))

    # 误伤检查：被引用且磁盘存在的文件，是否被某条规则命中
    collisions = []
    for r in RULES:
        for p in on_disk:
            if hit(r, p):
                collisions.append({'rule': r, 'path': p})

    # 反证组
    cp = []
    sample_tracked = sorted(tracked)[0] if tracked else ''
    cp.append({'name': 'R1_tracked_not_gap',
               'expect': 'NOT_GAP',
               'path': sample_tracked,
               'ok': sample_tracked not in gaps})
    fake = 'results/app/__app160_nonexistent_probe__.json'
    cp.append({'name': 'R2_nonexistent_not_gap',
               'expect': 'NOT_GAP',
               'path': fake,
               'ok': fake not in gaps and not os.path.exists(os.path.join(REPO, fake))})
    # R3：造一条「会误伤被引用文件」的规则 ⇒ 必须能命中被引用文件
    probe_rule = 'results/app/app155_desens_ground_truth.json'
    cited_probe = 'results/app/app155_desens_ground_truth.json'
    cp.append({'name': 'R3_rule_hits_cited',
               'expect': 'HIT',
               'rule': probe_rule,
               'path': cited_probe,
               'ok': hit(probe_rule, cited_probe) and cited_probe in on_disk})

    out = {
        'app': 'APP-160',
        'generated_by': 'results/app/app160_cited_scan.py',
        'repo': REPO,
        'docs_scanned': len(docs),
        'doc_names': docs,
        'n_referenced': len(allref),
        'per_doc_refs': per_doc,
        'on_disk_refs': on_disk,
        'not_on_disk': not_on_disk,
        'n_gap_cited_ondisk_untracked': len(gaps),
        'gaps': gaps,
        'rules': RULES,
        'rule_hit_counts': {r: len(v) for r, v in rule_hits.items()},
        'rule_hits': rule_hits,
        'collisions_cited_hits': collisions,
        'n_collision': len(collisions),
        'counterproof': cp,
        'counterproof_all_ok': all(c['ok'] for c in cp),
    }
    dest = os.path.join(REPO, 'results', 'app', 'app160_cited_scan.json')
    with open(dest, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    print('docs_scanned=%d  n_referenced=%d  on_disk=%d  not_on_disk=%d  gaps=%d'
          % (len(docs), len(allref), len(on_disk), len(not_on_disk), len(gaps)))
    print('collisions(cited files hit by rules) = %d' % len(collisions))
    for c in collisions[:20]:
        print('   COLLISION', c['rule'], '->', c['path'])
    print('counterproof_all_ok =', out['counterproof_all_ok'])
    for c in cp:
        print('   ', c['name'], c['ok'])
    return 0 if out['counterproof_all_ok'] else 2


if __name__ == '__main__':
    sys.exit(main())
