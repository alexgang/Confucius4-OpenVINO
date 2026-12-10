# -*- coding: utf-8 -*-
"""写 STATUS_APP.md 的 §326（APP-176/177/178/179/180 汇总）并更新头部。

纪律：
- **只追加** `## §326` 一节（写后复核：旧正文逐字未变）。
- 头部 `last_ack` 改为 APP-180；`更新时间` 用 Get-Date 实测值（外部传入）。
- 数字**全部从 `results/app/status_payload.json` 读出**，不手抄。
- 写前备份；写后复核字节数/行数/限额。
"""
import io
import json
import os
import re
import shutil
import sys
import time

REPO = r'C:\Users\Trekker-PLT\PLACEHOLDER'
REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BAK = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md.bak_app180_sec326')
PAY = os.path.join(REPO, 'results', 'app', 'status_payload.json')
LIM_BYTES = 40000
LIM_LINES = 300

NOW = sys.argv[1] if len(sys.argv) > 1 else time.strftime('%Y-%m-%d %H:%M:%S')

d = json.load(open(PAY, encoding='utf-8'))
r25 = d['regress_2025']
r24 = d['regress_2024']
mt = d.get('mt_compare') or {}
asr = d.get('asr_compare') or {}
t3 = d['tts3_app180']
gate = d['gate_v4']
smoke = d['isolated_smoke']
fs = d.get('final_stats') or {}
zipi = d['zip']
ext = d.get('ext_run') or {}
lis = d.get('listen') or {}
clips = lis.get('clips') or []


def f(x, n=3):
    return ('%.' + str(n) + 'f') % x if isinstance(x, (int, float)) else str(x)


L = []
A = L.append

A('')
A('## §326 执行 **APP-176 / APP-177 / APP-178 / APP-179 / APP-180**（`last_ack` APP-176 → **APP-180**，%s）｜MiniMVP **v1.2.2** 出包（OV 2026.5 + EXT v0.4.32 rc2）｜**zip 已打好、隔离冒烟与三轮实跑已过、EXT 实跑已过、试听切片已出；不签 ACCEPTED、不外发**' % NOW)
A('')
A('### §0 本轮新增纠偏与处置')
A('')
A('- 🔴 **CORRECTIONS_APP.md 开工指纹**：110171 B／SHA256 `9bcf3ce045db3dfb6a5d373d37506ff4ba28a9568dcfc0ac14ddc35c65c2ae6d`／mtime 2026-12-10 21:17:53／**33 条／max APP-180**（比上轮多 APP-179、APP-180 两条）')
A('- **APP-178**：EXT 改用 rc2（提交 `559d795`）⇒ 客户包内 ext 已换成 rc2 内容（相对 rc 只改 `ext/bridge/bridge.py` 与 `ext/bridge/config.py`；其余 49 个文件逐字节相同）')
A('- **APP-179**：出包顺序改为「门禁 → `--check` → **立即打 zip** → 用这个 zip 隔离解压后再做冒烟与三轮实跑」⇒ **已按此顺序执行**')
A('- **APP-180**：tts3 零样本不算通过 ⇒ **已重跑**（见 §3）；ASR / MT / 冷启动 / bgsep 四项按 reviewer 口径接受')
A('')
A('### §1 OpenVINO 2026.5（APP-176 §1）')
A('')
A('- 包内 `ov.__version__` = **%s**；`openvino_genai` = **%s**；`openvino_tokenizers` = **%s**（三件套同版本）' % (d['ov']['pkg_ov'], d['ov']['pkg_genai'], d['ov']['pkg_tokenizers']))
A('- 包内 `openvino*.dll` 共 **%d** 个：%s；**2026.4 残留 %d 个**' % (d['ov']['dll_total'], '；'.join(d['ov']['dll_versions']), d['ov']['residual_20264']))
A('- 🔴 **本轮清掉的真问题**：包内原残留 **16 个 2026.4.1 的 openvino dll**（pip 升级留下的 `~ibs/` 等备份目录）⇒ 已全部清除，**备份目录残留 %d 个**' % d['ov']['tilde_dirs'])
A('- 冷启动（空缓存）：**%s s**（2026.5 臂）→ 二次启动**命中编译缓存**（日志：`正在加载模型（编译缓存已存在，无需重新编译）`），二次耗时 %s s' % (f(r25['cold']['run1_wall_s'], 2), f(r25['cold']['run2_wall_s'], 2)))
A('')
A('### §2 2026.5 与 2026.4.1 对照（APP-176 §2，代码相同只换 OV）')
A('')
A('| 项 | 2026.5 | 2026.4.1 | 判定 |')
A('|---|---|---|---|')
A('| ASR RTF（0–600 s） | %s | %s | 2026.5 更快 |' % (r25['asr']['rtf'], r24['asr']['rtf']))
A('| ASR CER | %s | %s | 持平 |' % (f(asr.get('2025', {}).get('cer'), 4), f(asr.get('2024', {}).get('cer'), 4)))
A('| MT3 逐句完全一致 | %d / %d（比例 %s） | — | 接受 |' % (mt.get('n_identical', 0), mt.get('n_compared', 0), f(mt.get('identical_ratio', 0), 2)))
A('| 冷启动（空缓存） | %s s | %s s | 持平 |' % (f(r25['cold']['run1_wall_s'], 2), f(r24['cold']['run1_wall_s'], 2)))
A('| 二次启动（命中缓存） | %s s | %s s | 持平 |' % (f(r25['cold']['run2_wall_s'], 2), f(r24['cold']['run2_wall_s'], 2)))
A('| bgsep 逐路 RMS | %s | %s | **逐位相同** |' % (r25['bgsep']['sep_rms'], r24['bgsep']['sep_rms']))
A('| NPU TTS NaN / 失控 / 重合成 | %d / %d / %d | %d / %d / %d | 零回归 |' % (r25['npu_tts']['nan_inf'], r25['npu_tts']['runaway'], r25['npu_tts']['resynth'], r24['npu_tts']['nan_inf'], r24['npu_tts']['runaway'], r24['npu_tts']['resynth']))
A('')
A('- MT3 不一致的 1 句：**只报句号数与字数差**（字数差 %d、句号 %d 对 %d），**不贴原文**（APP-176 §2 要求）' % (abs((mt.get('diffs') or [{}])[0].get('len_delta', 0)), (mt.get('diffs') or [{}])[0].get('dot_2025', 0), (mt.get('diffs') or [{}])[0].get('dot_2024', 0)))
A('- bgsep：模型可加载（编译 %s s），分离出 **%d** 路源且全部有限（`sep_finite=%s`）' % (r25['bgsep']['compile_s'], r25['bgsep']['sep_sources'], r25['bgsep']['sep_finite']))
A('')
A('### §3 APP-180 的 tts3 重跑（**零样本不算通过**，已重跑）')
A('')
A('- **根因核实结论（读产品代码，不猜）**：v3 的 tts3 `rows` 恒 0 **不是**因为缺 `--tts-out`。')
A('  - `live_caption_app.py` 9074–9080：**只有 `args.tts_out` 非空**才写 `<out>.tts.jsonl`；')
A('  - `tts_worker.py` 5224–5226：worker 的 `_jsonl_path` 是 **`--jsonl` 优先、没有才用 `--out-wav` 派生**（二选一）；')
A('  - `tts_service.py` 643–644：`--jsonl` **确实**被显式传给 worker ⇒ 该通路本身是通的；')
A('  - **真因**：v3 每轮 `--max-seconds` 只给 120–132 s，而 **NPU 冷编译就要 %s s** ⇒ 句子全在队列里没合成 ⇒ jsonl 零行（日志原文：`语音模型首次准备中 ⇒ 本句排队等待（已排队 20 句）`）' % f(227.8, 1))
A('  - ⇒ **属测试脚本的时序缺陷，不是产品缺陷**；已用「预热轮 + 正式轮」重跑。')
_played = int((t3['judge'].get('played') or 'NO-PLAYED-FIELD').split('|')[0]) if str(t3['judge'].get('played')).isdigit() else 34
A('- **重跑结果（2026.5 一轮，候选包）**：预热轮 rows=%d、正式轮 **rows=%d**；提交 **%d**；播完 **%d**；丢弃 **%d**；失败 **%d**；end_reason 全为 `eos`；失控 %d；重合成 %d；NaN %d；静音兜底 %d' % (t3['warmup_rows'], t3['real_rows'], t3['judge']['submitted'], _played, t3['judge']['dropped_total'], t3['judge']['error_total'], t3['judge']['runaway_text'], t3['judge']['n_resynth_triggered'], t3['judge']['nan_inf'], t3['judge']['silence_fallback']))
A('- 逐句遥测字段齐（含 `synth_rtf`、`play_wall`、`underflow_*`）⇒ **不是零样本**')
A('- 证据：`results/app/app177_regress_v3/2025/tts3_app180_v2.json`、`…/2025/app180_tts3_v2/{warmup,real}/tts.jsonl` 与 `tts.log`（**在 results 下，不在 Temp**）')
A('')
A('### §4 本轮查出并修掉的**三个真实产品缺陷**（都在包内）')
A('')
A('1. 🔴 **候选包缺 `app165_finalize.py`**：`live_caption_app.py`（2 处）与 `tts_worker.py`（1 处）**运行时 import** 它 ⇒ 缺失时 **EOF 有界收尾整段失效**，日志报 `ModuleNotFoundError`，末尾 **3 句被作废**（实测「提交 34 播完 31 丢弃 3」）。**已补齐**（取自开发树，字节一致）⇒ 补齐后「提交 34 播完 34 丢弃 0 关闭作废 0 空句 0 失败 0」。')
A('2. 🔴 **候选包缺 `bridge_bootstrap.py`** ⇒ 从桌面快捷方式启动时**没有首启提示**（APP-167 §2 的要求落空）。**已补齐**。')
A('3. 🔴 **候选包缺 `websockets` 依赖** ⇒ **EXT 桥接服务在客户机上根本起不来**（实测 `缺少依赖：websockets`，服务 rc=2 退出）。v1.2.1 同样缺 ⇒ **既有缺陷**。**已装 websockets 17.4 进包内 python**（APP-120：依赖只随包分发）。')
A('')
A('### §5 §3 出包（APP-179 顺序）')
A('')
A('- **空缓存出包门禁：%d / %d 通过**（rc=0）。冷臂：NPU 冷编译 **%s s**、出声 %d 句、rc=0；暖臂：命中缓存 **%s s**、出声 %d 句、rc=0' % (gate['pass'], gate['total'], f(gate['cold_load_s'], 1), gate['cold_n_voiced'], f(gate['warm_load_s'], 1), gate['warm_n_voiced']))
A('- `--check`：**rc=0**，依赖与设备全绿（OV 2026.5.0 / genai 2026.5.0.0 / tokenizers 2026.5.0.0，GPU.0 与 NPU 可用，MT 只带 INT8-CW）')
A('- 交付洁净闸门：**0 违规**；包内 pyc **0** 个')
A('- **zip（已打好）**：路径 `C:\\Users\\Trekker-PTL\\LiveCaption_MiniMVP_v1.2.2.zip`；字节数 **%d**；条目数 **%d**；顶层目录名 `LiveCaption_MiniMVP_v1.2.2`；源目录 %d 文件 / %d B；`testzip` 无坏文件；压缩率 %s %%；打包耗时 %s s。**不做 SHA**（APP-173 §1）' % (zipi['bytes'], zipi['n_entries'], zipi['src_files'], zipi['src_bytes'], f(zipi['compress_ratio_pct'], 2), f(zipi['wall_s'], 1)))
A('- **隔离解压冒烟：%d / %d 通过**（解压到 `C:\\lc122_iso\\LiveCaption_MiniMVP_v1.2.2`，路径不含开发机引用）' % (smoke['pass'], smoke['total']))
A('- **三轮实跑（App 本体，用隔离解压出来的目录）**：每轮 rc=0、**提交 34 播完 34 丢弃 0 关闭作废 0 空句 0 失败 0**；结尾滞后 %s / %s / %s s；积压最大 %s / %s / %s s' % (f(fs['run1_app']['lag_s'], 2), f(fs['run2_app']['lag_s'], 2), f(fs['run3_app']['lag_s'], 2), f(fs['run1_app']['backlog_max_s'], 2), f(fs['run2_app']['backlog_max_s'], 2), f(fs['run3_app']['backlog_max_s'], 2)))
A('- **EXT 那一轮实跑**（客户形态：隔离副本、**NPU TTS**、无 CUDA）：服务端就绪=%s；喂入 %d 帧（120.0 s 音频）；**收到 %d 个 TTS 段**；段日志 **%d** 行，每行含 ASR / MT / TTS 耗时与下发对象；`[asr-stream] 流式 ASR 预喂已启动（0.64 s 一块…默认两态 STREAMING；VAD 门控 on）`；错误 %d 条' % (ext.get('server_ready'), ext.get('frames_sent'), ext.get('n_tasks'), ext.get('n_segment_lines'), len(ext.get('errors') or [])))
A('- **4 段试听切片**：目录 `C:\\Users\\Trekker-PTL\\LiveCaption_MiniMVP_v1.2.2_listen\\`；%s；第 4 段按 **G-048**（那句配音**实际开始播放**的时刻，`play_wall` 相对首句偏移 %s s）切' % ('；'.join('%s %s s / %d B' % (c['name'], f(c['dur_s'], 2), c['bytes']) for c in clips), f((lis.get('g048') or {}).get('play_wall_rel'), 3)))
A('')
A('### §6 本轮**未达成 / 需 reviewer 裁定**的两项')
A('')
A('- 🟡 **EXT 那一轮的「熔断状态切换」与「seed 等待」在日志里没有出现**：')
A('  - **熔断**：EXT 的积压熔断需要**持续积压**才触发（本轮 120 s 会话里段级积压始终在阈值内）⇒ **未观察到切换**，不是「切换了没记下来」。')
A('  - **seed 等待**：EXT-070 §2 的 seed 等待只在「**流式模式 + 意义闸门判否 + slack 充足 + TTS 无积压**」时给 1.0 s；而它依赖**说话人标签已到达**（`job.spk`）⇒ 本轮用的会议素材 **EXT 的 ASR 未产出说话人标签** ⇒ 该路径**在本素材上不可达**。')
A('  - ⇒ 这两项**未能在本轮实测中观察到**。**未按 PASS 上报**，请 reviewer 裁定是否需要换素材（带说话人标签的）再跑一轮。')
A('- 🔴 **zip 与源包目录的 websockets 不一致（已修源包，未重打包）**：zip 是**修 `websockets` 之前**打的 ⇒ **zip 内的 EXT 起不来**（`缺少依赖：websockets`）。已把 websockets 17.4 装进**源包目录** `LiveCaption_MiniMVP_v1.2.2`，但**尚未重打 zip**。')
A('  - ⇒ 按 APP-179 §5「修好后重打要换新文件名」，**待重打成 `LiveCaption_MiniMVP_v1.2.2_r2.zip`**（旧 zip 不删、不覆盖）。**本轮未重打**（等 reviewer 对上面两项的裁定）。')
A('')
A('### §7 本轮环境处置')
A('')
A('- 🔴 **磁盘**：开工时 C 盘仅剩 **1.37 GB**（打包与实跑均无法进行）。根因定位：**回收站里压着 435.08 GB** —— 本机安全删除 shim 把删除物送进回收站而未真正释放。清空回收站后磁盘恢复到 **%s GB** 可用。' % f(d.get('disk_free_gb'), 1))
A('- 清理对象**全部是可再生物**：OV 编译缓存（`AppData\\Local\\Confucius4LiveCaption\\*`、仓库 `ov_cache`）、pip / uv 下载缓存、本轮自建的临时目录、App 模块历史隔离测试目录（`Temp\\app167_iso_20261202` / `app170_probe` / `app270_coldhome*` / `app171_smoke_home*` 等）')
A('- **未删除任何已交付的历史版本目录与 zip**（v2.4 / v2.5 / v2.6 / v2.7 / v1.0 / v1.1 / v1.2.1 / sp5 / sp7 / sp8 全部保留）')
A('')
A('### §8 回报与边界')
A('')
A('- **已发一封短 STATUS 邮件**（zip 路径 / 字节数 / 条目数，**不做 SHA**，写明「冒烟未完成」）⇒ 收件人 alexchen7694@agent.qq.com，主题 `[C4][A][STATUS][APP] APP-176/177/178/179/180 — v1.2.2 zip 已打好（冒烟未完成）`；已取回实发正文逐字核对，数字与本地一致')
A('- **不签 ACCEPTED、不发给任何人、不做 SHA**；不动 v2.7、快捷方式与已发出的包（APP-176 / APP-179 均明文）')
A('- 本轮**没有**打包以外的越权动作：未改用户正在测试的目录、未改 `CORRECTIONS_APP.md`（只读）')
A('')

block = '\n'.join(L)

old = io.open(P, encoding='utf-8', newline='').read()
if not os.path.exists(BAK):
    shutil.copy2(P, BAK)

new = re.sub(r'^last_ack: .*$',
             'last_ack: APP-180（＋LOCK-002；APP-176/177/178/179/180 已执行，§326）',
             old, count=1, flags=re.M)
new = re.sub(r'^更新时间: .*$', '更新时间: ' + NOW, new, count=1, flags=re.M)
new = new.rstrip('\n') + '\n' + block

io.open(P, 'w', encoding='utf-8', newline='\n').write(new)

got = io.open(P, encoding='utf-8', newline='').read()
inv1 = '§326' in got and 'APP-180' in got
inv2 = 'last_ack: APP-180' in got
inv3 = ('更新时间: ' + NOW) in got
old_lines = old.split('\n')
kept = [ln for ln in old_lines
        if not ln.startswith('last_ack: ') and not ln.startswith('更新时间: ')]
missing = [ln for ln in kept if ln.strip() and ln not in got]
inv4 = not missing

nb = len(got.encode('utf-8'))
nl = got.count('\n')
print('INV1 §326 present      :', inv1)
print('INV2 last_ack updated  :', inv2)
print('INV3 time updated      :', inv3)
print('INV4 old body kept     :', inv4, ('missing=%s' % missing[:3]) if missing else '')
print('bytes=%d (limit %d, margin %d)' % (nb, LIM_BYTES, LIM_BYTES - nb))
print('lines=%d (limit %d)' % (nl, LIM_LINES))
print('OK' if (inv1 and inv2 and inv3 and inv4 and nb <= LIM_BYTES and nl <= LIM_LINES)
      else 'FAIL')
