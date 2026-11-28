"""APP-158 §2：filter-repo 的 `--commit-callback` **函数体**（不是模块！）。

🔴 filter-repo 把本文件内容当作**函数体** exec 进
   `def callback(commit, _do_not_use_this_var=None):`
   ⇒ 这里**必须**直接写「改 commit.message 的语句」，
   **不能**写 `def callback(...):`（那样定义的函数永远不会被调用）。

🔴 **为什么必须单独做提交信息**：
   `--blob-callback` 只处理 blob；提交信息（commit message）里也可能有会议原句
   ⇒ 实测 ASR §23 那条 commit 的 message 里有 2 句 ⇒ 只做 blob 回调会漏。

🔴 算法全在 `app158_desen_lib.py`（模块级函数，可被 import）。
   本文件只做 import + 调用。
"""
import sys

_LIB_DIR = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app'
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

import app158_desen_lib as _desen

_desen.scrub_commit(commit)
