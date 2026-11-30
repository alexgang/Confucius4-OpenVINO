# Confucius4 Live Caption - Special MVP 1.0-sp6 (CUDA customer package)

**Independent product line (Special MVP), versioned separately from v2.x.**

## What is inside

| Module | Model | Precision | Default device |
|---|---|---|---|
| Speech recognition | **Qwen3-ASR-0.6B** (stateful INT8 (KV cache)) | INT8 | Intel iGPU (GPU.0) |
| Translation | **Hy-MT2-1.8B** (**INT8-CW**) | **INT8** (symmetric, per-channel weight) | Intel NPU |
| Speech output | **Qwen3-TTS 0.6B** (PyTorch weights, bfloat16, true CUDA) | bfloat16 | CUDA (NVIDIA RTX 5050) |
* **Included**: the EXT real-time dubbing plugin & bridge service
  (folder `ext/`, EXT v0.4.25), plus the launch scripts
  (`Start_LiveCaption.bat` / `Start_Bridge.bat`).
* **Included**: package-local CUDA runtime and PyTorch weights; **not included**: dev & test scripts,
  meeting recordings, **cloned voices** (disabled in MiniMVP => preset
  voices only), speaker bypass (pyannote_seg / wespeaker).
* **Factory default devices**: **ASR=Intel iGPU (GPU.0), MT=Intel NPU, TTS=CUDA (NVIDIA RTX 5050)**
  (single source of truth = `DEFAULT_DEVICES` in `app/device_config.py`).
  If a **stale** `device_config.json` (written by an earlier build) is
  present in `%LOCALAPPDATA%\Confucius4LiveCaption`, the app **ignores**
  its device entries and falls back to the factory defaults, logging which
  old values were ignored (the file itself is **never deleted**).
* **ASR**: **Qwen3-ASR-0.6B**, **stateful INT8 (KV cache)** recipe
  (per-channel INT8 weights, FP16 lm_head, real `attention_mask` port).
  The same IR pair is compiled either to the iGPU (`--engine gpu_int8`)
  or to the NPU (`--engine npu_int8`).
* **Translation**: **Hy-MT2-1.8B**, **INT8-CW** (**INT8_SYM, per-channel**,
  `mt2-int8sym-cw-q`; hidden_size 2048 / 32 layers; copied from
  `hy_bench\ov\mt2-int8sym-cw-q`, 12 files / 1 812 121 487 B)
  => **this package ships INT8-CW only, INT4 is gone** (APP-107);
  default translation device: **GPU.0**.
* **Package size (measured)**: extracted **41376 files / 14232304091 B (13.255 GiB)**; the final zip size is recorded in README_zh.md.

## Run

Double-click `Start_LiveCaption.bat`, or (no device flags needed):

```
python\python.exe app\live_caption_app.py
```

> **First start**: the NPU is compiled on the fly (no blob cache is shipped)
> => the first start is slower; the cache lives in
> `%LOCALAPPDATA%\Confucius4LiveCaption`.
> **Device-level measurements for this static build**: pending; historical MiniMVP measurements removed because they do not describe Special MVP.

## Dubbing bridge (EXT)

> ✅ In this build, EXT v0.4.25 automatically supports the shipped Qwen3-ASR-0.6B (stateful) family; R2T2 assets are not required.
> `ext/bridge/engine_runtime.py` is LF-equivalent to EXT commit `4868a29`, and `player.js` has zero U+FFFD characters.
> Only static package verification was completed; no device-level EXT end-to-end smoke was run for this build.

## Licenses

See `NOTICE` and `THIRD_PARTY.md`.

## Top level of this package

`.runtime_deps`, `Diagnose.bat`, `G4_WHITELIST.md`, `NOTICE`, `README_en.md`, `README_perftest.txt`, `README_zh.md`, `Start_Bridge.bat`, `Start_LiveCaption.bat`, `THIRD_PARTY.md`, `app`, `docs`, `ext`, `models`, `package_profile.json`, `python`, `release.json`, `tools`
