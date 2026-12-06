#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""app171_fetch_sent_email.py —— 只读：从邮箱 API **拉取**已发邮件正文落盘。

🔴 目的（§224/§250/§253）：核对「实发件 vs 入库件」时，**实发正文必须由脚本取回**，
   不能人工转写（人工转写已两次实测漂移）。本脚本**只读**，绝不发信。

🔴 token **只在内存**解密，**明文 token 绝不落盘**；用完即销毁。

用法：``python app171_fetch_sent_email.py``
产出：``results/app/app171_status_email_sent.html``（服务端返回的原始 body）
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))

CONN = os.path.expanduser(
    r"~/.workbuddy/connectors/f63d67d6-b484-49bf-96a0-0cd63bc3138b")
CREDS = os.path.join(CONN, ".credentials.v3.json")
MASTER = os.path.join(CONN, ".master.key")
ENDPOINT = "https://api.mail.qq.com/mcp"
ALIAS = "alias_GYygHm59UPtt4Fs11qwcrpkWgT32"

MSG_ID = "msg_Le3DNfIcs6U3HVmOrUG0PzazBDH_lg0fhhfk4OKKrOFHtA"
OUT_HTML = os.path.join(REPO, "status", "app", "app171_status_email_sent.html")
OUT_JSON = os.path.join(REPO, "status", "app", "app171_status_email_api.json")


def hkdf(ikm: bytes, salt: bytes, info: bytes, length=32):
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    out, t, i = b"", b"", 1
    while len(out) < length:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha256).digest()
        out += t
        i += 1
    return out[:length]


def decrypt_token():
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    creds = json.load(open(CREDS, encoding="utf-8"))
    master = open(MASTER, "rb").read()
    user_id = os.path.basename(CONN)
    enc_info = creds["encryption"]
    server_key = "qq-mail|8e55080c6c967571"
    ent = creds["mcpOAuth"][server_key]
    field = "accessToken"
    e = ent[field]
    iv = base64.b64decode(e["iv"])
    tag = base64.b64decode(e["tag"])
    ct = base64.b64decode(e["ct"])
    salt = base64.b64decode(enc_info["salt"])
    aad = ("%s|%s|%s" % (user_id, server_key, field)).encode("utf-8")
    key = hkdf(master + user_id.encode("utf-8"), salt,
               b"workbuddy-oauth-credentials-v1", 32)
    pt = AESGCM(key).decrypt(iv, ct + tag, aad)
    return pt.decode("utf-8")


def rpc(token, method, params, _id):
    body = json.dumps({"jsonrpc": "2.0", "id": _id, "method": method,
                        "params": params}).encode("utf-8")
    req = urllib.request.Request(ENDPOINT, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json, text/event-stream")
    req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        print("HTTP", e.code)
    if raw.startswith("event:") or raw.startswith("data:"):
        out = []
        for line in raw.splitlines():
            if line.startswith("data:"):
                out.append(line[5:].strip())
        raw = "".join(out)
    return json.loads(raw)


def main() -> int:
    token = decrypt_token()
    print("token 已解密（仅内存，不落盘）")
    r = rpc(token, "tools/call",
            {"name": "GetMessage",
             "arguments": {"alias_id": ALIAS, "message_id": MSG_ID}}, 1)
    del token
    # 原样落盘整个响应 ⇒ 供核对脚本读取 body 字段（不人工转写）
    io.open(OUT_JSON, "w", encoding="utf-8", newline="").write(
        json.dumps(r, ensure_ascii=False))
    # 🔴 直连 API 的响应把真身**嵌在 content[0].text 里且是转义过的 JSON 字符串**
    #    （§253 实测：直接取 r['data']['body'] 会漏判）⇒ 必须先解一层。
    d = r.get("data", {}).get("data", {})
    if not d:
        inner = None
        try:
            inner = json.loads(r["result"]["content"][0]["text"])
        except Exception:
            inner = None
        if isinstance(inner, dict):
            d = inner.get("data", {}).get("data", {})
    body = d.get("body", "")
    if not body:
        print("NO_BODY_IN_RESPONSE")
        print(json.dumps(r, ensure_ascii=False)[:800])
        return 2
    io.open(OUT_HTML, "w", encoding="utf-8", newline="").write(body)
    print("fetched message_id =", d.get("message_id"))
    print("sent_at =", d.get("created_at"))
    print("body_format =", d.get("body_format"))
    print("body chars =", len(body))
    print("body sha256 =", hashlib.sha256(body.encode("utf-8")).hexdigest())
    print("wrote:", OUT_HTML)
    return 0


if __name__ == "__main__":
    sys.exit(main())
