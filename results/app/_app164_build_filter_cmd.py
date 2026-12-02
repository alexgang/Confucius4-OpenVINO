# -*- coding: utf-8 -*-
"""APP-164 §2 —— 生成 filter-repo 的完整命令行（DEL 用 --invert-paths，REP 就地脱敏）。

🔴 两条腿（与 APP-161/162 §1 的做法一致）：
   ① **DEL**（19 个纯原始输出：hook 路径闸判违规的 `results/**` 转写/输出类）
      ⇒ `--path X --path Y ... --invert-paths` ⇒ **整份文件从历史里消失**
      （不只是内容脱敏 ⇒ 文件在历史里也不存在 ⇒ 满足「被抹掉的路径在全部历史上都不存在」）。
   ② **REP**（74 个结论/证据/脚本/STATUS/README）
      ⇒ `--file-info-callback` **就地脱敏**（内容换成占位符，文件保留）
      ⇒ 因为这些文件是**结论与证据**，删掉会丢失交付物证据。

🔴 为什么不用「全部 93 个都就地脱敏」：那样 GT 文件在历史里**仍存在**（只是内容变了）
   ⇒ APP-161/162 的验收「被抹掉的路径在全部历史上都不存在」不成立。
   🔴 为什么不用「全部都 invert-paths」：会删掉 STATUS/证据/产品代码
   ⇒ **产品代码（live_caption/、README.md、status/）零改动**这条验收会 FAIL。

🔴 RULES §0：只报路径，不抄句子。
"""
import io
import json
import os

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
LIB = os.path.join(REPO, 'results', 'app')

DEL_FILE = os.path.join(LIB, 'app164_invert_paths.json')
REP_FILE = os.path.join(LIB, 'app164_scrub_only_paths.json')
OUT = os.path.join(LIB, 'app164_filter_cmd.json')

CB_FILEINFO = os.path.join(LIB, '_app164_fileinfo_callback.py')
CB_COMMIT = os.path.join(LIB, '_app164_commit_callback.py')
# file-info 回调读的白名单必须是 **REP** 名单（DEL 由 invert-paths 负责）
CB_ALLOW = os.path.join(LIB, 'app164_scrub_only_paths.json')


def main():
    dele = json.load(io.open(DEL_FILE, encoding='utf-8'))
    rep = json.load(io.open(REP_FILE, encoding='utf-8'))
    cmd = ['git', 'filter-repo', '--force']
    for p in dele:
        cmd += ['--path', p]
    cmd.append('--invert-paths')
    cmd += ['--file-info-callback', CB_FILEINFO]
    cmd += ['--commit-callback', CB_COMMIT]
    res = {
        'at': __import__('time').strftime('%Y-%m-%d %H:%M:%S'),
        'n_del_invert': len(dele),
        'n_rep_scrub': len(rep),
        'del_paths': dele,
        'rep_paths': rep,
        'cmd': cmd,
        'cmd_line': ' '.join(cmd),
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('DEL(invert-paths)=%d  REP(scrub)=%d' % (len(dele), len(rep)))
    print('cmd 行数=%d' % len(cmd))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
