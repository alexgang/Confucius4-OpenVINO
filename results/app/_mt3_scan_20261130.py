# -*- coding: utf-8 -*-
"""只读盘点：客户包内所有 mt2 / Hy-MT2 字面引用（产品自有文本）。"""
import os, io, json, sys

EXTS = ('.py', '.md', '.txt', '.json', '.bat', '.cfg', '.ini', '.jinja', '.js', '.html', '.yaml', '.yml')
SKIP_DIRS = ('cuda_env', 'python', 'models', '__pycache__', '.git', 'ext/extension/node_modules')


def scan(root):
    hits = {}
    nfiles = 0
    for dp, dn, fn in os.walk(root):
        rel = os.path.relpath(dp, root).replace('\\', '/')
        dn[:] = [d for d in dn if d not in SKIP_DIRS and not (rel == '' and d in SKIP_DIRS)]
        for f in fn:
            if not f.lower().endswith(EXTS):
                continue
            p = os.path.join(dp, f)
            try:
                if os.path.getsize(p) > 3 * 1024 * 1024:
                    continue
                t = io.open(p, encoding='utf-8', errors='replace').read()
            except Exception:
                continue
            nfiles += 1
            n2 = t.lower().count('mt2')
            n3 = t.lower().count('mt3')
            if n2 or n3:
                hits[os.path.relpath(p, root).replace('\\', '/')] = {'mt2': n2, 'mt3': n3}
    return {'text_files_scanned': nfiles, 'hits': hits}


if __name__ == '__main__':
    home = 'C:/Users/Trekker-PTL'
    targets = {
        'sp6': home + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6',
        'v2.6': home + '/Confucius4_LiveCaption_v2.6',
        'dev': home + '/confucius4-openvino/live_caption',
    }
    out = {}
    for k, p in targets.items():
        out[k] = scan(p)
        print('===', k, 'scanned', out[k]['text_files_scanned'], 'files, hits', len(out[k]['hits']))
        for f, c in sorted(out[k]['hits'].items()):
            if k == 'dev' and c['mt2'] == 0:
                continue
            print('   %-62s mt2=%-4d mt3=%-4d' % (f[:62], c['mt2'], c['mt3']))
    io.open('C:/Users/Trekker-PTL/confucius4-openvino/results/app/mt3_scan_20261130.json', 'w',
            encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=1))
