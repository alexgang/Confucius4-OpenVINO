# Confucius4 实时字幕 · **Special MVP 1.0-sp6**（NV5050 CUDA 专供包）

**本包是独立于 v2.x 的新产品线（Special MVP），版本号单独编号。**

## 🔶 Special MVP 专有说明（**与 MiniMVP / 完整版不同**）

> **用户 2026-11-13 决定**：本包**自带 NV5050 的 PyTorch+CUDA 环境**，
> ⇒ **语音输出（TTS）用真 CUDA 推理**；**ASR 用 Intel 集显（iGPU）**、
> **翻译（Hy-MT2）用 Intel NPU**。
>
> * **TTS = CUDA**：`cuda_env/`（**torch 2.11.0+cu128** + `faster_qwen3_tts 0.5.4`，**可搬迁**）⇒ `app/tts_cuda.py` 拉起 `app/tts_cuda_sidecar.py` 边车，在 **NVIDIA GeForce RTX 5050 Laptop GPU** 上跑 `Qwen3-TTS-12Hz-0.6B-Base`（bfloat16）。**不走 OpenVINO。**
> * ⚠️ **与 MiniMVP/完整版的根本区别**：OV 官方发行版**不含 CUDA plugin** ⇒ 那两个包即使选到 NVIDIA 卡，也只是 Intel GPU plugin 枚举到的 `GPU.1`（**不是真 CUDA**）。**本包才是真 CUDA。**
> * 模型随包：`models/tts_cuda/`（12 文件 / 2.52 GB）⇒ **离线可用**，不依赖客户机的 HF 缓存。
> * 实测（A 机 RTX 5050 Laptop GPU，sm_120，2026-11-13）：模型加载 **28.5 s**、warmup **1.95 s**、**首包 1.67 s**、整句 **3.52 s** / **3.84 s** 音频（**RTF ≈ 0.92**）、显存峰值 **2.57 GB**、采样率 24 000 Hz。
> * ⚠️ **本包不提供音色克隆**（与 MiniMVP 同）⇒ 只有内置预设音色 A。

## 里面有什么

| 模块 | 模型 | 精度 | 默认设备 |
|---|---|---|---|
| 语音识别 | **Qwen3-ASR-0.6B**（stateful INT8（KV cache）） | INT8 | **Intel 集显 GPU.0（Intel iGPU）** |
| 翻译 | **Hy-MT2-1.8B**（**INT8-CW**） | **INT8**（对称 · per-channel weight） | **Intel NPU** |
| 语音输出 | **Qwen3-TTS 0.6B**（**PyTorch 权重 · bfloat16 · 真 CUDA**） | bfloat16 | **CUDA（NVIDIA RTX 5050）** |
* **包含**：EXT 实时翻译配音**插件与桥接服务**（`ext/` 目录，EXT v0.4.25），
  桌面/命令行启动脚本（`Start_LiveCaption.bat` / `Start_Bridge.bat`）。
* **不含**：开发与测试脚本、会议录音、
  **克隆音色**（Special MVP 禁用 ⇒ 只有内置预设音色 A）、
  说话人旁路（pyannote_seg / wespeaker）。
* **出厂默认设备**：**ASR=Intel 集显 GPU.0（Intel iGPU），MT=Intel NPU，TTS=CUDA（NVIDIA RTX 5050）**
  （唯一事实来源 = `app/device_config.py` 的 `DEFAULT_DEVICES`）。
  ⚠️ 若本机 `%LOCALAPPDATA%\Confucius4LiveCaption\device_config.json`
  是**旧版本**（本包之前写的），App 会**忽略**其中的设备项并改用出厂默认，
  并在日志里写明忽略了哪些旧值（配置文件**不会被删除**）。
* **ASR**：**Qwen3-ASR-0.6B**，**stateful INT8（KV cache）** 配方
  （按通道 INT8 权重、lm_head 保 FP16、带真实 `attention_mask` 端口）。
  同一套 IR 可编到集显（`--engine gpu_int8`）或 NPU（`--engine npu_int8`）。
* **翻译**：**Hy-MT2-1.8B**，**INT8-CW**（**INT8_SYM · 按通道**，
  `mt2-int8sym-cw-q`；hidden_size 2048 / 32 层；拷贝源
  `hy_bench\ov\mt2-int8sym-cw-q`，12 文件 / 1 812 121 487 B）
  ⇒ **本包只带 INT8-CW，不再带 INT4**（APP-107）；**翻译设备默认 Intel NPU**。
* **包体积（实测）**：解压后 **41,376 个文件 /     14,232,303,114 B（13.255 GiB）**；zip **    14,244,768,228 B**。

## 怎么启动

双击 `Start_LiveCaption.bat`（GUI），或在命令行里（**不传设备参数**即可用出厂默认）：

```
python\python.exe app\live_caption_app.py
```

> **首次启动**：NPU 需要现编译（**不带编译缓存 blob**）⇒ 第一次启动会慢一些，
> 缓存写在用户目录 `%LOCALAPPDATA%\Confucius4LiveCaption`。
> **磁盘**：首次运行约需 **8 GB**（编译缓存）。
> **Special MVP 的 CUDA 语音**：首次启动时**边车要加载 0.6B 模型**（实测 **58.7 s**，含 warmup 1.9 s）⇒ **第一次出声会明显慢**；之后常驻，不再重复加载。
> **A 机实测（每个数字都注明设备组合）**：
> · ASR stateful RTF（**仅 ASR 单项**）：集显 GPU.0 = **0.397**；NPU = **0.538**；
> · **本包出厂默认（ASR=GPU.0 / MT=NPU（INT8-CW）/ TTS=CUDA）的包目录整链**（A 机 RTX 5050，2026-11-13，10 分钟片段）：**ASR RTF 0.522**（600 s 音频 / 墙钟 600.5 s / 出字延迟中位 292 ms / 93 段）；**翻译落点 NPU**：句数 163 / 延迟中位 **898.8 ms** / P95 **1273.5 ms** / 首字 **535.4 ms** / **31.2 tok/s**；**TTS 由 NVIDIA RTX 5050 合成**（torch 2.11.0+cu128 / bfloat16）：**提交 152 / 播完 142 / 丢弃 10**，**首包 0.44 s**，产出 **612.84 s @ 24 000 Hz**（逐句时间线与积压曲线同落盘）
> · **B 机（Meteor Lake 155H）数据：待实测**。

## 配音桥接（EXT）

> ✅ **本版 EXT v0.4.25 已按包内 Qwen3-ASR-0.6B（stateful）模型族自动适配**，无需 R2T2 资产。
> `ext/bridge/engine_runtime.py` 与 EXT commit `4868a29` 的源码按 LF 归一化后逐字节一致；`player.js` 的 U+FFFD 数为 0。
> 本版只完成静态包内容验收，未在设备上跑 EXT 整链冒烟；首次使用请先在目标机做一次功能检查。

## 许可与归属

见 `NOTICE`（Qwen3-ASR / Qwen3-TTS / Hy-MT2 / OpenVINO / **babelvox** /
**djwarf** 等的归属与许可证）与 `THIRD_PARTY.md`。

## 本包顶层目录

`.runtime_deps`、`Diagnose.bat`、`G4_WHITELIST.md`、`NOTICE`、`README_en.md`、`README_perftest.txt`、`README_zh.md`、`Start_Bridge.bat`、`Start_LiveCaption.bat`、`THIRD_PARTY.md`、`app`、`docs`、`ext`、`models`、`package_profile.json`、`python`、`release.json`、`tools`
