# -*- coding: utf-8 -*-
"""APP-162 §2：「已被跟踪的测试输出目录用 `git rm --cached` 移出索引，并加进 .gitignore」。

只把**路径闸**判定为违规的**已被跟踪**文件移出索引：
  · `results/**` 的原始输出类（.txt/.log/.csv/.html/.patch/.diff/.err/.pid/.ogg）
  · `results/**/*_out/` 目录下的任何文件
  · 任何位置的 `*.wav` / `*.jsonl` / `.tmp*`

🔴 **只动索引，不动磁盘** ⇒ 文件内容一行未删（reviewer 可随时核对）。
🔴 `results/**` 下的 `.py`（脚本）与 `.json`/`.md`/`.png`（结论/证据）
   **保留在索引** ⇒ 保留清单写进 STATUS（APP-162 §1 要求）。
"""
import io
import json
import os
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
sys.path.insert(0, os.path.join(REPO, 'results', 'app'))
from app163_commit_guard import path_violation  # noqa: E402

GITIGNORE = os.path.join(REPO, '.gitignore')
MARK = '# ── APP-162 §2：已被跟踪的测试输出 → 移出索引（磁盘副本保留）'


def run(args, cwd=REPO):
    r = subprocess.run(args, cwd=cwd, capture_output=True)
    return r.returncode, r.stdout, r.stderr


def main():
    rc, out, err = run(['git', 'ls-files'])
    if rc != 0:
        print('[ABORT] git ls-files 失败')
        return 2
    tracked = [x.strip() for x in out.decode('utf-8', 'replace').splitlines()
               if x.strip()]

    blocked = []
    for p in tracked:
        v = path_violation(p)
        if v:
            blocked.append((p, v))

    by_ext = {}
    for p, v in blocked:
        e = os.path.splitext(p)[1].lower() or '(无扩展名)'
        by_ext[e] = by_ext.get(e, 0) + 1

    print('已跟踪文件 %d 个；路径闸判定违规 **%d** 个' % (len(tracked),
                                                        len(blocked)))
    for e, n in sorted(by_ext.items(), key=lambda kv: -kv[1]):
        print('   %-12s %d' % (e, n))

    if not blocked:
        print('无需移出索引')
        return 0

    # ── 1. 备份 .gitignore ────────────────────────────────────────
    import shutil
    import time
    bak = GITIGNORE + '.bak_app163_' + time.strftime('%Y%m%d_%H%M%S')
    shutil.copy2(GITIGNORE, bak)
    print('备份 →', bak)

    gi = io.open(GITIGNORE, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in gi else '\n'
    existing = set(x.strip().replace('\\', '/') for x in gi.splitlines())
    to_add = [p for p, _v in blocked if p.replace('\\', '/') not in existing]

    # ── 2. git rm --cached（**只动索引**）──────────────────────────
    #    🔴 移出索引的对象 = **全部 blocked**（不是只有 to_add）：
    #       to_add 只是「本次需要新增进 .gitignore 的那一部分」
    #       ⇒ 若某条已在 .gitignore 里但**仍在索引**（例如上一轮 `git reset` 过），
    #          仍必须把它移出索引，否则守卫会自我打脸。
    if blocked:
        paths = [p for p, _v in blocked]
        # 分批（≤ 200 个/批），避免命令行过长
        B = 200
        for i in range(0, len(paths), B):
            chunk = paths[i:i + B]
            rc, out, err = run(['git', 'rm', '--cached', '--quiet', '--'] + chunk)
            if rc != 0:
                print('[FAIL] git rm --cached 批次 %d 失败：%s'
                      % (i // B, err.decode('utf-8', 'replace')[:400]))
                return 3
            print('移出索引：%d 个（批次 %d）' % (len(chunk), i // B))

    # ── 3. 追加 .gitignore ────────────────────────────────────────
    if to_add:
        with io.open(GITIGNORE, 'a', encoding='utf-8', newline='') as f:
            f.write(nl + MARK + nl)
            for p in to_add:
                f.write(p.replace('\\', '/') + nl)
        print('.gitignore 追加 %d 条' % len(to_add))

    # ── 4. 复核：磁盘仍在、索引已无 ────────────────────────────────
    still_idx = []
    missing_disk = []
    for p, _v in blocked:
        rc, out, _ = run(['git', 'ls-files', '--error-unmatch', '--', p])
        if rc == 0:
            still_idx.append(p)
        if not os.path.isfile(os.path.join(REPO, p)):
            missing_disk.append(p)
    print('复核：索引中仍存在 %d 个（应 0）；磁盘缺失 %d 个（应 0）'
          % (len(still_idx), len(missing_disk)))
    if still_idx or missing_disk:
        print('[FAIL] 复核不通过：still_idx=%s missing=%s'
              % (still_idx[:5], missing_disk[:5]))
        return 4

    dst = os.path.join(REPO, 'results', 'app', 'app163_untrack_raw_outputs.json')
    with io.open(dst, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps({
            'n_tracked_before': len(tracked),
            'n_blocked': len(blocked),
            'by_ext': by_ext,
            'untracked_paths': [p for p, _v in blocked],
            'added_to_gitignore': to_add,
            'still_in_index': still_idx,
            'missing_on_disk': missing_disk,
            'note': '只移出索引，磁盘副本保留；results/ 下的 .py/.json/.md/.png 保留在索引（保留清单见 STATUS）',
        }, ensure_ascii=False, indent=2))
    print('WROTE', dst)
    print('DONE')
    return 0


if __name__ == '__main__':
    sys.exit(main())
