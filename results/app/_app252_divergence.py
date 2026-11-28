"""APP-158 §2：把「模糊命中」与「精确不命中」的**分歧点**精确定位。

🔴 只打印**形状**（词用 x 代替）与长度/码位，**不打印原句**。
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
CANON = {
    '‘': "'", '’': "'", '‚': "'", '‛': "'",
    '“': '"', '”': '"', '„': '"', '‟': '"',
    '′': "'", '″': '"', '–': '-', '—': '-', '―': '-', '−': '-',
    ' ': ' ', ' ': ' ', '⁠': ' ', ' ': ' ', ' ': ' ',
}
CANON_RE = re.compile('|'.join(re.escape(k) for k in CANON))


def canon(s):
    return CANON_RE.sub(lambda m: CANON[m.group(0)], s)


def norm(s):
    s = canon(s).strip().lower()
    s = WS.sub(' ', s)
    return PUNCT.sub('', s)


def shape(m):
    return ''.join('x' if (ch.isalnum() or ch == '_') else ch for ch in m)


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or ''), (r.stderr or '')


def main():
    idx = json.load(io.open(IDXJSON, encoding='utf-8'))
    raw = list(idx.keys())
    by_idx = {i + 1: k for i, k in enumerate(raw)}
    targets = []
    for i, k in by_idx.items():
        ws = re.findall(r'\w+', k.lower())
        if len(ws) >= 5:
            pat = re.compile(r'\W{0,4}'.join(re.escape(w) for w in ws), re.I)
            targets.append((i, k, pat))

    rc, out, _ = run(['git', 'rev-list', '--objects', 'main'], cwd=CLONE)
    lines = [ln for ln in out.splitlines() if ln.strip()]
    shas = [ln.split()[0] for ln in lines]
    path_of = {}
    for ln in lines:
        p = ln.split(' ', 1)
        if len(p) == 2:
            path_of.setdefault(p[0], p[1])

    fd, sf = tempfile.mkstemp(prefix='app252_dv_', suffix='.txt')
    os.close(fd)
    io.open(sf, 'w', encoding='utf-8', newline='\n').write('\n'.join(shas) + '\n')

    shown = 0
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
            if b'\0' in data[:8192]:
                continue
            try:
                t = data.decode('utf-8')
            except UnicodeDecodeError:
                continue
            nt_all = norm(t)
            for i, k, pat in targets:
                m = pat.search(t)
                if not m:
                    continue
                nk = norm(k)
                if nk in nt_all:
                    break                      # 精确口径能命中 ⇒ 不算分歧
                if shown >= 6:
                    break
                shown += 1
                print('\n=== idx=%d  blob=%s  path=%s'
                      % (i, a[0].decode()[:12],
                         path_of.get(a[0].decode(), '?')[:56]))
                print('  原句 key            : len=%d  形状=%s'
                      % (len(k), shape(k)[:150]))
                print('  norm(key)           : len=%d  形状=%s'
                      % (len(nk), shape(nk)[:150]))
                print('  原文命中段           : len=%d  形状=%s'
                      % (len(m.group(0)), shape(m.group(0))[:150]))
                nseg = norm(m.group(0))
                print('  norm(原文命中段)     : len=%d  形状=%s'
                      % (len(nseg), shape(nseg)[:150]))
                print('  norm(key) 是 norm(命中段) 的子串? %s' % (nk in nseg))
                print('  norm(命中段) 是 norm(key) 的子串? %s' % (nseg in nk))
                if nk in nseg or nseg in nk:
                    # 找第一个分歧
                    a1, b1 = (nk, nseg) if nk in nseg else (nseg, nk)
                    j = 0
                    while j < min(len(a1), len(b1)) and a1[j] == b1[j]:
                        j += 1
                    print('  首个分歧位 = %d' % j)
                    print('    norm(key)  附近 : %s' % shape(a1[max(0, j - 12):j + 12]))
                    print('    norm(命中段)附近: %s' % shape(b1[max(0, j - 12):j + 12]))
                    print('    两侧码位: %r vs %r'
                          % (a1[j:j + 3], b1[j:j + 3]))
                break
        proc.stdout.close()
        proc.wait()
    os.remove(sf)


if __name__ == '__main__':
    main()
