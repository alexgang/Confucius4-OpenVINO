# -*- coding: utf-8 -*-
"""APP-164 —— 校验改写后 HEAD 上被改动的 json 文件是否仍能解析。

🔴 目的：区分「改写**引入**的 JSON 破坏」与「**本来就不合法**」。
   判据：同一文件在**改写前**（仓内 main）与**改写后**（clone HEAD）分别解析：
     · 两边都坏 ⇒ 旧文件本来就不合法 ⇒ **不是本轮引入的**
     · 旧的好 / 新���坏 ⇒ 本轮引入 ⇒ 阻断
🔴 RULES §0：只报路径与判定，不抄句子。
"""
import json
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
CLONE = r'C:\Users\Trekker-PTL\app164_rewrite_clone'

VALID_ESC = set('"\\/bfnrtu')


def git(args, cwd):
    return subprocess.run(['git'] + args, cwd=cwd,
                          capture_output=True, check=False).stdout


def tree_files(repo, rev):
    out = {}
    for ln in git(['ls-tree', '-r', rev], repo).decode(
            'utf-8', 'replace').splitlines():
        meta, path = ln.split('\t', 1)
        out[path] = meta.split()[2]
    return out


def bad_escape_shapes(text):
    """返回非法 JSON 转义序列的「形状」列表（不含原句内容）。"""
    shapes = []
    i = 0
    while i < len(text) - 1:
        if text[i] == '\\':
            nxt = text[i + 1]
            if nxt not in VALID_ESC:
                shapes.append('\\' + nxt)
            i += 2
        else:
            i += 1
    return shapes


def parse(text):
    try:
        json.loads(text)
        return None
    except Exception as e:
        return type(e).__name__ + ': ' + str(e)[:90]


def main():
    old = tree_files(REPO, 'main')
    new = tree_files(CLONE, 'HEAD')
    diff = sorted(p for p in set(old) | set(new) if old.get(p) != new.get(p))
    jsonfiles = [p for p in diff if p.endswith('.json')]
    rows = []
    n_introduced = 0
    for p in jsonfiles:
        a = git(['cat-file', 'blob', 'main:' + p], REPO).decode(
            'utf-8', 'replace')
        b = git(['cat-file', 'blob', 'HEAD:' + p], CLONE).decode(
            'utf-8', 'replace')
        ea, eb = parse(a), parse(b)
        sa, sb = bad_escape_shapes(a), bad_escape_shapes(b)
        introduced = (ea is None and eb is not None)
        if introduced:
            n_introduced += 1
        rows.append({
            'path': p,
            'old_parse_error': ea,
            'new_parse_error': eb,
            'old_bad_escape_shapes': sorted(set(sa)),
            'new_bad_escape_shapes': sorted(set(sb)),
            'introduced_by_rewrite': introduced,
        })
    res = {
        'at': subprocess.run(['git', 'log', '-1', '--format=%cd',
                              '--date=format:%Y-%m-%d %H:%M:%S'],
                             cwd=REPO, capture_output=True
                             ).stdout.decode('utf-8', 'replace').strip(),
        'n_json_changed': len(jsonfiles),
        'n_introduced_by_rewrite': n_introduced,
        'verdict': ('PASS：改写未引入新的 JSON 破坏' if n_introduced == 0
                    else 'FAIL：改写引入 %d 个 JSON 破坏' % n_introduced),
        'rows': rows,
    }
    out = os.path.join(REPO, 'results', 'app', 'app164_json_validity.json')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('%s  json_changed=%d introduced=%d'
          % (res['verdict'], res['n_json_changed'], n_introduced))
    for r in rows:
        if r['introduced_by_rewrite'] or r['old_parse_error']:
            print('  %-52s old_err=%s new_err=%s' %
                  (r['path'][:52], (r['old_parse_error'] or 'ok')[:40],
                   (r['new_parse_error'] or 'ok')[:40]))
    print('OUT ' + out)
    return 0 if n_introduced == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
