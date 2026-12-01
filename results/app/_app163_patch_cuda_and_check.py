# -*- coding: utf-8 -*-
"""APP-163 §2 + §3：修 CUDA 边车「不能换目录」与 `--check`/统计口径假绿。

## APP-163 §2（CUDA 边车不能换目录）

reviewer 原话：
  「`cuda_env/pyvenv.cfg` 的 home 写死在开发机路径（sp7 里指向 sp6 的 python）。
    sp6 改名后，连 A 上 sp7 原目录也起不来；解压到客户机任意路径都会坏
    （sp1–sp7 都是这样）。
    修法：启动时按包根改写 pyvenv.cfg，或者不走 venv 启动器、
    直接用包内 python 加 site-packages 路径启动。」

⇒ 本脚本**两条都做**（互为兜底）：
  ① **主路**：**不走 venv 启动器** ⇒ `<包根>/python/python.exe` ＋
     `PYTHONPATH=<包根>/cuda_env/Lib/site-packages`
     ⇒ **完全不依赖 `pyvenv.cfg` 的 `home`** ⇒ 任意路径可用；
  ② **兜底**：仍走 venv 启动器时，**先按包根改写 `pyvenv.cfg`**（幂等）。

## APP-163 §3（假绿）

  ① `--check`：SpecialMVP 的 CUDA 不可用时仍报「环境正常」rc=0
     ⇒ **必须**判失败、rc≠0，且结论里不得出现「环境正常」；
  ② TTS `state=error` 或**提交 0 句**时，不得报「丢弃 0 失败 0」这种中性数字
     ⇒ 必须显式标失败；
  ③ stdout 说写了 `tts.jsonl` ⇒ **必须真存在**，否则只说「未生成」。

## 🔴 写入纪律

两个目标文件都是**纯 LF**（0 CRLF）⇒ 字节层定点替换 ⇒ 行尾形态一字不变。
每条 old 片段**必须唯一命中**（否则零改动）；
写前跑**还原式复核**（new→old 反推 ⇒ 与原始字节逐字节相同）；
写临时文件 → `os.replace` 原子落位；写后 AST 解析 + 不变量复核。
"""
import ast
import io
import os
import shutil
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'

# ══════════════════════════════════════════════════════════════════
# 目标 1：live_caption/tts_cuda.py（APP-163 §2）
# ══════════════════════════════════════════════════════════════════
CUDA_PATCHES = [
    # C1：`_pkg_cuda_env` ⇒ 拆成 `_pkg_cuda_launch` / `_pkg_cuda_env` /
    #     `_pkg_cuda_site` / `_fix_pyvenv_cfg`
    ("""def _pkg_cuda_env() -> str:
    \"\"\"**包内自带**的 CUDA 环境（Special MVP）⇒ 返回包内 python 路径。

    🔴🔴🔳 **Special MVP**（用户 2026-11-13 决定）：**把 NV5050 的推理环境
    打包进去**（`<包根>/cuda_env/`）⇒ 客户机**不依赖**家目录里的
    `_fq3tts_env` ⇒ 优先用它。
    🔴 开发树里没有 `cuda_env/` ⇒ 返回空串 ⇒ 回落老的家目录推导（行为不变）。
    \"\"\"
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        pkg = os.path.dirname(here)          # <pkg>/app/ ⇒ <pkg>
        for cand in (os.path.join(pkg, 'cuda_env', 'Scripts', 'python.exe'),
                     os.path.join(pkg, 'cuda_env', 'python.exe')):
            if os.path.isfile(cand):
                return cand
    except Exception:
        pass
    return ''
""",
     """def _pkg_cuda_launch():
    \"\"\"返回 `(python_exe, site_packages_dir)`：**包内** CUDA 运行时的启动方式。

    🔴🔴🔳 APP-163 §2（reviewer 12-01 从 sp7 复核查到）：
      「`cuda_env/pyvenv.cfg` 的 home 写死在开发机路径（sp7 里指向 sp6 的 python）。
        sp6 改名后，连 A 上 sp7 原目录也起不来；解压到客户机任意路径都会坏
        （sp1–sp7 都是这样）。」

    ⇒ 取 reviewer 给的两条修法里的**第一条**（最稳、且**不写包目录**）：
      ① **不走 venv 启动器** ⇒ 直接用 `<包根>/python/python.exe`
         ＋ `PYTHONPATH=<包根>/cuda_env/Lib/site-packages`
         ⇒ **完全不依赖 `pyvenv.cfg` 的 `home`** ⇒ 任意路径都能起；
      ② **兜底**：`<包根>/cuda_env/Scripts/python.exe`（venv 启动器）
         ⇒ 这条**必须先按包根改写 `pyvenv.cfg`**（见 `_fix_pyvenv_cfg`）。

    ⚠️ 开发树里没有 `cuda_env/` ⇒ 返回 `('', '')` ⇒ 回落家目录推导（行为不变）。
    \"\"\"
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        pkg = os.path.dirname(here)          # <pkg>/app/ ⇒ <pkg>
        env_dir = os.path.join(pkg, 'cuda_env')
        site = os.path.join(env_dir, 'Lib', 'site-packages')
        base_py = os.path.join(pkg, 'python', 'python.exe')
        # ① 主路：包内 python ＋ venv 的 site-packages（不碰 pyvenv.cfg）
        if os.path.isfile(base_py) and os.path.isdir(site):
            return base_py, site
        # ② 兜底：venv 启动器（调用方需先 `_fix_pyvenv_cfg()`）
        for cand in (os.path.join(env_dir, 'Scripts', 'python.exe'),
                     os.path.join(env_dir, 'python.exe')):
            if os.path.isfile(cand):
                return cand, (site if os.path.isdir(site) else '')
    except Exception:
        pass
    return '', ''


def _pkg_cuda_env() -> str:
    \"\"\"（兼容旧调用点）⇒ 只返回包内 python 路径。\"\"\"
    return _pkg_cuda_launch()[0]


def _pkg_cuda_site() -> str:
    \"\"\"包内 `cuda_env/Lib/site-packages`（空串＝没有）。\"\"\"
    return _pkg_cuda_launch()[1]


def _fix_pyvenv_cfg(pkg=None):
    \"\"\"按**当前包根**改写 `cuda_env/pyvenv.cfg`（幂等；失败不抛，返回 bool）。

    🔴 venv 的 `pyvenv.cfg` 里 `home` / `executable` / `command` 是**绝对路径**
      ⇒ 包一换目录就失效 ⇒ 客户机必然起不来。
    ⇒ 把它们改成本包根下的 `python/`（已是目标值就不写 ⇒ 幂等）。
    ⚠️ 包目录**只读**时写不进去 ⇒ 返回 False
      （此时应走「不走 venv 启动器」那条路）。
    \"\"\"
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        pkg = pkg or os.path.dirname(here)
        cfg = os.path.join(pkg, 'cuda_env', 'pyvenv.cfg')
        if not os.path.isfile(cfg):
            return False
        base_py = os.path.join(pkg, 'python', 'python.exe')
        if not os.path.isfile(base_py):
            return False
        with open(cfg, 'r', encoding='utf-8') as f:
            txt = f.read()
        want = {
            'home': os.path.join(pkg, 'python'),
            'executable': base_py,
            'command': '%s -m venv %s' % (base_py,
                                          os.path.join(pkg, 'cuda_env')),
        }
        out = []
        seen = set()
        for line in txt.splitlines():
            k = line.split('=', 1)[0].strip().lower()
            if k in want:
                out.append('%s = %s' % (k, want[k]))
                seen.add(k)
            else:
                out.append(line)
        for k in ('home', 'executable', 'command'):
            if k not in seen:
                out.append('%s = %s' % (k, want[k]))
        new = '\\r\\n'.join(out) + '\\r\\n'
        if new == txt:
            return True
        with open(cfg, 'w', encoding='utf-8', newline='') as f:
            f.write(new)
        return True
    except Exception:
        return False
"""),

    # C2：全局量加 `_PKG_SITE`
    ("""_PKG_ENV_PY = _pkg_cuda_env()
""",
     """_PKG_ENV_PY = _pkg_cuda_env()
_PKG_SITE = _pkg_cuda_site()
"""),

    # C3：新增 `_child_env()`（把 site-packages 放进 PYTHONPATH）
    ("""def python_exe() -> str:
    return ENV_PY
""",
     """def _child_env():
    \"\"\"给子进程（`probe` / 边车）用的环境变量。

    🔴 APP-163 §2：走「不走 venv 启动器」那条路时，
      `cuda_env/Lib/site-packages` **必须**进 `PYTHONPATH`
      ⇒ 否则 `<包根>/python/python.exe` 根本找不到 torch。
    ⚠️ `PYTHONPATH` 排在 `sys.path` 的**标准 site-packages 之前**
      ⇒ venv 里的包优先于基础 python 里的同名包。
    \"\"\"
    env = dict(os.environ)
    if _PKG_SITE:
        _pp = env.get('PYTHONPATH', '')
        env['PYTHONPATH'] = ((_pp + os.pathsep + _PKG_SITE) if _pp
                             else _PKG_SITE)
    return env


def python_exe() -> str:
    return ENV_PY
"""),

    # C4：`probe()` 也要带 PYTHONPATH
    ("""        p = subprocess.run(
            [ENV_PY, '-c',
             'import torch,sys;'
             'sys.stdout.write("%s|%s|%s" % (torch.__version__, torch.version.cuda,'
             ' torch.cuda.is_available()))'],
            capture_output=True, timeout=timeout)
""",
     """        p = subprocess.run(
            [ENV_PY, '-c',
             'import torch,sys;'
             'sys.stdout.write("%s|%s|%s" % (torch.__version__, torch.version.cuda,'
             ' torch.cuda.is_available()))'],
            capture_output=True, timeout=timeout, env=_child_env())
"""),

    # C5：`start()` 走 venv 启动器时，先按包根改写 pyvenv.cfg
    ("""        if not os.path.isfile(self._py):
            raise CudaTTSError('CUDA 环境不存在：%s（见 README 的 CUDA 后端说明）' % self._py)
""",
     """        # 🔴🔴🔳 APP-163 §2：若走的是 **venv 启动器**
        #   （`<包根>/cuda_env/Scripts/python.exe`）⇒ 先按**当前包根**改写
        #   `pyvenv.cfg`（否则 `home` 指向别的目录 ⇒ 换目录必坏）。
        if self._py and 'cuda_env' in self._py:
            _fix_pyvenv_cfg()
        if not os.path.isfile(self._py):
            raise CudaTTSError('CUDA 环境不存在：%s（见 README 的 CUDA 后端说明）' % self._py)
"""),

    # C6：`start()` 的 env 用 `_child_env()`
    ("""        env = dict(os.environ)
        env.setdefault('HF_HUB_OFFLINE', '1')
""",
     """        # 🔴🔴🔳 APP-163 §2：`cuda_env/Lib/site-packages` 必须进 PYTHONPATH
        #   ⇒ 否则走「包内 python」那条路时找不到 torch。
        env = _child_env()
        env.setdefault('HF_HUB_OFFLINE', '1')
"""),

    # C7：`_fix_pyvenv_cfg()` 读文件必须**保留行尾** ⇒ 第二次调用才真正幂等
    #   （文本模式读会把 CRLF 折成 LF ⇒ 每每次都与写出的 CRLF 不等 ⇒ 反复重写）
    ("""        with open(cfg, 'r', encoding='utf-8') as f:
            txt = f.read()
""",
     """        # 🔴 newline='' ⇒ 不替换行尾：否则 CRLF 被折成 LF ⇒ 第二次调用
        #   仍判定「内容不同」⇒ 反复重写（不幂等）。
        with open(cfg, 'r', encoding='utf-8', newline='') as f:
            txt = f.read()
"""),
]

# ══════════════════════════════════════════════════════════════════
# 目标 2：live_caption/live_caption_app.py（APP-163 §3）
# ══════════════════════════════════════════════════════════════════
APP_PATCHES = [
    # A1：`--check` 的 CUDA 段 ⇒ 记录可用性
    ("""    try:
        _cuda_on = package_profile.allow_cuda()
    except Exception:
        _cuda_on = False
    if _cuda_on:
        print('── CUDA 语音后端（Special MVP：包内自带 NV5050 运行时）──')
        try:
            import tts_cuda
            _py = tts_cuda.python_exe()
            print(f'  CUDA 运行时：{_py}')
            print(f'  运行时 python：{"[ OK ] 存在" if os.path.isfile(_py) else "[缺 ] 不存在"}')
            _mdir = os.path.join(PKG_ROOT, 'models', 'tts_cuda')
            print(f'  TTS CUDA 模型：{_mdir}')
            if os.path.isdir(_mdir):
                _nf = sum(len(f) for _, _, f in os.walk(_mdir))
                print(f'  模型文件：{_nf} 个（随包离线可用）')
            else:
                print('  模型文件：[缺 ] 未找到（语音输出无法用 CUDA 后端）')
            _ok, _detail = tts_cuda.probe(timeout=60)
            print(f'  CUDA 可用性：{"[ OK ] " if _ok else "[缺 ] "}{_detail}')
        except Exception as e:
            print(f'  [缺 ] CUDA 后端不可用：{type(e).__name__}: {e}')
        print()
""",
     """    # 🔴🔴🔳 APP-163 §3：CUDA 是否可用（Special MVP 必配项）
    #   None＝本包不含 CUDA（不判）；True/False＝实测结论。
    _cuda_ok = None
    _cuda_detail = ''
    try:
        _cuda_on = package_profile.allow_cuda()
    except Exception:
        _cuda_on = False
    if _cuda_on:
        print('── CUDA 语音后端（Special MVP：包内自带 NV5050 运行时）──')
        try:
            import tts_cuda
            _py = tts_cuda.python_exe()
            print(f'  CUDA 运行时：{_py}')
            print(f'  运行时 python：{"[ OK ] 存在" if os.path.isfile(_py) else "[缺 ] 不存在"}')
            _mdir = os.path.join(PKG_ROOT, 'models', 'tts_cuda')
            print(f'  TTS CUDA 模型：{_mdir}')
            if os.path.isdir(_mdir):
                _nf = sum(len(f) for _, _, f in os.walk(_mdir))
                print(f'  模型文件：{_nf} 个（随包离线可用）')
            else:
                print('  模型文件：[缺 ] 未找到（语音输出无法用 CUDA 后端）')
            _ok, _detail = tts_cuda.probe(timeout=60)
            _cuda_ok = bool(_ok)
            _cuda_detail = str(_detail)
            print(f'  CUDA 可用性：{"[ OK ] " if _ok else "[缺 ] "}{_detail}')
        except Exception as e:
            _cuda_ok = False
            _cuda_detail = '%s: %s' % (type(e).__name__, e)
            print(f'  [缺 ] CUDA 后端不可用：{type(e).__name__}: {e}')
        print()
"""),

    # A2：结论 ⇒ CUDA 不可用必须判失败，且不得出现「环境正常」
    ("""    ok_backends = [k for k, (ok, _) in models.items() if ok]
    print('=' * 68)
    if has_gpu and ok_backends:
        print(f'  结论：环境正常。ASR 可用后端 {len(ok_backends)} 个，'
              f'Intel 集显可用。')
    else:
        if not has_gpu:
            print('  结论：未检测到 Intel 集显，Intel 后端无法运行。')
        if not ok_backends:
            print('  结论：模型文件不完整，请确认包已完整解压。')
    print('=' * 68)
""",
     """    ok_backends = [k for k, (ok, _) in models.items() if ok]
    print('=' * 68)
    # 🔴🔴🔳 APP-163 §3：SpecialMVP 的 `--check` 在 CUDA 不可用时仍报
    #   「环境正常」rc=0 ⇒ **必须**判失败（rc≠0），
    #   且结论里**不得**再出现「环境正常」。
    _fatal = []
    if _cuda_ok is False:
        _fatal.append('CUDA 后端不可用（Special MVP 必配项）：%s' % _cuda_detail)
    if _fatal:
        print('  🔴 结论：**环境不正常**。')
        for _f in _fatal:
            print('    · %s' % _f)
    elif has_gpu and ok_backends:
        print(f'  结论：环境正常。ASR 可用后端 {len(ok_backends)} 个，'
              f'Intel 集显可用。')
    else:
        if not has_gpu:
            print('  结论：未检测到 Intel 集显，Intel 后端无法运行。')
        if not ok_backends:
            print('  结论：模型文件不完整，请确认包已完整解压。')
    print('=' * 68)
    return 1 if _fatal else 0
"""),

    # A3：main() 里 `--check` 必须把 rc 传出去
    ("""    if args.check:
        run_check()
""",
     """    if args.check:
        # 🔴 APP-163 §3：CUDA 不可用 ⇒ `--check` **必须** rc≠0
        sys.exit(run_check() or 0)
"""),

    # A4：TTS 收尾统计 ⇒ state=error / 提交 0 句必须显式标失败
    ("""            print(f'[TTS] 首包 {f(st.get("first_packet_s"))}s  '
                  f'积压 当前 {f(st.get("backlog_s"))}s / 最大 '
                  f'{f(st.get("max_backlog_s"))}s  '
                  f'提交 {st.get("n_submitted")}  播完 {st.get("n_played")}  '
                  f'丢弃 {st.get("n_dropped")}  重启 {st.get("n_restart")}  '
                  f'state={st.get("state")}', flush=True)
""",
     """            # 🔴🔴🔳 APP-163 §3：TTS `state=error` 或**提交 0 句**时，
            #   **不得**报「丢弃 0 失败 0」这种中性数字
            #   ⇒ 必须显式标失败（本臂不算通过）。
            _n_sub = int(st.get('n_submitted') or 0)
            _tts_state = st.get('state')
            if _tts_state == 'error' or _n_sub == 0:
                _verdict = ('  🔴 **TTS 未产出任何句子**'
                            '（state=%s 提交=%d 失败=%d）⇒ 本臂**不算通过**'
                            % (_tts_state, _n_sub,
                               int(st.get('n_failed') or 0)))
            else:
                _verdict = ''
            print(f'[TTS] 首包 {f(st.get("first_packet_s"))}s  '
                  f'积压 当前 {f(st.get("backlog_s"))}s / 最大 '
                  f'{f(st.get("max_backlog_s"))}s  '
                  f'提交 {st.get("n_submitted")}  播完 {st.get("n_played")}  '
                  f'丢弃 {st.get("n_dropped")}  重启 {st.get("n_restart")}  '
                  f'state={st.get("state")}{_verdict}', flush=True)
"""),

    # A5：stdout 说写了 tts.jsonl ⇒ 必须真存在
    ("""            if args.tts_out:
                print(f'[TTS] 语音已写 {args.tts_out}，'
                      f'逐句时间线 {args.tts_out}.tts.jsonl', flush=True)
""",
     """            if args.tts_out:
                # 🔴 APP-163 §3：说写了 `tts.jsonl` ⇒ **必须真存在**
                #   ⇒ 不存在就只说「未生成」（不说假话）。
                _jsonl = args.tts_out + '.tts.jsonl'
                _jmsg = (('，逐句时间线 %s' % _jsonl) if os.path.isfile(_jsonl)
                         else ('，逐句时间线 **未生成**（%s 不存在）' % _jsonl))
                print(f'[TTS] 语音已写 {args.tts_out}{_jmsg}', flush=True)
"""),
]


def apply(path, patches, tag):
    orig = open(path, 'rb').read()
    txt = orig.decode('utf-8')
    nl = '\r\n' if '\r\n' in txt else '\n'
    print('--- %s：原始 bytes=%d  CRLF=%d  bareLF=%d'
          % (os.path.basename(path), len(orig), txt.count('\r\n'),
             txt.count('\n') - txt.count('\r\n')))
    # 备份
    bak = path + '.bak_app163_' + tag
    shutil.copy2(path, bak)
    print('备份 →', bak)

    # 唯一命中
    for i, (old, new) in enumerate(patches, 1):
        c = txt.count(old)
        if c != 1:
            print('[ABORT] %s P%d 命中 %d 次（须恰好 1 次）⇒ 零改动'
                  % (os.path.basename(path), i, c))
            return None, None
    print('%d 条替换全部唯一命中' % len(patches))

    cur = txt
    for old, new in patches:
        cur = cur.replace(old, new, 1)

    # 还原式复核
    back = cur
    for old, new in reversed(patches):
        if back.count(new) != 1:
            print('[ABORT] 还原式复核：new 片段命中异常 ⇒ 零改动')
            return None, None
        back = back.replace(new, old, 1)
    if back != txt:
        print('[ABORT] 还原式复核：字节不等 ⇒ 零改动')
        return None, None
    print('还原式复核：反推后与原始**逐字节相同** ✔')

    # ── 写前不变量：行尾形态（**派生期望**）＋ AST 语法 ──────────────
    #   🔴 补丁加了行 ⇒ bareLF 必然增加 ⇒ 期望值必须由补丁集派生，不能写死。
    #   🔴 这些检查**必须在落盘之前** ⇒ 失败时磁盘字节**一字未变**。
    exp_crlf = txt.count('\r\n') + sum(n.count('\r\n') - o.count('\r\n')
                                       for o, n in patches)
    exp_lf = txt.count('\n') + sum(n.count('\n') - o.count('\n')
                                  for o, n in patches)
    if cur.count('\r\n') != exp_crlf or cur.count('\n') != exp_lf:
        print('[ABORT] 行尾形态与补丁集派生值不符：CRLF %d（期望 %d）/ LF %d（期望 %d）'
              % (cur.count('\r\n'), exp_crlf, cur.count('\n'), exp_lf))
        return None, None
    print('行尾形态符合补丁集派生值：CRLF=%d bareLF=%d'
          % (cur.count('\r\n'), cur.count('\n') - cur.count('\r\n')))
    try:
        ast.parse(cur)
    except SyntaxError as e:
        print('[ABORT] AST 解析失败 ⇒ 零改动：', e)
        return None, None
    print('AST 解析 ✔（写前）')

    # 原子落位
    tmp = path + '.tmp_app163'
    with io.open(tmp, 'wb') as f:
        f.write(cur.encode('utf-8'))
    os.replace(tmp, path)
    now = open(path, 'rb').read()
    if now != cur.encode('utf-8'):
        print('[FAIL] 落盘字节 ≠ 预期')
        return None, None
    try:
        ast.parse(now.decode('utf-8'))
    except SyntaxError as e:
        print('[FAIL] AST 解析失败：', e)
        return None, None
    print('已落位：%s（bytes %d → %d，+%d）'
          % (os.path.basename(path), len(orig), len(now), len(now) - len(orig)))
    return orig, now


def main():
    tag = time.strftime('%Y%m%d_%H%M%S')
    targets = [
        (os.path.join(REPO, 'live_caption', 'tts_cuda.py'), CUDA_PATCHES),
        (os.path.join(REPO, 'live_caption', 'live_caption_app.py'), APP_PATCHES),
    ]
    for path, patches in targets:
        orig, now = apply(path, patches, tag)
        if now is None:
            print('ABORTED at', path)
            return 2
    print('DONE')
    return 0


if __name__ == '__main__':
    sys.exit(main())
