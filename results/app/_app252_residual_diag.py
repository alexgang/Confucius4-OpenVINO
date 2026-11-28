"""APP-158 §2：**残留 blob 定位**（只报 sha8 / 路径 / 句子编号+长度，**不打印原句**）。

🔴 RULES §0：会议原句一律不落盘、不打印 ⇒ 只报 idx / len / sha8。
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
    sents = sorted(idx.keys(), key=len, reverse=True)
    sset = {s: i + 1 for i, s in enumerate(sents)}

    rc, out, _ = run(['git', 'rev-list', '--objects', 'main'], cwd=CLONE)
    path_of = {}
    for ln in out.splitlines():
        p = ln.split(' ', 1)
        if len(p) == 2:
            path_of.setdefault(p[0], p[1])

    rc, out, _ = run(['git', 'rev-list', '--objects', 'main'], cwd=CLONE)
    shas = [ln.split()[0] for ln in out.splitlines() if ln.strip()]

    fd, sf = tempfile.mkstemp(prefix='app252_diag_', suffix='.txt')
    os.close(fd)
    io.open(sf, 'w', encoding='utf-8', newline='\n').write('\n'.join(shas) + '\n')

    print('%-42s %-12s %s' % ('path', 'blob', 'matched(idx/len)'))
    print('-' * 100)
    rows = []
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
                text = data.decode('utf-8')
            except UnicodeDecodeError:
                continue
            nt = norm(text)
            if not nt:
                continue
            matched = [(sset[s], len(s)) for s in sents if s in nt]
            if matched:
                sha = a[0].decode()
                rows.append((path_of.get(sha, '(unknown)'), sha, matched))
        proc.stdout.close()
        proc.wait()
    os.remove(sf)

    for path, sha, matched in rows:
        print('%-42s %-12s %s' % (path[:42], sha[:12],
                                 ', '.join('idx%d/len%d' % m for m in matched[:8])))

    # 对每个残留 blob，看它出现在哪些 commit 里（定位来源）
    print()
    for path, sha, matched in rows:
        rc, out, _ = run(['git', 'log', 'main', '--oneline', '--find-object=' + sha],
                         cwd=CLONE)
        lines = [ln for ln in out.splitlines() if ln.strip()]
        print('blob %s (%s) 出现在 main 的 %d 个 commit：' % (sha[:12], path[:36], len(lines)))
        for ln in lines[:6]:
            print('    ' + ln[:100])

    # 工作树里的同名文件现在还有没有命中？
    print()
    print('=== 工作树当前状态（改写没有动工作树）===')
    for rel in ('results/app/app249_desen_analysis.json',
                'results/app/app249_desen_scan_full.json'):
        p = os.path.join(REPO, rel.replace('/', os.sep))
        if not os.path.isfile(p):
            print('  %-52s 不存在' % rel)
            continue
        t = io.open(p, encoding='utf-8').read()
        nt = norm(t)
        m = [(sset[s], len(s)) for s in sents if s in nt]
        print('  %-52s 命中 %d 句 %s' % (rel, len(m), m[:8]))


if __name__ == '__main__':
    main()
