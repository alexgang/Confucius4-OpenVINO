"""tts_worker.py — TTS 独立子进程（C-101 / P4）。

## 为什么独立进程

1. **不抢 GIL**：TTS 的重活是 numpy 特征提取 + numpy 采样 + S2A 的 25 步 Euler
   循环 + BigVGAN。这些都在主进程的话，会把 ASR / MT 饿死，字幕会卡。
2. **崩溃隔离**：worker 挂了只影响语音输出，字幕翻译照常（C-101 的硬要求）。

## 进程内协议

主进程 → worker（stdin，每行一个 JSON）：
    {"cmd": "synth", "id": 3, "text": "..."}
    {"cmd": "clone", "pcm": "<base64 float32 16k>"}     # 克隆说话人（可选）
    {"cmd": "quit"}

worker → 主进程（stdout，每行一个 JSON）：
    {"kind": "ready", "device": "GPU.0", "voice": "A"}
    {"kind": "first_packet", "latency_s": 0.83}
    {"kind": "played", "id": 3}
    {"kind": "error", "message": "..."}
    {"kind": "log", "message": "..."}

非 JSON 的行当作普通日志转发。

## 播放

🔴🔴🔴 **APP-028②：生产者 / 消费者架构**（2026-10-27）。

`sounddevice.OutputStream`（24000 Hz 或 22050 Hz、单声道、float32）
+ **无界内存音频队列**（`AudioQueue`）：

    合成线程（唯一，FIFO）──写──▶ AudioQueue（无界、保序）──取──▶ 播放回调

- **合成线程拿到 final 译文就连续合成**，不等上一句播完；
- 音频块写进内存里的**无界队列**（按句保持顺序、句内按块）⇒ **不设丢句上限**；
- **播放回调只从队列取数据**；队列空了 ⇒ **输出静音 + 计一次欠载**（**不丢句**）；
- **等播完 + 发 `played`** 由**独立的看门狗线程**（`_played_loop`）负责
  ⇒ 合成线程**不被播放速度卡住**；
- **用户手动停止 / 切换会话**时才清空队列（`clear_queue` 指令）。

⚠️ 旧实现（**已删除**）：`RingBuffer` = 3 s 有界环形缓冲 + 写满**反压阻塞**
⇒ 合成被播放速度卡住 ⇒ 谈不上「连续推理」；
主进程侧还叠了一层 `BACKLOG_MAX_S = 8` 的**丢句**逻辑 ⇒ 一律删除。

⚠️ **代价**：队列无界 ⇒ 若 RTF > 1，**语音滞后会持续累积**
⇒ 底栏实时显示「**语音滞后 X 秒**」⇒ 让用户看得见，但**不丢句**。

合成用**流式**路径（`native_stream.synth_stream`）：首块 25 token，之后每 50 token，
overlap 10，交叉淡化。这样第一包能早出来。
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import queue
import sys
import threading
import time
from collections import deque
from typing import Optional

# 🔴🔴🔳 **APP-098 二.1：worker 入口也强制 UTF-8**。
#   **为什么 worker 也要做**：TTS worker 是**独立子进程**
#   （`pythonw.exe` ⇒ 连控制台都没有 ⇒ stdout 是**管道/文件**）
#   ⇒ 英文 Windows 上同样是 cp1252 ⇒ worker 往管道写中文日志会
#   `UnicodeEncodeError` ⇒ **worker 直接崩**（而主进程只看到「TTS worker 退出」）。
#   ⚠️ 根因同上：`PYTHONIOENCODING` 是**启动时**读的 ⇒ 必须在**进程内** reconfigure。
#   ⚠️ `errors='replace'`：不可编码字符只丢字符、不抛异常。
for _stream_name in ('stdout', 'stderr'):
    try:
        _stream = getattr(sys, _stream_name, None)
        if _stream is not None and hasattr(_stream, 'reconfigure'):
            _stream.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

SR = 22050
CHUNK_SAMPLES = 1024          # 音频回调每次取多少采样

# 🔴 Qwen3-TTS（BabelVox）的输出采样率 —— **24000 Hz**（babelvox 原生）。
# 旧引擎（OVSynth + BigVGAN）是 22050 Hz。
# ⇒ 走 BabelVox 路线时播放流必须用 24000，否则**变调/加速**。
TTS_SR = 24000

# ⚠️ 2026-10-22 修：`_HERE` 之前**从未定义**，但被用了 2 处
#    （`_load_conds` 的 `voices/` 目录、`_update_clone` 的 `clone_C.npz`）
#    ⇒ `NameError: name '_HERE' is not defined` ⇒ 音色加载必崩 ⇒ `ready=False`。
_HERE = os.path.dirname(os.path.abspath(__file__))

# 🔴🔴🔴 APP-028②：**stdout 写锁**（模块级）。
#   多个线程同时 `emit()` / `log()` ⇒ 行会**交错** ⇒ 主进程 JSON 解析失败。
#   ⚠️ 必须在 `import threading` 之后定义。
_OUT_WLOCK = threading.Lock()

# 🔴🔴🔴 APP-027②：**写进 `x.tts.jsonl` 的逐句遥测字段**
#   ⇒ V1/V2 验收要的是**机器可算的逐句指标**，不是会话日志里的散文。
#   ⇒ 只挑 APP-027 明文点名的字段 ⇒ 行不膨胀。
_APP027_JSONL_KEYS = (
    't_dequeue', 't_first_chunk', 't_last_chunk',
    'synth_rtf', 'prebuffer_s', 'prebuffer_short', 'rtf_ewma',
    'underflow_in_sentence', 'underflow_in_sentence_ms',
    'underflow_pre_sentence', 'underflow_pre_sentence_ms',
    'n_samples', 'n_parts', 'peak', 'rms', 'consumed',
    # 🔴🔴🔴 **本轮（APP-027 V2 修正）补的三个「出声硬证据」字段**
    #   ⇒ **实测缺口**：`read_delta` / `cb_delta` 只存在于**人可读遥测行**
    #     （`_fmt_telemetry`，L194-202），**没进逐句 jsonl**
    #   ⇒ 而「这句的音频**真的被声卡取走了多少样本**」的**唯一逐句可算证据**
    #     就是 `read_delta` ⇒ 缺它 ⇒ 「真出声」只能在事后翻散文日志
    #     ⇒ **验收脚本无法机器判定**「这句到底播没播」。
    #   ⇒ `consumed` 只是 **bool**（等 `ring.n_read` 追平的**结果**），
    #     **不含数量** ⇒ 「播了 24960 个样本」这种事实**无法核对**。
    #   ⇒ 两个字段一起补齐（`rms` 本来就在列表里）：
    #     `read_delta`  ：本句期间**被播放回调取走的样本数**（≥ n_samples ⇒ 整句交到声卡）
    #     `cb_delta`    ：本句期间的**音频回调次数**（>0 ⇒ 回调真的在跑）
    'read_delta', 'cb_delta',
)


# 🔴🔴🔴 **APP-123 §3 / TTS-076：峰值限幅（整句缩放）+ 削波计数**
#
# TTS-076 的做法：旧版用 `np.clip(-1, 1)` **硬削** ⇒ 削平段失真；
# 新版改成**整句缩放**（peak > 0.98 ⇒ gain = 0.98 / peak）
# ⇒ wav 里 |x| >= 0.999 的采样数从 33 降到 **0**。
#
# ⚠️ **本 App 的诚实边界**（写清楚，别让 reviewer 误读）：
#   OV 路径的**每块**硬削发生在 `babelvox/pipeline.py` L637（`np.clip(wav, -1.0, 1.0)`），
#   那在**块级**、在我们看到整句之前 ⇒ 块内已越界的采样**无法恢复**。
#   本函数做的是：**整句**层面保证成品不超过 0.98（不再叠加失真），
#   并如实报出 `n_clipped` / `n_near_fs` / `peak_before` / `limiter_gain`，
#   让 reviewer 能判断「信号是否过热」。
APP123_PEAK_LIMIT = 0.98


def app123_peak_limit(wav, peak_limit=None):
    """整句峰值限幅（TTS-076 口径）。返回 (wav_limited, info)。

    info 里有 peak_before / peak_after / limiter_gain / n_clipped /
    n_near_full_scale / limited 六个字段。
    """
    info = dict(peak_before=0.0, peak_after=0.0, limiter_gain=1.0,
                n_clipped=0, n_near_full_scale=0, limited=False)
    if wav is None:
        return wav, info
    try:
        import numpy as _np
        arr = _np.asarray(wav, dtype=_np.float32).reshape(-1)
    except Exception:
        return wav, info
    if arr.size == 0:
        return wav, info
    lim = APP123_PEAK_LIMIT if peak_limit is None else float(peak_limit)
    absarr = _np.abs(arr)
    peak_before = float(absarr.max())
    info['peak_before'] = round(peak_before, 6)
    info['n_clipped'] = int(_np.count_nonzero(absarr > 1.0))
    info['n_near_full_scale'] = int(_np.count_nonzero(absarr >= 0.999))
    if peak_before > lim and peak_before > 0:
        gain = lim / peak_before
        arr = (arr * gain).astype(_np.float32)
        info['limiter_gain'] = round(float(gain), 6)
        info['limited'] = True
    info['peak_after'] = round(float(_np.abs(arr).max()) if arr.size else 0.0, 6)
    return arr, info

# 🔴🔴🔴 APP-028②：**队列水位 / 语音滞后 / 队列峰值**（逐句 jsonl）。
#   APP-028 验收明文要求：「报告 5 分钟测试里队列的**峰值（秒和 MB）**」
#   ⇒ 必须**逐句落盘** ⇒ 否则验收只能翻会话日志（散文）。
#   - `queue_lag_s`   ：本句写入完成时，队列里还没播的音频时长（秒）
#   - `queue_peak_s`  ：到本句为止的**队列峰值**（秒）
#   - `queue_peak_mb` ：到本句为止的**队列峰值**（MB）
_APP028_JSONL_KEYS = (
    'queue_lag_s', 'queue_peak_s', 'queue_peak_mb',
)

# 🔴🔴🔴 APP-030⑤：**逐句语言 / 失控遥测**（`x.tts.jsonl`）。
#   APP-030⑤ 明文要求「会话日志每句记
#   `id / lang 实际下传值 / 字数 / 估计帧 / 实际帧 / 结束原因
#   （eos|cap|runaway|cancel）`，切换翻译目标时记一行」
#   ⇒ 必须**逐句落盘**（机器可算）⇒ 验收脚本可直接聚合。
_APP030_JSONL_KEYS = (
    'lang', 'lang_src', 'n_chars', 'est_frames', 'frames',
    'end_reason', 'max_new_tokens',
    # 🔴🔴🔴 APP-027 V3：**逐句的音色来源**（可观测性的第四项）
    #   ⇒ **为什么必须有**：APP-027 V3 要 reviewer 对「克隆 wav」做
    #     MiniMax 回转写 CER + CAMPPlus 余弦相似度对比。
    #   ⇒ 但 **jsonl 里原本没有「这句用的是克隆还是预设 A」** ⇒
    #     reviewer 拿到 wav **无法判断某句是不是克隆音色的产物**
    #     ⇒ 只能靠「目录名」猜 ⇒ **结论不可核**。
    #   ⇒ 本字段记录**本句合成时**的克隆状态：
    #     `clone_active` = 当时克隆是否已生效
    #     `clone_mode`    = xvector（BabelVox）/ ref_audio（CUDA 边车）
    #     `clone_audio_s` = 克隆源语音秒数
    #   ⚠️ **记录的是「合成那一刻」的状态**，不是会话结束时的状态
    #     ⇒ 前几句必然是 `clone_active=False`（还没攒够语音）⇒ 正确。
    'clone_active', 'clone_mode', 'clone_audio_s',
    # 🔴🔴🔴 §100（断链 H）：**按句绑定的音色来源**（APP-039 验收①的硬要求）
    #   ⇒ **为什么必须有**：APP-039 验收①明文要求
    #     「**每句实际用的音色和该句 spk 一致的比例**（报告混淆表）」
    #     ⇒ 要算这个比例，**必须逐句**同时知道：
    #       ① 这句**属于谁**（`voice_spk` = 主进程下传的 spk）
    #       ② 这句**实际用了谁的声音**（`voice_kind` = 'clone'/'preset'）
    #   ⇒ **旧实现两个都没有** ⇒ reviewer 拿到 jsonl **无法算混淆表**
    #     ⇒ 验收①**客观做不了**。
    #   ⚠️ `voice_kind` 取值：
    #     'clone'  = 用了该 spk 自己的克隆向量（按句绑定成功）
    #     'preset' = 用预设 A（该 spk 还没音色 / 没有 spk 标签）
    #   ⚠️ `voice_spk` = **主进程下传的 spk**（字符串；None ⇒ 落 `null`）
    #     ⇒ 与 `voice_kind` 合起来即可算出「该 spk 的句子里有多少句真的用了克隆音」。
    'voice_spk', 'voice_kind',
)

# 🔴🔴🔳 APP-069①：**逐句 wav 指标**（落盘 wav 里的位置 + 幅度）
#   `wav_t0` / `wav_t1` —— 这一句在 wav 里的起止秒（**顺序拼接后互不重叠**）
#   `wav_peak`         —— 这一句在 wav 里的绝对峰值
#   `wav_rms_db`       —— 这一句在 wav 里的 RMS（dBFS）
#   ⇒ reviewer 可按 `wav_t0`/`wav_t1` **逐句切开**复核（不再靠猜）
_APP069_JSONL_KEYS = (
    'wav_t0', 'wav_t1', 'wav_peak', 'wav_rms_db',
)

# 🔴🔴🔴 APP-036 C1：**worker 内部的排队等待**（jsonl 新增字段）。
#   reviewer APP-036 C1 的原话：
#     「worker jsonl 的 `t_submit` 是在 `_synth_babelvox` 开头取的
#       `perf_counter()`（L1415），也就是**开始合成的时刻**，
#       所以 `t_dequeue==t_submit`、`queue_lag_s` 恒为 0；
#       App 侧『首包分段 排队 X s』= t_sent−t_submit，只算了 App 自己那段。
#       ⇒ soak 报告的 `seg_queue_p50=0.0`、id≥4 的『排队 0.000 s』都是假的，
#         worker 里实际排队 7–55 s。
#     改法：worker 读到 stdin 命令时记 `t_recv`，jsonl 里加
#       `worker_fifo_wait_s = t_dequeue − t_recv`，报告给出 P50/P95/max。」
#
#   ⇒ **三个字段**：
#     `t_recv`            —— worker 主循环**从 stdin 读到这条命令**的时刻
#     `t_enqueue`        —— worker 主循环**把它放进合成 FIFO 队列**的时刻
#     `worker_fifo_wait_s` = `t_enqueue − t_recv`
#         （**主循环内的等待**：读命令 → 入队，中间只隔一次锁）
#     `worker_fifo_wait_total_s` = `t_dequeue − t_recv`
#         （**真正的排队**：从读到命令到被合成线程取走 ⇒ **这才是 reviewer 要的**）
#
#   ⚠️ **为什么不能只报 `t_dequeue − t_submit`**：
#     `t_submit` 在 `synth()` 入口取 ⇒ 与 `t_dequeue` 几乎相等 ⇒ 恒 0
#     ⇒ **测不出排队**。必须另记 `t_recv`（主循环侧）。
_APP036_JSONL_KEYS = (
    't_recv', 't_enqueue', 'worker_fifo_wait_s', 'worker_fifo_wait_total_s',
    # 🔴🔴🔴 APP-036 C3：**结尾滞后**（真实定义，见 `_record_jsonl`）
    'end_lag_s',
    # 🔴🔴🔴 APP-037 C：**句首标点剥离**的可观测字段
    'lead_punct_stripped', 'lead_punct_chars',
)

# 🔴🔴🔴 APP-042：**自适应加速**的逐句遥测字段（必须进 jsonl）。
#
# 🔴🔴🔴 **为什么必须有这个白名单**（2026-10-29 21:29 实测抓到）：
#   `_record_jsonl()` 只把 `_APP027/030/036` 三个白名单里的字段拷进 row
#   ⇒ 而 APP-042 的 `speed` / `play_lag_s` / `out_dur_s` / `in_dur_s` /
#     `speed_gain` / `target_wall` / `play_wall` **只写进了 `tel`**
#     （`tel` 是**会话日志**的来源）⇒ **逐句 jsonl 里一个都没有**。
#   ⇒ 后果：**验收脚本无法算滞后曲线与倍率占比**（`app143` 实测
#     `n_telemetry=0` ⇒ 7 项判据直接 FAIL）
#   ⇒ 根因 = **「遥测写进了会话日志」≠「遥测落进了逐句 jsonl」**
#     ⇒ 凡是「reviewer 要机器可算的逐句指标」，字段必须登记进白名单。
_APP042_JSONL_KEYS = (
    'speed', 'in_dur_s', 'out_dur_s', 'speed_gain',
    'target_wall', 'play_wall', 'play_lag_s',
    # 🔴🔴🔴 APP-042（§97 修复）：**定速时点的 lag**（≠ `play_lag_s`）
    'speed_lag_s',
)

# 🔴🔴🔴 APP-037 C（reviewer 裁定）：**句首标点**的规范化集合。
#   reviewer 原文：
#     「在 **tts_worker 合成前统一规范化**：去掉句首的标点和空白（全角/半角），
#       去掉后为空就不合成，记 `end_reason=empty`，**不计丢句**。」
#
#   ⚠️ **只剥句首**（不剥句尾、不改句中）⇒ 语义零影响
#   ⇒ 句首的「，」「、」「。」「…」等只是翻译输出的排版残留
#   ⇒ 剥掉后合成器不必「念一个逗号」（Qwen3-TTS 对前导标点敏感
#   ⇒ 可能影响第一块的稳定性）。
#   ⚠️ **全角/半角都要**：`，`(U+FF0C) / `,`(U+002C) / `、`(U+3001)
#     / `。`(U+3002) / `.`(U+002E) / `…`(U+2026) / `!`(U+0021) / `!`(U+FF01)
#     / `?`(U+003F) / `?`(U+FF1F) / `;`(U+003B) / `;`(U+FF1B) / `:`(U+003A)
#     / `:`(U+FF1A) / `-`(U+002D) / `~`(U+007E) / `～`(U+FF5E)
#     / `*`(U+002A) / `>`(U+003E) / `>`(U+FF1E) / `|`(U+007C) / `\u3008` 等。
_LEAD_PUNCT_CHARS = (
    '\uff0c,\u3001\u3002.\u2026\u2025'
    '!\uff01?\uff1f;\uff1b:\uff1a-\u2014\u2013~\uff5e'
    '*\u00bb\u3009\u300b\u300d\u300f\u3011\u3015'
    '\u3001\u3002\u3008\u300a\u300c\u300e'
)


def _strip_lead_punct(text: str):
    """🔴🔴🔴 APP-037 C：**剥掉句首的标点与空白**。

    返回 `(处理后的文本, 被剥掉的标点字符串)`。

    ⚠️ **语义**：
      - 只剥**句首**的标点与空白（**不改句中、不改句尾**）
        ⇒ 译文的语义零影响；
      - **不剥掉数字/字母/汉字**（那些是内容，不是标点）
        ⇒ 「2026年の売上」不会被剥成「年の売上」；
      - 剥到第一个**非标点非空白**字符为止。
    ⚠️ **空结果**（整句只有标点）⇒ 返回 `('', 被剥掉的标点)`
      ⇒ 调用方**不合成**、记 `end_reason=empty`、**不计丢句**
      （reviewer APP-037 C 明文）。
    """
    if not text:
        return '', ''
    s = text
    n = 0
    while n < len(s):
        ch = s[n]
        if ch.isspace():
            n += 1
            continue
        if ch in _LEAD_PUNCT_CHARS:
            n += 1
            continue
        break
    stripped = s[n:]
    return stripped, s[:n]


def _out_write(text: str):
    """往 stdout 写一行（**兼容二进制管道**）。

    🔴🔴 APP-021§54.10：主进程为了正确解码 stderr 的 GBK 字节，
    把管道改成了**二进制**模式（`Popen` 去掉 `text=True`）
    ⇒ worker 的 `sys.stdout` 变成二进制流
    ⇒ 旧写法 `sys.stdout.write(str)` 会抛
      `TypeError: a bytes-like object is required`。
    ⇒ 现在：**优先写 bytes**；拿不到 buffer 时才退回文本流。
    ⚠️ 两种情况都**必须 flush** —— 主进程靠行到达来实时拿状态。

    🔴🔴🔴 APP-027⑥：**本函数**必须**永不抛异常**。
    起因（用户 10:36:18 / 10:36:32 实测，APP-025）：
      GUI 是 **pythonw.exe**（GUI 子系统、**无控制台**）⇒
      `sys.stdout` 与 `sys.stderr` **都是 None**。
      旧实现在拿不到 `sys.stdout.buffer` 时**直接 `sys.stdout.write(...)`**
      ⇒ `AttributeError: 'NoneType' object has no attribute 'write'`
      ⇒ 连带把**播放设备打开失败**也吞掉（`Player.__init__` 里那句
        `log('播放流已启动…')` 就在 try 块内 ⇒ 一行日志把整条路径打断）
      ⇒ 用户看到的是「打开输出设备失败：AttributeError: …」
      ⇒ **与设备、精度、CUDA/NPU 全都无关**（实测复现：
        `play_test_tone_direct(None)` 在 pythonw 条件下
        返回 `(False, "打开输出设备失败：AttributeError: 'NoneType' object
        has no attribute 'write'")`，而同一段代码在控制台 python 下正常）。
    ⇒ 修法：**没有可用的 stdout 就把消息丢掉**（不是报错）
      ⇒ 日志写不出去**绝不能**影响功能。
    ⚠️ 判据用 `getattr(sys.stdout, 'write', None)` —— **不要**用
      `sys.stdout is None`（Git Bash 启动的 pythonw 会**继承 bash 管道句柄**
      ⇒ `sys.stdout` 不为 None 但 `buffer` 可能为 None ⇒ 两种情况都要覆盖）。
    """
    data = text + '\n'
    # 🔴🔴🔴 APP-028②：**多线程写 stdout 必须加锁**。
    #   起因：APP-028② 把「等播完」挪到**独立的播放看门狗线程**
    #   ⇒ 现在有「合成线程」+「看门狗线程」+「主循环线程」**同时**写 stdout
    #   ⇒ 无锁时两行的字节会**交错** ⇒ 主进程 JSON 解析失败
    #     （实测形态：`{"kind": "played"...}{"kind": "log"...` 拼成一行）
    #   ⇒ **独立**写锁（不能复用 `self.lock` 之类 ⇒ 那是实例级、
    #     且非可重入 ⇒ 会自死锁）。
    with _OUT_WLOCK:
        try:
            buf = getattr(sys.stdout, 'buffer', None)
        except Exception:
            buf = None
        if buf is not None:
            try:
                buf.write(data.encode('utf-8', 'replace'))
                buf.flush()
                return
            except Exception:
                pass
        # 🔴 文本流（或**根本没有** stdout ⇒ pythonw）
        w = getattr(sys.stdout, 'write', None)
        if w is None:
            return                       # 🔴 pythonw：**静默丢掉**，不抛异常
        try:
            w(data)
            fl = getattr(sys.stdout, 'flush', None)
            if fl is not None:
                fl()
        except Exception:
            pass                       # 🔴 任何 stdout 故障都**不能**影响功能


def emit(obj: dict):
    """往 stdout 发一行 JSON（立刻 flush，主进程要实时看到状态）。"""
    _out_write(json.dumps(obj, ensure_ascii=False))


def log(msg: str):
    _out_write(str(msg))

# ── APP-021②：每句一行播放遥测 ────────────────────────────────────────
def _fmt_telemetry(tel: dict) -> str:
    """把遥测 dict 格式化成**一行人可读**的文本（写进 worker 日志）。

    ⚠️ 字段名与数值必须**逐项**出现在这一行里 ⇒ reviewer 只看日志就能
    复核「峰值 / RMS(dBFS) / NaN / 回调数 / 已读增量 / 欠载次数」。
    """
    return ('out=%s sr=%s samples=%s parts=%s peak=%.4f rms_dbfs=%.1f '
            'nan_inf=%s cb_delta=%s read_delta=%s underflow_delta=%s '
            'ring=%s/%s consumed=%s%s'
            % (tel.get('out_desc', '?'), tel.get('sr', '?'),
               tel.get('n_samples', 0), tel.get('n_parts', 0),
               float(tel.get('peak', 0.0)), float(tel.get('rms_dbfs', -99.0)),
               tel.get('n_nan_inf', 0), tel.get('cb_delta', 0),
               tel.get('read_delta', 0), tel.get('underflow_delta', 0),
               tel.get('ring_level', 0), tel.get('ring_cap', 0),
               tel.get('consumed', '-'),
               (' [静音合成]' if tel.get('silent_synth') else '')))


class AudioQueue:
    """🔴🔴🔴 APP-028②：**无界内存音频队列**（生产者 / 消费者）。

    ## 为什么必须换成无界队列（用户 13:22 原话）

    > 「语音播放的时候，直接连续推理 TTS 音频流，不要等待播放完成，
    >   还没有播放的部分存内存缓存，这样提高系统利用率，
    >   **不要使用丢句这个方式**。」

    旧实现（`RingBuffer`）是**有界**环形缓冲（3 s）+ **写满阻塞（反压）**：
    - 合成线程写满 ⇒ 被 `write()` **阻塞** ⇒ 合成被迫降速到播放速度
      ⇒ **完全没有「连续推理」**，也拿不到「提高系统利用率」的好处；
    - 主进程侧再叠一层 `BACKLOG_MAX_S = 8` 的**丢句**逻辑
      ⇒ RTF 稍大于 1 就开始丢用户要听的句子（用户实测「越拖越久、最后全丢」）。

    ⇒ 本类实现 **APP-028② 的明文要求**：
      1. **合成线程拿到 final 译文就连续合成**，不等上一句播完；
      2. 音频块写进**内存里的无界队列**（按句保持顺序、句内按块）；
      3. **播放回调只从队列取数据**；队列空了 ⇒ 输出静音 + 计一次欠载
         （**不丢句**）；
      4. **不设丢句上限**。

    ## 保序（句间不交叉）

    队列是**块级 FIFO**：合成线程按句→块顺序 `put`，播放回调按同一顺序 `get`
    ⇒ 句内块顺序、句与句顺序都严格保持 ⇒ 不会交叉。

    ## 🔴 内存与「语音滞后」

    队列**无界** ⇒ 若 RTF > 1（合成比播放慢），队列会**持续增长**
    ⇒ 这正是 APP-028 要求 GUI 底栏显示「**语音滞后 X 秒**」的原因：
      **不丢句**的代价就是滞后会累积，必须让用户看得见。
    ⇒ 本类同时维护：
      - `n_written` / `n_read`（样本数，与旧环形缓冲同口径 ⇒ 遥测字段兼容）
      - `lag_s`（队列里尚未播放的样本时长 ⇒ **语音滞后秒数**）
      - `peak_lag_s` / `peak_bytes`（峰值，供验收报告）

    ## ⚠️ 与旧 `RingBuffer` 的兼容

    保留了旧类**同名方法**（`write` / `read` / `level` / `close`）与
    **同名计数器**（`n_written` / `n_read` / `n_blocks` / `_cap`）
    ⇒ 遥测字段（`read_delta` / `ring_level` / `ring_cap`）与
    `results/app/tts_audible_criterion.py` 的**出声判据**全部不受影响。

    🔴 `n_blocks` 语义**变了**：旧版 = 「因写满而阻塞的次数」；
       新版 = 「**队空**导致播放回调补静音的次数」（= 欠载次数）
       ⇒ 这正是 APP-028② 要的「队列空了就输出静音，同时计一次欠载」。
    """

    def __init__(self, capacity: int = SR * 30, timeout_s: float = 30.0):
        # 🔴 兼容旧字段：`_cap` 仍存在（遥测里报 `ring_cap`）
        #   ⚠️ 新实现**没有容量上限** ⇒ `_cap` 只是一个**名义值**，
        #      不再参与任何截断逻辑（不丢样本 ⇒ 绝不截断）。
        self._cap = capacity
        self.timeout_s = timeout_s
        self._cv = threading.Condition()
        self._closed = False
        # 🔴 队列元素 = `[numpy float32 块, 句子 jid, 该块在本句内的起始样本偏移]`
        #   ⇒ 播放回调可据此判断「这句播完了没有」（供 `played` 语义）。
        self._chunks: list = []
        self._cur_off = 0                # 队首块已取走的样本数（分片取用）
        self._queued_samples = 0         # 队列里尚未被取走的样本数
        self.n_written = 0               # 累计写入的样本数（与旧环形缓冲同口径）
        self.n_read = 0                  # 累计被播放回调取走的样本数
        self.n_blocks = 0                # 🔴 新语义：**队空次数**（= 欠载次数）
        self.n_underflow = 0             # 欠载次数（与 Player.n_underflow 对齐）
        self.n_silence_fill = 0          # 补了多少个静音样本
        self._sr = SR
        # 🔴 峰值（验收报告要「队列峰值（秒和 MB）」）
        self.peak_lag_s = 0.0
        self.peak_bytes = 0

    # -- 生产者 -------------------------------------------------------
    def write(self, data, should_stop=None, jid=None, offset=0):
        """把一块音频**追加**到队尾（**永不阻塞、永不丢弃**）。

        🔴 与旧 `write()` 的**根本区别**：
          旧：有界环形缓冲，写满 ⇒ **阻塞**（反压）⇒ 合成被迫降速；
          新：**无界** ⇒ 写进去就走 ⇒ 合成线程可以**连续推理**。

        `should_stop`：可选无参可调用对象；返回 True 时**中止本句**
        （返回 False），已入队的部分留在队列里自然播完（不制造爆音）。

        返回 True = 整块已入队；False = 被中止。
        """
        n = len(data)
        if n == 0:
            return True
        if should_stop is not None and should_stop():
            return False
        try:
            import numpy as _np
            arr = _np.asarray(data, dtype=_np.float32)
            if arr.ndim > 1:
                arr = arr.reshape(-1)
        except Exception:
            arr = data
        with self._cv:
            if self._closed:
                raise RuntimeError('音频队列已关闭')
            self._chunks.append((arr, jid, int(offset)))
            self._queued_samples += int(arr.size)
            self.n_written += int(arr.size)
            # 🔴 峰值（验收报告要「队列峰值（秒 / MB）」）
            lag = self._queued_samples / float(self._sr or SR or 1)
            if lag > self.peak_lag_s:
                self.peak_lag_s = lag
            nbytes = sum(int(a.nbytes) for a, _j, _o in self._chunks)
            if nbytes > self.peak_bytes:
                self.peak_bytes = nbytes
            self._cv.notify_all()
        return True

    # -- 消费者 -------------------------------------------------------
    def read(self, n):
        """取**至多 n** 个样本（不足就少给 ⇒ 调用方补静音）。

        🔴 与旧 `read()` 的区别：**不等待**。
          旧：环形缓冲空 ⇒ `read()` 立刻返回空（播放回调补静音）—— 一样；
          新：队列空 ⇒ 立刻返回空（**播放回调补静音 + 计欠载**）—— 一样。
        ⇒ **播放语义没变**，只是「空」的含义从「缓冲瞬时为空」
          变成「队列已排空（合成跟不上播放）」。
        """
        with self._cv:
            if not self._chunks:
                return []
            need = int(n)
            out_parts = []
            got = 0
            while self._chunks and got < need:
                arr, _jid, _off = self._chunks[0]
                remain = int(arr.size) - self._cur_off
                take = min(need - got, remain)
                if take <= 0:
                    # 上一块的尾巴已经取完 ⇒ 弹出这一块
                    self._chunks.pop(0)
                    self._cur_off = 0
                    continue
                out_parts.append(arr[self._cur_off:self._cur_off + take])
                self._cur_off += take
                got += take
                if self._cur_off >= int(arr.size):
                    self._chunks.pop(0)
                    self._cur_off = 0
            self._queued_samples = max(0, self._queued_samples - got)
            self.n_read += got
            if not out_parts:
                return []
            try:
                import numpy as _np
                if len(out_parts) == 1:
                    return out_parts[0].copy()
                return _np.concatenate(out_parts)
            except Exception:
                flat = []
                for p in out_parts:
                    try:
                        flat.extend(p.tolist())
                    except Exception:
                        flat.extend(list(p))
                return flat

    def level(self) -> int:
        """队列里**尚未播放**的样本数。"""
        with self._cv:
            return self._queued_samples

    def lag_s(self, sr: int = 0) -> float:
        """🔴🔴 APP-028②：**语音滞后秒数**（队列里还没播的音频时长）。

        ⇒ GUI 底栏显示「语音滞后 X 秒」用的就是它。
        """
        with self._cv:
            n = self._queued_samples
        s = float(sr or self._sr or SR)
        return (n / s) if s > 0 else 0.0

    def drop_jid(self, jid) -> int:
        """🔴🔴 APP-028②：**把某一句已入队的音频整句摘掉**。

        用途：**用户主动停止 / 切换会话**时，把这一句**还没播完**的音频
        从队列里去掉 ⇒ 避免「半句话突然被切断」（爆音 + 语义残缺）。

        🔴 **为什么以前会出现「半句被切断」**：
          旧实现里 `cancel` 只是给句子打一个标记 ⇒ `synth()` 在**块之间**
          检查到标记就 `break` ⇒ 但**已经写进缓冲的那部分音频还在**
          ⇒ 播放回调照样把它播出来 ⇒ 用户听到的是「一句话说到一半没了」。
          ⇒ 这就是 APP-028 明文要删的「**中止已写入句子**」的路径。

        返回被摘掉的样本数（0 = 这一句不在队列里）。
        """
        if jid is None:
            return 0
        with self._cv:
            keep = []
            removed = 0
            for arr, j, off in self._chunks:
                if j == jid:
                    removed += int(arr.size)
                else:
                    keep.append((arr, j, off))
            if not removed:
                return 0
            self._chunks = keep
            self._cur_off = 0
            self._queued_samples = max(0, self._queued_samples - removed)
            return removed

    def clear(self) -> int:
        """🔴🔴 APP-028②：**清空整个队列**（用户手动停止 / 切换会话时）。

        返回被清掉的样本数。
        """
        with self._cv:
            removed = int(self._queued_samples)
            self._chunks = []
            self._cur_off = 0
            self._queued_samples = 0
            return removed

    def close(self):
        with self._cv:
            self._closed = True
            self._cv.notify_all()


# ── 输出设备解析缓存（§52：同一 id 必须始终解析成同一设备）──────────────
# key = GUI 传来的原始字符串（WASAPI 端点 id / 设备名）
# value = (sd_device, note)
_OUT_DEV_CACHE = {}
_OUT_DEV_LOCK = threading.Lock()
_CO_DONE = threading.local()


def _co_init():
    """尽力在当前线程初始化 COM（`soundcard` 在子线程里取扬声器列表需要它）。

    ⚠️ 不能 `import comtypes`（包内没有）⇒ 直接调 ole32。
    ⚠️ 已初始化过就**不要重复调**（同线程第二次 CoInitializeEx 会返回
       RPC_E_CHANGED_MODE / S_FALSE，虽然无害但会刷日志）⇒ 用 thread-local 标记。
    ⚠️ 任何失败都**吞掉**：这里只是「尽力」，真正的兜底是 ① 缓存 ② 系统默认。
    """
    if getattr(_CO_DONE, 'ok', False):
        return
    try:
        import ctypes
        # 0x2 = COINIT_APARTMENTTHREADED；返回 S_OK/S_FALSE/E_INVALIDARG 都无所谓
        ctypes.windll.ole32.CoInitializeEx(None, 0x2)
        _CO_DONE.ok = True
    except Exception:
        pass


def _match_output_index(sd, name: str):
    """在 sounddevice 的输出设备里按名字找索引（精确 → 前后缀 → 子串，忽略大小写）。"""
    try:
        devs = [(i, d) for i, d in enumerate(sd.query_devices())
                if d['max_output_channels'] > 0]
    except Exception:
        return None
    low = (name or '').strip().lower()
    if not low:
        return None
    for i, d in devs:                                  # ① 精确同名
        if d['name'].strip().lower() == low:
            return i
    for i, d in devs:                                  # ② 前缀（sounddevice 常带后缀）
        n = d['name'].strip().lower()
        if n.startswith(low) or low.startswith(n):
            return i
    for i, d in devs:                                  # ③ 子串
        n = d['name'].strip().lower()
        if low in n or n in low:
            return i
    return None


# ── APP-023③：把「BabelVox 加载失败」翻译成人话 ──────────────────────────
def _babelvox_import_error() -> str:
    """探测 babelvox（Qwen3-TTS 运行时）是否可导入。返回错误串，'' 表示可用。

    🔴 为什么单独探测：异常链里 `e` 可能是**任何**环节
      （缺运行时 / 模型编译失败 / 设备不支持）⇒ 界面必须能区分。
    """
    try:
        import babelvox  # noqa: F401
        return ''
    except Exception as e:
        return '%s: %s' % (type(e).__name__, e)


def _babelvox_failure_reason(e, device='', precision='') -> str:
    """把 BabelVox 加载失败翻译成**一句用户能看懂、能处理**的话。

    🔴🔴 APP-023③ / APP-025：旧实现只在日志里写「BabelVox 引擎不可用 ⇒
       回落旧引擎」，而界面最终显示的是 `rc=3221226505`（进程级 abort）
       ⇒ **用户完全无从下手**（这正是用户 09:06 反馈的原话）。

    两种情形必须分开说：
      ① **缺运行时**（`import babelvox` 都不行）⇒ 明确报「缺少 Qwen3-TTS
         运行时（babelvox）」+ 指引（要用随包的 python）；
      ② **运行时在、但引擎起不来**（模型/设备/编译）⇒ 报「Qwen3-TTS 引擎
         加载失败」+ 原始异常，并说明**不会**回落旧引擎。
    """
    miss = _babelvox_import_error()
    if miss:
        return ('缺少 Qwen3-TTS 运行时（babelvox）：%s。'
                '请用随客户包分发的 python（<包根>\\python\\python.exe）启动，'
                '该运行时随包提供、无需联网安装。' % miss)
    where = ''
    if device or precision:
        where = '（设备 %s / 精度 %s）' % (device or '-', precision or '-')
    return ('Qwen3-TTS 引擎加载失败%s：%s。'
            '已不再回落旧的 Confucius4-TTS 引擎 —— 它的动态形状 IR 在 '
            'NPU/GPU 上必然编译失败并导致进程崩溃。' % (where, e))


# ── APP-023④ / APP-025：**不依赖 worker** 的测试音 ─────────────────────
def play_test_tone_direct(out_device=None, freq=440.0, dur_s=1.0, amp=0.3,
                          sr=None):
    """**直接在当前进程**用所选输出设备播一段 440 Hz（不经过 TTS worker）。

    🔴🔴🔴 为什么必须独立（用户 09:06 原话 + APP-023 第 4 条 / APP-025）：
      旧实现是「发一条 `test_tone` 指令给 worker」⇒ worker 没起来 / 起不来 /
      已经崩了 ⇒ 按钮直接报「语音输出还没启动」
      ⇒ 用户**没法先单独验证播放链路**（而排查顺序恰恰应该是：
        先确认声卡通，再怀疑合成）。
      ⇒ 现在：**测试音与 worker、与模型完全解耦** —— worker 有没有启动、
        是不是坏了都能用。

    🔴 判据复用：返回的 `tel` 与 `results/app/tts_audible_criterion.py` 的
      `evaluate_audible()` **同形**（`read_delta` / `n_samples` / `peak`）
      ⇒ 测试音也可以用同一套「真的出声」硬判据复核，不另立标准。

    返回 `(ok: bool, diag: str, tel: dict)`。
    """
    use_sr = int(sr or TTS_SR)
    try:
        p = Player(device=out_device, sr=use_sr)
    except Exception as e:
        return False, ('打开输出设备失败：%s: %s' % (type(e).__name__, e)), {}
    try:
        if getattr(p, '_stream', None) is None:
            return False, ('播放流未打开（所选输出设备不可用：%s）'
                           % (getattr(p, 'out_desc', None) or out_device)), {}
        before = p.telemetry()
        ok, diag = p.test_tone(freq=freq, dur_s=dur_s, amp=amp)
        after = p.telemetry()
        n_samples = int(use_sr * dur_s)
        tel = dict(after or {})
        tel['sr'] = use_sr
        tel['n_samples'] = n_samples
        tel['peak'] = amp
        tel['read_delta'] = max(0, int(after.get('n_read', 0))
                                - int(before.get('n_read', 0)))
        tel['cb_delta'] = max(0, int(after.get('n_cb', 0))
                              - int(before.get('n_cb', 0)))
        return bool(ok), diag, tel
    except Exception as e:
        return False, '测试音播放异常：%s: %s' % (type(e).__name__, e), {}
    finally:
        try:
            p.close()
        except Exception:
            pass


def resolve_out_device(device):
    """把「WASAPI 端点 id / 设备名 / 索引」统一解析成 sounddevice 认的输出设备。

    🔴🔴 **为什么必须做这一步**（用户反馈「GUI 里无论 CUDA 还是 NPU 都听不到声音」）：
      GUI 的「语音输出 → 输出设备」下拉值来自 `audio_source.list_output_devices()`，
      它是 **soundcard 的 WASAPI 端点 id**（形如 `{0.0.0.00000000}.{guid}`）。
      而 `sounddevice` 的 `device=` 只接受 **int 索引**或**设备名子串**
      （`sounddevice.py::_get_device_id` 把设备名+hostapi 拼起来做 `find()`）
      ⇒ GUID **永远匹配不到** ⇒ `ValueError: No output device matching '…'`
      ⇒ 播放流**打不开** ⇒ 一句都播不出来（**与精度/CUDA/NPU 全无关**）。
      ⚠️ 同一个 id 用在「系统声音」来源（`make_source('system', system_device=…)`）
        上是**正确**的（soundcard 要的就是它）⇒ 不能改上游，只能在这里转。

    🔴🔴🔴 **同一个 id 必须始终解析成同一个设备**（2026-10-26 §52 修）：
      `app071` 实测日志里同一个端点 id **第一次**解析成功（→ 播放索引 3），
      24 s 后 `_reopen_player()` **再解析就失败**（`无法识别 ⇒ 改用系统默认`）。
      原因：`_reopen_player()` 是在 **`_safe_load` 线程**里调的，而 `soundcard`
      取扬声器列表要 **COM**，那个线程没初始化过 COM ⇒ `all_speakers()`
      抛异常、被 `except` 吃掉 ⇒ 静默回落「系统默认」。
      ⇒ 用户在下拉里选的设备被**悄悄换掉**；若默认设备也不可用，
        就直接走到 `播放设备打开失败` ⇒ **worker 级 error** ⇒ 整场朗读中止。
      修法两层：
        ① **按 id 缓存**解析结果（第一次在主线程算的才是权威）；
        ② 调用前**尽力 CoInitializeEx**（非主线程也能拿到 COM）；
      两者都失败才回落默认，并且**日志里会写清楚**是缓存还是现算。
    """
    if device is None:
        return None, '系统默认设备'
    if isinstance(device, int):
        return device, '索引 %d' % device
    s = str(device).strip()
    if not s:
        return None, '系统默认设备'
    # ① 缓存命中 ⇒ 直接复用（保证「同一 id ⇒ 同一设备」，且不再依赖 COM）
    with _OUT_DEV_LOCK:
        hit = _OUT_DEV_CACHE.get(s)
    if hit is not None:
        d, note = hit
        return d, note + '（缓存）'
    import sounddevice as sd
    try:                       # ② 本身就是设备名（或名字子串）⇒ 原样交给 sounddevice
        sd.query_devices(s, 'output')
        res = (s, '设备名「%s」' % s)
        with _OUT_DEV_LOCK:
            _OUT_DEV_CACHE[s] = res
        return res
    except Exception:
        pass
    _co_init()                 # ③ 尽力初始化 COM（soundcard 在子线程里需要）
    name = None                # ④ WASAPI 端点 id ⇒ 反查端点名，再按名字找播放索引
    try:
        import soundcard as sc
        for spk in sc.all_speakers():
            if spk.id == s:
                name = spk.name
                break
    except Exception:
        pass
    if name:
        idx = _match_output_index(sd, name)
        if idx is not None:
            res = (idx, '端点 id → 「%s」→ 播放索引 %d' % (name, idx))
        else:
            res = (None, ('端点 id → 「%s」，但 sounddevice 里没有同名播放设备 '
                          '⇒ 改用系统默认' % name))
    else:
        res = (None, '无法识别「%s」⇒ 改用系统默认' % s)
    # ⑤ 成功的结果**缓存**；失败的结果**也缓存**（否则每次调用都可能给出
    #    不同设备 —— 「有时用你选的、有时用默认」比一直用默认更难查）
    with _OUT_DEV_LOCK:
        _OUT_DEV_CACHE[s] = res
    return res


def _describe_out(sd, dev):
    """人话描述「声音到底去了哪个设备」（写进日志，便于用户自查）。"""
    try:
        info = sd.query_devices(dev if dev is not None else sd.default.device[1],
                                'output')
        host = sd.query_hostapis(info['hostapi'])['name']
        return ('%s（hostapi=%s, ch=%d, 设备默认 sr=%d）'
                % (info['name'], host, info['max_output_channels'],
                   int(info['default_samplerate'])))
    except Exception as e:
        return '（无法解析设备名：%s）' % e


class Player:
    """sounddevice 输出流 + **无界内存音频队列**（APP-028②）。

    音频回调在独立线程里跑（sounddevice 自己开线程），从队列取数据。
    队列欠载时补静音（不补静音会爆音）**并计一次欠载**（**不丢句**）。

    🔴🔴 APP-028② 的架构变更：
      旧：合成线程 → **有界 3 s 环形缓冲**（写满阻塞）→ 播放回调
          ⇒ 合成被反压卡住，无法连续推理；
      新：合成线程 → **无界内存队列**（写入即走）→ 播放回调
          ⇒ 合成**连续推理**，未播放部分留在内存缓存里
          ⇒ 代价 = 语音滞后会累积 ⇒ 底栏显示「语音滞后 X 秒」。
    """

    def __init__(self, device=None, sr: int = SR):
        import sounddevice as sd
        self.sr = sr
        # 🔴🔴 APP-028②：**无界**内存队列（`AudioQueue`）。
        #   `capacity` 只作为**名义容量**（遥测字段 `ring_cap` 保留同名），
        #   **不再有任何截断 / 反压 / 丢样本逻辑**。
        self.ring = AudioQueue(capacity=sr * 3, timeout_s=30.0)
        self._sd = sd
        self._stream = None
        self._lock = threading.Lock()
        self.n_cb = 0                # 音频回调次数（诊断：0 = 回调根本没跑）
        # 🔴🔴 APP-021②：回调**欠载**次数（环形缓冲里取不满一帧 ⇒ 补了静音）。
        #   大量欠载 = 合成比播放快（或播放端在欠载）⇒ 听感上是「断断续续」。
        self.n_underflow = 0         # 欠载次数
        self.n_silence_fill = 0      # 补了多少个静音样本（欠载填充总量）
        # 🔴🔴🔴 APP-027②：**按句**统计「句内欠载」（首块播出之后的欠载）。
        #   起因（APP-027 问题②）：旧的 `underflow_delta` 从**拿到锁**就开始数
        #   ⇒ 把「首块前的空等」也算成卡顿 ⇒ 分不清「句前等一次」与
        #     「句内断断续续」⇒ 卡顿归因一直错。
        #   ⇒ 现在每次欠载都记一条 `(n_read 位置, 静音样本数, 时刻)`；
        #     句内欠载 = 发生在「本句首块已播完」之后的那些条数。
        #   ⚠️ 保留最近 2000 条（长会话不无界增长）。
        self._uf_events = deque(maxlen=2000)
        # 🔴🔴 **把 GUI 的端点 id 转成 sounddevice 认的设备**（见 resolve_out_device）：
        #   GUI 传的是 WASAPI GUID，直接塞给 `sd.OutputStream` 必然 ValueError
        #   ⇒ 旧实现「播放设备打开失败」⇒ **一句都不出声**（用户反馈的真因之一）。
        #
        # 🔴🔴🔴 APP-116 §1：把「开播放流」抽成 `_open_stream()`，
        #   好让**初始化**与**运行中切设备**走**同一条**逻辑（口径一致），
        #   并且**解析失败 / 打不开绝不静默**（日志 + `out_fallback` 字段）。
        self.out_requested = None    # 上游指定的原始值（None = 系统默认）
        self.out_fallback = ''       # 非空 = 曾「无法打开 X ⇒ 已改用系统默认」
        self.out_how = ''
        self.out_sd_device = None
        self.out_desc = ''
        self.out_is_default = True
        # APP-192: measurement-only playback capture, default OFF.
        # Set LIVECAP_PLAYBACK_CAPTURE_DIR to dump every block actually
        # handed to the audio callback, with wall-clock timestamps.
        # 🔴 本模块的 numpy **全是局部 import**（见文件头注释）⇒ 写盘处必须
        #   局部 `import numpy as _np`；否则 `np.asarray` 抛 NameError ⇒ 被
        #   `except Exception` 吞掉 ⇒ 抓取「只写 16 B 头就死」（APP-192 §1 实测）。
        self._capture_fh = None
        self._capture_path = None
        self._capture_err = ''
        self._capture_n_cb = 0
        cap_dir = os.environ.get('LIVECAP_PLAYBACK_CAPTURE_DIR')
        if cap_dir:
            try:
                os.makedirs(cap_dir, exist_ok=True)
                self._capture_path = os.path.join(
                    cap_dir, 'playback_%d_%d.bin' % (os.getpid(), int(time.time() * 1000)))
                self._capture_fh = open(self._capture_path, 'wb')
                # 头：magic 'LCAP' + 采样率(u32) + 回调块长(u32)
                self._capture_fh.write(b'LCAP' + int(self.sr).to_bytes(4, 'little')
                                       + int(CHUNK_SAMPLES).to_bytes(4, 'little'))
                self._capture_fh.flush()
            except Exception as e:
                self._capture_fh = None
                self._capture_err = repr(e)
                log(f'[tts_worker] 🔴 播放抓取开关已打开但无法初始化：{e!r}')
        self._open_stream(device)
        # 🔴 APP-192 §1：把**实际落到的输出端点**（设备名/索引/hostapi）落成
        #   旁证文件 ⇒ 采集可信性的第一问「录的是不是 App 真正出声的端点」
        #   有据可查，而不是只靠日志行。
        if self._capture_fh is not None and self._capture_path:
            try:
                side = os.path.splitext(self._capture_path)[0] + '.json'
                with open(side, 'w', encoding='utf-8', newline='\n') as f:
                    json.dump({
                        'capture_path': self._capture_path,
                        'out_desc': self.out_desc,
                        'out_sd_device': repr(self.out_sd_device),
                        'out_is_default': bool(self.out_is_default),
                        'out_how': self.out_how,
                        'out_fallback': self.out_fallback,
                        'sr': int(self.sr),
                        'blocksize': int(CHUNK_SAMPLES),
                        'pid': os.getpid(),
                    }, f, ensure_ascii=False, indent=1)
            except Exception as e:
                self._capture_err = repr(e)

    # 🔴🔴🔴 APP-116 §1：**打开播放流的唯一入口**。
    #   返回 `(ok: bool, err: str|None)`。
    def _open_stream(self, device):
        """在 `device` 上打开播放流；打不开 ⇒ 回退系统默认（**不静默**）。

        🔴🔴🔴 **APP-116 §1 的硬要求**：
          ① **解析失败不能静默回退** ⇒ 日志明确写「无法打开 X ⇒ 已改用系统默认」，
             并把原因记进 `self.out_fallback`（遥测会带上 ⇒ 状态栏能显示）；
          ② 日志里的「实际输出」**必须是真实落到的设备**（`out_desc`）；
          ③ **逐跳可查**：本函数打印「输出设备解析」+「播放流已启动」两行。
        """
        import sounddevice as sd
        self._sd = sd
        sd_dev, how = resolve_out_device(device)
        self.out_how = how
        self.out_sd_device = sd_dev
        requested = None
        try:
            requested = str(device).strip() or None
        except Exception:
            requested = None
        self.out_requested = requested
        self.out_fallback = ''
        # 🔴 逐跳日志 hop4/worker：上游给了什么 ⇒ 解析成了什么
        if requested:
            log(f'[tts_worker] 输出设备解析：{requested!r} ⇒ {how}')
        else:
            log('[tts_worker] 输出设备解析：（未指定 ⇒ 系统默认设备）')
        # ① 先用解析出的设备开流；② 失败 ⇒ **回退系统默认再试一次**
        #   （「一句都不出声」远比「播到默认设备」严重 ⇒ 宁可回退也不静音）
        err = None
        # 🔴🔴🔴 APP-116 §1：**解析失败 ⇒ 必须把回落原因记进结构化字段**。
        #   实测（worker 指令通路，11-20 11:45）：给一个**不存在的设备 id** 时，
        #   日志里有「无法识别「…」⇒ 改用系统默认」，但 `out_fallback` **是空的**
        #   ⇒ 遥测/状态栏**看不出发生了回落** ⇒ 等于「结构化层面静默」。
        #   ⇒ 现在：只要**用户指定了设备**却解析不出来，就**立刻**记回落原因。
        if sd_dev is None and requested:
            self.out_fallback = ('无法打开「%s」⇒ 已改用系统默认' % requested)
            log(f'[tts_worker] 🔴 {self.out_fallback}')
        for dev_try in ([sd_dev] if sd_dev is None else [sd_dev, None]):
            try:
                self._stream = sd.OutputStream(
                    samplerate=self.sr, channels=1, dtype='float32',
                    device=dev_try, blocksize=CHUNK_SAMPLES,
                    callback=self._cb)
                self._stream.start()
                if dev_try is None and sd_dev is not None:
                    self.out_desc = _describe_out(sd, None)
                    self.out_is_default = True
                    self.out_fallback = ('指定的输出设备打不开 ⇒ 已改用系统默认')
                    log('[tts_worker] ⚠️ 指定的输出设备打不开 ⇒ **已回退到系统默认**'
                        f'（实际输出: {self.out_desc}）')
                else:
                    self.out_desc = _describe_out(sd, dev_try)
                    self.out_is_default = (dev_try is None)
                log(f'[tts_worker] 播放流已启动：sr={self.sr} '
                    f'device={"默认设备" if self.out_is_default else dev_try} '
                    f'⇒ **实际输出: {self.out_desc}**'
                    + (f'  ⚠️ {self.out_fallback}' if self.out_fallback else '')
                    + f' blocksize={CHUNK_SAMPLES} '
                    f'latency={getattr(self._stream, "latency", None)}')
                err = None
                break
            except Exception as e:
                err = e
                log(f'[tts_worker] 播放设备打开失败（device={dev_try!r}，'
                    f'{how}）：{e}')
                self._stream = None
        if self._stream is None:
            if requested:
                self.out_fallback = ('无法打开「%s」⇒ 已改用系统默认' % requested)
                log(f'[tts_worker] 🔴 {self.out_fallback}')
            # 🔴 连默认设备都打不开 ⇒ `out_desc` 不能留空（遥测/状态栏要看得到）
            if not self.out_desc:
                try:
                    self.out_desc = _describe_out(sd, None)
                except Exception:
                    self.out_desc = '（未知设备）'
            log('[tts_worker] 🔴 默认设备也打不开 ⇒ 本次会话无法出声'
                '（请检查系统是否有可用输出端点）')
            emit({'kind': 'error', 'message': f'播放设备打开失败：{err}'})
            return False, (str(err) if err else 'unknown')
        return True, None

    # 🔴🔴🔴 APP-116 §1：**运行中切输出设备**（重开播放流，**不重启 worker**）。
    #   为什么**不新建 Player**：新 Player 会丢掉 `self.ring` 里已排队的音频
    #     ⇒ 切设备会**吞掉在途的句子**（违反「一句不丢」）。
    #   ⇒ 这里**只换 `_stream`**（同一个 Player、同一个队列）⇒ 不丢句。
    #   返回 `(ok: bool, info: dict)`。
    def switch_device(self, device):
        old_stream = self._stream
        if old_stream is not None:
            try:
                old_stream.stop()
                old_stream.close()
            except Exception:
                pass
        self._stream = None
        ok, err = self._open_stream(device)
        info = dict(requested=self.out_requested,
                    out_desc=self.out_desc,
                    is_default=self.out_is_default,
                    fallback=self.out_fallback,
                    how=self.out_how,
                    error=err)
        return ok, info

    def _cb(self, outdata, frames, time_info, status):
        self.n_cb += 1
        if status and self.n_cb <= 5:
            # ⚠️ 只报前 5 次，避免刷屏（欠载时每块都会带 status）
            log(f'[tts_worker] 播放状态：{status}')
        # 🔴🔴 APP-027②：欠载事件的**位置**用「读之前的 n_read」
        #   ⇒ 它就是「播放头当时停在哪」⇒ 可与「首块写入位置」比较。
        pos_before = self.ring.n_read
        data = self.ring.read(frames)
        n = len(data)
        if n < frames:
            # 🔴 APP-021②：欠载计数（诊断用；不影响播放语义）
            # 🔴🔴 APP-028②：队空 = 欠载 ⇒ 补静音 + 计一次欠载，**绝不丢句**。
            self.n_underflow += 1
            miss = frames - n
            self.n_silence_fill += miss
            # 同步到队列（`n_blocks` 新语义 = 队空次数）
            try:
                self.ring.n_underflow = self.n_underflow
                self.ring.n_silence_fill = self.n_silence_fill
                self.ring.n_blocks += 1
            except Exception:
                pass
            # 🔴🔴 APP-027②：登记**欠载事件**（位置 + 静音样本数 + 时刻）
            #   ⇒ 之后能区分「句内欠载」与「首块前空等」。
            self._uf_events.append((pos_before, miss, time.monotonic()))
            # 🔴 APP-027①：`read()` 现在返回 **numpy 数组** ⇒ 补静音也要用
            #   numpy（`list + list` 会退化成逐样本 Python 循环）。
            import numpy as _np
            data = _np.concatenate((data, _np.zeros(miss, dtype=_np.float32)))
        outdata[:, 0] = data
        # APP-192: measurement-only dump (no effect when env var is unset).
        # 🔴🔴 根因修复（APP-192 §1）：本模块 **numpy 全部局部 import** ⇒
        #   原来这里写的是裸 `np.asarray(...)` ⇒ 抛 `NameError: name 'np' is
        #   not defined` ⇒ 被下面的 `except Exception` 吞掉 ⇒ 抓取只写完
        #   16 B 头就静默死掉（实测：capture 文件恒为 16 B，0 个块）。
        #   ⇒ 现在**局部 import numpy**，并且**不再静默**：失败时记
        #   `_capture_err` 并**只报错一次**（避免刷屏），不拖慢播放路径。
        if self._capture_fh is not None:
            try:
                import struct as _struct
                import numpy as _np
                _arr = _np.asarray(data, dtype='<f4')
                # 自描述格式：ts(double) + n_samples(u32) + 样本(float32 LE)
                # ⇒ 读取端不必假设块长，也不会因块长变化而错位。
                self._capture_fh.write(_struct.pack('<dI', time.time(), int(_arr.size)))
                self._capture_fh.write(_arr.tobytes())
                self._capture_n_cb += 1
                if self._capture_n_cb % 100 == 0:
                    self._capture_fh.flush()
            except Exception as e:
                # 🔴 不静默：把原因记下来（供遥测/日志取证），并停掉抓取。
                self._capture_err = repr(e)
                self._capture_fh = None
                log(f'[tts_worker] 🔴 播放抓取写入失败（已停用抓取，不影响播放）：{e!r}')

    # ── APP-027②：按句切分欠载事件（首块前 / 句内）────────────────────
    def underflow_split(self, first_chunk_start: int, last_chunk_end: int):
        """把欠载事件切成「首块前空等」与「句内欠载」两段。

        参数
        ----
        first_chunk_start : 本句**第一块写进环形缓冲之前**的 `n_written` 位置
                            （播放头到这里之前都还没开始播本句 ⇒ 空等）
        last_chunk_end    : 本句**最后一块写完之后**的 `n_written` 位置

        返回 `(pre_n, pre_ms, in_n, in_ms)`：
        - `pre_n` / `pre_ms`：**首块播出之前**的欠载次数与静音总时长
        - `in_n`  / `in_ms` ：**首块播出之后**（句内）的欠载次数与静音总时长

        🔴🔴 **APP-027② 的核心**：「卡顿」只该由 `in_*` 衡量。
        「首块前空等」是**正常的一等待**（预缓冲）⇒ 不能算卡顿。
        """
        pre_n = pre_ms = in_n = in_ms = 0
        if first_chunk_start is None:
            first_chunk_start = 1 << 60          # 还没有首块 ⇒ 全算「首块前」
        for pos, miss, _ts in list(self._uf_events):
            if pos < first_chunk_start:
                pre_n += 1
                pre_ms += miss
            elif last_chunk_end is not None and pos <= last_chunk_end:
                in_n += 1
                in_ms += miss
        return pre_n, pre_ms, in_n, in_ms

    def write(self, wav, should_stop=None, jid=None, offset=0):
        """把一块音频写进**无界队列**（不阻塞、不丢弃）。

        🔴 APP-028②：`jid` / `offset` 会随块一起入队（供后续按句判定
        「这句播完没有」），旧调用方不传也不受影响。
        """
        if self._stream is None:
            raise RuntimeError('播放流未打开（无法播出声音）')
        return self.ring.write(wav, should_stop=should_stop, jid=jid,
                               offset=offset)

    # 🔴🔴 APP-021①：**等音频真的被播放回调取走**（而不是"写进缓冲"）。
    #
    #   旧语义：synth() 把最后一块写进环形缓冲就发 `played`
    #   ⇒ `played` 只代表"进了缓冲"，**不代表声卡播完**
    #   ⇒ 缓冲容量 3 s ⇒ 发 played 时最多还有 3 s 音频没出声
    #   ⇒ 用户据此判断"能出声"是**无效判据**（APP-021 证据 1）。
    #
    #   新语义：`wait_consumed(target)` 等 `ring.n_read` 追上
    #   **本句最后样本的写入位置**（`n_written` 的绝对值）⇒
    #   此时这一句的音频**已经全部交给声卡**。
    def wait_consumed(self, target: int, timeout_s: float = 30.0,
                      should_stop=None):
        """等 `ring.n_read >= target`。

        返回 `(ok, diag)`：
        - `ok=True`  ⇒ 音频已被播放回调**全部取走**；
        - `ok=False` ⇒ 超时/被中止 ⇒ `diag` 里带诊断（已读/目标/n_cb）。
        """
        t0 = time.monotonic()
        while True:
            try:
                n_read = self.ring.n_read
            except Exception:
                n_read = 0
            if n_read >= target:
                return True, ''
            if should_stop is not None and should_stop():
                return False, ('已被中止（已读 %d / 目标 %d）' % (n_read, target))
            if time.monotonic() - t0 > timeout_s:
                return False, ('等待播放消费超时 %.1f s（已读 %d / 目标 %d，'
                               '回调 %d 次）'
                               % (timeout_s, n_read, target, self.n_cb))
            time.sleep(0.02)

    def telemetry(self) -> dict:
        """播放器当前的诊断快照（供每句遥测 / 「测试声音」用）。"""
        try:
            ring = self.ring
            return dict(
                out_desc=self.out_desc,
                # 🔴🔴🔴 APP-116 §1：**用户选的设备**与**实际落到的设备**
                #   都进遥测 ⇒ 状态栏/验收脚本能核对「选什么就出什么」。
                out_requested=self.out_requested,
                out_fallback=self.out_fallback,
                out_is_default=self.out_is_default,
                sr=self.sr,
                n_cb=self.n_cb,
                n_underflow=self.n_underflow,
                n_silence_fill=self.n_silence_fill,
                n_written=ring.n_written,
                n_read=ring.n_read,
                n_blocks=ring.n_blocks,
                ring_level=ring.level(),
                ring_cap=ring._cap,
                # 🔴🔴 APP-028②：**语音滞后秒数**（队列里还没播的音频时长）
                lag_s=(ring.lag_s(self.sr) if hasattr(ring, 'lag_s') else 0.0),
                peak_lag_s=getattr(ring, 'peak_lag_s', 0.0),
                peak_bytes=getattr(ring, 'peak_bytes', 0),
                stream_open=(self._stream is not None),
            )
        except Exception as e:
            return {'error': '%s: %s' % (type(e).__name__, e)}

    # 🔴 APP-021④：**测试声音** —— 1 s 的 440 Hz 正弦波（幅度 0.3）。
    #   走**同一个** Player（同一个 sounddevice 输出流）⇒
    #   「能听到 440 Hz」就把「播放链路」与「TTS 合成」彻底拆开了：
    #   440 Hz 听不到 ⇒ 设备/音量/系统问题；听得到但 TTS 听不到 ⇒ 合成侧问题。
    def test_tone(self, freq: float = 440.0, dur_s: float = 1.0,
                  amp: float = 0.3):
        """播一段测试音。返回 (ok, diag)。"""
        if self._stream is None:
            return False, '播放流未打开（没有输出设备）'
        try:
            import math
        except Exception:
            pass
        n = int(self.sr * dur_s)
        if n <= 0:
            return False, '时长非法'
        wave = [amp * math.sin(2.0 * math.pi * freq * i / float(self.sr))
                for i in range(n)]
        try:
            ok = self.write(wave)
        except Exception as e:
            return False, '写入失败：%s: %s' % (type(e).__name__, e)
        if not ok:
            return False, '写入被中止'
        target = self.ring.n_written
        ok2, diag = self.wait_consumed(target, timeout_s=dur_s + 5.0)
        peak = amp
        return ok2, ('已播放 %.2f s %d Hz 正弦波（幅度 %.2f）；%s'
                     % (dur_s, freq, peak, diag if diag else '全部消费完毕'))

    def close(self):
        with self._lock:
            if self._stream is not None:
                try:
                    self._stream.stop()
                    self._stream.close()
                except Exception:
                    pass
                self._stream = None
            # APP-192: 关掉测量用的播放抓取文件（测量开关默认关 ⇒ 通常无操作）。
            if self._capture_fh is not None:
                try:
                    self._capture_fh.flush()
                    self._capture_fh.close()
                except Exception:
                    pass
                self._capture_fh = None


def compile_cache_present(cache_dir=None):
    """🔴 APP-170 §3：模块级编译缓存探测（只读、无副作用）。

    tts_worker.load() 与 live_caption_app 的 GUI/CLI 提示共用这一口径，
    ⇒ 「是否首次编译」只有一个判定来源，不会两处说法不一致。
    """
    try:
        d = cache_dir
        if not d:
            import tts_engine as _te
            d = _te._cache_dir()
        if not d or not os.path.isdir(d):
            return False
        for _fn in os.listdir(d):
            _low = _fn.lower()
            if _low.endswith('.blob') or _low.endswith('.cl_cache'):
                return True
        return False
    except Exception:
        return False

class TTSWorker:
    def __init__(self, device='GPU.0', voice='A', out_device=None, model_dir=None,
                 clone=False, bigvgan_ir=None, precision='f32',
                 out_wav=None, seed=1234, steps=25, cfg_rate=0.7):
        self.device = device
        self.voice = voice
        self.out_device = out_device
        self.model_dir = model_dir
        self.clone_mode = clone
        self.precision = precision   # OV 推理精度（f32 / f16）
        self.out_wav = out_wav       # 落盘模式：按真实时间轴混成一个 wav
        self.seed = seed
        self.steps = steps
        self.cfg_rate = cfg_rate
        self.model = None
        self.ov_rt = None            # OV 合成器（OVSynth 实例；非 torch 路径）
        self.ov_runtime = None       # OVRuntime 实例（供克隆音色/编码器链路用）
        self.bigvgan_ir = bigvgan_ir  # 指定 BigVGAN IR（多相分解版）
        self.conds = {}
        self.player = None
        self._clone_pcm = None       # 克隆说话人的 16 kHz PCM
        self._synth_lock = threading.Lock()
        self._stop = threading.Event()
        self._cancel_lock = threading.Lock()
        self._cancelled: set = set()  # 被主进程丢弃的句子 id
        # ── 🔴🔴🔴 APP-027④：**单一合成线程 + FIFO 队列** ──
        #   旧实现：主循环每收到一条 `synth` 就**新开一个线程**，
        #   线程们去抢 `threading.Lock` ⇒ **不保证先来先得**
        #   ⇒ 句子的**播出顺序**与提交顺序不一致（APP-027 问题③⑤）。
        #   ⇒ 现在：**一个**合成线程 + `queue.Queue`（FIFO）⇒ 顺序有保证。
        self._synth_q: 'queue.Queue' = queue.Queue()
        self._synth_thread = None
        # ── 🔴🔴🔴 APP-028②：**独立的「等播完」看门狗线程** ──
        #   起因（APP-028② 明文）：「语音播放的时候，**直接连续推理** TTS
        #   音频流，**不要等待播放完成**，还没有播放的部分存内存缓存」。
        #   ⇒ 旧实现里 `synth()` 结尾要 `wait_consumed()` 等本句音频
        #     **真的被声卡取走**才发 `played` ⇒ **合成线程被播放速度卡住**
        #     ⇒ 根本谈不上「连续推理」。
        #   ⇒ 现在：合成线程写完音频**立刻返回**（继续下一句），
        #     由**独立的看门狗线程**按 FIFO 顺序等「播完」并发 `played`。
        #   🔴 FIFO 保序：看门狗用一个 `queue.Queue` ⇒ `played` 的顺序
        #      == 合成的顺序（APP-027④ 的顺序保证**不能破**）。
        self._played_q: 'queue.Queue' = queue.Queue()
        self._played_thread = None
        # ── 🔴🔴🔴 APP-027②：**RTF 的 EWMA**（用于逐句自适应预缓冲）──
        #   `rtf` = 合成耗时 / 音频时长 ⇒ >1 表示「追不上播放」。
        #   预缓冲量 = `est_dur × (1 − 1/RTF_ewma)`（RTF ≤ 1 ⇒ 只留 0.3 s 底线）。
        self._rtf_ewma = None         # None = 还没有实测值
        self._rtf_win: deque = deque(maxlen=8)   # 最近 N 句的 RTF
        # ── 🔴🔴 APP-027④：**「音频秒/字」的 EWMA**（用于积压估算）──
        #   旧实现把「5 字/秒」写死 ⇒ 与实测偏差很大 ⇒ 积压估算偏高/偏低。
        #   ⇒ 现在用**本会话实测值**校准。
        self._sec_per_char = None     # None = 还没有实测值
        self._sec_per_char_win: deque = deque(maxlen=16)
        # ── 🔴🔴 APP-027④：**当前合成状态**（供主进程算积压）──
        self._synth_state_lock = threading.Lock()
        self._synth_jid = None        # 正在合成的句子 id
        self._synth_rem_s = 0.0       # 正在合成的句子的**剩余**预计时长
        self._synth_queue_ids: deque = deque()   # 排队中（尚未开始）的句子 id
        self._synth_queue_est = {}     # 排队句子的**预计时长**（秒）
        # 🔴🔴🔴 APP-165 §1：模型就绪标志（EOF 有界排空要用）
        self._model_ready = False
        self._eof_ready_timeout = 600.0
        self._eof_drain_cap = 300.0
        self._eof_lost = 0
        self._synth_text = {}          # 排队句子的原文（估时用）
        # ── BabelVox 路线（APP-004 第 2 条）──
        self.engine = None           # BabelVox 实例
        self.speaker_embed = None    # spkonly：预计算的 (1, 1024) 向量
        self.speaker_name = None     # 内置 speaker 名（用内置时有效）
        self.tts_cache_dir = None    # NPU 编译缓存目录
        self.sr = SR                # 当前引擎的采样率
        self._cur_jid = -1          # 当前正在合成的句子 id（供取消检查）
        # ── 🔴🔴 APP-027⑤：**克隆当前说话人**（本轮真正接入）──
        #   ⚠️ 隐私纪律（APP-022「共用约定」）：x-vector **只在内存里**，
        #   会话结束就丢弃、**不落盘、不进客户包**。
        self._clone_embed = None     # 当前克隆音色向量 (1, 1024)
        self._clone_updated_at = 0.0 # 克隆更新时刻（perf_counter）
        self._clone_audio_s = 0.0    # 克隆源音频时长（秒）
        self._clone_active = False   # 克隆是否**已生效**（失败时回落预设 A）
        # 🔴🔴🔴 APP-027 V3：**克隆音色向量/参考音频的「路线」**
        #   （`xvector` = BabelVox 的 spkonly 路线 / `ref_audio` = CUDA 边车）
        #   ⚠️ **必须单独记**：`_clone_active=True` 只说明「克隆已生效」，
        #   没说「走的是哪条路」⇒ 两条路的**音色来源证据完全不同**
        #   （x-vector 是 1024 维向量 / ref_audio 是参考 wav）
        #   ⇒ reviewer 做 CAMPPlus 对比时**需要知道这个**。
        self._clone_mode = None
        # 🔴🔴🔴 APP-027 V3：**本句合成时的音色快照**（逐句遥测用）
        #   ⚠️ 必须是「**合成那一刻**」的状态 ⇒ 不能用会话结束时的状态
        #   （会话结束时克隆可能已生效，但**前 20 句**用的是预设 A）。
        self._last_clone_active = False
        self._last_clone_mode = None
        self._last_clone_audio_s = 0.0
        # 🔴🔴🔴 APP-042：**worker 侧自适应加速的状态**
        #   `_last_speed` = 上一句的倍率（供 `speed_for_lag` 的步长限制/滞回）
        #   ⚠️ 单一合成线程 ⇒ **无需加锁**（只有这一个线程读写）。
        self._last_speed = 1.0
        # 🔴🔴 APP-027⑤：**克隆临时文件**（wav）
        #   ⚠️ 只在 `tempfile.gettempdir()` 下 ⇒ **不在客户包目录**
        #   ⚠️ **会话结束即删除**（`_cleanup_clone_files`）
        self._clone_tmp_paths: list = []
        self._clone_ref_path = None  # 当前给 CUDA 边车用的参考 wav
        # 🔴🔴 APP-027⑤：**预设 A 的缓存**（克隆失败时回落用）
        #   ⚠️ 回落**不能**重新算 embedding（要跑编码器 ⇒ 又慢又可能失败）
        #   ⇒ 在 `_setup_babelvox_voice()` 里把预设 A 的向量/路径**存一份**。
        self._preset_embed = None      # 预设 A 的 x-vector (1, 1024)
        self._preset_name = None       # 预设 A 的 speaker 名（None = 用向量）
        self._preset_ref_path = None   # 预设 A 的参考 wav 路径（CUDA 后端）
        # 🔴🔴🔴 APP-039/040：**按句绑定的说话人音色表**（只在内存里）
        #   ⇒ spk -> {'vec': (1,1024) ndarray, 'ref_path': str|None}
        #   ⚠️ **绝不落盘**（APP-039「说话人表只放内存，会话结束清空，不落盘」）。
        #   ⚠️ **与 `_clone_embed` 的区别**：`_clone_embed` 是「**当前**全局音色」
        #      （旧的滑动窗口路线的产物）⇒ 本表是「**按句**选音色」。
        self._spk_voices = {}          # spk -> dict(vec=..., ref_path=...)
        self._spk_voice_lock = threading.Lock()
        # 🔴🔴🔳 APP-067 ①(a)：**加载期间排队**的 spk 音色登记请求。
        #   ⇒ BRIEF 明文：「加载期间不丢」⇒ 等加载完成后**补登记**。
        #   ⚠️ 旧实现：`self.engine is None` 时**直接丢弃** ⇒ 主进程等不到回执
        #   ⇒ 该 spk **永远拿不到音色** ⇒ 克隆占比 0 %（实测 76/76 全 preset）。
        self._voice_ready = False       # 引擎+音色链路是否就绪
        self._pending_spk_voice = []    # [msg, ...]（排队中的 spk_voice 命令）
        self._pending_spk_lock = threading.Lock()
        # 🔴🔴🔳 APP-067 ①(b)：**seg → (spk, spk_conf)** 绑定表。
        #   ⇒ 「说话人标签晚到」时，主进程用 `spk_update` 补发
        #   ⇒ worker 在**出队（合成）那一刻**按 seg 解析音色
        #   ⇒ 「提交时标签还没到」的那一批也能用上克隆音色。
        self._spk_bind = {}            # seg -> (spk, spk_conf)
        # 🔴🔴🔴 APP-089 §2c-1：**self_ref**（这句自己的音频 ⇒ 该句专属 x-vector）
        #   ⇒ 句子所属说话人**还没有登记音色**时，用**这句自己的音频**克隆
        #     （≥ `SELF_REF_MIN_S` = 1.5 s）⇒ **从第一句就开始克隆**。
        #   ⇒ **取代** APP-086 的「无标签 ⇒ 预设 A」规则。
        #   ⚠️ **只在本句用**（不进 `_spk_voices` 共享表）⇒ 绝不串到别人身上。
        self._seg_voice = {}           # seg -> dict(vec=..., ref_path=None)
        # 🔴🔴🔳 APP-090 a：**等标签**的等待次数与累计秒数（**必须恒为 0**）
        #   ⇒ reviewer 要求「不引入任何阻塞等待」⇒ 用计数器**证明**。
        #   ⇒ 任何真正阻塞等标签的代码路径都会让它 > 0 ⇒ 判据可机检。
        # 🔴🔴🔴 **本轮（APP-090②a）修正**：旧实现**只初始化、永不自增**
        #   ⇒ `n_label_wait` 恒为 0 ⇒ **弱标记恒真**（判据形同虚设）。
        #   ⇒ 现在改成**真实测量**：`_wait_for_label()` 里真的等了就计。
        #   ⚠️ 默认**不等**（`tts_label_wait_sec` = 0.0）⇒ 生产恒为 0；
        #   但把该阈值调大就能真的等 ⇒ 计数器**可被证伪**（反证组）。
        self._n_label_wait = 0
        self._label_wait_s = 0.0
        # 🔴🔴🔳 **等标签的上限**（秒）：0.0 = **绝不等**（默认，APP-090②a）
        #   ⇒ 可配：环境变量 `LIVECAP_TTS_LABEL_WAIT_SEC` > `device_config`
        #     `tts_label_wait_sec` > 默认 0.0。
        #   ⚠️ **只在「标签还没到」时等**，且**最多**等这么多秒 ⇒ 有界。
        self._label_wait_sec = float(os.environ.get(
            'LIVECAP_TTS_LABEL_WAIT_SEC', '') or 0.0)
        try:
            import device_config as _dc_lw
            _lw_cfg = _dc_lw.get_numeric('tts_label_wait_sec', 0.0)
            if not os.environ.get('LIVECAP_TTS_LABEL_WAIT_SEC', ''):
                self._label_wait_sec = float(_lw_cfg or 0.0)
        except Exception:
            pass
        # 🔴🔴🔳 APP-092 §2：**TTS 级跳过过期句**（late drop）
        #   ⇒ 滞后超过阈值 ⇒ 这句**不配音**（内容仍在字幕/转写里）。
        #   ⇒ 阈值**可配**：键名 **`tts_late_drop_sec`**。
        # 🔴🔴🔳 **APP-111 §1（用户 11-15 决定「TTS 跳句阈值改成 0」）**：
        #   **默认 6.0 s → 0.0 s** ⇒ 语义是「**0 = 关闭跳句，一句都不丢**」
        #   （11-15 取代 APP-092 §2 的 6.0 s 阈值）。
        #   ⚠️ **阈值 ≤ 0 ⇒ 绝不跳句**（**不是**「晚 >0 s 就跳」）
        #   ⇒ 真正的判定见下面的 `self._late_drop_sec > 0.0` 守卫。
        #   ⚠️ 优先级：环境变量 `LIVECAP_TTS_LATE_DROP_SEC` > 命令行 > 默认值。
        self._late_drop_sec = float(os.environ.get(
            'LIVECAP_TTS_LATE_DROP_SEC', '') or 0.0)
        self._n_late_drop = 0         # 跳过的句数
        self._late_drop_lags = []     # 每次跳过的滞后秒数（验收用）
        self._last_late_drop = False  # 本句是否被跳过（逐句遥测用）
        # 🔴🔴🔳 APP-092 §2：**逐句**记录「本句的滞后秒数 / 阈值」
        #   ⇒ 供 jsonl 落盘（reviewer 要「句 id、滞后秒数、阈值」）
        self._last_late_drop_lag_s = None
        self._last_late_drop_threshold_s = None
        # 🔴🔴🔳 APP-090②c：**倍率下限与「speed ≤ 1/r」的冲突次数**
        #   ⇒ reviewer 明文「如果两者冲突，以 1.10 为准，并且记下冲突次数」。
        self._n_speed_floor_conflict = 0
        # 🔴🔴🔳 APP-086(2)：jid -> seg（**纯附加**）
        #   ⇒ 逐句遥测 JSONL 行里有 `seg` ⇒ reviewer 能把
        #     「逐句的音色」与「这句属于谁」对上
        #     ⇒ 可算「用对了说话人音色的句子占比」。
        self._job_seg = {}
        self._spk_bind_lock = threading.Lock()
        # 🔴🔴🔴 APP-039/040：**本句实际用的音色来源**（逐句遥测）
        #   'clone' = 用了该 spk 自己的克隆向量；'preset' = 用预设 A。
        #   ⇒ reviewer 可直接核对「这句用的是哪个 spk 的音色」。
        self._last_voice_spk = None
        self._last_voice_kind = None
        # 🔴🔴🔳 APP-086(2)：**本句是否沿用了上一句的克隆音色**
        #   ⇒ 逐句遥测里可机检判（不只能靠日志文字）。
        self._voice_inherited = False
        # 🔴🔴🔳 APP-089 §2c-1：**本句是否用了 self_ref**（这句自己的音频）
        #   ⇒ 与「沿用上一句」区分开 ⇒ 逐句遥测可机检。
        self._voice_self_ref = False
        # ── 落盘模式（--tts-out 回放测试）──
        self._timeline = []          # [(t_start_s, wav)]
        self._t0 = None
        self._jsonl_path = None      # 逐句记录文件（x.tts.jsonl）
        self._jsonl_rows = []
        # 🔴🔴 APP-024①：**worker 取到命令的时刻**（主循环写入、`synth()` 消费）
        #   ⇒ 用来把「首包」拆成「排队等待」与「合成首包」两段。
        self._dequeue_at = {}
        # 🔴🔴🔴 APP-036 C1：**「读到命令」与「入队」的时刻**
        #   ⇒ 用来算 worker 内部的排队等待（reviewer 要的 P50/P95/max）
        #   ⚠️ **为什么不能用 `t_submit`**：`t_submit` 在 `synth()` 入口取
        #     ⇒ 与 `t_dequeue` 几乎相等 ⇒ 排队恒为 0 ⇒ **测不出排队**。
        self._recv_at = {}
        self._enqueue_at = {}
        # 🔴 APP-021⑥：逐句 wav 落盘目录（None = 不落盘）
        self.dump_dir = None
        self._dump_seq = 0
        self._dump_paths = []
        # 🔴🔴 APP-022：当前句的说话人（**接口预留，本轮不集成**）
        #   ⚠️ 隐私纪律（APP-022「共用约定」）：x-vector **只在内存里**，
        #   会话结束就丢弃、**不落盘、不进客户包**。
        #   ⇒ 这里只存**标签**（S1/S2…）与置信度，**不是**向量本身。
        self._last_spk = None
        self._last_spk_conf = None
        # ── 🔴🔴🔴 APP-030⑤：逐句语言/失控可观测性 ────────────────────
        #   `self._last_lang`           本句**实际下传**的语言代号
        #   `self._last_lang_src`       'explicit'（主进程下传）/ 'guess'（兜底）
        #   `self._last_max_new_tokens` 本句传给引擎的**生成帧数上限**
        #   `self._last_end_reason`     结束原因：eos|cap|runaway|cancel|error
        self._last_lang = None
        self._last_lang_src = None
        self._last_max_new_tokens = None
        self._last_end_reason = None
        self._last_est_frames = None
        # 🔴🔴🔴 APP-037 C：**句首标点剥离**的可观测状态
        self._last_lead_punct = ''
        self._last_lead_punct_n = 0
        # 🔴 APP-030⑤：异常句落盘目录（`%LOCALAPPDATA%\Confucius4LiveCaption\tts_anomaly`）
        #   ⚠️ **只在本机**，**不进客户包**（隐私 + 包体积纪律）。
        self._anomaly_dir = None
        self._anomaly_count = 0
        # 🔴 APP-030⑤：异常句**最多保留 20 个**（FIFO 淘汰）
        self.ANOMALY_KEEP = 20

    # -- 🔴 APP-170 §3：编译缓存探测（**无副作用**：只读，不建目录）--------
    def compile_cache_present(self, cache_dir=None):
        """NPU 编译缓存里是否**已有**编译产物（*.blob / *.cl_cache）。

        🔴 只读探测：**不 makedirs、不写任何文件** ⇒ 可在 load() 之前安全调用。
        判定口径：目录不存在 / 为空 / 只有非编译产物 ⇒ False（真·首次运行）。
        探测失败 ⇒ 保守当作「未编译」（宁可多提示一次，不漏报真首次编译）。
        """
        try:
            d = cache_dir or self.tts_cache_dir
            if not d:
                import tts_engine as _te
                d = _te._cache_dir()
            if not d or not os.path.isdir(d):
                return False
            for _fn in os.listdir(d):
                _low = _fn.lower()
                if _low.endswith('.blob') or _low.endswith('.cl_cache'):
                    return True
            return False
        except Exception:
            return False
    # -- 模型加载 --------------------------------------------------------
    def load(self):
        t0 = time.perf_counter()

        # 🔴🔴 **只有 Qwen3-TTS（BabelVox）一条路**（APP-004 第 2 条：
        #   TTS 模型文件随客户包分发 ⇒ 客户机离线也能跑）。
        #
        # 🔴🔴🔴 APP-023③：**旧的 Confucius4-TTS 引擎回落已整段删除**。
        #   旧代码（`engine is None` 分支）会回落 `_try_load_ov()` / torch 参考实现，
        #   而旧引擎的**动态形状 IR 在 NPU 上必然编译失败**：
        #     ① `NPU_VCL ... Can't compute total shape size on dynamic shape`
        #     ② 第三个 IR 把 vpux 编译器打崩：`LLVM ERROR: Failed to infer
        #        result type(s)` ⇒ **进程级 abort**（`rc=3221226505` =
        #        0xC0000409，Python 的 try/except **接不住**）
        #   ⇒ 表现是「TTS worker 退出（rc=3221226505），已重启过一次仍失败」，
        #     而**真实原因（缺 babelvox 运行时）被完全掩盖**（用户 09:06 原话）。
        #   ⇒ 删除后：缺运行时就是缺运行时，界面会说人话（见
        #     `_babelvox_failure_reason`），不再是进程崩溃。
        #   ⚠️ 连带影响：`self.conds` / `self.ov_rt` / `self.tts_model` /
        #      `self.NS` 这些**旧引擎专属字段**不再被设置 ⇒ 合成路径
        #      （`_synth` 按 `self.engine is not None` 分派）只会走 BabelVox
        #      分支 ⇒ 旧分支代码成为死代码（暂留，不动它们以免引入新风险）。
        # 🔴 APP-167 §2：三个入口（CLI / GUI / Start_Bridge）的日志都来自本 worker，
        #    在这里打首启提示 + 每 30 s 已等待秒数，避免客户误以为卡死。
        # 🔴🔴🔴 APP-170 §3（reviewer 2026-12-04）：**暖启动不再谎报「首次运行需要编译模型」**。
        #   旧实现每次 load() 都无条件打这行 ⇒ 暖启动（实测 ready 14.9 s，根本没编译）
        #   也照打 ⇒ 属误报。改为先探测 NPU 编译缓存是否已有产物：
        #     · 缓存为空 ⇒ 真·首次运行 ⇒ 保留原提示；
        #     · 缓存已有 *.blob / *.cl_cache ⇒ 只说「正在加载模型」，不声称首次编译。
        _cache_ready = compile_cache_present(self.tts_cache_dir)
        _hint_stop = threading.Event()
        def _first_run_hint():
            while not _hint_stop.wait(30.0):
                if _cache_ready:
                    log('[tts_worker] 正在加载模型：已等待 %.0f s（APP-170 §3）'
                        % (time.perf_counter() - t0))
                else:
                    log('[tts_worker] 首次运行编译模型进行中：已等待 %.0f s（APP-167 §2）'
                        % (time.perf_counter() - t0))
        if _cache_ready:
            log('[tts_worker] 正在加载模型（编译缓存已存在，无需重新编译）'
                '（APP-170 §3）')
        else:
            log('[tts_worker] 首次运行需要编译模型，预计需要数分钟；已等待 0 s'
                '（APP-167 §2）')
        threading.Thread(target=_first_run_hint, daemon=True).start()
        try:
            engine = self._try_load_babelvox()   # 🔴 失败即抛（不再返回 None）
        finally:
            _hint_stop.set()

        # ── BabelVox 路线（spkonly）──
        self.engine = engine
        self.model = engine
        self._setup_babelvox_voice()
        # 🔴 BabelVox 输出 24000 Hz（旧的 22050 播放流会变调/加速）
        #    ⇒ 播放流必须按新采样率**重建**。
        self.sr = TTS_SR
        self._reopen_player(TTS_SR)

        log(f'[tts_worker] 模型加载完成 {time.perf_counter() - t0:.1f}s')
        self._model_ready = True      # APP-165 §1：EOF 有界排空要用
        emit({'kind': 'ready', 'device': self.device, 'voice': self.voice})

        # 🔴🔴🔳 APP-067 ①(a)：**补登记**「加载期间排队」的 spk 音色。
        #   ⇒ 顺序铁律：**先**置 `_voice_ready`（让新来的请求走正常路径）
        #   ⇒ **再**排空队列（否则排空期间新来的会被重复排队/漏登记）。
        self._voice_ready = True
        self._flush_pending_spk_voice()

    # 🔴🔴🔴 APP-116 §1：**运行中切输出设备**（重开播放流，**不重启 worker**）。
    #   ⇒ 用户在下拉里换设备 ⇒ **立即生效**（不用等模型重新加载）。
    #   ⇒ 返回 `(ok, info)`；`info` 里带**实际落到的设备**与**回落原因**。
    def _set_out_device(self, device):
        self.out_device = device
        log(f'[tts_worker] 收到切设备指令：{device!r}')
        if self.player is None:
            log('[tts_worker] 🔴 播放流尚未就绪 ⇒ 无法切换输出设备')
            emit({'kind': 'out_device', 'ok': False,
                  'requested': device, 'out_desc': '', 'is_default': True,
                  'fallback': '播放流尚未就绪', 'how': '', 'error': 'no_player'})
            return
        try:
            ok, info = self.player.switch_device(device)
        except Exception as e:
            log(f'[tts_worker] 🔴 切设备异常：{type(e).__name__}: {e}')
            emit({'kind': 'out_device', 'ok': False,
                  'requested': device, 'out_desc': '', 'is_default': True,
                  'fallback': '切设备异常：%s' % e, 'how': '',
                  'error': '%s: %s' % (type(e).__name__, e)})
            return
        if ok:
            log(f'[tts_worker] ✅ 播放流已切到：{info.get("out_desc")}'
                + (f'（⚠️ {info.get("fallback")}）' if info.get('fallback') else ''))
        else:
            log(f'[tts_worker] 🔴 切设备失败：{info.get("error")}')
        info['requested'] = device
        emit(dict({'kind': 'out_device', 'ok': bool(ok)}, **info))

    def _reopen_player(self, sr: int):
        """按新的采样率**重建**播放流。

        🔴 为什么要重建：`Player` 在构造时用 `samplerate=sr` 建了
        `sounddevice.OutputStream`，采样率是**流级属性**，之后改不了。
        BabelVox 输出 24000 Hz，而旧引擎是 22050 Hz
        ⇒ 播放流必须跟着引擎走，否则**变调/加速**。

        🔴🔴🔴 APP-116 §1：重建时**沿用当前的 `self.out_device`**
           ⇒ 用户中途换过设备 ⇒ 重建不会把设备**悄悄换回**默认。
        """
        if self.player is None:
            return
        try:
            self.player.close()
        except Exception:
            pass
        try:
            self.player = Player(device=self.out_device, sr=sr)
            log(f'[tts_worker] 播放流已按 {sr} Hz 重建')
        except Exception as e:
            log(f'[tts_worker] 播放流重建失败（{e}）⇒ 语音输出不可用')
            self.player = None

    def _try_load_babelvox(self):
        """加载 Qwen3-TTS 的 BabelVox 引擎。

        🔴🔴🔴 APP-023③：**不再返回 None、不再回落旧引擎**。
        旧行为（实测 2026-10-27 08:56 会话日志）：
          babelvox 缺失 ⇒ `return None` ⇒ `load()` 回落 `_try_load_ov()`
          ⇒ 编译 **Confucius4-TTS 旧引擎**的动态形状 IR ⇒ 在 NPU 上
          ① `Can't compute total shape size on dynamic shape`
          ② 第三个 IR 直接把 vpux 编译器打崩
             `LLVM ERROR: Failed to infer result type(s)`
             ⇒ **进程级 abort**（`rc=3221226505` = 0xC0000409，try/except **接不住**）
          ⇒ 用户看到的是「TTS worker 退出（rc=3221226505）」，
             **真实原因（缺运行时）被彻底掩盖**。
        ⇒ TTS 后端 10-22 起已换成 Qwen3-TTS ⇒ **旧引擎回落在 NPU/GPU 上
          没有任何成功的可能，只会把「缺运行时」变成「进程崩溃」**。
        ⇒ 现在：一律带真实原因抛出（不分设备），由上层翻译成人话。

        ⚠️ 这条路径**不 import torch**（babelvox 只用 transformers 的 tokenizer）。
        """
        try:
            import tts_engine
            # 🔴🆕 **`device='CUDA'` 走独立后端**（STATUS §40）：
            #   不是 OV 的 CUDA plugin（官方发行版根本不带），而是
            #   **PyTorch + faster-qwen3-tts**，跑在独立 venv（+5.7 GB，不进客户包）
            #   ⇒ 由 `tts_cuda` 以**子进程边车**调用，模型只加载一次。
            #   ⚠️ 客户机没这个 venv 时 `available()` 为 False ⇒ GUI 不列该项。
            if str(self.device).upper().startswith('CUDA'):
                # 🔴🔴🔴 APP-062 ③（D3）：**客户包里没有 `tts_cuda` 模块**
                #   ⇒ 这段**根本不会走到**（GUI 不列 CUDA ＋ CLI 拒绝）
                #   ⇒ 但仍加**异常保护** ⇒ 万一走到也只是**优雅报错**，
                #     不是裸 ImportError（客户机上看不到栈）。
                try:
                    import tts_cuda
                except Exception as e:
                    raise RuntimeError(
                        'CUDA 后端不可用（本包不提供 CUDA 后端模块：%s）'
                        % (type(e).__name__,))
                if not tts_cuda.available():
                    raise RuntimeError('CUDA 后端不可用：找不到 %s'
                                       % tts_cuda.python_exe())
                log('[tts_worker] 使用 PyTorch+CUDA 后端（faster-qwen3-tts 边车）')
                eng = tts_cuda.CudaTTSEngine(on_log=log)
                eng.start()
                return eng
            # 🔴🔴 **必须传 precision**（2026-10-25 修）：
            #   之前**没传** ⇒ GUI 的「精度 f32/f16」下拉**完全无效**
            #   （BabelVox 内部自建 ov.Core，不传任何 property）。
            #   ⇒ 用户在 GUI 里选 f16 也毫无作用（摆设）。
            eng = tts_engine.make_engine(device=self.device,
                                         cache_dir=self.tts_cache_dir,
                                         on_log=log,
                                         precision=self.precision)
            return eng
        except Exception as e:
            import traceback
            tb = traceback.format_exc()[-1000:]
            # 🔴🔴 §52：**CUDA 后端失败不能静默回落**。
            #   旧行为：CUDA 边车起不来 ⇒ 这里只打一行「BabelVox 引擎不可用」
            #   ⇒ 回落 `_try_load_ov`（CUDA 设备必然也失败）⇒ 回落 torch 参考
            #   实现 `import tts_model`（包内没有）⇒ 最终报出去的是
            #   「**模型加载失败：No module named 'tts_model'**」
            #   ⇒ **与真实原因（边车）毫无关系**，用户和我都被误导过。
            #   ⇒ 现在：CUDA 直接带着真实原因抛上去（反正回落也必然失败）。
            if str(self.device).upper().startswith('CUDA'):
                log(f'[tts_worker] 🔴 CUDA 后端启动失败（不回落旧引擎）：{e}')
                log(tb)
                raise RuntimeError(f'CUDA 后端启动失败：{e}') from e
            # 🔴🔴 APP-023③：**缺运行时** 与 **运行时有但加载失败** 要说不同的话
            #   ⇒ 否则用户看到的都是同一句「BabelVox 引擎不可用」，无从下手。
            log(f'[tts_worker] 🔴 Qwen3-TTS 引擎不可用（{e}）'
                f'（不回落旧引擎 —— 见 _try_load_babelvox 的 docstring）')
            log(tb)
            raise RuntimeError(_babelvox_failure_reason(
                e, getattr(self, 'device', ''),
                getattr(self, 'precision', ''))) from e

    def _setup_babelvox_voice(self):
        """准备音色（spkonly 路线）。

        🔴🔴 **只传 `speaker_embed`，禁止传 `ref_text` / `ref_audio`**
        （交接单 §5.1 / TTS-005：babelvox 的 ref_text 路径不是官方 ICL，
        codec 轨道没有 ref_code ⇒ 分布外 prompt ⇒ EOS 不稳）。

        优先级：
        1. 用户指定的内置 speaker（`--voice cindy`）⇒ 零体积；
        2. 预设音色 A 的参考 wav ⇒ 预计算 speaker embedding（只算一次）。
        """
        import tts_engine

        key = (self.voice or 'A').strip()
        # 🔴🔴 **2026-10-26 §48（APP-018 第 2 条）**：客户包里**没有**内置音色
        #   （`babelvox/data/speakers/` 已作为第三方素材排除）⇒ 必须先探测。
        #   旧实现只看「名字在 BUILTIN_SPEAKERS 里」就直接用 ⇒ 客户机上
        #   会在 babelvox 内部才炸（`speaker library not set` / 文件不存在）
        #   ⇒ 表现为「语音输出没有声音」，很难定位。
        avail = tts_engine.builtin_speakers_available()
        if key.lower() in tts_engine.BUILTIN_SPEAKERS:
            if key.lower() in avail:
                self.speaker_embed = None
                self.speaker_name = key.lower()
                # 🔴🔴 APP-027⑤：**缓存预设音色**（克隆失败时回落用）
                self._preset_embed = None
                self._preset_name = self.speaker_name
                log(f'[tts_worker] 使用内置 speaker：{self.speaker_name}')
                return
            log(f'[tts_worker] ⚠️ 内置 speaker「{key}」在当前环境不可用'
                f'（客户包不分发第三方音色文件，可用：{avail or "无"}）'
                f' ⇒ 改用参考 wav（音色 A）')
            # ↓ 继续走参考 wav 路线（音色 A）

        # 🔴🔴🔴 APP-116 §2：**按「用哪个预设」取参考 wav**。
        #   `key` ∈ {'A','B'} 时取对应预设；其它（clone / follow_speaker 等）
        #   一律回落到 **A**（女声）⇒ 与旧行为逐字一致。
        preset_key = key if key in ('A', 'B') else 'A'
        wav = tts_engine.preset_voice_path(preset_key)
        if not wav and preset_key != 'A':
            log(f'[tts_worker] ⚠️ 预设 {preset_key} 的参考音频不存在 ⇒ 回落预设 A')
            preset_key = 'A'
            wav = tts_engine.preset_voice_path('A')
        if getattr(self.engine, 'USES_REF_AUDIO', False):
            # 🔴 CUDA 后端自己用参考音频做 x-vector（`ref_audio=` + `xvec_only=True`）
            #   ⇒ 不要在这里算 embedding（边车在另一个进程，没有 babelvox 编码器）
            self.speaker_embed = None
            self.speaker_name = preset_key
            # 🔴🔴 APP-027⑤：**缓存预设的参考 wav**（克隆失败时回落用）
            self._preset_ref_path = wav
            # 🔴🔴🔴 APP-061①：**必须同时缓存 `_preset_name`**。
            #   旧实现只设 `_preset_ref_path` ⇒ `_preset_name` 恒为 `__init__` 的 None
            #   ⇒ 回落路径把 `speaker_name` 清成 None
            #   ⇒ `synth()` 的音色检查 `speaker_embed is None and not speaker_name`
            #     **成立** ⇒ 每句报「没有可用的音色」⇒ **CUDA 全程无声**
            #     （用户实测 21:23:19 起「就绪：CUDA」后每句都失败，
            #      `tts_cuda_trace.log` 里一条 `REQ` 都没有）。
            self._preset_name = preset_key
            log(f'[tts_worker] CUDA 后端自行使用参考音频做音色：{wav}')
            return
        self.speaker_embed = tts_engine.speaker_embedding(self.engine, wav, on_log=log)
        self.speaker_name = preset_key
        # 🔴🔴 APP-027⑤：**缓存预设的向量**（克隆失败时回落用）
        self._preset_embed = self.speaker_embed
        self._preset_name = self.speaker_name
        if self.speaker_embed is None:
            # 🔴 内置音色也不可用（客户机）⇒ 只能报「没有音色」
            #   ⇒ 旧实现在这里硬回落 'cindy' ⇒ 客户机上必然失败
            #   ⇒ 改成：有可用内置音色才回落，否则让 `synth()` 走
            #      「没有可用的音色」句子级错误路径（带 id ⇒ 不影响后续句子）。
            fallback = next((s for s in avail), None)
            if fallback:
                log(f'[tts_worker] ⚠️ 没有可用音色 ⇒ 退回内置 speaker {fallback}')
                self.speaker_name = fallback
            else:
                log('[tts_worker] 🔴 没有可用音色（参考 wav 算不出 embedding，'
                    '且无内置音色文件）⇒ 语音输出将逐句报错')

    def _try_load_ov(self):
        """尝试加载 OpenVINO 版运行时包（tts_ov）。失败则回落到 torch。

        ⚠️ **OV 路径下绝不 import torch**（C-101 铁律）。

        ⚠️ **本函数返回的是 `OVSynth` 实例**（不是 `OVRuntime`）：
        `OVSynth` 才有整句合成入口 `synth()`。
        （旧实现返回 `OVRuntime` 且调用不存在的 `synth_ov.synth_whole(...)`
          ⇒ OV 路径一跑就崩，会静默回落到 torch，违反「运行时不能依赖 torch」的铁律。）

        ⚠️ **IR 路径必须显式给对**（2026-10-22 修）：
        - `OVRuntime` 默认找 `ir/` 下的 `bigvgan_dynamic.xml`，那份**在 GPU 上算错**
          （SNR ≈ -8 dB，见 runtime.py 注释）⇒ 改用 `ir_dyn/bigvgan_poly.xml`（多相版）；
        - `s2a_estimator` 在 `ir_dyn/` 里叫 `s2a_estimator_f32.xml` / `_f16.xml`；
        - `ir_dir` 指向 `ir_dyn`，`OVRuntime.load()` 再按候选列表兜底。
        """
        try:
            tts_dir = os.environ.get('LIVECAP_TTS_DIR', '').strip()
            # 🔴 §120：回退候选不再写死开发机家目录 ⇒ 按**当前用户家目录**推导
            #   （开发机上与原硬编码值**逐字节相同**）
            candidates = [p for p in [tts_dir, os.path.join(
                os.path.expanduser('~'), 'confucius4-tts')] if p]
            for d in candidates:
                if os.path.isdir(os.path.join(d, 'tts_ov')):
                    if d not in sys.path:
                        sys.path.insert(0, d)
                    from tts_ov.runtime import OVRuntime, IR_DYN_DIR
                    from tts_ov.synth_ov import OVSynth

                    ptag = 'f16' if self.precision in ('f16', 'fp16') else 'f32'
                    # ── BigVGAN IR（多相版优先）──
                    bg = self.bigvgan_ir
                    if not bg:
                        for cand in ('bigvgan_poly.xml', 'bigvgan_poly_dyn.xml'):
                            p = os.path.join(IR_DYN_DIR, cand)
                            if os.path.exists(p):
                                bg = p
                                break
                    # ── S2A estimator IR（按精度）──
                    s2a = os.path.join(IR_DYN_DIR, f's2a_estimator_{ptag}.xml')
                    if not os.path.exists(s2a):
                        s2a = None

                    rt = OVRuntime(device=self.device, precision=self.precision,
                                   ir_dir=IR_DYN_DIR, verbose=True,
                                   bigvgan_ir=bg, s2a_estimator_ir=s2a)
                    rt.load()
                    synth = OVSynth(rt, device=self.device,
                                    precision=self.precision,
                                    use_torch_rng=True,
                                    bigvgan_ir=bg, s2a_estimator_ir=s2a)
                    # 保留 OVRuntime 引用（克隆音色 / 编码器链路要用）
                    self.ov_runtime = rt
                    log(f'[tts_worker] BigVGAN IR = {os.path.basename(bg) if bg else "（自动）"}'
                        f' / S2A = {os.path.basename(s2a) if s2a else "（自动）"}')
                    return synth
        except Exception as e:
            log(f'[tts_worker] OpenVINO 运行时不可用（{e}），用 torch 回落')
            import traceback
            log(traceback.format_exc()[-1200:])
        return None

    def _load_conds(self):
        """加载音色条件。

        **优先从 npz 加载**（C-101 P4 第 3 条：预设音色的 conditioning 预先算好，
        存为 `live_caption\\voices\\*.npz`，运行时直接加载）。
        这样 App 运行时**完全不需要 torch**（C-101 铁律），也省掉 w2v-BERT +
        CAMPPlus 的前向（w2v-BERT 是 17 层 transformer，CPU 上要几秒）。

        npz 的键（与 `tts_model.py::extract_cond` 对齐）：
            semantic_features  (1, T_feat, 1024)  float32
            style_embedding    (1, 192)          float32
            reference_mel      (1, T_mel, 80)    float32

        没有 npz 时才回落到「用 torch 从 wav 现场算」。
        """
        import numpy as np

        out = {}
        # 🔴 §120：同上 ⇒ 按当前用户家目录推导（开发机上逐字节相同）
        base = os.environ.get('LIVECAP_TTS_DIR', '').strip() or \
            os.path.join(os.path.expanduser('~'), 'confucius4-tts')
        vdir = os.path.join(_HERE, 'voices')

        # ① npz 优先（无需 torch）
        for key, fn in (('A', 'preset_A.npz'), ('B', 'preset_B.npz'),
                        ('clone', 'clone_C.npz')):
            p = os.path.join(vdir, fn)
            if not os.path.exists(p):
                continue
            try:
                z = np.load(p)
                out[key] = {
                    'semantic_features': z['semantic_features'].astype(np.float32),
                    'style_embedding': z['style_embedding'].astype(np.float32),
                    'reference_mel': z['reference_mel'].astype(np.float32),
                }
                log(f'[tts_worker] 音色 {key} 条件就绪（npz，'
                    f'semantic{out[key]["semantic_features"].shape}）')
            except Exception as e:
                log(f'[tts_worker] 音色 {key} npz 加载失败：{e}')

        if out:
            return out

        # ② 回落：现场从 wav 算（需要 torch）
        log('[tts_worker] 没有找到 voices/*.npz，回落到现场计算（需要 torch）')
        vdir_wav = os.path.join(base, 'golden', 'voices')
        presets = {
            'A': os.path.join(vdir_wav, 'preset_A.wav'),
            'B': os.path.join(vdir_wav, 'preset_B_new.wav'),
        }
        for k, p in presets.items():
            if not os.path.exists(p):
                log(f'[tts_worker] 缺少音色文件：{p}')
                continue
            try:
                out[k] = self.tts_model.extract_cond(self.model, p)
                log(f'[tts_worker] 音色 {k} 条件就绪')
            except Exception as e:
                log(f'[tts_worker] 音色 {k} 条件提取失败：{e}')
        # 克隆 C：会议录音里截的干净人声
        clone_wav = os.path.join(vdir_wav, 'clone_C.wav')
        if os.path.exists(clone_wav):
            try:
                out['clone'] = self.tts_model.extract_cond(self.model, clone_wav)
                log('[tts_worker] 克隆音色 C 条件就绪')
            except Exception as e:
                log(f'[tts_worker] 克隆音色 C 条件提取失败：{e}')
        return out

    # -- 合成 ------------------------------------------------------------
    def _wait_for_label(self, seg, spk):
        """🔴🔴🔳 APP-090②a：**唯一**允许「等说话人标签」的地方。

        ## 为什么要有这个方法（reviewer 的要求）
        > 另外加一个计数器 `n_label_wait`（等待次数和累计秒数），
        > 写进 TTS 的 jsonl 和 stats。

        🔴🔴🔴 **旧实现只初始化计数器、永不自增** ⇒ `n_label_wait` 恒为 0
        ⇒ **弱标记恒真**（判据形同虚设）⇒ 本轮修正。

        ## 口径
        * **默认 `self._label_wait_sec == 0.0` ⇒ 绝不等** ⇒
          `_n_label_wait` 恒为 0（APP-090②a「必须是 0」）。
        * 阈值 > 0 时 ⇒ **真的会等**（有界：最多 `_label_wait_sec` 秒）
          ⇒ 计数器**可被证伪**（反证组：把阈值调大 ⇒ 计数 > 0）。
        * 等待期间**轮询** `_spk_bind`（标签一到就立刻返回）⇒ 不白等。

        ## 线程纪律
        * 只在**合成线程**（`_synth_loop`）里调用 ⇒ 不卡 ASR、不卡接收线程。
        * 等待期间**不持** `_spk_bind_lock`（只做瞬时读取）⇒ 不死锁。
        """
        if spk or seg is None:
            return spk, 0
        try:
            limit = float(self._label_wait_sec or 0.0)
        except Exception:
            limit = 0.0
        if limit <= 0.0:
            # 🔴 **默认路径：绝不等**（不计数 ⇒ 计数只反映「真的等了」）
            return None, 0
        # 🔴 阈值 > 0 ⇒ 真的会等（反证路径）
        t0 = time.perf_counter()
        waited = 0.0
        got = None
        while True:
            with self._spk_bind_lock:
                _b = self._spk_bind.get(seg)
            if _b:
                got = _b[0]
                break
            waited = time.perf_counter() - t0
            if waited >= limit:
                break
            time.sleep(min(0.05, limit - waited))
        waited = time.perf_counter() - t0
        # 🔴🔴 **计数**（等待发生 ⇒ 次数 +1，累计秒数 += waited）
        self._n_label_wait += 1
        self._label_wait_s += waited
        log('[tts_worker] ⏳ 等标签 %.2f s（段 %s，阈值 %.2f s）'
            % (waited, seg, limit))
        return got, waited

    def synth(self, jid: int, text: str, spk=None, spk_conf=None, lang=None,
              t_recv=None, speed: float = 1.0, target_wall=None):
        """合成一句并播放。

        三条路径：
        - **BabelVox**（`self.engine` 存在）—— Qwen3-TTS，**不碰 torch**；
        - OV 路径（`self.ov_rt` 存在）—— 旧 OVSynth，**不碰 torch**；
        - 否则回落到 torch 的 `native_stream.synth_stream`。

        ⚠️ **落盘模式**（`--out-wav`）：不实时播放，而是按**真实时间轴**
        把每句记到时间轴上，最后混成一个 wav（C-101 P4 第 6 条）。

        🔴🔴 APP-022：`spk` / `spk_conf` **接口预留**（说话人标签）。
        🔴🔴🔴 APP-029（2026-10-27 15:48 用户决定）：
          **pyannote/segmentation-3.0 只用来识别说话人，不再用来断句**
          ⇒ 断句继续用 R2T2 原有的方式；
          ⇒ pyannote 走**旁路**、**不阻塞定稿**（定稿段先发出去）；
          ⇒ spk 晚到（可晚 1~2 s）时用 `spk_update(id, spk, spk_conf)` 补发
            ⇒ 更新字幕标签 + **还没开始合成**的那几句的音色；
            **已经开始合成的句子不改**。
        ⚠️ **本轮不集成**（APP-029 明文「现在不要集成」）：
          等 TTS-019 交付「按句子取对应说话人的音色向量」
        ⇒ 这里**只把字段接住并记进遥测**，**不改变任何合成行为**。
        ⇒ 隐私纪律（APP-022「共用约定」）：x-vector 只在内存里，
        会话结束就丢弃、**不落盘、不进客户包**。

        🔴🔴🔴 APP-030①：`lang` = **主进程显式下传的目标语言**。
          - 有 `lang` ⇒ **直接用**（不再猜）；
          - 无 `lang`（旧命令）⇒ 退回 `_guess_lang()`（兜底）。

        🔴🔴🔴 APP-042：**`speed` = 本句的自适应加速倍率**（按句变速）。
          - 主进程按 `lag` 用 `time_stretch.speed_for_lag()` 算好，随命令下发；
          - 本句**句内速度恒定**（APP-042「按句变速、句内不变」）；
          - 变速用 **WSOLA**（保持音高）⇒ **不得**改采样率 / playbackRate；
          - **流式**做（边收块边变边播）⇒ 首块即可出声 ⇒ 不额外增加延迟；
          - `speed == 1.0`（默认）⇒ **完全走原路径**（逐位不变 ⇒ 零风险）。
        """
        import numpy as np

        t_submit = time.perf_counter()
        # 🔴🔴 APP-024①：合成段的起点 = **worker 取到命令**的时刻
        #   （主循环已把它记在 `self._dequeue_at[jid]`）。
        #   ⚠️ 兜底：若缺（异常路径）⇒ 退回 `t_submit`
        #   ⇒ 此时 `synth_s` 会含一点线程启动延迟，但**不会崩**、不会缺字段。
        t_dequeue = self._dequeue_at.pop(jid, None)
        if t_dequeue is None:
            t_dequeue = t_submit
        # 🔴🔴🔴 APP-036 C1：**worker 内部的排队等待**
        #   `t_recv`      = 主循环**从 stdin 读到这条命令**的时刻
        #   `t_enqueue`   = 主循环**把它放进合成 FIFO**的时刻
        #   ⇒ `worker_fifo_wait_s`       = t_enqueue − t_recv（主循环内等待）
        #   ⇒ `worker_fifo_wait_total_s` = t_dequeue − t_recv（**真正的排队**）
        #   ⚠️ **这才是 reviewer 要的数**（旧的 `t_submit` 口径恒为 0）。
        _t_recv = self._recv_at.pop(jid, None) if t_recv is None else t_recv
        _t_enqueue = self._enqueue_at.pop(jid, None)
        _fifo_wait = (round(_t_enqueue - _t_recv, 4)
                      if (_t_enqueue is not None and _t_recv is not None)
                      else None)
        _fifo_wait_total = (round(t_dequeue - _t_recv, 4)
                            if _t_recv is not None else None)
        # 🔴🔴🔴 APP-037 C（reviewer 裁定）：**句首标点统一规范化**
        #   「去掉句首的标点和空白（全角/半角），去掉后为空就不合成，
        #     记 `end_reason=empty`，**不计丢句**。」
        #   ⚠️ **三道失控守卫保持不变**（reviewer 明文）⇒ 本段只改文本。
        #   ⚠️ **空句不合成、不计丢句** ⇒ 走一条**独立**的早退路径：
        #     既不发句子级 error（那会让主进程计丢句），也不发 `played`
        #     （那会让主进程计已播）⇒ 改发一个**专用事件** `kind='empty'`
        #     ⇒ 主进程收到后**既不播也不丢**（只记日志）。
        _stripped_text, _lead_punct = _strip_lead_punct(text)
        _n_lead = len([c for c in _lead_punct if not c.isspace()])
        if not _stripped_text.strip():
            # 整句只有标点/空白 ⇒ 不合成
            self._last_lang = (lang or 'en').strip().lower() or 'en'
            self._last_lang_src = 'explicit' if lang else 'guess'
            self._last_end_reason = 'empty'
            self._last_lead_punct = _lead_punct
            self._last_lead_punct_n = _n_lead
            log(f'[tts_worker] 句子 id={jid} 去掉句首标点后为空 ⇒ 不合成'
                f'（end_reason=empty，不计丢句）')
            try:
                self._record_jsonl(jid, text, t_submit,
                                   tel=self._empty_tel(t_dequeue, _t_recv,
                                                       _t_enqueue,
                                                       _fifo_wait,
                                                       _fifo_wait_total,
                                                       _lead_punct, _n_lead))
            except Exception:
                pass
            emit({'kind': 'empty', 'id': jid,
                  'message': '句首标点剥离后为空，未合成'})
            return
        text = _stripped_text
        self._last_lead_punct = _lead_punct
        self._last_lead_punct_n = _n_lead
        # 🔴🔴🔴 APP-030①：**显式语言优先**
        #   旧实现无条件 `lang = self._guess_lang(text)` ⇒ **永远收不到 Japanese**
        #   （reviewer 实测 8 条日文样句 5 条判 en / 3 条判 zh）。
        #   ⇒ 现在：有 `lang` 就用它；没有才猜（兜底）。
        lang_src = 'explicit' if lang else 'guess'
        if not lang:
            lang = self._guess_lang(text)
        lang = (lang or 'en').strip().lower()
        # 🔴🔴🔴 APP-030⑤：**记录本句的语言口径**（可观测性的第一项）
        self._last_lang = lang
        self._last_lang_src = lang_src
        self._last_end_reason = None
        # 🔴🔴🔴 APP-027 V3：**本句合成时的「音色来源」快照**
        #   ⇒ **必须在合成之前取**（不是会话结束时）⇒
        #     前若干句（还没攒够语音）天然是 `clone_active=False`
        #     ⇒ 这正是事实（那几句确实用的是预设 A）。
        #   ⚠️ **不能**用会话结束时的 `_clone_active` ⇒
        #     那会把**前 20 句**也标成克隆 ⇒ reviewer 的 CER/CAMPPlus 对比
        #     会把「预设 A 的音」算进「克隆组」⇒ **结论失真**。
        self._last_clone_active = bool(self._clone_active)
        self._last_clone_mode = self._clone_mode
        self._last_clone_audio_s = float(self._clone_audio_s or 0.0)
        is_babelvox = self.engine is not None
        # 🔴 APP-022：记住本句的说话人（**只在本进程内存里**）
        self._last_spk, self._last_spk_conf = spk, spk_conf
        # 🔴🔴🔳 APP-086(2)：每句重置「是否沿用上一句音色」
        #   ⇒ 只有真正走了「沿用」那条路才会置 True。
        self._voice_inherited = False
        # 🔴🔴🔳 APP-089 §2c-1：每句重置「是否用了 self_ref」
        self._voice_self_ref = False
        # 🔴🔴🔳 APP-089 §2c-1：**本句的 seg**（self_ref 按句查表用）
        self._cur_seg = self._job_seg.get(jid)
        # 🔴🔴🔴 APP-039/040：**按句绑定音色**（本句用「这句的 spk」的声音）
        #   ⚠️ **必须在合成之前**切换 ⇒ 句内音色恒定（与「按句变速」同一纪律）。
        #   ⚠️ **没有该 spk 的音色 ⇒ 回落预设 A**（不用别人冒充）。
        #   ⚠️ **切换是一次性的** ⇒ 这里**不插值、不渐变、不平滑**。
        #   ⚠️ `spk` 为 None（没有说话人标签）⇒ **必须回落预设 A**。
        #   🔴🔴🔴 §100（断链 G）：旧实现这里**什么都不做**
        #     ⇒ `self.speaker_embed` / `self.speaker_name` **仍留着上一个人的音色**
        #     ⇒ 下一句**没有说话人标签**时，用的是**上一个人的声音**
        #     ⇒ **冒充**（APP-040② 明文：「不能用上一个人的声音冒充新的人」）。
        #   ⚠️ **为什么以前"看起来没问题"**：旧 `clone` 路线只在**用户显式勾选**
        #     「跟随说话人（克隆）」时才把全局音色换成克隆音 ⇒ 常态下
        #     `speaker_embed` 就是预设 A ⇒ 不显现。
        #   ⚠️ 但 **APP-039/040 的按句绑定**把这件事**变成了常态**
        #     ⇒ 上一句是 S2 的克隆音、这一句 `spk=None`（标签晚到）
        #     ⇒ 就会**用 S2 的声音念一句未知说话人的话** ⇒ 用户听到「串音」。
        #   ⇒ 修法：`spk` 为 None ⇒ **显式回落预设 A**（`_fallback_to_preset`）。
        #     ⇒ 代价：标签晚到的头几句用预设 A ⇒ **这是 APP-040② 明文接受的**
        #       （「新说话人第一段如果 < 1.5 s，就等他下一段，期间这几句先保留
        #         上一句的音色，并在日志里标出」—— 注意：**保留上一句的音色**
        #         是 ASR 侧对**新 spk 的第一段**的处置；
        #         而**完全不知道是谁说的**（`spk=None`）时用**预设 A**
        #         更安全 ⇒ 本模块取**预设 A**）。
        #   ⚠️ **降级友好**：`spk` 为 None 且**从未**切过音色 ⇒ 回落是无意义的
        #     （本来就是预设 A）⇒ `_fallback_to_preset` 幂等 ⇒ 代价为零。
        # 🔴🔴🔴 §101（follow_speaker 回归）：`spk=None` 有**两种完全不同的语义**
        #   | 语义 | 场景 | 正确行为 |
        #   |---|---|---|
        #   | ① 「按句绑定模式下，这句**还没有**说话人标签」 | APP-039/040 按句绑定；标签晚到 1~2 s | **回落预设 A**（防「用上一个人的声音冒充」）|
        #   | ② 「**全局克隆**模式下，这句本来就没有 spk」 | APP-027⑤「跟随说话人（克隆）」；主进程恒传 `spk=None` | **保留当前全局克隆音色**（回落 = 打死用户显式勾选的克隆音色）|
        #   ⇒ 判据：**worker 是否持有按句绑定音色**（`_spk_voices` 非空）
        #     ⇒ 非空 ⇒ 主进程已在 APP-039/040 按句绑定模式 ⇒ 走 ①
        #     ⇒ 为空 且 `clone_mode=True` ⇒ 走 ②
        #   ⚠️ **为什么不能用 `spk is None` 单独判**：主进程**恒传** `spk=None`
        #     （`tts_service.submit` 里 `spk` 键只在非 None 时进命令体）
        #     ⇒ worker **无法区分**两种 None ⇒ 必须靠**模式信号**。
        #   ⚠️ **优先按句绑定**：两者同时成立时（用户既勾了 follow_speaker，
        #     主进程又登记了 spk 音色）⇒ 有 spk 标签的句子按句绑定；
        #     无标签的句子**回落预设 A**（宁可少一段克隆音，也不用错人的声音）。
        if spk:
            _kind = self._apply_spk_voice(spk)
            # 🔴🔴🔳 APP-089 §2c-1：**self_ref**（这句自己的音频）
            #   ⇒ 该 spk **还没登记音色**时（`_apply_spk_voice` 回落到预设 A）
            #     ⇒ 改用**这句自己的音频**提的 x-vector
            #     ⇒ **从第一句就开始克隆**（EXT v0.3.2 行为）。
            if _kind != 'clone':
                self._apply_self_ref_voice()
        else:
            with self._spk_voice_lock:
                _bound = bool(self._spk_voices)
            # 🔴🔴🔳 APP-089 §2c-1：**self_ref** 优先于「沿用上一句音色 / 预设 A」
            #   ⇒ 「无标签 ⇒ 预设 A」这条（APP-086）**被取代**。
            #   ⚠️ **但**「不许沿用上一个说话人的克隆音色」这条兜底**保留**
            #     （reviewer APP-089 §2c-1 明文）⇒ self_ref 也没有 ⇒ 才往下走。
            if not self._apply_self_ref_voice():
                if self.clone_mode and not _bound:
                    # 🔴 语义 ②：全局克隆模式 ⇒ **保留**当前克隆音色
                    self._last_voice_spk = None
                    self._last_voice_kind = ('clone' if self._clone_active
                                             else 'preset')
                    self._log_keep_clone()
                elif self._has_clone_voice() and not _bound:
                    # 🔴🔴🔴 APP-061⑤c：**已有克隆音色 ⇒ 沿用上一句的克隆音色**。
                    #   ⚠️🔴🔴🔴 **APP-086·2a（2026-11-09）收窄**：**只在「非按句绑定」模式**
                    #     （`_bound` 为空 ⇒ worker 没拿到任何按句音色）才沿用。
                    #   ⇒ 按句绑定模式（App GUI/CLI 的常态）下 `spk=None` ⇒ **回落预设 A**
                    #     ⇒ **绝不沿用上一句的克隆音色**
                    #     （= 「男声被配成女声」的主因，APP-086·2a 明文）。
                    #   ⚠️ 与本函数上方 1696–1713 的注释口径**一致**
                    #     （那里写的就是「spk 为 None ⇒ 必须回落预设 A」）。
                    #   用户方案 A（2026-10-28）原文允许「spk 未到时用**上一句音色**
                    #   或预设 A」⇒ 这里取「上一句音色」。
                    #   🔴 **只有真的存在克隆音色时**才沿用 ⇒ 还没有任何克隆时
                    #     仍回落预设 A（⇒ 不会用错人的声音冒充）。
                    self._log_keep_last_clone()
                else:
                    # 🔴 语义 ①：按句绑定模式（或没有克隆模式）⇒ 回落预设 A
                    self._fallback_to_preset('no_spk_label')

        if is_babelvox:
            # BabelVox 路线：音色由 speaker_embed / 内置 speaker 提供
            # 🔴🔴🔴 APP-061①：CUDA 后端（`USES_REF_AUDIO`）**没有 x-vector**
            #   ⇒ `speaker_embed` **恒为 None** ⇒ 旧检查
            #     `speaker_embed is None and not speaker_name` 会**误判**
            #     「没有可用的音色」⇒ 每句失败 ⇒ **CUDA 全程无声**。
            #   ⇒ 改成查「**当前有没有参考音频**」。
            if getattr(self.engine, 'USES_REF_AUDIO', False):
                if not self._has_ref_audio():
                    emit({'kind': 'error',
                          'message': '没有可用的音色（CUDA 参考音频缺失）',
                          'id': jid})
                    return
            elif self.speaker_embed is None and not self.speaker_name:
                # 🔴 2026-10-24 §22：**句子级**错误必须带 `id`
                #   （主进程据此判定「这一句失败」而不是「worker 整体挂了」）
                emit({'kind': 'error', 'message': '没有可用的音色', 'id': jid})
                return
            cond = None
        else:
            key = self.voice
            if key not in self.conds:
                # 🔴 2026-10-24 §22：**句子级**错误必须带 `id`（同上一处）
                emit({'kind': 'error', 'message': f'没有可用的音色：{key}', 'id': jid})
                return
            cond = self.conds[key]

        # 主进程可能已经因为积压超限丢弃了这一句（C-101 P4 第 2 条）
        if self._is_cancelled(jid):
            log(f'[tts_worker] 句子 id={jid} 已被丢弃，跳过合成')
            self._record_jsonl(jid, text, t_submit, dropped=True)
            return

        # 🔴🔴 2026-10-26 §48（APP-018 第 1 条）：**流式合成 + 边合成边播**。
        #   旧实现：`_synth_babelvox()` 把**所有块收完**才 `return list`
        #   ⇒ `first_packet` 只能在**整句合成完成之后**才发
        #   ⇒ App 报的「首包」= **整句合成耗时**（实测 8.36 s），
        #     而**真实流式首包只要 1.16 s** ⇒ **流式能力被完全浪费**（差 7.2×）
        #     ⇒ 听感上也是「整句合成完才出声」。
        #   新实现：三条路径统一成**迭代器**，在 `_synth_lock` 内**边收边写**
        #      环形缓冲 ⇒ 第一块到达即发声、即报首包。
        #   ⚠️ 附带修掉一个旧隐患：旧实现的 `player.write()` 在**锁外**
        #      ⇒ 两句的音频可能**交错**进同一个环形缓冲；现在写入也在锁内
        #      ⇒ 句子之间**严格有序**。
        #   ⚠️ 中途失败（如缓冲 stall）：已写入的**部分音频会播出去**，
        #      但**不发 `played`** ⇒ 主进程记为「这一句失败」
        #      ⇒ 不变式 `n_played + n_dropped == n_submitted` 仍成立。
        chunks = None
        t_first = None
        latency = None
        n_samples = 0
        n_parts = 0
        aborted = False
        # 🔴🔴🔴 APP-030②：**RUNAWAY 标记**（worker 侧第三道闸触发时置 True）
        runaway = False
        # 🔴🔴🔴 APP-030②：**RUNAWAY 阈值（秒）**
        #   公式（APP-030② 明文）：`max(3×估计, 估计+8 s)`
        #   估计 = 按语言估的音频秒数（`tts_engine.estimate_sec`）
        #   ⚠️ 估不出来 ⇒ 不做这道闸（宁可漏判也不误杀）。
        try:
            import tts_engine as _te
            _runaway_s = _te.runaway_threshold_s(
                _te.estimate_sec(text, lang))
        except Exception:
            _runaway_s = None
        # 🔴🔴🔴 APP-030⑤：**本句的估计帧数**（遥测字段）
        try:
            self._last_est_frames = _te.estimate_frames(text, lang)
        except Exception:
            self._last_est_frames = None
        wav_parts = []
        # 🔴🔴🔳 APP-069①：**真正送进 OutputStream 的音频**（变速后 `w_out`）
        #   ⇒ 落盘 wav 用它（**顺序拼接**）⇒ 内容 = 用户真实听到的那段。
        #   ⚠️ 与 `acc_parts` 的区别：`acc_parts` 只在 `dump_dir` 时收集；
        #     这里**只要在落盘模式**就收集（`--tts-out` 单独用也要）。
        out_parts = []
        # 🔴🔴🔴 APP-042：**加速后**的逐句音频（供抽听落盘）
        #   ⚠️ 只在 `dump_dir` 且确实变速时才有内容。
        acc_parts = []
        # 🔴🔴 APP-042：**实际输出**的样本数（加速后）⇒ 遥测用
        _out_samples = 0
        # 🔴🔴🔴 APP-030⑤：**异常句落盘的滚动缓冲**（**有界**）
        #   `maxlen=48` 块 ≈ 48 s 音频（12 fps × 4 s/块）
        #   ⇒ 失控句的「出事段」一定在里面 ⇒ reviewer 能拿到音频。
        _anom_buf = deque(maxlen=48)
        # 🔴🔴 APP-021②：本句的**幅度/数值**统计（用于判定「合成出来是不是静音」）。
        # 🔴🔴🔴 APP-123 / TTS-076：**削波计数**（|x| >= 1.0，会被削平）与
        #   **近满量程计数**（|x| >= 0.999，软性指标）
        #   ⇒ reviewer 可直接核对「限幅有没有触发、削得多硬」。
        n_clipped = 0
        n_near_fs = 0
        #   ⚠️ 必须逐块累计，不能只在最后算一次（分块流式），
        #   也不能 import numpy 到模块顶层（numpy 预导入见 main()）。
        peak = 0.0
        sum_sq = 0.0
        n_nan = 0
        n_inf = 0
        # 播放侧计数器基线（用于算「本句期间」的增量）
        base_cb = 0
        base_read = 0
        base_underflow = 0
        # 🔴🔴🔴 APP-027②：本句的**时间戳**（遥测拆字段的核心）
        #   `t_dequeue`  = 从 FIFO 队列**取出**这句的时刻
        #   `t_first`    = **第一块**音频合成出来的时刻
        #   `t_last`     = **最后一块**合成出来的时刻
        #   ⇒ `synth_rtf` = (t_last − t_dequeue) / 音频时长
        # ⇒ 旧的 `latency_s`（submit → 首块）**保留**（旧消费方不受影响）。
        t_last = None
        # 🔴🔴🔴 APP-027①：**逐句自适应预缓冲** —— 攒够多少才允许出声。
        #   目标：把「句内多次欠载」变成「句前等一次」。
        #   公式：`max(0.3 s, est_dur × (1 − 1/RTF_ewma))`
        #   - `est_dur` = 本句预计音频时长（按「音频秒/字」EWMA 估）
        #   - `RTF_ewma` = 本会话最近 N 句实测 RTF 的 EWMA
        #   - RTF ≤ 1（追得上）⇒ 只保留 0.3 s 底线（不要无谓地等）
        #   - RTF > 1（追不上）⇒ 预缓冲 = 句长 × (1 − 1/RTF)
        #     （正好补上「合成比播放慢的那部分」⇒ 播放时不再欠载）
        #   ⚠️ **句间不插静音**：预缓冲只是「**延后开始出声**」，
        #      上一句播完时下一句若已攒够 ⇒ 直接接上（不补零）。
        prebuffer_s = self._compute_prebuffer_s(text)
        # ⚠️ **这是初值**：真实值要在本句倍率 `_sp` 算出后**重算**
        #   （APP-061③b：公式含 `speed`）⇒ 见下面 `_sp` 之后的重算。
        # 本句**首块写入前**的环形缓冲位置（用于切分欠载事件）
        first_chunk_start = None
        # 🔴 APP-027①：**本句已写进环形缓冲的样本数**（预缓冲判定用）
        buffered_samples = 0
        synth_started = False
        # 🔴 APP-027①：预缓冲**没攒够**就播了（宁可句内欠载也不能不出声）
        prebuffer_short = False
        # 🔴🔴🔴 APP-042：主进程下发的**目标开播墙钟**（跨进程可比口径）
        _target_wall = target_wall
        # 🔴🔴🔴 APP-042：本句的**自适应加速倍率**
        #   ⚠️ **句内恒定**（APP-042「按句变速、句内不变」）⇒ 只在句首算一次。
        #   ⚠️ `speed == 1.0` ⇒ **完全不走变速路径**（逐位不变 ⇒ 零风险）。
        #
        # 🔴🔴🔴 **APP-042 真实缺陷修复（2026-10-29 §97 实测暴露）**：
        #   **定速的「时点」原来错了** ⇒ 实测 76 句**全部** speed=1.0
        #   ⇒ 加速链路**从未真正生效**（B13 FAIL）。
        #
        #   ⚠️ **reviewer APP-042 明文口径**：
        #     「滞后 lag 定义为『这句的**实际开播时刻** − 这句的目标开播时刻』」
        #   ⚠️ **旧实现（错）**：主进程在 `submit()`（**提交时刻**）算
        #     `lag = now − target_play_at` ⇒ 那只含「翻译延迟」
        #     （实测 2–3 s ⇒ 落在 3 s 死区里 ⇒ speed 恒 1.0）
        #     ⇒ **worker 侧累积的滞后（实测出队时已 13–73 s）完全没被看见**
        #   ⚠️ **新实现（对）**：**worker 出队时**算 lag
        #     （`time.time() − target_wall`，墙钟 ⇒ 跨进程可比）
        #     ⇒ 这才是「实际开播时刻」的**上界**（开播必在出队之后）
        #     ⇒ 实测回放数据模拟：**75/76 句**落在 1.2–1.3×。
        #
        #   ⚠️ **保持向后兼容**：主进程仍会下发 `speed`（老逻辑照旧算出），
        #     但 worker **自己重算**（有 `target_wall` 时）⇒ **以 worker 为准**。
        #     ⇒ 老 worker（没这段代码）⇒ 仍用主进程下发的 `speed`（行为不变）。
        _sp = None
        try:
            _sp = float(speed) if speed else 1.0
        except Exception:
            _sp = 1.0
        _lag_at_dequeue = None
        if _target_wall is not None:
            try:
                import time_stretch as _ts
                _now_wall = time.time()
                _lag_at_dequeue = round(_now_wall - float(_target_wall), 3)
                # 🔴 步长限制需要「上一句的倍率」⇒ worker 侧自己维护
                #   （单一合成线程 ⇒ 无需加锁）。
                _prev_sp = float(self._last_speed or 1.0)
                # 🔴🔴🔳 APP-090②c / APP-091②：**按目标语言定倍率区间**
                #   ⇒ 中文目标：下限 1.10×、上限 1.70×（APP-114 §1）
                #   ⇒ 其他目标：下限 1.00×、**上限 1.70×（APP-114 §1）**
                _sp = float(_ts.speed_for_lag(_lag_at_dequeue, _prev_sp,
                                              lang=lang))
                log('[tts_worker] APP-042 定速：出队 lag=%.3f s ⇒ speed=%.4f'
                    '（lang=%s）' % (_lag_at_dequeue, _sp, lang))
            except Exception as e:
                _sp = float(speed) if speed else 1.0
                log('[tts_worker] APP-042 worker 侧定速失败 ⇒ 用主进程下发值：%s'
                    % e)
        # 🔴🔴🔴 APP-061③(c)：**动态倍速封顶** `speed ≤ 1/r_recent`
        #   ⇒ 合成跟不上时**宁可滞后**（GUI 显示滞后），
        #     也不靠加速把环形缓冲抽空（那正是「断断续续」的来源）。
        #   ⚠️ **用户定的 1.70× 上限**（APP-114 §1：两种目标语言一致；
        #     `_speed_cap_by_rtf` 里已封顶）。
        #   🔴🔴 **两条路径都要封**（reviewer 原话是无条件的「speed ≤ 1/r_recent」）：
        #     ① 有 `target_wall`（worker 自己按 lag 定速）
        #     ② **没有** `target_wall`（用主进程下发的 `speed`）
        #        ⇒ 实测 GUI 的按句提交**确实有 `target_play_at=None` 的路径**
        #          （`live_caption_app.py` 的 `_seg_target_wall.get(...)` 取不到时）
        #        ⇒ 旧写法（封顶写在 ① 里面）⇒ 那条路径**不封顶** ⇒ 漏。
        #   ⚠️ **必须在 `self._last_speed = _sp` 之前**
        #     ⇒ 下一句的「上一句倍率」= **实际用掉的倍率**（不是被封顶前的）。
        _cap = self._speed_cap_by_rtf(lang=lang)
        if _cap is not None and _sp > _cap:
            log('[tts_worker] APP-061③c 倍速封顶：speed %.4f ⇒ %.4f'
                '（r_recent=%.3f ⇒ 1/r=%.4f；合成跟不上 ⇒ 不抽空缓冲）'
                % (_sp, _cap, float(self._rtf_ewma or 0.0), 1.0 /
                   float(self._rtf_ewma or 1.0)))
            _sp = float(_cap)
        self._last_speed = _sp
        _stretcher = None
        if _sp > 1.0000001:
            try:
                import time_stretch as _ts
                _stretcher = _ts.StreamWSOLA(speed=_sp, sr=(self.sr or SR))
            except Exception as e:
                _stretcher = None
                log('[tts_worker] APP-042 变速模块不可用 ⇒ 本句按 1.0× 播放：%s'
                    % e)
        # 🔴🔴🔴 APP-061③(b)：**按本句倍率重算预缓冲**
        #   公式（reviewer 原文）：`est_dur × (1 − 1/(r·speed))`
        #   ⇒ `r·speed ≤ 1` 时退化为**首块即播**（0.3 s 底线）。
        #   ⚠️ **倍率越高 ⇒ 需要的预缓冲越大**（播放消耗更快 ⇒ 必须先攒够）。
        try:
            prebuffer_s = self._compute_prebuffer_s(text, speed=_sp)
        except Exception:
            pass
        try:
            with self._synth_lock:
                if self._is_cancelled(jid):
                    return
                self._cur_jid = jid
                if is_babelvox:
                    chunks = self._synth_babelvox(text, lang)      # 生成器
                elif self.ov_rt is not None:
                    chunks = iter(self._synth_ov(text, lang, cond))
                else:
                    chunks = iter(self._synth_torch(text, lang, cond))

                if self.player is not None:
                    base_cb = self.player.n_cb
                    base_read = self.player.ring.n_read
                    base_underflow = self.player.n_underflow

                # ── 流式主循环：收到一块 ⇒ **攒够预缓冲**才发声 ────────
                #
                # 🔴🔴🔴 APP-027①：**逐句自适应预缓冲**（本轮新增的核心机制）
                #
                #   起因（APP-027 问题②，用户实测「NPU 明显卡顿」）：
                #     RTF 从 0.80 升到约 1.5（资源争用）⇒ 合成**追不上**播放
                #     ⇒ 句内**来不及合成** ⇒ 环形缓冲欠载 ⇒ 听感「断断续续」。
                #     实测 NPU 实时 13 句：墙钟/音频比均值 **1.61**、
                #     underflow 合计 **389**。
                #
                #   旧做法（无效）：「边合成边播」⇒ 第一块一到就出声
                #     ⇒ 只要 RTF>1，**句内必然欠载** ⇒ 卡顿不可避免。
                #
                #   新做法：**先攒够再出声**
                #     预缓冲量 = `max(0.3 s, est_dur × (1 − 1/RTF_ewma))`
                #     - RTF ≤ 1（追得上）⇒ 只留 **0.3 s 底线**（不无谓地等）
                #     - RTF > 1（追不上）⇒ 预缓冲 = 句长 × (1 − 1/RTF)
                #       ⇒ 正好补上「合成比播放慢的那部分」
                #       ⇒ 播放开始时缓冲里已有足够音频 ⇒ **句内不再欠载**
                #     ⇒ 卡顿从「句内多次」变成「**句前等一次**」。
                #
                #   ⚠️ **句间不插静音**：预缓冲只是「延后开始出声」，
                #      **不补零**。上一句播完时下一句若已攒够 ⇒ 直接接上。
                #   ⚠️ 攒不够怎么办：合成结束还没攒够 ⇒ **照样播出**
                #      （宁可句内欠载，也不能不出声）⇒ 记 `prebuffer_short=True`。
                need_samples = int(prebuffer_s * (self.sr or SR))
                # 🔴🔴 APP-027①：**预缓冲的累加区**（先攒在本地，攒够再写进环形缓冲）
                #   ⚠️ **不能**一开始就写进环形缓冲 ⇒ 播放回调会立刻取走
                #      ⇒ 本句从第一毫秒就开始播 ⇒ 缓冲永远攒不够
                #      ⇒ 预缓冲形同虚设。
                #   ⇒ 攒够（或合成结束）时**一次性**写进环形缓冲。
                pending_chunks = []
                pending_samples = 0

                def _flush_prebuffer():
                    """把攒下的块写进环形缓冲（**只在预缓冲达成时调用**）。"""
                    nonlocal synth_started, first_chunk_start
                    if not pending_chunks:
                        return True
                    try:
                        if first_chunk_start is None:
                            first_chunk_start = self.player.ring.n_written
                    except Exception:
                        first_chunk_start = 0
                    for pc in pending_chunks:
                        self.player.write(
                            pc,
                            should_stop=lambda: (
                                self._is_cancelled(jid)
                                or self._stop.is_set()))
                    pending_chunks.clear()
                    synth_started = True
                    return True

                for w in chunks:
                    if self._stop.is_set() or self._is_cancelled(jid):
                        aborted = True
                        break
                    # 🔴🔴🔴 APP-030⑤：**滚动保留最近若干块**（异常句落盘用）
                    #   ⚠️ **有界**（deque maxlen）⇒ 不会无界增长
                    #   ⚠️ 只在本句**还没结束**时累计 ⇒ 正常句也会留最近 48 块
                    #     （≈48 s 音频）⇒ 足够覆盖失控句的「出事段」。
                    _anom_buf.append(w)
                    # 🔴🔴🔴 APP-030②：**worker 侧第三道闸（兜底的 RUNAWAY）**
                    #   判据：本句**已收音频秒数** > `max(3×估计, 估计+8 s)`
                    #   ⇒ 判 RUNAWAY ⇒ **停止播放该句剩余部分**
                    #   ⚠️ 这是**引擎无关**的兜底（babelvox / 边车都适用）
                    #      ⇒ 即使引擎侧上限没生效（老引擎 / 参数被忽略），
                    #        这一道**仍然能挡住**「一句拖 100 秒」。
                    #   ⚠️ 阈值**故意宽松** ⇒ 宁可漏判也不误杀正常句。
                    try:
                        _got_s = n_samples / float(self.sr or SR)
                        if _runaway_s is not None and _got_s > _runaway_s:
                            # 🔴🔴🔳 APP-130②：记 `tts_runaway`
                            #   （与 `tts_engine` 的运行时保险**同一句只记一次**
                            #     ⇒ 由 `engine._runaway_counted` 守卫去重）
                            try:
                                _te._mark_runaway(self.engine, 'threshold')
                            except Exception:
                                pass
                            runaway = True
                            self._last_end_reason = 'runaway'
                            log('[tts_worker] 🔴 RUNAWAY id=%d lang=%s len=%d '
                                '已收 %.1f s > 阈值 %.1f s ⇒ 中止本句'
                                % (jid, lang, len(text), _got_s, _runaway_s))
                            break
                    except Exception:
                        pass
                    if t_first is None:
                        t_first = time.perf_counter()
                        latency = t_first - t_submit
                        # 🔴🔴 APP-024①：**首包拆成两段上报**。
                        #   旧实现只有 `latency_s` = 「submit → 首块到达」一个总值
                        #   ⇒ 里面**混着**两件完全不同的事：
                        #     ① **排队等待**（主进程提交 ⇒ worker 还没取到命令）
                        #     ② **合成首包**（worker 内部真正在算的那一段）
                        #   ⇒ §49.7 实测「首包 P50 17.29 s」量到的是
                        #     **加载期攒下的队一次性倒出来**（批量提交 ⇒ 排队段巨大）
                        #     ⇒ 混在一个数里**根本分不开** ⇒ 永远查不清。
                        #   ⇒ 现在 worker 侧先报**自己口径**的合成段：
                        #       `synth_s` = t_first − t_dequeue（worker 内部时钟）
                        #     排队段由**主进程**算（跨进程时钟不可比）：
                        #       `queued_s` = t_sent − t_submit
                        #   ⇒ `latency_s` 保留（= queued_s + synth_s 的旧口径）
                        #     **不删** ⇒ 旧消费方（ABBA 报告）不受影响。
                        emit({'kind': 'first_packet',
                              'latency_s': round(latency, 3), 'id': jid,
                              'synth_s': round(t_first - t_dequeue, 3),
                              't_dequeue': round(t_dequeue, 4)})
                    t_last = time.perf_counter()
                    n_samples += len(w)
                    n_parts += 1
                    # 🔴🔴🔴 APP-042：**本块的加速输出**（WSOLA，保持音高）。
                    #   ⚠️ `speed == 1.0` ⇒ `w_out` 就是 `w`（**逐位不变**）。
                    #   ⚠️ **流式**⇒ 第一块即可开始出声（不额外增加延迟）。
                    w_out = w
                    if _stretcher is not None:
                        try:
                            w_out = _stretcher.process(w)
                            if w_out is None:
                                w_out = w
                        except Exception as e:
                            log('[tts_worker] APP-042 变速失败 ⇒ 本句按 1.0× 播放：%s'
                                % e)
                            _stretcher = None
                            w_out = w
                    _out_samples += int(np.asarray(w_out).size)
                    # ── APP-021②：本块幅度统计 ──────────────────────
                    try:
                        if len(w):
                            wf = np.asarray(w, dtype=np.float64)
                            p = float(max(abs(float(wf.min())),
                                           abs(float(wf.max()))))
                            if p > peak:
                                peak = p
                            sum_sq += float((wf ** 2).sum())
                            n_nan += int(np.count_nonzero(np.isnan(wf)))
                            n_inf += int(np.count_nonzero(np.isinf(wf)))
                            # 🔴 APP-123 / TTS-076：削波计数（|x| >= 1.0）
                            n_clipped += int(np.count_nonzero(
                                np.abs(wf) >= 1.0))
                            # 🔴 近满量程（>= 0.999）：软性指标
                            n_near_fs += int(np.count_nonzero(
                                np.abs(wf) >= 0.999))
                    except Exception:
                        pass
                    if self.out_wav or self.dump_dir:
                        # ⚠️ 落盘模式**不逐块入时间轴**：块的到达间隔
                        #   （= 合成耗时）通常 **> 音频时长**（RTF>1）
                        #   ⇒ 逐块入轴会把一句话**拉散成断续的碎片**。
                        #   ⇒ 这里只**整句累加**，收尾时一次性入轴
                        #   （与旧实现语义一致：一句话 = 一个时间点）。
                        # 🔴 APP-021⑥：需要逐句 wav 时也整句累加（供落盘）。
                        wav_parts.append(w)
                        # 🔴🔴🔳 APP-069①：落盘 wav 用**变速后**的音频
                        #   （= 真正送进 OutputStream 的那段 ⇒ 内容保真）
                        if self.out_wav:
                            out_parts.append(w_out)
                        # 🔴🔴🔴 APP-042：**逐句 wav 另存「加速后」版本**
                        #   （供 reviewer「挑 3 段 1.2–1.3× 的配音落盘抽听」）
                        #   ⚠️ `out_wav` 的**时间轴混音仍用原始音频**
                        #     （时间轴按真实时间戳放置 ⇒ 变速会破坏时间轴语义）
                        if self.dump_dir and _stretcher is not None:
                            acc_parts.append(w_out)
                    if self.out_wav:
                        # 🔴 APP-021⑥：落盘模式下**不实时播放**
                        #   （与旧语义一致：只混时间轴，不出声）。
                        continue
                    if self.player is None:
                        continue
                    # 🔴🔴 APP-027①：**先攒进预缓冲区**，攒够才写进环形缓冲。
                    pending_chunks.append(w_out)
                    pending_samples += len(w_out)
                    if pending_samples >= need_samples:
                        # 🔴 预缓冲**达成** ⇒ 一次性写进去 ⇒ 本句开始出声
                        #   ⇒ 之后的欠载才算「**句内欠载**」（卡顿）。
                        try:
                            _flush_prebuffer()
                        except TimeoutError as e:
                            log(f'[tts_worker] 播放缓冲写满，阻塞超时：{e}')
                            emit({'kind': 'error',
                                  'message': f'播放缓冲写满：{e}',
                                  'id': jid, 'dropped': True})
                            self._record_jsonl(jid, text, t_submit,
                                               dropped=True, t_first=t_first,
                                               tel=self._app027_partial_tel(
                                                   t_dequeue, t_first, t_last,
                                                   prebuffer_s, prebuffer_short))
                            return
                        except Exception as e:
                            diag = ''
                            try:
                                diag = (' [诊断: 回调 %d 次, 已写 %d, 已读 %d, 缓冲 %d/%d]'
                                        % (self.player.n_cb,
                                           self.player.ring.n_written,
                                           self.player.ring.n_read,
                                           self.player.ring.level(),
                                           self.player.ring._cap))
                            except Exception:
                                pass
                            log(f'[tts_worker] 播放写入失败：{e}{diag}')
                            emit({'kind': 'error',
                                  'message': f'播放写入失败：{e}{diag}',
                                  'id': jid})
                            self._record_jsonl(jid, text, t_submit,
                                               error=(str(e) + diag)[:300],
                                               tel=self._app027_partial_tel(
                                                   t_dequeue, t_first, t_last,
                                                   prebuffer_s, prebuffer_short))
                            return
                # 🔴🔴🔳 APP-130②：**引擎侧运行时保险触发的 RUNAWAY**
                #   （`tts_engine._guarded_stream` 在「超失控阈值」或
                #     「code predictor 出 NaN」时会停句并把
                #     `engine._last_end_reason` 置成 `runaway`
                #     ⇒ 这里把它反映到逐句遥测的 `runaway` 标记上）
                try:
                    if getattr(self.engine, '_runaway_counted', False):
                        runaway = True
                        self._last_end_reason = 'runaway'
                except Exception:
                    pass
                # 🔴🔴🔴 APP-042：变速器的**收尾块**（最后一帧的尾巴）
                #   ⇒ 必须在本句**所有块都处理完**之后、预缓冲判定**之前**
                #     追加 ⇒ 否则尾块会**丢**（⇒ 句尾被截 ⇒ 可懂度下降）。
                if _stretcher is not None and not aborted:
                    try:
                        _tail = _stretcher.flush()
                        if _tail is not None and len(_tail):
                            pending_chunks.append(np.asarray(
                                _tail, dtype=np.float32))
                            pending_samples += int(len(_tail))
                            _out_samples += int(len(_tail))
                            if self.dump_dir:
                                acc_parts.append(np.asarray(
                                    _tail, dtype=np.float32))
                            # 🔴🔴🔳 APP-069①：收尾块同样算「送进 OutputStream 的音频」
                            if self.out_wav:
                                out_parts.append(np.asarray(
                                    _tail, dtype=np.float32))
                    except Exception as e:
                        log('[tts_worker] APP-042 变速收尾失败（不影响播放）：%s'
                            % e)
                # 🔴🔴 APP-027①：合成**结束**时，若预缓冲**还没攒够**
                #   ⇒ **照样写进去**（宁可句内欠载，也不能不出声）
                #   ⇒ 记 `prebuffer_short=True`（遥测里能看到）。
                if pending_chunks and not aborted:
                    prebuffer_short = True
                    try:
                        _flush_prebuffer()
                    except TimeoutError as e:
                        log(f'[tts_worker] 播放缓冲写满，阻塞超时：{e}')
                        emit({'kind': 'error',
                              'message': f'播放缓冲写满：{e}',
                              'id': jid, 'dropped': True})
                        self._record_jsonl(jid, text, t_submit,
                                           dropped=True, t_first=t_first,
                                           tel=self._app027_partial_tel(
                                               t_dequeue, t_first, t_last,
                                               prebuffer_s, prebuffer_short))
                        return
                    except Exception as e:
                        log(f'[tts_worker] 播放写入失败：{e}')
                        emit({'kind': 'error',
                              'message': f'播放写入失败：{e}', 'id': jid})
                        self._record_jsonl(jid, text, t_submit,
                                           error=str(e)[:300],
                                           tel=self._app027_partial_tel(
                                               t_dequeue, t_first, t_last,
                                               prebuffer_s, prebuffer_short))
                        return
                # 🔴🔴 APP-021①：**在锁内**记下「本句最后样本的写入位置」。
                #   ⚠️ 必须在 `_synth_lock` **内**取 ⇒ 否则下一句的 `synth()`
                #      可能已经往缓冲里写了别的样本 ⇒ target 被放大
                #      ⇒ `played` 会**晚**发（不算错，但语义不准）。
                target_written = (self.player.ring.n_written
                                  if self.player is not None else 0)
                # 🔴🔴 APP-027②：本句**最后一块**写入后的缓冲位置
                #   （用于把欠载事件切到「句内」）
                last_chunk_end = target_written
        except Exception as e:
            import traceback
            log('[tts_worker] 合成失败：' + traceback.format_exc())
            emit({'kind': 'error', 'message': f'合成失败：{e}', 'id': jid})
            self._record_jsonl(jid, text, t_submit, error=str(e)[:200])
            return

        # ── 收尾 ──────────────────────────────────────────────────
        # 🔴🔴 2026-10-25 §30 的取消语义在流式下依然成立：
        #   `cancel` 由**主线程**的 `for line in sys.stdin` 收到，
        #   `synth()` 跑在**独立线程** ⇒ 二者并发 ⇒ 取消可能在**任意块之间**
        #   到达 ⇒ 每块写入前都要查一次（上面循环里已经查了）。
        #   ⚠️ 权威判据在**主进程**（`tts_service.py` 的 `_dropped_ids`）
        #      ⇒ 收到迟到的 `played` 时改记为「已播」⇒ 不双记。
        if aborted or self._is_cancelled(jid) or self._stop.is_set():
            log(f'[tts_worker] 句子 id={jid} 合成中途被丢弃，不播放')
            self._record_jsonl(jid, text, t_submit, dropped=True,
                               t_first=t_first)
            return

        if n_parts == 0:
            # 一块都没拿到（空句 / 引擎没吐块）
            # 🔴🔴 APP-021①：**没有音频 ⇒ 不能算「已播」**。
            #   旧行为：这里发 `played` ⇒ 主进程 `n_played += 1`
            #   ⇒ 界面显示「已播 1」，但**声卡上一声都没有**。
            #   ⇒ 现在：发**句子级 error**（带 id）⇒ 计入「失败」，
            #   界面能显示「失败 1 句：引擎没有产出音频」。
            emit({'kind': 'error', 'id': jid,
                  'message': '引擎没有产出任何音频（本句无内容可播）'})
            self._record_jsonl(jid, text, t_submit,
                               error='引擎没有产出任何音频')
            return

        # ── APP-021①：无播放器 ⇒ **显式失败**，绝不发 played ──────────
        #   旧行为：`player is None` 时循环里 `elif self.player is not None`
        #   整段跳过 ⇒ **音频被直接扔掉**，却照样发 `played`
        #   ⇒ 主进程记「已播」⇒ 用户界面显示正常 ⇒ **实际一声没出**。
        #   ⇒ 现在：发**句子级 error**（带 id + 诊断）。
        if not self.out_wav and self.player is None:
            msg = '播放器不可用，音频未输出（没有可用的输出设备）'
            log(f'[tts_worker] 🔴 句子 id={jid}：{msg}')
            emit({'kind': 'error', 'id': jid, 'message': msg,
                  'telemetry': self._telemetry_snapshot(0, 0, 0.0, 0.0, 0,
                                                        base_cb, base_read,
                                                        base_underflow,
                                                        limiter=None)})
            self._record_jsonl(jid, text, t_submit, error=msg)
            return

        if self.out_wav and out_parts:
            # 🔴🔴🔳 APP-069①：**顺序拼接**（不再按墙钟时间戳摆位）
            #   ⚠️ 旧实现按「合成完成时刻」摆位 ⇒ ① 留空洞（全零段 24 段 / 54.24 s）
            #     ② 重叠处 `+=` 相加 ⇒ 幅度翻倍 ⇒ **两个都是落盘假象**。
            #   ⇒ 现在只记「本句音频 + jid」，**位置在收尾时顺序累加**。
            now = time.perf_counter()
            if self._t0 is None:
                self._t0 = now
            wav = (np.concatenate(out_parts) if len(out_parts) > 1
                   else out_parts[0])
            self._timeline.append((jid, wav.copy()))

        # 🔴 APP-021⑥：逐句 wav 落盘（`--dump-dir`）——
        #   ⚠️ 与 `--out-wav`（时间轴混音）**独立**：两者可同时开。
        if self.dump_dir and wav_parts:
            wav = np.concatenate(wav_parts) if len(wav_parts) > 1 else wav_parts[0]
            self._dump_segment_wav(jid, wav)
        # 🔴🔴🔴 APP-042：**加速后**的逐句 wav（供 reviewer 抽听）
        #   ⚠️ 文件名带 `_acc{倍率}` ⇒ 不会与原始 wav 混淆。
        if self.dump_dir and acc_parts:
            try:
                acc = (np.concatenate(acc_parts) if len(acc_parts) > 1
                       else acc_parts[0])
                self._dump_segment_wav(jid, acc, suffix='_acc%03d'
                                      % int(round(_sp * 100)))
            except Exception as e:
                log('[tts_worker] APP-042 加速 wav 落盘失败：%s' % e)

        # 🔴🔴 APP-021②：本句的**一行遥测**（写进 worker 日志 + 事件带回主进程）。
        rms = 0.0
        if n_samples > 0 and sum_sq > 0:
            rms = (sum_sq / float(n_samples)) ** 0.5
        elif n_samples > 0:
            rms = 0.0
        rms_dbfs = -99.0
        if rms > 0:
            rms_dbfs = 20.0 * math.log10(rms)
        # 🔴🔴 APP-027②：`dur` 必须在遥测**之前**算好
        #   （`synth_rtf` 的分母就是它）。
        dur = n_samples / float(self.sr if self.sr else SR)
        # 🔴🔴🔴 APP-123 §3 / TTS-076：整句峰值限幅
        #   （OV 路径；CUDA 路径不经过这里 ⇒ CUDA 行为逐字不变）
        _app123_limiter = None
        try:
            _sent = (np.concatenate(out_parts) if len(out_parts) > 1
                     else (out_parts[0] if out_parts else None))
            if _sent is not None and len(_sent):
                _sent_lim, _app123_limiter = app123_peak_limit(_sent)
                if _app123_limiter.get('limited'):
                    # 整句缩放 ⇒ 回写到逐块列表（保持各块相对时长不变）
                    _g = float(_app123_limiter['limiter_gain'])
                    out_parts = [np.asarray(p, dtype=np.float32) * _g
                                 for p in out_parts]
        except Exception as e:
            log('[tts_worker] APP-123 峰值限幅失败（忽略）：%s' % e)
            _app123_limiter = None
        tel = self._telemetry_snapshot(n_samples, n_parts, peak, rms_dbfs,
                                       n_nan + n_inf, base_cb, base_read,
                                       base_underflow,
                                       limiter=_app123_limiter)
        tel['rms'] = round(rms, 6)
        tel['n_inf'] = n_inf
        silent = (peak < 1e-3) or (n_nan + n_inf) > 0
        if silent:
            tel['silent_synth'] = True
        # 🔴🔴🔴 APP-027②：**遥测拆开**（每句报这几个字段）
        #   `t_dequeue` / `t_first_chunk` / `t_last_chunk` —— 三个时刻
        #   `synth_rtf`   = (t_last_chunk − t_dequeue) / 音频时长
        #   `prebuffer_s` = 本句用的预缓冲量（秒）
        #   `underflow_in_sentence` = **首块播出之后**的欠载次数与静音时长
        #   `underflow_pre_sentence` = 首块**之前**的空等（**单列，不算卡顿**）
        # ⚠️ 旧的 `underflow_delta` **保留**（兼容旧消费方）
        self._fill_app027_telemetry(tel, t_dequeue, t_first, t_last,
                                    dur, prebuffer_s, prebuffer_short,
                                    first_chunk_start, last_chunk_end)
        # 🔴🔴🔴 APP-030⑤：**逐句语言/失控遥测**（reviewer 明文要的 5 项）
        #   `lang`            实际下传值（'ja'/'zh'/'en'/'ko'）
        #   `lang_src`        'explicit'（主进程下传）/ 'guess'（兜底）
        #   `n_chars`         字数（非空白字符数）
        #   `est_frames`      估计帧数（12 fps）
        #   `frames`          实际帧数（引擎回报；CUDA 边车有，babelvox 无）
        #   `end_reason`      结束原因（eos|cap|runaway|cancel|error）
        tel['lang'] = self._last_lang
        tel['lang_src'] = self._last_lang_src
        tel['n_chars'] = len([c for c in (text or '') if not c.isspace()])
        tel['est_frames'] = self._last_est_frames
        try:
            tel['frames'] = getattr(self.engine, '_last_frames', None)
        except Exception:
            tel['frames'] = None
        # 🔴 APP-030②：**默认结束原因 = eos**（引擎正常收尾）
        #   ⇒ `cap`（撞上限）/ `runaway`（中止）由引擎或守卫覆盖。
        tel['end_reason'] = self._last_end_reason or 'eos'
        tel['max_new_tokens'] = self._last_max_new_tokens
        # 🔴🔴🔴 APP-036 C1：**worker 内部的排队等待**（reviewer 要的数）
        #   ⚠️ 旧的 `t_submit` 口径 ⇒ `t_dequeue==t_submit` ⇒ 恒 0
        #   ⇒ 这里报**三个新字段**：`t_recv` / `t_enqueue` /
        #     `worker_fifo_wait_total_s`（= t_dequeue − t_recv）。
        tel['t_recv'] = (round(float(_t_recv), 4)
                         if _t_recv is not None else None)
        tel['t_enqueue'] = (round(float(_t_enqueue), 4)
                            if _t_enqueue is not None else None)
        tel['worker_fifo_wait_s'] = _fifo_wait
        tel['worker_fifo_wait_total_s'] = _fifo_wait_total
        # 🔴🔴🔴 APP-042：**自适应加速**的逐句遥测
        #   `speed`        本句实际用的倍率（1.0 = 未加速）
        #   `out_dur_s`    **变速后**实际输出时长
        #   `in_dur_s`     变速前的原始音频时长
        #   `speed_gain`   实际时长达成的压缩比（= in/out，≈ speed）
        #   `target_wall`  主进程下发的**目标开播墙钟**（跨进程可比）
        #   `play_lag_s`   **实际开播**墙钟 − 目标开播墙钟（APP-042 的 lag）
        tel['speed'] = round(float(_sp), 4)
        # 🔴🔴🔴 APP-042（§97 修复）：**定速时点的 lag**（可观测性）
        #   ⚠️ 这是**定速用的 lag**（worker 出队时刻）⇒ 与 `play_lag_s`
        #     （实际开播时刻）**不是同一个数**（开播更晚 ⇒ lag 更大）。
        #   ⇒ 验收必须能区分这两个口径 ⇒ 否则会把「出队时定速」误判成「没加速」。
        tel['speed_lag_s'] = (_lag_at_dequeue
                             if _lag_at_dequeue is not None else None)
        tel['in_dur_s'] = round(dur, 3)
        _out_dur = _out_samples / float(self.sr if self.sr else SR)
        tel['out_dur_s'] = round(_out_dur, 3)
        tel['speed_gain'] = (round(dur / _out_dur, 4)
                             if _out_dur > 1e-6 else None)
        # 🔴🔴🔴 APP-042：**跨进程墙钟**（`time.time()` ⇒ 与主进程可比）
        #   ⚠️ **不能用 `perf_counter()`**：Windows 上它的基准是**各进程
        #     自己的启动时刻** ⇒ 跨进程相减得到的是无意义的值。
        tel['play_wall'] = round(time.time(), 4)
        if _target_wall is not None:
            tel['target_wall'] = round(float(_target_wall), 4)
            tel['play_lag_s'] = round(time.time() - float(_target_wall), 3)
        # 🔴🔴🔴 APP-037 C：**句首标点剥离**的可观测字段
        tel['lead_punct_stripped'] = self._last_lead_punct
        tel['lead_punct_chars'] = int(self._last_lead_punct_n or 0)
        # 🔴🔴🔴 APP-027 V3：**逐句的「音色来源」**（可观测性的第四项）
        #   ⚠️ 取的是 `self._last_clone_*`（**合成那一刻**的快照）
        #   ⇒ 前几句天然是 `False`（还没攒够语音）⇒ 这正是事实。
        tel['clone_active'] = bool(self._last_clone_active)
        tel['clone_mode'] = self._last_clone_mode
        tel['clone_audio_s'] = round(float(self._last_clone_audio_s or 0.0), 2)
        # 🔴🔴🔴 §100（断链 H）：**逐句的「按句绑定」结果**
        #   ⇒ `voice_spk`  = 这句**属于谁**（主进程下传的 spk）
        #   ⇒ `voice_kind` = 这句**实际用了谁的声音**（'clone' / 'preset'）
        #   ⇒ 二者合起来 ⇒ APP-039 验收①的**混淆表**可算。
        #   ⚠️ **必须在合成之后取**（`_apply_spk_voice` 在 synth 开头调用
        #     ⇒ 合成完这两个字段才是**本句**的真实值，不是上一句的残留）。
        tel['voice_spk'] = (str(self._last_voice_spk)
                            if self._last_voice_spk else None)
        tel['voice_kind'] = self._last_voice_kind or 'preset'
        if runaway:
            tel['runaway'] = True
        # ⚠️ 这一行是「**写完缓冲那一刻**」的快照 ⇒ `read_delta` 只到此刻
        #   ⇒ 它回答的是「**合成侧**产出了什么」（峰值/RMS/NaN/样本数），
        #   **不是**「播出去多少」⇒ 播完后的那一行才是权威的播放口径。
        log('[tts_worker] 合成遥测 id=%d %s'
            % (jid, _fmt_telemetry(tel)))

        # 🔴 APP-021③：告知主进程「本句音频已**全部写进**环形缓冲」
        #   （**还没播完**）⇒ 主进程用它算**真实积压**
        #   （音频在缓冲里 ⇒ 剩下的待播时间只有几秒，不是整句时长）
        #   ⚠️ 没有这个事件的话，`played` 推迟到「播完」后，
        #      主进程的 `pending` 会多挂一句的时长 ⇒ 积压被高估
        #      ⇒ 在连续会议里会**多丢句**。
        if not self.out_wav and self.player is not None:
            emit({'kind': 'written', 'id': jid, 'dur_s': round(dur, 3)})

        # 🔴🔴🔴 APP-030⑤：**异常句落盘**（cap / runaway / 超时）
        #   判据（APP-030⑤ 明文）：「异常句（cap/runaway/超时）自动把
        #   wav 和文本落到 tts_anomaly\」
        #   ⚠️ **正常句不落盘**（零副作用）⇒ 只在异常时才有文件。
        #   ⚠️ 落盘失败**绝不影响**语音链路（整段包在 try 里）。
        try:
            _reason = tel.get('end_reason')
            _is_abnormal = (runaway
                            or _reason in ('cap', 'runaway', 'cancel')
                            or silent)
            if _is_abnormal:
                self._anomaly_wav_parts = list(_anom_buf)
                self._dump_anomaly(jid, text, str(_reason), tel)
        except Exception:
            pass

        # 🔴🔴 APP-021①：**等音频真的被播放回调取走**再发 `played`。
        #   旧行为：写进环形缓冲就发 ⇒ `played` ≠ 出声（缓冲还有 3 s 没播）。
        #
        # 🔴🔴🔴 APP-028②：**这里不再等**！
        #   APP-028② 明文：「语音播放的时候，**直接连续推理** TTS 音频流，
        #   **不要等待播放完成**，还没有播放的部分存内存缓存」
        #   ⇒ 合成线程**必须**在写完音频后**立刻返回**（继续下一句）；
        #   否则合成被播放速度卡住 ⇒ 谈不上「连续推理」。
        #   ⇒ 「等播完 + 发 `played`」挪到**独立的看门狗线程**（`_played_loop`）。
        #   🔴 **保序**：看门狗只从 `queue.Queue` 取 ⇒ `played` 的顺序
        #      == 合成的顺序（APP-027④ 的顺序保证**不能破**）。
        wait_play = (not self.out_wav) and (self.player is not None)
        if wait_play:
            # 🔴🔴 **超时口径必须跟着滞后走**：
            #   队列无界 ⇒ 一句可能在队列里排很久（滞后累积）
            #   ⇒ 固定 30 s 会把「只是还没轮到它播」误判成「音频没播完」
            #   ⇒ 用户看到「失败 N 句」，而实际声音正常。
            #   ⇒ 超时 = 「按当前队列剩余时长」+ 30 s 余量。
            try:
                _sr = float(self.sr or SR)
                _ring = self.player.ring
                pending_s = max(0.0, (target_written - _ring.n_read) / _sr)
            except Exception:
                pending_s = 0.0
            self._played_q.put(dict(
                jid=jid, text=text, t_submit=t_submit, dur=dur,
                t_first=t_first, t_dequeue=t_dequeue, t_last=t_last,
                latency=latency, silent=silent, target=target_written,
                timeout_s=pending_s + 30.0,
                n_samples=n_samples, n_parts=n_parts, peak=peak,
                rms=rms, rms_dbfs=rms_dbfs, nan_inf=n_nan + n_inf,
                base_cb=base_cb, base_read=base_read,
                base_underflow=base_underflow,
                limiter=_app123_limiter,
                prebuffer_s=prebuffer_s, prebuffer_short=prebuffer_short,
                first_chunk_start=first_chunk_start,
                last_chunk_end=last_chunk_end,
                # 🔴🔴🔴 APP-027 V3（§84）：**本句的「元信息」随 job 传递**
                #   ⚠️ **为什么必须传**：真实播放路径下 jsonl 行是**看门狗线程**
                #     （`_finish_played`）用**重算出来的 tel** 写的
                #     ⇒ 而 APP-030⑤ 的 `lang`/`lang_src`/`n_chars`/`est_frames`/
                #       `frames`/`end_reason`/`max_new_tokens`
                #       与 APP-027 V3 的 `clone_active`/`clone_mode`/`clone_audio_s`
                #       **只在合成线程的 tel 里**填过
                #     ⇒ **播放路径整组字段全丢**（实测：76 行 jsonl 里
                #       `lang`/`end_reason`/`clone_*` **一个都没有**）
                #     ⇒ reviewer 无法按语言/音色来源分组 ⇒ **结论不可核**。
                #   ⇒ 这里把**合成那一刻**的这些字段**快照**带进 job
                #     ⇒ 看门狗重算完 tel 后再覆盖回去 ⇒ **逐句字段齐全**。
                #   🔴 **必须在合成时快照**（不是看门狗执行时读 `self._last_*`）
                #     ⇒ 否则并发合成下一句会把上一句的值冲掉。
                meta={k: tel.get(k) for k in (_APP030_JSONL_KEYS
                                             + _APP036_JSONL_KEYS
                                             + _APP042_JSONL_KEYS)}))

        # 🔴🔴 APP-027②：把本句实测 RTF / 秒每字记进 EWMA
        #   ⇒ 下一句的预缓冲与积压估算都用**本会话实测**校准。
        if t_last is not None and t_dequeue is not None and dur > 0:
            self._update_rtf((t_last - t_dequeue) / dur)
        self._update_sec_per_char(text, dur)
        # 🔴🔴 APP-027④：清掉「正在合成」的状态（给主进程算积压用）
        with self._synth_state_lock:
            if self._synth_jid == jid:
                self._synth_jid = None
                self._synth_rem_s = 0.0

        if not wait_play:
            # 🔴 落盘模式 / 无播放器 ⇒ 不等播放，直接定案（保持旧语义）
            self._record_jsonl(jid, text, t_submit, dur_s=dur, t_first=t_first,
                               tel=tel)
            emit({'kind': 'played', 'id': jid,
                  'dur_s': round(dur, 3),
                  'latency_s': round(latency, 3),
                  'telemetry': tel})

    # -- 🔴🔴🔴 APP-028②：**播放看门狗线程**（等播完 ⇒ 发 played）────
    def _played_loop(self):
        """🔴🔴🔴 APP-028②：独立的「等播完」看门狗线程。

        职责：等「本句音频真的被声卡取走」⇒ 再发 `played` + 落 jsonl。

        🔴 **为什么不能放在合成线程里**（APP-028② 明文）：
          「语音播放的时候，直接连续推理 TTS 音频流，不要等待播放完成」
          ⇒ 合成线程一旦等播放，就被**播放速度**卡住
          ⇒ 合成只能以播放速率进行 ⇒ 完全没有「提高系统利用率」。

        🔴 **FIFO 保序**：本线程只从 `queue.Queue` 取
          ⇒ `played` 的顺序 == 合成的顺序（APP-027④ 的顺序保证不能破）。
        """
        while True:
            try:
                job = self._played_q.get(timeout=0.2)
            except queue.Empty:
                if self._stop.is_set():
                    return
                continue
            if job is None:
                return
            try:
                self._finish_played(job)
            except Exception:
                import traceback
                log('[tts_worker] 🔴 播放看门狗异常：'
                    + traceback.format_exc())

    def _finish_played(self, job: dict):
        """等本句播完 ⇒ 发 `played`（APP-021① 的出声语义，APP-028② 挪到看门狗）。"""
        jid = job['jid']
        text = job['text']
        t_submit = job['t_submit']
        dur = job['dur']
        t_first = job['t_first']
        ok, diag = self.player.wait_consumed(
            job['target'], timeout_s=job['timeout_s'],
            should_stop=lambda: (self._is_cancelled(jid)
                                 or self._stop.is_set()))
        if not ok:
            msg = ('音频未被播放完（%s）' % diag)
            log(f'[tts_worker] 🔴 句子 id={jid}：{msg}')
            emit({'kind': 'error', 'id': jid, 'message': msg})
            self._record_jsonl(jid, text, t_submit, dur_s=dur, t_first=t_first,
                               error=msg)
            return
        # 🔴🔴 **必须在这里重算遥测**（APP-021①）：
        #   合成线程那边的快照是「写完队列那一刻」⇒ `read_delta` 只统计到
        #   「此刻已被取走」的部分 ⇒ 判据「n_read 增量 ≥ 本句样本数」
        #   会被误判成失败。
        #   ⇒ 等播完之后重算 ⇒ `read_delta` 才是「本句期间真正被取走的量」。
        tel = self._telemetry_snapshot(
            job['n_samples'], job['n_parts'], job['peak'], job['rms_dbfs'],
            job['nan_inf'], job['base_cb'], job['base_read'],
            job['base_underflow'],
            limiter=job.get('limiter'))
        tel['rms'] = round(job['rms'], 6)
        tel['n_inf'] = job['nan_inf']
        tel['consumed'] = ok
        if job['silent']:
            tel['silent_synth'] = True
        # 🔴🔴 APP-027②：**播完之后重算**欠载切分
        #   （此刻 `last_chunk_end` 才是终值 ⇒ 「句内」的切分才准）
        self._fill_app027_telemetry(
            tel, job['t_dequeue'], job['t_first'], job['t_last'],
            job['dur'], job['prebuffer_s'], job['prebuffer_short'],
            job['first_chunk_start'], job['last_chunk_end'])
        # 🔴🔴🔴 APP-027 V3（§84）：**把合成那一刻的元信息覆盖回 tel**
        #   ⇒ 播放路径的 jsonl 行才有 `lang` / `end_reason` / `clone_*`。
        #   ⚠️ **只覆盖「合成线程算出来的」那些**（APP-030⑤ + clone）
        #     ⇒ 播放侧的遥测（`consumed`/`read_delta`/`cb_delta`/欠载）
        #     **保持看门狗重算的值**（那才是播完后的权威口径）。
        _meta = job.get('meta') or {}
        for k, v in _meta.items():
            if v is not None:
                tel[k] = v
        log('[tts_worker] 遥测 id=%d %s' % (jid, _fmt_telemetry(tel)))
        self._record_jsonl(jid, text, t_submit, dur_s=dur, t_first=t_first,
                           tel=tel)
        emit({'kind': 'played', 'id': jid,
              'dur_s': round(job['dur'], 3),
              'latency_s': round(job['latency'], 3),
              'telemetry': tel})

    # -- 🔴🔴🔴 APP-027②：遥测拆字段 ---------------------------------
    @staticmethod
    def _app027_partial_tel(t_dequeue, t_first, t_last, prebuffer_s,
                            prebuffer_short):
        """🔴 APP-027②：**失败/丢句路径**的**部分遥测**。

        🔴 **为什么需要**：合成途中的失败（缓冲写满 / 播放写入失败 /
          引擎异常）发生在**完整遥测算出来之前** ⇒ 那几条 jsonl 行
          若不带任何 APP-027 字段 ⇒ **V1/V2 验收会漏掉它们**
          ⇒ 「RTF > 1 导致的丢句只记录不判失败但必须如实写」
          这条要求就**无法从数据上核对**。

        ⚠️ 这里只给**已经知道**的字段（时刻、预缓冲量）⇒ 欠载等
          需要播放器状态的字段留空（**不编造**）。
        """
        tel = {}
        if t_dequeue is not None:
            tel['t_dequeue'] = round(float(t_dequeue), 4)
        if t_first is not None:
            tel['t_first_chunk'] = round(float(t_first), 4)
        if t_last is not None:
            tel['t_last_chunk'] = round(float(t_last), 4)
        if prebuffer_s is not None:
            tel['prebuffer_s'] = round(float(prebuffer_s), 3)
        if prebuffer_short:
            tel['prebuffer_short'] = True
        return tel

    def _empty_tel(self, t_dequeue, t_recv, t_enqueue,
                   fifo_wait, fifo_wait_total,
                   lead_punct, n_lead):
        """🔴🔴🔴 APP-037 C：**空句（剥掉句首标点后为空）的遥测**。

        ⚠️ 这类句子**没有合成、没有音频** ⇒ 遥测里
          `n_samples` / `n_parts` / `peak` / `rms` 等**全部为 0**
          ⇒ **不能**被验收脚本误判成「没有产出音频」⇒
          `end_reason='empty'` 是**权威标记**。
        """
        return {
            't_dequeue': (round(float(t_dequeue), 4)
                          if t_dequeue is not None else None),
            't_recv': (round(float(t_recv), 4)
                       if t_recv is not None else None),
            't_enqueue': (round(float(t_enqueue), 4)
                          if t_enqueue is not None else None),
            'worker_fifo_wait_s': fifo_wait,
            'worker_fifo_wait_total_s': fifo_wait_total,
            'lead_punct_stripped': lead_punct,
            'lead_punct_chars': int(n_lead or 0),
            'n_samples': 0,
            'n_parts': 0,
            'peak': 0.0,
            'rms': 0.0,
            'rms_dbfs': -99.0,
            'synth_rtf': None,
            'end_reason': 'empty',
        }

    def _fill_app027_telemetry(self, tel: dict, t_dequeue, t_first, t_last,
                               dur: float, prebuffer_s: float,
                               prebuffer_short: bool,
                               first_chunk_start, last_chunk_end):
        """把 APP-027② 要求的字段填进 `tel`（**就地修改**）。

        字段（APP-027 明文）：
        - `t_dequeue`      : 从 FIFO 队列取出这句的时刻
        - `t_first_chunk`  : 第一块合成出来的时刻
        - `t_last_chunk`   : 最后一块合成出来的时刻
        - `synth_rtf`      : (t_last_chunk − t_dequeue) / 音频时长
        - `prebuffer_s`    : 本句用的预缓冲量（秒）
        - `underflow_in_sentence`    : **首块播出之后**的欠载次数
        - `underflow_in_sentence_ms` : **首块播出之后**的静音总时长（毫秒）
        - `underflow_pre_sentence`   : 首块**之前**的空等次数（**单列**）

        🔴 **为什么必须拆开**（APP-027 问题② 的根因）：
          旧的 `underflow_delta` 从**拿到锁**就开始数 ⇒ 把「首块前的空等」
          也算成卡顿 ⇒ 分不清「句前等一次」（正常）与「句内断断续续」（真卡顿）
          ⇒ 卡顿归因一直错 ⇒ 预缓冲的收益无法度量。
        """
        tel['t_dequeue'] = round(t_dequeue, 4) if t_dequeue is not None else None
        tel['t_first_chunk'] = round(t_first, 4) if t_first is not None else None
        tel['t_last_chunk'] = round(t_last, 4) if t_last is not None else None
        tel['prebuffer_s'] = round(float(prebuffer_s), 3)
        tel['prebuffer_short'] = bool(prebuffer_short)
        if t_last is not None and t_dequeue is not None and dur > 0:
            tel['synth_rtf'] = round((t_last - t_dequeue) / dur, 4)
        else:
            tel['synth_rtf'] = None
        tel['rtf_ewma'] = (round(self._rtf_ewma, 4)
                           if self._rtf_ewma is not None else None)
        # 欠载切分
        try:
            p = self.player
            if p is None:
                pre_n = pre_ms = in_n = in_ms = 0
            else:
                pre_n, pre_ms, in_n, in_ms = p.underflow_split(
                    first_chunk_start, last_chunk_end)
        except Exception:
            pre_n = pre_ms = in_n = in_ms = 0
        tel['underflow_in_sentence'] = int(in_n)
        tel['underflow_in_sentence_ms'] = int(round(
            in_ms * 1000.0 / float(self.sr or SR)))
        tel['underflow_pre_sentence'] = int(pre_n)
        tel['underflow_pre_sentence_ms'] = int(round(
            pre_ms * 1000.0 / float(self.sr or SR)))
        # 🔴🔴🔴 APP-061③(a)：**欠载的统一口径别名**（reviewer 明文字段名）
        #   `uf_in_sentence` / `uf_in_sentence_ms` = **句内**欠载
        #     （= 听得见的断音 ⇒ **这才是「卡顿」**）
        #   `uf_idle` / `uf_idle_ms`             = **句间空闲**
        #     （= 首块播出之前的空等 ⇒ 正常等待，**不算卡顿**）
        #   `uf_total_ms`                        = 欠载**总时长**（ms）
        # ⚠️ **别名不改旧字段**（`underflow_*` 保留）⇒ 老消费方不受影响。
        tel['uf_in_sentence'] = int(in_n)
        tel['uf_in_sentence_ms'] = int(tel['underflow_in_sentence_ms'])
        tel['uf_idle'] = int(pre_n)
        tel['uf_idle_ms'] = int(tel['underflow_pre_sentence_ms'])
        tel['uf_total_ms'] = int(tel['underflow_in_sentence_ms']
                                 + tel['underflow_pre_sentence_ms'])
        return tel

    # -- 逐句记录（C-101 P4 第 6 条：`x.tts.jsonl`）----------------------
    def _telemetry_snapshot(self, n_samples, n_parts, peak, rms_dbfs,
                            n_nan_inf, base_cb, base_read, base_underflow,
                            limiter=None):
        """汇总「本句」的播放遥测（APP-021②）。

        ⚠️ 增量口径：`cb_delta` = 本句期间音频回调次数增量，
        `read_delta` = 本句期间被播放回调**取走的样本数**增量
        （⇒ 这个数 ≥ 本句样本数 ⇒ 音频**真的**交给了声卡），
        `underflow_delta` = 本句期间缓冲欠载次数增量。
        """
        tel = dict(n_samples=int(n_samples), n_parts=int(n_parts),
                   peak=round(float(peak), 6),
                   # 🔴 APP-123 §3 / TTS-076：限幅与削波计数
                   **({'n_clipped': int(limiter['n_clipped']),
                       'n_near_full_scale': int(limiter['n_near_full_scale']),
                       'peak_before_limit': float(limiter['peak_before']),
                       'limiter_gain': float(limiter['limiter_gain'])}
                      if limiter else {}),
                   rms_dbfs=round(float(rms_dbfs), 2),
                   n_nan_inf=int(n_nan_inf),
                   cb_delta=0, read_delta=0, underflow_delta=0,
                   ring_level=0, ring_cap=0, out_desc='（未初始化）',
                   sr=self.sr)
        p = self.player
        if p is None:
            return tel
        try:
            tel['cb_delta'] = max(0, p.n_cb - base_cb)
            tel['read_delta'] = max(0, p.ring.n_read - base_read)
            tel['underflow_delta'] = max(0, p.n_underflow - base_underflow)
            tel['ring_level'] = p.ring.level()
            tel['ring_cap'] = p.ring._cap
            tel['out_desc'] = p.out_desc
            tel['n_cb_total'] = p.n_cb
            tel['n_read_total'] = p.ring.n_read
            # APP-192: 播放抓取状态（测量开关关 ⇒ 三字段全空/0，不影响遥测语义）。
            tel['capture_path'] = p._capture_path or ''
            tel['capture_blocks'] = int(p._capture_n_cb)
            tel['capture_err'] = p._capture_err or ''
        except Exception:
            pass
        return tel

    def _dump_segment_wav(self, jid: int, wav, suffix: str = ''):
        """🔴 APP-021⑥：逐句落盘 wav（供 reviewer 算 RMS / 回转写）。

        目录：`--dump-dir` 指定；未指定 ⇒ **不落盘**（默认零副作用）。
        文件名：`seg_<jid>_<序号>.wav`。
        🔴🔴🔴 APP-042：`suffix` 非空 ⇒ 文件名加后缀（加速版用 `_acc120`）。
        """
        if not self.dump_dir:
            return None
        try:
            import soundfile as sf
            os.makedirs(self.dump_dir, exist_ok=True)
            self._dump_seq += 1
            path = os.path.join(self.dump_dir,
                                'seg_%d_%04d%s.wav' % (jid, self._dump_seq,
                                                      suffix))
            sf.write(path, wav, self.sr)
            self._dump_paths.append(path)
            log(f'[tts_worker] 已落盘分段 wav：{path}')
            return path
        except Exception as e:
            log(f'[tts_worker] 分段 wav 落盘失败：{e}')
            return None

    # -- 🔴🔴🔴 APP-030⑤：**异常句落盘** ---------------------------------
    def _anomaly_dir_path(self) -> str:
        """异常句目录：`%LOCALAPPDATA%\\Confucius4LiveCaption\\tts_anomaly`。

        🔴 APP-030⑤ 明文：「异常句（cap/runaway/超时）自动把 wav 和文本
          落到 `%LOCALAPPDATA%\\Confucius4LiveCaption\\tts_anomaly\\`
          （**最多保留 20 个**，只留本机，**不进包**）」。
        ⚠️ **只在本机** ⇒ 绝不写进客户包目录。
        """
        base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
        return os.path.join(base, 'Confucius4LiveCaption', 'tts_anomaly')

    def _dump_anomaly(self, jid: int, text: str, reason: str,
                      tel: Optional[dict] = None):
        """把**异常句**（cap / runaway / 超时）的 wav + 文本落盘。

        🔴 APP-030⑤：reviewer 要「拿到出事的句子的音频和文本」才能复核
          （reviewer 原话：「会话日志不记目标语言、不记译文、不落 wav
          ⇒ 拿不到出事句音频」）。
        ⚠️ **隐私**：
          - 目录在 `%LOCALAPPDATA%` ⇒ **只留本机，不进客户包**；
          - **最多保留 20 个**（FIFO 淘汰最旧的）；
          - wav 用**合成侧**的音频（本句已收到的部分）⇒ 失控句就是那段
            低电平长拖（reviewer 实测 `rms_dbfs=-37.9`）。
        """
        try:
            d = self._anomaly_dir_path()
            os.makedirs(d, exist_ok=True)
            self._anomaly_count += 1
            stamp = time.strftime('%Y%m%d_%H%M%S')
            base = os.path.join(d, 'anom_%s_id%d_%s' % (stamp, int(jid),
                                                        reason))
            # ① 文本
            try:
                with open(base + '.txt', 'w', encoding='utf-8') as f:
                    f.write(text or '')
            except Exception:
                pass
            # ② 元数据（**机器可读** ⇒ reviewer 可直接聚合）
            try:
                meta = dict(id=int(jid), reason=reason, text=text or '',
                            ts=time.strftime('%Y-%m-%d %H:%M:%S'))
                if tel:
                    for k in ('lang', 'lang_src', 'n_chars', 'est_frames',
                              'frames', 'end_reason', 'max_new_tokens',
                              'dur_s', 'n_samples', 'n_parts', 'peak',
                              'rms_dbfs', 'synth_rtf'):
                        if k in tel:
                            meta[k] = tel[k]
                with open(base + '.json', 'w', encoding='utf-8') as f:
                    f.write(json.dumps(meta, ensure_ascii=False, indent=2))
            except Exception:
                pass
            # ③ wav（本句已收到的音频）
            try:
                if self.out_wav or self.dump_dir:
                    parts = getattr(self, '_anomaly_wav_parts', None)
                    if parts:
                        import numpy as np
                        wav = (np.concatenate(parts) if len(parts) > 1
                               else parts[0])
                        try:
                            import soundfile as sf
                            sf.write(base + '.wav', wav, self.sr or SR)
                        except Exception:
                            pass
            except Exception:
                pass
            # ④ **FIFO 淘汰**：最多保留 20 个
            try:
                files = sorted(
                    [f for f in os.listdir(d) if f.startswith('anom_')])
                # 每个异常句是 3 个文件（txt/json/wav）⇒ 按「组」淘汰
                groups = {}
                for f in files:
                    key = f.rsplit('.', 1)[0]
                    groups.setdefault(key, []).append(f)
                keys = sorted(groups)
                over = len(keys) - self.ANOMALY_KEEP
                for k in keys[:max(0, over)]:
                    for f in groups[k]:
                        try:
                            os.remove(os.path.join(d, f))
                        except Exception:
                            pass
            except Exception:
                pass
            log('[tts_worker] 异常句已落盘：%s（reason=%s）' % (base, reason))
            return base
        except Exception as e:
            log('[tts_worker] 异常句落盘失败：%s' % e)
            return None

    def _record_jsonl(self, jid, text, t_submit, dur_s=None, t_first=None,
                      dropped=False, error=None, tel=None):
        """记录一句的时间线（供 `x.tts.jsonl` 落盘）。

        每条字段：译文、入队时间、首包时间、播完时间、是否被丢弃。

        🔴🔴🔴 APP-027②：**把 APP-027 的遥测字段一并写进 jsonl**
          ⇒ 否则 V1/V2 验收只能去翻会话日志（散文），
          ⇒ 而验收要的是**逐句的机器可算指标**：
          `synth_rtf` / `prebuffer_s` / `underflow_in_sentence` /
          `underflow_in_sentence_ms` / `underflow_pre_sentence` /
          `t_dequeue` / `t_first_chunk` / `t_last_chunk`。
        ⚠️ `tel` 是**可选**的 ⇒ 失败/丢句的行照样写（字段为空）。
        """
        # 🔴🔴🔳 APP-086(2)：**逐句带 `seg`**
        #   ⇒ reviewer 可把「这句用了谁的音色」与「这句属于谁」对上。
        try:
            _seg_of = self._job_seg.get(jid)
        except Exception:
            _seg_of = None
        row = dict(id=jid, text=text, seg=_seg_of,
                   # 🔴🔴🔳 APP-086(2)：`spk_label` = 这一句**解析出来的说话人**
                   #   ⇒ 与 `voice_spk`（**实际使用的克隆音色**）不同：
                   #   有标签但回落预设 A 时 `voice_spk=null` 且 `spk_label=S2`
                   #   ⇒ 两者一起才能区分「无标签」与「回落」。
                   spk_label=(str(self._last_spk)
                             if self._last_spk else None),
                   # 🔴🔴🔳 APP-086(2)：**本句是否沿用了上一句的克隆音色**
                   voice_inherited=bool(self._voice_inherited),
                   # 🔴🔴🔳 APP-089 §2c-1：**本句是否用了 self_ref**
                   #   （= 这句自己的音频提的 x-vector ⇒ 从第一句就克隆）
                   #   ⇒ 与 `voice_inherited`（沿用上一句）**互斥**。
                   voice_self_ref=bool(self._voice_self_ref),
                   # 🔴🔴🔳 APP-092 §2：**本句是否因「太晚」被跳过**（不配音）
                   #   ⇒ 内容仍在字幕/转写里（只丢语音）。
                   late_drop=bool(getattr(self, '_last_late_drop', False)),
                   # 🔴🔴🔳 APP-092 §2：**本句被跳过时的滞后秒数 + 阈值**
                   #   ⇒ reviewer 要「句 id、滞后秒数、阈值」三个字段
                   #   ⇒ 旧实现只把 lag 写进 emit 事件（不进 jsonl）
                   #     ⇒ 验收只能去 grep 日志散文 ⇒ **不可机检**。
                   #   ⇒ 现在逐句落盘（`late_drop=False` 时为 None）。
                   late_drop_lag_s=(getattr(self, '_last_late_drop_lag_s', None)
                                    if getattr(self, '_last_late_drop', False)
                                    else None),
                   late_drop_threshold_s=(
                       (getattr(self, '_last_late_drop_threshold_s', None)
                        if getattr(self, '_last_late_drop', False) else None)),
                   # 🔴🔴🔳 APP-090②a：**等标签的累计次数 / 累计秒数**
                   #   ⇒ reviewer 要「n_label_wait 次数和累计秒数」进 jsonl
                   #   ⇒ 默认恒 0（绝不等标签）；阈值调大 ⇒ 计数可被证伪。
                   n_label_wait=int(getattr(self, '_n_label_wait', 0) or 0),
                   label_wait_s=round(float(
                       getattr(self, '_label_wait_s', 0.0) or 0.0), 3),
                   # 🔍🔍🔋 APP-090§2c：**倍率下限与「speed ≤ 1/r」的冲突次数**
                   #   ⇒ reviewer 明文「如果两者冲突，以 1.10 为准，并且记下冲突次数」
                   #   ⇒ 累计值进 jsonl ⇒ reviewer 可直接核对。
                   n_speed_floor_conflict=int(getattr(
                       self, '_n_speed_floor_conflict', 0) or 0),
                   t_submit=round(t_submit, 4),
                   t_first_packet=(round(t_first - t_submit, 4)
                                   if t_first is not None else None),
                   t_done=round(time.perf_counter(), 4),
                   dur_s=round(dur_s, 3) if dur_s is not None else None,
                   dropped=bool(dropped),
                   error=error)
        # 🔴 APP-027②：逐句遥测（**只挑 APP-027 关心的字段** ⇒ 行不膨胀）
        if tel:
            for k in _APP027_JSONL_KEYS:
                if k in tel:
                    row[k] = tel[k]
            # 🔴🔴🔴 APP-030⑤：**逐句语言 / 失控遥测**
            for k in _APP030_JSONL_KEYS:
                if k in tel:
                    row[k] = tel[k]
            # 🔴🔴🔳 APP-069①：**逐句 wav 指标**（wav_t0/wav_t1/peak/rms_db）
            for k in _APP069_JSONL_KEYS:
                if k in tel:
                    row[k] = tel[k]
            # 🔴🔴🔴 APP-036 C1 + APP-037 C：**排队等待 / 句首标点**
            for k in _APP036_JSONL_KEYS:
                if k in tel:
                    row[k] = tel[k]
            # 🔴🔴🔴 APP-042：**自适应加速**的逐句遥测（倍率 / 滞后）
            for k in _APP042_JSONL_KEYS:
                if k in tel:
                    row[k] = tel[k]
        else:
            # 🔴 APP-030⑤：即使 `tel` 为空（失败/丢句的行），
            #   **语言信息也必须留下** ⇒ 失败句也能查「是什么语言的句子失败」。
            row['lang'] = self._last_lang
            row['lang_src'] = self._last_lang_src
            # 🔴🔴🔴 APP-027 V3：**失败/丢句的行也要带音色来源**
            #   ⇒ 否则 reviewer 统计「克隆组句子数」时会漏掉这些行
            #   ⇒ 分母变小 ⇒ **对比失真**。
            row['clone_active'] = bool(self._last_clone_active)
            row['clone_mode'] = self._last_clone_mode
            row['clone_audio_s'] = round(
                float(self._last_clone_audio_s or 0.0), 2)
            # 🔴🔴🔴 §100（断链 H）：失败/丢句的行**也要带**按句绑定结果
            #   ⇒ 否则 reviewer 算混淆表时**分母会变小**（只算成功句）
            #   ⇒ **对比失真**（与 `clone_active` 同样的道理）。
            row['voice_spk'] = (str(self._last_voice_spk)
                                if self._last_voice_spk else None)
            row['voice_kind'] = self._last_voice_kind or 'preset'
            # 🔴🔴 **APP-099 四.3(c)：被跳过的句子用单独 `end_reason='late_drop'`**。
            #   APP-099 §2k 原文：「被跳过的句子记成了 `end_reason='error'`
            #   （tight thr6：29 句 error = 29 句 late_drop），和真错误混在一起。」
            #   根因就在这一行：late_drop 分支调用本函数时 `tel=None`、
            #   `_last_end_reason` 也没设 ⇒ 旧实现兜底成 `'error'`。
            #   ⇒ 现在按与 `row['late_drop']` **同一个判据**（`_last_late_drop`）
            #     写 `'late_drop'`；真错误路径该标志为 False ⇒ 仍是 `'error'`。
            #   ⚠️ 不复用 `dropped` 参数：`empty`/`cancel` 等也会置 dropped，
            #      那些不是「太晚跳过」，不能一律记 late_drop。
            row['end_reason'] = ('late_drop'
                                 if getattr(self, '_last_late_drop', False)
                                 else (self._last_end_reason or 'error'))
        # 🔴🔴🔴 APP-028②：队列水位 / 峰值（**验收要「队列峰值（秒和 MB）」**）
        #   ⚠️ 不依赖 `tel` ⇒ 失败/丢句的行也能带上水位（诊断用）。
        try:
            p = self.player
            if p is not None and p.ring is not None:
                _sr = float(self.sr or SR)
                row['queue_lag_s'] = round(p.ring.lag_s(_sr), 3)
                row['queue_peak_s'] = round(
                    float(getattr(p.ring, 'peak_lag_s', 0.0)), 3)
                row['queue_peak_mb'] = round(
                    float(getattr(p.ring, 'peak_bytes', 0)) / (1024.0 * 1024.0),
                    3)
        except Exception:
            pass
        self._jsonl_rows.append(row)
        # 实时追加到文件（崩溃也能留下已完成的行）
        if self._jsonl_path:
            try:
                with open(self._jsonl_path, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(row, ensure_ascii=False) + '\n')
            except Exception:
                pass

    def _flush_timeline(self):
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

    def _synth_babelvox(self, text: str, lang: str):
        """BabelVox（Qwen3-TTS）**流式**合成。**生成器**：逐块 yield np.ndarray（24000 Hz）。

        🔴🔴 **音色路线：spkonly** —— 只传 `speaker_embed`，
        **不传 `ref_text` / `ref_audio`**（交接单 §5.1 / TTS-005）。

        ⚠️ **长句要按句切分**（交接单 §6.2）：帧数上限 =
        `max_talker_seq − prefill_len`，逐条不同 ⇒ 超限会被**静默砍断**。
        ⇒ 这里对超长句先切分，逐段合成后拼起来。

        🔴🔴 **2026-10-26 改为生成器（APP-018 第 1 条）**：
          旧实现是「**先收完所有块，再 return 整个 list**」⇒ 调用方
          (`synth()`) 只能在**整句合成完成之后**才发 `first_packet`、才写播放缓冲
          ⇒ **App 报出来的「首包」其实是整句合成耗时**（实测 8.36 s），
          而**真实流式首包只要 1.16 s** ⇒ **流式能力被完全浪费**（差 7.2×），
          听感上也要等整句合成完才出声。
          ⇒ 现在**逐块 yield**：调用方拿到第一块就能发声 ⇒ 首包回到真实值。
          ⚠️ 兼容性：旧调用方仍可用 `list(_synth_babelvox(...))` 收全量。
        """
        import numpy as np
        import tts_engine

        # 🔴🔴🔴 APP-030①：**显式语言 → 引擎全称**（不再二分 zh/en）
        #   旧实现：`blang = 'Chinese' if zh else 'English'`
        #   ⇒ **Japanese / Korean 永远拿不到**（reviewer 实测 8 条日文样句
        #     5 条判 en / 3 条判 zh ⇒ 8/8 全错）
        #   ⇒ 现在走 `tts_engine.map_language()`（唯一映射表）。
        #   ⚠️ 未知语言兜底 English（与历史行为一致），**不静默回落**的是
        #      「已知但不支持的语言」⇒ 那由 `language_supported()` 显式告警。
        blang = tts_engine.map_language(lang)
        if not tts_engine.language_supported(blang):
            # 🔴 APP-030① 明文：「不得静默回落 English」
            #   ⇒ 至少**大声告警**，让会话日志里能看见。
            log('[tts_worker] 🔴 目标语言 %r → %r 不在引擎支持列表 %s'
                '（会走 language-agnostic 模式）'
                % (lang, blang, list(tts_engine.SUPPORTED_LANGS)))

        # 🔴🔴 TTS-006：**中文数字正则化要在分句之前**
        #   （分句按字数估帧数 ⇒ 若先分句再正则化，估的是「数字」的字数，
        #    而实际读的是「五十二」的 3 个字 ⇒ 帧数上限会被低估）
        #   ⇒ 这里先正则化，再 split_long_text。
        #   ⚠️ `tts_engine.stream()` 里也有一层（幂等 ⇒ 不重复转换），
        #   那层负责覆盖**其它 stream 调用方**。
        # 🔴🔴🔴 APP-030① 明文：**只在 Chinese 时执行**
        #   ⇒ 旧实现 `if lang.startswith('zh')` 在 `lang='ja'` 时不触发，
        #     但旧实现**根本没有 ja** ⇒ 一旦判 zh（reviewer 实测 3/8 判 zh）
        #     就会把「2026年」读成「二零二六年」（中文读法）⇒ **错读**。
        #   ⇒ 日文数字规则交 TTS 模块定，App 侧**保持原样不转**。
        if blang == 'Chinese':
            text = tts_engine.normalize_zh_numbers(text)

        # 长句切分（保守上限 478 帧 ≈ 39.8 s）
        parts = tts_engine.split_long_text(text)
        for p in parts:
            if self._stop.is_set():
                break
            if self._is_cancelled(self._cur_jid):
                break
            # 🔴🔴🔴 APP-030②：**按句/按段传生成帧数上限**（第一道闸）
            #   公式：`clamp(3×估计帧数 + 36, 48, 2048)`
            #   ⚠️ **按切分段**算（不是整句）⇒ 段越短上限越紧 ⇒ 更早截断。
            #   ⚠️ `tts_engine.stream()` 内部**只收紧不放宽**引擎默认值。
            _mnt = tts_engine.clamp_max_new_tokens(p, lang)
            self._last_max_new_tokens = _mnt
            # 🔴🔴🔴 APP-030②：**第二道闸（客户端 RUNAWAY）**的输入
            #   `est_sec` = 本段的预计音频秒数（按语言估）
            _est = tts_engine.estimate_sec(p, lang)
            for wav_chunk, sr in tts_engine.stream(
                    self.engine, p, language=blang,
                    speaker_embed=self.speaker_embed,
                    # 🔴🔴🔴 APP-116 §2：`speaker=` **只给内置 speaker**。
                    #   旧写法 `self.speaker_name if self.speaker_embed is None else None`
                    #   ⇒ 预设 B 时 `speaker_name='B'` 而 `speaker_embed` 为 None
                    #     （CUDA 路线）⇒ 会把 'B' 当成内置 speaker 名传给引擎。
                    #   ⇒ 现在显式限定在 `BUILTIN_SPEAKERS` 里。
                    speaker=(self.speaker_name
                             if (self.speaker_embed is None
                                 and self.speaker_name in tts_engine.BUILTIN_SPEAKERS)
                             else None),
                    cancel_event=self._stop,
                    max_new_tokens=_mnt,
                    est_sec=_est):
                w = np.asarray(wav_chunk, dtype=np.float32).reshape(-1)
                self.sr = int(sr)
                yield w
            # 🔴🔴🔴 APP-030⑤：**取引擎回报的结束原因**
            #   CUDA 边车回报 `eos`（正常）/ `cap`（撞上限被截断）/
            #   `runaway`（客户端中止）⇒ 供本句遥测与异常句落盘。
            try:
                _er = getattr(self.engine, '_last_end_reason', None)
                if _er:
                    self._last_end_reason = _er
            except Exception:
                pass

    def _synth_ov(self, text: str, lang: str, cond: dict):
        """OV 整句合成（**不依赖 torch**）。返回 list[np.ndarray]（22050 Hz）。

        ⚠️ 入口是 `OVSynth.synth()`（**实例方法**）。
        旧实现调用的 `synth_ov.synth_whole(rt, ...)` **不存在** ⇒ 必崩。
        """
        import numpy as np

        synth = self.ov_rt
        res = synth.synth(
            text, lang, cond,
            seed=self.seed, n_timesteps=self.steps, cfg_rate=self.cfg_rate,
        )
        wav = np.asarray(res['wav'], dtype=np.float32).reshape(-1)
        return [wav]

    def _synth_torch(self, text: str, lang: str, cond: dict):
        """torch 回落路径（流式）。"""
        import numpy as np

        gen = self.NS.make_generator(seed=1234, device='cuda')
        chunks = []
        for c in self.NS.synth_stream(
                self.model, text, lang, cond,
                first_chunk_size=25, chunk_size=50, overlap_tokens=10,
                n_timesteps=25, inference_cfg_rate=0.7, gen=gen):
            chunks.append(c)
            if self._stop.is_set():
                break
        return chunks

    @staticmethod
    def _guess_lang(text: str) -> str:
        """粗判语言（**兜底**，APP-030①：主进程应显式下传 `lang`）。

        🔴🔴🔴 APP-030①：**旧实现是个真缺陷**
          旧：`cjk = 汉字数`；`return 'zh' if cjk * 4 >= len(text) else 'en'`
          ⇒ 只分 zh/en ⇒ **Japanese / Korean 永远判不出来**
          ⇒ reviewer 本机实测 8 条日文样句：**5 条判 en、3 条判 zh**
            （`ありがとうございます。` / `はい、そうです。` / `これはテストです。`
              / `2026年の売上は52%増えました。`
              / `プロセッサーのパフォーマンスが向上しました。` / `今日は会議があります。` 等）
          ⇒ 判 en ⇒ 用 English 语言 token 读假名（**分布外** ⇒ EOS 不稳
            ⇒ 偶发撞 2048 帧上限 ⇒ 一句拖 106 s ⇒ 后续句全堵）
          ⇒ 判 zh ⇒ 用 Chinese token 读日文 + `normalize_zh_numbers` 误作用
        ⇒ 现在：复用 `tts_engine.guess_language_by_script()`
          - **假名**（U+3040–30FF）⇒ `ja`（最强信号）
          - **谚文**（U+AC00–D7AF）⇒ `ko`
          - 汉字占比 ≥ 25% ⇒ `zh`（**只数非空白字符**）
          - 否则 ⇒ `en`
        ⚠️ **这仍是兜底**：主进程显式下传时**根本不调用**本函数。
        """
        try:
            import tts_engine
            return tts_engine.guess_language_by_script(text)
        except Exception:
            # 🔴 兜底也不能退回「只看汉字」的旧逻辑（那是 APP-030 的真缺陷）
            cjk = sum(1 for ch in (text or '') if '\u4e00' <= ch <= '\u9fff')
            kana = sum(1 for ch in (text or '') if '\u3040' <= ch <= '\u30ff')
            hang = sum(1 for ch in (text or '') if '\uac00' <= ch <= '\ud7af')
            if kana:
                return 'ja'
            if hang:
                return 'ko'
            vis = len([c for c in (text or '') if not c.isspace()])
            return 'zh' if (vis and cjk * 4 >= vis) else 'en'

    def _is_cancelled(self, jid) -> bool:
        with self._cancel_lock:
            return jid in self._cancelled

    # -- 🔴🔴🔴 APP-027①/②/④：RTF / 预缓冲 / 时长校准 ---------------
    def _update_rtf(self, rtf: float):
        """把本句实测 RTF 记进 EWMA（用于下一句的预缓冲计算）。

        🔴 **`RTF_ewma` 用本会话最近 N 句的实测值**（APP-027 明文要求）
        ⇒ 不是常数、不是配置项 ⇒ **跑久了会自动适应**负载变化。
        """
        try:
            rtf = float(rtf)
        except Exception:
            return
        if not (0.01 <= rtf <= 20.0):
            return                        # 明显异常的样本不污染 EWMA
        self._rtf_win.append(rtf)
        self._rtf_ewma = sum(self._rtf_win) / float(len(self._rtf_win))

    def _update_sec_per_char(self, text: str, dur_s: float):
        """用本句实测更新「音频秒/字」的 EWMA（APP-027④）。

        🔴 **旧实现把「5 字/秒」写死** ⇒ 积压估算与实测偏差大
        ⇒ 积压被高估 ⇒ **多丢句**（用户实测「CUDA 连续播放越拖越久、
        最后全部被丢」）。
        ⇒ 现在用实测校准。
        """
        try:
            n = len([c for c in (text or '') if c.strip()])
            if n <= 0 or dur_s <= 0:
                return
            self._sec_per_char_win.append(float(dur_s) / n)
            self._sec_per_char = (sum(self._sec_per_char_win)
                                  / float(len(self._sec_per_char_win)))
        except Exception:
            pass

    def _estimate_dur_s(self, text: str) -> float:
        """估计一句的音频时长（秒）。

        🔴 **优先用本会话实测的「音频秒/字」**；没有实测值时
        用保守兜底（中文 0.12 s/字 ≈ 8.3 字/秒）。
        """
        try:
            n = len([c for c in (text or '') if c.strip()])
        except Exception:
            n = 0
        if n <= 0:
            return 0.0
        if self._sec_per_char:
            return float(n) * self._sec_per_char
        return float(n) * 0.12

    def _compute_prebuffer_s(self, text: str, speed: float = 1.0) -> float:
        """🔴🔴🔴 APP-027①：**逐句自适应预缓冲**（秒）。

        公式（APP-027 明文）：
            `prebuffer_s = max(0.3, est_dur × (1 − 1/RTF_ewma))`

        - `RTF_ewma ≤ 1`（追得上播放）⇒ 只保留 **0.3 s 底线**
          （不要无谓地让用户等）
        - `RTF_ewma > 1`（追不上）⇒ 预缓冲 = 句长 × (1 − 1/RTF)
          ⇒ 正好补上「合成比播放慢的那部分」
        - **还没有实测 RTF** ⇒ 用 0.3 s 底线（第一句不猜）

        🔴 **上限保护**：预缓冲不能无限大
        ⇒ 最多 `est_dur`（再多也没有意义，句内还是追不上）
        ⇒ 且不超过 3 s（超过 3 s 的等待用户会以为程序死了）。

        🔴🔴🔴 **APP-061③(b)：公式升级为 `est_dur × (1 − 1/(r·speed))`**
          （reviewer 原文：「已缓冲音频 ≥ 句长 ×(1 − 1/(r·speed)) 时才开播；
          r·speed ≤ 1 时退化为首块即播」）
          - `r` = 最近 N 句实测「**合成墙钟 ÷ 音频时长**」= `RTF_ewma`
          - `speed` = **本句的播放倍率**（APP-042 的自适应倍速）
          - **推导**（为什么是这个式子）：
            合成以 `1/r`（音频秒/墙钟秒）产出、播放以 `speed` 消耗
            ⇒ 整句播完而不欠载，需要「合成完成时缓冲仍 ≥ 0」：
            `r·D·speed ≤ D`（D = 句长）⇒ 起始缓冲 `B ≥ D·(1 − 1/(r·speed))`
          - ⚠️ **旧公式（不含 speed）= 本式在 speed=1 时的特例**
            ⇒ 旧行为**保留**（speed=1 时逐位相同）⇒ **零回归风险**。
        """
        try:
            est_dur = self._estimate_dur_s(text)
            if est_dur <= 0:
                return 0.3
            rtf = self._rtf_ewma
            try:
                sp = float(speed)
            except Exception:
                sp = 1.0
            if not sp or sp < 1.0:
                sp = 1.0
            # 🔴🔴🔴 APP-061③(b)：`r·speed`（合成墙钟比 × 播放倍率）
            try:
                rs = float(rtf) * sp
            except Exception:
                rs = 0.0
            if not rtf or rs <= 1.0:
                # 追得上（或还没实测）⇒ 退化为**首块即播**（0.3 s 底线）
                return 0.3
            pre = est_dur * (1.0 - 1.0 / rs)
            pre = max(0.3, min(pre, est_dur, 3.0))
            return float(pre)
        except Exception:
            return 0.3

    def _speed_bounds(self, lang=None):
        """🔴🔴🔳 APP-090②c / APP-091②：**按目标语言取倍率区间**（可配）。

        🔴 **可配**（APP-091②「写明键名」）：
        - `tts_speed_min_zh`（默认 **1.10**）
        - `tts_speed_max_zh`（默认 **1.70**，APP-114 §1）
        ⇒ 来源：环境变量 `LIVECAP_TTS_SPEED_MIN_ZH` / `LIVECAP_TTS_SPEED_MAX_ZH`
          或 `device_config.json`（**键名同上**）。
        ⚠️ **读不到就用默认值** ⇒ 不影响任何既有行为。

        🔴 **为什么在这里取**（而不是 `time_stretch` 里）：
        `time_stretch` 的客户包纪律是「**只依赖 numpy/wave**」（app140 判据）
        ⇒ 配置读取放在**调用方**（worker / service 都能 import `device_config`）。
        """
        try:
            import time_stretch as _ts
            _lo, _hi = _ts.speed_bounds_for_lang(lang)
        except Exception:
            # 🔴🔴🔳 APP-114 §1：**上限对所有目标语言统一 1.70×**
            #   （原 2.00；`time_stretch` 不可用时的兜底也要一致）
            return (1.0, 1.70)
        if not _ts.is_zh_lang(lang):
            return (_lo, _hi)
        # 🔴 中文目标 ⇒ 上下限**可配**
        try:
            import os as _os
            _mn = _os.environ.get('LIVECAP_TTS_SPEED_MIN_ZH')
            _mx = _os.environ.get('LIVECAP_TTS_SPEED_MAX_ZH')
            if _mn is None or _mx is None:
                import device_config as _dc
                if _mn is None:
                    _mn = _dc.get_numeric('tts_speed_min_zh', _lo)
                if _mx is None:
                    _mx = _dc.get_numeric('tts_speed_max_zh', _hi)
            return (float(_mn), float(_mx))
        except Exception:
            return (_lo, _hi)

    def _speed_cap_by_rtf(self, lang=None):
        """🔴🔴🔴 APP-061③(c)：**按实测合成速度给倍速封顶**（`speed ≤ 1/r`）。

        🔴 **推导**（reviewer 原文「`speed ≤ 1/r_recent`」）：
          - `r` = 「合成墙钟 ÷ 音频时长」= `synth_rtf`（实测 EWMA，最近 8 句）
          - 合成以 **1/r**（音频秒/墙钟秒）的速率**产出**音频
          - 播放以 **speed**（音频秒/墙钟秒）的速率**消耗**音频
          - ⇒ 合成速率 < 消耗速率 ⇒ 环形缓冲必然欠载 ⇒ 听感「断断续续」
          - ⇒ 必须 **speed ≤ 1/r**
            （例：r=1.31 ⇒ 合成比播放慢 ⇒ 倍速封顶 0.76 ⇒ 实际取 1.0×，
              **宁可滞后也不靠加速把缓冲抽空**）

        🔴 **只封顶、不加速**：APP-042「用户定的倍率上限」**不变**，
          这里只是**再加一个更严的动态上限**。

        🔴🔴🔳 **APP-090②c / APP-091②（中文目标）**：
        - 上限随语言变（🔴🔴🔳 **APP-114 §1：两种目标语言的上限现已统一为 1.70×**，
          中文 1.70〔原 2.00〕／非中文 1.70〔原 2.00〕）；
        - **下限也不能压到 1.10 以下**：reviewer 明文
          「『合成跟不上就宁可滞后』（speed ≤ 1/r_recent）这条保留，
          但它**不能把下限压到 1.10 以下**。如果两者冲突，
          **以 1.10 为准**，并且**记下冲突次数**」。
        ⇒ 冲突时 `cap = 1.10`（中文）并 `self._n_speed_floor_conflict += 1`。

        ⚠️ **没有实测 RTF**（第一句）⇒ 不封顶（返回 None）⇒ 行为不变。
        """
        try:
            r = float(self._rtf_ewma)
        except Exception:
            return None
        if not r or r <= 0.05 or r > 20.0:
            return None
        try:
            import time_stretch as _ts
            _lo, _hi = _ts.speed_bounds_for_lang(lang)
        except Exception:
            _lo, _hi = 1.0, 1.70
        cap = 1.0 / r
        if cap > _hi:                 # 用户定的上限（**1.70×〔APP-114 §1〕两种目标一致**）
            cap = _hi
        if cap < _lo:
            # 🔴🔴🔳 APP-090②c：**冲突** ⇒ 以语言下限为准 + 记冲突次数
            if _lo > 1.0:
                self._n_speed_floor_conflict += 1
            cap = _lo
        return float(cap)

    # -- 🔴🔴🔴 APP-027④：**唯一合成线程**（FIFO 消费）-------------------
    def _synth_loop(self):
        """🔴🔴🔴 APP-027④：**唯一的合成线程**，按 **FIFO** 消费队列。

        🔴 **为什么要改**（APP-027 问题③⑤，用户实测「CUDA 连续播放越拖越久、
        最后全部被丢」）：

        - 旧实现：主循环每收到一条 `synth` 就**新开一个线程**，
          线程们去抢 `threading.Lock`（`_synth_lock`）
          ⇒ **不保证先来先得**（谁先拿到锁谁先播）
          ⇒ **播出顺序 ≠ 提交顺序**
          ⇒ 主进程按「提交顺序」记账、用户按「播出顺序」听到
          ⇒ **字幕与声音错位**。
        - 现在：**一个**线程 + `queue.Queue` ⇒ **严格 FIFO**
          ⇒ 播出顺序 == 提交顺序 ⇒ 不再错位。

        ⚠️ **cancel 只把队列条目标记为丢弃**（不抢占正在合成的句子）：
          正在合成的那句由 `synth()` 内部的逐块检查处理。
        """
        while True:
            try:
                item = self._synth_q.get(timeout=0.5)
            except queue.Empty:
                if self._stop.is_set():
                    return
                continue
            if item is None:            # 关闭哨兵
                return
            jid, text, spk, spk_conf, lang = item[0], item[1], item[2], item[3], item[4]
            # 🔴🔴🔴 APP-036 C1：队列元组可能带 `t_recv`（老元组没有 ⇒ 兜底）
            t_recv = item[5] if len(item) > 5 else None
            # 🔴🔴🔴 APP-042：队列元组可能带 `speed`（老元组没有 ⇒ 兜底 1.0）
            speed = item[6] if len(item) > 6 else 1.0
            # 🔴🔴🔳 APP-042：队列元组可能带 `target_wall`（老元组没有 ⇒ 兜底 None）
            target_wall = item[7] if len(item) > 7 else None
            # 🔴🔴🔳 APP-067 ①(b)：队列元组可能带 `seg`（老元组没有 ⇒ 兜底 None）
            seg = item[8] if len(item) > 8 else None
            # 🔴🔴🔳 APP-067 ①(b)：**出队（合成）那一刻**解析音色。
            #   ⇒ 命令里带的 `spk` 为空（提交时标签还没到）⇒ 用补发的绑定。
            #   ⚠️ **只对「还没开始合成」的句子生效**（APP-029 明文）。
            if not spk and seg is not None:
                with self._spk_bind_lock:
                    _b = self._spk_bind.get(seg)
                if _b:
                    spk, spk_conf = _b
                else:
                    # 🔴🔴🔳 APP-090②a：**唯一**允许等标签的地方
                    #   ⇒ 默认 `_label_wait_sec=0` ⇒ **绝不等**（计数器恒 0）
                    #   ⇒ 阈值 > 0 时才真的等（反证组 ⇒ 计数器可被证伪）
                    spk, _waited = self._wait_for_label(seg, spk)
            # 🔴🔴🔳 APP-092 §2：**TTS 级跳过过期句**（late drop）
            #   ⇒ 「已经太晚、来不及说」的句子**直接跳过**（不配音）。
            #   ⇒ **只丢语音**：内容仍完整保留在**字幕**与**转写 txt**里
            #     （字幕/转写由 ASR/MT 侧产出 ⇒ 本跳句**不影响**它们）。
            #   ⇒ 阈值**可配**（`LIVECAP_TTS_LATE_DROP_SEC`，
            #     默认 **0.0 s**（APP-111 §1）⇒ **0 = 关闭跳句，一句都不丢**）。
            #   🔴 **判据**：滞后 = `now − target_wall`（墙钟，跨进程可比）
            #     ⇒ `target_wall` 为 None ⇒ **无法判晚** ⇒ 不跳（照常合成）。
            #   🔴🔴🔳 **APP-111 §1：阈值 ≤ 0 ⇒ 绝不跳句**
            #     （守卫 `self._late_drop_sec > 0.0` ⇒ **0 时整段判定短路**
            #     ⇒ 不会变成「晚 >0 s 就跳」）。
            #   ⚠️ **必须在这里判**（`synth()` 之前）⇒ 一旦开跑就停不下来。
            _late_drop = False
            if target_wall is not None and self._late_drop_sec > 0.0:
                try:
                    _lag_now = time.time() - float(target_wall)
                    if _lag_now > self._late_drop_sec:
                        _late_drop = True
                        self._n_late_drop += 1
                        self._late_drop_lags.append(round(_lag_now, 3))
                        # 🔴🔴🔳 APP-092 §2：**逐句**记下「滞后秒数 + 阈值」
                        #   ⇒ 供 jsonl 落盘（reviewer 要「句 id、滞后秒数、阈值」）
                        self._last_late_drop_lag_s = round(_lag_now, 3)
                        self._last_late_drop_threshold_s = float(
                            self._late_drop_sec)
                        log('[tts_worker] ⏭ 段 %s 已晚 %.1f s（>%.0f s）'
                            '⇒ 不播配音、只出字幕（累计 %d 句）'
                            % (seg, _lag_now, self._late_drop_sec,
                               self._n_late_drop))
                        emit({'kind': 'late_drop', 'id': jid, 'seg': seg,
                              'lag_s': round(_lag_now, 3),
                              'threshold_s': self._late_drop_sec,
                              'count': 1})
                except Exception:
                    _late_drop = False
            if _late_drop:
                # 🔴 记账：跳过 ⇒ 这句**不算「播完」**⇒ 主进程那边
                #   `n_played + n_dropped + n_empty == n_submitted` 不变式
                #   ⇒ 必须让主进程知道（emit 已发 ⇒ 主进程计 n_dropped）。
                self._last_late_drop = True
                try:
                    self._record_jsonl(jid, text, time.perf_counter(),
                                       dropped=True)
                except Exception:
                    pass
                # 🔴🔴🔳 APP-092 §2：**清掉本句的滞后/阈值**
                #   ⇒ 否则**下一句**（未跳过）会带上上一句的滞后值
                #   ⇒ jsonl 里 `late_drop_lag_s` 会串味。
                self._last_late_drop = False
                self._last_late_drop_lag_s = None
                self._last_late_drop_threshold_s = None
                continue
            # ── 出队时刻（APP-027② 的 `t_dequeue` 真正的口径）──
            t_dequeue = time.perf_counter()
            with self._synth_state_lock:
                self._dequeue_at[jid] = t_dequeue
                # 从排队队列里摘掉（**保持顺序**）
                try:
                    self._synth_queue_ids.remove(jid)
                except ValueError:
                    pass
                self._synth_queue_est.pop(jid, None)
                self._synth_text.pop(jid, None)
                # 登记「正在合成」
                self._synth_jid = jid
                self._synth_rem_s = self._estimate_dur_s(text)
            self._emit_synth_state()
            try:
                self.synth(jid, text, spk, spk_conf, lang, t_recv, speed,
                           target_wall)
            except Exception as e:
                import traceback
                log('[tts_worker] 🔴 合成线程异常：' + traceback.format_exc())
                emit({'kind': 'error', 'id': jid,
                      'message': f'合成线程异常：{e}'})
            finally:
                with self._synth_state_lock:
                    if self._synth_jid == jid:
                        self._synth_jid = None
                        self._synth_rem_s = 0.0
                self._emit_synth_state()
            self._synth_q.task_done()

    def _emit_synth_state(self):
        """🔴🔴🔴 APP-027④：把「合成队列状态」报给主进程。

        主进程据此算**积压**（APP-027④ 的三段式口径）：
            积压 = 环形缓冲里实际剩下的样本时长（只算一次，最多 3 s）
                 + **正在合成的句子剩余预计时长**
                 + **排队句子的预计时长**

        ⚠️ 为什么必须由 **worker** 报：
          「正在合成哪一句」「还剩多少」「后面排了几句」这些信息**只有
          worker 知道**（主进程的 `pending` 里只有原文，没有引擎进度）。
        """
        try:
            with self._synth_state_lock:
                jid = self._synth_jid
                rem = float(self._synth_rem_s or 0.0)
                qids = list(self._synth_queue_ids)
                qest = {k: float(v or 0.0)
                        for k, v in self._synth_queue_est.items()}
                spc = self._sec_per_char
            # 🔴🔴🔴 APP-028②：**无界队列里实际剩下的样本时长**（只算一次）。
            #   ⚠️ 旧口径是「每个已写入的句子按 min(3.0, dur) 各算一次」
            #      ⇒ 两句同时已写入就按最多 6 s 计 ⇒ **高估积压** ⇒ 多丢句
            #      （APP-027 问题③① 的根因之一）。
            #   ⇒ 现在：直接读**队列实际水位**。
            #   🔴🔴 APP-028②：队列**无界** ⇒ **不再截断到 3 s**
            #      （截断会让主进程低估滞后 ⇒ 用户看不到真实的「越拖越久」）。
            ring_s = 0.0
            lag_s = 0.0
            try:
                p = self.player
                if p is not None and p.ring is not None:
                    sr = float(self.sr or p.sr or SR)
                    ring_s = p.ring.level() / sr
                    # 🔴 APP-028②：**语音滞后秒数**（= 队列里还没播的音频时长）
                    lag_s = p.ring.lag_s(sr) if hasattr(p.ring, 'lag_s') else ring_s
            except Exception:
                ring_s = 0.0
                lag_s = 0.0
            emit({'kind': 'synth_state',
                  'synth_jid': jid,
                  'synth_rem_s': round(rem, 3),
                  'queue_ids': qids,
                  'queue_est_s': qest,
                  'ring_backlog_s': round(ring_s, 3),
                  # 🔴🔴 APP-028②：**语音滞后**（底栏显示「语音滞后 X 秒」）
                  'lag_s': round(lag_s, 3),
                  # 🔴 APP-027④：实测「音频秒/字」⇒ 主进程估时用同一口径
                  #   （**不写死 5 字/秒**）
                  'sec_per_char': (round(float(spc), 5)
                                   if spc else None),
                  # 🔴🔴🔳 APP-090 a：**等标签的等待次数与累计秒数**
                  #   ⇒ reviewer 要求「必须是 0」⇒ 用计数器**证明**没阻塞。
                  'n_label_wait': int(self._n_label_wait),
                  'label_wait_s': round(float(self._label_wait_s), 3),
                  # 🔴🔴🔳 APP-092 §2：**TTS 跳过过期句**的计数
                  'n_late_drop': int(self._n_late_drop),
                  'late_drop_sec': round(float(self._late_drop_sec), 3)})
        except Exception:
            pass

    # -- 主循环 ----------------------------------------------------------
    def run(self):
        # 先起播放流，再加载模型（模型加载要几秒，播放流要先开好）
        try:
            self.player = Player(device=self.out_device, sr=self.sr)
        except Exception as e:
            log(f'[tts_worker] 播放流创建失败：{e}')
            self.player = None

        # 模型加载放到后台线程，主线程立刻开始收指令（避免主进程等太久）
        th = threading.Thread(target=self._safe_load, daemon=True)
        th.start()

        # 🔴🔴🔴 APP-027④：**唯一的合成线程**（FIFO 消费）
        #   ⇒ 顺序有保证（不再每句开线程抢锁）⇒ 字幕与声音不错位。
        self._synth_thread = threading.Thread(target=self._synth_loop,
                                              daemon=True)
        self._synth_thread.start()

        # 🔴🔴🔴 APP-028②：**播放看门狗线程**（等播完 ⇒ 发 `played`）
        #   ⇒ 合成线程**不等播放** ⇒ 可以连续推理。
        self._played_thread = threading.Thread(target=self._played_loop,
                                               daemon=True)
        self._played_thread.start()

        # 🔴🔴 APP-021§54.10：**按字节读 stdin**。
        #   起因：主进程为了正确解码 stderr（GBK/utf-8 混编码），
        #   把整条管道改成**二进制**模式（`Popen` 去掉 `text=True`）
        #   ⇒ worker 的 `sys.stdin` 也变成二进制流
        #   ⇒ 旧写法 `for line in sys.stdin` 拿到的是 **bytes**
        #   ⇒ `line.strip()` 能用，但 `json.loads(bytes)` 在部分版本上行为不稳，
        #      且**中文文本可能被按 locale 解码坏**。
        #   ⇒ 现在显式按 utf-8 解码（主进程写的就是 utf-8）。
        #   ⚠️ 用 `sys.stdin.buffer` 取二进制流；若拿不到就退回 `sys.stdin`。
        try:
            _stdin = sys.stdin.buffer
        except Exception:
            _stdin = sys.stdin
        for _raw in _stdin:
            # 🔴🔴🔴 APP-036 C1：**读到命令的时刻**（`t_recv`）
            #   ⇒ 必须在**解析之前**取（否则解析耗时也混进去）
            #   ⇒ 这是 reviewer 要的「worker 内部排队」的**起点**。
            t_recv = time.perf_counter()
            if isinstance(_raw, (bytes, bytearray)):
                line = bytes(_raw).decode('utf-8', 'replace').strip()
            else:
                line = str(_raw).strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except Exception:
                continue
            cmd = msg.get('cmd')
            if cmd == 'quit':
                break
            elif cmd == 'synth':
                jid = msg.get('id')
                text = msg.get('text', '')
                # 🔴🔴 APP-022：`spk` / `spk_conf` **接口预留**
                #   （当前 ASR 侧还没交付 ⇒ 恒为 None ⇒ **行为不变**）。
                #   等 TTS-019 交付「按说话人取音色向量」时在这里接上。
                spk = msg.get('spk')
                spk_conf = msg.get('spk_conf')
                # 🔴🔴🔳 APP-067 ①(b)：命令体**带 seg**（纯附加 ⇒ 老 worker 忽略）
                #   ⇒ worker 出队时能按 seg 解析「晚到」的说话人标签。
                seg = msg.get('seg')
                try:
                    seg = int(seg) if seg is not None else None
                except Exception:
                    seg = None
                # 🔴🔴🔴 APP-030①：**目标语言显式下传**。
                #   旧实现命令体只有 `id/text` ⇒ worker 只能靠
                #   `_guess_lang()`（汉字占比二分 zh/en）**猜**
                #   ⇒ **TTS 永远收不到 Japanese**
                #   ⇒ reviewer 本机实测 8 条日文样句：**5 条判 en、3 条判 zh**
                #   ⇒ 判 en ⇒ 用 English 语言 token 读假名（分布外 ⇒ EOS 不稳
                #     ⇒ 偶发撞 2048 帧上限）
                #   ⇒ 判 zh ⇒ `normalize_zh_numbers` 误作用（2026年 → 二零二六年）
                # ⚠️ **缺 `lang` 的旧命令仍要能跑** ⇒ 兜底走 `_guess_lang`。
                lang = msg.get('lang')
                if not lang:
                    lang = self._guess_lang(text)
                # 🔴🔴🔴 APP-042：**本句的自适应加速倍率**（主进程算好）
                #   ⚠️ **缺 `speed` 的旧命令仍要能跑** ⇒ 兜底 1.0（不加速）。
                #   ⚠️ **句内恒定** ⇒ 这里只取一次，合成线程全程用同一个值。
                try:
                    speed = float(msg.get('speed') or 1.0)
                except Exception:
                    speed = 1.0
                # 🔴🔴🔳 APP-090②c / APP-091②：**按目标语言取倍率区间**
                #   ⇒ 中文目标 1.10–1.70×（APP-114 §1；取代 APP-111 §1 的 2.00×）
                #   ⇒ 其他目标 1.00–**1.70**×（APP-114 §1：**上限统一 1.70×**，
                #     下限 1.00 不变）
                #   ⚠️ `lang` 此时**已经**归一化（上面刚算完）⇒ 可直接用。
                try:
                    import time_stretch as _ts0
                    _lo, _hi = _ts0.speed_bounds_for_lang(lang)
                except Exception:
                    _lo, _hi = 1.0, 1.70
                if speed < _lo:
                    speed = _lo
                if speed > _hi:
                    speed = _hi
                # 🔴🔴🔴 APP-042：**目标开播墙钟**（跨进程可比 ⇒ 用 `time.time()`）
                #   ⚠️ 缺这个字段的旧命令仍要能跑 ⇒ 兜底 None。
                target_wall = msg.get('target_wall')
                if target_wall is not None:
                    try:
                        target_wall = float(target_wall)
                    except Exception:
                        target_wall = None
                # 🔴🔴 APP-024①：**dequeue 时刻** = worker 主循环从 stdin
                #   真正取到这条命令的瞬间。
                #   ⚠️ 为什么不直接在 `synth()` 入口取：`synth()` 是**独立线程**
                #   ⇒ 线程启动延迟会把「排队」混进「合成」⇒ 又分不开了。
                #   ⚠️ 为什么不用跨进程时钟：主进程与 worker 的
                #   `time.perf_counter()` **基准不同**（Windows 上是 QPC，
                #   起点是进程启动时刻）⇒ 不能直接相减
                #   ⇒ 跨进程的那一段（排队）**由主进程算**
                #     （`t_sent − t_submit`，同一个进程 ⇒ 时钟可比）。
                #   ⇒ worker 只报**自己口径**的 `t_dequeue`（供诊断）
                #     与**合成段** `synth_s = t_first − t_dequeue`。
                # 🔴🔴🔴 APP-027④：**入队**（不再每句开线程）。
                #   旧实现：每条 `synth` **新开一个线程**，线程们抢 `_synth_lock`
                #   ⇒ **不保证先来先得** ⇒ 播出顺序与提交顺序不一致
                #   ⇒ APP-027 问题③⑤（越拖越久 ⇒ 错位 ⇒ 全丢）。
                #   ⇒ 现在：**唯一**的合成线程 + `queue.Queue`（FIFO）。
                #   ⚠️ **顺序很重要**：先写 `_dequeue_at`（兜底 = 入队时刻），
                #      **再** `put` ⇒ 合成线程不可能「先 pop 后写」
                #      ⇒ 不会把 `t_dequeue` 弄丢（`synth()` 里 pop 不到就兜底）。
                t_enqueue = time.perf_counter()
                self._dequeue_at[jid] = t_enqueue
                # 🔴🔴🔴 APP-036 C1：**记住「读到命令的时刻」**
                #   ⇒ 合成线程取走这句时（`t_dequeue`）就能算出
                #     `worker_fifo_wait_total_s = t_dequeue − t_recv`
                #     ⇒ 这才是 reviewer 要的「worker 内部排队」。
                self._recv_at[jid] = t_recv
                self._enqueue_at[jid] = t_enqueue
                est = self._estimate_dur_s(text)
                with self._synth_state_lock:
                    self._synth_queue_ids.append(jid)
                    self._synth_queue_est[jid] = est
                # 🔴🔴🔴 APP-030①：**`lang` 随命令进合成队列**
                #   ⇒ 合成线程拿得到**显式**语言 ⇒ 不再靠猜。
                # 🔴🔴🔴 APP-036 C1：队列元组多带一个 `t_recv`
                #   （**纯附加** ⇒ 老元组解包不兼容 ⇒ 同步改合成线程）。
                # 🔴🔴🔴 APP-042：再带一个 `speed`（**纯附加**）。
                # 🔴🔴🔳 APP-067 ①(b)：再带一个 `seg`（**纯附加**）
                #   ⇒ 出队时按 seg 解析「晚到」的说话人标签。
                try:
                    self._job_seg[jid] = seg
                except Exception:
                    pass
                self._synth_q.put((jid, text, spk, spk_conf, lang, t_recv,
                                   speed, target_wall, seg))
                self._emit_synth_state()
            elif cmd == 'cancel':
                # 🔴🔴🔴 APP-028②：**cancel 的语义已变**。
                #   旧语义：主进程因**积压超限**丢句 ⇒ 通知 worker 别播这句。
                #   ⇒ **该路径已整段删除**（见 `tts_service._update_backlog`）
                #      ⇒ 主进程**不再**因积压下发 cancel。
                #   新语义：**用户主动停止 / 切换会话** ⇒ 整句摘除。
                #   🔴 **关键**：「中止已写入句子」的路径（APP-028 明文要删）
                #      在这里被**替换**为「**把整句从队列里摘掉**」
                #      ⇒ 不是「播到一半切断」，而是「这一句**根本没播**」。
                jid = msg.get('id')
                with self._cancel_lock:
                    self._cancelled.add(jid)
                # 🔴 APP-028②：**整句摘除**（已入队的那部分也不播了）
                removed = 0
                try:
                    if self.player is not None and self.player.ring is not None:
                        removed = self.player.ring.drop_jid(jid)
                except Exception:
                    removed = 0
                # 🔴🔴🔴 APP-027④：cancel 把句子标记为丢弃。
                #   ⇒ 若是**还在 FIFO 里排队**（还没开始合成）的句子
                #      ⇒ 直接把它从队列状态里摘掉（否则主进程一直以为
                #      它还在排队 ⇒ 积压高估）。
                #   ⇒ 若是**正在合成**的 ⇒ 由 `synth()` 内部的逐块检查处理。
                with self._synth_state_lock:
                    try:
                        self._synth_queue_ids.remove(jid)
                    except ValueError:
                        pass
                    self._synth_queue_est.pop(jid, None)
                    self._synth_text.pop(jid, None)
                self._emit_synth_state()
                log(f'[tts_worker] 收到丢弃指令 id={jid}'
                    f'（已从队列摘除 {removed} 样本）')
                emit({'kind': 'dropped', 'id': jid, 'count': 1})
            elif cmd == 'spk_update':
                # 🔴🔴🔳 APP-029：**说话人晚到 ⇒ 补发更新** ⇒ **现在真的生效**
                #   APP-029 明文：「定稿事件先按原样发出；另外增加
                #   spk_update(id, spk, spk_conf) 事件，用来更新字幕标签，
                #   以及**还没开始合成**的那几句的音色。
                #   **已经开始合成的句子不改。**」
                # 🔴🔴🔳 APP-067 ①(b)：旧实现**只打日志** ⇒ 标签晚到就永远用不上。
                #   ⇒ 现在：存进 `_spk_bind[seg]` ⇒ **出队（合成）那一刻**解析。
                #   ⚠️ 用 `seg` 而非 `id` 作键：**顺序无关**
                #   ⇒ 「标签在提交之后、合成之前」到 ⇒ 也能用上。
                #   ⚠️ `id` 形参保留（APP-029 的原始契约）⇒ 老调用方不报错。
                _jid = msg.get('id')
                _spk = msg.get('spk')
                _spk_conf = msg.get('spk_conf')
                _seg = msg.get('seg')
                try:
                    _seg = int(_seg) if _seg is not None else None
                except Exception:
                    _seg = None
                if _seg is not None and _spk:
                    with self._spk_bind_lock:
                        self._spk_bind[_seg] = (str(_spk), _spk_conf)
                    log('[tts_worker] spk_update：第 %s 段 ⇒ 说话人 %s'
                        '（合成时按 seg 解析）' % (_seg, _spk))
                else:
                    log('[tts_worker] 收到 spk_update id=%s spk=%s conf=%s'
                        '（无 seg ⇒ 仅记录）' % (_jid, _spk, _spk_conf))
            elif cmd == 'clear_queue':
                # 🔴🔴🔴 APP-028②：**用户手动停止 / 切换会话时清空队列**。
                #   APP-028 明文：「用户手动停止或切换会话时才清空队列」
                #   ⇒ 这是**唯一**允许清空队列的入口。
                #   🔴 顺带把「已取消」的标记清掉（下一轮会话是新的一句）
                #      ⇒ 否则新一轮的 jid 撞上旧标记会被误丢。
                n = 0
                try:
                    if self.player is not None and self.player.ring is not None:
                        n = self.player.ring.clear()
                except Exception:
                    n = 0
                with self._cancel_lock:
                    self._cancelled.clear()
                self._emit_synth_state()
                log(f'[tts_worker] 队列已清空（{n} 样本）')
                emit({'kind': 'queue_cleared', 'removed_samples': int(n)})
            elif cmd == 'clone':
                # 克隆说话人：更新最近 ≥3 s 的 16 kHz PCM 的条件
                try:
                    import base64
                    import numpy as np
                    pcm = np.frombuffer(base64.b64decode(msg.get('pcm', '')),
                                        dtype=np.float32)
                    self._update_clone(pcm)
                except Exception as e:
                    log(f'[tts_worker] 克隆更新失败：{e}')
            elif cmd == 'spk_voice':
                # 🔴🔴🔴 APP-039/040：**登记某个 spk 的音色**（按句绑定用）
                #   ⇒ 主进程算好这个 spk 的 x-vector（用它**自己**的干净语音）
                #     ⇒ 发给 worker 存起来 ⇒ 后续**按句**选用。
                #   ⚠️ **与 `clone` 的区别**：`clone` 改的是「**当前全局**音色」
                #     （旧滑动窗口路线）⇒ 本命令**不**改全局音色
                #     ⇒ 只往「spk → 音色」表里加一条 ⇒ **切换是一次性的**。
                #   ⚠️ **不落盘**（只在本进程内存里）。
                try:
                    self._register_spk_voice(msg)
                except Exception as e:
                    log(f'[tts_worker] 说话人音色登记失败：{e}')
            elif cmd == 'spk_voice_seg':
                # 🔴🔴🔳 APP-089 §2c-1：**self_ref**（这句自己的音频 ⇒ 本句专属音色）
                #   ⇒ 主进程把**这句自己的 PCM**（≥ 1.5 s）发来
                #     ⇒ worker 用**自己的** speaker encoder 算 x-vector
                #     ⇒ 存进 `_seg_voice[seg]`（**不进共享 spk 表**）
                #     ⇒ 该句所属说话人**还没登记音色**时用这个 ⇒ **从第一句就克隆**。
                #   ⚠️ **不落盘**（只在本进程内存里）。
                try:
                    self._register_seg_voice(msg)
                except Exception as e:
                    log(f'[tts_worker] self_ref 登记失败：{e}')
            elif cmd == 'spk_voice_drop':
                # 🔴 APP-039：**会话结束清空**说话人音色表（隐私）
                # 🔴🔴🔳 APP-089 §2b：**连 `_spk_bind`（晚到标签绑定表）一起清**
                #   ⇒ 否则**跨会话残留**（reviewer 明写「必须修」）：
                #     新会话里 seg 号从 0 重新数 ⇒ 旧会话的 seg→spk 绑定
                #     会被**新会话的同号 seg 命中** ⇒ 用错音色。
                try:
                    with self._spk_voice_lock:
                        self._spk_voices.clear()
                        self._seg_voice.clear()
                    with self._spk_bind_lock:
                        self._spk_bind.clear()
                    log('[tts_worker] 说话人音色表已清空（会话结束）')
                except Exception as e:
                    log(f'[tts_worker] 清空说话人音色表失败：{e}')
            elif cmd == 'test_tone':
                # 🔴 APP-021④：**测试声音**（1 s 440 Hz 正弦波，走同一个 Player）
                #   ⇒ 把「播放链路」与「TTS 合成」彻底拆开：
                #     听得到 ⇒ 播放链路 OK；听不到 ⇒ 设备/音量/系统问题。
                th = threading.Thread(target=self._do_test_tone, daemon=True)
                th.start()
            elif cmd == 'telemetry':
                # 🔴 APP-021②：拉一次播放器遥测（不含模型）
                try:
                    tel = (self.player.telemetry() if self.player is not None
                           else {'error': '播放器不可用'})
                except Exception as e:
                    tel = {'error': '%s: %s' % (type(e).__name__, e)}
                emit({'kind': 'telemetry', 'telemetry': tel,
                      'id': msg.get('id')})
            elif cmd == 'set_dump_dir':
                # 🔴 APP-021⑥：**运行时**开关逐句 wav 落盘
                #   （worker 已经在跑，不能只靠启动参数 ⇒ 对话框勾选框要用）
                d = msg.get('dir') or None
                self.dump_dir = d
                log(f'[tts_worker] 逐句 wav 落盘目录：{d or "（关闭）"}')
                emit({'kind': 'dump_dir', 'dir': d})
            elif cmd == 'set_out_device':
                # 🔴🔴🔴 APP-116 §1：**运行中切输出设备** ⇒ 重开播放流。
                #   ⇒ 用户在 GUI 下拉里换设备 ⇒ **立即生效**（不重启 worker、
                #     不重新加载模型、不丢在途句子）。
                self._set_out_device(msg.get('device') or None)

        # 🔴🔴🔴 APP-165 §1：stdin EOF / quit 后的**有界收尾**。
        #   旧实现直接 `self._stop.set()` ⇒ 冷编译期间的排队句既没合成、
        #   也没计入 dropped/failed（reviewer 实测 60 s 臂丢 21 句）。
        #   现在：先等模型就绪（有上限），再排空合成队列（有上限），
        #   超时仍未合成的句 emit `dropped` ⇒ 主进程计入账本、rc≠0。
        try:
            import app165_finalize as _af
            _t0 = time.perf_counter()
            _waited, _ready, _np = _af.wait_ready_bounded(
                lambda: ('ready' if getattr(self, '_model_ready', False) else ''),
                lambda: self._synth_q.qsize(),
                float(getattr(self, '_eof_ready_timeout', 600.0)))
            log('[tts_worker] APP-165 §1 EOF 等就绪 %.1fs ready=%s 队列=%d'
                % (_waited, _ready, _np))
            if _np:
                # 排空窗口：从现在起最多 cap 秒让合成线程消费队列
                _cap = float(getattr(self, '_eof_drain_cap', 300.0))
                _deadline = time.perf_counter() + _cap
                while self._synth_q.qsize() > 0 and time.perf_counter() < _deadline:
                    time.sleep(0.1)
                _left = self._synth_q.qsize()
                if _left:
                    self._eof_lost = int(_left)
                    # 逐句 emit dropped ⇒ 主进程 tts_service 计入 n_dropped
                    for _ in range(_left):
                        emit({'kind': 'dropped',
                              'reason': 'APP-165 §1：EOF 收尾超时未合成',
                              'id': None})
                    log('[tts_worker] 🔴 APP-165 §1 EOF 排空超时：'
                        '丢弃 %d 句（rc≠0）' % _left)
        except Exception as e:
            log('[tts_worker] APP-165 §1 EOF 收尾异常（忽略）：%r' % (e,))
        self._stop.set()
        # 🔴🔴🔴 APP-028②：**叫停播放看门狗线程**（否则它会一直阻塞在
        #   `wait_consumed` 里 ⇒ 进程退不干净）。
        try:
            self._played_q.put_nowait(None)
        except Exception:
            pass
        if self.player is not None:
            self.player.close()
        # 🔴🔴 APP-027⑤：**删除克隆临时文件**（隐私：会话结束即清）
        self._cleanup_clone_files()
        # 落盘模式：把时间轴混成 wav（C-101 P4 第 6 条）
        self._flush_timeline()
        # 逐句记录收尾（补写完整文件，崩溃也能靠增量行保留已完成部分）
        if self._jsonl_path and self._jsonl_rows:
            try:
                with open(self._jsonl_path, 'w', encoding='utf-8') as f:
                    for r in self._jsonl_rows:
                        f.write(json.dumps(r, ensure_ascii=False) + '\n')
            except Exception as e:
                log(f'[tts_worker] jsonl 收尾失败：{e}')

    def _safe_load(self):
        try:
            self.load()
        except Exception as e:
            import traceback
            log('[tts_worker] 加载失败：' + traceback.format_exc())
            emit({'kind': 'error', 'message': f'模型加载失败：{e}'})

    def _do_test_tone(self):
        """执行「测试声音」（APP-021④）。

        ⚠️ **必须在模型 ready 之后才有意义**（播放流是模型加载时按采样率
        重建的）⇒ 没 ready 时也要能测（用当前 player）。
        """
        try:
            if self.player is None:
                emit({'kind': 'test_tone', 'ok': False,
                      'message': '播放器不可用（没有可用的输出设备）'})
                return
            before = self.player.telemetry()
            ok, diag = self.player.test_tone()
            after = self.player.telemetry()
            tel = dict(after)
            tel['cb_delta'] = after.get('n_cb', 0) - before.get('n_cb', 0)
            tel['read_delta'] = (after.get('n_read', 0)
                                 - before.get('n_read', 0))
            log('[tts_worker] 测试声音：%s' % diag)
            emit({'kind': 'test_tone', 'ok': bool(ok),
                  'message': diag, 'telemetry': tel})
        except Exception as e:
            import traceback
            log('[tts_worker] 测试声音失败：' + traceback.format_exc())
            emit({'kind': 'test_tone', 'ok': False,
                  'message': f'{type(e).__name__}: {e}'})

    # -- 🔴🔴🔴 APP-027⑤：**克隆当前说话人**（真正接入）----------------
    def _update_clone(self, pcm):
        """🔴🔴🔴 APP-027⑤：用最近的 16 kHz PCM 更新**克隆音色**。

        🔴🔴 **三条硬约束**（APP-027 明文）：

        ① **不落盘**：x-vector / 参考音频 **只在内存里**
           ⇒ **绝不**写 `voices/clone_C.npz`
           ⇒ **绝不**写 `tts_speakers/`
           （隐私：APP-022「共用约定」；打包闸门也会拦这两个）
        ② **更新失败要显式写日志 + 回落预设 A**
           ⇒ 绝不静默（§42 的教训：静默回落 ⇒ 用户以为在用克隆音色）
        ③ **下一句起生效**（不改已排队的句子）

        🔴 **两条路线**（按后端分）：
        - **BabelVox（NPU / GPU.0）**：用 `tts_engine.speaker_embedding()`
          把 PCM 写成 x-vector `(1, 1024)` ⇒ 换 `self.speaker_embed`
          ⇒ 下一句走 `speaker_embed` 路线。
        - **CUDA 边车**：把 PCM 存成**内存里的临时 wav**
          ⇒ 用 `set_ref` 命令把路径告诉边车 ⇒ 边车用
          `generate_voice_clone_streaming(ref_audio=...)` 合成。
          ⇒ ⚠️ 库只接受**路径** ⇒ 必须落一个临时文件
          ⇒ **会话结束即删除**（本模块 `close()` 里删）。
        """
        import numpy as np

        pcm = np.asarray(pcm, dtype=np.float32).reshape(-1)
        if len(pcm) < 16000 * 3:      # 至少 3 s
            log('[tts_worker] 🔴 克隆源语音不足 3 s ⇒ 仍用预设 A')
            return False
        pcm = pcm[-16000 * 10:]        # 最多留 10 s
        dur_s = len(pcm) / 16000.0

        # ── 路线 1：BabelVox（NPU / GPU.0）—— x-vector ──────────────
        eng = self.engine
        if eng is not None and not getattr(eng, 'USES_REF_AUDIO', False):
            try:
                import tts_engine
                # 🔴🔴🔴 APP-045①：**纯内存**提取 embedding（**不落盘**）。
                #   旧实现必须先写 `%TEMP%\confucius4_clone\clone_*.wav`
                #   （babelvox 的 `extract_speaker_embedding` 只接受路径）
                #   ⇒ **用户声纹明文落盘** ⇒ 违反「克隆只放内存」。
                #   ⇒ 现在把 numpy 数组直接送 speaker encoder。
                spk = tts_engine.speaker_embedding_from_pcm(
                    eng, pcm, sr=16000, on_log=log)
                if spk is None:
                    raise RuntimeError('speaker_embedding_from_pcm 返回 None')
                self.speaker_embed = spk
                self.speaker_name = None
                self._clone_embed = spk
                self._clone_audio_s = dur_s
                self._clone_updated_at = time.time()
                self._clone_active = True
                # 🔴🔴🔴 APP-027 V3：**记下路线**（逐句遥测要能区分）
                self._clone_mode = 'xvector'
                log('[tts_worker] ✅ 克隆音色已更新（BabelVox x-vector，%.1f s）'
                    % dur_s)
                emit({'kind': 'clone', 'ok': True, 'dur_s': round(dur_s, 2),
                      'updated_at': self._clone_updated_at,
                      'mode': 'xvector'})
                return True
            except Exception as e:
                log(f'[tts_worker] 🔴 克隆音色更新失败（BabelVox）：{e}')
                self._fallback_to_preset('BabelVox')
                emit({'kind': 'clone', 'ok': False,
                      'message': '克隆更新失败：%s' % e,
                      'updated_at': self._clone_updated_at})
                return False

        # ── 路线 2：CUDA 边车 —— 换参考音频 ────────────────────────
        # 🔴🔴🔴 APP-045①：**这条路线仍需落临时文件**（边车库只接受路径），
        #   但 **交付包内无 torch / 无 faster_qwen3_tts**
        #   ⇒ 客户机上**根本不可达** ⇒ 用户实测走的是上面的 BabelVox 路线
        #   ⇒ **用户反馈的「落盘」已在主路径消除**。
        #   ⚠️ 若将来把 torch 打进包，**必须**同步把这条路径改成内存传输。
        if eng is not None and getattr(eng, 'USES_REF_AUDIO', False):
            try:
                tmp = self._clone_tmp_wav(pcm)
                ok = eng.set_ref_audio(tmp)
                if not ok:
                    raise RuntimeError('边车拒绝 set_ref')
                # 🔴🔴 APP-027⑤：**切换参考音频后删掉旧的临时 wav**
                #   ⇒ 旧的边车已不再引用它 ⇒ 可以安全删
                #   （⚠️ 只在 set_ref 成功后才删 ⇒ 失败时旧 ref 仍在用）
                old_ref = self._clone_ref_path
                self._clone_ref_path = tmp
                if old_ref and old_ref != tmp:
                    self._safe_unlink(old_ref)
                    try:
                        self._clone_tmp_paths.remove(old_ref)
                    except ValueError:
                        pass
                self._clone_audio_s = dur_s
                self._clone_updated_at = time.time()
                self._clone_active = True
                # 🔴🔴🔴 APP-027 V3：**记下路线**（逐句遥测要能区分）
                self._clone_mode = 'ref_audio'
                log('[tts_worker] ✅ 克隆音色已更新（CUDA 边车 ref_audio，%.1f s）'
                    % dur_s)
                emit({'kind': 'clone', 'ok': True, 'dur_s': round(dur_s, 2),
                      'updated_at': self._clone_updated_at,
                      'mode': 'ref_audio'})
                return True
            except Exception as e:
                log(f'[tts_worker] 🔴 克隆音色更新失败（CUDA 边车）：{e}')
                self._fallback_to_preset('CUDA 边车')
                emit({'kind': 'clone', 'ok': False,
                      'message': '克隆更新失败：%s' % e,
                      'updated_at': self._clone_updated_at})
                return False

        log('[tts_worker] ⚠️ 没有可用引擎 ⇒ 克隆无法生效（仍用预设 A）')
        return False

    def _flush_pending_spk_voice(self):
        """🔴🔴🔳 APP-067 ①(a)：**补登记**「加载期间排队」的 spk 音色。

        🔴 **调用时机**：`load()` 成功之后（`self._voice_ready = True` 之后）。
        🔴 **逐条重试** ⇒ 每条都会走到「真的算 x-vector + emit 回执」那段
        ⇒ 主进程照常收到 `ok=True` ⇒ `mark_embedded` ⇒ 该 spk 有音色了。
        ⚠️ **不吞异常**：单条失败只记日志 ⇒ 不影响其它条。
        """
        with self._pending_spk_lock:
            pend = list(self._pending_spk_voice)
            self._pending_spk_voice = []
        if not pend:
            return
        log('[tts_worker] ♻️ 补登记排队的 spk 音色：%d 条' % len(pend))
        for m in pend:
            try:
                # 🔴🔴🔳 APP-089 §2c-1：区分 **self_ref**（按 seg）与普通 spk 登记
                if m.get('_seg_voice'):
                    self._register_seg_voice(m)
                else:
                    self._register_spk_voice(m)
            except Exception as e:
                log('[tts_worker] 🔴 补登记 spk 音色失败：%s' % e)

    def _register_spk_voice(self, msg):
        """🔴🔴🔴 APP-039/040：**登记「某个 spk 的音色」**（按句绑定用）。

        ## 命令体

        ```json
        {"cmd": "spk_voice", "spk": "S2", "pcm": "<base64 float32 16k>"}
        ```

        🔴 **只接受 PCM**（不直接传向量）⇒ 向量由 **worker 自己的
        speaker encoder** 算 ⇒ **保证是「TTS 自己的 x-vector」**
        （ASR-026/§50 铁律：wespeaker 的向量只用于 ASR 内部聚类）。
        ⇒ **主进程不必也不应该把 ASR 的嵌入向量传过来**。

        🔴 **不落盘**：算完只存在 `self._spk_voices`（内存）⇒
        会话结束由 `spk_voice_drop` 清空。

        ⚠️ **失败不静默**：算不出来 ⇒ 记日志 + **不改**该 spk 的既有音色
        ⇒ 后续该 spk 的句子回落预设 A（**不用别人冒充**）。
        """
        import numpy as np

        spk = str(msg.get('spk') or '').strip()
        if not spk:
            log('[tts_worker] 🔴 spk_voice 命令缺少 spk ⇒ 忽略')
            return False
        try:
            import base64
            pcm = np.frombuffer(base64.b64decode(msg.get('pcm', '')),
                                dtype=np.float32)
        except Exception as e:
            log(f'[tts_worker] 🔴 spk_voice 的 PCM 解码失败（{e}）⇒ 忽略')
            return False
        if pcm.size < 16000:      # 至少 0.1 s
            log('[tts_worker] 🔴 spk_voice 的 PCM 太短 ⇒ 忽略')
            return False

        eng = self.engine
        if eng is None or not self._voice_ready:
            # 🔴🔴🔳 APP-067 ①(a)：**模型还在加载 ⇒ 排队，不丢**。
            #   BRIEF 明文：「加载期间不丢」⇒ 等加载完成后**补登记**。
            #   ⚠️ 旧实现：直接 `return False` ⇒ **不 emit 回执**
            #   ⇒ 主进程 `_spk_voice_sent` 里 `(spk, False)` **永久滞留**
            #   ⇒ 该 spk **再也拿不到音色**（实测：S1 全程 0 条「已登记音色」）。
            with self._pending_spk_lock:
                self._pending_spk_voice.append(dict(msg))
            log('[tts_worker] ⏳ 模型加载中 ⇒ spk 音色登记**排队**'
                '（加载完成后补登记）：%s' % spk)
            return True

        # ── BabelVox 路线：x-vector ────────────────────────────
        if not getattr(eng, 'USES_REF_AUDIO', False):
            try:
                import tts_engine
                # 🔴🔴🔴 APP-045①：**纯内存**（不落盘）—— 这正是用户反馈的
                #   「follow_speaker 每隔约 20 s 写一个 clone_*.wav」的那条路。
                vec = tts_engine.speaker_embedding_from_pcm(
                    eng, pcm, sr=16000, on_log=log)
                if vec is None:
                    raise RuntimeError('speaker_embedding_from_pcm 返回 None')
                with self._spk_voice_lock:
                    self._spk_voices[spk] = dict(vec=vec, ref_path=None)
                # 🔴🔴🔳 **APP-093 §3.5**：**诊断用**的 x-vector 落盘
                #   （APP-093 要「输出 x-vector 和 truth.json 里三个人的
                #   参考比余弦」⇒ 必须能拿到**实际使用的**向量）
                #   ⇒ 只在 `LIVECAP_DUMP_SPK_VEC` 目录被设置时写盘；
                #   **默认不写** ⇒ 交付行为与隐私口径（APP-039「只放内存」）不变。
                try:
                    _d = os.environ.get('LIVECAP_DUMP_SPK_VEC', '').strip()
                    if _d:
                        import numpy as _np   # 🔴 本模块的 numpy 都是局部 import
                        os.makedirs(_d, exist_ok=True)
                        _p = os.path.join(_d, 'spkvoice_%s.npy' % spk)
                        _np.save(_p, _np.asarray(vec, dtype=_np.float32))
                        log('[tts_worker] [diag] x-vector 已落盘：%s' % _p)
                except Exception as e:
                    log('[tts_worker] [diag] x-vector 落盘失败（不影响主流程）：%s' % e)
                log(f'[tts_worker] ✅ 说话人 {spk} 的音色已登记'
                    f'（x-vector，{pcm.size / 16000.0:.1f} s）')
                emit({'kind': 'spk_voice', 'spk': spk, 'ok': True,
                      'dur_s': round(pcm.size / 16000.0, 2)})
                return True
            except Exception as e:
                log(f'[tts_worker] 🔴 说话人 {spk} 的音色登记失败：{e}')
                emit({'kind': 'spk_voice', 'spk': spk, 'ok': False,
                      'message': str(e)})
                return False

        # ── CUDA 边车路线：参考音频路径 ─────────────────────────
        # 🔴🔴🔴 APP-045①：同上 —— **仅边车路线**需落临时文件；
        #   **交付包内无 torch ⇒ 客户机不可达** ⇒ 用户反馈的落盘已消除。
        try:
            tmp = self._clone_tmp_wav(pcm)
            with self._spk_voice_lock:
                old = self._spk_voices.get(spk)
                self._spk_voices[spk] = dict(vec=None, ref_path=tmp)
            if old and old.get('ref_path') and old['ref_path'] != tmp:
                self._safe_unlink(old['ref_path'])
                try:
                    self._clone_tmp_paths.remove(old['ref_path'])
                except ValueError:
                    pass
            log(f'[tts_worker] ✅ 说话人 {spk} 的音色已登记'
                f'（ref_audio，{pcm.size / 16000.0:.1f} s）')
            emit({'kind': 'spk_voice', 'spk': spk, 'ok': True,
                  'dur_s': round(pcm.size / 16000.0, 2)})
            return True
        except Exception as e:
            log(f'[tts_worker] 🔴 说话人 {spk} 的音色登记失败：{e}')
            emit({'kind': 'spk_voice', 'spk': spk, 'ok': False,
                  'message': str(e)})
            return False

    def _register_seg_voice(self, msg):
        """🔴🔴🔳 APP-089 §2c-1：**self_ref**（本句自己的音频 ⇒ 本句专属 x-vector）。

        ## 命令体
        ```json
        {"cmd": "spk_voice_seg", "seg": 12, "pcm": "<base64 float32 16k>"}
        ```

        🔴 **为什么需要**（EXT v0.3.2 行为，reviewer 要求移植）：
        句子所属说话人**还没有登记音色**时，EXT 不用预设 A、也不用别人的音色，
        而是**直接用这句自己的音频**提 x-vector ⇒ **从第一句就开始克隆**。

        🔴 **向量必须由 worker 自己的 encoder 算**（ASR-026/§50 铁律：
        wespeaker 的向量只用于 ASR 内部聚类 ⇒ TTS 必须用自己的）。

        🔴 **只在本句用**：存进 `_seg_voice[seg]`（**不进** `_spk_voices`
        共享表）⇒ **绝不串到别的句子上**（不引入 APP-071 那类串音）。

        ⚠️ **失败不静默**：算不出来 ⇒ 记日志 + 不登记 ⇒ 该句回落预设 A。
        """
        import numpy as np

        seg = msg.get('seg')
        try:
            seg = int(seg) if seg is not None else None
        except Exception:
            seg = None
        if seg is None:
            log('[tts_worker] 🔴 spk_voice_seg 命令缺少 seg ⇒ 忽略')
            return False
        try:
            import base64
            pcm = np.frombuffer(base64.b64decode(msg.get('pcm', '')),
                                dtype=np.float32)
        except Exception as e:
            log(f'[tts_worker] 🔴 spk_voice_seg 的 PCM 解码失败（{e}）⇒ 忽略')
            return False
        # 🔴 门槛：≥ 1.5 s（SELF_REF_MIN_S）⇒ 太短提不出可靠 x-vector
        if pcm.size < int(1.5 * 16000):
            log('[tts_worker] 🔴 spk_voice_seg 的 PCM 太短（<1.5 s）⇒ 忽略')
            return False

        eng = self.engine
        if eng is None or not self._voice_ready:
            # 🔴 加载中 ⇒ 排队（不丢）：模型就绪后补登记。
            with self._pending_spk_lock:
                self._pending_spk_voice.append(dict(msg, _seg_voice=True))
            log('[tts_worker] ⏳ 模型加载中 ⇒ self_ref 登记**排队**（seg=%s）' % seg)
            return True

        try:
            import tts_engine
            vec = tts_engine.speaker_embedding_from_pcm(
                eng, pcm, sr=16000, on_log=log)
            if vec is None:
                raise RuntimeError('speaker_embedding_from_pcm 返回 None')
            with self._spk_voice_lock:
                self._seg_voice[seg] = dict(vec=vec, ref_path=None)
            log(f'[tts_worker] ✅ self_ref 已登记（seg={seg}，'
                f'x-vector，{pcm.size / 16000.0:.1f} s）')
            emit({'kind': 'spk_voice_seg', 'seg': seg, 'ok': True,
                  'dur_s': round(pcm.size / 16000.0, 2)})
            return True
        except Exception as e:
            log(f'[tts_worker] 🔴 self_ref 登记失败（seg={seg}）：{e}')
            emit({'kind': 'spk_voice_seg', 'seg': seg, 'ok': False,
                  'message': str(e)})
            return False

    def _apply_spk_voice(self, spk):
        """🔴🔴🔴 APP-039/040：**把本句的音色切成「这句的 spk」**。

        🔴 **切换是一次性的**（APP-039「切换是一次性的：spk 变了，下一句直接用
        新说话人的向量，不插值、不渐变」）⇒ 这里**直接换**，
        **没有任何平滑 / 插值 / EMA**。

        ⚠️ **该 spk 没有登记音色** ⇒ 回落**预设 A**
        ⇒ **绝不用上一个人的声音冒充新的人**（APP-040②）。

        返回：实际使用的音色来源（`'clone'` / `'preset'`）。
        """
        if not spk:
            self._last_voice_spk = None
            self._last_voice_kind = 'preset'
            return 'preset'
        with self._spk_voice_lock:
            row = self._spk_voices.get(str(spk))
        if row is None:
            # 🔴 没有这个 spk 的音色 ⇒ 预设 A（**不冒充**）
            self._last_voice_spk = None
            self._last_voice_kind = 'preset'
            # 🔴🔴🔴 §130：CUDA 路线**必须换回预设 A 的参考音频**
            #   ⇒ 否则边车里仍是上一个说话人的克隆音频 ⇒ **串音**
            #   ⇒ 且遥测写 `voice_kind='preset'` 与实际不符 ⇒ 矛盾字段。
            #   （BabelVox 路线**不受影响** ⇒ 下面照旧换回预设向量。）
            self._fallback_to_preset_ref_cuda('spk 未登记音色')
            self.speaker_embed = self._preset_embed
            self.speaker_name = self._preset_name
            if getattr(self.engine, 'USES_REF_AUDIO', False):
                # 🔴 CUDA 路线：`speaker_embed` 恒为 None、`speaker_name` 保持 'A'
                self.speaker_embed = None
                self.speaker_name = self._preset_name or 'A'
            return 'preset'
        vec = row.get('vec')
        ref = row.get('ref_path')
        eng = self.engine
        if eng is not None and getattr(eng, 'USES_REF_AUDIO', False):
            if not ref:
                self._last_voice_spk = None
                self._last_voice_kind = 'preset'
                # 🔴🔴🔴 §130：同上 ⇒ 回落预设时**换回预设参考音频**
                self._fallback_to_preset_ref_cuda('该 spk 没有参考音频')
                return 'preset'
            try:
                eng.set_ref_audio(ref)
            except Exception as e:
                log(f'[tts_worker] 🔴 切换到 {spk} 的参考音频失败：{e}')
                self._last_voice_spk = None
                self._last_voice_kind = 'preset'
                # 🔴🔴🔴 §130：切换失败 ⇒ 边车里可能还是**上一个**说话人的音频
                #   ⇒ 必须换回预设 A 的参考音频 ⇒ 否则**串音**
                self._fallback_to_preset_ref_cuda('切换参考音频失败')
                return 'preset'
        else:
            if vec is None:
                self._last_voice_spk = None
                self._last_voice_kind = 'preset'
                return 'preset'
            self.speaker_embed = vec
            self.speaker_name = None
        self._last_voice_spk = str(spk)
        self._last_voice_kind = 'clone'
        return 'clone'

    def _apply_self_ref_voice(self) -> bool:
        """🔴🔴🔳 APP-089 §2c-1：**self_ref** —— 用**这句自己的音频**当音色。

        ## 什么时候用
        句子所属说话人**还没有登记音色**时（EXT v0.3.2 的行为，reviewer 要求移植）：
        不用预设 A、也不用别人的音色 ⇒ **从第一句就开始克隆**。

        🔴 **只在本句用**：`_seg_voice[seg]` 是**按句**存的
        ⇒ **绝不串到别的句子上**（不引入 APP-071 那类串音）。

        🔴 **返回值**：`True` = 本句已用上 self_ref（调用方**不要**再回落）；
        `False` = 没有 self_ref（调用方按原逻辑走：沿用上一句 / 回落预设 A）。

        ⚠️ **只对 BabelVox 路线有效**（CUDA 边车路线没有 x-vector
        ⇒ self_ref 提不出向量 ⇒ 返回 False ⇒ 行为不变）。
        """
        seg = getattr(self, '_cur_seg', None)
        if seg is None:
            return False
        try:
            with self._spk_voice_lock:
                row = self._seg_voice.get(int(seg))
        except Exception:
            return False
        if not row:
            return False
        vec = row.get('vec')
        if vec is None:
            return False
        # 🔴🔴🔳 遥测：**记下本句用的是 self_ref**（机器可检）
        self._last_voice_spk = None
        self._last_voice_kind = 'clone'
        self._voice_self_ref = True
        self.speaker_embed = vec
        self.speaker_name = None
        return True

    def _log_keep_clone(self):
        """🔴 §101：**保留全局克隆音色**时的一致日志（语义 ②）。

        ⚠️ **为什么必须有日志**：APP-027⑤ 的教训是「用户以为在用预设 A，
        其实一直在克隆」⇒ 必须**显式**写出来，不留暗改。
        """
        if self._clone_active:
            self._last_voice_kind = 'clone'
        else:
            self._last_voice_kind = 'preset'
        log('[tts_worker] spk=None 且处于「跟随说话人（克隆）」模式 '
            '⇒ 保留当前全局克隆音色（clone_active=%s）'
            % (self._clone_active,))

    def _fallback_to_preset_ref_cuda(self, why: str = '') -> None:
        """🔴🔴🔴 §130：**CUDA 路线的「回落预设 A」统一出口**。

        🔴 **为什么必须有这个共用出口**（§130 实测出的真缺陷）：
          CUDA 路线（`USES_REF_AUDIO`）**没有 x-vector** ⇒ `speaker_embed` 恒为 None
          ⇒ 真正决定「播谁的音色」的是**边车里的参考音频**。
          ⇒ **只改 `speaker_embed`/`speaker_name` 是不够的**：边车里**仍然是上一个
          说话人的克隆参考音频** ⇒ 实播**串音**（听到的是上一个人的声音），
          且逐句遥测写 `voice_kind='preset'` **与实际不符** ⇒ **矛盾字段**。

        🔴 **改前的两条「回落预设」出口行为不一致**：
          - `_fallback_to_preset()` 的 CUDA 分支 ⇒ **有** `eng.set_ref_audio(ref)`
          - `_apply_spk_voice()` 的 `row is None` 分支 ⇒ **没有**（本轮修的就是它）
          ⇒ 现在**两条都收敛到这里** ⇒ 以后再漏就会很明显。

        ⚠️ **不改变任何既有语义**：
          - 只在 CUDA 路线（`USES_REF_AUDIO`）下生效
          - **不清空 `speaker_name`**（清了就报「没有可用的音色」⇒ APP-061① 回归）
          - BabelVox 路线**完全不受影响**（`_apply_spk_voice` 的 else 分支原样保留）
        """
        eng = self.engine
        if eng is None or not getattr(eng, 'USES_REF_AUDIO', False):
            return
        # 🔴 CUDA 路线：音色名保持 'A'（**不能**清空 ⇒ 见 APP-061①）
        self.speaker_embed = None
        self.speaker_name = self._preset_name or 'A'
        ref = self._preset_ref_path
        if not ref:
            log('[tts_worker] 🔴 回落预设 A：CUDA 边车没有预设参考音频')
            return
        try:
            eng.set_ref_audio(ref)
            log('[tts_worker] 🔴 ⇒ 已回落预设 A（已换回参考音频）'
                + (f'（原因：{why}）' if why else ''))
        except Exception as e:
            log('[tts_worker] 🔴 回落预设 A 时换参考音频失败：%s' % e)

    def _has_ref_audio(self) -> bool:
        """🔴🔴🔴 APP-061①：CUDA 边车当前**有没有可用的参考音频**。

        🔴 **为什么必须有这个判据**：CUDA 后端（`USES_REF_AUDIO`）**没有 x-vector**
          ⇒ `self.speaker_embed` **恒为 None**
          ⇒ 不能用「有没有 embed」判「有没有音色」（那是 BabelVox 路线专用）
          ⇒ 必须查**参考音频路径**（预设 A 的 wav 或克隆的临时 wav）。

        ⚠️ **三态**：`False` = 确实没有 ⇒ 报「没有可用的音色」；
          `True` = 有 ⇒ 允许合成。
        """
        eng = self.engine
        if eng is None:
            return False
        for p in (getattr(eng, 'ref_audio', None),
                  self._preset_ref_path,
                  getattr(self, '_clone_ref_path', None)):
            if not p:
                continue
            try:
                if os.path.isfile(str(p)):
                    return True
            except Exception:
                continue
        return False

    def _has_clone_voice(self) -> bool:
        """🔴🔴🔴 APP-061⑤c：当前**是否已经有可用的克隆音色**。

        🔴 **判据**（两个来源）：
          - `_clone_active`：全局克隆（`follow_speaker`）**已生效**；
          - `_last_voice_kind == 'clone'`：上一句用的是某个 spk 的克隆音色。
        ⇒ 两者都否 ⇒ **还没有任何克隆** ⇒ 未标æ³¨的句子才回落预设 A。
        """
        return bool(self._clone_active) or self._last_voice_kind == 'clone'

    def _log_keep_last_clone(self):
        """🔴🔴🔴 APP-061⑤c：**沿用上一句的克隆音色**（说话人标签晚到）。

        🔴 **必须打日志**：用户要能看见「这句用了上一个说话人的克隆音色」
          ⇒ 否则「男声被女声播出」这类问题**无法定位**。
        🔴 日志关键词固定为 `spk_pending⇒keep_last`（reviewer 原文要求）。
        """
        self._last_voice_spk = None
        self._last_voice_kind = 'clone'
        # 🔴🔴🔳 APP-086(2)：**此句沿用了上一句的克隆音色**
        #   ⇒ 逐句遥测写 `voice_inherited=true`
        #   ⇒ reviewer 可以机检判「是否仍在沿用上一句音色」。
        self._voice_inherited = True
        log('[tts_worker] spk_pending⇒keep_last'
            '（说话人标签未到，沿用上一句的克隆音色）')

    def _fallback_to_preset(self, why: str = ''):
        """🔴🔴🔴 APP-027⑤：**显式回落预设 A**（克隆失败时）。

        🔴 **为什么必须有这个函数**：
          APP-027 明文「更新失败要显式写日志、回落预设 A」。
          而旧实现只写了 `self._clone_active = False`
          ⇒ **音色向量仍是上一次克隆的**（或 None）
          ⇒ 回落只是「嘴上说说」⇒ 实际仍在用克隆音色
          ⇒ 用户以为在用预设 A，其实一直在克隆。

        ⇒ 这里真正把 `speaker_embed` / `speaker_name` 换回**预设 A 的缓存**。
        ⚠️ 预设 A 的缓存来自 `_setup_babelvox_voice()`（加载时算一次）。
        """
        self._clone_active = False
        # 🔴🔴🔴 APP-027 V3：回落时**路线也要清**
        #   ⇒ 否则逐句遥测会写 `clone_mode='xvector'` 而 `clone_active=False`
        #   ⇒ reviewer 看到「路线是 xvector」会误判「这句是克隆音色的」
        #   ⇒ **矛盾字段** ⇒ 结论不可核。
        self._clone_mode = None
        # 🔴🔴🔴 §100（断链 G/H）：回落预设 A ⇒ **逐句遥测的音色来源也要回落**
        #   ⇒ 否则 jsonl 会写 `voice_kind='clone'` 而实际用的是预设 A
        #   ⇒ **矛盾字段** ⇒ reviewer 的混淆表**失真**。
        self._last_voice_spk = None
        self._last_voice_kind = 'preset'
        eng = self.engine
        if eng is not None and getattr(eng, 'USES_REF_AUDIO', False):
            # 🔴🔴🔴 APP-061①：**CUDA 路线只换参考音频**，**不清空 speaker_name**。
            #   旧实现把 `speaker_embed` / `speaker_name` 一起换回预设缓存
            #   ⇒ CUDA 下 `_preset_embed` 是 None、`_preset_name` 曾恒为 None
            #   ⇒ `synth()` 判「没有可用的音色」⇒ **每一句都失败**。
            #   ⇒ 现在：换回预设 A 的参考音频即可，音色名保持 'A'。
            # 🔴🔴🔴 §130：**收敛到共用出口**（与 `_apply_spk_voice` 同一处）
            #   ⇒ 两条「回落预设」出口行为**一致** ⇒ 以后再漏就会很明显。
            self._fallback_to_preset_ref_cuda(why)
        else:
            try:
                self.speaker_embed = self._preset_embed
                self.speaker_name = self._preset_name
            except Exception:
                self.speaker_embed = None
                self.speaker_name = 'A'
        log('[tts_worker] 🔴 ⇒ 已回落到预设 A（不静默）'
            + (f'（原因：{why}）' if why else ''))

    def _clone_tmp_wav(self, pcm):
        """把克隆源 PCM 落成**临时 wav**（**仅 CUDA 边车路线**，用完即删）。

        🔴🔴🔴 APP-045①：**主路径（BabelVox）已完全不再调用本函数**
          （改为 `tts_engine.speaker_embedding_from_pcm()` **纯内存**计算）。
          ⇒ 用户实测反馈的「follow_speaker 每隔 20 s 写一个 clone_*.wav」
            **已从根上消除**（那条路就是 BabelVox 路线）。

        🔴 **为什么这里还必须落文件**：
          `faster_qwen3_tts.generate_voice_clone_streaming(ref_audio=...)`
          **只接受路径** ⇒ 必须落成文件。
          🔴🔴🔳 **APP-108 §5 FYI（2026-11-14 修正）**：本段原来写着
          「该库**不在交付包内** ⇒ 包内无 torch ⇒ 这条路线在客户机上
          **不可达**」—— **sp1 起已经不对了**：**Special MVP 包内自带**
          `cuda_env/`（torch 2.11.0+cu128 ＋ faster_qwen3_tts 0.5.4）
          ⇒ **这条路线在客户机上是可达的**（走 CUDA 边车 ＋ 克隆音色）。
          ⚠️ 该包形态 `allow_clone_voice=False` ⇒ GUI 上克隆**置灰**、
          正常路径走不到这里 ⇒ 但「不可达」这个说法**不成立**，故改写。

        🔴 **隐私加固**（APP-045①）：
          - 目录用 `tempfile.gettempdir()`（**不在客户包目录里**）
          - 文件名带进程 id ⇒ 不会互相覆盖
          - **会话结束即删除**（见 `close()` / `__del__`）
          - 🆕 **目录本身在清理完后一并删掉** ⇒ 不留空目录
          - ⇒ **绝不会**进客户包（打包闸门另有一道）
        """
        import tempfile
        import soundfile as sf
        d = os.path.join(tempfile.gettempdir(), 'confucius4_clone')
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, 'clone_%d_%d.wav' % (os.getpid(),
                                                    int(time.time() * 1000)))
        sf.write(path, pcm, 16000)
        self._clone_tmp_paths.append(path)
        return path

    @staticmethod
    def _safe_unlink(path):
        try:
            if path and os.path.isfile(path):
                os.unlink(path)
        except Exception:
            pass

    def _cleanup_clone_files(self):
        """🔴 APP-027⑤：**删除所有克隆临时文件**（会话结束 / 关闭时）。

        🔴🔴🔴 APP-045①：**连目录一起删** ⇒ 磁盘上**不留任何痕迹**。
        （旧实现只删文件 ⇒ `%TEMP%\\confucius4_clone\\` 空目录常驻。）
        """
        for p in list(self._clone_tmp_paths):
            self._safe_unlink(p)
        try:
            self._clone_tmp_paths.clear()
        except Exception:
            pass
        # 🔴 APP-045①：删掉空目录（只删自己这个固定名字的目录）
        try:
            import tempfile
            d = os.path.join(tempfile.gettempdir(), 'confucius4_clone')
            if os.path.isdir(d) and not os.listdir(d):
                os.rmdir(d)
        except Exception:
            pass

    # 🔴🔴🔴 APP-027⑤：**删除旧引擎的死代码**。
    #   旧 `_update_clone` 有两条路线都依赖**旧 Confucius4-TTS 引擎**
    #   （`ov_runtime` 的 w2vbert / CAMPPlus / `clone_C.npz` 落盘、
    #    `self.tts_model.extract_cond` 的 torch 路线）
    #   ⇒ 而 `load()` 自 APP-023③ 起**只走 BabelVox**
    #   ⇒ `self.ov_runtime` / `self.tts_model` **永远是 None**
    #   ⇒ 这两条路线是**死代码**，而且 `_extract_cond_ov` 会
    #      **把克隆音色写盘到 `voices/clone_C.npz`**
    #   ⇒ 违反 APP-022 隐私约定（用户音色不该落盘、更不该进客户包）。
    #   ⇒ 本轮**整段删除**（`load()` 的 docstring 已注明旧分支成死代码）。
    #   ⚠️ `self.conds` / `self.ov_rt` 的**引用**仍保留（非 BabelVox 分支
    #      的 `synth()` 会读它们）⇒ 但那些分支现在**永远走不到**
    #      （`self.engine` 恒非 None ⇒ `is_babelvox` 恒 True）。
    #   ⇒ 保留字段只为**不引入新风险**。


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--device', default='GPU.0')
    # 🔴 bf16 只对 **PyTorch+CUDA 后端**有意义（该后端恒 bf16，忽略该参数）；
    #   OV 后端仍只认 f32/f16（bf16 传进来会被归一成 f32）。
    ap.add_argument('--precision', default='f32',
                    choices=['f32', 'f16', 'bf16'])
    ap.add_argument('--voice', default='A',
                    help='音色：A / B / clone，或 babelvox 内置 speaker'
                         '（cindy / lou / phil / steve）')
    ap.add_argument('--out-device', default=None)
    ap.add_argument('--model-dir', default=None)
    ap.add_argument('--clone', action='store_true')
    ap.add_argument('--bigvgan-ir', default=None,
                    help='指定 BigVGAN IR 路径（多相分解版）')
    ap.add_argument('--tts-cache-dir', default=None,
                    help='NPU 编译缓存目录（默认 %%LOCALAPPDATA%%'
                         '\\Confucius4LiveCaption\\tts_npu_cache）')
    ap.add_argument('--out-wav', default=None,
                    help='落盘模式：把语音按**真实时间轴**混成一个 wav'
                         '（C-101 P4 第 6 条的 CLI 回放测试）')
    ap.add_argument('--jsonl', default=None,
                    help='逐句记录文件（默认 <out-wav>.tts.jsonl）')
    ap.add_argument('--dump-dir', default=None,
                    help='🔴 APP-021⑥：逐句 wav 落盘目录（每段一个 wav，'
                         '供 reviewer 算 RMS / 回转写）；不给 = 不落盘')
    ap.add_argument('--seed', type=int, default=1234)
    ap.add_argument('--steps', type=int, default=25)
    ap.add_argument('--cfg-rate', type=float, default=0.7)
    # 🔴🔴🔳 APP-092 §2：**跳过过期句的滞后阈值**（秒）
    #   ⇒ 键名 `tts_late_drop_sec`，默认 **0.0**（APP-111 §1）。
    #   ⚠️ **0 表示不跳**（关掉这个功能）⇒ 现在就是默认。
    ap.add_argument('--late-drop-sec', type=float, default=None,
                    help='滞后超过这个秒数就跳过这句配音（只出字幕）；'
                         '0 = 不跳过（默认，不丢句）')
    # 🔴🔴🔴 APP-165 §1：EOF 收尾有界等待（参数+日志）
    ap.add_argument('--eof-ready-timeout', type=float, default=600.0,
                    help='APP-165 §1：stdin EOF 后等模型就绪的上限秒数（默认 600）')
    ap.add_argument('--eof-drain-cap', type=float, default=300.0,
                    help='APP-165 §1：stdin EOF 后排空合成队列的上限秒数（默认 300）')
    args = ap.parse_args()

    # 🔴🔴 [APP-FIX-20261023] 主线程**预导入**重依赖（numpy / scipy.linalg）
    #
    # 症状：worker 经 `tts_service.TTSService`（`Popen(stdout=PIPE)`）起时
    #      **stdout 一行都不输出**，主进程永远停在 `state=loading`，
    #      drain 超时、0 句播完（见 status/app/STATUS_APP.md §15）。
    #
    # 根因：模型加载跑在**后台线程**（`threading.Thread(target=self._safe_load)`），
    #      而它要 import 的 numpy / scipy 是 **C 扩展** ⇒ import 期间持有
    #      importlib 的**模块级锁**；与此同时主线程正阻塞在
    #      `for line in sys.stdin`（首次迭代会触发 io/textiobuffer 的加载），
    #      同样需要这把锁 ⇒ **互相等待的 import 死锁**。
    #      faulthandler 实测栈：后台线程停在
    #      `numpy/_core/multiarray.py:11 in create_module`。
    #
    # 为什么之前没暴露：`import tts_engine`（纯 python）不触发 C 扩展加载，
    #      单独测 worker 一切正常 ⇒ 只有「Popen + 后台加载 + stdin 阻塞」
    #      三者同时成立才复现。
    #
    # 修法：把重依赖的 import 提到**主线程**、且在**任何后台线程启动之前**。
    #      实测预导入耗时 0.3 s，修复后 worker 9.4 s 正常 emit `ready`。
    try:
        import numpy  # noqa: F401
        import scipy.linalg  # noqa: F401
    except Exception:
        # 预导入失败不致命：退回旧行为（下游仍会在 import 处报错，但有 traceback）
        pass

    w = TTSWorker(device=args.device, voice=args.voice, out_device=args.out_device,
                  model_dir=args.model_dir, clone=args.clone,
                  bigvgan_ir=args.bigvgan_ir, precision=args.precision,
                  out_wav=args.out_wav, seed=args.seed, steps=args.steps,
                  cfg_rate=args.cfg_rate)
    # 🔴🔴🔴 APP-116 §1：**逐跳打日志** hop3/worker-argv。
    #   把「worker 进程实际收到的 --out-device」原样打出来
    #   ⇒ 「GUI 选了耳机但 worker 收到空」这类问题**一眼可查**。
    log(f'[tts_worker] 启动参数：--out-device={args.out_device!r}'
        + ('（未指定 ⇒ 系统默认设备）' if not args.out_device else ''))
    # 🔴🔴🔳 APP-092 §2：命令行给的 late-drop 阈值（**不给 ⇒ 用默认 0.0
    #   = 关闭跳句**，APP-111 §1）
    if args.late_drop_sec is not None:
        w._late_drop_sec = float(args.late_drop_sec)
    w.dump_dir = args.dump_dir
    w.tts_cache_dir = args.tts_cache_dir
    # 🔴🔴🔴 APP-165 §1：EOF 收尾有界参数
    w._eof_ready_timeout = float(args.eof_ready_timeout)
    w._eof_drain_cap = float(args.eof_drain_cap)
    # jsonl 路径：`--out-wav` 存在时默认 `<out-wav>.tts.jsonl`
    if args.jsonl:
        w._jsonl_path = args.jsonl
    elif args.out_wav:
        w._jsonl_path = args.out_wav + '.tts.jsonl'
    try:
        w.run()
    except Exception:
        import traceback
        log('[tts_worker] 异常退出：' + traceback.format_exc())
        w._flush_timeline()
        raise
    # 🔴🔴🔴 APP-165 §1：EOF 收尾有未合成/超时句 ⇒ rc≠0（不再静默 0）
    _lost = int(getattr(w, '_eof_lost', 0) or 0)
    if _lost:
        log('[tts_worker] APP-165 §1：EOF 收尾丢弃 %d 句 ⇒ rc=2' % _lost)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
