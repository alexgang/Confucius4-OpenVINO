# §264 用户请求：SpecialMVP 按最新改动出 v1.0-sp6（2026-11-30 15:22；`last_ack` 仍 APP-160）

## §264.1 交付物

- 新目录：`C:\Users\Trekker-PTL\Confucius4_LiveCaption_SpecialMVP_v1.0-sp6`（41,376 个文件 / 14,232,303,132 B）。
- 新 zip：`C:\Users\Trekker-PTL\shared\specialmvp\Confucius4_LiveCaption_SpecialMVP_v1.0-sp6.zip`（14,244,768,228 B，41,376 个条目，mtime 2026-11-30 15:20:06）。
- zip SHA256：`9844cb0bc0691ff8dd8794ff624204e8b9d3aefea9fc6364eef7c20b9d165794`。
- 旧 `Confucius4_LiveCaption_SpecialMVP_v1.0-sp5/` 与 sp1 的 14,244,490,059 B zip 均保留；构建前后元数据逐项一致，未覆盖、未删除、未原地修改。

## §264.2 改动边界

- 以 sp5 为只读基线复制；同步仓库 HEAD `31facb6` 中 10 个「已跟踪且有包内对应文件」的 App Python 文件：`asr06b_stateful_backend.py`、`device_config.py`、`live_caption_app.py`、`npu_delivery_backend.py`、`package_profile.py`、`translator.py`、`tts_engine.py`、`tts_engine_patch.py`、`tts_service.py`、`tts_worker.py`。
- 内嵌 EXT 由 v0.4.16（`7a92f12`）升到 reviewer 从 MiniMVP v1.2.1 zip 复核过的 v0.4.25（`4868a29d2d8bf46dd97f6e76ce2f7720968b82a8`）；`engine_runtime.py` 与提交源码 LF 归一化后逐字节一致，`player.js` 的 U+FFFD 数为 0。EXT v0.4.26/0.4.27 未验收工作不纳入。
- README 中残留的 sp4/MiniMVP rc11 身份、EXT v0.4.8 以及「EXT ASR 不支持 0.6B」旧说明已按 v0.4.25 更正；`pyvenv.cfg` 与 `app/MANIFEST.json` 的绝对路径重定位到 sp6。
- **模型资产、出厂设备组合（ASR=GPU.0 / MT=NPU / TTS=CUDA）和 CUDA PyTorch TTS 后端保持不变**；未加入未跟踪诊断脚本，未吞并其他模块产物。

## §264.3 验收

- 构建静态验收 PASS：10 个 App 文件同步后与 dev 逐字节一致；96 个模型文件与 MANIFEST 逐条 SHA256 一致且反向集合闭合；语速上限 1.70、就绪前队列不按时间丢句；`profile=specialmvp`、`allow_cuda=true`；产品自有文本 U+FFFD、`.pyc`、黑名单均为 0。
- 出包前 `--check-only` 闸门 PASS：验收证据属于 sp6，包内容绑定 38 个文件（tree_digest `cf03ab5c…`），模型绑定 8 个模型 / 96 个文件逐条重算一致。
- 两遍 zip 体积 `[14244768228, 14244768228]` 收敛；`.pyc`/黑名单 0/0。独立验包 17/17 PASS，含 zip 全量 CRC、条目集合与目录一致、README 最终体积回填、验收绑定未漂移、旧包元数据未变。
- **未跑设备推理、计时或整链冒烟，未取 MACHINE_LOCK，未调 MiniMax，未签 ACCEPTED**；该留项已写入验收证据 `NO_RUNTIME_SMOKE`，待目标机功能检查后再裁定。

## §264.4 证据指纹（7 件）

| 文件 | 字节 | mtime | SHA256 |
|---|---:|---|---|
| `results/app/specialmvp_sp6_build.py` | 28,380 | 15:04:49 | `e2fdfab3583eaaca6d5b138952028b335ced276f117a07244b88e7d66441ee64` |
| `results/app/specialmvp_sp6_build.json` | 5,114 | 15:08:25 | `56e403751869de4ae2628ad5bc7e464a38ea5fcc4c3fe9efc3118581cfff1229` |
| `results/app/specialmvp_sp6_acceptance.json` | 6,975 | 15:08:25 | `49acfecd75e582f4aab451b44d96d05e170d7360fd691217ba1bb3466c2e04e5` |
| `results/app/specialmvp_sp6_zip.json` | 4,609 | 15:20:10 | `84b47c75faca710301670b6065eab6a3460f1995bf19204ec2ef78ccafc85845` |
| `results/app/specialmvp_sp6_verify_zip.py` | 6,886 | 15:21:17 | `a8e9c12d3b1e8fb715b26ff03ee706d9275de764640d9e7faf8bad2c5ec0788c` |
| `results/app/specialmvp_sp6_zip_verify.json` | 1,876 | 15:21:59 | `bbc73630335c16bfa650af4fd565edb0740574c41ade6dfdb705d1f989bbd77d` |
| `shared/specialmvp/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6.zip` | 14,244,768,228 | 15:20:06 | `9844cb0bc0691ff8dd8794ff624204e8b9d3aefea9fc6364eef7c20b9d165794` |

## §264.5 纪律

- 打包由用户明确请求触发；新版本号、新目录、新 zip，未使用 `--same-version`，未覆盖旧包。打包脚本启动不改源目录名，因此不存在中止后白吃版本号的问题。
- 构建、验收、zip 与独立验包的产生脚本均已一并入库；证据 JSON 使用逐文件 `-text` 保护原始字节。
- APP-160 的「不重打 MiniMVP zip、不改 MiniMVP 包、不签 ACCEPTED」仍成立；本节的 zip 属于独立产品形态 SpecialMVP，不替代 MiniMVP 的 reviewer 验收。
