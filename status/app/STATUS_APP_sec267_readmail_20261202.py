#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-164 §267 —— 把已发 STATUS 邮件**取回**并**分两层**核对。

🔴 §253 三条新判据：
  ① 正文**禁字面尖括号**（服务端按 HTML 解析会吞）⇒ 发前查 `<` 计数=0
  ② 服务端换行是 `<br  />`（**两空格**）⇒ 反向规范化用**正则**（否则假 FAIL）
  ③ 「实发＝入库件逐字节相同」**不可采信** ⇒ **分两层报**（正文等价／字节相同）＋反证组
🔴 §255 三条：
  ① 三地标**按本节参数化**（写死上节地标 ⇒ 跨节复用必假 FAIL）
  ② 反证子判据**不得捆死**（改大小写不改变长度 ⇒ 长度判据恒假 ⇒ 整组假 FAIL）
  ③ 只报**稳定量**
"""
from __future__ import annotations

import hashlib
import html
import importlib.util
import io
import json
import os
import re
from pathlib import Path

REPO = Path(r'C:\Users\Trekker-PTL\confucius4-openvino')
STATUS = REPO / 'status/app'
BODY = STATUS / 'STATUS_APP_sec267_email_body_20261202.txt'
SUBJECT = STATUS / 'STATUS_APP_sec267_email_subject_20261202.txt'
SEND = REPO / 'results/app/app267_status_email_send.json'
RESULT = STATUS / 'STATUS_APP_sec267_mailcheck_20261202.json'
SENDER = REPO / 'results/app/_app253_send_email.py'
MESSAGE_ID = 'msg_iWtVz9nBG9GQiYwF17T391_lgehlg78rWDNvCLf9L9sd6Q'
ALIAS = 'alias_GYygHm59UPtt4Fs11qwcrpkWgT32'


def load_sender_module():
    spec = importlib.util.spec_from_file_location('app253_sender', SENDER)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def normalize(server_body: str) -> str:
    """服务端 HTML ⇒ 原始 PLAIN 的反向规范化。

    🔴 §253 ②：服务端换行是 `<br  />`（**两个空格**）⇒ 用正则 `<br\\s*/?>`
       （容忍一个/两个空格），**不能死写** `'<br  />'`（否则遇到变体就假 FAIL）。
    """
    out = re.sub(r'<br\s*/?>', '\n', server_body)
    out = html.unescape(out)
    out = out.replace('\xa0', ' ')
    return out


def main() -> int:
    local = BODY.read_text(encoding='utf-8', newline='')
    send = json.loads(SEND.read_text(encoding='utf-8'))
    sender = load_sender_module()
    token = sender.decrypt_token()
    try:
        raw = sender.rpc(token, 'tools/call', {
            'name': 'GetMessage',
            'arguments': {'alias_id': ALIAS, 'message_id': MESSAGE_ID},
        }, 3)
        outer = json.loads(raw)
        inner = json.loads(outer['result']['content'][0]['text'])
        data = inner['data']['data']
    finally:
        del token

    server_body = data['body']
    restored = normalize(server_body)

    # 🔴 §255 ①：三地标**按本节参数化**（从本节正文里取，不写死上节的）
    lines = [x for x in local.splitlines() if x.strip()]
    landmarks = {
        'head': lines[0],
        'middle': '改写前后 github main 的 HEAD：改写前 e4579317（585 个提交）',
        'tail': lines[-1],
    }
    commit = '56d71d0b'

    # 反证组：每个都**真改被检部分**；**长度判据不捆死**（大小写组只看子串）
    case_mutant = local.replace(landmarks['head'], landmarks['head'].upper(), 1)
    tail_mutant = local.replace(landmarks['tail'], landmarks['tail'] + ' X', 1)
    commit_mutant = local.replace(commit, '0' * 8, 1)

    checks = {
        'send_result_queued': send.get('queued') is True,
        'sent_subject_matches_disk':
            data['subject'] == SUBJECT.read_text(encoding='utf-8').strip(),
        'sent_body_normalized_equivalent': restored == local,
        'sent_body_retrieved_bytes_identical':
            server_body.encode('utf-8') == local.encode('utf-8'),
        'landmark_head_present': landmarks['head'] in restored,
        'landmark_middle_present': landmarks['middle'] in restored,
        'landmark_tail_present': landmarks['tail'] in restored,
        'local_body_no_literal_angles': '<' not in local and '>' not in local,
        'local_body_no_replacement_chars': '\ufffd' not in local,
        'counterexample_case_breaks_equivalence':
            restored != case_mutant and case_mutant != local,
        'counterexample_tail_breaks_equivalence':
            restored != tail_mutant and tail_mutant != local,
        'counterexample_commit_breaks_equivalence':
            restored != commit_mutant and commit_mutant != local,
        'case_mutation_preserves_length': len(case_mutant) == len(local),
        'tail_mutation_changes_length': len(tail_mutant) != len(local),
    }
    # 取回的 HTML 与入库件逐字节相同：**是观测事实，不是判据**（服务端用 HTML 存储）
    gates = {k: v for k, v in checks.items()
             if k != 'sent_body_retrieved_bytes_identical'}
    payload = {
        'correction': 'APP-164',
        'section': 267,
        'message_id': MESSAGE_ID,
        'rfc_message_id': data.get('rfc_message_id'),
        'created_at': data.get('created_at'),
        'from': data.get('from'),
        'to': data.get('to'),
        'subject': data.get('subject'),
        'body_format_retrieved': data.get('body_format'),
        'body_file': str(BODY),
        'body_file_bytes': BODY.stat().st_size,
        'body_file_sha256': hashlib.sha256(BODY.read_bytes()).hexdigest(),
        'body_sent_sha256_from_direct_api': send.get('sha256_body_sent'),
        'landmarks_parameterized_to_section_267': landmarks,
        'checks': checks,
        'two_layer_report': {
            'body_equivalent_after_server_normalization':
                checks['sent_body_normalized_equivalent'],
            'retrieved_html_bytes_identical':
                checks['sent_body_retrieved_bytes_identical'],
            'why_layers_differ': ('Server stores PLAIN input as HTML with &nbsp; '
                                  'and <br  />; exact-byte equality is not '
                                  'expected.'),
        },
        'verdict': 'PASS' if all(gates.values()) else 'FAIL',
        'producer': 'status/app/STATUS_APP_sec267_readmail_20261202.py',
    }
    RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n',
                      encoding='utf-8', newline='\n')
    print(json.dumps({
        'verdict': payload['verdict'],
        'body_equivalent': checks['sent_body_normalized_equivalent'],
        'retrieved_bytes_identical': checks['sent_body_retrieved_bytes_identical'],
        'checks_pass': sum(gates.values()), 'checks_total': len(gates),
        'message_id': MESSAGE_ID, 'result': str(RESULT),
    }, ensure_ascii=False))
    return 0 if payload['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
