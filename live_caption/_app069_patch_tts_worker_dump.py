#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""🔴🔴🔳 APP-069① 补丁：**修 `--tts-out` 落盘的时间轴混音**（定点替换 + 唯一命中断言）。

## 根因（`results/app/app267_app069a_rootcause_evidence.json`，6 PASS / 0 FAIL）

原实现（`tts_worker.py::_flush_timeline`）把每句音频放在
「**本句合成完成**的时刻 − 首句完成时刻」处，长度取**原始**时长：

```
i = int(t_start_s * sr);  j = min(i + len(w), total);  out[i:j] += w[:j-i]
```

⇒ ① 某句合成得比 1× 快 ⇒ 它与下一句之间留**空洞**（实测 **24 段全零 / 54.24 s**）
⇒ ② 某句合成得比 1× 慢 ⇒ 两句**重叠**，而重叠处是 `+=`（**相加**）⇒ 幅度翻倍/削波
⇒ **两者都是落盘算法的假象**，不是合成侧静音（逐句 peak/rms 全健康）。

## 修法

改成**顺序拼接**：内容 = **变速后**（真正送进 OutputStream 的那段）音频，
每句占**互不重叠**的区间 ⇒ ① 无空洞（全零段 = 0）② 无重叠相加
③ 每句的 `wav_t0`/`wav_t1` 唯一且可切 ⇒ reviewer 可逐句复核。

## 用法
```
C:/Users/Trekker-PTL/confucius4-openvino/.venv/Scripts/python.exe live_caption/_app069_patch_tts_worker_dump.py
```
"""
from __future__ import annotations

import ast
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, 'tts_worker.py')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sub1(text, old, new, tag):
    """**唯一命中**替换（命中 0 次或 >1 次都报错）。"""
    n = text.count(old)
    if n != 1:
        raise SystemExit('❌ %s：命中 %d 次（须恰好 1 次）' % (tag, n))
    return text.replace(old, new, 1)


# ══════════════════════════════════════════════════════════════════════
# 新代码块
# ══════════════════════════════════════════════════════════════════════
NEW_OUT_PARTS_DECL = '''        wav_parts = []
        # 🔴🔴🔳 APP-069①：**真正送进 OutputStream 的音频**（变速后 `w_out`）
        #   ⇒ 落盘 wav 用它（**顺序拼接**）⇒ 内容 = 用户真实听到的那段。
        #   ⚠️ 与 `acc_parts` 的区别：`acc_parts` 只在 `dump_dir` 时收集；
        #     这里**只要在落盘模式**就收集（`--tts-out` 单独用也要）。
        out_parts = []
'''

NEW_FLUSH = '''    def _flush_timeline(self):
        """落盘模式收尾：把逐句音频**顺序拼接**成一个 wav。

        🔴🔴🔳 **APP-069①：为什么必须顺序拼接**（原实现是「按墙钟时间戳摆位」）
        ────────────────────────────────────────────────────────────
        原实现把每句放在「本句**合成完成**的时刻 − 首句完成时刻」处，
        长度取**原始**时长 ⇒
          ① 合成快于 1× ⇒ 两句之间留**空洞**（实测 **24 段全零 / 54.24 s**）
          ② 合成慢于 1× ⇒ 两句**重叠**，而重叠处是 `out[i:j] += w`（**相加**）
             ⇒ 幅度翻倍甚至削波（实测 wav peak 触到 0.99997）
        ⇒ **两个都是落盘算法的假象**，不是合成侧静音
          （逐句 peak/rms 全健康 ⇒ `results/app/app267_app069a_rootcause_evidence.json`）。

        🔴 **改成顺序拼接**（= 送进 OutputStream 的实际顺序与内容）：
          · 每句占**互不重叠**的区间 ⇒ `wav_t0`/`wav_t1` 唯一且可切
          · 句间不再有空洞 ⇒ 全零段数 = 0（判据见 `app268`）
          · 内容 = **变速后**的音频（真正送进 OutputStream 的那段）
        """
        if not self.out_wav or not self._timeline:
            return
        import numpy as np
        sr = self.sr                     # 🔴 采样率随引擎走（BabelVox=24000）
        items = list(self._timeline)
        # 🔴 顺序累加（不再按时间戳摆位 ⇒ 无空洞、无重叠相加）
        spans = []
        total = 0
        for jid, w in items:
            n = int(len(w))
            spans.append((jid, total, total + n, w))
            total += n
        out = np.zeros(total, dtype=np.float32)
        for _jid, i, j, w in spans:
            out[i:j] += w
        # 🔴🔴🔳 逐句 `wav_t0`/`wav_t1`/`peak`/`rms_db` ⇒ 回填进 jsonl 行
        #   （供 reviewer 逐句切 wav 复核；收尾会整体重写 jsonl ⇒ 来得及）
        try:
            by_id = {}
            for _r in self._jsonl_rows:
                if _r.get('id') is not None:
                    by_id[int(_r['id'])] = _r
            for jid, i, j, w in spans:
                r = by_id.get(int(jid))
                if r is None:
                    continue
                seg = np.asarray(w, dtype=np.float64)
                r['wav_t0'] = round(i / float(sr), 4)
                r['wav_t1'] = round(j / float(sr), 4)
                r['wav_peak'] = (round(float(np.max(np.abs(seg))), 6)
                                 if seg.size else 0.0)
                _rms = (float(np.sqrt(np.mean(seg ** 2)))
                        if seg.size else 0.0)
                r['wav_rms_db'] = (round(20.0 * math.log10(_rms), 2)
                                   if _rms > 1e-12 else None)
        except Exception as e:
            log('[tts_worker] 逐句 wav 指标回填失败（不影响落盘）：%s' % e)
        try:
            import soundfile as sf
            sf.write(self.out_wav, out, sr)
            log(f'[tts_worker] 已落盘 {self.out_wav}'
                f'（{len(out)/sr:.2f}s，{len(items)} 句，{sr} Hz）')
        except Exception as e:
            log(f'[tts_worker] 落盘失败：{e}')

'''

NEW_JSONL_KEYS = '''    'voice_spk', 'voice_kind',
)

# 🔴🔴🔳 APP-069①：**逐句 wav 指标**（落盘 wav 里的位置 + 幅度）
#   `wav_t0` / `wav_t1` —— 这一句在 wav 里的起止秒（**顺序拼接后互不重叠**）
#   `wav_peak`         —— 这一句在 wav 里的绝对峰值
#   `wav_rms_db`       —— 这一句在 wav 里的 RMS（dBFS）
#   ⇒ reviewer 可按 `wav_t0`/`wav_t1` **逐句切开**复核（不再靠猜）
_APP069_JSONL_KEYS = (
    'wav_t0', 'wav_t1', 'wav_peak', 'wav_rms_db',
)
'''


def main() -> int:
    raw = open(TARGET, 'rb').read()
    crlf = raw.count(b'\r\n') == raw.count(b'\n')
    text = raw.decode('utf-8')
    if crlf:
        # 🔴 本机工作副本是 CRLF ⇒ 多行匹配串必须带 `\r\n`（统一转 LF 处理）
        text = text.replace('\r\n', '\n')
    before_sha = sha(raw)
    print('原文件：%d bytes ｜ sha %s ｜ 行尾 %s'
          % (len(raw), before_sha[:16], 'CRLF' if crlf else 'LF'))

    # ── P1：句子作用域新增 `out_parts` ────────────────────────────────
    text = sub1(
        text,
        "        wav_parts = []\n",
        NEW_OUT_PARTS_DECL,
        'P1 out_parts 声明')

    # ── P2：块级把 `w_out` 收进 `out_parts` ────────────────────────────
    text = sub1(
        text,
        "                        wav_parts.append(w)\n",
        "                        wav_parts.append(w)\n"
        "                        # 🔴🔴🔳 APP-069①：落盘 wav 用**变速后**的音频\n"
        "                        #   （= 真正送进 OutputStream 的那段 ⇒ 内容保真）\n"
        "                        if self.out_wav:\n"
        "                            out_parts.append(w_out)\n",
        'P2 块级收 w_out')

    # ── P3：变速器收尾块（tail）也要进 `out_parts` ──────────────────────
    text = sub1(
        text,
        "                            if self.dump_dir:\n"
        "                                acc_parts.append(np.asarray(\n"
        "                                    _tail, dtype=np.float32))\n",
        "                            if self.dump_dir:\n"
        "                                acc_parts.append(np.asarray(\n"
        "                                    _tail, dtype=np.float32))\n"
        "                            # 🔴🔴🔳 APP-069①：收尾块同样算「送进 OutputStream 的音频」\n"
        "                            if self.out_wav:\n"
        "                                out_parts.append(np.asarray(\n"
        "                                    _tail, dtype=np.float32))\n",
        'P3 tail 收进 out_parts')

    # ── P4：时间轴追加改成「顺序拼接」+ 记 jid ────────────────────────
    text = sub1(
        text,
        "        if self.out_wav and wav_parts:\n"
        "            # ── 落盘模式：整句一次性入时间轴（见循环内的说明）──\n"
        "            now = time.perf_counter()\n"
        "            if self._t0 is None:\n"
        "                self._t0 = now\n"
        "            wav = np.concatenate(wav_parts) if len(wav_parts) > 1 else wav_parts[0]\n"
        "            self._timeline.append((now - self._t0, wav.copy()))\n",
        "        if self.out_wav and out_parts:\n"
        "            # 🔴🔴🔳 APP-069①：**顺序拼接**（不再按墙钟时间戳摆位）\n"
        "            #   ⚠️ 旧实现按「合成完成时刻」摆位 ⇒ ① 留空洞（全零段 24 段 / 54.24 s）\n"
        "            #     ② 重叠处 `+=` 相加 ⇒ 幅度翻倍 ⇒ **两个都是落盘假象**。\n"
        "            #   ⇒ 现在只记「本句音频 + jid」，**位置在收尾时顺序累加**。\n"
        "            now = time.perf_counter()\n"
        "            if self._t0 is None:\n"
        "                self._t0 = now\n"
        "            wav = (np.concatenate(out_parts) if len(out_parts) > 1\n"
        "                   else out_parts[0])\n"
        "            self._timeline.append((jid, wav.copy()))\n",
        'P4 时间轴追加')

    # ── P5：`_flush_timeline` **整段替换**（def → 下一个 def）──────────
    #   ⚠️ 用「函数首行 → 下一个 `    def `」的**区间**替换 ⇒ 不依赖函数体
    #      内部任何一行字面量（f-string 拼接极易写错）。
    i0 = text.index('    def _flush_timeline(self):')
    i1 = text.index('    def ', i0 + 10)
    old_len = i1 - i0
    text = text[:i0] + NEW_FLUSH + text[i1:]
    print('   P5 _flush_timeline：区间替换 %d 字符 → %d 字符'
          % (old_len, len(NEW_FLUSH)))

    # ── P6：jsonl 白名单新增 APP-069 的 4 个字段 ────────────────────────
    text = sub1(
        text,
        "    'voice_spk', 'voice_kind',\n)\n",
        NEW_JSONL_KEYS,
        'P6 APP-069 jsonl 白名单')

    # ── P7：`_record_jsonl` 把 APP-069 字段并进 row ────────────────────
    text = sub1(
        text,
        "            # 🔴🔴🔴 APP-036 C1 + APP-037 C：**排队等待 / 句首标点**\n"
        "            for k in _APP036_JSONL_KEYS:\n"
        "                if k in tel:\n"
        "                    row[k] = tel[k]\n",
        "            # 🔴🔴🔳 APP-069①：**逐句 wav 指标**（wav_t0/wav_t1/peak/rms_db）\n"
        "            for k in _APP069_JSONL_KEYS:\n"
        "                if k in tel:\n"
        "                    row[k] = tel[k]\n"
        "            # 🔴🔴🔴 APP-036 C1 + APP-037 C：**排队等待 / 句首标点**\n"
        "            for k in _APP036_JSONL_KEYS:\n"
        "                if k in tel:\n"
        "                    row[k] = tel[k]\n",
        'P7 _record_jsonl 并入 APP-069 字段')

    # ── 校验 ────────────────────────────────────────────────────────────
    try:
        ast.parse(text)
    except SyntaxError as e:
        raise SystemExit('❌ 语法错误：%r' % e)

    for must in ('out_parts', '_APP069_JSONL_KEYS', 'wav_t0',
                 '顺序拼接', 'import math'):
        if must not in text:
            raise SystemExit('❌ 校验失败：缺少 %r' % must)
    if 'out[i:j] += w[:j - i]' in text:
        raise SystemExit('❌ 校验失败：旧的「按时间戳摆位 + += 相加」仍在')
    if text.count('def _flush_timeline') != 1:
        raise SystemExit('❌ 校验失败：_flush_timeline 数量异常')

    # ── 写回（保留原行尾）─────────────────────────────────────────────
    if crlf:
        text = text.replace('\n', '\r\n')
    data = text.encode('utf-8')
    open(TARGET, 'wb').write(data)
    print('✅ 已写入 %s' % TARGET)
    print('   bytes %d → %d ｜ sha %s → %s'
          % (len(raw), len(data), before_sha[:16], sha(data)[:16]))
    print('   行尾：%s' % ('CRLF（保留）' if crlf else 'LF（保留）'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
