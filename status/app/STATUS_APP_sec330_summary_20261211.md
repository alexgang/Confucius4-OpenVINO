# STATUS_APP §330 归档（2026-12-11）

**本文件是 `status/app/STATUS_APP.md` §330 的**当前正文块**的整块逐字归档**（为给 §331 摆位置，正文一字未改）。

- 节标题：`## §330 执行 APP-186/187/188/189/190/191（`last_ack` APP-185 → **APP-191**，2026-12-11 17:42:01）｜OV 全升 2026.5；600 s 7/7 + 环回 634.77 s；**underflow 口径未闭合、环回采集地板 99.74 % ⇒ r2 暂不交客户，已发信待裁定**｜完整证据 ⇒ `status/app/STATUS_APP_sec330_detail_20261211.md``
- 归档块字节数：**2696 B**
- 归档块 SHA256：**`2d2170c9c586668c19a70e12757b1b4ce33aeab5391b76d55fac050c168819aa`**
- 归档时间：2026-12-11 20:18:07

---
- **§0 指纹/接管**：开工 `CORRECTIONS_APP.md` 127 854 B / 13:01:26 / 44 条 / max APP-191（按 APP-191 §5 **不报 SHA**），全程只读；QQ 最新 App 信 = APP-191，无 APP-192。TAKEOVER 上会话（note「600 s PASS 7/7；环回录音在跑」）⇒ 从断点接手，未重跑 600 s。
- **§1 APP-188 已完成**：13 个环境最终全 `UPGRADED` / `check.ok` / 无冲突（dev = 2026.5.0 三件套，设备 CPU/GPU.0/GPU.1/NPU）；冻结包未动。EXT 单测 A/B 两臂 69 套 / 2037 pass / 75 fail 逐项相同、0 新失败；dev `--check` rc=0 / 18.04 s（`app188_dev_check/result.json`）。
- **§2 APP-191 §1 已完成**：r2 包 CLI 600 s（`app191_run600/app191_run600.json`）`covered_seconds=600.0`、rc=0、rows=165、丢 0 / 错 0、`p50=3.3247 s` / `p90=6.733 s`、gates **7/7 PASS**。
- **§3 APP-186 §2 / §187 / APP-191 §1 已完成、需 reviewer 复核**：只认环回录音（`app191_listen/app191_listen_loopback.json`，634.77 s）；新目录 `LiveCaption_MiniMVP_v1.2.2_r2_listen2`（3×2 400 044 B + HOWTO 1 126 B），旧目录未动。计数=ring 缺块补零：离线 13 957 次 / 595 365 ms ≠ 真播 300 次 / 11 519 ms；165 句里 82 句 ≥50 ms 静音、≥1 块 15.685 s（MISMATCH），合成器自身词间静音 245.842 s / 3310 处 ⇒ 主因非 underflow。🔴 连续音控制静音占比 0.9974 ⇒ 采集不可信，30 % 配音占比与空洞判据均不能定性产品；按 APP-186 §2 已发信，**r2 暂不交客户**，等裁定。
- **§4 APP-189 已完成**：v2.7 进程 0 后备份 8 项 / 1179 文件 / 271 014 256 B 到 `_backup_v27_ov2641_20261211`；三件套升 2026.5，2026.4 DLL 残留 0；`--check` rc=0 / 26.2 s，CUDA/NPU 各 5 句播完 5 丢 0（TTS 就绪 43.9 / 13.5 s）；两臂落盘失败是无 `.wav` 扩展名的 harness 缺陷，未回滚。
- **§5 APP-190 已完成**：git rm 暂存 10 个凭据解密脚本（普通提交、不 force）；四词词表 4/4、闸 C 6/6、闸 D 18/18 PASS；preset_B 480 044 → 336 044 B，旧件挪 `_retired\preset_B_480044_old.wav` 未删；三项待办只登记。
- **§6 APP-191 §2/§4/§5 已完成**：App 侧补 `--tts-cache-dir`（`live_caption_app.py` + `tts_service.py`），r2 不改、下次重建生效；缓存路径不含 OV 版本、文案规则未成文 ⇒ 不改名待裁定。§326 删除清单与六目录只读核对见 companion；未删未恢复，磁盘 279 GB > 50 GB。
- **§7 边界/收尾**：未签 ACCEPTED、未外发、未打包、未做 SHA；未改 `CORRECTIONS_APP.md`；旧包旧 zip 未覆盖；机器锁 FREE。收尾复核该文件 127 854 B / 13:01:26 / 44 条 / max APP-191，与开工一致（未追加）。
