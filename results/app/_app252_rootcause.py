"""APP-158 §2：**残留根因定位** —— 双空格 6 句是否就是漏网的那些。

🔴 RULES §0：只报 sha8 / 路径 / 句长，不打印原句。
"""
import io
import json
import os
import re
import subprocess
import tempfile

CLONE = r'C:\Users\Trekker-PTL\app158_rewrite_clone'
REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
IDXJSON = os.path.join(REPO, 'results', 'app', 'app158_idxmap.json')

PUNCT = re.compile(r'[,.!?;:"\'`()\[\]{}<>—–…·、，。！？；：「」『』（）]')
WS = re.compile(r"[\s　]+")


def norm(s):
    s = s.strip().lower()
    s = WS.sub(' ', s)
    return PUNCT.sub('', s)


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or ''), (r.stderr or '')


def main():
    idx = json.load(io.open(IDXJSON, encoding='utf-8'))
    raw = list(idx.keys())
    nmap = {}
    for i, k in enumerate(raw):
        nmap.setdefault(norm(k), []).append((i + 1, k))

    dbl = {norm(v[0][1]): v[0][0] for v in nmap.values() if v[0][1] != norm(v[0][1])}
    print('双空格 6 句（raw != norm）：idx = %s' % sorted(dbl.values()), flush=True)

    # tip 树：blob -> path
    rc, out, _ = run(['git', 'ls-tree', '-r', '--format=%(objectname) %(path)', 'main'],
                     cwd=CLONE)
    blob_of = {}
    for ln in out.splitlines():
        p = ln.split(' ', 1)
        if len(p) == 2:
            blob_of[p[0]] = p[1]
    print('tip 树条目：%d' % len(blob_of), flush=True)

    rc, out, _ = run(['git', 'rev-list', '--objects', 'main'], cwd=CLONE)
    shas = [ln.split()[0] for ln in out.splitlines() if ln.strip()]

    fd, sf = tempfile.mkstemp(prefix='app252_rc_', suffix='.txt')
    os.close(fd)
    io.open(sf, 'w', encoding='utf-8', newline='\n').write('\n'.join(shas) + '\n')

    hit_dbl = {}
    hit_all = {}
    nscan = 0
    with io.open(sf, 'rb') as f:
        proc = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=CLONE,
                                stdin=f, stdout=subprocess.PIPE)
        for hdr in proc.stdout:
            a = hdr.split()
            if len(a) < 3:
                continue
            size = int(a[2])
            data = proc.stdout.read(size)
            proc.stdout.read(1)
            nscan += 1
            if b'\0' in data[:8192]:
                continue
            try:
                t = data.decode('utf-8')
            except UnicodeDecodeError:
                continue
            nt = norm(t)
            if not nt:
                continue
            for s, i in dbl.items():
                if s and s in nt:
                    hit_dbl.setdefault(i, []).append(a[0].decode())
            for s, lst in nmap.items():
                if s and s in nt:
                    hit_all.setdefault(lst[0][0], []).append(a[0].decode())
                    break
        proc.stdout.close()
        proc.wait()
    os.remove(sf)

    print('扫描对象 %d 个' % nscan, flush=True)
    print()
    print('=== 强口径残留（按 idx 归并）===')
    for i, lst in sorted(hit_all.items()):
        paths = sorted({blob_of.get(s, '(不在 tip 树)') for s in lst})
        print('  idx=%-4d  blob 数=%-3d  路径=%s' % (i, len(lst), paths[:3]))
    print()
    print('=== 其中「双空格 6 句」造成的残留 ===')
    for i, lst in sorted(hit_dbl.items()):
        paths = sorted({blob_of.get(s, '(不在 tip 树)') for s in lst})
        print('  idx=%-4d  blob 数=%-3d  路径=%s' % (i, len(lst), paths[:3]))


if __name__ == '__main__':
    main()
