#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §263 T-MAIL-003: read the sent mail back and verify two layers.

Layer 1: server-normalized body is equivalent to the exact body file sent from disk.
Layer 2: the retrieved HTML string is byte-identical to that body file (reported
separately; the service uses HTML storage, so this is expected to be false).
Counter-evidence mutates the checked section itself and must break equivalence.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import html
import importlib.util
import io
import json
import os
from pathlib import Path

REPO = Path(r'C:\Users\Trekker-PTL\confucius4-openvino')
STATUS = REPO / 'status/app'
BODY = STATUS / 'STATUS_APP_sec263_email_body_20261130.txt'
SUBJECT = STATUS / 'STATUS_APP_sec263_email_subject_20261130.txt'
SEND = STATUS / 'STATUS_APP_sec263_send_20261130.json'
RESULT = STATUS / 'STATUS_APP_sec263_mailcheck_20261130.json'
SENDER = REPO / 'results/app/_app253_send_email.py'
MESSAGE_ID = 'msg_lcLCcePTidSRBoKn0Q-lMsEpAonpitLbmFUT7A5dnzGGDQ'
ALIAS = 'alias_GYygHm59UPtt4Fs11qwcrpkWgT32'


def load_sender_module():
    spec = importlib.util.spec_from_file_location('app253_sender', SENDER)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def normalize(server_body: str) -> str:
    # QQ mail stores two literal spaces in <br  />, and &nbsp; for each space.
    out = server_body.replace('<br  />', '\n')
    out = html.unescape(out).replace('\xa0', ' ')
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
    lines = [x for x in local.splitlines() if x.strip()]
    landmarks = {
        'head': lines[0],
        'middle': lines[len(lines) // 2],
        'tail': lines[-1],
    }
    commit = '6ba8f03eee0b0c19007e17323954a24b725c4c83'

    # Each counterexample changes the body under check; criteria are independent.
    case_mutant = local.replace(landmarks['head'], landmarks['head'].upper(), 1)
    tail_mutant = local.replace(landmarks['tail'], landmarks['tail'] + ' X', 1)
    commit_mutant = local.replace(commit, '0' * 40, 1)
    checks = {
        'send_result_queued': send.get('queued') is True,
        'sent_subject_matches_disk': data['subject'] == SUBJECT.read_text(encoding='utf-8').strip(),
        'sent_body_normalized_equivalent': restored == local,
        'sent_body_retrieved_bytes_identical': server_body.encode('utf-8') == local.encode('utf-8'),
        'landmark_head_present': landmarks['head'] in restored,
        'landmark_middle_present': landmarks['middle'] in restored,
        'landmark_tail_present': landmarks['tail'] in restored,
        'local_body_no_literal_angles': '<' not in local and '>' not in local,
        'counterexample_case_breaks_equivalence': restored != case_mutant and case_mutant != local,
        'counterexample_tail_breaks_equivalence': restored != tail_mutant and tail_mutant != local,
        'counterexample_commit_breaks_equivalence': restored != commit_mutant and commit_mutant != local,
        'case_mutation_preserves_length': len(case_mutant) == len(local),
        'tail_mutation_changes_length': len(tail_mutant) != len(local),
    }
    # Retrieved HTML equality is an observed fact, not a pass/fail gate.
    gates = {k: v for k, v in checks.items()
             if k != 'sent_body_retrieved_bytes_identical'}
    payload = {
        'correction': 'APP-160',
        'section': 263,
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
        'landmarks_parameterized_to_section_263': landmarks,
        'checks': checks,
        'two_layer_report': {
            'body_equivalent_after_server_normalization': checks['sent_body_normalized_equivalent'],
            'retrieved_html_bytes_identical': checks['sent_body_retrieved_bytes_identical'],
            'why_layers_differ': 'Server stores PLAIN input as HTML with &nbsp; and <br  />; exact-byte equality is not expected.',
        },
        'verdict': 'PASS' if all(gates.values()) else 'FAIL',
        'producer': 'status/app/STATUS_APP_sec263_readmail_20261130.py',
    }
    RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n',
                      encoding='utf-8', newline='\n')
    print(json.dumps({'verdict': payload['verdict'], 'body_equivalent': checks['sent_body_normalized_equivalent'],
                      'retrieved_bytes_identical': checks['sent_body_retrieved_bytes_identical'],
                      'checks_pass': sum(gates.values()), 'checks_total': len(gates),
                      'message_id': MESSAGE_ID, 'result': str(RESULT)}, ensure_ascii=False))
    return 0 if payload['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
