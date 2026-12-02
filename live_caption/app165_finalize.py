# -*- coding: utf-8 -*-
"""APP-165 §1：CLI 输入结束后的**有界收尾**原语（纯逻辑，可静态单测）。

reviewer 实测（v1.2.1，GPU.0/GPU.0/NPU，预设 A，空缓存）：
  · 60 s 臂：输入结束时 TTS 仍在冷编译（~430 s），旧收尾只等 120 s
    ⇒ pending 的 21 句既没合成，也没计入 dropped/failed（静默丢句）。
  · 480 s 臂：drain 超时 = max(120, 1.5×积压) **无上界**
    ⇒ 与前面多段等待叠加 ⇒ 900 s 仍不退出。

本模块提供两个**有界**原语，`live_caption_app.run_cli()` 直接调用它们；
单测直接 import 本模块 ⇒ 验收走产品同款路径（不用桩替换产品函数）。
"""
import time as _time


def wait_ready_bounded(state_fn, pending_count_fn, timeout_s,
                       sleep=None, clock=None, on_tick=None, tick_sec=30.0):
    """等到 TTS ready 或 pending 清空，且**有明确上限**。

    返回 ``(waited_s, ready, still_pending)``：
      · ``state_fn()`` 返回 TTS 状态串（'ready'＝就绪）；
      · ``pending_count_fn()`` 返回未补发句数；
      · ``timeout_s <= 0`` ⇒ 只轮询一次即返回（不等待）。
    """
    sl = sleep if sleep is not None else _time.sleep
    ck = clock if clock is not None else _time.monotonic
    t0 = ck()
    next_tick = float(tick_sec) if on_tick else 0.0
    while True:
        elapsed = ck() - t0
        ready = (state_fn() == 'ready')
        np = int(pending_count_fn())
        if on_tick and elapsed >= next_tick:
            next_tick = elapsed + max(1.0, float(tick_sec))
            on_tick(elapsed, ready, np)
        if ready or np <= 0:
            return round(elapsed, 3), ready, np
        if elapsed >= float(timeout_s):
            return round(elapsed, 3), ready, np
        sl(0.5)


def drain_timeout_cap(backlog_s, cap_s, floor_s=120.0, factor=1.5):
    """APP-165 §1：drain 超时**加上界**。

    旧口径 ``max(120, 1.5×积压)`` 无上界 ⇒ 480 s 臂积压大时 drain 可拖
    数百秒，与前面多段等待叠加 ⇒ 900 s 不退出。
    新口径 ``min(cap, max(floor, factor×积压))``。
    """
    return min(float(cap_s), max(float(floor_s),
                                 float(factor) * float(backlog_s)))
