"""APP-158 §2 / APP-144 ①：历史改写的**脱敏算法库**（被 filter-repo 的 blob 回调调用）。

🔴 为什么单独成库：filter-repo 的 `--blob-callback <文件>` 把文件内容当作
**函数体** `exec` 进 `def callback(blob, _do_not_use_this_var=None):`
⇒ 文件里**顶层写 `def callback(...)` 不会被调用**（本轮第一次跑就踩了这个坑：
   改写 2 秒跑完、却**一句都没替** ⇒ 用 pickaxe 复核才发现 46 个 commit 仍含原句）。
⇒ 本库放**算法**，回调文件只做「import + 调用」。

🔴 与 §249/§250 **完全同口径**（逐字复用 §249 apply 的算法）：
  - `norm_with_map`：归一化 + 每个归一化字符的原文下标；
  - 命中判定：**归一化串**里找 GT 句（**长句优先、互不重叠**）；
  - 替换：span 换算回原文坐标 ⇒ 只替换命中那段（前后空白单独 trim）；
  - 占位符：`[会议句 idx N]`，N ＝ §249/§250 **同一张序号表**。

🔴 编号表：`results/app/app158_idxmap.json`
   （§250 同口径重建：571 条，idx 1–571；已实测 reviewer 权威基线 73 条**全部**落在表内）。

🔴 RULES §0：本库**不含**任何会议原句（全部来自外部表文件）。
"""
import io
import json
import os
import re

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
IDXJSON = os.path.join(REPO, 'results', 'app', 'app158_idxmap.json')
GTJSON = os.path.join(REPO, 'results', 'app', 'app155_desens_ground_truth.json')

# 🔴 逐字复刻 §249/§250 的 PUNCT_RE / WS_RE
PUNCT_RE = re.compile(r'[,.!?;:"\'`()\[\]{}<>—–…·、，。！？；：「」『』（）]')
WS_RE = re.compile(r"[\s　]+")

# 🔴🔴 **本轮（APP-158 §2）第二个真缺陷 —— 撇号/引号变体不一致**。
#   编号表里的句子有 **66 处 U+2019（'）**，而**原文**里用的是 **ASCII 撇号**（0x27）；
#   `PUNCT_RE` 只含 ASCII `'` ⇒ 归一化时 **ASCII 撇号被删、U+2019 被保留**
#   ⇒ 两边形态不一致 ⇒ 精确匹配**永远匹配不上** ⇒ 原句留在历史里。
#   （实测：`x'xx xxxxxxxx ...` 形状 + 「归一化后不连续包含该句 = False」）
#   🔴 修法：归一化**之前**先把 Unicode 变体**折叠成 ASCII 基准**
#     （撇号/引号/连接号 一律 1:1 映射，不改长度 ⇒ 索引映射仍然成立）。
CANON = {
    '‘': "'", '’': "'", '‚': "'", '‛': "'",
    '“': '"', '”': '"', '„': '"', '‟': '"',
    '′': "'", '″': '"',
    '–': '-', '—': '-', '―': '-', '−': '-',
    ' ': ' ', ' ': ' ', '⁠': ' ',
    ' ': ' ', ' ': ' ',
}
_CANON_RE = re.compile('|'.join(re.escape(k) for k in CANON))


def _canon(s):
    """把 Unicode 标点/空白变体折叠成 ASCII 基准（1:1，不改长度）。"""
    if not s:
        return s
    return _CANON_RE.sub(lambda m: CANON[m.group(0)], s)

# 🔴 运行时状态（模块级，只初始化一次）
_IDX = None
_ORDERED = None
_LETTER_ORDERED = None
_MINLEN = 12
_MIN_LETTERS = 1
# 🔴 归一化后键的碰撞数（应恒为 0；非 0 说明编号表里有等价句）
_NORMALIZE_COLLISIONS = []
# 🔴 并集化后「同一串 ⇒ 两个不同编号」的冲突数（应恒为 0）
_INDEX_CONFLICTS = []

# 🔴 例外保护：§250 判为「功能性字面量 ⇒ 不改」的文件。
#    filter-repo 的 blob 回调拿不到路径 ⇒ 用**内容特征**判定：
#    `app053_draft_prefix_boundary_probe.py` 的断言比较操作数
#    `(finals[fi].get('src') or '') == '<会议句>'`
#    ⇒ 换成占位符后**恒不等** ⇒ ok_wrong 恒 False ⇒ 判据失去鉴别力（假绿）。
#    ⇒ 含该特征的 blob **整份跳过**（与 §250 的决策一致）。
_FUNC_GUARD = (b"finals[fi].get('src')",)


def _norm(s):
    """与 §249/§250 的 `norm` 完全同口径：strip → lower → 合并空白 → 去标点。
    🔴 额外先做 Unicode 变体折叠（`_canon`）⇒ 与 `_norm_with_map` 同口径。"""
    s = _canon(s)
    s = s.strip().lower()
    s = WS_RE.sub(' ', s)
    return PUNCT_RE.sub('', s)


def _norm_with_map(s):
    """🔴 逐字复刻 §249 apply L78-107（＋ Unicode 变体折叠）。"""
    out = []
    idx = []
    i = 0
    n = len(s)
    while i < n:
        c = CANON.get(s[i], s[i])
        if c.isspace() or c == '　':
            j = i
            while j < n and (s[j].isspace() or s[j] == '　'):
                j += 1
            out.append(' ')
            idx.append(i)
            i = j
            continue
        if PUNCT_RE.match(c):
            i += 1
            continue
        out.append(c.lower())
        idx.append(i)
        i += 1
    out = ''.join(out)
    idx.append(n)          # 哨兵
    return out, idx


def _load_idxmap():
    """编号表：优先读 §250 同口径重建的 `app158_idxmap.json`；否则重建。

    🔴🔴 **本轮（APP-158 §2）修掉的真缺陷 —— 查表口径不一致（两轮才彻底修对）**：

    根因：**`norm()` 不是幂等的**。
      `norm()` 的顺序是「strip → lower → **合并连续空白** → **去标点**」，
      而**去标点在合并空白之后** ⇒ 当原文里**标点夹在两个空格之间**时
      （如 `ab . das`），去标点后**又凭空多出一个空格** ⇒ 归一化结果里
      **会出现连续两个空格** ⇒ `norm(norm(x)) != norm(x)`。
      实测：571 条编号表里有 **6 条**（idx 42/47/49/93/120/165）属于这种形态。

    ⇒ 后果：文本的归一化形态有**两种**（单空格 / 双空格），
      而编号表的 key 只有**一种** ⇒ **只搜一种就必然漏掉另一种**：
        · v1（搜 key 原样）⇒ 漏掉「单空格形态」；
        · v2（搜 norm(key)）⇒ 漏掉「双空格形态」。
      ⇒ 两版都**假绿**（各自只看自己那一侧）。

    🔴 修法：**搜索集取并集** ＝ {key 原样} ∪ {norm(key)}，
      两者映射到**同一个编号** ⇒ 两种形态都被覆盖，且不会互相重复替换
      （「双空格形态」不含「单空格形态」，反之亦然 ⇒ 不会二次命中）。
      归一化后**无碰撞**（实测 571 → 571，碰撞 0）⇒ 编号不变。
    """
    if os.path.isfile(IDXJSON):
        d = json.load(io.open(IDXJSON, encoding='utf-8'))
        if isinstance(d, dict) and d and all(isinstance(v, int) for v in d.values()):
            out = {}
            collisions = 0
            index_conflicts = 0
            for k, v in d.items():
                for cand in (k, _norm(k)):
                    if not cand:
                        continue
                    if cand in out:
                        if out[cand] != v:
                            index_conflicts += 1
                        continue
                    out[cand] = v
            _NORMALIZE_COLLISIONS.append(collisions)
            _INDEX_CONFLICTS.append(index_conflicts)
            return out
    gt = json.load(io.open(GTJSON, encoding='utf-8'))
    sents = set()
    for rel in gt['gt_files']:
        p = os.path.join(REPO, rel.replace('/', os.sep))
        if not os.path.isfile(p):
            continue
        t = io.open(p, encoding='utf-8', errors='replace', newline='').read()
        if rel.endswith('.jsonl'):
            for line in t.splitlines():
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                if not isinstance(o, dict):
                    continue
                for k in ('text', 'tgt', 'src', 'zh', 'en'):
                    if isinstance(o.get(k), str):
                        sents.add(_norm(o[k]))
            continue
        for s in re.split(r'[。！？\n]+|(?<=[.!?])\s+', t):
            if s and s.strip():
                sents.add(_norm(s.strip()))
    sents = {s for s in sents if len(s) >= gt['min_len']}
    return {s: i + 1 for i, s in enumerate(sorted(sents))}


def _init():
    global _IDX, _ORDERED, _LETTER_ORDERED
    if _IDX is None:
        _IDX = _load_idxmap()
        _ORDERED = sorted(_IDX.keys(), key=len, reverse=True)   # 长句优先
        # 🔴🔴 **本轮（APP-158 §2）第三个真缺陷 —— 标点变体导致的「永不可匹配」**。
        #   编号表的 key 是**一次归一化**的结果 ⇒ 它**已经丢掉**了原始标点；
        #   而**原文**里同一句话的标点形态可能完全不同（实测：编号表里是
        #   「空格+逗号+空格」被归一化成**两个空格**，原文里却是**连接号 –**；
        #   原文用 ASCII 撇号、编号表用 U+2019……）。
        #   ⇒ key 与原文的**归一化形态无法用任何单一归一化对齐**
        #     ⇒ 精确子串匹配**永远匹配不上** ⇒ 原句留在历史里
        #     （v4 修好撇号/连接号后仍剩 12 个文件命中）。
        #   🔴 修法：改用**只保留字母数字**的「无标点形态」比较
        #     （key 与原文各自去标点去空白 ⇒ 形态唯一）⇒ 任何标点/空白变体都能命中。
        #     🔴 防误伤：命中两端做**词边界检查**（前后必须是非词字符）
        #       ⇒ 不会把「更长单词的一部分」误当成命中。
        seen = {}
        for s, i in _IDX.items():
            # 🔴 入围判据用**原归一化长度**（§249/§250 的 `min_len=12` 口径），
            #    **不是**「无标点形态」的长度 ⇒ 否则像
            #    「无标点形态只有 11 字」的那种句子会被漏掉
            #    （🔴 这里**不举原句实例**，按 RULES §0）。
            if len(_norm(s)) < _MINLEN:
                continue
            lk = _letters_only(s)
            if not lk:
                continue
            if lk not in seen:
                seen[lk] = i
        _LETTER_ORDERED = sorted(seen.items(), key=lambda x: len(x[0]), reverse=True)
        global _MIN_LETTERS
        _MIN_LETTERS = min([len(x[0]) for x in _LETTER_ORDERED] or [1])


def _letters_only(s):
    """只保留字母/数字/下划线（含 CJK），其余一律丢掉 ⇒ 与标点、空白无关。"""
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def _letters_with_map(s):
    """返回 (只含字母数字的小写串, 每个字符对应的原文下标)。"""
    out = []
    idx = []
    for i, ch in enumerate(s):
        if ch.isalnum() or ch == '_':
            out.append(ch.lower())
            idx.append(i)
    return ''.join(out), idx


def _is_word_char(ch):
    """🔴 只把**拉丁字母/数字/下划线**当「词字符」。

    🔴🔴 **本轮（APP-158 §2）第四个真缺陷 —— 词边界检查误伤中文**：
       词边界检查本是为防「更长的英文单词里嵌着短句」；
       但**中文没有词边界** ⇒ 一句中文夹在中文里时，前一个字也是「词字符」
       ⇒ 边界检查判为越界 ⇒ **中文句永远替换不掉**
       ⇒ 实测逐行无标点口径仍残留 21 个 blob（全是中文句所在文件：
          app028_subtitles.txt／app458_*.txt／app121_*.json／STATUS_APP.md 等）
       ⇒ 且这是**相对 §249/§250 的回归**（那两轮没有边界检查，中文句是替换掉了的）。
       🔴 修法：边界检查只对**拉丁**邻居生效；CJK 邻居**不**判越界。
         （「更长的中文句包含较短句」由**长句优先**的搜索顺序解决。）
    """
    return (('a' <= ch <= 'z') or ('A' <= ch <= 'Z')
            or ('0' <= ch <= '9') or ch == '_')


def scrub_text(text):
    """对**一段文本**做原句替换（逐行，保留行尾），返回 `(新文本, 替换次数)`。

    🔴 逐行处理是**结构安全**的：不会把一行里的两个相邻 JSON 字符串值连成一句
       （整段处理会跨 `", "` 误配 ⇒ 改坏 JSON ⇒ §249 已知坑）。

    🔴 匹配口径：**无标点形态**（字母数字串）子串匹配 ＋ **词边界检查**
       ⇒ 任何标点/空白/撇号/连接号变体都能命中，且不会误伤更长的词。
    """
    _init()
    lines = text.splitlines(keepends=True)
    out = []
    n_repl = 0
    for raw in lines:
        m = re.match(r'^(.*?)((?:\r\n|\r|\n)*)$', raw, re.S)
        body, term = m.group(1), m.group(2)
        if not body:
            out.append(raw)
            continue
        letters, lmap = _letters_with_map(body)
        # 🔴 守卫阈值用「最短搜索串长度」⇒ 既不漏短句，也不必逐行处理极短行
        if len(letters) < _MIN_LETTERS:
            out.append(raw)
            continue
        spans = []
        taken = [False] * len(letters)
        for lkey, sidx in _LETTER_ORDERED:
            pos = 0
            while True:
                j = letters.find(lkey, pos)
                if j < 0:
                    break
                end = j + len(lkey)
                if not any(taken[j:end]):
                    a0 = lmap[j]
                    a1 = lmap[end - 1]
                    before_ok = (a0 == 0) or not _is_word_char(body[a0 - 1])
                    after_ok = (a1 + 1 >= len(body)) or not _is_word_char(body[a1 + 1])
                    if before_ok and after_ok:
                        for k in range(j, end):
                            taken[k] = True
                        spans.append((a0, a1 + 1, sidx))
                pos = j + 1
        if not spans:
            out.append(raw)
            continue
        spans.sort(key=lambda x: x[0])
        reps = []
        for a, b, sidx in spans:
            while b > a and (body[b - 1].isspace() or body[b - 1] == '　'):
                b -= 1
            while a < b and (body[a].isspace() or body[a] == '　'):
                a += 1
            if a >= b:
                continue
            reps.append((a, b, sidx))
        if not reps:
            out.append(raw)
            continue
        new_body = body
        for a, b, sidx in reversed(reps):
            new_body = new_body[:a] + '[会议句 idx %d]' % sidx + new_body[b:]
            n_repl += 1
        out.append(new_body + term)
    return ''.join(out), n_repl


def apply(blob):
    """对 filter-repo 的 blob 对象原地改 `blob.data`。"""
    _init()
    data = blob.data
    if b'\0' in data[:8192]:
        return                                  # 二进制 ⇒ 不动
    for g in _FUNC_GUARD:
        if g in data:
            return                              # 功能性字面量保护（§250 决策）
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        return
    new_text, n_repl = scrub_text(text)
    if n_repl:
        blob.data = new_text.encode('utf-8')


def scrub_commit(commit):
    """🔴🔴 **本轮（APP-158 §2）新增**：**提交信息（commit message）也要脱敏**。

    为什么必须单独做：
      `git filter-repo --blob-callback` **只处理 blob**；
      而 `--commit-callback` 才能改 `commit.message`。
      ⇒ 实测：ASR §23 那条 commit 的 message 里有 **2 句**会议原句
        （一条含 **2 句**会议原句的 ASR 验收结论行；按 RULES §0 **此处不引原句**）
      ⇒ 只做 blob 回调 ⇒ **提交信息里的原句原样留在历史里**。
      ⇒ 而上一版复核脚本把 commit 对象也当 blob 扫（`cat-file --batch` 会把
        commit 对象也吐出来）⇒ 它本该发现，但因口径弱而报「残留 0」⇒ 假绿。

    🔴 commit message 不是「文件」⇒ 这一条**超出 APP-158 §2 字面列的 39 个文件**，
       是本轮按「历史里不得残留会议原句」的同一目标**主动扩大**的范围
       ⇒ 已在 STATUS §252 登记，供 reviewer 裁定。
    """
    _init()
    try:
        msg = commit.message
    except AttributeError:
        return
    if not msg:
        return
    if isinstance(msg, bytes):
        try:
            txt = msg.decode('utf-8')
        except UnicodeDecodeError:
            return
    else:
        txt = msg
    new_txt, n_repl = scrub_text(txt)
    if n_repl:
        commit.message = new_txt.encode('utf-8') if isinstance(msg, bytes) else new_txt
