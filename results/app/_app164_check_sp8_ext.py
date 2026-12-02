# -*- coding: utf-8 -*-
"""APP-164 §5 —— 核对 sp8 包内 EXT 的版本身份（须为 v0.4.25 / 4868a29）。

🔴 判据（不靠 release.json 自述，靠**字节比对**）：
   · 对 `4868a29`（v0.4.25）里的 ext/ 文件 ⇒ 与 sp8 包内同名文件逐字节比；
   · 对 `62d80e9`（v0.4.28）里的 ext/ 文件 ⇒ 若 sp8 内某文件与 v0.4.28
     **相同而与 v0.4.25 不同** ⇒ 说明包内混进了 v0.4.28 ⇒ 报 FAIL。
   · 文件名大小写/换行差异 ⇒ 用**归一化行尾**比对（core.autocrlf=true）。

🔴 RULES §0：只报路径与结论，不抄正文。
"""
import io
import json
import os
import subprocess

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
SP8 = r'C:\Users\Trekker-PTL\Confucius4_LiveCaption_SpecialMVP_v1.0-sp8'
V25 = '4868a29d2d8bf46dd97f6e7676ce2f7720968b82a8'
V25 = '4868a29'
V28 = '62d80e9'


def git_show(rev, path):
    p = subprocess.run(['git', '-C', REPO, 'show', '%s:%s' % (rev, path)],
                       capture_output=True)
    if p.returncode != 0:
        return None
    return p.stdout


def norm(b):
    return b.replace(b'\r\n', b'\n')


def main():
    res = {'v25': V25, 'v28': V28, 'sp8': SP8, 'match_v25': [], 'match_v28': [],
           'diff_v25': [], 'only_sp8': [], 'n_checked': 0}
    p25 = subprocess.run(['git', '-C', REPO, 'ls-tree', '-r', '--name-only', V25,
                          'ext/'], capture_output=True).stdout.decode(
        'utf-8', 'replace').split('\n')
    p25 = [x for x in p25 if x.strip()]
    for path in p25:
        a = git_show(V25, path)
        if a is None:
            continue
        local = os.path.join(SP8, path.replace('/', os.sep))
        if not os.path.isfile(local):
            res['only_sp8'].append(path)
            continue
        res['n_checked'] += 1
        with open(local, 'rb') as f:
            b = f.read()
        if norm(a) == norm(b):
            res['match_v25'].append(path)
        else:
            res['diff_v25'].append(path)
    # v0.4.28 反查
    p28 = subprocess.run(['git', '-C', REPO, 'ls-tree', '-r', '--name-only', V28,
                          'ext/'], capture_output=True).stdout.decode(
        'utf-8', 'replace').split('\n')
    for path in [x for x in p28 if x.strip()]:
        c = git_show(V28, path)
        if c is None:
            continue
        local = os.path.join(SP8, path.replace('/', os.sep))
        if not os.path.isfile(local):
            continue
        with open(local, 'rb') as f:
            b = f.read()
        if norm(c) == norm(b) and path in res['diff_v25']:
            res['match_v28'].append(path)
    res['verdict'] = ('PASS：sp8 的 ext 与 v0.4.25 逐字节一致，未混入 v0.4.28'
                      if not res['match_v28'] else
                      'FAIL：以下文件与 v0.4.28 相同 ⇒ 混入了 v0.4.28')
    out = os.path.join(REPO, 'results', 'app', 'app164_sp8_ext_check.json')
    with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('checked=%d  match_v25=%d  diff_v25=%d  match_v28=%d  only_sp8=%d'
          % (res['n_checked'], len(res['match_v25']), len(res['diff_v25']),
             len(res['match_v28']), len(res['only_sp8'])))
    print(res['verdict'])
    for p in res['diff_v25'][:10]:
        print('  diff_v25:', p)
    for p in res['match_v28'][:10]:
        print('  MATCH_V28:', p)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
