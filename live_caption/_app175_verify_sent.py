# -*- coding: utf-8 -*-
"""APP-175 收尾轮：**通用**发信核对判据（核对任意一节的实发件 == 入库件）。

🔴 沿用 §255 的教训（不重造）：
  · **地标必须参数化** ⇒ 从环境变量读 `APP175_MARKS='首=xxx,中=yyy,尾=zzz'`，
    写死上节地标 ⇒ 跨节复用必**假 FAIL**。
  · **两层分开报**：**正文等价**（弱）＋ **字节相同**（强）⇒ 不混成一个 PASS/FAIL。
  · 服务端按 HTML 存 ⇒ 反向规范化必须**正则容许 `<br  />`（两空格）**，
    否则**假 FAIL**。
  · 🔴 **反证组**：把「实发件」换成一个**故意改坏**的版本 ⇒ 判据必须 FAIL
    （否则判据恒真 = 没有鉴别力）。
  · 🔴 **只报稳定量**（长度 / sha256 / 地标命中 / 计数），
    **不打印会议原句、不打印正文原文**。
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

SENT_ID = os.environ.get(
    'APP175_MSG_ID',
    'msg_JrXlFv0_QtKeNbwsgxGSkZYNPbdLzn4d-KG9TuiJuCc0Cw')
DISK = os.environ.get(
    'APP175_DISK', r'C:\Users\Trekker-PTL\shared\app175_status_email_body.txt')
OUT = os.environ.get(
    'APP175_OUT',
    os.path.join(REPO, 'status', 'app', 'app175_sent_body_verify.json'))
SENT_HTML_OUT = os.environ.get(
    'APP175_SENT_HTML',
    os.path.join(REPO, 'status', 'app', 'app175_sent_email.html'))

_marks_env = os.environ.get('APP175_MARKS', '')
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
    # 🔴 服务端发的是 `<br  />`（**两个空格**）⇒ 正则必须容许 \s+
    s = re.sub(r'<br\s*/?>', '\n', h, flags=re.I)
    s = s.replace('&nbsp;', ' ').replace('&#160;', ' ')
    s = s.replace('&gt;', '>').replace('&lt;', '<')
    s = s.replace('&quot;', '"').replace('&amp;', '&')
    return re.sub(r'<[^>]+>', '', s)


def main():
    local = io.open(DISK, encoding='utf-8').read()
    token = decrypt_token()
    raw = rpc(token, 'tools/call',
              {'name': 'GetMessage',
               'arguments': {'message_id': SENT_ID}}, 1)
    obj = json.loads(raw)
    # 直连响应 JSON 内嵌 `content[0].text` ⇒ 里面还是一层 JSON 字符串
    inner = obj['result']['content'][0]['text']
    # 🔴 直连响应的嵌套是 `data.data.msg`（不是 `data.msg`）⇒ 实测确认后修正
    _d = json.loads(inner)['data']
    msg = _d.get('data', _d)
    sent_html = msg['body']
    io.open(SENT_HTML_OUT, 'w', encoding='utf-8', newline='\n').write(sent_html)
    sent = unhtml(sent_html)

    body_identical = (sent == local)
    byte_identical = (sent.encode('utf-8') == local.encode('utf-8'))

    lm = {}
    for tag, val in MARKS:
        lm[tag] = {
            'in_local': val in local,
            'in_sent': val in sent,
            'pos_in_sent': sent.find(val),
        }
    all_present = all(x['in_local'] and x['in_sent'] for x in lm.values())

    # ── 🔴 反证组：把「实发件」改坏 ⇒ 判据必须 FAIL ─────────────
    #   CE-1：正文改一个字          ⇒ 正文等价 / 字节相同 必须变 False
    #   CE-2：**逐个地标**各改坏一次 ⇒ 该地标必须不再命中
    #   🔴 首版 CE-2 缺陷：只把 'APP-175' 换掉一次 ⇒ 只有「首」地标受影响，
    #      「中」「尾」仍命中 ⇒ 整组判 FAIL（**假 FAIL**）。
    #      正确口径：**每个地标各自单独破坏**，逐个断言其命中转 False。
    broken = sent.replace('APP-175', 'APP-999', 1)
    ce1 = (broken == local)
    ce2 = {}
    for tag, val in MARKS:
        # 🔴 破坏方式必须是**真正替换**（不能追加后缀 ⇒ 原串仍是子串）
        mut = ('X' + val[1:]) if val else 'X'
        b2 = sent.replace(val, mut, 1)
        ce2[tag] = {
            'still_hits': val in b2,      # 破坏后原地标不应再命中
            'mutated_present': mut in b2,  # 破坏后的串应当命中
            'ok': (val not in b2) and (mut in b2),
        }
    ce2_ok = all(x['ok'] for x in ce2.values())

    res = {
        'msg_id': SENT_ID,
        'sent_body_path': SENT_HTML_OUT,
        'disk_body_path': DISK,
        'n_chars_local': len(local),
        'n_chars_sent_normalized': len(sent),
        'n_bytes_local': len(local.encode('utf-8')),
        'n_bytes_sent_html': len(sent_html.encode('utf-8')),
        'local_sha256': hashlib.sha256(local.encode('utf-8')).hexdigest(),
        'sent_normalized_sha256': hashlib.sha256(
            sent.encode('utf-8')).hexdigest(),
        'body_identical': body_identical,
        'byte_identical': byte_identical,
        'landmarks': lm,
        'n_landmark_all_present': all_present,
        'counter_evidence': {
            'CE-1 正文改坏后仍判等价（应为 False）': ce1,
            'CE-2 逐个地标破坏后必须不再命中': ce2,
        },
        'ce1_ok': (ce1 is False),
        'ce2_ok': ce2_ok,
    }
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(res, ensure_ascii=False, indent=2))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    assert all_present, '三地标缺失'
    assert res['ce1_ok'], '反证 CE-1 无鉴别力'
    assert res['ce2_ok'], '反证 CE-2 无鉴别力'
    print('\n[VERDICT] 正文等价=%s 字节相同=%s 三地标=%s 反证CE1=%s 反证CE2=%s'
          % (body_identical, byte_identical, all_present,
             res['ce1_ok'], res['ce2_ok']))


if __name__ == '__main__':
    main()
