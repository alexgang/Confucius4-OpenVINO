"""APP-158 §2：filter-repo 的 `--blob-callback` **函数体**（不是模块！）。

🔴 filter-repo 把本文件内容当作**函数体** exec 进
   `def callback(blob, _do_not_use_this_var=None):`
   ⇒ 这里**必须**直接写「改 blob.data 的语句」，
   **不能**写 `def callback(...):`（那样定义的函数永远不会被调用
   ⇒ 本轮第一次跑 2 秒跑完却**一句没替**，靠 pickaxe 复核才发现）。

🔴 算法全在 `app158_desen_lib.py`（模块级函数，可被 import）。
   本文件只做 import + 调用。
"""
import sys

_LIB_DIR = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app'
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

import app158_desen_lib as _desen

_desen.apply(blob)
