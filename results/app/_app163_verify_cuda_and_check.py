# -*- coding: utf-8 -*-
"""APP-163 §2 + §3 的验证（行为级 + 反证组）。

## §2（CUDA 边车换目录）—— **行为级**测试

在临时目录里造一个**假包**（`<pkg>/app/tts_cuda.py` ＋ `<pkg>/python/python.exe`
＋ `<pkg>/cuda_env/pyvenv.cfg`（**home 指向别的目录**，模拟 sp7 指向 sp6）
＋ `<pkg>/cuda_env/Lib/site-packages/` ＋ `<pkg>/cuda_env/Scripts/python.exe`），
然后加载那份 `tts_cuda.py`，断言：
  T1 `_pkg_cuda_launch()` 返回**包内 python**（`<pkg>/python/python.exe`）
     ⇒ **不走 venv 启动器** ⇒ 与 `pyvenv.cfg` 的 home 无关；
  T2 `ENV_PY` 与 T1 一致；
  T3 `_child_env()['PYTHONPATH']` 含**本包**的 site-packages；
  T4 `_fix_pyvenv_cfg()` 把 home/executable/command 改成**本包根**；
  T5 `_fix_pyvenv_cfg()` **幂等**（第二次不改文件）；
  T6 **反证组**：旧代码在同一假包下返回的是 **venv 启动器**
     （`cuda_env/Scripts/python.exe`）⇒ 与新行为**不同**
     ⇒ 证明 T1 的判据**有鉴别力**（不是恒真的空判据）。

## §3（假绿）—— **源码级闸**（真实端到端在 sp8 隔离验证里做）

  T7 `run_check()` 能返回非 0（含 `_fatal` 判定）；
  T8 `main()` 把 `run_check()` 的 rc 交给 `sys.exit`；
  T9 TTS 收尾统计行含「TTS 未产出任何句子」的失败标注；
  T10 `tts.jsonl` 的打印**先判文件是否存在**；
  T11 **反证组**：把补丁反推回旧代码后，T7–T10 必须**全部 FAIL**
     ⇒ 证明这组闸不是恒真。
"""
import ast
import importlib.util
import io
import json
import os
import shutil
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
CUDA_DEV = os.path.join(REPO, 'live_caption', 'tts_cuda.py')
APP_DEV = os.path.join(REPO, 'live_caption', 'live_caption_app.py')
TMPROOT = os.path.join(os.environ.get('TEMP', r'C:\Temp'),
                        '_app163_pkgtest')

checks = []


def ck(name, ok, detail=''):
    checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('  [%s] %s %s' % ('PASS' if ok else 'FAIL', name, detail))


def load_module(path, tag):
    name = '_app163_%s' % tag
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def make_fake_pkg(name, tts_cuda_src):
    """造一个假包：home 指向**别的**目录（模拟 sp7 指向 sp6）。"""
    pkg = os.path.join(TMPROOT, name)
    if os.path.isdir(pkg):
        shutil.rmtree(pkg, ignore_errors=True)
    os.makedirs(os.path.join(pkg, 'app'), exist_ok=True)
    os.makedirs(os.path.join(pkg, 'python'), exist_ok=True)
    os.makedirs(os.path.join(pkg, 'cuda_env', 'Lib', 'site-packages'),
                exist_ok=True)
    os.makedirs(os.path.join(pkg, 'cuda_env', 'Scripts'), exist_ok=True)
    shutil.copy2(tts_cuda_src, os.path.join(pkg, 'app', 'tts_cuda.py'))
    with io.open(os.path.join(pkg, 'python', 'python.exe'), 'wb') as f:
        f.write(b'MZ')
    with io.open(os.path.join(pkg, 'cuda_env', 'Scripts', 'python.exe'),
                 'wb') as f:
        f.write(b'MZ')
    cfg = os.path.join(pkg, 'cuda_env', 'pyvenv.cfg')
    with io.open(cfg, 'w', encoding='utf-8', newline='') as f:
        f.write('home = C:\\nonexistent\\SomeOtherPkg_v1.0\\python\n'
                'include-system-site-packages = false\n'
                'version = 3.12.10\n'
                'executable = C:\\nonexistent\\SomeOtherPkg_v1.0\\python'
                '\\python.exe\n'
                'command = C:\\nonexistent\\SomeOtherPkg_v1.0\\python\\python.exe'
                ' -m venv C:\\nonexistent\\SomeOtherPkg_v1.0\\cuda_env\n')
    return pkg


def test_cuda():
    print('── §2 CUDA 边车换目录（行为级）──')
    if os.path.isdir(TMPROOT):
        shutil.rmtree(TMPROOT, ignore_errors=True)
    os.makedirs(TMPROOT, exist_ok=True)

    # ── 新代码 ────────────────────────────────────────────────────
    pkg = make_fake_pkg('NewPkg_v1.0', CUDA_DEV)
    mod = load_module(os.path.join(pkg, 'app', 'tts_cuda.py'), 'cuda_new')
    py, site = mod._pkg_cuda_launch()
    want_py = os.path.join(pkg, 'python', 'python.exe')
    want_site = os.path.join(pkg, 'cuda_env', 'Lib', 'site-packages')
    ck('T1 `_pkg_cuda_launch()` 返回**包内 python**（不走 venv 启动器）',
       os.path.normcase(py) == os.path.normcase(want_py),
       'got=%s' % py)
    ck('T1b 返回的 site-packages 是**本包**的',
       os.path.normcase(site) == os.path.normcase(want_site), 'got=%s' % site)
    ck('T2 `ENV_PY` 与包内 python 一致',
       os.path.normcase(mod.ENV_PY) == os.path.normcase(want_py),
       'ENV_PY=%s' % mod.ENV_PY)
    _pp = mod._child_env().get('PYTHONPATH', '')
    ck('T3 `_child_env()` 的 PYTHONPATH 含本包 site-packages',
       os.path.normcase(want_site) in os.path.normcase(_pp), 'PYTHONPATH=%s' % _pp)

    cfg = os.path.join(pkg, 'cuda_env', 'pyvenv.cfg')
    ok_fix = mod._fix_pyvenv_cfg()
    txt = io.open(cfg, encoding='utf-8', newline='').read()
    ck('T4 `_fix_pyvenv_cfg()` 把 home/executable/command 改成**本包根**',
       ok_fix and ('home = %s' % os.path.join(pkg, 'python')) in txt
       and (want_py in txt) and ('C:\\nonexistent' not in txt),
       'ok=%s' % ok_fix)
    before = os.path.getmtime(cfg)
    btxt = txt
    time.sleep(0.05)
    mod._fix_pyvenv_cfg()
    ck('T5 `_fix_pyvenv_cfg()` **幂等**（第二次不改文件）',
       io.open(cfg, encoding='utf-8', newline='').read() == btxt
       and os.path.getmtime(cfg) == before,
       'mtime unchanged=%s' % (os.path.getmtime(cfg) == before))

    # ── 反证组：旧代码在同一假包下的行为 ─────────────────────────
    #   「旧代码」= **引入 §2 修复那个提交的父版本**
    #   （不能用 HEAD —— HEAD 已含修复；也不能用「最新的 .bak」
    #     —— 那可能已含本轮其它小修）。
    old_src = None
    import subprocess
    r = subprocess.run(['git', 'log', '--format=%H %s', '--',
                        'live_caption/tts_cuda.py'], cwd=REPO,
                       capture_output=True, text=True)
    fix_commit = None
    for line in r.stdout.splitlines():
        h, _sep, subj = line.partition(' ')
        if 'APP-163 §2' in subj or 'APP-163' in subj and '§2' in subj:
            fix_commit = h
            break
    if fix_commit:
        r2 = subprocess.run(['git', 'show',
                             '%s^:live_caption/tts_cuda.py' % fix_commit],
                            cwd=REPO, capture_output=True)
        if r2.returncode == 0 and r2.stdout:
            old_src = os.path.join(TMPROOT, '_old_tts_cuda.py')
            with io.open(old_src, 'wb') as f:
                f.write(r2.stdout)
            print('   （旧代码取自 %s^）' % fix_commit[:8])
    if old_src and os.path.isfile(old_src):
        pkg_old = make_fake_pkg('OldPkg_v1.0', old_src)
        mod_old = load_module(os.path.join(pkg_old, 'app', 'tts_cuda.py'),
                              'cuda_old')
        old_py = mod_old._pkg_cuda_env()
        venv_launcher = os.path.normcase(
            os.path.join(pkg_old, 'cuda_env', 'Scripts', 'python.exe'))
        ck('T6 反证组：旧代码（git HEAD 版）返回 **venv 启动器**'
           '（⇒ 与新行为不同，判据有鉴别力）',
           os.path.normcase(old_py) == venv_launcher
           and os.path.normcase(old_py) != os.path.normcase(
               os.path.join(pkg_old, 'python', 'python.exe')),
           'old_ENV_PY=%s' % old_py)
    else:
        ck('T6 反证组：旧代码对比', False, '取不到 git HEAD 的旧版本')

    shutil.rmtree(TMPROOT, ignore_errors=True)


def _find_func(tree, name):
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


def _src_of(node):
    return ast.get_source_segment(SRC_APP, node) or ''


def test_check():
    print('── §3 --check / 统计口径（源码级闸 + 反证组）──')
    global SRC_APP
    src = io.open(APP_DEV, encoding='utf-8', newline='').read()
    SRC_APP = src
    tree = ast.parse(src)

    fn = _find_func(tree, 'run_check')
    ck('T7 `run_check()` 存在且**能返回非 0**（含 `_fatal` 判定）',
       fn is not None and '_fatal' in _src_of(fn)
       and 'return 1 if _fatal else 0' in _src_of(fn),
       'has_return=%s' % (fn is not None and 'return' in _src_of(fn)))

    fn_main = _find_func(tree, 'main')
    ck('T8 `main()` 把 `run_check()` 的 rc 交给 `sys.exit`',
       fn_main is not None and 'sys.exit(run_check()' in _src_of(fn_main),
       'found=%s' % (fn_main is not None
                     and 'sys.exit(run_check()' in _src_of(fn_main)))

    ck('T9 TTS 收尾统计行含「TTS 未产出任何句子」的失败标注',
       'TTS 未产出任何句子' in src and '_verdict' in src,
       'found=%s' % ('TTS 未产出任何句子' in src))

    ck('T10 `tts.jsonl` 的打印**先判文件是否存在**',
       '.tts.jsonl' in src and 'os.path.isfile(_jsonl)' in src,
       'found=%s' % ('os.path.isfile(_jsonl)' in src))

    # ── 反证组：反推回旧代码 ⇒ T7–T10 必须全 FAIL ─────────────────
    sys.path.insert(0, os.path.join(REPO, 'results', 'app'))
    try:
        import importlib
        m = importlib.import_module('_app163_patch_cuda_and_check')
    except Exception as e:
        ck('T11 反证组（反推补丁表）', False, '%s: %s' % (type(e).__name__, e))
        return
    old = src
    ok_rev = True
    for o, n in reversed(m.APP_PATCHES):
        if old.count(n) != 1:
            ok_rev = False
            break
        old = old.replace(n, o, 1)
    if not ok_rev:
        ck('T11 反证组（反推补丁表）', False, '反推失败')
        return
    o_tree = ast.parse(old)
    o_run = _find_func(o_tree, 'run_check')
    o_main = _find_func(o_tree, 'main')
    fails = 0
    for name, cond in [
        ('T7', o_run is not None and 'return 1 if _fatal else 0'
         in (_src_of(o_run) if o_run else '')),
        ('T8', o_main is not None and 'sys.exit(run_check()'
         in (_src_of(o_main) if o_main else '')),
        ('T9', 'TTS 未产出任何句子' in old),
        ('T10', 'os.path.isfile(_jsonl)' in old),
    ]:
        if not cond:
            fails += 1
    ck('T11 反证组：旧代码上 T7–T10 **全部 FAIL**（判据有鉴别力）',
       fails == 4, 'n_fail=%d（期望 4）' % fails)


def main():
    test_cuda()
    test_check()
    n_pass = sum(1 for c in checks if c['pass'])
    n_fail = len(checks) - n_pass
    print('APP163 §2/§3 VERIFY: PASS %d / FAIL %d' % (n_pass, n_fail))
    dst = os.path.join(REPO, 'results', 'app', 'app163_cuda_check_verify.json')
    with io.open(dst, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps({'checks': checks, 'n_pass': n_pass,
                            'n_fail': n_fail}, ensure_ascii=False, indent=2))
    print('WROTE', dst)
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
