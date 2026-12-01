# -*- coding: utf-8 -*-
"""APP-162 §2：本地 git hook 的**共用守卫**（pre-commit / pre-push 都调它）。

reviewer 原文（APP-162 §2）：
  「在 A 机 `confucius4-openvino/.git/hooks/` 装 `pre-commit` 和 `pre-push`：
    · 拒绝 `results/**`、`*.wav`、`*.jsonl`、`.tmp*` 进暂存区
      （`status/` 下的 STATUS/CORRECTIONS 例外）；
    · 对暂存区 diff（pre-push 时对要推的提交范围）跑 SPE+QGS 词表扫描，
      命中就 exit 1；
    · 做正反两组测试：放一个含原句的测试文件和一个 results 文件，确认被拦；
      正常 STATUS 修改能提交。测试文件用完删掉。」

## 关于 `results/**` 的口径（**必须说明，不擅自改 reviewer 的字面要求**）

reviewer 在 **APP-162 §1** 同时写明：
  「如果某个 results 文件是**正常的结论文件、不含原句**，可以保留，
    在 STATUS 里列出保留清单。」

⇒ 因此 `results/**` 的拦截**不是一刀切**，而是：
  · **禁**：原始输出类（`.txt/.log/.csv/.html/.patch/.diff/.err/.pid/.ogg`）
    与 `*_out/` 这类**转写输出目录**下的**任何**文件；
  · **放**：**脚本**（`.py/.sh/.ps1`）与**结论/证据**（`.json/.md/.png`）
    ⇒ 这些仍要过**内容扫描**（SPE+QGS）⇒ 含原句照样拦。
  保留清单见 STATUS。

## 两道闸（任一命中 ⇒ exit 1）

  闸A「路径闸」：按上面的路径规则判定；
  闸B「内容闸」：用**全部会议转写/译文**（SPE + QGS 两套语料）扫内容。

## fail-closed

语料缺失 ⇒ rc≠0（**不得静默放行**）。

## 用法

    python results/app/app163_commit_guard.py --mode staged
    python results/app/app163_commit_guard.py --mode push
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
HERE = os.path.dirname(os.path.abspath(__file__))

# ── 语料（仓库外 ⇒ 不入库；两套：SPE + QGS）────────────────────────
CORPORA = [
    r'C:\Users\Trekker-PTL\shared\app161_desen\corpus_v3_keys.json',
    r'C:\Users\Trekker-PTL\shared\app161_desen\corpus_v4_keys.json',
]

# ── 路径闸规则 ───────────────────────────────────────────────────────
GLOBAL_BLOCK_EXT = {'.wav', '.jsonl'}        # 任何位置都禁
GLOBAL_BLOCK_PREFIX = ('.tmp',)              # `.tmp*` 任何位置都禁
RESULTS_BLOCK_EXT = {'.txt', '.log', '.csv', '.html', '.patch', '.diff',
                     '.err', '.pid', '.ogg'}   # results/ 下的原始输出类
RESULTS_ALLOW_EXT = {'.py', '.json', '.md', '.png', '.sh', '.ps1'}
RESULTS_ALLOW_NAMES = {'.gitattributes', '.gitignore'}
RAW_OUT_DIR_SUFFIX = ('_out', '_outs')        # 转写输出目录

TEXT_EXT = ('.txt', '.json', '.jsonl', '.md', '.tsv', '.csv', '.log', '.patch',
            '.diff', '.err', '.py', '.sh', '.ps1', '.html', '.out', '.yaml',
            '.yml', '.cfg', '.ini', '.toml', '.xml', '.rst')
BINARY_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.wav', '.zip', '.pyc', '.pdf',
              '.ico', '.woff', '.woff2', '.ttf', '.onnx', '.bin', '.mp4',
              '.ogg', '.mp3', '.flac', '.pdb')


def run(args, cwd=REPO):
    r = subprocess.run(args, cwd=cwd, capture_output=True)
    return r.returncode, r.stdout


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def json_strings(obj, out):
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for x in obj:
            json_strings(x, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            json_strings(v, out)


def residual_of(text, keys):
    """与 APP-161 改写口径一致：JSON 逐值；文本逐行。"""
    try:
        obj = json.loads(text)
        vals = []
        json_strings(obj, vals)
        scope = vals
    except Exception:
        scope = text.split('\n')
    n = 0
    for v in scope:
        vl = letters(v)
        for k in keys:
            if k in vl:
                n += 1
    return n


def path_violation(path):
    """路径闸：返回违规说明（None＝通过）。"""
    p = path.replace('\\', '/')
    base = p.rsplit('/', 1)[-1]
    low = p.lower()
    ext = os.path.splitext(base)[1].lower()
    if base.startswith(GLOBAL_BLOCK_PREFIX):
        return 'tmp 文件（`.tmp*`）'
    if ext in GLOBAL_BLOCK_EXT:
        return '原始音频/转写流（`%s`）' % ext
    if low.startswith('results/'):
        for part in p.split('/')[:-1]:
            pl = part.lower()
            if pl.endswith(RAW_OUT_DIR_SUFFIX) or pl == 'out':
                return '转写输出目录（`%s/`）下的文件' % part
        if base.lower() in RESULTS_ALLOW_NAMES:
            return None
        if ext in RESULTS_ALLOW_EXT:
            return None
        if ext in RESULTS_BLOCK_EXT:
            return 'results/ 下的原始输出类（`%s`）' % ext
        return 'results/ 下未列入保留清单的类型（`%s`）' % (ext or '(无扩展名)')
    return None


def load_corpus():
    keys = set()
    used = []
    for c in CORPORA:
        if not os.path.isfile(c):
            raise RuntimeError('语料缺失：%s' % c)
        ks = json.load(io.open(c, encoding='utf-8'))
        keys.update(ks)
        used.append(os.path.basename(c))
    return sorted(keys, key=len, reverse=True), used


def content_violation(path, data, keys):
    low = path.lower()
    if low.endswith(BINARY_EXT):
        return None
    if b'\0' in data[:8192]:
        return None
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        return None
    if not low.endswith(TEXT_EXT):
        return None
    n = residual_of(text, keys)
    return n or None


def staged_entries():
    """暂存区里将要入库的文件（新增/修改/重命名/拷贝）。"""
    rc, out = run(['git', 'diff', '--cached', '--name-only',
                   '--diff-filter=ACMR'])
    names = [x.strip() for x in out.decode('utf-8', 'replace').splitlines()
             if x.strip()]
    items = []
    for n in names:
        rc, blob = run(['git', 'show', ':' + n])
        if rc != 0:
            items.append((n, None))
        else:
            items.append((n, blob))
    return items


def push_entries():
    """pre-push：要推的提交范围里**改动过的 blob**。

    🔴 **只取新增/修改/重命名/拷贝（ACMR）** ⇒
       「把违规文件**删掉**」的提交**不该**被路径闸拦下
       （删掉坏文件是正向动作；曾因此假 FAIL 阻断推送）。
    """
    rc, out = run(['git', 'rev-parse', '--verify', 'origin/main'])
    if rc != 0:
        base = 'HEAD~1'
    else:
        base = 'origin/main'
    rc, out = run(['git', 'rev-list', '%s..HEAD' % base])
    commits = [x.strip() for x in out.decode('utf-8', 'replace').splitlines()
               if x.strip()]
    items = []
    seen = set()
    for c in commits:
        rc, out = run(['git', 'diff-tree', '-r', '--no-commit-id',
                       '--name-only', '--diff-filter=ACMR', c])
        names = [x.strip() for x in out.decode('utf-8', 'replace').splitlines()
                 if x.strip()]
        for n in names:
            rc, blob = run(['git', 'show', '%s:%s' % (c, n)])
            key = (c, n)
            if key in seen:
                continue
            seen.add(key)
            items.append((n, blob if rc == 0 else None, c))
    return base, commits, items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['staged', 'push'], default='staged')
    ap.add_argument('--json-out', default='')
    a = ap.parse_args()

    print('[commit_guard] mode=%s' % a.mode)

    # ── fail-closed：语料缺失即阻断 ────────────────────────────────
    try:
        keys, used = load_corpus()
    except Exception as e:
        print('[FAIL-CLOSED] %s ⇒ 阻断（不得静默放行）' % e)
        return 2
    print('[commit_guard] 语料 %d 条（%s）' % (len(keys), ' + '.join(used)))

    path_hits = []
    content_hits = []
    n_scan = 0

    if a.mode == 'staged':
        items = staged_entries()
        for n, blob in items:
            v = path_violation(n)
            if v:
                path_hits.append({'path': n, 'why': v})
            if blob is None:
                continue
            n_scan += 1
            c = content_violation(n, blob, keys)
            if c:
                content_hits.append({'path': n, 'n_hit_keys': c})
    else:
        base, commits, items3 = push_entries()
        print('[commit_guard] 推送范围 %s..HEAD ＝ %d 个提交 / %d 个改动 blob'
              % (base, len(commits), len(items3)))
        for n, blob, c in items3:
            v = path_violation(n)
            if v:
                path_hits.append({'path': n, 'why': v, 'commit': c[:8]})
            if blob is None:
                continue
            n_scan += 1
            k = content_violation(n, blob, keys)
            if k:
                content_hits.append({'path': n, 'n_hit_keys': k, 'commit': c[:8]})

    print('[commit_guard] 闸A 路径：拦截 %d 个；闸B 内容：已扫 %d 个 blob，命中 %d 个'
          % (len(path_hits), n_scan, len(content_hits)))
    for h in path_hits:
        print('  [PATH-BLOCK] %s  ← %s' % (h['path'], h['why']))
    for h in content_hits:
        print('  [CONTENT-HIT] %s（命中 %d 句特征串）' % (h['path'], h['n_hit_keys']))

    if a.json_out:
        with io.open(a.json_out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'mode': a.mode, 'n_corpus': len(keys),
                                'n_scanned': n_scan,
                                'path_hits': path_hits,
                                'content_hits': content_hits,
                                'verdict': 'FAIL' if (path_hits or content_hits)
                                else 'PASS'},
                               ensure_ascii=False, indent=2))

    if path_hits or content_hits:
        print('[FAIL] 闸A %d 项 + 闸B %d 项 ⇒ 阻断'
              % (len(path_hits), len(content_hits)))
        return 1
    print('[PASS] 两道闸均通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
