r"""live_caption_app.py — 实时字幕（多后端对比测试应用）

采集音频（16 kHz 单声道），流式识别，并把字幕实时显示在屏幕上。
可在界面里切换推理后端：

  Intel GPU · INT8     集显，编码器与解码器都是 INT8
  Intel GPU · INT4     集显，编码器与解码器都是 INT4
  Intel NPU · INT8     编码器与解码器都在 NPU（inputs_embeds 版解码器，INT8_SYM）
  Intel NPU · INT4     同上，解码器 INT4（AWQ + 20% INT8 混合，实验配置，WER 显著变差）

🔴🔴🔳 **APP-098 一.1：没有 NVIDIA/CUDA 后端了**
  （`audio.cpp + GGUF` 那两档与「CUDA TTS」**已全部移除** ⇒
  三个后端只剩 **Intel GPU / Intel NPU**。）

🔴🔴🔳 **APP-096 / APP-098「共用部分只改一处」**：
  本文件是 **MiniMVP 与完整版共用的唯一一份** ⇒ 两者的差别**只由**
  ① 包内 `package_profile.json`（产品形态：CUDA / 克隆音色开关）与
  ② **模型是否就位**（0.6B vs R2T2 的 ASR 引擎族）决定 ⇒ **代码只有一份**。

## 音频输入（三种，见 audio_source.py）

  1. **麦克风**   —— 系统默认或指定输入设备。
  2. **系统声音** —— WASAPI loopback，采集「正在播放的输出设备」的混音。
                  给会议 / 视频 / 任何本机播放的声音做字幕时用它：
                  比麦克风干净，不会把房间噪音和本地声音一起录进去。
  3. **音频文件** —— 用户上传的音频文件，按实时速度回放（也支持全速跑批）。

OpenVINO 后端复用仓库里的流式实现（streaming_asr + seg_stream，640 ms 分块，
LSP 前缀回滚，自适应生成预算）；分段规则与 mic_asr_app.py 相同：
段长 ≥12 s 且最近 3 s 内出现 ≥300 ms 静音就切段，最长 20 s 硬切。
（🔴 APP-098：**CUDA（audio.cpp）后端已移除** ⇒ 不再有 audiocpp_cli 子进程。）

用法:
  python live_caption_app.py                         # GUI
  python live_caption_app.py --engine npu_int8       # 启动时预选后端
  python live_caption_app.py --cli --engine gpu_int8 --file x.wav --max-seconds 60
  python live_caption_app.py --cli --source system    # 采集系统声音
  python live_caption_app.py --list-devices
  python live_caption_app.py --check                # 环境检查（Diagnose.bat）

实时翻译（C-102 起翻译模型为 Hy-MT3-1.8B）：
  python live_caption_app.py --cli --engine gpu_int8 --file x.wav --translate zh
  python live_caption_app.py --translate en --mt-device NPU

ASR 与翻译的设备/量化各自独立选择（C-098 阶段 B，实测结论见 hy_bench\STATUS_hy.md）：
  --engine   决定 ASR 跑哪张卡/哪种量化；--mt-engine 决定翻译跑哪张卡/哪种量化。
  python live_caption_app.py --engine npu_int8  --translate zh --mt-engine gpu_int4cw
  python live_caption_app.py --engine gpu_int8  --translate zh --mt-engine npu_int4cw
  # 翻译后端：auto(默认) | gpu_int4cw | gpu_int8cw | npu_int4cw | npu_int8cw
  #   （下拉里只列出本机真实存在的模型；旧的 int4_asym 只在包内 models/ 有副本时才出现）
"""
import argparse
import gc
import os
import queue
import subprocess
import sys
import threading
import time
from datetime import datetime
from typing import Optional

os.environ.setdefault('USE_TORCH', '0')
os.environ.setdefault('PYTHONUTF8', '1')
os.environ.setdefault('PYTHONIOENCODING', 'utf-8')

# 🔴🔴🔳 **APP-098 二.1：入口处把 stdout/stderr 强制成 UTF-8**
#   **真缺陷（B 机实测）**：英文 Windows（cp1252）上把输出**重定向到文件**时，
#   打印中文会报 `UnicodeEncodeError: 'charmap' codec can't encode character`。
#   🔴 **根因（不是「编码没设」）**：
#      `PYTHONIOENCODING` / `PYTHONUTF8` 是**解释器启动时**读的
#      ⇒ 在 Python 代码里 `os.environ.setdefault('PYTHONIOENCODING', 'utf-8')`
#      **对当前进程已经太晚** ⇒ `sys.stdout` 的编码**早已**按 cp1252 定型
#      ⇒ 上一行那个 setdefault **只对子进程有效**，**救不了本进程**。
#   ⇒ **正解**：在入口处**显式 reconfigure** 已建好的流对象。
#   ⚠️ `errors='replace'`：万一还有**不可编码**的字符（如某些 emoji），
#      也**只丢字符、不抛异常** ⇒ 诊断输出不会因为一个字符就整个失败。
#   ⚠️ 必须**在任何 print 之前**做 ⇒ 放在 import 之后、模块级代码之前。
#   🔴 **reconfigure 只在有 `reconfigure` 的流对象上存在**
#      （Python 3.7+ 的 TextIOWrapper 有；被替换成别的东西时没有）⇒ 先 hasattr 检查。
for _stream_name in ('stdout', 'stderr'):
    try:
        _stream = getattr(sys, _stream_name, None)
        if _stream is not None and hasattr(_stream, 'reconfigure'):
            _stream.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        # 🔴 绝不让「编码设置失败」变成启动失败。
        pass

# 🔴🔴🔴 APP-043：**在任何 numpy / OpenVINO import 之前**限线程。
#   依据（ASR-029 通知 §5 / ASR-026 实测）：
#     ASR 在 GPU.0 上跑时，torch 的 OpenMP（libiomp5md.dll）会吃掉 **6.85 个核**
#     ⇒ 把 NPU 上的 TTS 拖慢（TTS 的 CPU 时间 ×2.24、RTF 0.77 → 1.07）。
#     ASR 实测（5 分钟切片，持锁）：
#       不限线程 ⇒ 平均 7.807 核 / 峰值 11.934 核 / RTF 0.6444
#       限线程=1 ⇒ 平均 0.998 核 / 峰值 1.141 核 / RTF 0.5302（**不降反升**）
#   ⚠️ **必须在这里**（import numpy 之前）：OpenMP / MKL 的线程池在**首次 import**
#     时就按环境变量定型 ⇒ 事后 `os.environ[...] = '1'` **不生效**。
#   ⚠️ 这里的 `setdefault` 只在**未设置**时写入 ⇒ 不覆盖用户显式的设置。
for _thr_v in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS',
                'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ.setdefault(_thr_v, '1')

# 🔴 APP-043：「**并记进日志**」⇒ 启动期就把线程设置落盘。
#   ⚠️ 此刻**不能**用 `tts_service.append_session_log`（它会 import numpy/openvino
#     链 ⇒ 与「import numpy 之前」自相矛盾）⇒ 这里内联一个零依赖写入。
#   ⚠️ 日志目录与 `tts_service.session_log_path()` 一致 ⇒ 同一批文件。
try:
    import time as _thr_time
    _thr_logdir = os.path.join(
        os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'),
        'Confucius4LiveCaption')
    os.makedirs(_thr_logdir, exist_ok=True)
    with open(os.path.join(_thr_logdir,
                           'session_%s.log' % _thr_time.strftime('%Y%m%d')),
              'a', encoding='utf-8', newline='\n') as _thr_f:
        _thr_f.write('%s App 线程环境变量：%s\n' % (
            _thr_time.strftime('%H:%M:%S'),
            {k: os.environ.get(k) for k in (
                'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS',
                'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')}))
except Exception:
    pass    # 🔴 日志失败**绝不**影响启动

import numpy as np

APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP_DIR)
# 包根目录：代码目录的上一级。模型、README 都在这一层。
# 开发版：<repo>/live_caption/*.py + <repo>/models/
# 客户包：<pkg>/app/*.py        + <pkg>/models/
PKG_ROOT = os.path.dirname(APP_DIR)

from translator import (MT_DEFAULT, MT_ALL_CANDIDATES, MT_ENGINES, TARGETS,
                        TARGET_LABELS, TranslationService, mt_available,
                        prewarm_transformers, split_sentences)
import device_config
import audio_source
# 🔴🔴🔳 **APP-098 一.1／一.3**：**包形态标记**（MiniMVP / 完整版）。
#   CUDA 后端与克隆音色的**开关**在这里**只写一份** ⇒ MiniMVP 与 v2.5
#   **共用同一份代码**（「共用的部分只改一处」⇒ 差别只由包内标记驱动）。
import package_profile

#: 🔴🔴🔳 **APP-098：产品名按包形态**（同一份代码 ⇒ 两个包各显示各的名字）。
#:   MiniMVP ⇒ 「实时字幕 MiniMVP v1.0」；完整版 ⇒ 「实时字幕 v2.5」。
#:   ⚠️ 旧实现里窗口标题**写死**「实时字幕 MiniMVP v1.0」⇒ 完整版包也显示
#:      MiniMVP（= **产品名写错**）⇒ 现在按包形态取。
if package_profile.is_minimvp():
    _PRODUCT_NAME = '实时字幕 MiniMVP'
    _WINDOW_TITLE = '实时字幕 MiniMVP v1.2.1'
else:
    _PRODUCT_NAME = '实时字幕'
    _WINDOW_TITLE = '实时字幕 v2.5'

from audio_source import (BLOCK_MS, SR, default_output_device_id,
                          list_input_devices, list_output_devices, make_source,
                          resample_to_16k, soundcard_available)
# APP-015（方案 C）：字幕渲染层（草稿 → 正式稿的原地替换 + 浅色草稿）。
# 🔴 单独成模块的原因：这段逻辑**不依赖模型** ⇒ 可离线验收
#    （不起进程、不 import numpy、不跑推理、不占 GPU、不取机器锁）；
#    而本文件顶部就 import numpy/openvino ⇒ **不能**被离线验收脚本 import。
import caption_render

# 🔴🔴🔴 APP-027 V3（2026-10-28 §84）：**克隆源语音采集器**（独立模块）
#   ⇒ GUI 与 CLI **共用同一份实现**（避免逻辑漂移 ⇒ 假证据）。
#   ⇒ 旧常量 `_CLONE_*` 改为从这里 import（**值逐字不变**）。
import clone_collector
# 🔴🔴🔴 APP-039/040：说话人旁路（ASR-029 接口桥接）+ 说话人音色表
import speaker_tracker
import speaker_voice
# 🔴🔴🔳 **APP-098 一.3：克隆策略层按包形态**导入。
#   ⚠️ **为什么改成条件导入**（MiniMVP 不带 `clone_voice.py`）：
#      旧实现是**模块级无条件 import** ⇒ MiniMVP 包里没有这个文件 ⇒
#      **一 import 就 ModuleNotFoundError** ⇒ 整个 App 起不来。
#      ⇒ 现在：**只有提供克隆音色的包**才 import 它
#      （`package_profile.allow_clone_voice()` ⇒ 完整版 True / MiniMVP False）。
#   🔴 **判定用「包形态」而不是「文件在不在」**：后者会在「文件漏拷」时
#      静默降级（用户选了克隆却没克隆 ⇒ 难查）。这里**缺文件就报错**。
if package_profile.allow_clone_voice():
    # 🔴🔴🔴 APP-086(2)：克隆**策略层**（a–f）——**复用上面那份旁路与音色表**
    #   ⇒ 全程**只有一份** `SpeakerBridge` / `SpeakerVoiceTable`
    #   ⇒ **不可能双旁路**（§159 的接线口径隐患就此消除）。
    import clone_voice
else:
    clone_voice = None
# 🔴🔴 APP-048：**分区状态条**（ASR / 翻译 / 语音 各自的紧凑状态行）
#   ⇒ 纯逻辑层**不依赖 tkinter** ⇒ 可离线验收（不起窗口、不占 GPU）。
import gui_status

# 🔴 **草稿译文缓存上限**（APP-015）：草稿每 ~1.5 s 一条 ⇒ 4 小时 ≈ 9 600 条
#    ⇒ 不设上限会无界增长（与 `translator.py` 的 `CACHE_MAX` 同一口径）。
_DRAFT_MT_CACHE_MAX = 2000


# ══════════════════════════════════════════════════════════════════
# 🔴🔴🔳 APP-113 §1：**TTS 就绪前的定稿译文「排队等待」**（方案 B）
# ══════════════════════════════════════════════════════════════════
# reviewer 原文（`status/app/CORRECTIONS_APP.md` APP-113 §1）：
#   「`live_caption_app.py` 的 `_tts_skip_not_ready`（APP-069/070 冷启动策略）改为：
#     TTS 未就绪时，终稿译文**进队列等待**，就绪后按正常排程合成播放，
#     滞后靠自适应语速（最高 1.7×）追回。不丢句。」
#   「队列要有上限保护，防止 TTS 一直起不来时无限增长：例如超过 120 s 仍未就绪，
#     才按最旧优先丢弃并计数（`n_drop_not_ready_overflow`），并在 GUI/日志明示。
#     正常冷启动（≤60 s）必须一句不丢。」
# 🔴🔴🔳 **APP-114 §2.1 取代上面这句**（reviewer 裁定）：
#   「120 s 溢出丢弃」与「一句不丢」**冲突** —— §212 冷启动臂实测
#   **TTS 就绪用了 120.1 s** ⇒ 旧阈值 120 s **正好压在线上**
#   ⇒ B 机或更冷的机器上**必然丢句**。
#   ⇒ **取消「按时间丢弃」**（`_TTS_QUEUE_OVERFLOW_S = None`）
#   ⇒ 只在「**TTS worker 明确失败或退出**」时清空队列（计数 + GUI 明示）
#   ⇒ **正常加载慢的时候不按时间丢句**。
#   「保留计数字段：`n_queued_before_ready`、就绪时刻、就绪后清空积压所用时间
#     （滞后回到 <2 s 的时刻）。」
#
# 🔴 **为什么队列放在 App 层（而不是 `tts_service`）**：
#   `TTSService.pending` 只存 `seg` / `text` / `t`
#   ⇒ **不存 `lang` / `spk` / `target_play_at`**
#   ⇒ 服务层补发时**无法原样还原**（会丢语言、音色绑定、目标墙钟）
#   ⇒ 队列必须留在**参数齐全**的 App 层（GUI 与 CLI 共用这一份实现）。
#   ⚠️ 服务层 `_drop_pending_on_ready`（APP-069④/070② A）**保持不变**：
#     App 层只在 **ready 之后**才调 `submit()` ⇒ 服务层的待发队列恒为空
#     ⇒ 那条「准备期丢弃」逻辑**不会被触发**（老路径逐字不变）。

#: 🔴🔴🔳 APP-114 §2.1：**「按时间丢弃」的阈值已取消**（`None` = **不设时间上限**）
#:   ⇒ reviewer 原话：「正常加载慢的时候**不按时间丢句**；
#:     只有 TTS worker 明确失败或退出时才清空队列，并计数、在 GUI 上显示」。
#:   ⚠️ **实测依据**：§212 冷启动臂 **TTS 就绪 120.1 s** ⇒ 旧阈值 120 s 压线。
#:   ⇒ **唯一的丢弃路径** = `clear_on_worker_failure()`（worker 失败/退出）。
#:   ⚠️ 若将来要重新设时间上限，必须 **≫ 实测最坏冷启动**（建议 ≥600 s）。
_TTS_QUEUE_OVERFLOW_S = None

#: 🔴 APP-113 §1：**积压清空判据**（语音滞后 < 该值 ⇒ 视为已追平）
_TTS_BACKLOG_CLEAR_S = 2.0


def _accel_class(dev: str) -> str:
    """🔴🔴🔳 **APP-119 §2 连带**：把设备名归到「**加速卡类别**」。

      · `CUDA…`   ⇒ **CUDA**（NVIDIA 独显，**自己一张卡**）
      · `NPU…`    ⇒ **NPU**（Intel NPU，**自己一个加速器**）
      · `GPU…`    ⇒ **GPU**（🔴 **保守**：所有 `GPU.x` 视作**同一张卡**）
      · 其它/CPU  ⇒ 原样（`CPU` 等）

    🔴 **为什么要归类**：APP-113 §2 的并行加载规则**原本**只认「CUDA 这一路」
       （理由是「同一张卡上并行编译会把 GUI 卡死」）。
       ⇒ **APP-119 §1 把完整版出厂默认改成 TTS = NPU** 之后，
          **默认配置（ASR=GPU.0 ／ TTS=NPU）明明不是同一张卡**，
          却因为「TTS 不是 CUDA」而被**静默地**永远串行
          ⇒ **默认配置白丢 APP-113 §2 的并行收益**（TTS 就绪更晚）。
       ⇒ 规则改成「**同一张卡才串行**」（见 `_same_accel`）。
    """
    d = str(dev or '').strip().upper()
    if d.startswith('CUDA'):
        return 'CUDA'
    if d.startswith('NPU'):
        return 'NPU'
    if d.startswith('GPU'):
        return 'GPU'
    return d


def _same_accel(dev_a: str, dev_b: str) -> bool:
    """🔴🔴🔳 **APP-119 §2 连带**：两个模块是否在**同一张加速卡**上。

    🔴 **判定口径**（取代 APP-113 §2 的「TTS 是不是 CUDA」）：
      * **同卡**（`GPU` ↔ `GPU`、`NPU` ↔ `NPU`）⇒ **串行**
        （沿用「auto=False 防编译死锁」：**同一张卡上并行编译会卡死**）
      * **异卡**（`GPU` ↔ `NPU`、`GPU` ↔ `CUDA`、`NPU` ↔ `CUDA`）
        ⇒ **允许并行**（各编各的卡 ⇒ 没有同卡编译死锁）
      * **任一未知/空** ⇒ 🔴 **保守当同卡**（保持原来的串行行为）

    ⚠️ **不是**「解除设备限制」：**APP-119 §2 的「任意组合都允许」说的是
       **推理落点**不被改写**；本函数只决定**加载顺序**，
       **不改任何模块的设备**，也**不影响**落点。
    """
    a = _accel_class(dev_a)
    b = _accel_class(dev_b)
    if not a or not b:
        return True          # 🔴 未知 ⇒ 保守串行
    return a == b


def _tts_parallel_enabled() -> bool:
    """🔴🔴🔳 APP-113 §2：**「ASR 与 TTS 并行加载」开关**（可关掉做同机 A/B）。

    🔴 **默认 = 开**：当 **ASR 与 TTS 不在同一张加速卡**时
      （`_same_accel()` 为假），启动瞬间就把边车拉起
      （独立进程）⇒ 与 ASR 的模型加载**真并行**。
    🔴 **同一张卡 ⇒ 永远串行**（沿用「auto=False 防编译死锁」的历史经验）。
      🔴🔴🔳 **APP-119 §1 连带**：完整版**出厂默认**现在是
      **ASR = GPU.0 ／ TTS = NPU** ⇒ **异卡** ⇒ 默认配置**恢复**并行加载
      （此前因规则写死「TTS=CUDA」而被静默关掉）。
    🔴 设环境变量 **`LIVECAP_TTS_PARALLEL=0`** ⇒ **强制串行**
      ⇒ 供 reviewer 做「并行 vs 串行」的**同机同代码 A/B**
      （APP-113 §2 要求记录「并行前后 TTS 就绪时刻对比」）。

    ⚠️ **不影响功能**：串行时 TTS 边车照常在 ASR 之后启动
      ⇒ 只是**就绪更晚**，不丢句（§1 的排队兜底）。
    """
    v = str(os.environ.get('LIVECAP_TTS_PARALLEL', '1') or '1').strip().lower()
    return v not in ('0', 'false', 'off', 'no')


class TtsReadyQueue:
    """🔴🔴🔳 APP-113 §1：TTS 未就绪时**定稿译文的排队等待**（GUI / CLI 共用一份）。

    🔴 **口径**：
    - `push(fn, meta)`：TTS 未就绪 ⇒ 把「提交动作」入队（**不丢句**）；
    - `take_ready()`：TTS 就绪 ⇒ 按 **FIFO** 取出全部待提交项（调用方提交）；
    - `enforce_overflow()`：随时都在跑 ⇒ 若**队首**已等超过 `overflow_s`
      （默认 120 s）⇒ **按最旧优先丢弃**并计 `n_drop_not_ready_overflow`；
    - `poll(ready, lag_s)`：记录**就绪时刻**与**积压清空时刻**（滞后回到 <2 s）。

    ⚠️ **线程安全**：GUI 的 `_pump_tts` 与 CLI 主循环都在主线程调，
      但不假设调用方 ⇒ 一律用锁。
    """

    def __init__(self, overflow_s=_TTS_QUEUE_OVERFLOW_S, on_log=None,
                 t0=None):
        self._lock = threading.Lock()
        self._q = []                       # [(入队墙钟, 提交动作, meta)]
        # 🔴 APP-114 §2.1：`None` ⇒ **不按时间丢弃**（默认 = `_TTS_QUEUE_OVERFLOW_S`）
        self._overflow_s = (None if overflow_s is None else float(overflow_s))
        self._on_log = on_log
        self._t0 = float(t0) if t0 else time.time()   # 相对基准（墙钟）
        # ── APP-113 §1 要求保留的计数字段 ──
        self.n_queued_before_ready = 0     # 就绪前入队句数
        self.n_drop_not_ready_overflow = 0  # 溢出丢弃句数（APP-114 §2.1 后恒为 0）
        self.n_drop_worker_failed = 0      # worker 失败/退出 ⇒ 清空的句数
        self.n_flushed = 0                 # 就绪后已补发的句数
        self.ready_at = None               # 就绪时刻（墙钟）
        self.ready_at_rel_s = None         # 就绪时刻（相对创建，秒）
        self.backlog_cleared_at = None     # 积压清空时刻（墙钟）
        self.backlog_cleared_rel_s = None  # 积压清空（相对就绪，秒）
        # 🔴🔴🔳 积压清空**口径**（'play_lag_s' / 'lag_s'）——可核对
        self.backlog_cleared_lag_kind = None
        # 🔴🔴🔳 就绪时刻的 `n_played` 基准 + 清空时刻的已播增量（可核对）
        self.n_played_at_ready = None
        self.backlog_cleared_played_delta = None

    # -- 入队 -----------------------------------------------------------
    def push(self, fn, meta=None):
        """TTS 未就绪 ⇒ **入队等待**（不丢句）。"""
        now = time.time()
        with self._lock:
            self._q.append((now, fn, dict(meta or {})))
            self.n_queued_before_ready += 1
            n = len(self._q)
        # 🔴 **不要每句都刷屏**：只在**第 1 句**和**每 10 句**打一行。
        if self._on_log and (n == 1 or n % 10 == 0):
            self._on_log('[TTS] 语音模型**首次准备中** ⇒ 本句**排队等待**'
                         '（APP-113 §1：不丢句；已排队 %d 句）' % n)
        self.enforce_overflow()
        return True

    # -- 取回（就绪后补发）---------------------------------------------
    def take_ready(self):
        """TTS 就绪 ⇒ 取出**全部**待提交项（FIFO ⇒ 句序不变）。"""
        with self._lock:
            items = self._q
            self._q = []
            self.n_flushed += len(items)
        return items

    # -- 溢出保护 -------------------------------------------------------
    def enforce_overflow(self):
        """🔴🔴🔳 APP-114 §2.1：**「按时间丢弃」已取消** ⇒ **不丢句**。

        🔴 **reviewer 原话**（APP-114 §2.1）：
          「120 s 溢出丢弃和『一句不丢』冲突 …… 改成：**只有 TTS worker 明确失败
            或退出时才清空队列**，并计数、在 GUI 上显示；正常加载慢的时候
            **不按时间丢句**。」

        ⚠️ **实测依据**：§212 冷启动臂 **TTS 就绪 120.1 s** ⇒ 旧阈值 120 s
          **压线** ⇒ B 机 / 更冷的机器上必然丢句。

        ⚠️ **本方法保留**（调用点不变）⇒ 旧阈值不再生效；
          若将来要重新设时间上限，必须 **≫ 实测最坏冷启动**（建议 ≥600 s）。
        """
        # 🔴🔴🔳 APP-114 §2.1：**不设时间上限 ⇒ 不按时间丢弃**（一句不丢）
        if self._overflow_s is None:
            return []
        now = time.time()
        dropped = []
        with self._lock:
            while self._q and (now - self._q[0][0]) > self._overflow_s:
                _t, _fn, meta = self._q.pop(0)
                self.n_drop_not_ready_overflow += 1
                dropped.append(meta)
        if dropped:
            if self._on_log:
                self._on_log(
                    '[TTS] 🔴 语音模型准备超过 %.0f s 仍未就绪 ⇒ '
                    '**按最旧优先丢弃** %d 句（累计丢弃 %d 句）'
                    '（APP-113 §1 的队列上限保护）'
                    % (self._overflow_s, len(dropped),
                       self.n_drop_not_ready_overflow))
        return dropped

    # -- worker 失败/退出 ⇒ 清空队列（APP-114 §2.1）---------------------
    def clear_on_worker_failure(self, reason=''):
        """🔴🔴🔳 APP-114 §2.1：**TTS worker 明确失败或退出** ⇒ 清空排队句。

        ⇒ 这是**唯一**允许丢弃排队句的路径（正常慢加载**一律不丢**）；
        ⇒ 丢弃句数计入 `n_drop_worker_failed`（GUI 明示 + 日志）。
        """
        with self._lock:
            n = len(self._q)
            self._q = []
            if n:
                self.n_drop_worker_failed += n
        if self._on_log:
            self._on_log(
                '[TTS] 🔴 TTS worker 失败/退出（%s）⇒ **清空排队 %d 句**'
                '（累计 worker 失败丢弃 %d 句；APP-114 §2.1：正常慢加载'
                '不按时间丢句，只有 worker 失败/退出才清空）'
                % (reason or '未知原因', n, self.n_drop_worker_failed))
        return n

    # -- 就绪 / 积压清空 -------------------------------------------------
    def poll(self, ready, lag_s=None, ready_at=None, play_lag_s=None,
             n_played=None):
        """记录**就绪时刻**与**积压清空时刻**（滞后回到 < 2 s）。

        ⚠️ **每次 poll 都跑一遍溢出保护** ⇒ 即使**不再有新句进来**，
          超期的队首也会被丢掉（否则「TTS 一直起不来 + 句子不再来」
          ⇒ 队列永远不释放 ⇒ 上限保护形同虚设）。

        🔴🔴🔳 **口径（APP-113 §4 验收实测后两次修正，11-16 20:20 / 20:35）**：
          「积压清空」＝ **worker 回报的 `play_lag_s`**
          （＝这句的**实际开播时刻 − 目标开播时刻**）回到 < 2 s。
          - ❌ **不能用** service 的 `lag_s`（＝**未播音频时长**）：
            worker 刚开始合成时它恒为 **0** ⇒ 会把「刚就绪、队列还没开始
            合成」误判成「积压已清空」⇒ 实测得到 **0.2 s**
            （而同期**最大滞后 87.97 s**）＝**假口径**。
          - ❌ **只看 `play_lag_s` 也不够**：它初始为 **0.0** ⇒ 「就绪后
            一拍就清空」也是假的 ⇒ 因此**再加一道闸**：
            **就绪之后至少真的播出了 `max(1, 已补发句数)` 句**
            （`n_played` 增量）⇒ 才允许记「积压已清空」。
        """
        # 🔴 溢出保护**必须在锁外**调用（它自己要拿锁）。
        self.enforce_overflow()
        now = time.time()
        became_ready = False
        cleared = False
        # 🔴 口径：**只认 worker 回报的 `play_lag_s`**（不回落 `lag_s`）
        _lag = None
        if play_lag_s is not None:
            try:
                _lag = float(play_lag_s)
            except Exception:
                _lag = None
        try:
            _np = int(n_played) if n_played is not None else None
        except Exception:
            _np = None
        with self._lock:
            if ready and self.ready_at is None:
                self.ready_at = float(ready_at) if ready_at else now
                self.ready_at_rel_s = round(self.ready_at - self._t0, 3)
                self.n_played_at_ready = _np
                became_ready = True
            _played_delta = None
            if _np is not None and self.n_played_at_ready is not None:
                _played_delta = _np - self.n_played_at_ready
            _need = max(1, self.n_flushed)
            if (ready and self.ready_at is not None
                    and not self._q and _lag is not None
                    and _played_delta is not None
                    and _played_delta >= _need
                    and self.backlog_cleared_at is None):
                if _lag < _TTS_BACKLOG_CLEAR_S:
                    self.backlog_cleared_at = now
                    self.backlog_cleared_rel_s = round(now - self.ready_at, 3)
                    self.backlog_cleared_lag_kind = 'play_lag_s'
                    self.backlog_cleared_played_delta = _played_delta
                    cleared = True
        if became_ready and self._on_log:
            self._on_log('[TTS] 语音模型就绪（相对启动 +%.1f s）'
                         '（APP-113 §1：开始补发积压句）'
                         % (self.ready_at_rel_s or 0.0))
        if cleared and self._on_log:
            self._on_log('[TTS] 积压已清空（play_lag_s 回到 < %.0f s，'
                         '用时 %.1f s）' % (_TTS_BACKLOG_CLEAR_S,
                                           self.backlog_cleared_rel_s or 0.0))
        return became_ready, cleared

    # -- 快照（GUI / 验收 json 用）--------------------------------------
    def stats(self):
        with self._lock:
            return {
                'n_pending': len(self._q),
                'n_queued_before_ready': self.n_queued_before_ready,
                'n_drop_not_ready_overflow': self.n_drop_not_ready_overflow,
                'n_drop_worker_failed': self.n_drop_worker_failed,
                'n_flushed': self.n_flushed,
                'ready_at': self.ready_at,
                'ready_at_rel_s': self.ready_at_rel_s,
                'backlog_cleared_at': self.backlog_cleared_at,
                'backlog_cleared_rel_s': self.backlog_cleared_rel_s,
                'backlog_cleared_lag_kind': self.backlog_cleared_lag_kind,
                'n_played_at_ready': self.n_played_at_ready,
                'backlog_cleared_played_delta': self.backlog_cleared_played_delta,
                'overflow_s': self._overflow_s,
                'overflow_enabled': (self._overflow_s is not None),
                'backlog_clear_threshold_s': _TTS_BACKLOG_CLEAR_S,
            }

# 🔴🔴🔴 APP-027⑤：**克隆采集参数**（主进程侧）
#   - 最短 3 s（worker 侧硬要求：不足 3 s 拒绝更新）
#   - 最长 10 s（APP-027 明文：「取最近 3–10 s 语音」）
#   - 触发条件：每 30 s **或** 累计 ≥ 6 s 新语音（APP-027 明文）
#   🔴🔴 **2026-10-28 §84：常量搬到 `clone_collector` 模块**
#     ⇒ 原因：CLI 路径（`run_cli`）原先**没有克隆采集器**
#     ⇒ **V3（克隆实测）在 CLI 下客观做不了**
#     ⇒ 采集逻辑抽成 `clone_collector.CloneCollector` ⇒ **GUI 与 CLI 共用一份**
#     ⇒ 这里保留别名（**向后兼容**：外部脚本可能 import 这几个常量）。
_CLONE_MIN_S = clone_collector._CLONE_MIN_S
_CLONE_MAX_S = clone_collector._CLONE_MAX_S
_CLONE_UPDATE_INTERVAL_S = clone_collector._CLONE_UPDATE_INTERVAL_S
_CLONE_NEW_VOICED_S = clone_collector._CLONE_NEW_VOICED_S
#   - 语音帧长（20 ms @ 16 kHz）
_CLONE_FRAME = clone_collector._CLONE_FRAME

CHUNK_SEC = 0.64

# 🔴🔴🔴 APP-065 A（2026-11-02）：**界面重排的全局网格常量**
#   reviewer 原文：「按处理链分组，从上到下：①音频输入 ②语音识别 ③翻译
#     ④语音输出（开关、输出设备、音色）⑤高级。每组一个 GroupBox，
#     **组内用统一网格：标签列右对齐、等宽，控件列左对齐、同宽；
#     所有组的标签列宽度一致，行高一致**。」
#   ⇒ 这几个常量是**所有组共用**的 ⇒ 「标签列宽度一致」「行高一致」
#     由**单一数据源**保证（不是每组各写一个数字）。
# 🔴 **标签列宽（像素）**：由 `grid_columnconfigure(0, minsize=…)` 统一控制。
#   ⚠️ **不用 `ttk.Label(width=N)`**（N 是**字符数** ⇒ 像素宽随字体/缩放变
#      ⇒ 不同缩放下不可比，APP-065 A 的「标签列宽度一致」会失效；
#      实测 100% 时右边缘 44 px、150% 时 92 px）。
#   ⇒ 标签**不设 width**；宽度 = 列 minsize ⇒ **所有组共用同一个像素值**
#      ⇒ 组间**恒等**，且随缩放按比例变化（符合直觉）。
_GRID_LABEL_PX = 64
# 🔴 **控件列宽（字符数）**：所有组的所有下拉/输入框**同宽**。
_GRID_CTRL_CHARS = 30
# 🔴 **行高（px）**：所有组的行高一致 ⇒ 视觉节奏统一。
_GRID_ROW_H = 26

# 规则1 的最短段门槛（计时器兜底）：段长 ≥ MIN_SEG_SEC 且最近 SIL_LOOKBACK_SEC
# 内有 ≥300ms 静音就切段。
#
# ★ C-109：由 12.0s 降到 **6.0s**（用户决策）。
#   背景（C-107/C-108）：12s 门槛是「等满 12 秒才定稿」的计时器兜底，
#   它切出了 94.2% 的段 —— 意味着引擎基本没在做「按停顿切」。
#   C-108 已把规则2 的 hangover 降到 0.8s（Qwen3 默认值），规则2 切点
#   29/29 全安全；但素材是连续演讲（≥800ms 停顿仅 1.9 处/分钟），
#   规则2 能切的点有限，规则1 仍是主力 → 降它的门槛才能真正提早白字。
#
#   离线实测（61 分钟真实演讲，含空段守卫）：
#     门槛 12s → 300 段，段长 p50=12.16s，白字提前中位 0.64s
#     门槛  6s → 532 段，段长 p50= 6.40s，白字提前中位 5.12s
#     门槛  8s → 415 段，段长 p50= 8.32s，白字提前中位 3.84s
#   规则2 切点 23/23 全安全、空段 0、短段(<2s) 仅 2 段。
#
#   代价：段数 300 → 532（+77%），每次切段都要跑一次收尾解码
#   （实测 428ms/次：编码 68 + prefill 108 + 解码 252），
#   61 分钟累计收尾开销 128s → 228s（+100s）。
MIN_SEG_SEC = float(os.environ.get('LIVECAP_MIN_SEG_SEC', '6.0'))
MAX_SEG_SEC = 20.0
SIL_LOOKBACK_SEC = 3.0

# 🔴🔴🔳 APP-089 §2c-1：**self_ref 素材保留多少段**（**有界** ⇒ 内存不无界增长）
#   ⇒ 每段 ≤ 8 s × 16 kHz × 4 B ≈ 512 KB ⇒ 32 段 ≈ 16 MB（可接受）。
SELF_REF_KEEP = 32

# 静音超时切段（解决「说完话迟迟不定稿」/ cut on silence timeout）
# 段尾连续静音多久就切段定稿。
#
# ★ C-108：按 Qwen3-ASR-Flash-Realtime 的 `session.turn_detection.silence_duration_ms`
#   改造。Qwen3 官方取值：**默认 800ms，范围 [200, 6000]**，
#   并明确「对话和聊天等需快速断句的场景推荐设为 400」。
#   本项目 = 实时字幕 App，取 **800ms**（Qwen3 默认值），理由：
#     * 离线实测（61 分钟真实演讲）800ms 时规则2 从 17 段 → 37 段，
#       **新增的 20 个切点 100% 落在词间隙**（0 危险）；
#     * 700ms 起开始出现危险切点（实测 0.7s → 3 个危险），
#       所以 800ms 正好是「收益最大 + 零危险」的上沿；
#     * 600ms 虽然也 0 危险且白字提前更多（5.12s vs 0.64s 中位），
#       但段数涨到 319、空段守卫前有 5 个空段，风险收益比不如 800ms。
SILENCE_CUT_SEC = float(os.environ.get('LIVECAP_SILENCE_CUT_SEC', '0.8'))
# 保护期：段尾这么多秒内的静音不算「说话结束」（开头爆破音会被误判）。
SILENCE_TAIL_GUARD_SEC = float(os.environ.get('LIVECAP_SILENCE_GUARD_SEC', '0.35'))
# 静音判定阈值（dBFS），与 seg_stream.find_silence_in_range 的默认值一致。
#
# 对应 Qwen3 的 `session.turn_detection.threshold`（VAD 灵敏度，默认 0.5，
# 范围 [-1, 1]）。⚠️ 二者量纲不同：Qwen3 是**概率**阈值，本项目是**能量 dB**，
# 不能直接换算。-40dB 是本项目全链路实测的基准值（C-105/C-106 的能量分布
# 分析、0.8s 门槛扫描均以它为准），保持不变。
SILENCE_DB = -40.0

# ── 空段守卫（C-108：配合 Qwen3 方案新增）──────────────────────────
# 切段前要求段内确实有**成段的连续语音**，否则不切。
#
# 为什么需要（C-108 的发现）：
#   把 hangover 从 1.2s 降到 0.4s 后，空段从 1 个涨到 11 个。
#   典型空段 [41.60, 42.88]：帧 dB max=-36.3 / p90=-44.0，
#   尾静音起点前 0.35s 的 probe=-42.5dB（绝对判据 -40dB 拦下），
#   但相对判据的「段内语音电平 p90」被**噪声突发**拉高到 -40 以上，
#   导致准入门槛误放行 → 切出一个纯静音段。
#
# 判别特征**不是能量电平，而是「有没有成段的连续语音」**：
#   合法段：连续语音可达数百毫秒以上；空段：只有零星噪声突发。
#   所以用「最长连续语音帧」而不是 p90 电平来判定。
#
# 离线实测（61 分钟真实演讲）：
#   守卫关掉：hang0.8 空段 2 / hang0.6 空段 5 / hang0.5 空段 6
#   守卫打开：hang0.8 空段 **0** / hang0.6 空段 **0** / hang0.5 空段 **0**
#   且**不损失任何安全切点**（hang0.8 规则2 37→29，全仍 100% 安全；
#   hang0.6 103→86，全 100% 安全）。
#
# 阈值 200ms：30ms 帧 + 10ms hop → 20 帧。低于此值的「语音」是噪声突发。
SEG_SPEECH_FRAME_DB = -35.0
SEG_MIN_SPEECH_RUN_MS = int(os.environ.get('LIVECAP_MIN_SPEECH_RUN_MS', '200'))

# ── 相对判据（2026-10-23 §10）─────────────────────────────────────
# 背景：上面两个阈值（静音 -40dBFS、语音 -35dBFS）都是**绝对 dBFS**，
# 与实际输入电平/背景声无关。实测有**两种**失效模式：
#
#   (a) 电平偏低（麦克风）：帧能量整体低 → 语音守卫恒 False
#       → 在 due() 最前面短路 → 只剩 20s 硬切（实测 20.48s 一段）。
#   (b) 持续背景声（视频回环）：噪声把底噪撑到 -40dBFS 以上
#       → 永远「没有静音」→ 规则2/规则1 都不触发 → 只剩 20s 硬切。
#
# 用户实测场景是 (b)：WASAPI 回环采 B 站视频，帧 dB p50=-21.8 / p90=-13.9，
# 低于 -40dB 的帧只占 12.2%，逐 2 秒窗口最长连续静音 0.00~0.43s
# ⇒ 绝对 -40dBFS 永远判不出静音 ⇒ 定稿间隔恒为 20.48s。
#
# 改法：判据**相对化** —— 锚定到「这一段自己的说话电平」（段内 30ms 帧
# 能量 p90），而不是全局绝对值。真实回环 120s 上离线模拟：
#   绝对 -40dBFS（现状）  8 段 4 硬切 p50=17.28 >12s 62.5%
#   相对 p90-12dB         16 段 0 硬切 p50= 6.40 >12s  6.2%   ← 采用
#   相对 p90-18dB         12 段 1 硬切 p50= 7.04 >12s 25.0%
# 真实演讲 12 分钟交叉验证不劣化：
#   现状   108 段 0 硬切 0 空段 p50=6.40 max=11.52 >12s 0%
#   相对   110 段 0 硬切 0 空段 p50=6.40 max=10.88 >12s 0%
#
# ⚠️ 否定结论（§9.4 实测）：「绝对 ∪ 相对（取 min）」在回环上**无效**
#   —— 绝对 -40dBFS 恒比相对值更严格，取 min 仍等于绝对 ⇒ 必须**只取相对**。
#   所以下面 SIL_REL 是**替换**关系，不是 C-105 保护期那种「并集放宽」。
SIL_REL_ENABLED = os.environ.get('LIVECAP_SIL_REL', '1') == '1'
# 静音门限比段内语音电平低多少 dB 仍算「静音」。
SIL_REL_DROP_DB = float(os.environ.get('LIVECAP_SIL_REL_DROP', '12'))
# 段内 p90 低于此绝对值时说明这段基本是噪声/数字静音，
# 相对判据不可用 ⇒ 退回绝对阈值（防止回环无播放时的全零被误判成静音）。
SIL_REL_MIN_SPEECH_DB = float(os.environ.get('LIVECAP_SIL_REL_MIN_SPEECH', '-60'))
# 静音门限的组合方式：
#   'max' —— 取 max(相对, 绝对)，即**取更宽松**的那个门限（门限越高越多帧算静音）。
#            安静输入（段内 p90 低）时绝对 -40dBFS 更宽松 ⇒ 旧行为不变；
#            背景声输入（段内 p90 高）时相对门限更高 ⇒ 相对判据生效。
#   'rel' —— 只用相对门限（严格按 §9.4 实测结论）。
#   'abs' —— 只用绝对门限（= 关闭相对化，用于 A/B 回退）。
SIL_REL_MODE = os.environ.get('LIVECAP_SIL_REL_MODE', 'max').lower()

# 语音守卫的相对分支（解决失效模式 (a)：麦克风电平偏低）。
# 绝对分支（> -35dBFS 连续 200ms）保留为**一票通过**，相对分支与之**取并集**
# —— 只放宽不收紧，保证基线行为不退化。
SPK_REL_ENABLED = os.environ.get('LIVECAP_SPK_REL', '1') == '1'
# 语音帧比段内 p90 低多少 dB 仍算「语音」。
SPK_REL_DROP_DB = float(os.environ.get('LIVECAP_SPK_REL_DROP', '18'))
# 同上：段内 p90 低于此值就不用相对分支（纯噪声/数字静音段）。
SPK_REL_MIN_SPEECH_DB = float(os.environ.get('LIVECAP_SPK_REL_MIN_SPEECH', '-60'))
# 相对分支的**绝对地板**：语音帧还必须高于此 dBFS，
# 否则纯噪声段（全零回环 / 数字静音）会被相对判据当成语音而误放行。
SPK_REL_FLOOR_DB = float(os.environ.get('LIVECAP_SPK_REL_FLOOR', '-70'))

# 「空段拒切」的**相对**语音覆盖率下限。
#
# 为什么需要（2026-10-23 §10 实测发现）：
#   静音门限相对化后门限被**抬高**（真实演讲上从绝对 -40dBFS 抬到 -35~-39dB），
#   会把「安静但连续」的一小段提前切出来 ——
#   实测 12 分钟真实演讲：基线空段 0，新判据空段 2
#   （典型段：1.28s，其中 1.08s 是静音、只有 3 帧超过 -35dBFS）。
#   ASR 会对这种段产出一句无意义内容（C-106 记录过同类问题）。
#
# 为什么用**相对**覆盖率（帧 > 段内 p90 − SPK_REL_DROP_DB 的占比）
# 而不是 C-108 的绝对口径（帧 > -35dBFS 的占比）：
#
#   绝对口径在低电平麦克风场景**不可用** —— 实测 gain=0.3 的正常说话段
#   绝对语音占比只有 0.8%~6%（那**是真的说话**），用它拒切会把低电平
#   场景打死（实测 >12s 从 0% 退化到 23.4%）。
#   「静音占比」（帧 ≤ -40dBFS）同样是绝对口径，低电平时底噪本身就在
#   -40dBFS 以下 ⇒ 会被误判成全静音 ⇒ 同样出问题。
#
#   ⇒ 绝对电平口径**在原理上**无法区分「轻声说话」与「安静」：
#      把增益调低 10dB 后二者不可分辨。相对口径则与电平无关。
#
# 实测区分度（12 分钟真实演讲，真实 due() 产生的段）：
#   真空段（gain=1.0，2 个）：相对覆盖率 0.317 / 0.379
#   正常段 gain=1.0/0.5/0.3/0.1：全部 ≥ 0.425
#   ⇒ 阈值 0.40 能干净分开。
#
# 附加放行：段内 p90 ≤ SPK_REL_MIN_SPEECH_DB(-60dBFS) ⇒ 整段极弱
#   （纯底噪 / 数字静音 / 回环无播放时的全零）→ 不拒切。
SEG_MIN_REL_COVER = float(os.environ.get('LIVECAP_MIN_REL_COVER', '0.40'))

# ── 保护期判据（C-105：改用相对阈值）────────────────────────────
# 保护期本来是防「刚开口的爆破音（/b/ /p/）能量低，被静音检测误判成
# 静音」而设的。旧判据是**绝对阈值** probe_db > SILENCE_DB(-40dB)，
# 在真实录音里会大面积失效：
#
#   真实演讲 <内部音频>.wav 实测 —— 30 处 ≥1.2s 静音里，
#   现状判据拦截了 24 处（80%）。原因底噪本身就接近 -40dB
#   （中位 -56dB 但 p10 到 -65dB），说话收尾时能量渐弱，
#   句末 0.35s 的能量中位只有 -42.4dB，低于 -40dB → 判「不是说完」
#   → 规则2（静音超时切段）形同虚设，只能等规则1 的 12s 下限，
#   白等 1~2s，用户看到白字明显偏慢。
#
# 改法：把判据锚定到**这一段自己的语音电平**，而不是全局绝对值。
#   放行条件 = 绝对判据 或 相对判据（取并集，绝不收紧现状）
#     绝对：probe_db > SILENCE_DB(-40dB)              ← 现状，一票通过
#     相对：probe_db > 段内语音电平(p90) - DROP_DB     ← 新增，低能量句末
# 语音电平用段内 30ms 帧能量的 90 分位（代表「这一段说话时的响度」）：
#   * 底噪高/尾音渐弱时，相对阈值同步下移 → 不再误杀正常收尾；
#   * 刚开口的爆破音仍远低于段内语音电平 → 保护依然有效。
#
# 实测（61 分钟真实演讲，离线切段模拟 A/B，drop=18dB）：
#   规则2 触发 11 → 18 段；新增 7 个切点**全部落在词间隙**（0 危险）；
#   白字提前量中位 5.76s、最大 12.8s，61 分钟累计提前 42.2s。
#   drop 必须 ≥15：drop≤12 时相对判据比绝对判据更严，会**丢掉**
#   基线本来能切的点（实测丢 2~9 个），反而更慢。
GUARD_REL_ENABLED = os.environ.get('LIVECAP_GUARD_REL', '1') == '1'
# 允许句末能量比段内语音电平低多少 dB 仍算「说完了」。
GUARD_REL_DROP_DB = float(os.environ.get('LIVECAP_GUARD_REL_DROP', '18'))
# 段内语音电平低于此绝对值时，说明这段基本是噪声，不用相对判据。
#
# ⚠️ C-106：此值由 -45 收紧到 -40。原因是 -45 会让相对判据**切出空段**：
#   61 分钟真实演讲上，520.96s 处多切了一刀**只有 1.92s 的段**，
#   而该段语音帧(>-35dB)占比只有 **1%**（前后正常段是 50%/46%），是一段纯静音。
#   ASR 会对它产出一句无意义内容，还打乱后续切点节奏
#   （规则1 从 520.96s 重新起算，+1.28s 逐段累积 → 端到端末段看起来晚了 56.8s）。
#   判别特征不是「probe 与 speech 的差值」，而是 **speech 本身**：
#     合法救回点 speech=-26.4dB（真在说话）；误切空段 speech=-40.4dB（就是噪声底）。
#   门槛扫描（61 分钟，diag_guard_speech_gate2.py，只比 rule2 切点）：
#     -45dB → 新增 7 个、其中 2 个空段
#     -40dB → 新增 6 个、空段 1 个（**唯一空段是基线原有的**）、**合法点一个没丢**
#     -30dB → 新增 5 个（白白丢掉 speech=-31dB 的合法救回点）
#     -26dB → 新增 2 个（丢掉 4 个合法点，太严）
#   → 取 -40dB：区间 -40~-32dB 结果完全相同，取上沿 = 最宽松、收益最大。
GUARD_REL_MIN_SPEECH_DB = float(os.environ.get('LIVECAP_GUARD_REL_MIN_SPEECH', '-40'))

# ── 路径解析（全部相对包根目录，不依赖任何开发机绝对路径）─────────────
# 模型目录放在包根的 models/ 下：<包根>/models/<子目录>
# 这里用**相对路径**定位，不写死盘符/用户名，压缩包解压到任意目录都能跑。
MODELS = os.environ.get(
    'LIVECAP_MODELS_DIR',
    os.path.join(PKG_ROOT, 'models'))

# 模型目录名映射：客户包把开发机的模型目录**重命名并重组**过
# （权重文件逐个 hash 一致，只是目录名不同）。
# key = 逻辑名（开发版目录名），value = 客户包里的目录名列表（按优先级）。
# 找不到时回退到开发版目录名（开发机上 models/ 仍是原名）。
_MODEL_ALIASES = {
    # 编码器
    'ov-encoder-segment-reviewer-int8asym': ['encoder-int8'],
    'ov-encoder-segment-reviewer-int4': ['encoder-int4'],
    'ov-encoder-segment-reviewer': ['encoder-fp16'],
    # GPU 解码器
    'ov-int8-past': ['decoder-gpu-int8'],
    'ov-int4-lmhead-past': ['decoder-gpu-int4'],
    # NPU 解码器
    'qwen3-lm-int8sym-cleanie-ov': ['decoder-npu-int8'],
    'c089_int4/R4': ['decoder-npu-int4'],
    # NPU 用的 embedding 表（开发版在 decoder 目录里，包内提到了 models/ 根）
    'qwen3-lm-int8sym-cleanie-ov/embed_tokens_f16.npy': ['embed_tokens_f16.npy'],
    # 🔴🔴🔳 **APP-096：0.6B（MiniMVP）的三样**
    #   ⚠️ **别名不冲突**（键是逻辑名）⇒ 两套可以并存于同一张表。
    #   0.6B 编码器（fp16 static，静态形状 ⇒ NPU 可直接编，不需要冻结）
    'ov-encoder-06b-fp16-static': ['asr06b-encoder-fp16'],
    # 0.6B 解码器（stateful INT8，带 KV cache；APP-101/102：rc8 只带这一份）
    'ov-dec-06b-stateful-int8sym': ['asr06b-decoder-int8'],
    # 0.6B 的 embedding 表（hidden 1024，与 R2T2 的 2048 不同 ⇒ 独立文件名）
    'embed_tokens_06b_f16.npy': ['embed_tokens_06b_f16.npy'],
    # 0.6B 的 tokenizer / feature extractor 来源目录
    'asr06b-tokenizer': ['asr06b-tokenizer'],
}


def _model_path(name):
    """把逻辑模型名解析成实际目录/文件路径。

    解析顺序：
      1) <包根>/models/<别名>       —— 客户包布局
      2) <包根>/models/<逻辑名>      —— 开发机布局（models/ 里是原名）
      3) <包根>/models/<逻辑名的父目录>/<文件名> —— 散落文件（如 embed_tokens）
    找不到时返回第 2 条的路径（保持原行为，由调用方报「缺模型」）。

    名字里的分隔符统一按 '/' 处理：ENGINES 里写 'c089_int4\\R4' 或
    'c089_int4/R4' 都能匹配到同一个别名。
    """
    key = name.replace('\\', '/')
    cands = _MODEL_ALIASES.get(key, [])
    for alias in cands:
        p = os.path.join(MODELS, *alias.split('/'))
        if os.path.exists(p):
            return p
    # 散落文件：别名里带斜杠的（embed_tokens_f16.npy）
    if '/' in key and cands:
        parent, fname = key.rsplit('/', 1)
        p = os.path.join(MODELS, cands[0])
        if os.path.isdir(p) and os.path.exists(os.path.join(p, fname)):
            return os.path.join(p, fname)
    return os.path.join(MODELS, *key.split('/'))


# ── CUDA（audio.cpp）路径 ───────────────────────────────────────────────
# CUDA 后端依赖外部的 audio.cpp 可执行文件 + GGUF 模型，**不在客户包里**
# （包内没有 audiocpp_cli.exe，也没有 .gguf）。
# 解析顺序：LIVECAP_CUDA_DIR 环境变量 → <包根>/cuda/ → <用户目录>/confucius4-r2t2
#           （最后一条是开发机布局；只有目录里确实有 audio.cpp/audiocpp_cli.exe
#             才认，避免在客户机上误命中同名目录）。
# 找不到时 CUDA 后端自然不可用，不影响 Intel 后端。
def _cuda_root():
    env = os.environ.get('LIVECAP_CUDA_DIR')
    if env:
        return env if os.path.isdir(env) else None
    cands = (os.path.join(PKG_ROOT, 'cuda'),
             os.path.join(os.path.expanduser('~'), 'confucius4-r2t2'))
    for p in cands:
        if os.path.exists(os.path.join(p, 'audio.cpp', 'audiocpp_cli.exe')):
            return p
    return None


CUDA_DIR = _cuda_root()
CUDA_CLI = os.path.join(CUDA_DIR, 'audio.cpp', 'audiocpp_cli.exe') \
    if CUDA_DIR else ''


# 编译缓存：放在**用户可写目录**（压缩包可能装在 Program Files，只读）。
# C-133 / APP-002：编译缓存**绝不写包内** —— 包内缓存对客户机基本无用，
# 却是实打实的体积（开发机实测长到 4.1 GB）。
def _cache(name):
    """编译缓存目录：**用户可写目录**，绝不写包内。

    C-133 / APP-002（客户包瘦身）—— 为什么不能放包里：
    - 包内缓存对客户机**基本无用**：GPU blob 头写死 ie_version
      （实测 "2026.4.1-22982-e213a147257-release"），oneDNN kernel 缓存
      绑 CPU 微架构 ⇒ 换机器 / 换 OV 版本基本不命中；
    - 但它是**实打实的体积**：开发机实测长到 4.1 GB（其中单个 decoder
      blob 1.65 GB），压缩率只有 88%（已编译二进制），删比压划算；
    - 包可能装在 Program Files（只读）⇒ 写不进去 ⇒ 每次启动都重编译
      （实测首次多约 19 s）。

    与 translator.py 的 mt_cache 保持同一根目录，便于用户一次性清理。

    不可写时**回落包内**（不致命）：已实测只读 CACHE_DIR 不崩，
    OpenVINO 会静默跳过写缓存，只影响编译速度。
    """
    root = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    d = os.path.join(root, 'Confucius4LiveCaption', name)
    try:
        os.makedirs(d, exist_ok=True)
        # Windows 上目录可能存在但 ACL 拒绝写入，此时 makedirs 不报错，
        # 而后续 OpenVINO 写缓存会失败 ⇒ 必须显式探测写权限。
        if not os.access(d, os.W_OK):
            raise OSError(f'not writable: {d}')
        return d
    except Exception as e:
        print(f'[warn] 编译缓存目录不可用（{e}），回落包内 {name}/')
        return os.path.join(APP_DIR, name)


# 🔴🔴🔳 **APP-098 一.1：ASR 只保留 Intel GPU / Intel NPU 两档**
#   ⇒ **删掉 `cuda_q8` / `cuda_q4` 两档**（audio.cpp + GGUF 那条路）。
#   理由（reviewer 原话）：「识别、翻译、语音三个后端都去掉所有 NVIDIA/CUDA
#   选项，包括 audio.cpp CUDA、CUDA TTS 等。」
#   ⚠️ 这两档**从来就不能在客户包用**（audio.cpp 可执行文件与 GGUF 模型
#      **不随包分发**，见 APP-062 ③ D3）⇒ 之前只是「列出来 + 说明缺资产」，
#      现在**直接不存在** ⇒ 用户在 GUI/CLI/`--check` 里都看不到 NVIDIA 后端。
#   🔴 **对开发机的影响**：开发树原本靠这两档做「对照基准」。
#      ⇒ 基准能力改由 `package_profile.allow_cuda()` 之外的方式保留：
#      **开发树默认也不再提供 CUDA 档**（APP-098 明确要求「三个后端都去掉」），
#      实测对照基准用 EXT 侧与影子包，不在本 App 的下拉里。
ENGINES = {
    'gpu_int8': dict(label='Intel GPU · INT8', kind='ov', device='GPU.0',
                     enc='ov-encoder-segment-reviewer-int8asym', dec='ov-int8-past',
                     note='集显：编码器 INT8 + 解码器 INT8'),
    'gpu_int4': dict(label='Intel GPU · INT4', kind='ov', device='GPU.0',
                     enc='ov-encoder-segment-reviewer-int4', dec='ov-int4-lmhead-past',
                     note='集显：编码器 INT4 + 解码器 INT4（最快；61 分钟 WER 比 INT8 显著差约 1.3 个百分点）'),
    'npu_int8': dict(label='Intel NPU · INT8', kind='npu',
                     enc='ov-encoder-segment-reviewer', dec='qwen3-lm-int8sym-cleanie-ov',
                     note='编码器与解码器都在 NPU，不占 GPU'),
    'npu_int4': dict(label='Intel NPU · INT4（实验）', kind='npu',
                     enc='ov-encoder-segment-reviewer', dec=r'c089_int4\R4',
                     note='实验配置：更快，但 61 分钟 WER 比 INT8 显著差约 2 个百分点'),
}

# 🔴🔴🔳 **APP-101/102/103：MiniMVP 的 ASR = Qwen3-ASR-0.6B（stateful INT8，KV cache）**
#
#   🔴🔴🔳 **为什么这段在开发树里（而不是在 MiniMVP 的构建脚本里打补丁）**：
#   reviewer 原话：「**MiniMVP 和 v2.5 共用的部分只改一处**。」
#   ⇒ 旧做法（rc5 的 `_app310`）是把 0.6B 的引擎表/别名/接线**用字符串替换
#     打进 MiniMVP 的 app/live_caption_app.py** ⇒ **代码在两处**（dev 树一份、
#     MiniMVP 包一份）⇒ 以后改引擎表要**改两处** ⇒ 必然漏。
#   ⇒ 现在：**0.6B 的引擎定义就放在 dev 树这一处**，
#     MiniMVP 包**用同一份文件**（靠 `package_profile` + IR 是否就位来选档）。
#
#   🔴 **两档如何共存**：完整版包带 **R2T2** 的 IR，MiniMVP 包带 **0.6B** 的 IR
#   ⇒ **两套引擎表都留在 dev 树**，`build_asr_options()` 靠既有的
#   `_asr_ir_ready()`（IR 在不在本机）**自动只列出就位的那一套**
#   ⇒ 用户在 GUI 里看到的永远是「本机能跑的那档」⇒ 不用维护两份代码。
#
#   ⚠️ 0.6B 的两档**共用同一份 IR**（只是编译目标设备不同）⇒ 只放一份。
#   ⚠️ 0.6B stateful decoder **有 KV cache**、上界 512、每调用重置
#   ⇒ 与 R2T2 的两套后端**接口相似但语义不同** ⇒ 独立实现
#     （`asr06b_stateful_backend.py`）；无 KV 的旧基线只留在 dev 树。
ENGINES_ASR06B = {
    'gpu_int8': dict(label='Intel GPU · INT8 (stateful)', kind='asr06b', device='GPU.0',
                     enc='ov-encoder-06b-fp16-static',
                     dec='ov-dec-06b-stateful-int8sym',
                     note='集显：Qwen3-ASR-0.6B（编码器 FP16 + 解码器 stateful INT8 / KV cache）'),
    'npu_int8': dict(label='Intel NPU · INT8 (stateful)', kind='asr06b', device='NPU',
                     enc='ov-encoder-06b-fp16-static',
                     dec='ov-dec-06b-stateful-int8sym',
                     note='NPUW_LLM：Qwen3-ASR-0.6B（编码器 FP16 + 解码器 stateful INT8 / KV cache）'),
}


# ── 「设备 + 精度」组合选项（APP-007：三个分区各一个下拉）────────────
# 用户决策：每个分区**只保留一个「设备+精度」组合下拉**，不再有独立的
# 设备下拉（原来的「推理设备」行把三个下拉挤在一行，且 ASR/MT 的后端下拉
# 标签里本来就含设备名 ⇒ 语义重叠）。
#
# 选项 id 约定：ASR/翻译 = '{engine_key}@{device}'，语音 = '{device}@{precision}'
# ⇒ id 唯一可反查；label 供人读。
# ⚠️ label 必须**全局唯一**（GUI 靠 label 反查 engine/device）。
ASR_PRECISION = {
    'gpu_int8': 'INT8', 'gpu_int4': 'INT4',
    'npu_int8': 'INT8', 'npu_int4': 'INT4',
}
#: 🔴 APP-096：0.6B 只有 INT8 两档（iGPU / NPU）⇒ **无 INT4 ASR 档**
ASR_PRECISION_ASR06B = {
    'gpu_int8': 'INT8',
    'npu_int8': 'INT8',
}
MT_PRECISION = {
    'gpu_int8cw': 'INT8-CW', 'gpu_int4cw': 'INT4-CW',
    'npu_int8cw': 'INT8-CW', 'npu_int4cw': 'INT4-CW',
}
# ⚠️ TTS 的 precision 是 **OV 推理精度 f32/f16**，不是量化位宽
#    （见 tts_service.py::TTSService.precision）。
TTS_PRECISIONS = ('f32', 'f16')


def _asr_ir_ready(cfg):
    """该 ASR 档的 IR（编码器 + 解码器）在本机是否齐全。

    ⚠️ 这是「选了 CPU 但只有 INT8 IR」这类过滤的依据：
       本机没有 INT4 的 IR ⇒ **不出现 INT4 选项**（而不是选完再报错）。
    """
    try:
        return (os.path.isdir(_model_path(cfg['enc']))
                and os.path.isdir(_model_path(cfg['dec'])))
    except Exception:
        return False


def _asr06b_models_present() -> bool:
    """本机/本包是否带 **0.6B（MiniMVP）** 的 ASR 模型。

    🔴🔴🔳 **判据 = 0.6B 的三件套是否就位**（编码器 IR + 解码器 IR + embedding 表）
       ⇒ **不靠「包名/标记」判断** ⇒ 同一份代码在开发树、完整版包、MiniMVP 包里
       **自动各选各的**（开发树与完整版有 R2T2 的 IR ⇒ 选 R2T2；
       MiniMVP 包只有 0.6B 的 IR ⇒ 选 0.6B）。
    🔴 **为什么不用 `package_profile` 判断**：包形态标记是**产品意图**，
       而「模型在不在」是**物理事实** ⇒ 后者更可靠（标记写错也不会选错引擎）。
       ⇒ 两者**不冲突**：标记管「CUDA/克隆」这类**策略**，模型就位管**引擎族**。
    """
    try:
        enc = _model_path('ov-encoder-06b-fp16-static')
        dec = _model_path('ov-dec-06b-stateful-int8sym')
        npy = _model_path('embed_tokens_06b_f16.npy')
        return (os.path.isdir(enc)
                and os.path.exists(os.path.join(enc, 'ov-encoder-06b-fp16-static.xml'))
                and os.path.isdir(dec)
                and os.path.exists(os.path.join(dec, 'openvino_model.xml'))
                and os.path.exists(npy))
    except Exception:
        return False


#: 🔴🔴🔳 **APP-118：0.6B 引擎在「与 R2T2 共存」时的 key 前缀。**
#:
#: 🔴 **为什么需要前缀**：`ENGINES` 与 `ENGINES_ASR06B` 的 key **同名**
#:   （都是 `gpu_int8` / `npu_int8`）⇒ 直接合并会**互相覆盖**。
#:   而 key 会进：
#:   ① CLI `--engine` 的 choices（`ap.add_argument('--engine', choices=…)`）；
#:   ② GUI 的 `_asr_opts[].engine` 与 `make_engine(key)`；
#:   ③ `active_asr_engines()[key]` 的查表。
#:   ⇒ **必须唯一** ⇒ 0.6B 族在共存时统一加 `asr06b_` 前缀。
ASR06B_KEY_PREFIX = 'asr06b_'

#: 🔴🔴🔳 **APP-118：0.6B 族在「与 R2T2 共存」时的 label 后缀。**
#:
#: 🔴 **为什么需要后缀**（**这是历史踩过的坑**，见 §170/§171）：
#:   GUI 靠 **label 反查**引擎（`_cur_asr_opt()`：按 `label` 找 option）
#:   ⇒ **label 必须全局唯一**，否则「选了 NPU 那条、实际仍用 GPU 那条」
#:   ⇒ **静默错档**。
#:   两族共存时，`ENGINES['gpu_int8']` 与 `ENGINES_ASR06B['gpu_int8']`
#:   的 label 都是「Intel GPU（集显） · INT8」⇒ **重复**。
#:   ⇒ 共存时给 0.6B 族**追加后缀**（`(Qwen3-ASR 0.6B)`）。
ASR06B_LABEL_SUFFIX = '（Qwen3-ASR 0.6B）'


def _asr06b_engine_table_with_prefix():
    """把 `ENGINES_ASR06B` 改写成**带前缀 + 带 label 后缀**的副本。

    🔴 **不改原表**（`ENGINES_ASR06B` 本身保持原样）
      ⇒ MiniMVP / SpecialMVP 包（**只**有 0.6B）的 label 与 key
      **一字不变** ⇒ 老包与新包行为一致。
    """
    out = {}
    for key, cfg in ENGINES_ASR06B.items():
        c = dict(cfg)
        c['label'] = '%s %s' % (cfg.get('label', key),
                                ASR06B_LABEL_SUFFIX)
        out[ASR06B_KEY_PREFIX + key] = c
    return out


def _r2t2_models_present() -> bool:
    """本机/本包是否带 **R2T2（1.7B）** 的 ASR 模型（R2T2 侧的三件套）。

    🔴🔴🔳 **APP-118**：完整版 v2.5 **同时**带 R2T2 与 0.6B
      ⇒ 「哪个族就位」不再是二选一 ⇒ 需要**分别**判断两族。
    """
    try:
        enc = _model_path('ov-encoder-segment-reviewer-int8asym')
        dec = _model_path('ov-int8-past')
        npy = _model_path('qwen3-lm-int8sym-cleanie-ov/embed_tokens_f16.npy')
        return (os.path.isdir(enc) and os.path.isdir(dec)
                and os.path.exists(npy))
    except Exception:
        return False


def active_asr_engines():
    """**当前生效**的 ASR 引擎表（R2T2 / 0.6B / **两者**）。

    🔴🔴🔳 **APP-096 + APP-098「共用部分只改一处」**：
    两套引擎表**都放在 dev 树**（`ENGINES_ASR06B` 与 `ENGINES`）⇒
    **代码只有一份**；此处按「模型是否就位」**决定暴露哪一族**。

    🔴🔴🔳 **APP-118（完整版 v2.5 = 全集）**：三态
    | 本机/本包有 | 返回 |
    |---|---|
    | 只有 0.6B | `ENGINES_ASR06B`（**原样** ⇒ MiniMVP/SpecialMVP 行为不变） |
    | 只有 R2T2 | `ENGINES`（**原样** ⇒ 老完整版行为不变） |
    | **两族都有** | **合并表**：R2T2（key 不变，**默认**）＋ 0.6B（key 加 `asr06b_` 前缀） |

    🔴 **合并时 0.6B 的 key/label 必须改写**（见 `ASR06B_KEY_PREFIX` /
      `ASR06B_LABEL_SUFFIX` 的注释）⇒ 否则 **key 撞名 + label 撞车**
      ⇒ GUI **静默错档**（§170/§171 已踩过）。
    """
    has06b = _asr06b_models_present()
    hasr2t2 = _r2t2_models_present()
    if has06b and hasr2t2:
        # 🔴 **两族共存** ⇒ 合并（R2T2 在前 ⇒ 默认仍是 R2T2，APP-118 §1）
        merged = dict(ENGINES)
        merged.update(_asr06b_engine_table_with_prefix())
        return merged
    if has06b:
        return ENGINES_ASR06B
    return ENGINES


def active_asr_precision():
    """当前生效的 ASR 精度表（与 `active_asr_engines()` **同源**）。

    🔴🔴🔳 **APP-118**：两族共存时，0.6B 的 key 带了前缀
      ⇒ 精度表**必须同步加前缀** ⇒ 否则 `active_asr_precision().get(key)`
      拿不到 ⇒ 回落成 `'INT8'`（巧合相同，但 NPU 档会拿到错的精度标签）。
    """
    has06b = _asr06b_models_present()
    hasr2t2 = _r2t2_models_present()
    if has06b and hasr2t2:
        merged = dict(ASR_PRECISION)
        for key, prec in ASR_PRECISION_ASR06B.items():
            merged[ASR06B_KEY_PREFIX + key] = prec
        return merged
    if has06b:
        return ASR_PRECISION_ASR06B
    return ASR_PRECISION


def default_asr_engine_for_device(dev: str) -> str:
    """按**解析出来的 ASR 设备**选默认引擎（🔴🔴🔳 APP-104 §1）。

    🔴 **旧实现把 `--engine` 的默认值写死成 `'gpu_int8'`** ⇒ MiniMVP 的
    出厂默认（ASR=**NPU**）下，GUI 的 ASR 组合会落到 `gpu_int8@GPU.0`
    （`_init_combo_values` 找 `'gpu_int8@NPU'` 找不到 ⇒ 回退「同引擎、
    任意设备」）⇒ **界面显示与实际落点都是 GPU.0**
    ⇒ APP-104 §1 的「旧出厂默认会覆盖出厂默认」**只修了一半**。

    ⇒ 现在：**设备决定引擎**（引擎表里 `device` 写死 ⇒ 1:1 对应：
    `gpu_int8`→GPU.0、`npu_int8`→NPU）⇒ 出厂默认设备 = NPU 时
    默认引擎 = `npu_int8` ⇒ GUI/CLI 都落在 NPU。

    ⚠️ **只在用户没显式指定 `--engine` 时才用本函数**（显式指定优先）。

    🔴🔴🔳 **APP-118：两族共存时**默认**必须仍是 R2T2**
      （reviewer：「完整版默认仍用它，**默认值不变**」）
      ⇒ 下面**两轮**：先在 **R2T2 族**（`kind != 'asr06b'`）里找，
        找不到再退到 0.6B 族
      ⇒ ⚠️ 若不这样做：`ENGINES['npu_int8']` **没有** `device` 键
        ⇒ 它对 `'NPU'` **不匹配** ⇒ 会一路落到 0.6B 的 `asr06b_npu_int8`
        ⇒ **默认值被静默改掉**。
    """
    table = active_asr_engines()
    d = str(dev or '').strip().upper()
    # 🔴 第一轮：R2T2 族（**默认**）
    for key, cfg in table.items():
        if cfg.get('kind') == 'asr06b':
            continue
        if str(cfg.get('device', '')).strip().upper() == d:
            return key
    # 🔴 第二轮：0.6B 族（MiniMVP/SpecialMVP 走的就是这一轮）
    for key, cfg in table.items():
        if cfg.get('kind') != 'asr06b':
            continue
        if str(cfg.get('device', '')).strip().upper() == d:
            return key
    if 'gpu_int8' in table:
        return 'gpu_int8'
    return next(iter(table), 'gpu_int8')


def build_asr_options(devices):
    """ASR 分区的「设备+精度」组合选项。

    返回 ``[{'id','label','engine','device','precision','note','fixed'}]``。

    ⚠️ 三种 kind 的处理**完全不同**（这是本设计最易错的地方）：
    - kind=='ov'（gpu_int8/gpu_int4）：设备**可覆盖** ⇒ 与本机可用设备
      求交集逐个生成；但 **排除 NPU**（NPU 由 kind=='npu' 的 all-NPU
      交付后端承担，两条路会争用设备）。
    - kind=='npu'（npu_int8/npu_int4）：**设备写死 NPU**，不可覆盖
      （make_engine 注释明确「不接受覆盖」）。
    - kind=='cuda'（cuda_q8/cuda_q4）：另一种 kind（audio.cpp），
      设备概念不同 ⇒ 单列一条，标注 CUDA。

    🔴🔴 **去重（2026-10-25 16:40 用户反馈）**：
    用户在 ASR 下拉里看到「**NVIDIA 独显**」与「**NVIDIA GPU（CUDA）**」
    **两项都是同一块物理显卡** ⇒ 重复。
    根因：`kind=='ov'` 档**遍历所有设备**（含 `GPU.1` = NVIDIA 独显），
    而 `kind=='cuda'` 档又**单列一条 CUDA** ⇒ 同一硬件出现两次。
    ⇒ **修法**：`kind=='ov'` 档**跳过 CUDA 设备**
      （`device_config.is_cuda_device(dev)`）⇒ **CUDA 那条保留**，
      OV 档不再重复列出 NVIDIA 独显。
    ⚠️ 「保留 CUDA」是**用户明确要求**（「重复了，保留Cuda即可」）。
    ⚠️ **不能只按 label 去重**：两条的 label 本来就不同
      （「NVIDIA 独显（RTX 5050 Laptop GPU） · INT8」vs「NVIDIA GPU（CUDA） · Q8_0」），
      去重必须按**物理设备**判定。

    🔴 **ASR 的 CUDA 是「另一种后端」**（audio.cpp + GGUF），
       **不是** OV 的 GPU.N ⇒ 它与 OV 档的 NVIDIA 设备**本来就是两条不同的路**
       （一条 audio.cpp，一条 OpenVINO）⇒ 去重只发生在「OV 档 vs CUDA 档」
       对**同一块物理显卡**的重复展示上 ⇒ 保留 CUDA 那条（用户要求）。
    """
    out = []
    # 🔴🔴🔳 **APP-098 一.1**：**没有 kind=='cuda' 的档了**
    #   （`cuda_q8`/`cuda_q4` 已从 `ENGINES` 删除）⇒ 这里**不再有** CUDA 那条。
    #   ⇒ ASR 下拉只剩 **Intel GPU / Intel NPU** 两类（OV 档 + NPU 档）。
    for key, cfg in active_asr_engines().items():
        prec = active_asr_precision().get(key, 'INT8')
        note = cfg.get('note', '')
        if not _asr_ir_ready(cfg):
            continue                       # 本机缺该精度的 IR ⇒ 不出现
        if cfg['kind'] == 'npu':
            out.append(dict(id=f'{key}@NPU',
                            label=f'Intel NPU · {prec}',
                            engine=key, device='NPU', precision=prec,
                            fixed=True, note=note))
            continue
        if cfg['kind'] == 'asr06b':
            # 🔴🔴🔳 **APP-098 一.1 的真缺陷修复**：`kind=='asr06b'`（Qwen3-ASR-0.6B）
            #   **既不是 `'ov'` 也不是 `'npu'`** ⇒ 旧代码落进下面的「遍历所有设备」
            #   分支 ⇒ **两个引擎档都产出同一条 label**
            #   （「Intel GPU（集显） · INT8」×2）⇒
            #   ① GUI 靠 **label 反查**（`_cur_asr_opt`）⇒ **取到的永远是第一条**
            #      ⇒ 用户选 NPU 那条 ⇒ 实际仍用 GPU 档（**静默错档**）；
            #   ② **NPU 档在 GUI 里根本不存在**（NPU 被 `continue` 跳过）。
            #   ⇒ 修法：**0.6B 档的设备由引擎表自己写死**（`cfg['device']`），
            #      不参与「设备 × 精度」笛卡尔积（0.6B 的 encoder 是 fp16 静态图，
            #      NPU/GPU 各自一份 IR ⇒ 本来就是**两条固定的档**）。
            #   ⇒ label 用设备名 ⇒ 两档 label 天然不同（GPU 档 vs NPU 档）。
            dev = cfg.get('device') or 'NPU'
            # 🔴🔴🔳 **APP-118：两族共存时 0.6B 的 label 必须带标记**。
            #   🔴 **label 是 GUI 的反查键**（`_cur_asr_opt()` 按 label 找 option）
            #      ⇒ 两族同名（都是「Intel GPU（集显） · INT8」）⇒ **静默错档**
            #      ⇒ 追加 `ASR06B_LABEL_SUFFIX` 让两条**可分辨**。
            #   ⚠️ **只在「与 R2T2 共存」时加** ⇒ MiniMVP/SpecialMVP 包
            #      （**只有** 0.6B）的 label **一字不变**。
            _suffix = (ASR06B_LABEL_SUFFIX
                       if _r2t2_models_present() else '')
            out.append(dict(id=f'{key}@{dev}',
                            label=f'{device_config.device_label(dev)} · {prec}'
                                  + _suffix,
                            engine=key, device=dev, precision=prec,
                            fixed=True, note=note))
            continue
        for dev in devices:
            if str(dev).upper() == 'NPU':
                continue                   # NPU 归 kind=='npu' 那条路
            if device_config.is_cuda_device(dev):
                continue                   # 🔴 CUDA 设备由 kind=='cuda' 那条承担
            out.append(dict(id=f'{key}@{dev}',
                            label=f'{device_config.device_label(dev)} · {prec}',
                            engine=key, device=dev, precision=prec,
                            fixed=False, note=note))
    return out


def build_mt_options(devices):
    """翻译分区的「设备+量化」组合选项。

    翻译模型（Hy-MT2 INT8/INT4-CW）**GPU / NPU 通吃**（per-channel 产物，
    见 translator.py 的实测结论）⇒ 设备可自由选，与量化组合成笛卡尔积。

    🔴 **label 必须全局唯一**（GUI 靠 label 反查 engine/device）。
    MT_ENGINES 里 ``gpu_int8cw`` 与 ``npu_int8cw`` 指的是**同一个模型目录**
    （mt2-int8sym-cw-q），只是 engine 默认设备不同 ⇒ 若按 engine × device
    展开，``gpu_int8cw@GPU.0`` 与 ``npu_int8cw@GPU.0`` 会得到**同一个 label**
    「Intel GPU（集显） · INT8-CW」⇒ 反查会取错引擎。
    ⇒ **以「量化」为维度**展开（INT8-CW / INT4-CW 两档），
    engine key 取该档里已注册（模型目录在本机）的那个。
    ``set_engine`` 会把 device 重置成 engine 默认值，随后 ``set_device``
    再纠正回用户选的设备（顺序铁律，见 ``App._on_mt_combo_changed``）。

    ⚠️ **'auto' 不出现在下拉里**（用户决策）：'auto' 的 device 是 None，
    语义上不是「某个设备 × 某个量化」。启动时把 auto **解析成实际模型键**
    （见 ``App._resolve_mt_engine_key``）再显示。
    """
    out = []
    for dev in devices:
        for quant, engines in (('INT8-CW', ('gpu_int8cw', 'npu_int8cw')),
                               ('INT4-CW', ('gpu_int4cw', 'npu_int4cw'))):
            key = next((k for k in engines if k in MT_ENGINES), None)
            if key is None:
                continue                   # 该量化的模型目录不在本机 ⇒ 不出现
            cfg = MT_ENGINES[key]
            out.append(dict(id=f'{quant}@{dev}',
                            label=f'{device_config.device_label(dev)} · {quant}',
                            engine=key, device=dev, precision=quant,
                            fixed=False, note=cfg.get('note', '')))
    return out


def _is_intel_gpu(dev: str) -> bool:
    """是不是**经 OV 的 Intel GPU 插件**驱动的 GPU（即不是 CUDA/NVIDIA）。"""
    if not str(dev).upper().startswith('GPU'):
        return False
    return not device_config.is_cuda_device(dev)


def _in_customer_package():
    """🔴🔴🔴 APP-062 ③（D3）：**当前是否运行在客户包里**。

    🔴 **判据**：包内**特有**的标记文件 `app/MANIFEST.json`
    ⇒ 开发树 `live_caption/` 下**没有**它（实测）
    ⇒ 客户包 `Confucius4_LiveCaption_v*/app/` 下**有**它（实测 v2.2 有）
    ⇒ **同一个代码**在两处的行为因此不同 ⇒ **零新增配置**、不靠环境变量
    ⇒ 客户机上也**不需要**额外设置任何东西。

    ⚠️ 判据**只认自己目录下的 MANIFEST.json** ⇒ 不会误判开发机
       （开发机仓库根目录可能恰好有同名文件）。
    """
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        return os.path.isfile(os.path.join(here, 'MANIFEST.json'))
    except Exception:
        return False


def _cuda_tts_available():
    """本机是否具备 **PyTorch+CUDA** 的 TTS 后端（独立 venv）。快速判断，不加载模型。

    🔴 与 OV 的 CUDA plugin **无关**：那条路（OV IR 跑 NVIDIA）官方发行版根本不支持；
    这条路是 `faster-qwen3-tts`（torch + CUDA Graph），实测 TTFA 0.547 s（STATUS §40）。
    """
    try:
        import tts_cuda
        return bool(tts_cuda.available())
    except Exception:
        return False


def _cuda_tts_unavailable_reason() -> str:
    """🔴🔴🔴 APP-061②：CUDA 语音后端**不可用时的原因**（给用户看）。

    🔴 **为什么要有这个**：用户实测「TTS 选 CUDA 时语音输出不工作，听不到声音」
      ⇒ 客户机上 CUDA 依赖**包外**的独立 venv（环境名见 `tts_cuda.py`，
      **该模块不随包分发**），客户机上**根本不存在** ⇒ 选了以后才发现没声音。
    ⇒ 现在**把原因摆在界面上**（下拉项置灰 + 说明行），不让用户踩坑。
    """
    try:
        import tts_cuda
    except Exception as e:
        return '缺少 CUDA 后端模块（%s）' % (type(e).__name__,)
    try:
        env_py = tts_cuda.python_exe()
    except Exception:
        env_py = ''
    sidecar = getattr(tts_cuda, 'SIDECAR', '')
    missing = []
    if not env_py or not os.path.isfile(env_py):
        missing.append('CUDA 运行环境（%s）' % (env_py or '未配置',))
    if not sidecar or not os.path.isfile(sidecar):
        missing.append('边车脚本（%s）' % (sidecar or '未找到',))
    if missing:
        return ('未安装 CUDA 语音后端环境：缺少 ' + '、'.join(missing)
                + '（该环境在客户包之外，交付包不随包分发）')
    return 'CUDA 语音后端环境不可用（请检查独立 venv 与边车脚本）'


def _tts_log_dir() -> str:
    """TTS 故障日志的落盘目录（`%LOCALAPPDATA%\\Confucius4LiveCaption`）。

    🔴 APP-025③：界面必须**指向落盘日志路径** —— 用户 09:06 的原话是
      界面只有「rc=3221226505」，既不知道为什么，也不知道去哪儿看。
    """
    base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    return os.path.join(base, 'Confucius4LiveCaption')


# 🔴🔴 APP-025③：把 worker 的原始故障**翻译成人话**。
#   判据全部来自 2026-10-27 08:56 / 09:01 的**实测会话日志**（不是猜）：
#     - `WinError 50` + `DuplicateHandle`  → CUDA 边车起不了子进程（pythonw 无控制台）
#     - `No module named 'babelvox'`        → 缺 Qwen3-TTS 运行时
#     - `Can't compute total shape size on dynamic shape` → 旧引擎动态形状 IR（NPU 必崩）
#     - `LLVM ERROR`                        → NPU/vpux 编译器崩溃
#     - `rc=3221226505` (0xC0000409)        → 进程被强制终止（栈溢出/编译器 abort）
#   ⚠️ **只在后面追加，不要改已有映射** —— 每条都对应一次真实事故。
_TTS_FAILURE_HINTS = (
    ('WinError 50', 'Windows 无法为 CUDA 语音后端创建子进程（句柄错误 WinError 50）'),
    ('No module named \'babelvox\'',
     '缺少 Qwen3-TTS 运行时（babelvox）—— 请用客户包自带的 python 启动'),
    ('babelvox', 'Qwen3-TTS 运行时（babelvox）有问题'),
    ("Can't compute total shape size on dynamic shape",
     '旧的 Confucius4-TTS 动态形状 IR 无法在 NPU 上编译（该回落路径已删除）'),
    ('LLVM ERROR', 'NPU 编译器崩溃（LLVM ERROR）'),
    ('3221226505', '进程被强制终止（0xC0000409，多由 NPU 编译器崩溃引起）'),
    ('3221225477', '进程访问冲突（0xC0000005）'),
    ('3221226525', '进程栈溢出（0xC00000FD）'),
    ('No module named \'tts_model\'',
     '旧的 torch 参考实现不可用（该回落路径已删除）'),
)


def describe_tts_failure(raw) -> str:
    """把 TTS 的 worker 级故障翻译成**一句用户能看懂、能处理**的话。

    🔴 输入是 `TTSService.err`（可能是异常对象、字符串，或带 rc 的消息）。
    🔴 输出**一定**包含「是什么原因」，且不会只剩一个 rc 数字。
    ⚠️ 原始串**保留在末尾**（reviewer 要靠它复核，不能只给人话）。
    """
    s = str(raw or '').strip()
    if not s:
        return '未知错误（worker 没有给出原因）'
    for key, human in _TTS_FAILURE_HINTS:
        if key in s:
            # 🔴 原始串一并附上 ⇒ 人话 + 证据，两边都不丢
            return '%s；原文：%s' % (human, s)
    return s


def _tts_device_problem(dev: str, prec: Optional[str] = None) -> str:
    """该设备（**含精度**）用于 TTS 时**是否有已知问题**（返回描述，空串 = 没问题）。

    🔴 **判据全部来自端到端实测，不是猜**（`results/app/app040_tts_synth_only.py`，
       客户包真实 IR + 真实音色，2026-10-25）：

       | 设备 · 精度      | 加载 | 合成 | 音频 | 结论 |
       |------------------|------|------|------|------|
       | NPU · f16        | 13.1 s | 6.4 s | 5.52 s（69 帧）RMS .13 peak .49 | ✅ 可用 |
       | Intel 集显 · f32 | 20.1 s | 88.7 s | 5.68 s（71 帧）RMS .14 peak .56 | ⚠️ 能合成但极慢 |
       | Intel 集显 · f16 | 9.3 s | 80.2 s | **40.96 s（512 帧）peak 1.000** | 🔴 **失控** |
       | NVIDIA 独显      | 🔴 7 个 IR 只编过 3 个 ⇒ **引擎整体加载失败** | | | 🔴 不可用 |

    🔴🔴 **集显 f16 是「静默坏」**：不是报错，而是 talker 不发出 EOS ⇒
       跑满 `MAX_DECODER_FRAMES=512` ⇒ 41 s 削波噪音，且
       `speaker_embedding` 的 onednn primitive 执行失败 ⇒ 悄悄回退内置音色。
       ⚠️ 而 **OV 的 GPU 默认推理精度就是 f16** ⇒ 不加 `INFERENCE_PRECISION_HINT`
       走的就是这条坏路 ⇒ 这正是「语音输出听起来全是噪音/卡住」的来源。

    ⚠️ 与 `build_tts_options` 的过滤**同一口径** ⇒ 两处不会打架。
    """
    if not dev:
        return '未指定设备'
    up = str(dev).upper()
    if up.startswith('CUDA'):
        # 🔴🔴🔳 **APP-098 一.1**：CUDA 设备**不再作为可选设备**
        #   （三个后端都已去掉 CUDA 档 ⇒ 选它必然无后端可跑）
        #   ⇒ 明确拒绝并说明原因（**不静默回落**）。
        # 🔴🔴🔳 **Special MVP 例外**（用户 2026-11-13 决定）：本包**自带**
        #   NV5050 的 PyTorch+CUDA 环境 ⇒ 'CUDA' **是本包的出厂 TTS 设备**
        #   ⇒ 这里**不拦**（能不能用由 `tts_cuda.available()` 决定）。
        if 'CUDA' in device_config.tts_extra_devices():
            return ''
        return ('本版本已移除 NVIDIA/CUDA 语音后端 ⇒ 请选 Intel GPU 或 Intel NPU')
    if up == 'CPU':
        return ''                        # CPU 是兜底，允许
    if device_config.is_cuda_device(dev) and not device_config.has_cuda_plugin():
        # 🔴 APP-052 ②：面向客户的界面**不出现研发术语**
        #   （reviewer 原话：「出现了 onednn 执行失败 / 本机 OV 未安装 CUDA plugin
        #   这类研发术语」）⇒ 改成用户能据此行动的措辞。
        return ('本机未安装 NVIDIA 显卡加速组件 ⇒ NVIDIA 独显上的语音合成引擎'
                '无法加载（实测 7 个 IR 只有 3 个能编过，且 f32/f16 '
                '失败完全相同 ⇒ 与精度无关）')
    try:
        avail = device_config.available_devices()
    except Exception:
        avail = []
    if avail and dev not in avail:
        return f'本机没有该设备（当前可用：{", ".join(avail)}）'
    if _is_intel_gpu(dev) and (prec or '').lower().startswith('f16'):
        # 🔴 APP-052 ②：去掉 markdown 星号（`**f16**` 原样显示在界面上）
        #   + 去掉研发术语（onednn / talker / peak 1.000）。
        return ('实测本机 Intel 集显用半精度（f16）合成会失控：'
                '生成过程跑满 512 帧 ⇒ 40.96 s 削波音频（峰值 1.000），'
                '且音色特征计算失败 ⇒ 会静默回退内置音色；'
                '同一设备改用全精度（f32）可正常合成')
    return ''


def _first_usable_tts_device(devices, skip=None,
                             prec: Optional[str] = None) -> Optional[str]:
    """在设备清单里找**第一个 TTS 真能用**的设备（跳过 skip）。

    优先级：**NPU**（实测端到端可用，RTF≈1.16）→ **Intel 集显** → 其它。
    ⚠️ **NVIDIA 设备直接跳过**（无 CUDA plugin 时引擎必然加载失败）。
    🔴 `prec` 一起参与判定（集显 f16 是坏路、f32 才能用）。
    """
    cands = [d for d in devices if d and d.upper() != 'CPU' and d != skip]
    cands.sort(key=lambda d: (0 if d.upper() == 'NPU' else
                               1 if d.upper().startswith('GPU') else 2))
    for d in cands:
        if not _tts_device_problem(d, prec):
            return d
    return None


def build_tts_options(devices):
    """语音分区的「设备+精度」组合选项。

    ⚠️ 这里的 precision 是 **OV 推理精度 f32/f16**，不是量化位宽。
    过滤规则：``device_config.check_precision`` —— **NPU 不支持 f32**
    （PRECISION_UNSUPPORTED = {'NPU': ('f32',)}）。

    🔴🔴🔴 **NVIDIA（CUDA）选项必须「不可选」而不是「可选但会失败」**
       （2026-10-25 用户反馈：「语音输出，提示本机 OV 未安装 Cuda plugin，
       语音输出无法工作」）。

       **事实链（本轮查证，不是推测）**：

       1. OV 官方发行版**压根不带 CUDA plugin** —— NVIDIA plugin 在
          ``openvino_contrib`` 仓库里，需**自行编译源码**才能用
          ⇒ pip / 官方 zip 装出来的 OV **永远** ``has_cuda_plugin() == False``
          ⇒ 「装一下就能用」是**假承诺**。
       2. 本机 OV 2026.4.1 的 ``available_devices`` 里的 ``GPU.1``
          = ``NVIDIA GeForce RTX 5050``，但它是被 **Intel GPU plugin**
          （OpenCL ICD 枚举）发现的 ⇒ **不是 CUDA 设备**
          ⇒ ``compile_model(..., 'GPU.1')`` 走的是 Intel GPU 插件的 kernel 集。
       3. 实测**真实 INT8 IR** 逐个编译（§32.4）：``GPU.0`` **7/7 成功**；
          ``GPU.1`` **3/7 成功** —— 4 个在 FP16↔FP32 reorder 节点报
          「Could not find a suitable kernel」。
       4. App 侧 TTS 主路径是 **BabelVox 引擎**
          （``tts_engine.make_engine`` → ``babelvox.pipeline.BabelVox``），
          它把 **全部 7 个 IR 都编到同一台设备** ⇒ 只要有一个编不过，
          **整个引擎加载失败** ⇒ **TTS 一点声音都出不来**。
          ⇒ GPU.1 上 TTS 是「**完全不可用**」，不是「偶尔失败」。

       ⇒ **修法（不是隐藏，是「明确不可用 + 给出可用替代」）**：
         - NVIDIA 设备**不再出现在 TTS 下拉里**（选了必然失败 = 骗用户）；
         - 但**保留一条明确说明**的 note，告诉用户「为什么没有 CUDA 选项」
           +「要真正用 NVIDIA 需要自行编译 OV 的 NVIDIA plugin」；
         - **可用设备照常列出**（NPU / 集显 / CPU），让语音输出真能用。
       ⚠️ **不能「静默隐藏」**：必须让用户知道 NVIDIA 为什么不在列表里，
          否则他会以为程序漏了硬件（正是本次投诉的由来）。

    🔴🔴 **补充实测（同轮，`app038` / `app040`）—— NVIDIA 与「集显 f16」两种坏法**：

       - `GPU.1` 在 **f32 与 f16 下失败完全相同（都是 3/7，报同一个
         `Could not find a suitable kernel for convert`）**
         ⇒ 失败**与推理精度无关**，就是 INT8 权重在 Intel GPU 插件上无 kernel
         ⇒ 旧 note 里「装一下 OV 的 CUDA 组件就能用」是**错的承诺**（已删）。
       - `GPU.0`（Intel 集显）**能编过但 f16 合成失控**：talker 不发出 EOS
         ⇒ 跑满 `MAX_DECODER_FRAMES=512` ⇒ **40.96 s 削波音频（peak 1.000）**，
         且 `speaker_embedding` 的 onednn 执行失败 ⇒ 静默回退内置音色。
         同一设备 **f32 正常**（5.68 s 音频，peak 0.555），但 **88.7 s 才合成完**
         （RTF≈15.6）⇒ 实时朗读不推荐。
       ⇒ 所以本函数**按「设备 × 精度」逐项判定**
         （`_tts_device_problem(dev, prec)`），**不是**按设备一刀切。
    """
    out = []
    skipped = {}                     # dev -> {'precs': [...], 'why': str}
    for dev in list(devices) + list(device_config.tts_extra_devices()):
        # 🔴🔴🔳 **APP-098 一.1**：NVIDIA 设备**根本不会进 `devices`**
        #   （`device_config.detect_devices()` 已过滤）⇒ 这里**不需要**
        #   `is_cuda` 分支 ⇒ 标签/说明里**不会出现 CUDA 字样**。
        # 🔴🔴🔳 **Special MVP 例外**：'CUDA' 由 `tts_extra_devices()` 追加
        #   ⇒ 它是 **PyTorch+CUDA 边车**（**不是** OV 设备 ⇒ OV 推理精度
        #   **不适用**）⇒ 只列**一档**（不重复 f32/f16）。
        _cuda_extra = str(dev).upper() == 'CUDA'
        for prec in (TTS_PRECISIONS[:1] if _cuda_extra else TTS_PRECISIONS):
            if device_config.check_precision(dev, prec):
                continue                   # 例如 NPU + f32 ⇒ 不出现
            prob = _tts_device_problem(dev, prec)
            if prob:
                # 🔴 实测不可用（集显 f16 失控）⇒ **不列**
                slot = skipped.setdefault(dev, {'precs': [], 'why': prob})
                slot['precs'].append(prec.upper())
                continue
            if _cuda_extra:
                # 🔴🔴🔳 Special MVP：包内自带 NV5050 的 CUDA 环境
                note = ('✅ Special MVP：包内自带 NV5050 的 PyTorch+CUDA 环境 ⇒ '
                        '语音输出由 NVIDIA 独显推理（实测首包 ≈1.7 s、RTF≈0.9）')
            elif str(dev).upper() == 'NPU':
                # 🔴 APP-052 ②：去掉 markdown 星号（原样显示 `**推荐**`）
                note = '✅ 实测可用（端到端合成 PASS，RTF≈1.16）⇒ 推荐'
            else:
                # 🔴 APP-052 ②：去掉 markdown 星号（原样显示 `**也能播出声音**`
                #   与 `**f16 会失控所以不在此列**`）
                note = ('⚠️ 实测本机集显 f32 能合成、也能播出声音，但很慢'
                        '（首包 30 s 量级）⇒ 实时朗读不推荐；'
                        '半精度（f16）会失控所以不在此列')
            label = f'{device_config.device_label(dev)} · {prec.upper()}'
            out.append(dict(id=f'{dev}@{prec}',
                            label=label,
                            device=dev, precision=prec, fixed=False, note=note))
    if skipped and out:
        detail = '；'.join(
            f'{device_config.device_label(d)}'
            + (f' · {"/".join(v["precs"])}' if v['precs'] else '')
            + f'：{v["why"]}'
            for d, v in skipped.items())
        # 🔴 说明挂在**第一个**可用选项上（保证用户一定看得到）
        out[0]['note'] = ((out[0].get('note') + '　') if out[0].get('note')
                          else '') + ('🔴 已从语音输出列表移除（实测不可用）：'
                                      + detail)

    # 🔴🔴🔳 **APP-098 一.1：TTS 的 CUDA（PyTorch）后端整条删掉**
    #   （reviewer 原话：「语音…也去掉所有 NVIDIA/CUDA 选项…CUDA TTS」）
    #   ⚠️ 旧实现有**三种**行为（APP-061② 置灰 / APP-062③ D3 客户包不列 /
    #      开发机照旧列出）⇒ 现在**统一为「不列」**。
    #   🔴 依据：CUDA TTS 依赖**包外**的独立 venv（torch 不进包），
    #      客户机上**根本不存在** ⇒ 列出来只会诱导用户选了以后才发现没声音。
    #   ⇒ 两种包（MiniMVP / 完整版）**都不出现** ⇒ 行为一致、无灰项。
    #
    # 🔴🔴🔳 **APP-118 §1 的例外（完整版 v2.5 = 全集）**：完整版包**自带**
    #   `cuda_env/` ⇒ `package_profile.allow_cuda()` 为 True
    #   ⇒ **有 NVIDIA 卡的机器上「CUDA」档会出现**。
    #   ⚠️ **没有 NVIDIA 卡时**：档**不出现**，但**必须给出原因**
    #     （reviewer：「没有 NVIDIA 卡时隐藏或置灰，**并给出原因**，
    #       **不能启动失败**」）⇒ 下面把原因挂到第一个可用选项的 note 上。
    try:
        import package_profile
        _allow_cuda = package_profile.allow_cuda()
    except Exception:
        _allow_cuda = False
    if _allow_cuda and 'CUDA' not in [str(o.get('device', '')).upper()
                                      for o in out]:
        _why = ''
        try:
            if not device_config.has_nvidia_gpu():
                _why = ('本机未检测到 NVIDIA 显卡 ⇒ 已隐藏「CUDA」档'
                        '（其余语音输出后端照常可用）')
            else:
                import tts_cuda
                if not tts_cuda.available():
                    _why = '包内 CUDA 环境不完整 ⇒ 已隐藏「CUDA」档'
        except Exception:
            _why = ''
        if _why and out:
            out[0]['note'] = ((out[0].get('note') + '　') if out[0].get('note')
                              else '') + ('ℹ️ ' + _why)
    return out

# Qwen3-ASR 模型内置 support_languages（见 models/hf/config.json），
# 这里列出全部 30 种。值必须是模型认识的**英文名**（不是 ISO 代码），
# 因为它会被拼进 prompt 后缀「language {name}<asr_text>」。
ASR_LANGS = (
    'Chinese', 'English', 'Cantonese', 'Arabic', 'German', 'French',
    'Spanish', 'Portuguese', 'Indonesian', 'Italian', 'Korean', 'Russian',
    'Thai', 'Vietnamese', 'Japanese', 'Turkish', 'Hindi', 'Malay',
    'Dutch', 'Swedish', 'Danish', 'Finnish', 'Polish', 'Czech',
    'Filipino', 'Persian', 'Greek', 'Romanian', 'Hungarian', 'Macedonian',
)

# 中文显示名（其余语种直接用英文名，模型侧与界面侧一致，省去一层映射）
ASR_LANG_LABELS = {
    'Chinese': '中文', 'English': 'English', 'Cantonese': '粤语',
    'Korean': '한국어', 'Japanese': '日本語',
}

# 「自动检测」：不往 prompt 里塞语种提示，交给模型自己判断
ASR_LANG_AUTO = 'auto'


def asr_lang_label(name):
    """语种英文名 -> 界面显示文本。"""
    if name == ASR_LANG_AUTO:
        return '自动检测'
    return ASR_LANG_LABELS.get(name, name)


def _fmt_num(v, nd=2):
    """🔴🔴🔴 APP-061③(a)：**遥测数字格式化**（None ⇒ `—`）。

    🔴 **为什么要有**：30 s 遥测行是**机器可算**的
      ⇒ 缺值必须统一写成 `—`（不能写成 `None` / `nan` / 空串）
      ⇒ 验收脚本正则提取时才不会误判。
    """
    try:
        if v is None:
            return '—'
        f = float(v)
        if f != f:                      # NaN
            return '—'
        return ('%.' + str(int(nd)) + 'f') % f
    except Exception:
        return '—'


def _init_draft_flag(args):
    """草稿译文的初始开关状态。

    优先级：命令行 --mt-draft > 环境变量 LIVECAP_DRAFT=1 > 默认**关闭**。
    默认关闭 = 只翻译已经定稿的文本；草稿每 1.5s 要翻近一整句 partial，
    是 GUI 下 ASR 积压的主要来源（关掉 RTF +0.042，打开 1.5s 间隔 +0.144）。
    """
    if getattr(args, 'mt_draft', False):
        return True
    return os.environ.get('LIVECAP_DRAFT') == '1'


def _frame_db_series(x, frame_ms=30, hop_ms=10):
    """逐帧 RMS→dB 序列（与 seg_stream._frame_rms 同参数）。

    C-105 的相对阈值保护期要用「段内语音电平」，需要帧级能量序列。
    这里独立实现（而不是 import seg_stream），是为了让 live_caption_app
    的判据不依赖 seg_stream 的内部实现细节。
    """
    if x is None or x.size == 0:
        return np.zeros((0,), dtype=np.float64)
    n = int(frame_ms * SR / 1000)
    h = int(hop_ms * SR / 1000)
    if n <= 0 or h <= 0:
        return np.zeros((0,), dtype=np.float64)
    if x.shape[0] < n:
        pad = np.zeros(n - x.shape[0], dtype=x.dtype)
        x = np.concatenate([x, pad])
    nf = (x.shape[0] - n) // h + 1
    sq = x.astype(np.float64) ** 2
    cs = np.concatenate(([0.0], np.cumsum(sq)))
    out = np.empty(nf, dtype=np.float64)
    for i in range(nf):
        s = i * h
        out[i] = 20.0 * np.log10(np.sqrt((cs[s + n] - cs[s]) / n + 1e-12) + 1e-7)
    return out



def _norm_word(w):
    return str(w).strip('.,!?;:，。！？；：').lower()


# ── 段接缝重复词消除（APP-012② / APP-014①）─────────────────────────
#
# 🔴🔴 **问题（ASR-006 §2 实测）**：rule1 的切点会**穿过一个词**，
#    前后两段都把这个词转写出来（例：`...future technology | technology needs...`）。
#
# 🔴🔴 **旧 `stitch()` 的致命缺口**：它只试 n=3,2 —— 而**实测接缝重复
#    绝大多数是 n=1（单个词）**！61 分钟 A/B 两组离线实测
#    （`results/app/app024_seam_diag.py`，素材 reports/asr004_ab/segments_{A,B}.json，
#    段边界由**真实 Segmenter** 判定 ⇒ 与 App 实时路径逐点一致）：
#      A 组：536 对相邻段 → n≥3: **0**、n=2: **0**、n=1: **36**
#      B 组：557 对相邻段 → n≥3: **0**、n=2: **0**、n=1: **42**
#    ⇒ 旧 stitch **一次都没命中过** ⇒ 重复词 100% 漏到用户屏幕上。
#
# ✅ 修法：**整词级 n-gram 去重**（n = 3 → 2 → 1），
#    命中就删掉新段开头的重复词。
#
# 🔴🔴🔴 **n=1 的判据（本轮实测重新设计，替换掉原先的「停用词表」方案）**：
#   原方案用「英文停用词表」做安全阀，**方向是错的** ——
#   `app024_stopword_audit.py` 实测：被它挡掉的 15(A)/18(B) 处**全是真缺陷**
#   （切点正好落在词中间）：
#     ...our strategy will and has | has been to maximize the overall result.
#     ...And the scale is | is very important.
#     ...a different perspective on that approach. So | So this was just a summary.
#   ⇒ 停用词表把**真缺陷**当成了「真内容」⇒ 漏掉一半以上的真缺陷。
#
#   ✅ **新判据（两个可观测特征，实测有效）**：
#     ① **后段首词是大写开头、而前段末尾词不是** ⇒ 后段**重新起句**
#        （ASR 给新句首字母大写）⇒ 强特征「切点穿词」；
#        典型：`〔会议片段已移除〕`、
#               `〔会议片段已移除〕`
#     ② **前段末尾不是句末标点**（`.` `?` `!` `。` `！` `？`）
#        ⇒ 同一句话被切成两半 ⇒ 「切点穿词」；
#        反之若有句末标点 ⇒ 上一句说完了，新句又说了同一个词 ⇒ **真内容**。
#
#   ⚠️ **上面的示例句已脱敏**（2026-10-25）：原先直接引用内部会议转写片段，
#      被内部素材闸门（`check_internal_material.py`）在打包前拦下
#      ⇒ 全部换成语义等价的合成句，**判据逻辑不受影响**。
#
#   📊 **量化（独立参照 c048 adaptive，语料级配对 bootstrap K=40/5000 次，
#      `results/app/app024_seam_rule_wer.py`）**：
#      A 组 6.055% → 6.013%   Δ = −0.043 pp  CI [−0.077, −0.009] ⇒ 上界<0 改善
#      B 组 5.851% → 5.791%   Δ = −0.060 pp  CI [−0.102, −0.026] ⇒ 上界<0 改善
#   ⇒ 显著改善，且比「无安全阀」更保守（少误删）。
#
# ⚠️ **不要误读这个收益的量级**：它只覆盖 ASR-006 所述 **+2.6pp** 缺口的
#    **约 3%** ⇒ **接缝去重不是 +2.6pp 的主因**（主因是段首/段尾的**插入**
#    本身，ASR 侧记的是多 178 个）。详见 STATUS_APP §32。
#
# 🔴 **已删掉的「字符级重叠裁剪」**：原在制品里有 `_stitch_char_overlap()`
#    + 注释提到的 `stitch_pair()`，但 **stitch_pair 根本不存在**，
#    且实时路径上 `stitch()` 只有 `prev_words`（前 3 个词）**没有 prev_text**
#    ⇒ 该分支**无生效路径**；实测 A/B 两组**字符级命中 0 次**
#    （真缺陷全是整词级 n=1）⇒ 整段移除，避免留下「看着有、其实没生效」的代码。
#
#   * 开关：`LIVECAP_STITCH_SEAM=0` 可**完全退回旧行为**（只试 n=3,2；**默认开**）。

# 接缝整词去重的最大 n（3 → 2 → 1）
STITCH_MAX_NGRAM = int(os.environ.get('LIVECAP_STITCH_MAX_NGRAM', '3'))
# 接缝去重总开关（1=开，0=退回旧行为）
STITCH_SEAM_ENABLED = os.environ.get('LIVECAP_STITCH_SEAM', '1') not in ('0', 'false', 'False')

# 🔴 **句末标点集**（判据②用）：前段末尾是这些字符 ⇒ 上一句说完了
_STITCH_SENT_END = '.?!。！？；…'


def _stitch_is_capitalized(w: str) -> bool:
    """词是否**首字母大写**（后段重新起句的特征）。"""
    return bool(w) and w[0].isupper()


def _stitch_tail_is_sentence_end(prev_text: str) -> bool:
    """前段末尾是否为**句末标点**（⇒ 上一句说完了 ⇒ 新句重说 ⇒ 真内容）。"""
    t = (prev_text or '').rstrip()
    return bool(t) and t[-1] in _STITCH_SENT_END


def _stitch_is_cut_through_word(prev_text, prev_word: str,
                                cur_word: str) -> bool:
    """判定「这次 n=1 重复」是不是**切点穿词**（真缺陷）造成的。

    🔴 **判据（实测验证，见文件头注释）**：
       ① 后段首词大写开头、而前段末尾词不是 ⇒ 后段重新起句 ⇒ 切点穿词；
       ② 前段末尾**非**句末标点 ⇒ 同一句被切开 ⇒ 切点穿词。
       ⇒ 任一成立即判为「切点穿词」（该删）。

    🔴 **`prev_text` 为 None 时只判据①**（判据②需要标点信息，
       没有就不能用 ⇒ 宁可漏删也不误删；空串 '' 同理**不能**当「无标点」用，
       否则判据②恒成立 ⇒ 退化成最激进的「无安全阀」档）。
    """
    if _stitch_is_capitalized(cur_word) and not _stitch_is_capitalized(prev_word):
        return True
    if not prev_text:
        return False
    if not _stitch_tail_is_sentence_end(prev_text):
        return True
    return False


class Segmenter:
    """在线切段规则（只看已累计的音频）。

    两条规则，**任一**满足就切段：

    1. **常规规则**（原 mic_asr_app 的做法）：段长 ≥ ``MIN_SEG_SEC``(6 s)
       且最近 ``SIL_LOOKBACK_SEC``(3 s) 内有 ≥300 ms 静音；段长 ≥
       ``MAX_SEG_SEC``(20 s) 硬切。

    2. **静音超时规则**（C-103 新增，解决「说完话迟迟不定稿」）：
       段尾检测到连续 ≥ ``SILENCE_CUT_SEC``(0.8 s) 的静音就立即切段，
       不管段长够不够 6 秒。

    ★ C-109：``MIN_SEG_SEC`` 由 12s 降到 **6s**。
       12s 门槛是「等满 12 秒才定稿」的计时器兜底，实测它切出了 **94.2%**
       的段 —— 引擎基本没在做「按停顿切」，白字要等满 12 秒。
       降到 6s 后（61 分钟真实演讲）：段长 p50 12.16s → **6.40s**，
       白字提前中位 0.64s → **5.12s**，规则2 切点仍 23/23 全安全、空段 0。

    为什么需要第 2 条：原规则只在段长够长后才去看静音。短语音
    （会议里一句「好的」大约 1–3 秒）说完后，用户要干等到累积满门槛
    才能看到定稿（实测 3 秒语音等 5.8 秒、5 秒语音等 5.2 秒），
    字幕不转白、译文也跟着卡住。

    第 2 条不会损失识别质量：切段点落在静音区，音频内容已经解码完，
    提前收尾得到的文本与等满门槛的结果一致（实测逐字相同）。

    为什么要 ``SILENCE_TAIL_GUARD_SEC`` 保护：刚开口的第一个音节
    （如爆破音 /b/、/p/）本身能量低，可能被误判成静音。保护期内的
    静音不足以切段，避免把第一个字切到下一段。

    为什么要 ``_has_speech()`` 空段守卫（C-108）：降门槛后容易切出
    纯静音段 —— 判别依据不是能量电平，而是「有没有成段的连续语音」。
    """

    def __init__(self):
        from seg_stream import find_silence_in_range, find_trailing_silence
        self._find = find_silence_in_range
        self._trail = find_trailing_silence

    def due(self, acc):
        n = acc.shape[0]
        dur = n / SR
        if dur >= MAX_SEG_SEC:
            return True
        # 空段守卫（C-108）：段内必须有成段的连续语音才允许切段。
        # 放在最前面统一把关 —— 规则1/规则2 都可能切出纯静音段。
        if not self._has_speech(acc):
            return False
        # 规则 2：静音超时（优先判定，短段靠它出定稿）
        # ★ 2026-10-23 §10：加一道「空段拒切」防护 —— 静音门限抬高会切出
        # 「安静但连续」的短段（实测 1.28s 段里 1.08s 是静音）
        # ⇒ ASR 会产出一句无意义内容。拒切后段继续累积，仍可走规则1。
        if self._silence_tail(acc):
            if self._speech_ratio_ok(acc):
                return True
        # 规则 1：常规规则
        if dur < MIN_SEG_SEC:
            return False
        if not self._speech_ratio_ok(acc):
            return False
        start = max(0, int((dur - SIL_LOOKBACK_SEC) * SR))
        # ★ 2026-10-23 §10：静音门限**相对化**（原来这里是硬编码 -40.0）
        sil_db = self._silence_threshold(acc)
        return self._find(acc, start_sample=start, end_sample=n,
                          silence_db=sil_db, min_silence_ms=300) is not None

    # ── 相对门限（2026-10-23 §10）────────────────────────────────
    def _speech_ratio_ok(self, acc):
        """空段拒切：这一段是否含有**足够的语音覆盖**（§10，相对口径）。

        判据（**相对**，与输入电平无关）：
          * 语音门限 = 段内 p90 − ``SPK_REL_DROP_DB``(18dB)
          * 语音覆盖率 = 帧 > 该门限的占比
          * 覆盖率 ≥ ``SEG_MIN_REL_COVER``(40%) → 放行
          * 段内 p90 ≤ ``SPK_REL_MIN_SPEECH_DB``(-60dBFS)
            ⇒ 整段极弱（纯底噪 / 数字静音）→ 放行
          * 否则拒切（段继续累积）

        为什么必须相对化：绝对电平口径**在原理上**无法区分
        「轻声说话」与「安静」——把增益调低 10dB 后二者不可分辨。
        实测绝对语音占比在 gain=0.3 的正常段只有 0.8%~6%，
        用它拒切会把麦克风场景打死（>12s 从 0% 退化到 23.4%）。

        实测区分度（12 分钟真实演讲，真实 due() 产生的段）：
          真空段（gain=1.0，2 个）：相对覆盖率 0.317 / 0.379
          正常段（gain=1.0 / 0.5 / 0.3 / 0.1）：全部 ≥ 0.425
        ⇒ 阈值 0.40 能干净分开。
        """
        if SEG_MIN_REL_COVER <= 0:
            return True
        f = _frame_db_series(acc)
        if f.size == 0:
            return True
        p90 = float(np.percentile(f, 90))
        if p90 <= SPK_REL_MIN_SPEECH_DB:
            return True                    # 整段极弱 → 放行
        thr = max(p90 - SPK_REL_DROP_DB, SPK_REL_FLOOR_DB)
        cover = float((f > thr).mean())
        return cover >= SEG_MIN_REL_COVER

    def _silence_threshold(self, acc):
        """本段的静音门限（dBFS），锚定到「这一段自己的说话电平」。

        旧行为是常量 ``SILENCE_DB``(-40dBFS)，**绝对**阈值。它在两种
        场景下失效（实测见 STATUS §9）：

        * 持续背景声（视频回环）：底噪被撑到 -40dBFS 以上 ⇒ 永远
          判不出静音 ⇒ 规则1/规则2 都不触发 ⇒ 只剩 20s 硬切。
        * 电平偏低（麦克风）：见 ``_has_speech``。

        新判据：``silence_db = 段内 30ms 帧能量 p90 - SIL_REL_DROP_DB``
        （默认 -12dB）。

        ⚠️ 与 C-105 保护期的「绝对 ∪ 相对」**方向相反**：那里是
        「只放宽不收紧」，这里必须**只取相对** —— 因为绝对 -40dBFS
        恒比相对值更严格，取 min/取严 会退回绝对判据、在回环上完全
        无效（实测 62.5% 的间隔仍 >12s，与现状逐位相同）。
        """
        if not SIL_REL_ENABLED:
            return SILENCE_DB
        f = _frame_db_series(acc)
        if f.size == 0:
            return SILENCE_DB
        p90 = float(np.percentile(f, 90))
        if p90 < SIL_REL_MIN_SPEECH_DB:
            # 数字静音（回环无播放时全零，帧 dB max=-119dB）或纯噪声段
            # → 相对判据不可用，退回绝对阈值。
            return SILENCE_DB
        rel = p90 - SIL_REL_DROP_DB
        if SIL_REL_MODE == 'max':
            # 混合模式：取两者中**更宽松**（门限更高 = 更多帧算静音）。
            # 安静输入（p90 低）时绝对判据更宽松 → 保留旧行为；
            # 背景声输入时相对判据更宽松 → 相对判据生效。
            return max(rel, SILENCE_DB)
        return rel

    def _has_speech(self, acc):
        """段内是否存在「成段的连续语音」（C-108 空段守卫 + §10 相对分支）。

        **绝对分支**（旧行为，保留为**一票通过**）：
        30ms 帧能量连续 ≥ ``SEG_MIN_SPEECH_RUN_MS``(200ms) 的帧
        都高于 ``SEG_SPEECH_FRAME_DB``(-35dB)。

        **相对分支**（2026-10-23 §10 新增）：解决「电平偏低」失效模式 ——
        麦克风电平整体偏低时（如增益 0.3），绝对阈值 -35dBFS 永远达不到
        ⇒ 守卫恒 False ⇒ 在 ``due()`` 最前面短路 ⇒ 只剩 20s 硬切
        （实测 100% 的间隔 = 20.48s）。相对分支把判据锚定到段内 p90：
        ``v > p90 - SPK_REL_DROP_DB``（默认 -18dB），且帧还要高于
        ``SPK_REL_FLOOR_DB``（绝对地板，防止纯噪声被当成语音）。

        两分支取**并集**（只放宽不收紧）⇒ 基线行为不会退化。

        为什么要连续而不是看电平：单个噪声突发（9 帧连续 -36dB）就能把
        「段内 p90 电平」拉到 -40dB 以上，让基于电平的判据误放行；
        而真正的语音必然连续上百毫秒以上。
        """
        if SEG_MIN_SPEECH_RUN_MS <= 0:
            return True
        f = _frame_db_series(acc)
        if f.size == 0:
            return False
        need = max(1, SEG_MIN_SPEECH_RUN_MS // 10)   # hop 10ms
        # 绝对分支（一票通过）
        run = 0
        for v in f:
            if v > SEG_SPEECH_FRAME_DB:
                run += 1
                if run >= need:
                    return True
            else:
                run = 0
        # 相对分支
        if not SPK_REL_ENABLED:
            return False
        p90 = float(np.percentile(f, 90))
        if p90 < SPK_REL_MIN_SPEECH_DB:
            return False                      # 数字静音/纯噪声段
        thr = max(p90 - SPK_REL_DROP_DB, SPK_REL_FLOOR_DB)
        run = 0
        for v in f:
            if v > thr:
                run += 1
                if run >= need:
                    return True
            else:
                run = 0
        return False

    def _silence_tail(self, acc):
        """段尾是不是已经安静了足够久（且确实有语音内容）。

        判定方式：找**紧贴音频末尾**的那段连续静音（``find_trailing_silence``），
        要求

          * 静音长度 ≥ ``SILENCE_CUT_SEC``（说话确实停了）；**且**
          * 静音起点之前有语音 —— 即「静音开始」这个点往前
            ``SILENCE_TAIL_GUARD_SEC`` 内有实际声音。

        最后一条是「保护期」：说话刚开口时，第一个音节（尤其爆破音
        /b/ /p/）本身能量就低，可能被静音检测当成静音。如果不保护，
        刚开口就会被误判成「说完了」而切段。

        注意保护期是相对**静音起点**算的，不是相对音频末尾 —— 末尾本来
        就是静音的。

        保护期的判据（C-105）—— **绝对 ∪ 相对**，取并集：
          * 绝对：probe_db > SILENCE_DB(-40dB)  ← 旧判据，一票通过
          * 相对：probe_db > 段内语音电平(p90) - GUARD_REL_DROP_DB
        取并集是为了**只放宽、不收紧**：相对判据单独用会比绝对判据更严
        （实测 drop≤12 会丢掉基线本来能切的切点），必须以绝对判据兜底。
        """
        n = acc.shape[0]
        if n < int(SR * 0.5):
            return False                       # 太短，噪声而已
        # 窗口要比判定阈值再宽一点，保证「末尾静音」完整落在窗口里
        win = int(SR * (SILENCE_CUT_SEC + SILENCE_TAIL_GUARD_SEC + 0.5))
        start = max(0, n - win)
        # ★ 2026-10-23 §10：静音门限相对化（与 due() 规则1 共用同一门限）
        sil_db = self._silence_threshold(acc)
        span = self._trail(acc, start_sample=start, end_sample=n,
                           silence_db=sil_db,
                           min_silence_ms=int(SILENCE_CUT_SEC * 1000))
        if span is None:
            return False
        sil_start, _sil_end = span
        # 静音起点往前 SILENCE_TAIL_GUARD_SEC 必须有语音
        guard = int(SR * SILENCE_TAIL_GUARD_SEC)
        probe_start = max(0, sil_start - guard)
        if probe_start >= sil_start:
            return False
        probe = acc[probe_start:sil_start]
        if probe.size == 0:
            return False
        rms = float(np.sqrt(float(np.mean(probe.astype(np.float64) ** 2)) + 1e-12))
        db = 20.0 * float(np.log10(rms + 1e-7))
        # 绝对判据（旧行为，保留）
        if db > SILENCE_DB:
            return True
        if not GUARD_REL_ENABLED:
            return False
        # 相对判据：把阈值锚定到「这一段自己的说话响度」。
        # 段内语音电平取静音起点之前的 30ms 帧能量 90 分位。
        seg_db = _frame_db_series(acc[:sil_start])
        if seg_db.size == 0:
            return False
        speech_db = float(np.percentile(seg_db, 90))
        if speech_db < GUARD_REL_MIN_SPEECH_DB:
            return False                      # 这段基本是噪声，不放行
        return db > speech_db - GUARD_REL_DROP_DB


def stitch(prev_words, text, prev_text=None):
    """段接缝去重：下一段开头与上一段末尾重复的词删掉。

    🔴🔴 **为什么必须扩到 n=1**（APP-012② / APP-014①）：
    61 分钟 A/B 两组离线实测（`results/app/app024_seam_diag.py`），**接缝重复
    几乎全是 n=1（单个词）**：
    A 组 536 对相邻段 → n≥3: 0 / n=2: 0 / n=1: **36**；
    B 组 557 对相邻段 → n≥3: 0 / n=2: 0 / n=1: **42**。
    ⇒ 旧实现（只试 3、2）**一次都没命中过**。

    判据（**顺序固定**）：

    ① **整词级 n-gram**（n = STITCH_MAX_NGRAM → … → 1）：
       前段末尾 n 个词 == 后段开头 n 个词 ⇒ 删掉后段开头的这 n 个词。
       🔴 n=1 有**判据**（`_stitch_is_cut_through_word`）：只有当
       「后段重新起句（首字母大写）」**或**「前段末尾非句末标点」时
       才算「切点穿词」才删；否则是真内容（上一句说完了，新句又说一遍）。

    ⚠️ **`prev_text` 现在是必需的信息**（判据②要用前段末尾的标点信息）：
       调用方**必须**传前段的完整文本；传 None / 空串时退化为「只信判据①」
       （宁可漏删也不误删）。

    🔴 **开关语义**（`LIVECAP_STITCH_SEAM`，默认 **1**）：
       `0` ⇒ **完全退回旧行为**（只试 n=3,2，**不做 n=1**）
       —— 注意不是「跳过判据」，而是「连 n=1 都不做」；
       「跳过判据」反而会**更激进**（最激进档），与「关掉」的语义相反。
    """
    if not text:
        return text
    if not prev_words:
        return text

    words = text.split()
    nw = [_norm_word(w) for w in words]
    prev = [_norm_word(w) for w in prev_words]

    # 🔴 开关关闭 ⇒ 退回旧行为：**下限抬到 2**（旧实现只试 n=3,2，不做 n=1）
    #   注意是「下限」不是「上限」—— 旧行为保留了 n=3 的去重能力。
    min_n = 1 if STITCH_SEAM_ENABLED else 2
    max_n = STITCH_MAX_NGRAM

    # ── ① 整词级 n-gram：n 从大到小 ──
    for n in range(min(max_n, len(words)), min_n - 1, -1):
        if len(nw) < n or len(prev) < n:
            continue
        if prev[-n:] != nw[:n]:
            continue
        # 🔴 n=1 用「切点穿词」判据决定删不删
        if n == 1 and STITCH_SEAM_ENABLED:
            if not _stitch_is_cut_through_word(prev_text, prev_words[-1],
                                                words[0]):
                continue
        rest = words[n:]
        return ' '.join(rest) if rest else text
    return text


# ── OpenVINO 引擎（Intel GPU / NPU）────────────────────────────────────
class OVEngine:
    """把 streaming_transcribe 包装成增量引擎（逻辑同 mic_asr_app.StreamingEngine）。"""

    def __init__(self, key, on_log=print, force_language=None, device=None):
        from seg_stream import _make_segment_state
        from streaming_asr import (streaming_transcribe, finish_streaming_transcribe,
                                   parse_asr_output, _normalize_punct_by_context)
        self.key, self.cfg = key, active_asr_engines()[key]
        # 用户显式选的设备优先（APP-004 第 3 条）；NPU 档忽略（all-NPU 后端写死）。
        if device and self.cfg['kind'] == 'ov':
            self.cfg = dict(self.cfg)
            self.cfg['device'] = device
        self._st, self._finish = streaming_transcribe, finish_streaming_transcribe
        self._parse, self._norm = parse_asr_output, _normalize_punct_by_context
        self._make_state = _make_segment_state
        self.seg = Segmenter()
        # ASR 识别语种：None = 自动检测。用户在下拉里改语种后要重新建 state
        # （语种是拼进 prompt 的，state 里已经缓存了 prompt_raw）。
        self.force_language = force_language
        t0 = time.perf_counter()
        enc = _model_path(self.cfg['enc'])
        dec = _model_path(self.cfg['dec'])
        if self.cfg['kind'] == 'ov':
            from segment_encoder_backend import SegmentEncoderOVBackend
            on_log(f'加载 {self.cfg["label"]}（{self.cfg["dec"]}）…')
            self.backend = SegmentEncoderOVBackend(
                encoder_dir=enc, decoder_dir=dec, device=self.cfg['device'],
                precision='f16', cache_dir=_cache('ov_cache'))
            self.device_desc = self.cfg['device']
        elif self.cfg['kind'] == 'asr06b':
            # 🔴🔴🔳 **APP-101/102/103：Qwen3-ASR-0.6B stateful（KV cache）后端**
            # ⚠️ NPU 上 decoder 需 NPU_USE_NPUW / NPUW_LLM（B-kit bk_run 口径）；
            #    encoder 不带 NPUW 属性。每次 generate 新建 InferRequest + reset_state。
            # ⚠️ dev 侧可用 LIVECAP_ASR_BACKEND_MODULE 切到无 KV 的旧基线模块
            #    （该模块只在开发树，客户包内不存在，也不出现在 GUI / --check）。
            import importlib
            _mod_name = os.environ.get('LIVECAP_ASR_BACKEND_MODULE',
                                       'asr06b_stateful_backend')
            _backend_cls = importlib.import_module(_mod_name).BACKEND_CLASS
            on_log(f'加载 {self.cfg["label"]}（Qwen3-ASR-0.6B stateful INT8 / KV cache）…')
            self.backend = _backend_cls(
                encoder_dir=enc, decoder_dir=dec,
                tokenizer_dir=_model_path('asr06b-tokenizer'),
                embed_npy=_model_path('embed_tokens_06b_f16.npy'),
                device=self.cfg['device'],
                precision='f16',
                cache_dir=_cache('ov_cache' if self.cfg['device'] != 'NPU'
                                 else 'npu_cache'))
            self.device_desc = self.cfg['device']
        else:
            import npu_embeds_backend
            from npu_delivery_backend import make_delivery_all_npu_backend
            npy = _model_path('qwen3-lm-int8sym-cleanie-ov/embed_tokens_f16.npy')
            npu_embeds_backend._load_embed_table = \
                lambda: np.asarray(np.load(npy), dtype=np.float32)
            on_log(f'加载 {self.cfg["label"]}（首次编译 NPU 模型可能要 1–2 分钟）…')
            self.backend = make_delivery_all_npu_backend(
                encoder_dir=enc, decoder_dir=dec,
                tokenizer_dir=_model_path('ov-int8-past'),
                npu_cache=_cache('npu_cache'))
            self.device_desc = 'NPU'
        self.load_s = time.perf_counter() - t0
        self._last_words = []
        # 🔴 前段的**完整文本**（接缝判据②需要看末尾的标点）⇒ 必须保留
        self._last_text = ''
        self.stats = dict(chunks=0, segs=0, proc_s=0.0, wall_s=0.0, lag_ms=None)
        self.reset()

    def reset(self):
        self.state = self._make_state(self.backend, unfixed_chunk_num=0, unfixed_token_num=5,
                                      chunk_size_sec=CHUNK_SEC,
                                      force_language=self.force_language)
        self.state.diag_log = []
        self.cur_text = ''
        self.cur_lang = ''

    def set_force_language(self, lang):
        """设置 ASR 识别语种（None/'' = 自动检测）。

        语种是通过 prompt 后缀「language {lang}<asr_text>」注入的，
        而 prompt_raw 在建 state 时就固定了，所以换语种必须重建 state。
        重建会清掉当前累积的音频与已识别文本，所以只在**没有正在识别**时调用。
        """
        if (lang or None) == (self.force_language or None):
            return False
        self.force_language = lang or None
        self.reset()
        return True

    def feed(self, pcm, t_capture):
        pre = self.state.chunk_id
        t0 = time.perf_counter()
        self._st(self.backend, pcm, self.state, max_new_tokens=32,
                 rollback_punctuation=False, enable_hallucination_reset=False,
                 adaptive_budget=True)
        self.stats['wall_s'] += time.perf_counter() - t0
        n_new = self.state.chunk_id - pre
        if n_new <= 0:
            return None
        self.stats['chunks'] += n_new
        self.stats['proc_s'] += n_new * CHUNK_SEC
        self.stats['lag_ms'] = (time.perf_counter() - t_capture) * 1000
        # 🔴 APP-099 四.3(d)：lang 以前被丢掉 ⇒ 现在留下来给 MT 当 src_hint
        self.cur_lang, self.cur_text = self._parse(
            self.state._raw_decoded, user_language=None)
        outs = []
        while self.seg.due(self.state.audio_accum):
            outs.append(self._close_segment())
            if self.state.audio_accum.shape[0] == 0:
                break
        return ''.join(outs) if outs else None

    def _finalize(self):
        st = self.state
        cur_ids = self.backend.tokenizer.encode(st._raw_decoded)
        end_idx = max(1, len(cur_ids) - int(st.unfixed_token_num))
        prefix = self.backend.tokenizer.decode(cur_ids[:end_idx]).split('|')[0]
        gen = self.backend.generate_with_prefix(st, st.audio_accum, prefix, 64)
        gen = self._norm(gen).replace('\ufffd', '')
        st._raw_decoded = ((prefix + gen) if prefix else gen).split('|')[0]
        self.cur_lang, txt = self._parse(st._raw_decoded, user_language=None)
        return txt.split('|')[0]

    def _close_segment(self):
        carry = self.state.buffer.copy()     # 未解码残余（chunk 边界之后）交给下一段
        # 🔴 必须传 prev_text（接缝判据②要看前段末尾的标点）
        final = stitch(self._last_words, self._finalize(), self._last_text)
        if final.split():
            self._last_words = final.split()[-3:]
            self._last_text = final
        self.stats['segs'] += 1
        self.reset()
        self.state.buffer = carry
        return final

    def flush(self):
        st = self.state
        if st.audio_accum.shape[0] == 0 and st.buffer.shape[0] == 0:
            return None
        # 🔴 必须传 prev_text（接缝判据②要看前段末尾的标点）
        final = stitch(self._last_words,
                       self._finish(self.backend, st, max_new_tokens=64),
                       self._last_text)
        self.stats['segs'] += 1
        self.reset()
        self._last_words = []
        self._last_text = ''
        return final

    @property
    def rtf(self):
        s = self.stats
        return s['wall_s'] / s['proc_s'] if s['proc_s'] > 0 else 0.0

    def close(self):
        self.backend = None
        gc.collect()


# ── CUDA 引擎（audio.cpp 流式进程）──────────────────────────────────────
class _CudaProc:
    """一个 audiocpp_cli 流式会话：stdin 收 s16le PCM，stdout 逐条给 partial_text。"""

    def __init__(self, gguf, force_language=None):
        cmd = [CUDA_CLI, '--task', 'asr', '--family', 'confucius4_r2t2',
               '--model', os.path.join(CUDA_DIR, 'models', gguf), '--backend', 'cuda',
               '--mode', 'streaming', '--audio', '-', '--input-format', 's16le',
               '--input-rate', '16000', '--input-channels', '1',
               '--session-option', 'chunk_size_ms=640',
               '--session-option', 'unfixed_chunk_num=0',
               '--session-option', 'unfixed_token_num=5',
               '--session-option', 'max_tokens=32']
        # 语种提示：audiocpp_cli 用 --language <code>，与 OV 侧一样传模型认识的
        # 英文名（Chinese/English/…）。不指定就是自动检测。
        if force_language:
            cmd += ['--language', force_language]
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, bufsize=0, creationflags=flags)
        self.partial = ''
        self.final = None
        self.ready = threading.Event()      # 模型加载完成、开始读 stdin
        self.done = threading.Event()
        self.last_out = None                 # 最近一次收到 partial 的时间
        self.err_tail = []
        threading.Thread(target=self._read_out, daemon=True).start()
        threading.Thread(target=self._read_err, daemon=True).start()

    def _read_out(self):
        for raw in iter(self.p.stdout.readline, b''):
            s = raw.decode('utf-8', 'replace').rstrip('\r\n')
            if s.startswith('audio_input='):
                self.ready.set()
            elif s.startswith('partial_text='):
                self.partial += s[len('partial_text='):]
                self.last_out = time.perf_counter()
            elif s.startswith('text_output='):
                self.final = s[len('text_output='):]
        self.ready.set()
        self.done.set()

    def _read_err(self):
        for raw in iter(self.p.stderr.readline, b''):
            self.err_tail = (self.err_tail + [raw.decode('utf-8', 'replace').rstrip()])[-20:]

    def write(self, pcm):
        b = (np.clip(pcm, -1.0, 1.0) * 32767).astype(np.int16).tobytes()
        self.p.stdin.write(b)

    def finish(self):
        try:
            self.p.stdin.close()
        except OSError:
            pass

    def kill(self):
        try:
            self.p.kill()
        except OSError:
            pass


class CudaEngine:
    def __init__(self, key, on_log=print, force_language=None):
        self.key, self.cfg = key, active_asr_engines()[key]
        if not CUDA_CLI or not os.path.exists(CUDA_CLI):
            raise FileNotFoundError(
                f'未找到 audio.cpp 可执行文件（audiocpp_cli.exe）：{CUDA_CLI or "<未配置>"}。'
                f'CUDA 后端需要额外的 audio.cpp 运行包，本包不自带。')
        self.seg = Segmenter()
        self.device_desc = 'CUDA'
        # ASR 识别语种：None = 自动检测。audiocpp_cli 的语种是**进程启动参数**
        # （--language），所以换语种要重启会话进程。
        self.force_language = force_language
        on_log(f'加载 {self.cfg["label"]}（预热两个进程）…')
        t0 = time.perf_counter()
        self.cur = _CudaProc(self.cfg['gguf'], force_language)
        self.spare = _CudaProc(self.cfg['gguf'], force_language)
        if not self.cur.ready.wait(120) or self.cur.done.is_set():
            raise RuntimeError('audiocpp_cli 启动失败：\n' + '\n'.join(self.cur.err_tail))
        self.load_s = time.perf_counter() - t0
        self.finishing = []                  # 已关闭 stdin、等最终文本的会话（按顺序）
        self.acc = np.zeros(0, np.float32)
        self._last_words = []
        # 🔴 前段的**完整文本**（接缝判据②需要看末尾的标点）⇒ 必须保留
        self._last_text = ''
        self.stats = dict(chunks=0, segs=0, proc_s=0.0, wall_s=0.0, lag_ms=None)

    def set_force_language(self, lang):
        """设置 ASR 识别语种（None/'' = 自动检测）。

        CUDA 侧的语种是 audiocpp_cli 的 --language 启动参数，改语种必须重启
        会话进程 —— 已积累的音频会丢弃，所以只在**没有正在识别**时调用。
        """
        if (lang or None) == (self.force_language or None):
            return False
        self.force_language = lang or None
        for p in [self.cur, self.spare] + self.finishing:
            p.kill()
        self.finishing = []
        self.cur = _CudaProc(self.cfg['gguf'], self.force_language)
        self.spare = _CudaProc(self.cfg['gguf'], self.force_language)
        self.acc = np.zeros(0, np.float32)
        self._last_words = []
        self._last_text = ''
        return True

    @property
    def cur_text(self):
        pend = ''.join(p.partial for p in self.finishing)
        return pend + self.cur.partial

    def feed(self, pcm, t_capture):
        if self.cur.done.is_set():
            raise RuntimeError('audiocpp_cli 意外退出：\n' + '\n'.join(self.cur.err_tail))
        self.cur.write(pcm)
        self.acc = np.concatenate([self.acc, pcm])
        self.stats['proc_s'] += len(pcm) / SR
        if self.seg.due(self.acc):
            self.cur.finish()
            self.finishing.append(self.cur)
            self.cur, self.spare = self.spare, _CudaProc(self.cfg['gguf'], self.force_language)
            self.acc = np.zeros(0, np.float32)
        return self._collect()

    def _collect(self):
        outs = []
        while self.finishing and self.finishing[0].done.is_set():
            p = self.finishing.pop(0)
            # 🔴 必须传 prev_text（接缝判据②要看前段末尾的标点）
            text = stitch(self._last_words,
                          p.final if p.final is not None else p.partial,
                          self._last_text)
            if text.split():
                self._last_words = text.split()[-3:]
                self._last_text = text
            self.stats['segs'] += 1
            outs.append(text)
        return ''.join(outs) if outs else None

    def flush(self):
        self.cur.finish()
        self.finishing.append(self.cur)
        for p in self.finishing:
            p.done.wait(60)
        out = self._collect()
        self.cur = self.spare
        self.spare = _CudaProc(self.cfg['gguf'], self.force_language)
        self.acc = np.zeros(0, np.float32)
        self._last_words = []
        return out

    @property
    def rtf(self):
        return 0.0                           # CLI 不回报逐块耗时

    def close(self):
        for p in [self.cur, self.spare] + self.finishing:
            p.kill()


def make_engine(key, on_log=print, force_language=None, device=None):
    """创建推理引擎。

    force_language：ASR 识别语种（模型认识的英文名，如 'Chinese'/'English'）；
    None = 自动检测。传进来后会在建 state / 起进程时生效。

    device：用户显式选的推理设备（APP-004 第 3 条）。None = 用后端表里的默认值。
    ⚠️ **NPU 档（kind='npu'）设备是写死在后端实现里的**，不接受覆盖 ——
    那条路径走的是 all-NPU 交付后端，换设备会让模型与后端不匹配。

    🔴 **只有 kind=='ov' 才接受 device 参数**：
       - kind=='cuda' → ``CudaEngine.__init__`` 没有 device 形参，
         无条件传会抛 ``TypeError: CudaEngine.__init__() got an
         unexpected keyword argument 'device'``（APP-007 实测）；
       - kind=='npu' → 设备写死 NPU，OVEngine 内部自己忽略。
    """
    kind = active_asr_engines()[key]['kind']
    if kind == 'cuda':
        return CudaEngine(key, on_log=on_log, force_language=force_language)
    if device and kind == 'ov':
        return OVEngine(key, on_log=on_log, force_language=force_language,
                        device=device)
    return OVEngine(key, on_log=on_log, force_language=force_language)


# ── 会话（音频源 + 引擎）────────────────────────────────────────────────
def _split_spk(final):
    """🔴🔴 APP-022：把 ASR 的定稿段拆成 `(text, spk, spk_conf)`。

    ## 为什么需要它

    ASR 侧交付后，定稿段会**带上说话人**。
    但**当前的 ASR 实现只回纯字符串** ⇒ 现在这里**恒返回 `(text, None, None)`**
    ⇒ **行为与改造前逐位一致**。

    ## 🔴🔴🔴 APP-029（2026-10-27 15:48 用户决定）

    **pyannote/segmentation-3.0 只用来识别说话人，不再用来给 ASR 强制断句。**

    依据（ASR-020 的 Opus 复算，SPE 前 5 分钟）：
      - WER 是 baseline 7.39% 对 forced 7.52% ⇒ **没有实际差异**；
      - 词内切点都是 3 处 ⇒ **也没有差异**；
      - 而实时断句至少还要多等约 9.4 s 的右侧上下文
        ⇒ 对实时字幕和 10 s 缓冲的配音插件**都不可接受**。

    ⇒ **断句继续用 R2T2 原有的方式**；
    ⇒ pyannote 和说话人 embedding 在**旁路**运行、**不阻塞定稿**：
      定稿段先发出去，spk 晚到（可以晚 1~2 s）时，
      用 id 补发一条 `spk_update` 事件；
    ⇒ 说话人攒够约 3 s 干净语音之前，spk 为 null
      ⇒ TTS 用上一句的音色或预设 A。

    ⚠️ **本轮不集成**（APP-029 明文「现在不要集成」）⇒ 本函数行为不变。

    ## 支持的三种形态（**向后兼容**）

    | 形态 | 判据 | 拆法 |
    |---|---|---|
    | 纯字符串（**当前**） | `isinstance(final, str)` | `(final, None, None)` |
    | dict | `isinstance(final, dict)` 且有 `text` | `(final['text'], final.get('spk'), final.get('spk_conf'))` |
    | 2/3 元组 | `isinstance(final, (tuple, list))` | `(final[0], final[1] if len>1 else None, …)` |

    ⚠️ **不猜字段名之外的任何东西** ⇒ ASR 侧真正交付时，
    只需让它回 dict（或元组）⇒ App 侧**零改动**即可接上。
    """
    if isinstance(final, str):
        return final, None, None
    if isinstance(final, dict):
        return (final.get('text') or '', final.get('spk'),
                final.get('spk_conf'))
    if isinstance(final, (tuple, list)) and final:
        return (final[0] or '',
                final[1] if len(final) > 1 else None,
                final[2] if len(final) > 2 else None)
    return (str(final or ''), None, None)


# 🔴🔴 APP-040④：**说话人 id 归一化**（与 `caption_render.spk_id_of` 同一口径）
_SPK_COLOR_PALETTE = ('#1565c0', '#00695c', '#6a1b9a', '#c62828', '#ef6c00',
                      '#00838f', '#4e342e', '#4527a0', '#2e7d32', '#b71c1c')


def _spk_id(value):
    """从 `_spk_by_seg` 的值里取**说话人 id**。

    App 侧写的是 `(spk, spk_conf)` 元组（`App._on_final`），
    而显示只需要 id ⇒ 统一在这里拆（**单一职责**，避免每处各自 `v[0]`）。
    """
    if isinstance(value, (tuple, list)):
        return value[0] if value else None
    return value


def _spk_color(spk):
    """🔴 APP-040④：**同一个说话人颜色固定**。

    用 `hash` 会随进程变（`PYTHONHASHSEED`）⇒ 同一个人**每次启动换颜色**
    ⇒ 违背「颜色固定」。
    ⇒ 用**确定性**做法：把 id 的字节求和取模 ⇒ 与进程无关。
    """
    try:
        s = str(spk)
        return _SPK_COLOR_PALETTE[sum(s.encode('utf-8')) % len(_SPK_COLOR_PALETTE)]
    except Exception:
        return _SPK_COLOR_PALETTE[0]


class Session:
    """把音频源和引擎接起来的后台推理循环（GUI 与 CLI 共用）。

    音频源由外部构造好传进来（见 audio_source.make_source）：
    麦克风 / 系统声音（WASAPI loopback）/ 音频文件三选一。
    """

    def __init__(self, engine, source, on_final=None, on_audio=None,
                 on_audio_span=None):
        self.engine = engine
        self.src = source
        # 必须复用音源自己的队列：音源是在外面构造的，它往自己的队列里送数据。
        # 这里另建一个队列的话，数据永远进不来（表现为「音频 0.0s，队列空」）。
        self.q = source.out_q
        self.on_final = on_final or (lambda t: None)
        # 🔴🔴🔴 APP-027⑤：**原始音频回调**（16 kHz PCM）
        #   ⇒ 主进程用它采集**克隆源语音**（最近 3–10 s，去静音）
        #   ⇒ ⚠️ **不改变现有行为**：默认 None ⇒ 什么都不做。
        self.on_audio = on_audio
        # 🔴🔴🔴 APP-039/040：**带时间轴的音频回调**
        #   ⇒ `on_audio_span(pcm, t_start, t_end)`：给「说话人旁路」用
        #     （ASR 的 `SpeakerTracker.feed(pcm, t_end)` 需要**块结束时刻**
        #     才能把缓冲对齐到全局时间轴 ⇒ `on_final` 的 `t_start/t_end` 才对得上）。
        #   ⚠️ **默认 None ⇒ 行为与改造前逐字一致**。
        self.on_audio_span = on_audio_span
        self.audio_s = 0.0
        self.running = False
        self.error = None
        # 🔴🔴🔳 **APP-121 §1**：单段解码异常的**计数**（旧行为：异常冒到
        #   `_loop` 的外层 except ⇒ `self.error=e` / `running=False`
        #   ⇒ **本次会话的字幕整条停掉**）。
        #   ⇒ 现在：记日志 + 计数 + **跳过这一段继续**，ASR 线程不停。
        self.asr_seg_errors = 0
        self.ended = threading.Event()
        # 🔴🔴🔴 APP-036 C3：**源音频结束的时刻**（主进程时钟）
        #   ⇒ `end_lag_s` = 「最后一句播完（或写完）」−「源音频结束」
        #   ⚠️ **必须在音频真的停的那一刻打点** ⇒ 不能在 `ended.wait()` 之后
        #     才取（那可能已经过了几十秒 ⇒ 滞后被低估）。
        self.source_end_t = None

    def start(self):
        self.running = True
        self.src.start()
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self.running = False
        self.src.stop()

    @property
    def backlog_s(self):
        return self.q.qsize() * BLOCK_MS / 1000.0

    def _note_seg_error(self, exc):
        """🔴🔴🔳 **APP-121 §1**：记一次「单段解码异常」（**不抛、不停 ASR**）。

        🔴 **旧行为**：`Session._loop` 里 `engine.feed()` 抛出的异常会冒到
          外层 `except Exception as e:` ⇒ `self.error = e` / `self.running = False`
          ⇒ **本次会话的字幕整条停掉**（APP-121 §1 的 [HIGH] 缺陷）。
        🔴 **新行为**：**记日志 + 计数 + 跳过这一段继续**。
          ⇒ 单段坏掉（例如某段音频过长触发解码失败）不再拖垮整条 ASR。
        """
        self.asr_seg_errors = int(getattr(self, 'asr_seg_errors', 0)) + 1
        print('[asr-loop] ⚠ 单段解码异常（跳过本段，ASR 继续，累计 %d 次）：%r'
              % (self.asr_seg_errors, exc), flush=True)
        try:
            stats = getattr(self.engine, 'stats', None)
            if isinstance(stats, dict):
                stats['seg_errors'] = self.asr_seg_errors
        except Exception:
            pass

    def _loop(self):
        try:
            while self.running:
                try:
                    item = self.q.get(timeout=0.2)
                except queue.Empty:
                    continue
                if item is None:
                    break
                pcm, t_cap = item
                pcm = resample_to_16k(pcm, self.src.src_sr)
                # 🔴🔴🔴 APP-039/040：**先算这一块的全局时间区间**
                #   ⇒ ASR 旁路的 `feed(pcm, t_end)` 需要**块结束时刻**
                #     ⇒ `on_final(t_start, t_end)` 才能对上全局时间轴。
                #   ⚠️ `self.audio_s` 是「已消费秒数」⇒ 换算成
                #     `[audio_s - 本块时长, audio_s]`。
                _chunk_start = self.audio_s
                self.audio_s += len(pcm) / SR
                # 🔴🔴🔴 APP-027⑤：**把原始 16 kHz PCM 交给克隆采集器**
                #   ⚠️ 在 `engine.feed()` **之前**调用 ⇒ 采集到的就是
                #      「麦克风/系统音的真实输入」⇒ 音色最准。
                if self.on_audio is not None:
                    try:
                        self.on_audio(pcm)
                    except Exception:
                        pass
                # 🔴🔴🔴 APP-039/040：**带时间轴的音频回调**（说话人旁路）
                #   ⚠️ 默认 None ⇒ **零开销、行为逐字不变**。
                if self.on_audio_span is not None:
                    try:
                        self.on_audio_span(pcm, _chunk_start, self.audio_s)
                    except Exception:
                        pass
                # 🔴🔴🔳 **APP-121 §1**：**单段解码异常不许停掉整条 ASR**
                #   ⇒ 记日志 + 计数 + **跳过这一段继续**。
                try:
                    final = self.engine.feed(pcm, t_cap)
                except Exception as e:
                    self._note_seg_error(e)
                    continue
                if final:
                    self.on_final(*_split_spk(final))
            try:
                tail = self.engine.flush()
            except Exception as e:
                self._note_seg_error(e)
                tail = None
            if tail:
                self.on_final(*_split_spk(tail))
        except Exception as e:
            self.error = e
        finally:
            # 🔴🔴🔴 APP-036 C3：**源音频结束的点**
            #   ⚠️ **必须在 `flush()` 之后立刻打点**（源真的停了）
            #     ⇒ 否则 `end_lag_s` 会把「收尾翻译/等待」的时间也算进去
            #     ⇒ **滞后被低估** ⇒ 结论失真。
            self.source_end_t = time.perf_counter()
            self.running = False
            self.ended.set()


# ── GUI ────────────────────────────────────────────────────────────────
class CaptionOverlay:
    """屏幕底部的置顶半透明字幕条（**鼠标穿透**，靠独立把手拖动）。

    两行（APP-007 用户决策）：
      第一行 定稿译文（青 #5fd7d7）
      第二行 实时识别（黄 #ffd75e）
    ⚠️ 已删除：定稿原文（白 #f2f2f2）、草稿译文预览（浅蓝 #7aa7d0）。
    定稿原文仍在**主文本区**与**保存的 txt**里，只是不再上屏幕字幕。

    鼠标穿透（APP-007 第 4 项）：
      主窗口设 ``WS_EX_LAYERED|WS_EX_TRANSPARENT|WS_EX_NOACTIVATE``
      ⇒ **完全穿透**，其后方的桌面元素照常点击/拖拽；
      另建一个**不穿透**的小 Toplevel「拖拽把手」（44×24）贴在左上角，
      拖它就同步移动主窗口。

    🔴 为什么要有把手：Windows 上加了 ``WS_EX_TRANSPARENT`` 之后窗口
    **收不到鼠标消息** ⇒ 老式的「直接拖字幕」必然失效。
    把手不穿透，是唯一的拖拽入口（也是关掉字幕的入口）。
    """

    HANDLE_W = 44
    HANDLE_H = 24
    HANDLE_BG = '#2b6cb0'

    def __init__(self, root, font_size=26, click_through=True):
        import tkinter as tk
        import tkinter.font as tkfont
        self.root = root
        self.on_close = None            # 把手右键菜单「关闭屏幕字幕」的回调
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes('-topmost', True)
        try:
            self.win.attributes('-alpha', 0.86)
        except Exception:
            pass
        self.font = tkfont.Font(family='Microsoft YaHei UI', size=font_size)
        # 🔴🔴🔳 APP-091 §3：**定稿原文**用**更小的字号**（第二行）
        #   ⇒ 口径与 EXT v0.3.4 一致（`extension/player.html`：
        #     `#subs span.src { font-size: 15px; opacity: .85; }`
        #     vs 主字幕 `font-size: 20px` ⇒ 约 **0.75×**）
        #   ⚠️ **最小 12 px**（再小就不可读了）。
        self.src_font = tkfont.Font(family='Microsoft YaHei UI',
                                    size=max(12, int(round(font_size * 0.75))))
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        self.w = int(sw * 0.8)
        line = self.font.metrics('linespace')
        src_line = self.src_font.metrics('linespace')
        # 3 行：定稿译文 / **定稿原文（小字）** / 实时识别
        # 🔴🔴🔳 APP-091 §3：这一行**取代** APP-007 对字幕条「不显示原文」的限制
        #   （**仅限字幕条** ⇒ 主文本区与保存的 txt 行为不变）。
        h = line + src_line + line + 30
        self.win.geometry(f'{self.w}x{h}+{(sw - self.w) // 2}+{sh - h - int(sh * 0.07)}')
        self.win.configure(bg='#111111')
        # ── 三行 Label（顺序即显示顺序：译文 / 原文小字 / 实时识别）──
        self.mt = tk.Label(self.win, text='', fg='#5fd7d7', bg='#111111',
                           font=self.font, anchor='w')
        # 🔴🔴🔳 APP-091 §3：**定稿原文**（白 #f2f2f2，小字）
        self.src = tk.Label(self.win, text='', fg='#f2f2f2', bg='#111111',
                            font=self.src_font, anchor='w')
        self.partial = tk.Label(self.win, text='', fg='#ffd75e', bg='#111111',
                                font=self.font, anchor='w')
        self.mt.pack(fill='x', padx=20, pady=(10, 0))
        self.src.pack(fill='x', padx=20)
        self.partial.pack(fill='x', padx=20)
        # 兜底拖动：**穿透失败时**（降级路径）字幕窗口本身仍可直接拖。
        for wdg in (self.win, self.mt, self.src, self.partial):
            wdg.bind('<ButtonPress-1>', self._press)
            wdg.bind('<B1-Motion>', self._drag)

        # ── 独立拖拽把手（**不穿透** ⇒ 唯一能接到鼠标的地方）──
        self.handle = tk.Toplevel(root)
        self.handle.overrideredirect(True)
        self.handle.attributes('-topmost', True)
        self.handle.configure(bg=self.HANDLE_BG)
        self.handle_lbl = tk.Label(self.handle, text='≡', bg=self.HANDLE_BG,
                                   fg='#ffffff', font=('Consolas', 12))
        self.handle_lbl.pack(fill='both', expand=True)
        for wdg in (self.handle, self.handle_lbl):
            wdg.bind('<ButtonPress-1>', self._press_handle)
            wdg.bind('<B1-Motion>', self._drag_handle)
        self.handle.bind('<Button-3>', self._handle_menu)
        self.handle_lbl.bind('<Button-3>', self._handle_menu)
        # 把手相对字幕窗口左上角的偏移（拖动时保持不变）
        # ⚠️ 把手放在字幕窗**左上角外侧**（-HANDLE_W-6, -HANDLE_H-6），
        #    不放在内侧。理由：字幕窗是 **WS_EX_LAYERED**（带 alpha 0.86），
        #    Layered 窗口在屏幕截图/合成时可能不绘出被它覆盖的区域 ⇒
        #    放在内侧的话把手会「看不见」（实测截图里消失）。
        #    放外侧同时保证字幕第一行不被挡。
        self._h_off = (-self.HANDLE_W - 6, -self.HANDLE_H - 6)
        self._grab = None

        # ── 鼠标穿透 ──
        # ⚠️ 必须在窗口**已映射**之后做（Tk 的 overrideredirect 窗口在
        #    update_idletasks() 之前还没真正创建），否则样式会丢。
        self.click_through = False
        try:
            self.win.update_idletasks()
        except Exception:
            pass
        if click_through:
            try:
                import win_clickthrough as wct
                self.click_through = wct.enable_click_through(self.win)
            except Exception:
                self.click_through = False

        # ⚠️ **必须在字幕窗映射之后再摆把手**：overrideredirect 的 Toplevel
        #    在 update_idletasks() 之前还没真正创建 ⇒ 此时 ``win.winfo_x()``
        #    返回 0（相对 root 的原点）⇒ 把手会被放到屏幕左上角，
        #    看起来「把手不见了」。实测初始位置 (12,8)，应是 (205+12, 1069+8)。
        self._place_handle()

    # -- 位置 ------------------------------------------------------------
    def _place_handle(self, x=None, y=None):
        """把手贴到字幕窗口左上角（跟随移动）。

        ⚠️ **不能依赖 ``winfo_x()``**：``geometry('+x+y')`` 之后要等事件循环
        刷新，``winfo_x()`` 立刻读到的还是**旧坐标** ⇒ 把手会掉队。
        ⇒ 调用方把目标坐标传进来。
        """
        try:
            if x is None or y is None:
                # ⚠️ 用 winfo_rootx/y（屏幕坐标）。winfo_x/y 是相对父容器的，
                #    对 overrideredirect 的 Toplevel 在未映射时返回 0。
                x, y = self.win.winfo_rootx(), self.win.winfo_rooty()
            hx = int(x) + self._h_off[0]
            hy = int(y) + self._h_off[1]
            self.handle.geometry(f'{self.HANDLE_W}x{self.HANDLE_H}+{hx}+{hy}')
        except Exception:
            pass

    def move_to(self, x, y):
        """移动字幕窗口 + 把手（两者绑定）。"""
        x, y = int(x), int(y)
        self.win.geometry(f'+{x}+{y}')
        self._place_handle(x, y)

    # -- 拖动（兜底：字幕窗口本身）---------------------------------------
    def _press(self, e):
        self._dx, self._dy = e.x_root - self.win.winfo_x(), e.y_root - self.win.winfo_y()

    def _drag(self, e):
        self.move_to(e.x_root - self._dx, e.y_root - self._dy)

    # -- 拖动（把手：主路径）---------------------------------------------
    def _press_handle(self, e):
        """记录把手按下时的锚点（鼠标根坐标 + 字幕窗口原点）。"""
        self._grab = (e.x_root, e.y_root,
                      self.win.winfo_x(), self.win.winfo_y())

    def _drag_handle(self, e):
        """拖把手 ⇒ 字幕窗口跟着走（把手与窗口的相对位置保持不变）。"""
        if not self._grab:
            self._press_handle(e)
            return
        mx, my, ox, oy = self._grab
        self.move_to(ox + (e.x_root - mx), oy + (e.y_root - my))

    # -- 把手右键菜单 ----------------------------------------------------
    def _handle_menu(self, e):
        """右键菜单：切换穿透 / 关闭字幕。

        🔴 穿透之后鼠标**点不到字幕窗口** ⇒ 必须有别的入口关掉它。
        """
        import tkinter as tk
        m = tk.Menu(self.handle, tearoff=0)
        m.add_command(
            label='鼠标穿透：开（拖我移动字幕）' if self.click_through
            else '鼠标穿透：关',
            command=self._toggle_click_through)
        m.add_command(label='关闭屏幕字幕', command=self._request_close)
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def _toggle_click_through(self):
        """开/关穿透。返回是否切换成功（失败保持原状）。"""
        try:
            import win_clickthrough as wct
            if self.click_through:
                self.click_through = not wct.disable_click_through(self.win)
            else:
                self.click_through = wct.enable_click_through(self.win)
        except Exception:
            self.click_through = False

    def _request_close(self):
        """通知 App 关闭字幕（穿透后鼠标点不到窗口 ⇒ 走回调）。"""
        cb = getattr(self, 'on_close', None)
        if cb:
            cb()

    def _tail_fit(self, text):
        """取能在一行内放下的最长结尾部分（按实际字体宽度量）。"""
        text = text.strip()
        room = self.w - 50
        if self.font.measure(text) <= room:
            return text
        lo, hi = 0, len(text)
        while lo < hi:                       # 找最小的起点 k，使 text[k:] 放得下
            mid = (lo + hi) // 2
            if self.font.measure('…' + text[mid:]) <= room:
                hi = mid
            else:
                lo = mid + 1
        return '…' + text[lo:].lstrip()

    def show(self, mt='', partial='', src=''):
        """更新三行。

        🔴🔴🔳 **APP-091 §3**：新增第三参 `src` = **定稿原文**
        ⇒ 显示在**译文下方**、**字号更小**的第二行（与 EXT v0.3.4 一致）。
        ⚠️ 这**取代** APP-007 对字幕条「不显示原文」的限制（**仅限字幕条**）。

        ⚠️ 旧签名说明：曾从 4 参（final_tail, partial, mt, draft）改为 2 参
        （mt, partial）—— 那时定稿原文与草稿预览都不上屏幕字幕；
        **本轮按 APP-091 §3 把「定稿原文」加回来**（草稿预览仍不上屏）。
        """
        self.mt.configure(text=self._tail_fit(mt[-400:]) if mt else '')
        self.src.configure(text=self._tail_fit(src[-400:]) if src else '')
        self.partial.configure(text=self._tail_fit(partial[-400:]) if partial else '')

    def destroy(self):
        try:
            self.handle.destroy()
        except Exception:
            pass
        try:
            self.win.destroy()
        except Exception:
            pass


class App:
    POLL_MS = 80

    def __init__(self, root, args):
        import tkinter as tk
        from tkinter import ttk, scrolledtext
        self.tk, self.root, self.args = tk, root, args
        # 🔴🔴🔴 APP-054：**说话人旁路开关**（**默认关闭**）
        #   ⇒ v1.13 的阻断级回归：旁路**默认开着**且**同步阻塞 ASR 主循环**
        #     ⇒ 实测墙钟 838.5 s / 300 s 音频（最大积压 195.1 s）。
        #   ⇒ 默认关闭 ⇒ 字幕/语音行为与 **v1.12 逐字一致**（v1.12 无旁路）。
        #   ⇒ GUI 可勾「说话人识别」；CLI 用 `--speaker on`。
        #   ⚠️ `--speaker` **不存在**时（老调用方）⇒ 也保持**关闭**（fail-safe）。
        _spk_arg = str(getattr(args, 'speaker', 'off') or 'off').strip().lower()
        self._speaker_enabled = (_spk_arg == 'on')
        self.engine = None
        self.engine_key = None
        self.session = None
        self.final_text = ''
        self.blocks = []                  # [(定稿原文, 译文 or None)]
        self.overlay = None
        self._loading = False
        # APP-015（方案 C）：草稿译文的**按 key 缓存**。
        # 🔴 为什么需要它：`translator.py` 的 worker 把草稿译文写进**单槽位**
        #    `svc.draft`（**不进 `done`**）⇒ `mt_units()` 里草稿单元的
        #    `mt` 恒为 None ⇒ 渲染层拿不到「这句草稿的译文」。
        #    ⇒ 这里从 outbox 的 ('draft', key, text) 把译文按 key 存下来，
        #    与 `mt_units()` 里的草稿单元（**带 src**）配对。
        self._draft_mt = {}
        # 🔴🔴 APP-022：**说话人表**（会话内有效，**接口预留，本轮不集成**）。
        #   结构：{spk_id: {'label': 'S1', 'conf': float|None, 'vec': None}}
        #   ⚠️ **当前恒为空**（ASR 侧还没交付 spk ⇒ 一律 None）。
        #   🔴 **隐私纪律**（APP-022「共用约定」）：
        #     说话人的 x-vector **只在内存里**、会话结束就丢弃、
        #     **不落盘、不进客户包** ⇒ `vec` 字段永远不写盘。
        self._spk_table = {}
        # 🔴 APP-022：ASR 侧送来的说话人信息（**当前恒为 None**）
        self._spk_by_seg = {}
        # 🔴🔴🔴 APP-039/040：**说话人旁路桥接器**（ASR-029 接口）
        #   ⇒ ASR 侧判断「这句是谁说的」+ 给出**干净单人区间**；
        #   ⇒ **本模块不做任何声纹计算**（只转交 spk 与 clean_ranges）。
        #   ⚠️ **降级友好**：ASR 模块不在 ⇒ `available=False`
        #     ⇒ 字幕无说话人标签 ⇒ **行为与改造前逐字一致**。
        # 🔴🔴🔴 APP-054：**旁路默认关闭**（v1.13 的阻断级回归止血）
        #   ⇒ 用户实测：旁路同步阻塞 ASR 主循环 ⇒ 墙钟 838.5 s / 300 s 音频
        #     ⇒ `enabled=False` ⇒ 字幕/语音行为与 **v1.12 逐字一致**。
        #   ⇒ 用户可在 GUI 勾「说话人识别」或 CLI `--speaker on` 打开。
        self._spk_bridge = speaker_tracker.SpeakerBridge(
            on_log=lambda m: self._ui_log(f'[spk] {m}'),
            enabled=bool(self._speaker_enabled))
        # 🔴 APP-047：已见过的「本段无标签」reason（**只记一次每种**）
        #   ⇒ 新增 reason（如 'embed_shape_out_of_range'）必被记进日志，
        #   但**不刷屏**。
        self._spk_reason_seen = set()
        # 🔴🔴🔳 APP-075(b)：「回落预设 A」**每个 spk 只记一次**
        #   ⇒ 单独一个 set（不与 `_spk_reason_seen` 混用 ⇒ 语义清晰）
        self._spk_fallback_seen = set()
        # 🔴🔴🔳 APP-089 §2c-1：**self_ref 素材**（seg → 这句自己的 PCM）
        #   ⇒ 该 spk 还没有登记音色时 ⇒ 用它提 x-vector ⇒ **从第一句就克隆**。
        #   ⚠️ **有界**（`SELF_REF_KEEP` 段）⇒ 内存不无界增长。
        self._spk_self_ref = {}
        # 🔴🔴🔳 APP-089 §2c-3：**换人切段**（异步）的状态
        #   ⇒ `_spk_split_seen` ＝ 已取过结果的段号（每段只处理一次）
        #   ⇒ `_spk_split_mixed` ＝ 段号 → 切点数（>0 表示该段里换了人）
        self._spk_split_seen = set()
        self._spk_split_mixed = {}
        # 🔴🔴🔴 APP-039/040：**说话人 → 音色**表（**只在内存里**，绝不落盘）
        #   ⇒ 「音色按句绑定」的核心状态；
        #   ⇒ **只在 `is_new_spk` 时取样一次**（不渐变、不滞后、不一直采样）。
        self._spk_voices = speaker_voice.SpeakerVoiceTable(
            on_event=lambda k, p: self._ui_log(f'[spk] {k} {p}'))
        # 🔴🔴🔴 APP-039/040：**原始 PCM 环形缓冲**（16 kHz）
        #   ⇒ 用途：从 ASR 给的 `clean_ranges` 里**切出该 spk 自己的语音**
        #     ⇒ 交给 worker 提 x-vector。
        #   ⚠️ **有界**（最多 30 s）⇒ 长会话不无界增长。
        self._spk_pcm_buf = np.zeros(0, dtype=np.float32)
        self._spk_pcm_t0 = 0.0        # 🔁 §99: 缓冲起点的全局时刻
        self._spk_pcm_lock = threading.Lock()
        # 🔴 APP-039/040：**主进程侧**的「每段时间区间」（App 自己的切段口径）
        #   ⇒ 交给 ASR 旁路做说话人判定。
        self._seg_span = {}
        # 🔴🔴🔳 APP-086(2)：克隆**策略层**（a–f）
        #   ⇒ **注入既有的旁路与音色表** ⇒ 不新建旁路（不双跑 wespeaker）。
        #   ⚠️ 本层**不做音色登记** ⇒ 登记仍走 `_pump_spk_voices()`
        #   ⇒ 不会双登记、不会互相覆盖。
        # 🔴🔴🔳 **APP-098 一.3：本包不提供克隆音色 ⇒ 没有策略层**。
        #   ⇒ `_clone_pol = None` ⇒ 下面所有 `self._clone_pol.xxx` 的调用点
        #   **都必然在「克隆已禁用」的分支里**（旁路默认关 + 音色只能选 A）
        #   ⇒ 调用不会发生 ⇒ **不需要逐个加 if**（避免 13 处判空噪音）。
        self._clone_pol = (clone_voice.CloneVoices(
            on_log=lambda m: self._ui_log(m),
            bridge=self._spk_bridge, table=self._spk_voices,
            pcm_getter=lambda: (self._spk_pcm_buf, self._spk_pcm_t0),
            span_getter=lambda seg: self._seg_span.get(seg),
            on_nearest=self._clone_nearest)
            if clone_voice is not None else None)
        # 🔴🔴🔴 APP-053：**上一段的结束时刻**（全局时间轴）
        #   ⇒ App 的断句是**连续**的 ⇒ 段自身区间 = [上一段末, 本段末]
        #   ⇒ 用它替代「只往前借 2.5 s」⇒ 离线复算打标率 89.13% → **95.65%**
        #   （= ASR 真值，见 `results/app/app193_app053_spk_frame_audit.json`）。
        #   ⚠️ 初始值 `None` ⇒ 第一段走借用口径（**不猜**）。
        self._spk_prev_seg_end = None
        # 🔴🔴🔴 APP-039/040：**等待提 x-vector 的新 spk**（队列）
        #   ⇒ 只有 `is_new_spk=True` 的说话人才进这里 ⇒ **声纹计算次数极少**
        #     （APP-039「没有新 spk 时不做任何声纹计算」）。
        self._spk_pending_embed = []
        # 🔴 §99（断链 C）：**已发出登记命令但尚未被 worker 确认**的 spk。
        #   ⇒ 元素为 `(spk, refined)`；收到 worker 回执才 `mark_embedded`。
        #   ⚠️ **绝不**在 `register_spk_voice()` 返回 True 的那一刻就标成功
        #     （那只是「命令写出去了」，不是「worker 真的算出来了」）。
        self._spk_voice_sent = set()
        # 🔴🔴🔴 APP-039/040：**已消费的源音频秒数**（最新值）
        #   ⇒ `_on_final` 里给 ASR 旁路一个「这段时间区间」的近似。
        self._seg_audio_end = 0.0
        # 🔴🔴🔴 APP-027⑤：**克隆采集器**（主进程侧）
        #   ⇒ 从 ASR 输入的 16 kHz PCM 里挑出**有语音**的片段
        #   ⇒ 每 30 s 或累计 ≥ 6 s 新语音时，把最近 3–10 s 语音发给 worker
        #   ⚠️ **隐私**：语音只在内存里（不落盘、不进客户包）；
        #      worker 侧若库只接受路径 ⇒ 落 `tempfile.gettempdir()` 的临时 wav，
        #      **会话结束即删**。
        self._clone_lock = threading.Lock()
        self._clone_frames: list = []        # [np.float32(320)] 有语音的帧
        self._clone_voiced_s = 0.0           # 当前缓冲里的语音秒数
        self._clone_sent_voiced_s = 0.0      # 已发送出去的语音秒数（累计）
        self._clone_last_update = 0.0        # 上次发送时刻（time.monotonic）
        self._clone_enabled = False          # 用户是否选了「跟随说话人（克隆）」
        self._clone_status = ''              # GUI 显示用（主线程写）
        self._clone_noise_floor = 0.004      # 自适应静音阈值（初始值）
        # 🔴🔴🔴 APP-027 V3（§84）：**共享采集器**（GUI 与 CLI 共用一份实现）
        #   ⇒ `get_service` 用 lambda 延迟取 ⇒ worker 起好之前不报错。
        self._clone_col = clone_collector.CloneCollector(
            lambda: getattr(self, 'tts', None))
        # auto=False：翻译模型等 ASR 引擎就绪后再加载，避免两个模型在同一 GPU 上并行编译
        #
        # on_log 必须线程安全：翻译/引擎都在后台线程，直接 root.after() 会和主线程
        # 互锁（Tk 的 after 不是线程安全的 —— 它要等主线程的 Tcl 锁；主线程一旦在
        # wait/join 上阻塞，后台线程就永远卡在这里，表现为「翻译不跑了」）。
        # 所以跨线程只往队列里塞，由 _poll 在主线程排空。
        self._ui_log_q = queue.Queue()
        # 设备解析结果（APP-004 第 3 条）：命令行 > 配置文件 > 推荐默认值。
        # 已在 main() 里解析过一次并回退过不可用的设备。
        # 🔴🔴 APP-099 第 0 节 1/2：**默认设备同源跟随** `device_config.DEFAULT_DEVICES`。
        #   旧实现在这里又写了一份字面量（GPU.0 / GPU.0 / NPU）⇒ 改了
        #   `device_config` 也没用 ⇒ GUI 默认值与「唯一事实来源」漂移。
        #   ⇒ 现在只留 `args.*`（命令行/配置文件解析结果）与这里的表作为兜底。
        self._dev_selected = {
            'asr': (getattr(args, 'asr_device', None)
                    or device_config.DEFAULT_DEVICES['asr']),
            'mt': (getattr(args, 'mt_device', None)
                   or device_config.DEFAULT_DEVICES['mt']),
            'tts': (getattr(args, 'tts_device', None)
                    or device_config.DEFAULT_DEVICES['tts']),
        }
        self._device_notes = list(getattr(args, 'device_notes', []) or [])
        # 🔴🔴🔳 **APP-104 §1**：GUI 入口也要**按设备定引擎**
        #   （CLI 路径在 `main()` 里已定；GUI 直接构造时这里补上）
        #   ⇒ 出厂默认 ASR=NPU ⇒ 引擎 npu_int8（不是写死的 gpu_int8）。
        if not getattr(args, 'engine', None):
            try:
                args.engine = default_asr_engine_for_device(
                    self._dev_selected['asr'])
            except Exception:
                pass
        # 🔴🔴🔳 **APP-104 §1**：设备提示（含「已忽略旧配置里的设备项」）
        #   **必须让用户看见** ⇒ 进日志区（同时落盘会话日志）。
        for _n in self._device_notes:
            try:
                self._ui_log('[device] %s' % _n)
            except Exception:
                try:
                    from tts_service import append_session_log
                    append_session_log('[device] %s' % _n)
                except Exception:
                    print('[device] %s' % _n)
        self.mt = TranslationService(
            target=args.translate, device=self._dev_selected['mt'], auto=False,
            engine_key=args.mt_engine, use_ctx=getattr(args, 'mt_ctx', False),
            glossary=getattr(args, 'mt_glossary', False),
            draft=_init_draft_flag(args),
            on_log=self._ui_log)

        # 🔴🔴🔳 APP-069⑤ 清理项 3：标题是**内部名称** ⇒ 改成产品名
        #   （reviewer 原文：「窗口标题现在是『Confucius4-R2T2 实时字幕 · 多后端测试』，
        #   属于内部名称，MiniMVP 要改成产品名，比如『实时字幕 MiniMVP v1.0』」）
        root.title(_WINDOW_TITLE)
        # ⚠️ 1080x820：三分区改**纵向三行**后（每行 = 控件行 + 说明行），
        #    700 高装不下，主文本区会被压扁。820 能让三行都完整显示。
        #
        # 🔴🔴🔳 APP-067 ④：**窗口尺寸必须按缩放换算**（**逻辑尺寸**恒定）。
        #   ⇒ `root.geometry('1080x820')` 的数字是**物理像素**
        #   ⇒ 在 **150 % 缩放**的屏幕上，1080 px 只有 **720 逻辑 px**
        #   ⇒ 顶栏的需求宽（实测 1222 px）**远超**可用宽（1080 px）
        #   ⇒ 顶栏被挤 ⇒ **总状态灯按钮被压到 130 px**（它需要 230 px）
        #   ⇒ 「▲ 有模块待处理」**被裁掉尾巴**（reviewer 在 150 % 截图里看到）。
        #   ⇒ 现在：按 `tk scaling` 换算 ⇒ **逻辑尺寸恒为 1080x820**
        #     （物理 = 逻辑 × scaling）⇒ 任何缩放下顶栏都不溢出。
        #   ⚠️ `tk scaling` 是**进程级全局**（`tk.Tk()` 会重置它）
        #     ⇒ 必须在 `root` 建好、且调用方设好缩放之后再读。
        try:
            _scaling = float(root.tk.call('tk', 'scaling')) or 1.0
        except Exception:
            _scaling = 1.0
        _LOGIC_W, _LOGIC_H = 1080, 820
        root.geometry('%dx%d' % (int(_LOGIC_W * _scaling),
                                  int(_LOGIC_H * _scaling)))
        # 🔴🔴🔴 APP-061⑥：**最小宽度 1024**（reviewer：「最小宽度 1024，
        #   最小高度另定」）⇒ 用户把窗口拉窄时控件不会被压到重叠。
        #   🔴 APP-067 ④：**同样按缩放换算**（reviewer 说的是**逻辑**像素）
        root.minsize(int(1024 * _scaling), int(640 * _scaling))

        # ── 顶栏 ──────────────────────────────────────────────────────
        # APP-007：ASR 后端与翻译目标语言的下拉**移入三分区**，
        # 顶栏只留「开始 / 清空 / 保存 / 屏幕字幕」这类全局操作。
        top = ttk.Frame(root, padding=(8, 3))
        top.pack(fill='x')
        ttk.Label(top, text=_PRODUCT_NAME).pack(side='left')

        self.btn = ttk.Button(top, text='▶ 开始', command=self.toggle, state='disabled')
        self.btn.pack(side='left', padx=(12, 0))
        ttk.Button(top, text='清空', command=self.clear).pack(side='left', padx=4)
        ttk.Button(top, text='保存', command=self.save).pack(side='left')
        self.var_overlay = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text='屏幕字幕', variable=self.var_overlay,
                        command=self._toggle_overlay).pack(side='left', padx=10)

        # 🔴🔴🔴 APP-061⑥：**「高级」折叠面板**开关。
        #   不常用控件（识别语种 / 草稿 / 重试 / 离线朗读 / 测试声音 / 显示说话人）
        #   收进这个面板 ⇒ 常用控件只占 ≤2 行 ⇒ 字幕区 ≥ 窗口高度 70%。
        self._adv_open = False
        self.btn_adv = ttk.Button(top, text='▾ 高级', width=8,
                                  command=self._toggle_advanced)
        self.btn_adv.pack(side='right', padx=(12, 0))
        # 🔴 APP-048：会话计时（全局信息）⇒ 移进顶栏（省一整行）
        self._session_elapsed = tk.StringVar(value='00:00')
        ttk.Label(top, textvariable=self._session_elapsed,
                  foreground='#555').pack(side='right', padx=(0, 12))
        ttk.Label(top, text='会话').pack(side='right', padx=(0, 4))
        # 🔴🔴🔴 **APP-117（2026-11-20）：总状态灯按钮已从界面去掉。**
        #   用户原话：窗口顶部的总状态灯按钮（`btn_global_light`，显示
        #   「● 全部就绪 / ▲ 有模块待处理 / ✖ 有模块异常」，点击弹
        #   「模块状态」窗口 `_show_global_status`）**一起从界面去掉**。
        #
        #   ⚠️ **汇总逻辑保留为内部函数**（reviewer 明示：「汇总逻辑如被别处
        #      引用，可保留为内部函数，但界面不再出现」）：
        #      · `_global_status_summary()` —— 纯文本汇总（无控件）；
        #      · `_show_global_status()` —— **保留函数名**（`app165` 的
        #        B4 判据查 `'_show_global_status' in funcs`），但**改成
        #        只返回汇总文本、不弹窗** ⇒ 界面上不再有任何入口。
        #
        #   🔴 **报错可见性不受影响**（APP-117 硬要求）：各模块自己的状态条
        #      （ASR / 翻译 / 语音 三个 `_strip_*`）与顶部状态行
        #      （`self.var_status`）**照常显示**警告与错误，特别是
        #      ① APP-116 §1 的「无法打开所选输出设备 ⇒ 已改用系统默认」
        #      （走 `tts_service` 的 `out_device` 回执 ⇒ `on_log` ⇒
        #      `var_status` 状态行 ⇒ **不依赖总状态灯**）；
        #      ② 「NPU 共用，语音可能卡顿」（走 TTS 状态条 `st.set('npu', …)`）。
        #   ⇒ **总状态灯只是「三区汇总视图」**，不是错误信息的唯一载体。
        self._global_light = tk.StringVar(value='⚪ 就绪')
        # 🔴 APP-048：顶部 meter（**全局**信息）⇒ 移进顶栏
        #   ⚠️ **保留 `var_meter` / `lbl_meter` 这两个名字**：
        #    `diag_layout_gui.py` 与 `app165` 等既有验收脚本仍引用它们。
        self.var_meter = tk.StringVar(value='')
        self.lbl_meter = ttk.Label(top, textvariable=self.var_meter,
                                   font=('Consolas', 10))
        self.lbl_meter.pack(side='right', padx=(0, 12))

        # 🔴🔴🔴 APP-065 A（2026-11-02）：**界面重排** —— 按处理链分 5 组。
        #   reviewer 原文：「按处理链分组，从上到下：①音频输入 ②语音识别 ③翻译
        #     ④语音输出（开关、输出设备、音色）⑤高级。每组一个 GroupBox，
        #     组内用统一网格：标签列右对齐、等宽，控件列左对齐、同宽；
        #     **所有组的标签列宽度一致，行高一致**。
        #     "高级"只放用户平时不需要动的东西（设备选择 GPU/NPU/CPU、
        #     缓冲时长、调试/日志）。凡是用户正常使用要选的
        #     （输入源、语言、是否配音、音色）不得放进高级。
        #     高级里的每一项要有一句话提示说明作用。」
        #   ⇒ 本段只建**容器骨架**：
        #     ① `self._groups`  = 5 个 GroupBox 的**竖排**容器
        #     ② `self._adv_group` = 「⑤ 高级」组外壳（**默认收起**）
        #     ③ `self._adv_frame` = 高级组的**内容**容器（普通 Frame）
        #   ⚠️ **`_adv_frame` 保持普通 Frame** ⇒ `app165` 的「分区数」判据
        #     只数 LabelFrame ⇒ 「⑤ 高级」**不**被算进分区（与旧口径一致）。
        #   ⚠️ **`self._groups` 必须是 root 的第一个含 LabelFrame 子控件的容器**
        #     ⇒ `app165` 的 C3（找分区容器）仍然能找到它。
        self._groups = ttk.Frame(root, padding=(8, 0))
        self._groups.pack(fill='x')
        self._adv_group = ttk.LabelFrame(self._groups, text='⑤ 高级',
                                          padding=(6, 0))
        self._adv_frame = ttk.Frame(self._adv_group, padding=(0, 2))
        # 🔴🔴🔴 APP-065 A：**必须 pack 进 `_adv_group`**
        #   ⇒ 否则展开「⑤ 高级」时**内容是空的**（实测 h=1）。
        self._adv_frame.pack(fill='x')

        self.var_note = tk.StringVar(value='')
        # 🔴🔴 APP-048：顶部说明文字**也要换行**（原来一行到底 ⇒ 溢出屏幕）。
        #    ⚠️ 用 `tk.Label`（ttk.Label 不支持 wraplength 绑定）。
        #    🔴 APP-061⑥：移进「高级」面板 ⇒ 顶栏不再多占一行。
        self._lbl_note = tk.Label(self._adv_frame, textvariable=self.var_note,
                                  foreground='#555', anchor='w', justify='left',
                                  background=self._ttk_bg())

        def _on_root_cfg(_ev=None):
            # 🔴 APP-048：窗口尺寸变化 ⇒ 所有换行 label 的 wraplength 都要跟上
            #   （顶部说明 + 全局消息 + 三个分区的 note 行）。
            self._update_wrap()
            try:
                w = root.winfo_width()
                if w > 50:
                    self._lbl_note.configure(wraplength=w - 30)
            except Exception:
                pass

        try:
            root.bind('<Configure>', _on_root_cfg, add='+')
            _on_root_cfg()
        except Exception:
            pass
        self._wrapped_labels = getattr(self, '_wrapped_labels', [])
        self._wrapped_labels.append((self._lbl_note, self._adv_frame))

        # ── 全局状态行（APP-048）─────────────────────────────────────
        # 🔴🔴 APP-048：用户原话「现在所有的状态信息全部挤在最顶端，
        #    太多而且挤不下」⇒ **顶部只保留全局信息**：
        #      ① 会话计时（全局）  ② 总状态灯（全部就绪 / 有模块异常）
        #      ③ 电平 + 音频时长（全局，属于采集而不是某个模型）
        #    ASR / 翻译 / 语音 的状态**各自搬进自己的分区**。
        # ⚠️ **pack 顺序仍是铁律**：这一行必须排在 self.txt **之前** pack
        #    （ScrolledText 默认请求 718px，pack 优先满足它 ⇒ 状态行被压成 1px；
    #     实测 700/900 窗口高都是 1px，1000px 才恢复 29px —— 与「全屏」无关）。
        # ⚠️ **保留 `var_meter` / `lbl_meter` 这两个名字**：
        #    `diag_layout_gui.py` 与 `app076` 等既有验收脚本仍引用它们
        #    ⇒ 这里只是把内容换成**全局紧凑版**（不再是三个模块的长拼接）。
        self.var_status = tk.StringVar(value='')
        # 🔴🔴 APP-048：**全局消息单独一行 + 换行**
        #   （原来它挤在 bot 行右侧 ⇒ 长消息会把整行撑爆 / 被截断
        #     ⇒ 实测「mt load failed:ValueError:…」那种长消息直接被切掉）
        #   ⇒ 独立一行 ⇒ 换行显示完整 ⇒ 不截断、不溢出。
        # 🔴🔴🔴 APP-065 A：**全局状态行并入顶栏**（父容器 root → top）
        #   ⇒ 省掉**独立一行**的 pack 间隙与行高（实测省 ~10 px）
        #   ⇒ 字幕区占比提升。
        #   ⚠️ **仍是一整行**（长消息不截断，APP-048 的要求不变）。
        self._lbl_status = tk.Label(top, textvariable=self.var_status,
                                    foreground='#555', anchor='w', justify='left',
                                    background=self._ttk_bg())
        self._lbl_status.pack(fill='x', padx=10, pady=(0, 1))
        self._wrapped_labels = getattr(self, '_wrapped_labels', [])
        self._wrapped_labels.append((self._lbl_status, root))

        # ── 设备清单（APP-119 §2：启动时**不再**有 D4 冲突处理）────────
        # 🔴 **必须在建控件之前**算好（③④⑤ 组的下拉都要用 `self._dev_avail`）。
        self._dev_avail = device_config.available_devices()
        self._dev_label_back = {device_config.device_label(d): d
                                for d in self._dev_avail}
        # 命令行 > 配置文件 > 推荐默认值（device_config.get_devices 已解析）
        self._dev_choices = dict(self._dev_selected)
        # 🔴🔴🔳 **APP-119 §2（2026-11-20）：启动时不再做 NPU 互斥处理** ——
        #   旧的 D4 规则（MT 与 TTS 同在 NPU ⇒ 自动把 MT 挪到 GPU.0 ＋ 弹框）
        #   **已删除** ⇒ `device_config.json` 里用户写的组合**原样生效**，
        #   **不再自动改用户的选择**。
        #   ⚠️ 只保留**一条不阻塞的性能提示**（NPU 共用 ⇒ 合成可能变慢）
        #   ⇒ 挂在**语音输出（TTS）状态条**上，见 `_npu_conflict_note()`。
        #   ⚠️ **不得**因此把 APP-117 的**全局状态灯**加回来（APP-119 §2）。

        # ── APP-065 A：按处理链分 5 组（竖排）──────────────────────
        #   reviewer 原文：「按处理链分组，从上到下：①音频输入 ②语音识别 ③翻译
        #     ④语音输出（开关、输出设备、音色）⑤高级。每组一个 GroupBox，
        #     组内用统一网格：标签列右对齐、等宽，控件列左对齐、同宽；
        #     **所有组的标签列宽度一致，行高一致**。」
        #   🔴 **统一网格**：每组内用 `grid`（不是 pack）⇒ 才有「标签列 / 控件列」
        #     两列对齐。`_GRID_LABEL_CHARS` / `_GRID_CTRL_CHARS` /
        #     `_GRID_ROW_H` 是**所有组共用**的常量 ⇒ 宽度/行高一致由单一数据源保证。
        #   ⚠️ **控件宽度统一** ⇒ 所有 Combobox 用 `width=_GRID_CTRL_CHARS`。
        #   ⚠️ `ttk.Label` 的 `width` 以**字符数**计 ⇒ 中英文混排仍会略不齐
        #      ⇒ 标签列额外用 `sticky='e'`（右对齐）＋ **等宽的空白填充**
        #      ⇒ 视觉上标签列右边缘一致。

        # ---- ① 音频输入 ----
        f_in = ttk.LabelFrame(self._groups, text='① 音频输入', padding=(6, 0))
        f_in.pack(fill='x', pady=(0, 1))
        g_in = ttk.Frame(f_in)
        g_in.pack(fill='x')
        g_in.columnconfigure(0, weight=0, uniform='lbl', minsize=_GRID_LABEL_PX)
        g_in.columnconfigure(1, weight=0)
        g_in.columnconfigure(2, weight=0)
        g_in.columnconfigure(3, weight=1)
        self.source_keys = ['mic', 'system', 'file']
        self._src_label = {k: audio_source.SOURCES[k] for k in self.source_keys}
        self._src_label_back = {v: k for k, v in self._src_label.items()}
        self.var_source = tk.StringVar(value=self._src_label[args.source])
        ttk.Label(g_in, text='音频来源', 
                  anchor='e').grid(row=0, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        self.cb_source = ttk.Combobox(
            g_in, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_source,
            values=[self._src_label[k] for k in self.source_keys])
        self.cb_source.grid(row=0, column=1, sticky='w', pady=0)
        self.cb_source.bind('<<ComboboxSelected>>', self._on_source_changed)
        # 🔴🔴🔴 APP-065 A：**设备控件与「音频来源」同一行**（column 2）
        #   ⇒ 麦克风 / 回环输出 / 音频文件 / 速度 / 循环 互斥显示
        #      （由 `_sync_source_widgets` 控制）⇒ 内部仍用 pack（动态显隐）。
        #   ⚠️ 旧实现是**独占第 2 行** ⇒ 每组多占 25 px
        #      ⇒ 5 组共 125 px ⇒ 字幕区被压到 49 %（实测）
        #      ⇒ 与 APP-061⑥ 的「≥70 %」冲突 ⇒ 现在合到一行。
        self._g_in_dev = ttk.Frame(g_in)
        self._g_in_dev.grid(row=0, column=2, sticky='w', padx=(12, 0), pady=0)
        # 🔴 APP-065 A：「输入设备」标签已**移除**
        #   ⇒ 设备控件与「音频来源」**同一行**（column 2）⇒ ① 组只占 1 行。
        #   ⚠️ 设备控件**互斥显示**（麦克风 / 回环输出 / 音频文件）⇒
        #      同一时刻只有一个可见 ⇒ 标签固定为「音频来源」不会歧义。

        # ASR 识别语种：'auto' = 自动检测（不注入语种提示），其余是模型
        # support_languages 里的英文名。
        # ⚠️ APP-007：这个下拉属于**识别行为** ⇒ 放在 ② 语音识别 组里
        #    （APP-065 A：凡是用户正常使用要选的**不得**放进高级）。
        self._asr_lang_keys = [ASR_LANG_AUTO] + list(ASR_LANGS)
        self._asr_lang_label = {k: asr_lang_label(k) for k in self._asr_lang_keys}
        self._asr_lang_label_back = {v: k for k, v in self._asr_lang_label.items()}
        init_lang = getattr(args, 'asr_lang', ASR_LANG_AUTO) or ASR_LANG_AUTO
        if init_lang not in self._asr_lang_keys:
            init_lang = ASR_LANG_AUTO
        self.var_asr_lang = tk.StringVar(value=self._asr_lang_label[init_lang])

        # 麦克风设备
        self.mics = list_input_devices()
        self.var_mic = tk.StringVar(
            value=self.mics[0][1] if self.mics else '（未找到输入设备）')
        self.cb_mic = ttk.Combobox(
            self._g_in_dev, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_mic, values=[m[1] for m in self.mics])
        self.cb_mic.pack(side='left', padx=(0, 8))

        # 系统输出设备（loopback 目标）
        self.outs = list_output_devices()          # [(wasapi_id, 显示名), ...]
        self._out_label = {oid: name for oid, name in self.outs}
        # 🔴🔴🔴 APP-116 §1：**字典推导式的两个变量写反了**（真 bug，已实测）。
        #   旧写法 `{name: oid for name, oid in self._out_label.items()}`：
        #     `.items()` 给出的是 **(key=oid, value=name)** ⇒ 解包成
        #       `name=oid`（真正的 id）、`oid=name`（真正的显示名）
        #     ⇒ 建出来的是 `{id: 显示名}` —— **和 `_out_label` 一模一样**，
        #       而不是想要的 `{显示名: id}`。
        #   ⇒ 后果：`self._out_label_back.get(显示名)` **恒为 None**
        #     ⇒ 「语音输出 → 输出设备」选了耳机，`out_id` 也是 None
        #     ⇒ `--out-device` **根本没传给 worker** ⇒ 声音走系统默认设备
        #     （实测 11-20 09:12：`%LOCALAPPDATA%\Confucius4LiveCaption\
        #       session_20261120_091149.log`
        #       「输出设备改为：头戴式耳机 (Plantronics C320-M)（2 声道）」
        #       之后 worker 仍报 `device=默认设备 ⇒ 实际输出:
        #       Speaker (Realtek(R) Audio)` ⇒ **与设备/精度/CUDA 全无关**）。
        #   ⇒ 现在按 `_src_label_back` / `_asr_lang_label_back` 的**同一正确写法**。
        self._out_label_back = {name: oid for oid, name in self._out_label.items()}
        dflt_out = default_output_device_id()
        init_out = dflt_out if dflt_out in self._out_label else \
            (self.outs[0][0] if self.outs else None)
        self.var_out = tk.StringVar(
            value=self._out_label.get(init_out, '（未找到输出设备）'))
        self.cb_out = ttk.Combobox(
            self._g_in_dev, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_out,
            values=[self._out_label[oid] for oid, _ in self.outs])
        self.cb_out.pack(side='left', padx=(0, 8))

        # 音频文件
        self.var_file = tk.StringVar(value=args.file or '')
        self.entry_file = ttk.Entry(self._g_in_dev, width=_GRID_CTRL_CHARS,
                                    textvariable=self.var_file)
        self.entry_file.pack(side='left', padx=(0, 4))
        self.btn_pick_file = ttk.Button(self._g_in_dev, text='选择…',
                                        command=self._pick_file)
        self.btn_pick_file.pack(side='left', padx=(0, 8))

        # 文件回放速度（0=全速跑批，1.0=实时）与循环播放
        self._speed_label = {0.0: '全速', 0.5: '0.5×', 1.0: '1.0×（实时）',
                             1.5: '1.5×', 2.0: '2.0×'}
        self._speed_back = {v: k for k, v in self._speed_label.items()}
        self.var_speed = tk.StringVar(value=self._speed_label[1.0])
        self.cb_speed = ttk.Combobox(
            self._g_in_dev, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_speed,
            values=list(self._speed_label.values()))
        self.cb_speed.pack(side='left', padx=(0, 8))
        self.var_loop = tk.BooleanVar(value=False)
        self.cb_loop = ttk.Checkbutton(self._g_in_dev, text='循环',
                                       variable=self.var_loop)
        self.cb_loop.pack(side='left', padx=(0, 8))

        self.var_source_note = tk.StringVar(value='')
        # 🔴🔴🔴 APP-065 A：说明文字**放在 ① 组的 column 3**（**不放**设备容器里）
        #   ⇒ 否则它的 `reqwidth` 会把 column 2 撑宽 ⇒ **右侧被裁**（150 % 实测）。
        #   ⚠️ 文案已缩短（见 `_sync_source_widgets`）⇒ 不会撑宽 column 3。
        self.lbl_source_note = ttk.Label(g_in,
                                         textvariable=self.var_source_note,
                                         foreground='#555')
        self.lbl_source_note.grid(row=0, column=3, sticky='w',
                                  padx=(12, 0), pady=1)

        # ---- ② 语音识别 ----
        # 🔴 APP-065 A：识别语种（语言）属**正常使用要选的** ⇒ 在本组，
        #   **不放高级**。
        f_asr = ttk.LabelFrame(self._groups, text='② 语音识别', padding=(6, 0))
        f_asr.pack(fill='x', pady=(0, 1))
        g_asr = ttk.Frame(f_asr)
        g_asr.pack(fill='x')
        g_asr.columnconfigure(0, weight=0, uniform='lbl', minsize=_GRID_LABEL_PX)
        g_asr.columnconfigure(1, weight=0)
        g_asr.columnconfigure(2, weight=1)
        ttk.Label(g_asr, text='识别语种', 
                  anchor='e').grid(row=0, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        self.cb_asr_lang = ttk.Combobox(
            g_asr, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_asr_lang,
            values=[self._asr_lang_label[k] for k in self._asr_lang_keys])
        self.cb_asr_lang.grid(row=0, column=1, sticky='w', pady=0)
        self.cb_asr_lang.bind('<<ComboboxSelected>>', self._on_asr_lang_changed)
        self.var_asr_note = tk.StringVar(value='')
        # 🔴 APP-048：**ASR 分区自己的紧凑状态条**
        #    （设备 / 模型+精度 / 加载状态 / RTF / 说话人开关与状态 / 当前说话人）
        # 🔴🔴🔴 APP-065 A：状态条放在**与控件同一行**（column 2）
        #   ⇒ 每组省 21 px ⇒ 字幕区回到 ≥70 %（APP-061⑥）。
        self._strip_asr = self._make_status_strip(g_asr, 'asr',
                                                   grid_row=0, grid_col=2)
        # 🔴🔴🔴 APP-061⑥：分区的**说明行合并进状态栏**
        self._lbl_asr_note = self._bind_wrap(
            ttk.Label(self._adv_frame, textvariable=self.var_asr_note,
                      foreground='#555'),
            self._adv_frame, self.var_asr_note)

        # ---- ③ 翻译 ----
        f_mt = ttk.LabelFrame(self._groups, text='③ 翻译', padding=(6, 0))
        f_mt.pack(fill='x', pady=(0, 1))
        g_mt = ttk.Frame(f_mt)
        g_mt.pack(fill='x')
        g_mt.columnconfigure(0, weight=0, uniform='lbl', minsize=_GRID_LABEL_PX)
        g_mt.columnconfigure(1, weight=0)
        g_mt.columnconfigure(2, weight=1)
        ttk.Label(g_mt, text='目标语言', 
                  anchor='e').grid(row=0, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        self.mt_keys = list(TARGETS)
        self.var_mt = tk.StringVar(value=TARGET_LABELS[args.translate])
        self.cb_mt = ttk.Combobox(
            g_mt, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_mt,
            values=[TARGET_LABELS[k] for k in self.mt_keys])
        self.cb_mt.grid(row=0, column=1, sticky='w', pady=0)
        self.cb_mt.bind('<<ComboboxSelected>>', self._on_mt_changed)
        self.var_mt_note = tk.StringVar(value='')
        # 🔴 APP-048：**翻译分区自己的紧凑状态条**
        # 🔴🔴🔴 APP-065 A：状态条与控件**同行**（column 2）⇒ 省 21 px
        self._strip_mt = self._make_status_strip(g_mt, 'mt',
                                                  grid_row=0, grid_col=2)
        self._lbl_mt_note = self._bind_wrap(
            ttk.Label(self._adv_frame, textvariable=self.var_mt_note,
                      foreground='#555'),
            self._adv_frame, self.var_mt_note)
        # 🔴 草稿译文开关：默认**关闭**，只翻已经定稿的文本。勾上后还会实时翻译
        #   还没定稿的那句，但会占翻译算力、抬高 ASR 积压。
        #   ⚠️ **必须在这里建**（③ 翻译组末尾要用）⇒ 控件本体在 ⑤ 高级组。
        self.var_mt_draft = tk.BooleanVar(value=_init_draft_flag(args))
        self.mt.set_draft(self.var_mt_draft.get())

        # ---- ④ 语音输出 ----
        f_tts = ttk.LabelFrame(self._groups, text='④ 语音输出', padding=(6, 0))
        f_tts.pack(fill='x', pady=(0, 1))
        g_tts = ttk.Frame(f_tts)
        g_tts.pack(fill='x')
        g_tts.columnconfigure(0, weight=0, uniform='lbl', minsize=_GRID_LABEL_PX)
        g_tts.columnconfigure(1, weight=0)
        g_tts.columnconfigure(2, weight=0)
        g_tts.columnconfigure(3, weight=1)
        # 🔴 **TTS 默认开启**（APP-014：TTS 已转为正式功能）
        #    ⚠️ 兼容：命令行显式给了 `--tts off` 时仍按 off；
        #       没给（`None`）⇒ 按**默认开启**处理。
        _tts_arg = getattr(args, 'tts', None)
        self.var_tts_on = tk.BooleanVar(
            value=(True if _tts_arg is None else _tts_arg == 'on'))
        # 🔴🔴🔴 APP-065 A：④ 组保持**唯一标签列**（column 0）
        #   ⇒ 「所有组的标签列宽度一致」这个不变量**不被破坏**。
        #   ⚠️ 曾试过把「音色」标签放 column 2（压成 2 行）⇒ 标签列右边缘
        #      不再是 60 px ⇒ **违反 reviewer 的要求** ⇒ 已撤回。
        #   ⇒ 省纵向空间改走「减小各组 padding」+「全局状态行并入顶栏」。
        ttk.Label(g_tts, text='开关', 
                  anchor='e').grid(row=0, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        self.chk_tts = ttk.Checkbutton(
            g_tts, text='开启语音输出', variable=self.var_tts_on,
            command=self._on_tts_toggled)
        self.chk_tts.grid(row=0, column=1, sticky='w', pady=0)
        self._tts_opts = build_tts_options(self._dev_avail)
        self._tts_opt_by_id = {o['id']: o for o in self._tts_opts}
        self.var_tts_combo = tk.StringVar(value='')
        _tts_voice_lbl = ttk.Label(g_tts, text='音色',
                                   anchor='e')
        _tts_voice_lbl.grid(row=1, column=0, sticky='e',
                            padx=(0, 8), pady=0)
        # 🔴🔴 **只保留音色 A**（APP-007 交付修正，2026-10-23）。
        #    客户包只带 `models/qwen3tts/voices/preset_A.wav`（BRIEF 硬要求：
        #    同事音色 B / 克隆音色 C 一律不进包）。
        #    ⚠️ 之前这里写死 ['A','B','clone'] 是**错的**：
        #      - 选 B ⇒ tts_worker._setup_babelvox_voice 回落 preset_voice_path()
        #        ⇒ **实际发的是音色 A 的声音**（静默错标，用户无从察觉）；
        #      - 选 clone ⇒ 需要 voices/clone_C.npz + torch ⇒ 包内两者都没有
        #        ⇒ 失败回落内置 speaker cindy。
        #    ⇒ 列出来只会让用户选了却拿不到对应的音色。
        #
        # 🔴🔴 APP-022：**新增「跟随说话人（克隆）」选项**（接口预留）。
        #   ⚠️ **默认仍是「预设 A」**（APP-022 明文：「默认仍是预设 A」）。
        # 🔴🔴🔴 APP-027⑤：**本轮真正接入**「跟随说话人（克隆）」
        #   ⇒ 采集器在 `App._collect_clone_pcm` ⇒ 每 30 s 或累计 ≥6 s 新语音
        #      把最近 3–10 s 语音发给 worker ⇒ 换 x-vector（BabelVox）或换边车
        #      参考音频（CUDA）⇒ **下一句起生效**。
        #   ⚠️ **仍保留一条铁律**：克隆**失败**时**显式回落预设 A** + 写日志
        #      ⇒ 绝不静默（§42 的教训）。
        #   ⚠️ **GUI 上显示的是「当前实际使用的音色」**（`_clone_voice_label`）
        #      ⇒ **而不是**用户选的那一项 ⇒ 用户能看见真实状态。
        self.tts_voices = ['A', 'follow_speaker']
        # 🔴🔴 APP-039：**克隆模式标注「实验」**
        #   APP-039 明文：「克隆模式先标'实验'」
        #   ⇒ 用户对它不满意的正是这里（音色切换滞后 >10 s / 换人时渐变 /
        #     后台一直采样）⇒ 正确设计（音色按句绑定 spk + 检测到换人才取样）
        #     **要等 ASR 的说话人旁路接口（ASR-029）** ⇒ 在按新设计重做完之前，
        #     界面必须如实告诉用户它是**实验性**的，不能让默认状态看起来像成品。
        #
        # 🔴🔴🔴 APP-116 §2：音色下拉**增加「预设 B（男声）」**，
        #   且 A 的显示名改成「预设 A（女声）」（reviewer 明文）。
        #   · 预设 A = 女声；预设 B = **模型生成的男声**
        #     （Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice，Apache-2.0 ⇒ 允许分发；
        #      **不是**录音／同事音色／克隆音色／babelvox 样本）。
        #   🔴 **B 只在参考音频文件真的存在时列出**
        #     ⇒ 客户包在**用户抽听点头前**不含 `models/qwen3tts/voices/preset_B.wav`
        #       ⇒ 下拉里**没有**「预设 B（男声）」这一档
        #       （APP-007 的教训：列一个选不了的项 = 静默错标
        #        ——「选 B 却拿到 A 的声音」，用户无从察觉）。
        try:
            import tts_engine as _te0
            _presets_avail = tuple(_te0.preset_voices_available())
        except Exception:
            _presets_avail = ('A',)
        self._tts_voice_label = {'A': '预设 A（女声）',
                                 'follow_speaker': '跟随说话人（克隆·实验）'}
        if 'B' in _presets_avail:
            self.tts_voices = ['A', 'B', 'follow_speaker']
            self._tts_voice_label['B'] = '预设 B（男声）'
        self._tts_voice_back = {v: k for k, v in self._tts_voice_label.items()}
        # 🔴🔴🔳 **APP-099 四.3(a)：MiniMVP 的「整个音色下拉」置灰不可选**。
        #   reviewer APP-099 §2d 复核 APP-098 一.3 后的原话：「克隆并没有
        #   『置灰、不可选』」—— `app413b.clone_check.values` 里那一项仍可选，
        #   `00_main.png` 的音色下拉也是可用状态。旧实现只是给标签加原因后缀、
        #   选中后再拒绝 ⇒ 不满足「置灰、不可选」。
        #   ⇒ 本轮按 reviewer 给的**第一个选项**实现：
        #     ① `ttk.Combobox(state='disabled')` ⇒ 整控件不可交互；
        #     ② 固定显示「预设 A」（MiniMVP 下连克隆项也不列出）；
        #     ③ 悬停提示「MiniMVP 不提供音色克隆」；
        #     ④ 写进 README（见 `docs/APP099_minimvp_voice.md`）。
        #   ⚠️ ttk 的 disabled 控件**不派发 <Enter>** ⇒ tooltip 必须同时挂在
        #      旁边可交互的「音色」Label 上，否则提示永远不会弹出来。
        self._clone_voice_allowed = package_profile.allow_clone_voice()
        self._clone_voice_why = ('' if self._clone_voice_allowed
                                 else package_profile.clone_voice_unavailable_reason())
        if not self._clone_voice_allowed:
            # 🔴 不列克隆项 ⇒ values 里根本没有「跟随说话人」这一档。
            #   （🔴 APP-116 §2：**预设 B 仍要列**（只要参考音频在）
            #     ⇒ MiniMVP / 不能克隆的形态也能用男声。）
            self.tts_voices = ['A'] + (['B'] if 'B' in _presets_avail else [])
            self._tts_voice_label = {k: v for k, v in self._tts_voice_label.items()
                                     if k in self.tts_voices}
            self._tts_voice_back = {v: k for k, v in self._tts_voice_label.items()}
        # 🔴 默认音色：不可用克隆时**强制预设 A**（reviewer：「默认用预设音色 A」）
        _voice_init = str(getattr(args, 'tts_voice', 'A') or 'A')
        if not self._clone_voice_allowed and _voice_init not in self.tts_voices:
            _voice_init = 'A'
            try:
                print('[tts] 🔴 %s ⇒ 音色回落「预设 A」'
                      % self._clone_voice_why, file=sys.stderr, flush=True)
            except Exception:
                pass
        self.var_tts_voice = tk.StringVar(
            value=self._tts_voice_label.get(_voice_init, '预设 A（女声）'))
        self.cb_tts_voice = ttk.Combobox(
            g_tts,
            state=('readonly' if self._clone_voice_allowed else 'disabled'),
            width=_GRID_CTRL_CHARS,
            textvariable=self.var_tts_voice,
            values=[self._tts_voice_label[k] for k in self.tts_voices])
        self.cb_tts_voice.grid(row=1, column=1, sticky='w', pady=0)
        self.cb_tts_voice.bind('<<ComboboxSelected>>', self._on_tts_voice_changed)
        if not self._clone_voice_allowed:
            self._set_strip_tooltip(_tts_voice_lbl, self._clone_voice_why)
            self._set_strip_tooltip(self.cb_tts_voice, self._clone_voice_why)
        # 🔴🔴 APP-027⑤：**当前实际使用的音色**（独立标签，不在下拉里）
        #   ⇒ 用户随时能看见「现在到底在用预设 A 还是克隆」。
        # 🔴🔴🔴 APP-065 A：放在**音色下拉右侧**（column 4）。
        self.var_tts_voice_now = tk.StringVar(value='预设 A')
        # 🔴🔴🔳 APP-069④ / APP-070② A：未就绪被跳过的句数（诚实记账）
        # 🔴🔴🔳 **APP-113 §1（方案 B）**：就绪前**不再跳过** ⇒ 改为**排队等待**
        #   ⇒ 本计数器现在统计「**worker 失败/退出清空的句数**」
        #     （APP-114 §2.1：唯一允许丢弃的路径）；正常慢加载 ⇒ 恒为 0
        #     ⇒ **一句不丢**。
        self._tts_skip_not_ready = 0
        # 🔴🔴🔳 APP-113 §1：**就绪前排队**的定稿译文（GUI / CLI 共用一份实现）
        self._tts_pending_q = TtsReadyQueue(on_log=self._ui_log)
        ttk.Label(g_tts, textvariable=self.var_tts_voice_now,
                  foreground='#1565c0').grid(row=1, column=2, sticky='w',
                                             padx=(8, 0), pady=0)
        ttk.Label(g_tts, text='输出设备', 
                  anchor='e').grid(row=2, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        # 复用 App 已有的输出设备列表（MME/WASAPI）—— C-101 P4 第 4 条
        self.var_tts_out = tk.StringVar(
            value=self._out_label.get(init_out, '（未找到输出设备）'))
        self.cb_tts_out = ttk.Combobox(
            g_tts, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_tts_out,
            values=[self._out_label[oid] for oid, _ in self.outs])
        self.cb_tts_out.grid(row=2, column=1, sticky='w', pady=0)
        # 🔴🔴🔴 APP-021⑤：**输出设备下拉**必须绑变更事件。
        #   旧行为：`cb_tts_out` **没有**绑 `<<ComboboxSelected>>`
        #   ⇒ 改了下拉**完全没有效果** ⇒ 用户以为换了设备，声音还是从旧设备出。
        self.cb_tts_out.bind('<<ComboboxSelected>>', self._on_tts_out_changed)
        self.var_tts_note = tk.StringVar(value='')
        # 🔴 APP-048：**语音输出分区自己的紧凑状态条**
        self._strip_tts = self._make_status_strip(g_tts, 'tts',
                                                   grid_row=0, grid_col=3,
                                                   grid_rowspan=3)
        self._lbl_tts_note = self._bind_wrap(
            ttk.Label(self._adv_frame, textvariable=self.var_tts_note,
                      foreground='#555'),
            self._adv_frame, self.var_tts_note)

        # ---- ⑤ 高级（不常用项）----
        # 🔴🔴🔴 APP-065 A：「高级」**只放用户平时不需要动的东西**，
        #   且**每一项要有一句话提示说明作用**。
        #   ⚠️ 设备选择（GPU/NPU/CPU）属**不常用** ⇒ 三个后端下拉都在高级里。
        #   ⚠️ **正常使用要选的（输入源 / 语言 / 是否配音 / 音色）一律不在高级**
        #     ⇒ 分别在 ①②③④ 组里（上方）。
        # 🔴 **设备下拉的初值设置**由 `_init_combo_values` 完成（在本函数末尾）。
        g_adv = ttk.Frame(self._adv_frame)
        g_adv.pack(fill='x')
        g_adv.columnconfigure(0, weight=0, uniform='lbl', minsize=_GRID_LABEL_PX)
        g_adv.columnconfigure(1, weight=0)
        g_adv.columnconfigure(2, weight=1)
        ttk.Label(g_adv, text='识别后端', 
                  anchor='e').grid(row=0, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        self._asr_opts = build_asr_options(self._dev_avail)
        self._asr_opt_by_id = {o['id']: o for o in self._asr_opts}
        self.var_asr_combo = tk.StringVar(value='')
        self.cb_asr_combo = ttk.Combobox(
            g_adv, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_asr_combo,
            values=[o['label'] for o in self._asr_opts])
        self.cb_asr_combo.grid(row=0, column=1, sticky='w', pady=0)
        self.cb_asr_combo.bind('<<ComboboxSelected>>', self._on_asr_combo_changed)
        ttk.Label(g_adv, text='翻译后端', 
                  anchor='e').grid(row=1, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        self._mt_opts = build_mt_options(self._dev_avail)
        self._mt_opt_by_id = {o['id']: o for o in self._mt_opts}
        self.var_mt_combo = tk.StringVar(value='')
        self.cb_mt_combo = ttk.Combobox(
            g_adv, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_mt_combo,
            values=[o['label'] for o in self._mt_opts])
        self.cb_mt_combo.grid(row=1, column=1, sticky='w', pady=0)
        self.cb_mt_combo.bind('<<ComboboxSelected>>', self._on_mt_combo_changed)
        ttk.Label(g_adv, text='语音后端', 
                  anchor='e').grid(row=2, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        self.cb_tts_combo = ttk.Combobox(
            g_adv, state='readonly', width=_GRID_CTRL_CHARS,
            textvariable=self.var_tts_combo,
            values=[o['label'] for o in self._tts_opts])
        self.cb_tts_combo.grid(row=2, column=1, sticky='w', pady=0)
        self.cb_tts_combo.bind('<<ComboboxSelected>>', self._on_tts_combo_changed)
        # 🔴🔴🔴 APP-116 §3（用户 11-20：「使用频率不高」⇒ 界面去掉 4 个选项）：
        #   从 GUI 移除：**草稿译文** / **重试翻译** / **区分说话人** / **显示说话人**。
        #   ⚠️ **行为保持现在的默认值不变**，只是**不再在界面上出现**：
        #     ① 草稿译文   ⇒ 默认**关闭**（`self.var_mt_draft` 仍在 ③ 翻译组建好，
        #        行为完全不变；命令行 `--mt-draft` / `LIVECAP_DRAFT` 也保留）；
        #     ② 重试翻译   ⇒ 按钮不再显示；`_retry_mt()` **函数保留**
        #        （失败后重启进程仍可重试）；
        #     ③ 区分说话人 ⇒ `self.var_speaker` 保留，**默认值不变**
        #        （= `self._speaker_enabled`，即 APP-054 的「旁路默认关闭」）；
        #     ④ 显示说话人 ⇒ `self.var_show_spk` 保留，**默认值不变**（True，
        #        APP-040④「默认打开」）。
        #   ⚠️ **变量名一律不改**（`app227` 的 D2 判据要求
        #     `_enable_speaker_for_clone` 的 AST 里含 `var_speaker`；
        #     `app204` 的快照也读 `var_speaker`）。
        #   ⚠️ **行号重排**：3–6 四个行被删 ⇒ 后面几项**上移**，
        #     避免布局留空洞（用户明确要求「布局不留空洞、不被裁剪」）。
        #   🔴 **顺手修掉一个真重叠**：旧的「区分说话人」提示文字
        #     与「离线朗读」按钮**都在 row=7 / column=1** ⇒ 互相压盖；
        #     现在提示文字整块删除 ⇒ 重叠消失。
        #
        # 🔴🔴🔴 APP-054 / APP-065 B 的历史（保留供审计）：
        #   · APP-054：**说话人旁路默认关闭**（v1.13 阻断级回归的止血措施），
        #     勾选**只影响后续会话**（旁路线程在会话开始时建立）；
        #   · APP-065 B：「说话人识别」改名「区分说话人（用于克隆）」，
        #     放在高级里并绑 `command`（取消勾选 ⇒ 音色切回 A 并提示）。
        #   ⇒ 现在只是**控件不再出现在界面上**，上述行为与默认值**一律不变**。
        self.var_show_spk = tk.BooleanVar(value=True)   # APP-040④：默认打开
        self.var_speaker = tk.BooleanVar(value=bool(self._speaker_enabled))
        # 「重试翻译」按钮已移除（APP-116 §3）⇒ 置 None 占位。
        #   状态轮询里的 `self.btn_mt_retry.configure(...)` 会被既有
        #   `except Exception` 吞掉（见 `_track_mt_state`）⇒ 不会报错。
        self.btn_mt_retry = None
        # 🔴 **离线朗读入口**（用户需求：上传文件 / 对话框输入文本 ⇒ 直接播报）
        ttk.Label(g_adv, text='离线朗读',
                  anchor='e').grid(row=3, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        self.btn_offline = ttk.Button(
            g_adv, text='📖 离线朗读…', width=16,
            command=self._open_offline_reader)
        self.btn_offline.grid(row=3, column=1, sticky='w', pady=0)
        ttk.Label(g_adv, text='上传音频或输入文本直接播报，不经过识别与翻译',
                  foreground='#555').grid(row=3, column=2, sticky='w',
                                          padx=(8, 0), pady=0)
        # 🔴 **测试声音**按钮（APP-021④）：把「播放链路」与「TTS 合成」拆开。
        #   走**同一个 worker 的 Player** 播 1 s 440 Hz 正弦波。
        ttk.Label(g_adv, text='测试声音',
                  anchor='e').grid(row=4, column=0, sticky='e',
                                   padx=(0, 8), pady=0)
        self.btn_tts_test = ttk.Button(g_adv, text='🔊 测试声音', width=14,
                                       command=self._on_tts_test_sound)
        self.btn_tts_test.grid(row=4, column=1, sticky='w', pady=0)
        ttk.Label(g_adv, text='播放 1 秒测试音，验证输出设备与播放链路',
                  foreground='#555').grid(row=4, column=2, sticky='w',
                                          padx=(8, 0), pady=0)
        # ⚠️ **耳机提示**（APP-014：TTS 转正式功能 ⇒ 默认开启）
        #   TTS 从**系统输出设备**播放，而 ASR 可能采**系统回环**⇒
        #     不戴耳机会把 TTS 的声音**再采回去** ⇒ 自激 / 回声 / 重复词。
        ttk.Label(g_adv, text='⚠️ 戴耳机',
                  anchor='e', foreground='#b26a00').grid(
                      row=5, column=0, sticky='e', padx=(0, 8), pady=0)
        ttk.Label(g_adv, text='避免 TTS 声音被 ASR 回采造成回授',
                  foreground='#b26a00').grid(row=5, column=2, sticky='w',
                                           padx=(8, 0), pady=0)
        # 🔴 **全局说明文字**（APP-048：顶部说明也要换行）
        self._lbl_note.pack(fill='x', padx=4, pady=(2, 0))
        # 🔴 **离线朗读用途说明**（APP-052 ②：独立变量 ⇒ 不与设备说明重复）
        #   ⚠️ 保留 `_lbl_tts_note2` 这个属性名（既有验收脚本可能引用）。
        self.var_tts_note2 = tk.StringVar(value='')
        self._lbl_tts_note2 = self._bind_wrap(
            ttk.Label(g_adv, textvariable=self.var_tts_note2, foreground='#555'),
            g_adv, self.var_tts_note2)

        # 🔴🔴🔴 APP-041 / APP-042：**启动流程状态**（初始化）
        #   ⚠️ 这些是**运行时状态标志**，必须在**控件建完之后**立刻初始化
        #      （`_poll` 第一次跑就会读它们）⇒ 漏初始化 ⇒
        #      `AttributeError: _tts_startup_pending`（APP-065 A 重排时
        #      连同旧区块一起被替换掉了 ⇒ 这里补回）。
        #   - `_tts_startup_pending` = 待办（等 ASR→MT 就绪）
        #   - `_tts_startup_done`    = 已处理（保证**只初始化一次**）
        self._tts_startup_pending = False
        self._tts_startup_done = False
        # 🔴 APP-041：ASR 引擎就绪 / 失败的标记（用于启动顺序判断）
        self._asr_ready = False
        self._asr_failed = False
        # 🔴🔴🔴 APP-042：**自适应加速播放**的状态
        #   `_seg_target_wall` = 段号 → 这句的**目标开播墙钟**（`time.time()`）
        #   `_session_wall0`    = 会话起点墙钟（目标时刻的基准）
        #   ⚠️ **有界**（与 `_spk_by_seg` 同一纪律）⇒ 长会话不无界增长。
        self._seg_target_wall: dict = {}
        self._session_wall0 = None
        self._offline_dlg = None             # 离线朗读对话框（Toplevel）
        # 🔴🔴🔴 APP-065 A：**TTS worker 实例**（`TTSService`）**必须先初始化**。
        #   旧实现只在 `_on_tts_toggled()` 里赋值 ⇒ **首次调用前**访问
        #   `self.tts` 会 `AttributeError: 'App' object has no attribute 'tts'`
        #   （APP-065 A 截图脚本在「配音开启」分支实测到）。
        #   ⇒ 现在：**先置 None** ⇒ 任何路径访问都安全。
        self.tts = None

        # ⚠️ height=10（行）：**这是状态栏可见的关键**。
        #    ScrolledText 默认请求高度 718 px（24 行），在 1080x700 窗口里
        #    pack 优先满足它 ⇒ 状态栏被压成 1 px（实测）。
        #    配合「bot 在 txt 之前 pack」，窗口再小也是压 txt 而不是压状态栏。
        # 🔴🔴🔴 APP-061⑥：字幕字体**保持 13pt**（reviewer 明文），
        #   padding 略收；`height=10` 保持不变（ScrolledText 默认请求 718 px，
        #   会把状态栏压成 1 px —— 见上面的注释）。
        self.txt = scrolledtext.ScrolledText(root, wrap='word', font=('Microsoft YaHei UI', 13),
                                             relief='flat', padx=10, pady=8, spacing3=6,
                                             height=10)
        self.txt.pack(fill='both', expand=True, padx=8, pady=(2, 4))
        self.txt.tag_config('partial', foreground='#9a9a9a')
        self.txt.tag_config('mt', foreground='#1565c0')            # 定稿译文
        self.txt.tag_config('mt_partial', foreground='#7aa7d0')    # 实时译文草稿
        self.txt.configure(state='disabled')

        # ── 三个组合下拉的初值（命令行 > 配置文件 > 推荐默认）──────────
        # ⚠️ 找不到匹配项 ⇒ 回退到该分区的默认选项 + **明确提示**（不能卡死）。
        self._combo_notes = []
        self._asr_effective_device = None      # 当前引擎实际用的设备
        self._tts_precision = getattr(args, 'tts_precision', 'f32')
        self._init_combo_values(args)

        self._toggle_overlay()
        self._sync_source_widgets()
        root.protocol('WM_DELETE_WINDOW', self.quit)
        # 预热 transformers / openvino_genai 的导入 —— 必须在**主线程**里做，
        # 而且要在任何后台线程起之前。
        #
        # 原因：transformers 4.57 是延迟导入，两个线程同时首次 import 同一个类
        # 会抛 ImportError（实测 8 线程并发有 2 个失败）。ASR 引擎线程和翻译线程
        # 都会 import transformers，并发时翻译侧就起不来（表现为「翻译一直加载中」）。
        # 这里先在主线程导入完，后台线程再 import 就只是取现成的属性。
        try:
            _pw = prewarm_transformers()
            if _pw > 0.2:
                self._ui_log(f'prewarm transformers {_pw:.1f}s')
        except Exception as e:
            self._ui_log(f'prewarm transformers failed: {type(e).__name__}: {e}')
        # 🔴🔴🔴 APP-063 ②（D2 补齐 (a)，2026-11-02）：
        #   **GUI 启动时 `--tts-voice follow_speaker` ⇒ 自动打开旁路**。
        #   reviewer 原文：「(a) GUI 用 `--tts-voice follow_speaker` 启动，
        #     或者不改下拉直接开启 TTS（`_on_tts_toggled`），
        #     都只打日志"将使用预设 A"，**不会自动开旁路**。」
        #   ⇒ 现在：**启动路径**也调 `_enable_speaker_for_clone`（幂等）。
        #   ⚠️ 必须放在 `var_speaker` / `_spk_bridge` 都建好之后
        #     （本段在 `_build_ui` 之后 ⇒ 满足）。
        try:
            _voice0 = str(getattr(args, 'tts_voice', 'A') or 'A')
            if _voice0 == 'follow_speaker':
                self._enable_speaker_for_clone('GUI 启动参数 --tts-voice follow_speaker')
        except Exception:
            pass
        # 🔴🔴🔳 **APP-113 §2：ASR 与 TTS「并行加载」（GUI 侧）**
        #   reviewer 原文：「现在 TTS 边车在 ASR 加载完之后才启动…改为**启动时
        #     同时拉起 TTS 边车**（独立进程、CUDA，不和 ASR 抢 GPU.0）。」
        #   ⇒ **在 ASR 开始加载之前**先把 CUDA 边车拉起来：
        #     `TTSService.__init__` → `start()` → `Popen` **立即返回**
        #     （模型在 **worker 进程内**加载）⇒ 随后的 ASR 加载与它**真并行**。
        #   ⚠️ **非 CUDA（GPU.0/NPU）保持原来的串行顺序**
        #     （沿用「auto=False 防 GPU 编译死锁」：同一张卡上不并行编译）。
        #   ⚠️ **同一入口**（APP-041 明文「同一入口，不要另写一套」）：
        #     仍然调 `_on_tts_toggled()` ⇒ 与手动勾选的行为一致。
        #   ⚠️ 标 `_tts_startup_done = True` ⇒ `_arm_startup_tts` /
        #     `_maybe_startup_tts`（等 ASR/MT 就绪那条）**不会再起第二次**。
        self._tts_parallel_started = False
        try:
            _tdev = str(self._dev_choices.get('tts')
                        or getattr(args, 'tts_device', '') or '')
            # 🔴🔴🔳 **APP-119 §1 连带**：出厂默认现在是 ASR=GPU.0 ／ TTS=NPU
            #   ⇒ **异卡** ⇒ 应当并行加载。
            #   ⇒ 判定改成「**与 ASR 是否同一张卡**」（`_same_accel`），
            #     不再是写死的「TTS 是不是 CUDA」。
            _adev = str(self._dev_choices.get('asr')
                        or getattr(args, 'asr_device', '') or '')
            _same_card = _same_accel(_adev, _tdev)
            if (not _same_card and self.var_tts_on.get()
                    and _tts_parallel_enabled()):
                self._tts_startup_done = True
                self._tts_parallel_started = True
                self._ui_log('[TTS] APP-113 §2：TTS 边车**与 ASR 并行加载**'
                             '（独立进程；ASR=%s ／ TTS=%s ⇒ 异卡，不并行编译）'
                             % (_adev or '—', _tdev or '—'))
                self._on_tts_toggled()
            else:
                self._ui_log('[TTS] APP-113 §2：TTS 档位 = %s ⇒ **保持串行**'
                             '（%s）'
                             % (_tdev or '—',
                                ('与 ASR（%s）**同一张卡** ⇒ auto=False 防编译死锁'
                                 % (_adev or '—')) if _same_card
                                else '环境变量 LIVECAP_TTS_PARALLEL=0 ⇒ 强制串行'))
        except Exception as e:
            # 🔴 并行启动失败 ⇒ **回落串行**（不阻断启动）
            self._tts_startup_done = False
            self._tts_parallel_started = False
            self._ui_log('[tts] APP-113 §2 并行启动异常（回落串行）：%r' % (e,))
        self.load_engine()
        root.after(self.POLL_MS, self._poll)

    def _capture_self_ref_pcm(self, seg) -> None:
        """🔴🔴🔳 APP-089 §2c-1：**抓 self_ref 素材**（这句自己的音频）。

        🔴 **只做 numpy 切片**（不算嵌入、不算 x-vector）
        ⇒ **ASR 线程零阻塞**（切片是 O(n) 内存拷贝，不是计算）。

        ⚠️ **有界**：只留最近 `SELF_REF_KEEP` 段（每段 ≤ 8 s ⇒ 内存有界）。
        """
        try:
            pcm = self._clone_pol.self_ref_pcm(seg)
        except Exception:
            return
        if pcm is None:
            return
        try:
            self._spk_self_ref[seg] = pcm
            if len(self._spk_self_ref) > SELF_REF_KEEP:
                for _k in list(self._spk_self_ref.keys())[:-SELF_REF_KEEP]:
                    self._spk_self_ref.pop(_k, None)
        except Exception:
            pass

    def _maybe_send_self_ref(self, seg) -> bool:
        """🔴🔴🔳 APP-089 §2c-1：**提交前**按需发 self_ref（用这句自己的音频）。

        ## 触发条件
        该句所属说话人**还没有登记音色** ⇒ 用**这句自己的音频**提 x-vector
        ⇒ **从第一句就开始克隆**（不再回落预设 A）。

        🔴 **不发的情况**：
        - 该 spk **已经**有登记音色 ⇒ 用它自己的（更准）；
        - 没有 self_ref 素材（音频太短 / 已被缓冲挤掉）；
        - 已经在克隆模式且有全局音色（EXT 的 `latest_path` 路径，本轮不移植）。

        ⚠️ **失败不抛异常**：发不出去就回落预设 A（旧行为）。
        """
        try:
            if seg is None or self.tts is None:
                return False
            if not getattr(self.tts, 'active', False):
                return False
            # 🔴🔴🔳 APP-089 §2c-1 **闸门**：**只有克隆模式才允许 self_ref 克隆**
            #   🔴 **漏这道闸门 ⇒ 选中「预设 A」时每句都走 self_ref 克隆**
            #     （§168 ⑤ 实测：78/78 句 `voice_kind='clone'`、`voice_self_ref=true`
            #      ⇒ 用户选了预设 A，实际每句都在克隆 ⇒ 与 reviewer 2026-11-07（v2.4）
            #      已定的口径「`preset voice selected => never register clone voices`」
            #      **直接冲突** ⇒ 这是**同一口径的漏实现**，不是新口径）。
            #   ⇒ **与同文件姊妹闸门同一口径**（98cf8fc）：
            #     GUI `_pump_spk_voices` 用 `_clone_enabled`；CLI 用 `_want_clone`。
            #   ⚠️ **与 `_pump_spk_voices` 的差别**：那边是「pending 排队」，
            #     切到克隆后仍会登记；这边 self_ref **按句现算现用** ⇒
            #     预设 A 时**根本不产生** self_ref 素材 ⇒ 切到克隆后**从下一句起**
            #     才有 self_ref（**不改既有「切到克隆后能克隆」的能力**）。
            if not getattr(self, '_clone_enabled', False):
                return False
            spk = self._spk_voices.spk_of(seg)
            if spk and self._spk_voices.has_voice(spk):
                return False       # 该 spk 已有音色 ⇒ 不用 self_ref
            pcm = self._spk_self_ref.get(seg)
            if pcm is None:
                return False
            ok = self.tts.spk_voice_seg(seg, pcm)
            if ok:
                self._spk_self_ref.pop(seg, None)
                self._ui_log('[spk] 第 %d 段用**自己的音频**做 self_ref 克隆'
                             '（该说话人还没有登记音色）' % seg)
            return bool(ok)
        except Exception as e:
            self._ui_log('[spk] self_ref 发送失败（忽略）：%s' % e)
            return False

    def _reset_clone_session(self) -> None:
        """🔴🔴🔳 APP-089 §2b：**会话开始清空**克隆状态。

        reviewer 原话（`CORRECTIONS_APP.md` APP-089 §2b）：
        > **每个会话用自己的克隆参考**：会话开始时清空克隆目录
        > （`%LOCALAPPDATA%\\Confucius4LiveCaption\\clone_voices` 或
        > `LIVECAP_CLONE_VOICES_DIR`），同时清空 `_spk_bind`/`_spk_voices`/
        > 策略层的缓存。

        ⇒ 本方法做三件事：
        ① 策略层 `reset_session()`（清克隆目录 + 本层缓存）；
        ② worker 侧 `clear_spk_voices()`（清 `_spk_voices` **和** `_spk_bind`）；
        ③ App 侧的 `_spk_by_seg` / `_seg_span` / 各种 pending 队列清空。

        ⚠️ **失败不抛异常**：清理失败不该让会话起不来。
        """
        # ① 策略层（克隆目录 + 缓存）
        try:
            self._clone_pol.reset_session()
        except Exception as e:
            self._ui_log('[spk] 会话重置（策略层）失败（忽略）：%s' % e)
        # ② worker 侧（`_spk_voices` + `_spk_bind`）
        try:
            if self.tts is not None and getattr(self.tts, 'active', False):
                self.tts.clear_spk_voices()
        except Exception as e:
            self._ui_log('[spk] 会话重置（worker 侧）失败（忽略）：%s' % e)
        # ③ App 侧
        try:
            self._spk_by_seg.clear()
            self._seg_span.clear()
            self._spk_pending_embed = []
            self._spk_voice_sent = set()
            self._spk_fallback_seen = set()
            self._spk_reason_seen = set()
        except Exception as e:
            self._ui_log('[spk] 会话重置（App 侧）失败（忽略）：%s' % e)

    def _clone_nearest(self, seg, spk, sim):
        """🔴🔴🔳 APP-086(2)a：**无标签句 ⇒ 最近已登记说话人**（cos ≥ 0.25）。

        🔴 **走既有的 `spk_update` 通道**（不是提交命令的 `spk`）
        ⇒ worker 侧 `_spk_bind` 后写覆盖先写
        ⇒ **官方标签晚到时自动胜出**（不会用错的人）。
        🔴 **已有官方标签 ⇒ 一律不推**（官方优先）。
        """
        try:
            if self._spk_voices.spk_of(seg):
                return
            if self.tts is None or not getattr(self.tts, 'active', False):
                return
            if self.tts.spk_update_seg(seg, spk, None):
                self._ui_log('[spk] 第 %d 段无标签 ⇒ 取最近说话人 %s'
                             '（cos %.3f）' % (seg, spk, sim))
        except Exception as e:
            self._ui_log('[spk] 最近说话人补发失败（忽略）：%s' % e)

    # -- 组合下拉（APP-007）---------------------------------------------
    def _resolve_mt_engine_key(self, key, dev):
        """把翻译引擎键解析成**实际模型键**（用户决策：下拉里不显示 auto）。

        'auto' 的 device 是 None、model 是 None（走 translator.DEFAULT_MODEL），
        语义上不是「某个设备 × 某个量化」⇒ 启动时把它解析成同设备下
        **本机确实存在**的实际引擎（gpu_int8cw / npu_int8cw ...）。
        """
        if key != 'auto':
            return key
        cands = [k for k in MT_ENGINES
                 if k != 'auto' and MT_ENGINES[k].get('device') == dev]
        for k in cands:
            if mt_available(k):
                return k
        for k in cands:
            if k in MT_ENGINES:
                return k
        return next((k for k in MT_ENGINES if k != 'auto'), 'auto')

    def _init_combo_values(self, args):
        """给三个组合下拉设初值；找不到匹配项就回退并提示。"""
        # ---- ASR ----
        want = f'{args.engine}@{self._dev_selected["asr"]}'
        opt = self._asr_opt_by_id.get(want)
        if opt is None:
            opt = next((o for o in self._asr_opts
                        if o['engine'] == args.engine), None)   # 同引擎、任意设备
        if opt is None and self._asr_opts:
            opt = self._asr_opts[0]
        if opt is None:
            self._combo_notes.append('ASR：没有可用后端')
            self.var_asr_note.set('本机未检测到 GPU/NPU，CPU 推理已隐藏；'
                                  '可用命令行 --asr-device CPU 启动')
        else:
            self.var_asr_combo.set(opt['label'])
            self._dev_choices['asr'] = opt['device']
            self.var_note.set(opt.get('note', ''))

        # ---- 翻译（auto 先解析成实际模型键）----
        # 🔴🔴🔳 **APP-119 §2：不再有「enforce 后的真值」** ——
        #   旧的 D4 规则（MT 与 TTS 同 NPU ⇒ 自动把 MT 挪到 GPU.0）**已删除** ⇒
        #   `_dev_choices` 就是**用户的原始选择**，不需要再区分「真值/原始值」。
        #   ⚠️ 仍用 `_dev_choices`（而不是 `_dev_selected`）：`_dev_choices`
        #     是**本机可用设备解析后的结果**（用户选的设备本机不存在时会回退）
        #     ⇒ 用它选 combo ⇒ 界面显示与实际跑的一致。
        _mt_dev_truth = self._dev_choices.get('mt') or \
            self._dev_selected['mt']
        mt_key = self._resolve_mt_engine_key(args.mt_engine, _mt_dev_truth)
        # ⚠️ 翻译组合的 id 是「量化@设备」（不是 engine@设备，见 build_mt_options），
        #    且 engine_key 与量化是**多对一**（gpu_int8cw / npu_int8cw 同模型）。
        #    ⇒ 先按「同 engine + 同设备」找，找不到再按「同设备 + 同精度」找。
        want_dev = _mt_dev_truth
        opt = next((o for o in self._mt_opts
                    if o['engine'] == mt_key and o['device'] == want_dev), None)
        if opt is None:
            want_prec = MT_PRECISION.get(mt_key)
            opt = next((o for o in self._mt_opts
                        if o['device'] == want_dev and o['precision'] == want_prec),
                       None)
        if opt is None:
                opt = next((o for o in self._mt_opts
                            if o['engine'] == mt_key), None)   # 同 engine、任意设备
        if opt is None:
            # 🔴🔴🔳 APP-067 ③/④：**兜底也必须尊重 `want_dev`**。
            #   ⇒ 旧实现最后兜底 `self._mt_opts[0]`
            #      ⇒ `_mt_opts[0]` 通常是 **NPU 那一项**（实测 mt_opts 首项
            #        = ('gpu_int8cw','NPU','INT8-CW')）
            #      ⇒ 即使 `want_dev` 是 GPU.0，兜底也会**落到 NPU**
            #      ⇒ `self._dev_choices['mt'] = 'NPU'`
            #      ⇒ 接着 D4 enforce 命中 ⇒ **模态弹框** ⇒ 无头探针挂死
            #        （**APP-119 §2 之后 D4 enforce 已删除** ⇒ 这条历史坑
            #          不再会发生；本兜底逻辑仍保留）
            #      ⇒ 状态栏也显示「模型 Intel NPU」（违反 APP-063）。
            #   ⇒ 现在：先找「同设备」的任意项 ⇒ 仍找不到才用 `_mt_opts[0]`
            #      （**最后**兜底，且这时 `want_dev` 本机不可用 ⇒ 无解）。
            opt = next((o for o in self._mt_opts
                        if o['device'] == want_dev), None)
        if opt is None and self._mt_opts:
            opt = self._mt_opts[0]
        if opt is None:
            self._combo_notes.append('翻译：没有可用后端')
            self.var_mt_note.set('本机未检测到 GPU/NPU，CPU 推理已隐藏；'
                                  '可用命令行 --mt-device CPU 启动')
        else:
            self.var_mt_combo.set(opt['label'])
            self._dev_choices['mt'] = opt['device']
            self.var_mt_note.set(opt.get('note', ''))
            # 🔴🔴🔳 **APP-119 §2：这里不再（也不需要）调 enforce** ——
            #   旧的 `_enforce_no_npu_conflict` **整体删除** ⇒
            #   ① 不会再有「模态弹框」（当年 `app231`/`app238` 无头探针
            #      **永久挂起** >5 min 的根因：`messagebox.showwarning`
            #      ← `_enforce_no_npu_conflict` ← `_init_combo_values`）；
            #   ② 用户把 MT 选到 NPU ⇒ **就真的跑在 NPU**（不再被偷偷挪走）。
            # 🔴 **GUI 显示的组合必须真的生效**：TranslationService 是用
            #    args.mt_engine（可能是 'auto'）建的 ⇒ 'auto' 恒等于 INT8-CW。
            #    若组合落在 INT4-CW（或别的 engine 键），必须在这里
            #    set_engine → set_device 纠正，否则界面显示与实际跑的不一致。
            #    顺序铁律：先 set_engine，后 set_device。
            try:
                if opt['engine'] != getattr(self.mt, 'engine_key', None):
                    self.mt.set_engine(opt['engine'])
                self.mt.set_device(opt['device'])
            except Exception as e:
                self._combo_notes.append(f'翻译后端初始化失败：{e}')

        # ---- 语音 ----
        want = f'{self._dev_selected["tts"]}@{self._tts_precision}'
        opt = self._tts_opt_by_id.get(want)
        if opt is None:
            opt = next((o for o in self._tts_opts
                        if o['device'] == self._dev_selected['tts']), None)
        if opt is None and self._tts_opts:
            opt = self._tts_opts[0]
        # 🔴🔴🔴 APP-061②：**不可用的项不作为初值**（CUDA 边车环境缺失时）
        #   ⇒ 退回到第一个**可用**项，并在说明里写明 CUDA 为什么不可用。
        if opt is not None and opt.get('disabled'):
            usable = next((o for o in self._tts_opts
                           if not o.get('disabled')), None)
            if usable is not None:
                self._combo_notes.append(
                    '语音：「%s」不可用（%s）⇒ 已改用「%s」'
                    % (opt['label'], opt.get('why') or '本机不可用',
                       usable['label']))
                opt = usable
        if opt is None:
            self._combo_notes.append('语音：没有可用组合')
            self.var_tts_note.set('本机未检测到 GPU/NPU，CPU 推理已隐藏；'
                                  '可用命令行 --tts-device CPU 启动')
        else:
            self.var_tts_combo.set(opt['label'])
            self._dev_choices['tts'] = opt['device']
            self._tts_precision = opt['precision']
            self.var_tts_note.set(self._tts_note_text(opt))

        # ⚠️ TranslationService.__init__ 里的 _apply_engine_defaults 会用
        #    MT_ENGINES[key]['device'] **覆盖**显式传入的 device ⇒ 上面的
        #    set_engine → set_device 已一并纠正（顺序铁律：先 engine 后 device）。

        if self._combo_notes:
            msg = '；'.join(self._combo_notes)
            self.var_note.set(msg)
            self.var_status.set(msg)
        device_config.save_config(dict(self._dev_choices))

    def _cur_asr_opt(self):
        """当前选中的 ASR 组合选项（按 label 反查；label 必须全局唯一）。"""
        lab = self.var_asr_combo.get()
        for o in self._asr_opts:
            if o['label'] == lab:
                return o
        return None

    def _cur_mt_opt(self):
        lab = self.var_mt_combo.get()
        for o in self._mt_opts:
            if o['label'] == lab:
                return o
        return None

    def _cur_tts_opt(self):
        lab = self.var_tts_combo.get()
        for o in self._tts_opts:
            if o['label'] == lab:
                return o
        return None

    # -- 设备 / 引擎 ------------------------------------------------------
    def _mic_index(self):
        for i, label in self.mics:
            if label == self.var_mic.get():
                return i
        return None

    def _out_device_id(self):
        """当前选中的系统输出设备 WASAPI id（None = 系统默认）。"""
        return self._out_label_back.get(self.var_out.get())

    # -- 音频来源 --------------------------------------------------------
    def _cur_source_key(self):
        return self._src_label_back.get(self.var_source.get(), 'mic')

    # -- ASR 识别语种 -----------------------------------------------------
    def _cur_asr_lang(self):
        """当前选中的识别语种（英文名；None = 自动检测）。"""
        k = self._asr_lang_label_back.get(self.var_asr_lang.get(), ASR_LANG_AUTO)
        return None if k == ASR_LANG_AUTO else k

    def _asr_src_hint(self):
        """🔴🔴 APP-099 四.3(d)：给 translator 的**可信**源语种标签。

        优先级：
          ① 用户显式指定的识别语种（GUI 下拉 / ``--asr-lang``）⇒ 最可信；
          ② ASR 模型自报的 ``language {X}`` 标签（``OVEngine.cur_lang``，
             本轮把 ``_parse()`` 已经解析出来却被丢弃的 lang 留了下来）。
        两者都没有 ⇒ None ⇒ translator 退回 APP-097 的脚本判定
        （拉丁文本**不会**被当成 en 跳过）。

        ⚠️ 只作为 ``src_hint`` 下传，**不改任何默认值、不跳过 ASR 识别**。
        """
        forced = self._cur_asr_lang()
        if forced:
            return forced
        return getattr(getattr(self, 'engine', None), 'cur_lang', None) or None

    def _on_asr_lang_changed(self, *_a):
        """切换识别语种。

        语种是通过 prompt 后缀注入的（state.prompt_raw 建 state 时就固定了），
        所以必须重建 state。CUDA 后端的语种更是 audiocpp_cli 的启动参数，
        要重启会话进程。

        正在识别时切换会丢掉已积累的音频 —— 与「切换音频来源」一致，
        这里也先停掉当前会话，让用户重新点「开始」。
        """
        lang = self._cur_asr_lang()
        if self.session and self.session.running:
            self.stop()
            self.var_status.set('识别语种已切换，请重新点「开始」')
        if self.engine is not None:
            try:
                self.engine.set_force_language(lang)
            except Exception as e:
                self._ui_log(f'切换识别语种失败：{type(e).__name__}: {e}')
        self._ui_log(f'ASR 识别语种：{lang or "自动检测"}')

    def _on_source_changed(self, *_a):
        """切换音频来源：只显示与该来源相关的控件。

        正在识别时切换来源需要先停掉当前会话 —— 采集线程已经在跑了，
        换源必须重新起一个 Session。
        """
        if self.session and self.session.running:
            self.stop()
            self.var_status.set('音频来源已切换，请重新点「开始」')
        self._sync_source_widgets()

    def _sync_source_widgets(self):
        # 🔴🔴🔴 APP-065 A：设备控件**不再用** `before=self.lbl_source_note`
        #   ⇒ 说明文字已移到 ① 组的 column 3（`before=` 跨父容器 ⇒ TclError）
        #   ⇒ 现在靠 **pack 调用顺序**决定显示顺序（各控件互斥，无歧义）。
        kind = self._cur_source_key()
        # 只有对应来源的控件可用，其余隐藏 —— 避免用户选错（比如选了
        # 「系统声音」却还在改麦克风设备）。
        if kind == 'mic':
            self.cb_mic.configure(state='readonly')
            self.cb_mic.pack(side='left', padx=(4, 12))
            self._hide(self.cb_out, self.entry_file, self.btn_pick_file,
                       self.cb_speed, self.cb_loop)
            self.var_source_note.set('采集麦克风（16 kHz）')
        elif kind == 'system':
            self._hide(self.cb_mic, self.entry_file, self.btn_pick_file,
                       self.cb_speed, self.cb_loop)
            if self.outs:
                self.cb_out.configure(state='readonly')
                self.cb_out.pack(side='left', padx=(4, 12))
                self.var_source_note.set('采集系统声音（WASAPI 回环）')
            else:
                self.cb_out.configure(state='disabled')
                self._hide(self.cb_out)
                self.var_source_note.set('未找到可回环的输出设备')
        else:
            self._hide(self.cb_mic, self.cb_out)
            self.entry_file.configure(state='normal')
            self.entry_file.pack(side='left', padx=(4, 4))
            self.btn_pick_file.configure(state='normal')
            self.btn_pick_file.pack(side='left', padx=(0, 8))
            self.cb_speed.configure(state='readonly')
            self.cb_speed.pack(side='left', padx=(0, 8))
            self.cb_loop.configure(state='normal')
            self.cb_loop.pack(side='left', padx=(0, 8))
            self.var_source_note.set('回放本地音频文件（可调速）')

    @staticmethod
    def _hide(*widgets):
        for w in widgets:
            w.configure(state='disabled')
            w.pack_forget()

    def _pick_file(self):
        from tkinter import filedialog
        p = filedialog.askopenfilename(
            title='选择音频文件',
            filetypes=[('音频文件', '*.wav *.mp3 *.m4a *.mp4 *.flac *.ogg *.opus *.aac *.wma'),
                       ('所有文件', '*.*')])
        if p:
            self.var_file.set(p)
            self.var_source.set(self._src_label['file'])
            self._sync_source_widgets()
            self.var_status.set(f'已选择音频文件：{os.path.basename(p)}')

    def _build_source(self):
        """按当前 GUI 选择构造一个音源对象。"""
        kind = self._cur_source_key()
        q = queue.Queue()
        if kind == 'mic':
            return make_source('mic', q, device=self._mic_index())
        if kind == 'system':
            if not self.outs:
                raise RuntimeError('没有可用的系统输出设备（WASAPI 回环不可用）')
            return make_source('system', q, system_device=self._out_device_id())
        path = (self.var_file.get() or '').strip()
        if not path:
            raise RuntimeError('请先选择要播放的音频文件')
        speed = self._speed_back.get(self.var_speed.get(), 1.0)
        return make_source('file', q, file=path, speed=speed,
                           loop=bool(self.var_loop.get()))

    # -- 线程安全的日志投递 ----------------------------------------------
    def _ui_log(self, msg):
        r"""后台线程 -> 主线程。绝不能在这里碰 tk。

        🔴🔴 APP-021③：**同时把日志落盘**（会话日志文件）。
        起因（APP-021 证据 2）：用户那次「听不到声音」的会话**没留下任何证据**
        —— `_ui_log()` 只 `var_status.set`（后一条覆盖前一条），
        `live_caption.log` 最后 mtime 是 10-21，
        `tts_worker_error.log` 只在 worker 级 error 时写（目标机上没有）
        ⇒ **事后完全无法复盘**。
        ⇒ 现在：每条日志都**追加**写到
        `%LOCALAPPDATA%\Confucius4LiveCaption\session_YYYYMMDD_HHMMSS.log`
        ⇒ 用户报障时只要给这一个文件。
        """
        try:
            from tts_service import append_session_log
            append_session_log(str(msg))
        except Exception:
            pass
        self._ui_log_q.put(msg)

    def _drain_ui_log(self):
        """在主线程里把积压的日志刷到状态栏（由 _poll 调用）。"""
        got = False
        while True:
            try:
                msg = self._ui_log_q.get_nowait()
            except queue.Empty:
                break
            got = True
            self.var_status.set(str(msg))
        return got

    def load_engine(self):
        """按当前 ASR 组合选项（引擎 + 设备）加载/重载引擎。"""
        opt = self._cur_asr_opt()
        if opt is None:
            return
        key, dev = opt['engine'], opt['device']
        if self._loading:
            return
        if (key == self.engine_key
                and dev == getattr(self, '_asr_effective_device', None)):
            return
        self.stop()
        self._loading = True
        self.btn.configure(state='disabled')
        self.cb_asr_combo.configure(state='disabled')
        self.var_note.set(opt.get('note', ''))
        old = [self.engine]
        self.engine, self.engine_key = None, None
        self._asr_effective_device = None

        def work():
            try:
                if old[0]:
                    old[0].close()            # 先释放旧引擎的显存/内存，再加载新的
                    old[0] = None
                    gc.collect()
                # 语种在引擎创建时就定下来（要进 prompt / 进程启动参数），
                # 所以这里传 GUI 上的实时选择，不是 args 的启动快照。
                # ⚠️ device 来自组合下拉（用户显式选的），make_engine 内部
                #    按 kind 决定是否采纳（npu/cuda 档写死）。
                eng = make_engine(key, on_log=self._ui_log,
                                  force_language=self._cur_asr_lang(),
                                  device=dev)
                self.root.after(0, self._engine_ready, key, eng, dev)
            except Exception as e:
                msg = f'{type(e).__name__}: {e}'
                self.root.after(0, self._engine_failed, msg)

        threading.Thread(target=work, daemon=True).start()

    def _engine_ready(self, key, eng, dev=None):
        self.engine, self.engine_key, self._loading = eng, key, False
        self._asr_ready = True
        self._asr_effective_device = dev
        self.cb_asr_combo.configure(state='readonly')
        self.btn.configure(state='normal')
        self.var_status.set(f'{active_asr_engines()[key]["label"]} 就绪（加载 {eng.load_s:.1f} s）')
        # 翻译模型要等 ASR 就绪后再加载（同一张卡上并行编译会把 GUI 卡死）。
        # 这里必须用 GUI 的实时状态，不能用 args.translate —— 那是启动时的快照：
        # 用户在下拉里改过翻译后，任何一次切换 ASR 后端都会把翻译重置回启动值，
        # 表现为「改设备之后翻译再也不跑了」。
        self.mt.set_target(self._cur_mt_target())
        # 🔴🔴🔴 APP-041①：ASR 就绪 ⇒ **登记**「启动时该起 TTS」，
        #   真正的初始化在 `_maybe_startup_tts()` 里等 MT 也就绪后再做
        #   （沿用「依次加载、auto=False 防 GPU 编译死锁」的既有顺序）。
        self._arm_startup_tts()
        if self.args.autostart:
            self.args.autostart = False
            self.start()

    def _engine_failed(self, msg):
        self._loading = False
        self._asr_failed = True
        # 🔴🔴 APP-041②：ASR 加载失败 ⇒ **不能**在它之后起 TTS
        #   （那会把「同一张卡上并行编译」的风险重新引入）。
        #   ⇒ 开关**自动回到「关闭」**，状态栏写明原因并指向日志
        #   ⇒ 绝不显示「开启」却不工作。
        if self.var_tts_on.get() and not self._tts_startup_done:
            self._tts_startup_pending = False
            self.var_tts_on.set(False)
            self.var_tts_note.set('🔴 语音输出已自动关闭：ASR 后端加载失败，'
                                  '为避免与 ASR 争用设备，未启动 TTS')
            self._ui_log('[tts] ASR 加载失败 ⇒ 启动流程不初始化 TTS（已自动关闭）')
        self.cb_asr_combo.configure(state='readonly')
        self.var_status.set('加载失败')
        from tkinter import messagebox
        messagebox.showerror('后端加载失败', msg)

    # ── 🔴🔴🔴 APP-041：启动时初始化 TTS ──────────────────────────────
    def _arm_startup_tts(self):
        """🔴🔴 APP-041①：**登记**「启动流程该起 TTS」。

        ⚠️ **为什么不在这里直接起**：
          APP-041 明文要求初始化放在「**ASR → MT 就绪之后**」
          ⇒ ASR 就绪只是**第一步**，MT 可能还在加载。
          ⇒ 这里只登记待办，由 `_maybe_startup_tts()` 在 MT 就绪后执行。

        ⚠️ **只在「用户没显式关掉」时登记**：
          命令行给了 `--tts off` ⇒ `var_tts_on` 初值就是 False ⇒ 不登记。
        """
        if self._tts_startup_done or self._tts_startup_pending:
            return
        if not self.var_tts_on.get():
            return
        self._tts_startup_pending = True
        # 🔴 APP-041：**如实显示**「在等什么」⇒ 绝不让界面显示「开启」
        #   却什么都不发生（这正是 APP-041 要消灭的现象）。
        self.var_tts_note.set('等待 ASR / 翻译就绪后自动初始化语音输出…')
        self._ui_log('[tts] 启动流程：检测到「语音输出」默认开启 ⇒ '
                     '将在 ASR/MT 就绪后初始化 TTS（APP-041）')

    def _maybe_startup_tts(self):
        """🔴🔴🔴 APP-041①：**启动流程真正初始化 TTS**（每个 `_poll` 调一次）。

        🔴 **调用的是同一个 `_on_tts_toggled()`**（APP-041 明文：
          「启动流程里显式调用和点击『开启』完全相同的那个初始化函数
          （同一入口，不要另写一套）」）⇒ 手动勾选与启动自动的**行为逐字一致**。

        🔴🔴 **顺序**：ASR 就绪 → MT 就绪（或 MT 关闭）→ 才起 TTS。
          ⇒ 沿用「依次加载、auto=False 防 GPU 编译死锁」的既有顺序。
          ⚠️ 若 MT 一直加载不出来 ⇒ TTS **永远不启动** ⇒ 用户界面显示
            「语音输出已开启」却没声音 ⇒ 这正是 APP-041 要消灭的现象。
          ⇒ **兜底**：MT 加载失败（state=='error'）⇒ 照样起 TTS
            （TTS 与 MT 用不同设备时互不影响），并写明原因。
        """
        if not self._tts_startup_pending or self._tts_startup_done:
            return
        if not self._asr_ready:
            return                      # ASR 还没就绪 ⇒ 等
        mt_state = getattr(self.mt, 'state', 'idle')
        if mt_state == 'loading':
            return                      # MT 还在加载 ⇒ 等（防并行编译）
        if mt_state == 'error':
            self._ui_log('[tts] 启动流程：MT 加载失败 ⇒ 仍启动 TTS'
                         '（语音输出与翻译相互独立）')
        # 🔴 **只初始化一次**（APP-041 验收：「只调用一次」）
        self._tts_startup_done = True
        self._tts_startup_pending = False
        self._ui_log('[tts] 启动流程：调用 _on_tts_toggled() 初始化语音输出'
                     '（与手动点击「开启」同一入口）')
        try:
            self._on_tts_toggled()
        except Exception as e:
            self._ui_log(f'[tts] 启动初始化异常：{type(e).__name__}: {e}')
            self._tts_startup_failed(e)

    def _tts_startup_failed(self, err):
        """🔴🔴 APP-041②：初始化失败 ⇒ **开关自动回到「关闭」**。

        ⇒ 绝不出现「界面显示『开启』但设备没初始化、一点声音都没有」，
          且状态栏**写明原因并指向日志**。
        """
        self.var_tts_on.set(False)
        self.var_tts_note.set(f'🔴 语音输出启动失败：{err}（已自动关闭，'
                              f'修复后可重新勾选；详见日志）')
        self.var_status.set('语音输出启动失败（已自动关闭）')
        self._ui_log(f'[tts] 启动初始化失败，已自动关闭开关：{err!r}')

    # -- 控制 -------------------------------------------------------------
    def toggle(self):
        self.stop() if self.session and self.session.running else self.start()

    def start(self):
        if not self.engine or (self.session and self.session.running):
            return
        try:
            src = self._build_source()
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror('音频源错误', f'{type(e).__name__}: {e}')
            self.var_status.set('音频源错误')
            return
        # 🔴🔴🔴 APP-054：**会话开始前读「说话人识别」勾选框**。
        #   ⇒ 旧实现只在 `__init__` 里建了 `var_speaker`，**从不被读**
        #     ⇒ 用户勾了/取消勾选**完全没有效果**（APP-041 同类缺陷：
        #     「默认勾选」≠「初始化过」）。
        #   ⇒ 勾选框**只影响本会话**（旁路线程在会话开始时建立）。
        try:
            _want_spk = bool(self.var_speaker.get())
        except Exception:
            _want_spk = bool(self._speaker_enabled)
        if _want_spk != bool(self._speaker_enabled):
            self._speaker_enabled = _want_spk
            try:
                self._spk_bridge.enabled = bool(_want_spk)
            except Exception:
                pass
        self.session = Session(self.engine, src, on_final=self._on_final,
                               on_audio=self._collect_clone_pcm,
                               # 🔴🔴🔴 APP-039/040：**喂说话人旁路**
                               #   ⇒ ASR 侧判断「这句是谁说的」
                               #   ⚠️ **降级友好**：旁路不可用 ⇒ 内部安静降级。
                               on_audio_span=self._on_audio_span)
        # 🔴🔴🔴 APP-042：**会话起点墙钟**（目标开播时刻的基准）
        #   ⚠️ 用 `time.time()`（墙钟）⇒ 与 worker 进程**跨进程可比**。
        self._session_wall0 = time.time()
        self._seg_target_wall.clear()
        # 🔴🔴🔳 APP-092②：**目标墙钟的基准**（会话起点）已在上面设置
        #   ⇒ 无需滑窗采样点（确定性换算）。
        # 🔴🔴🔳 APP-089 §2b：**会话开始清空**（克隆目录 + 跨会话残留）
        #   ⇒ 「每个会话用自己的克隆参考」
        #   ⇒ ① 克隆目录清空（不再残留上一次的 `<spk>_<n>.wav` / `.txt`）
        #   ⇒ ② worker 侧 `_spk_voices` + **`_spk_bind`**（晚到标签绑定表）清空
        #      （不清 ⇒ 新会话的同号 seg 会命中旧绑定 ⇒ 用错音色）
        self._reset_clone_session()
        self.session.start()
        self.btn.configure(text='■ 停止')
        kind = self._cur_source_key()
        self.var_status.set(f'识别中 · {active_asr_engines()[self.engine_key]["label"]} · '
                            f'{audio_source.SOURCES[kind]}')

    def stop(self):
        if self.session and self.session.running:
            self.session.stop()
            self.session.ended.wait(30)
        # C-099①：停的时候把挂起的半句补翻，否则最后半句的译文（含 TTS）会丢。
        # （`Translator.flush` 内部按 seg_keys 去重，重复调用是安全的。）
        try:
            if self.mt.active:
                self.mt.flush(seg=len(self.blocks) - 1 if self.blocks else None)
        except Exception:
            pass
        # 🔴🔴🔴 APP-028②：**用户手动停止 ⇒ 清空音频队列**。
        #   APP-028 明文：「用户手动停止或切换会话时才清空队列」
        #   ⇒ 取消丢句后队列会保留所有已合成但还没播的音频
        #   ⇒ 不清空的话，用户点了「停止」**耳机里还在继续说话**。
        self._clear_tts_queue()
        self.btn.configure(text='▶ 开始')

    def _clear_tts_queue(self):
        """🔴🔴 APP-028②：清空 TTS 音频队列（**失败绝不打断停止流程**）。"""
        svc = self.tts
        if svc is None:
            return
        try:
            svc.clear_audio_queue()
        except Exception as e:
            self._ui_log(f'[tts] 清空音频队列失败（已忽略）：{e!r}')

    # -- 🔴🔴🔴 APP-027⑤：**克隆当前说话人**（主进程侧采集器）---------
    def _collect_clone_pcm(self, pcm):
        """🔴🔴🔴 APP-027⑤：收集**克隆源语音**（16 kHz PCM）。

        🔴 **APP-027 明文要求**：
          「主进程从 ASR 输入的 16 kHz PCM 取最近 3–10 s 语音（**去静音**），
            定期（**每 30 s**，或累计 **≥ 6 s** 新语音时）发给 worker」

        🔴 **去静音怎么做**：
          按 20 ms 一帧算 RMS ⇒ 低于**自适应噪声门限**的帧丢掉。
          ⚠️ 噪声门限**自适应**：初始 0.004（≈ -48 dBFS），
             随观测到的最小 RMS 缓慢下调（避免在噪声大的环境里一句都收不到）。
        🔴 **为什么在 `Session._loop` 里调**：
          那里拿到的是**引擎真正吃进去的 PCM**（已重采样到 16 kHz）⇒
          与 ASR 看到的完全一致 ⇒ 克隆音色最准。

        ⚠️ **线程**：本方法由**会话线程**调用 ⇒
          - 只碰 `self._clone_*`（有锁保护）
          - **不碰 Tk 变量**（Tk 不是线程安全的）⇒ GUI 显示走 `_poll` 拉取
          - 调用 `self.tts.set_clone_pcm()` ⇒ 它会写 worker 的 stdin
            ⇒ `tts_service` 侧已加**写锁**（APP-027⑤）⇒ 不会与
            `submit()`/`cancel()` 的命令交错。

        🔴🔴🔴 **2026-10-28 §84：实现已搬到 `clone_collector.CloneCollector`**
          ⇒ 原因：CLI 路径原先**没有**采集器 ⇒ **APP-027 V3（克隆实测）
          在 CLI 下客观做不了** ⇒ 抽成独立类后 **GUI 与 CLI 共用一份实现**
          ⇒ 避免逻辑漂移 ⇒ 假证据。
          ⚠️ **本方法现在是薄封装**（行为逐字不变）：
          - `self._clone_enabled` ⇒ 采集器的 `enabled`
          - `self._clone_status`  ⇒ 采集器的 `status`
          - `self._clone_frames` / `_clone_voiced_s` / `_clone_sent_voiced_s` /
            `_clone_last_update` / `_clone_noise_floor`
            ⇒ 仍由 GUI 保留（**别的代码可能读**）⇒ 采集器每次 feed 后同步回来。
        """
        col = self._clone_col
        if col is None:
            return
        # 🔴🔴🔴 APP-061④：**彻底停用定时采集器**。
        #   旧实现：`col.enabled = bool(self._clone_enabled)` ⇒ 选「跟随说话人（克隆）」
        #   就**一直**在采集 ⇒ 每 30 s 或累计 ≥6 s 就重算一次音色
        #   ⇒ 用户实测 `✅ 克隆音色已更新（BabelVox x-vector，10.0 s）`
        #     每 15–20 s 出现一次，**与说话人变化无关**（21:21–21:32 只有 4 次 new_spk）
        #   ⇒ 既**白算**（占 NPU，加重 ③ 的卡顿），又让用户以为「每 10 s 克隆一次」。
        #   ⇒ 现在：**采集器恒关**；克隆只走 `_pump_spk_voices()`
        #     （`is_new_spk` 时取样首段 ≥1.5 s，3 s 时 refine 一次后冻结）。
        #   ⚠️ **规则本身不改**（缩短 `_WIN_S` 见 D1，等用户决定）。
        col.enabled = False
        if not col.enabled:
            return
        col.feed(pcm)
        # 🔴 同步回 GUI 的旧字段（**向后兼容**：外部脚本可能读）
        with self._clone_lock:
            self._clone_frames = col._frames
            self._clone_voiced_s = col._voiced_s
            self._clone_sent_voiced_s = col._sent_voiced_s
            self._clone_last_update = col._last_update
            self._clone_noise_floor = col._noise_floor
        self._clone_status = col.status
        return

    def _collect_clone_pcm_legacy(self, pcm):
        """🔴🔴🔴 **旧实现（保留作对照，勿删）** —— §84 已搬到 `clone_collector`。

        ⚠️ **保留理由**：它是「修复前」的逐字基线 ⇒ §84 的验收脚本可拿它做
        **等价性反证**（新实现与旧实现对同一段 PCM 必须给出**同样的触发时机**）。
        """
        if not self._clone_enabled:
            return
        try:
            a = np.asarray(pcm, dtype=np.float32).reshape(-1)
        except Exception:
            return
        if a.size == 0:
            return
        frame = _CLONE_FRAME
        n = a.size // frame
        if n <= 0:
            return
        frames = a[:n * frame].reshape(n, frame)
        rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
        # 🔴 自适应噪声门限：取本批的最小 RMS 作参考（保守 floor）
        thr = max(self._clone_noise_floor, float(rms.min()) * 2.0, 0.0015)
        voiced = rms > thr
        # 🔴 门限缓慢跟随（升快降慢）⇒ 噪声环境里也能收够语音
        self._clone_noise_floor = min(0.02, max(0.0015,
                                                  self._clone_noise_floor * 0.995))
        voiced_frames = frames[voiced]
        if voiced_frames.size == 0:
            return
        need = False
        with self._clone_lock:
            self._clone_frames.append(voiced_frames)
            self._clone_voiced_s += voiced_frames.shape[0] * frame / 16000.0
            # 只保留最近 10 s 的语音
            max_frames = int(_CLONE_MAX_S * 16000 / frame)
            total = sum(f.shape[0] for f in self._clone_frames)
            while total > max_frames and len(self._clone_frames) > 1:
                total -= self._clone_frames.pop(0).shape[0]
            new_voiced = self._clone_voiced_s - self._clone_sent_voiced_s
            now = time.monotonic()
            last = self._clone_last_update
            if (new_voiced >= _CLONE_NEW_VOICED_S
                    or (now - last) >= _CLONE_UPDATE_INTERVAL_S):
                if self._clone_voiced_s >= _CLONE_MIN_S:
                    need = True
                    self._clone_last_update = now
                    self._clone_sent_voiced_s = self._clone_voiced_s
        if not need:
            return
        try:
            sel = np.concatenate(self._clone_frames, axis=0).reshape(-1)
        except Exception:
            return
        svc = getattr(self, 'tts', None)
        if svc is None:
            return
        try:
            ok = svc.set_clone_pcm(sel)
        except Exception as e:
            self._clone_status = f'克隆更新异常：{type(e).__name__}'
            return
        if ok:
            self._clone_status = '已发送'
        else:
            self._clone_status = '发送失败（已回落预设 A）'

    def _clone_voice_label(self) -> str:
        """🔴🔴 APP-027⑤：**当前实际使用的音色**（GUI 显示用）。

        🔴 **必须显示「实际使用的」而不是「用户选的」**——
          §42 的教训：静默回落会让用户以为在用克隆音色。
          ⇒ 这里读 worker 回报的 `clone_active`：
             - 生效 ⇒ 「克隆（更新于 hh:mm:ss，x s 语音）」
             - 未生效 ⇒ 「预设 A」
        """
        svc = getattr(self, 'tts', None)
        if svc is None:
            return '预设 A'
        try:
            st = svc.stats()
        except Exception:
            return '预设 A'
        if st.get('clone_active'):
            ts = st.get('clone_updated_at')
            dur = st.get('clone_dur_s')
            hh = '--:--:--'
            try:
                if ts:
                    hh = datetime.fromtimestamp(float(ts)).strftime('%H:%M:%S')
            except Exception:
                pass
            return f'克隆（更新于 {hh}，{float(dur or 0):.0f} s 语音）'
        return '预设 A'

    def _spk_now_label(self) -> str:
        """🔴🔴 APP-039：**本句实际用的说话人**（GUI 显示用）。

        APP-039 明文：「**GUI 上显示每句实际用的是哪个 spk 和哪个音色**」
        ⇒ 上半段音色已经有 `_clone_voice_label()`；**说话人这一半以前没有**
        ⇒ 这里补上（取最近一段登记的说话人）。

        ⚠️ **ASR 侧还没交付 spk** ⇒ `_spk_by_seg` 恒为空 ⇒ 显示
        「说话人：—（未标注）」⇒ **如实说没有**，不编一个假的。
        """
        # 🔴🔴🔳 APP-069⑤ 清理项 4：MiniMVP 不带说话人模块
        #   ⇒ 返回**空串** ⇒ 调用方**不拼**这一半（不显示「—（未标注）」）
        try:
            _bridge = getattr(self, '_spk_bridge', None)
            _clone = bool(getattr(self, '_clone_enabled', False))
            if _bridge is None and not _clone:
                return ''
        except Exception:
            pass
        try:
            segs = sorted(self._spk_by_seg)
        except Exception:
            return '说话人：—（未标注）'
        if not segs:
            return '说话人：—（未标注）'
        spk = _spk_id(self._spk_by_seg.get(segs[-1]))
        return '说话人：%s' % (spk if spk else '—（未标注）')

    def _spk_tag(self, spk):
        """🔴 APP-040④：**同一个人颜色固定**（Tk tag，按 id 确定性配色）。

        返回 tag 名；`spk` 为空或 Tk 不可用时返回 `None`（调用方按没有 tag 处理）
        ⇒ **绝不**因为显示层异常影响字幕本身。
        """
        import re as _re
        if not spk:
            return None
        key = _re.sub(r'[^0-9A-Za-z_]', '_', str(spk)) or 'unknown'
        name = 'spk_' + key
        try:
            names = self.txt.tag_names()
            if name not in names:
                self.txt.tag_configure(name, foreground=_spk_color(spk))
        except Exception:
            return None
        return name

    def _on_mt_changed(self, *_a):
        key = self.mt_keys[[TARGET_LABELS[k] for k in self.mt_keys].index(self.var_mt.get())]
        self.mt.set_target(key)
        self.var_status.set('翻译：' + TARGET_LABELS[key])
        # 🔴🔴🔴 APP-030⑤：**切换翻译目标时记一行**
        #   APP-030⑤ 明文：「切换翻译目标时记一行」
        #   ⇒ 否则事后无法区分「日文句子被当英文念」还是「本来就是英文」。
        #   ⚠️ 写**会话日志**（不是界面）⇒ reviewer 复盘时能对齐时间轴。
        try:
            from tts_service import append_session_log
            append_session_log('MT 目标语言切换 ⇒ %s（%s）'
                               % (key, TARGET_LABELS[key]))
        except Exception:
            pass

    def _cur_mt_target(self):
        """GUI 下拉当前选中的目标语言（而不是 args.translate 启动快照）。"""
        try:
            return self.mt_keys[[TARGET_LABELS[k] for k in self.mt_keys]
                                .index(self.var_mt.get())]
        except ValueError:
            return self.mt.target

    # -- 组合下拉事件（APP-007）-----------------------------------------
    def _on_asr_combo_changed(self, *_a):
        """ASR 分区的「设备+精度」组合变化 ⇒ 重载引擎。"""
        opt = self._cur_asr_opt()
        if not opt:
            return
        self._dev_choices['asr'] = opt['device']
        self.var_asr_note.set(opt.get('note', ''))
        # 🔴🔴🔳 **APP-098 二.4**：ASR 与 MT 同在 GPU ⇒ **提示**（不改设备）。
        try:
            self._warn_asr_mt_same_gpu('GUI 选择 ASR=%s' % opt['device'])
        except Exception:
            pass
        device_config.save_config(dict(self._dev_choices))
        if (opt['engine'] == self.engine_key
                and opt['device'] == getattr(self, '_asr_effective_device', None)):
            return
        self.var_status.set(f'ASR 切换中：{opt["label"]}')
        self.load_engine()

    def _on_mt_combo_changed(self, *_a):
        """翻译分区的「设备+量化」组合变化。

        🔴 **顺序铁律**：先 ``set_engine(key)``，后 ``set_device(dev)``。
        ``TranslationService.set_engine`` 内部会把 ``self.device`` 重置成
        该 engine 的默认值（translator.py:set_engine），只调 set_device 会被
        覆盖；反过来只调 set_engine 则设备回不到用户选的值。
        两次调用只触发**一次**模型重建（重建在工作线程，读取的是最终 device）。
        """
        opt = self._cur_mt_opt()
        if not opt:
            return
        self._dev_choices['mt'] = opt['device']
        self.var_mt_note.set(opt.get('note', ''))
        # 🔴🔴🔳 **APP-119 §2：不再做 NPU 互斥处理** ——
        #   旧的 D4 规则（MT 与 TTS 同在 NPU ⇒ 禁止 + 自动把 MT 挪到 GPU.0）
        #   **已删除** ⇒ 用户把 MT 选到 NPU 就**真的跑在 NPU**
        #   （**不再被偷偷改掉**，也不再弹模态框）。
        #   ⚠️ 若该组合真失败（编译失败 / NPU OOM）⇒ 由 **MT 状态条**
        #     显式报错（`mt.err`）＋ 写日志，**绝不静默换设备**。
        # 🔴🔴🔳 **APP-098 二.4**：ASR 与 MT 同在 GPU ⇒ **提示**（不改设备）。
        try:
            self._warn_asr_mt_same_gpu('GUI 选择 MT=%s' % opt['device'])
        except Exception:
            pass
        device_config.save_config(dict(self._dev_choices))
        if not self.mt.set_engine(opt['engine']):
            self.var_status.set('翻译后端切换失败（保持原后端）')
            return
        self.mt.set_device(opt['device'])
        if not self.mt.active:
            self.var_status.set(
                f'翻译后端：{opt["label"]}（翻译关闭中，切换将在开启翻译时生效）')
            return
        self.cb_mt_combo.configure(state='disabled')
        self.var_status.set(f'翻译后端切换中：{opt["label"]} · {self.mt.device}')
        self.root.after(300, lambda: self.cb_mt_combo.configure(state='readonly'))

    def _tts_note_text(self, opt):
        """语音分区的说明文字（设备 + 精度 + 必要的警示）。

        🔴 CUDA 选项必须**带上实测结论**（用户能在选之前就知道它跑不通），
           不能只显示「设备 GPU.1」让人以为能用。
        """
        base = f'设备 {opt["device"]} · 精度 {opt["precision"]}'
        note = opt.get('note') or ''
        if note:
            return f'{base}　⚠️ {note}'
        return base

    def _on_tts_combo_changed(self, *_a):
        """语音分区的「设备+精度」组合变化 ⇒ 重起 TTS worker。

        ⚠️ TTS 的 precision 是 **OV 推理精度 f32/f16**，不是量化位宽；
        worker 进程启动时就绑定了设备与精度 ⇒ 换组合必须重启。
        """
        opt = self._cur_tts_opt()
        if not opt:
            return
        # 🔴🔴🔴 APP-061②：选到**不可用**的项（当前只有 CUDA 边车环境缺失）
        #   ⇒ **拒绝启动**并把**原因**显示出来 ⇒ 不让用户「选了以后才发现没声音」。
        if opt.get('disabled'):
            why = opt.get('why') or '该选项在本机不可用'
            self.var_tts_note.set('🔴 无法使用「%s」：%s' % (opt['label'], why))
            self.var_status.set('语音输出选项不可用：%s' % why)
            self._ui_log('[tts] 🔴 选项不可用（未启动）：%s —— %s'
                         % (opt['label'], why))
            # 回退到上一个**可用**项
            fallback = next((o for o in self._tts_opts
                             if not o.get('disabled')), None)
            if fallback is not None:
                self.var_tts_combo.set(fallback['label'])
            return
        self._dev_choices['tts'] = opt['device']
        self._tts_precision = opt['precision']
        self.var_tts_note.set(self._tts_note_text(opt))
        # 🔴🔴🔳 **APP-119 §2：不再做 NPU 互斥处理** ——
        #   旧的 D4 规则（TTS 选 NPU 且 MT 也在 NPU ⇒ 禁止 + 把 MT 挪回
        #   GPU.0）**已删除** ⇒ 用户选的组合**原样生效**。
        #   ⚠️ 若该组合真失败（编译失败 / NPU OOM）⇒ 由 **TTS / MT 各自的
        #     状态条**显式报错（`last_error` / `mt.err`）＋ 写日志，
        #     **绝不静默换设备**（APP-119 §2）。
        device_config.save_config(dict(self._dev_choices))
        if getattr(self, 'tts', None) is not None:
            self._restart_tts_on_device(opt['device'], opt['precision'])

    def _on_mt_draft_toggled(self, *_a):
        """开关草稿译文（还没定稿那句的实时预览）。

        默认关闭 —— 只翻译已定稿的文本。打开后每 1.5s 会额外翻一次 partial，
        是 ASR 积压的主要来源，所以关闭时也把残留的草稿译文清掉。
        """
        on = self.mt.set_draft(self.var_mt_draft.get())
        self._ui_log(f'草稿译文：{"开启（实时预览）" if on else "关闭（只翻定稿文本）"}')
        if on:
            self.var_status.set('草稿译文已开启（会额外占用翻译算力，ASR 积压可能上升）')
        else:
            self.var_status.set('草稿译文已关闭（只翻译已定稿的文本）')

    # -- 推理设备（APP-004 第 3 条 / APP-007 组合下拉）------------------
    def _reload_engine_on_device(self, key, dev):
        """ASR 换设备 ⇒ 重载引擎。

        🔴 **不再改写全局 ``ENGINES``**：``OVEngine.__init__`` 已经支持
        ``device=`` 覆盖（kind=='ov' 时），把全局表改了会让**别的会话**
        （CLI / 后台回放）跟着变，属于隐藏的全局副作用。
        """
        self.var_status.set(f'ASR 设备切换中：{dev}（正在重载引擎）')
        self.load_engine()

    def _restart_tts_on_device(self, dev, precision=None):
        """TTS 换设备/精度 ⇒ 重起 worker（worker 进程启动时就绑定了这两项）。"""
        try:
            self.tts.close()
        except Exception:
            pass
        self.tts = None
        if precision:
            self._tts_precision = precision
        self.var_status.set(
            f'语音输出切换中：{dev} · {self._tts_precision}（正在重启 TTS）')
        self._on_tts_toggled()

    # -- TTS（C-101 P4）--------------------------------------------------
    def _on_tts_toggled(self, *_a):
        """语音输出勾选：起/停 TTS worker。

        ⚠️ **TTS 加载失败不能影响字幕和翻译**（C-101 P4 第 5 条）⇒
        整段 try/except，失败只提示、不抛。
        """
        on = self.var_tts_on.get()
        if not on:
            # 🔴 APP-041：用户主动关掉 ⇒ 撤掉「启动待办」，
            #   否则启动流程会在稍后把它又打开（违反用户意图）。
            self._tts_startup_pending = False
            if self.tts is not None:
                try:
                    self.tts.close()
                except Exception:
                    pass
                self.tts = None
            self.var_tts_note.set('已关闭（译文朗读不输出）')
            self.var_status.set('语音输出已关闭')
            return
        try:
            from tts_service import TTSService
            voice = self._tts_voice_back.get(self.var_tts_voice.get(), 'A')
            # 🔴🔴🔴 APP-027⑤：「跟随说话人（克隆）」**本轮真正启用**。
            #   旧逻辑（等 ASR-013 / TTS-019）已**删除** ⇒ 本轮就是那轮。
            #   ⇒ 主进程采集器（`_collect_clone_pcm`）开始工作：
            #     每 30 s 或累计 ≥6 s 新语音 ⇒ 把最近 3–10 s 语音发给 worker
            #     ⇒ worker 换 x-vector（BabelVox）或换边车参考音频（CUDA）
            #     ⇒ **下一句起生效**。
            #   ⚠️ **失败仍显式回落预设 A**（worker 侧 `_fallback_to_preset`）
            #      ⇒ 绝不静默（§42 的教训）。
            self._clone_enabled = (voice == 'follow_speaker')
            if self._clone_enabled:
                # 🔴🔴🔴 APP-061④：日志文案同步改成「换人时取样」。
                self._ui_log('[tts] 「跟随说话人（克隆）」已启用：'
                             '换人时取样（首段 ≥1.5 s，3 s 定稿），老说话人复用'
                             '（定时重采集已停用，APP-061④）')
                # 🔴🔴🔴 APP-063 ②（D2 补齐 (a)，2026-11-02）：
                #   **「开启配音」这个入口也必须自动开旁路**。
                #   reviewer 原文：「(a) GUI 用 `--tts-voice follow_speaker` 启动，
                #     或者不改下拉直接开启 TTS（`_on_tts_toggled` L3697–3700），
                #     都只打日志"将使用预设 A"，**不会自动开旁路**。」
                #   ⇒ 现在：**这里也调 `_enable_speaker_for_clone`**（幂等）
                #     ⇒ 用户只点「开启」也能拿到克隆能力。
                #   ⚠️ 幂等：已开着 ⇒ `_enable_speaker_for_clone` 直接返回 True。
                if not self._speaker_enabled:
                    self._enable_speaker_for_clone('GUI 开启配音（音色=跟随说话人）')
                else:
                    # 🔴🔴🔴 APP-065 B：状态栏要如实反映「说话人分离已开」
                    try:
                        self.var_status.set('说话人分离：开（克隆需要）')
                    except Exception:
                        pass
                # 🔴🔴🔴 APP-061⑤d：旁路关闭 ⇒ 明确提示用预设 A。
                if not self._speaker_enabled:
                    self._ui_log('[tts] 🔴 克隆需要说话人分离，当前已关闭'
                                 '⇒ 将使用预设 A（APP-061⑤d）')
                # 清掉上一轮的采集状态 ⇒ 避免用旧语音
                with self._clone_lock:
                    self._clone_frames = []
                    self._clone_voiced_s = 0.0
                    self._clone_sent_voiced_s = 0.0
                    self._clone_last_update = 0.0
                self._clone_status = '采集中…'
            else:
                self._clone_status = ''
            out_name = self.var_tts_out.get()
            out_id = self._out_label_back.get(out_name)
            # 🔴🔴🔴 APP-116 §1：**逐跳打日志** hop1/GUI（启动路径）。
            #   ⇒ 「选了哪个显示名 ⇒ 解析成哪个 id」写清楚
            #     ⇒ 后面 service/worker 两跳都能对上。
            self._ui_log('[tts] 输出设备：%s（hop1/GUI ⇒ id=%s）'
                         % (out_name,
                            out_id if out_id else '🔴 反查失败（None）⇒ 系统默认'))
            # ⚠️ 用 **GUI 的实时选择**，不是 args 的启动快照：
            #    用户在组合下拉里改过设备/精度后，args 里的值是旧的。
            dev = self._dev_choices.get('tts') or getattr(self.args, 'tts_device', 'NPU')
            prec = self._tts_precision or getattr(self.args, 'tts_precision', 'f32')

            # 🔴🔴 **启动前预检**（2026-10-25 修，用户反馈「语音输出无法工作」）：
            #   配置文件里残留的设备（本机实测 `tts = GPU.1` = NVIDIA）**不在
            #   新的 TTS 下拉里**（因为 NVIDIA 上引擎必然加载失败）
            #   ⇒ 旧实现会**直接用这个残留值起 worker** ⇒ 编译失败 ⇒
            #   语音输出**一点声音都没有**，而界面只有一句静态提示。
            # ⇒ 这里**先拦一道**：不可用 ⇒ 换到**可用**设备 + 明确告知，
            #   **不要**让用户对着一个必然失败的配置干等编译。
            bad = _tts_device_problem(dev, prec)
            # 🔴🔴🔴 APP-061②：**CUDA 边车环境缺失 ⇒ 启动前拦住**。
            #   用户实测「TTS 选 CUDA 时语音输出不工作」⇒ 客户机上 CUDA 依赖
            #   **包外**的独立 venv（**不随包分发**）⇒ 根本不存在。
            #   ⇒ 这里在**起 worker 之前**就拦住 + 明确告知原因。
            if str(dev).upper().startswith('CUDA'):
                # 🔴🔴🔳 **Special MVP 例外**（用户 2026-11-13 决定）：
                #   本包**自带** NV5050 的 PyTorch+CUDA 环境 ⇒ 'CUDA' **可用**
                #   ⇒ **直接用它**（不回落、不改设备）⇒ TTS 走 NV5050。
                if 'CUDA' in device_config.tts_extra_devices():
                    self._ui_log('[tts] ✅ 使用包内 CUDA 环境（Special MVP）'
                                 '⇒ 语音输出走 NV5050')
                    bad = ''
                else:
                    # 🔴🔴🔳 **APP-098 一.1**：CUDA 设备**不再可选**
                    #   （TTS 下拉里已没有 CUDA 档 ⇒ 只可能是配置文件里的**残留值**）
                    #   ⇒ 明确告知 + 自动改用可用设备（**不静默**）。
                    why = '本版本已移除 NVIDIA/CUDA 语音后端（APP-098）'
                    self._ui_log(f'[tts] 🔴 {why} ⇒ 自动改用可用设备')
                    alt = _first_usable_tts_device(self._dev_avail, skip=dev,
                                                   prec=prec)
                    if alt is None:
                        self.var_tts_on.set(False)
                        self.var_tts_note.set('🔴 语音输出不可用：%s'
                                              '；且本机没有其它可用设备'
                                              '（已自动关闭，详见日志）' % why)
                        self.var_status.set('语音输出不可用（不影响字幕与翻译）')
                        self._ui_log('[tts] 无可用设备 ⇒ 启动失败，开关已自动关闭')
                        return
                    dev = alt
                    prec = 'f32'
                    self._dev_choices['tts'] = dev
                    self._tts_precision = prec
                    self.var_status.set(f'🔴 CUDA 语音后端不可用（{why}）⇒ 已自动改用 {dev}')
                    self.var_tts_note.set(f'🔴 CUDA 语音后端不可用：{why}；已自动改用 {dev}')
                    bad = ''
            if bad:
                self._ui_log(f'[tts] 设备 {dev}（{prec}）不可用：{bad} ⇒ 自动改用可用设备')
                alt = _first_usable_tts_device(self._dev_avail, skip=dev,
                                               prec=prec)
                if alt is None:
                    # 🔴🔴 APP-041②：**没有任何可用设备** ⇒ 初始化失败
                    #   ⇒ 开关**自动回到「关闭」**（绝不显示「开启」却不工作）
                    self.var_tts_on.set(False)
                    self.var_tts_note.set(f'🔴 语音输出不可用：{bad}；'
                                          f'且本机没有其它可用设备'
                                          f'（已自动关闭，详见日志）')
                    self.var_status.set('语音输出不可用（不影响字幕与翻译）')
                    self._ui_log('[tts] 无可用设备 ⇒ 启动失败，开关已自动关闭')
                    return
                self.var_status.set(
                    f'语音输出设备 {dev} 不可用（{bad}）⇒ 已自动改用 {alt}')
                dev = alt
                self._dev_choices['tts'] = dev

            self.tts = TTSService(
                device=dev, voice=voice,
                out_device=out_id,
                precision=prec,
                # 🔴🔴🔴 APP-061⑤a：**GUI 路径必须把「克隆」告诉 worker**。
                #   旧实现**漏传** `clone=` ⇒ worker 的 `clone_mode=False`
                #   ⇒ `tts_worker.py` 每句 `spk=None` 都走「回落预设 A」
                #   ⇒ 用户听到的**全是预设 A（女声）**（用户实测 21:21–21:32：
                #   `已回落到预设 A（不静默）（原因：no_spk_label）` 出现 **83 次**，
                #   而 `spk_voice` 登记/回执 **0 条**）。
                #   ⚠️ CLI 路径（`main()` 里 5325 行附近）**一直传了** ⇒
                #   现在 GUI 与 CLI 口径一致。
                clone=self._clone_enabled,
                # 🔴🔴 APP-051②：GUI 路径的 APP-042 自适应加速播放**验收**
                #   需要逐句遥测（`speed` / `play_lag_s` / `target_wall`）。
                #   ⚠️ 旧行为：GUI **不传** `jsonl_path` ⇒ worker 不落盘遥测
                #   ⇒ **GUI 路径的加速行为无法被离线复核**（只有 CLI 能）。
                #   ⇒ 这里**只在显式给了路径时**才传 ⇒ 默认行为逐字不变。
                jsonl_path=getattr(self.args, 'tts_jsonl', None),
                # 🔴🔴🔳 APP-191 §2：编译缓存目录（GUI 路径同样要透传）
                cache_dir=getattr(self.args, 'tts_cache_dir', None),
                on_log=lambda m: self._ui_log(f'tts: {m}'))
            self.var_tts_note.set(f'启动中… 设备 {dev} · 精度 {prec}')
            self.var_status.set('语音输出已开启（正在加载 TTS 模型）')
        except Exception as e:
            self.tts = None
            # 🔴🔴 APP-041②：初始化失败 ⇒ 开关**自动回到「关闭」**
            #   ⇒ 状态栏写明原因并指向日志，绝不显示「开启」却不工作。
            self.var_tts_on.set(False)
            self.var_tts_note.set(f'🔴 启动失败：{e}（已自动关闭，详见日志）')
            self.var_status.set('语音输出启动失败（不影响字幕与翻译）')
            self._ui_log(f'tts start failed: {type(e).__name__}: {e}')

    def _enable_speaker_for_clone(self, why: str = ''):
        """🔴🔴🔴 APP-062 ②（D2）：**为克隆自动打开说话人旁路**。

        🔴 **为什么必须有这个方法**（reviewer D2）：
          选了「跟随说话人（克隆）」⇒ **必须有 spk 才能按句绑定音色**
          ⇒ 旁路关闭 ⇒ 每句 `spk=None` ⇒ 回落预设 A（= 用户实测的
          「男声被女声播出」）。
          ⇒ 旧行为（APP-061⑤d）**只提示**「请勾选」⇒ 用户漏勾就永远错。

        🔴 **三处必须同步**（否则会出现「界面勾了但没生效」）：
          ① `var_speaker`（**勾选框**）
          ② `self._speaker_enabled`（**运行时真开关**）
          ③ `self._spk_bridge.enabled`（**旁路桥接器**）
          ⚠️ 旁路线程在**会话开始时**建立 ⇒ 已开的会话里打开旁路
            需要**重启会话**才生效 ⇒ 日志里明确写出来。

        ✅ **幂等**：已经开着 ⇒ 直接返回（不重复写日志、不重复勾选）。
        """
        if getattr(self, '_speaker_enabled', False):
            return True
        # ① 勾选框
        try:
            self.var_speaker.set(True)
        except Exception:
            pass
        # ② 运行时开关
        self._speaker_enabled = True
        # ③ 旁路桥接器
        try:
            self._spk_bridge.enabled = True
        except Exception:
            pass
        # 🔴🔴🔴 APP-063 ②（D2 补齐 (d)，2026-11-02）：
        #   **会话进行中 ⇒ 真正把旁路线程拉起来**（不等重启）。
        #   reviewer 原文：「§131⑧③"会话进行中自动打开旁路后要重启会话才生效"：
        #     这时状态栏已经显示"开（克隆需要）"，但实际上没有生效，
        #     这本身就是 D2 想消除的"界面勾了但没生效"。
        #     **请在会话进行中直接把旁路线程拉起来**。」
        #   ⇒ `SpeakerBridge.feed()` 是**惰性启动**线程的
        #     ⇒ 现在**主动**调 `ensure_started()` ⇒ 当场可观测。
        #   ⚠️ 若启动失败 ⇒ 状态栏**如实**写「需重启会话后生效」（不谎报）。
        _live = False
        try:
            _s = getattr(self, 'session', None)
            _live = bool(_s is not None and getattr(_s, 'running', False))
        except Exception:
            _live = False
        _started = False
        if _live:
            try:
                _started = bool(self._spk_bridge.ensure_started())
            except Exception:
                _started = False
        self._ui_log('[spk] 🔴 克隆需要说话人分离 ⇒ **已自动打开说话人旁路**'
                     '（APP-062 D2%s）'
                     % (('：' + why) if why else ''))
        if _live:
            if _started:
                self._ui_log('[spk] ✅ 会话进行中 ⇒ 旁路线程**已即时拉起**'
                             '（APP-063 ② (d)：无需重启会话）')
                try:
                    self.var_status.set('说话人分离：开（克隆需要）'
                                        '（已即时生效，无需重启会话）')
                except Exception:
                    pass
            else:
                self._ui_log('[spk] ⚠️ 旁路线程**未能即时启动**'
                             '⇒ 需重启会话后生效（APP-063 ② (d)）')
                try:
                    self.var_status.set('说话人分离：开（克隆需要）'
                                        '（需重启会话后生效）')
                except Exception:
                    pass
            return True
        try:
            self.var_status.set('说话人分离：开（克隆需要）'
                                '（已自动打开%s，'
                                '将在下次开始会话时生效）'
                                % (('，' + why) if why else ''))
        except Exception:
            pass
        return True

    def _on_speaker_toggled(self, *_a):
        """🔴🔴🔴 APP-063 ②（D2 补齐 (c)，2026-11-02）：**取消勾选 ⇒ 音色切回 A**。

        🔴 **reviewer 原文**：
          「(c) "旁路关闭时克隆选项不可选"没有实现：`cb_speaker`（L2653）
            没有绑定任何事件。用户在选了跟随说话人之后取消"说话人识别"勾选，
            会话开始时 L3259 会把旁路关掉，克隆又会静默退回预设 A。
            **应当改成：取消勾选时把音色切回 A 并提示，或者禁止取消勾选**。」

        🔴 **为什么必须处理**：勾选框与音色是**两个独立控件**
          ⇒ 用户可以在选了「跟随说话人」之后取消勾选
          ⇒ 下次会话 `App.start()` 读 `var_speaker` ⇒ 旁路关闭
          ⇒ 每句 `spk=None` ⇒ **静默回落预设 A**（用户以为在用克隆，其实没有）
          ⇒ 这正是 D2 要消除的「界面勾了但没生效」。

        ✅ **本实现取 reviewer 给的第一种做法**：**取消勾选 ⇒ 音色切回 A ＋ 提示**
          （而不是禁止取消 ⇒ 用户想关就关不了 ⇒ 更反直觉）。
        🔴 **反向也要对称**：**勾选**时若音色已经是「跟随说话人」
          ⇒ 不做任何事（旁路本来就该开）。
        """
        _on = bool(self.var_speaker.get())
        if _on:
            # 勾选 ⇒ 同步运行时开关与桥接器（与 `_enable_speaker_for_clone` 同口径）
            self._speaker_enabled = True
            try:
                self._spk_bridge.enabled = True
            except Exception:
                pass
            self._ui_log('[spk] 已开启说话人分离（区分说话人）')
            try:
                self.var_status.set('说话人分离：开（克隆需要）')
            except Exception:
                pass
            return True
        # ---- 取消勾选 ----
        self._speaker_enabled = False
        try:
            self._spk_bridge.enabled = False
        except Exception:
            pass
        # 🔴 音色若是「跟随说话人」⇒ **切回「预设 A」**（否则克隆静默失效）
        _voice = self._tts_voice_back.get(self.var_tts_voice.get(), 'A')
        if _voice == 'follow_speaker':
            try:
                self.var_tts_voice.set(self._tts_voice_label['A'])
            except Exception:
                pass
            self._clone_enabled = False
            self._clone_status = ''
            # 重启 worker（音色条件在加载时绑定 ⇒ 必须重启才真正生效）
            try:
                if self.tts is not None:
                    self.tts.close()
                self.tts = None
            except Exception:
                pass
            try:
                self.var_tts_note.set(
                    '已切回「预设 A」：关闭说话人分离后无法按句绑定音色'
                    '（检测谁在说话，换人时重新克隆音色）')
            except Exception:
                pass
            self._ui_log('[tts] 🔴 已关闭说话人分离 ⇒ 音色自动切回「预设 A」'
                         '（克隆需要说话人分离；APP-063 ②）')
            try:
                self.var_status.set('已关闭说话人分离 ⇒ 音色切回「预设 A」')
            except Exception:
                pass
            # TTS 若开着 ⇒ 用新音色重起
            try:
                if self.var_tts_on.get():
                    self._on_tts_toggled()
            except Exception:
                pass
        else:
            self._ui_log('[spk] 已关闭说话人分离')
            try:
                self.var_status.set('说话人分离：关')
            except Exception:
                pass
        return True

    def _on_tts_voice_changed(self, *_a):
        """切换音色：需要重启 worker（音色条件在加载时绑定）。"""
        voice = self._tts_voice_back.get(self.var_tts_voice.get(), 'A')
        # 🔴🔴🔳 **APP-098 一.3：选中「不可用的克隆音色」⇒ 拒绝 + 回落 A**。
        #   （Tk Combobox 不能逐项置灰 ⇒ 用「拦截」表达不可用）
        #   ⇒ **不静默**：给用户看原因 + 回落到预设 A。
        if (voice == 'follow_speaker'
                and not getattr(self, '_clone_voice_allowed', True)):
            why = getattr(self, '_clone_voice_why', '本包不提供音色克隆')
            self.var_tts_voice.set(self._tts_voice_label['A'])
            try:
                self._ui_log('[tts] 🔴 %s ⇒ 音色回落「预设 A」' % why)
            except Exception:
                pass
            try:
                self.var_tts_note.set('🔴 %s ⇒ 已回落「预设 A」' % why)
                self.var_status.set('音色克隆不可用，已回落预设 A')
            except Exception:
                pass
            return
        # 🔴🔴🔴 APP-061④：文案改成「**换人时取样**」，删掉「每 30 s」的字样。
        #   旧文案承诺的是**定时重采集**（APP-027⑤ 的老机制）⇒ 与 v2.2 实际行为不符
        #   ⇒ 用户实测反馈「为什么是 10 秒」正是这段文案造成的误解。
        # 🔴🔴🔴 APP-062 ②（D2）：选了「跟随说话人」⇒ **自动打开说话人旁路**。
        #   reviewer 原文：「在 GUI 或 CLI 里选了"跟随说话人"音色，
        #     **自动打开说话人旁路**；状态栏显示"说话人分离：开（克隆需要）"。
        #     旁路关闭时，克隆选项不可选。」
        #   ⚠️ **旧行为（APP-061⑤d）只提示「请勾选」** ⇒ 克隆永远拿不到 spk
        #     ⇒ 每句回落预设 A（用户实测「男声被女声播出」的根因之一）。
        #   ⇒ 现在：**自动打开**（勾选框 + `_speaker_enabled` + bridge 三处同步）
        #     ⇒ 用户不用再手动勾一次。
        if voice == 'follow_speaker':
            self._enable_speaker_for_clone('GUI 选择「跟随说话人」')
            self.var_tts_note.set(
                '「跟随说话人（克隆）」已启用：'
                '换人时取样（首段 ≥1.5 s，3 s 定稿），老说话人复用。')
        else:
            self.var_tts_note.set('已切换到「预设 A」')
        if self.tts is not None:
            try:
                self.tts.close()
            except Exception:
                pass
            self.tts = None
        if self.var_tts_on.get():
            self._on_tts_toggled()

    # 🔴🔴 APP-021⑤：**输出设备热切换**（改下拉 ⇒ 重启 worker）。
    #   旧行为：`cb_tts_out` 没绑事件 ⇒ 改了完全没用（见建控件处的注释）。
    #   ⇒ 现在：worker 在跑时改下拉 ⇒ 关掉旧 worker + 用新设备重起，
    #     并在日志里写明**新设备**。
    def _on_tts_out_changed(self, *_a):
        out_name = self.var_tts_out.get()
        out_id = self._out_label_back.get(out_name)
        old = getattr(self, '_tts_out_id', None)
        self._tts_out_id = out_id
        # 🔴🔴🔴 APP-116 §1：**逐跳打日志** hop1/GUI。
        #   ⇒ 把「下拉显示名 ⇒ 反查到的设备 id」写清楚
        #     ⇒ 反查失败（None）时**明说**，不再静默走默认设备。
        self._ui_log('[tts] 输出设备改为：%s（hop1/GUI ⇒ id=%s）'
                     % (out_name, out_id if out_id else '🔴 反查失败（None）'))
        if out_id is None:
            self._ui_log('🔴 [tts] 下拉里的名称在设备列表中反查不到 id ⇒ '
                         '无法定位该设备（请重新打开下拉或换一台设备）')
        if out_id == old:
            return
        if self.tts is None:
            # worker 没在跑 ⇒ 下次起 worker 自然会用新设备 ⇒ 不用重启
            return
        self.var_tts_note.set(f'输出设备已改为 {out_name}（正在切换）')
        self.var_status.set(f'语音输出设备切换中：{out_name}')
        # 🔴🔴🔴 APP-116 §1：**先试「重开播放流」**（立即生效、不重启 worker）。
        #   ⇒ worker 侧只换 `_stream`，音频队列不动 ⇒ 不丢在途句子。
        try:
            if self.tts.set_out_device(out_id, out_name):
                self._ui_log(f'[tts] ✅ 已下发「重开播放流」指令：{out_name}')
                return
        except Exception as e:
            self._ui_log('[tts] 🔴 运行中切换失败（%r）⇒ 退回「重启 TTS」' % (e,))
        # 兜底：重启 worker（旧路径）
        self.var_tts_note.set(f'输出设备已改为 {out_name}（正在重启 TTS）')
        try:
            self.tts.close()
        except Exception:
            pass
        self.tts = None
        if self.var_tts_on.get():
            self._on_tts_toggled()

    # 🔴 APP-021④：「测试声音」—— 播 1 s 440 Hz 正弦波。
    #   ⇒ 用户点一下就知道**声卡链路**通不通：
    #     听到 ⇒ 播放链路 OK，若 TTS 还是听不到 ⇒ 合成侧问题；
    #     听不到 ⇒ 设备/音量/系统问题（与 TTS 无关）。
    #
    # 🔴🔴🔴 APP-023④ / APP-025：**测试声音必须不依赖 TTS worker**。
    #   旧实现是「发 `test_tone` 指令给 worker」⇒ worker 没起 / 起不来 / 崩了
    #   ⇒ 直接报「语音输出还没启动」⇒ **用户没法先单独验证播放链路**
    #   （而排查顺序恰恰是：先确认声卡通，再怀疑合成）。
    #   ⇒ 现在：**优先在本进程直接播**（与 worker、与模型完全解耦）；
    #     只有本地播放失败时才回落到 worker 路径（并如实说明）。
    def _on_tts_test_sound(self, *_a):
        out_id = self._out_label_back.get(self.var_tts_out.get())
        ok, diag, tel = self._play_test_tone_local(out_id)
        if ok:
            self.var_tts_note.set(
                '🔊 已播放 1 秒测试音（440 Hz）到所选输出设备 —— '
                '请确认是否听到（听到=播放链路正常）。'
                '此测试不依赖 TTS worker。')
            self.var_status.set('测试音已播放（不依赖 TTS worker）')
            self._ui_log('[tts] 测试声音：本进程直接播放成功（%s）；'
                         '已读 +%s / 目标 %s / 回调 +%s'
                         % (diag, tel.get('read_delta', '-'),
                            tel.get('n_samples', '-'),
                            tel.get('cb_delta', '-')))
            return
        self._ui_log('[tts] 测试声音：本进程直接播放失败（%s）' % diag)
        # ── 回落：worker 路径（worker 起不来时也会给明确原因）──
        svc = self.tts
        if svc is None:
            self.var_tts_note.set(
                '🔴 测试声音失败：%s。'
                '（这不依赖语音输出是否开启 —— 请先检查输出设备与音量）' % diag)
            self.var_status.set('测试声音失败（与 TTS worker 无关）')
            return
        try:
            if not svc.test_tone():
                self.var_tts_note.set(
                    '🔴 测试声音：本进程播放失败（%s），'
                    '且指令没能下发给 worker（worker 可能已退出）' % diag)
                self._ui_log('[tts] 测试声音：指令下发失败')
                return
        except Exception as e:
            self.var_tts_note.set(f'🔴 测试声音失败：{e}')
            self._ui_log(f'[tts] 测试声音异常：{type(e).__name__}: {e}')
            return
        self.var_tts_note.set('🔊 正在播放 1 秒测试音（440 Hz）…'
                              '请确认是否听到（听到=播放链路正常）')
        self.var_status.set('正在播放测试音…')

    @staticmethod
    def _play_test_tone_local(out_id):
        """在本进程直接播 440 Hz（不依赖 worker）。返回 `(ok, diag, tel)`。"""
        try:
            from tts_worker import play_test_tone_direct
        except Exception as e:
            return False, '无法加载播放模块（%s: %s）' % (type(e).__name__, e), {}
        try:
            return play_test_tone_direct(out_id)
        except Exception as e:
            return False, '%s: %s' % (type(e).__name__, e), {}

    def _pump_tts(self):
        """把**定稿译文**提交给 TTS（C-101 P4 第 1 条：只念定稿译文）。

        ⚠️ GUI 侧原先**只加了控件和统计，没接提交链路**
        ⇒ 译文从来没送到 TTS。CLI 侧（`run_cli`）是在 `mt.pop_outbox()`
        的循环里提交的，GUI 侧要在这里补上（定时轮询里做，不能阻塞 UI）。

        - 只提交 `kind == 'final'` 的译文（草稿译文会反复改，不能念）；
        - **outbox 一定要 pop**（哪怕 TTS 没开）——
          否则 GUI 模式下 `mt.outbox` 会**无限增长**（之前没人消费它，
          界面显示译文走的是 `mt_of_seg` 读 `done` 字典，不依赖 outbox）；
        - 翻译没开 / TTS 没开 ⇒ 只丢不提交。

        ⚠️ C-111 已撤回（2026-10-23）：段尾半句不再单独翻译，
        恢复 C-099① 的挂起机制 ⇒ outbox 只有 'final'/'draft'/'switch'。

        🔴 **APP-015（方案 C）**：这里**顺带**把 `kind == 'draft'` 的译文
        按 key 记进 `self._draft_mt`（渲染层要用它给草稿行上色/替换）。
        🔴 **TTS 提交条件不变**：`kind == 'final'` ⇒ **草稿永远不被朗读**
        （这正是 MT 通知 9 §9.1.1 要求的「TTS 只订阅 final」）。

        🔴🔴 **事件格式已变（方案 C 合入，MT H-019 移交说明）**：
        outbox 事件从 `(kind, key, text)` **3 元组**变成
        `(kind, id, src, txt, seg)` **5 元组**
        ⇒ 这里**必须**用 `caption_render.unpack_event()` 解包
        （**不能**直接 `for kind, key, txt in ...` ⇒ 会 ValueError 崩掉）。
        🔴 **`seg` 的含义也变了**：旧格式里 `key` 被当作 seg 传给 TTS
        （其实那是**翻译去重键**，不是段号）⇒ 现在传**真正的段号**。
        """
        try:
            if not self.mt.active:
                return
            # 🔴🔴🔳 APP-113 §1：TTS 就绪 ⇒ 先**补发**就绪前排队的句子
            self._flush_tts_pending()
            for item in self.mt.pop_outbox():
                ev = caption_render.unpack_event(item)
                if ev is None:
                    continue
                kind = ev['kind']
                if kind == 'final' and ev['txt'] and ev['txt'].strip():
                    if self.tts is not None:
                        # 🔴 `seg` 用**真正的 ASR 段号**（方案 C 的 5 元组自带）
                        # 🔴🔴🔴 APP-030①：**显式下传 MT 当前目标语言**
                        #   旧实现不传 ⇒ worker 靠 `_guess_lang()` 猜
                        #   ⇒ 只分 zh/en ⇒ **永远收不到 Japanese**
                        #   ⇒ 日文被当英文/中文念 ⇒ 偶发撞 2048 帧上限
                        #     ⇒ 一句拖 106 s ⇒ 后续句全堵（用户实测两次）
                        #   ⚠️ 用 `_cur_mt_target()`（**下拉当前值**）而不是
                        #     `self.mt.target` ⇒ 会话中途改下拉立即生效。
                        # 🔴🔴🔳 **APP-113 §1（方案 B）**：**TTS 未就绪 ⇒ 进队列等待**
                        #   起因（reviewer 实测）：冷启动编译期间「排队 582」
                        #   ⇒ 编译完成后会从 **20 分钟前**的句子开始念
                        #   ⇒ 旧实现（APP-069④/070② A）改成**直接丢弃**
                        #   ⇒ 但那样**句子就没了**（APP-112 实测 sp3 丢 25/164 句）。
                        #   ⇒ **现在：进队列等待**，就绪后按 FIFO 原样补发
                        #     ⇒ **不丢句**；滞后靠自适应语速（上限 1.7×）追回。
                        #   🔴 APP-114 §2.1：**不再按时间丢弃** ⇒ 正常慢加载
                        #     一句不丢；只有 **TTS worker 明确失败/退出**才清空
                        #     队列（计数 `n_drop_worker_failed` + GUI 明示）。
                        if not self._tts_ready_for_speech():
                            self._tts_pending_q.push(
                                self._tts_submit_fn(ev), meta={'seg': ev['seg']})
                            continue
                        # 🔴🔴🔳 APP-089 §2c-1：**先**按需发 self_ref
                        #   ⇒ 该 spk 还没有登记音色时，用**这句自己的音频**克隆
                        #     ⇒ **从第一句就开始克隆**（不再回落预设 A）。
                        #   🔴 **必须在 submit 之前** ⇒ worker 按顺序处理命令
                        #     ⇒ self_ref 先到 ⇒ 出队时已就绪。
                        self._tts_submit_fn(ev)()

                elif kind == 'draft' and ev['txt']:
                    # APP-015：草稿**只显示、不朗读** ⇒ 这里只记译文
                    # 🔴 **按单元 id 存**（不是翻译去重键）⇒ 与渲染层的
                    #    「同 id 原位替换」对齐（草稿与正式稿共用 id）。
                    self._draft_mt[ev['id']] = ev['txt']
                    # 🔴 **缓存必须有界**（MEMORY 铁律：「译文缓存有上限 ⇒
                    #    长会话前段译文会被淘汰」）：草稿是**每 1.5 s 一条**
                    #    ⇒ 4 小时会议 ≈ 9 600 条 ⇒ 不设上限会无界增长。
                    #    ⇒ 超过上限就丢**最旧的**（FIFO，与 translator 的
                    #    `CACHE_MAX` 同一口径）。
                    if len(self._draft_mt) > _DRAFT_MT_CACHE_MAX:
                        for _k in list(self._draft_mt.keys())[
                                :len(self._draft_mt) - _DRAFT_MT_CACHE_MAX]:
                            self._draft_mt.pop(_k, None)
        except Exception as e:
            self._ui_log(f'tts submit failed: {e!r}')

    def _tts_meter(self):
        """**语音分区**的状态补充字段（首包 / **语音滞后** / 积压 / 丢句 / 失败）。

        🔴🔴 APP-028②：新增「**语音滞后 X 秒**」。
          取消丢句后，若合成比播放慢（RTF > 1），滞后会**累积**
          ⇒ 必须让用户**看得见**，否则「越拖越久」变成不可解释的故障。

        🔴🔴🔴 APP-048：**不再拼进顶部那条长文本**
          （原实现把它接到 `var_meter` 尾巴上 ⇒ 顶部「太多而且挤不下」）。
          ⇒ 现在：写进**语音分区自己的状态条**（`_strip_tts`），
            字段优先级最低 ⇒ 宽度不够时先被隐藏。
          ⚠️ **方法名与返回类型保持不变**（既有验收 `app103` 的 B10/B11
            判据依赖 `_tts_meter()` 这个名字和它在 `_poll` 里的调用）。
        """
        if self.tts is None:
            return ''
        try:
            st = self.tts.stats()
        except Exception:
            return ''
        fp = st.get('first_packet_s')
        f = lambda v, d=1: ('—' if v is None else f'{v:.{d}f}')
        # 🔴🔴🔴 APP-042：**当前语速倍率 + 实际播放滞后**
        #   ⇒ `cur_speed` = 上一句用的倍率；`play_lag_s` = 上一句的实际
        #     开播滞后（worker 回报，跨进程墙钟口径）。
        sp = st.get('cur_speed')
        plag = st.get('play_lag_s')
        sp_txt = ('—' if sp is None else f'{float(sp):.2f}×')
        # 🔴🔴🔴 APP-048：写进**语音分区**的状态条（不是顶部）
        try:
            sst = self._strip_tts['status']
            sst.set('fp', '首包', f(fp, 2) + 's', priority=6)
            sst.set('playlag', '播放滞后', f(plag) + 's', priority=6)
            sst.set('drop', '丢句', str(st.get('n_dropped', 0)), priority=7)
            sst.set('fail', '失败', str(st.get('n_failed', 0)), priority=7,
                    level=('error' if st.get('n_failed', 0) else 'ok'))
            sst.set('played', '已播', str(st.get('n_played', 0)), priority=7)
            sst.set('maxback', '最大积压', f(st.get('max_backlog_s')) + 's',
                    priority=7)
        except Exception:
            pass
        return (f'  |  TTS 滞后 {f(st.get("lag_s"))}s  首包 {f(fp, 2)}s'
                f'  语速 {sp_txt}  播放滞后 {f(plag)}s'
                f'  积压 {f(st.get("backlog_s"))}s'
                f'/最大 {f(st.get("max_backlog_s"))}s  丢句 {st.get("n_dropped", 0)}'
                f'  失败 {st.get("n_failed", 0)}'
                f'  已播 {st.get("n_played", 0)}')

    # -- 离线朗读（文件 / 对话框文本 → TTS）-------------------------------
    def _offline_get_tts(self):
        """给离线朗读对话框用：取当前 TTS service（可能为 None）。"""
        return self.tts

    def _offline_get_lang(self):
        """给离线朗读对话框用：**目标语言**（APP-030① 显式下传）。

        🔴🔴🔴 **为什么离线朗读也要下传语言**（APP-030 的原始根因路径）：
          worker 侧 `lang` 缺失 ⇒ 回落到 `_guess_lang()` ⇒ **只分 zh/en**
          ⇒ **日文永远收不到 Japanese** ⇒ 用 English token 读假名
          ⇒ 分布外 ⇒ EOS 不稳 ⇒ **偶发撞 2048 帧上限** ⇒ 一句拖 100 s
          ⇒ 边车串行 ⇒ 后续句全堵（用户在 v1.5 上实测复现过两次）。

        🔴 **口径**：离线朗读**不经过翻译** ⇒ 朗读的就是用户输入的原文
          ⇒ 这里给的是**「翻译目标」下拉的当前值**（= 用户想用哪种语言念）
          ⇒ 若下拉是「关闭」（`off`）⇒ 翻译目标不存在 ⇒ **返回 None**
          ⇒ 不下传 ⇒ worker 兜底猜（**保持旧行为**）。
        """
        try:
            key = self._cur_mt_target()
        except Exception:
            return None
        if not key or key == 'off':
            return None
        return key

    def _offline_ensure_tts(self):
        """确保 TTS 已启动，返回 service（None = 起不来）。

        🔴 与 `_on_tts_toggled()` 的分工：那边是**用户手动勾选**，
        这边是**离线朗读要用却没开**时的兜底。三种情形：
        ① 已在跑（非 error）⇒ 直接用，不重启（重启要重新编译/加载模型）；
        ② error ⇒ 先 close 再重起（worker 可能崩过一次）；
        ③ 没开 ⇒ 自动把「开启」勾上并调用 `_on_tts_toggled()`，
           并在日志里写明「自动开启」——不能让用户以为是自己开的。
        """
        svc = self.tts
        if svc is not None and getattr(svc, 'state', '') not in ('error',):
            return svc
        if svc is not None:
            # 🔴🔴 §52：重启前必须**等旧 worker 真的退出**。
            #   `close()` 只 kill worker 进程；CUDA 后端的**边车**是 worker 的
            #   子进程，要等它自己读到 stdin EOF 才退（若它还在加载模型，
            #   可能要等到加载完，≈20 s）。此刻立刻起新 worker ⇒ 两个边车
            #   同时占显存（各 ≈2.5 GB，卡只有 8 GB）⇒ 可能 OOM
            #   ⇒ 新 worker 也报 error ⇒ 用户看到「怎么重启都没用」。
            #   ⇒ 这里最多等 5 s（超时也继续，绝不卡住界面）。
            try:
                old_err = svc.stats().get('last_error')
            except Exception:
                old_err = None
            if old_err:
                self._ui_log(f'[tts] 上一次 worker 级故障：{old_err}')
            try:
                svc.close()
            except Exception:
                pass
            t0 = time.time()
            while time.time() - t0 < 5.0:
                p = getattr(svc, 'proc', None)
                if p is None or p.poll() is not None:
                    break
                time.sleep(0.1)
            self.tts = None
        if not self.var_tts_on.get():
            self.var_tts_on.set(True)
            self._ui_log('[offline] 语音输出原为关闭 ⇒ 已自动开启（离线朗读需要 TTS）')
        self._on_tts_toggled()
        return self.tts

    def _offline_tts_reason(self):
        """给离线朗读对话框：返回 `(last_error, 日志尾巴)`。

        🔴 没有这个，界面只能显示「TTS worker 故障（error）」——
        用户和我都不知道**为什么**（模型？播放设备？边车？）。
        """
        svc = self.tts
        if svc is None:
            return None, []
        try:
            err = svc.stats().get('last_error')
        except Exception:
            err = None
        tail = []
        try:
            tail = list(getattr(svc, 'log_tail', []))[-8:]
        except Exception:
            pass
        return err, tail

    def _open_offline_reader(self):
        """打开「离线朗读」对话框（文本/文件 ⇒ TTS，**不经过 ASR / 翻译**）。

        ⚠️ 这里**不加载模型**：对话框只做界面，朗读时才通过 service 提交；
        TTS 没开的话由 `_offline_ensure_tts()` 兜底开启。
        """
        try:
            from offline_reader_gui import open_dialog
            open_dialog(self.root, self._offline_get_tts,
                        self._offline_ensure_tts,
                        on_log=self._ui_log,
                        get_reason=self._offline_tts_reason,
                        # 🔴🔴🔴 APP-030①：离线朗读也**显式下传目标语言**
                        get_lang=self._offline_get_lang,
                        initial_dir=os.path.expanduser('~'))
        except Exception as e:
            self.var_tts_note.set(f'离线朗读打不开：{e}')
            self._ui_log(f'[offline] 打开失败：{type(e).__name__}: {e}')

    def _mt_of(self, seg):
        """定稿段的译文（按段序号查）。"""
        return self.mt.mt_of_seg(seg)

    # 🔴🔴🔴 APP-039/040：**说话人旁路的音频入口**（16 kHz PCM + 时间轴）
    def _on_audio_span(self, pcm, t_start: float, t_end: float):
        """🔴🔴🔴 APP-039/040：**喂 ASR 旁路 + 维护 PCM 环形缓冲**。

        由 `Session._loop` 在**会话线程**里调用。

        🔴 **两件事**：
        1. 把 PCM 喂给 ASR 的 `SpeakerTracker`（它要**块结束时刻**才能对齐时间轴）
        2. 把 PCM 追加进**有界环形缓冲**（供 `clean_ranges` 切样）

        ⚠️ **降级友好**：旁路不可用 ⇒ 只维护缓冲（不崩）。
        ⚠️ **线程**：只碰带锁的状态 ⇒ 不碰 Tk 对象。
        """
        self._seg_audio_end = float(t_end)
        # ── ① PCM 环形缓冲（有界 30 s）──
        # 🔴🔴🔴 §99（断链 E）：**必须记住「缓冲起点」的全局时刻**。
        #   `clean_ranges` 是**全局时间轴**的秒，而环形缓冲下标 0 对应的
        #   是**缓冲起点**（不是 t=0）⇒ 切样时必须换算。
        #   ⇒ 这里维护 `self._spk_pcm_t0`（缓冲里**最老**样本的全局时刻）。
        try:
            a = np.asarray(pcm, dtype=np.float32).reshape(-1)
            if a.size:
                with self._spk_pcm_lock:
                    self._spk_pcm_buf = np.concatenate(
                        (self._spk_pcm_buf, a))[-int(30.0 * SR):]
                    # 缓冲起点 = 最新的结束时刻 − 缓冲里已有的总时长
                    self._spk_pcm_t0 = (float(t_end)
                                        - self._spk_pcm_buf.size / float(SR))
        except Exception:
            pass
        # ── ② 喂 ASR 旁路 ──
        if self._spk_bridge is not None:
            try:
                self._spk_bridge.feed(pcm, t_end)
            except Exception:
                pass

    # 🔴🔴🔴 APP-039/040：**取样 + 提 x-vector + 按句提交**
    def _pump_spk_voices(self):
        """🔴🔴🔴 APP-039/040：**给新 spk 取样并登记音色**。

        🔴 **取样策略**（APP-040②）：
        - ≥ `MIN_S`(1.5 s) ⇒ 立刻用 ⇒ 标记 `clone`
        - ≥ `REFINE_S`(3.0 s) ⇒ 用**这个人自己的段**重算一次 ⇒ 之后不再更新

        🔴 **不变量**：
        - 取样区间**只含该 spk 自己的** `clean_ranges` ⇒ **不混入别人**
        - 声纹计算次数 ≈ 说话人数 × 1–2 次
        - 声纹**只在内存里**（worker 侧）⇒ 会话结束清空
        """
        if self.tts is None or not getattr(self.tts, 'active', False):
            return
        # reviewer 2026-11-07 (v2.4): only in 'follow_speaker' mode; pending speakers stay
        #   queued, so switching to clone later still registers them.
        if not getattr(self, '_clone_enabled', False):
            return
        # 🔴🔴🔳 APP-086(2)a：质心长出来之后**零成本重算**最近说话人
        #   （嵌入已缓存 ⇒ 这里只做余弦比较）
        #   ⇒ 该说话人已登记音色时 ⇒ 通过 `spk_update` 补发给 worker。
        try:
            self._clone_pol.pump()
        except Exception:
            pass
        # 🔴🔴🔳 APP-089 §2c-3：**取回切段结果**（异步 ⇒ 在这里轮询）
        #   ⇒ 切分在 `clone-split` 线程上完成 ⇒ 这里只读结果（微秒级）
        #   ⇒ 切出多块 ⇒ **这一段里换了人** ⇒ 记进 `_spk_split_mixed`
        #   ⚠️ **每段只处理一次**（`_spk_split_seen`）⇒ 否则每轮泵都重复记。
        try:
            for _sg in list(self._spk_seg_span.keys()):
                if _sg in self._spk_split_seen:
                    continue
                _rs = self._clone_pol.poll_split(_sg)
                if not _rs:
                    continue
                self._spk_split_seen.add(_sg)
                if int(_rs.get('n_parts', 1)) > 1:
                    self._spk_split_mixed[_sg] = int(_rs.get('n_split', 0))
                    self._ui_log('[spk] 第 %d 段内检测到换人（切成 %d 块）'
                                 % (_sg, int(_rs.get('n_parts', 1))))
        except Exception:
            pass
        pending = list(self._spk_pending_embed)
        if not pending:
            return
        # 🔴 §99（断链 C）：**先查 worker 回执**。
        #   ⇒ `register_spk_voice()` 返回 True 只代表「命令写进管道了」，
        #     **不代表 worker 真的算出了 x-vector**。
        #   ⇒ 旧实现在这里直接 `mark_embedded` ⇒ 登记失败仍被当成成功
        #     ⇒ 该 spk **永远**显示「已登记音色」，实际用的是**预设 A**。
        #   ⇒ 现在：**只有收到 worker 的 `ok=True` 回执**才标成功。
        for _sent in list(self._spk_voice_sent):
            _s, _refined = _sent
            try:
                _st = self.tts.spk_voice_status(_s)
            except Exception:
                _st = None
            if _st is None:
                continue          # worker 还没回 ⇒ 继续等（不阻塞）
            if _st.get('ok'):
                self._spk_voices.mark_embedded(_s, refined=_refined)
                self._spk_voice_sent.discard(_sent)
                if _refined:
                    # reviewer 11-07: keep in pending so a longer run can upgrade (see CLI)
                    self._ui_log('[spk] %s 音色已细化' % _s)
                else:
                    # 🔴🔴🔴 §99（断链 F）：**不要**把 spk 从 pending 移除！
                    #   ⇒ 否则「攒够 REFINE_S 再用自己的段重算一次」
                    #     （APP-040②）**永远不会发生**。
                    #   ⇒ 保留在 pending 里，继续观察它有没有攒够 3 s。
                    self._ui_log('[spk] %s 已登记音色（≥%.1f s 干净语音）'
                                 % (_s, speaker_voice.MIN_S))
            else:
                # 🔴 worker 明确失败 ⇒ 回落预设 A（**不用别人冒充**）
                self._spk_voices.mark_fallback(
                    _s, 'worker_failed:%s' % (_st.get('message') or ''))
                self._spk_voice_sent.discard(_sent)
                self._spk_pending_embed = [
                    (s, k) for (s, k) in self._spk_pending_embed
                    if k != _s]
                self._ui_log('[spk] %s 音色登记失败（回落预设 A）：%s'
                             % (_s, _st.get('message') or '未知原因'))
        for seg, spk in pending:
            try:
                # 🔴 §99：**已经在等回执** ⇒ 本轮不再重复发命令
                if any(s == spk for s, _r in self._spk_voice_sent):
                    continue
                if not self._spk_voices.has_voice(spk):
                    # ── 先看能不能取到「该 spk 自己的**合格**干净语音」──
                    #   🔴🔴🔳 APP-075(a)(b)：`_spk_pcm_for` 现在**只认合格段**
                    #   ⇒ 没有合格段 ⇒ 返回 `None` ⇒ **不得**用不合格段登记。
                    # 🔴🔴🔳 APP-089 §2c-2：**改用 XV 口径**（拼接多段）
                    #   ⇒ `_spk_pcm_for` 内部已改走 `xv_reference_ticket()`
                    #   ⇒ 首次写入门槛 `XV_FIRST_S`(3.0 s)（原 `MIN_S` 1.5 s）
                    pcm = self._spk_pcm_for(spk, seg)
                    if pcm is None or pcm.size < int(speaker_voice.MIN_S * SR):
                        # 🔴🔴🔳 APP-075(b)：**回落预设 A ＋ 记日志**（不静默）。
                        #   ⚠️ **不是「不播」** ⇒ `voice_for_sentence()` 回落
                        #   ⇒ 该句照播，只是用预设 A（**不用错人的音色**）。
                        self._spk_voices.mark_fallback(
                            spk, 'no_qualified_run')
                        if spk not in self._spk_fallback_seen:
                            self._spk_fallback_seen.add(spk)
                            _g = self._spk_voices.gate_stats().get(spk) or {}
                            self._ui_log(
                                '[spk] %s 暂无合格登记段（回落预设 A）：'
                                '合格段数=%d 最长=%.1fs 门槛 conf≥%.2f 连续≥%.1fs'
                                % (spk, _g.get('n_qualified', 0),
                                   _g.get('longest_s', 0.0),
                                   speaker_voice.REG_CONF_MIN,
                                   speaker_voice.REG_MIN_CONT_S))
                        continue          # 还不够 ⇒ **等下一段**（不阻塞）
                    ok = self.tts.register_spk_voice(spk, pcm)
                    if not ok:
                        self._spk_voices.mark_fallback(spk, 'register_failed')
                        self._spk_pending_embed = [
                            (s, k) for (s, k) in self._spk_pending_embed
                            if k != spk]
                        continue
                    # 🔴🔴🔳 APP-075(b)：**记下这一段** ⇒ 下次只有「更长」的
                    #   合格段才重发（覆盖旧登记 ⇒ 升级登记）。
                    # 🔴🔴🔳 APP-089 §2c-2：**同时记 XV 状态**
                    #   ⇒ `xv_dur_s`（已登记多少秒）＋ `upgraded`（是否已升级过）
                    #   ⇒ 「≥8 s 升级**一次**，之后冻结」的判据才有依据。
                    _xr, _xk, _xd, _xs = \
                        self._spk_voices.xv_reference_ticket(spk)
                    if _xr:
                        self._spk_voices.mark_registered(
                            spk, _xr[0][0], _xr[0][1])
                        self._spk_voices.mark_xv_registered(
                            spk, _xd, upgraded=(_xs == 'upgrade'))
                    # 🔴 §99（断链 C）：**不立即 mark_embedded**
                    #   ⇒ 等 worker 回执（见本函数开头）。
                    self._spk_voice_sent.add((spk, False))
                else:
                    # ── 已登记：够 `REFINE_S` 就用**自己的段**重算一次 ──
                    # 🔴🔴🔳 APP-089 §2c-2：**升级一次之后冻结**（EXT 口径）
                    #   ⇒ `xv_reference_ticket` 返回 `'frozen'` ⇒ 不再升级。
                    if self._spk_voices.ready_to_embed(spk):
                        _xr2, _xk2, _xd2, _xs2 = \
                            self._spk_voices.xv_reference_ticket(spk)
                        if _xs2 != 'upgrade':
                            continue      # 冻结／不到门槛 ⇒ 不升级
                        pcm = self._spk_pcm_for(spk, seg)
                        if pcm is not None and \
                                pcm.size >= int(speaker_voice.REFINE_S * SR):
                            if self.tts.register_spk_voice(spk, pcm):
                                # 🔴🔴🔳 APP-075(b)：**记下这一段**（升级登记）
                                _rr2, _kk2 = \
                                    self._spk_voices.registration_ticket(spk)
                                if _rr2:
                                    self._spk_voices.mark_registered(
                                        spk, _rr2[0][0], _rr2[0][1])
                                # 🔴🔴🔳 APP-089 §2c-2：标记「已升级」⇒ 冻结
                                self._spk_voices.mark_xv_registered(
                                    spk, _xd2, upgraded=True)
                                # 🔴 §99（断链 C）：细化也等回执
                                self._spk_voice_sent.add((spk, True))
            except Exception as e:
                self._ui_log('[spk] 取样失败（忽略）：%s' % e)

    def _spk_pcm_for(self, spk: str, seg: int):
        """🔴🔴🔳 APP-075(a)：**按「合格登记段」**切出该 spk 的干净 PCM。

        ## 🔴🔴🔳 为什么不能再用 `clean_ranges_of(spk)`（旧行为）
        旧行为取该 spk 的**全部**干净区间 ⇒ **包含切换边界那一段**
        ⇒ 拿**边界那一段**（可能属于**上一个人**）去登记
        ⇒ 克隆音色串音（APP-071 现象）。

        ## 现在
        ① `registration_ticket()` 给出**唯一一段**合格音频
           （`spk_conf ≥ REG_CONF_MIN` ＋ 落在 `clean_ranges` 内
            ＋ 挖掉切换点前后 `SWITCH_GUARD_S`
            ＋ 连续 ≥ `REG_MIN_CONT_S` ＋ **取最长的那段**）；
        ② **没有合格段 ⇒ 返回 `None`**
           ⇒ 调用方**不得**用不合格段登记（APP-075(b)）
           ⇒ **回落预设 A ＋ 记日志**。

        ⚠️ **区间只含该 spk** ⇒ 结构性保证「不渐变、不混入别人」。

        ## 🔴🔴🔳 APP-089 §2c-2：**改用 EXT v0.3.2 的「说话人参考」口径**
        reviewer 原文：
        > **说话人参考**：把这个人干净、有标签的句子**拼起来**，
        > ≥3 s 时首次写入（XV_FIRST_S），≥8 s 时**升级一次**
        > （XV_UPGRADE_S，最长 10 s，XV_MAX_S），之后**冻结**。
        > **只生成 x-vector，不写 `.txt`**。

        ⇒ 旧行为：只取**最长**的一段（`registration_ticket`）。
        ⇒ 新行为：`xv_reference_ticket()` 给**拼接**区间 + 状态
          （`wait` / `first` / `upgrade` / `frozen`）。
        ⚠️ **仍然复用 APP-075 的合格段门槛**（conf ≥ REG_CONF_MIN ＋
          clean_ranges ＋ 切换点守卫 ＋ 连续 ≥ REG_MIN_CONT_S）
          ⇒ **不回归 APP-071/075**（低置信度误标段进不来）。
        ⚠️ `frozen`（已升级过一次）⇒ **不再重算**（EXT 口径）。
        """
        try:
            rngs, _key, _dur, _state = self._spk_voices.xv_reference_ticket(spk)
            if not rngs:
                return None
            if _state == 'frozen':
                # 🔴 已升级过一次 ⇒ 冻结 ⇒ 不再取新素材（EXT 口径）
                return None
            with self._spk_pcm_lock:
                buf = self._spk_pcm_buf
            # 🔁 §99（断链 E）：传给缓冲起点，出口不对应全局时间轴。
            # 🔴🔴🔳 APP-089 §2c-2：**多段拼接** ⇒ `pcm_for_ranges` 已支持
            #   （`np.concatenate(parts)`）⇒ 天然是「拼起来的参考」。
            return self._spk_bridge.pcm_for_ranges(
                rngs, keep=buf, max_s=speaker_voice.XV_MAX_S,
                keep_t0=self._spk_pcm_t0)
        except Exception:
            return None

    def _spk_push_update(self, seg, spk, spk_conf=None):
        """🔴🔴🔳 APP-067 ①(b)：把「说话人标签」**补发**给 worker。

        ## 为什么需要（实测根因，证据见 `results/app/app235_app067_bind_break_evidence.json`）

        ASR 旁路有 **10 s 窗口** ⇒ 「这句是谁说的」标签**常常在提交之后**才到
        ⇒ 提交那一刻 `voice_for_sentence(seg)` 只能返回 ``（无标签）
        ⇒ 该句按 APP-040② 回落预设 A
        ⇒ 实测 **76/76 句** `voice_spk=None`、`voice_kind='preset'`。

        ## 修法

        标签一到就 `spk_update(seg, spk, spk_conf)` 补发
        ⇒ worker **出队（合成）那一刻**按 seg 解析音色
        ⇒ 「标签晚到」的那一批也能用上克隆音色。

        🔴 **不阻塞**：补发失败只记日志 ⇒ 行为回落到旧路径（预设 A）。
        🔴 **幂等**：同一 seg 补发多次只是覆盖同一张表 ⇒ 无副作用。
        """
        try:
            if self.tts is None or not getattr(self.tts, 'active', False):
                return False
            if seg is None or not spk:
                return False
            ok = self.tts.spk_update_seg(seg, spk, spk_conf)
            if ok:
                self._ui_log('[spk] 第 %d 段标签已补发 worker（合成时按段取音色）'
                             % seg)
            return ok
        except Exception as e:
            self._ui_log('[spk] 标签补发失败（忽略）：%s' % e)
            return False

    def _retry_spk_labels(self):
        """🔴🔴🔴 §100（断链 J）：**补晚到的说话人标签**。

        ## 为什么需要（实测根因）

        ASR 侧 `on_final()` 在旁路分段**还没覆盖到该段**时返回
        `spk=None` + `pending=True`，文档说「标签随后由 `on_spk_update` 补发」。
        🔴 **但实测 `on_spk_update` 没有任何调用方** ⇒
        ⇒ 那些段的标签**永远**不会到 ⇒ APP-040④「补标签」**客观做不了**。

        ## 修法

        ASR 侧的判定依赖 `_seg_frames`，而它**随 `feed()` 推进**
        ⇒ ⇒ **过一段时间再问一次同一个 seg** 就能拿到标签。
        ⇒ 本方法每轮 `_poll` 调一次（**不阻塞**）⇒ 守 APP-034 方案 A
        （「字幕、翻译、语音都**不为**说话人识别增加延迟」）。

        ## 补到之后做什么（两处，缺一不可）

        ① **字幕标签**：更新 `self._spk_by_seg` ⇒ 渲染层下一帧就有 `[S2]`。
        ② **音色按句绑定**：`note_final()` 重新登记该 seg ⇒
        **还没开始合成**的该句会用新 spk 的音色（APP-040④）。
        ⚠️ **已经合成的句子不改**（APP-039 明文）⇒ 这里只改**绑定**，
          worker 侧对**已出队**的句子无能为力 ⇒ 由 worker 的
          `spk_update` 预留接口负责（尚未集成，属 APP-029 范围）。
        """
        if self._spk_bridge is None:
            return
        try:
            got = self._spk_bridge.retry_pending()
        except Exception:
            return
        if not got:
            return
        for seg, spk, spk_conf, clean_ranges in got:
            try:
                self._spk_by_seg[seg] = (spk, spk_conf)
                self._spk_table.setdefault(spk, {'conf': spk_conf,
                                                'vec': None})
                # 🔴 按句绑定：重新登记（含 clean_ranges）⇒ 音色表更新
                # 🔴🔴🔴 APP-054：**必须带 clean_ranges** ⇒ 否则晚到的标签
                #   拿不到取样区间 ⇒ 该 spk 永远攒不够时长 ⇒ 克隆音色登记不上。
                # 🔴🔴🔴 APP-061⑤b：**必须接住 `note_final()` 的返回值 `is_new`**。
                #   旧实现**丢掉了它** ⇒ 新说话人**永远不会被取样**
                #   ⇒ `voice_for_sentence()` 永远返回 `''`
                #   ⇒ 每句都用预设 A（用户实测 `spk_voice` 登记 **0 条**）。
                #   ⇒ 这里与**同步路径**（`_on_final` 里的 4176-4181）口径一致：
                #     `is_new` 为真 ⇒ 把该 spk 放进「待取样」队列。
                # 🔴🔴🔳 APP-075(a)：**必须把 `spk_conf` 一起传进去**
                #   ⇒ 登记门槛（`REG_CONF_MIN`）才有依据
                #   ⇒ 旧签名只有 `clean_ranges` ⇒ 「这一段有多确信」
                #     **根本没进来** ⇒ 门槛无从谈起（APP-075 原话）。
                _is_new = self._spk_voices.note_final(
                    seg, spk, clean_ranges, spk_conf=spk_conf)
                # 🔴🔴🔳 APP-067 ①(b)：**晚到的标签 ⇒ 补发给 worker**。
                #   ⇒ 该句提交时标签还没到 ⇒ 命令里的 `spk` 是空的
                #   ⇒ worker **出队（合成）那一刻**按 seg 解析 ⇒ 用上克隆音色。
                #   ⚠️ 顺序无关（用 seg 作键，不是 id）⇒ 早到/晚到都行。
                self._spk_push_update(seg, spk, spk_conf)
                if _is_new:
                    self._spk_pending_embed.append((seg, spk))
                    self._ui_log('[spk] 标签补到：第 %d 段 = %s（新说话人，已排队取样）'
                                 % (seg, spk))
                else:
                    self._ui_log('[spk] 标签补到：第 %d 段 = %s' % (seg, spk))
            except Exception as e:
                self._ui_log('[spk] 标签补发处理异常（忽略）：%s' % e)

    def _on_final(self, text, spk=None, spk_conf=None):
        """定稿段入库（🔴🔴 APP-022：`spk` / `spk_conf` **接口预留**）。

        ⚠️ **当前 ASR 侧只回纯字符串** ⇒ `spk` 恒为 None
        ⇒ **行为与改造前逐位一致**。

        🔴🔴🔴 **APP-039/040（§97 接线）**：若 ASR 旁路可用 ⇒
        在这里问「这句是谁说的」，并把结果**按句绑定**到音色表。
        """
        self.final_text += text + '\n'
        self.blocks.append(text)
        seg = len(self.blocks) - 1
        # 🔴 APP-022：登记说话人（**当前恒不进这个分支**）
        if spk is not None:
            self._spk_by_seg[seg] = (spk, spk_conf)
            self._spk_table.setdefault(spk, {'conf': spk_conf, 'vec': None})
        # 🔴🔴🔴 APP-042：登记目标开播墙钟（供自适应加速追赶滞后）
        self._seg_target_wall[seg] = self._target_play_wall()
        # 🔴🔴🔴 APP-039/040：问 ASR 旁路「这句是谁说的」
        #   ⚠️ **降级友好**：旁路不可用 ⇒ 返回 `spk=None` ⇒ 行为不变。
        #   ⚠️ **不等**（ASR-029 方案 A）：`pending=True` ⇒ 不阻塞。
        if self._spk_bridge is not None:
            try:
                # 🔴🔴🔴 §99（断链 A）：**段区间必须有足够长度**。
                #   ASR 侧 `on_final` 的硬门槛是 `dur < min_dur_s(=2.0)` ⇒
                #   区间太短 ⇒ 返 `too_short`/`audio_not_buffered` ⇒
                #   **永远拿不到 spk** ⇒ 旁路 100% 失效。
                #   旧实现在这里传的是 `_t0 = _t1 = _seg_audio_end`
                #   ⇒ **长度恒为 0** ⇒ 必然拿不到 spk。
                #   ⇒ 修法：用 `span_for_final()` **往前借**到 ≥ 2.5 s
                #   （借的是「同一个人在说话」的那段之前的内容）。
                # 🔴🔴🔴 APP-053：**优先用「段自身区间」**（起点 = 上一段末）
                #   ⇒ 离线复算打标率 89.13% → **95.65%**（= ASR 真值）。
                #   ⚠️ 借用口径仍是**兜底**（第一段 / 上一段未知 / 区间太短）。
                _t0, _t1 = speaker_tracker.span_for_segment(
                    float(self._seg_audio_end),
                    prev_end=self._spk_prev_seg_end)
                # 🔴 记下本段末（供**下一段**当起点）
                self._spk_prev_seg_end = float(self._seg_audio_end)
                self._seg_span[seg] = (_t0, _t1)
                # 🔴🔴🔳 APP-086(2) b：定稿即请求「最近质心」⇒ 临时标签
                #   ⇒ ASR/音频线程**只入队**；嵌入在策略线程里算（f）。
                try:
                    self._clone_pol.on_segment(seg, _t0, _t1, text)
                except Exception:
                    pass
                _res = self._spk_bridge.on_final(seg, _t0, _t1)
                _spk2 = _res.get('spk')
                # 🔴🔴🔴 APP-047：**「本段无标签」要可观测**（不静默）。
                #   ASR 侧新增 `reason='embed_shape_out_of_range'`（形状超界）
                #   ⇒ 该段**没有说话人标签** ⇒ 与 'not_clean_speech' 同类：
                #   **沿用上一句音色 / 预设音色**（方案 A：TTS 不等标签）。
                #   ⚠️ 只**记一次**每种 reason（避免刷屏），但**首次必记**。
                if not _spk2:
                    _rsn = _res.get('reason')
                    if _rsn and _rsn not in self._spk_reason_seen:
                        self._spk_reason_seen.add(_rsn)
                        _extra = _res.get('embed_error')
                        self._ui_log('[spk] 第 %d 段无说话人标签：%s%s'
                                     % (seg, _rsn,
                                        ('（%s）' % _extra) if _extra else ''))
                if _spk2:
                    spk = _spk2
                    spk_conf = _res.get('spk_conf', spk_conf)
                    self._spk_by_seg[seg] = (spk, spk_conf)
                    self._spk_table.setdefault(spk, {'conf': spk_conf,
                                                    'vec': None})
                    # 🔴🔴🔳 APP-067 ①(b)：**同步路径也要补发**。
                    #   ⇒ 标签虽在提交**之前**到，但那时该 spk 的**音色还没登记**
                    #   ⇒ `voice_for_sentence()` 仍返回 ``（要求 voice=='clone'）
                    #   ⇒ 提交时命令里的 `spk` 为空 ⇒ 回落预设 A。
                    #   ⇒ 补发 ⇒ worker 出队时按 seg 解析 ⇒ 用上克隆音色。
                    self._spk_push_update(seg, spk, spk_conf)
                # 🔴 **按句绑定**（与合成时刻无关 ⇒ APP-039 核心）
                #   ⇒ 这一步**不做任何声纹计算**。
                # 🔴🔴🔳 APP-075(a)：**必须把 `spk_conf` 一起传进去**
                #   ⇒ 登记门槛（`REG_CONF_MIN`）才有依据。
                _is_new = self._spk_voices.note_final(
                    seg, spk, _res.get('clean_ranges'),
                    spk_conf=_res.get('spk_conf', spk_conf))
                # 🔴 APP-039/040：**新 spk 才取样**
                #   ⇒ 老 spk 直接用缓存（不重算）⇒ 声纹计算次数极少。
                if _is_new:
                    self._spk_pending_embed.append((seg, spk))
                # 🔴🔴🔳 APP-089 §2c-1：**self_ref** 素材
                #   ⇒ 抓**这句自己的音频**（≥ 1.5 s）存起来
                #     ⇒ 提交给 TTS 时若该 spk **还没有登记音色**
                #       ⇒ 用它提 x-vector（worker 侧算）⇒ **从第一句就克隆**
                #   🔴 **在这里抓**（ASR 线程）⇒ PCM **一定还在环形缓冲里**
                #     （提交时可能已被 30 s 缓冲挤掉）。
                #   ⚠️ 只做 numpy 切片（**不算嵌入**）⇒ ASR 线程零阻塞。
                self._capture_self_ref_pcm(seg)
                # 🔴🔴🔳 APP-089 §2c-3：**请求换人切段**（GUI 侧）
                #   ⇒ **只入队**（`request_split`）⇒ ASR 线程零阻塞
                #   ⇒ 真正的切分在 `clone-split` 线程上做（结果由
                #     `_pump_spk_voices` 轮询取回）⇒ **绝不在 ASR/接收线程上切**。
                try:
                    if getattr(self, '_clone_enabled', False) and \
                            (_t1 - _t0) >= 3.2:
                        with self._spk_pcm_lock:
                            _gbuf = self._spk_pcm_buf
                            _gt0 = self._spk_pcm_t0
                        if _gbuf is not None:
                            _gi0 = int((float(_t0) - float(_gt0)) * SR)
                            _gi1 = int((float(_t1) - float(_gt0)) * SR)
                            if 0 <= _gi0 < _gi1 <= len(_gbuf):
                                self._clone_pol.request_split(
                                    seg, _gbuf[_gi0:_gi1],
                                    [(0, _gi1 - _gi0)])
                except Exception:
                    pass
            except Exception as e:
                self._ui_log('[spk] 定稿旁路异常（忽略）：%s' % e)
        self.mt.submit(text, seg=seg, spk=spk, spk_conf=spk_conf,
                      src_hint=self._asr_src_hint())

    def _target_play_wall(self):
        """🔴🔴🔴 APP-042：**这句的目标开播墙钟**（`time.time()` 口径）。

        目标 = 「源音频中这句的结束时刻」对应的墙钟。
        ⚠️ **当前 ASR 不给段级时间戳** ⇒ 用「已消费的源音频时长」近似：
          - `session.audio_s` = 已经喂进引擎的源音频秒数；
          - 会话起点墙钟 `self._session_wall0` ⇒ 目标墙钟 = `t0 + audio_s`。

        🔴🔴🔳 **APP-092② 修正（本轮）**：旧实现假设**源音频按 1× 实时消费**
          ⇒ 目标墙钟 = `t0 + audio_s`。
        🔴 **缺陷**：`--speed`（回放速度）≠ 1.0 时，源音频消费**不等于**墙钟流逝
          ⇒ 目标墙钟被**系统性低估**（例如 `--speed 0.35` ⇒ 真实落后 ≈ 2.86×）
          ⇒ **APP-092② 的「滞后秒数」被放大** ⇒ late-drop 判据**失真**
          （实测：`--speed 0.35` 时 **83/83 句全被跳过** ⇒ 不可用）。
        ⇒ 修法：用**实测消费速率**换算 ⇒ 目标墙钟 = `t0 + audio_s / rate`
          （`rate` = 源音频秒 / 墙钟秒 ⇒ 实测得出，不假设）。
        ⚠️ **没有会话**（未 start）⇒ 返回 None ⇒ 不下发加速参数
          ⇒ 旧行为逐字不变。
        ⚠️ **测不到速率**（刚开跑）⇒ 退回 1.0 ⇒ 与旧行为一致。

        🔴🔴🔳 **APP-092② 再修正（本轮，用实测值反证）**：
          第一版修法改用「**实测**消费速率」（滑窗估计 `da/dt`）。
          🔴 **实测速率极不稳定**：实测隐含速率 p50 = **1.49**、范围 **0.28 – 13.6**
            （真实值恒为 1.0）⇒ 目标墙钟**忽早忽晚**
            ⇒ **普通跑（speed=1.0）就误跳 19 句**（修正前只有 3 句）
            ⇒ 直接违反 APP-092 §3(d)「正常跑 TTS 跳过 ≈ 0」。
          ⇒ **改用构造期已知的 `pace`**（`FileSource.speed` / 实时源 1.0）
            ⇒ **无估计噪声 ⇒ 确定性**。
        ⚠️ **`pace` 不可知**（全速跑批 `speed=0`）⇒ 退回旧口径（1.0）。
        """
        if self._session_wall0 is None:
            return None
        try:
            a = float(self.session.audio_s) if self.session else 0.0
        except Exception:
            a = 0.0
        # 🔴🔴🔳 **实测源音频消费速率**（源秒 / 墙钟秒）
        # 🔴🔴🔳 **本源的播放速率**（构造期已知 ⇒ 确定性 ⇒ 无估计噪声）
        _pace = self._source_pace()
        if _pace and _pace > 0.0:
            return self._session_wall0 + a / _pace
        return self._session_wall0 + a

    def _source_pace(self):
        """🔴🔴🔳 APP-092②：**本源的**播放速率**（源秒 / 墙钟秒）。

        🔴 **为什么不用实测值**：滑窗实测速率**极不稳定**
          （实测隐含速率 p50 = 1.49、范围 0.28 – 13.6，真实值恒为 1.0）
          ⇒ 目标墙钟忽早忽晚 ⇒ **普通跑就误跳 19 句**
          ⇒ 违反 APP-092 §3(d)。**改用构造期已知的确定值。**

        ⚠️ **取不到**（没有会话 / 源没有 `pace` 属性）⇒ 返回 **0.0**
          ⇒ 调用方**退回旧口径**（`t0 + 已消费源秒`）⇒ 不猜。
        """
        try:
            src = getattr(self.session, 'src', None)
            if src is None:
                return 0.0
            p = float(getattr(src, 'pace', 0.0) or 0.0)
            return p if p > 0.0 else 0.0
        except Exception:
            return 0.0


    def clear(self):
        self.final_text = ''
        self.blocks = []
        self._reset_mt_session()
        # 🔴🔴 APP-022：**会话结束清空说话人表**
        #   （隐私纪律：x-vector 只在内存里 ⇒ 必须在这里丢弃）
        self._spk_table.clear()
        self._spk_by_seg.clear()
        # 🔴🔴🔴 APP-053：清掉「上一段末」（新会话不能继承上一会话的起点）
        self._spk_prev_seg_end = None
        # 🔴🔴🔴 APP-039/040：**清空说话人音色表**（隐私纪律）
        #   ⇒ 主进程侧（PCM + 绑定表）+ worker 侧（x-vector）**两边都清**
        #   ⇒ **绝不落盘** ⇒ 会话结束就没有声纹残留。
        try:
            self._spk_voices.reset()
        except Exception:
            pass
        try:
            self._spk_bridge.reset()
        except Exception:
            pass
        try:
            if self.tts is not None and getattr(self.tts, 'active', False):
                self.tts.clear_spk_voices()
        except Exception:
            pass
        try:
            with self._spk_pcm_lock:
                self._spk_pcm_buf = np.zeros(0, dtype=np.float32)
        except Exception:
            pass
        try:
            self._spk_pending_embed = []
            self._spk_voice_sent = set()
            self._seg_span.clear()
        except Exception:
            pass
        self._render('')

    def _reset_mt_session(self):
        """🔴🔴 清空**整个 MT 会话状态**（不只 3 个字典）。

        ★ **旧行为是真 bug**（MT 移交说明 §4.3 点名）：
          原来只清 `seg_keys` / `seg_carry` / `seg_half`
          ⇒ **没清** `units`（句单元列表）、`_seen`（已提交句集合）、
          `_pend`（跨段缓冲）、`done` / `done_fix`（译文缓存）。
          ⇒ 点「清空」之后：
            · `mt.units` 里**上一场**的句单元还在 ⇒ 渲染层会把旧译文混进新场次；
            · `_seen` 还在 ⇒ 新场次里出现的**同一句**会被当成「已翻过」
              ⇒ **不翻译、不进显示单元** ⇒ 新场次的这句话**直接丢失**；
            · `_pend` 里还挂着上一场的半句 ⇒ 新场次第一段会**接到上一场的尾巴后面**
              ⇒ 出现「前半句丢失 / 跨行重复」；
            · `done` 里还留着旧译文 ⇒ 同一句在新场次**读到上一场的旧译文**。
          ⇒ 这些和 `translator._loop()` 里「换模型后清缓存」是同一套字段，
            这里按同样口径清（**不重载模型**，只重置会话状态）。

        ⚠️ 用 `getattr(..., None)` 防御：字段名是 `translator.py` 的内部约定，
          万一将来改名 ⇒ 跳过而不是抛异常把「清空」按钮搞崩。
        """
        mt = self.mt
        # ── 字典类（原来清的 3 个 + 译文缓存）──
        for name in ('seg_keys', 'seg_carry', 'seg_half'):
            d = getattr(mt, name, None)
            if isinstance(d, dict):
                d.clear()
        for name in ('done', 'done_fix'):
            d = getattr(mt, name, None)
            if hasattr(d, 'clear'):
                d.clear()
        # ── 列表 / 集合 / 标量 ──
        units = getattr(mt, 'units', None)
        if isinstance(units, list):
            units.clear()
        seen = getattr(mt, '_seen', None)
        if isinstance(seen, set):
            seen.clear()
        if hasattr(mt, '_pend'):
            mt._pend = ''
        if hasattr(mt, '_half'):
            mt._half = None
        if hasattr(mt, 'draft'):
            mt.draft = ''
        if hasattr(mt, '_last_src'):
            mt._last_src = ''
        # APP-015：草稿译文缓存也要清 ⇒ 否则**上一场**的草稿译文会
        # 在新场次里被当成当前草稿显示。
        if isinstance(getattr(self, '_draft_mt', None), dict):
            self._draft_mt.clear()

    def _save_text(self):
        """原文 + 译文（保存/自测共用）。

        🔴 **APP-015（方案 C）**：改用**渲染层**输出 ⇒ 保存的文件与
        **屏幕上显示的完全一致**（含草稿 → 正式稿的原地替换、浅色草稿行）。
        ⚠️ **粒度不变**（仍是「一行 = 一个 ASR 段」）。
        """
        lines = self._render_lines(show_pending=True)
        if lines:
            out = []
            for l in lines:
                if l['kind'] == 'src':
                    out.append(l['text'])
                elif l['kind'] == 'mt':
                    out.append('〔译〕' + l['text'])
                elif l['kind'] == 'mt_pending':
                    out.append('〔译〕' + l['text'])
                else:  # mt_draft —— 未定稿的草稿
                    out.append('〔译〕' + l['text'] + '（草稿）')
            return '\n'.join(out) + ('\n' if out else '')
        # 翻译没开 ⇒ 退回报原文（旧行为）
        out = []
        for i, src in enumerate(self.blocks):
            out.append(src)
            mt = self._mt_of(i)
            if mt:
                # 本段原文开头承接上一段的半句（C-111：半句的完整译文在**上一行**，
                # 本行的译文是它的后半截）—— 用 … 标出接续关系
                if self.mt.seg_carry.get(i):
                    mt = '…' + mt
                out.append('〔译〕' + mt)
            elif self.mt.seg_carry.get(i) and self.mt.active:
                # 本段译文还没出来（翻译在途）—— 说明它在等什么，避免看起来像丢了
                out.append('〔译〕（译文生成中…）')
        return '\n'.join(out) + ('\n' if out else '')

    def save(self):
        from tkinter import filedialog
        if not self.blocks:
            return
        p = filedialog.asksaveasfilename(defaultextension='.txt',
                                         initialfile=f'caption_{datetime.now():%Y%m%d_%H%M%S}.txt')
        if p:
            open(p, 'w', encoding='utf-8').write(self._save_text())

    def _toggle_overlay(self):
        """屏幕字幕开关。

        🔴 **默认完全穿透**（APP-007 第 4 项）：字幕不挡桌面交互，
        拖动改用独立的把手（字幕窗口自己收不到鼠标消息）。
        """
        if self.var_overlay.get() and not self.overlay:
            self.overlay = CaptionOverlay(self.root, self.args.font_size,
                                          click_through=True)
            # 穿透后鼠标点不到字幕窗口 ⇒ 把手右键菜单「关闭屏幕字幕」
            # 必须能回调回来，否则关不掉。
            self.overlay.on_close = self._close_overlay_from_handle
        elif not self.var_overlay.get() and self.overlay:
            self.overlay.destroy()
            self.overlay = None

    def _close_overlay_from_handle(self):
        """字幕把手右键「关闭屏幕字幕」⇒ 同步把顶栏开关打回关。"""
        try:
            self.var_overlay.set(False)
        except Exception:
            pass
        self._toggle_overlay()
        self.var_status.set('屏幕字幕已关闭')

    def quit(self):
        self.stop()
        # 🔴🔴 2026-10-25 §31 修：**必须等 MT 把这句翻完**。
        #   `mt.flush()` 只是把挂起的半句**入队**（`q.put(_Job(...))`），
        #   翻译在**后台工作线程**里异步做 ⇒ flush 返回时译文**还没出**。
        #   旧实现在这里直接 `_pump_tts()` ⇒ outbox 还是空的
        #   ⇒ 这一句**既不显示、也不朗读**，而且随后 `self.mt.close()` 把
        #   工作线程**直接停掉** ⇒ 这一句**永远丢**。
        #   ⇒ 用户看到的就是「最后一句话的译文不见了」。
        #   CLI 侧 `run_cli` 收尾**有**这一段（`mt.wait_idle(180)`），
        #   GUI 侧漏了 ⇒ 两边行为不一致。
        #   ⚠️ `wait_idle` 是**阻塞**调用（最多 180 s），但在退出路径上
        #      这是**必须**的 —— 退出时用户本来就等着，不在乎多等这一会儿。
        #      若超时，`wait_idle` 自己会返回，不会永久卡死。
        try:
            if self.mt.active:
                # ⚠️ **只有 `flush()` 真的入队了句子才需要等**。
                #   `wait_idle()` 的判据是「队列非空 **或** state == 'loading'」
                #   ⇒ 若翻译模型**正在加载**（state='loading'），
                #   即使没有任何待翻内容也会**白等到超时**（180 s）
                #   ⇒ 用户点关闭后界面卡住不动 ⇒ 不可接受。
                #   `flush()` 返回的是**句单元 key 列表**
                #   （`translator.py::TranslationService.flush`）⇒ 空列表
                #   ⇒ 没有需要等的译文 ⇒ 直接跳过。
                #   ⚠️ 但 `flush()` 在「这句**已经翻过**」的分支也返回 `[k]`
                #   （只是把译文重新标成可朗读，**没有新任务入队**）
                #   ⇒ 不能只看返回值 ⇒ 还要看**队列里到底有没有待办**。
                #   ⚠️ `wait_idle()` 的判据是「队列非空 **或** state == 'loading'」
                #   ⇒ 若翻译模型**正在加载**（state='loading'），
                #   即使没有任何待翻内容也会**白等到超时**（180 s）
                #   ⇒ 用户点关闭后界面卡住不动 ⇒ 不可接受。
                #   ⇒ 只有「队列里确实有待办」时才等。
                #   ⚠️ **只 flush 一次**（旧实现先裸调一次 flush，
                #      重复调用会让第二次返回空列表 ⇒ wait_idle 被跳过）。
                flushed = self.mt.flush()
                if flushed and self.mt.pending:
                    self.mt.wait_idle(180)
        except Exception:
            pass
        # 收尾：把最后一批定稿译文补交给 TTS，然后等它排空再关
        # （CLI 侧 `run_cli` 收尾也有同样一段，见 C-101 P4 第 6 条）
        # ⚠️ 离线朗读对话框要先停：否则它的喂句线程还在往即将关闭的
        #    service 里 submit（会触发 `_send` 失败 ⇒ 计丢句、日志噪音）。
        try:
            dlg = getattr(self, '_offline_dlg', None)
            rd = getattr(dlg, '_reader', None) if dlg is not None else None
            if rd is not None and not rd.done:
                rd.stop()
                rd.wait(timeout=3)
        except Exception:
            pass
        try:
            self._pump_tts()
        except Exception:
            pass
        if self.tts is not None:
            # 🔴🔴🔴 APP-036 C3：**源音频结束的点**（主进程时钟）
            #   ⇒ GUI 侧也给 `end_lag_s` 一个真实口径。
            try:
                _sess = getattr(self, 'session', None)
                _st = getattr(_sess, 'source_end_t', None) if _sess else None
                self.tts.set_source_end(_st)
            except Exception:
                pass
            try:
                self.tts.drain(timeout=30)
            except Exception:
                pass
            try:
                self.tts.close()
            except Exception:
                pass
            self.tts = None
        self.mt.close()
        if self.engine:
            self.engine.close()
        # 字幕窗（含独立拖拽把手）要显式销毁，否则进程可能不退出。
        if self.overlay is not None:
            try:
                self.overlay.destroy()
            except Exception:
                pass
            self.overlay = None
        self.root.destroy()

    # -- 刷新 -------------------------------------------------------------
    def _render_lines(self, show_pending=False):
        """渲染成显示行（**APP-015 方案 C** 的渲染层入口）。

        🔴 **粒度保持现状**：`granularity='seg'`（一行 = 一个 ASR 段）
        ⇒ **不擅自改字幕粒度**（§26.6 第①问至今未被裁定 ⇒ 见
        `caption_render.py` 的模块 docstring）。

        🔴 **草稿译文从哪来**：`translator.py` 的 worker 把草稿译文写进
        **单槽位** `svc.draft`（不进 `done`）⇒ `mt_units()` 里草稿单元的
        `mt` 恒为 None ⇒ 这里用 `self._draft_mt`（`_pump_tts` 收集的
        outbox 草稿译文）补上。

        🔴 **草稿显示受「草稿译文 Draft」开关控制**（`mt.draft_on`）：
        用户关掉它 ⇒ **不显示草稿行**（但**替换关系仍然生效** ——
        正式稿该替换还是要替换，否则那一行会空着）。

        `show_pending=True` ⇒ 输出「（译文生成中…）」提示行
        （**只给 `_save_text()` 用**，保持旧行为；屏幕渲染不用）。
        """
        if not self.mt.active:
            return []
        try:
            units = self.mt.mt_units()
        except Exception:
            units = []
        # 🔴 **草稿开关关闭 ⇒ 剔掉草稿单元**（不显示、不替换）。
        #    ⚠️ 但**正式稿不能因此被埋掉**：被替换掉的正式稿若也不显示，
        #    那一行会变成「有原文没译文」⇒ 所以这里**只剔草稿行**，
        #    替换关系由渲染层在**有草稿单元**时才建立。
        if not getattr(self.mt, 'draft_on', False):
            units = [u for u in units
                     if (u.get('kind') or 'final') != 'draft']
        # 给草稿单元补上译文
        # 🔴🔴 **按单元 id 查**（方案 C：草稿与正式稿**共用 id**）
        #   ⇒ 查 `unit_id`；**不再**用 `key`（那是翻译去重键）
        #   ⇒ 没有 id 的（极旧格式）才回退到 key。
        if self._draft_mt:
            for u in units:
                if (u.get('kind') or 'final') == 'draft':
                    uid = u.get('unit_id') or u.get('key')
                    t = self._draft_mt.get(uid)
                    if t:
                        u['mt'] = t
        return caption_render.render_lines(
            self.blocks, units, granularity='seg', show_pending=show_pending,
            seg_carry=getattr(self.mt, 'seg_carry', None) or {},
            spk_by_seg=self._spk_by_seg)

    def _render(self, partial):
        self.txt.configure(state='normal')
        self.txt.delete('1.0', 'end')
        # 🔴🔴🔴 APP-040④：**说话人标签（原文行 + 译文行都要）**
        #   APP-040④ 明文：「原文字幕和译文字幕每句前面都显示说话人标签
        #   （S1、S2…，同一个人颜色固定）」
        #   ⇒ 旧实现**只给原文行加**（`mt` / `mt_draft` 一律没有）
        #     ⇒ 用户看译文字幕时根本不知道这句话是谁说的（恰恰是使用主场景）。
        #   ⚠️ **译文行自己没有 `spk` 键**（`render_lines` 只给 `src` 行带）
        #     ⇒ 用行上的 `seg` 回查 `self._spk_by_seg`（同一段 ⇒ 同一人）。
        #   ⚠️ 标签**加在行首**（不改 `l['text']` 本身）
        #     ⇒ 渲染层「原文守恒」不变式**依然成立**。
        show_spk = bool(self.var_show_spk.get())
        for l in self._render_lines():
            seg = l.get('seg')
            spk = _spk_id(self._spk_by_seg.get(seg) if seg is not None else None)
            pre = ('[%s] ' % spk) if (show_spk and spk) else ''
            tag = self._spk_tag(spk) if (show_spk and spk) else None
            if l['kind'] == 'src':
                self.txt.insert('end', pre + l['text'] + '\n',
                                tag if tag else ())
            elif l['kind'] == 'mt':
                self.txt.insert('end', '    ' + pre + '〔译〕' + l['text'] + '\n',
                                (tag, 'mt') if tag else 'mt')
            elif l['kind'] == 'mt_draft':
                # 浅色（未定稿）—— APP-015 方案 C
                self.txt.insert('end', '    ' + pre + '〔译〕' + l['text'] + '\n',
                                (tag, 'mt_partial') if tag else 'mt_partial')
            # 'mt_pending' 不上屏（旧行为：屏幕字幕不显示「译文生成中…」）
        if partial:
            self.txt.insert('end', partial, 'partial')
            # 草稿译文只在勾选了「草稿译文」时才显示（默认关闭）
            dra = self.mt.draft if (self.mt.active and self.mt.draft_on) else ''
            if dra:
                self.txt.insert('end', '\n    〔译〕' + dra, 'mt_partial')
        self.txt.see('end')
        self.txt.configure(state='disabled')
        if self.overlay:
            # 取最近 3 段的译文。★ 必须用**段序号**（blocks 的下标）去查
            # seg_keys —— blocks 里存的是原文文本，直接拿文本当 key 查不到，
            # 结果是屏幕字幕的译文行永远为空。
            mt_tail = ' '.join(
                m for m in (self._mt_of(i) for i in range(len(self.blocks) - 3,
                                                            len(self.blocks))) if m)
            # 🔴🔴🔳 APP-091 §3：**定稿原文**也上屏幕字幕（**小字第二行**）
            #   ⇒ 与 EXT v0.3.4 一致（译文 + 原文小字）
            #   ⚠️ `self.blocks` 存的就是**定稿原文**（ASR 的 `on_final` 文本）
            #   ⇒ 取最近 3 段拼起来（与译文行同口径）。
            #   🔴 **只取有译文的段**（否则原文行会领先译文行 ⇒ 看着别扭）。
            src_tail = ' '.join(
                s for s in (self.blocks[i]
                            for i in range(len(self.blocks) - 3, len(self.blocks))
                            if self._mt_of(i)) if s)
            # APP-007 的「不显示原文」限制：**被 APP-091 §3 取代（仅限字幕条）**。
            # 草稿译文预览仍不上屏（仍在主文本区里）。
            self.overlay.show(mt_tail, partial, src_tail)

    # ══════════════════════════════════════════════════════════════════
    # 🔴🔴🔴 APP-048：分区状态条（ASR / 翻译 / 语音 各自的紧凑状态行）
    #
    # 用户原话：「现在所有的状态信息全部挤在最顶端，太多而且挤不下。
    #            后面建议把 ASR/翻译/TTS 的状态信息分别放在各个模型区域内。」
    #
    # 实现分工：
    #   * `gui_status.SectionStatus` = **纯逻辑**（字段 / 优先级 / 裁剪 / 变色 / tooltip）
    #     ⇒ 不 import tkinter ⇒ 可离线验收。
    #   * 本节 = **视图**（把纯逻辑的结果画成一行 ttk.Label）+ **数据填充**。
    # ══════════════════════════════════════════════════════════════════

    def _bind_wrap(self, label, container, var=None):
        """让一个长文本 label **随容器宽度换行**（APP-048：不能截断或溢出）。

        🔴 **为什么必须做**：各分区的 note 行（模型说明 / 加载提示）**很长**
          （实测语音区那行 > 1900 px）⇒ 在 1080 宽窗口里**直接溢出屏幕**，
          用户看到的是「文字被截断」⇒ 违反 APP-048
          「窗口缩小到 1280×720 时不能截断或溢出」。

        🔴 **`ttk.Label` 不支持 `wraplength` 绑定**（tk 的 `Label` 才有）
          ⇒ 这里用 `tk.Label` + 同一个 `textvariable`（外观用 ttk 主题会略不同，
          但**换行**是硬需求 ⇒ 优先满足）。
          ⚠️ **`ttk.Label.cget('textvariable')` 返回的是 Tcl 变量名**
            （如 `'PY_VAR0'`）⇒ 直接传给 `tk.Label(textvariable=...)` 会失效
            ⇒ 必须传**真正的 StringVar 对象**（`var` 参数）。

        ⚠️ **宽度来源**：容器（分区）宽度 ⇒ 用 `<Configure>` 事件跟随；
          这样窗口缩放时会自动更新。
        """
        try:
            tk = self.tk
            if var is None:
                tv = label.cget('textvariable')
                # 退路：从 widget 的 Tcl 命名空间里找回来
                try:
                    var = tk._default_root.tk.splitlist(tv) and label.master.tk.globalgetvar(tv)
                except Exception:
                    var = None
            if var is None:
                return label
            lbl = tk.Label(container, textvariable=var,
                           foreground=label.cget('foreground'),
                           font=label.cget('font') or None,
                           anchor='w', justify='left',
                           background=self._ttk_bg())
            lbl.pack(fill='x')
            # 🔴 **销毁原来的 ttk.Label** ⇒ 否则同一段文字显示**两遍**
            #   （ttk.Label 不支持换行 ⇒ 它那条还会溢出屏幕）。
            try:
                label.destroy()
            except Exception:
                pass
        except Exception:
            # 退化：至少保留原 label（不换行）
            return label

        def _on_cfg(_ev=None):
            try:
                # 🔴🔴🔴 APP-061⑥：宽度来源统一走 `_wrap_width`（容器收起时回退窗口宽）
                w = self._wrap_width(container)
                if w > 50:
                    lbl.configure(wraplength=w - 12)
            except Exception:
                pass

        try:
            container.bind('<Configure>', _on_cfg, add='+')
            _on_cfg()
        except Exception:
            pass
        # 记下来，供后续更新宽度用
        self._wrapped_labels = getattr(self, '_wrapped_labels', [])
        self._wrapped_labels.append((lbl, container))
        return lbl

    def _ttk_bg(self):
        """取 ttk 主题的默认背景色（让 tk.Label 与周围不突兀）。"""
        try:
            from tkinter import ttk
            style = ttk.Style(self.root)
            return style.lookup('TLabel', 'background') or self.root.cget('background')
        except Exception:
            try:
                return self.root.cget('background')
            except Exception:
                return '#f0f0f0'

    def _wrap_width(self, container):
        """🔴🔴🔴 APP-061⑥：**换行宽度**（容器宽；容器没被布局时回退到窗口宽）。

        🔴 **为什么必须回退**：APP-061⑥ 把三个分区的**说明行**移进了
          「高级」面板，而该面板**默认收起**（`pack_forget`）
          ⇒ Tk 对**未映射**控件的 `winfo_width()` 返回 **1**
          ⇒ 面板里那三个**很长的说明行**（实测最长 reqwidth = **3003 px**）
          拿不到换行宽度 ⇒ `wraplength` 保持 **0**（= 不换行）
          ⇒ **展开面板时说明行直接横向溢出窗口**（违反 APP-048
          「窗口缩小到 1280×720 时不能截断或溢出」）
          ⇒ 同时 `app165` 的 C21 判据（长文本行不得横向溢出）必然 FAIL。
        ⇒ **回退到窗口宽度** ⇒ 收起状态下换行宽度也是对的
          ⇒ 展开时再由 `<Configure>` 事件刷成容器真实宽度。

        🔴 **口径**：容器宽 > 50 才算数（50 以下视为「没布局好」）。
        """
        try:
            w = container.winfo_width()
        except Exception:
            w = 0
        if w <= 50:
            try:
                w = self.root.winfo_width()
            except Exception:
                w = 0
        return w

    def _update_wrap(self):
        """窗口尺寸变化后刷新所有换行 label 的 wraplength。"""
        for lbl, container in getattr(self, '_wrapped_labels', []):
            try:
                # 🔴🔴🔴 APP-061⑥：同样走 `_wrap_width`（收起容器 ⇒ 回退窗口宽）
                w = self._wrap_width(container)
                if w > 50:
                    lbl.configure(wraplength=w - 12)
            except Exception:
                pass

    def _toggle_advanced(self):
        """🔴🔴🔴 APP-061⑥：**折叠/展开「高级」面板**。

        🔴 **为什么要有**：不常用控件（设备选择 / 草稿译文 / 重试翻译 /
          离线朗读 / 测试声音 / 显示说话人 / 区分说话人 / 三个分区的说明行）
          全部塞进来 ⇒ 常用控件只占 **2 行** ⇒ 字幕区 ≥ 窗口高度 **70 %**。
        ⚠️ 面板默认**收起** ⇒ 不占纵向空间。

        🔴🔴🔴 APP-065 A（2026-11-02）：**高级组现在是 LabelFrame**
          （`self._adv_group`，标题「⑤ 高级」）⇒ 折叠/展开的对象是
          **整个组**（不是内容容器）⇒ 组标题也一起隐藏 ⇒ 收起时
          **完全不占纵向空间**。
        ⚠️ 内容容器 `self._adv_frame` 始终是 `_adv_group` 的子控件
          ⇒ 展开时它自动随组出现（不需要单独 pack）。
        """
        self._adv_open = not getattr(self, '_adv_open', False)
        if self._adv_open:
            # 🔴 展开：把**整组**放进 `_groups` 的**末尾**
            #   （⑤ 高级 在处理链的最后一位）⇒ 用 `side='top'` + `after`。
            try:
                self._adv_group.pack(side='top', fill='x', pady=(0, 2),
                                     after=self._groups.winfo_children()[-1])
            except Exception:
                self._adv_group.pack(fill='x', pady=(0, 2))
            self.btn_adv.configure(text='▴ 收起')
        else:
            self._adv_group.pack_forget()
            self.btn_adv.configure(text='▾ 高级')
        # 🔴🔴🔴 APP-061⑥：**展开/收起后重算换行宽度**
        #   ⇒ 收起时按**窗口宽**换行（说明行不溢出），
        #   展开时按**面板真实宽**换行（`<Configure>` 也会触发一次）。
        try:
            self.root.update_idletasks()
            self._update_wrap()
        except Exception:
            pass

    def _make_status_strip(self, parent, key, grid_row=None, grid_col=None,
                           grid_rowspan=None):
        """在某个分区里建一行状态条，返回视图对象。

        视图对象持有：
          * `label`：那一个 `ttk.Label`（单行 ⇒ 不会引起纵向重排）
          * `status`：`gui_status.SectionStatus`（纯逻辑）
          * `_last_text` / `_last_level`：**只在真的变了**时才 configure()
            ⇒ 满足 APP-048「数值定时刷新（≤ 1 Hz），不要频繁重排布局」。

        🔴🔴🔴 APP-065 A（2026-11-02）：**可选放进 grid 的指定单元**。
          旧实现恒为「独占一行」⇒ 5 个组各多占 21 px
          ⇒ 字幕区被压到 49 %（实测）⇒ 与 APP-061⑥ 的 ≥70 % 冲突。
          ⇒ 现在：把状态条放到**与控件同一行**（`grid_col=1`）
          ⇒ 每组省 21 px ⇒ 字幕区回到 ~70 %。
          ⚠️ `grid_row=None` ⇒ 保持旧行为（独占一行，`pack`）。
        ⚠️ `grid_rowspan` ⇒ 状态条**跨多行垂直居中**
          （④ 语音输出有 3 行控件 ⇒ 状态条贴在第 1 行会显得偏上）。
        """
        from tkinter import ttk
        strip = ttk.Frame(parent)
        if grid_row is not None:
            opts = dict(row=grid_row, column=grid_col or 0, sticky='ew',
                        padx=(8, 0), pady=0)
            if grid_rowspan:
                opts['rowspan'] = grid_rowspan
            strip.grid(**opts)
        else:
            strip.pack(fill='x', pady=(2, 0))
        status = gui_status.SectionStatus(key)
        var = self.tk.StringVar(value='')
        lbl = ttk.Label(strip, textvariable=var, font=('Microsoft YaHei UI', 9),
                        foreground='#333')
        lbl.pack(side='left', fill='x', expand=True)
        # 🔴 **真实字体度量**（比按字符数估算准）
        #   ⇒ 中文标签的宽度被正确计入 ⇒ 裁剪后**真的不溢出**。
        try:
            import tkinter.font as tkfont
            font = tkfont.Font(root=self.root, family='Microsoft YaHei UI', size=9)
            measure = font.measure
        except Exception:
            measure = None
        return {'key': key, 'frame': strip, 'label': lbl, 'var': var,
                'status': status, '_last_text': None, '_last_level': None,
                '_tip': '', 'measure': measure}

    def _strip_update(self, strip, max_px=None, extra_tip=''):
        """把状态条重画一次（内容没变 ⇒ **不动控件**）。

        🔴🔴🔴 APP-061⑥：`extra_tip` = 该分区的**说明行**全文
          ⇒ 说明行「合并进状态栏」（悬停即见）⇒ 界面不再另占一行。
        """
        text, level, tip = strip['status'].render(max_px=max_px,
                                                  measure=strip.get('measure'))
        if extra_tip:
            tip = (tip + '\n' + extra_tip) if tip else extra_tip
        if text != strip['_last_text']:
            strip['var'].set(text)
            strip['_last_text'] = text
        if level != strip['_last_level']:
            strip['label'].configure(foreground=gui_status.LEVEL_COLOR.get(level, '#333'))
            strip['_last_level'] = level
        if tip != strip['_tip']:
            strip['_tip'] = tip
            self._set_strip_tooltip(strip['label'], tip)

    def _set_strip_tooltip(self, widget, text):
        """给控件挂一个悬停提示（tooltip）。

        🔴 ttk 没有内置 tooltip ⇒ 自己实现一个**极简**版本：
        `Toplevel` + `overrideredirect` + 延迟显示。
        ⚠️ **不引入第三方依赖**（客户机只有标准库 + 打包的 site-packages）。
        """
        if not text:
            return
        # 先清掉旧的（避免重复绑定）
        if getattr(widget, '_app_tip', None):
            try:
                widget._app_tip.destroy()
            except Exception:
                pass
            widget._app_tip = None
        try:
            tip = self.tk.Toplevel(widget)
            tip.overrideredirect(True)
            tip.attributes('-topmost', True)
            lbl = self.tk.Label(tip, text=text, justify='left', background='#ffffe0',
                                relief='solid', borderwidth=1, font=('Microsoft YaHei UI', 9),
                                wraplength=520)
            lbl.pack()
            tip.withdraw()
        except Exception:
            return

        def _enter(_ev=None):
            try:
                x = widget.winfo_rootx() + 12
                y = widget.winfo_rooty() + widget.winfo_height() + 4
                tip.geometry(f'+{x}+{y}')
                tip.deiconify()
            except Exception:
                pass

        def _leave(_ev=None):
            try:
                tip.withdraw()
            except Exception:
                pass

        try:
            widget.bind('<Enter>', _enter, add='+')
            widget.bind('<Leave>', _leave, add='+')
        except Exception:
            pass
        widget._app_tip = tip

    # -- 各分区的字段填充（数据源都在既有对象里）------------------------
    def _fill_asr_strip(self):
        """ASR 区：设备 / 模型+精度 / 加载状态 / RTF / 说话人 / 当前说话人。

        🔴 **优先级口径**：APP-048 列的顺序是「设备、模型和精度、加载状态、
        ASR RTF、说话人识别开关和状态、当前说话人」，
        但**用户最先要判断的是「识别能不能用、是谁在说」**
        ⇒ 优先级按「可用性」排：状态 > 说话人 > 当前说话人 > 设备 > 精度
        > RTF > 出字 > 段（宽度不够先隐藏最后几个）。
        """
        st = self._strip_asr['status']
        opt = self._cur_asr_opt()
        e = self.engine
        # 设备 + 模型精度
        dev = (opt or {}).get('device') or (getattr(e, 'device_desc', None) or '—')
        prec = (opt or {}).get('precision') or '—'
        st.set('dev', '设备', dev, priority=4)
        st.set('prec', '精度', prec, priority=5)
        # 加载状态（加载中 / 就绪 / 失败及原因）
        if self._asr_failed:
            st.set('state', '状态', '失败', priority=1, level='error',
                   tip=getattr(self, '_asr_error_text', '') or '详见会话日志')
        elif self._loading:
            st.set('state', '状态', '加载中', priority=1, level='warn')
        elif e is not None:
            st.set('state', '状态', '就绪', priority=1)
        else:
            st.set('state', '状态', '未启动', priority=1, level='warn')
        # ASR RTF
        rtf = f'{e.rtf:.2f}' if (e is not None and e.rtf) else '—'
        st.set('rtf', 'RTF', rtf, priority=6)
        # 出字延迟 + 段数（原在顶部 meter 里，APP-048 搬到这里）
        try:
            lag = e.stats.get('lag_ms') if e is not None else None
        except Exception:
            lag = None
        st.set('lag', '出字', ('%.0f ms' % lag) if lag is not None else '—',
               priority=7)
        st.set('segs', '段', str(e.stats.get('segs', 0)) if e is not None else '0',
               priority=8)
        # 说话人识别：开关 + 状态（就绪 / 降级）
        bridge = getattr(self, '_spk_bridge', None)
        # 🔴🔴🔴 APP-062 ②（D2）：状态栏要显示「**说话人分离：开（克隆需要）**」
        #   ⇒ 克隆启用时**明确告诉用户**旁路是为克隆而开的
        #   ⇒ 否则用户以为克隆坏了（其实旁路关着）。
        try:
            _clone_on = bool(getattr(self, '_clone_enabled', False))
        except Exception:
            _clone_on = False
        # 🔴🔴🔳 APP-069⑤ 清理项 4：MiniMVP **不带说话人模块**
        #   ⇒ 这一行**直接不显示**（而不是显示成「降级」/「未启用」）
        #   ⇒ 判据：旁路桥**不存在**（`bridge is None`）**且**克隆也没开
        #     ⇒ 说明「本产品没有说话人功能」⇒ 隐藏。
        #   ⚠️ v2.x 包**带**旁路（`app/asr_spk/`）⇒ bridge 存在 ⇒ 行照常显示。
        if bridge is None and not _clone_on:
            try:
                st.clear('spk')
            except Exception:
                pass
        elif bridge is None:
            st.set('spk', '说话人', '未启用', priority=2, level='warn')
        else:
            try:
                bst = bridge.stats()
            except Exception:
                bst = {}
            try:
                _spk_on = bool(getattr(self, '_speaker_enabled', False))
            except Exception:
                _spk_on = False
            if _clone_on and _spk_on:
                # 🔴 D2 要求的确切文案
                st.set('spk', '说话人', '开（克隆需要）', priority=2,
                       tip='说话人分离：开（克隆需要）')
            elif _clone_on and not _spk_on:
                st.set('spk', '说话人', '关（克隆需开）', priority=2,
                       level='warn',
                       tip='克隆需要说话人分离 ⇒ 请开启「说话人识别」')
            elif bst.get('available'):
                st.set('spk', '说话人', '就绪', priority=2,
                       tip='已加载 ASR-029 说话人旁路')
            else:
                st.set('spk', '说话人', '降级', priority=2, level='warn',
                       tip=bst.get('load_error') or '旁路未就绪（不影响字幕与翻译）')
        # 当前说话人（最新一段的 spk）
        cur = None
        try:
            if self._spk_by_seg:
                cur = _spk_id(self._spk_by_seg[max(self._spk_by_seg)])
        except Exception:
            cur = None
        # 🔴🔴🔳 APP-069⑤ 清理项 4：同上 ⇒ 没有说话人功能时**不显示**「当前」
        if bridge is None and not _clone_on:
            try:
                st.clear('spk_now')
            except Exception:
                pass
        else:
            st.set('spk_now', '当前', cur or '—', priority=3)

    def _fill_mt_strip(self):
        """翻译区：设备 / 模型 / 目标语言 / 加载状态 / 最近一句翻译延迟。"""
        st = self._strip_mt['status']
        mt = self.mt
        opt = self._cur_mt_opt()
        st.set('dev', '设备', getattr(mt, 'device', None) or '—', priority=4)
        # 🔴🔴🔳 APP-067 ③：**「模型」必须反映真值**，不能只看 combo 的 opt。
        #   根因：`_cur_mt_opt()` 按 **combo 的 label** 反查
        #   ⇒ D4 enforce 改了**真值**（mt.device / engine_key）但 combo 没同步
        #   ⇒ 状态栏显示「模型 Intel NPU · INT8-CW」而设备其实是 GPU.0
        #   ⇒ 违反 APP-063 的验收条件「状态栏不含 NPU」。
        #   ⇒ 现在：**优先用真值**（engine_key + 实际设备）反查 label；
        #   ⇒ combo 的 opt 只作**兜底**（真值查不到时）。
        #   ⚠️ APP-119 §2 之后 D4 enforce **已删除** ⇒ 「真值 vs combo」
        #     不会再因为自动挪设备而分叉（本段逻辑仍保留 ⇒ 更稳）。
        label = ''
        _ek = getattr(mt, 'engine_key', None)
        _dev = str(getattr(mt, 'device', None) or '')
        if _ek:
            for o in (self._mt_opts or []):
                if o.get('engine') == _ek and (
                        not _dev or o.get('device') == _dev):
                    label = o.get('label') or ''
                    break
            if not label:
                for o in (self._mt_opts or []):
                    if o.get('engine') == _ek:
                        label = o.get('label') or ''
                        break
        if not label:
            label = (opt or {}).get('label') or _ek or '—'
        st.set('model', '模型', label, priority=5)
        tgt = getattr(mt, 'target', None)
        st.set('lang', '目标', TARGET_LABELS.get(tgt, tgt or '—'), priority=2)
        if not getattr(mt, 'active', False):
            st.set('state', '状态', '未开启', priority=1, level='warn')
        elif mt.state == 'loading':
            waited = time.perf_counter() - getattr(self, '_mt_load_since', 0.0)
            st.set('state', '状态', '加载中', priority=1, level='warn',
                   tip='已等 %.0f s（首次编译较慢）' % waited if waited > 30 else '')
        elif mt.state == 'error':
            brief = str(mt.err or '').split('(')[0].strip() or '未知错误'
            st.set('state', '状态', '失败', priority=1, level='error',
                   tip='%s；详情见日志，可点「重试翻译」' % brief)
        elif mt.state == 'ready':
            st.set('state', '状态', '就绪', priority=1)
        else:
            st.set('state', '状态', mt.state or '—', priority=1, level='warn')
        # 最近一句翻译延迟
        lat = None
        try:
            lats = getattr(mt, 'lats', None) or []
            if lats:
                lat = lats[-1]
        except Exception:
            lat = None
        st.set('lat', '延迟', ('%.0f ms' % lat) if lat is not None else '—',
               priority=3)

    def _tts_prepare_progress(self, ts=None) -> dict:
        """🔴🔴🔳 APP-069④ / APP-070② A：**首次准备进度**（组件名/已完成/总数/ETA）。

        ⇒ 数据来自 `tts.stats()`（worker 遥测）；**没有就返回空**
        ⇒ 调用方据此显示「首次准备中 xx%」。
        """
        out = {'pct': None, 'component': None, 'done': None, 'total': None,
               'eta': None}
        try:
            if ts is None:
                ts = self.tts.stats()
        except Exception:
            return out
        try:
            pg = ts.get('prepare_progress') or {}
            if not pg:
                return out
            out['component'] = pg.get('component')
            out['done'] = pg.get('done')
            out['total'] = pg.get('total')
            out['eta'] = pg.get('eta')
            if pg.get('total'):
                out['pct'] = int(round(100.0 * float(pg.get('done') or 0)
                                       / float(pg['total'])))
        except Exception:
            return {'pct': None, 'component': None, 'done': None,
                    'total': None, 'eta': None}
        return out

    # ── 🔴🔴🔳 APP-113 §1：**就绪前排队**（不丢句）────────────────────
    def _tts_submit_fn(self, ev):
        """🔴🔴🔳 APP-113 §1：把「提交这句定稿译文」封成**可排队的动作**。

        ⇒ 未就绪时进 `TtsReadyQueue`；就绪后按 FIFO 原样补发；
        ⇒ **参数在排队时就被冻结**（目标语言 / 按句音色 / 目标开播墙钟）
          ⇒ 补发时与「当场就绪提交」的行为**逐字一致**。
        ⚠️ `self.tts` 在**调用时**才取 ⇒ 中途重启 worker 也不会崩。
        """
        seg0 = ev['seg']
        txt0 = ev['txt']
        lang0 = self._cur_mt_target()
        spk0 = (self._spk_voices.voice_for_sentence(seg0) or None)
        tw0 = self._seg_target_wall.get(seg0)

        def _do():
            # 🔴🔴🔳 APP-089 §2c-1：**先**按需发 self_ref（必须在 submit 之前）
            self._maybe_send_self_ref(seg0)
            self.tts.submit(txt0, seg=seg0,
                            lang=lang0,
                            # 🔴🔴🔳 APP-039/040：**按句绑定音色**
                            #   ⚠️ APP-086(2)a：**提交时 `spk` 仍留空**
                            #   ⇒ worker 的晚到标签通道（`_spk_bind`）才有生效机会。
                            spk=spk0,
                            # 🔴🔴🔳 APP-042：**目标开播墙钟**
                            #   ⚠️ 查不到 ⇒ None ⇒ 服务端不下发加速参数。
                            target_play_at=tw0)
        return _do

    def _flush_tts_pending(self):
        """🔴🔴🔳 APP-113 §1：TTS 就绪 ⇒ **按 FIFO 补发**排队中的定稿译文。

        ⇒ 每次 `_pump_tts` 都调 ⇒ 就绪后**第一拍**就补发。
        ⚠️ **不丢句**：队列里的句子一句都不跳（**只有 TTS worker 明确失败/退出**
        才清空 ⇒ APP-114 §2.1）。
        """
        try:
            q = getattr(self, '_tts_pending_q', None)
            if q is None or self.tts is None:
                return
            ready = self._tts_ready_for_speech()
            try:
                _lag = self.tts.stats().get('lag_s')
            except Exception:
                _lag = None
            # 🔴🔴🔳 **积压清空口径**：用 service 的**顶层 `play_lag_s`**
            #   （＝上一句的**实际开播滞后**，worker 回报）
            #   + **`n_played`**（已播句数）⇒ 两道闸一起判「积压已清空」。
            #   ⚠️ **不用 `lag_s`**（未播音频时长）⇒ 刚开始合成时恒为 0
            #     ⇒ 会**假报「已清空」**。
            _play_lag = None
            _n_played = None
            try:
                _ts = self.tts.stats()
                _play_lag = _ts.get('play_lag_s')
                _n_played = _ts.get('n_played')
            except Exception:
                pass
            q.poll(ready, lag_s=_lag, play_lag_s=_play_lag, n_played=_n_played)
            if not ready:
                return
            items = q.take_ready()
            if not items:
                return
            self._ui_log('[TTS] 语音模型就绪 ⇒ 补发积压的 %d 句（APP-113 §1）'
                         % len(items))
            for _t, _fn, _meta in items:
                try:
                    _fn()
                except Exception as e:
                    self._ui_log('[TTS] 补发失败（忽略）：%r' % (e,))
        except Exception as e:
            try:
                self._ui_log('[TTS] 排队补发异常（忽略）：%r' % (e,))
            except Exception:
                pass

    def _tts_ready_for_speech(self) -> bool:
        """🔴🔴🔳 APP-069④ / APP-070② A：TTS **是否可以开始配音**了。

        ⇒ `state == 'ready'` 才算就绪（`loading` / `idle` / `error` 都不算）
        ⇒ 未就绪时**不排队**（见提交点）⇒ 编译完成只念**新**句子。
        """
        try:
            return getattr(self.tts, 'state', '') == 'ready'
        except Exception:
            return False

    def _fill_tts_strip(self):
        """语音区：设备 / 音色模式 / 输出设备 / 就绪状态 / 语速 / 滞后 / 排队。

        🔴 **优先级口径**：APP-048 列的顺序是「设备 / 音色模式 / 输出设备 /
        就绪状态 / 语速倍率 / 语音滞后 / 排队句数」，
        但**用户最关心的是「有没有出声、落后多少」**
        ⇒ 优先级按「可见性」排：状态 > 设备 > 滞后 > 语速 > 排队 > 音色 > 输出
        （音色 / 输出设备在**控件下拉里已经能看到** ⇒ 放最后，宽度不够先隐藏）。
        """
        st = self._strip_tts['status']
        tts = self.tts
        voice = self.var_tts_voice.get() if hasattr(self, 'var_tts_voice') else '—'
        st.set('voice', '音色', voice, priority=6)
        st.set('out', '输出', self.var_tts_out.get() if hasattr(self, 'var_tts_out') else '—',
               priority=7)
        if tts is None:
            st.set('state', '状态',
                   '已关闭' if not self.var_tts_on.get() else '未就绪',
                   priority=1, level='warn' if self.var_tts_on.get() else 'ok')
            st.set('dev', '设备', '—', priority=2)
            st.set('speed', '语速', '—', priority=4)
            st.set('lag', '滞后', '—', priority=3)
            st.set('queue', '排队', '—', priority=5)
            return
        try:
            ts = tts.stats()
        except Exception:
            ts = {}
        st.set('dev', '设备', ts.get('device') or '—', priority=2)
        state = ts.get('state') or '—'
        if state == 'error':
            st.set('state', '状态', '失败', priority=1, level='error',
                   tip=ts.get('last_error') or '详见会话日志')
        elif state == 'ready':
            st.set('state', '状态', '就绪', priority=1)
        elif state == 'loading':
            _waited_app167 = time.monotonic() - getattr(
                self, '_tts_loading_since', time.monotonic())
            # 🔴🔴🔴 APP-170 §3：状态条也不再对暖启动谎报「首次编译」。
            _cache_ready_app167 = _compile_cache_present_safe(tts)
            if _waited_app167 - getattr(self, '_tts_hint_last', -30.0) >= 30.0:
                self._tts_hint_last = _waited_app167
                if _cache_ready_app167 is False:
                    self._ui_log('[TTS] 首次运行编译模型进行中：已等待 %.0f s'
                                 '（APP-167 §2）' % _waited_app167)
                else:
                    self._ui_log('[TTS] 正在加载模型：已等待 %.0f s'
                                 '（APP-170 §3）' % _waited_app167)
            # 🔴🔴🔳 APP-069④ / APP-070② A：**首次准备进度**
            #   reviewer 原文：「在 GUI 上显示『语音模型首次准备中 xx%
            #   （约 20 分钟，仅首次）』」
            #   ⇒ 组件名 / 已完成 / 总数 / 预计剩余 全部来自 worker 的遥测。
            _pg = self._tts_prepare_progress(ts)
            if _cache_ready_app167 is False:
                _tip_app167 = ('首次运行需要编译模型，预计需要数分钟；'
                               '已等待 %.0f s（仅首次）' % _waited_app167)
            else:
                _tip_app167 = ('正在加载模型（编译缓存已存在）；'
                               '已等待 %.0f s（APP-170 §3）' % _waited_app167)
            st.set('state', '状态',
                   ('首次准备中 %d%%' % _pg['pct']) if _pg.get('pct') is not None
                   else '首次准备中',
                   priority=1, level='warn',
                   tip=_tip_app167
                        + ('\n当前组件：%s' % _pg['component']
                           if _pg.get('component') else ''))
        else:
            st.set('state', '状态', state, priority=1, level='warn')
        st.set('speed', '语速',
               ('%.2f×' % float(ts.get('cur_speed'))) if ts.get('cur_speed') else '—',
               priority=4)
        lag = ts.get('lag_s')
        st.set('lag', '滞后', ('%.1f s' % lag) if lag is not None else '—',
               priority=3,
               level=('warn' if (lag is not None and lag > 5) else 'ok'))
        # 排队句数（未下发的队列 + 在途）
        try:
            n_q = len(tts.pending) + len(getattr(tts, '_queue', []) or [])
        except Exception:
            n_q = 0
        # 🔴🔴🔳 APP-113 §1：**就绪前排队**句数 + **溢出丢弃**计数（GUI 明示）
        _qtxt = str(n_q)
        try:
            _qst = self._tts_pending_q.stats()
            if _qst.get('n_queued_before_ready'):
                n_q = n_q + int(_qst.get('n_pending') or 0)
                # 🔴 APP-114 §2.1：唯一允许丢弃的路径 = worker 失败/退出
                _qtxt = '%d（就绪前排队 %d / worker失败丢弃 %d）' % (
                    n_q, _qst.get('n_queued_before_ready') or 0,
                    _qst.get('n_drop_worker_failed') or 0)
        except Exception:
            pass
        st.set('queue', '排队', _qtxt, priority=5)
        # 🔴🔴🔳 **APP-119 §2：NPU 共用的性能提示**（**只提示、不禁止**）
        #   reviewer 原文：「最多保留一条不阻塞的性能提示，放在相关模块的
        #   状态条上。**不要把全局状态灯加回来。**」
        #   ⇒ 挂在**语音输出（TTS）状态条**上（合成变慢影响的是 TTS）
        #   ⇒ **不碰**顶部总状态灯（APP-117 的全局状态灯不回来）。
        try:
            _npu_note = self._npu_conflict_note()
        except Exception:
            _npu_note = ''
        if _npu_note:
            st.set('npu', 'NPU 共用', '语音可能卡顿', priority=2,
                   level='warn', tip=_npu_note)
        else:
            st.clear('npu')

    def _update_strips(self):
        """刷新三分区状态条 + 顶部总状态灯 + 会话计时。

        🔴 APP-048「数值定时刷新（≤ 1 Hz）」⇒ **本方法按 1 Hz 调用**
        （`_poll` 是 80 ms ⇒ 这里自己节流）。
        """
        now = time.time()
        last = getattr(self, '_strip_last', 0.0)
        if now - last < 1.0:
            return
        self._strip_last = now
        try:
            self._fill_asr_strip()
            self._fill_mt_strip()
            self._fill_tts_strip()
            # 1280×720 / 1080 宽下按**分区实际宽度**裁剪（次要字段先隐藏）
            #   ⚠️ 不能用整窗宽度：那会让语音区（字段最多）变成一条长文本
            #     ⇒ 违背 APP-048「每个区域用一行**紧凑**的状态条」。
            #   ⇒ 上限 = 分区宽度，且**再封顶**（避免超宽屏下无限拉长）。
            # 🔴🔴🔴 APP-061⑥：把三个分区的**说明行全文**并进状态条 tooltip
            for s, note_var in ((self._strip_asr, getattr(self, 'var_asr_note', None)),
                                (self._strip_mt, getattr(self, 'var_mt_note', None)),
                                (self._strip_tts, getattr(self, 'var_tts_note', None))):
                try:
                    fw = s['frame'].winfo_width()
                except Exception:
                    fw = 0
                if fw <= 0:
                    fw = max(320, self.root.winfo_width() - 60)
                # 🔴 紧凑上限：约 108 个字符（≈ 810 px @ 7.5 px/char）
                #   ⇒ 超出的次要字段按优先级从最次要的一端丢弃。
                try:
                    _extra = note_var.get() if note_var is not None else ''
                except Exception:
                    _extra = ''
                self._strip_update(s, max_px=min(fw, 810), extra_tip=_extra)
            # 🔴🔴🔴 **APP-117**：顶部总状态灯**已从界面去掉** ⇒ 这里**不再**
            #   更新按钮文字/颜色（按钮不存在 ⇒ 写了也看不见）。
            #   ⇒ 只保留**内部汇总状态**（供 `_global_status_summary()` 用），
            #     **各模块自己的状态条照常刷新**（上面的 `_strip_update` 三条
            #     已在同一个 try 里）⇒ 错误可见性不受影响。
            levels = [s['status'].level() for s in
                      (self._strip_asr, self._strip_mt, self._strip_tts)]
            if 'error' in levels:
                self._global_light.set('✖ 有模块异常')
                self._global_light_color = '#c0392b'
            elif 'warn' in levels:
                self._global_light.set('▲ 有模块待处理')
                self._global_light_color = '#b26a00'
            else:
                self._global_light.set('● 全部就绪')
                self._global_light_color = '#2e7d32'
        except Exception as e:
            self._ui_log(f'[strip] 状态条刷新失败：{type(e).__name__}: {e}')
        # 会话计时（全局）
        try:
            t0 = getattr(self, '_session_wall0', None)
            if t0:
                el = int(time.time() - t0)
                self._session_elapsed.set('%02d:%02d' % (el // 60, el % 60))
            else:
                self._session_elapsed.set('00:00')
        except Exception:
            pass

    def _apply_global_light_style(self):
        """🔴🔴🔴 **APP-117：总状态灯按钮已从界面去掉 ⇒ 本方法变成空操作。**

        🔴 **保留函数**（不删）⇒ ① 既有引用（`app238` 等诊断脚本用
          `getattr(app, 'btn_global_light', None)` 量像素）**不会 AttributeError**；
          ② 将来若要恢复按钮，只需重建控件即可。

        ⚠️ **原实现**（APP-048/067）：`ttk.Button.configure(foreground=…)` 会抛
          `TclError: unknown option "-foreground"`（ttk 不支持前景色）
          ⇒ 正确做法是改 **Button 的 ttk.Style**。该知识保留在下面的注释里。
        """
        btn = getattr(self, 'btn_global_light', None)
        if btn is None:
            # 🔴 APP-117：按钮不存在（界面已去掉总状态灯）⇒ 什么都不做。
            return False
        color = getattr(self, '_global_light_color', '#2e7d32')
        name = 'AppLight.' + color.lstrip('#')
        try:
            from tkinter import ttk
            style = ttk.Style(self.root)
            try:
                style.configure(name, foreground=color)
            except Exception:
                # 某些主题不支持改 foreground ⇒ 退到 background
                style.configure(name, background=color)
            btn.configure(style=name)
        except Exception:
            pass
        return True

    def _fit_status_light_width(self):
        """🔴🔴🔳 APP-067 ④：按**像素**量出总状态灯按钮的宽度（不裁字）。

        ## 根因（实测，不是猜测）
        `ttk.Button(width=N)` 的 N 是**字符单位**（≈ `font.measure('0')`）
        ⇒ 旧代码写 `width=18` ⇒ **只够 18 个半角字符**
        ⇒ 而「▲ 有模块待处理」= 1 符号 + 空格 + **5 个全角汉字**
        ⇒ 实测需要 **88 px**（100 %）／**131 px**（150 %）
        ⇒ `width=18` 在 100 % 就已经**裁字**（实测截图），
           在 150 % 裁得更狠 ⇒ **改大到 18 也没用**（那仍是 18 个单位）。

        ## 做法（**测量 + 换算 + 回读校正** ⇒ 不靠估算）
        1. `font.measure()` 量出最长候选文案的**像素宽** `need_px`；
        2. 单位字符像素宽 `unit = font.measure('0')`；
        3. `width_chars = ceil((need_px + 12) / unit)`（12 px = 边框 + 内边距）；
        4. 🔴🔴 **回读真实像素宽**（`winfo_width()`）⇒ 仍不够就 **+1 个单位**
           再试（最多 8 轮）⇒ **实测 Tk 的单位宽与 `measure('0')` 有 1 px 级偏差**
           ⇒ **纯换算会差一点 ⇒ 仍然裁字**。
        5. 量不到（无 GUI root / 异常）⇒ 保持原宽度（不打断启动）。

        🔴 **必须在控件 pack 之后调用**（`winfo_width()` 要控件已布局才有值）。
        """
        try:
            import tkinter.font as tkfont
            btn = getattr(self, 'btn_global_light', None)
            if btn is None:
                return False
            # 🔴 所有可能出现在按钮上的文案（哪个最长就按哪个定宽）
            candidates = ('⚪ 就绪', '✖ 有模块异常', '▲ 有模块待处理',
                          '● 全部就绪')
            # 🔴 用按钮**实际**用的字体（ttk 默认主题字体）
            try:
                fname = btn.cget('font') or 'TkDefaultFont'
                font = tkfont.nametofont(str(fname), root=self.root)
            except Exception:
                font = tkfont.nametofont('TkDefaultFont', root=self.root)
            unit = font.measure('0') or 8
            need_px = max(font.measure(s) for s in candidates)
            # +12 px（边框 + 内边距）再向上取整
            width_chars = max(8, int(-(-(need_px + 12) // unit)))
            for _ in range(8):
                btn.configure(width=width_chars)
                try:
                    self.root.update_idletasks()
                    actual = btn.winfo_width()
                except Exception:
                    actual = 0
                if actual and actual >= need_px:
                    return True
                width_chars += 1
            return True
        except Exception:
            return False

    def _global_status_summary(self) -> str:
        """🔴🔴🔴 **APP-117**：三区状态的**纯文本**汇总（**不弹窗、不进界面**）。

        🔴 用途：总状态灯按钮与它的「模块状态」弹窗**已从界面去掉**
          （用户 11-20 要求）⇒ 汇总逻辑**保留为内部函数**
          （reviewer 明示：「汇总逻辑如被别处引用，可保留为内部函数，
          但界面不再出现」）。
        ⇒ 本方法**只被** `_show_global_status()` 调用（后者也不再弹窗），
          供将来（诊断脚本 / 日志）使用。
        """
        lines = []
        for s in (self._strip_asr, self._strip_mt, self._strip_tts):
            name = {'asr': 'ASR 识别', 'mt': '翻译', 'tts': '语音输出'}.get(s['key'], s['key'])
            lines.append('【%s】%s' % (name, s['_last_text'] or '—'))
            for k, f in s['status'].snapshot().items():
                if f['tip']:
                    lines.append('    · %s %s —— %s' % (f['label'], f['value'], f['tip']))
        return '\n'.join(lines)

    def _show_global_status(self):
        """🔴🔴🔴 **APP-117：不再弹窗**（原实现用 `messagebox.showinfo`）。

        🔴 **为什么改**：用户 11-20 要求「窗口顶部的总状态灯按钮（`btn_global_light`
          …，点击弹「模块状态」窗口 `_show_global_status`）**一起从界面去掉**」
          ⇒ 弹窗入口必须消失。

        ⚠️ **函数名保留**（不删）⇒ `app165` 的 B4 判据
          （`'_show_global_status' in funcs`）**仍然成立**；
          且 `app238` 等诊断脚本用 `getattr(app, 'btn_global_light', None)`
          ⇒ **不会** AttributeError。

        🔴 **报错可见性**：本函数**不再**是错误的唯一出口 ——
          ① 各模块自己的状态条（ASR / 翻译 / 语音）**照常显示**警告与错误；
          ② 顶部状态行 `self.var_status` **照常显示**全局消息
          （APP-116 §1 的「无法打开所选输出设备 ⇒ 已改用系统默认」
          就走这条路：`tts_service` 的 `out_device` 回执 ⇒ `on_log`
          ⇒ `_ui_log` ⇒ `var_status`）。
        """
        try:
            text = self._global_status_summary()
        except Exception:
            text = ' | '.join(
                s['_last_text'] or '' for s in
                (self._strip_asr, self._strip_mt, self._strip_tts))
        # 🔴 **不弹 messagebox** ⇒ 只把它写进**会话日志**（可事后复盘）。
        # 🔴🔴🔳 **刻意不走 `_ui_log`**（那会把整段汇总写进顶部状态行
        #   `var_status` ⇒ **把「无法打开所选输出设备 ⇒ 已改用系统默认」
        #   这类真错误挤掉** ⇒ 反而破坏 APP-117 的「报错仍可见」硬要求）
        #   ⇒ 直接用 `append_session_log`（只落盘，不上屏）。
        try:
            from tts_service import append_session_log
            append_session_log('[status] 模块状态汇总：%s' % text)
        except Exception:
            pass
        return text

    def _poll(self):
        self._drain_ui_log()          # 后台线程的日志统一在这里上屏
        self._track_mt_state()
        self._track_tts_state()
        self._track_clone_state()
        # 🔴🔴🔴 APP-061③(a)：**每 30 s 一行会话遥测**
        #   （reviewer 原文：`asr_rtf / asr_backlog_s / mt_lat_p50 /
        #     tts_synth_rtf / uf_in_sentence_ms`）
        self._log_telemetry_30s()
        # 🔴🔴🔴 APP-041：启动流程的 TTS 初始化在此**轮询**触发
        #   （ASR 就绪 + MT 就绪/失败之后 ⇒ 起 TTS；**只调用一次**）
        self._maybe_startup_tts()
        self._pump_tts()              # ← 把定稿译文提交给 TTS（GUI 侧链路）
        # 🔴🔴🔴 APP-039/040：**给新 spk 取样 + 登记音色**
        #   ⇒ 只在有新 spk 时才做事（老 spk 直接用缓存）⇒ 声纹计算次数极少。
        self._pump_spk_voices()
        # 🔴🔴🔴 §100（断链 J）：**补晚到的说话人标签**
        #   ⇒ ASR 侧 `pending=True` 的段，标签**永远**不会自己到
        #     （实测：`on_spk_update` **没有任何调用方**）⇒ 这里重试。
        self._retry_spk_labels()
        s, e = self.session, self.engine
        if s:
            if s.error:
                err, s.error = s.error, None
                from tkinter import messagebox
                messagebox.showerror('识别出错', f'{type(err).__name__}: {err}')
            if s.src.err:
                err, s.src.err = s.src.err, None
                from tkinter import messagebox
                messagebox.showerror('音频采集失败', f'{type(err).__name__}: {err}')
            partial = e.cur_text if (e and s.running) else ''
            if partial and self.mt.active:
                # C-100③：把 ASR 积压传进去，拥塞时自动暂停草稿（定稿翻译不受影响）
                self.mt.maybe_draft(partial[-160:], asr_backlog=s.backlog_s)
            self._render(partial)
            lv = s.src.level
            bars = min(12, int(lv / 0.03 * 12))
            # 🔴 APP-048：ASR 的 RTF / 出字延迟**搬进 ASR 分区的状态条**
            #   ⇒ 这里不再拼接（顶部只留全局信息）。
            backlog = s.backlog_s
            self._max_backlog = max(getattr(self, '_max_backlog', 0.0), backlog)
            # 🔴🔴 APP-048：顶部**只留全局信息**（电平 / 音频时长 / 采集源 / 积压）。
            #    ASR / 翻译 / 语音 的状态**各自在自己的分区**（见 `_update_strips`）。
            self.var_meter.set(
                f'电平 {"█" * bars}{"░" * (12 - bars)}  音频 {s.audio_s:6.1f}s  '
                f'来源 {self._src_label.get(self._cur_source_key(), "?")}'
                f'/{s.src.name_used or "—"}  积压 {backlog:.1f}s')
            self.lbl_meter.configure(foreground='#c0392b' if backlog > 2.0 else '#333')
            if not s.running and self.btn.cget('text') == '■ 停止':
                self.btn.configure(text='▶ 开始')
                self.var_status.set('已停止')
        # 🔴🔴 APP-048：三分区状态条（**1 Hz 节流**，见 `_update_strips`）
        #    ⚠️ `_mt_meter()` / `_tts_meter()` **仍然被调用**
        #      （它们现在把补充字段写进各自分区，见 APP-048 注释）
        #      ⇒ 既有验收 `app103` 的 B11 判据（「`_poll` 里真的调用
        #        `_tts_meter()`」）继续成立 ⇒ 不破坏既有回归。
        self._mt_meter()
        self._tts_meter()
        self._update_strips()
        if self.args.selftest and s and (s.audio_s >= self.args.selftest or not s.running):
            self._selftest_done()
            return
        self.root.after(self.POLL_MS, self._poll)

    def _log_telemetry_30s(self):
        """🔴🔴🔴 APP-061③(a)：**每 30 s 打一行会话遥测**。

        reviewer 原文：「GUI 会话日志每 30 s 打一行
        `asr_rtf / asr_backlog_s / mt_lat_p50 / tts_synth_rtf / uf_in_sentence_ms`」

        🔴 **为什么必须有**：用户报「卡顿」时**没有任何数字**⇒ 无法判断
          是「合成慢」「ASR 积压」「翻译慢」还是「播放缓冲欠载」
          ⇒ APP-061③ 的根因分析只能靠翻散文日志（reviewer 实测就是这么做的）。
        ⇒ 这一行是**机器可算**的（每行一个 `key=value` 对）⇒
          验收脚本可直接正则提取。

        ⚠️ **口径**：
          - `asr_rtf` = ASR 引擎的实时 RTF（`self.engine.rtf`）
          - `asr_backlog_s` = ASR 侧积压（秒）
          - `mt_lat_p50` = 翻译延迟中位数（ms，取自 translator 的 `lats`）
          - `tts_synth_rtf` = 上一句的合成 RTF（`synth_rtf`）
          - `uf_in_sentence_ms` = **本会话句内欠载累计**（ms）
            （**不是**本句 ⇒ 累计值才看得出趋势）
        """
        now = time.time()
        last = getattr(self, '_tel30_last', 0.0)
        if now - last < 30.0:
            return
        # 🔴 第一次调用只记时间点，不打行（避免刚启动就一行「—」）
        if last <= 0.0:
            self._tel30_last = now
            return
        self._tel30_last = now
        try:
            e = getattr(self, 'engine', None)
            asr_rtf = getattr(e, 'rtf', None) if e is not None else None
        except Exception:
            asr_rtf = None
        try:
            s = getattr(self, 'session', None)
            backlog = float(s.backlog_s) if s is not None else None
        except Exception:
            backlog = None
        try:
            lats = list(getattr(self.mt, 'lats', []) or [])
            mt_p50 = (sorted(lats)[len(lats) // 2] if lats else None)
        except Exception:
            mt_p50 = None
        tts_rtf = None
        uf_ms = None
        uf_idle = None
        n_sent = None
        n_zero = None
        try:
            ts = self.tts.stats() if getattr(self, 'tts', None) is not None else {}
            tel = ts.get('last_telemetry') or {}
            tts_rtf = tel.get('synth_rtf')
            uf_ms = ts.get('uf_in_sentence_ms_total')
            uf_idle = ts.get('uf_idle_ms_total')
            n_sent = ts.get('n_sent_tel')
            n_zero = ts.get('n_sent_uf_zero')
        except Exception:
            pass
        self._ui_log(
            '[遥测 30s] asr_rtf=%s asr_backlog_s=%s mt_lat_p50=%s '
            'tts_synth_rtf=%s uf_in_sentence_ms=%s uf_idle_ms=%s '
            'n_sent=%s n_sent_uf_zero=%s'
            % (_fmt_num(asr_rtf, 3), _fmt_num(backlog, 1), _fmt_num(mt_p50, 0),
               _fmt_num(tts_rtf, 3), _fmt_num(uf_ms, 0), _fmt_num(uf_idle, 0),
               _fmt_num(n_sent, 0), _fmt_num(n_zero, 0)))

    # 🔴🔴🔳 **APP-119 §2（2026-11-20）：以下两个方法已整体删除** ——
    #   * ``_sync_mt_combo_to_gpu0()``   —— 把翻译下拉强行指回 GPU.0
    #   * ``_enforce_no_npu_conflict()`` —— 「MT 与 TTS 同在 NPU ⇒
    #     自动把 MT 挪到 GPU.0 ＋ 写配置 ＋ 弹模态框」
    #   reviewer 原文：「**删掉**『MT 和 TTS 不能同时放在 NPU ⇒ 自动把
    #     MT 挪到 GPU.0』这条强制规则，不再自动改用户的选择。」
    #   ⇒ 现在：**用户选什么就用什么**；共用 NPU 只在**语音输出状态条**
    #     上留一条**不阻塞**的性能提示（`_npu_conflict_note()`）。
    #   ⚠️ **不得**因此把 APP-117 的**全局状态灯**加回来。

    def _warn_asr_mt_same_gpu(self, origin: str = ''):
        """🔴🔴🔳 **APP-105 §7：ASR 与 MT 同在 GPU 时**只记一行日志**。

        **历史（APP-098 二.4）**：当时 MiniMVP 的出厂默认是 ASR=NPU ⇒ 这条
        提示只在用户**手动**把两个都放 GPU 时出现 ⇒ reviewer 当时的口径是
        「给提示，建议 ASR 放 NPU，**不要偷偷改用户选的设备**」。

        **现在（APP-105 §7，用户 2026-11-12 14:30 决定）**：MiniMVP 的
        **出厂默认就是 ASR GPU.0 + MT GPU.0 + TTS NPU** ⇒
        ① 继续弹「⚠️ 会 CL_OUT_OF_RESOURCES ⇒ 建议把 ASR 放 NPU」
           ⇒ **每次启动都出现**、**与出厂默认自相矛盾** ⇒ 误导人；
        ② 「旧解码器长时间运行崩溃」是**旧解码器**的事；MiniMVP
           现在用 **stateful（KV cache）解码器**，负载约为旧解码器的 1/3。
        ⇒ MiniMVP 现在**只记一行日志**（**不再覆盖**状态栏 / MT 说明区）：

            ASR 与 MT 同在 GPU.0（stateful 解码器负载约为旧解码器的 1/3）

        ⚠️ **完整版（v2.x）不变**：它仍用**旧解码器** ⇒ 保留原来的告警文案
        与状态栏显示（reviewer 只要求改 MiniMVP）。
        ⚠️ **只提示、不改设备**的老规矩**不变**（APP-098 二.4；
           APP-062 D4 那条「MT/TTS 互斥自动改设备」已由 **APP-119 §2 删除**
           ⇒ 本函数本来就是「只提示」，**不受影响**）。
        """
        try:
            dev = dict(getattr(self, '_dev_choices', {}) or {})
        except Exception:
            dev = {}
        asr_dev = str(dev.get('asr') or '').upper()
        mt_dev = str(dev.get('mt') or '').upper()
        if 'GPU' not in asr_dev or 'GPU' not in mt_dev:
            return False
        try:
            # 🔴🔴🔳 APP-108 §2：Special MVP 也是 **stateful** 解码器 ⇒
            #   旧文案「会 CL_OUT_OF_RESOURCES ⇒ 建议把 ASR 放 NPU」
            #   对它**同样不成立** ⇒ 判据改成「本包是否 stateful」。
            stateful = device_config.uses_stateful_asr_decoder()
        except Exception:
            stateful = False
        if stateful:
            msg = ('ASR 与 MT 同在 %s（stateful 解码器负载约为旧解码器的 1/3）'
                   % asr_dev)
        else:
            msg = ('⚠️ ASR 与 MT 都放在 %s ⇒ 长时间运行可能报 '
                   'CL_OUT_OF_RESOURCES（GPU 资源耗尽）。'
                   '建议把 ASR 放 NPU。' % asr_dev)
        if origin:
            msg += '（来源：%s）' % origin
        try:
            self._ui_log('[device] %s' % msg)
        except Exception:
            pass
        if not stateful:
            try:
                self.var_status.set(msg)
            except Exception:
                pass
            try:
                self.var_mt_note.set(msg)
            except Exception:
                pass
        return True

    def _npu_conflict_note(self):
        """🔴🔴🔳 **APP-119 §2：NPU 共用的「性能提示」**（MT / ASR 与 TTS 同在 NPU）。

        🔴 **实测依据**（reviewer APP-061③ 的 A/B 表）：
          - 21:21–21:22（ASR GPU.0 + **MT NPU** + TTS NPU）：合成墙钟/音频 = **1.31**
          - 21:25–21:31（ASR+MT GPU.0 + TTS NPU）：**1.05 / 1.00**
          ⇒ MT 与 TTS 同在 NPU ⇒ 合成慢 **25–30 %**（**确定**）。

        🔴🔴🔳 **APP-119 §2 的口径**（reviewer 2026-11-20）：
          「**最多保留一条不阻塞的性能提示**，放在**相关模块**的状态条上。
            **不要把全局状态灯加回来。**」
          ⇒ 本函数**只产出提示文案**：
            ① **不禁止**、**不改设备**、**不弹框**；
            ② 消费方 = **语音输出（TTS）状态条**（`_fill_tts_strip`）
               ⇒ **不是**顶部总状态灯（APP-117 的全局状态灯**不得**回来）；
            ③ 若组合真失败（编译失败 / NPU OOM）⇒ 由各模块**显式报错**
               （`tts.stats()['last_error']` / `mt.err`）＋ 写日志
               ⇒ **绝不静默换设备**。
        """

        try:
            dev = dict(getattr(self, '_dev_choices', {}) or {})
        except Exception:
            dev = {}
        tts_dev = str(dev.get('tts') or '').upper()
        if 'NPU' not in tts_dev:
            return ''
        others = []
        for k in ('mt', 'asr'):
            d = str(dev.get(k) or '').upper()
            if 'NPU' in d:
                others.append(k.upper())
        if not others:
            return ''
        return ('NPU 共用：%s 与 TTS 同在 NPU ⇒ 合成变慢 25–30 %% ⇒ 语音可能卡顿'
                % '、'.join(others))

    def _track_clone_state(self):
        """🔴🔴🔴 APP-027⑤：刷新「**当前实际使用的音色**」标签。

        🔴 **为什么每帧都刷**：克隆是**异步**的（会话线程采集 → 发 worker
          → worker 算 embedding → 回 `clone` 事件）
          ⇒ 用户会在任意时刻看到「预设 A → 克隆」的切换
          ⇒ 标签必须跟着 worker 的**真实回报**走
          ⇒ **绝不**根据「用户选了什么」来显示。
        """
        try:
            # 🔴🔴 APP-039：**音色 + 本句说话人**一起显示
            #   （reviewer 明文：「GUI 上显示每句实际用的是哪个 spk 和哪个音色」）
            # 🔴🔴🔳 APP-069⑤ 清理项 4：说话人那半为空 ⇒ **只显示音色**
            #   （不出现「音色 · 说话人：—（未标注）」）
            _spk_lbl = self._spk_now_label()
            if _spk_lbl:
                label = '%s · %s' % (self._clone_voice_label(), _spk_lbl)
            else:
                label = self._clone_voice_label()
        except Exception:
            return
        if label != getattr(self, '_clone_label_last', None):
            self._clone_label_last = label
            try:
                self.var_tts_voice_now.set(label)
            except Exception:
                pass

    def _track_mt_state(self):
        """记录翻译状态的进入时刻（用于「加载中…已等 N 秒」提示）。"""
        st = self.mt.state
        if st != getattr(self, '_mt_last_state', None):
            self._mt_last_state = st
            if st == 'loading':
                self._mt_load_since = time.perf_counter()
            elif st == 'error':
                # 加载失败要写进日志 —— 状态栏那一行放不下完整堆栈，
                # 用户报问题时需要这份信息。
                self._ui_log(f'mt load failed: {self.mt.err!r}')
        # 失败时亮出重试按钮；加载中禁用
        try:
            self.btn_mt_retry.configure(
                state='normal' if (st == 'error' and self.mt.active) else 'disabled')
        except Exception:
            pass

    def _track_tts_state(self):
        """🔴🔴 **监视 TTS worker 状态**（2026-10-25 补）。

        🔴 **为什么必须有**：
           旧实现**完全不监视** TTS ⇒ worker 加载失败（模型编译失败 /
           设备不支持 / 播放设备打不开）时，
           - 语音分区的说明行**永远停在「启动中…」**，
           - 状态栏也**没有任何提示**，
           - 而字幕与翻译**照常工作** ⇒ 用户看到的现象就是
             「**语音输出无法工作**」但**界面上一个字的报错都没有**。

           ⚠️ 这正是本次用户反馈「语音输出，提示本机 OV 未安装 Cuda plugin.
           语音输出无法工作」时**最难受的部分**：只有一句静态提示，
           没有任何「到底为什么不行」的现场信息。

        ⇒ 现在：状态变化时**立刻**在语音分区的说明行 + 状态栏显示，
          并把完整错误写进日志（`_ui_log`）。
        """
        tts = getattr(self, 'tts', None)
        if tts is None:
            return
        st = getattr(tts, 'state', None)
        if st == getattr(self, '_tts_last_state', None):
            return
        self._tts_last_state = st
        if st == 'loading':
            self._tts_loading_since = time.monotonic()
            self._tts_hint_last = -30.0
            # 🔴🔴🔴 APP-170 §3：按编译缓存状态决定措辞 ⇒ 暖启动不误报。
            _cached = _compile_cache_present_safe(tts)
            if _cached is False:
                self._ui_log('[TTS] 首次运行需要编译模型，预计需要数分钟；'
                             '已等待 0 s（APP-167 §2）')
                _note = ('加载中… 设备 %s · 精度 %s'
                         '（首次运行需要编译模型，预计需要数分钟，已等待 0 s）'
                         % (tts.device, tts.precision))
            else:
                self._ui_log('[TTS] 正在加载模型（编译缓存已存在）（APP-170 §3）')
                _note = ('加载中… 设备 %s · 精度 %s（正在加载模型）'
                         % (tts.device, tts.precision))
            self.var_tts_note.set(_note)
        elif st == 'ready':
            self.var_tts_note.set(
                f'已就绪 设备 {tts.device} · 精度 {tts.precision} · 音色 {tts.voice}')
        elif st == 'error':
            # 🔴🔴🔴 APP-025③：错误提示**要让用户看得懂、能处理**。
            #   旧实现 `str(err).split('(')[0]` 会把关键的英文细节
            #   （`rc=3221226505` / `No module named 'babelvox'`）截掉，
            #   剩下的只有「TTS worker 退出」⇒ 用户只知道「坏了」，
            #   不知道为什么、更不知道怎么办（用户 09:06 原话）。
            #   ⇒ 现在：① 把 rc/原始异常**翻译成人话**；② **指向落盘日志路径**。
            raw = getattr(tts, 'err', '') or ''
            brief = describe_tts_failure(raw)
            log_path = (getattr(tts, 'last_error_path', None)
                        or os.path.join(_tts_log_dir(), 'tts_worker_error.log'))
            self.var_tts_note.set(
                f'🔴 语音输出不可用：{brief}\n详细信息见日志：{log_path}')
            self.var_status.set('语音输出加载失败（不影响字幕与翻译）')
            self._ui_log(f'[tts] worker error: {raw!r}')
            # 🔴🔴🔳 APP-114 §2.1：worker **明确失败/退出** ⇒ 清空排队句
            #   （**唯一**允许丢弃排队句的路径；计数 + GUI 明示）
            try:
                _q = getattr(self, '_tts_pending_q', None)
                if _q is not None:
                    _q.clear_on_worker_failure(raw or 'worker error')
            except Exception:
                pass

    def _retry_mt(self):
        """重新加载翻译模型（上次失败后用）。"""
        tgt = self._cur_mt_target()
        if tgt == 'off':
            self.var_status.set('请先选择翻译目标语言')
            return
        self._ui_log(f'retry mt target={tgt} engine={self.mt.engine_key} device={self.mt.device}')
        # set_target 里只有在工作线程**已死**时才会重启；这里强制重启一次，
        # 覆盖「线程还活着但卡住」的情况。
        self.mt.restart()
        self.var_status.set('正在重新加载翻译模型…')

    def _mt_meter(self):
        """**翻译分区**的状态补充字段（加载中 / 失败 / 延迟中位 + 积压）。

        🔴🔴🔴 APP-048：**不再拼进顶部那条长文本**
          ⇒ 现在：写进**翻译分区自己的状态条**（`_strip_mt`）。
          ⚠️ 方法名与返回类型保持不变（既有验收脚本依赖）。
        """
        mt = self.mt
        if not mt.active:
            return ''
        # 🔴🔴 APP-048：先写进翻译分区的状态条（次要字段，宽度不够先隐藏）
        try:
            sst = self._strip_mt['status']
            sst.set('pending', '积压', str(mt.summary().get('pending', 0)),
                    priority=5)
        except Exception:
            pass
        if mt.state == 'loading':
            # 加载中要能看到「过了多久」—— 否则卡住了和正常编译长得一样，
            # 用户只能干等。首次编译（无缓存）要 30–60 秒，超过阈值就提示。
            waited = time.perf_counter() - getattr(self, '_mt_load_since', 0.0)
            hint = ''
            if waited > 90:
                hint = '（已等 %.0f s，若长时间无变化请看日志）' % waited
            elif waited > 30:
                hint = '（%.0f s，首次编译较慢）' % waited
            return f'  翻译 {mt.device} 加载中…{hint}'
        if mt.state == 'error':
            # 完整错误很长，状态栏放不下也不好看 —— 摘要 + 指向日志/重试按钮
            brief = str(mt.err or '').split('(')[0].strip() or '未知错误'
            return f'  翻译 失败（{brief}）· 详情见日志，可点「重试翻译」'
        s = mt.summary()
        lat = f'{s["lat_med"]:.0f}' if s['lat_med'] is not None else '—'
        return f'  翻译 {mt.device} 延迟中位 {lat} ms  翻译积压 {s["pending"]}'

    def _selftest_done(self):
        """自测：截一张屏幕图、写结果，然后退出（只在 --selftest 下使用）。"""
        out = self.args.selftest_out or os.path.join(APP_DIR, 'selftest')
        os.makedirs(out, exist_ok=True)
        switch_log = ''
        if getattr(self.args, 'selftest_mt_switch', None):
            switch_log = self._run_mt_switch_probe()
        try:
            from PIL import ImageGrab
            ImageGrab.grab().save(os.path.join(out, f'{self.engine_key}_screen.png'))
        except Exception as ex:
            open(os.path.join(out, 'screenshot_error.txt'), 'w').write(repr(ex))
        e = self.engine
        if self.mt.active:
            # C-099①：先把挂起的半句补翻，再等队列排空，否则最后半句会丢
            self.mt.flush(seg=len(self.blocks) - 1 if self.blocks else None)
            self.mt.wait_idle(30)          # 等最后一两句译文落地再截图
        mt = self.mt.summary() if self.mt.active else None
        open(os.path.join(out, f'{self.engine_key}_gui.txt'), 'w', encoding='utf-8').write(
            f'engine={self.engine_key} audio_s={self.session.audio_s:.1f} rtf={e.rtf:.3f} '
            f'lag_ms={e.stats.get("lag_ms")} segs={e.stats["segs"]} '
            f'max_backlog={getattr(self, "_max_backlog", 0.0):.2f}\n'
            f'translate={self.mt.target} mt_engine={self.mt.engine_key} '
            f'mt_device={self.mt.device} state={self.mt.state} mt={mt}\n'
            + (f'mt_switch: {switch_log}\n' if switch_log else '')
            + f'final:\n{self.final_text}\npartial:\n{e.cur_text}\n'
            f'--- 原文+译文 ---\n{self._save_text()}\n')
        self.quit()

    def _run_mt_switch_probe(self):
        """自测：切换翻译后端，验证切换后翻译仍在工作。

        这是回归测试 —— 曾有个 bug：_engine_ready 用 args.translate 启动快照，
        导致用户改过设置后，任何一次 ASR 后端切换都会把翻译重置成「关闭」。

        必须放到后台线程跑：TranslationService 的 on_log 走 root.after，
        主线程一旦 wait_idle 阻塞就跟它互锁（实测 GUI 直接无响应）。
        """
        lines = []
        probe = 'We are making good progress on this milestone.'
        keys = [k for k in MT_ENGINES if k != self.mt.engine_key][:2]
        # tk 变量只能在主线程读：先取好目标语言再进后台线程
        target = self._cur_mt_target()

        def work():
            lines.append(f'before: target={self.mt.target} engine={self.mt.engine_key} '
                         f'device={self.mt.device} state={self.mt.state}')
            if not self.mt.active:
                self.mt.set_target(target)                   # 启动时翻译是关的
                self.mt.wait_idle(180)
                lines.append(f'enabled: target={self.mt.target} state={self.mt.state} '
                             f'err={self.mt.err}')
            for key in keys:
                ok = self.mt.set_engine(key)
                self.mt.wait_idle(240)
                self.mt.submit(probe)
                self.mt.wait_idle(90)
                got = self.mt.get(probe)
                lines.append(f'switch->{key}: set={ok} device={self.mt.device} '
                             f'state={self.mt.state} n_done={self.mt.n_done} '
                             f'{"OK" if got else "FAIL(无译文)"} :: {got}')
        th = threading.Thread(target=work, daemon=True)
        th.start()
        th.join(timeout=600)                                  # 主线程不阻塞事件循环太久
        return ' | '.join(lines)


# ── CLI ────────────────────────────────────────────────────────────────
def _cli_source(args):
    """按命令行参数构造音源。

    ``--source`` 决定用哪一路：
      mic（默认） / system（系统声音回环） / file（音频文件）

    兼容旧用法：只给 ``--file`` 而不给 ``--source`` 时自动切到 file 模式。
    """
    kind = args.source
    if kind == 'file' and not args.file:
        raise SystemExit('--source file 需要配合 --file 指定音频文件')
    if kind == 'system' and not soundcard_available():
        raise SystemExit('系统声音模式需要 soundcard 包：'
                         'pip install soundcard（不需要 ffmpeg）')
    q = queue.Queue()
    if kind == 'system':
        return make_source('system', q, system_device=args.system_device)
    if kind == 'file':
        return make_source('file', q, file=args.file,
                           speed=args.speed, loop=args.loop)
    return make_source('mic', q, device=args.device)


def run_cli(args):
    asr_lang = None if (getattr(args, 'asr_lang', ASR_LANG_AUTO) or
                         ASR_LANG_AUTO) == ASR_LANG_AUTO else args.asr_lang
    # 🔴🔴🔴 **APP-027「争用定量」四臂对照**：TTS 的**取料来源**。
    #   `mt`（默认）= 朗读定稿译文（现有行为，逐字不变）；
    #   `asr`        = **直接朗读 ASR 原文**，**不经过 MT**。
    _tts_source = (getattr(args, 'tts_source', None) or 'mt')
    # 🔴🔴🔴 APP-054：**说话人旁路开关**（**默认关闭**）
    #   ⇒ v1.13 的阻断级回归：旁路**默认开着**且**同步阻塞 ASR 主循环**
    #     ⇒ reviewer A/B 实测：墙钟 838.5 s / 300 s 音频（积压 195.1 s）。
    #   ⇒ 现在**默认关闭** ⇒ 字幕/语音行为与 **v1.12 逐字一致**。
    #   ⇒ 要「字幕显示不同说话人」时显式 `--speaker on`。
    #   ⚠️ `--speaker` 不存在（老调用方）⇒ 保持**关闭**（fail-safe）。
    # 🔴🔴🔴 APP-063 ②（D2 补齐 (b)，2026-11-02）：
    #   **CLI 的 `--tts-voice follow_speaker` ⇒ 旁路自动打开**。
    #   reviewer 原文：「(b) CLI `--tts-voice follow_speaker` 时 `_spk_enabled`
    #     仍然只看 `--speaker`（L5850），D2 要求的"GUI 或 CLI"中 CLI 没有做。」
    #   ⇒ 现在：`_want_clone` **提前**算（供 `_spk_enabled` 用）
    #     ⇒ `--tts-voice follow_speaker` ⇒ `_spk_enabled=True`（**自动开旁路**）
    #     ⇒ 显式 `--speaker off` **不**覆盖它（克隆没有 spk 就没法用）。
    _clone_col = None
    _want_clone = (str(getattr(args, 'tts_voice', 'A') or 'A')
                   == 'follow_speaker')
    # 🔴🔴🔳 **APP-098 一.3：CLI 传 `follow_speaker` 而本包不提供克隆 ⇒ 回落 A + 打一行日志**。
    #   reviewer 原话：「CLI 传 follow_speaker 时回落到 A，并打一行日志。」
    #   🔴 **必须打日志**（不静默）⇒ 用户知道自己要的克隆没生效。
    if _want_clone and not package_profile.allow_clone_voice():
        _want_clone = False
        args.tts_voice = 'A'
        print('[TTS] 🔴 %s ⇒ `--tts-voice follow_speaker` 已回落「预设 A」'
              % package_profile.clone_voice_unavailable_reason(),
              file=sys.stderr, flush=True)
    _spk_enabled = (str(getattr(args, 'speaker', 'off') or 'off')
                    .strip().lower() == 'on')
    if _want_clone and not _spk_enabled:
        _spk_enabled = True
        print('[spk] 🔴 克隆（跟随说话人）需要说话人分离 '
              '⇒ 已自动打开说话人旁路（APP-062 D2 / APP-063 ②）',
              flush=True)
    # 🔴🔴🔳 **APP-113 §2：ASR 与 TTS「并行加载」**（只并行 CUDA 边车这一路）
    #   reviewer 原文：「现在 TTS 边车在 ASR 加载完之后才启动（app582：ASR 15.8 s，
    #     之后边车加载）。改为**启动时同时拉起 TTS 边车**（独立进程、CUDA，
    #     不和 ASR 抢 GPU.0），MT 照旧。」
    #   ⚠️ **只并行 CUDA 边车**：TTS 档位若是 GPU.0/NPU（非 CUDA）⇒
    #     **保持原来的串行顺序**（沿用「auto=False 防 GPU 编译死锁」的历史经验：
    #     同一张卡上并行编译会把 GUI 卡死）。
    #   ⇒ 实现：**后台线程先起** TTS worker 进程（`Popen` 立即返回，模型在
    #     worker 进程内加载）⇒ 主线程接着加载 ASR ⇒ **两者真并行**。
    _cli_t_start = time.time()
    _tts_dev = str(getattr(args, 'tts_device', '') or '')
    _tts_parallel = (not _same_accel(
                         str(getattr(args, 'asr_device', '') or ''), _tts_dev)
                     and getattr(args, 'tts', None) != 'off'
                     and _tts_parallel_enabled())
    _tts_holder = {}
    _tts_thread = None
    if _tts_parallel:
        def _boot_tts_parallel():
            try:
                from tts_service import TTSService
                _tts_holder['tts'] = TTSService(
                    device=args.tts_device, voice=args.tts_voice,
                    out_device=args.tts_out_device,
                    precision=args.tts_precision,
                    out_wav=args.tts_out,
                    dump_dir=args.tts_dump_dir,
                    jsonl_path=args.tts_jsonl,
                    # 🔴🔴🔳 APP-191 §2：编译缓存目录（此前这一跳缺失）
                    cache_dir=args.tts_cache_dir,
                    # 🔴🔴🔴 APP-027 V3：CLI 也要把「克隆」告诉 worker
                    clone=_want_clone,
                    on_log=lambda m: print(f'  [TTS] {m}', flush=True))
            except Exception as e:
                _tts_holder['err'] = e
        _tts_thread = threading.Thread(target=_boot_tts_parallel, daemon=True)
        _tts_thread.start()
        print('[TTS] APP-113 §2：TTS 边车**与 ASR 并行加载**'
              '（独立进程；ASR=%s ／ TTS=%s ⇒ 异卡，不并行编译）'
              % (str(getattr(args, 'asr_device', '') or '—'),
                 _tts_dev or '—'), flush=True)
    else:
        print('[TTS] APP-113 §2：TTS 档位 = %s ⇒ **保持串行**'
              '（%s）'
              % (_tts_dev or '—',
                 '与 ASR（%s）**同一张卡** ⇒ 沿用「auto=False 防编译死锁」：'
                 '同一张卡上不并行编译'
                 % (str(getattr(args, 'asr_device', '') or '—')
                    if _same_accel(
                        str(getattr(args, 'asr_device', '') or ''), _tts_dev)
                    else '—')
                 if _same_accel(
                     str(getattr(args, 'asr_device', '') or ''), _tts_dev)
                 else '环境变量 LIVECAP_TTS_PARALLEL=0 ⇒ 强制串行（对照用）'),
              flush=True)
    eng = make_engine(args.engine, on_log=lambda m: print(m, flush=True),
                      force_language=asr_lang, device=args.asr_device)
    print(f'[{args.engine}] 加载 {eng.load_s:.1f} s，设备 {eng.device_desc}，'
          f'识别语种 {asr_lang or "自动检测"}', flush=True)
    # 🔴 `tts_source=asr` ⇒ **不加载 MT 模型**（否则那一臂就不是「无 MT」了）
    #   ⇒ 用 `target='off'` 让 `TranslationService.active` 为假（不加载模型），
    #   但**保留**实例（后面 `mt.pop_outbox()` 等调用照旧 ⇒ 不崩）。
    _mt_target = 'off' if _tts_source == 'asr' else args.translate
    mt = TranslationService(target=_mt_target, device=args.mt_device,
                            engine_key=args.mt_engine, use_ctx=args.mt_ctx,
                            glossary=args.mt_glossary,
                            draft=_init_draft_flag(args),
                            on_log=lambda m: print(f'  [翻译] {m}', flush=True))
    if _tts_source == 'asr':
        print('[TTS] 取料来源 = ASR 原文（不经过 MT ⇒ MT 模型不加载）',
              flush=True)
    # ── TTS（C-101 P4 第 5 条：加载顺序 ASR → MT → TTS）──
    #    TTS 加载失败**不能影响字幕和翻译** ⇒ 整段 try/except。
    tts = None
    # 🔴🔴🔴 APP-027 V3（§84）：**CLI 的克隆采集器**
    #   🔴 **根因**：旧实现里采集器是 `App._collect_clone_pcm`（**GUI 实例方法**）
    #     ⇒ CLI 的 `run_cli` **既没接 `Session(on_audio=...)`**，也没给 worker 传
    #       `--clone` ⇒ **克隆源 PCM 从不发给 worker** ⇒ 克隆永不生效
    #     ⇒ **APP-027 V3（克隆实测）在 CLI 下客观做不了**。
    #   ⇒ 现在：CLI 与 GUI **共用 `clone_collector.CloneCollector`**。
    #   ⚠️ **默认行为逐字不变**：只有显式 `--tts-voice follow_speaker`
    #     （或新增的 `--tts-clone`）才启用 ⇒ 其余路径一字不改。
    # 🔴🔴🔴 APP-063 ②：`_clone_col` / `_want_clone` **已在上面提前算好**
    #   （D2 (b) 需要 `_want_clone` 参与 `_spk_enabled` 的判定）
    #   ⇒ 这里**不再重复定义**（否则会覆盖前面的结果）。
    if getattr(args, 'tts', None) != 'off':
        if _tts_parallel:
            # 🔴🔴🔳 APP-113 §2：**并行路径** ⇒ 上面已在后台线程起好 worker
            #   ⇒ 这里只**等它把服务对象建好**（worker 进程已在跑，模型在
            #     worker 内加载 ⇒ **不阻塞 ASR**）。
            _tts_thread.join(timeout=120)
            tts = _tts_holder.get('tts')
            if tts is None:
                print(f'[TTS] 启动失败（不影响字幕与翻译）：'
                      f'{_tts_holder.get("err")!r}', flush=True)
            else:
                print(f'[TTS] worker 已启动（设备 {args.tts_device}，'
                      f'音色 {args.tts_voice}，精度 {args.tts_precision}）'
                      f'｜**并行拉起**（APP-113 §2）', flush=True)
        else:
            try:
                from tts_service import TTSService
                tts = TTSService(device=args.tts_device, voice=args.tts_voice,
                                 out_device=args.tts_out_device,
                                 precision=args.tts_precision,
                                 out_wav=args.tts_out,
                                 dump_dir=args.tts_dump_dir,
                                 jsonl_path=args.tts_jsonl,
                                 # 🔴🔴🔳 APP-191 §2：编译缓存目录（此前这一跳缺失）
                                 cache_dir=args.tts_cache_dir,
                                 # 🔴🔴🔴 APP-027 V3：CLI 也要把「克隆」告诉 worker
                                 #   ⇒ 否则 worker 的 `clone_mode` 恒为 False。
                                 clone=_want_clone,
                                 on_log=lambda m: print(f'  [TTS] {m}', flush=True))
                print(f'[TTS] worker 已启动（设备 {args.tts_device}，'
                      f'音色 {args.tts_voice}，精度 {args.tts_precision}）',
                      flush=True)
            except Exception as e:
                tts = None
                print(f'[TTS] 启动失败（不影响字幕与翻译）：{e}', flush=True)
    if _want_clone:
        _clone_col = clone_collector.CloneCollector(lambda: tts)
        # 🔴🔴🔴 APP-061④：**定时采集器恒关**（同 GUI 侧口径）。
        #   克隆只走 `_cli_pump_spk_voices()`（按句绑定 + 换人才取样）。
        _clone_col.enabled = False
        _clone_col.reset()
        print('[TTS] 克隆（跟随说话人）已启用：'
              '换人时取样（首段 ≥1.5 s，3 s 定稿），老说话人复用'
              '（APP-061④：定时重采集已停用）', flush=True)
    finals = []

    # 🔴🔴🔴 APP-042：**CLI 侧补齐「目标开播墙钟」**（真机实测暴露的缺陷）
    #   ⚠️ **实测证据**：真机 CLI 回放（SPE 前 5 分钟）落盘的逐句 jsonl 里
    #     `speed` 有值但 `target_wall` **恒为 None** ⇒ 加速参数**从未下发**
    #     ⇒ **CLI 下自适应加速链路永不触发**。
    #   ⚠️ **根因**：APP-042 的目标墙钟机制**只做在 GUI `App` 类**
    #     （`_session_wall0` 只在 `App.start()` 里赋值；`App._on_final()` 里
    # 🔴🔴🔳 **APP-113 §1（方案 B）**：就绪前**不再跳过** ⇒ 改为**排队等待**
    #   ⇒ 旧计数器 `_skip_nr`（「未就绪被跳过的句数」）**已删除**：
    #     CLI 侧**不再有「跳过」这条路径**（旧路径见 APP-069④ / APP-070② A）。
    #   ⇒ 现在**唯一的丢弃来源**是「TTS worker 明确失败/退出」
    #     （`_pending_q.n_drop_worker_failed`；APP-114 §2.1）
    #   ⇒ **正常加载慢一律不丢句**（不再按时间丢弃）。
    # 🔴🔴🔳 APP-113 §1：**就绪前排队**的定稿译文（GUI / CLI 共用一份实现）
    _pending_q = TtsReadyQueue(
        on_log=lambda m: print(f'  [TTS] {m}', flush=True), t0=_cli_t_start)
    _mt_ready_rel_s = [None]        # 列表 ⇒ 闭包可写

    def _cli_make_submit(txt_, seg_, lang_, spk_, tw_):
        """🔴🔴🔳 APP-113 §1：把「提交这句定稿译文」封成**可排队的动作**。

        ⇒ 参数在**入队时**就冻结（目标语言 / 按句音色 / 目标开播墙钟）
          ⇒ 补发时与「当场就绪提交」的行为**逐字一致**。
        """
        def _do():
            # 🔴🔴🔳 APP-089 §2c-1：**先**按需发 self_ref（必须在 submit 之前）
            _cli_maybe_send_self_ref(seg_)
            tts.submit(txt_, seg=seg_, lang=lang_, spk=spk_,
                       target_play_at=tw_)
        return _do

    def _cli_flush_pending():
        """🔴🔴🔳 APP-113 §1：TTS 就绪 ⇒ 按 FIFO **补发**排队的定稿译文。

        ⇒ 每次主循环都调 ⇒ 就绪后**第一拍**就补发 ⇒ **不丢句**。
        """
        try:
            if tts is None:
                return
            _ready = getattr(tts, 'state', '') == 'ready'
            try:
                _lag = tts.stats().get('lag_s')
            except Exception:
                _lag = None
            # 🔴🔴🔳 **积压清空口径**：用 service 的**顶层 `play_lag_s`**
            #   （＝上一句的**实际开播滞后**，worker 回报）
            #   + **`n_played`**（已播句数）⇒ 两道闸一起判「积压已清空」。
            #   ⚠️ **不用 `lag_s`**（未播音频时长）⇒ 刚开始合成时恒为 0
            #     ⇒ 会**假报「已清空」**。
            _play_lag = None
            _n_played = None
            try:
                _ts = tts.stats()
                _play_lag = _ts.get('play_lag_s')
                _n_played = _ts.get('n_played')
            except Exception:
                pass
            _pending_q.poll(_ready, lag_s=_lag, play_lag_s=_play_lag,
                            n_played=_n_played)
            if not _ready:
                return
            _items = _pending_q.take_ready()
            if _items:
                print(f'[TTS] 语音模型就绪 ⇒ 补发积压的 {len(_items)} 句'
                      f'（APP-113 §1）', flush=True)
                for _t, _fn, _m in _items:
                    try:
                        _fn()
                    except Exception as e:
                        print(f'  [TTS] 补发失败（忽略）：{e!r}', flush=True)
        except Exception as e:
            print(f'  [TTS] 排队补发异常（忽略）：{e!r}', flush=True)
    #     登记 `_seg_target_wall`）⇒ CLI 的 `tts.submit(...)`
    #     **三处全都不传 `target_play_at`** ⇒ 服务端 `target_play_at is None`
    #     ⇒ **不下发 `speed`/`target_wall`**。
    #   ⇒ 现在 CLI 与 GUI **同一口径**：墙钟 `time.time()`（跨进程可比），
    #     目标 = 会话起点墙钟 + 已消费源音频秒数（`Session.audio_s`）。
    #   ⚠️ **查不到 ⇒ 传 None** ⇒ 服务端不下发加速参数 ⇒ 旧行为逐字不变。
    _cli_wall0 = None       # 会话起点墙钟（`time.time()` 口径）
    _seg_target_wall = {}   # 段号 → 目标开播墙钟
    # 🔴🔴🔳 APP-092②：**目标墙钟的基准**（会话起点墙钟）
    #   ⇒ 换算用的是**构造期已知的 `pace`**（确定值）
    #   ⇒ 不再需要滑窗实测采样点。
    s = None                # 供下面的闭包在 `Session` 建好后引用

    # 🔴🔴🔴 APP-039/040（§97 接线）：**CLI 侧**的说话人旁路 + 音色表
    #   ⚠️ **降级友好**：ASR 模块不在 ⇒ `available=False`
    #     ⇒ 无说话人标签 ⇒ **CLI 行为与改造前逐字一致**。
    #   ⚠️ **与 GUI 同一份实现**（`speaker_tracker` / `speaker_voice`）
    #     ⇒ 避免逻辑漂移 ⇒ 假证据。
    _spk_bridge = speaker_tracker.SpeakerBridge(
        on_log=lambda m: print(f'  [spk] {m}', flush=True),
        # 🔴🔴🔴 APP-054：**默认关闭**（v1.13 阻断级回归止血）
        #   ⇒ `--speaker on` 才开；默认行为与 **v1.12 逐字一致**。
        enabled=bool(_spk_enabled))
    _spk_voices = speaker_voice.SpeakerVoiceTable(
        on_event=lambda k, p: print(f'  [spk] {k} {p}', flush=True))
    # 🔴🔴🔳 APP-086(2)：CLI 侧**每段的时间区间**（策略层算最近质心要用）
    _spk_span = {}
    # 🔴🔴🔳 APP-086(2)：克隆**策略层**（a–f）——与 GUI 侧**同一份实现**
    #   ⇒ **注入既有的旁路与音色表** ⇒ 不新建旁路（不双跑 wespeaker）。
    #   ⚠️ 本层**不做音色登记** ⇒ 登记仍走 `_cli_pump_spk_voices()`。
    # 🔴🔴🔳 **APP-089 修**：`on_nearest=_cli_clone_nearest` ⇒ **UnboundLocalError**
    #   ⇒ 原因：`def _cli_clone_nearest` 在**下方**才定义（Python 局部名在
    #   **函数体执行到该行时**才绑定 ⇒ 构造 `CloneVoices` 时它还不存在）
    #   ⇒ **CLI 整条路径在建策略层时就崩**（`UnboundLocalError`）
    #   ⇒ 症状：`--cli` 跑起来立刻挂 ⇒ **APP-089/090/091/092 的设备验收根本跑不了**。
    #   ⚠️ GUI 侧没事（`self._clone_nearest` 是**已绑定方法**，定义顺序无关）。
    #   ⇒ 修法：**延迟绑定**（lambda 在**调用时**才查名字）
    #   ⇒ 等价语义（回调行为逐字不变），且不再依赖定义顺序。
    # 🔴🔴🔳 **APP-098 一.3：本包不提供克隆音色 ⇒ 不建策略层**
    #   （`clone_voice` 为 None ⇒ `_clone_pol = None` ⇒ 克隆路径根本不会被走到）
    _clone_pol = (clone_voice.CloneVoices(
        on_log=lambda m: print(f'  [spk] {m}', flush=True),
        bridge=_spk_bridge, table=_spk_voices,
        pcm_getter=lambda: (_spk_pcm_buf, _spk_pcm_t0[0]),
        span_getter=lambda seg: _spk_span.get(seg),
        on_nearest=lambda seg, spk, sim: _cli_clone_nearest(seg, spk, sim))
        if clone_voice is not None else None)

    def _cli_capture_self_ref(seg):
        """🔴🔴🔳 APP-089 §2c-1：**抓 self_ref 素材**（CLI 侧）。

        🔴 与 GUI 侧**同一口径**：只做 numpy 切片（不算嵌入）
        ⇒ ASR 线程零阻塞。
        """
        try:
            pcm = _clone_pol.self_ref_pcm(seg)
        except Exception:
            return
        if pcm is None:
            return
        try:
            _spk_self_ref[seg] = pcm
            if len(_spk_self_ref) > SELF_REF_KEEP:
                for _k in list(_spk_self_ref.keys())[:-SELF_REF_KEEP]:
                    _spk_self_ref.pop(_k, None)
        except Exception:
            pass

    def _cli_maybe_send_self_ref(seg):
        """🔴🔴🔳 APP-089 §2c-1：**提交前**按需发 self_ref（CLI 侧）。

        🔴 与 GUI 侧 `_maybe_send_self_ref` **同一口径**。
        """
        try:
            if seg is None or tts is None:
                return False
            if not getattr(tts, 'active', False):
                return False
            # 🔴🔴🔳 APP-089 §2c-1 **闸门**：**只有克隆模式才允许 self_ref 克隆**
            #   🔴 与 GUI 侧**同一口径**（见 `_maybe_send_self_ref` 的注释）：
            #     漏这道闸门 ⇒ 选中预设 A 时每句都走 self_ref 克隆
            #     （§168 ⑤ 实测 78/78 句 `voice_kind='clone'`）
            #     ⇒ 与 reviewer 2026-11-07（v2.4）口径
            #       「`preset voice selected => never register clone voices`」冲突。
            #   ⇒ **与姊妹闸门同一口径**（98cf8fc 的 `_cli_pump_spk_voices` 用
            #     `_want_clone`）⇒ 预设 A ⇒ **绝不**发 self_ref ⇒ 回落预设 A。
            if not _want_clone:
                return False
            spk = _spk_voices.spk_of(seg)
            if spk and _spk_voices.has_voice(spk):
                return False       # 该 spk 已有音色 ⇒ 不用 self_ref
            pcm = _spk_self_ref.get(seg)
            if pcm is None:
                return False
            ok = tts.spk_voice_seg(seg, pcm)
            if ok:
                _spk_self_ref.pop(seg, None)
                print(f'  [spk] 第 {seg} 段用**自己的音频**做 self_ref 克隆'
                      f'（该说话人还没有登记音色）', flush=True)
            return bool(ok)
        except Exception as e:
            print(f'  [spk] self_ref 发送失败（忽略）：{e}', flush=True)
            return False

    def _cli_clone_nearest(seg, spk, sim):
        """🔴🔴🔳 APP-086(2)a：**无标签句 ⇒ 最近已登记说话人**（CLI 侧）。

        🔴 与 GUI 侧**同一口径**：走既有 `spk_update` 通道
        ⇒ 官方标签晚到时自动胜出（不会用错的人）。
        """
        try:
            if _spk_voices.spk_of(seg):
                return
            if tts is None or not getattr(tts, 'active', False):
                return
            if tts.spk_update_seg(seg, spk, None):
                print(f'  [spk] 第 {seg} 段无标签 ⇒ 取最近说话人 {spk}'
                      f'（cos {sim:.3f}）', flush=True)
        except Exception as e:
            print(f'  [spk] 最近说话人补发失败（忽略）：{e}', flush=True)
    _spk_pcm_buf = np.zeros(0, dtype=np.float32)
    _spk_pcm_t0 = [0.0]      # 🔁 §99: 缓冲起点的全局时刻（闭包内可变）
    _spk_pcm_lock = threading.Lock()
    _spk_pending_embed = []
    # 🔴🔴🔳 APP-089 §2c-1：**self_ref 素材**（seg → 这句自己的 PCM，**有界**）
    _spk_self_ref = {}
    # 🔴🔴🔴 §100（断链 I）：CLI 侧**说话人标签表**（seg → (spk, spk_conf)）
    #   ⇒ GUI 侧有 `self._spk_by_seg`，CLI 侧**完全没有** ⇒
    #     APP-040④「原文字幕和译文字幕每句前面都显示说话人标签」
    #     在 **CLI 路径上从未实现**（GUI 有、CLI 无 ⇒ 两条路径不一致）。
    _spk_by_seg = {}
    # 🔴 APP-047：CLI 侧已见过的「本段无标签」reason（只记一次每种）
    _cli_spk_reason_seen = set()
    # 🔴🔴🔳 APP-075(b)：「回落预设 A」**每个 spk 只记一次**（同 GUI 侧口径）
    _cli_spk_fallback_seen = set()
    # 🔴 §99（断链 C）：**已发出登记命令但尚未被 worker 确认**的 spk。
    #   ⇒ 元素为 `(spk, refined)`；收到 worker 回执才 `mark_embedded`。
    _spk_voice_sent = set()
    _spk_audio_end = [0.0]          # [0] = 已消费秒数（闭包内可变）
    # 🔴🔴🔴 APP-053：**上一段的结束时刻**（CLI 版）
    #   ⇒ 段自身区间 = [上一段末, 本段末] ⇒ 打标率 89.13% → 95.65%
    _spk_prev_seg_end = [None]      # [0] = 上一段末（闭包内可变；None = 未知）

    # 🔴🔴🔳 APP-067 ②：**逐段「段号 + 音频区间 + 说话人」表**（默认不落盘）
    #   动机：reviewer 要「每段一行」的表（seg_id / t0 / t1 / spk / voice_id /
    #   voice_kind / 换人检测时间点）＋「每段对应的原声参考片段」。
    #   🔴 CLI 侧**早就算出了** `(t0, t1)`（`span_for_segment`），
    #   但**只喂给旁路**、**从不落盘** ⇒ reviewer 拿不到 ⇒ 交付物为 0。
    #   ⇒ 这里**只做落盘**，不改任何判定/取值逻辑 ⇒ 行为逐字不变。
    _spk_seg_info = {}            # seg → {seg, t0, t1, spk, spk_conf, source}
    _spk_submit_rows = []         # 提交序号（= worker 的 id）→ {jid, seg, spk}
    # 🔴🔴🔳 APP-089 §2c-3：**已取过切段结果的段号**（每段只记一次）
    _spk_split_noted = set()
    # 🔴 用 `getattr` ⇒ 任何**手工构造的 Namespace**（老调用方）也不会炸
    _spk_seg_path = getattr(args, 'spk_seg_jsonl', None)

    def _spk_seg_note(seg, t0=None, t1=None, spk=None, spk_conf=None,
                      source=None, mixed_spk=None, n_split=None):
        """记一段的（区间, 说话人）⇒ 只在 `--spk-seg-jsonl` 给了才干活。"""
        if not _spk_seg_path:
            return
        row = _spk_seg_info.get(seg)
        if row is None:
            row = {'seg': seg, 't0': None, 't1': None, 'spk': None,
                   'spk_conf': None, 'spk_source': None,
                   # 🔴🔴🕳 APP-089 §2c-3：换人切段的判定结果
                   'mixed_spk': False, 'n_split': 0}
            _spk_seg_info[seg] = row
        if t0 is not None:
            row['t0'] = round(float(t0), 3)
        if t1 is not None:
            row['t1'] = round(float(t1), 3)
        if spk is not None:
            row['spk'] = spk
        if spk_conf is not None:
            row['spk_conf'] = (round(float(spk_conf), 4)
                               if isinstance(spk_conf, (int, float))
                               else spk_conf)
        if source is not None:
            row['spk_source'] = source
        if mixed_spk is not None:
            row['mixed_spk'] = bool(mixed_spk)
        if n_split is not None:
            row['n_split'] = int(n_split)

    def _spk_seg_flush():
        """把段表落盘（**每次变化都重写** ⇒ 中途崩溃也不丢已写的数据）。"""
        if not _spk_seg_path:
            return
        try:
            import json as _json          # 🔴 本模块**不全局依赖** json ⇒ 局部导入
            d = os.path.dirname(os.path.abspath(_spk_seg_path))
            if d and not os.path.isdir(d):
                os.makedirs(d, exist_ok=True)
            with open(_spk_seg_path, 'w', encoding='utf-8') as f:
                for k in sorted(_spk_seg_info):
                    f.write(_json.dumps(_spk_seg_info[k], ensure_ascii=False))
                    f.write('\n')
            # 🔴🔴🔳 **提交序号 → seg** 的映射（与逐句 jsonl 对齐用）
            _sub_path = _spk_seg_path + '.submit.jsonl'
            with open(_sub_path, 'w', encoding='utf-8') as f:
                for r in _spk_submit_rows:
                    f.write(_json.dumps(r, ensure_ascii=False))
                    f.write('\n')
        except Exception as e:
            print(f'  [spk] 段表落盘失败（忽略）：{e}', flush=True)

    # 🔴🔴🔳 APP-067 ②：**提交序号（= worker 的 `id`）→ seg** 的映射
    #   🔴 为什么需要：`tts_service.submit()` 里 `jid = self._next_id`，
    #   `_next_id` 从 0 开始、**只有 `submit()` 会加** ⇒ **jid == 提交序号**。
    #   而 ASR 定稿段数（34）≠ TTS 提交句数（42）⇒ **不能靠「第 N 段 = 第 N 句」**
    #   ⇒ 必须显式记映射，否则「每段一行」的表**无法与逐句 jsonl 对齐**。
    #   ⚠️ **只在 `--spk-seg-jsonl` 给了时才包** ⇒ 默认路径**逐字不变**。
    if tts is not None and _spk_seg_path:
        _tts_submit_real = tts.submit

        def _tts_submit_rec(text, seg=None, **kw):
            _spk_submit_rows.append({
                'jid': len(_spk_submit_rows),
                'seg': seg,
                'spk': kw.get('spk'),
                'spk_conf': kw.get('spk_conf'),
            })
            try:
                return _tts_submit_real(text, seg=seg, **kw)
            finally:
                _spk_seg_flush()
        tts.submit = _tts_submit_rec

    def _cli_on_audio_span(pcm, t_start, t_end):
        """🔴 APP-039/040：喂 ASR 旁路 + 维护 PCM 环形缓冲（有界 30 s）。"""
        # 🔴🔴🔴 §97 **修真实缺陷**：本函数**重绑**了 `_spk_pcm_buf`
        #   ⇒ Python 静态判定它是**本函数的局部变量** ⇒ 读取时未赋值
        #   ⇒ `UnboundLocalError` ⇒ 但被下面的 `except Exception: pass`
        #     **静默吞掉** ⇒ PCM 环形缓冲**永远为空** ⇒ 取样永远失败
        #     ⇒ 音色永远登记不上 ⇒ APP-039/040 在 CLI 路径**完全失效**
        #   ⇒ **必须显式 `nonlocal`**（`self.` 属性版 GUI 侧无此问题）。
        nonlocal _spk_pcm_buf
        _spk_audio_end[0] = float(t_end)
        try:
            a = np.asarray(pcm, dtype=np.float32).reshape(-1)
            if a.size:
                with _spk_pcm_lock:
                    _spk_pcm_buf = np.concatenate(
                        (_spk_pcm_buf, a))[-int(30.0 * SR):]
                    # 🔁 §99（断链 E）：缓冲起点：会话的全局时刻
                    _spk_pcm_t0[0] = (float(t_end)
                                      - _spk_pcm_buf.size / float(SR))
        except Exception:
            pass
        try:
            _spk_bridge.feed(pcm, t_end)
        except Exception:
            pass

    def _cli_pump_spk_voices():
        """🔴 APP-039/040：给新 spk 取样 + 登记音色（只在新 spk 时做事）。"""
        # 🔴🔴🔳 APP-086(2)a：质心长出来之后**零成本重算**最近说话人
        #   （嵌入已缓存 ⇒ 这里只做余弦比较）
        try:
            _clone_pol.pump()
        except Exception:
            pass
        # 🔴🔴🔳 APP-089 §2c-3：**取回切段结果**（异步 ⇒ 在这里轮询）
        #   ⇒ 切分在 `clone-split` 线程上完成 ⇒ 这里只读结果（微秒级）
        #   ⇒ 切出多块 ⇒ **这一段里换了人** ⇒ 记进段表（mixed_spk / n_split）
        #   ⚠️ **每段只记一次**（`_spk_split_noted`）⇒ 否则每轮泵都重复记。
        try:
            for _sg in list(_spk_seg_info.keys()):
                if _sg in _spk_split_noted:
                    continue
                _rs = _clone_pol.poll_split(_sg)
                if not _rs:
                    continue
                _spk_split_noted.add(_sg)
                if int(_rs.get('n_parts', 1)) > 1:
                    _spk_seg_note(_sg, mixed_spk=True,
                                  n_split=int(_rs.get('n_split', 0)))
                    print(f'  [spk] 第 {_sg} 段内检测到换人'
                          f"（切成 {int(_rs.get('n_parts', 1))} 块）",
                          flush=True)
        except Exception:
            pass
        # 🔴🔴🔴 §97 **修真实缺陷**：本函数**重绑**了 `_spk_pending_embed`
        #   ⇒ Python 静态判定它是**本函数的局部变量** ⇒ 第 4601 行
        #     `for seg, spk in list(_spk_pending_embed)` 读取时**未赋值**
        #   ⇒ `UnboundLocalError` ⇒ **CLI 启动即崩**（run4 实测死因）。
        #   ⇒ **必须显式 `nonlocal`**。
        # 🔴 §99：`_spk_voice_sent` 也要 `nonlocal`（下面有 `.add()`/`.discard()`
        #   ⇒ 只读不写不触发 UnboundLocalError，但 `.add()` 是**方法调用**
        #   ⇒ 不算绑定 ⇒ 安全；这里仍显式声明以免歧义）。
        nonlocal _spk_pending_embed, _spk_voice_sent
        if tts is None or not getattr(tts, 'active', False):
            return
        # reviewer 2026-11-07 (v2.4): preset voice selected => never register clone voices
        #   (v2.4 acceptance: --tts-voice A still dubbed 18/20 sentences with clone voices).
        if not _want_clone:
            return
        # 🔴🔴🔴 §99（断链 C）：**先查 worker 回执**。
        #   ⇒ `register_spk_voice()` 返回 True 只代表「命令写进管道了」，
        #     **不代表 worker 真的算出了 x-vector**。
        for _sent in list(_spk_voice_sent):
            _s, _refined = _sent
            try:
                _st = tts.spk_voice_status(_s)
            except Exception:
                _st = None
            if _st is None:
                continue          # worker 还没回 ⇒ 继续等（不阻塞）
            if _st.get('ok'):
                _spk_voices.mark_embedded(_s, refined=_refined)
                _spk_voice_sent.discard(_sent)
                if _refined:
                    # reviewer 11-07: do NOT drop from pending — a later, LONGER qualified
                    #   run must still be able to upgrade the voice (mixed clusters:
                    #   ASR label S2 = female question 9.6-32 s + male answer 32-111 s).
                    print(f'  [spk] {_s} 音色已细化', flush=True)
                else:
                    # 🔴🔴🔴 §99（断链 F）：**不要**把 spk 从 pending 移除！
                    #   ⇒ 否则「攒够 REFINE_S 再用自己的段重算一次」
                    #     （APP-040②）**永远不会发生**。
                    #   ⇒ 保留在 pending 里，继续观察它有没有攒够 3 s。
                    print(f'  [spk] {_s} 已登记音色', flush=True)
            else:
                # 🔴 worker 明确失败 ⇒ 回落预设 A（**不用别人冒充**）
                _spk_voices.mark_fallback(
                    _s, 'worker_failed:%s' % (_st.get('message') or ''))
                _spk_voice_sent.discard(_sent)
                _spk_pending_embed = [
                    (x, k) for (x, k) in _spk_pending_embed if k != _s]
                print(f'  [spk] {_s} 音色登记失败（回落预设 A）：'
                      f'{_st.get("message") or "未知原因"}', flush=True)
        for seg, spk in list(_spk_pending_embed):
            try:
                # 🔴 §99：**已经在等回执** ⇒ 本轮不再重复发命令
                if any(s == spk for s, _r in _spk_voice_sent):
                    continue
                if not _spk_voices.has_voice(spk):
                    # 🔴🔴🔳 APP-075(a)(b)：**只认合格段**（同 GUI 侧口径）
                    #   ⇒ 没有合格段 ⇒ **不得**用不合格段登记 ⇒ 回落预设 A。
                    # 🔴🔴🔳 APP-089 §2c-2：**改用 XV 口径**（拼接多段）
                    #   ⇒ 首次写入门槛 `XV_FIRST_S`(3.0 s)；≥`XV_UPGRADE_S`(8.0 s)
                    #     升级**一次**；最长 `XV_MAX_S`(10 s)；之后**冻结**。
                    _xr, _xk, _xd, _xs = _spk_voices.xv_reference_ticket(spk)
                    rngs = _xr
                    if not rngs or _xs not in ('first', 'upgrade'):
                        _spk_voices.mark_fallback(spk, 'no_qualified_run')
                        if spk not in _cli_spk_fallback_seen:
                            _cli_spk_fallback_seen.add(spk)
                            _g = _spk_voices.gate_stats().get(spk) or {}
                            print(f'  [spk] {spk} 暂无合格登记段（回落预设 A）：'
                                  f'合格段数={_g.get("n_qualified", 0)} '
                                  f'最长={_g.get("longest_s", 0.0):.1f}s '
                                  f'门槛 conf>={speaker_voice.REG_CONF_MIN} '
                                  f'连续>={speaker_voice.REG_MIN_CONT_S}s',
                                  flush=True)
                        continue
                    with _spk_pcm_lock:
                        buf = _spk_pcm_buf
                    pcm = _spk_bridge.pcm_for_ranges(
                        rngs, keep=buf, max_s=speaker_voice.XV_MAX_S,
                        keep_t0=_spk_pcm_t0[0])
                    if pcm is None or pcm.size < int(speaker_voice.MIN_S * SR):
                        continue
                    if not tts.register_spk_voice(spk, pcm):
                        _spk_voices.mark_fallback(spk, 'register_failed')
                        _spk_pending_embed = [
                            (x, k) for (x, k) in _spk_pending_embed if k != spk]
                        continue
                    # 🔴🔴🔳 APP-075(b)：**记下这一段** ⇒ 变长才升级
                    _spk_voices.mark_registered(spk, rngs[0][0], rngs[0][1])
                    # 🔴🔴🔳 APP-089 §2c-2：记 XV 状态（升级一次 ⇒ 冻结）
                    _spk_voices.mark_xv_registered(
                        spk, _xd, upgraded=(_xs == 'upgrade'))
                    # 🔴 §99（断链 C）：**不立即 mark_embedded** ⇒ 等 worker 回执
                    _spk_voice_sent.add((spk, False))
                elif _spk_voices.ready_to_embed(spk):
                    # 🔴🔴🔳 APP-075(a)：细化也**只认合格段**
                    # 🔴🔴🔳 APP-089 §2c-2：**升级一次之后冻结**（EXT 口径）
                    _xr2, _xk2, _xd2, _xs2 = _spk_voices.xv_reference_ticket(spk)
                    if _xs2 != 'upgrade':
                        continue      # 冻结／不到门槛 ⇒ 不升级
                    rngs = _xr2
                    if not rngs:
                        continue
                    with _spk_pcm_lock:
                        buf = _spk_pcm_buf
                    pcm = _spk_bridge.pcm_for_ranges(
                        rngs, keep=buf, max_s=speaker_voice.XV_MAX_S,
                        keep_t0=_spk_pcm_t0[0])
                    if pcm is not None and \
                            pcm.size >= int(speaker_voice.REFINE_S * SR):
                        if tts.register_spk_voice(spk, pcm):
                            # reviewer 11-07: remember which run we used => only a LONGER run re-triggers
                            _spk_voices.mark_registered(spk, rngs[0][0], rngs[0][1])
                            # 🔴🔴🔳 APP-089 §2c-2：标记「已升级」⇒ 冻结
                            _spk_voices.mark_xv_registered(
                                spk, _xd2, upgraded=True)
                            # 🔴 §99（断链 C）：细化也等回执
                            _spk_voice_sent.add((spk, True))
            except Exception as e:
                print(f'  [spk] 取样失败（忽略）：{e}', flush=True)

    def _cli_retry_spk_labels():
        """🔴🔴🔴 §100（断链 J）：CLI 版**补晚到的说话人标签**。

        ⇒ 与 GUI `App._retry_spk_labels()` **同一口径**（同一修法）。
        ⇒ ASR 侧 `on_spk_update` **无调用方** ⇒ 只能靠**重问**拿到标签。
        ⚠️ **不阻塞**（守 APP-034 方案 A）。
        """
        try:
            got = _spk_bridge.retry_pending()
        except Exception:
            return
        for seg, spk, spk_conf, clean_ranges in got or []:
            try:
                _spk_by_seg[seg] = (spk, spk_conf)
                # 🔴🔴🔳 APP-067 ②：晚到的标签 ⇒ 补写进段表（只落盘，不改逻辑）
                _spk_seg_note(seg, spk=spk, spk_conf=spk_conf, source='retry')
                _spk_seg_flush()
                # 🔴🔴🔴 APP-054：**必须带 clean_ranges**（同 GUI 侧口径）
                # 🔴🔴🔴 APP-061⑤b：**必须接住 `is_new`**（同 GUI 侧口径）
                #   ⇒ 否则新说话人永远不会被取样 ⇒ 每句都用预设 A。
                # 🔴🔴🔳 APP-075(a)：**必须把 `spk_conf` 一起传进去**
                #   ⇒ 登记门槛（`REG_CONF_MIN`）才有依据（同 GUI 侧口径）。
                _is_new = _spk_voices.note_final(
                    seg, spk, clean_ranges, spk_conf=spk_conf)
                # 🔴🔴🔳 APP-067 ①(b)：**晚到的标签 ⇒ 补发给 worker**（同 GUI 口径）
                try:
                    if tts is not None and getattr(tts, 'active', False):
                        tts.spk_update_seg(seg, spk, spk_conf)
                except Exception:
                    pass
                if _is_new:
                    _spk_pending_embed.append((seg, spk))
                    print(f'  [spk] 标签补到：第 {seg} 段 = {spk}'
                          '（新说话人，已排队取样）', flush=True)
                else:
                    print(f'  [spk] 标签补到：第 {seg} 段 = {spk}', flush=True)
            except Exception as e:
                print(f'  [spk] 标签补发处理异常（忽略）：{e}', flush=True)

    def _cli_target_wall(seg):
        """CLI 版 `_target_play_wall()`：段号 → **目标开播墙钟**。

        ⚠️ 口径与 GUI `App._target_play_wall()` **完全一致**：
          目标 = 「源音频中这句的结束时刻」对应的墙钟
               = 会话起点墙钟 `t0` + 已消费的源音频秒数 `session.audio_s`。
        ⚠️ **ASR 不给段级时间戳** ⇒ 用已消费音频时长近似（与 GUI 同）。

        🔴🔴🔳 **APP-092② 修正（本轮）**：`--speed` ≠ 1.0 时源音频消费
          **不等于**墙钟流逝 ⇒ 旧口径会让「滞后秒数」**系统性失真**
          ⇒ late-drop 判据失效（实测 `--speed 0.35` ⇒ 83/83 句全跳过）。
        ⇒ 修法：用**实测消费速率**换算（`rate` = 源秒 / 墙钟秒）。
        """
        if _cli_wall0 is None:
            return None
        try:
            a = float(s.audio_s) if s is not None else 0.0
        except Exception:
            a = 0.0
        # 🔴🔴🔳 **本源的播放速率**（与 GUI 侧同一口径）
        #   ⚠️ **构造期已知的确定值**（不是实测估计）⇒ 无估计噪声
        #   ⇒ 普通跑（speed=1.0）不会误跳句。
        try:
            _src = getattr(s, 'src', None)
            _pace = float(getattr(_src, 'pace', 0.0) or 0.0) \
                if _src is not None else 0.0
            if _pace > 0.0:
                return _cli_wall0 + a / _pace
        except Exception:
            pass
        return _cli_wall0 + a

    # 🔴🔴🔴 2026-10-27 §78 **修真实缺陷**：CLI 模式的 `on_final` **签名对不上**
    #   ⇒ **CLI 模式一收到定稿就崩**（`TypeError: on_final() takes 1 positional
    #     argument but 3 were given`）。
    #
    #   **根因**：`Session._loop` 调的是 `self.on_final(*_split_spk(final))`
    #   而 `_split_spk()` **恒返回 3 元组** `(text, spk, spk_conf)`
    #   ⇒ 必然传 **3 个**位置参数；
    #   但这里旧实现写的是 `def on_final(t)`（只收 **1 个**）⇒ **必然 TypeError**。
    #   ⚠️ **GUI 侧不受影响**（`App._on_final(self, text, spk=None, spk_conf=None)`
    #   接受 3 参）⇒ 这就是「GUI 能跑、CLI 崩」的原因。
    #   ⚠️ **该缺陷在 `a9ed250`（§76 交付 commit）就已存在** ⇒ **不是本轮引入**。
    #
    #   **修法**：签名与 `_split_spk` 的契约对齐（3 参，后两个有默认值）
    #   ⇒ **对 1 参调用仍然兼容**（向后兼容）。
    def on_final(t, spk=None, spk_conf=None):
        finals.append(t)
        # 🔴🔴🔴 §100（断链 I）：**说话人标签**（APP-040④）
        #   ⇒ 原文字幕前面显示 `[S2]`（与 GUI 侧同一口径）。
        #   ⚠️ **标签此刻可能还没有**（旁路 `pending`）⇒ 先不显示
        #     ⇒ 后面 `_cli_retry_spk_labels()` 补到时**不会再补打这一行**
        #     ⇒ 字幕文件（`--out`）里才有完整标签 ⇒ 以文件为准。
        print(f'\n[定稿] {t}', flush=True)
        # 🔴🔴🔴 APP-042：**登记这句的目标开播墙钟**（CLI 版）
        #   ⚠️ 必须在任何 `tts.submit` **之前**登记 ⇒ 否则第一句拿不到目标时刻。
        _seg_target_wall[len(finals) - 1] = _cli_target_wall(len(finals) - 1)
        # 🔴🔴🔴 APP-039/040：问 ASR 旁路「这句是谁说的」
        #   ⚠️ **降级友好**：旁路不可用 ⇒ `spk=None` ⇒ 行为不变。
        #   ⚠️ **按句绑定**（与合成时刻无关 ⇒ APP-039 核心）。
        _seg = len(finals) - 1
        try:
            # 🔴🔴🔴 §99（断链 A）：CLI 侧同样要**往前借**。
            #   旧实现传的是 `_spk_audio_end[0]` **两次** ⇒ 区间长度恒 0
            #   ⇒ ASR 侧 `dur=0 < min_dur_s(2.0)` ⇒ **永远拿不到 spk**。
            _t0, _t1 = speaker_tracker.span_for_segment(
                float(_spk_audio_end[0]),
                prev_end=_spk_prev_seg_end[0])
            # 🔴 记下本段末（供**下一段**当起点）
            _spk_prev_seg_end[0] = float(_spk_audio_end[0])
            # 🔴🔴🔳 APP-067 ②：把本段的**音频区间**记进段表（只落盘，不改逻辑）
            _spk_seg_note(_seg, t0=_t0, t1=_t1)
            _spk_span[_seg] = (_t0, _t1)
            # 🔴🔴🔳 APP-086(2) b：定稿即请求「最近质心」⇒ 临时标签
            #   ⇒ ASR/音频线程**只入队**；嵌入在策略线程里算（f）。
            try:
                _clone_pol.on_segment(_seg, _t0, _t1, t)
            except Exception:
                pass
            # 🔴🔴🔳 **APP-089 §2c-3：换人切段**（CLI 侧）
            #   reviewer 原话：「克隆模式下，对**已经 ready 的段落**做
            #   `split_by_speaker`（窗口 1.6/2.0/2.5 s、min_sim 0.30、
            #   margin 0.10、最短段 3.2 s）；用**自己的编码器**，
            #   在**克隆线程上编译**，**绝不能放在接收线程或 ASR 线程上**。」
            #   ⇒ 这里做**登记 + 统计**（切点数量）：
            #     ⚠️ **不改变合成行为**（App 的 ASR 一次解码整段、
            #        **无词级时间戳** ⇒ 切出来的子段**没有文本**
            #        ⇒ 不能变成新的待合成句；EXT 那边能切是因为它的段
            #        是**按静音网格**派发的）。
            #   ⇒ 切出来的多块 ⇒ **这一段里换了人** ⇒ 计入「混合说话人段」。
            # 🔴🔴🔳 **本轮修正**：旧实现**直接在接收线程**调
            #   `split_ready_segments` ⇒ 编码器首次编译会**卡住接收线程**
            #   ⇒ **违反 reviewer 的线程纪律**。
            #   ⇒ 现在改成**异步**：这里只 `request_split()`（入队即返回）
            #   ⇒ 真正的切分在 `clone-split` 线程上做（结果用 `poll_split` 取）。
            try:
                if _want_clone and (_t1 - _t0) >= 3.2:
                    _i0 = int((float(_t0) - float(_spk_pcm_t0[0])) * SR)
                    _i1 = int((float(_t1) - float(_spk_pcm_t0[0])) * SR)
                    _buf, _bt0 = _spk_pcm_buf, _spk_pcm_t0[0]
                    if 0 <= _i0 < _i1 <= len(_buf):
                        _clone_pol.request_split(_seg, _buf[_i0:_i1],
                                                 [(0, _i1 - _i0)])
            except Exception:
                pass
            # 🔴🔴🔳 APP-089 §2c-1：**抓 self_ref 素材**（CLI 侧）
            #   ⇒ 在这里抓 ⇒ PCM **一定还在环形缓冲里**（提交时可能已被挤掉）。
            _cli_capture_self_ref(_seg)
            _res = _spk_bridge.on_final(_seg, _t0, _t1)
            _spk2 = _res.get('spk')
            if _spk2:
                _spk_seg_note(_seg, spk=_spk2,
                              spk_conf=_res.get('spk_conf'), source='sync')
            # 🔴🔴🔴 APP-047：「本段无标签」**要可观测**（不静默）。
            #   理由含 🆕 'embed_shape_out_of_range'（形状超界）⇒ 该段无标签
            #   ⇒ 沿用上一句音色 / 预设音色（方案 A：TTS 不等标签）。
            if not _spk2:
                _rsn = _res.get('reason')
                if _rsn and _rsn not in _cli_spk_reason_seen:
                    _cli_spk_reason_seen.add(_rsn)
                    _extra = _res.get('embed_error')
                    print(f'  [spk] 第 {_seg} 段无说话人标签：{_rsn}'
                          + (f'（{_extra}）' if _extra else ''), flush=True)
            if _spk2:
                spk = _spk2
                spk_conf = _res.get('spk_conf', spk_conf)
                # 🔴🔴🔴 §100（断链 I）：登记**字幕标签**
                #   ⇒ GUI 侧同一份数据在 `self._spk_by_seg` ⇒ CLI 侧补齐
                #     ⇒ 两条路径**口径一致**（APP-040④）。
                _spk_by_seg[_seg] = (spk, spk_conf)
            # 🔴🔴🔳 APP-075(a)：**必须把 `spk_conf` 一起传进去**
            #   ⇒ 登记门槛（`REG_CONF_MIN`）才有依据（同 GUI 侧口径）。
            _is_new = _spk_voices.note_final(
                _seg, spk, _res.get('clean_ranges'),
                spk_conf=_res.get('spk_conf', spk_conf))
            if _is_new:
                _spk_pending_embed.append((_seg, spk))
        except Exception as e:
            print(f'  [spk] 定稿旁路异常（忽略）：{e}', flush=True)
        # 🔴🔴🔴 **APP-027「争用定量」四臂对照**：`--tts-source asr` 时
        #   **直接把 ASR 原文喂给 TTS**（**不经过 MT**）⇒
        #   「TTS 单独」与「+ASR（无 MT）」两臂才可能成立。
        #   ⚠️ **默认 `mt` 模式下这段完全不执行** ⇒ 现有行为逐字不变。
        if _tts_source == 'asr' and tts is not None and tts.active:
            # 🔴 语言必须**显式下传**（APP-030①）：ASR 原文是**英文**，
            #   不下传 ⇒ worker 靠 `_guess_lang()` 猜（只分 zh/en）
            #   ⇒ 这里按 ASR 原文语种给 'en'。
            tts.submit(t, seg=len(finals) - 1, lang='en',
                       # 🔴🔴🔴 APP-039/040：**按句绑定音色**
                       #   ⇒ 该 spk 没音色 ⇒ `None` ⇒ worker 用预设 A。
                       # 🔴🔴🔳 APP-086(2)a：提交时 `spk` 仍留空
                       #   ⇒ 晚到的官方标签才有生效机会。
                       spk=(_spk_voices.voice_for_sentence(
                           len(finals) - 1) or None),
                       # 🔴🔴🔴 APP-042：**目标开播墙钟**（CLI 版）
                       #   ⇒ 与 GUI 同口径 ⇒ 服务端据此算 lag 与加速倍率。
                       target_play_at=_seg_target_wall.get(len(finals) - 1))
        # 🔴 APP-022：`spk` / `spk_conf` **接口预留**（当前恒为 None）
        #   ⇒ 透传给 MT（MT 侧同样只预留不使用）⇒ 行为不变。
        mt.submit(t, seg=len(finals) - 1,
                  src_hint=(asr_lang or getattr(eng, 'cur_lang', None) or None))

    # 🔴🔴🔴 APP-027 V3（§84）：**CLI 接上克隆采集器**
    #   ⇒ `on_audio` 是 `Session._loop` 里**唯一**把 16 kHz PCM 交出来的地方
    #   ⇒ 不接 ⇒ 克隆源语音永远采集不到 ⇒ **V3 客观做不了**。
    #   ⚠️ **默认行为逐字不变**：`_clone_col is None` ⇒ `on_audio=None`
    #   ⇒ `Session._loop` 里的 `if self.on_audio is not None` 短路 ⇒ 零开销。
    # 🔴🔴🔳 **APP-089 §2b（CLI 侧补齐）**：**会话开始清空**克隆状态
    #   ⇒ GUI 侧有 `App._reset_clone_session()`（L3675 调用），
    #     **CLI 侧原本没有** ⇒ 同一台机器连开两次 CLI 会话时，
    #     第二次会命中第一次留在克隆目录里的参考 wav / `.txt`
    #     ⇒ 正是 reviewer 说的「文件名被复用时旁边旧的 `.txt` 悄悄把克隆切成 ICL」。
    #   ⇒ 这里做**与 GUI 同一口径**的三件事：
    #     ① 策略层 `reset_session()`（清克隆目录 + 本层缓存）
    #     ② worker 侧 `clear_spk_voices()`（清 `_spk_voices` **和** `_spk_bind`）
    #     ③ App 侧标签表 / pending 队列清空
    #   ⚠️ **失败不抛异常**（清理失败不该让会话起不来）。
    try:
        _clone_pol.reset_session()
    except Exception as e:
        print(f'  [spk] 会话重置（策略层）失败（忽略）：{e}', flush=True)
    try:
        if tts is not None and getattr(tts, 'active', False):
            tts.clear_spk_voices()
    except Exception as e:
        print(f'  [spk] 会话重置（worker 侧）失败（忽略）：{e}', flush=True)
    try:
        _spk_by_seg.clear()
        _spk_pending_embed = []
        _spk_voice_sent = set()
        _spk_fallback_seen = set()
        _cli_spk_fallback_seen = set()
        _cli_spk_reason_seen = set()
        _spk_seg_info = {}
        _spk_submit_rows = []
    except Exception:
        pass
    s = Session(eng, _cli_source(args), on_final=on_final,
                on_audio=(_clone_col.feed if _clone_col is not None else None),
                # 🔴🔴🔴 APP-039/040：**喂说话人旁路**（CLI 与 GUI 同一份实现）
                on_audio_span=_cli_on_audio_span)
    # 🔴🔴🔴 APP-042：**会话起点墙钟**（目标开播时刻的基准）
    #   ⚠️ 用 `time.time()`（墙钟）⇒ 与 worker 进程**跨进程可比**
    #     （`perf_counter()` 各进程基准不同 ⇒ 不可比）。
    #   ⚠️ 必须在 `s.start()` **之前**赋值 ⇒ 首句的目标时刻才不是 None。
    _cli_wall0 = time.time()
    # 🔴🔴🔳 APP-092②：**重置速率采样点**（新会话 ⇒ 新起点）
    t0 = time.perf_counter()
    s.start()
    last, lags, max_backlog = '', [], 0.0
    try:
        while s.running:
            time.sleep(0.2)
            # 🔴🔴🔳 APP-113 §1：TTS 就绪 ⇒ **补发**就绪前排队的句子（第一拍就补）
            _cli_flush_pending()
            # 🔴🔴🔳 APP-114 §2.1：TTS worker **明确失败/退出** ⇒ 清空排队句
            #   （**唯一**允许丢弃排队句的路径；正常慢加载不按时间丢句）
            if getattr(tts, 'state', '') == 'error':
                _pending_q.clear_on_worker_failure(
                    getattr(tts, 'err', '') or 'worker error')
            # 🔴🔴🔳 APP-113 §2：**各组件就绪时刻**（相对启动）
            if _mt_ready_rel_s[0] is None and getattr(mt, 'state', '') == 'ready':
                _mt_ready_rel_s[0] = round(time.time() - _cli_t_start, 3)
            if eng.stats.get('lag_ms') is not None:
                lags.append(eng.stats['lag_ms'])
            max_backlog = max(max_backlog, s.backlog_s)
            cur = eng.cur_text
            if cur and cur != last:
                print(f'\r[实时] {cur[-90:]}', end='', flush=True)
                last = cur
            for item in mt.pop_outbox():
                # 🔴🔴 方案 C：事件是 **5 元组** ⇒ 用 unpack_event 统一解包
                ev = caption_render.unpack_event(item)
                if ev is None:
                    continue
                kind, txt = ev['kind'], ev['txt']
                if kind == 'half' and txt.strip():
                    # C-111：段尾半句的初翻译文 —— 显示但**不朗读**
                    print(f'\n[半句译文] {txt}', flush=True)
                elif kind == 'draft' and txt.strip():
                    # APP-015（方案 C）：草稿 —— **只显示、不朗读**
                    # （TTS 只订阅 'final' ⇒ 这里**不**调用 tts.submit）
                    print(f'\n[草稿·未定稿] {txt}', flush=True)
                elif kind in ('final', 'fix') and txt.strip():
                    tag = '修正译文' if kind == 'fix' else '译文'
                    print(f'\n[{tag}] {txt}', flush=True)
                    # ── TTS：只提交**定稿译文**（C-101 P4 第 1 条）──
                    if tts is not None and tts.active:
                        # 🔴🔴🔳 **APP-113 §1（方案 B）**：**TTS 未就绪 ⇒ 进队列**
                        #   旧行为（APP-069④/070② A）是**直接丢弃**
                        #   ⇒ APP-112 实测 sp3 静默丢掉 25/164 句。
                        #   ⇒ 现在：进队列等待，就绪后按 FIFO 原样补发 ⇒ **不丢句**。
                        if getattr(tts, 'state', '') != 'ready':
                            _pending_q.push(
                                _cli_make_submit(
                                    txt, ev['seg'], mt.target,
                                    (_spk_voices.voice_for_sentence(ev['seg'])
                                     or None),
                                    _seg_target_wall.get(ev['seg'])),
                                meta={'seg': ev['seg']})
                            continue
                        _cli_maybe_send_self_ref(ev['seg'])
                        tts.submit(txt, seg=ev['seg'], lang=mt.target,
                                   spk=(_spk_voices.voice_for_sentence(
                                       ev['seg']) or None),
                                   target_play_at=_seg_target_wall.get(ev['seg']))
            # 🔴🔴🔴 APP-039/040：**给新 spk 取样 + 登记音色**
            #   ⚠️ 只在有新 spk 时才做事 ⇒ 声纹计算次数极少。
            _cli_pump_spk_voices()
            # 🔴🔴🔴 §100（断链 J）：**补晚到的说话人标签**（不阻塞）
            _cli_retry_spk_labels()
            if args.max_seconds and s.audio_s >= args.max_seconds:
                s.stop()
    except KeyboardInterrupt:
        s.stop()
    s.ended.wait(120)
    if s.error:
        raise s.error
    wall = time.perf_counter() - t0
    med = float(np.median(lags)) if lags else None
    print(f'\n[{args.engine}] 音频 {s.audio_s:.1f}s  墙钟 {wall:.1f}s  RTF(计算) {eng.rtf:.3f}  '
          f'出字延迟中位 {med if med is None else round(med)} ms  最大积压 {max_backlog:.1f}s  '
          f'段 {eng.stats["segs"]}', flush=True)
    if mt.active:
        # C-099①：先把挂起的半句补翻，再等队列排空，否则最后半句会丢
        mt.flush(seg=len(finals) - 1 if finals else None)
        mt.wait_idle(180)
        for item in mt.pop_outbox():
            # 🔴🔴 方案 C：事件是 **5 元组** ⇒ 用 unpack_event 统一解包
            ev = caption_render.unpack_event(item)
            if ev is None:
                continue
            kind, txt = ev['kind'], ev['txt']
            if kind == 'half' and txt.strip():
                print(f'[半句译文] {txt}', flush=True)
            elif kind == 'draft' and txt.strip():
                # APP-015：草稿 —— 只显示，不朗读
                print(f'[草稿·未定稿] {txt}', flush=True)
            elif kind in ('final', 'fix') and txt.strip():
                tag = '修正译文' if kind == 'fix' else '译文'
                print(f'[{tag}] {txt}', flush=True)
                # ── TTS：补交最后一批定稿译文 ──
                if tts is not None and tts.active:
                    # 🔴🔴🔳 **APP-113 §1（方案 B）**：未就绪 ⇒ **进队列等待**
                    if getattr(tts, 'state', '') != 'ready':
                        _pending_q.push(
                            _cli_make_submit(
                                txt, ev['seg'], mt.target,
                                (_spk_voices.voice_for_sentence(ev['seg'])
                                 or None),
                                _seg_target_wall.get(ev['seg'])),
                            meta={'seg': ev['seg']})
                        continue
                    _cli_maybe_send_self_ref(ev['seg'])
                    tts.submit(txt, seg=ev['seg'], lang=mt.target,
                               spk=(_spk_voices.voice_for_sentence(
                                   ev['seg']) or None),
                               target_play_at=_seg_target_wall.get(ev['seg']))
        # 🔴🔴🔴 APP-039/040：收尾时再 pump 一次（补最后一批新 spk 的取样）
        # 🔴🔴🔳 APP-113 §1：收尾时若还有**排队句** ⇒ 等 TTS 就绪后补发
        #   （**有上限**：最多等 120 s ⇒ TTS 一直起不来也不挂死）。
        try:
            # 🔴🔴🔴 APP-165 §1：等就绪**有明确上限**（参数 + 日志）。
            #   旧实现固定 120 s < 冷编译实测 ~430 s ⇒ pending 句静默丢失。
            import app165_finalize as _af
            _ready_to = float(getattr(args, 'tts_ready_timeout', 600.0))
            if getattr(tts, 'state', '') != 'ready':
                # 🔴🔴🔴 APP-170 §3：暖启动（有编译缓存）不再声称「首次运行需要编译模型」。
                if _compile_cache_present_safe(tts) is False:
                    print('  [TTS] 首次运行需要编译模型，预计需要数分钟；'
                          '正在等待就绪（上限 %.0f s）（APP-167 §2）' % _ready_to,
                          flush=True)
                else:
                    print('  [TTS] 正在加载模型；'
                          '正在等待就绪（上限 %.0f s）（APP-170 §3）' % _ready_to,
                          flush=True)

            def _first_run_tick(_el, _rdy, _np):
                # 🔴🔴🔴 APP-170 §3：进度行只报「等待中」，不预设「首次编译」。
                print(f'  [TTS] 等待语音模型就绪：已等待 {_el:.1f}s'
                      f'（上限 {_ready_to:.0f}s，ready={_rdy}，待补发={_np}）'
                      f'（APP-170 §3）', flush=True)

            _waited, _ready, _np = _af.wait_ready_bounded(
                lambda: getattr(tts, 'state', ''),
                lambda: _pending_q.stats()['n_pending'],
                _ready_to, on_tick=_first_run_tick, tick_sec=30.0)
            print(f'  [TTS] 收尾等就绪 {_waited:.1f}s（上限 {_ready_to:.0f}s，'
                  f'ready={_ready}，待补发={_np}）（APP-165 §1）', flush=True)
            if _np and not _ready:
                # 超时仍未就绪 ⇒ 计入 dropped/failed（不再静默丢弃）
                _n = _pending_q.clear_on_worker_failure(
                    '收尾等待 TTS 就绪超时 %.0fs（APP-165 §1）' % _ready_to)
                print(f'  [TTS] 🔴 收尾超时未就绪 ⇒ 计入丢弃 {_n} 句'
                      f'（APP-165 §1）', flush=True)
            _cli_flush_pending()
        except Exception as e:
            print(f'  [TTS] 收尾补发异常（忽略）：{e!r}', flush=True)
        _cli_pump_spk_voices()
        # 🔴🔴🔴 §100（断链 J）：收尾时再补一次晚到的标签
        _cli_retry_spk_labels()
        sm = mt.summary()
        f = lambda v, d=1: ('—' if v is None else f'{v:.{d}f}')
        print(f'[{args.engine}] 翻译 target={mt.target} 后端={mt.engine_key} 设备 {mt.device} '
              f'state={mt.state} 句数 {sm["n"]}  延迟中位 {f(sm["lat_med"])} ms  '
              f'P95 {f(sm["lat_p95"])} ms  TTFT {f(sm["ttft_med"])} ms  '
              f'{f(sm["tok_s"])} tok/s', flush=True)
    if args.out:
        # 🔴🔴🔴 APP-054：**写最终字幕文件前，先让旁路把队列跑完**
        #   ⇒ 晚到的标签**必须**进最终文件（APP-053 的验收项）。
        #   ⚠️ **有上限**（`flush` 自带 timeout）⇒ 旁路卡住也不拖住退出。
        try:
            if _spk_enabled:
                _n = _spk_bridge.flush(timeout=30.0)
                if _n:
                    print(f'  [spk] 收尾结算 {int(_n)} 段', flush=True)
                _cli_retry_spk_labels()
        except Exception as e:
            print(f'  [spk] 收尾 flush 异常（忽略）：{e}', flush=True)
        # 输出目录可能还没建：--out 指向的父目录不存在时直接崩掉会丢掉前面所有结果
        _outdir = os.path.dirname(os.path.abspath(args.out))
        if _outdir:
            os.makedirs(_outdir, exist_ok=True)
        with open(args.out, 'w', encoding='utf-8') as f:
            # 🔴🔴🔴 §100（断链 I）：**原文字幕也带说话人标签**（APP-040④）
            #   ⇒ GUI 侧原文行有 `[S2]` 前缀 ⇒ CLI 侧补齐 ⇒ 两条路径一致。
            #   ⚠️ **只加前缀，不改文本本身** ⇒ 「原文守恒」不变式仍成立。
            _out_lines = []
            for _i, _t in enumerate(finals):
                _s = _spk_id(_spk_by_seg.get(_i))
                _out_lines.append(('[%s] %s' % (_s, _t)) if _s else _t)
            f.write('\n'.join(_out_lines) + '\n')
        if mt.active:
            mtp = os.path.splitext(args.out)[0] + '.mt.txt'
            # APP-015（方案 C）：改用**渲染层** ⇒ 与 GUI 屏幕显示一致
            # （含草稿 → 正式稿的原地替换）。
            lines = []
            try:
                units = mt.mt_units()
            except Exception:
                units = []
            rl = caption_render.render_lines(
                finals, units, granularity='seg', show_pending=True,
                seg_carry=getattr(mt, 'seg_carry', None) or {},
                spk_by_seg=_spk_by_seg)
            by_seg = {}
            for l in rl:
                if l['kind'] in ('mt', 'mt_draft', 'mt_pending'):
                    by_seg.setdefault(l['seg'], []).append(l)
            for i, t in enumerate(finals):
                parts = by_seg.get(i) or []
                # 🔴🔴🔴 §100（断链 I）：**译文行也带说话人标签**
                #   ⇒ APP-040④ 明文「原文字幕和译文字幕每句前面都显示标签」。
                _s = _spk_id(_spk_by_seg.get(i))
                _pre = ('[%s] ' % _s) if _s else ''
                lines.append(_pre + '\n'.join(p['text'] for p in parts))
            with open(mtp, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines) + '\n')
            print(f'[{args.engine}] 译文已写 {mtp}', flush=True)
    # ── TTS 收尾：等队列排空并落盘 ──
    if tts is not None:
        try:
            time.sleep(0.2)
            # 🔴🔴🔴 APP-036 C3：**源音频结束的点**（主进程时钟）
            #   ⇒ `end_lag_s` = 「最后一句播完（或写完）」−「源音频结束」
            #   ⚠️ **必须在 close() 之前打点** ⇒ close() 会杀掉 worker，
            #     之后就没有「播完」事件了。
            #   ⚠️ **用 `Session.source_end_t`**（源真正停的那一刻）
            #     ⇒ 不是「现在」⇒ 否则收尾等待的时间被算进滞后。
            try:
                tts.set_source_end(getattr(s, 'source_end_t', None))
            except Exception:
                pass
            # 🔴🔴🔴 APP-036 C4：drain 超时按**当前积压**放大
            #   reviewer 原话：「或者把 drain 超时设为 max(120, 1.5×当前积压)」
            #   ⇒ 旧实现固定 120 s ⇒ 积压大时必然超时 ⇒ **收尾作废一堆句子**
            #     （§82 实测「丢弃 0」实际作废 51 句）。
            try:
                _bl = float(getattr(tts, 'backlog_s', 0.0) or 0.0)
            except Exception:
                _bl = 0.0
            # 🔴🔴🔴 APP-165 §1：drain 超时**加上界**（旧无上界 ⇒ 480 s 臂
            #   积压大时叠加多段等待 ⇒ 900 s 不退出）。
            import app165_finalize as _af
            _cap = float(getattr(args, 'tts_drain_cap', 300.0))
            _drain_to = _af.drain_timeout_cap(_bl, _cap)
            print(f'  [TTS] 收尾排空超时 {_drain_to:.0f}s'
                  f'（上限 {_cap:.0f}s，当前积压 {_bl:.1f}s）（APP-165 §1）',
                  flush=True)
            tts.drain(timeout=_drain_to)
            st = tts.stats()
            f = lambda v, d=2: ('—' if v is None else f'{v:.{d}f}')
            # 🔴🔴🔳 APP-163 §3：TTS `state=error` 或**提交 0 句**时，
            #   **不得**报「丢弃 0 失败 0」这种中性数字
            #   ⇒ 必须显式标失败（本臂不算通过）。
            _n_sub = int(st.get('n_submitted') or 0)
            _tts_state = st.get('state')
            if _tts_state == 'error' or _n_sub == 0:
                _verdict = ('  🔴 **TTS 未产出任何句子**'
                            '（state=%s 提交=%d 失败=%d）⇒ 本臂**不算通过**'
                            % (_tts_state, _n_sub,
                               int(st.get('n_failed') or 0)))
            else:
                _verdict = ''
            print(f'[TTS] 首包 {f(st.get("first_packet_s"))}s  '
                  f'积压 当前 {f(st.get("backlog_s"))}s / 最大 '
                  f'{f(st.get("max_backlog_s"))}s  '
                  f'提交 {st.get("n_submitted")}  播完 {st.get("n_played")}  '
                  f'丢弃 {st.get("n_dropped")}  重启 {st.get("n_restart")}  '
                  f'state={st.get("state")}{_verdict}', flush=True)
            # 🔴🔴🔳 **APP-113 §1/§2 结算**（验收 json 直接取这一行）
            _qs = _pending_q.stats()
            _tts_ready_rel = _qs.get('ready_at_rel_s')
            print('[APP-113] 就绪前排队=%d 溢出丢弃=%d 已补发=%d ｜ '
                  'worker失败丢弃=%d ｜ '
                  'TTS就绪=%s 积压清空=%s 积压清空口径=%s ｜ 并行=%s ｜ '
                  'ASR就绪=%.1fs MT就绪=%s 进程已运行=%.1fs'
                  % (_qs.get('n_queued_before_ready'),
                     _qs.get('n_drop_not_ready_overflow'),
                     _qs.get('n_flushed'),
                     _qs.get('n_drop_worker_failed') or 0,
                     ('%.1fs' % _tts_ready_rel) if _tts_ready_rel else '—',
                     ('%.1fs' % _qs['backlog_cleared_rel_s'])
                     if _qs.get('backlog_cleared_rel_s') is not None else '—',
                     _qs.get('backlog_cleared_lag_kind') or '—',
                     'on' if _tts_parallel else 'off',
                     float(getattr(eng, 'load_s', 0.0) or 0.0),
                     ('%.1fs' % _mt_ready_rel_s[0])
                     if _mt_ready_rel_s[0] is not None else '—',
                     time.time() - _cli_t_start), flush=True)
            # 🔴🔴🔴 APP-036 C3/C4：**收尾指标**（在这行统计**之前**打点）
            #   ⚠️ `end_lag_s` / `n_discard_on_close` 在这一行里可能还是旧值
            #     ⇒ 真正权威的数字在**下面 close() 之后的最终统计行**。
            print(f'[TTS] 收尾（close 前）：'
                  f'结尾滞后 {f(st.get("end_lag_s"))}s  '
                  f'关闭作废 {st.get("n_discard_on_close")}  '
                  f'空句 {st.get("n_empty")}  '
                  f'积压 最大 {f(st.get("max_backlog_s"))}s', flush=True)
            if args.tts_out:
                # 🔴 APP-163 §3：说写了 `tts.jsonl` ⇒ **必须真存在**
                #   ⇒ 不存在就只说「未生成」（不说假话）。
                _jsonl = args.tts_out + '.tts.jsonl'
                _jmsg = (('，逐句时间线 %s' % _jsonl) if os.path.isfile(_jsonl)
                         else ('，逐句时间线 **未生成**（%s 不存在）' % _jsonl))
                print(f'[TTS] 语音已写 {args.tts_out}{_jmsg}', flush=True)
            # 🔴🔴🔴 APP-036 C2：**把积压曲线写成 csv**（≥100 个采样点）
            #   ⚠️ **必须用 service 自己采的曲线** ⇒ 不能从日志里 grep
            #     （旧实现那样做 ⇒ 收尾时只有 1 行 ⇒ 不是曲线）。
            try:
                _curve_csv = (args.tts_out + '.backlog_curve.csv'
                              if args.tts_out else None)
                if _curve_csv is None:
                    _curve_csv = os.path.join(
                        os.path.dirname(os.path.abspath(args.out or '.')),
                        'tts_backlog_curve.csv')
                if tts.write_curve_csv(_curve_csv):
                    print(f'[TTS] 积压曲线已写 {_curve_csv}（'
                          f'{len(tts.curve_rows())} 个采样点）', flush=True)
            except Exception as e:
                print(f'[TTS] 积压曲线写入失败（不影响字幕）：{e}', flush=True)
            # 🔴🔴🔴 APP-027 V3（§84）：**克隆状态的收尾行**（可观测证据）
            #   ⇒ reviewer 需要知道「本场到底有没有真的克隆成功」
            #   ⇒ 只看 wav 目录**证明不了**（wav 里没有音色来源信息）。
            if _clone_col is not None:
                cs = _clone_col.summary()
                stc = tts.stats()
                print('[TTS] 克隆采集：'
                      f'语音 {cs["voiced_s"]}s / 已发 {cs["sent_voiced_s"]}s  '
                      f'更新 {cs["n_updates"]} 次  失败 {cs["n_sent_fail"]} 次  '
                      f'状态「{cs["status"]}」', flush=True)
                print('[TTS] 克隆生效：'
                      f'clone_active={stc.get("clone_active")}  '
                      f'clone_mode={stc.get("clone_mode")}  '
                      f'clone_dur_s={stc.get("clone_dur_s")}', flush=True)
        except Exception as e:
            print(f'[TTS] 收尾异常（不影响字幕）：{e}', flush=True)
        finally:
            # 🔴🔴🔴 APP-039/040：**会话结束清空说话人音色表**（隐私纪律）
            #   ⇒ worker 侧的 x-vector 必须丢弃（**绝不落盘**）。
            try:
                if tts is not None and getattr(tts, 'active', False):
                    tts.clear_spk_voices()
            except Exception:
                pass
            try:
                _spk_voices.reset()
                _spk_bridge.reset()
                # 🔴🔴🔴 APP-053：清掉「上一段末」（新会话不能继承）
                _spk_prev_seg_end[0] = None
            except Exception:
                pass
            try:
                tts.close()
            except Exception:
                pass
            # 🔴🔴🔴 APP-036 C4：**close() 之后再打印一次最终统计**
            #   reviewer 原话：「CLI 收尾的统计行在 `close()` 之前打印
            #     （L4205 drain(120) → stats → close），所以 §82 那次『丢弃 0』
            #     实际作废了 51 句。改成 close() 之后再打印一次最终统计……」
            #   ⇒ 这一行是**权威口径**：包含 close() 时作废的句子。
            try:
                _st = tts.stats()
                _f = lambda v, d=2: ('—' if v is None else f'{v:.{d}f}')
                print(f'[TTS] 最终统计（close 后）：'
                      f'提交 {_st.get("n_submitted")}  '
                      f'播完 {_st.get("n_played")}  '
                      f'丢弃 {_st.get("n_dropped")}  '
                      f'关闭作废 {_st.get("n_discard_on_close")}  '
                      f'空句 {_st.get("n_empty")}  '
                      f'失败 {_st.get("n_failed")}  '
                      f'结尾滞后 {_f(_st.get("end_lag_s"))}s  '
                      f'积压 最大 {_f(_st.get("max_backlog_s"))}s',
                      flush=True)
            except Exception:
                pass
    # 🔴🔴🔳 APP-067 ②：段表**最终**落盘（收尾再写一次 ⇒ 含最后几段）
    try:
        _spk_seg_flush()
        if _spk_seg_path:
            print(f'[spk] 段表已落盘：{_spk_seg_path}'
                  f'（{len(_spk_seg_info)} 段）', flush=True)
    except Exception:
        pass
    mt.close()
    eng.close()
    # 🔴🔴🔴 APP-165 §1：收尾有丢弃/超时未就绪 ⇒ rc≠0（不再恒 0）
    try:
        _qs = _pending_q.stats()
        _n_lost = int(_qs.get('n_drop_worker_failed') or 0) + int(
            _qs.get('n_drop_not_ready_overflow') or 0)
        if _n_lost > 0:
            print(f'[APP-165] 收尾丢弃 {_n_lost} 句 ⇒ CLI 返回 rc=2'
                  f'（不再静默 rc=0）', flush=True)
            return 2
    except Exception:
        pass
    return 0


def list_devices():
    """列出音频设备：麦克风（输入）+ 可回环的系统输出设备。"""
    import sounddevice as sd
    print('── 麦克风（--device 选序号）──')
    for i, d in enumerate(sd.query_devices()):
        if d.get('max_input_channels', 0) > 0:
            print(f'[{i}] {d["name"]}  sr={d.get("default_samplerate")}'
                  f'{"  *默认" if i == sd.default.device[0] else ""}')
    print()
    print('── 系统输出设备（--source system 的回环目标）──')
    outs = list_output_devices()
    if not outs:
        print('（未找到可回环的输出设备，需要 Windows WASAPI）')
    else:
        dflt = default_output_device_id()
        for oid, name in outs:
            print(f'{name}  id={oid}{"  *默认" if oid == dflt else ""}')
    print()
    print('提示：--source system 用默认输出设备时不需要指定 id；'
          '本机只有一个输出设备时用上面打印的 id 也可。')


# ── 环境检查（--check，给 Diagnose.bat 用）──────────────────────────────
def _pad(text, width):
    """按**显示宽度**左对齐补空格（中文算 2 格）。

    直接用 str.ljust 会让含中文的标签错位（'Intel NPU · INT4（实验）' 里
    括号是全角），所以这里按 east_asian_width 折算。
    """
    import unicodedata
    w = sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in text)
    return text + ' ' * max(0, width - w)


def _check_devices():
    """探测 OpenVINO 可用设备。返回 (设备名 -> 全名) 映射。

    ⚠️ 与 `device_config.detect_devices()` 是同一套逻辑（单一数据源）——
    GUI 下拉框、CLI 设备解析、`--check` 输出看到的必须是同一份列表。
    """
    devs = device_config.detect_devices()
    if not devs:
        print('  [跳过] OpenVINO 不可用')
    return devs


def _check_models():
    """检查每个 ASR 后端需要的模型文件是否齐全。

    返回 (key -> (是否就绪, 说明))。
    """
    out = {}
    for key, cfg in active_asr_engines().items():
        # 🔴🔴🔳 **APP-098 一.1**：**没有 kind=='cuda' 的档了**
        #   ⇒ 原来的「audio.cpp / GGUF 资产」判定分支**整段删掉**
        #   （否则 `--check` 会继续打 NVIDIA 行）。
        enc = _model_path(cfg['enc'])
        dec = _model_path(cfg['dec'])
        missing = []
        if cfg['kind'] == 'asr06b':
            # 🔴🔴🔳 **APP-096**：0.6B 档的三件套
            #   编码器 = `ov-encoder-06b-fp16-static.xml`
            #   解码器 = `openvino_model.xml`（stateful INT8 / KV cache）
            #   embedding 表 = `embed_tokens_06b_f16.npy`（hidden 1024）
            if not (os.path.isdir(enc) and os.path.exists(os.path.join(
                    enc, 'ov-encoder-06b-fp16-static.xml'))):
                missing.append('编码器')
            if not (os.path.isdir(dec) and os.path.exists(os.path.join(
                    dec, 'openvino_model.xml'))):
                missing.append('解码器')
            if not os.path.exists(_model_path('embed_tokens_06b_f16.npy')):
                missing.append('embedding 表')
            if not os.path.isdir(_model_path('asr06b-tokenizer')):
                missing.append('tokenizer')
            if missing:
                out[key] = (False, '缺 ' + '、'.join(missing))
            else:
                out[key] = (True, '模型齐全')
            continue
        # 编码器
        if not (os.path.isdir(enc) and
                os.path.exists(os.path.join(enc, 'openvino_encoder_model.xml'))):
            missing.append('编码器')
        # 解码器：NPU 侧是 openvino_model.xml，GPU 侧是 openvino_decoder_model.xml
        if not os.path.isdir(dec):
            missing.append('解码器')
        else:
            has_xml = (os.path.exists(os.path.join(dec, 'openvino_model.xml')) or
                       os.path.exists(os.path.join(dec, 'openvino_decoder_model.xml')))
            if not has_xml:
                missing.append('解码器')
        # NPU 侧还需要 embedding 表
        if cfg['kind'] == 'npu':
            npy = _model_path('qwen3-lm-int8sym-cleanie-ov/embed_tokens_f16.npy')
            if not os.path.exists(npy):
                missing.append('embedding 表')
        if missing:
            out[key] = (False, '缺 ' + '、'.join(missing))
        else:
            out[key] = (True, '模型齐全')
    return out


def run_check():
    """环境检查：设备、后端模型、翻译后端、音频设备、关键依赖。

    Diagnose.bat 调用它；README 里承诺「各后端前面显示 OK」。
    输出用 UTF-8，Windows 控制台按 chcp 65001 显示。
    """
    print('=' * 68)
    # 🔴🔴🔳 **APP-098：产品名按包形态**（同一份代码，两个包各显示各的名字）。
    print('  %s · 环境检查' % _PRODUCT_NAME)
    print('=' * 68)
    print(f'包目录：{PKG_ROOT}')
    print(f'模型目录：{MODELS}')
    print()

    # ── 1. 依赖 ────────────────────────────────────────────────────
    print('── 依赖 ──')
    # 注意：**不检查 torch** —— 本程序刻意不依赖它（USE_TORCH=0），
    # 客户包里也不带 torch，列成「缺」只会误导客户。
    deps = [('numpy', 'numpy'), ('openvino', 'openvino'),
            ('openvino_genai', 'openvino_genai'),
            ('transformers', 'transformers'), ('sounddevice', 'sounddevice'),
            ('soundcard', 'soundcard')]
    for label, mod in deps:
        try:
            m = __import__(mod)
            ver = getattr(m, '__version__', '')
            print(f'  [ OK ] {_pad(label, 16)} {ver}')
        except Exception as e:
            print(f'  [缺 ] {_pad(label, 16)} {type(e).__name__}: {e}')

    # ── 1b. Qwen3-TTS 运行时（APP-023②：独立一项，可导入才算可用）────
    #   🔴🔴 为什么单列：babelvox **不是**上面那串通用依赖之一，而
    #     「缺它」的后果**极其严重** —— 旧实现会回落 Confucius4-TTS 旧引擎，
    #     那条路的动态形状 IR 在 NPU 上必然编译失败，第三个 IR 直接把
    #     vpux 编译器打崩 ⇒ **进程级 abort**（rc=3221226505），
    #     用户只看到「TTS worker 退出」，真实原因被彻底掩盖。
    #     ⇒ 现在把「babelvox 可导入」做成 `--check` 的**独立结论**，
    #       让它变成「一眼看得出」的硬证据，而不是等崩溃才发现。
    #   ⚠️ 还要顺带看**模型目录**在不在 —— 只有运行时没有模型同样跑不了
    #     （实测：仓库 dev 树两个都没有 ⇒ NPU 语音输出**根本不可能**可用）。
    try:
        import babelvox as _bv
        _bv_ver = getattr(_bv, '__version__', '')
        try:
            from importlib.metadata import version as _pkg_ver
            _bv_ver = _bv_ver or _pkg_ver('babelvox')
        except Exception:
            pass
        print(f'  [ OK ] {_pad("babelvox(Qwen3-TTS)", 16)} {_bv_ver}')
    except Exception as e:
        print(f'  [缺 ] {_pad("babelvox(Qwen3-TTS)", 16)} '
              f'{type(e).__name__}: {e}')
        print('         ⇒ 语音输出（TTS）不可用：'
              '请用客户包自带的 python 启动（<包根>\\python\\python.exe）。')
    try:
        import tts_engine as _te
        _root = _te.model_root()
        _ok = os.path.isdir(os.path.join(_root, 'int8'))
        print(('  [ OK ] ' if _ok else '  [缺 ] ')
              + _pad('qwen3tts 模型', 16) + _root)
        if not _ok:
            print('         ⇒ 模型目录里没有 `int8/` ⇒ TTS 无法加载。')
    except Exception as e:
        print(f'  [缺 ] {_pad("qwen3tts 模型", 16)} {type(e).__name__}: {e}')
    print()

    # ── 2. 设备 ────────────────────────────────────────────────────
    print('── OpenVINO 设备 ──')
    devs = _check_devices()
    if devs:
        for d, full in devs.items():
            print(f'  [ OK ] {_pad(d, 8)} {full}')
    else:
        print('  [缺 ] 未探测到任何 OpenVINO 设备')
    has_gpu = any(d.startswith('GPU') for d in devs)
    has_npu = any(d.upper() == 'NPU' for d in devs)
    print(f'  Intel 集显 (GPU)：{"[ OK ] 可用" if has_gpu else "[缺 ] 不可用"}')
    print(f'  Intel NPU     ：{"[ OK ] 可用" if has_npu else "[缺 ] 不可用"}')
    # 🔴 CPU 已从设备清单移除（用户决定 2026-10-23）⇒ 明说，免得
    #    客户以为「没检测到 CPU」是安装故障。
    print('  注：CPU 推理已从可选设备清单移除（性能不推荐）；'
          '如确需 CPU 请用命令行 --asr-device CPU / --mt-device CPU。')
    print()

    # ── 3. ASR 后端 ────────────────────────────────────────────────
    print('── ASR 后端（识别）──')
    models = _check_models()
    for key, cfg in active_asr_engines().items():
        ok, why = models[key]
        need = cfg.get('device', '')
        dev_ok = True
        if need == 'GPU.0':
            dev_ok = has_gpu
        elif need.upper() == 'NPU':
            dev_ok = has_npu
        mark = '[ OK ]' if (ok and dev_ok) else '[缺 ]'
        extra = '' if dev_ok else '（本机没有该设备）'
        print(f'  {mark} {_pad(cfg["label"], 26)} {why}{extra}')
    print()

    # ── 4. 翻译后端 ────────────────────────────────────────────────
    print('── 翻译后端（Hy-MT3-1.8B）──')
    for key, cfg in MT_ALL_CANDIDATES.items():
        ok = cfg.get('available')
        bundled = cfg.get('bundled', True)
        if ok:
            mark = '[ OK ]'
        elif bundled:
            mark = '[缺 ]'
        else:
            # 本包本就不附带这个量化版本（不是客户机缺文件）——
            # 用 [ — ] 而不是 [缺 ]，免得客户误以为安装坏了。
            mark = '[ — ]'
        dev = cfg.get('device') or '跟随 --mt-device'
        dev_ok = True
        if dev == 'GPU.0':
            dev_ok = has_gpu
        elif dev.upper() == 'NPU':
            dev_ok = has_npu
        extra = '' if dev_ok else '（本机没有该设备）'
        if ok:
            note = ''
        elif bundled:
            note = '（缺模型）'
        else:
            note = '（本包不附带该量化版本）'
        print(f'  {mark} {_pad(cfg["label"], 26)} {_pad(dev, 8)} {note}{extra}')
    print()

    # ── 5. 音频设备 ────────────────────────────────────────────────
    print('── 音频设备 ──')
    mics = list_input_devices()
    if mics:
        for idx, name in mics:
            print(f'  [ OK ] 麦克风 {name}')
    else:
        print('  [缺 ] 未找到可用麦克风（MME / Windows WASAPI）')
    outs = list_output_devices()
    if outs:
        for oid, name in outs:
            print(f'  [ OK ] 输出 {name}  id={oid}')
    else:
        print('  [缺 ] 未找到可回环的输出设备（--source system 需要 Windows WASAPI）')
    print()

    # ── 5b. CUDA 环境（**仅 Special MVP**：包内自带 NV5050 运行时）──────
    # 🔴🔴🔳 APP-163 §3：CUDA 是否可用（Special MVP 必配项）
    #   None＝本包不含 CUDA（不判）；True/False＝实测结论。
    _cuda_ok = None
    _cuda_detail = ''
    try:
        _cuda_on = package_profile.allow_cuda()
    except Exception:
        _cuda_on = False
    if _cuda_on:
        print('── CUDA 语音后端（Special MVP：包内自带 NV5050 运行时）──')
        try:
            import tts_cuda
            _py = tts_cuda.python_exe()
            print(f'  CUDA 运行时：{_py}')
            print(f'  运行时 python：{"[ OK ] 存在" if os.path.isfile(_py) else "[缺 ] 不存在"}')
            _mdir = os.path.join(PKG_ROOT, 'models', 'tts_cuda')
            print(f'  TTS CUDA 模型：{_mdir}')
            if os.path.isdir(_mdir):
                _nf = sum(len(f) for _, _, f in os.walk(_mdir))
                print(f'  模型文件：{_nf} 个（随包离线可用）')
            else:
                print('  模型文件：[缺 ] 未找到（语音输出无法用 CUDA 后端）')
            _ok, _detail = tts_cuda.probe(timeout=60)
            _cuda_ok = bool(_ok)
            _cuda_detail = str(_detail)
            print(f'  CUDA 可用性：{"[ OK ] " if _ok else "[缺 ] "}{_detail}')
        except Exception as e:
            _cuda_ok = False
            _cuda_detail = '%s: %s' % (type(e).__name__, e)
            print(f'  [缺 ] CUDA 后端不可用：{type(e).__name__}: {e}')
        print()

    # ── 6. 结论 ────────────────────────────────────────────────────
    ok_backends = [k for k, (ok, _) in models.items() if ok]
    print('=' * 68)
    # 🔴🔴🔳 APP-163 §3：SpecialMVP 的 `--check` 在 CUDA 不可用时仍报
    #   「环境正常」rc=0 ⇒ **必须**判失败（rc≠0），
    #   且结论里**不得**再出现「环境正常」。
    _fatal = []
    if _cuda_ok is False:
        _fatal.append('CUDA 后端不可用（Special MVP 必配项）：%s' % _cuda_detail)
    if _fatal:
        print('  🔴 结论：**环境不正常**。')
        for _f in _fatal:
            print('    · %s' % _f)
    elif has_gpu and ok_backends:
        print(f'  结论：环境正常。ASR 可用后端 {len(ok_backends)} 个，'
              f'Intel 集显可用。')
    else:
        if not has_gpu:
            print('  结论：未检测到 Intel 集显，Intel 后端无法运行。')
        if not ok_backends:
            print('  结论：模型文件不完整，请确认包已完整解压。')
    print('=' * 68)
    return 1 if _fatal else 0


def _compile_cache_present_safe(tts=None):
    """🔴 APP-170 §3：编译缓存是否已有产物（None＝探测不可用）。

    口径与 tts_worker.compile_cache_present 完全一致（同一个函数）；
    探测不到时返回 None ⇒ 调用方按「不声称首次编译」处理（不误报）。
    """
    try:
        import tts_worker as _tw
        fn = getattr(_tw, 'compile_cache_present', None)
        if not callable(fn):
            return None
        cdir = getattr(tts, 'tts_cache_dir', None) if tts is not None else None
        return bool(fn(cdir))
    except Exception:
        return None

def main():
    ap = argparse.ArgumentParser(description='%s（多后端）' % _PRODUCT_NAME)
    # 🔴🔴🔳 APP-104 §1：默认引擎**不写死** ⇒ 解析完设备后再定
    #   （出厂默认 ASR=NPU ⇒ 默认引擎 npu_int8；见
    #    `default_asr_engine_for_device()`）⇒ 用户显式给 --engine 仍优先。
    ap.add_argument('--engine', choices=list(active_asr_engines()), default=None,
                    help='ASR 引擎档（不写＝按解析出的 ASR 设备自动选：'
                         'NPU⇒npu_int8，GPU.0⇒gpu_int8）')
    ap.add_argument('--source', choices=list(audio_source.SOURCES), default=None,
                    help='音频来源：mic=麦克风（默认）/ system=系统声音（WASAPI 回环）/ '
                         'file=音频文件')
    ap.add_argument('--device', type=int, default=None, help='CLI 模式的麦克风序号')
    ap.add_argument('--system-device', default=None,
                    help='CLI 模式的系统输出设备 WASAPI id（--source system）；'
                         '省略=系统默认输出设备')
    ap.add_argument('--file', default=None, help='用音频文件按实时速度回放代替麦克风')
    ap.add_argument('--speed', type=float, default=1.0,
                    help='文件回放速度（1.0=实时，>1 更快，0=全速跑批）')
    ap.add_argument('--loop', action='store_true', help='文件播完后从头循环播放')
    # 🔴🔴🔴 APP-054：**说话人旁路开关**（**默认 off**）
    #   ⇒ v1.13 的阻断级回归：旁路**默认开着**且**同步阻塞 ASR 主循环**
    #     ⇒ 实测墙钟 838.5 s / 300 s 音频（最大积压 195.1 s）。
    #   ⇒ 现在默认 **off** ⇒ 字幕/语音行为与 **v1.12 逐字一致**。
    ap.add_argument('--speaker', choices=['off', 'on'], default='off',
                    help='说话人识别旁路（默认 off；on = 字幕显示说话人标签，'
                         '需额外的 pyannote/wespeaker 推理开销）')
    ap.add_argument('--cli', action='store_true')
    ap.add_argument('--max-seconds', type=float, default=0.0)
    ap.add_argument('--out', default=None, help='CLI 模式：把定稿文本写到文件')
    ap.add_argument('--font-size', type=int, default=26)
    ap.add_argument('--autostart', action='store_true')
    ap.add_argument('--selftest', type=float, default=0.0,
                    help='GUI 自测：回放到这么多秒后截屏并退出（需配合 --file --autostart）')
    ap.add_argument('--selftest-out', default=None)
    ap.add_argument('--selftest-mt-switch', action='store_true',
                    help='自测结束前模拟切换翻译后端，验证切换后翻译仍工作（回归用）')
    ap.add_argument('--list-devices', action='store_true')
    ap.add_argument('--check', action='store_true',
                    help='环境检查：设备、各后端模型、翻译后端、音频设备'
                         '（Diagnose.bat 用这个参数）')
    ap.add_argument('--asr-lang', default=ASR_LANG_AUTO,
                    choices=[ASR_LANG_AUTO] + list(ASR_LANGS),
                    help='ASR 识别语种（auto=自动检测，默认）。指定后会把语种提示'
                         '注入模型（prompt 后缀 language {语种}<asr_text>），'
                         '可显著降低语种误判；语种名用模型的英文名，'
                         '如 Chinese / English / Japanese / Korean')
    ap.add_argument('--translate', choices=list(TARGETS), default='off',
                    help='实时翻译目标语言（Hy-MT3-1.8B）；off=不翻译')
    ap.add_argument('--mt-engine', choices=list(MT_ENGINES), default=MT_DEFAULT,
                    help='翻译后端（设备 × 量化）；auto = 用 --mt-device + LIVECAP_MT_MODEL')
    ap.add_argument('--mt-ctx', action='store_true',
                    help='翻译时带上一句原文做上下文（C-099②，减少术语/指代错误）')
    ap.add_argument('--mt-glossary', action='store_true',
                    help='H-003：翻译时带上芯片/硬件术语表（官方 Terminology 模板，'
                         'QS→资格样品等）；prompt 变长约 +200 token，延迟会涨')
    ap.add_argument('--mt-draft', action='store_true',
                    help='开启草稿译文：除定稿文本外，还实时翻译还没定稿的那句'
                         '（界面上的浅蓝色预览）。默认关闭 —— 只翻译已定稿的文本；'
                         '草稿每 1.5s 翻一次近整句，是 ASR 积压的主要来源')
    # ── TTS（C-101 P4）──
    # 🔴 **默认 on**（APP-014：TTS 已从「实验性」转为**正式功能**）。
    #    ⚠️ 默认 None（而不是 'on'）⇒ GUI 与 CLI 都能区分
    #       「用户没给」与「用户显式给了 --tts off」
    #       ⇒ GUI 初值按「没给 ⇒ 开启」，显式 off 则仍按 off。
    ap.add_argument('--tts', choices=['off', 'on'], default=None,
                    help='译文语音输出开关。默认 on（TTS 已是正式功能）；'
                         '显式 --tts off 可关闭。'
                         '⚠️ 请佩戴耳机，避免 TTS 声音被 ASR 回采造成回授')
    ap.add_argument('--tts-precision', default='f32', choices=['f32', 'f16'],
                    help='TTS 推理精度')
    ap.add_argument('--tts-voice', default='A',
                    choices=['A', 'B', 'follow_speaker'],
                    help='音色：预设 A（**女声**）／预设 B（**男声**，'
                         '**模型生成**；用户抽听点头前**不进包**⇒ '
                         '包内没有该文件时回落预设 A）／'
                         'follow_speaker = 跟随说话人（克隆·实验）—— '
                         '🔴🔴 APP-061④：克隆改为「换人时取样」'
                         '（首段 ≥1.5 s，3 s 定稿），老说话人复用；'
                         '**定时重采集已停用**（旧的「每 30 s 重算」不再执行）；'
                         '🔴🔴 APP-061⑤：需配合说话人识别（旁路）'
                         '⇒ 旁路关闭时明确提示使用预设 A')
    # 🔴🔴🔴 APP-165 §1：收尾**有界等待**参数（写进参数与日志）
    #   旧实现「等就绪 120 s + drain max(120,1.5×积压) 无上界」⇒
    #   空缓存 NPU 冷编译 ~430 s 时 21 句静默丢失、480 s 臂 900 s 不退出。
    #   ready-timeout 默认 600 s（覆盖冷编译最坏 ~430 s）；drain-cap 默认 300 s。
    ap.add_argument('--tts-ready-timeout', type=float, default=600.0,
                    help='APP-165 §1：输入结束后等 TTS 就绪的上限秒数（默认 600）')
    ap.add_argument('--tts-drain-cap', type=float, default=300.0,
                    help='APP-165 §1：排空队列的超时上限秒数（默认 300）')
    ap.add_argument('--tts-out', default=None,
                    help='CLI 回放测试：把语音按真实时间轴混成一个 wav 落盘；'
                         '同时写 <out>.tts.jsonl（逐句时间线）')
    ap.add_argument('--tts-out-device', default=None,
                    help='TTS 播放输出设备（名称或索引；默认系统默认输出）')
    ap.add_argument('--tts-dump-dir', default=None,
                    help='🔴 APP-021⑥：逐句 wav 落盘目录（每段一个 wav）。'
                         '不给 = 不落盘。供 reviewer 算峰值/RMS 与回转写'
                         '（与 `--tts-out` 的「整段混音时间轴」是两个独立功能，'
                         '可以同时开）')
    ap.add_argument('--tts-jsonl', default=None,
                    help='🔴 APP-027 V1/V2 验收：逐句遥测 JSONL 落盘路径。'
                         '⚠️ `--tts-out` 只在落盘模式下写 JSONL'
                         '（该模式不播放 ⇒ 欠载/积压字段无意义）；'
                         '要测真实播放的欠载/积压/语音滞后，'
                         '必须用这个开关（可与 `--tts-out` 互斥使用）')
    # 🔴🔴🔳 APP-191 §2：NPU 编译缓存目录（**修好这条链路**）
    #   此前 `--tts-cache-dir` **只存在于 tts_worker.py 的 argparse 里**，
    #   App 的 CLI **根本没有这个参数** ⇒ 命令行给了也**全程无效**。
    #   ⇒ 这里补上，并一路透传到 service → worker。
    ap.add_argument('--tts-cache-dir', default=None,
                    help='🔴 APP-191 §2：TTS/NPU 编译缓存目录'
                         '（不给 = 用默认 %%LOCALAPPDATA%%'
                         '\\Confucius4LiveCaption\\tts_npu_cache）')
    ap.add_argument('--spk-seg-jsonl', default=None,
                    help='🔴 APP-067 ②：逐段「说话人 + 音频区间」JSONL 落盘路径。'
                         '每行 = {seg, t0, t1, spk, spk_conf, spk_source}，'
                         '其中 t0/t1 = 该段在**输入音频时间轴**上的区间（秒）。'
                         '不给 = 不落盘（默认零副作用 ⇒ 行为逐字不变）。'
                         '用途：reviewer 要「每段一行」表 ＋ 每段原声参考切片')
    ap.add_argument('--tts-source', choices=['mt', 'asr'], default='mt',
                    help='🔴🔴🔴 APP-027「争用定量」四臂对照所需的最小开关。'
                         '`mt`（默认）= 朗读定稿译文（现有行为）；'
                         '`asr` = 直接朗读 ASR 原文，完全不经过 MT。'
                         '⚠️ 为什么需要：TTS 原本只订阅 MT 输出 ⇒ '
                         '`--translate off` 时 TTS 一句都收不到 '
                         '（translator.active=False ⇒ 无 final 事件）'
                         '⇒ 「TTS 单独」与「+ASR（无 MT）」两臂在本 CLI 下无法实现'
                         '⇒ 四臂对照（reviewer 明文）整个失效。'
                         '⚠️ `asr` 模式下不加载 MT 模型（省 GPU/NPU 占用）'
                         '⇒ 该臂测的才是「只有 ASR + TTS」的争用。')

    # ── 推理设备（APP-004 第 3 条）──
    # 三个模型各一个设备；不给就用配置文件里的（再没有就用推荐默认值）。
    ap.add_argument('--asr-device', default=None,
                    help='ASR 推理设备（GPU.0 / NPU；CPU 已从清单移除，'
                         '但仍可显式指定）。不给则用配置文件里的选择')
    ap.add_argument('--mt-device', default=None,
                    help='翻译推理设备（GPU.0 / NPU；CPU 已从清单移除，'
                         '但仍可显式指定）。不给则用配置文件里的选择')
    ap.add_argument('--tts-device', default=None,
                    help='语音输出推理设备（出厂默认：完整版 / MiniMVP = NPU，'
                         'Special MVP = CUDA；见 device_config.DEFAULT_DEVICES）。'
                         '不给则用配置文件里的选择')
    # 🔴🔴🔳 **APP-120 §0②（ASR-066 §2 / handoff §一·§五）**：
    #   ASR **encoder 分档开关**（`asr_enc_tiers`）。
    #   🔴 **默认 off** ⇒ 不给这个参数时**行为与接入前完全一致**
    #      （单档 2400 mel 帧；不构建、不多编、不多占内存）。
    #   on ⇒ 运行时从 base IR 现场构建 {400,800,1600,2400} 各档 → 直接 compile
    #        → **不落盘**；**任一档构建失败 ⇒ 自动退回 2400 单档**
    #        （`build_tiers_with_fallback` 的两处回退：构建处清空 + 调用处
    #          强制 use_tier=False）。
    ap.add_argument('--asr-enc-tiers', choices=['on', 'off'], default=None,
                    help='ASR encoder 分档开关（默认 off＝单档 2400，不构建不多编）。'
                         'on = 运行时构建 400/800/1600/2400 四档；'
                         '任一档失败自动退回 2400 单档')
    args = ap.parse_args()

    # 🔴🔴🔳 **APP-120 §0②**：把 CLI 开关落到环境变量
    #   （`asr06b_stateful_backend._env_tiers_enabled()` 读 `ASR_ENC_TIERS`，
    #     与 handoff 建议的读取方式一致）。
    #   🔴 **不给 ⇒ 什么都不改** ⇒ 默认仍是 off。
    if getattr(args, 'asr_enc_tiers', None) is not None:
        os.environ['ASR_ENC_TIERS'] = ('1' if args.asr_enc_tiers == 'on' else '')

    # 设备解析：命令行 > 配置文件 > 推荐默认值；不可用时回退并提示。
    _dev_cli = {
        'asr': args.asr_device,
        'mt': args.mt_device,
        'tts': args.tts_device,
    }
    # 🔴🔴🔳 **APP-098 一.1：CLI 也拒绝 CUDA**（不只是客户包）。
    #   reviewer 原话：「CLI 的参数选项和 `--check` 里也不再出现 NVIDIA 后端。」
    #   ⇒ 显式给了 `--tts-device CUDA` ⇒ **明确报错 + 非零退出**
    #   ⇒ **不是**「静默降级成 NPU」（静默降级会让用户以为在用 CUDA）。
    #   ⚠️ 旧实现只拦「客户包」（`_in_customer_package()`）⇒ 开发树仍能选 CUDA；
    #      现在**两个包 + 开发树一律拒绝**（与 GUI 侧「不列」同一口径）。
    try:
        _want_cuda = (str(getattr(args, 'tts_device', '') or '')
                      .strip().upper() == 'CUDA')
    except Exception:
        _want_cuda = False
    if _want_cuda:
        # 🔴🔴🔳 **Special MVP 例外**（用户 2026-11-13 决定）：包内自带
        #   NV5050 的 PyTorch+CUDA 环境 ⇒ **允许** `--tts-device CUDA`。
        #   ⚠️ 其它包（MiniMVP / 完整版）**仍然拒绝**（APP-098 口径不变）。
        if 'CUDA' in device_config.tts_extra_devices():
            pass
        else:
            print('🔴 本版本已移除 NVIDIA/CUDA 语音后端（APP-098）：'
                  '请改用 --tts-device NPU（或 GPU.0）。', file=sys.stderr)
            sys.exit(2)
    _dev_sel, _dev_notes = device_config.get_devices(_dev_cli)
    args.asr_device = _dev_sel['asr']
    args.mt_device = _dev_sel['mt']
    args.tts_device = _dev_sel['tts']
    args.device_notes = _dev_notes
    # 🔴🔴🔳 APP-104 §1：**引擎跟着设备走**（用户没显式给 --engine 时）
    #   ⇒ 出厂默认 ASR=NPU 时默认引擎 = npu_int8（不再是写死的 gpu_int8）
    if not getattr(args, 'engine', None):
        try:
            args.engine = default_asr_engine_for_device(_dev_sel['asr'])
        except Exception:
            pass
    # 🔴🔴🔳 **APP-104 §1**：设备提示**打出来**（含「已忽略旧配置里的设备项」）
    #   ⇒ `--check` / CLI 的 stderr 里能直接看到忽略了哪些旧值。
    for _n in (args.device_notes or []):
        try:
            print('[device] %s' % _n, file=sys.stderr, flush=True)
        except Exception:
            pass
    # 🔴🔴🔳 **APP-105 §7：ASR 与 MT 同在 GPU ⇒ 只记一行日志**。
    #   MiniMVP 的**出厂默认就是** ASR GPU.0 + MT GPU.0（用户 11-12 14:30 决定）
    #   ⇒ 旧文案「⚠️ 会 CL_OUT_OF_RESOURCES ⇒ 建议把 ASR 放 NPU」
    #      **每次启动都出现**、**与出厂默认自相矛盾** ⇒ 误导人 ⇒ 改写。
    #   「旧解码器长时间运行崩溃」是**旧解码器**的事；MiniMVP 现在是
    #   **stateful（KV cache）解码器**，负载约为旧解码器的 1/3。
    #   ⚠️ **只提示、不改设备**的老规矩**不变**（APP-098 二.4）。
    #   ⚠️ **完整版（v2.x）不变**（仍用旧解码器）⇒ 保留原告警文案。
    try:
        _asr_d = str(args.asr_device or '').strip().upper()
        _mt_d2 = str(args.mt_device or '').strip().upper()
        if 'GPU' in _asr_d and 'GPU' in _mt_d2:
            # 🔴🔴🔳 APP-108 §2：Special MVP 也是 stateful ⇒ 同一口径。
            if device_config.uses_stateful_asr_decoder():
                print('[device] ASR 与 MT 同在 %s（stateful 解码器负载约为'
                      '旧解码器的 1/3）' % _asr_d, file=sys.stderr, flush=True)
            else:
                print('[device] ⚠️ ASR 与 MT 都放在 %s ⇒ 长时间运行可能报 '
                      'CL_OUT_OF_RESOURCES（GPU 资源耗尽）。'
                      '建议把 ASR 放 NPU（--asr-device NPU）。'
                      % _asr_d, file=sys.stderr, flush=True)
    except Exception:
        pass
    # 🔴🔴🔳 **APP-119 §2（2026-11-20）：CLI 侧不再禁止「MT 与 TTS 同在 NPU」** ——
    #   reviewer 原文：「**删掉**「MT 和 TTS 不能同时放在 NPU ⇒ 自动把 MT 挪到
    #   GPU.0」这条强制规则，不再自动改用户的选择。…… CLI 的
    #   `--asr-device` / `--mt-device` / `--tts-device` 与 `device_config`
    #   **一视同仁**，都不限制。」
    #   ⇒ 现在：**照解析出来的设备跑**（上面 L9534 `get_devices()` 已把
    #     命令行 > 配置文件 > 出厂默认解析完），**不改任何设备**，
    #     只留一条**不阻塞**的性能提示（CLI 无 GUI ⇒ 只写 stderr）。
    #   ⚠️ 若真失败（编译失败 / NPU OOM）⇒ 由各模块显式报错 + 写日志，
    #     **绝不静默换设备**（APP-119 §2）。
    try:
        _mt_d = str(args.mt_device or '').strip().upper()
        _tts_d = str(args.tts_device or '').strip().upper()
        if 'NPU' in _mt_d and 'NPU' in _tts_d:
            print('[device] NPU 共用：MT 与 TTS 同在 NPU ⇒ 合成可能变慢 '
                  '25–30 ％（APP-119 §2：不再自动改设备）',
                  file=sys.stderr, flush=True)
    except Exception:
        pass

    # 没显式给 --source 时按老习惯推断：给了 --file 就是文件模式，否则麦克风
    if args.source is None:
        args.source = 'file' if args.file else 'mic'
    # GUI 也要用这个值（App 读 args.source 初始化下拉框）

    if args.check:
        # 🔴 APP-163 §3：CUDA 不可用 ⇒ `--check` **必须** rc≠0
        sys.exit(run_check() or 0)
    elif args.list_devices:
        list_devices()
    elif args.cli:
        sys.exit(run_cli(args) or 0)   # APP-165 §1：把收尾 rc 传给进程退出码
    else:
        import tkinter as tk
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        root = tk.Tk()
        App(root, args)
        root.mainloop()


if __name__ == '__main__':
    main()
