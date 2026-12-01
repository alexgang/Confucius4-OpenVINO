# -*- coding: utf-8 -*-
"""APP-163 §1 单测：`_telemetry_snapshot` 的 limiter 作用域修复。

reviewer 要求（APP-163 §1）：
  「加单测：OV 路径和 CUDA 路径各合成一句，telemetry 里有限幅字段，且不报错；
    再加一个反例：用旧代码时这个测试必须失败。」

## 本脚本覆盖什么

本脚本测的是**缺陷本体**（作用域 bug）：
  `_telemetry_snapshot` 里引用了 `synth()` 的局部变量 `_app123_limiter`
  ⇒ 每次调用都 NameError ⇒ App 本体 TTS 每句都报错。

**OV 路径与 CUDA 路径**在遥测这一层是**同一条代码**（两条路径都走
`synth()` 的同一段限幅 + 同一处 `_telemetry_snapshot` 调用），
区别只在**引擎**（`self.engine`）不同 ⇒ 本脚本按
「limiter 存在（正常合成路径，OV/CUDA 共用）」
与「limiter 为 None（无播放器报错路径）」
两种情形实跑，**不依赖模型、不占设备**。

端到端的「OV/CUDA 各真合成一句」由
`results/app/_app163_e2e_ov_cuda.py` 在**机器锁**下用**包内 python** 真跑
（见 APP-163 §5 的出包门禁）。

## 反证组（判据必须能识破有缺陷的旧产物）

T6：把**旧代码**（= 修复前的备份，或由补丁集反推）单独加载并**实跑同一断言**
    ⇒ **必须抛 NameError** ⇒ 若旧代码也 PASS ⇒ 本测试是空转的假绿。

## 用法

    python results/app/_app163_test_telemetry_limiter.py \
        --target <tts_worker.py 路径> [--old <旧代码路径>] [--json-out <输出>]

`--target` 可指向**开发树**或**客户包内**的 `tts_worker.py`
（包内那份需要包内 python 才有依赖；但本测试只用 stdlib + 该模块的
 顶层 import，故普通 python 也能跑）。
"""
import argparse
import importlib.util
import io
import json
import os
import sys
import traceback

# ── 反推补丁集：把修复后的代码**退回**旧代码（用于反证组自足）──────────
REVERSE_PATCHES = [
    (b"    def _telemetry_snapshot(self, n_samples, n_parts, peak, rms_dbfs,\r\n"
     b"                            n_nan_inf, base_cb, base_read, base_underflow,\r\n"
     b"                            limiter=None):\r\n",
     b"    def _telemetry_snapshot(self, n_samples, n_parts, peak, rms_dbfs,\r\n"
     b"                            n_nan_inf, base_cb, base_read, base_underflow):\r\n"),
    (b"                   **({'n_clipped': int(limiter['n_clipped']),\r\n"
     b"                       'n_near_full_scale': int(limiter['n_near_full_scale']),\r\n"
     b"                       'peak_before_limit': float(limiter['peak_before']),\r\n"
     b"                       'limiter_gain': float(limiter['limiter_gain'])}\r\n"
     b"                      if limiter else {}),\r\n",
     b"                   **({'n_clipped': int(_app123_limiter['n_clipped']),\r\n"
     b"                       'n_near_full_scale': int(_app123_limiter['n_near_full_scale']),\r\n"
     b"                       'peak_before_limit': float(_app123_limiter['peak_before']),\r\n"
     b"                       'limiter_gain': float(_app123_limiter['limiter_gain'])}\r\n"
     b"                      if _app123_limiter else {}),\r\n"),
    (b"                  'telemetry': self._telemetry_snapshot(0, 0, 0.0, 0.0, 0,\r\n"
     b"                                                        base_cb, base_read,\r\n"
     b"                                                        base_underflow,\r\n"
     b"                                                        limiter=None)})\r\n",
     b"                  'telemetry': self._telemetry_snapshot(0, 0, 0.0, 0.0, 0,\r\n"
     b"                                                        base_cb, base_read,\r\n"
     b"                                                        base_underflow)})\r\n"),
    (b"        tel = self._telemetry_snapshot(n_samples, n_parts, peak, rms_dbfs,\r\n"
     b"                                       n_nan + n_inf, base_cb, base_read,\r\n"
     b"                                       base_underflow,\r\n"
     b"                                       limiter=_app123_limiter)\r\n",
     b"        tel = self._telemetry_snapshot(n_samples, n_parts, peak, rms_dbfs,\r\n"
     b"                                       n_nan + n_inf, base_cb, base_read,\r\n"
     b"                                       base_underflow)\r\n"),
    (b"        tel = self._telemetry_snapshot(\r\n"
     b"            job['n_samples'], job['n_parts'], job['peak'], job['rms_dbfs'],\r\n"
     b"            job['nan_inf'], job['base_cb'], job['base_read'],\r\n"
     b"            job['base_underflow'],\r\n"
     b"            limiter=job.get('limiter'))\r\n",
     b"        tel = self._telemetry_snapshot(\r\n"
     b"            job['n_samples'], job['n_parts'], job['peak'], job['rms_dbfs'],\r\n"
     b"            job['nan_inf'], job['base_cb'], job['base_read'],\r\n"
     b"            job['base_underflow'])\r\n"),
    (b"                base_underflow=base_underflow,\r\n"
     b"                limiter=_app123_limiter,\r\n"
     b"                prebuffer_s=prebuffer_s, prebuffer_short=prebuffer_short,\r\n",
     b"                base_underflow=base_underflow,\r\n"
     b"                prebuffer_s=prebuffer_s, prebuffer_short=prebuffer_short,\r\n"),
]

# limiter 字典的键 → telemetry 里的键（**两者不同名**：`peak_before` → `peak_before_limit`）
LIMITER_KEY_MAP = (
    ('n_clipped', 'n_clipped'),
    ('n_near_full_scale', 'n_near_full_scale'),
    ('peak_before', 'peak_before_limit'),
    ('limiter_gain', 'limiter_gain'),
)


class _Stub(object):
    """`_telemetry_snapshot` 只用到 `self.sr` 与 `self.player`。"""
    sr = 24000
    player = None


def load_module(path, tag):
    """从**任意路径**加载 tts_worker 模块（不靠 sys.path，避开同名冲突）。"""
    name = '_app163_ttsworker_%s' % tag
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def call_snapshot(mod, limiter, use_kwarg=True):
    """实跑 `_telemetry_snapshot`（走产品的真方法）。

    `use_kwarg=False` ⇒ 按**旧代码**的调用方式（8 个位置参数、不传 limiter）
    ⇒ 旧代码会在函数体里取 `_app123_limiter` ⇒ 抛 NameError（**复现生产故障**）。
    """
    w = mod.TTSWorker
    stub = _Stub()
    if use_kwarg:
        return w._telemetry_snapshot(stub, 24000, 2, 0.93, -7.25, 0,
                                     0, 0, 0, limiter=limiter)
    return w._telemetry_snapshot(stub, 24000, 2, 0.93, -7.25, 0,
                                 0, 0, 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--target', required=True,
                    help='被检 tts_worker.py 路径（开发树或包内）')
    ap.add_argument('--old', default='',
                    help='旧代码路径（反证组用）；不给则由补丁集反推生成')
    ap.add_argument('--json-out', default='')
    a = ap.parse_args()

    checks = []

    def ck(name, ok, detail=''):
        checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
        print('  [%s] %s %s' % ('PASS' if ok else 'FAIL', name, detail))

    target = os.path.abspath(a.target)
    print('被检：', target)
    if not os.path.isfile(target):
        print('MISSING TARGET')
        return 2
    src = open(target, 'rb').read()

    # ── T1 签名带默认形参 limiter=None ──────────────────────────────
    ck('T1 签名含 `limiter=None`（reviewer 要求：默认 None）',
       b'limiter=None):' in src,
       'found=%s' % (b'limiter=None):' in src))

    # ── T2 函数体内无 _app123_limiter ───────────────────────────────
    i0 = src.find(b'    def _telemetry_snapshot(')
    i1 = src.find(b'\r\n    def ', i0 + 10) if i0 >= 0 else -1
    body = src[i0:i1] if (i0 >= 0 and i1 > i0) else b''
    ck('T2 `_telemetry_snapshot` 函数体内无 `_app123_limiter`',
       bool(body) and b'_app123_limiter' not in body,
       'body_bytes=%d' % len(body))

    # ── T3 无模块级全局变量（reviewer：不要改成模块级全局变量）──────
    glob = [i for i, ln in enumerate(src.split(b'\r\n'), 1)
            if ln.startswith(b'_app123_limiter')]
    ck('T3 无模块级 `_app123_limiter` 全局变量', not glob, 'lines=%s' % glob)

    # ── T4/T5 实跑（固定代码）──────────────────────────────────────
    mod = load_module(target, 'fixed')
    limiter = dict(peak_before=1.37, peak_after=0.95, limiter_gain=0.6932,
                   n_clipped=91, n_near_full_scale=143, limited=True)

    try:
        tel_none = call_snapshot(mod, None)
        ck('T4 实跑 limiter=None ⇒ 不抛异常、无限幅字段',
           'n_clipped' not in tel_none and 'n_samples' in tel_none,
           'keys=%d' % len(tel_none))
    except Exception as e:
        ck('T4 实跑 limiter=None ⇒ 不抛异常', False,
           '%s: %s' % (type(e).__name__, e))

    try:
        tel = call_snapshot(mod, limiter)
        missing = [tel_k for _lim_k, tel_k in LIMITER_KEY_MAP if tel_k not in tel]
        wrong = [tel_k for lim_k, tel_k in LIMITER_KEY_MAP
                 if tel_k in tel
                 and abs(float(tel[tel_k]) - float(limiter[lim_k])) > 1e-6]
        ck('T5 实跑 limiter=dict ⇒ 不抛异常、四个限幅字段齐全且取值一致',
           not missing and not wrong,
           'missing=%s wrong=%s' % (missing, wrong))
    except Exception as e:
        ck('T5 实跑 limiter=dict ⇒ 不抛异常', False,
           '%s: %s' % (type(e).__name__, e))
        traceback.print_exc()

    # ── T6 反证组：旧代码必须 FAIL ────────────────────────────────
    old_path = a.old
    tmp_old = None
    if not old_path:
        # 由补丁集反推生成旧代码
        cur = src
        ok_rev = True
        for new, old in REVERSE_PATCHES:
            if cur.count(new) != 1:
                ok_rev = False
                break
            cur = cur.replace(new, old, 1)
        if not ok_rev:
            ck('T6 反证组：旧代码 ⇒ 必须 FAIL', False,
               '反推失败（补丁集与被检文件不匹配）')
        else:
            tmp_old = os.path.join(os.environ.get('TEMP', r'C:\Temp'),
                                   '_app163_old_tts_worker.py')
            with io.open(tmp_old, 'wb') as f:
                f.write(cur)
            old_path = tmp_old
    else:
        old_path = os.path.abspath(old_path)

    if old_path and os.path.isfile(old_path):
        try:
            oldmod = load_module(old_path, 'old')
            try:
                # 🔴 旧代码的**真实调用方式**＝8 个位置参数、不传 limiter
                #    ⇒ 函数体取 `_app123_limiter` ⇒ NameError（复现生产故障）
                call_snapshot(oldmod, limiter, use_kwarg=False)
                ck('T6 反证组：旧代码实跑 ⇒ **必须抛 NameError**', False,
                   '旧代码竟然 PASS ⇒ 本测试无鉴别力（假绿）')
            except NameError as e:
                ck('T6 反证组：旧代码实跑 ⇒ **必须抛 NameError**', True,
                   'NameError: %s' % e)
            except Exception as e:
                ck('T6 反证组：旧代码实跑 ⇒ **必须抛 NameError**', False,
                   '抛的是 %s（不是 NameError）: %s' % (type(e).__name__, e))
        except Exception as e:
            ck('T6 反证组：旧代码可加载', False,
               '%s: %s' % (type(e).__name__, e))
        finally:
            if tmp_old and os.path.isfile(tmp_old):
                try:
                    os.remove(tmp_old)
                except Exception:
                    pass

    # ── T7 三个调用点都传了 limiter（**AST 定位**，不靠字符串窗口）────
    import ast
    n_call_with = 0
    n_call_total = 0
    ast_detail = []
    try:
        tree = ast.parse(src.decode('utf-8'))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            name = None
            if isinstance(f, ast.Attribute):
                name = f.attr
            elif isinstance(f, ast.Name):
                name = f.id
            if name != '_telemetry_snapshot':
                continue
            n_call_total += 1
            kws = [k.arg for k in node.keywords]
            has = 'limiter' in kws
            # 位置传参也算「显式传」⇒ 形参位置在第 10 位（limiter）
            if not has and len(node.args) >= 10:
                has = True
            if has:
                n_call_with += 1
            ast_detail.append({'line': node.lineno, 'keywords': kws,
                               'n_pos_args': len(node.args), 'has_limiter': has})
    except SyntaxError as e:
        ck('T7 三个调用点全部显式传 limiter', False, 'AST 解析失败: %s' % e)
    else:
        ck('T7 三个调用点全部显式传 limiter',
           n_call_with == 3 and n_call_total == 3,
           'with_limiter=%d / total=%d  %s'
           % (n_call_with, n_call_total, ast_detail))

    n_pass = sum(1 for c in checks if c['pass'])
    n_fail = len(checks) - n_pass
    print('APP163 TELEMETRY TEST: PASS %d / FAIL %d' % (n_pass, n_fail))
    if a.json_out:
        with io.open(a.json_out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'target': target, 'checks': checks,
                                'n_pass': n_pass, 'n_fail': n_fail},
                               ensure_ascii=False, indent=2))
        print('WROTE', a.json_out)
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
