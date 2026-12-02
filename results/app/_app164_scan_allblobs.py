# -*- coding: utf-8 -*-
"""APP-164 §2 —— **全历史** 三口径补扫（全部 blob ＋ 全部提交信息）。

🔴 口径与动作同源：匹配实现来自 `_app164_match_lib`（与 filter-repo 回调共用）
   ⇒ 「扫描器说命中」与「脱敏器会替换」永远是同一件事。

🔴 覆盖范围：`git rev-list --objects --all` 枚举**历史上出现过的每一个 blob**
   （不是「每个 path 只扫最新版」—— 旧版本里的原句会被漏掉 ⇒ 假绿）。

🔴 性能：每 blob 先建 **8-gram 集合**（O(n)），再对每条 key 做 **O(1) 前缀筛**
   ⇒ 避免 3400 次全长 find（那要 O(keys × n)）。

🔴 RULES §0：**不打印原句**；只报路径 / 命中条数 / 口径。
用法：python _app164_scan_allblobs.py <repo> <out.json>
"""
import io
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import _app164_match_lib as M   # noqa: E402

PREFIX = 8


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, check=False)


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else M.REPO
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        target, 'results', 'app', 'app164_allblobs_scan.json')
    t0 = time.time()

    keys = M.all_keys()
    st = M.stats()
    print('词表：gt=%d sent=%d frag=%d（合计 %d；corpus 口径因混有技术标识符已停用）'
          % (st['gt'], st['sent'], st['frag'], len(keys)))

    # ── 枚举全部对象 ────────────────────────────────────────────────
    r = run(['git', 'rev-list', '--objects', '--all'], target)
    objs = {}
    for ln in r.stdout.decode('utf-8', 'replace').splitlines():
        parts = ln.split(' ', 1)
        sha = parts[0].strip()
        path = parts[1].strip() if len(parts) == 2 else ''
        if sha and sha not in objs:
            objs[sha] = path
    print('ALL_OBJECTS', len(objs))

    # ── 逐 blob 扫描（`git cat-file --batch` 单进程流式读，避免 2 万次 spawn）──
    hits_per_blob = {}
    n_blob = n_text = n_binary = 0
    crit_counter = {'gt': 0, 'sent': 0, 'corpus': 0, 'frag': 0}
    pr = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=target,
                           stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    items = list(objs.items())
    for i, (sha, path) in enumerate(items, 1):
        pr.stdin.write((sha + '\n').encode('ascii'))
        pr.stdin.flush()
        hdr = pr.stdout.readline().decode('ascii', 'replace').strip()
        parts = hdr.split()
        if len(parts) < 3:
            continue
        size = int(parts[2])
        # 🔴 **必须把内容读完**（哪怕不是 blob）⇒ 否则 `--batch` 的流会错位
        #    ⇒ 后面 readline() 读到的是二进制内容 ⇒ 整个扫描卡死/乱序。
        data = pr.stdout.read(size)
        pr.stdout.read(1)          # 结尾换行
        if parts[1] != 'blob':
            continue
        n_blob += 1
        if b'\0' in data[:8192]:
            n_binary += 1
            continue
        try:
            text = data.decode('utf-8')
        except UnicodeDecodeError:
            n_binary += 1
            continue
        n_text += 1
        body, _bmap = M.letters_with_map(text)
        if len(body) < PREFIX:
            continue
        grams = set(body[j:j + PREFIX] for j in range(len(body) - PREFIX + 1))
        cand = [k for k in keys if k[0][:PREFIX] in grams]
        if not cand:
            continue
        # 🔴 与脱敏器**同一口径**：`.json` ⇒ 解析后逐字符串值；其它 ⇒ 逐行
        n_hits, tot = M.count_hits_text(text, path, cand)
        if n_hits:
            hits_per_blob[sha] = (path, n_hits, tot)
            for c in ('gt', 'sent', 'corpus', 'frag'):
                crit_counter[c] += tot[c]
        if i % 1000 == 0:
            print('  ...%d/%d 对象，文本 blob %d，命中 blob %d（%.0fs）'
                  % (i, len(items), n_text, len(hits_per_blob), time.time() - t0),
                  flush=True)
    try:
        pr.stdin.close()
        pr.wait(timeout=10)
    except Exception:
        pr.kill()

    # ── 汇总到路径 ─────────────────────────────────────────────────
    per_path = {}
    for sha, (path, n_hits, tot) in hits_per_blob.items():
        rec = per_path.setdefault(path or ('?sha=' + sha[:12]), {
            'path': path, 'n_blobs_hit': 0, 'n_hit_total': 0,
            'by_criterion': {'gt': 0, 'sent': 0, 'corpus': 0, 'frag': 0},
            'n_hit_max': 0})
        rec['n_blobs_hit'] += 1
        rec['n_hit_total'] += n_hits
        rec['n_hit_max'] = max(rec['n_hit_max'], n_hits)
        for c in ('gt', 'sent', 'corpus', 'frag'):
            rec['by_criterion'][c] += tot[c]

    # ── 提交信息 ───────────────────────────────────────────────────
    r = run(['git', 'log', '--all', '--pretty=format:%H'], target)
    commits = [c for c in r.stdout.decode('ascii', 'replace').split() if c]
    msg_hits = []
    for c in commits:
        raw = run(['git', 'cat-file', 'commit', c], target).stdout
        if not raw:
            continue
        try:
            txt = raw.decode('utf-8')
        except UnicodeDecodeError:
            continue
        n_hits, tot = M.count_hits_text(txt, None)
        if n_hits:
            msg_hits.append({'commit': c[:12], 'n_hit': n_hits,
                             'by_criterion': tot})

    rows = sorted(per_path.values(), key=lambda x: -x['n_hit_total'])
    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'repo': target,
        'scope': 'all refs (git rev-list --objects --all)',
        'head': run(['git', 'rev-parse', '--short', 'HEAD'], target).stdout
                .decode('ascii', 'replace').strip(),
        'n_keys': {'gt': st['gt'], 'sent': st['sent'], 'frag': st['frag'],
                   'corpus_used': st.get('corpus_used', False)},
        'n_objects': len(objs),
        'n_blob_objects': n_blob,
        'n_text_blobs_scanned': n_text,
        'n_binary_skipped': n_binary,
        'n_hit_blobs': len(hits_per_blob),
        'n_hit_paths': len(rows),
        'n_hit_total': sum(crit_counter.values()),
        'hits_by_criterion': crit_counter,
        'n_commits_scanned': len(commits),
        'n_commit_msg_hit': len(msg_hits),
        'commit_msg_hits': msg_hits,
        'paths': rows,
        'elapsed_s': round(time.time() - t0, 1),
    }
    d = os.path.dirname(out)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('扫描完成：对象 %d ／文本 blob %d ／命中 blob %d ／命中路径 %d ／'
          '命中条数 %d（gt=%d corpus=%d frag=%d）／提交信息命中 %d ／耗时 %.0fs'
          % (len(objs), n_text, len(hits_per_blob), len(rows),
             res['n_hit_total'], crit_counter['gt'], crit_counter['frag'],
             crit_counter['frag'], len(msg_hits), res['elapsed_s']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
