"""APP-158 §2：查清**独立模糊口径**命中的那些 blob 里，原文到底是什么形态。

🔴 RULES §0：**不打印原句** ⇒ 只打印「形状」：词用 `x` 代替、非词字符原样保留。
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

    # 只查长句（>=5 词 ⇒ 几乎不可能是误报）
    targets = []
    for i, k in by_idx.items():
        ws = re.findall(r'\w+', k.lower())
        if len(ws) >= 5:
            pat = re.compile(r'\W{0,4}'.join(re.escape(w) for w in ws), re.I)
            targets.append((i, k, pat))
    print('长句（>=5 词）目标数 = %d' % len(targets), flush=True)

    rc, out, _ = run(['git', 'rev-list', '--objects', 'main'], cwd=CLONE)
    lines = [ln for ln in out.splitlines() if ln.strip()]
    shas = [ln.split()[0] for ln in lines]
    path_of = {}
    for ln in lines:
        p = ln.split(' ', 1)
        if len(p) == 2:
            path_of.setdefault(p[0], p[1])

    fd, sf = tempfile.mkstemp(prefix='app252_sh_', suffix='.txt')
    os.close(fd)
    io.open(sf, 'w', encoding='utf-8', newline='\n').write('\n'.join(shas) + '\n')

    n_exact_miss = 0
    n_found = 0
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
            low = t.lower()
            for i, k, pat in targets:
                m = pat.search(t)
                if not m:
                    continue
                n_found += 1
                nk = norm(k)
                nt = norm(t)
                exact = nk in nt
                if not exact:
                    n_exact_miss += 1
                if shown < 12:
                    shown += 1
                    print('\nidx=%d  blob=%s  path=%s'
                          % (i, a[0].decode()[:12],
                             path_of.get(a[0].decode(), '?')[:52]))
                    print('   原文命中处「形状」：%s' % shape(m.group(0))[:180])
                    print('   归一化后是否连续包含该句 = %s' % exact)
                    print('   句子归一化长度=%d  原文命中长度=%d' % (len(nk), len(m.group(0))))
                break
        proc.stdout.close()
        proc.wait()
    os.remove(sf)
    print('\n合计：模糊命中 blob = %d；其中**精确口径漏掉**的 = %d'
          % (n_found, n_exact_miss))


if __name__ == '__main__':
    main()
