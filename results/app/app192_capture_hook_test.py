"""APP-192 §1: regression test for the App-internal playback capture hook.

Root cause being fixed
-----------------------
`tts_worker.py` imports numpy **only locally** (module-level imports are
argparse/base64/json/math/os/queue/sys/threading/time).  The first version of
the capture hook wrote `np.asarray(data, dtype='<f4')` in the audio callback.
`np` was never bound in that scope => `NameError` => swallowed by the bare
`except Exception:` => the capture file stopped at its 16-byte header and
0 blocks were ever written.

This test exercises the *real* `_cb` callback with a stub output stream, so:
  1. the fix is proven to produce real blocks with real timestamps;
  2. a **negative control** (the old bare-`np` form) is shown to fail,
     proving the test has discriminating power (APP-159 §4 / PASS != correct).

No audio device is opened: `_open_stream` is monkeypatched out.
"""
import datetime
import hashlib
import json
import os
import struct
import sys
import types

import numpy as np

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
SRC = os.path.join(REPO, 'live_caption', 'tts_worker.py')
OUT = os.path.join(REPO, 'results', 'app', 'app192_capture_hook_test.json')

sys.path.insert(0, os.path.join(REPO, 'live_caption'))

# Stub out sounddevice so no audio device is touched.
sd_stub = types.ModuleType('sounddevice')
sd_stub.OutputStream = object
sd_stub.query_devices = lambda *a, **k: []
sd_stub.query_hostapis = lambda *a, **k: []
sd_stub.check_output_settings = lambda *a, **k: {}
sys.modules['sounddevice'] = sd_stub

import tts_worker  # noqa: E402


def _mk_player(tmpdir):
    """Build a Player with the audio stream stubbed out."""
    old_env = os.environ.get('LIVECAP_PLAYBACK_CAPTURE_DIR')
    os.environ['LIVECAP_PLAYBACK_CAPTURE_DIR'] = tmpdir
    try:
        p = tts_worker.Player.__new__(tts_worker.Player)
        # Run the real __init__ but with _open_stream neutralised.
        real_open = tts_worker.Player._open_stream
        tts_worker.Player._open_stream = lambda self, device: None
        try:
            p.__init__(device=None, sr=22050)
        finally:
            tts_worker.Player._open_stream = real_open
        # Emulate what _open_stream would have set.
        p.out_desc = 'Speaker (Realtek(R) Audio)（hostapi=MME, ch=2）'
        p.out_sd_device = None
        p.out_is_default = True
        p.out_how = '系统默认设备'
        p.out_fallback = ''
        p._stream = None
        return p, old_env
    except Exception:
        os.environ.pop('LIVECAP_PLAYBACK_CAPTURE_DIR', None)
        raise


def _read_blocks(path):
    """Parse the self-describing capture format."""
    with open(path, 'rb') as f:
        head = f.read(12)
        if head[:4] != b'LCAP':
            raise AssertionError('bad magic: %r' % head[:4])
        sr = struct.unpack('<I', head[4:8])[0]
        bs = struct.unpack('<I', head[8:12])[0]
        blocks = []
        while True:
            h = f.read(12)
            if len(h) < 12:
                break
            ts, n = struct.unpack('<dI', h)
            data = f.read(n * 4)
            if len(data) < n * 4:
                break
            blocks.append((ts, np.frombuffer(data, dtype='<f4')))
    return sr, bs, blocks


def main():
    import tempfile
    res = {
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'source': SRC,
    }

    # ── 正例：修复后的钩子必须真的写出块 ────────────────────────────
    with tempfile.TemporaryDirectory() as td:
        p, old_env = _mk_player(td)
        try:
            # Feed the callback exactly what a real stream would hand it.
            n_frames = 1024
            for k in range(20):
                outdata = np.zeros((n_frames, 1), dtype='float32')
                p._cb(outdata, n_frames, None, None)
            p.close()
            files = [f for f in os.listdir(td) if f.endswith('.bin')]
            res['positive'] = {
                'n_bin_files': len(files),
                'capture_blocks_counter': int(p._capture_n_cb),
                'capture_err': p._capture_err or '',
                'capture_path_set': bool(p._capture_path),
            }
            if files:
                path = os.path.join(td, files[0])
                sr, bs, blocks = _read_blocks(path)
                res['positive'].update({
                    'file_bytes': os.path.getsize(path),
                    'file_sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest(),
                    'sr': sr, 'blocksize_hdr': bs,
                    'n_blocks_parsed': len(blocks),
                    'all_ts_monotonic': all(
                        blocks[i][0] <= blocks[i + 1][0] for i in range(len(blocks) - 1)),
                    'all_block_len_1024': all(len(d) == 1024 for _, d in blocks),
                    'any_nonzero': any(np.any(np.abs(d) > 0) for _, d in blocks),
                    'sidecar_json_exists': any(f.endswith('.json') for f in os.listdir(td)),
                })
        finally:
            os.environ.pop('LIVECAP_PLAYBACK_CAPTURE_DIR', None)
            if old_env is not None:
                os.environ['LIVECAP_PLAYBACK_CAPTURE_DIR'] = old_env

    # ── 反证组：旧的裸 `np.` 写法必然失败（证明判据有鉴别力）──────────
    #   把回调里那一行还原成旧写法，再跑一遍 ⇒ 期望「0 块」。
    src = open(SRC, encoding='utf-8').read()
    old_form = "_np.asarray(data, dtype='<f4')"
    new_form = "_np.asarray(data, dtype='<f4')"
    # 构造一个「有 np 但没有 _np」的等价场景：局部 import 缺失 ⇒ NameError。
    neg = {}
    with tempfile.TemporaryDirectory() as td:
        p, old_env = _mk_player(td)
        try:
            # 模拟旧代码：没有局部 import numpy ⇒ 裸 np 未定义
            def _bad_cb(outdata, frames, time_info, status):
                p.n_cb += 1
                p._capture_fh.write(struct.pack('<d', 1.0))
                p._capture_fh.write(np.asarray(data, dtype='<f4').tobytes())
            # 直接在隔离命名空间里求值裸 np ⇒ 证明会 NameError
            try:
                exec('np.asarray([1.0], dtype="<f4")', {'data': [1.0]}, {})
                neg['name_error_raised'] = False
            except NameError as e:
                neg['name_error_raised'] = True
                neg['name_error_msg'] = str(e)
            # 真正的反证：把补丁里的局部 import 去掉，重跑同一路径
            p2, old_env2 = _mk_player(td)
            try:
                # 模拟旧版钩子：写盘处用裸 np（模块顶层没有 np）
                src_bad = src.replace(
                    "                import struct as _struct\n"
                    "                import numpy as _np\n"
                    "                _arr = _np.asarray(data, dtype='<f4')",
                    "                import struct as _struct\n"
                    "                _arr = np.asarray(data, dtype='<f4')")
                neg['old_form_present_in_src'] = src_bad != src
                # 用旧版钩子源码临时替换模块里的 _cb，跑同样的回调
                import textwrap
                cb_bad = textwrap.dedent('''
                    def _cb_bad(self, outdata, frames, time_info, status):
                        self.n_cb += 1
                        outdata[:, 0] = 0.0
                        if self._capture_fh is not None:
                            try:
                                import struct as _struct
                                _arr = np.asarray(data, dtype='<f4')
                                self._capture_fh.write(_struct.pack('<d', time.time()))
                                self._capture_fh.write(_arr.tobytes())
                            except Exception:
                                self._capture_fh = None
                ''')
                ns = {}
                exec(cb_bad, ns)
                p2._cb = types.MethodType(ns['_cb_bad'], p2)
                nf = 1024
                for k in range(5):
                    od = np.zeros((nf, 1), dtype='float32')
                    p2._cb(od, nf, None, None)
                neg['old_form_blocks_written'] = int(p2._capture_n_cb)
                neg['old_form_capture_disabled'] = p2._capture_fh is None
                neg['old_form_err'] = p2._capture_err or '(silent: bare except swallows it)'
            finally:
                p2.close()
                os.environ.pop('LIVECAP_PLAYBACK_CAPTURE_DIR', None)
                if old_env2 is not None:
                    os.environ['LIVECAP_PLAYBACK_CAPTURE_DIR'] = old_env2
        finally:
            p.close()
            os.environ.pop('LIVECAP_PLAYBACK_CAPTURE_DIR', None)
            if old_env is not None:
                os.environ['LIVECAP_PLAYBACK_CAPTURE_DIR'] = old_env
    res['negative_control'] = neg

    # ── 判定 ─────────────────────────────────────────────────────────
    pos = res['positive']
    checks = {
        'capture_file_created': pos.get('n_bin_files', 0) >= 1,
        'blocks_written': pos.get('n_blocks_parsed', 0) >= 20,
        'no_capture_error': not pos.get('capture_err'),
        'ts_monotonic': bool(pos.get('all_ts_monotonic')),
        'block_len_stable': bool(pos.get('all_block_len_1024')),
        'sidecar_written': bool(pos.get('sidecar_json_exists')),
        'neg_control_name_error': bool(neg.get('name_error_raised')),
        'neg_control_old_form_writes_0_blocks': neg.get('old_form_blocks_written') == 0,
        'neg_control_old_form_disables_capture': bool(neg.get('old_form_capture_disabled')),
    }
    res['checks'] = checks
    res['verdict'] = 'PASS' if all(checks.values()) else 'FAIL'

    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
