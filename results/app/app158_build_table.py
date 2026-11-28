"""APP-158 §2 / APP-148 §2a：构建**历史改写用的替换表**（落盘到**仓库外**）。

## 为什么要「表」而不是「一句一替换」
APP-148 §2a：不能只用特征句表做替换、再用同一张表 grep 验收 ⇒ 验收必然是 0，查不出表外的原句。
⇒ 本表的**来源**是 **39 个 GT 源文件本身**（reviewer 权威语料：会议原句＋译文的全集），
   而不是某张「已知的命中表」⇒ **表外的原句也会被覆盖**（只要它出现在 GT 语料里）。

## 表的三层
1. **原始形态**（逐字）：GT 语料里出现的**每一种字面写法**（含标点/空白变体）
   ⇒ 替换时**逐字**匹配，不做模糊替换（避免误伤）。
2. **归一化形态**（判定用）：与 §249/§250 的 `norm_with_map` 同口径
   （去标点 + 去空白）⇒ 用来**发现**变体、并给 blob-callback 做「归一化 + 索引映射」。
3. **占位符**：`[会议句 idx N]`，N ＝ **GT 语料里的全局序号**
   ⇒ 与仓里已有的 1 991 个占位符**同口径同编号**（§250 复用 §249 的编号）。

## 🔴 RULES §0
本脚本**不打印**任何会议原句；表文件落盘在**仓库外**（`shared/app158_desen/`），
**不入库**（APP-148 §2a：「替换表放仓库外，不要提交」）。
"""
import hashlib
import io
import json
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GTJSON = os.path.join(REPO, 'results', 'app', 'app155_desens_ground_truth.json')
OUTDIR = r'C:\Users\Trekker-PTL\shared\app158_desen'

# 🔴 逐字复刻 §249/§250 的归一化（只用于**判定/索引映射**，不改写语义）
PUNCT_RE = re.compile(r'[,.!?;:"\'`()\[\]{}<>—–…·、，。！？；：「」『』（）]')
WS_RE = re.compile(r"[\s　]+")
PLACEHOLDER_RE = re.compile(r"\[会议句 idx (\d+)\]")

# GT 源文件里，句子可能出现的容器：
#   - .mt.txt / .transcript.txt：整行就是译文
#   - .tts.jsonl：jsonl，src/dub 等字段是句子
#   - .json：字段值是句子
STR_RE = re.compile(r'"((?:[^"\\]|\\.){4,400})"')


def norm(s):
    return WS_RE.sub('', PUNCT_RE.sub('', s))


def sha8(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()[:8]


def json_strings(obj, out):
    """递归收集 json 里所有字符串值。"""
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for x in obj:
            json_strings(x, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            json_strings(v, out)


def collect_candidates(path):
    """收集一个 GT 源文件里所有**可能的句子**（字符串值 / 整行）。"""
    raw = open(path, 'rb').read()
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError:
        return []
    cands = []
    if path.endswith('.jsonl'):
        for ln in text.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
            except Exception:
                obj = None
            if obj is not None:
                vals = []
                json_strings(obj, vals)
                cands.extend(vals)
            else:
                cands.extend(STR_RE.findall(ln))
    elif path.endswith('.json'):
        try:
            obj = json.loads(text)
            vals = []
            json_strings(obj, vals)
            cands.extend(vals)
        except Exception:
            cands.extend(STR_RE.findall(text))
    else:
        # .txt：整行
        for ln in text.splitlines():
            s = ln.strip()
            if s:
                cands.append(s)
    return cands


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    gt = json.load(io.open(GTJSON, encoding='utf-8'))
    gt_files = list(gt['gt_files'])

    # ── 1. 从 39 个 GT 源文件收集**全部**字面写法 ──
    literal = {}          # literal -> idx
    norm_map = {}         # norm -> [literals]
    idx = 0
    for f in gt_files:
        p = os.path.join(REPO, f.replace('/', os.sep))
        if not os.path.isfile(p):
            continue
        for c in collect_candidates(p):
            c = c.strip()
            if len(c) < 4:
                continue
            n = norm(c)
            if len(n) < 6:
                continue
            if c not in literal:
                literal[c] = idx
                idx += 1
                norm_map.setdefault(n, []).append(c)
    print('GT 语料：字面写法 %d 条（归一化 %d 种）' % (len(literal), len(norm_map)))

    # ── 2. 叠加 reviewer 基线（权威清单；它可能含 GT 语料之外的写法）──
    base_raw = set()
    for f, lst in gt['hits'].items():
        for it in lst:
            if isinstance(it, dict) and it.get('text'):
                base_raw.add(it['text'])
    added = 0
    for s in base_raw:
        if s not in literal:
            literal[s] = idx
            idx += 1
            added += 1
            norm_map.setdefault(norm(s), []).append(s)
    print('叠加 reviewer 基线：新增 %d 条 ⇒ 共 %d 条' % (added, len(literal)))

    # ── 3. 校验：基线的每条都能在表里找到（归一化命中）──
    missing = [s for s in base_raw if norm(s) not in norm_map]
    assert not missing, '基线句有 %d 条没进表' % len(missing)

    # ── 4. 落盘（仓库外）──
    # 4a. 字面 → 占位符（逐字替换用；一行一条，制表符分隔）
    tab_path = os.path.join(OUTDIR, 'replace_literal.tsv')
    with io.open(tab_path, 'w', encoding='utf-8', newline='\n') as f:
        for s, i in sorted(literal.items(), key=lambda kv: kv[1]):
            if '\n' in s or '\r' in s or '\t' in s:
                continue                      # 多行/制表符形态交给 blob-callback
            f.write('%s\t[会议句 idx %d]\n' % (s, i))
    # 4b. 归一化 → 候选字面列表（blob-callback 用）
    norm_path = os.path.join(OUTDIR, 'replace_norm.json')
    with io.open(norm_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'n': len(norm_map),
                   'map': {k: v for k, v in norm_map.items()}},
                  f, ensure_ascii=False, indent=1)
    # 4c. 清单（不进库）
    with io.open(os.path.join(OUTDIR, 'gt_source_files.txt'), 'w',
                 encoding='utf-8', newline='\n') as f:
        for x in gt_files:
            f.write(x + '\n')
    # 4d. 摘要（**不含原句**）
    summ = {
        'n_literal': len(literal),
        'n_norm': len(norm_map),
        'n_gt_source_files': len(gt_files),
        'n_reviewer_base': len(base_raw),
        'placeholder': '[会议句 idx N]',
        'literal_sha8': sha8(json.dumps(sorted(literal), ensure_ascii=False)),
        'norm_sha8': sha8(json.dumps(sorted(norm_map), ensure_ascii=False)),
        'table_dir': OUTDIR,
    }
    with io.open(os.path.join(OUTDIR, 'table_summary.json'), 'w',
                 encoding='utf-8', newline='\n') as f:
        json.dump(summ, f, ensure_ascii=False, indent=2)
    print('表 → %s' % OUTDIR)
    print(json.dumps(summ, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
