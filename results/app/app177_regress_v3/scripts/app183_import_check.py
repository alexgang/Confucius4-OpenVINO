# -*- coding: utf-8 -*-
r"""APP-183 §1：**源包目录的第三方 import 全量检查**（一次补齐，不撞一个修一个）。

口径（reviewer 原话）：
  「重打前在源包目录跑一次 import 检查：用包内 python 把 ext/bridge、live_caption
    运行时会 import 的第三方包全 import 一遍，缺什么一次补齐，而不是撞一个修一个。
    回报补了哪些包和版本。」

做法：
  ① **静态收集**：扫包内 `app/` 与 `ext/` 下所有 `.py` 的 `import X` / `from X import ...`
     ⇒ 取顶层名 ⇒ 排除标准库与包自身模块 ⇒ 得到「运行时会 import 的第三方顶层名」集合；
  ② **真跑**：用**包内 python** 逐个 `import X`（`-c` 一次导全部，失败则逐个定位）
     ⇒ 记录每个的 ok/fail + 版本 + 文件位置；
  ③ 失败的**按需补齐**：本脚本只**报告**，不自动装（安装由调用方按报告执行 ⇒ 避免
     脚本自己往客户包里塞东西）。

纪律：
- **用包内 python**（APP-120：依赖只随包分发 ⇒ 外部 python 是假 FAIL）；
- 不在 CPU 上跑推理（这里只 import，不加载模型）；
- 产物：`<out>.json` + `<out>.log`。
"""
import argparse
import ast
import io
import json
import os
import re
import subprocess
import sys
import sysconfig

ap = argparse.ArgumentParser()
ap.add_argument('--pkg', required=True, help='源包目录（客户包根）')
ap.add_argument('--out', required=True, help='结果 json 路径')
ap.add_argument('--no-install', action='store_true',
                help='只报告，不做任何补齐（本脚本本来就不装，保留占位）')
a = ap.parse_args()

PKG = os.path.abspath(a.pkg)
PY = os.path.join(PKG, 'python', 'python.exe')
assert os.path.isfile(PY), PY
APP = os.path.join(PKG, 'app')
EXT = os.path.join(PKG, 'ext')

# ── 包自身模块名（不当作第三方） ───────────────────────────────
own = set()
for d in (APP, EXT):
    for dp, _dn, fn in os.walk(d):
        for f in fn:
            if f.endswith('.py'):
                own.add(os.path.splitext(f)[0])
        # 目录当包（有 __init__.py）
        if os.path.isfile(os.path.join(dp, '__init__.py')):
            own.add(os.path.basename(dp))

STDLIB = set(sys.stdlib_module_names) | {'__future__', '__main__'}

# ── ① 静态收集 import 目标 ─────────────────────────────────────
targets = {}
for d in (APP, EXT):
    for dp, _dn, fn in os.walk(d):
        for f in fn:
            if not f.endswith('.py'):
                continue
            fp = os.path.join(dp, f)
            rel = os.path.relpath(fp, PKG)
            try:
                src = open(fp, encoding='utf-8', errors='replace').read()
                tree = ast.parse(src)
            except Exception:
                continue
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [al.name for al in node.names]
                elif isinstance(node, ast.ImportFrom):
                    if node.level:      # 相对 import ⇒ 包内
                        continue
                    if node.module:
                        names = [node.module]
                for nm in names:
                    top = nm.split('.')[0]
                    if not top or top in STDLIB or top in own:
                        continue
                    targets.setdefault(top, []).append(rel)

# ── ② 真跑：包内 python 逐个 import ───────────────────────────
probe = (
    'import json,sys,importlib\n'
    'out={}\n'
    'for m in json.loads(sys.argv[1]):\n'
    '    try:\n'
    '        mod=importlib.import_module(m)\n'
    '        v=getattr(mod,"__version__",None)\n'
    '        out[m]={"ok":True,"version":v,"file":getattr(mod,"__file__",None)}\n'
    '    except BaseException as e:\n'
    '        out[m]={"ok":False,"err":type(e).__name__+": "+str(e)[:300]}\n'
    'sys.stdout.write(json.dumps(out,ensure_ascii=False))\n'
)
names = sorted(targets)
r = subprocess.run([PY, '-c', probe, json.dumps(names)],
                   capture_output=True, text=True, encoding='utf-8',
                   errors='replace', timeout=900, cwd=APP)
try:
    res = json.loads(r.stdout)
except Exception:
    res = {}

ok = [n for n in names if res.get(n, {}).get('ok')]
bad = [n for n in names if not res.get(n, {}).get('ok')]

doc = {
    'suite': 'APP-183 §1 source-package third-party import check',
    'pkg': PKG,
    'pkg_python': PY,
    'pkg_python_version': subprocess.run(
        [PY, '-c', 'import sys;print(sys.version)'],
        capture_output=True, text=True).stdout.strip(),
    'n_targets': len(names),
    'targets': names,
    'importers': {k: sorted(set(v))[:6] for k, v in sorted(targets.items())},
    'ok': {n: res.get(n) for n in ok},
    'missing': {n: res.get(n) for n in bad},
    'pass': len(bad) == 0,
    'total': len(names),
    'note': ('只报告不自动安装（安装由调用方按本报告执行）'
             if not a.no_install else 'no-install 模式'),
    'rc': r.returncode,
    'stderr_tail': (r.stderr or '')[-2000:],
}
with io.open(a.out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(doc, ensure_ascii=False, indent=2))
print(json.dumps({'targets': len(names), 'ok': len(ok), 'missing': len(bad),
                  'missing_names': bad, 'out': a.out}, ensure_ascii=False))
sys.exit(0 if not bad else 1)
