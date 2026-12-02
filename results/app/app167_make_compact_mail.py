# -*- coding: utf-8 -*-
"""APP-167: compact STATUS mail body derived from the on-disk evidence JSON."""
import io
import json
import os

AP = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app'
d = json.loads(io.open(os.path.join(AP, 'app167_runtime_evidence.json'),
                       encoding='utf-8').read())
c, w = d['cli_cold'], d['cli_warm']
bc, bw = d['bridge_cold'], d['bridge_warm']
body = '''APP-167 执行回执（2026-12-02 15:05，last_ack APP-167）

1) 两个超时分开：--tts-ready-timeout 默认 600 s、--tts-drain-cap 默认 300 s。日志末行：
   %s
   %s
   空缓存 60 s 冒烟：rc=0，先等就绪 190.6 s，再排空（上限算出 120 s，受 300 s 上限约束），rc=0、17 句、dropped 0，没有被排空上限误杀。

2) 首启提示：CLI/GUI/worker/bridge_bootstrap 已加「首次运行需要编译模型，预计需要数分钟」+ 每 30 s 已等待秒数；实测行：
   %s
   %s
   单测 21/21（APP-165 原判据）+ 13/13（APP-167 新判据，含反证）。只改 dev 树，未动客户包；提示随 v1.2.2 新版本进包。

3) 缓存：同一隔离目录、只重定向标准用户目录（无测试专用缓存环境变量），CLI TTS 就绪 %s s -> %s s（缩短 %.1f s / %.1f%%），缓存落在隔离 LOCALAPPDATA 下。

4) 桥接同款 -m ext.bridge 路径：冷臂 rc=%s / TTS 就绪 %s s / 引擎预热 %s s，ASR 就绪 32.8 s、MT 就绪 9.2 s；暖臂 rc=%s / TTS 就绪 %s s / 预热 %s s。无连接超时或丢句行。rc=-10 为就绪地标齐备后主动结束。

5) 全部计时走 machine_lock.py run --module app，v3.1 环境采样：shared/env_watch/app_20261202_145247_2916.jsonl。APP-165 §2 的 ABBA 4 臂尝试过但独立 worker 缺音色 A、未触发加载，判据无效，不据此下结论；有效冷编译数字见 1) 与 4)。

STATUS：status/app/STATUS_APP.md §272；提交 711bae0b 已普通推送。证据 results/app/app167_runtime_evidence.json（已脱敏）；原始日志仅本地保留、未入库。未打包、未签 ACCEPTED、未改旧包。
''' % (
    c['ready_wait_line'], c['drain_line'], c['first_hint_line'], c['tick_line'],
    c['ready_s'], w['ready_s'], c['ready_s'] - w['ready_s'],
    100.0 * (c['ready_s'] - w['ready_s']) / c['ready_s'],
    bc['rc'], bc['ready_s'], bc['warmup_total_s'],
    bw['rc'], bw['ready_s'], bw['warmup_total_s'])
body = body.replace(' -> ', ' 到 ').replace('<', '小于').replace('>', '大于').replace('\r\n', '\n').replace('\r', '\n')
assert '<' not in body and '>' not in body and '\ufffd' not in body
p = os.path.join(AP, 'app167_status_email_body_compact.txt')
with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
    f.write(body)
req = {'to': [{'email': 'alexchen7694@agent.qq.com', 'name': 'alexchen7694'}],
       'subject': '[C4][A][STATUS][APP] APP-167 已执行 — 两超时分离/首启提示/CLI 287.7s→14.9s/桥接 291.9s→6.0s',
       'body': body, 'body_format': 'PLAIN'}
with io.open(os.path.join(AP, 'app167_status_mailreq_compact.json'), 'w',
             encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(req, ensure_ascii=False, indent=2))
print('BODY_BYTES', len(body.encode('utf-8')), 'LINES', body.count('\n'))
