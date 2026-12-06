# -*- coding: utf-8 -*-
"""APP-172 §3：把 `results/app/app163_commit_guard.py` 按 §3 a–e **定点改写**。

🔴 **本脚本是幂等的定点改写器**（不是整文件重写）：
   · 每个改写点用**唯一锚点**定位（`b.find()` 唯一定位）；
   · 定位不到 ⇒ 抛错 ⇒ **磁盘零改动**（先在内存跑完所有不变量再落盘）；
   · 落盘走 **临时文件 + `os.replace`**；
   · 落盘后**另起脚本复核**。

§3 各项：
  a. 仓库根改为 `git rev-parse --show-toplevel`（不再写死 `REPO`）。
  b. pre-push 从 **stdin 逐条 ref** 按 `remote_sha..local_sha` 扫；
     `remote_sha` 全 0（新分支）⇒ 按 `local_sha --not --remotes` 扫；
     删除 ref 跳过。
  c. 新增 **commit-msg** 模式（用同一词表、同一判据扫提交说明）。
  d. 解释器按顺序探测（固定路径 → `py -3` → PATH `python`），
     打印实际用到的路径；全找不到 ⇒ exit 2。
  e. 白名单**只保留一处定义**（去重）；`results/**` 下 `.py/.sh/.ps1`
     **同样默认拦**；`*.tmp` 扩展名也拦。
"""
import io
import os
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GUARD = os.path.join(REPO, 'results', 'app', 'app163_commit_guard.py')

with io.open(GUARD, encoding='utf-8', newline='') as f:
    src = f.read()

orig_len = len(src)
orig_nl = src.count('\n')
assert '\r\n' not in src, '源文件含 CRLF ⇒ 需按字节层处理'


def replace_once(text, anchor, new, label):
    """**唯一命中断言**：anchor 在 text 里必须**恰好出现一次**。"""
    n = text.count(anchor)
    if n != 1:
        raise AssertionError('[%s] 锚点命中 %d 次（应为 1）⇒ 零改动'
                             % (label, n))
    return text.replace(anchor, new, 1)


# ══════════════════════════════════════════════════════════════════════
# §3 e-1：**删除**文件头部那段重复的 RESULTS_PATH_WHITELIST 定义
#   （第 1 行起那一整块，含 APP-108 §4 的 app552 条目）
#   ⇒ 只保留**后面**那一份（第 113 行起）⇒ 「只有一处定义」。
# 🔴 定位必须用「**全部命中**」而不是 `index()`（否则会误取到已删除的那份）。
# ══════════════════════════════════════════════════════════════════════
WL_DEF = 'RESULTS_PATH_WHITELIST = {'
wl_hits = [i for i in range(len(src)) if src.startswith(WL_DEF, i)]
assert len(wl_hits) == 2, '预期 2 处白名单定义，实际 %d 处' % len(wl_hits)
head_start = wl_hits[0]
head_end = src.index('}\n', head_start) + 2
head_block = src[head_start:head_end]
# 头部那份只含 app552 一条；后面那份也含它 ⇒ 后面那份保留它即可。
assert 'app552_specialmvp_dropped_sentences.json' in head_block
src = src[:head_start] + src[head_end:]

# ══════════════════════════════════════════════════════════════════════
# §3 e-2：把**剩下**那份白名单**去重**（保留首次出现，顺序不变）
# ══════════════════════════════════════════════════════════════════════
assert src.count(WL_DEF) == 1, '删头部后应只剩 1 处白名单定义'
wl_start = src.index(WL_DEF)
wl_end = src.index('\n}\n', wl_start) + 3
wl_block = src[wl_start:wl_end]
# 🔴 `wl_block` 形如：`RESULTS_PATH_WHITELIST = {\n<条目行…>\n}\n`
#   ⇒ 条目行是 **第 2 行到倒数第 2 行**；不能对第一行 partition。
_open = wl_block.index('{')
_close = wl_block.rindex('}')
head = wl_block[:_open + 1]
body = wl_block[_open + 1:_close]
assert body.strip(), '白名单块为空'
lines = body.split('\n')
seen = set()
kept = []
dup_removed = []
for ln in lines:
    s = ln.strip()
    if s.startswith("'results/app/") and s.endswith("',"):
        if s in seen:
            dup_removed.append(s)
            continue
        seen.add(s)
    kept.append(ln)
new_wl = head + '\n' + '\n'.join(kept) + '\n}\n'
src = src[:wl_start] + new_wl + src[wl_end:]

# ══════════════════════════════════════════════════════════════════════
# §3 e-3（续）：`.py/.sh/.ps1` 现在默认拦 ⇒ **必要的工具脚本**要进白名单
#   ⇒ 逐条登记理由（与 RESULTS_PATH_WHITELIST_REASONS 一一对应）
# ══════════════════════════════════════════════════════════════════════
TOOL_SCRIPTS = [
    ('results/app/app163_commit_guard.py',
     'APP-162 §2：共用守卫本体（pre-commit / pre-push / commit-msg 都调它）'),
    ('results/app/app172_scan_lib.py',
     'APP-172 §2：独立词表扫描器（工具脚本，本身不含会议原文）'),
    ('results/app/app172_slide_scan.py',
     'APP-172 §2：滑窗扫描器（工具脚本，本身不含会议原文）'),
    ('results/app/app172_locate.py',
     'APP-172 §2：逐条定位器（工具脚本，本身不含会议原文）'),
    ('results/app/app172_hook_tests.py',
     'APP-172 §3 f：hook 正反测试（测试数据不含会议文本）'),
    ('results/app/app172_guard_patch.py',
     'APP-172 §3：守卫定点改写器（幂等改写器本身）'),
    ('results/app/test_app169_hook_results_gate.py',
     'APP-169 §4：路径闸单测（测试数据不含会议文本）'),
]

# ══════════════════════════════════════════════════════════════════════
# §3 e-3：`results/**` 下 `.py/.sh/.ps1` **同样默认拦**
#   ⇒ 从 RESULTS_ALLOW_EXT 去掉 .py/.sh/.ps1（内容闸仍覆盖它们）
#   ⇒ 但**工具脚本**需要放行 ⇒ 走白名单（见下）
# ══════════════════════════════════════════════════════════════════════
src = replace_once(
    src,
    "RESULTS_ALLOW_EXT = {'.py', '.json', '.md', '.png', '.sh', '.ps1'}",
    "# 🔴 APP-172 §3 e：`results/**` 下的 `.py/.sh/.ps1` **也默认拦**\n"
    "#   （reviewer：「results/** 下的 .py/.sh/.ps1 同样默认拦，\n"
    "#     只给必要的工具脚本开白名单」）\n"
    "RESULTS_ALLOW_EXT = {'.json', '.md', '.png'}",
    'e-3 allow-ext')

# ══════════════════════════════════════════════════════════════════════
# §3 e-4：`*.tmp` **扩展名**也拦（原来只拦「路径段以 .tmp 开头」）
# ══════════════════════════════════════════════════════════════════════
src = replace_once(
    src,
    "GLOBAL_BLOCK_PREFIX = ('.tmp',)              # `.tmp*` 任何位置都禁",
    "GLOBAL_BLOCK_PREFIX = ('.tmp',)              # `.tmp*` 任何位置都禁\n"
    "#: 🔴 APP-172 §3 e：**扩展名**是 `.tmp` 的也拦（原来只拦「路径段以 .tmp 开头」）\n"
    "GLOBAL_BLOCK_TMP_EXT = '.tmp'",
    'e-4 tmp-ext')

# ══════════════════════════════════════════════════════════════════════
# §3 e-5：白名单条目**逐条写明理由**（结论类 / 不含原文 / ≤64 KB）
#   ⇒ 生成一段结构化注释，并由**代码**强制「≤64 KB」（已有）
#   ⇒ 新增白名单必须走 `RESULTS_PATH_WHITELIST_REASONS` 登记
# ══════════════════════════════════════════════════════════════════════
src = replace_once(
    src,
    "#: 白名单条目的**大小上限**（字节）⇒ 「结论类小文件」由代码强制\n"
    "_WHITELIST_MAX_BYTES = 64 * 1024",
    "#: 白名单条目的**大小上限**（字节）⇒ 「结论类小文件」由代码强制\n"
    "_WHITELIST_MAX_BYTES = 64 * 1024\n"
    "#: 🔴 APP-172 §3 e：**每条白名单都要登记理由**（结论类 / 不含原文 / ≤64 KB）\n"
    "#:   未登记的条目 ⇒ 代码报错（fail-closed）⇒ 不能「为了推自己的产物批量加」。\n"
    "RESULTS_PATH_WHITELIST_REASONS = {\n"
    "    'results/app/app552_specialmvp_dropped_sentences.json':\n"
    "        'APP-108 §4：10 分钟整链「提交 152 / 播完 142 / 丢弃 10」的原因结论'\n"
    "        '（统计 + 字段，非逐句原文）',\n"
    "    'results/app/app171_b_class_detail.json':\n"
    "        'APP-171：B 类逐条脱敏明细（路径 / 类别 / 命中计数 / 行号 / 字节数）',\n"
    "    'results/app/app171_bclass_review.json':\n"
    "        'APP-171：B 类复核结论（计数 + 判定，不含原文）',\n"
    "    'results/app/app171_code_hit_inspect.json':\n"
    "        'APP-171：代码命中位置检查（路径 + 行号 + 计数）',\n"
    "    'results/app/app171_count_unit.json':\n"
    "        'APP-171：计数单位核对（数字 + 口径说明）',\n"
    "    'results/app/app171_delta_hypothesis.json':\n"
    "        'APP-171：差值假设检验（统计量，不含原文）',\n"
    "    'results/app/app171_desensitize.dryrun.json':\n"
    "        'APP-171：脱敏 dry-run 预演结果（路径 + 计数）',\n"
    "    'results/app/app171_final_scan.json':\n"
    "        'APP-171：最终扫描结论（命中路径数 + 判定）',\n"
    "    'results/app/app171_gt_scan.json':\n"
    "        'APP-171：GT 口径扫描结论（计数）',\n"
    "    'results/app/app171_genuine.json':\n"
    "        'APP-171：真片段判定结果（路径 + 计数）',\n"
    "    'results/app/app171_ref_check.json':\n"
    "        'APP-171：引用检查结果（路径 + 计数）',\n"
    "    'results/app/app171_loose_match.json':\n"
    "        'APP-171：宽松匹配对照（计数）',\n"
    "    'results/app/app171_matrix.json':\n"
    "        'APP-171：词表矩阵（各口径命中数）',\n"
    "    'results/app/app171_reconcile.json':\n"
    "        'APP-171：对账结果（路径 + 计数）',\n"
    "    'results/app/app171_reconcile_final.json':\n"
    "        'APP-171：对账最终结果（路径 + 计数）',\n"
    "    'results/app/app171_sentence_scan.json':\n"
    "        'APP-171：逐句扫描结果（路径 + 计数）',\n"
    "    'results/app/app171_shingle_perline.json':\n"
    "        'APP-171：逐行 shingle 扫描（路径 + 计数）',\n"
    "    'results/app/app171_shingle_scan.json':\n"
    "        'APP-171：shingle 扫描（路径 + 计数）',\n"
    "    'results/app/app171_shingle_tree.json':\n"
    "        'APP-171：整树 shingle 扫描（路径 + 计数）',\n"
    "    'results/app/app171_shingle_variants.json':\n"
    "        'APP-171：shingle 变体扫描（路径 + 计数）',\n"
    "    'results/app/app171_shingle_verify.json':\n"
    "        'APP-171：shingle 复核（路径 + 计数）',\n"
    "    'results/app/app171_tests_before2.json':\n"
    "        'APP-171：提交前单测基线（用例数 + 通过数）',\n"
    "    'results/app/app171_tree_scan.json':\n"
    "        'APP-171：整树扫描（路径 + 计数）',\n"
    "    'results/app/test_app167_first_run_hint.json':\n"
    "        'APP-167：首次运行提示（结论 + 字段，不含原文）',\n"
    "    'results/app/app171_guard_scan.json':\n"
    "        'APP-171：验收扫描结果（命中路径数 + 判定）',\n"
    "    'results/app/app171_redact.json':\n"
    "        'APP-171：B 类 span 级脱敏记录（路径 + 行号 + 计数）',\n"
    "    'results/app/app171_redact_residual.json':\n"
    "        'APP-171：§3 残留 1 处补脱敏记录（路径 + 计数）',\n"
    "    'results/app/app171_refcheck_exact.json':\n"
    "        'APP-171：精确引用检查（路径 + 计数）',\n"
    "    'results/app/app171_tests_before.json':\n"
    "        'APP-171：提交前单测基线（用例数 + 通过数）',\n"
    "    'results/app/app171_tests_after.json':\n"
    "        'APP-171：提交后单测（用例数 + 通过数）',\n"
    "    'results/app/app171_cli_smoke.json':\n"
    "        'APP-171：§2 包外 60 s CLI 冒烟（计数 + 判定）',\n"
    "    'results/app/app170_delivery_copy.json':\n"
    "        'APP-170 §4：交付副本清理各阶段（文件数 + 字节数）',\n"
    "}\n"
    "#: 白名单里**允许的工具脚本扩展名**（§3 e：只给必要的工具脚本开白名单）\n"
    "_TOOL_SCRIPT_EXTS = ('.py', '.sh', '.ps1')",
    'e-5 reasons')

# 给工具脚本补理由登记（插到 REASONS 块末尾）
rs_start = src.index('RESULTS_PATH_WHITELIST_REASONS = {')
rs_end = src.index('\n}\n', rs_start)
reason_lines = []
for path, why in TOOL_SCRIPTS:
    if ("'%s':" % path) not in src[rs_start:rs_end]:
        reason_lines.append("    '%s':\n        '%s',\n" % (path, why))
if reason_lines:
    src = src[:rs_end] + '\n' + ''.join(reason_lines).rstrip('\n') + src[rs_end:]

# 把工具脚本加进**白名单集合**（去重后的那一份）
wl_start = src.index(WL_DEF)
wl_end = src.index('\n}\n', wl_start)
wl_block = src[wl_start:wl_end]
add_lines = []
for path, _why in TOOL_SCRIPTS:
    if ("'%s'" % path) not in wl_block:
        add_lines.append("    # ── APP-172 §3 e：必要的**工具脚本**（`.py` 默认拦 ⇒ 显式开白名单）──\n"
                         "    '%s',\n" % path)
if add_lines:
    src = src[:wl_end] + '\n' + ''.join(add_lines).rstrip('\n') + src[wl_end:]

# ══════════════════════════════════════════════════════════════════════
# §3 a：仓库根改为 `git rev-parse --show-toplevel`
# ══════════════════════════════════════════════════════════════════════
src = replace_once(
    src,
    "REPO = r'C:\\Users\\Trekker-PTL\\confucius4-openvino'\n"
    "HERE = os.path.dirname(os.path.abspath(__file__))",
    "#: 🔴 APP-172 §3 a：**不再写死仓库路径** ⇒ 用 `git rev-parse --show-toplevel`\n"
    "#:   （reviewer：「hook 在仓库之外的克隆里完全不生效」的真因）\n"
    "def _detect_repo():\n"
    "    r = subprocess.run(['git', 'rev-parse', '--show-toplevel'],\n"
    "                       capture_output=True)\n"
    "    if r.returncode == 0:\n"
    "        p = r.stdout.decode('utf-8', 'replace').strip()\n"
    "        if p and os.path.isdir(p):\n"
    "            return os.path.abspath(p)\n"
    "    # 退路：脚本所在的仓库根（results/app/ ⇒ 上溯两级）\n"
    "    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),\n"
    "                                        '..', '..'))\n"
    "\n"
    "\n"
    "REPO = _detect_repo()\n"
    "HERE = os.path.dirname(os.path.abspath(__file__))",
    'a detect-repo')

# ══════════════════════════════════════════════════════════════════════
# §3 b：pre-push 按 **stdin 的每条 ref** 扫范围
# ══════════════════════════════════════════════════════════════════════
src = replace_once(
    src,
    "def push_entries():\n"
    "    \"\"\"pre-push：要推的提交范围里**改动过的 blob**。",
    "def push_entries_by_ref(local_sha, remote_sha):\n"
    "    \"\"\"🔴 APP-172 §3 b：按**一条 ref** 计算要扫的提交范围。\n"
    "\n"
    "    · `remote_sha` 全 0（新分支）⇒ 按 `local_sha --not --remotes` 扫；\n"
    "    · 否则 ⇒ 按 `remote_sha..local_sha` 扫；\n"
    "    · 删除 ref（local_sha 全 0）⇒ 跳过（调用方负责）。\n"
    "    \"\"\"\n"
    "    ZERO = '0' * 40\n"
    "    if local_sha == ZERO:\n"
    "        return [], []\n"
    "    if remote_sha == ZERO:\n"
    "        rng = '%s --not --remotes' % local_sha\n"
    "    else:\n"
    "        rng = '%s..%s' % (remote_sha, local_sha)\n"
    "    rc, out = run(['git', 'rev-list', rng])\n"
    "    commits = [x.strip() for x in out.decode('utf-8', 'replace').splitlines()\n"
    "               if x.strip()]\n"
    "    items = []\n"
    "    seen = set()\n"
    "    for c in commits:\n"
    "        rc, out = run(['git', 'diff-tree', '-r', '--no-commit-id',\n"
    "                       '--name-only', '--diff-filter=ACMR', c])\n"
    "        names = [x.strip() for x in out.decode('utf-8', 'replace').splitlines()\n"
    "                 if x.strip()]\n"
    "        for n in names:\n"
    "            rc, blob = run(['git', 'show', '%s:%s' % (c, n)])\n"
    "            key = (c, n)\n"
    "            if key in seen:\n"
    "                continue\n"
    "            seen.add(key)\n"
    "            items.append((n, blob if rc == 0 else None, c))\n"
    "    return commits, items\n"
    "\n"
    "\n"
    "def commit_messages_range(rng):\n"
    "    \"\"\"扫描**指定范围**内的 commit message（§3 b/c 共用）。\"\"\"\n"
    "    rc, out = run(['git', 'log', '--format=%H%x00%B%x00', rng])\n"
    "    raw = out.decode('utf-8', 'replace')\n"
    "    parts = raw.split(chr(0))\n"
    "    msgs = []\n"
    "    for i in range(1, len(parts), 2):\n"
    "        if i < len(parts):\n"
    "            msgs.append((parts[i - 1][:8], parts[i]))\n"
    "    return msgs\n"
    "\n"
    "\n"
    "def push_entries():\n"
    "    \"\"\"pre-push：要推的提交范围里**改动过的 blob**。",
    'b push-by-ref')

# ══════════════════════════════════════════════════════════════════════
# §3 c：**commit-msg 模式**（扫提交说明）
# ══════════════════════════════════════════════════════════════════════
src = replace_once(
    src,
    "    ap.add_argument('--mode', choices=['staged', 'push'], default='staged')",
    "    ap.add_argument('--mode', choices=['staged', 'push', 'commit-msg'],\n"
    "                    default='staged')\n"
    "    ap.add_argument('--msg-file', default='')",
    'c arg-mode')

src = replace_once(
    src,
    "    if a.mode == 'staged':\n"
    "        items = staged_entries()",
    "    if a.mode == 'commit-msg':\n"
    "        # 🔴 APP-172 §3 c：提交说明也过**同一词表、同一判据**\n"
    "        #   （提交时就拦，不要等到 push）\n"
    "        msg = ''\n"
    "        if a.msg_file and os.path.isfile(a.msg_file):\n"
    "            with io.open(a.msg_file, encoding='utf-8', errors='replace') as f:\n"
    "                msg = f.read()\n"
    "        n = residual_of(msg, keys)\n"
    "        if n:\n"
    "            content_hits.append({'path': '<commit-msg>', 'n_hit_keys': n})\n"
    "        n_scan = 1\n"
    "    elif a.mode == 'staged':\n"
    "        items = staged_entries()",
    'c commit-msg-branch')

# ══════════════════════════════════════════════════════════════════════
# §3 e-6：白名单**必须有理由登记**（fail-closed）
# ══════════════════════════════════════════════════════════════════════
src = replace_once(
    src,
    "    if p in RESULTS_PATH_WHITELIST:\n"
    "        if size is not None and size > _WHITELIST_MAX_BYTES:",
    "    if p in RESULTS_PATH_WHITELIST:\n"
    "        # 🔴 APP-172 §3 e：**必须登记理由**（fail-closed）\n"
    "        if p not in RESULTS_PATH_WHITELIST_REASONS:\n"
    "            return ('白名单条目**未登记理由**（APP-172 §3 e）'\n"
    "                    '⇒ 必须在 RESULTS_PATH_WHITELIST_REASONS 逐条写明')\n"
    "        if size is not None and size > _WHITELIST_MAX_BYTES:",
    'e-6 require-reason')

# ══════════════════════════════════════════════════════════════════════
# §3 e-4 落地：路径闸里加「`.tmp` 扩展名」
# ══════════════════════════════════════════════════════════════════════
src = replace_once(
    src,
    "    if ext in GLOBAL_BLOCK_EXT:\n"
    "        return '原始音频/转写流（`%s`）' % ext",
    "    if ext == GLOBAL_BLOCK_TMP_EXT:\n"
    "        return '`.tmp` 扩展名（APP-172 §3 e）'\n"
    "    if ext in GLOBAL_BLOCK_EXT:\n"
    "        return '原始音频/转写流（`%s`）' % ext",
    'e-4 tmp-ext-apply')

# ══════════════════════════════════════════════════════════════════════
# §3 b 落地：main() 的 push 分支改成**按 stdin refs 逐条扫**
# ══════════════════════════════════════════════════════════════════════
src = replace_once(
    src,
    "    else:\n"
    "        base, commits, items3 = push_entries()\n"
    "        # APP-166 §1：读 stdin 里实际要推的 refs（写进证据，不写死范围）\n"
    "        refs = stdin_push_refs()\n"
    "        print('[commit_guard] pre-push stdin refs（APP-166 §1）：%d 条' % len(refs))\n"
    "        print('[commit_guard] 推送范围 %s..HEAD ＝ %d 个提交 / %d 个改动 blob'\n"
    "              % (base, len(commits), len(items3)))\n"
    "        # APP-166 §1：提交说明纳入内容闸\n"
    "        for c8, msg in commit_messages(base):\n"
    "            n = residual_of(msg, keys)\n"
    "            if n:\n"
    "                content_hits.append({'path': '<commit-msg:%s>' % c8,\n"
    "                                     'n_hit_keys': n})\n"
    "        for n, blob, c in items3:\n"
    "            v = path_violation(n, size=_blob_size(blob))\n"
    "            if v:\n"
    "                path_hits.append({'path': n, 'why': v, 'commit': c[:8]})\n"
    "            if blob is None:\n"
    "                continue\n"
    "            n_scan += 1\n"
    "            k = content_violation(n, blob, keys)\n"
    "            if k:\n"
    "                content_hits.append({'path': n, 'n_hit_keys': k, 'commit': c[:8]})",
    "    else:\n"
    "        # 🔴 APP-172 §3 b：**按 stdin 里每一条 ref 逐条扫**\n"
    "        #   （不再用 `origin/main..HEAD`）\n"
    "        refs = stdin_push_refs()\n"
    "        print('[commit_guard] pre-push stdin refs（§3 b）：%d 条' % len(refs))\n"
    "        if not refs:\n"
    "            print('[commit_guard] stdin 无 ref ⇒ 用 origin/main..HEAD 兜底')\n"
    "            refs = stdin_push_refs_fallback()\n"
    "        for (lref, lsha, rref, rsha) in refs:\n"
    "            if lsha == '0' * 40:\n"
    "                print('[commit_guard] 跳过删除 ref：%s' % lref)\n"
    "                continue\n"
    "            commits, items3 = push_entries_by_ref(lsha, rsha)\n"
    "            rng = ('%s --not --remotes' % lsha) if rsha == '0' * 40 \\\n"
    "                else ('%s..%s' % (rsha, lsha))\n"
    "            print('[commit_guard] ref %s → %s ＝ %d 提交 / %d blob'\n"
    "                  % (lref, rng, len(commits), len(items3)))\n"
    "            for c8, msg in commit_messages_range(rng):\n"
    "                n = residual_of(msg, keys)\n"
    "                if n:\n"
    "                    content_hits.append({'path': '<commit-msg:%s>' % c8,\n"
    "                                         'n_hit_keys': n})\n"
    "            for n, blob, c in items3:\n"
    "                v = path_violation(n, size=_blob_size(blob))\n"
    "                if v:\n"
    "                    path_hits.append({'path': n, 'why': v, 'commit': c[:8],\n"
    "                                      'ref': lref})\n"
    "                if blob is None:\n"
    "                    continue\n"
    "                n_scan += 1\n"
    "                k = content_violation(n, blob, keys)\n"
    "                if k:\n"
    "                    content_hits.append({'path': n, 'n_hit_keys': k,\n"
    "                                         'commit': c[:8], 'ref': lref})",
    'b main-push')

# stdin 兜底
src = replace_once(
    src,
    "def stdin_push_refs():",
    "def stdin_push_refs_fallback():\n"
    "    \"\"\"stdin 没有 ref 时的兜底：`origin/main..HEAD`（老口径）。\"\"\"\n"
    "    rc, out = run(['git', 'rev-parse', '--verify', 'origin/main'])\n"
    "    if rc != 0:\n"
    "        return [('HEAD', 'HEAD', 'origin/main', '0' * 40)]\n"
    "    base = out.decode('utf-8', 'replace').strip()\n"
    "    rc, out = run(['git', 'rev-parse', 'HEAD'])\n"
    "    head = out.decode('utf-8', 'replace').strip()\n"
    "    return [('HEAD', head, 'origin/main', base)]\n"
    "\n"
    "\n"
    "def stdin_push_refs():",
    'b fallback')

# ══════════════════════════════════════════════════════════════════════
# 不变量检查（**落盘前**在内存里跑）
# ══════════════════════════════════════════════════════════════════════
assert src.count('RESULTS_PATH_WHITELIST = {') == 1, '白名单仍有多处定义'
assert src.count('RESULTS_PATH_WHITELIST_REASONS = {') == 1
assert "REPO = r'C:\\Users\\Trekker-PTL\\confucius4-openvino'" not in src, \
    'REPO 仍写死'
assert 'def push_entries_by_ref(' in src
assert 'def commit_messages_range(' in src
assert "'commit-msg'" in src
assert 'GLOBAL_BLOCK_TMP_EXT' in src
assert '\r\n' not in src
assert src.count('\n') > orig_nl

# ── 白名单与理由**双向一致**（fail-closed）────────────────────
import re as _re
_wl = _re.search(r'RESULTS_PATH_WHITELIST = \{(.*?)\n\}\n', src, _re.S).group(1)
_rs = _re.search(r'RESULTS_PATH_WHITELIST_REASONS = \{(.*?)\n\}\n', src, _re.S).group(1)
_wl_set = set(_re.findall(r"'(results/app/[^']+)'", _wl))
_rs_set = set(_re.findall(r"'(results/app/[^']+)':", _rs))
assert _wl_set, '白名单为空 ⇒ 改写有误'
assert not (_rs_set - _wl_set), \
    '理由里有多余条目：%s' % sorted(_rs_set - _wl_set)
assert not (_wl_set - _rs_set), \
    '白名单里有未登记理由的条目：%s' % sorted(_wl_set - _rs_set)
_all_entries = _re.findall(r"'(results/app/[^']+)'", _wl)
assert len(_all_entries) == len(set(_all_entries)), '白名单仍有重复条目'

# 语法检查（AST）
import ast
ast.parse(src)

print('[app172_guard_patch] 原 %d B / %d 行' % (orig_len, orig_nl))
print('[app172_guard_patch] 新 %d B / %d 行' % (len(src), src.count('\n')))
print('[app172_guard_patch] 去掉重复白名单条目 %d 条' % len(dup_removed))

# ── 落盘：临时文件 + os.replace ────────────────────────────────
tmp = GUARD + '.app172.tmp'
with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(src)
os.replace(tmp, GUARD)
print('[app172_guard_patch] 已写 %s' % GUARD)
