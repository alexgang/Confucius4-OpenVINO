# -*- coding: utf-8 -*-
"""APP-270 §273：**排队式**跑 v2.7 验证（先等设备空闲，再走共享机器锁）。

## 为什么需要这个包装器（本轮实测）

12-03 12:11 起**用户正在 v2.7 上真人试听**（桌面快捷方式启动的桥接 +
Edge 扩展 + 克隆音色，bridge.log 持续增长）⇒ 此刻跑 App CLI 冷/暖测量会与
用户的会话**抢 NPU / GPU / 音频设备** ⇒ 计时被污染、也可能打断用户。

⇒ 本包装器：
  1. **轮询等待**「设备空闲」——判据：v2.7 的 ext.bridge / tts_cuda_sidecar
     进程不存在，且 `%LOCALAPPDATA%\\LiveDubEXT\\bridge.log` 不再增长；
  2. 空闲后交给 `results/app/app270_lock_run.py`（排队式共享机器锁包装器）
     → `shared/tools/machine_lock.py run`（取锁 + 跑 + 放锁）；
  3. **全程只读客户包**（隔离副本用 junction + copytree）；
  4. 超时未空闲 ⇒ **如实退出 rc=99**，不抢设备、不打断用户。

用法：
    python results/app/app270_wait_and_run.py --wait-min 90
"""
from __future__ import annotations

import argparse
import datetime
import os
import subprocess
import sys
import time

ROOT = r'C:\Users\Trekker-PTL'
REPO = os.path.join(ROOT, 'confucius4-openvino')
PKG = os.path.join(ROOT, 'Confucius4_LiveCaption_v2.7')
BRIDGE_LOG = os.path.join(ROOT, 'AppData', 'Local', 'LiveDubEXT', 'bridge.log')
LOCK_RUN = os.path.join(REPO, 'results', 'app', 'app270_lock_run.py')
VERIFY = os.path.join(REPO, 'results', 'app', 'app270_verify_v27.py')
PKG_PY = os.path.join(PKG, 'python', 'python.exe')
OUT = os.path.join(REPO, 'results', 'app', 'app270_wait_run.json')


def log(msg):
    print('[%s] %s' % (time.strftime('%H:%M:%S'), msg), flush=True)


def pkg_procs():
    """v2.7 包里正在跑的进程（桥接 / CUDA 边车 / App）。"""
    out = []
    try:
        import psutil
    except ImportError:
        return out
    for pr in psutil.process_iter(['pid', 'cmdline']):
        try:
            s = ' '.join(pr.info['cmdline'] or [])
        except Exception:
            continue
        if PKG in s and 'psutil' not in s:
            out.append((pr.info['pid'], s[:160]))
    return out


def log_size():
    try:
        return os.path.getsize(BRIDGE_LOG)
    except OSError:
        return -1


def device_free():
    """设备空闲吗？——**同时**要求：无包内进程 且 bridge.log 不再增长。"""
    ps = pkg_procs()
    if ps:
        return False, '包内进程 %d 个' % len(ps)
    s1 = log_size()
    if s1 < 0:
        return True, '无 bridge.log'
    time.sleep(10)
    s2 = log_size()
    if s2 != s1:
        return False, 'bridge.log 仍在增长 (%d→%d)' % (s1, s2)
    return True, '无包内进程且日志静止'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--wait-min', type=int, default=90)
    args = ap.parse_args()
    deadline = time.time() + args.wait_min * 60
    doc = {'wait_min': args.wait_min,
           'started': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'free_reason': '', 'lock_rc': None, 'proc_rc': None}
    while time.time() < deadline:
        ok, why = device_free()
        doc['last_probe'] = datetime.datetime.now().strftime('%H:%M:%S')
        doc['last_reason'] = why
        if ok:
            doc['free_reason'] = why
            log('设备空闲：%s' % why)
            break
        log('等待设备空闲：%s' % why)
        time.sleep(60)
    else:
        doc['free_reason'] = 'TIMEOUT'
        doc['timeout'] = True
        log('超时未空闲 ⇒ 不跑、不抢设备（rc=99）')
        with open(OUT, 'w', encoding='utf-8') as f:
            import json
            json.dump(doc, f, ensure_ascii=False, indent=2)
        return 99

    cmd = [sys.executable, LOCK_RUN, '--module', 'app',
           '--note', 'APP-168/169 v2.7 cold/warm + bridge arms',
           '--wait-min', '60', '--timeout-min', '120', '--',
           PKG_PY, VERIFY]
    doc['cmd'] = cmd
    log('起锁内作业：%s' % ' '.join(cmd))
    rc = subprocess.call(cmd, cwd=REPO)
    doc['proc_rc'] = rc
    doc['finished'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open(OUT, 'w', encoding='utf-8') as f:
        import json
        json.dump(doc, f, ensure_ascii=False, indent=2)
    log('作业结束 rc=%s' % rc)
    return rc


if __name__ == '__main__':
    raise SystemExit(main())
