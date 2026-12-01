# -*- coding: utf-8 -*-
"""APP-163 §1：修 `tts_worker.py` 的 `_telemetry_snapshot` NameError。

## 缺陷（reviewer 12-01 从 sp7 zip 隔离复核查到）

`app/tts_worker.py` 的 `_telemetry_snapshot` 里用了 `_app123_limiter`，
那是 `synth()` 里的**局部变量** ⇒ 在 `_telemetry_snapshot` 作用域里没有定义
⇒ **每次调用都抛 NameError** ⇒ App 本体 TTS 每句都报错（sp7 诊断臂 21/21 失败）。

由提交 `0d606bb`（11-23，APP-122..127）引入。
完整版 v2.6 / MiniMVP v1.2.1 / SpecialMVP sp7 都有；已发客户的 v1.1.1 没有。

## 修法（reviewer 指定）

「把 limiter 字典作为参数传给 `_telemetry_snapshot`（**默认 None**），
三个调用点都改，**不要改成模块级全局变量**。」

本脚本严格照办：
  · 形参 `limiter=None`（默认 None）；
  · **三个调用点**全部显式传参；
  · **不引入模块级全局变量**（脚本末尾有断言把关）。

## 🔴 写入纪律（三件套）

1. 备份（`shutil.copy2` ⇒ `.bak_app163_<tag>`）；
2. **写前**在内存里跑真不变量 + **还原式复核**（把 new→old 反向替换回来
   ⇒ 必须与原始字节**逐字节相同**）；
3. 写临时文件 → `os.replace` 原子落位；
   写后另起脚本复核 + `numstat`。

🔴 **行尾纪律**：目标文件是**纯 CRLF**（5117 CRLF / 0 bare LF）
⇒ **禁用 Edit 工具**（它会规整行尾）⇒ 本脚本在**字节层**做定点替换，
   替换片段自带 `\r\n` ⇒ 行尾形态**一字不变**。
"""
import io
import os
import shutil
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
TARGET = os.path.join(REPO, 'live_caption', 'tts_worker.py')

# ── 六个定点替换（old, new）────────────────────────────────────────
#   每条 old 片段在全文里**必须唯一命中**（脚本断言 count == 1）。
PATCHES = [
    # P1 签名：加 `limiter=None` 形参
    (b"    def _telemetry_snapshot(self, n_samples, n_parts, peak, rms_dbfs,\r\n"
     b"                            n_nan_inf, base_cb, base_read, base_underflow):\r\n",
     b"    def _telemetry_snapshot(self, n_samples, n_parts, peak, rms_dbfs,\r\n"
     b"                            n_nan_inf, base_cb, base_read, base_underflow,\r\n"
     b"                            limiter=None):\r\n"),

    # P2 函数体：`_app123_limiter` → 形参 `limiter`（**不改作用域语义**）
    (b"                   **({'n_clipped': int(_app123_limiter['n_clipped']),\r\n"
     b"                       'n_near_full_scale': int(_app123_limiter['n_near_full_scale']),\r\n"
     b"                       'peak_before_limit': float(_app123_limiter['peak_before']),\r\n"
     b"                       'limiter_gain': float(_app123_limiter['limiter_gain'])}\r\n"
     b"                      if _app123_limiter else {}),\r\n",
     b"                   **({'n_clipped': int(limiter['n_clipped']),\r\n"
     b"                       'n_near_full_scale': int(limiter['n_near_full_scale']),\r\n"
     b"                       'peak_before_limit': float(limiter['peak_before']),\r\n"
     b"                       'limiter_gain': float(limiter['limiter_gain'])}\r\n"
     b"                      if limiter else {}),\r\n"),

    # P3 调用点①（无播放器 ⇒ 报错路径 ⇒ 没有音频 ⇒ 无 limiter）
    (b"                  'telemetry': self._telemetry_snapshot(0, 0, 0.0, 0.0, 0,\r\n"
     b"                                                        base_cb, base_read,\r\n"
     b"                                                        base_underflow)})\r\n",
     b"                  'telemetry': self._telemetry_snapshot(0, 0, 0.0, 0.0, 0,\r\n"
     b"                                                        base_cb, base_read,\r\n"
     b"                                                        base_underflow,\r\n"
     b"                                                        limiter=None)})\r\n"),

    # P4 调用点②（合成线程 ⇒ limiter 就在作用域里）
    (b"        tel = self._telemetry_snapshot(n_samples, n_parts, peak, rms_dbfs,\r\n"
     b"                                       n_nan + n_inf, base_cb, base_read,\r\n"
     b"                                       base_underflow)\r\n",
     b"        tel = self._telemetry_snapshot(n_samples, n_parts, peak, rms_dbfs,\r\n"
     b"                                       n_nan + n_inf, base_cb, base_read,\r\n"
     b"                                       base_underflow,\r\n"
     b"                                       limiter=_app123_limiter)\r\n"),

    # P5 调用点③（看门狗线程重算 ⇒ 从 job 里取合成那一刻的 limiter 快照）
    (b"        tel = self._telemetry_snapshot(\r\n"
     b"            job['n_samples'], job['n_parts'], job['peak'], job['rms_dbfs'],\r\n"
     b"            job['nan_inf'], job['base_cb'], job['base_read'],\r\n"
     b"            job['base_underflow'])\r\n",
     b"        tel = self._telemetry_snapshot(\r\n"
     b"            job['n_samples'], job['n_parts'], job['peak'], job['rms_dbfs'],\r\n"
     b"            job['nan_inf'], job['base_cb'], job['base_read'],\r\n"
     b"            job['base_underflow'],\r\n"
     b"            limiter=job.get('limiter'))\r\n"),

    # P6 job 字典：把 limiter 快照带进 job（供调用点③用）
    (b"                base_underflow=base_underflow,\r\n"
     b"                prebuffer_s=prebuffer_s, prebuffer_short=prebuffer_short,\r\n",
     b"                base_underflow=base_underflow,\r\n"
     b"                limiter=_app123_limiter,\r\n"
     b"                prebuffer_s=prebuffer_s, prebuffer_short=prebuffer_short,\r\n"),
]


def invariants(b, exp_nl, exp_crlf):
    """真不变量：写前/写后都必须成立。

    🔴 期望值**由补丁集派生**（不写死）⇒ 改补丁不会造成「断言与补丁脱节」的假 FAIL。
    """
    out = []
    ok = True

    def chk(name, cond, detail=''):
        nonlocal ok
        out.append({'name': name, 'pass': bool(cond), 'detail': str(detail)})
        if not cond:
            ok = False

    chk('行数符合补丁集派生值', b.count(b'\n') == exp_nl,
        'LF count=%d（期望 %d）' % (b.count(b'\n'), exp_nl))
    chk('CRLF 数符合补丁集派生值', b.count(b'\r\n') == exp_crlf,
        'CRLF=%d（期望 %d）' % (b.count(b'\r\n'), exp_crlf))
    chk('无裸 LF（行尾形态一字不变）', b.count(b'\n') - b.count(b'\r\n') == 0,
        'bare LF=%d' % (b.count(b'\n') - b.count(b'\r\n')))
    chk('无 BOM', not b.startswith(b'\xef\xbb\xbf'))
    chk('无 U+FFFD', b.count(b'\xef\xbf\xbd') == 0,
        'n=%d' % b.count(b'\xef\xbf\xbd'))
    chk('文件末尾仍有换行', b.endswith(b'\r\n'))
    # 章节数不变：'## §' 之类无关，用 def 计数代替
    chk('def 数量不变', b.count(b'\r\n    def ') == ORIG_DEF_COUNT,
        'def=%d' % b.count(b'\r\n    def '))
    return ok, out


def main():
    global ORIG_DEF_COUNT
    if not os.path.isfile(TARGET):
        print('MISSING', TARGET)
        return 2
    orig = open(TARGET, 'rb').read()
    ORIG_DEF_COUNT = orig.count(b'\r\n    def ')
    print('原始：bytes=%d  CRLF=%d  def=%d'
          % (len(orig), orig.count(b'\r\n'), ORIG_DEF_COUNT))

    # ── 1. 备份 ────────────────────────────────────────────────────
    tag = time.strftime('%Y%m%d_%H%M%S')
    bak = TARGET + '.bak_app163_' + tag
    shutil.copy2(TARGET, bak)
    print('备份 →', bak)

    # ── 2a. 写前：唯一命中断言 ─────────────────────────────────────
    cur = orig
    for i, (old, new) in enumerate(PATCHES, 1):
        n = cur.count(old)
        if n != 1:
            print('[ABORT] P%d 命中 %d 次（必须恰好 1 次）⇒ 零改动' % (i, n))
            print('   片段前 80B:', old[:80])
            return 3
    print('六条替换全部唯一命中（6/6）')

    # ── 2b. 写前：内存里施加替换 ───────────────────────────────────
    for old, new in PATCHES:
        cur = cur.replace(old, new, 1)

    # ── 2c. 还原式复核（反推）─────────────────────────────────────
    #   把 new→old 反向替换回来 ⇒ 必须与原始字节**逐字节相同**
    back = cur
    for old, new in reversed(PATCHES):
        n = back.count(new)
        if n != 1:
            print('[ABORT] 还原式复核失败：new 片段命中 %d 次 ⇒ 零改动' % n)
            return 4
        back = back.replace(new, old, 1)
    if back != orig:
        print('[ABORT] 还原式复核：字节不等 ⇒ 零改动')
        return 5
    print('还原式复核：反推后与原始字节**逐字节相同** ✔')

    # ── 2d. 写前：真不变量（对**改后**的字节跑）────────────────────
    exp_nl = orig.count(b'\n') + sum(new.count(b'\n') - old.count(b'\n')
                                  for old, new in PATCHES)
    exp_crlf = orig.count(b'\r\n') + sum(new.count(b'\r\n') - old.count(b'\r\n')
                                         for old, new in PATCHES)
    print('派生期望：LF=%d  CRLF=%d（净增 %d 行）'
          % (exp_nl, exp_crlf, exp_nl - orig.count(b'\n')))
    ok, checks = invariants(cur, exp_nl, exp_crlf)
    for c in checks:
        print('  [%s] %s %s' % ('PASS' if c['pass'] else 'FAIL', c['name'], c['detail']))
    if not ok:
        print('[ABORT] 不变量不通过 ⇒ 零改动')
        return 6

    # ── 2e. 语义自检：函数体里**不再**有 `_app123_limiter` 裸引用 ──
    body_start = cur.index(b'    def _telemetry_snapshot(')
    body_end = cur.index(b'\r\n    def ', body_start + 10)
    body = cur[body_start:body_end]
    if b'_app123_limiter' in body:
        print('[ABORT] 函数体内仍有 `_app123_limiter` ⇒ 零改动')
        return 7
    print('语义自检：`_telemetry_snapshot` 函数体内已无 `_app123_limiter` ✔')

    # ── 2f. **不引入模块级全局变量** ────────────────────────────────
    #   `_app123_limiter` 只允许出现在 `synth()` 内部（缩进 8/12 空格），
    #   **不允许**出现在模块级（缩进 0）。
    bad_global = []
    for i, line in enumerate(cur.split(b'\r\n'), 1):
        if b'_app123_limiter' in line and line.startswith(b'_app123_limiter'):
            bad_global.append(i)
    if bad_global:
        print('[ABORT] 出现模块级 `_app123_limiter` 行 %s ⇒ 零改动' % bad_global)
        return 8
    print('语义自检：无模块级 `_app123_limiter` 全局变量 ✔')

    # ── 3. 原子落位 ────────────────────────────────────────────────
    tmp = TARGET + '.tmp_app163'
    with io.open(tmp, 'wb') as f:
        f.write(cur)
    os.replace(tmp, TARGET)
    print('已落位：', TARGET)

    # ── 4. 写后自检 ────────────────────────────────────────────────
    now = open(TARGET, 'rb').read()
    if now != cur:
        print('[FAIL] 落盘字节 ≠ 预期字节')
        return 9
    ok2, checks2 = invariants(now, exp_nl, exp_crlf)
    for c in checks2:
        print('  [%s] %s %s' % ('PASS' if c['pass'] else 'FAIL', c['name'], c['detail']))
    if not ok2:
        print('[FAIL] 落盘后不变量不通过')
        return 10

    # ── 5. AST 语法检查 ────────────────────────────────────────────
    import ast
    try:
        ast.parse(now.decode('utf-8'))
        print('AST 解析 ✔')
    except SyntaxError as e:
        print('[FAIL] AST 解析失败：', e)
        return 11

    print('DONE  bytes %d → %d（+%d）' % (len(orig), len(now), len(now) - len(orig)))
    print('BAK', bak)
    return 0


if __name__ == '__main__':
    sys.exit(main())
