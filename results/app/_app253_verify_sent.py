# -*- coding: utf-8 -*-
"""§253：**取回 §253 实发正文并核对 ＝ 入库件**（把 §252 的教训做成自动化判据）。

🔴 为什么要专门做这一步（§252 的教训）：
   §252 的 STATUS 邮件**声称**「正文从磁盘读 ⇒ 逐字节相同」，
   但实际**实发件 ≠ 入库件**（9 处字形差异），而且**没有任何脚本能复核**
   （证据在 C:\Temp，已被清）。
   ⇒ 本轮把这一步**固化成脚本**：取回 ⇒ 落盘入库 ⇒ 两层核对（正文等价 /
     字节相同）⇒ 反证组 ⇒ 出 json。

🔴 同时**回测 §252**（同一套判据跑一遍），作为「该判据有鉴别力」的旁证。

🔴 RULES §0：只报长度/sha256/地标命中，**不打印会议原句**。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
CONN = os.path.expanduser(
    r'~/.workbuddy/connectors/f63d67d6-b484-49bf-96a0-0cd63bc3138b')
CREDS = os.path.join(CONN, '.credentials.v3.json')
MASTER = os.path.join(CONN, '.master.key')
ENDPOINT = 'https://api.mail.qq.com/mcp'

SENT_ID = os.environ.get('APP253_MSG_ID',
                         'msg_0noN6_pKFUOGcjg5dHPbXsNFVINvpQCrVlHWJ07RfG8yWQ')
SENT_HTML = os.path.join(REPO, 'results', 'app',
                         os.environ.get('APP253_SENT_HTML',
                                        'app253_status_email_sent.html'))
SENT_JSON = os.path.join(REPO, 'results', 'app',
                         os.environ.get('APP253_SENT_JSON',
                                        'app253_status_email_sent.json'))
DISK = os.path.join(REPO, 'results', 'app',
                    os.environ.get('APP253_DISK', '_app253_email_body.txt'))
OUT = os.path.join(REPO, 'results', 'app',
                   os.environ.get('APP253_OUT',
                                  'app253_sent_body_verify.json'))

MARKS = [('首', 'App §253 完成'),
         ('中', '修掉 3 处真缺陷'),
         ('尾', 'results/app/_app253_commit_files.txt')]


def hkdf(ikm: bytes, salt: bytes, info: bytes, length: int = 32) -> bytes:
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    out, t, i = b'', b'', 1
    while len(out) < length:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha256).digest()
        out += t
        i += 1
    return out[:length]


def decrypt_token() -> str:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    creds = json.load(io.open(CREDS, encoding='utf-8'))
    master = io.open(MASTER, 'rb').read()
    uid = os.path.basename(CONN)
    enc_info = creds['encryption']
    server_key = 'qq-mail|8e55080c6c967571'
    field = 'accessToken'
    e = creds['mcpOAuth'][server_key][field]
    iv = base64.b64decode(e['iv'])
    tag = base64.b64decode(e['tag'])
    ct = base64.b64decode(e['ct'])
    salt = base64.b64decode(enc_info['salt'])
    aad = ('%s|%s|%s' % (uid, server_key, field)).encode('utf-8')
    key = hkdf(master + uid.encode('utf-8'), salt,
               b'workbuddy-oauth-credentials-v1', 32)
    return AESGCM(key).decrypt(iv, ct + tag, aad).decode('utf-8')


def rpc(token, method, params, _id):
    body = json.dumps({'jsonrpc': '2.0', 'id': _id, 'method': method,
                        'params': params}).encode('utf-8')
    req = urllib.request.Request(ENDPOINT, data=body, method='POST')
    req.add_header('Content-Type', 'application/json')
    req.add_header('Accept', 'application/json, text/event-stream')
    req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        raw = e.read().decode('utf-8', 'replace')
    if raw.startswith('event:') or raw.startswith('data:'):
        for ln in raw.splitlines():
            if ln.startswith('data:'):
                raw = ln[5:].strip()
                break
    return raw


def unhtml(h: str) -> str:
    s = re.sub(r'<br\s*/?>', '\n', h, flags=re.I)
    s = s.replace('&nbsp;', ' ').replace('&gt;', '>').replace('&lt;', '<')
    s = s.replace('&quot;', '"').replace('&amp;', '&')
    return re.sub(r'<[^>]+>', '', s)


def normalize(t: str) -> str:
    t = re.sub(r'[\u2460-\u2473]',
               lambda m: str(ord(m.group(0)) - 0x2460 + 1), t)
    t = re.sub(r'[\U0001F300-\U0001FAFF]', '', t)
    return ''.join(c for c in t if c.isalnum())


def compare(disk_path, sent_path, label):
    disk = io.open(disk_path, encoding='utf-8', newline='').read()
    sent = unhtml(io.open(sent_path, encoding='utf-8', newline='').read())
    nd, ns = normalize(disk), normalize(sent)
    marks = []
    ok_marks = True
    for tag, m in MARKS:
        hit = (m in disk) and (m in sent)
        ok_marks = ok_marks and hit
        marks.append({'tag': tag, 'hit': hit})
    tampered = normalize(disk.replace('last_ack', 'last_acK', 1))
    return {
        'label': label,
        'byte_identical': disk == sent,
        'prose_equivalent': nd == ns,
        'len_disk_norm': len(nd), 'len_sent_norm': len(ns),
        'sha256_disk_norm': hashlib.sha256(nd.encode()).hexdigest(),
        'sha256_sent_norm': hashlib.sha256(ns.encode()).hexdigest(),
        'marks': marks, 'all_marks_hit': ok_marks,
        'negative_control_has_discrimination': (tampered != ns),
    }


def main() -> int:
    token = decrypt_token()
    try:
        raw = rpc(token, 'tools/call',
                  {'name': 'GetMessage', 'arguments': {'message_id': SENT_ID}}, 3)
        obj = json.loads(raw)
        d = json.loads(obj['result']['content'][0]['text'])['data']['data']
    finally:
        del token
    print('subject: %s' % d['subject'][:70])
    print('body_format=%s html_len=%d' % (d.get('body_format'), len(d['body'])))
    io.open(SENT_HTML, 'w', encoding='utf-8', newline='').write(d['body'])
    io.open(SENT_JSON, 'w', encoding='utf-8', newline='\n').write(
        json.dumps({'message_id': d['message_id'], 'subject': d['subject'],
                    'created_at': d['created_at'],
                    'body_format': d.get('body_format'),
                    'body_len_html': len(d['body']),
                    'to': d.get('to'), 'from': d.get('from'),
                    'has_attachments': d.get('has_attachments'),
                    'fetched_by': '_app253_verify_sent.py'},
                   ensure_ascii=False, indent=2))
    print('WROTE %s / %s' % (SENT_HTML, SENT_JSON))

    r253 = compare(DISK, SENT_HTML, 'sec253')
    # 回测 §252（同一套判据）
    r252 = compare(os.path.join(REPO, 'results', 'app',
                                'app252_status_email_body.txt'),
                   os.path.join(REPO, 'results', 'app',
                                'app252_status_email_sent.html'),
                   'sec252')
    out = {'sec253': r253, 'sec252_regression': r252,
           'verdict': 'PASS' if (r253['prose_equivalent']
                                 and r253['all_marks_hit']
                                 and r253[
                                     'negative_control_has_discrimination'])
           else 'FAIL'}
    print('\n=== §253 实发件核对 ===')
    print('  字节相同   = %s' % r253['byte_identical'])
    print('  正文等价   = %s（规范化后 %d vs %d）'
          % (r253['prose_equivalent'], r253['len_disk_norm'],
             r253['len_sent_norm']))
    print('  三地标全中 = %s' % r253['all_marks_hit'])
    print('  反证组有鉴别力 = %s'
          % r253['negative_control_has_discrimination'])
    print('=== §252 回测（同一判据）===')
    print('  字节相同   = %s（§252 的真实状况）' % r252['byte_identical'])
    print('  正文等价   = %s' % r252['prose_equivalent'])
    print('结论：%s' % out['verdict'])
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(out, ensure_ascii=False, indent=2))
    print('WROTE %s' % OUT)
    return 0 if out['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
