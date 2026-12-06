# -*- coding: utf-8 -*-
"""APP-172 §3 e：**修掉工具脚本白名单不生效的真缺陷**。

## 实测根因（本轮实跑出来的）

§3 e 把 `results/**` 下的 `.py/.sh/.ps1` 也改成**默认拦**，并把必要的
工具脚本开白名单。但 `results_raw_violation()` 里有：

    if ext not in _RESULTS_RAW_EXT:      # _RESULTS_RAW_EXT = ('.json','.md','.txt')
        return None

⇒ **`.py` 直接 return None（放行）** ⇒ 白名单对 `.py` **根本没被检查**
⇒ ① 白名单里的工具脚本「放行」是**假放行**（靠早退，不是靠白名单）；
② 更糟：**没登记进白名单的 `.py` 也放行** ⇒ §3 e 的「默认拦」**没生效**。

⇒ 修法：把**工具脚本扩展名**也纳入路径闸的判定范围
  （`_RESULTS_RAW_EXT` 增加 `.py/.sh/.ps1`），并让白名单检查**对它们同样生效**
  ⇒ ① 工具脚本必须登记进白名单才放行；② 没登记的 `.py` 被拦。

🔴 同时保持 APP-170 §2 的原意：**白名单只豁免路径闸，不豁免内容闸**
⇒ 含会议原句的工具脚本照样被内容闸拦。
"""
import io
import os
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GUARD = os.path.join(REPO, 'results', 'app', 'app163_commit_guard.py')

src = io.open(GUARD, encoding='utf-8', newline='').read()
orig = len(src)
assert '\r\n' not in src

OLD_EXT = """#: 参与路径闸判定的扩展名（reviewer 明示：含识别文本或译文的 .json/.md/.txt）
_RESULTS_RAW_EXT = ('.json', '.md', '.txt')"""
NEW_EXT = """#: 参与路径闸判定的扩展名（reviewer 明示：含识别文本或译文的 .json/.md/.txt）
#: 🔴 APP-172 §3 e：`.py/.sh/.ps1` **同样默认拦** ⇒ 也纳入判定范围
#:   （否则它们会**绕过白名单检查** ⇒ 「默认拦」形同虚设）
_RESULTS_RAW_EXT = ('.json', '.md', '.txt') + _TOOL_SCRIPT_EXTS"""

OLD_WL = """    if p in RESULTS_PATH_WHITELIST:
        # 🔴 APP-172 §3 e：**必须登记理由**（fail-closed）"""
NEW_WL = """    # ── 白名单（结论类小文件 / 必要的工具脚本）──────────────────
    #   🔴 APP-172 §3 e：**必须登记理由**（fail-closed）
    if p in RESULTS_PATH_WHITELIST:
        # 🔴 APP-172 §3 e：**必须登记理由**（fail-closed）"""

#: 默认拦截的 return 语句（**用程序化定位**，避免中文标点/破折号写错）
_m1 = "RESULTS_PATH_WHITELIST "
_i = src.index(_m1, src.index('def results_raw_violation'))
# 找到该 return 语句的完整范围（到 `% ext)` 为止）
_j = src.index('% ext)', _i) + len('% ext)')
OLD_RETURN = src[_i - 40:_j]
NEW_RETURN = (OLD_RETURN[:-len('% ext)')]
               + '\n            \'（APP-172 §3 e：.py/.sh/.ps1 同样默认拦）\' % ext)')

# ── 🔴 追加：`path_violation()` 里也要认白名单 ──────────────────
#   否则 `.py` 走到 `RESULTS_ALLOW_EXT`（已不含 .py）⇒ **白名单里的
#   工具脚本会被当成「未列入保留清单的类型」拦住** ⇒ 白名单形同虚设。
_OLD_PV = """        if base.lower() in RESULTS_ALLOW_NAMES:
            return None
        if ext in RESULTS_ALLOW_EXT:
            return None"""
_NEW_PV = """        if base.lower() in RESULTS_ALLOW_NAMES:
            return None
        # ── 白名单（结论类小文件 / 必要的工具脚本）─────────────
        #   🔴 APP-172 §3 e：`.py/.sh/.ps1` 默认拦 ⇒ 工具脚本必须
        #     **登记进白名单**才放行 ⇒ 这里显式认白名单。
        if p in RESULTS_PATH_WHITELIST:
            if p not in RESULTS_PATH_WHITELIST_REASONS:
                return ('白名单条目**未登记理由**（APP-172 §3 e）'
                        '⇒ 必须在 RESULTS_PATH_WHITELIST_REASONS 逐条写明')
            if size is not None and size > _WHITELIST_MAX_BYTES:
                return ('白名单文件超过大小上限（%d B > %d B）⇒ 白名单失效'
                        % (size, _WHITELIST_MAX_BYTES))
            return None
        if ext in RESULTS_ALLOW_EXT:
            return None"""

REPL = [(OLD_EXT, NEW_EXT, 'raw-ext'),
        (OLD_WL, NEW_WL, 'whitelist-block'),
        (OLD_RETURN, NEW_RETURN, 'default-return'),
        (_OLD_PV, _NEW_PV, 'path-violation-whitelist')]

for old, new, label in REPL:
    n = src.count(old)
    if n != 1:
        print('[FAIL] 锚点 %s 命中 %d 次（应为 1）⇒ 零改动' % (label, n))
        sys.exit(1)

for old, new, _label in REPL:
    src = src.replace(old, new, 1)

# `_TOOL_SCRIPT_EXTS` 必须**定义在** `_RESULTS_RAW_EXT` 之前
i_tool = src.index('_TOOL_SCRIPT_EXTS = (')
i_raw = src.index('_RESULTS_RAW_EXT = ')
assert i_tool < i_raw, '_TOOL_SCRIPT_EXTS 必须定义在 _RESULTS_RAW_EXT 之前'

assert '\r\n' not in src

import ast
ast.parse(src)

# ── 真不变量（在内存里验证）────────────────────────────────────
import importlib.util
import types

mod = types.ModuleType('guard_probe')
mod.__file__ = GUARD
exec(compile(src, GUARD, 'exec'), mod.__dict__)

# ① 白名单里的工具脚本 ⇒ 放行
v = mod.path_violation('results/app/app163_commit_guard.py', size=1024)
assert v is None, '白名单工具脚本应放行，实际 %r' % v
# ② **没登记**的 .py ⇒ 必须被拦（§3 e 的核心）
v = mod.path_violation('results/app/not_registered_tool.py', size=1024)
assert v is not None, '未登记的 .py 应被拦，实际 %r' % v
# ③ 没登记的 .json ⇒ 仍被拦
v = mod.path_violation('results/app/not_registered.json', size=1024)
assert v is not None
# ④ 已登记的 .json ⇒ 放行
v = mod.path_violation('results/app/app171_matrix.json', size=1024)
assert v is None, 'v=%r' % v
# ⑤ 超大小上限 ⇒ 白名单失效
v = mod.path_violation('results/app/app171_matrix.json',
                        size=mod._WHITELIST_MAX_BYTES + 1)
assert v is not None
# ⑥ 反证：把白名单里的一条**删掉** ⇒ 同一路径必须变成「被拦」
#   （证明判据确实在起作用，不是恒放行）
saved = mod.RESULTS_PATH_WHITELIST
mod.RESULTS_PATH_WHITELIST = set(saved) - {'results/app/app171_matrix.json'}
v = mod.path_violation('results/app/app171_matrix.json', size=1024)
assert v is not None, '移出白名单后应被拦，实际 %r' % v
mod.RESULTS_PATH_WHITELIST = saved
print('[app172_fix_guard_toolscripts] 真不变量 6 项全过（含反证）')

print('[app172_fix_guard_toolscripts] 原 %d B → 新 %d B' % (orig, len(src)))
tmpf = GUARD + '.app172.tmp'
with io.open(tmpf, 'w', encoding='utf-8', newline='\n') as f:
    f.write(src)
os.replace(tmpf, GUARD)
print('[app172_fix_guard_toolscripts] 已写 %s' % GUARD)
