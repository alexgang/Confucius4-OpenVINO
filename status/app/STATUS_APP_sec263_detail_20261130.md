# §263 执行 APP-160（last_ack APP-159 → APP-160，2026-11-30 14:31）

## §263.1 共享工作树清理与提交

- commitA＝`6ba8f03eee0b0c19007e17323954a24b725c4c83`（`App APP-160 §1: clean shared worktree and preserve evidence bytes`），逐文件暂存 85 个文件；本次按 APP-160 §1 的一次性例外提交 reviewer 追加的两个 status 文件，未吞并其他模块产物。
- 验收命令 `git status --short -- status/app .tmp_recover_app .tmp_new_backlog.py` 输出为空。
- 独立验证：ignore 5/5 PASS；§261/§262 压缩还原 4/4 PASS。`CORRECTIONS_APP.md` 保持 51,442 B、mtime 2026-11-30 09:09:39、SHA256 `28eb4550540d5ded3b94e7d63507b74d24dfb1acb923ddd40d1eddc7231c7c55`，agent 未改其正文。
- 两个 status 文件的 index blob 均等于磁盘原始字节；另修复 `app283_app071_diag_evidence.json` 的逐文件 `-text` 后，其 blob SHA256 与 app290 已公布的 `2c10fc78f1752095c0e8118ca2fcdfcc323293d1432b444f6ee02637af405516` 相同。

## §263.2 更正 §261/§262 的 EXT 版本旧说法

- **撤回**§261/§262「MiniMVP v1.2.1 仍钉 EXT v0.4.21 `b2a4978`」的说法。按 APP-160 §2 并直接只读复核 zip：`ext/extension/manifest.json`、`ext/bridge/version.py` 与 `release.json.ext.version` 均为 **0.4.25**；对应 EXT commit `4868a29d2d8bf46dd97f6e76ce2f7720968b82a8`，`player.js` 的 U+FFFD 数为 0。完整版 v2.6 的 EXT v0.4.21 是另一产品包的信息，未一并误改。

## §263.3 release.json 残留只登记

- MiniMVP v1.2.1 包内 `release.json` 的 `v1.2_changes[3]` 仍写「EXT 升级到 v0.4.24」，而同文件 `ext.version=0.4.25`。按 APP-160 §3，本轮只登记，留待下次 MiniMVP 出包修正；未重打 MiniMVP zip、未改包、未签 ACCEPTED。

## §263.4 发版后改进登记

1. bridge 的 stats 消息向客户端导出 `tts_resynth`、`tts_resynth_failed`、`tts_nan_cut`，使三轮 `bgkeep_e2e.json.stats_full` 可直接验收，不再只靠日志 grep。
2. 为 0.3 s 静音兜底新增独立的 `tts_silence_fallback`，不与截短兜底共用 `tts_resynth_failed`。
3. 拆分 `tts_runaway` 的音频超长、引擎异常和空音频计数。以上仅登记，未越权修改另一工作分支上的 EXT 代码。

## §263.5 证据与纪律

- commitA 证据：`status/app/STATUS_APP_sec263_commitA_20261130.json`，1 个文件，2,200 B，mtime 2026-11-30 14:31:49，SHA256 `6571dcaef915bafa237256376105c8eb3485937428f2c2fd6629da42c36bdbc2`。
- 本轮未跑推理或计时，未取 MACHINE_LOCK，未调 MiniMax；不改任何客户包。SpecialMVP 新版本是用户另行明确授权的独立任务，不属于 APP-160 的 MiniMVP 禁改范围。
- T-MAIL-003：STATUS 邮件正文 `STATUS_APP_sec263_email_body_20261130.txt` 先在 commitB `614e203` 入库，再从磁盘直连发送；已发件箱取回 `msg_lcLCcePTidSRBoKn0Q-lMsEpAonpitLbmFUT7A5dnzGGDQ`：`STATUS_APP_sec263_mailcheck_20261130.json` 的 12 项有效判据全 PASS（规范化后正文等价＝True；服务端 HTML 取回字节相同＝False，按两层口径如实登记；三地标按 §263 参数化＋独立反证组）。发送结果 1,031 B／14:46:38／`0c0b69e8…`；复核证据 1,931 B／14:48:40／`e2724a89…`；产生脚本 5,802 B／14:48:28／`014a6f97…`，三个文件与脚本一并入库。
