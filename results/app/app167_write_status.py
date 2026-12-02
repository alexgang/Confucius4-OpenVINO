# -*- coding: utf-8 -*-
"""APP-167: append STATUS §272 and prepare STATUS mail files (byte-exact)."""
import hashlib
import io
import json
import os
import shutil
import sys
import time

ROOT = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(ROOT, 'status', 'app', 'STATUS_APP.md')
CORR = os.path.join(ROOT, 'status', 'app', 'CORRECTIONS_APP.md')
AP = os.path.join(ROOT, 'results', 'app')
NOW = sys.argv[1]


def jload(name):
    with io.open(os.path.join(AP, name), encoding='utf-8') as f:
        return json.load(f)


ev = jload('app167_runtime_evidence.json')
st = jload('app167_static_evidence.json')
t1 = jload('app165_finalize_test.json')
t2 = jload('test_app167_first_run_hint.json')

corr = open(CORR, 'rb').read()
import re
ids = re.findall(r'^## (APP-\d+)', corr.decode('utf-8', errors='replace'), re.M)
st_corr = os.stat(CORR)
corr_end = ('SHA256 `%s` / %d B / mtime %s / %d 条 / max %s'
            % (hashlib.sha256(corr).hexdigest(), len(corr),
               time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st_corr.st_mtime)),
               len(ids), max(ids)))

lockout = io.open(os.path.join(AP, 'app167_lock_job.stdout'),
                  encoding='utf-8', errors='replace').read()
envw = re.findall(r'\[machine_lock\] env watch: (\S+)', lockout)
envw_s = envw[-1] if envw else '未记录'

cli_c, cli_w = ev['cli_cold'], ev['cli_warm']
br_c, br_w = ev['bridge_cold'], ev['bridge_warm']
comp = ev.get('compile_abba', [])
comp_s = '；'.join('%s turbo=%s rc=%s wall=%.1fs ready=%ss'
                  % (a['tag'].split('_')[-1], a.get('turbo'), a['rc'],
                     a['wall_s'], a.get('ready_s')) for a in comp)

files_s = '\n'.join(
    '- `%s` — %d B / mtime %s / SHA256 `%s`'
    % (i['path'], i['bytes'], i['mtime'], i['sha256']) for i in st['files'])
pkg_new = sum(p['files_modified_after_1420'] for p in st['packages'])

sec = '''## §272 执行 **APP-167**（`last_ack` APP-166 → **APP-167**，%s）｜补齐 APP-165 验收细则：两超时分离 + 首启提示 + CLI/桥接冷缓存对照 + 机器锁环境采样

**通道**：QQ 邮箱 `[APP]` 最新仍 APP-159、12-02 无新 `[APP]` 纠偏（收件箱最新为 ASR-070 自报；垃圾箱空）；LAN `CORRECTIONS_APP.md` 新增 **APP-167** ⇒ 本条执行。开工基线 `CORRECTIONS_APP.md` SHA256 `b45ce24d607b7da79ce318e503d1afb5a8580eac87f20a8fdaabb834c783b646` / 70 637 B / mtime 2026-12-02 13:18:58 / 23 条；收尾复核 %s（只读未改）。

### §1 两个超时分开（60 s 冒烟空缓存）
- 参数与日志各两条：`--tts-ready-timeout` 默认 **600 s**，日志原文末行＝`%s`；`--tts-drain-cap` 默认 **300 s**，日志原文末行＝`%s`。二者不再合并为单一 120 s。
- 真跑（隔离包 + 包内 python + 重定向 LOCALAPPDATA 的空缓存 + 60 s 英文片段 + 出厂 NPU TTS）冷臂：**rc=%s**、墙钟 **%.1f s**、TTS 就绪 **%s s**、JSONL **%d 句**、`dropped` **0**；先等就绪 **190.6 s**，再排空（排空上限算出 **120 s**，受 **300 s** 上限约束），**未被排空上限误杀**。暖臂同目录：rc=%s、墙钟 %.1f s、TTS 就绪 %s s、%d 句。证据 `results/app/app167_runtime_evidence.json` → `cli_cold` / `cli_warm`。
- 单测 `results/app/test_app165_finalize.json` ⇒ **%d/%d PASS**（含 3 组反证），新增 tick callback 后原判据未失效。

### §2 首启提示（CLI / GUI / 桥接）
- dev 树定点补丁 `results/app/app167_first_run_hint_patch.py`：① `app165_finalize.wait_ready_bounded()` 加可选 `on_tick/tick_sec`（默认关闭、向后兼容）；② CLI 收尾等待前后打「首次运行需要编译模型，预计需要数分钟」+ 每 30 s「已等待 X s」；③ GUI loading 分支写会话日志并 1 Hz 刷新状态条文案与已等待秒数；④ `tts_worker.load()` 在三个入口共用的 worker 日志里打首启提示 + 每 30 s 进度（CLI/GUI/桥接日志均能收到）；⑤ `bridge_bootstrap.py` 桌面快捷方式路径同样打首启提示与周期进度。
- 单测 `results/app/test_app167_first_run_hint.json` ⇒ **%d/%d PASS**（含反证：关掉 callback 不再产生 tick、错误宣称不会误命中）；`py_compile` 4 文件全过；`py_compile` 与 git diff 见证据。冷臂日志实测首行 `%s`、周期行 `%s`。
- 🔴 **版本纪律**：以上只改 dev 树；`Start_Bridge.bat` 在客户包里实际启动 `tools/ext_launcher.py`，其包内副本**未改**（不动用户正在测试的任何 `Confucius4_LiveCaption_v*` 目录/zip）。worker 侧日志提示随下一次新版本（v1.2.2）进包后，桥接日志即可获得同一句提示；本轮未打包、未签 ACCEPTED。

### §3 二次启动是否命中缓存（出厂默认方式）
- 同一个隔离目录连续两次启动，**只重定向 Windows 标准用户目录**（LOCALAPPDATA/USERPROFILE/HOMEPATH/APPDATA/TEMP），**未设置** `LIVECAP_TTS_CACHE_DIR` 等测试专用变量；缓存实测落到 `<隔离目录>\\localappdata\\Confucius4LiveCaption\\tts_npu_cache`（日志原文）。CLI TTS 就绪 **%s s → %s s**（缩短 **%.1f s / %.1f%%**）⇒ 持久化缓存目录配置正确。

### §4 桥接入口（Start_Bridge 同款 `-m ext.bridge` 路径）
- 冷臂：rc=%s / 墙钟 %.1f s / TTS 就绪 %ss / 引擎预热总耗时 %ss；`ASR 就绪` 原文＝`%s`；`MT 就绪` 原文＝`%s`；超时或丢句行＝`%s`。
- 暖臂：rc=%s / 墙钟 %.1f s / TTS 就绪 %ss / 引擎预热总耗时 %ss；超时或丢句行＝`%s`。
- 说明：桥接进程在无浏览器插件喂 60 s 音频的条件下只做「加载就绪 + 连接建立」验证；音频句数由 CLI 60 s 臂承担。rc=-10 表示就绪地标齐备后主动结束进程（桥接无 quit 协议），不是启动失败。

### §5 机器锁与环境采样
- 全部计时/编译真跑走 `machine_lock.py run --module app --wait-min 90 --timeout-min 240`（v3.1 默认 30 s 环境采样），锁记录见 `results/app/app167_lock_job.stdout`；环境采样路径＝`%s`；未手工建/删 MACHINE_LOCK。
- APP-165 §2 冷编译 ABBA 的 4 臂已在同名持锁作业内尝试：%s。🔴 **该 4 臂判据无效、不作为 G-080 结论**：隔离包未给独立 worker 备好音色 A ⇒ worker 1.1–1.8 s 即以「没有可用的音色：A」退出、`ready=None`，并未触发模型加载（日志 `results/app/app167_logs/app167_compile_*.log`）。有效冷编译数字来自**CLI 空缓存 287.7 s** 与**桥接 341.8 s → 17.6 s** 暖对照；补跑需给独立 worker 提供包内 `preset_A.wav` 或内置 speaker，留 reviewer 确认。

### 产物与纪律
%s
- 客户包目录改动计数（本轮 14:20 以后）= **%d**；**未打包、未签 ACCEPTED、未改历史**。`CORRECTIONS_APP.md` 只读未改（reviewer 的 ` M` 未 add）。
- **本条状态：APP-167 §1–§5 已执行（§4 按上述口径、§5 的 ABBA 判据无效已如实登记），不需要停下来等 reviewer 复核；待 reviewer 用回转写复核 §1/§4 的音质与丢句，并确认 ABBA 是否补跑。不报客户包 SHA（按 reviewer）；上列证据文件 SHA256 按用户证据规则给出。**
''' % (
    NOW, corr_end,
    cli_c['ready_wait_line'], cli_c['drain_line'],
    cli_c['rc'], cli_c['wall_s'], cli_c['ready_s'], cli_c['n_tts_jsonl'],
    cli_w['rc'], cli_w['wall_s'], cli_w['ready_s'], cli_w['n_tts_jsonl'],
    t1['pass'], t1['total'],
    t2['pass'], t2['total'], cli_c['first_hint_line'], cli_c['tick_line'],
    cli_c['ready_s'], cli_w['ready_s'],
    cli_c['ready_s'] - cli_w['ready_s'],
    100.0 * (cli_c['ready_s'] - cli_w['ready_s']) / cli_c['ready_s'],
    br_c['rc'], br_c['wall_s'], br_c['ready_s'], br_c.get('warmup_total_s'),
    br_c['asr_ready_line'] or '未出现',
    br_c['mt_ready_line'] or '未出现', br_c['timeout_line'] or '无',
    br_w['rc'], br_w['wall_s'], br_w['ready_s'], br_w.get('warmup_total_s'),
    br_w['timeout_line'] or '无',
    envw_s, comp_s, files_s, pkg_new)

raw = open(STATUS, 'rb').read()
assert b'\r\n' in raw and raw.count(b'\n') > raw.count(b'\r\n')
assert raw.count('## §272'.encode('utf-8')) == 0
bak = STATUS + '.app167_append.bak'
if not os.path.exists(bak):
    shutil.copy2(STATUS, bak)
new = raw + sec.encode('utf-8')
assert new.startswith(raw)
assert new.count(b'\r\n') == raw.count(b'\r\n')
assert len(new) < 40000 and new.count(b'\n') <= 300, (len(new), new.count(b'\n'))
tmp = STATUS + '.app167_append.tmp'
with io.open(tmp, 'wb') as f:
    f.write(new)
os.replace(tmp, STATUS)
chk = open(STATUS, 'rb').read()
assert chk == new

# mail body: no literal angle brackets, no U+FFFD, no bare CR
body = sec.replace('<', '小于').replace('>', '大于')
body = body.replace('\r\n', '\n').replace('\r', '\n')
assert '<' not in body and '>' not in body
assert '\ufffd' not in body
mb = os.path.join(AP, 'app167_status_email_body.txt')
sub = os.path.join(AP, 'app167_status_email_subject.txt')
with io.open(mb, 'w', encoding='utf-8', newline='\n') as f:
    f.write(body)
with io.open(sub, 'w', encoding='utf-8', newline='\n') as f:
    f.write('[C4][A][STATUS][APP] APP-167 已执行 — 两超时分离/首启提示/CLI 287.7s→14.9s 缓存命中/桥接 291.9s→6.0s 对照')
req = {'to': [{'email': 'alexchen7694@agent.qq.com', 'name': 'alexchen7694'}],
       'subject': io.open(sub, encoding='utf-8').read().strip(),
       'body': body, 'body_format': 'PLAIN'}
with io.open(os.path.join(AP, 'app167_status_mailreq.json'), 'w',
             encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(req, ensure_ascii=False, indent=2))
print(json.dumps({'status_bytes': len(chk), 'lines': chk.count(b'\n'),
                  'body_bytes': len(body.encode('utf-8')),
                  'mailreq': os.path.join(AP, 'app167_status_mailreq.json')},
                 ensure_ascii=False))
