# -*- coding: utf-8 -*-
"""APP-171 §2：「App CLI **包外** 60 s 冒烟 n_error=0」的验收脚本。

reviewer 原文（APP-171 §2）：
  「提交前后各跑一遍：全量单测（和改前对比，不能有新的失败）、
    **App CLI 包外 60 s 冒烟 n_error=0**。」
+ APP-170 §4：「以后 e2e 测试在**包外**跑，**不要往客户包里写东西**；
  测的时候要加机器锁。」

## 做法
  ① **包外**：隔离副本建在 `C:\\Users\\Trekker-PTL\\Temp\\app171_smoke_<ts>`；
     客户包 `Confucius4_LiveCaption_v2.7` **只读**（models/python/cuda_env
     用 junction，其余 copytree）⇒ **不往客户包里写任何东西**；
  ② **包内 python**（APP-120：依赖只随包分发 ⇒ 外部 python 是假 FAIL）；
  ③ CLI 60 s 配音（开翻译、出厂默认设备）⇒ 统计 `n_error`；
  ④ **必须经 `app270_lock_run.py`（共享机器锁）启动** ⇒ 不与别的模块抢设备。

## 输出
`results/app/app171_cli_smoke.json`：{n_error, n_seg, n_sent, tts_jsonl_exists,
mute_ratio, wall_s, rc, …}（**不写会议原句**）。

用法（**必须**经机器锁启动）：
    python results/app/app270_lock_run.py --module app \\
        --note "APP-171 cli smoke" --wait-min 60 --timeout-min 60 -- \\
        <pkg>/python/python.exe results/app/app171_cli_smoke.py
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = r'C:\Users\Trekker-PTL'
REPO = os.path.join(ROOT, 'confucius4-openvino')
PKG = os.path.join(ROOT, 'Confucius4_LiveCaption_v2.7')
DEV = os.path.join(REPO, 'live_caption')
STAMP = time.strftime('%Y%m%d_%H%M%S')
BASE = os.path.join(ROOT, 'Temp', 'app171_smoke_' + STAMP)
HOME = os.path.join(ROOT, 'Temp', 'app171_smoke_home_' + STAMP)
OUT = os.path.join(REPO, 'results', 'app', 'app171_cli_smoke.json')
LOGDIR = os.path.join(REPO, 'results', 'app', 'app171_smoke_logs')

AUDIO = os.path.join(BASE, 'test_en_60s.wav')
PY = os.path.join(BASE, 'python', 'python.exe')
APPPY = os.path.join(BASE, 'app', 'live_caption_app.py')


def log(m):
    print('[%s] %s' % (time.strftime('%H:%M:%S'), m), flush=True)


def junction(dst, src):
    if os.path.exists(dst):
        return
    if os.path.lexists(dst):
        subprocess.run(['cmd', '/c', 'rmdir', dst], capture_output=True)
    assert os.path.isdir(src), src
    subprocess.run(['cmd', '/c', 'mklink', '/J', dst, src], capture_output=True)
    assert os.path.exists(dst) and os.path.isdir(dst), (dst, src)


def prepare():
    os.makedirs(BASE, exist_ok=True)
    os.makedirs(LOGDIR, exist_ok=True)
    junction(os.path.join(BASE, 'models'), os.path.join(PKG, 'models'))
    junction(os.path.join(BASE, 'python'), os.path.join(PKG, 'python'))
    junction(os.path.join(BASE, 'cuda_env'), os.path.join(PKG, 'cuda_env'))
    rp = os.path.join(PKG, '.runtime_deps')
    if os.path.isdir(rp):
        junction(os.path.join(BASE, '.runtime_deps'), rp)
    for d in ('app', 'tools', 'ext', 'docs'):
        src_d = os.path.join(PKG, d)
        dst = os.path.join(BASE, d)
        if os.path.isdir(src_d) and not os.path.isdir(dst):
            shutil.copytree(src_d, dst)
    if not os.path.isfile(AUDIO):
        shutil.copy2(os.path.join(DEV, 'test_en_60s.wav'), AUDIO)
    assert os.path.isfile(PY) and os.path.isfile(APPPY) and os.path.isfile(AUDIO)
    log('隔离副本就绪（包外）：%s' % BASE)


def env_home():
    e = dict(os.environ)
    for k in list(e):
        if k.startswith('LIVECAP_') or k.startswith('OV_') or k == 'EXT_SOX_DIR':
            e.pop(k, None)
    os.makedirs(HOME, exist_ok=True)
    e['LOCALAPPDATA'] = HOME
    e['USERPROFILE'] = HOME
    e['HOMEDRIVE'] = os.path.splitdrive(HOME)[0]
    e['HOMEPATH'] = os.path.splitdrive(HOME)[1]
    e['APPDATA'] = os.path.join(HOME, 'AppData', 'Roaming')
    e['TEMP'] = e['TMP'] = os.path.join(HOME, 'AppData', 'Local', 'Temp')
    for d in (e['APPDATA'], e['TEMP']):
        os.makedirs(d, exist_ok=True)
    e['PYTHONUTF8'] = '1'
    e['PYTHONIOENCODING'] = 'utf-8'
    return e


def find_tts_jsonl(root):
    out = []
    for dp, _, fns in os.walk(root):
        for fn in fns:
            if fn == 'tts.jsonl':
                out.append(os.path.join(dp, fn))
    return out


def main():
    t0 = time.time()
    prepare()
    cmd = [PY, APPPY, '--cli', '--source', 'file', '--file', AUDIO,
           '--max-seconds', '60', '--translate', 'zh', '--tts', 'on',
           # 🔴 逐句遥测 JSONL **必须显式给路径**（默认 None ⇒ 不写）
           #   ⇒ 验收项「有 tts.jsonl」否则恒为 0（APP-163 §3 同源问题）。
           '--tts-jsonl', os.path.join(BASE, 'tts.jsonl')]
    log('启动 CLI 60 s 冒烟…')
    lp = os.path.join(LOGDIR, 'app171_cli_smoke_%s.log' % STAMP)
    with io.open(lp, 'w', encoding='utf-8', newline='\n') as lf:
        r = subprocess.run(cmd, cwd=BASE, env=env_home(),
                           stdout=lf, stderr=subprocess.STDOUT,
                           timeout=2400)
    wall = time.time() - t0
    log('CLI 结束 rc=%s wall=%.1fs' % (r.returncode, wall))

    logtxt = io.open(lp, encoding='utf-8', errors='replace').read()
    # 🔴 **误报排除**：统计口径必须区分「失败 0」（成功）与真错误。
    #   粗正则会把「失败 0」这类**成功统计行**也算成错误 ⇒ 假 FAIL。
    #   ⇒ 只统计：① 真 Traceback ② `失败 N`（N>0）③ error/exception 行。
    n_err = 0
    err_lines = []
    for i, ln in enumerate(logtxt.split('\n'), 1):
        s = ln.strip()
        if not s:
            continue
        hit = False
        if re.search(r'(?i)\btraceback\b', s):
            hit = True
        if re.search(r'(?i)\b(error|exception)\b', s) \
                and 'error=0' not in s.lower() and 'error: 0' not in s.lower():
            hit = True
        m = re.search(r'失败\s*(\d+)', s)
        if m and int(m.group(1)) > 0:
            hit = True
        if hit:
            n_err += 1
            err_lines.append(i)
    tj = find_tts_jsonl(BASE)
    n_tts_lines = 0
    n_nonempty = 0
    for p in tj:
        for ln in io.open(p, encoding='utf-8', errors='replace'):
            ln = ln.strip()
            if not ln:
                continue
            n_tts_lines += 1
            try:
                o = json.loads(ln)
            except Exception:
                continue
            for k in ('text', 'zh', 'tts_text', 'synthesis'):
                if isinstance(o, dict) and o.get(k):
                    n_nonempty += 1
                    break

    doc = {
        'suite': 'APP-171 s2 CLI 60s out-of-package smoke',
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'pkg_readonly': PKG,
        'isolated_base': BASE,
        'cmd': ' '.join(cmd[:2] + cmd[2:]),
        'rc': r.returncode,
        'wall_s': round(wall, 1),
        'n_error_log_hits': n_err,
        'n_error_log_lines': err_lines[:20],
        'n_tts_jsonl_files': len(tj),
        'n_tts_jsonl_lines': n_tts_lines,
        'n_tts_lines_nonempty_text': n_nonempty,
        'log': lp,
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print(json.dumps(doc, ensure_ascii=False, indent=1))
    print('wrote', OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
