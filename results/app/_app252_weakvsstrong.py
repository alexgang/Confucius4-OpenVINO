"""APP-158 §2：强/弱口径残留**对账**（查清 weak=7 > strong=1 的矛盾）。

🔴 只报 sha8 / 路径 / 键长 / 键的 sha8，**不打印原句**。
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
    sents_raw = sorted(raw, key=len, reverse=True)
    sents_norm = sorted({norm(s) for s in raw if norm(s)}, key=len, reverse=True)

    rc, out, _ = run(['git', 'rev-list', '--objects', 'main'], cwd=CLONE)
    lines = [ln for ln in out.splitlines() if ln.strip()]
    shas = [ln.split()[0] for ln in lines]
    path_of = {}
    for ln in lines:
        p = ln.split(' ', 1)
        if len(p) == 2:
            path_of.setdefault(p[0], p[1])

    fd, sf = tempfile.mkstemp(prefix='app252_wv_', suffix='.txt')
    os.close(fd)
    io.open(sf, 'w', encoding='utf-8', newline='\n').write('\n'.join(shas) + '\n')

    strong_hits = []
    weak_only = []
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
            nt = norm(t)
            if not nt:
                continue
            s_hit = next((s for s in sents_norm if s in nt), None)
            w_hit = next((s for s in sents_raw if s in nt), None)
            if s_hit:
                strong_hits.append((a[0].decode(), path_of.get(a[0].decode(), '?'),
                                    'strong', len(s_hit)))
            elif w_hit:
                # 🔴 关键：为什么 raw 能命中而 norm 不行？
                weak_only.append((a[0].decode(), path_of.get(a[0].decode(), '?'),
                                  len(w_hit), norm(w_hit) in nt, len(w_hit),
                                  len(norm(w_hit)), w_hit == norm(w_hit)))
        proc.stdout.close()
        proc.wait()
    os.remove(sf)

    print('强口径命中 blob 数 = %d' % len(strong_hits))
    for sha, path, kind, ln in strong_hits:
        print('   %-12s %-58s %s len=%d' % (sha[:12], path[:58], kind, ln))
    print()
    print('弱口径命中但强口径没命中 = %d' % len(weak_only))
    for sha, path, ln, in_norm, lraw, lnorm, same in weak_only:
        print('   %-12s %-52s raw_len=%-3d norm_len=%-3d raw==norm:%s '
              'norm(raw)也在文本里:%s'
              % (sha[:12], path[:52], lraw, lnorm, same, in_norm))


if __name__ == '__main__':
    main()
