"""APP-158 §2 / APP-148 §2a：扫描**整个对象库**（所有历史 blob），找出含会议原句的文件。

🔴 为什么不能只扫当前工作树：
APP-148 §2a：「不能只用 §237 的特征句表做替换、再用同一张表 grep 验收」——
历史改写要面对的是**所有历史版本**的 blob ⇒ 必须先知道**每个历史 blob** 里有没有原句。

🔴 扫描口径（与 §249/§250 同口径）：
  - 归一化 ＝ strip → lower → 合并空白 → 去标点（§249 的 `norm`）；
  - 匹配 ＝ **子串**（不是整句相等）；
  - 句库 ＝ ① 39 个 GT 源文件里抽出的**全部**字面写法（677 条）
           ＋ ② reviewer 权威基线（85 条）
           ⇒ 与 §250 建表同源（`replace_norm.json`）。

🔴 RULES §0：本脚本**不打印**会议原句 ⇒ 只报「路径 / blob 数 / 命中数 / sha8」。

产出（落盘到**仓库外** `shared/app158_desen/`）：
  - `history_blob_hits.json`：每个文件的（blob 数, 命中 blob 数, 命中次数）
  - `history_hit_paths.txt`：命中文件路径清单（一行一个）
"""
import io
import json
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
OUTDIR = r'C:\Users\Trekker-PTL\shared\app158_desen'
NORMJSON = os.path.join(OUTDIR, 'replace_norm.json')

PUNCT_RE = re.compile(r'[,.!?;:"\'`()\[\]{}<>—–…·、，。！？；：「」『』（）]')
WS_RE = re.compile(r"[\s　]+")


def norm(s):
    return WS_RE.sub(' ', PUNCT_RE.sub('', s.strip().lower())).strip()


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    nj = json.load(io.open(NORMJSON, encoding='utf-8'))
    norms = list(nj['map'].keys())
    # 长句优先（避免短句先命中导致长句被拆）
    norms.sort(key=len, reverse=True)
    print('句库（归一化）%d 条，最长 %d 字符' % (len(norms), len(norms[0])))

    # ── 列出对象库里所有 blob ──
    out = subprocess.run(
        ['git', '-C', REPO, 'cat-file', '--batch-all-objects', '--batch-check=%(objectname) %(objecttype)'],
        capture_output=True, text=True, encoding='utf-8', errors='replace')
    blobs = [ln.split()[0] for ln in out.stdout.splitlines()
             if ln.strip() and ln.split()[1] == 'blob']
    print('对象库里 blob 总数：%d' % len(blobs))

    # ── 批量读 blob 并扫描 ──
    proc = subprocess.Popen(
        ['git', '-C', REPO, 'cat-file', '--batch'],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    proc.stdin.write(('\n'.join(blobs) + '\n').encode())
    proc.stdin.close()

    hits = {}          # blob -> n_hits
    n_read = 0
    n_nonutf8 = 0
    import time
    t0 = time.time()
    for _ in blobs:
        hdr = proc.stdout.readline()
        if not hdr:
            break
        parts = hdr.split()
        if len(parts) < 3:
            continue
        sha, _typ, size = parts[0], parts[1], int(parts[2])
        data = proc.stdout.read(size)
        proc.stdout.read(1)      # 尾随换行
        n_read += 1
        try:
            text = data.decode('utf-8')
        except UnicodeDecodeError:
            n_nonutf8 += 1
            continue
        ntext = norm(text)
        if not ntext:
            continue
        c = 0
        for s in norms:
            if s in ntext:
                c += 1
                if c >= 3:      # 每 blob 最多数到 3 次命中（够判定了）
                    break
        if c:
            hits[sha] = c
        if n_read % 2000 == 0:
            print('  已读 %d/%d（%.0f s）' % (n_read, len(blobs), time.time() - t0), flush=True)
    proc.stdout.close()
    proc.wait()

    print('读完 %d 个 blob（非 UTF-8 跳过 %d），命中 blob %d 个，耗时 %.0f s'
          % (n_read, n_nonutf8, len(hits), time.time() - t0))

    # ── blob → 路径（用 rev-list --objects 映射）──
    out2 = subprocess.run(
        ['git', '-C', REPO, 'rev-list', '--objects', '--all'],
        capture_output=True, text=True, encoding='utf-8', errors='replace')
    path_of = {}
    for ln in out2.stdout.splitlines():
        p = ln.split(' ', 1)
        if len(p) == 2:
            path_of.setdefault(p[0], p[1])

    by_path = {}
    for sha, c in hits.items():
        p = path_of.get(sha, '(no-path:%s)' % sha[:12])
        rec = by_path.setdefault(p, {'n_hit_blobs': 0, 'n_hits': 0, 'blob_shas': []})
        rec['n_hit_blobs'] += 1
        rec['n_hits'] += c
        rec['blob_shas'].append(sha)

    with io.open(os.path.join(OUTDIR, 'history_blob_hits.json'), 'w',
                 encoding='utf-8', newline='\n') as f:
        json.dump({'n_blobs_total': len(blobs), 'n_blobs_read': n_read,
                   'n_non_utf8_skipped': n_nonutf8,
                   'n_hit_blobs': len(hits), 'n_hit_paths': len(by_path),
                   'by_path': by_path}, f, ensure_ascii=False, indent=1)
    with io.open(os.path.join(OUTDIR, 'history_hit_paths.txt'), 'w',
                 encoding='utf-8', newline='\n') as f:
        for p in sorted(by_path):
            f.write(p + '\n')
    print('命中文件 %d 个 → %s' % (len(by_path), OUTDIR))
    for p in sorted(by_path)[:200]:
        print('  %-90s blobs=%d hits=%d' % (p[:90], by_path[p]['n_hit_blobs'],
                                           by_path[p]['n_hits']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
