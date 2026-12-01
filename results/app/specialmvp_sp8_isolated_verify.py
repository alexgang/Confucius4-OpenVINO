# -*- coding: utf-8 -*-
"""SpecialMVP **sp8** 的**包外路径隔离验证**（APP-163 §5 新门禁）。

reviewer 原话（APP-163 §5）：
  「不要发 sp7。修完 1–4 后出 SpecialMVP **sp8**，并按新门禁验：
    包外路径隔离解压，--check，App CLI 60 s CUDA 配音 n_error=0。」

本脚本分三段（设备段要占 GPU ⇒ **必须**在 MACHINE_LOCK 下跑）：

  `--stage extract`（默认；**不占设备**）
    ① 把 sp8 的 zip **解压到包外路径**（不是包目录本身）
    ② 静态闸：解压件与**开发树**逐字节相同（含 §1/§2/§3 三处修复）
    ③ **隔离闸（APP-163 §2）**：解压件的 `cuda_env/pyvenv.cfg` 的 home
       仍指向**出包时的旧路径** ⇒ 运行一次包内 python 之后
       ⇒ 必被改写成**解压后的新路径** ⇒ 证明「换目录能自愈」。

  `--stage check`（占设备；需 MACHINE_LOCK）
    ④ 用**解压件自己的 python** 跑 `--check`
       ⇒ rc == 0；输出含「CUDA 可用性：[ OK ]」；**不含**「环境不正常」。

  `--stage cli`（占设备；需 MACHINE_LOCK）
    ⑤ 用**解压件**跑 App CLI 60 s、TTS 设备 = CUDA
       ⇒ `失败 N` 计数 == 0；输出 wav 的 RMS **不是静音**。

## 纪律

- 🔴 **必须用包内 python**（依赖只随包分发 ⇒ 外部 python 会假 FAIL）。
- 🔴 设备段一律**在 MACHINE_LOCK 下**跑（不与别的模块抢设备）。
- 证据落盘 `results/app/specialmvp_sp8_isolated_verify.json`。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
ZIP = HOME + '/shared/specialmvp/Confucius4_LiveCaption_SpecialMVP_v1.0-sp8.zip'
PKG_NAME = 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp8'
BUILD_PKG = HOME + '/' + PKG_NAME
DEV = REPO + '/live_caption'
EXTRACT_BASE = HOME + '/shared/app163_isolated'
# 🔴 **每轮用新的解压目录**（不做 rmtree）⇒
#   ① 避开本机「批量删除安全闸」（>50 个文件会被拦）；
#   ② 每次都是**全新路径** ⇒ 隔离性更强（不会用到上轮的残留）。
ISOLATE_STATE = REPO + '/results/app/app163_isolated_path.json'
EXTRACT_ROOT = ''
OUT_JSON = REPO + '/results/app/specialmvp_sp8_isolated_verify.json'
AUDIO = REPO + '/test_audio/app119_clip_0_60.wav'
CLI_SECONDS = int(os.environ.get('APP163_CLI_SECONDS', '150'))

gates = []
CURRENT_STAGE = 'extract'
RESET = False


def gate(name, ok, detail=''):
    gates.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('  [%s] %s %s' % ('PASS' if ok else 'FAIL', name, detail))
    return bool(ok)


def run(cmd, cwd=None, timeout=None, env=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace',
                       timeout=timeout, env=env)
    return r.returncode, r.stdout, r.stderr


# ══════════════════════════════════════════════════════════════════
def stage_extract():
    print('── ① 解压到包外路径 ──')
    if not os.path.isfile(ZIP):
        print('ZIP 不存在：%s' % ZIP)
        return 2
    global EXTRACT_ROOT
    EXTRACT_ROOT = os.path.join(
        EXTRACT_BASE, 'r' + time.strftime('%Y%m%d_%H%M%S'))
    os.makedirs(EXTRACT_ROOT, exist_ok=True)
    with io.open(ISOLATE_STATE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(EXTRACT_ROOT)
    print('解压根：%s' % EXTRACT_ROOT)
    t0 = time.time()
    with zipfile.ZipFile(ZIP, 'r') as zf:
        n_entries = len(zf.namelist())
        zf.extractall(EXTRACT_ROOT)
    pkg = os.path.join(EXTRACT_ROOT, PKG_NAME)
    stage_static(pkg, n_entries)
    print('── ③ 隔离闸（APP-163 §2）：换目录自愈 ──')
    stage_isolation(pkg, os.path.join(pkg, 'cuda_env', 'pyvenv.cfg'))
    print('── ③ 隔离闸（APP-163 §2）：换目录自愈 ──')
    stage_isolation(pkg, cfg, home_before)

    save({'extract_root': EXTRACT_ROOT, 'pkg': pkg,
          'n_entries_zip': n_entries, 'n_files_extracted': n_files,
          'home_before': home_before, 'home_after': home_after,
          'extract_s': round(time.time() - t0, 1)})
    return 0


# ══════════════════════════════════════════════════════════════════
def _isolated_root():
    """取上一轮 extract 落下的解压根（**不重新解压**）。"""
    if os.path.isfile(ISOLATE_STATE):
        try:
            p = json.load(io.open(ISOLATE_STATE, encoding='utf-8')).get(
                'extract_root', '')
        except Exception:
            p = ''
        if p and os.path.isdir(p):
            return p
    return ''


def stage_static(pkg, n_entries=None):
    """静态闸（解压件与开发树一致 ＋ §1 修复在位）—— **不占设备**，可单独重跑。"""
    print('── ② 静态闸：解压件 == 开发树 ──')
    gate('E1 解压目录存在', os.path.isdir(pkg), pkg)
    n_files = 0
    for dp, dn, fn in os.walk(pkg):
        n_files += len(fn)
    if n_entries:
        gate('E2 解压后文件数 == zip 条目数', n_files == n_entries,
             'files=%d entries=%d' % (n_files, n_entries))
    gate('E3 解压路径**不在**出包目录内（真隔离）',
         os.path.abspath(pkg) != os.path.abspath(BUILD_PKG), pkg)
    for f in ('tts_worker.py', 'tts_cuda.py', 'live_caption_app.py'):
        a = os.path.join(pkg, 'app', f)
        b = os.path.join(DEV, f)
        same = (io.open(a, 'rb').read() == io.open(b, 'rb').read())
        gate('E4 解压件 app/%s 与开发树**逐字节相同**' % f, same, '')
    tw = io.open(os.path.join(pkg, 'app', 'tts_worker.py'),
                 encoding='utf-8').read()
    i0 = tw.find('    def _telemetry_snapshot(')
    i1 = tw.find('\r\n    def ', i0 + 10)
    body = tw[i0:i1] if i0 >= 0 else ''
    gate('E5 解压件 tts_worker 的 _telemetry_snapshot 已修（无 _app123_limiter）',
         bool(body) and '_app123_limiter' not in body
         and 'limiter=None' in body, '')
    tc = io.open(os.path.join(pkg, 'app', 'tts_cuda.py'), encoding='utf-8').read()
    gate('E6 解压件 tts_cuda 有 `_pkg_cuda_launch` / `_fix_pyvenv_cfg`',
         '_pkg_cuda_launch' in tc and '_fix_pyvenv_cfg' in tc, '')


def stage_isolation(pkg, cfg, home_before=''):
    """🔴 隔离闸（APP-163 §2）：**换目录自愈**（可脱离解压单独重跑）。

    🔴 **出厂值从 zip 里读**（不读解压件）：
      解压件的 pyvenv.cfg 会被上一次运行**改写**（自愈已生效）
      ⇒ 读解压件会拿到「已改写」的值 ⇒ E7 变成**状态相关**的判据（假 FAIL）。
      ⇒ 出厂值必须直接取自 zip 的条目（永远可复现）。
    """
    print('── ③ 隔离闸（APP-163 §2）：换目录自愈 ──')
    if not os.path.isfile(cfg):
        gate('E7 出厂 pyvenv.cfg 存在', False, cfg)
        return

    def home_of(text):
        for line in text.splitlines():
            if line.lower().startswith('home'):
                return line.split('=', 1)[1].strip()
        return ''

    # 出厂值：直接从 zip 读
    factory_home = ''
    if os.path.isfile(ZIP):
        with zipfile.ZipFile(ZIP, 'r') as zf:
            entry = PKG_NAME + '/cuda_env/pyvenv.cfg'
            try:
                factory_home = home_of(
                    zf.read(entry).decode('utf-8', 'replace'))
            except KeyError:
                factory_home = ''
    gate('E7 **zip 内出厂** pyvenv.cfg 的 home 指向**出包路径**（≠解压路径）',
         bool(factory_home)
         and os.path.abspath(factory_home) != os.path.abspath(
             os.path.join(pkg, 'python')),
         'factory_home=%s' % factory_home)

    py = os.path.join(pkg, 'python', 'python.exe')
    rc, so, se = run([py, '-s', '-c',
                       'import sys; sys.path.insert(0, %r); import tts_cuda; '
                       'print("ENV_PY=" + tts_cuda.python_exe()); '
                       'print("SITE=" + tts_cuda._pkg_cuda_site()); '
                       'print("FIX=" + str(tts_cuda._fix_pyvenv_cfg()))'
                       % os.path.join(pkg, 'app')],
                      timeout=180)
    after = io.open(cfg, encoding='utf-8', newline='').read()
    home_after = home_of(after)

    def same_path(a, b):
        """🔴 路径比较必须**归一化分隔符与大小写**
        （实测踩坑：输出用反斜杠、判据用正斜杠 ⇒ 假 FAIL）。"""
        if not a or not b:
            return False
        na = os.path.normcase(os.path.abspath(a.replace('/', os.sep)))
        nb = os.path.normcase(os.path.abspath(b.replace('/', os.sep)))
        return na == nb

    gate('E8 自愈后 pyvenv.cfg 的 home == **解压路径**',
         bool(home_after) and same_path(home_after,
                                        os.path.join(pkg, 'python')),
         'factory_home=%s ⇒ home_after=%s' % (factory_home, home_after))
    env_py = ''
    site = ''
    for line in (so or '').splitlines():
        if line.startswith('ENV_PY='):
            env_py = line[len('ENV_PY='):].strip()
        elif line.startswith('SITE='):
            site = line[len('SITE='):].strip()
    gate('E9 解压件的 ENV_PY 指向**解压路径**内的 python（不指向出包路径）',
         rc == 0 and same_path(env_py, os.path.join(pkg, 'python',
                                                     'python.exe')),
         'ENV_PY=%s' % env_py)
    gate('E10 解压件的 site-packages 指向**解压路径**内的 cuda_env',
         rc == 0 and same_path(site, os.path.join(pkg, 'cuda_env',
                                                  'Lib', 'site-packages')),
         'SITE=%s' % site)


def stage_check():
    global EXTRACT_ROOT
    EXTRACT_ROOT = _isolated_root()
    if not EXTRACT_ROOT:
        print('没有解压件 ⇒ 先跑 --stage extract')
        return 2
    pkg = os.path.join(EXTRACT_ROOT, PKG_NAME)
    print('── ④ --check（用解压件自己的 python）──')
    py = os.path.join(pkg, 'python', 'python.exe')
    app = os.path.join(pkg, 'app', 'live_caption_app.py')
    env = dict(os.environ)
    env['PYTHONNOUSERSITE'] = '1'
    env['PYTHONUTF8'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONPATH'] = ''
    env['PYTHONHOME'] = ''
    t0 = time.time()
    rc, so, se = run([py, '-s', app, '--check'], cwd=pkg, timeout=600, env=env)
    out = (so or '') + (se or '')
    print(out[-2500:])
    gate('C1 --check rc == 0（CUDA 可用时不得判失败）', rc == 0, 'rc=%d' % rc)
    gate('C2 --check 输出含「CUDA 可用性：[ OK ]」',
         'CUDA 可用性：[ OK ]' in out, '')
    gate('C3 --check 输出**不含**「环境不正常」', '环境不正常' not in out, '')
    gate('C4 --check 输出含「结论：环境正常」', '结论：环境正常' in out, '')
    save({'check_rc': rc, 'check_s': round(time.time() - t0, 1),
          'check_tail': _scrub(out[-6000:])}, stage='check')
    return 0


# ══════════════════════════════════════════════════════════════════
def stage_cli():
    global EXTRACT_ROOT
    EXTRACT_ROOT = _isolated_root()
    if not EXTRACT_ROOT:
        print('没有解压件 ⇒ 先跑 --stage extract')
        return 2
    pkg = os.path.join(EXTRACT_ROOT, PKG_NAME)
    print('── ⑤ App CLI 60 s（CUDA 配音）──')
    if not os.path.isfile(AUDIO):
        print('音频不存在：%s' % AUDIO)
        return 2
    outdir = os.path.join(EXTRACT_ROOT, '_out')
    os.makedirs(outdir, exist_ok=True)
    wav = os.path.join(outdir, 'sp8_cli_tts.wav')
    py = os.path.join(pkg, 'python', 'python.exe')
    app = os.path.join(pkg, 'app', 'live_caption_app.py')
    env = dict(os.environ)
    env['PYTHONNOUSERSITE'] = '1'
    env['PYTHONUTF8'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONPATH'] = ''
    env['PYTHONHOME'] = ''
    # 🔴 **--loop**：CUDA 边车**首次加载 72.5 s**（含 CUDA graph 捕获）
    #   ⇒ 60 s 音频在 TTS 就绪**之前**就播完了 ⇒ 提交 0 句 ⇒ 判据变空转。
    #   ⇒ 让 60 s 音频**循环**、窗口拉长到 TTS 就绪之后
    #   ⇒ 这样「CUDA 配音」才真的发生（提交 > 0 句、wav 非静音）。
    # 🔴 `--translate zh`：**TTS 播的是「译文」** ⇒ 不开翻译 ⇒ 提交 0 句
    #   （`--translate` 默认就是 `off` ⇒ 上一轮实测「提交 0」就是这个原因）
    cmd = [py, '-s', app, '--cli', '--file', AUDIO, '--loop',
           '--max-seconds', str(CLI_SECONDS),
           '--translate', 'zh',
           '--tts-device', 'CUDA', '--tts-out', wav]
    print('命令：', ' '.join(cmd))
    t0 = time.time()
    rc, so, se = run(cmd, cwd=pkg, timeout=900, env=env)
    out = (so or '') + (se or '')
    print(out[-3000:])
    gate('L1 App CLI 退出码 0', rc == 0, 'rc=%d' % rc)
    m = re.search(r'\[TTS\] 最终统计（close 后）：.*?失败 (\d+)', out)
    n_failed = int(m.group(1)) if m else -1
    gate('L2 TTS 失败句数 == 0（n_error=0）', n_failed == 0,
         '失败=%s（没解析到＝-1）' % n_failed)
    m2 = re.search(r'\[TTS\].*?提交 (\d+)', out)
    n_sub = int(m2.group(1)) if m2 else -1
    gate('L3 TTS 提交句数 > 0（确实配音了，不是空跑）', n_sub > 0,
         '提交=%s' % n_sub)
    gate('L4 输出里**没有**「TTS 未产出任何句子」',
         'TTS 未产出任何句子' not in out, '')
    rms = None
    if os.path.isfile(wav):
        import array
        import struct
        b = io.open(wav, 'rb').read()
        if len(b) > 44 and b[:4] == b'RIFF':
            idx = b.find(b'data', 12)
            if idx > 0:
                sz = struct.unpack('<I', b[idx + 4:idx + 8])[0]
                pcm = b[idx + 8:idx + 8 + sz]
                n = len(pcm) // 2
                if n:
                    a = array.array('h')
                    a.frombytes(pcm[:n * 2])
                    s = 0
                    for v in a:
                        s += v * v
                    rms = (s / float(n)) ** 0.5 / 32768.0
    gate('L5 输出 wav 的 RMS 不为静音（>0.001）',
         rms is not None and rms > 0.001, 'rms=%s' % rms)
    jsonl = wav + '.tts.jsonl'
    # 🔴 「声称写了」＝ 出现「逐句时间线」且**没有**「未生成」
    said = ('逐句时间线' in out) and ('未生成' not in out)
    exists = os.path.isfile(jsonl)
    gate('L6 stdout 说写了 jsonl ⇒ 文件必须真存在',
         (not said) or exists, 'said=%s exists=%s' % (said, exists))
    save({'cli_rc': rc, 'cli_s': round(time.time() - t0, 1),
          'n_failed': n_failed, 'n_submitted': n_sub, 'rms': rms,
          'wav': wav, 'jsonl_exists': exists, 'cli_tail': _scrub(out[-6000:])})
    return 0


# ══════════════════════════════════════════════════════════════════
def _scrub(text):
    """🔴 剥离 stdout 里的**转写/译文正文**（RULES §0：证据里不写会议原句）。

    只保留**指标行**（[TTS]/[gpu_int8]/合成遥测/…）⇒ 证据仍可复核，
    但不含任何会议原句/译文。
    """
    keep = []
    for ln in (text or '').splitlines():
        st = ln.strip()
        if (st.startswith('[实时]') or st.startswith('[定稿]')
                or st.startswith('[译文]') or st.startswith('[识别]')):
            continue
        keep.append(ln)
    out = '\n'.join(keep)
    return out + ('\n[已剥离转写/译文正文 %d 行]'
                  % (len((text or '').splitlines()) - len(keep)))


def save(extra, stage=None):
    stage = stage or CURRENT_STAGE
    d = {}
    if os.path.isfile(OUT_JSON):
        try:
            d = json.load(io.open(OUT_JSON, encoding='utf-8'))
        except Exception:
            d = {}
    if RESET:
        d['stages'] = {}
    d.setdefault('stages', {})
    d['stages'][stage] = list(gates)
    d.update(extra)
    allg = [g for v in d['stages'].values() for g in v]
    d['n_pass'] = sum(1 for g in allg if g['pass'])
    d['n_fail'] = sum(1 for g in allg if not g['pass'])
    d['gates'] = allg
    with io.open(OUT_JSON, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=1))
    print('EVIDENCE %s（本段 PASS %d / FAIL %d；累计 %d / %d）'
          % (OUT_JSON, sum(1 for g in gates if g['pass']),
             sum(1 for g in gates if not g['pass']), d['n_pass'], d['n_fail']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--reset', action='store_true',
                    help='清空证据文件后重写（每轮只对第一段用）')
    ap.add_argument('--stage', default='extract',
                    choices=['extract', 'check', 'cli', 'isolation',
                             'static', 'all'])
    global CURRENT_STAGE, RESET, EXTRACT_ROOT
    a = ap.parse_args()
    CURRENT_STAGE = a.stage
    RESET = a.reset
    if a.stage == 'static':
        EXTRACT_ROOT = _isolated_root()
        if not EXTRACT_ROOT:
            print('没有解压件 ⇒ 先跑 --stage extract')
            return 2
        pkg = os.path.join(EXTRACT_ROOT, PKG_NAME)
        stage_static(pkg)
        save({'static_root': EXTRACT_ROOT})
    if a.stage in ('extract', 'all'):
        stage_extract()
    if a.stage == 'isolation':
        EXTRACT_ROOT = _isolated_root()
        if not EXTRACT_ROOT:
            print('没有解压件 ⇒ 先跑 --stage extract')
            return 2
        pkg = os.path.join(EXTRACT_ROOT, PKG_NAME)
        stage_isolation(pkg, os.path.join(pkg, 'cuda_env', 'pyvenv.cfg'))
        save({'isolation_root': EXTRACT_ROOT}, stage='isolation')
    if a.stage in ('check', 'all'):
        stage_check()
    if a.stage in ('cli', 'all'):
        stage_cli()
    n_fail = sum(1 for g in gates if not g['pass'])
    print('SP8 ISOLATED VERIFY: PASS %d / FAIL %d'
          % (len(gates) - n_fail, n_fail))
    return 1 if n_fail else 0


if __name__ == '__main__':
    print('PID=' + str(os.getpid()), flush=True)
    sys.exit(main())
