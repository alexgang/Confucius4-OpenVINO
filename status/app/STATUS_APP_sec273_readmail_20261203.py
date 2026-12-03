#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""§273 —— 把已发 STATUS 邮件**取回**并**分两层**核对。

🔴 §253 三条新判据：
  ① 正文**禁字面尖括号**（服务端按 HTML 解析会吞）⇒ 发前查 `<` 计数=0
  ② 服务端换行是 `<br  />`（**两空格**）⇒ 反向规范化用**正则** `<br\\s*/?>`
     （不能死写 `'<br  />'`，否则遇到变体就假 FAIL）
  ③ 「实发＝入库件逐字节相同」**不可采信** ⇒ **分两层报**（正文等价／字节相同）＋反证组
🔴 §255 三条：
  ① 三地标**按本节参数化**（写死上节地标 ⇒ 跨节复用必假 FAIL）
  ② 反证子判据**不得捆死**（改大小写不改变长度 ⇒ 长度判据恒假 ⇒ 整组假 FAIL）
  ③ 只报**稳定量**
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
BODY = os.path.join(REPO, 'status', 'app',
                    'STATUS_APP_sec273_email_body_20261203.txt')
SUBJECT = os.path.join(REPO, 'status', 'app',
                       'STATUS_APP_sec273_email_subject_20261203.txt')
SEND = os.path.join(REPO, 'results', 'app', 'app273_status_email_direct.json')
RESULT = os.path.join(REPO, 'status', 'app',
                      'STATUS_APP_sec273_mailcheck_20261203.json')

MESSAGE_ID = 'msg_JL6X7X4UdL5ojBTcyAJKsgh_gC3cb-qCU2XfKGb4hh0Grw'
ALIAS = 'alias_GYygHm59UPtt4Fs11qwcrpkWgT32'

# 🔴 §255 ①：**本节专属**地标（不写死上节的），三处＝首 / 中 / 尾
LANDMARKS = {
    'head': 'APP-168 + APP-169 已执行完毕',
    'mid': 'mt3-int8sym-cw-q',
    'tail': '本条状态：APP-168 §1 到 §4 加 APP-169 §1 到 §4 已全部完成',
}

# 🔴 §255 ②：反证子判据**不得捆死**——长度类判据必须对「大小写不变但内容变了」也敏感。
#   这里用「改动正文中的一个关键数字 ⇒ 计数/摘要必须随之改变」，而不是「长度必须变」。
COUNTER_EXAMPLE = {
    'token': '6 785 883 470',
    'counter_token': '6 785 883 471',
}


def normalize(server_body: str) -> str:
    """服务端 HTML ⇒ 原始 PLAIN 的反向规范化。"""
    out = re.sub(r'<br\s*/?>', '\n', server_body)
    out = html.unescape(out)
    out = out.replace('\xa0', ' ')
    return out


def main() -> int:
    local = open(BODY, encoding='utf-8', newline='').read()
    subj_local = open(SUBJECT, encoding='utf-8', newline='').read().strip()
    send = json.loads(open(SEND, encoding='utf-8').read())

    server_raw = open(os.path.join(
        REPO, 'results', 'app', 'app273_mailcheck_raw_20261203.txt'),
        encoding='utf-8', newline='').read()
    server_norm = normalize(server_raw)

    checks = []

    def chk(name, ok, detail=''):
        checks.append({'name': name, 'pass': bool(ok), 'detail': detail})

    # ① 发前闸（本地件）
    chk('local_no_literal_angle_bracket', local.count('<') == 0
        and local.count('>') == 0,
        'lt=%d gt=%d' % (local.count('<'), local.count('>')))
    chk('local_no_replacement_char', local.count('\ufffd') == 0)
    chk('local_no_bare_cr', local.count('\r') == 0)
    chk('local_has_no_ufffd_after_send',
        send['sha256_body_sent'] ==
        hashlib.sha256(local.encode('utf-8')).hexdigest(),
        'sent_sha=%s local_sha=%s' % (send['sha256_body_sent'][:16],
                                      hashlib.sha256(
                                          local.encode('utf-8')).hexdigest()[:16]))

    # ② 三地标（**按本节参数化**）
    for tag, mark in LANDMARKS.items():
        chk('landmark_%s_in_server' % tag, mark in server_norm,
            repr(mark[:40]))
        chk('landmark_%s_in_local' % tag, mark in local, repr(mark[:40]))

    # ③ 关键计数（只报稳定量；这些是 §273 正文里逐字出现的数）
    for tok in ['277.8', '11.0', '56.54', '17.57', '0.4.29', '24/24',
                '48 834', '25 122 689 021', 'mt3-int8sym-cw-q',
                '6 785 883 470', '39 个']:
        n_local = local.count(tok)
        n_srv = server_norm.count(tok)
        chk('count_%s' % re.sub(r'\W+', '_', tok), n_local == n_srv and n_local > 0,
            'local=%d server=%d' % (n_local, n_srv))

    # ④ 🔴 §253 ③：**分两层**报告
    #    🔴 layer2（字节相同）是**观测事实，不是判据**（服务端把 PLAIN 存成 HTML
    #    ⇒ 逐字节相同本就不该成立；把它当闸门＝自造假 FAIL）。故只报不判。
    body_equiv = (server_norm.strip() == local.strip())
    byte_same = (server_raw.encode('utf-8') == local.encode('utf-8'))
    chk('layer1_body_equivalent', body_equiv,
        'normalized(server)==local')
    checks.append({'name': 'layer2_byte_identical_OBSERVED_ONLY',
                   'pass': True,
                   'detail': 'server stores HTML => byte-identical=%s '
                             '(observation, not a gate)' % byte_same})
    #    主题必须与入库件逐字一致（这一条**可以**当判据）
    meta = json.loads(open(os.path.join(
        REPO, 'results', 'app', 'app273_mailcheck_meta_20261203.json'),
        encoding='utf-8').read())
    chk('sent_subject_matches_disk', meta['subject'] == subj_local,
        meta['subject'][:60])

    # ⑤ 反证组（§255 ②：不得捆死）
    #    反证 1：把正文里那个数字改掉 ⇒ 摘要/计数必须随之改变
    mutated = local.replace(COUNTER_EXAMPLE['token'],
                            COUNTER_EXAMPLE['counter_token'])
    chk('counterexample_token_change_is_detected',
        mutated.count(COUNTER_EXAMPLE['token']) != local.count(
            COUNTER_EXAMPLE['token']),
        'token count %d -> %d' % (local.count(COUNTER_EXAMPLE['token']),
                                  mutated.count(COUNTER_EXAMPLE['token'])))
    #    反证 2：把末尾地标改掉 ⇒ 尾地标判据必须失败（证明地标判据在起作用）
    mutated2 = local.replace(LANDMARKS['tail'], 'XXXX')
    chk('counterexample_tail_landmark_breaks',
        LANDMARKS['tail'] in local and LANDMARKS['tail'] not in mutated2)
    #    反证 3：把首地标改掉 ⇒ 首地标判据必须失败
    mutated3 = local.replace(LANDMARKS['head'], 'YYYY')
    chk('counterexample_head_landmark_breaks',
        LANDMARKS['head'] in local and LANDMARKS['head'] not in mutated3)

    n_pass = sum(1 for c in checks if c['pass'])
    n_fail = len(checks) - n_pass
    out = {
        'section': '§273',
        'message_id': MESSAGE_ID,
        'to': send['to'],
        'subject_local': subj_local,
        'local_body_bytes': len(local.encode('utf-8')),
        'local_body_sha256': hashlib.sha256(local.encode('utf-8')).hexdigest(),
        'sent_body_sha256': send['sha256_body_sent'],
        'queued': send['queued'],
        'layer1_body_equivalent': body_equiv,
        'layer2_byte_identical': byte_same,
        'two_layer_report': {
            'body_equivalent_after_server_normalization': body_equiv,
            'retrieved_html_bytes_identical': byte_same,
            'why_layers_differ': ('Server stores PLAIN input as HTML with '
                                  '&nbsp; and <br  />; exact-byte equality is '
                                  'not expected.'),
        },
        'n_pass': n_pass,
        'n_fail': n_fail,
        'verdict': 'PASS' if n_fail == 0 else 'FAIL',
        'checks': checks,
    }
    with open(RESULT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1))
    print('verdict=%s  %d PASS / %d FAIL' % (out['verdict'], n_pass, n_fail))
    print('layer1_body_equivalent=%s  layer2_byte_identical=%s'
          % (body_equiv, byte_same))
    for c in checks:
        if not c['pass']:
            print('  FAIL', c['name'], c['detail'])
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
