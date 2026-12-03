"""build_release.py — 从**仓库**生成 EXT 发行态（APP-153 §4 ＋ APP-156 §2）。

reviewer 要求（APP-153 §4）：
「按发行流程改写成 release=true、只保留 tabCapture；白名单加一条
「manifest.liveDub.release == true」。」
APP-156 §2 追加：「打包用仓库里的发行构建脚本（`release/build_release.py`）生成。
**不要只改包里的副本**。」

用法（`--out` = 目标发行包里 `ext/` 的目录）：
    python release/build_release.py --out C:\\path\\to\\pkg\\ext

做三件事：
  1. 复制 `ext/`（桥接）→ `<out>/bridge/`；
  2. 复制 `extension/`（插件）→ `<out>/extension/`，并把 `manifest.json` 的
     `liveDub.release` 改写为 **true**、`captureModes` 收敛为 **['tabCapture']**
     （EXT-031③：release=true ⇒ 禁用整机 getDisplayMedia 回退）；
  3. 写 `<out>/release.json` = `{"release": true}`。

开发目录里 `extension/manifest.json` **保持 release=false**（EXT-031③）⇒
本脚本是**唯一**把它变成 true 的地方 ⇒ 发行包与开发目录不会混淆。
"""
import argparse
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
EXT_SRC = os.path.join(REPO, 'ext')
EXTENSION_SRC = os.path.join(REPO, 'extension')
# 🔴 APP-161 §2a：发行件**从提交内容生成**（`git show`），不从工作树拷。
#   原因（实测）：工作树里的 ext/extension 是 **CRLF**，而提交内容是 **LF**
#   （`.gitattributes` 已声明 `text eol=lf`）⇒ 发行包里带的是 CRLF 副本
#   ⇒ 与提交内容逐字节不同 ⇒ 「包内文件 == 提交内容」的核对必然失败。
#   ⇒ 改成 `git show <ref>:<path>` ⇒ 发行件**逐字节等于提交内容**。
GIT_REF = os.environ.get('EXT_RELEASE_REF', 'HEAD')


def _read(p):
    with io.open(p, 'r', encoding='utf-8', newline='') as f:
        return f.read()


def _write(p, text):
    data = text.encode('utf-8')
    tmp = p + '.tmp_build_release'
    with io.open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, p)
    assert open(p, 'rb').read() == data, '写后逐字节复核失败：%s' % p


def _git_show(rel):
    """取某路径在 `GIT_REF` 的**提交内容**（bytes）；不存在则返回 None。"""
    r = subprocess.run(['git', '-C', REPO, 'show', '%s:%s' % (GIT_REF, rel)],
                       capture_output=True)
    if r.returncode != 0:
        return None
    return r.stdout


def _copy_tree(src, dst):
    """从**提交内容**生成目录树（不再从工作树拷）。

    🔴 只收 `git ls-tree` 列出的**被跟踪**文件 ⇒ 工作树里的临时/备份文件
       （`*.bak_*` / `__pycache__` / 未跟踪的新文件）**不会**进发行包。
    """
    r = subprocess.run(['git', '-C', REPO, 'ls-tree', '-r', '--name-only',
                        GIT_REF, '--', src], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit('git ls-tree 失败 rc=%d' % r.returncode)
    n = 0
    for rel in r.stdout.splitlines():
        rel = rel.strip()
        if not rel:
            continue
        base = os.path.basename(rel)
        if base.endswith(('.pyc', '.pyo')):
            continue
        if '.bak_' in base:
            continue
        data = _git_show(rel)
        if data is None:
            continue
        out = os.path.join(dst, os.path.relpath(rel, src))
        d = os.path.dirname(out)
        if d:
            os.makedirs(d, exist_ok=True)
        with io.open(out, 'wb') as f:
            f.write(data)
        n += 1
    print('[build_release] 从提交内容 %s 生成 %d 个文件（%s）'
          % (GIT_REF, n, src))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True, help='发行态 ext/ 的目标目录')
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)

    _copy_tree(EXT_SRC, os.path.join(out, 'bridge'))
    _copy_tree(EXTENSION_SRC, os.path.join(out, 'extension'))

    mf_p = os.path.join(out, 'extension', 'manifest.json')
    mf = json.loads(_read(mf_p))
    mf.setdefault('liveDub', {})['release'] = True
    mf['liveDub']['captureModes'] = ['tabCapture']
    _write(mf_p, json.dumps(mf, ensure_ascii=False, indent=2) + '\n')

    _write(os.path.join(out, 'release.json'), json.dumps({'release': True}, indent=2) + '\n')
    print('[build_release] 发行态已生成：%s' % out)
    print('[build_release] manifest.liveDub.release=true / captureModes=[tabCapture]')
    return 0


if __name__ == '__main__':
    sys.exit(main())
