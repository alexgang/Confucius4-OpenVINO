"""APP-158 §2 / APP-148 §2a / APP-155 / APP-156 §3：**历史改写的范围分类**（只读分析）。

产出两份清单（落盘到**仓库外** `shared/app158_desen/`）：
  1. `invert_paths.txt` —— **纯转写/译文文件** ⇒ 整份从历史里删掉（`--invert-paths`）；
  2. `replace_text.txt` —— 其余含原句的文件 ⇒ 正文里的原句用占位符替换。

分类判据（**可复算**，不是"我觉得像"）：
  - 句子集合 ＝ reviewer 权威基线（`app155_desens_ground_truth.json` 的 `hits`，85 条去重）；
  - 归一化 ＝ §249 的 `norm_with_map` 同口径（去标点 + 去空白），**只用于判定**，
    实际替换用**原文形态**（逐字）⇒ 与 §250 已落盘的占位符同口径；
  - 「纯转写/译文文件」＝ 该文件**整份内容**都是会议句/译文行
    ⇒ 判据：把会议句行删掉后，剩余非空行数 == 0（或只剩时间戳/序号这类结构行）。
  - 判定失败 ⇒ 一律进 `replace_text`（保守：只替换句子，不删文件）。

🔴 RULES §0：**本文件不写任何会议原句** ⇒ 清单里只写路径 + 计数 + sha8。
"""
import io
import json
import os
import re
import hashlib

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GTJSON = os.path.join(REPO, 'results', 'app', 'app155_desens_ground_truth.json')
OUTDIR = r'C:\Users\Trekker-PLT\shared'
OUTDIR = r'C:\Users\Trekker-PTL\shared\app158_desen'
os.makedirs(OUTDIR, exist_ok=True)

# 🔴 逐字复刻 §249/§250 的归一化（只用于判定，不用于改写）
PUNCT_RE = re.compile(r'[,.!?;:"\'`()\[\]{}<>—–…·、，。！？；：「」『』（）]')
WS_RE = re.compile(r"[\s　]+")


def norm(s):
    return WS_RE.sub('', PUNCT_RE.sub('', s))


def sha8(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()[:8]


def main():
    gt = json.load(io.open(GTJSON, encoding='utf-8'))
    base_raw = set()
    for f, lst in gt['hits'].items():
        for it in lst:
            if isinstance(it, dict) and it.get('text'):
                base_raw.add(it['text'])
    base_norm = {}
    for s in base_raw:
        base_norm.setdefault(norm(s), []).append(s)
    print('权威基线：原文 %d 条 → 归一化 %d 条' % (len(base_raw), len(base_norm)))

    gt_files = list(gt['gt_files'])
    hit_files = [f for f in gt['hits'] if f not in set(gt_files)]
    all_files = sorted(set(gt_files) | set(hit_files))
    print('待处理文件：GT 源 %d ＋ 其它命中 %d ＝ %d' %
          (len(gt_files), len(hit_files), len(all_files)))

    # ── 逐文件判定：命中句 + 是否「纯转写/译文」 ──
    invert, replace = [], []
    detail = []
    for f in all_files:
        p = os.path.join(REPO, f.replace('/', os.sep))
        if not os.path.isfile(p):
            detail.append({'file': f, 'exists': False})
            continue
        raw = open(p, 'rb').read()
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            detail.append({'file': f, 'exists': True, 'binary': True,
                           'size': len(raw), 'sha8': sha8(f)})
            replace.append(f)
            continue
        lines = text.splitlines()
        hit_lines = set()
        for i, ln in enumerate(lines):
            n = norm(ln)
            if not n:
                continue
            if n in base_norm:
                hit_lines.add(i)
        # 「纯转写/译文」判定：非空行里，命中行占绝大多数，且剩下的行是结构行
        nonempty = [i for i, ln in enumerate(lines) if ln.strip()]
        others = [i for i in nonempty if i not in hit_lines]
        # 结构行 = 只有时间戳/序号/数字/标点的行
        struct_re = re.compile(r'^[\s\d:.,\-–—()\[\]/|]+$')
        structural = all(struct_re.match(lines[i].strip()) or
                         not norm(lines[i]) for i in others)
        pure = bool(nonempty) and (not others or structural)
        rec = {'file': f, 'exists': True, 'size': len(raw), 'sha8': sha8(f),
               'n_lines': len(lines), 'n_hit_lines': len(hit_lines),
               'n_other_lines': len(others), 'pure_transcript': pure,
               'is_gt_source': f in set(gt_files)}
        detail.append(rec)
        if pure:
            invert.append(f)
        else:
            replace.append(f)

    print('纯转写/译文（--invert-paths 整份删）：%d 个' % len(invert))
    print('其余（正文替换原句）：%d 个' % len(replace))

    with io.open(os.path.join(OUTDIR, 'invert_paths.txt'), 'w',
                 encoding='utf-8', newline='\n') as f:
        for x in invert:
            f.write(x + '\n')
    with io.open(os.path.join(OUTDIR, 'replace_scope.txt'), 'w',
                 encoding='utf-8', newline='\n') as f:
        for x in replace:
            f.write(x + '\n')
    with io.open(os.path.join(OUTDIR, 'scope_detail.json'), 'w',
                 encoding='utf-8', newline='\n') as f:
        json.dump({'n_base_raw': len(base_raw), 'n_base_norm': len(base_norm),
                   'n_gt_source': len(gt_files), 'n_hit_other': len(hit_files),
                   'invert': invert, 'replace': replace, 'detail': detail},
                  f, ensure_ascii=False, indent=2)
    # 🔴 语料本身也**落盘到仓库外**（替换表不入库，APP-148 §2a）
    with io.open(os.path.join(OUTDIR, 'base_sentences.txt'), 'w',
                 encoding='utf-8', newline='\n') as f:
        for s in sorted(base_raw):
            f.write(s.replace('\n', '\\n') + '\n')
    print('清单 → %s' % OUTDIR)
    for x in invert:
        print('  INVERT %s' % x)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
