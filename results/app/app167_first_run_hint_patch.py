# -*- coding: utf-8 -*-
"""APP-167 §2: byte-exact dev-tree patch for first-run compile hints.

Only live_caption/ sources are touched. Customer package directories are NEVER
modified. Every replacement asserts a unique anchor and preserves line endings.
"""
import io
import os
import shutil
import sys

ROOT = r'C:\Users\Trekker-PTL\confucius4-openvino'
LC = os.path.join(ROOT, 'live_caption')


def patch(name, pairs, expect_crlf=None):
    p = os.path.join(LC, name)
    raw = open(p, 'rb').read()
    if expect_crlf is not None:
        n_crlf = raw.count(b'\r\n')
        assert (n_crlf > 0) == expect_crlf, (name, 'line-ending mismatch', n_crlf)
    bak = p + '.app167.bak'
    if not os.path.exists(bak):
        shutil.copy2(p, bak)
    data = raw
    for old, new in pairs:
        ob = old.encode('utf-8')
        nb = new.encode('utf-8')
        n = data.count(ob)
        assert n == 1, (name, 'anchor count %d' % n, old[:80])
        data = data.replace(ob, nb, 1)
    tmp = p + '.app167.tmp'
    with io.open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, p)
    check = open(p, 'rb').read()
    assert check == data
    if expect_crlf is not None:
        assert (check.count(b'\r\n') > 0) == expect_crlf
    print('PATCHED', name, len(raw), '->', len(check))


# ── 1) app165_finalize.py: optional progress callback (backward compatible) ──
patch('app165_finalize.py', [
    ('''def wait_ready_bounded(state_fn, pending_count_fn, timeout_s,
                       sleep=None, clock=None):''',
     '''def wait_ready_bounded(state_fn, pending_count_fn, timeout_s,
                       sleep=None, clock=None, on_tick=None, tick_sec=30.0):'''),
    ('''    t0 = ck()
    while True:
        ready = (state_fn() == 'ready')
        np = int(pending_count_fn())
        if ready or np <= 0:
            return round(ck() - t0, 3), ready, np
        if (ck() - t0) >= float(timeout_s):
            return round(ck() - t0, 3), ready, np
        sl(0.5)''',
     '''    t0 = ck()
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
        sl(0.5)'''),
], expect_crlf=False)

# ── 2) live_caption_app.py: CLI hint + GUI hint ──
patch('live_caption_app.py', [
    ('''            _waited, _ready, _np = _af.wait_ready_bounded(
                lambda: getattr(tts, 'state', ''),
                lambda: _pending_q.stats()['n_pending'],
                _ready_to)''',
     '''            if getattr(tts, 'state', '') != 'ready':
                print('  [TTS] 首次运行需要编译模型，预计需要数分钟；'
                      '正在等待就绪（上限 %.0f s）（APP-167 §2）' % _ready_to,
                      flush=True)

            def _first_run_tick(_el, _rdy, _np):
                print(f'  [TTS] 首次运行编译模型进行中：已等待 {_el:.1f}s'
                      f'（上限 {_ready_to:.0f}s，ready={_rdy}，待补发={_np}）'
                      f'（APP-167 §2）', flush=True)

            _waited, _ready, _np = _af.wait_ready_bounded(
                lambda: getattr(tts, 'state', ''),
                lambda: _pending_q.stats()['n_pending'],
                _ready_to, on_tick=_first_run_tick, tick_sec=30.0)'''),
    ('''        if st == 'loading':
            self.var_tts_note.set(
                f'加载中… 设备 {tts.device} · 精度 {tts.precision}'
                f'（首次编译较慢，请稍候）')''',
     '''        if st == 'loading':
            self._tts_loading_since = time.monotonic()
            self._tts_hint_last = -30.0
            self._ui_log('[TTS] 首次运行需要编译模型，预计需要数分钟；'
                         '已等待 0 s（APP-167 §2）')
            self.var_tts_note.set(
                f'加载中… 设备 {tts.device} · 精度 {tts.precision}'
                f'（首次运行需要编译模型，预计需要数分钟，已等待 0 s）')'''),
    ('''        elif state == 'loading':
            # 🔴🔴🔳 APP-069④ / APP-070② A：**首次准备进度**''',
     '''        elif state == 'loading':
            _waited_app167 = time.monotonic() - getattr(
                self, '_tts_loading_since', time.monotonic())
            if _waited_app167 - getattr(self, '_tts_hint_last', -30.0) >= 30.0:
                self._tts_hint_last = _waited_app167
                self._ui_log('[TTS] 首次运行编译模型进行中：已等待 %.0f s'
                             '（APP-167 §2）' % _waited_app167)
            # 🔴🔴🔳 APP-069④ / APP-070② A：**首次准备进度**'''),
    ('''                   tip=('语音模型首次准备中（约 %s，仅首次）'
                        % (_pg.get('eta') or '20 分钟'))''',
     '''                   tip=('首次运行需要编译模型，预计需要数分钟；'
                        '已等待 %.0f s（仅首次）' % _waited_app167)'''),
], expect_crlf=False)

# ── 3) tts_worker.py: shared worker log seen by CLI/GUI/bridge logs (CRLF) ──
patch('tts_worker.py', [
    ('''        engine = self._try_load_babelvox()   # 🔴 失败即抛（不再返回 None）'''.replace('\n', '\r\n'),
     '''        # 🔴 APP-167 §2：三个入口（CLI / GUI / Start_Bridge）的日志都来自本 worker，
        #    在这里打首启提示 + 每 30 s 已等待秒数，避免客户误以为卡死。
        _hint_stop = threading.Event()
        def _first_run_hint():
            while not _hint_stop.wait(30.0):
                log('[tts_worker] 首次运行编译模型进行中：已等待 %.0f s（APP-167 §2）'
                    % (time.perf_counter() - t0))
        log('[tts_worker] 首次运行需要编译模型，预计需要数分钟；已等待 0 s（APP-167 §2）')
        threading.Thread(target=_first_run_hint, daemon=True).start()
        try:
            engine = self._try_load_babelvox()   # 🔴 失败即抛（不再返回 None）
        finally:
            _hint_stop.set()'''.replace('\n', '\r\n')),
], expect_crlf=True)

# ── 4) bridge_bootstrap.py: desktop .lnk bridge path ──
patch('bridge_bootstrap.py', [
    ('''    log('bootstrap 启动 argv=%r' % (argv,))''',
     '''    log('bootstrap 启动 argv=%r' % (argv,))
    log('首次运行需要编译模型，预计需要数分钟；已等待 0 s（APP-167 §2）')'''),
    ('''    try:
        with open(LOG_PATH, 'a', encoding='utf-8', errors='replace') as lf:
            rc = subprocess.call(
                [pyw] + args, cwd=os.path.join(pkg, 'ext', 'bridge'),
                env=env, stdout=lf, stderr=subprocess.STDOUT)
    except Exception as e:
        return fail('无法启动桥接进程：%r' % (e,))''',
     '''    import threading
    _hint_stop = threading.Event()
    _hint_t0 = time.monotonic()
    def _first_run_hint():
        while not _hint_stop.wait(30.0):
            log('首次运行编译模型进行中：已等待 %.0f s（APP-167 §2）'
                % (time.monotonic() - _hint_t0))
    threading.Thread(target=_first_run_hint, daemon=True).start()
    try:
        with open(LOG_PATH, 'a', encoding='utf-8', errors='replace') as lf:
            rc = subprocess.call(
                [pyw] + args, cwd=os.path.join(pkg, 'ext', 'bridge'),
                env=env, stdout=lf, stderr=subprocess.STDOUT)
    except Exception as e:
        return fail('无法启动桥接进程：%r' % (e,))
    finally:
        _hint_stop.set()'''),
], expect_crlf=False)

print('APP-167 §2 patch complete')
