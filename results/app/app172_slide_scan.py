# -*- coding: utf-8 -*-
"""APP-172 §2：**独立滑窗词表**扫描器（复刻 reviewer 的口径，不复用 hook 的词表）。

## 为什么上一版扫出 0 命中（真缺陷，不是「已清理干净」）

上一版 `app172_scan_lib.py` 用的是 hook 自己的 `meeting_phrases.txt`
⇒ **词表与被检口径同源** ⇒ 命中集合必然与 hook 一致 ⇒ **零鉴别力**。

reviewer 的口径（APP-172 §0 第 3 条）：
  「SPE MiniMax 参考、R2T2 转写、MT 参考译文、Q3 视频转写；
    **中文 12 字窗、英文 6 词组**，已去掉公开评测集重合」

🔴 **关键差别**：hook 的词表是**按句切**（`SENT_SPLIT` 分句后再取片段）
⇒ 一个句子里**非句界位置**的 12 字连续汉字片段**根本不在词表里**
⇒ 短片段（6–7 词 / 13 字）**系统性漏检**。
reviewer 用的是**滑窗**（滑动窗口）⇒ 每个位置都覆盖。

本脚本：
  ① 语料源＝`corpus_meta.json` 列的 **42 个 SPE/QGS 参考转写与译文**
     （缺 8 个已被改写抹掉的 ⇒ 从**改写前 clone** 只读取回，见 `--with-clone`）；
  ② 从每个语料源抽**全部文本字段**；
  ③ **滑窗**生成键：中文连续 12 汉字 / 英文连续 6 词（**滑动 1 字 / 1 词**）；
  ④ 归一（`letters()`）后与被检文本做**子串**匹配；
  ⑤ 扫 git HEAD 整棵树。

用法：
    python results/app/app172_slide_scan.py --scan-tree [--json-out X]
    python results/app/app172_slide_scan.py --scan-file <path>
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys

HOME = r'C:\Users\Trekker-PTL'
REPO = os.path.join(HOME, 'confucius4-openvino')
META = os.path.join(HOME, 'shared', 'app161_desen', 'corpus_meta.json')
#: 改写前的 clone（只**读取**已被改写抹掉的源文件，不落进工作树、不进任何仓库）
OLD_CLONE = os.path.join(HOME, 'app161_rewrite_clone')
OLD_REV = '33dfe034'

CJK_RE = re.compile(r'[\u4e00-\u9fff]')
WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\u2019\-]*")
MIN_CJK = 12
MIN_WORDS = 6
MIN_LEN = 8

SKIP_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.wav', '.zip', '.pyc', '.pdf',
            '.ico', '.woff', '.woff2', '.ttf', '.onnx', '.bin', '.mp4',
            '.ogg', '.mp3', '.flac', '.pdb', '.tar', '.gz', '.tgz', '.7z',
            '.exe', '.dll', '.pyd', '.so', '.pt', '.pth', '.safetensors',
            '.ir', '.xml', '.whl', '.jar', '.pkl', '.joblib')


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def slide_keys(text):
    """滑窗生成键：中文连续 12 汉字 / 英文连续 6 词（滑动 1 单位）。"""
    got = set()
    # 中文：滑窗，步长 1 字
    for i in range(len(text) - MIN_CJK + 1):
        seg = text[i:i + MIN_CJK]
        if all(CJK_RE.match(c) for c in seg):
            got.add(seg)
    # 英文：滑窗，步长 1 词
    words = WORD_RE.findall(text)
    for i in range(0, max(0, len(words) - MIN_WORDS + 1)):
        got.add(' '.join(words[i:i + MIN_WORDS]))
    return got


def texts_from(path):
    """从一个语料源文件里取全部**文本**字段。"""
    if not os.path.isfile(path):
        return []
    out = []
    if path.lower().endswith('.jsonl'):
        with io.open(path, encoding='utf-8', errors='replace') as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    d = json.loads(ln)
                except Exception:
                    continue
                for k, v in d.items():
                    if isinstance(v, str) and k in ('text', 'src', 'tgt',
                                                    'transcript', 'mt',
                                                    'translation', 'asr'):
                        out.append(v)
    else:
        with io.open(path, encoding='utf-8', errors='replace') as f:
            out.extend(f.readlines())
    return out


#: 🔴 改写时被抹掉的**工作树副本**（`corpus_meta.json` 里有 8 个源文件
#: 在工作树里已不存在）⇒ 只读这个目录把它取回来。
REMOVED_WT = os.path.join(HOME, 'shared', 'app161_desen', 'removed_worktree')

#: 🔴🔴 **CLI 日志文件要从语料里排除**（真缺陷，见下）。
#: `removed_worktree` 下有 3 个 `*_cli_output.txt`（`app332_v23_cli_output.txt`
#: / `app337_r1_partial_output.txt` / `app337_v23_cli_rerun_output.txt`）
#: 是**应用运行日志**（stderr + 告警 + 环境信息），不是会议转写 ⇒
#: 把它们当语料 ⇒ 词表里混进
#:   · `beavailableandonlytokenizersconfiguration`（transformers 告警）
#:   · `realtekraudiohostapimmech`（音频设备名）
#:   · `cuserstrekkerptlappdatalocalconfucius`（本地路径）
#: ⇒ **97 个路径误报**（真片段被淹没）。
#: ⇒ 只保留**真正的会议转写/译文**（`transcript` / `subtitles` / `chain10min` /
#:    `minimvp` / `_out.txt` 等，**内容以会议句开头**）。
CLI_LOG_NAMES = {
    'results/app/app332_v23_cli_output.txt',
    'results/app/app337_r1_partial_output.txt',
    'results/app/app337_v23_cli_rerun_output.txt',
}


def load_corpus_texts(with_clone=True):
    """返回 {相对路径: [文本, ...]} 与 (n_missing, missing_list)。

    三级取源（都不落进工作树、不进任何仓库）：
      ① 当前工作树；
      ② 改写前 clone（`app161_rewrite_clone`，rev `33dfe034`）；
      ③ 改写时的**移除工作树**副本（`shared/app161_desen/removed_worktree`）。
    """
    meta = json.load(io.open(META, encoding='utf-8'))
    out = {}
    missing = []
    corpus_meta_files = set(meta['per_file'])
    for rel in meta['per_file']:
        p = os.path.join(REPO, rel.replace('/', os.sep))
        if not os.path.isfile(p):
            p = os.path.join(REMOVED_WT, rel.replace('/', os.sep))
        if not os.path.isfile(p) and with_clone:
            p = _from_old_clone(rel)
        if not os.path.isfile(p):
            missing.append(rel)
            continue
        t = texts_from(p)
        if t:
            out[rel] = t

    # ── 追加：**语料元数据里没有、但也是 SPE/QGS/R2T2 转写**的文件 ──
    #   （removed_worktree 下的会议转写/译文；**CLI 运行日志排除**）
    if os.path.isdir(REMOVED_WT):
        for root, _dirs, files in os.walk(REMOVED_WT):
            for fn in files:
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, REMOVED_WT).replace(os.sep, '/')
                if rel in CLI_LOG_NAMES:
                    continue
                rel = 'REMOVED_WT/' + rel
                if rel in out:
                    continue
                t = texts_from(full)
                if t:
                    out[rel] = t

    # ── 追加：**MT 参考译文**（reviewer 词表里的「MT 参考译文」一项）──
    #   工作树里有大量 `*.mt.txt`（10 语种 MT 参考译文）⇒ 它们是
    #   **中文译文**语料的主要来源 ⇒ hook 的词表里**没有**它们
    #   （hook 的语料是 SPE/QGS 英文转写 + 少量中文参考译文）⇒
    #   ⇒ **中文短片段系统性漏检**。
    for root, _dirs, files in os.walk(REPO):
        if '.git' in root.replace('\\', '/').split('/'):
            continue
        for fn in files:
            if not fn.endswith('.mt.txt'):
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, REPO).replace(os.sep, '/')
            if rel in out or rel in corpus_meta_files:
                continue
            t = texts_from(full)
            if t:
                out['MT/' + rel] = t
    return out, missing


def _from_old_clone(rel):
    """从改写前的 clone 取回被抹掉的文件（**只读**，不落盘）。"""
    if not os.path.isdir(OLD_CLONE):
        return ''
    # 直接在 clone 的工作树里找（当时还没被改写抹掉）
    p = os.path.join(OLD_CLONE, rel.replace('/', os.sep))
    if os.path.isfile(p):
        return p
    # 退路：从 clone 的 git 对象里取
    try:
        r = subprocess.run(['git', 'show', '%s:%s' % (OLD_REV, rel)],
                           cwd=OLD_CLONE, capture_output=True)
        if r.returncode == 0:
            tmp = os.path.join(os.environ.get('TEMP', HOME),
                               '_app172_src_%d.txt' % abs(hash(rel)))
            with io.open(tmp, 'wb') as f:
                f.write(r.stdout)
            return tmp
    except Exception:
        pass
    return ''


def build_keys(corpus):
    keys = set()
    for rel, texts in corpus.items():
        for t in texts:
            for k in slide_keys(t):
                lk = letters(k)
                if len(lk) >= MIN_LEN:
                    keys.add(lk)
    return keys


def scan_text(text, keys):
    hits = []
    for lineno, line in enumerate(text.split('\n'), 1):
        ll = letters(line)
        if len(ll) < MIN_LEN:
            continue
        for lk in keys:
            if lk in ll:
                hits.append({'line': lineno, 'key_len': len(lk),
                             'key': lk[:120]})
    return hits


def scan_bytes(data, keys):
    if b'\0' in data[:8192]:
        return []
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        return []
    return scan_text(text, keys)


def git_ls_files():
    r = subprocess.run(['git', 'ls-files'], cwd=REPO, capture_output=True)
    return [x for x in r.stdout.decode('utf-8', 'replace').split('\n') if x]


def scan_tree(keys, only=None):
    files = git_ls_files()
    path_hits = []
    n_scan = 0
    for rel in files:
        if only and not any(rel.startswith(o) for o in only):
            continue
        ext = os.path.splitext(rel)[1].lower()
        if ext in SKIP_EXT:
            continue
        full = os.path.join(REPO, rel.replace('/', os.sep))
        if not os.path.isfile(full):
            continue
        try:
            data = open(full, 'rb').read()
        except Exception:
            continue
        n_scan += 1
        hits = scan_bytes(data, keys)
        if hits:
            path_hits.append({'path': rel, 'n_hits': len(hits),
                              'hits': hits[:20]})
    return {'n_files_total': len(files), 'n_files_scanned': n_scan,
            'n_hit_paths': len(path_hits), 'path_hits': path_hits}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scan-tree', action='store_true')
    ap.add_argument('--scan-file', default='')
    ap.add_argument('--json-out', default='')
    ap.add_argument('--only', default='')
    a = ap.parse_args()

    corpus, missing = load_corpus_texts()
    keys = build_keys(corpus)
    print('[app172_slide] 语料源 %d 个（缺 %d 个）⇒ 滑窗键 %d 条'
          % (len(corpus), len(missing), len(keys)))
    if missing:
        print('[app172_slide] 缺失: %s' % ', '.join(missing))

    if a.scan_file:
        data = open(a.scan_file, 'rb').read()
        hits = scan_bytes(data, keys)
        print('[app172_slide] %s ⇒ %d 命中' % (a.scan_file, len(hits)))
        for h in hits:
            print('   line %d (len %d) %s' % (h['line'], h['key_len'], h['key']))
        return

    if a.scan_tree:
        only = [x for x in a.only.split(',') if x] or None
        res = scan_tree(keys, only=only)
        res['n_corpus_files'] = len(corpus)
        res['n_corpus_missing'] = len(missing)
        res['n_keys'] = len(keys)
        print('[app172_slide] 树：%d 跟踪 / %d 实扫 / 命中路径 %d'
              % (res['n_files_total'], res['n_files_scanned'],
                 res['n_hit_paths']))
        for ph in res['path_hits']:
            print('  [HIT] %s (%d)' % (ph['path'], ph['n_hits']))
            for h in ph['hits']:
                print('      line %d len=%d %s'
                      % (h['line'], h['key_len'], h['key']))
        if a.json_out:
            with io.open(a.json_out, 'w', encoding='utf-8', newline='\n') as f:
                f.write(json.dumps(res, ensure_ascii=False, indent=2))
            print('[app172_slide] 证据已写 %s' % a.json_out)


if __name__ == '__main__':
    main()
