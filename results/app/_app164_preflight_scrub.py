# -*- coding: utf-8 -*-
"""APP-164 §2 —— **改写前的干跑体检**（批量 `cat-file --batch` 单进程流式读）。

🔴 目的：验证「计数命中 ⇒ 脱敏能清零」在**全部目标路径的全部历史 blob** 上成立。
   🔴 2026-12-01 修的两处真缺陷：
      ① `scrub_text` 对解析失败的 `.json` 直接不脱敏（计数却命中）；
      ② `scrub_json_values` 用全局 `replace` 逐值改写 ⇒ 嵌套值被切碎 ⇒
         整份文件放弃脱敏。
      本体检就是抓这类「口径不一致」的判据（改前：2 个路径有残余；改后：0）。

🔴 RULES §0：只报路径 / 条数 / 口径，不抄句子。
"""
import io
import json
import os
import subprocess
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
LIB = os.path.join(REPO, 'results', 'app')
sys.path.insert(0, LIB)
import _app164_match_lib as M   # noqa: E402

ALLOW_FILE = os.path.join(LIB, 'app164_scrub_paths.json')
OUT = os.path.join(LIB, 'app164_preflight_scrub.json')
CLONE = r'C:\Users\Trekker-PTL\app164_rewrite_clone'


def main():
    allow = set(json.load(io.open(ALLOW_FILE, encoding='utf-8')))
    keys = M.all_keys()
    t0 = time.time()

    # 一次 rev-list ⇒ 目标路径 → blob sha 集合
    out = subprocess.run(['git', '-C', CLONE, 'rev-list', '--objects', '--all'],
                         capture_output=True).stdout.decode('utf-8', 'replace')
    by_path = {}
    for ln in out.splitlines():
        parts = ln.split(' ', 1)
        if len(parts) != 2:
            continue
        sha, path = parts[0], parts[1].strip()
        if path in allow:
            by_path.setdefault(path, set()).add(sha)
    all_shas = sorted({s for v in by_path.values() for s in v})
    print('目标路径 %d 个；待测 blob %d 个（rev-list %.1fs）'
          % (len(by_path), len(all_shas), time.time() - t0), flush=True)

    # 批量读 blob（单进程流式）
    pr = subprocess.Popen(['git', '-C', CLONE, 'cat-file', '--batch'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    sha2paths = {}
    for path, shas in by_path.items():
        for s in shas:
            sha2paths.setdefault(s, []).append(path)

    n_blobs = 0
    n_bad = 0
    rows = []
    for sha in all_shas:
        pr.stdin.write((sha + '\n').encode())
        pr.stdin.flush()
        header = pr.stdout.readline().decode('utf-8', 'replace').split()
        if len(header) < 3 or header[1] != 'blob':
            pr.stdout.readline()
            continue
        size = int(header[2])
        data = pr.stdout.read(size)
        pr.stdout.read(1)   # 末尾换行
        n_blobs += 1
        if b'\0' in data[:8192]:
            continue
        try:
            text = data.decode('utf-8')
        except UnicodeDecodeError:
            continue
        for path in sha2paths.get(sha, []):
            n, _tot = M.count_hits_text(text, path, keys)
            if not n:
                continue
            new, done = M.scrub_text(text, keys=keys, path=path)
            n2, _t2 = M.count_hits_text(new, path, keys)
            if n2:
                n_bad += 1
                rows.append({'path': path, 'sha': sha[:12], 'hits_before': n,
                             'hits_after': n2, 'n_replaced': len(done)})
                print('  ⚠ %-70s sha=%s before=%d after=%d'
                      % (path, sha[:10], n, n2), flush=True)
    try:
        pr.stdin.close()
        pr.wait(timeout=30)
    except Exception:
        pr.kill()

    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'clone': CLONE,
        'n_paths_allowed': len(allow),
        'n_paths_with_blobs': len(by_path),
        'n_blobs_tested': n_blobs,
        'n_bad_blobs': n_bad,
        'bad': rows,
        'elapsed_s': round(time.time() - t0, 1),
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('体检完成：测 %d 个 blob；有残余 %d 个（%.1fs）'
          % (n_blobs, n_bad, time.time() - t0))
    print('VERDICT:', 'PASS（计数命中 ⇒ 脱敏清零，口径一致）' if n_bad == 0
          else 'FAIL（有残余 ⇒ 改写后仍会留命中）')
    return 0 if n_bad == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
