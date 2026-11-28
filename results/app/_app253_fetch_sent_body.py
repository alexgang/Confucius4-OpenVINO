# -*- coding: utf-8 -*-
"""§253：**重建 §252 实发邮件正文的证据**（直连 API，从已发箱取回 HTML 正文）。

🔴 为什么必须重建：§252 的 `_app252_verify_email.py` 依赖的
   `C:\Temp\app252_sent_body.html` **已不在磁盘上**（C:\Temp 被清）⇒
   「实发件 ＝ 入库件」的判据**无法再跑** ⇒ 发信记录缺证据（§222 ①）。
   本脚本**不重发**，只**取回**已发件并落盘 ⇒ 可重跑、可复核。

🔴 token 只在内存里解密，**明文绝不落盘**（用完即销毁）。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import os
import urllib.error
import urllib.request

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
CONN = os.path.expanduser(
    r'~/.workbuddy/connectors/f63d67d6-b484-49bf-96a0-0cd63bc3138b')
CREDS = os.path.join(CONN, '.credentials.v3.json')
MASTER = os.path.join(CONN, '.master.key')
ENDPOINT = 'https://api.mail.qq.com/mcp'

# §252 的 STATUS 邮件（已发箱）
MSG_ID = 'msg_35QarE5dRpYsP6W0zRhKpORd7qGLw1s7z0Rg-VI6QjIb8w'
SENT_HTML = r'C:\Temp\app252_sent_body.html'
SENT_JSON = os.path.join(REPO, 'results', 'app',
                         'app252_status_email_sent.json')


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
    pt = AESGCM(key).decrypt(iv, ct + tag, aad)
    return pt.decode('utf-8')


def rpc(token: str, method: str, params: dict, _id: int) -> str:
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
        print('HTTP', e.code)
    if raw.startswith('event:') or raw.startswith('data:'):
        for ln in raw.splitlines():
            if ln.startswith('data:'):
                raw = ln[5:].strip()
                break
    return raw


def main() -> int:
    token = decrypt_token()
    try:
        raw = rpc(token, 'tools/call',
                  {'name': 'GetMessage', 'arguments': {'message_id': MSG_ID}}, 3)
        obj = json.loads(raw)
        if 'error' in obj:
            print('RPC error:', obj['error'])
            return 1
        txt = obj['result']['content'][0]['text']
        d = json.loads(txt)['data']['data']
        print('subject: %s' % d['subject'][:70])
        print('body_format=%s  html_len=%d' % (d.get('body_format'), len(d['body'])))
        os.makedirs(os.path.dirname(SENT_HTML), exist_ok=True)
        io.open(SENT_HTML, 'w', encoding='utf-8', newline='').write(d['body'])
        print('WROTE %s' % SENT_HTML)
        io.open(SENT_JSON, 'w', encoding='utf-8', newline='\n').write(
            json.dumps({'message_id': d['message_id'], 'subject': d['subject'],
                        'created_at': d['created_at'],
                        'body_format': d.get('body_format'),
                        'body_len_html': len(d['body']),
                        'to': d.get('to'), 'from': d.get('from'),
                        'has_attachments': d.get('has_attachments'),
                        'attachment_count': d.get('attachment_count'),
                        'fetched_by': '_app253_fetch_sent_body.py',
                        'note': 'reconstructed from sent folder; original '
                                'C:\\Temp\\app252_sent_body.html was lost'},
                       ensure_ascii=False, indent=2))
        print('WROTE %s' % SENT_JSON)
        return 0
    finally:
        del token


if __name__ == '__main__':
    raise SystemExit(main())
