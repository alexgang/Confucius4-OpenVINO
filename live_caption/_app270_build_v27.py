#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-168 / APP-169：构建完整版 **v2.7** 客户包（**只出目录，不打 zip**）。

reviewer 原文（APP-168 §1）：
  「生成目录 `Confucius4_LiveCaption_v2.7`（完整版 = 全集，只出目录，**不打 zip**）：
    · 用开发树当前代码，包含 APP-163（NameError）、APP-165（冷启动收尾）、
      APP-167（编译等待与排空分开、首启提示、缓存命中）的修复。
    · 翻译只带 **MT3**（mt3-int8sym-cw-q），不带 MT2；translator 默认 MT3。
    · ASR 带 R2T2 1.7B 和 Qwen3-ASR 0.6B（与 v2.6 相同）；TTS 带 OV + CUDA；
      10 个语种；**带 models/bgsep**（保留背景音可用）。
    · EXT 用 **v0.4.28（live_dub_ext 62d80e9）**…」
  ⇒ 🔴 **APP-169 §1 覆盖**：EXT 改用 **v0.4.29（4d5bf12）**。

reviewer 原文（APP-169 §1/§2）：
  「EXT 用 **v0.4.29（live_dub_ext 4d5bf12）**，不再用 62d80e9。…
    完整版 v2.7 和以后的 sp9：把这个目录（sox-14.4.2）复制到包内 `tools\\sox-14.4.2\\`。」

## 本脚本做什么（stage）

| stage | 内容 |
|---|---|
| `copy`  | `v2.6` → `v2.7`（robocopy，**新目录**；旧目录/旧 zip 不动） |
| `sync`  | dev 树 app/*.py、EXT **按 commit 4d5bf12** 生成、SoX、MT3 替换、剔除 MT2/ACCEPTED/日志/缓存 |
| `identity` | `sync_pkg_identity.py`（**生产路径**：README/NOTICE/MANIFEST 版本号） |
| `pack`  | 🔴 **本轮不执行**（用户规则：不通知 ⇒ 不打包） |

## 纪律

- **不覆盖/不删除任何旧版本目录与 zip**（v2.4 / v2.5 / v2.6 原封不动）；
- **EXT 代码一律不改**（APP-169 §3，Gemini G-086）⇒ 只**按 commit 取**内容；
- **MT 只带 MT3** ⇒ `models/mt/mt2-*` 两个目录**不复制**（APP-168 §1）；
- **不带**克隆音色 / `ACCEPTED.json` / 日志 / 缓存 / `bridge_token`（APP-168 §1）；
- 复制先落 **`.staging`** 再改名；
- 复制是**重 IO** ⇒ **持共享机器锁**；
- 写盘一律 **临时文件 → `os.replace`**；写后**逐字节复核** + `ast.parse`。
"""
from __future__ import annotations

import argparse
import datetime
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
HOME = os.path.dirname(REPO)
sys.path.insert(0, HERE)

RESULTS = os.path.join(REPO, 'results', 'app')
LOG = os.path.join(RESULTS, 'app270_build_v27.log')
EVID = os.path.join(RESULTS, 'app270_build_v27_evidence.json')

SRC = os.path.join(HOME, 'Confucius4_LiveCaption_v2.6')
STAGING = os.path.join(HOME, 'Confucius4_LiveCaption_v2.7.staging')
DST = os.path.join(HOME, 'Confucius4_LiveCaption_v2.7')
SRC_EXT = os.path.join(HOME, 'live_dub_ext')
SOX_SRC = os.path.join(HOME, 'shared', 'tools', 'sox-14.4.2')

#: 🔴🔴 APP-169 §1：**EXT v0.4.29**（live_dub_ext **4d5bf12**）
#:   （v0.4.28 = 62d80e9；v0.4.29 = v0.4.28 + 「启动 CUDA 边车前把 SoX 加到 PATH」）
EXT_VERSION = '0.4.29'
EXT_COMMIT = '4d5bf12'

#: MT 模型：**只带 MT3**（APP-168 §1「翻译只带 MT3（mt3-int8sym-cw-q），不带 MT2」）
MT_KEEP = ['mt3-int8sym-cw-q']
MT_DROP = ['mt2-int4sym-cw-q', 'mt2-int8sym-cw-q']
#: MT3 模型的**来源根目录**（开发机导出产物；三处逐字节相同，已核）
#:   ⚠️ 这里存的是**根**，具体模型名在 `MT_KEEP` 里 ⇒ 拼路径时**不要再拼一次**
MT3_SRC_ROOT = os.path.join(HOME, 'hy_bench', 'ov')

#: dev 树 → 包内 `app/` 的**整文件**同步清单（v2.7 = 新版本 ⇒ 直接落当前 dev 版本）
#: 🔴 含 APP-163 §1（`_telemetry_snapshot` NameError）、APP-165/167 的改动。
#:
#: 🔴🔴 **2026-12-03 实测补进来的三个运行时模块**（本轮真机验证抓到的真缺陷）：
#:   ① `app165_finalize.py` —— **APP-165 §1 的有界收尾原语**，
#:      被 `live_caption_app.py`（2 处）与 `tts_worker.py`（1 处）**运行时 import**
#:      ⇒ **所有客户包（v2.6 / MiniMVP / SpecialMVP sp8）都没带它**
#:      ⇒ CLI 收尾报 `ModuleNotFoundError: No module named 'app165_finalize'`
#:      ⇒ **EOF 有界收尾整段失效**（等就绪 / 排空都没跑）
#:      ⇒ 逐句 jsonl **一行都不落盘**（实测 `n_tts_jsonl=0`）
#:      ⇒ 「失败 0」是**假绿**（根本没合成，不是合成了没失败）。
#:   ② `npu_turbo.py` —— APP-139 的 NPU turbo 统一判定；
#:      `tts_engine_patch.py` 用 `spec_from_file_location` **按所在目录**加载它
#:      ⇒ 包内没有 ⇒ 日志 `turbo 模块加载失败：FileNotFoundError ⇒ 不注入`
#:      ⇒ **NPU turbo 静默不生效**（编译期配置少一项）。
#:   ③ `bridge_bootstrap.py` —— 桌面快捷方式路径的**首启编译提示**（APP-167 §2）
#:      ⇒ 缺它 ⇒ 从桌面快捷方式启动时**没有首启提示**（APP-167 §2 的要求落空）。
#:
#: 🔴 **这三个是「运行时依赖」不是「开发脚本」** ⇒ 必须随包分发
#:    （APP-120：依赖只随包分发 ⇒ 外部 python 是假 FAIL）。
APP_FILES = [
    'app165_finalize.py',
    'asr06b_stateful_backend.py',
    'bridge_bootstrap.py',
    'device_config.py',
    'live_caption_app.py',
    'npu_delivery_backend.py',
    'npu_turbo.py',
    'package_profile.py',
    'translator.py',
    'tts_cuda.py',
    'tts_engine.py',
    'tts_engine_patch.py',
    'tts_worker.py',
    'v23_preset_only.py',
]

#: 源 EXT 仓库里**不带**进包的文件（App 侧那份才是交付件）
EXT_SKIP = ('tts_cuda_sidecar_ext.py',)

#: 包内**不得有**的文件（APP-168 §1「不带克隆音色、ACCEPTED.json、日志、缓存、bridge_token」）
#: 🔴 **必须全小写**（判据里比对的是 `fn.lower()`）
#:   ⇒ 曾写 `('ACCEPTED.json', …)` ⇒ **永远匹配不上** ⇒ v2.6 的 ACCEPTED.json
#:      被原样带进 v2.7（且它写着 `"version": "2.6"`）⇒ 真缺陷，已修。
BANNED_NAMES = ('accepted.json', 'bridge_token.txt')


def log(msg):
    line = '[%s] %s' % (datetime.datetime.now().strftime('%H:%M:%S'), msg)
    print(line, flush=True)
    try:
        os.makedirs(RESULTS, exist_ok=True)
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def to_crlf(data: bytes) -> bytes:
    return data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')


def write_bytes(path, data: bytes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp_app270'
    with open(tmp, 'wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def count_tree(root):
    n = 0
    total = 0
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d != '__pycache__']
        for fn in fns:
            try:
                total += os.path.getsize(os.path.join(dp, fn))
                n += 1
            except OSError:
                pass
    return n, total


def io_text(path):
    """读文本（`newline=''` ⇒ **不翻译行尾**，与判据口径一致）。"""
    import io
    with io.open(path, 'r', encoding='utf-8', errors='replace',
                 newline='') as f:
        return f.read()


def git_show(commit, relpath):
    p = subprocess.run(['git', '-C', SRC_EXT, 'show', '%s:%s' % (commit, relpath)],
                       capture_output=True)
    if p.returncode != 0:
        return None
    return p.stdout


def git_files(commit, relpath):
    p = subprocess.run(['git', '-C', SRC_EXT, 'ls-tree', '-r', '--name-only',
                        commit, relpath], capture_output=True, text=True)
    if p.returncode != 0:
        return []
    return [l.strip() for l in p.stdout.splitlines() if l.strip()]


# ══════════════════════════════════════════════════════════════════════
# stage copy
# ══════════════════════════════════════════════════════════════════════
def stage_copy():
    if os.path.exists(DST):
        log('🔴 目标目录已存在：%s ⇒ **不覆盖**（旧版本目录不许覆盖）' % DST)
        return False
    if os.path.exists(STAGING):
        try:
            os.rename(STAGING, DST)
            log('staging 改名成功 ⇒ %s' % os.path.basename(DST))
            return True
        except Exception as e:
            log('staging 改名失败（%r）⇒ 改为直接 robocopy；staging 暂留盘上' % (e,))
    log('① robocopy v2.6 → v2.7（重 IO ⇒ 持共享机器锁）')
    t0 = time.time()
    # 🔴 共享机器锁：走 **App 侧的排队包装器**（`results/app/app270_lock_run.py`）
    #   ⇒ `shared/tools/machine_lock.py` 的 `acquire()` 在**别人已持 OS 锁**时
    #     会因 `open(OSF,'a+b')` 抛 PermissionError 而**崩**（排队失效）
    #     ⇒ 包装器先**轮询等 OS 锁空闲**，再交给 `machine_lock.py run`。
    LOCK_RUN = os.path.join(REPO, 'results', 'app', 'app270_lock_run.py')
    cmd = [sys.executable, LOCK_RUN, '--module', 'app',
           '--note', 'build v2.7 copy', '--wait-min', '60',
           '--timeout-min', '120',
           '--', 'robocopy', SRC, STAGING, '/E', '/NFL', '/NDL', '/NJH',
           '/NJS', '/NP', '/R:1', '/W:2']
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    log('robocopy rc=%d 用时 %.1f s' % (p.returncode, time.time() - t0))
    if p.stdout.strip():
        log(p.stdout[-3000:])
    if p.stderr.strip():
        log('stderr: %s' % p.stderr[-1500:])
    # robocopy rc<8 = 成功（含复制）；rc=75 = 排队超时
    if p.returncode >= 8:
        log('robocopy 失败：rc=%d' % p.returncode)
        return False
    n, total = count_tree(STAGING)
    log('① 复制完成：%d 文件 / %d B / %.1f s' % (n, total, time.time() - t0))
    if n == 0:
        log('🔴 staging 里 0 个文件 ⇒ 复制没生效 ⇒ 中止（不落位空包）')
        return False
    try:
        os.rename(STAGING, DST)
        log('① staging 改名 ⇒ %s' % os.path.basename(DST))
    except Exception as e:
        log('① staging 改名失败（%r）⇒ 改为直接 robocopy 到正式目录' % (e,))
        cmd2 = [sys.executable, LOCK_RUN, '--module', 'app',
                '--note', 'build v2.7 copy2', '--wait-min', '60',
                '--timeout-min', '120',
                '--', 'robocopy', SRC, DST, '/E', '/NFL', '/NDL', '/NJH',
                '/NJS', '/NP', '/R:1', '/W:2']
        p2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=7200)
        if p2.returncode >= 8:
            log('🔴 第二次 robocopy 也失败 ⇒ 中止')
            return False
        n2, t2 = count_tree(DST)
        if n2 == 0:
            log('🔴 正式目录 0 个文件 ⇒ 中止')
            return False
    return True


# ══════════════════════════════════════════════════════════════════════
# stage sync
# ══════════════════════════════════════════════════════════════════════
def sync_ext_from_commit(commit):
    """按 commit 取 EXT 源码 ⇒ 落到包内。返回 (n_bridge, n_ui, errors)。"""
    errors = []
    n_bridge = 0
    for rel in git_files(commit, 'ext/'):
        if not rel.startswith('ext/') or not rel.endswith('.py'):
            continue
        base = os.path.basename(rel)
        if base in EXT_SKIP:
            continue
        data = git_show(commit, rel)
        if data is None:
            errors.append('git show 失败：%s' % rel)
            continue
        write_bytes(os.path.join(DST, 'ext', 'bridge', base), to_crlf(data))
        n_bridge += 1
    n_ui = 0
    for rel in git_files(commit, 'extension/'):
        if not rel.startswith('extension/'):
            continue
        data = git_show(commit, rel)
        if data is None:
            errors.append('git show 失败：%s' % rel)
            continue
        sub = rel[len('extension/'):]
        write_bytes(os.path.join(DST, 'ext', 'extension', sub.replace('/', os.sep)),
                    data if sub.endswith('.png') else to_crlf(data))
        n_ui += 1
    data = git_show(commit, 'tools/ext_launcher.py')
    if data is None:
        errors.append('git show 失败：tools/ext_launcher.py')
    else:
        write_bytes(os.path.join(DST, 'tools', 'ext_launcher.py'), to_crlf(data))
    return n_bridge, n_ui, errors


def stage_sync():
    rep = {'ts': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'pkg': DST, 'ext_version': EXT_VERSION, 'ext_commit': EXT_COMMIT,
           'files': [], 'errors': []}
    if not os.path.isdir(DST):
        log('FAIL: 包目录不存在 %s' % DST)
        return False

    # ── ① dev 树 app/*.py（整文件；v2.7 = 当前 dev 版本）──────────
    for name in APP_FILES:
        src = os.path.join(HERE, name)
        dst = os.path.join(DST, 'app', name)
        if not os.path.isfile(src):
            rep['errors'].append('源缺失 %s' % name)
            continue
        data = open(src, 'rb').read()
        write_bytes(dst, data)
        after = open(dst, 'rb').read()
        rec = {'rel': 'app/' + name, 'bytes': len(data),
               'sha256': sha256(dst), 'identical': after == data,
               'src_sha256': sha256(src)}
        try:
            import ast
            ast.parse(after.decode('utf-8'))
            rec['ast'] = 'OK'
        except Exception as e:
            rec['ast'] = 'FAIL: %r' % (e,)
            rep['errors'].append('app/%s ast.parse 失败: %r' % (name, e))
        if not rec['identical']:
            rep['errors'].append('app/%s 写后逐字节复核失败' % name)
        rep['files'].append(rec)
        log('① app/%s：%d B  sha=%s  identical=%s ast=%s'
            % (name, len(data), rec['sha256'][:12], rec['identical'],
               rec.get('ast')))

    # ── ②③ EXT：按 **commit 4d5bf12**（v0.4.29）取内容 ────────────
    n_bridge, n_ui, ext_errs = sync_ext_from_commit(EXT_COMMIT)
    rep['errors'].extend(ext_errs)
    log('② ext/bridge/*.py：按 commit %s 复制 %d 个' % (EXT_COMMIT, n_bridge))
    log('③ ext/extension/*：按 commit %s 复制 %d 个文件' % (EXT_COMMIT, n_ui))

    # ── ②b ext/bridge/__main__.py（App 打包侧新增，不改 EXT 源文件）──
    main_py = os.path.join(DST, 'ext', 'bridge', '__main__.py')
    _main_src = '''# -*- coding: utf-8 -*-
"""__main__ — 让 ``python -m ext.bridge`` 可执行（APP-104 §3）。

🔴 客户包里 EXT 的桥接模块在 ``ext/bridge/``（**是包**，不是模块）⇒
EXT 启动器里的 ``python -m ext.bridge`` 会报
「is a package and cannot be directly executed」。

⇒ 本文件是 **App 打包侧新增**的入口（不改 EXT 源文件）：
``python -m ext.bridge`` ⇒ 等价于 ``python -m ext.bridge.bridge``。
"""
from ext.bridge.bridge import main

if __name__ == '__main__':
    raise SystemExit(main())
'''
    write_bytes(main_py, to_crlf(_main_src.encode('utf-8')))
    log('② ext/bridge/__main__.py：写入')

    # ── ④ manifest.json：version=%s、release=true ─────────────────
    mf = os.path.join(DST, 'ext', 'extension', 'manifest.json')
    data = json.load(open(mf, encoding='utf-8'))
    data['version'] = EXT_VERSION
    if isinstance(data.get('liveDub'), dict):
        data['liveDub']['release'] = True
    write_bytes(mf, to_crlf(json.dumps(data, ensure_ascii=False,
                                       indent=2).encode('utf-8') + b'\n'))
    log('④ ext/extension/manifest.json：version=%s release=true' % EXT_VERSION)

    # ── ④b ext/release.json ───────────────────────────────────────
    write_bytes(os.path.join(DST, 'ext', 'release.json'),
                to_crlf(json.dumps({'release': True}, indent=2).encode('utf-8') + b'\n'))
    log('④ ext/release.json：release=true')

    # ── ⑤ Start_Bridge.bat ───────────────────────────────────────
    bat = (b'@echo off\n'
           b'REM Start_Bridge.bat - launch the EXT real-time dubbing bridge '
           b'(EXT v' + EXT_VERSION.encode('ascii') + b')\n'
           b'REM (APP-104 s3: relative paths only, no developer-machine paths)\n'
           b'REM (APP-105 s1: CRLF line endings + ASCII only, so it also runs '
           b'on codepage 936)\n'
           b'setlocal\n'
           b'cd /d "%~dp0"\n'
           b'if not exist "python\\pythonw.exe" (\n'
           b'  echo [EXT] package interpreter not found: python\\pythonw.exe\n'
           b'  pause\n'
           b'  exit /b 2\n'
           b')\n'
           b'start "Confucius4 EXT Bridge" "%~dp0python\\pythonw.exe" '
           b'"%~dp0tools\\ext_launcher.py"\n'
           b'endlocal\n')
    bat_crlf = to_crlf(bat)
    try:
        bat_crlf.decode('ascii')
        ascii_ok = True
    except UnicodeDecodeError:
        ascii_ok = False
    write_bytes(os.path.join(DST, 'Start_Bridge.bat'), bat_crlf)
    log('⑤ Start_Bridge.bat：写入（ASCII=%s）' % ascii_ok)
    if not ascii_ok:
        rep['errors'].append('Start_Bridge.bat 不是纯 ASCII')

    # ── ⑥ SoX（APP-169 §2）：shared/tools/sox-14.4.2 → 包内 tools/ ──
    sox_dst = os.path.join(DST, 'tools', 'sox-14.4.2')
    if os.path.isdir(SOX_SRC):
        os.makedirs(os.path.join(DST, 'tools'), exist_ok=True)
        if os.path.exists(sox_dst):
            shutil.rmtree(sox_dst, ignore_errors=True)
        shutil.copytree(SOX_SRC, sox_dst)
        sox_exe = os.path.join(sox_dst, 'sox.exe')
        n_sox, t_sox = count_tree(sox_dst)
        rec = {'dir': 'tools/sox-14.4.2', 'files': n_sox, 'bytes': t_sox,
               'sox_exe_exists': os.path.isfile(sox_exe),
               'sox_exe_bytes': os.path.getsize(sox_exe) if os.path.isfile(sox_exe) else 0}
        rep['sox'] = rec
        log('⑥ tools/sox-14.4.2：%d 文件 / %d B  sox.exe=%s'
            % (n_sox, t_sox, rec['sox_exe_exists']))
        if not rec['sox_exe_exists']:
            rep['errors'].append('tools/sox-14.4.2/sox.exe 不存在')
    else:
        rep['errors'].append('SoX 源目录不存在：%s' % SOX_SRC)
        log('🔴 SoX 源目录不存在：%s' % SOX_SRC)

    # ── ⑦ MT：只带 MT3（APP-168 §1）───────────────────────────────
    mt_root = os.path.join(DST, 'models', 'mt')
    os.makedirs(mt_root, exist_ok=True)
    mt_rec = []
    for name in MT_KEEP:
        s = os.path.join(MT3_SRC_ROOT, name)
        d = os.path.join(mt_root, name)
        if not os.path.isdir(s):
            rep['errors'].append('MT3 源缺失：%s' % s)
            continue
        if os.path.exists(d):
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(s, d)
        n_m, t_m = count_tree(d)
        # 🔴 **逐文件**逐字节复核（不只看 model.xml）
        src_files = sorted(os.listdir(s))
        n_same = 0
        n_diff = []
        for fn in src_files:
            sp = os.path.join(s, fn)
            dp = os.path.join(d, fn)
            if not os.path.isfile(sp):
                continue
            if os.path.isfile(dp) and sha256(sp) == sha256(dp):
                n_same += 1
            else:
                n_diff.append(fn)
        rec = {'dir': 'models/mt/' + name, 'files': n_m, 'bytes': t_m,
               'src': s, 'src_files': len(src_files),
               'n_identical_files': n_same, 'n_differing': n_diff,
               'all_identical': (not n_diff) and n_same == len(src_files)}
        mt_rec.append(rec)
        if not rec['all_identical']:
            rep['errors'].append('models/mt/%s 逐文件复核不一致：%r'
                                 % (name, n_diff[:5]))
        log('⑦ models/mt/%s：%d 文件 / %d B  逐文件相同 %d/%d  全部相同=%s'
            % (name, n_m, t_m, n_same, len(src_files), rec['all_identical']))
    rep['mt'] = mt_rec
    dropped = []
    for name in MT_DROP:
        d = os.path.join(mt_root, name)
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
            dropped.append(name)
    log('⑦ 已剔除 MT2：%r' % dropped)
    rep['mt_dropped'] = dropped
    left_mt = sorted(os.listdir(mt_root)) if os.path.isdir(mt_root) else []
    rep['mt_dir_listing'] = left_mt
    log('⑦ models/mt/ 最终清单：%r' % left_mt)

    # ── ⑧ 剔除：ACCEPTED.json / 克隆音色 / 日志 / 缓存 / bridge_token ──
    removed = []
    for dp, dns, fns in os.walk(DST):
        dns[:] = [d for d in dns
                  if d not in ('python', 'cuda_env', '__pycache__',
                               'node_modules', 'site-packages')]
        for fn in fns:
            low = fn.lower()
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, DST)
            why = None
            if low in BANNED_NAMES:
                why = '验收标记/令牌'
            elif low.endswith('.log') or low.endswith('.pid') \
                    or low.endswith('.stderr'):
                why = '日志/进程产物'
            elif low.startswith('bridge_token'):
                why = '桥接令牌'
            if why:
                try:
                    os.remove(full)
                    removed.append({'path': rel, 'why': why})
                except OSError as e:
                    rep['errors'].append('删除失败 %s：%r' % (rel, e))
    # 克隆音色：`models/qwen3tts/voices/clone_*.npz` 与 `tts_speakers/`
    voices = os.path.join(DST, 'models', 'qwen3tts', 'voices')
    if os.path.isdir(voices):
        for fn in os.listdir(voices):
            if fn.lower().startswith('clone'):
                full = os.path.join(voices, fn)
                try:
                    os.remove(full)
                    removed.append({'path': os.path.relpath(full, DST),
                                    'why': '克隆音色'})
                except OSError:
                    pass
    for d in ('tts_speakers', 'clone_voices'):
        p = os.path.join(DST, 'models', 'qwen3tts', d)
        if os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
            removed.append({'path': 'models/qwen3tts/' + d, 'why': '克隆音色目录'})
    rep['removed'] = removed
    log('⑧ 剔除 %d 项（ACCEPTED/日志/令牌/克隆音色）' % len(removed))
    for r in removed[:20]:
        log('   - %s（%s）' % (r['path'], r['why']))

    # ── ⑨ 污染扫描：包内不得有 bridge_token.txt / *.log / *.pid ───
    banned = []
    for dp, dns, fns in os.walk(DST):
        dns[:] = [d for d in dns
                  if d not in ('python', 'cuda_env', '__pycache__',
                               'node_modules', 'site-packages')]
        for fn in fns:
            low = fn.lower()
            if low == 'bridge_token.txt' or low.endswith('.pid') \
                    or (low.endswith('.log') and 'results' not in dp.lower()):
                banned.append(os.path.relpath(os.path.join(dp, fn), DST))
    rep['banned_found'] = banned
    log('⑨ 污染扫描：%d 项' % len(banned))
    if banned:
        rep['errors'].append('包内有污染文件：%s' % banned[:10])

    # ── ⑩ 复核：EXT 版本三处一致 ────────────────────────────────
    vpy = open(os.path.join(DST, 'ext', 'bridge', 'version.py'),
               encoding='utf-8').read()
    mf_data = json.load(open(mf, encoding='utf-8'))
    rel_json = json.load(open(os.path.join(DST, 'ext', 'release.json'),
                              encoding='utf-8'))
    three = {
        'ext_bridge_version_py': ('EXT_VERSION = "%s"' % EXT_VERSION) in vpy,
        'ext_extension_manifest_json': mf_data.get('version') == EXT_VERSION,
        'ext_release_json': bool(rel_json.get('release')),
    }
    rep['ext_version_three'] = three
    log('⑩ EXT 版本三处一致：%r' % three)
    if not all(three.values()):
        rep['errors'].append('EXT 版本三处不一致：%r' % three)

    # ── ⑪ 复核：包内关键文件逐字节 / AST ─────────────────────────
    checks = [
        (os.path.join(DST, 'ext', 'bridge', 'bridge.py'), 'ext/bridge/bridge.py'),
        (os.path.join(DST, 'ext', 'bridge', 'version.py'), 'ext/bridge/version.py'),
        (os.path.join(DST, 'ext', 'bridge', '__main__.py'), 'ext/bridge/__main__.py'),
        (os.path.join(DST, 'ext', 'extension', 'manifest.json'),
         'ext/extension/manifest.json'),
        (os.path.join(DST, 'tools', 'ext_launcher.py'), 'tools/ext_launcher.py'),
        (os.path.join(DST, 'Start_Bridge.bat'), 'Start_Bridge.bat'),
        (os.path.join(DST, 'tools', 'sox-14.4.2', 'sox.exe'),
         'tools/sox-14.4.2/sox.exe'),
    ]
    for p, rel in checks:
        ok = os.path.isfile(p)
        rec = {'rel': rel, 'exists': ok, 'bytes': os.path.getsize(p) if ok else 0,
               'sha256': sha256(p) if ok else None}
        if ok and p.endswith('.py'):
            try:
                import ast
                ast.parse(open(p, encoding='utf-8').read())
                rec['ast'] = 'OK'
            except Exception as e:
                rec['ast'] = 'FAIL: %r' % (e,)
                rep['errors'].append('%s ast.parse 失败: %r' % (rel, e))
        if ok and p.endswith('.json'):
            try:
                json.load(open(p, encoding='utf-8'))
                rec['json'] = 'OK'
            except Exception as e:
                rec['json'] = 'FAIL: %r' % (e,)
                rep['errors'].append('%s JSON 解析失败: %r' % (rel, e))
        rep['files'].append(rec)
        log('  复核 %-34s %s %s' % (rel, 'OK' if ok else '缺',
                                    (rec.get('sha256') or '')[:12]))

    # ── ⑫ 运行时依赖完整性闸（本轮真机验证抓到的真缺陷的**防复发**闸）──
    #   判据：包内 `app/*.py` 里出现的**同目录运行时 import**
    #   （`import X` / `from X import ...`，X 是本仓模块名）
    #   ⇒ X **必须**在包内 `app/` 下存在（除非是标准库/第三方）。
    #   ⇒ 缺一个就**阻断**（否则运行时才发现 ⇒ 「失败 0」的假绿）。
    import ast
    import sys as _sys
    std = set(getattr(_sys, 'stdlib_module_names', ()))
    # 🔴 **故意不入包**的模块（各自都有**明确的报错路径**，不是漏发）：
    #   `backends_torch.py` —— torch 后端**开发专用**
    #   （客户包不含 torch；`backends.py` 里 3 处 import 都带
    #    `except ImportError` ⇒ 报「请改用 OpenVINO 后端」的清楚错误）
    DEV_ONLY = {'backends_torch'}
    pkg_app = os.path.join(DST, 'app')
    app_files = [f for f in os.listdir(pkg_app) if f.endswith('.py')]
    local_names = set(os.path.splitext(f)[0] for f in app_files)
    missing = {}
    for fn in sorted(app_files):
        p = os.path.join(pkg_app, fn)
        try:
            tree = ast.parse(io_text(p))
        except Exception:
            continue
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name.split('.')[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    mods = [node.module.split('.')[0]]
            for m in mods:
                if m in std or m in local_names or m in DEV_ONLY:
                    continue
                # 只查**本仓的**模块（其它仓的模块不算缺；如 babelvox 等第三方）
                if os.path.isfile(os.path.join(HERE, m + '.py')):
                    missing.setdefault(m, []).append(fn)
    rep['runtime_deps_missing'] = missing
    log('⑫ 运行时依赖闸：缺 %d 个模块' % len(missing))
    for m, users in sorted(missing.items()):
        log('   🔴 缺 %s.py（被 %s 引用）' % (m, sorted(set(users))))
        rep['errors'].append('运行时依赖缺失：%s.py（被 %r 引用）'
                             % (m, sorted(set(users))))
    if not missing:
        log('   ✓ 包内 app/*.py 的本地运行时依赖齐全')

    n, total = count_tree(DST)
    rep['pkg_files'] = n
    rep['pkg_bytes'] = total
    log('⑪ 包统计：%d 文件 / %d B（%.2f GiB）' % (n, total, total / 2 ** 30))

    with open(EVID, 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    log('证据：%s' % EVID)
    return not rep['errors']


# ══════════════════════════════════════════════════════════════════════
# stage identity（生产路径：README/NOTICE/MANIFEST 版本号）
# ══════════════════════════════════════════════════════════════════════
def stage_identity():
    tool = os.path.join(HERE, 'sync_pkg_identity.py')
    if not os.path.isfile(tool):
        log('🔴 找不到 sync_pkg_identity.py ⇒ 版本标识同步失败')
        return False
    cmd = [sys.executable, tool, '--pkg', DST]
    log('① 版本标识同步 + app170 闸门 + 硬断言')
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    log(p.stdout[-6000:])
    if p.stderr.strip():
        log('stderr: %s' % p.stderr[-2000:])
    log('版本标识同步 rc=%d' % p.returncode)
    return p.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', default='all',
                    choices=['copy', 'sync', 'identity', 'pack', 'all'])
    args = ap.parse_args()
    log('=== APP-168/169 构建 v2.7 · stage=%s ===' % args.stage)
    if args.stage in ('copy', 'all'):
        if not stage_copy():
            return 2
    if args.stage in ('sync', 'all'):
        if not stage_sync():
            return 3
    if args.stage in ('identity', 'all'):
        if not stage_identity():
            return 6
    if args.stage == 'pack':
        log('🔴 本轮**不打 zip**（APP-168 §1：只出目录；用户规则：不通知 ⇒ 不打包）')
        return 0
    log('=== 结束 ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
