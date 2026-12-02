# -*- coding: utf-8 -*-
"""APP-164 §2 —— 会议原句**判定与脱敏的同口径库**（扫描器与 filter-repo 回调共用）。

🔴 为什么要共用：**判据必须与动作同口径**。
   扫描器说「命中」而脱敏器不替 ⇒ 改写后仍命中 ⇒ 验收永远不绿（假 FAIL）；
   脱敏器乱替而扫描器不说 ⇒ 假绿。
   ⇒ 本库提供 `find_spans()`：唯一的匹配实现，两边都调它。

三个口径（全部来自**仓外**表，仓库里不含原句）：
  ① `gt`      —— `results/app/app158_idxmap.json` 的 571 条编号句（§249/§250 建的表）
                  ⇒ 占位符 `[会议句 idx N]`
  ② `corpus`  —— `shared/app161_desen/corpus_keys.json` 的 665 条**整句**（letters-only）
                  ⇒ 占位符 `[会议句]`
  ③ `frag`    —— `shared/redact/meeting_phrases.txt` 的 2209 条**片段**
                  （中文连续 12+ 汉字 / 英文连续 6+ 词；APP-164 §3 指定的粒度）
                  ⇒ 占位符 `[会议片段]`

🔴 匹配规则（与 `app158_desen_lib` 同口径，勿改）：
  · 归一化：**只保留字母/数字/下划线**并转小写（⇒ 与标点、空白、Unicode 变体无关）；
  · 词边界检查：**只对拉丁字母/数字/下划线生效**；CJK 邻居不判越界
    （否则中文句永远替换不掉 —— app158_desen_lib 的第四个真缺陷）；
  · 计数与替换：**长句优先、互不重叠**（同一段文本只被最长的那条吃掉）。

🔴 RULES §0：本库**不含**任何会议原句（全部来自外部表文件）；输出只报路径/条数/口径。
"""
import io
import json
import os
import re

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
IDXJSON = os.path.join(REPO, 'results', 'app', 'app158_idxmap.json')
CORPUS = r'C:\Users\Trekker-PTL\shared\app161_desen\corpus_keys.json'
FRAG = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'
SENT = r'C:\Users\Trekker-PTL\shared\redact\meeting_sentences.txt'

# ── 归一化 ────────────────────────────────────────────────────────────
def letters_with_map(text):
    """(只含字母数字下划线的小写串, 每个字符对应的原文下标)。"""
    out = []
    idx = []
    for i, ch in enumerate(text):
        if ch.isalnum() or ch == '_':
            out.append(ch.lower())
            idx.append(i)
    return ''.join(out), idx


def is_word_char(ch):
    """只把拉丁字母/数字/下划线当「词字符」（CJK 不算 —— app158 同口径）。"""
    return (('a' <= ch <= 'z') or ('A' <= ch <= 'Z')
            or ('0' <= ch <= '9') or ch == '_')


# ── 三套词表 ──────────────────────────────────────────────────────────
_GT = None        # [(letters, idx_no, 原归一化长度)]  长句优先
_CORPUS_DROPPED = 0   # 被识别为技术标识符而丢弃的 corpus 条数
USE_CORPUS = False     # 🔴 默认**不启用** corpus 口径（混有技术标识符 ⇒ 会改坏正文）
_CORPUS = None    # [(letters, ...)]
_FRAG = None      # [(letters, ...)]
_SENT = None      # [(letters, ...)]  整句口径（无技术标识符）

_MIN_LEN = 8      # letters-only 最短长度（低于此不参与匹配，避免噪声）
_PREFIX = 8       # 前缀筛长度（8-gram）


def _load_gt():
    global _GT
    if _GT is not None:
        return _GT
    items = []
    if os.path.isfile(IDXJSON):
        d = json.load(io.open(IDXJSON, encoding='utf-8'))
        for k, v in d.items():
            lk = ''.join(ch.lower() for ch in k if ch.isalnum() or ch == '_')
            if len(lk) >= _MIN_LEN:
                items.append((lk, int(v)))
    items.sort(key=lambda x: (-len(x[0]), x[1]))
    _GT = items
    return _GT


def _load_corpus():
    """`corpus_keys.json` 的 665 条（letters-only 整句）。

    🔴🔴 **本轮实测出来的判据缺陷（必须知道）**：这 665 条里**混进了技术标识符**
       —— 实测命中样例：`t_first_packet`（18 字母）、`underflow_in_sentence`、
       `t_first_chunk` ⇒ 它们是 App 自己遥测 JSONL 的**字段名**，不是会议原句
       ⇒ 若拿它当判据，会把 STATUS/文档里正常的技术词**误替换成占位符**
       （实测：`status/archive/CORRECTIONS_APP_closed_upto_20261030.md` 里
         `t_dequeue − t_submit`、`underflow_in_sentence` 都被误判 ⇒ 改坏正文）。
    ⇒ **默认不启用 corpus 口径**（`USE_CORPUS = False`）；
       会议内容由 `gt`（571 整句，reviewer 基线）＋ `frag`（2209 片段）覆盖
       —— 两者与 corpus 同源（同一批 39+3 个 SPE/QGS 参考转写与译文），
       唯独不含技术标识符。
    ⇒ 保留 `_load_corpus()`（含标识符过滤）以便复核时对照。
    """
    global _CORPUS
    if _CORPUS is not None:
        return _CORPUS
    items = []
    n_drop = 0
    if os.path.isfile(CORPUS):
        d = json.load(io.open(CORPUS, encoding='utf-8'))
        for k in d:
            if isinstance(k, str):
                lk = ''.join(ch.lower() for ch in k if ch.isalnum() or ch == '_')
                if len(lk) < _MIN_LEN:
                    continue
                if '_' in lk:          # 技术标识符 ⇒ 丢弃
                    n_drop += 1
                    continue
                items.append((lk, None))
    items.sort(key=lambda x: -len(x[0]))
    _CORPUS = items
    _CORPUS_DROPPED = n_drop
    return _CORPUS


def _load_frag():
    global _FRAG
    if _FRAG is not None:
        return _FRAG
    items = []
    if os.path.isfile(FRAG):
        with io.open(FRAG, encoding='utf-8', errors='replace') as f:
            for ln in f:
                s = ln.strip('\r\n')
                if not s.strip():
                    continue
                lk = ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')
                if len(lk) >= _MIN_LEN:
                    items.append((lk, None))
    # 去重（同一 letters 形态只留一条），长句优先
    seen = set()
    uniq = []
    for lk, _ in sorted(items, key=lambda x: -len(x[0])):
        if lk in seen:
            continue
        seen.add(lk)
        uniq.append((lk, None))
    _FRAG = uniq
    return _FRAG


def _load_sent():
    """整句口径（412 条）：从源文件重取的**整句**⇒ 自带词边界 ⇒ 无标识符。

    🔴 与 `corpus`（665 条）的区别：corpus 混进了 App 遥测字段名
       （`t_first_packet` 等）⇒ 用它会把正文里的技术词误替换成占位符
       （实测 `status/archive/CORRECTIONS_APP_closed_upto_20261030.md` 里的
         `t_dequeue − t_submit`、`underflow_in_sentence` 都被误判）；
       本表只含真正的会议整句 ⇒ 可作判据与脱敏口径。
    """
    global _SENT
    if _SENT is not None:
        return _SENT
    items = []
    if os.path.isfile(SENT):
        with io.open(SENT, encoding='utf-8', errors='replace') as f:
            for ln in f:
                s = ln.strip('\r\n')
                if not s.strip():
                    continue
                lk = ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')
                if len(lk) >= _MIN_LEN:
                    items.append((lk, None))
    seen = set()
    uniq = []
    for lk, _ in sorted(items, key=lambda x: -len(x[0])):
        if lk in seen:
            continue
        seen.add(lk)
        uniq.append((lk, None))
    _SENT = uniq
    return _SENT


def all_keys():
    """三套词表合并，长句优先；返回 [(letters, criterion, idx_no)]。

    criterion ∈ {'gt', 'corpus', 'frag'}。
    """
    out = []
    for lk, idx in _load_gt():
        out.append((lk, 'gt', idx))
    if USE_CORPUS:
        for lk, _ in _load_corpus():
            out.append((lk, 'corpus', None))
    for lk, _ in _load_sent():
        out.append((lk, 'sent', None))
    for lk, _ in _load_frag():
        out.append((lk, 'frag', None))
    out.sort(key=lambda x: (-len(x[0]), x[1]))
    return out


# ── 匹配 ──────────────────────────────────────────────────────────────
def find_spans(text, keys=None, want_criteria=None):
    """返回 [(abs_start, abs_end, criterion, idx_no)]：命中的**原文绝对坐标**（互不重叠）。

    🔴 **逐行匹配，但坐标是相对整段 `text` 的绝对下标**。
       （踩过的坑：若坐标只用「行内下标」，而调用方把整段文本当一个值处理
        （JSON 字符串值里可能含换行）⇒ 替换位置错位 ⇒ 改坏内容。）
    🔴 **逐行处理**（与 `app158_desen_lib.scrub_text` 同口径）：整段处理会跨
       `", "` 把一行里**两个相邻 JSON 字符串值**连成一句 ⇒ 改坏 JSON
       （§249 已知坑）⇒ 命中必须按行做。
    🔴 词边界：命中两端在**原文**里必须是非拉丁词字符（拉丁边界，CJK 不算越界）。
    """
    if keys is None:
        keys = all_keys()
    if want_criteria is not None:
        keys = [k for k in keys if k[1] in want_criteria]
    if not text:
        return []
    out = []
    line_start = 0
    for raw in text.splitlines(keepends=True):
        body = raw.rstrip('\r\n')
        term_len = len(raw) - len(body)
        if body:
            b, bmap = letters_with_map(body)
            n = len(b)
            if n >= _MIN_LEN:
                # 🔴 **8-gram 前缀筛**（性能）：先建本行的 8-gram 集合（O(n)），
                #    再对每条 key 做 O(1) 的前缀查表 ⇒ 把「每条 key 都全串 find」
                #    的 O(keys×n) 降成 O(keys+n)。
                #    🔴 只做**筛**，不做判定 ⇒ 命中判定仍由下面的 find+边界检查负责
                #       ⇒ 不会漏（key 的前 8 字母必然是它的 8-gram）。
                grams = set(b[j:j + _PREFIX] for j in range(n - _PREFIX + 1))
                cand = [k for k in keys if k[0][:_PREFIX] in grams]
                taken = bytearray(n)
                spans = []
                for lk, crit, idx in cand:
                    m = len(lk)
                    if m > n:
                        continue
                    pos = 0
                    while True:
                        j = b.find(lk, pos)
                        if j < 0:
                            break
                        end = j + m
                        if not any(taken[j:end]):
                            a0 = bmap[j]
                            a1 = bmap[end - 1]
                            ok_l = (a0 == 0) or (not is_word_char(body[a0 - 1]))
                            ok_r = ((a1 + 1 >= len(body))
                                    or (not is_word_char(body[a1 + 1])))
                            if ok_l and ok_r:
                                for kk in range(j, end):
                                    taken[kk] = 1
                                spans.append((a0, a1 + 1, crit, idx))
                        pos = j + 1
                for s0, s1, crit, idx in spans:
                    out.append((line_start + s0, line_start + s1, crit, idx))
        line_start += len(raw)
        del term_len
    return out


PLACEHOLDER = {
    'gt': '[会议句 idx %d]',
    'corpus': '[会议句]',
    'sent': '[会议句]',
    'frag': '[会议片段]',
}


def json_strings(obj, out):
    """收集 JSON 里全部字符串值。"""
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            json_strings(v, out)
    elif isinstance(obj, list):
        for v in obj:
            json_strings(v, out)


def _is_json_path(path):
    return bool(path) and path.lower().rstrip('/').endswith('.json')


def count_hits_text(text, path=None, keys=None, want_criteria=None):
    """**JSON 感知**的命中计数（与 §161 的「修正口径」同源）。

    · `.json` ⇒ 解析后**逐个字符串值**判定（避免跨值假阳性：两个相邻值的
      字母被拼在一起，凑出假命中 —— §161 第二个真缺陷）；
    · 其它文本 ⇒ 逐行判定。
    返回 (总数, {口径: 条数})。
    """
    if keys is None:
        keys = all_keys()
    if want_criteria is not None:
        keys = [k for k in keys if k[1] in want_criteria]
    tot = {'gt': 0, 'sent': 0, 'corpus': 0, 'frag': 0}
    n = 0
    if _is_json_path(path):
        try:
            obj = json.loads(text)
        except Exception:
            obj = None
        if obj is not None:
            vals = []
            json_strings(obj, vals)
            scope = vals
        else:
            scope = text.split('\n')
    else:
        scope = text.split('\n')
    for v in scope:
        spans = find_spans(v, keys)
        n += len(spans)
        for _a, _b, c, _i in spans:
            tot[c] += 1
    return n, tot


def scrub_json_values(text, keys=None):
    """JSON 感知替换：**逐个字符串值**脱敏，再按 JSON 转义形态回写原文。

    返回 (新文本, [(criterion, idx_no), ...])。
    🔴 回写用 `json.dumps(v)[1:-1]` 的转义形态；若原文的转义形态与
       `json.dumps` 不同（自己写的 \\uXXXX 等）⇒ 替换不上 ⇒ 返回原文本，
       由调用方回退到逐行口径。
    """
    if keys is None:
        keys = all_keys()
    try:
        obj = json.loads(text)
    except Exception:
        return text, []
    vals = []
    json_strings(obj, vals)
    done = []
    pairs = []
    seen = set()
    for v in vals:
        if v in seen:
            continue
        seen.add(v)
        spans = find_spans(v, keys)
        if not spans:
            continue
        reps = []
        for a, b, crit, idx in spans:
            while b > a and v[b - 1].isspace():
                b -= 1
            while a < b and v[a].isspace():
                a += 1
            if a >= b:
                continue
            reps.append((a, b, crit, idx))
        if not reps:
            continue
        nv = v
        for a, b, crit, idx in reversed(reps):
            ph = (PLACEHOLDER['gt'] % idx) if (crit == 'gt' and idx is not None) \
                else PLACEHOLDER[crit]
            nv = nv[:a] + ph + nv[b:]
            done.append((crit, idx))
        # 🔴 转义形态：先试 `ensure_ascii=False`（原文多为这种），
        #    再试 `ensure_ascii=True`（`\uXXXX` 形态）⇒ 两种都找不到才算放弃。
        esc_old = json.dumps(v, ensure_ascii=False)[1:-1]
        esc_new = json.dumps(nv, ensure_ascii=False)[1:-1]
        if esc_old not in text:
            esc_old_t = json.dumps(v, ensure_ascii=True)[1:-1]
            esc_new_t = json.dumps(nv, ensure_ascii=True)[1:-1]
            if esc_old_t in text:
                esc_old, esc_new = esc_old_t, esc_new_t
            else:
                # 两种形态都定位不到 ⇒ 跳过**这一个值**（不放弃整份文件）
                continue
        pairs.append((esc_old, esc_new))

    if not pairs:
        return text, []
    # 🔴🔴 **2026-12-01 修的真缺陷（原实现会「整份文件放弃脱敏」）**：
    #   原实现对每个值用 `new_text.replace(esc_old, esc_new)` **全局替换**，
    #   且**逐个值串行改写 `new_text`** ⇒ 当一个短值是另一个长值的**子串**时
    #   （实测 `app581_open1_sp1_rerun.json`：60 字符的值是 6000 字符值的子串），
    #   先替换短值会把长值所在区域**一起改掉** ⇒ 轮到长值时
    #   `esc_old not in new_text` ⇒ 原实现 `return text, []`
    #   ⇒ **整份文件一个字节都不改**（前面成功的替换也全部作废）
    #   ⇒ 计数命中 256 / 脱敏 0 ⇒ 改写后仍有残余命中（验收 V1 必 FAIL）。
    #   ⇒ 修法：**先算出全部替换对，再对原文做一次「最长优先」单遍替换**：
    #     按 `esc_old` 长度降序做正则交替 ⇒ 每个位置取**最长**匹配
    #     ⇒ 长值整体命中，不会被短值切碎。
    pairs.sort(key=lambda p: -len(p[0]))
    mapping = {}
    for eo, en in pairs:
        mapping.setdefault(eo, en)
    pattern = re.compile('|'.join(re.escape(eo) for eo in mapping))
    new_text = pattern.sub(lambda m: mapping[m.group(0)], text)
    return new_text, done


def scrub_text(text, keys=None, path=None, max_iter=12):
    """把命中的片段换成形如 `[会议句 idx N]` / `[会议句]` / `[会议片段]` 的占位符。

    返回 (新文本, [(criterion, idx_no), ...])。
    🔴 `.json` ⇒ **JSON 逐值**替换（结构安全：不会把一行里两个相邻 JSON
       字符串值连成一句 ⇒ §249 已知坑）；替换后校验还能不能 json.loads；
       不能 ⇒ 退回逐行口径；仍不行 ⇒ 原样不动并如实报出来。
    🔴 **迭代到收敛**：占位符本身是字母（CJK 也算 alnum）⇒ 替换点两侧的
       文字会与占位符拼出**新的**跨边界命中 ⇒ 单趟替换后仍可能剩命中
       ⇒ 反复替换直到没有命中（或到 max_iter）。
    🔴 逐行替换时命中段两端的空白先 trim（与 §249/§250 同口径）。

    🔴🔴 **2026-12-01 修的真缺陷（原实现会「计数命中但脱敏清不掉」）**：
       `count_hits_text` 对 `.json` 路径在 `json.loads` **失败**时**退回逐行**
       计数（⇒ 报命中）；而 `scrub_json_values` 在同样情况下返回
       `(text, [])` ⇒ 原实现里 `if not d: return cur, done` **直接退出**
       ⇒ **一个字都不改** ⇒ 改写后仍有残余命中（验收 V1 必 FAIL）。
       实测触发例：`results/app/app294_rc4_npu_acceptance_evidence.json`
       （含非法 `\\` 转义，`json.loads` 报 `Invalid \\escape`）。
       ⇒ 修法：**先判 `json.loads` 是否成功**；成功 ⇒ JSON 逐值口径；
         失败 ⇒ **直接走逐行口径**（与计数口径一致）⇒ 两侧口径永远一致。
       判据有鉴别力：改前该文件「计数 3 / 脱敏 0」，改后「计数 3 / 脱敏 3」。
    """
    if keys is None:
        keys = all_keys()
    done = []
    cur = text
    for _i in range(max_iter):
        if path is not None and _is_json_path(path):
            # 🔴 与计数口径对齐：只有**能**解析成单个 JSON 文档时才走
            #   JSON 逐值口径；解析失败 ⇒ 逐行口径（否则计数命中却脱敏不掉）。
            try:
                json.loads(cur)
                _json_ok = True
            except Exception:
                _json_ok = False
            if _json_ok:
                nt, d = scrub_json_values(cur, keys)
                if not d:
                    return cur, done
                try:
                    json.loads(nt)
                except Exception:
                    nt, d = _scrub_lines(cur, keys)
                    if not d:
                        return cur, done
                    try:
                        json.loads(nt)
                    except Exception:
                        return cur, done
            else:
                nt, d = _scrub_lines(cur, keys)
                if not d:
                    return cur, done
        else:
            nt, d = _scrub_lines(cur, keys)
            if not d:
                return cur, done
        done.extend(d)
        cur = nt
    return cur, done


def _scrub_lines(text, keys=None):
    """逐行替换（结构安全：不会把一行里两个相邻 JSON 字符串值连成一句）。"""
    if keys is None:
        keys = all_keys()
    spans = find_spans(text, keys)
    if not spans:
        return text, []
    reps = []
    for a, b, crit, idx in spans:
        while b > a and text[b - 1].isspace():
            b -= 1
        while a < b and text[a].isspace():
            a += 1
        if a >= b:
            continue
        reps.append((a, b, crit, idx))
    if not reps:
        return text, []
    done = []
    new_text = text
    for a, b, crit, idx in reversed(reps):
        ph = (PLACEHOLDER['gt'] % idx) if (crit == 'gt' and idx is not None) \
            else PLACEHOLDER[crit]
        new_text = new_text[:a] + ph + new_text[b:]
        done.append((crit, idx))
    return new_text, done


def count_hits(text, keys=None, want_criteria=None):
    """命中条数（不含内容）。"""
    return len(find_spans(text, keys, want_criteria))


def stats():
    return {'gt': len(_load_gt()),
            'sent': len(_load_sent()),
            'corpus_total': len(_load_corpus()),
            'corpus_used': USE_CORPUS,
            'corpus_dropped_identifier': _CORPUS_DROPPED,
            'frag': len(_load_frag())}
