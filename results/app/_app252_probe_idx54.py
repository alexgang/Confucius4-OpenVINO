"""APP-158 §2：定位 idx=54 的残留 blob，并**遮蔽原句**后打印上下文。

🔴 RULES §0：会议原句一律不打印 ⇒ 命中处用 `«SENT#idx»` 遮蔽，只留长度与上下文骨架。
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
TARGET_IDX = 54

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
    target_raw = raw[TARGET_IDX - 1]
    target_norm = norm(target_raw)
    print('目标 idx=%d  raw_len=%d  norm_len=%d  raw==norm:%s'
          % (TARGET_IDX, len(target_raw), len(target_norm), target_raw == target_norm),
          flush=True)

    rc, out, _ = run(['git', 'rev-list', '--objects', 'main'], cwd=CLONE)
    shas = [ln.split()[0] for ln in out.splitlines() if ln.strip()]
    path_of = {}
    for ln in out.splitlines():
        p = ln.split(' ', 1)
        if len(p) == 2:
            path_of.setdefault(p[0], p[1])

    fd, sf = tempfile.mkstemp(prefix='app252_p54_', suffix='.txt')
    os.close(fd)
    io.open(sf, 'w', encoding='utf-8', newline='\n').write('\n'.join(shas) + '\n')

    found = []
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
            if target_norm and target_norm in nt:
                found.append((a[0].decode(), t))
        proc.stdout.close()
        proc.wait()
    os.remove(sf)

    print('命中 blob 数：%d' % len(found), flush=True)
    for sha, t in found:
        print('\n--- blob %s  path=%s  bytes=%d ---'
              % (sha[:12], path_of.get(sha, '(不在 rev-list 路径表)'), len(t)))
        # 定位原句在**原文**里的位置（按 raw 形态找；找不到就说明形态不同）
        pos = t.find(target_raw)
        if pos < 0:
            # 逐行找：找出哪几行的归一化拼起来含该句
            lines = t.splitlines()
            for i, ln in enumerate(lines):
                if target_norm in norm(ln):
                    print('    单行命中：第 %d 行（该行 len=%d）' % (i + 1, len(ln)))
                    masked = ln.replace(target_raw, '«SENT#54»')
                    if masked == ln:
                        masked = re.sub(re.escape(target_raw[:0]), '', ln)
                    print('    原文该行（遮蔽后，len=%d）：%s' % (len(masked), masked[:220]))
                    break
            else:
                # 跨行：找归一化后命中的行区间
                lines = t.splitlines()
                for i in range(len(lines)):
                    for j in range(i + 1, min(i + 4, len(lines)) + 1):
                        seg = '\n'.join(lines[i:j])
                        if target_norm in norm(seg):
                            print('    **跨行命中**：第 %d–%d 行' % (i + 1, j))
                            for k in range(i, j):
                                m = lines[k].replace(target_raw, '«SENT#54»')
                                print('      L%-4d %s' % (k + 1, m[:200]))
                            break
                    else:
                        continue
                    break
        else:
            masked = t[:pos] + '«SENT#54»' + t[pos + len(target_raw):]
            ln_no = masked[:pos].count('\n') + 1
            col = pos - (masked[:pos].rfind('\n') + 1)
            print('    原文命中：第 %d 行 第 %d 列（该行 len=%d）'
                  % (ln_no, col, len(t.splitlines()[ln_no - 1])))
            print('    遮蔽后该行：%s' % masked.splitlines()[ln_no - 1][:220])


if __name__ == '__main__':
    main()
