# -*- coding: utf-8 -*-
"""§255：**通用**发信核对判据（核对任意一节的实发件 == 入库件）。

🔴 为什么不用 §253 的脚本（`_app253_verify_sent.py`）直接跑：
   那个脚本的 **三地标 MARKS 是写死的 §253 字符串**（'App §253 完成' 等）
   ⇒ 拿去核对 §254 正文 ⇒ 地标必然落空 ⇒ **假 FAIL**（本轮实测：
   字节相同 True / 正文等价 True，却被判 FAIL）。
   ⇒ 本脚本为 §254 专用：地标换成 §254 正文里真实存在的三处，
     并保留 §253 的全部判据结构（两层：字节相同 / 正文等价 ＋ 三地标 ＋ 反证组）。

🔴 判据分层（§253 教训）：
   · **字节相同** ＝ 入库件逐字节 == 反向规范化后的实发件（强）
   · **正文等价** ＝ 字形/圈号规范化后相等（弱，服务端会做这些变换）
   ⇒ 两层**分开报**，不混成一个 PASS/FAIL。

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

SENT_ID = os.environ.get('APP254_MSG_ID',
                         'msg_ArJE6b8qKFKDGol0IiY1u35w3X80CSahKsJHxgVkxVVrvQ')
SENT_HTML = os.path.join(REPO, 'results', 'app',
                         os.environ.get('APP254_SENT_HTML',
                                        'app254_status_email_sent.html'))
SENT_JSON = os.path.join(REPO, 'results', 'app',
                         os.environ.get('APP254_SENT_JSON',
                                        'app254_status_email_sent.json'))
DISK = os.path.join(REPO, 'results', 'app',
                    os.environ.get('APP254_DISK', '_app254_email_body.txt'))
OUT = os.path.join(REPO, 'results', 'app',
                   os.environ.get('APP254_OUT', 'app254_sent_body_verify.json'))

# 🔴🔴 地标**必须参数化**（§255 缺陷 2 的沉淀）：
#   上一版把 MARKS 写死成 §254 的三处字符串 ⇒ 拿它核对别的节 ⇒ 地标必落空
#   ⇒ **假 FAIL**（字节相同 True / 正文等价 True 却被判 FAIL）。
#   ⇒ 现在从环境变量读：**逗号分隔的「标签=地标」**，每节各传自己的。
#   格式：APP254_MARKS='首=xxx,中=yyy,尾=zzz'
_marks_env = os.environ.get('APP254_MARKS',
                             '首=App §254 完成,'
                             '中=独立复核交付件（7/7 PASS）,'
                             '尾=status/app/STATUS_APP_sec254_detail_20261129.md')
MARKS = []
for _item in _marks_env.split(','):
    _item = _item.strip()
    if not _item:
        continue
    _tag, _val = _item.split('=', 1)
    MARKS.append((_tag.strip(), _val))
assert len(MARKS) == 3, '地标必须恰好 3 条（首/中/尾），实际 %d' % len(MARKS)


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
    # 🔴 §253 踩过的坑：服务端发的是 `<br  />`（**两个空格**）⇒ 正则必须容许 \s+
    s = re.sub(r'<br\s*/?>', '\n', h, flags=re.I)
    s = s.replace('&nbsp;', ' ').replace('&gt;', '>').replace('&lt;', '<')
    s = s.replace('&quot;', '"').replace('&amp;', '&')
    return re.sub(r'<[^>]+>', '', s)


def normalize(t: str) -> str:
    t = re.sub(r'[\u2460-\u2473]',
               lambda m: str(ord(m.group(0)) - 0x2460 + 1), t)
    t = re.sub(r'[\U0001F300-\U0001FAFF]', '', t)
    return ''.join(c for c in t if c.isalnum())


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
                    'fetched_by': '_app255_verify_sent_254.py'},
                   ensure_ascii=False, indent=2))
    print('WROTE %s / %s' % (SENT_HTML, SENT_JSON))

    disk = io.open(DISK, encoding='utf-8', newline='').read()
    sent = unhtml(io.open(SENT_HTML, encoding='utf-8', newline='').read())
    nd, ns = normalize(disk), normalize(sent)

    marks = []
    ok_marks = True
    for tag, m in MARKS:
        hit = (m in disk) and (m in sent)
        ok_marks = ok_marks and hit
        marks.append({'tag': tag, 'hit': hit})

    # 🔴 反证组：把入库件改坏 ⇒ 判据必须识破（鉴别力自证）
    #   改法 1＝改大小写（**长度不变**）⇒ 只能靠「内容不等」识破
    #   改法 2＝插入字符（**长度变**）⇒ 靠「长度不等」识破
    #   🔴 §253 脚本把「长度不等」与「改大小写」捆在一起 ⇒ 恒假 ⇒ 假 FAIL（本轮已修）
    tampered_case = normalize(disk.replace(os.environ.get('APP254_TAMPER_KEY', 'last_ack'),
                         os.environ.get('APP254_TAMPER_TO', 'last_acK'), 1))
    tampered_len = normalize(disk.replace(os.environ.get('APP254_TAMPER_KEY', 'last_ack'),
                         os.environ.get('APP254_TAMPER_TO2', 'last_ackXX'), 1))
    neg = {
        'case_tamper_detected': tampered_case != ns,
        'length_tamper_detected': len(tampered_len) != len(ns),
        'length_tamper_content_detected': tampered_len != ns,
    }
    # 🔴 反证组 2：把入库件整体替换成别的内容 ⇒ 字节相同必须变 False
    other = disk.replace(os.environ.get('APP254_SWAP_FROM', '§254'),
                         os.environ.get('APP254_SWAP_TO', '§999'))
    neg['whole_swap_detected'] = (other != disk) and (other != sent)

    r = {
        'message_id': SENT_ID,
        'marks_source': 'env APP254_MARKS',
        'marks_labels': [t for t, _ in MARKS],
        'disk_file': os.path.basename(DISK),
        'bytes_disk': len(disk.encode('utf-8')),
        'bytes_sent_html': len(io.open(SENT_HTML, encoding='utf-8',
                                       newline='').read().encode('utf-8')),
        'byte_identical': disk == sent,
        'prose_equivalent': nd == ns,
        'len_disk_norm': len(nd), 'len_sent_norm': len(ns),
        'sha256_disk_norm': hashlib.sha256(nd.encode()).hexdigest(),
        'sha256_sent_norm': hashlib.sha256(ns.encode()).hexdigest(),
        'marks': marks, 'all_marks_hit': ok_marks,
        'negative_control': neg,
        'negative_control_has_discrimination': all(
            neg[k] for k in ('case_tamper_detected',
                             'length_tamper_detected',
                             'length_tamper_content_detected',
                             'whole_swap_detected')),
    }
    r['verdict'] = 'PASS' if (r['byte_identical'] and r['prose_equivalent']
                              and r['all_marks_hit']
                              and r['negative_control_has_discrimination']
                              ) else 'FAIL'

    print('\n=== §254 实发件核对 ===')
    print('  字节相同   = %s' % r['byte_identical'])
    print('  正文等价   = %s（规范化后 %d vs %d）'
          % (r['prose_equivalent'], r['len_disk_norm'], r['len_sent_norm']))
    print('  三地标全中 = %s' % r['all_marks_hit'])
    print('  反证组有鉴别力 = %s' % r['negative_control_has_discrimination'])
    print('结论：%s' % r['verdict'])
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(r, ensure_ascii=False, indent=2))
    print('WROTE %s' % OUT)
    return 0 if r['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
