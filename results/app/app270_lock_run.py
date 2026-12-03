#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-270：**排队式**共享机器锁包装器（修 `machine_lock.py` 的排队失效）。

## 为什么需要它（本轮实测）

`shared/tools/machine_lock.py` 的 `acquire()` 里：

```python
def _try_os_lock():
    f = open(OSF, 'a+b')          # ← 不在 try 里！
    try:
        ...
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        f.close()
        return None
```

⇒ 当**别的模块已经用 OS 级独占锁持有** `MACHINE_LOCK.os` 时，
`open(OSF, 'a+b')` 本身就被 Windows 拒绝（**ERROR_SHARING_VIOLATION**）
⇒ `PermissionError` **直接抛出** ⇒ `acquire()` 崩 ⇒
**排队逻辑根本没走到** ⇒ `machine_lock.py run` 立刻失败（rc=1）。

实测（2026-12-03 09:53）：EXT 模块持锁时跑 `machine_lock.py run --module app …`
⇒ `PermissionError: [Errno 13] Permission denied: MACHINE_LOCK.os`
⇒ **排队彻底失效**（本轮 App 的 v2.7 复制因此「rc=1 / 0 文件 / 0.3 s」假成功）。

🔴 **本包装器不改 `shared/tools/machine_lock.py`**（那是共享件，别的模块在用）
   ⇒ 而是在 **App 侧**包一层：**先轮询等待 OS 锁可获得**，拿到后再交给
   `machine_lock.py run` 去做「取锁 + 跑命令 + 放锁」的完整生命周期。

## 口径

- **fail-closed**：OS 锁拿不到 ⇒ **排队等**，**绝不**抢、**绝不**删别人的锁；
- **不手写 `MACHINE_LOCK` 文本锁**（那是 `machine_lock.py` 的职责）；
- **不探测/不回收**别人的锁（回收判据在 `machine_lock.py` 里）；
- 探测失败（PermissionError）⇒ **视为「有人持有」** ⇒ 继续等。

用法（与 `machine_lock.py run` 同形）：

    python results/app/app270_lock_run.py --module app --note "..." \
        --wait-min 60 --timeout-min 120 -- <command> [args...]
"""
from __future__ import annotations

import argparse
import datetime
import os
import subprocess
import sys
import time

SHARED = r'C:\Users\Trekker-PTL\shared'
OSF = os.path.join(SHARED, 'MACHINE_LOCK.os')
TEXT = os.path.join(SHARED, 'MACHINE_LOCK')
LOCK_TOOL = os.path.join(SHARED, 'tools', 'machine_lock.py')


def os_lock_free() -> bool:
    """OS 锁**当前可获得**吗？

    - `open(OSF,'a+b')` 成功 ⇒ 试着加锁：
      - 加锁成功 ⇒ 锁**空闲**（立即释放，**不占用**）；
      - 加锁失败（OSError）⇒ 有人持有 ⇒ 忙；
    - `open` 抛 `PermissionError` ⇒ **有人以独占方式持有** ⇒ 忙。
    """
    try:
        f = open(OSF, 'a+b')
    except OSError:
        return False
    try:
        if os.name == 'nt':
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    except OSError:
        return False
    finally:
        try:
            f.close()
        except OSError:
            pass
    return True


def holder_text() -> str:
    try:
        with open(TEXT, encoding='utf-8', errors='replace') as f:
            return f.read().strip().splitlines()[0]
    except Exception:
        return ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--module', required=True)
    ap.add_argument('--note', default='')
    ap.add_argument('--wait-min', type=int, default=60)
    ap.add_argument('--timeout-min', type=int, default=120)
    ap.add_argument('--poll-sec', type=int, default=15)
    ap.add_argument('cmd', nargs=argparse.REMAINDER)
    a = ap.parse_args()

    cmd = [c for c in a.cmd if c != '--']
    if not cmd:
        print('[lock_run] nothing to run')
        return 2

    # ── 阶段 1：排队等 OS 锁可获得（fail-closed：不抢、不删）──────
    deadline = time.time() + a.wait_min * 60
    last_msg = 0
    while True:
        if os_lock_free():
            break
        if time.time() >= deadline:
            print('[lock_run] 等锁超时（%d min）；持有者：%s'
                  % (a.wait_min, holder_text() or '(未知)'))
            return 75
        if time.time() - last_msg > 120:
            print('[lock_run] 等机器锁；持有者：%s'
                  % (holder_text() or '(OS 锁被占，无文本锁)'), flush=True)
            last_msg = time.time()
        time.sleep(a.poll_sec)

    # ── 阶段 2：交给 machine_lock.py run（取锁 + 跑 + 放锁）──────
    #    🔴 **竞态窗口**：探测到「锁空闲」之后、`machine_lock.py` 真正取锁之前，
    #    别的模块可能刚好抢到锁 ⇒ `machine_lock.py` 的 `acquire()` 会
    #    因 `open(OSF,'a+b')` 抛 PermissionError 而**崩**（rc=1）。
    #    ⇒ 故这里**重试**（每次重试前重新排队等 OS 锁空闲）。
    attempt = 0
    max_attempts = 20
    while attempt < max_attempts:
        attempt += 1
        print('[lock_run] 第 %d 次尝试 ⇒ machine_lock.py run：%s'
              % (attempt, ' '.join(cmd)), flush=True)
        full = [sys.executable, LOCK_TOOL, 'run', '--module', a.module,
                '--note', a.note or ('app270 %s' % datetime.datetime.now()
                                     .strftime('%Y-%m-%d %H:%M:%S')),
                '--wait-min', '5', '--timeout-min', str(a.timeout_min),
                '--'] + cmd
        p = subprocess.run(full)
        rc = p.returncode
        # rc==1 ⇒ `machine_lock.py` 崩（多半是上面的竞态）⇒ 重试
        # rc==75 ⇒ 排队超时（`machine_lock.py` 自己给的）⇒ 回到阶段 1 再等
        if rc not in (1, 75):
            return rc
        print('[lock_run] rc=%d ⇒ 可能是竞态/排队超时 ⇒ 重新排队等锁' % rc,
              flush=True)
        deadline = time.time() + a.wait_min * 60
        while time.time() < deadline:
            if os_lock_free():
                break
            time.sleep(a.poll_sec)
        else:
            print('[lock_run] 重试期间等锁超时')
            return 75
    print('[lock_run] 重试 %d 次仍失败' % max_attempts)
    return 1


if __name__ == '__main__':
    sys.exit(main())
